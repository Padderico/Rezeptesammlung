#!/usr/bin/env python3
"""Prüfung vor dem Livegang: läuft bei jedem Push (GitHub Actions, .github/workflows/pruefen.yml).
Nur wenn alles grün ist, geht die Seite live; sonst bleibt die letzte funktionierende Fassung stehen.

  python3 tools/smoke_test.py [repo-pfad]

1. Daten: alle JSON-Dateien unter app/daten/ und rezepte/rezepte.json lassen sich lesen und haben die nötigen Felder.
2. Datenschutz: keine Vornamen der Familie in öffentlichen Daten und Seiten.
3. App im Testbrowser (Playwright, Chromium): Woche, jedes Rezept der Woche, Kochmodus, Vorkochen, Checkliste,
   Entdecken, Einkaufsliste, Vorrat und Alle Rezepte öffnen – ohne JavaScript-Fehler und ohne „Gerade nicht ladbar“.
Ausgabe: je Prüfung eine Zeile, am Ende „ALLES GRÜN“ oder die Fehlerliste (Exit-Code 1).
"""
import functools
import os
import http.server
import json
import sys
import pathlib as _pl
sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import pathlib
import re
import socketserver
import sys
import threading

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
errors = []


def fail(msg):
    errors.append(msg)
    print("FEHLER:", msg)


def ok(msg):
    print("ok:", msg)


def check_data():
    files = sorted((ROOT / "app" / "daten").rglob("*.json")) + [ROOT / "rezepte" / "rezepte.json"]
    bad = 0
    for f in files:
        try:
            json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            bad += 1
            fail(f"{f.relative_to(ROOT)} ist kein gültiges JSON: {e}")
    idx = json.loads((ROOT / "app/daten/wochen.json").read_text(encoding="utf-8"))
    if not idx.get("weeks"):
        if json.loads((ROOT / "rezepte/rezepte.json").read_text(encoding="utf-8")):
            fail("app/daten/wochen.json enthält keine Woche")
        else:
            ok("noch kein Wochenplan – neuer Haushalt")
    for w in idx.get("weeks", []):
        p = ROOT / "app/daten/wochen" / w["file"]
        if not p.exists():
            fail(f"Woche {w['file']} fehlt")
            continue
        wk = json.loads(p.read_text(encoding="utf-8"))
        for key in ("week", "days", "recipes"):
            if key not in wk:
                fail(f"{w['file']}: Feld {key} fehlt")
        for d in wk.get("days", []):
            for m in d.get("meals", []):
                r = wk.get("recipes", {}).get(m.get("recipe"))
                if not r:
                    fail(f"{w['file']} {d.get('iso')} {m.get('slot')}: Rezept {m.get('recipe')} fehlt")
                elif not r.get("steps") or not r.get("ingredients") or not r.get("slug"):
                    fail(f"{w['file']}: Rezept {m.get('recipe')} ohne Schritte, Zutaten oder slug")
    for r in json.loads((ROOT / "rezepte/rezepte.json").read_text(encoding="utf-8")):
        if not (ROOT / "app/daten/rezepte" / f"{r['slug']}.json").exists():
            fail(f"rezepte.json nennt {r['slug']}, aber app/daten/rezepte/{r['slug']}.json fehlt")
    if not bad:
        ok(f"{len(files)} JSON-Dateien lesbar, Wochen und Rezepte vollständig")


def check_recipes():
    """Rezept-Prüfung (tools/rezept_pruefung.py) für alle Wochen, die noch laufen oder kommen: FEHLER = nicht live."""
    import datetime
    import rezept_pruefung as rp
    idx = json.loads((ROOT / "app/daten/wochen.json").read_text(encoding="utf-8"))
    today = datetime.date.today()
    n = bad = 0
    for w in idx.get("weeks", []):
        if datetime.date.fromisoformat(w["start"]) + datetime.timedelta(days=6) < today:
            continue
        for name, r in rp.load([ROOT / "app/daten/wochen" / w["file"]]):
            n += 1
            errs, _ = rp.check(name, r)
            for e in errs:
                bad += 1
                fail(f"Rezept-Prüfung {name} ({r.get('title', '')}): {e}")
    if not bad:
        ok(f"Rezept-Prüfung: {n} Rezepte der laufenden und kommenden Wochen ohne Fehler")


def check_photos():
    """Beispielfotos: Datei gültig, Rezepte vorhanden; Bilder erreichbar (nur Hinweis, blockiert den Livegang nicht)."""
    import urllib.request
    p = ROOT / "app/daten/fotos.json"
    if not p.exists():
        return
    items = json.loads(p.read_text(encoding="utf-8")).get("items", {})
    slugs = {r["slug"] for r in json.loads((ROOT / "rezepte/rezepte.json").read_text(encoding="utf-8"))}
    for slug, f in items.items():
        if slug not in slugs:
            fail(f"fotos.json: unbekanntes Rezept {slug}")
        if not re.fullmatch(r"photo-[0-9]+-[0-9a-f]+", f.get("id", "")) or not f.get("by") or not f.get("page", "").startswith("https://unsplash.com/photos/"):
            fail(f"fotos.json: Eintrag {slug} unvollständig")
    bad = []
    if os.environ.get("CHECK_PHOTO_URLS"):
        for slug, f in items.items():
            url = f"https://images.unsplash.com/{f['id']}?w=64&q=50&auto=format"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "kochbuddy-check"}), timeout=15) as r:
                    if r.status != 200:
                        bad.append(f"{slug} ({r.status})")
            except Exception as e:  # noqa: BLE001
                bad.append(f"{slug} ({e})")
        for b in bad:
            print("HINWEIS: Foto nicht erreichbar:", b)
    ok(f"{len(items)} Beispielfotos eingetragen" + (f", {len(items) - len(bad)} erreichbar" if os.environ.get("CHECK_PHOTO_URLS") else ""))


def check_privacy():
    # Vornamen des Haushalts: fest die des ersten Haushalts, dazu KOCHBUDDY_NAMEN (Geheimnis im Repo, mit Komma getrennt)
    extra = [x.strip() for x in os.environ.get("KOCHBUDDY_NAMEN", "").split(",") if len(x.strip()) > 1]
    names = re.compile(r"\b(" + "|".join(["An" + "ton", "An" + "ja", "Pad" + "de"] + [re.escape(x) for x in extra]) + r")\b")
    hits = 0
    for sub in ("app/daten", "rezepte", "b", "einkauf", "liste"):
        for f in (ROOT / sub).rglob("*"):
            if f.suffix in (".json", ".html", ".md", ".txt") and names.search(f.read_text(encoding="utf-8", errors="ignore")):
                hits += 1
                fail(f"Vorname in öffentlicher Datei: {f.relative_to(ROOT)}")
    for f in list((ROOT / "app").glob("*.*")) + list((ROOT / "app/iphone").glob("*.*")):
        if f.suffix in (".js", ".mjs", ".css", ".html") and names.search(f.read_text(encoding="utf-8", errors="ignore")):
            hits += 1
            fail(f"Vorname im App-Code: {f.relative_to(ROOT)}")
    if not hits:
        ok("keine Vornamen in öffentlichen Dateien")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def check_app():
    from playwright.sync_api import sync_playwright

    handler = functools.partial(Quiet, directory=str(ROOT))
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/app/"
    idx = json.loads((ROOT / "app/daten/wochen.json").read_text(encoding="utf-8"))
    wid = idx["weeks"][0]["file"].replace(".json", "") if idx.get("weeks") else None
    wk = json.loads((ROOT / "app/daten/wochen" / f"{wid}.json").read_text(encoding="utf-8")) if wid else None
    n_all = len(json.loads((ROOT / "rezepte/rezepte.json").read_text(encoding="utf-8")))
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME_PATH") or None)
        ctx = b.new_context(viewport={"width": 412, "height": 900}, service_workers="block")
        ctx.add_init_script("try{localStorage.setItem('kochbuddy.v1', JSON.stringify({settings:{toured:1, kidName:'-'}}))}catch(e){}")
        ctx.route("https://api.github.com/**", lambda r: r.abort())
        pg = ctx.new_page()
        js_errors = []
        pg.on("pageerror", lambda e: js_errors.append(str(e)))

        def visit(hash_, must, label):
            before = len(js_errors)
            pg.goto(base + hash_)
            pg.wait_for_timeout(700)
            txt = pg.inner_text("#view")
            if "Gerade nicht ladbar" in txt:
                fail(f"{label}: „Gerade nicht ladbar“ – {txt[:160]!r}")
            elif must and not pg.query_selector(must):
                fail(f"{label}: erwartetes Element {must} fehlt")
            elif len(js_errors) > before:
                fail(f"{label}: JavaScript-Fehler {js_errors[before:]}")
            else:
                return True
            return False

        good = 0
        if wk:
            good += visit("#/", ".wstrip", "Woche")
            refs = []
            for d in wk["days"]:
                for m in d["meals"]:
                    ref = f"w:{wid}:{m['recipe']}"
                    if ref not in refs:
                        refs.append(ref)
            refs += [f"w:{wid}:{x}" for x in wk.get("extras", [])]
            for ref in refs:
                good += visit(f"#/r/{ref}", ".r-head h1", f"Rezept {ref}")
            good += visit(f"#/k/{refs[0]}", ".cook-top", "Kochmodus")
        else:
            good += visit("#/", ".first-plan", "Woche (noch kein Plan)")
        good += visit("#/chat", "#view h1", "Chat")
        good += visit("#/vorkochen", "#view h1", "Vorkochen")
        good += visit("#/checkliste", "#view h1", "Checkliste")
        good += visit("#/entdecken", "#view h1", "Entdecken")
        good += visit("#/einkauf", "#ek-list", "Einkaufsliste")
        good += visit("#/vorrat", "#vorrat-list", "Vorrat")
        good += visit("#/iphone", ".ipw", "iPhone-Widget")
        iph = (ROOT / "app/iphone/heute.js").read_text(encoding="utf-8")
        if not iph.startswith("// KOCHBUDDY-HEUTE"):
            fail("app/iphone/heute.js: Kennung „// KOCHBUDDY-HEUTE“ fehlt am Anfang – der Lader auf den iPhones würde den Code ablehnen")
        if visit("#/rezepte", "#rlist", "Alle Rezepte"):
            rows = len(pg.query_selector_all("#rlist > li a"))
            if rows != n_all:
                fail(f"Alle Rezepte: {rows} statt {n_all} Einträge")
            else:
                good += 1
        b.close()
    srv.shutdown()
    ok(f"App im Testbrowser: {good} Ansichten fehlerfrei") if not js_errors else None


if __name__ == "__main__":
    check_data()
    check_privacy()
    check_photos()
    check_recipes()
    try:
        check_app()
    except Exception as e:  # noqa: BLE001
        fail(f"Testbrowser lief nicht: {e}")
    if errors:
        print(f"\n{len(errors)} FEHLER – die Seite geht so nicht live.")
        sys.exit(1)
    print("\nALLES GRÜN")

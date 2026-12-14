#!/usr/bin/env python3
"""Einen weiteren Haushalt mit eigenem Kochbuddy anlegen – gleicher App-Code, eigene Repos, eigene Daten.

Erstes Einrichten (beide Ziel-Ordner sind frische, leere Klone der neuen Repos):

  python3 tools/neuer_haushalt.py ZIEL --repo OWNER/REPO --daten OWNER/DATEN-REPO \
      --daten-ziel DATEN-ZIEL [--gemeinsam ORG/REPO --haus h2]

  ZIEL        Klon des neuen öffentlichen Repos (GitHub Pages: https://<owner>.github.io/<repo>/)
  DATEN-ZIEL  Klon des neuen privaten Repos (Steckbrief, Buddy-Anleitungen, Daten der App)
  --gemeinsam privates Repo der gemeinsamen GitHub-Organisation (Chat, geschickte Rezepte, geteilte Sammlung)
  --haus      Kennung dieses Haushalts dort (Eintrag in haushalte.json, z. B. h2)

Später nur den App-Code auf den neuesten Stand bringen (Daten bleiben unangetastet):

  python3 tools/neuer_haushalt.py ZIEL --update

Namen gehören nie ins öffentliche Repo – Namen stehen nur im Steckbrief im privaten Repo und in haushalte.json.
"""
import argparse
import datetime
import json
import pathlib
import re
import shutil
import sys

QUELLE = pathlib.Path(__file__).resolve().parent.parent
VORLAGE = QUELLE / "tools" / "vorlage_daten"

# App-Code und Werkzeuge (werden bei --update erneuert)
CODE_DATEIEN = ["app/app.js", "app/app.css", "app/index.html", "app/manifest.webmanifest", "app/sw.js", "app/favicon.svg",
                "rezepte/style.css", ".github/workflows/pruefen.yml", ".nojekyll", ".gitignore"]
CODE_ORDNER = ["app/fonts", "app/icons", "app/vendor", "app/iphone", "tools"]
LEERE_ORDNER = ["app/daten/wochen", "app/daten/rezepte", "app/daten/bring", "b", "wochenplan", "einkauf", "liste"]


def site_of(repo):
    owner, name = repo.split("/", 1)
    return f"https://{owner.lower()}.github.io/{name}/"


def kopiere_code(ziel):
    for rel in CODE_DATEIEN:
        src = QUELLE / rel
        if src.exists():
            (ziel / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, ziel / rel)
    for rel in CODE_ORDNER:
        src, dst = QUELLE / rel, ziel / rel
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def iphone_basis(ziel, site):
    """Das iPhone-Widget lädt seinen Code von der eigenen Seite."""
    f = ziel / "app/iphone/heute.js"
    t = f.read_text(encoding="utf-8")
    t = re.sub(r'^const BASE = "[^"]*";', f'const BASE = "{site}app/";', t, count=1, flags=re.M)
    f.write_text(t, encoding="utf-8")


def schreibe(p, inhalt):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def neu(ziel, a):
    site = site_of(a.repo)
    if (ziel / "app/daten/wochen.json").exists() and not a.force:
        sys.exit(f"{ziel} enthält schon einen Kochbuddy – für ein Update --update nehmen (oder --force).")
    kopiere_code(ziel)
    iphone_basis(ziel, site)
    for rel in LEERE_ORDNER:
        (ziel / rel).mkdir(parents=True, exist_ok=True)
        (ziel / rel / ".gitkeep").touch()
    jetzt = datetime.datetime.now().astimezone().isoformat(timespec="minutes")
    schreibe(ziel / "app/daten/haushalt.json", {
        "info": "Einstellungen dieses Kochbuddys (keine Namen): repo = öffentliches Repo mit GitHub Pages, daten = privates Repo, site = Adresse der Seite, gemeinsam = privates Repo der gemeinsamen GitHub-Organisation für Chat und geteilte Rezepte (leer = aus), haus = Kennung dieses Haushalts in gemeinsam/haushalte.json. kind = Kinder essen mit (Kinder-Tipps und -Stempel), eisen = feste Eisen-Tage jeden zweiten Tag – beides nur einschalten, wenn der Steckbrief es so sagt.",
        "repo": a.repo, "daten": a.daten, "site": site, "gemeinsam": a.gemeinsam or "", "haus": a.haus or "",
        "kind": False, "eisen": False})
    schreibe(ziel / "app/daten/ablage.json", {"privat": True, "info": "Sterne, Notizen, Wischer, Nachrichten und Tausche der Koch-App liegen im privaten Repo."})
    schreibe(ziel / "app/daten/wochen.json", {"built": jetzt, "weeks": []})
    schreibe(ziel / "app/daten/neu.json", {"info": "Neuigkeiten für die Tour „Was ist neu?“ – neueste zuerst.", "items": []})
    fotos = json.loads((QUELLE / "app/daten/fotos.json").read_text(encoding="utf-8"))
    schreibe(ziel / "app/daten/fotos.json", {"info": fotos.get("info", ""), "items": {}})
    ideen = json.loads((QUELLE / "app/daten/ideen.json").read_text(encoding="utf-8"))
    schreibe(ziel / "app/daten/ideen.json", {"v": ideen.get("v", 1), "info": ideen.get("info", ""), "days": {}, "ideas": ideen.get("ideas", [])})
    schreibe(ziel / "rezepte/rezepte.json", [])
    schreibe(ziel / "index.html", f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rezeptesammlung</title><link rel="stylesheet" href="rezepte/style.css"></head>
<body><main><h1>Rezeptesammlung</h1><p class="meta">Hier entstehen eure Rezepte. Der Kochbuddy: <a href="app/">{site}app/</a></p></main></body></html>
""")
    schreibe(ziel / "CLAUDE.md", (VORLAGE / "CLAUDE-oeffentlich.md").read_text(encoding="utf-8"))
    schreibe(ziel / "README.md", f"# Rezeptesammlung und Kochbuddy\n\nKoch-App: {site}app/\n\nÖffentlich über GitHub Pages – keine Namen, keine Orte, keine Preise. Persönliches liegt im privaten Repo {a.daten}.\n")
    print(f"Öffentliches Repo vorbereitet: {ziel}  (Seite: {site})")


def daten(ziel, a):
    if any(ziel.glob("aufgaben/*.md")) and not a.force:
        sys.exit(f"{ziel} enthält schon Buddy-Anleitungen – nichts überschrieben (--force zum Überschreiben).")
    ersatz = {"{{REPO}}": a.repo, "{{DATEN}}": a.daten, "{{SITE}}": site_of(a.repo), "{{GEMEINSAM}}": a.gemeinsam or "(noch keins)", "{{HAUS}}": a.haus or "–"}
    for src in VORLAGE.rglob("*"):
        if src.is_dir() or src.name == "CLAUDE-oeffentlich.md":
            continue
        rel = src.relative_to(VORLAGE)
        t = src.read_text(encoding="utf-8")
        for k, v in ersatz.items():
            t = t.replace(k, v)
        schreibe(ziel / rel, t)
    for rel in ["geschmack", "nachrichten", "tausch", "vorkochen", "vorrat", "einkauf", "geteilt", "plaene", "logs"]:
        (ziel / rel).mkdir(parents=True, exist_ok=True)
        if not any((ziel / rel).iterdir()):
            (ziel / rel / ".gitkeep").touch()
    print(f"Privates Repo vorbereitet: {ziel}  – jetzt steckbrief.md ausfüllen lassen")


def update(ziel):
    h = json.loads((ziel / "app/daten/haushalt.json").read_text(encoding="utf-8"))
    kopiere_code(ziel)
    iphone_basis(ziel, h["site"])
    print(f"App-Code und Werkzeuge in {ziel} erneuert (Daten unverändert). Jetzt smoke_test, VERSION in app/sw.js prüfen, committen.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ziel")
    ap.add_argument("--repo")
    ap.add_argument("--daten")
    ap.add_argument("--daten-ziel")
    ap.add_argument("--gemeinsam", default="")
    ap.add_argument("--haus", default="")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    ziel = pathlib.Path(a.ziel).resolve()
    if ziel == QUELLE:
        sys.exit("Ziel ist dieses Repo selbst – bitte den Klon des neuen Repos angeben.")
    if a.update:
        update(ziel)
        return
    if not (a.repo and a.daten and "/" in a.repo and "/" in a.daten):
        sys.exit("--repo und --daten als OWNER/NAME angeben")
    if a.gemeinsam and not a.haus:
        sys.exit("Mit --gemeinsam bitte auch --haus angeben (Kennung in haushalte.json, z. B. h2)")
    neu(ziel, a)
    if a.daten_ziel:
        daten(pathlib.Path(a.daten_ziel).resolve(), a)


if __name__ == "__main__":
    main()

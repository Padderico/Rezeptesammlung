# Hinweise für Claude – Rezeptesammlung und Kochbuddy (app/)

- **Öffentlich:** Dieses Repo ist über GitHub Pages öffentlich. Keine Vornamen, keine Orte oder Ladennamen mit Ort,
  keine Preise. Persönliches (Steckbrief, Sterne, Notizen, Nachrichten, Tausche, Pläne) liegt im privaten Repo aus
  `app/daten/haushalt.json` (Feld `daten`); die App greift mit dem Schlüssel des Geräts darauf zu.
- **App-Code nicht hier ändern:** `app/` (außer `app/daten/`) und `tools/` kommen aus dem Repo des ersten Haushalts
  und werden mit `python3 tools/neuer_haushalt.py . --update` (aus einem frischen Klon jenes Repos) erneuert. Eigene
  Änderungen am Code gingen dabei verloren – Wünsche an die App dort melden.
- **Prüfung:** Vor jedem Push `KOCHBUDDY_NAMEN="<Vornamen aus dem Steckbrief, mit Komma>" python3 tools/smoke_test.py .`
  (muss „ALLES GRÜN“ melden). Nach dem Push den Lauf „Prüfen und veröffentlichen“ abwarten – nur grün geht live.
- **Updates:** Ändern sich App-Dateien, in `app/sw.js` die `VERSION` hochzählen (macht ein Update aus dem ersten
  Haushalt schon mit).

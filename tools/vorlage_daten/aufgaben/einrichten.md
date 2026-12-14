# Einrichten des Kochbuddys (einmalig, mit Claude)

Diese Datei liest Claude beim Einrichten. Die Schritte im GitHub-Konto (Konto, leere Repos, Pages, Einladung in die
Organisation, Geheimnis) macht ihr selbst – die Anleitung dazu habt ihr bekommen.

1. Repos anhängen und klonen: das öffentliche {{REPO}} und das private {{DATEN}} (beide access push) sowie das
   öffentliche Padderico/Rezeptesammlung (access read, nur als Quelle für App-Code und Werkzeuge).
2. Ist das öffentliche Repo noch leer: im Klon von Padderico/Rezeptesammlung ausführen
   `python3 tools/neuer_haushalt.py <klon-öffentlich> --repo {{REPO}} --daten {{DATEN}} --daten-ziel <klon-privat>`
   und, falls es schon ein gemeinsames Repo mit Freunden gibt, `--gemeinsam <org>/<repo> --haus <kennung>` dazu.
3. Steckbrief: steckbrief.md im privaten Repo Abschnitt für Abschnitt mit der Familie ausfüllen – mit kurzen Fragen
   (AskUserQuestion, wo es passt), nichts erfinden, Unbekanntes leer lassen. Namen und Adresse stehen nur hier.
4. Im öffentlichen Repo die Prüfung ausführen
   (`KOCHBUDDY_NAMEN="<Vornamen, mit Komma>" python3 tools/smoke_test.py .`), beide Repos committen und pushen.
   Die Familie trägt im öffentlichen Repo unter Settings → Secrets and variables → Actions das Geheimnis
   KOCHBUDDY_NAMEN mit denselben Vornamen ein und stellt Settings → Pages → Source auf „GitHub Actions“.
5. Zwei geplante Aufgaben anlegen (Zeitzone Europe/Berlin; jeweils mit dem Gmail-Connector):
   - „Wochen-Speiseplan“: donnerstags 5:17 Uhr, Prompt:
     „Erstelle den Wochen-Speiseplan für die kommende Woche. Die vollständige, verbindliche Anleitung liegt im privaten
     GitHub-Repo {{DATEN}} in aufgaben/wochenplan.md. Hänge {{DATEN}} und {{REPO}} mit add_repo an (access push),
     klone beide flach nach /home/claude/<Repo-Name>, lies die Anleitung vollständig und befolge sie genau. Ist das
     private Repo nicht erreichbar: kurze Push-Benachrichtigung und Ende. Arbeite selbstständig ohne Rückfragen.“
   - „Buddy – Antworten“: stündlich, Prompt:
     „Koch- und Einkaufsbuddy, stündlicher Lauf. Die vollständige, verbindliche Anleitung liegt im privaten GitHub-Repo
     {{DATEN}} in aufgaben/antworten.md. Hänge {{DATEN}} und {{REPO}} mit add_repo an (access push), klone beide flach
     nach /home/claude/<Repo-Name>, lies die Anleitung vollständig und befolge sie genau. Gibt es nichts zu tun, mit
     einem Satz enden. Arbeite selbstständig ohne Rückfragen.“
6. Lauf „Prüfen und veröffentlichen“ abwarten, die App unter {{SITE}}app/ öffnen und auf einem Gerät den
   GitHub-Schlüssel eintragen (Woche → „Speichern einrichten“), weitere Geräte per QR-Code.
7. App-Updates kommen automatisch: Die Wochenaufgabe holt vor jedem Plan den neuesten App-Code (siehe wochenplan.md).
8. Den ersten Wochenplan nicht abwarten: die Aufgabe „Wochen-Speiseplan“ einmal von Hand starten, wenn die Familie das
   möchte.

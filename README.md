# UniBE OpenHands

[OpenHands](https://github.com/OpenHands/OpenHands) für macOS, Windows und Linux, für Angehörige der Universität Bern.
Die Sprachmodelle laufen auf GPUStack der Universität (`gpustack.unibe.ch`); es verlässt nichts das
Netz der Universität. Dieses Repository enthält die **Releases** der App sowie die **Skills** und
**Erweiterungen**, die sich nachladen lassen. Der Quellcode der App liegt nicht hier.

UniBE OpenHands ist ein Angebot der Digital Humanities der Universität Bern und kein Produkt des
OpenHands-Projekts.

## Voraussetzungen

- Netz der Universität Bern oder VPN
- ein API-Schlüssel von <https://gpustack.unibe.ch> (Anmeldung mit dem Campus Account)
- etwa 10 GB freier Speicher (das OpenHands-Image ist rund 6 GB gross)

| System | Braucht | Installieren |
|---|---|---|
| macOS 13 oder neuer | nichts weiter | `UniBE-OpenHands-<Version>.dmg` |
| Windows 10/11 | [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) mit Linux-Containern | `UniBE-OpenHands-<Version>-Setup.exe` |
| Linux | [Docker Engine](https://docs.docker.com/engine/install/) mit Compose-Plugin, `python3`, `curl` | `install.sh` |

Die Dateien stehen unter [Releases](https://github.com/DHBern/unibe-openhands/releases); `SHA256SUMS`
nennt ihre Prüfsummen.

## Installieren

### macOS

1. Die DMG öffnen und die App «UniBE OpenHands» auf «Programme» ziehen.
2. Im Ordner «Programme» doppelt auf die App klicken. macOS meldet: «„UniBE OpenHands.app“ nicht
   geöffnet – Apple konnte nicht überprüfen, ob … frei von Schadsoftware ist». Das ist zu erwarten:
   Die App ist nicht bei Apple registriert. Auf **«Fertig»** klicken, nicht auf «In den Papierkorb legen».
3. Apple-Menü → **Systemeinstellungen → Datenschutz & Sicherheit** öffnen und ganz nach unten
   scrollen. Dort steht «„UniBE OpenHands.app“ wurde blockiert»: auf **«Dennoch öffnen»** klicken und
   mit Passwort oder Touch ID bestätigen; im nächsten Fenster noch einmal «Dennoch öffnen».
   Das ist nur beim ersten Start nötig.
4. Der Einrichtungsassistent fragt nach dem GPUStack-Schlüssel und einem Arbeitsordner und richtet
   den Rest ein.

Auf macOS 13 und 14 geht Schritt 2–3 kürzer: Rechtsklick auf die App → «Öffnen» → «Öffnen».
Wer das Terminal vorzieht: `xattr -dr com.apple.quarantine "/Applications/UniBE OpenHands.app"`.

### Windows

1. **Zuerst** [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)
   installieren und starten. Warten, bis Docker Desktop «Engine running» zeigt, und es laufen lassen.
   Die Einrichtung prüft Docker als Erstes und bricht ab, wenn es fehlt oder noch nicht bereit ist.
2. Mit dem Netz der Universität oder dem VPN verbinden und den GPUStack-Schlüssel bereithalten.
3. `UniBE-OpenHands-<Version>-Setup.exe` ausführen. Der Installer ist nicht signiert: Windows
   zeigt «Der Computer wurde durch Windows geschützt» – «Weitere Informationen» → «Trotzdem ausführen».
   Er braucht keine Administratorrechte.
4. Am Ende öffnet sich die Einrichtung in einem PowerShell-Fenster. Den Schlüssel erst einfügen, wenn
   dort `Schlüssel (Eingabe unsichtbar)` steht (Rechtsklick oder Ctrl+V, dann Enter). Beim Einfügen
   erscheint nichts; das ist so gewollt.
5. Danach: Startmenü → «UniBE OpenHands».

**Wenn die Einrichtung abbricht** (eine Zeile mit ✗, etwa `Docker fehlt` oder
`Docker antwortet nicht`): dort nichts eingeben, vor allem nicht den Schlüssel. Den genannten Punkt
beheben und im Startmenü «UniBE OpenHands einrichten» neu starten. Ab 0.10.4 wartet das Fenster
dann auf Enter und schliesst sich. Bis 0.10.3 blieb eine PowerShell-Eingabe `PS C:\…>` offen: ein dort
eingefügter Schlüssel läuft als Befehl, steht im Klartext da und bleibt im PowerShell-Verlauf. Ist
das passiert, den Schlüssel auf [gpustack.unibe.ch](https://gpustack.unibe.ch) unter «API Keys»
löschen und einen neuen erzeugen.

Der Schlüssel liegt verschlüsselt im Benutzerprofil (Windows-Datenschutz, DPAPI). Im Startmenü
stehen ausserdem «UniBE OpenHands einrichten», «… Diagnose» und «… stoppen».

### Linux

```bash
curl -fsSLO https://raw.githubusercontent.com/DHBern/unibe-openhands/main/install.sh
bash install.sh
```

Das Skript lädt die Laufzeitdateien des neuesten Releases, prüft die Prüfsumme und richtet ein;
`sudo` braucht es nicht. Dein Konto muss Docker benutzen dürfen (Gruppe `docker`). Danach:

```bash
unibe-openhands open      # Oberfläche im Browser
unibe-openhands doctor    # Diagnose
unibe-openhands down      # stoppen (up startet wieder)
```

Der Container läuft unter deiner Benutzer-ID; Gespräche liegen in `~/.openhands-canvas`,
Einstellungen und Schlüssel (nur für dich lesbar) in `~/.local/share/unibe-openhands`.

## Skills

Skills sind Anleitungen mit Vorlagen und Skripten, die OpenHands in neuen Gesprächen von selbst
benutzt. Die Standard-Skills spielt UniBE OpenHands bei der Einrichtung ein und führt sie bei
jedem Start nach; es gibt nichts zu installieren. Wer einen davon entfernt, bekommt ihn nicht wieder.

Weitere Skills installiert man im Gespräch: «Welche Skills gibt es?», «Installiere den Skill …».
Im Terminal geht es auch: `unibe-openhands skill list`, `unibe-openhands skill install NAME`,
`unibe-openhands skill remove NAME` (unter Windows `unibe-openhands.ps1 skill …`).

<!-- skills:start -->
| Skill | Was er kann | Installieren |
|---|---|---|
| **email-antworten**<br>Stand 2026-12-10 | Entwirft Antworten auf E-Mails – aus eingefügtem Text oder einer .eml-Datei –, auf Deutsch, Englisch oder Französisch, im Ton der Absenderin oder des Absenders. Prüft bei Terminanfragen die eigenen Frei/Belegt-Zeiten aus dem Outlook-Kalender (nur belegt/frei, keine Termininhalte) und schlägt passende Zeiten vor. Verwenden, sobald jemand eine Mail beantworten, eine Antwort formulieren, auf eine Anfrage reagieren, absagen, zusagen oder Terminvorschläge machen will. Versendet nie selbst. | von selbst dabei<br>[email-antworten.zip](skills/email-antworten.zip) (10 KB) |
| **skills-verwalten**<br>Stand 2026-12-12 | Zeigt, installiert, aktualisiert und entfernt Skills für UniBE OpenHands aus dem Katalog der Digital Humanities der Universität Bern. Verwenden, sobald jemand fragt, welche Skills es gibt oder installiert sind, einen Skill installieren, hinzufügen, aktualisieren oder entfernen will, oder etwas verlangt, wofür ein Skill aus dem Katalog passen könnte, der noch fehlt (z. B. Folien oder Briefe im Corporate Design der Uni Bern, E-Mail-Antworten). | von selbst dabei<br>[skills-verwalten.zip](skills/skills-verwalten.zip) (4 KB) |
| **unibe-ci**<br>Stand 2026-12-10 | Erstellt Word-Dokumente (.docx) im Corporate Design der Universität Bern – Briefe und Berichte mit UniBE-Logo, Absender- und Empfängerblock, UB-Formatvorlagen (Arial 10 pt) und Fusszeile. Verwenden, sobald ein Brief, Antrag, Bericht, Gesuch, eine Stellungnahme oder ein anderes Word-Dokument für die Universität Bern, ein Institut, das Walter Benjamin Kolleg oder die Digital Humanities entstehen soll, oder wenn nach "UniBE-Vorlage", "CI der Uni Bern" oder "Corporate Design" gefragt wird. Liefert auch Farben und Logos für andere Formate. | von selbst dabei<br>[unibe-ci.zip](skills/unibe-ci.zip) (107 KB) |
| **unibe-folien**<br>Stand 2026-12-14 | Erstellt PowerPoint-Präsentationen (.pptx) im Corporate Design der Universität Bern – aus der offiziellen UniBE-Folienvorlage mit Logo, Arial, UniBE-Rot und den vorgegebenen Folientypen (Titel, Inhaltsverzeichnis, Text, zwei Spalten, Text mit Bild, Grafik, Schluss). Verwenden, sobald Folien, eine Präsentation, ein Vortrag, ein Foliensatz, Slides oder ein Deck für die Universität Bern, ein Institut, eine Lehrveranstaltung oder die Digital Humanities entstehen sollen, oder wenn nach "UniBE-Folien", "PowerPoint-Vorlage der Uni Bern" oder "Folien im Corporate Design" gefragt wird. | von selbst dabei<br>[unibe-folien.zip](skills/unibe-folien.zip) (716 KB) |
<!-- skills:end -->

Ohne die App: Zip laden, entpacken und den Ordner in den Skills-Ordner von OpenHands legen.

## Erweiterungen

Eine Erweiterung ist ein eigenes Programm neben OpenHands.

<!-- programs:start -->
| Programm | Was es kann | Installieren |
|---|---|---|
| **live-notes**<br>Fassung 0.1.0 | Nimmt Sitzungen und Gespräche am Mac auf, lässt das Gesprochene auf GPUStack der Universität Bern erkennen (Deutsch, Englisch, Französisch) und schlägt laufend Notizen, ein Protokoll und Todos vor. Eigenes Fenster; gespeichert wird nur auf dem Mac.<br>macOS 13 oder neuer (Apple Silicon und Intel) | `unibe-openhands addon install live-notes`<br>[live-notes-0.1.0.zip](addons/live-notes-0.1.0.zip) (2.7 MB), SHA-256 `7b10e48e7ee3…` |
<!-- programs:end -->

## Für Pflegende

`python3 scripts/build_skills.py` packt jeden Ordner `skills/<name>/` zu `skills/<name>.zip` und
schreibt den Katalog `skills/index.json` sowie die Tabellen oben. Nach jeder Änderung ausführen und
Zip, Katalog und README mit committen. Die App liest den Katalog von
`https://raw.githubusercontent.com/DHBern/unibe-openhands/main/skills/index.json`.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Ausgenommen sind Logo und Vorlagen der Universität Bern im Skill
`unibe-ci`.

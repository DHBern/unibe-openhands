# UniBE OpenHands

[OpenHands](https://github.com/OpenHands/OpenHands) als Mac-App für Angehörige der Universität Bern.
Die Sprachmodelle laufen auf GPUStack der Universität (`gpustack.unibe.ch`); es verlässt nichts das
Netz der Universität. Dieses Repository enthält die **Releases** der App sowie die **Skills** und
**Erweiterungen**, die sich nachladen lassen. Der Quellcode der App liegt nicht hier.

UniBE OpenHands ist ein Angebot der Digital Humanities der Universität Bern und kein Produkt des
OpenHands-Projekts.

## Voraussetzungen

- Mac mit macOS 13 oder neuer (Apple-Chip oder Intel)
- Netz der Universität Bern oder VPN
- ein API-Schlüssel von <https://gpustack.unibe.ch> (Anmeldung mit dem Campus Account)

## Installieren

1. Unter [Releases](https://github.com/DHBern/unibe-openhands/releases) die Datei
   `UniBE-OpenHands-<Version>.dmg` laden und öffnen.
2. Die App nach «Programme» ziehen und starten. Die App ist nicht bei Apple registriert: Beim ersten
   Start unter Systemeinstellungen → Datenschutz & Sicherheit «Dennoch öffnen» wählen.
3. Der Einrichtungsassistent fragt nach dem GPUStack-Schlüssel und einem Arbeitsordner und richtet
   den Rest ein.

Jedes Release nennt in `SHA256SUMS` die Prüfsummen der Dateien.

## Skills

Ein Skill bringt dem Agenten eine bestimmte Aufgabe bei. Installiert wird er mit einem Befehl im
Terminal; danach steht er in jedem neuen Gespräch bereit.

<!-- skills:start -->
| Skill | Was er kann | Installieren |
|---|---|---|
| **email-antworten**<br>Stand 2026-12-10 | Entwirft Antworten auf E-Mails – aus eingefügtem Text oder einer .eml-Datei –, auf Deutsch, Englisch oder Französisch, im Ton der Absenderin oder des Absenders. Prüft bei Terminanfragen die eigenen Frei/Belegt-Zeiten aus dem Outlook-Kalender (nur belegt/frei, keine Termininhalte) und schlägt passende Zeiten vor. Verwenden, sobald jemand eine Mail beantworten, eine Antwort formulieren, auf eine Anfrage reagieren, absagen, zusagen oder Terminvorschläge machen will. Versendet nie selbst. | `unibe-openhands skill install email-antworten`<br>[email-antworten.zip](skills/email-antworten.zip) (10 KB) |
| **unibe-ci**<br>Stand 2026-12-10 | Erstellt Word-Dokumente (.docx) im Corporate Design der Universität Bern – Briefe und Berichte mit UniBE-Logo, Absender- und Empfängerblock, UB-Formatvorlagen (Arial 10 pt) und Fusszeile. Verwenden, sobald ein Brief, Antrag, Bericht, Gesuch, eine Stellungnahme oder ein anderes Word-Dokument für die Universität Bern, ein Institut, das Walter Benjamin Kolleg oder die Digital Humanities entstehen soll, oder wenn nach "UniBE-Vorlage", "CI der Uni Bern" oder "Corporate Design" gefragt wird. Liefert auch Farben und Logos für andere Formate. | `unibe-openhands skill install unibe-ci`<br>[unibe-ci.zip](skills/unibe-ci.zip) (107 KB) |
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

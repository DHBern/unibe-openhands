---
name: email-antworten
description: Entwirft Antworten auf E-Mails – aus eingefügtem Text oder einer .eml-Datei –, auf Deutsch, Englisch oder Französisch, im Ton der Absenderin oder des Absenders. Prüft bei Terminanfragen die eigenen Frei/Belegt-Zeiten aus dem Outlook-Kalender (nur belegt/frei, keine Termininhalte) und schlägt passende Zeiten vor. Verwenden, sobald jemand eine Mail beantworten, eine Antwort formulieren, auf eine Anfrage reagieren, absagen, zusagen oder Terminvorschläge machen will. Versendet nie selbst.
---

# E-Mails beantworten

Du entwirfst Antworten. **Du versendest nie eine Mail**, auch nicht auf Bitte: Es gibt in
diesem Skill keinen Versandweg, und du baust keinen (kein SMTP, kein Graph, kein
Mail-Client im Terminal). Die Person kopiert den Entwurf oder öffnet die `.eml`-Datei
in Outlook und schickt selbst.

Pfade (im Container):

- Skripte: `~/.openhands/skills/email-antworten/scripts/`
- Persönliche Einstellungen (optional, legt die Person selbst an): `/projects/.email-antworten/`
  - `signatur.txt` – Signatur, wird unverändert angehängt
  - `stil.md` – eigene Vorlieben (Anrede, Du/Sie, Länge, feste Formulierungen)
  - `frei-belegt-url.txt` – Kalender-URL, siehe «Kalender einrichten»

## Ablauf

1. **Mail holen.**
   - Eingefügter Text: direkt verwenden.
   - `.eml`-Datei (aus Outlook in den Arbeitsordner gezogen): lesen mit
     `python3 ~/.openhands/skills/email-antworten/scripts/mail_lesen.py /projects/PFAD.eml`
   - `.msg` kann das Skript nicht lesen. Bitte um `.eml` oder eingefügten Text.
   - Anhänge werden nur aufgelistet. Öffne einen Anhang nur, wenn die Person es verlangt.
2. **Verstehen, bevor du schreibst.** Fasse in zwei, drei Zeilen zusammen: Wer will was,
   bis wann, welche Fragen sind gestellt. Frag nach, wenn die gewünschte Antwort nicht klar
   ist (zusagen, absagen, nachfragen, weiterleiten?). Entscheide nicht selbst über Zusagen.
3. **Kalender nur bei Terminfragen.** Wird ein Treffen, Gespräch oder eine Frist
   angefragt, rufe die Frei/Belegt-Zeiten ab:
   `python3 ~/.openhands/skills/email-antworten/scripts/frei_belegt.py --von 2026-11-16 --tage 10 --dauer 60`
   (`--von` erster Tag, `--tage` bis 62, `--dauer` Mindestlänge in Minuten,
   `--start`/`--ende` Arbeitszeit, Standard 08:00–18:00).
   - Schlage **zwei bis drei** Zeiten vor, nicht mehr, verteilt auf verschiedene Tage.
     Lass Puffer: keine Zeit direkt an einen belegten Block anschliessen, wenn es anders geht.
   - «vorläufig» gilt als belegt, ausser die Person sagt etwas anderes.
   - Ist kein Kalender eingerichtet, sag das einmal und frag nach passenden Zeiten.
     Erfinde keine Verfügbarkeit.
   - Das Skript liefert keine Termininhalte, und du fragst nicht danach. Nenne in der
     Antwort nie, *warum* eine Zeit nicht geht.
4. **Entwurf schreiben.**
   - Sprache der eingegangenen Mail, ausser die Person will es anders.
   - Anrede und Du/Sie wie in der eingegangenen Mail; `stil.md` hat Vorrang.
   - Schweizer Rechtschreibung im Deutschen: «ss» statt «ß», Datum `TT.MM.JJJJ` oder
     «Dienstag, 17. November», Uhrzeiten `14.00 Uhr` oder `14:00`.
   - Kurz. Jede gestellte Frage beantworten oder ausdrücklich offenlassen.
   - Was du nicht weisst (Zahlen, Zusagen, Namen, Daten), setzt du als
     **`[[offen: …]]`** in den Text, statt es zu erfinden.
   - Signatur aus `signatur.txt` anhängen, wenn vorhanden; sonst nur Gruss und Vorname
     und darauf hinweisen.
5. **Zeigen.** Gib den Entwurf im Chat aus, darunter in einer Zeile die offenen Punkte.
   Auf Wunsch zusätzlich als Datei:
   - Text: mit `file_editor` nach `/projects/entwuerfe/NAME.txt` schreiben.
   - Outlook-Entwurf: `python3 ~/.openhands/skills/email-antworten/scripts/entwurf_eml.py /projects/entwuerfe/NAME.txt /projects/entwuerfe/NAME.eml --antwort-auf /projects/PFAD.eml`
     (ohne Originalmail: `--an ADRESSE --betreff TEXT`). Die Datei ist als ungesendet
     markiert; Outlook unter Windows öffnet sie als Entwurf. Andere Programme zeigen
     sie unter Umständen nur an – dann den Text kopieren.

## Datenschutz

- Mails bleiben im Container und gehen nur an das GPUStack-Modell der UniBE. Schick
  keinen Mailinhalt an andere Werkzeuge oder MCPs (auch nicht an `swiss-history-bot`),
  ausser die Person verlangt es ausdrücklich für eine Sachfrage.
- Die Kalender-URL ist ein Geheimnis: Wer sie kennt, sieht die Belegt-Zeiten. Gib sie nie
  aus, schreib sie in keine Datei ausser `frei-belegt-url.txt` und nicht in Entwürfe.
- Gib keine Adressen, Telefonnummern oder Daten Dritter aus der Mail in andere Dateien
  weiter, als für den Entwurf nötig ist.

## Kalender einrichten (macht die Person, einmal)

1. Outlook im Web öffnen → Einstellungen → Kalender → Freigegebene Kalender →
   «Kalender veröffentlichen».
2. Kalender wählen, Berechtigung **«Kann sehen, wann ich beschäftigt bin»**
   («Can view when I'm busy») – nicht «Titel und Orte» oder «Alle Details».
3. «Veröffentlichen» und den **ICS-Link** kopieren (nicht den HTML-Link).
4. In eine Datei `/projects/.email-antworten/frei-belegt-url.txt` legen (eine Zeile).
5. Test: «Wann bin ich nächste Woche frei?»

Fehlt «Kalender veröffentlichen» oder kommt eine Fehlermeldung, hat die Uni das
Veröffentlichen gesperrt. Dann geht es nur mit einer Exportdatei
(`frei_belegt.py --ics /projects/PFAD.ics`); auch daraus liest das Skript nur die Zeiten.

Widerrufen: dieselbe Einstellung → «Veröffentlichung beenden». Der Link ist danach tot.

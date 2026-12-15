---
name: unibe-ci
description: Erstellt Word-Dokumente (.docx) im Corporate Design der Universität Bern – Briefe und Berichte mit UniBE-Logo, Absender- und Empfängerblock, UB-Formatvorlagen (Arial 10 pt) und Fusszeile. Verwenden, sobald ein Brief, Antrag, Bericht, Gesuch, eine Stellungnahme oder ein anderes Word-Dokument für die Universität Bern, ein Institut, das Walter Benjamin Kolleg oder die Digital Humanities entstehen soll, oder wenn nach "UniBE-Vorlage", "CI der Uni Bern" oder "Corporate Design" gefragt wird. Liefert auch Farben und Logos für andere Formate.
---

# UniBE Corporate Design (Word)

Dieser Skill füllt zwei geprüfte Vorlagen, die aus der offiziellen UniBE-Briefvorlage
abgeleitet sind. Seitenformat, Ränder, Logo, Formatvorlagen und Fusszeile stammen aus der
Vorlage – **baue das Layout nie selbst nach**, sondern liefere nur Inhalt als JSON.

Pfade (im Container):

- Skript: `~/.openhands/skills/unibe-ci/scripts/unibe_docx.py`
- Vorlagen: `~/.openhands/skills/unibe-ci/templates/unibe-brief.docx`, `unibe-bericht.docx`
- Beispiele: `~/.openhands/skills/unibe-ci/examples/brief.json`, `bericht.json`
- Logos: `~/.openhands/skills/unibe-ci/assets/logo-unibe.png`, `logo-dh.png`

## Ablauf

1. Kläre, ob ein **Brief** (an jemanden adressiert) oder ein **Bericht** (Titel, Kapitel)
   gebraucht wird. Fehlen Absender, Empfänger oder Einheit, frage nach – erfinde keine
   Adressen, Telefonnummern oder Namen.
2. Schreibe den Inhalt als JSON-Datei in den Workspace, z. B. `/projects/brief-xy.json`.
   Nimm das passende Beispiel als Ausgangspunkt (`cat` es zuerst).
3. Erzeuge das Dokument:

   ```bash
   python3 ~/.openhands/skills/unibe-ci/scripts/unibe_docx.py /projects/brief-xy.json /projects/brief-xy.docx
   ```

4. Meldet das Skript `Achtung, nicht gefüllt: …`, ergänze das genannte Feld und starte neu.
5. Sag der Person, wo die Datei liegt. Eine PDF-Umwandlung ist im Container nicht
   installiert; die Person öffnet die .docx in Word und exportiert dort.

## JSON-Felder

| Feld | Brief | Bericht | Inhalt |
|---|---|---|---|
| `vorlage` | `"brief"` | `"bericht"` | Pflicht |
| `absenderzeile` | ✓ | – | eine Zeile über der Adresse: „Einheit, Strasse, PLZ Ort, Schweiz“ |
| `empfaenger` | ✓ | – | Liste von Zeilen |
| `datum` | ✓ | – | z. B. `"Bern, 15.10.2026"` |
| `betreff` | ✓ | – | fett, eine Zeile |
| `anrede` | ✓ | – | z. B. `"Sehr geehrte Frau Muster"` |
| `titel`, `untertitel` | – | ✓ | Titel des Berichts |
| `einheit_oben` | ✓ | ✓ | rechte Spalte, normal (z. B. übergeordnete Einheit) |
| `einheit` | ✓ | ✓ | rechte Spalte, fett (eigene Einheit) |
| `absender_adresse` | ✓ | ✓ | Fusszeile Seite 1, links: Liste (Name/Einheit, Strasse, PLZ Ort, Schweiz) |
| `kontakt` | ✓ | ✓ | Fusszeile Seite 1, rechts: Liste (Telefon, E-Mail, Website) |
| `text` | ✓ | ✓ | Liste von Blöcken, siehe unten |
| `gruss` | ✓ | – | z. B. `"Freundliche Grüsse"` |
| `unterschrift` | ✓ | – | Liste von Personen, je eine Liste von Zeilen: `[["Name", "Funktion"], …]` |
| `autor` | optional | optional | Dokumenteigenschaft |

Blöcke in `text`:

- `"Absatz"` – Grundtext; `**fett**` innerhalb des Texts ist erlaubt
- `""` – Leerzeile
- `{"titel1": "1 Kapitel"}`, `{"titel2": "1.1 Abschnitt"}` – Zwischentitel
- `{"liste": ["Punkt", "Punkt"]}` – Aufzählung mit Gedankenstrich
- `{"tabelle": [["Kopf", "Kopf"], ["Wert", "Wert"]], "summenzeile": true}` – erste Zeile
  ist Kopfzeile, letzte Spalte rechtsbündig; `summenzeile` macht die letzte Zeile fett mit Linie
- `{"seitenumbruch": true}`

## Regeln des Corporate Designs

- Schrift **Arial**; Grundtext 10 pt mit festem Zeilenabstand, Betreff fett. Keine anderen
  Schriften, keine Farbe im Fliesstext.
- Das Logo steht immer oben rechts auf Seite 1 und wird **nicht** verändert, verzerrt,
  eingefärbt oder ersetzt. Kein zweites Logo in den Briefkopf.
- Keine Unterschriften als Bild einfügen. Unterschrieben wird von Hand oder digital durch
  die Person selbst.
- Schweizer Rechtschreibung: „ss“ statt „ß“, Datum `TT.MM.JJJJ`, Beträge `2040 CHF`.
- Ändere die Vorlagen in `templates/` nicht. Wenn etwas fehlt, sag es der Person.

## Andere Formate (HTML, Grafiken, Folien)

**Präsentationen (.pptx)** macht der Skill **unibe-folien**: offizielle UniBE-Folienvorlage, Skript und
eingebaute Prüfung der fertigen Datei. Baue Folien nicht selbst mit python-pptx nach; fehlt unibe-folien,
installiere ihn (Skill «skills-verwalten») oder sag es der Person.

Für Webseiten und Diagramme gibt es hier keine Vorlage. Halte dich dann an:

- Schwarz `#000000` für Text, Weiss als Fläche, Rot nur als Akzent.
- UniBE-Rot aus dem Logo: `#FF0033` (aus der Logo-Datei gemessen, nicht aus einem
  CI-Handbuch – für Druck den offiziellen Wert erfragen).
- Digital Humanities (Logo `logo-dh.png`): Türkis `#36B5B6`, Rot `#E6002E`.
- Schrift Arial bzw. eine serifenlose Systemschrift.
- Logos nur als ganze Datei aus `assets/` verwenden, mit Freiraum ringsum.

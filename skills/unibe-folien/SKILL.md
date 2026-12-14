---
name: unibe-folien
description: Erstellt PowerPoint-Präsentationen (.pptx) im Corporate Design der Universität Bern – aus der offiziellen UniBE-Folienvorlage mit Logo, Arial, UniBE-Rot und den vorgegebenen Folientypen (Titel, Inhaltsverzeichnis, Text, zwei Spalten, Text mit Bild, Grafik, Schluss). Verwenden, sobald Folien, eine Präsentation, ein Vortrag, ein Foliensatz, Slides oder ein Deck für die Universität Bern, ein Institut, eine Lehrveranstaltung oder die Digital Humanities entstehen sollen, oder wenn nach "UniBE-Folien", "PowerPoint-Vorlage der Uni Bern" oder "Folien im Corporate Design" gefragt wird.
---

# UniBE-Folien (PowerPoint)

Dieser Skill füllt die offizielle PowerPoint-Vorlage der Universität Bern (16:9). Logo, Ränder,
Schriften und Farben stammen aus der Vorlage – **baue das Layout nie selbst nach** und schreibe
kein eigenes python-pptx-Skript, sondern liefere nur Inhalt als JSON.

Pfade (im Container):

- Skript: `~/.openhands/skills/unibe-folien/scripts/unibe_pptx.py`
- Beispiel: `~/.openhands/skills/unibe-folien/examples/vortrag.json`
- Vorlage: `~/.openhands/skills/unibe-folien/templates/unibe-folien.pptx` (nicht ändern)

## Ablauf

1. Kläre Thema, Publikum, Dauer und wer vorträgt (Name, Einheit, Datum, Ort). Erfinde keine
   Namen, Daten oder Zahlen. Faustregel: eine Folie je ein bis zwei Minuten.
2. Plane zuerst die Gliederung: Startfolie, Titelfolie, Inhaltsverzeichnis (ab etwa acht Folien),
   Inhaltsfolien, Schlussfolie. Eine Aussage je Folie.
3. Schreibe den Inhalt als JSON in den Workspace, z. B. `/projects/vortrag.json`. Nimm das
   Beispiel als Ausgangspunkt (`cat` es zuerst).
4. Erzeuge die Datei:

   ```bash
   python3 ~/.openhands/skills/unibe-folien/scripts/unibe_pptx.py /projects/vortrag.json /projects/vortrag.pptx
   ```

5. Das Skript meldet `Achtung, Folie N: …`, wenn ein Titel zu lang ist oder eine Folie zu voll
   wird, und prüft danach die gespeicherte Datei (`Achtung, Prüfung: …` oder `Prüfung: OK`).
   Behebe jede Meldung im JSON (kürzen, Folie teilen, Notizen übersetzen) und starte neu, bis
   `Prüfung: OK` kommt. Erst dann ist die Präsentation fertig; bleibt nach zwei Runden etwas
   übrig, sag es der Person, statt es zu übergehen.
6. Sag der Person, wo die Datei liegt. Sie öffnet sie in PowerPoint; dort lassen sich Folien
   wie gewohnt ändern, die Layouts der Vorlage stehen unter «Layout» bereit.

## JSON

```json
{"thema": "Kurztitel der Präsentation", "autor": "Vorname Name", "folien": [ … ]}
```

`thema` erscheint klein über dem Titel jeder Inhaltsfolie, solange die Folie kein eigenes
`abschnitt` setzt (üblich: der Punkt aus dem Inhaltsverzeichnis, z. B. `"2. Vorgehen"`).

| `typ` | Zweck | Felder |
|---|---|---|
| `start` | Logo-Folie ohne Text, allererste Folie | – |
| `titel` | Titelfolie | `titel`, `untertitel`, `person`, `datum_ort`, optional `bild` |
| `inhalt` | Inhaltsverzeichnis | `titel`, `untertitel`, `punkte`, `punkte_rechts` (je höchstens 4) |
| `text` | Aufzählung, eine oder zwei Spalten | `titel`, `untertitel`, `abschnitt`, `punkte`, optional `punkte_rechts` |
| `aussagen` | zwei Spalten: fette Aussage + Fliesstext | `titel`, `untertitel`, `abschnitt`, `aussage`, `text`, `aussage_rechts`, `text_rechts` |
| `text_bild` | links Aussage + Text, rechts Bild | `titel`, `untertitel`, `abschnitt`, `aussage`, `text`, `bild` |
| `bild` | Grafik oder Bild über die ganze Breite | `titel`, `untertitel`, `abschnitt`, `bild` |
| `bild_gross` | wie `bild`, mehr Höhe, ohne Abschnittszeile | `titel`, `untertitel`, `bild` |
| `schluss` | Schlussfolie | `titel`, `untertitel`, `person`, `datum_ort`, optional `bild` |

Für jede Folie ausserdem möglich: `notizen` (Sprechnotizen). Notizen stehen in der **Sprache der
Folien**, ausser die Person verlangt ausdrücklich etwas anderes – auch wenn ein älteres JSON oder
eine Vorlage im Workspace deutsche Notizen enthält. Zitierte Werktitel bleiben in ihrer Sprache.

- `titel` ist die rote Zeile (Titel A), `untertitel` die schwarze darunter (Titel B). Beide je
  **eine Zeile**, höchstens etwa 44 Zeichen; nur auf der Titelfolie ohne Bild sind zwei Zeilen erlaubt.
- `punkte`: Liste von Zeilen. Eine verschachtelte Liste ist die nächste Ebene (höchstens drei
  Ebenen): `["Punkt", ["Unterpunkt", ["dritte Ebene"]], "Punkt"]`. `**fett**` und `*kursiv*` sind
  erlaubt (z. B. für Werktitel); andere Markdown-Zeichen nicht.
  Höchstens etwa sieben Zeilen je Folie.
- `bild`: Pfad zu PNG oder JPEG, relativ zur JSON-Datei oder absolut. Das Bild bleibt ganz
  sichtbar und unverzerrt; mit `"bild_fuellen": true` füllt es die Fläche und wird beschnitten
  (Standard bei Titel- und Schlussfolie). Volle Breite hat das Format 25,4 × 8,5 cm, also etwa 3:1.
- Diagramme: zuerst als PNG erzeugen (z. B. mit matplotlib, Schrift Arial/Helvetica, wenig
  Farben, Rot `#E6002E` nur als Akzent), dann als `bild` einsetzen.

## Regeln des Corporate Designs (aus der Vorlage)

- Schrift **Arial**, sonst keine. Das Logo steht oben rechts auf jeder Inhaltsfolie; es wird
  nicht verschoben, verzerrt, eingefärbt oder ersetzt, und es kommt kein zweites Logo dazu.
- UniBE-Rot `#E6002E` (R 230, G 0, B 46) nur für Titel A; Text schwarz; Fläche Grau `#D9D9D9`.
- Grössen gibt die Vorlage vor: Titel 28 pt, Person/Einheit 14 pt fett, Datum/Ort und
  Abschnitt 12 pt, Aufzählung 20/18/16 pt, Aussage 16 pt fett, Fliesstext 16 pt. Setze keine
  eigenen Schriftgrössen oder Farben.
- Wenig Text: Stichworte statt Sätze, keine Folie als Lesetext. Was nicht passt, gehört auf
  eine zweite Folie oder in die `notizen`.
- Schweizer Rechtschreibung: «ss» statt «ß», Datum `TT.MM.JJJJ`.
- Bilder nur verwenden, wenn die Person sie liefert oder sie im Workspace liegen; Quelle und
  Rechte klärt die Person.

## Grenzen

- Keine Animationen, Videos, Tabellen oder eingebetteten Excel-Diagramme. Tabellen und
  Diagramme als Bild einsetzen oder die Person ergänzt sie in PowerPoint.
- PDF-Export gibt es im Container nicht; die Person exportiert in PowerPoint.
- Für Fragen zur Vorlage selbst: Abteilung Kommunikation & Marketing der Universität Bern.

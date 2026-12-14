#!/usr/bin/env python3
"""UniBE-Folien (.pptx) aus einer JSON-Datei erzeugen.

    python3 unibe_pptx.py inhalt.json ausgabe.pptx
    python3 unibe_pptx.py --typen            # Folientypen und ihre Felder zeigen

Das JSON-Format steht in ../SKILL.md. Layout, Logo, Schrift und Farben kommen aus der
offiziellen PowerPoint-Vorlage der Universität Bern (templates/unibe-folien.pptx); dieses
Skript füllt nur deren Platzhalter. python-pptx liegt in ../vendor bei.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vendor"))

from pptx import Presentation  # noqa: E402
from pptx.util import Emu  # noqa: E402

TEMPLATE = HERE.parent / "templates" / "unibe-folien.pptx"

# Folientyp -> (Layoutname der Vorlage, Feld -> Platzhalter-idx)
TYPES = {
    "start": ("1: Start-Folie", {}),
    "titel": ("3: Titel-Folie ohne Bild", {"titel": 0, "untertitel": 11, "person": 10, "datum_ort": 12}),
    "titel_bild": ("2: Titel-Folie mit Bild", {"titel": 0, "untertitel": 11, "person": 10, "datum_ort": 12, "bild": 1}),
    "inhalt": ("4: Inhaltverzeichnis", {"titel": 0, "untertitel": 11, "abschnitt": 20, "punkte": 12, "punkte_rechts": 14}),
    "text": ("5b: Text-Folie 2 Spalten", {"titel": 0, "untertitel": 11, "abschnitt": 20, "punkte": 1, "punkte_rechts": 21}),
    "aussagen": (
        "5a: Text-Folie 2 Spalten",
        {"titel": 0, "untertitel": 11, "abschnitt": 20, "aussage": 16, "text": 17, "aussage_rechts": 18, "text_rechts": 19},
    ),
    "text_bild": ("6: Text-Folie mit Bild", {"titel": 0, "untertitel": 11, "abschnitt": 20, "aussage": 16, "text": 17, "bild": 1}),
    "bild": ("7a: Folie für Grafik/Bild", {"titel": 0, "untertitel": 11, "abschnitt": 20, "bild": 1}),
    "bild_gross": ("7b: Folie für Grafik/Bild", {"titel": 0, "untertitel": 11, "bild": 1}),
    "schluss": ("8: Schluss-Folie", {"titel": 0, "untertitel": 11, "person": 10, "datum_ort": 12, "bild": 1}),
}
HELP = {
    "start": "Logo-Folie ohne Text, als allererste Folie",
    "titel": "Titelfolie ohne Bild",
    "titel_bild": "Titelfolie mit Bild über die ganze Breite",
    "inhalt": "Inhaltsverzeichnis, bis vier Punkte je Spalte",
    "text": "Aufzählung, eine Spalte oder zwei (punkte_rechts)",
    "aussagen": "zwei Spalten, je fette Aussage und Fliesstext",
    "text_bild": "links Aussage und Text, rechts Bild",
    "bild": "Grafik oder Bild über die ganze Breite",
    "bild_gross": "wie bild, ohne Abschnittszeile, mehr Höhe",
    "schluss": "Schlussfolie (Dank), mit oder ohne Bild",
}
# Richtwerte aus der Vorlage: Zeichen, die bei der vorgegebenen Schriftgrösse in eine Zeile passen
ONE_LINE = {"titel": 44, "untertitel": 44, "abschnitt": 95, "person": 80, "datum_ort": 95, "aussage": 34, "aussage_rechts": 34}
TWO_LINES = {"titel", "untertitel"}  # nur auf der Titelfolie ohne Bild
FULL_WIDTH = Emu(8605200 - 540000)

warnings: list[str] = []


def warn(nr: int, msg: str) -> None:
    warnings.append(f"Folie {nr}: {msg}")


def placeholder(slide, idx: int):
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == idx:
            return ph
    return None


def remove(shape) -> None:
    shape._element.getparent().remove(shape._element)


INLINE = re.compile(r"\*\*(.+?)\*\*|(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")


def set_runs(paragraph, text: str) -> None:
    """Text setzen; **fett** wird fett, *kursiv* kursiv (Markdown-Zeichen erscheinen nie im Text)."""
    text, pos = str(text), 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            paragraph.add_run().text = text[pos:m.start()]
        run = paragraph.add_run()
        if m.group(1) is not None:
            run.text, run.font.bold = m.group(1), True
        else:
            run.text, run.font.italic = m.group(2), True
        pos = m.end()
    if pos < len(text):
        paragraph.add_run().text = text[pos:]


def flatten(items, level: int = 0):
    for item in items:
        if isinstance(item, list):
            yield from flatten(item, level + 1)
        else:
            yield level, str(item)


# Die Vorlage belegt die Ebenen 1, 3 und 4 (20, 18, 16 pt); ihre zweite Ebene (24 pt) bleibt unbenutzt.
LEVELS = [0, 2, 3]


def fill_text(ph, value, spaced: bool = False) -> int:
    """Platzhalter füllen. Listen werden Absätze; verschachtelte Listen tiefere Ebenen. Gibt die Absatzzahl zurück.

    spaced: Leerzeile zwischen den Einträgen, wie im Inhaltsverzeichnis der Vorlage.
    """
    rows = list(flatten(value)) if isinstance(value, list) else [(0, str(value))]
    frame = ph.text_frame
    first = True
    for level, text in rows:
        if spaced and not first:
            frame.add_paragraph()
        para = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        if level:
            para.level = LEVELS[min(level, 2)]
        set_runs(para, text)
    return len(rows)


def add_picture(slide, ph, path: Path, fill: bool) -> None:
    """Bild in die Fläche des Platzhalters setzen: ganz sichtbar (Standard) oder flächenfüllend beschnitten."""
    left, top, width, height = ph.left, ph.top, ph.width, ph.height
    remove(ph)
    pic = slide.shapes.add_picture(str(path), left, top)
    ratio_img, ratio_box = pic.width / pic.height, width / height
    if fill:
        if ratio_img > ratio_box:
            cut = (1 - ratio_box / ratio_img) / 2
            pic.crop_left = pic.crop_right = cut
        else:
            cut = (1 - ratio_img / ratio_box) / 2
            pic.crop_top = pic.crop_bottom = cut
        pic.left, pic.top, pic.width, pic.height = left, top, width, height
    else:
        if ratio_img > ratio_box:
            w, h = width, int(width / ratio_img)
        else:
            w, h = int(height * ratio_img), height
        pic.left, pic.top, pic.width, pic.height = left + (width - w) // 2, top + (height - h) // 2, w, h
    # hinter Titel und Text legen, wie der Platzhalter der Vorlage
    tree = pic._element.getparent()
    tree.remove(pic._element)
    tree.insert(2, pic._element)


def build(spec: dict, base: Path) -> Presentation:
    prs = Presentation(TEMPLATE)
    layouts = {layout.name: layout for master in prs.slide_masters for layout in master.slide_layouts}
    thema = spec.get("thema", "")
    for nr, entry in enumerate(spec.get("folien", []), 1):
        typ = entry.get("typ")
        if typ == "titel" and entry.get("bild"):
            typ = "titel_bild"
        if typ not in TYPES:
            sys.exit(f"Folie {nr}: unbekannter typ {typ!r}. Erlaubt: {', '.join(TYPES)}")
        layout_name, fields = TYPES[typ]
        slide = prs.slides.add_slide(layouts[layout_name])
        data = dict(entry)
        if "abschnitt" in fields and "abschnitt" not in data and thema:
            data["abschnitt"] = thema
        unknown = set(data) - set(fields) - {"typ", "bild_fuellen", "notizen"}
        if unknown:
            warn(nr, f"Feld(er) ohne Wirkung bei typ {typ}: {', '.join(sorted(unknown))}")
        if typ != "start" and not data.get("titel"):
            warn(nr, "kein titel")
        for field, idx in fields.items():
            ph = placeholder(slide, idx)
            value = data.get(field)
            if ph is None:
                continue
            if value in (None, "", []):
                remove(ph)
                continue
            if field == "bild":
                path = (base / value).resolve() if not Path(value).is_absolute() else Path(value)
                if not path.is_file():
                    sys.exit(f"Folie {nr}: Bild nicht gefunden: {path}")
                add_picture(slide, ph, path, bool(data.get("bild_fuellen", typ in ("titel_bild", "schluss"))))
                continue
            if typ == "text" and field == "punkte" and not data.get("punkte_rechts"):
                # alle vier Werte setzen: nur ph.width schreibt <a:ext cx=… cy="0"/> ohne Position,
                # die Box fällt dann auf Höhe 0 zusammen
                left, top, height = ph.left, ph.top, ph.height
                ph.left, ph.top, ph.width, ph.height = left, top, FULL_WIDTH, height
            count = fill_text(ph, value, spaced=typ == "inhalt")
            limit = ONE_LINE.get(field)
            if limit and isinstance(value, str):
                lines = 2 if typ == "titel" and field in TWO_LINES else 1
                if len(value) > limit * lines:
                    warn(nr, f"{field} hat {len(value)} Zeichen, in {lines} Zeile(n) passen etwa {limit * lines}")
            if field.startswith("punkte"):
                cap = 4 if typ == "inhalt" else 7
                chars = sum(len(t) for _, t in flatten(value))
                wide = typ == "text" and not data.get("punkte_rechts")
                if count > cap or chars > (520 if wide else 240):
                    warn(nr, f"{field}: {count} Zeilen, {chars} Zeichen – wird eng, kürzen oder auf zwei Folien teilen")
            if field.startswith("text") and isinstance(value, (str, list)):
                chars = len(value) if isinstance(value, str) else sum(len(t) for _, t in flatten(value))
                if chars > 330:
                    warn(nr, f"{field}: {chars} Zeichen – wird eng (Richtwert 330)")
        if data.get("notizen"):
            slide.notes_slide.notes_text_frame.text = str(data["notizen"])
    props = prs.core_properties
    props.title = spec.get("titel") or thema
    props.author = spec.get("autor", "")
    return prs


def main() -> None:
    if len(sys.argv) == 2 and sys.argv[1] == "--typen":
        for name, (layout, fields) in TYPES.items():
            if name != "titel_bild":
                print(f"{name:11} {HELP[name]}\n{'':11} Felder: {', '.join(fields) or '–'}   [Layout «{layout}»]")
        return
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(src.read_text(encoding="utf-8"))
    if not spec.get("folien"):
        sys.exit("Im JSON fehlt die Liste «folien».")
    prs = build(spec, src.parent)
    prs.save(out)
    print(f"{out} – {len(prs.slides)} Folien")
    for line in warnings:
        print("Achtung,", line)
    # Prüfung der gespeicherten Datei (Geometrie, Markdown-Reste, Vorlagentext, Sprache der Notizen)
    check = subprocess.run([sys.executable, "-I", str(HERE / "check_pptx.py"), str(out)], capture_output=True, text=True)
    if check.returncode:
        for line in check.stdout.splitlines():
            print("Achtung, Prüfung:", line)
    else:
        print("Prüfung: OK")


if __name__ == "__main__":
    main()

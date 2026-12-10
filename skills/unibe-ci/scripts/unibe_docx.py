#!/usr/bin/env python3
"""Fill a UniBE Word template (letter or report) from a JSON file.

    python3 unibe_docx.py inhalt.json ausgabe.docx

The JSON format is described in ../SKILL.md. Needs python-docx (>=1.1).
"""

import copy
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

HERE = Path(__file__).resolve().parent
TEMPLATES = {
    "brief": HERE.parent / "templates" / "unibe-brief.docx",
    "bericht": HERE.parent / "templates" / "unibe-bericht.docx",
}
# placeholder -> JSON key; list values become one paragraph per line
FIELDS = {
    "DATUM": "datum",
    "BETREFF": "betreff",
    "TITEL": "titel",
    "UNTERTITEL": "untertitel",
    "ABSENDERZEILE": "absenderzeile",
    "EMPFAENGER": "empfaenger",
    "EINHEIT_OBEN": "einheit_oben",
    "EINHEIT": "einheit",
    "ABSENDER_ADRESSE": "absender_adresse",
    "KONTAKT": "kontakt",
}
BOLD = re.compile(r"\*\*(.+?)\*\*")


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def set_text(p, text):
    """Replace a placeholder paragraph's text, keeping the first run's format."""
    runs = p.findall(qn("w:r"))
    keep = next((r for r in runs if r.find(qn("w:t")) is not None), None)
    for r in runs:
        if r is not keep:
            p.remove(r)
    if keep is None:
        return
    keep.find(qn("w:t")).text = text
    keep.find(qn("w:t")).set(qn("xml:space"), "preserve")


def fill_placeholder(root, name, value):
    """Fill every {{NAME}} run (body, text boxes, VML copies).

    A placeholder alone in its paragraph becomes one paragraph per line;
    one that shares its paragraph with text-box anchors (DATUM, TITEL)
    stays a single line.
    """
    lines = value if isinstance(value, list) else [value or ""]
    lines = [str(x) for x in lines] or [""]
    marker = "{{%s}}" % name
    for t in [t for t in root.iter(qn("w:t")) if t.text == marker]:
        p = t.getparent()
        while p.tag != qn("w:p"):
            p = p.getparent()
        if ptext(p) != marker:
            t.text = " ".join(lines)
            t.set(qn("xml:space"), "preserve")
            continue
        set_text(p, lines[0])
        anchor = p
        for line in lines[1:]:
            clone = copy.deepcopy(p)
            set_text(clone, line)
            anchor.addnext(clone)
            anchor = clone


def add_runs(par, text, bold=False):
    """Add text with **bold** spans to a python-docx paragraph."""
    pos = 0
    for m in BOLD.finditer(text):
        if m.start() > pos:
            par.add_run(text[pos:m.start()]).bold = bold or None
        par.add_run(m.group(1)).bold = True
        pos = m.end()
    if pos < len(text):
        par.add_run(text[pos:]).bold = bold or None


def style_or(doc, name, fallback):
    names = {s.name for s in doc.styles}
    return doc.styles[name] if name in names else doc.styles[fallback]


def set_cell_borders(cell, top=None, bottom=None):
    tcpr = cell._tc.get_or_add_tcPr()
    borders = tcpr.makeelement(qn("w:tcBorders"), {})
    for edge, val in (("top", top), ("bottom", bottom)):
        if val:
            el = borders.makeelement(qn(f"w:{edge}"), {qn("w:val"): "single", qn("w:sz"): str(val), qn("w:color"): "000000"})
            borders.append(el)
    tcpr.append(borders)


def write_blocks(doc, anchor, blocks, kind):
    """Insert content blocks before the {{TEXT}} paragraph, then drop it."""
    grund = style_or(doc, "UB_Grundtext", "Normal")
    h1 = style_or(doc, "UB_Titel 1", "UB_Grundtext")
    h2 = style_or(doc, "UB_Titel 2", "UB_Grundtext")
    body = anchor._p.getparent()

    def para(style=grund):
        return anchor.insert_paragraph_before(style=style)

    for block in blocks:
        if isinstance(block, str):
            add_runs(para(), block)
        elif "titel1" in block:
            p = para(h1)
            add_runs(p, block["titel1"], bold=(h1.name == grund.name))
        elif "titel2" in block:
            p = para(h2)
            add_runs(p, block["titel2"], bold=(h2.name == grund.name))
        elif "liste" in block:
            for item in block["liste"]:
                p = para()
                p.paragraph_format.left_indent = Pt(14)
                p.paragraph_format.first_line_indent = Pt(-14)
                add_runs(p, "–\t" + item)
                p.paragraph_format.tab_stops.add_tab_stop(Pt(14))
        elif "tabelle" in block:
            rows = block["tabelle"]
            ncols = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=ncols)
            for i, row in enumerate(rows):
                for j in range(ncols):
                    cell = table.cell(i, j)
                    cp = cell.paragraphs[0]
                    cp.style = grund
                    val = str(row[j]) if j < len(row) else ""
                    add_runs(cp, val, bold=(i == 0 and block.get("kopfzeile", True)))
                    if j == ncols - 1 and j > 0 and block.get("rechtsbuendig_letzte", True):
                        cp.alignment = 2
                    if i == 0 and block.get("kopfzeile", True):
                        set_cell_borders(cell, bottom=6)
                    if i == len(rows) - 1 and block.get("summenzeile", False):
                        set_cell_borders(cell, top=6)
                        for r in cp.runs:
                            r.bold = True
            body.remove(table._tbl)
            anchor._p.addprevious(table._tbl)
            para()  # spacing after the table
        elif "seitenumbruch" in block:
            para().add_run().add_break(WD_BREAK.PAGE)
        elif "unterschrift" in block:
            people = block["unterschrift"]
            for _ in range(3):
                para()
            table = doc.add_table(rows=len(people[0]), cols=len(people))
            for j, person in enumerate(people):
                for i, line in enumerate(person):
                    cp = table.cell(i, j).paragraphs[0]
                    cp.style = grund
                    add_runs(cp, line)
            body.remove(table._tbl)
            anchor._p.addprevious(table._tbl)
        else:
            raise SystemExit(f"unbekannter Block: {block!r}")
    body.remove(anchor._p)


def main(src, out):
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    kind = data.get("vorlage", "brief")
    if kind not in TEMPLATES:
        raise SystemExit(f"vorlage muss 'brief' oder 'bericht' sein, nicht {kind!r}")
    doc = Document(TEMPLATES[kind])
    root = doc.element.body
    for name, key in FIELDS.items():
        fill_placeholder(root, name, data.get(key, ""))
    anchor = next(p for p in doc.paragraphs if p.text == "{{TEXT}}")
    blocks = list(data.get("text", []))
    if kind == "brief":
        if data.get("anrede"):
            blocks = ["", data["anrede"], ""] + blocks
        if data.get("gruss"):
            blocks += ["", data["gruss"]]
        if data.get("unterschrift"):
            blocks.append({"unterschrift": data["unterschrift"]})
    write_blocks(doc, anchor, blocks, kind)

    cp = doc.core_properties
    cp.title = data.get("betreff") or data.get("titel") or ""
    cp.author = cp.last_modified_by = data.get("autor", "")
    left = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", doc.element.xml)))
    if left:
        print("Achtung, nicht gefüllt:", ", ".join(left), file=sys.stderr)
    doc.save(out)
    print(f"geschrieben: {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])

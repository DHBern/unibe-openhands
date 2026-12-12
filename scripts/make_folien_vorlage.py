#!/usr/bin/env python3
"""Aus der offiziellen UniBE-PowerPoint-Vorlage (.potx) die Vorlage des Skills unibe-folien bauen.

    python3 scripts/make_folien_vorlage.py UniBe_Vorlage_PP_unirot_02112018.potx

Entfernt die Beispielfolien und den Master «Guidelines» (samt seinen grossen Bildern); Layouts,
Logo, Schriften und Farben bleiben unverändert. Braucht python-pptx. Die .potx selbst liegt nicht
im Repo: sie stammt von der Abteilung Kommunikation & Marketing der Universität Bern.
"""
import io
import sys
import zipfile
from pathlib import Path

from pptx import Presentation

OUT = Path(__file__).resolve().parent.parent / "skills/unibe-folien/templates/unibe-folien.pptx"


def as_pptx(potx: Path) -> io.BytesIO:
    buf = io.BytesIO()
    with zipfile.ZipFile(potx) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(b"presentationml.template.main+xml", b"presentationml.presentation.main+xml")
            zout.writestr(item, data)
    buf.seek(0)
    return buf


def main() -> None:
    prs = Presentation(as_pptx(Path(sys.argv[1])))
    ids = prs.slides._sldIdLst
    for sld in list(ids):
        prs.part.drop_rel(sld.rId)
        ids.remove(sld)
    masters = prs.slide_masters._sldMasterIdLst
    for entry, master in zip(list(masters), list(prs.slide_masters)):
        if any(layout.name.startswith(("Guildlines", "Guidlines")) for layout in master.slide_layouts):
            prs.part.drop_rel(entry.rId)
            masters.remove(entry)
    prs.core_properties.title = ""
    prs.core_properties.author = ""
    prs.save(OUT)
    print(OUT, OUT.stat().st_size, "Bytes;", [layout.name for m in Presentation(OUT).slide_masters for layout in m.slide_layouts])


if __name__ == "__main__":
    main()

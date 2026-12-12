#!/usr/bin/env python3
"""Skills für den Katalog packen: skills/<name>.zip und skills/index.json.

    python3 scripts/build_skills.py

Jeder Ordner skills/<name>/ mit einer SKILL.md wird zu skills/<name>.zip
(feste Zeitstempel und Reihenfolge: gleicher Inhalt, gleiche Prüfsumme).
index.json ist der Katalog, den `unibe-openhands skill install` liest:
Name, Beschreibung, Fassung (Datum, an dem sich das Zip zuletzt geändert hat), Zip, SHA-256.
Nach jeder Änderung an einem Skill ausführen und Zip + index.json mit committen.

skills/standard.json nennt die Skills, die UniBE OpenHands bei der Einrichtung und bei jedem
Start von selbst einspielt und nachführt (`"standard": true` im Katalog). Alle anderen
installiert man einzeln, im Gespräch («installiere den Skill …») oder im Terminal.

Programme (Erweiterungen wie live-notes, `unibe-openhands addon install`) stehen in derselben
index.json unter `programs`. Ihr Zip wird nicht hier gebaut, sondern im Repo des Programms
(live-notes: scripts/build_dist.py) und mit einer Beschreibung addons/<name>.json hierher gelegt:
{"name", "version", "zip", "platform", "description"}. Prüfsumme und Grösse rechnet dieses Skript.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ADDONS = ROOT / "addons"
SKIP = {".DS_Store", "__pycache__"}


def frontmatter(md: Path) -> dict:
    m = re.match(r"^---\n(.*?)\n---", md.read_text(), re.S)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        k, _, v = line.partition(":")
        if v:
            out[k.strip()] = v.strip().strip("\"'")
    return out


def previous() -> dict:
    try:
        return {e["name"]: e for e in json.loads((SKILLS / "index.json").read_text())["skills"]}
    except (OSError, ValueError, KeyError):
        return {}


def pack(d: Path) -> Path:
    out = SKILLS / f"{d.name}.zip"
    files = sorted(p for p in d.rglob("*") if p.is_file() and not SKIP & set(p.parts))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo(str(p.relative_to(SKILLS)), date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = (0o755 if p.stat().st_mode & 0o111 else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    return out


def main() -> None:
    entries, old = [], previous()
    standard = set(json.loads((SKILLS / "standard.json").read_text()))
    for d in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        fm = frontmatter(d / "SKILL.md")
        if fm.get("name") != d.name:
            raise SystemExit(f"{d}: Ordnername und name: in SKILL.md stimmen nicht überein")
        z = pack(d)
        digest = hashlib.sha256(z.read_bytes()).hexdigest()
        prev = old.get(d.name, {})
        entries.append({
            "name": d.name,
            "description": fm.get("description", ""),
            "version": prev["version"] if prev.get("sha256") == digest else date.today().isoformat(),
            "zip": z.name,
            "sha256": digest,
            "size": z.stat().st_size,
            "standard": d.name in standard,
        })
        print(f"{z.relative_to(ROOT)}  {entries[-1]['sha256'][:12]}  {entries[-1]['size']} B")
    unknown = standard - {e["name"] for e in entries}
    if unknown:
        raise SystemExit(f"skills/standard.json nennt Skills, die es nicht gibt: {sorted(unknown)}")
    programs = []
    for meta in sorted(ADDONS.glob("*.json")) if ADDONS.is_dir() else []:
        m = json.loads(meta.read_text())
        if m.get("name") != meta.stem:
            raise SystemExit(f"{meta}: Dateiname und name stimmen nicht überein")
        z = ADDONS / m["zip"]
        programs.append({
            "name": m["name"],
            "kind": "Programm",
            "description": m.get("description", ""),
            "version": m["version"],
            "platform": m.get("platform", ""),
            "zip": f"../addons/{z.name}",  # relativ zu skills/index.json
            "sha256": hashlib.sha256(z.read_bytes()).hexdigest(),
            "size": z.stat().st_size,
        })
        print(f"{z.relative_to(ROOT)}  {programs[-1]['sha256'][:12]}  {programs[-1]['size']} B")
    (SKILLS / "index.json").write_text(
        json.dumps({"skills": entries, "programs": programs}, ensure_ascii=False, indent=2) + "\n")
    render(entries)
    render_programs(programs)


def cell(s: str) -> str:
    return " ".join(s.split()).replace("|", "\\|")


def block(page: str, name: str, table: str) -> str:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    a, b = page.index(start), page.index(end) + len(end)
    return page[:a] + f"{start}\n{table}\n{end}" + page[b:]


def render(entries: list[dict]) -> None:
    """Tabelle in README.md zwischen <!-- skills:start --> und <!-- skills:end --> setzen."""
    rows = "\n".join(
        f'| **{e["name"]}**<br>Stand {e["version"]} | {cell(e["description"])} | '
        f'{"von selbst dabei" if e.get("standard") else "im Gespräch: «Installiere den Skill " + e["name"] + "»"}'
        f'<br>[{e["zip"]}](skills/{e["zip"]}) ({e["size"] // 1024} KB) |'
        for e in entries)
    page = ROOT / "README.md"
    page.write_text(block(page.read_text(), "skills",
                          "| Skill | Was er kann | Installieren |\n|---|---|---|\n" + rows))


def render_programs(programs: list[dict]) -> None:
    """Tabelle in README.md zwischen <!-- programs:start --> und <!-- programs:end --> setzen."""
    rows = "\n".join(
        f'| **{p["name"]}**<br>Fassung {p["version"]} | {cell(p["description"])}<br>{p["platform"]} | '
        f'`unibe-openhands addon install {p["name"]}`<br>[{p["zip"].rsplit("/", 1)[-1]}](addons/{p["zip"].rsplit("/", 1)[-1]}) '
        f'({p["size"] / 1e6:.1f} MB), SHA-256 `{p["sha256"][:12]}…` |'
        for p in programs)
    page = ROOT / "README.md"
    page.write_text(block(page.read_text(), "programs",
                          "| Programm | Was es kann | Installieren |\n|---|---|---|\n" + rows))


if __name__ == "__main__":
    main()

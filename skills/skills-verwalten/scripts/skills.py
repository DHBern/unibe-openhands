#!/usr/bin/env python3
"""Skills für UniBE OpenHands: nicht Teil des Pakets, sondern einzeln geladen.

    skills.py list   SKILLS_HOME           installierte Skills und Katalog
    skills.py install SKILLS_HOME QUELLE   Name aus dem Katalog, .zip-Datei/-URL oder Ordner
    skills.py remove SKILLS_HOME NAME
    skills.py standard SKILLS_HOME         Standard-Skills des Katalogs einspielen und nachführen

Der Katalog ist `skills/index.json` auf der Website (config/stack.json,
`skills_catalog`): je Skill Name, Beschreibung, Fassung, Zip und SHA-256.
Installiert wird nach SKILLS_HOME/<name>; im Container ist das
~/.openhands/skills, und OpenHands liest es bei jedem Gesprächsstart.
Ein Neustart ist nicht nötig.

`standard` (bei setup und update): spielt jeden Skill ein, den der Katalog als Standard
markiert und der hier noch nie angeboten wurde, und führt Skills nach, die aus dem Katalog
stammen und dort eine neue Fassung haben. Wer einen Standard-Skill entfernt, bekommt ihn
nicht wieder. Gemerkt wird das in SKILLS_HOME/.katalog.json.

Die Datei läuft auch allein, ohne config/stack.json: der Skill «skills-verwalten» im
öffentlichen Repo trägt eine Kopie (scripts/skills.py), damit man Skills im Gespräch
installieren kann. Änderungen hier dorthin kopieren.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import urllib.request
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "skills_catalog": "https://raw.githubusercontent.com/DHBern/unibe-openhands/main/skills/index.json",
    "skills_page": "https://github.com/DHBern/unibe-openhands#skills",
}
try:
    CONFIG = DEFAULTS | json.loads((ROOT / "config" / "stack.json").read_text())
    CATALOG_ONLY = False
except (OSError, ValueError):
    # allein, als Teil des Skills «skills-verwalten»: dort ruft ein Modell das Skript auf,
    # also nur Namen aus dem Katalog, keine Zip-Dateien, Adressen oder Ordner
    CONFIG = DEFAULTS
    CATALOG_ONLY = True
STATE = ".katalog.json"
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
MAX_ZIP = 20 * 1024 * 1024


def fetch(url: str) -> bytes:
    if "://" not in url:
        return Path(url).expanduser().read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": "unibe-openhands"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(MAX_ZIP + 1)
    if len(data) > MAX_ZIP:
        raise SystemExit(f"{url}: grösser als {MAX_ZIP // 1024 // 1024} MB")
    return data


CATALOG = os.environ.get("UNIBE_OPENHANDS_SKILLS_CATALOG") or CONFIG["skills_catalog"]


def catalog() -> dict:
    url = CATALOG
    try:
        return json.loads(fetch(url))
    except OSError as e:
        raise SystemExit(f"Katalog nicht erreichbar ({url}): {e}")


def frontmatter_name(skill_md: Path) -> str | None:
    text = skill_md.read_text(errors="replace")
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return None
    n = re.search(r"^name:\s*['\"]?([^'\"\n]+)", m.group(1), re.M)
    return n.group(1).strip() if n else None


def check_dir(d: Path) -> str:
    md = d / "SKILL.md"
    if not md.is_file():
        raise SystemExit(f"{d}: keine SKILL.md")
    name = frontmatter_name(md)
    if not name or not NAME.match(name):
        raise SystemExit(f"{md}: ungültiger oder fehlender Name im Kopf ({name!r})")
    for p in d.rglob("*"):
        if p.is_symlink():
            raise SystemExit(f"{p}: symbolische Links sind nicht erlaubt")
    return name


def unpack(data: bytes, into: Path) -> Path:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            parts = Path(info.filename).parts
            if info.filename.startswith("/") or ".." in parts:
                raise SystemExit(f"Zip enthält einen unsicheren Pfad: {info.filename}")
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise SystemExit(f"Zip enthält einen symbolischen Link: {info.filename}")
        z.extractall(into)
    tops = [p for p in into.iterdir() if not p.name.startswith(("__MACOSX", "."))]
    return tops[0] if len(tops) == 1 and tops[0].is_dir() else into


def place(src: Path, home: Path, expect: str | None = None) -> str:
    name = check_dir(src)
    if expect and name != expect:
        raise SystemExit(f"Zip enthält den Skill {name!r}, erwartet war {expect!r}")
    home.mkdir(parents=True, exist_ok=True)
    target = home / name
    tmp = home / f".{name}.neu"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "__MACOSX"))
    if target.exists():
        shutil.rmtree(target)
    tmp.rename(target)
    return name


def installed(home: Path) -> dict[str, Path]:
    if not home.is_dir():
        return {}
    return {p.name: p for p in sorted(home.iterdir())
            if p.is_dir() and not p.name.startswith(".") and (p / "SKILL.md").is_file()}


def load_state(home: Path) -> dict:
    try:
        state = json.loads((home / STATE).read_text())
    except (OSError, ValueError):
        state = {}
    return {"angeboten": list(state.get("angeboten", [])), "fassung": dict(state.get("fassung", {}))}


def save_state(home: Path, state: dict) -> None:
    home.mkdir(parents=True, exist_ok=True)
    (home / STATE).write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n")


def from_catalog(home: Path, entry: dict) -> str:
    url = urllib.request.urljoin(CATALOG, entry["zip"]) if "://" in CATALOG else str(Path(CATALOG).parent / entry["zip"])
    data = fetch(url)
    digest = hashlib.sha256(data).hexdigest()
    if digest != entry["sha256"]:
        raise SystemExit(f"Prüfsumme stimmt nicht ({url}): {digest} statt {entry['sha256']}")
    with tempfile.TemporaryDirectory() as t:
        name = place(unpack(data, Path(t)), home, expect=entry["name"])
    state = load_state(home)
    state["fassung"][name] = entry["sha256"]
    if name not in state["angeboten"]:
        state["angeboten"].append(name)
    save_state(home, state)
    return name


def cmd_standard(home: Path) -> None:
    try:
        entries = catalog().get("skills", [])
    except SystemExit as e:
        print(f"Skills nicht nachgeführt: {e}")
        return
    state, have, done = load_state(home), installed(home), []
    for entry in entries:
        name = entry["name"]
        new = entry.get("standard") and name not in state["angeboten"]
        stale = name in have and name in state["fassung"] and state["fassung"][name] != entry["sha256"]
        if new and name in have and name not in state["fassung"]:
            # von Hand installiert, bevor es Standard-Skills gab: so lassen, nur vormerken
            state["angeboten"].append(name)
            save_state(home, state)
            continue
        if not (new or stale):
            continue
        try:
            from_catalog(home, entry)
            done.append(f"{name} ({'neu' if name not in have else 'nachgeführt'})")
        except (SystemExit, OSError, zipfile.BadZipFile) as e:
            print(f"Skill {name} nicht eingespielt: {e}")
        state = load_state(home)
    print("Skills: " + (", ".join(done) if done else "auf dem Stand"))


def cmd_list(home: Path) -> None:
    have = installed(home)
    print("Installiert:" if have else "Installiert: keine")
    for n in have:
        print(f"  {n}")
    try:
        cat = catalog()
    except SystemExit as e:
        print(e)
        return
    print(f"Verfügbar ({CONFIG['skills_page']}):")
    for s in cat.get("skills", []):
        mark = "installiert" if s["name"] in have else "nicht installiert"
        print(f"  {s['name']} {s.get('version', '')} – {s.get('description', '')[:90]}  [{mark}]")


def cmd_install(home: Path, source: str) -> None:
    if CATALOG_ONLY and not NAME.match(source):
        raise SystemExit("Hier lassen sich nur Skills aus dem Katalog installieren (Name, keine Datei oder Adresse).")
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        if Path(source).expanduser().is_dir():
            name = place(Path(source).expanduser(), home)
        elif source.endswith(".zip"):
            data = fetch(source) if "://" in source else Path(source).expanduser().read_bytes()
            name = place(unpack(data, tmp), home)
        else:
            entry = next((s for s in catalog().get("skills", []) if s["name"] == source), None)
            if not entry:
                raise SystemExit(f"{source!r} steht nicht im Katalog – unibe-openhands skill list")
            name = from_catalog(home, entry)
    print(f"installiert: {name} → {home / name}")
    print("Der Skill steht in jedem neuen Gespräch bereit.")


def cmd_remove(home: Path, name: str) -> None:
    if not NAME.match(name) or not (home / name / "SKILL.md").is_file():
        raise SystemExit(f"{name!r} ist nicht installiert")
    shutil.rmtree(home / name)
    state = load_state(home)
    state["fassung"].pop(name, None)
    if name not in state["angeboten"]:
        state["angeboten"].append(name)  # entfernt heisst: nicht wieder von selbst einspielen
    save_state(home, state)
    print(f"entfernt: {name}")


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, home = sys.argv[1], Path(sys.argv[2])
    if cmd == "list":
        cmd_list(home)
    elif cmd == "standard":
        cmd_standard(home)
    elif cmd == "install" and len(sys.argv) == 4:
        cmd_install(home, sys.argv[3])
    elif cmd == "remove" and len(sys.argv) == 4:
        cmd_remove(home, sys.argv[3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

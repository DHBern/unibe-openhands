#!/usr/bin/env bash
# UniBE OpenHands unter Linux einrichten.
#
#   curl -fsSLO https://raw.githubusercontent.com/DHBern/unibe-openhands/main/install.sh
#   bash install.sh
#
# Lädt die Laufzeitdateien des neuesten Releases, prüft ihre Prüfsumme und startet
# die Einrichtung. Braucht Docker Engine mit Compose-Plugin, python3, curl und tar;
# kein sudo. Optionen:
#   --version X.Y.Z   ein bestimmtes Release statt des neuesten
#   --stack DATEI     ein schon geladenes unibe-openhands-stack-X.Y.Z.tgz verwenden
#   alles Weitere geht an `unibe-openhands setup` (z. B. --projects=ORDNER, --yes)
set -euo pipefail

REPO="DHBern/unibe-openhands"
VERSION="" STACK="" PASS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:?--version braucht eine Nummer}"; shift 2 ;;
    --stack)   STACK="${2:?--stack braucht eine Datei}"; shift 2 ;;
    *)         PASS+=("$1"); shift ;;
  esac
done

say() { printf '%s\n' "$*"; }
die() { printf '✗ %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = Linux ] || die "Dieses Skript ist für Linux. Für macOS und Windows gibt es Installer: https://github.com/$REPO/releases"
[ "$(id -u)" != 0 ] || die "Bitte nicht als root ausführen: Einstellungen und Gespräche gehören in dein Benutzerkonto."
for tool in curl tar python3 docker; do
  command -v "$tool" >/dev/null || die "$tool fehlt. Docker: https://docs.docker.com/engine/install/ – der Rest über die Paketverwaltung."
done
sha256() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

if [ -n "$STACK" ]; then
  [ -f "$STACK" ] || die "Datei nicht gefunden: $STACK"
  cp "$STACK" "$WORK/"
  FILE="$(basename "$STACK")"
else
  if [ -z "$VERSION" ]; then
    # die Weiterleitung von /releases/latest nennt den Tag; so braucht es keine API und kein jq
    tag="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$REPO/releases/latest" | sed -n 's#.*/tag/##p')"
    [ -n "$tag" ] || die "Kein Release gefunden unter https://github.com/$REPO/releases"
    VERSION="${tag#v}"
  fi
  FILE="unibe-openhands-stack-$VERSION.tgz"
  base="https://github.com/$REPO/releases/download/v$VERSION"
  say "Lade UniBE OpenHands $VERSION …"
  curl -fsSL -o "$WORK/$FILE" "$base/$FILE" || die "Download fehlgeschlagen: $base/$FILE"
  curl -fsSL -o "$WORK/SHA256SUMS" "$base/SHA256SUMS" || die "Download fehlgeschlagen: $base/SHA256SUMS"
  want="$(awk -v f="$FILE" '$2 == f {print $1}' "$WORK/SHA256SUMS")"
  have="$(sha256 "$WORK/$FILE")"
  [ -n "$want" ] && [ "$want" = "$have" ] || die "Prüfsumme stimmt nicht für $FILE ($have statt ${want:-?})"
  say "  ✓ Prüfsumme stimmt"
fi

tar -xzf "$WORK/$FILE" -C "$WORK"
ROOT="$(find "$WORK" -mindepth 1 -maxdepth 1 -type d -name 'unibe-openhands-stack-*' | head -1)"
[ -x "$ROOT/bin/unibe-openhands" ] || die "Im Archiv fehlt bin/unibe-openhands"

"$ROOT/bin/unibe-openhands" setup ${PASS[@]+"${PASS[@]}"}
say ""
say "Öffnen:        ~/.local/bin/unibe-openhands open"
say "Stoppen:       ~/.local/bin/unibe-openhands down    Starten: … up"
say "Diagnose:      ~/.local/bin/unibe-openhands doctor"
say "Deinstallieren: ~/.local/bin/unibe-openhands uninstall"

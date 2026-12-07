#!/bin/bash
# usage: UBX_...env... work/font/shots.sh ROM OUTDIR   (fresh save every run; see shots.lua for env)
set -e
ROM=$1; OUT=$2; mkdir -p "$OUT"; TMP=$(mktemp -d); cp "$ROM" "$TMP/rom.gba"
UBX_OUT="$OUT" "${MGBA:-$HOME/dev/tools/mgba/build/mgba-headless}" -l 0 --script "$(dirname "$0")/shots.lua" "$TMP/rom.gba" >/dev/null
rm -rf "$TMP"

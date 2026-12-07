#!/bin/bash
# usage: local_build/bridge_check/run.sh ROM OUTDIR [frames] [right-presses on character select]
# needs mgba-headless built from mgba master with mgba-headless.patch (MGBA env var, default ~/dev/tools/mgba/build/mgba-headless)
set -e
ROM=$1; OUT=$2; mkdir -p "$OUT"; rm -f "$OUT"/*.png "$OUT"/log.tsv "$OUT"/overflow.tsv "$OUT"/verdict.txt
TMP=$(mktemp -d); cp "$ROM" "$TMP/rom.gba"   # fresh, empty save every run
UBX_OUT="$OUT" UBX_FRAMES=${3:-20000} UBX_RIGHTS=${4:-0} "${MGBA:-$HOME/dev/tools/mgba/build/mgba-headless}" -l 0 \
  --script "$(dirname "$0")/drive.lua" "$TMP/rom.gba"
rm -rf "$TMP"; echo "$(basename "$ROM"): $(cat "$OUT/verdict.txt")"

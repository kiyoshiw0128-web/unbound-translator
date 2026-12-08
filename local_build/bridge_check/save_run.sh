#!/bin/bash
# usage: local_build/bridge_check/save_run.sh ROM SAV OUTDIR FRAMES [PLANFILE]
# Boots ROM with a copy of SAV (Delta/flash .sav; the original is never written), Continue from the title, then holds the
# keys in PLANFILE ("start end key" per line, keys A B S U D L R). OUTDIR/run.tsv logs map/position changes, every
# applymovement with its movement bytes, and a heartbeat every 100 frames; a frozen game stops the heartbeat and the run
# is killed after 200 s with "KILLED" as the last line. Needs mgba-headless built with mgba-headless.patch (UBX_LOAD_SAVE).
# Example (Bellin Town Sandslash event, .audit/unbound-ja-freeze2.tsv): local_build/bridge_check/sandslash_plan.txt
mkdir -p "$3"; rm -f "$3"/*; T=$(mktemp -d); cp "$1" "$T/rom.gba"; cp "$2" "$T/rom.sav"
UBX_LOAD_SAVE=1 UBX_OUT="$3" UBX_FRAMES=$4 UBX_PLAN="$5" perl -e 'alarm 200; exec @ARGV' \
  "${MGBA:-$HOME/dev/tools/mgba/build/mgba-headless}" -l 0 --script "$(dirname "$0")/save_drive.lua" "$T/rom.gba" >/dev/null 2>&1 \
  || echo "KILLED (wall clock, no END)" >> "$3/run.tsv"
rm -rf "$T"; tail -1 "$3/run.tsv"

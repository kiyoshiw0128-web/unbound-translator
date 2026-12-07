#!/bin/bash
# Stage C wrapper:  work/gym6/build.sh --dry-run   |   work/gym6/build.sh   -> out/unbound-ja-gym6.gba
# = 2,403 inventory + all gym3 answers (+ PokeAPI prefill) + all work/gym6/filled answers. See work/gym3/build.py --help.
# Then local_build/post_build_reverts.py puts English back where an inventory translation breaks the game: the default
# player names (8-byte name field; crashed the prologue bridge scene), the in-game trade OT names (7-byte field) and a
# false pointer inside sound data (.audit/unbound-ja-bridge-crash.tsv).
# check_capacity.py then fails the build if any string the game copies into a fixed RAM buffer is too long
# (work/gym3/ram_copy_capacity.json), and the bridge check fails on any string copy past a watched buffer.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=out/unbound-ja-gym6.gba
GYM=gym6 .venv/bin/python work/gym3/build.py --sets gym3,gym6 --out "$OUT" "$@"
for a in "$@"; do [ "$a" = "--dry-run" ] && exit 0; done
.venv/bin/python local_build/post_build_reverts.py "$OUT" "$OUT"
.venv/bin/python local_build/overflow_audit/check_capacity.py "$OUT"
for g in 0 1; do
  local_build/bridge_check/run.sh "$OUT" "/tmp/bridge_gym6_$g" 20000 "$g"
  grep -q "^PASS" "/tmp/bridge_gym6_$g/verdict.txt" || { echo "bridge check FAILED (gender $g)"; exit 1; }
done
md5 "$OUT"

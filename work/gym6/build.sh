#!/bin/bash
# Stage C wrapper:  work/gym6/build.sh --dry-run   |   work/gym6/build.sh   -> out/unbound-ja-gym6.gba
# = 2,403 inventory + all gym3 answers (+ PokeAPI prefill) + all work/gym6/filled answers. See work/gym3/build.py --help.
# Then restores the two default player names (Francis/Fresia) to English: their Japanese text overflows the 8-byte
# name field into the gender byte and crashes the prologue bridge scene (.audit/unbound-ja-bridge-crash.tsv).
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=out/unbound-ja-gym6.gba
GYM=gym6 .venv/bin/python work/gym3/build.py --sets gym3,gym6 --out "$OUT" "$@"
for a in "$@"; do [ "$a" = "--dry-run" ] && exit 0; done
.venv/bin/python local_build/fix_default_player_names.py "$OUT" "$OUT"
for g in 0 1; do
  local_build/bridge_check/run.sh "$OUT" "/tmp/bridge_gym6_$g" 20000 "$g"
  grep -q "^PASS" "/tmp/bridge_gym6_$g/verdict.txt" || { echo "bridge check FAILED (gender $g)"; exit 1; }
done
md5 "$OUT"

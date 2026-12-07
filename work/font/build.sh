#!/bin/bash
# Full build of the single-byte kana ROM:  work/font/build.sh --dry-run   |   work/font/build.sh   -> out/unbound-ja-font.gba
# = 2,403 inventory (re-encoded from their Japanese text) + gym3 + gym6 answers (work/gym3/build.py, GYM=gym6)
#   -> local_build/post_build_reverts.py   (English back only where a string would overflow its RAM buffer)
#   -> local_build/font/font_patch.py      (kana glyphs + widths in 5 fonts, accent look-alikes, keyboard key)
#   -> local_build/font/compare_roms.py    (every string decodes to the same text as out/unbound-ja-gym6.gba)
#   -> local_build/overflow_audit/check_capacity.py, then the bridge check for both genders.
# out/unbound-ja-gym6.gba (two-page kana, md5 7e28d591...) is the reference and is never written.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=out/unbound-ja-font.gba
REF=out/unbound-ja-gym6.gba
PY=.venv/bin/python
[ "$(md5 -q "$REF")" = 7e28d591a018add5eebd8c61beb12af3 ] || { echo "$REF is not the recorded gym6 ROM"; exit 1; }
GYM=gym6 $PY work/gym3/build.py --sets gym3,gym6 --out "$OUT" "$@"
for a in "$@"; do [ "$a" = "--dry-run" ] && exit 0; done
$PY local_build/post_build_reverts.py "$OUT" "$OUT"
$PY local_build/font/font_patch.py "$OUT" "$OUT"
$PY local_build/font/compare_roms.py "$REF" "$OUT"
$PY local_build/overflow_audit/check_capacity.py "$OUT"
for g in 0 1; do
  local_build/bridge_check/run.sh "$OUT" "/tmp/bridge_font_$g" 20000 "$g"
  grep -q "^PASS" "/tmp/bridge_font_$g/verdict.txt" || { echo "bridge check FAILED (gender $g)"; exit 1; }
done
md5 "$OUT"

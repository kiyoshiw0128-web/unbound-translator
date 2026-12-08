#!/bin/bash
# Full build of the single-byte kana ROM:  work/font/build.sh --dry-run   |   work/font/build.sh   -> out/unbound-ja-font.gba
# = 2,403 inventory (re-encoded from their Japanese text) + the answers of every round in SETS (default gym3,gym6; work/gym3/build.py)
#   SETS=gym3,gym6,gym8 work/font/build.sh   adds work/gym8/filled/ (a round with no answers adds nothing: same bytes as the default build)
#   OUT=... overrides the output path, BRIDGE_DIR=... the bridge check scratch dir (default /tmp/bridge_font), GYM=... the scratch round
#   -> local_build/post_build_reverts.py   (English back only where a string would overflow its RAM buffer)
#   -> local_build/font/font_patch.py      (kana glyphs + widths in 5 fonts, keyboard key)
#   -> local_build/font/dexnav_patch.py    (kana tiles + lookup for the DexNav HUD sprite font)
#   -> local_build/font/compare_roms.py    (every string decodes to the same text as out/unbound-ja-gym6.gba)
#   -> local_build/font/check_post_build.py (the three post-build steps wrote only their own bytes)
#   -> local_build/check_pointer_words.py  (every rewritten pointer word is a script operand, literal pool or table word)
#   -> local_build/overflow_audit/check_capacity.py, then the bridge check for both genders.
# out/unbound-ja-gym6.gba (two-page kana, md5 7e28d591...) is the reference and is never written.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=${OUT:-out/unbound-ja-font.gba}
SETS=${SETS:-gym3,gym6}
BRIDGE_DIR=${BRIDGE_DIR:-/tmp/bridge_font}
last=${SETS##*,}
GYM=${GYM:-${last%%/*}}
REF=out/unbound-ja-gym6.gba
PY=.venv/bin/python
[ "$(md5 -q "$REF")" = 7e28d591a018add5eebd8c61beb12af3 ] || { echo "$REF is not the recorded gym6 ROM"; exit 1; }
GYM=$GYM $PY work/gym3/build.py --sets "$SETS" --out "$OUT" "$@"
for a in "$@"; do [ "$a" = "--dry-run" ] && exit 0; done
$PY local_build/post_build_reverts.py "$OUT" "$OUT"
$PY local_build/font/font_patch.py "$OUT" "$OUT"
$PY local_build/font/dexnav_patch.py "$OUT" "$OUT"
$PY local_build/font/compare_roms.py "$REF" "$OUT"
$PY local_build/font/check_post_build.py "work/$GYM/build/candidate.gba" "$OUT"
$PY local_build/check_pointer_words.py "$OUT" "work/$GYM/build/map.json"
$PY local_build/overflow_audit/check_capacity.py "$OUT"
for g in 0 1; do
  local_build/bridge_check/run.sh "$OUT" "${BRIDGE_DIR}_$g" 20000 "$g"
  grep -q "^PASS" "${BRIDGE_DIR}_$g/verdict.txt" || { echo "bridge check FAILED (gender $g)"; exit 1; }
done
md5 "$OUT"

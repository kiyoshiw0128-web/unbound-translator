#!/bin/bash
# Stage A proofs for round gym8 -> work/gym8/proof/proof.log (run: work/gym8/prove.sh | tee work/gym8/proof/proof.log)
#  1. checker: 3 good samples exit 0, 3 broken exit 1
#  2. work/font/build.sh with SETS=gym3,gym6,gym8 and no gym8 answers -> md5 must equal dbbdc63df792467d94ea9c406ca6b0a5
#     (the recorded out/unbound-ja-font.gba); full chain: injector, post_build_reverts, font_patch, compare_roms, check_capacity, bridge x2
#  3. same with SETS=gym3,gym6,gym8/selftest (3 sample answers) -> chain must pass; the ROM differs from (2) only in the new slots
# Never writes out/unbound-ja-font.gba. Needs ~8 min.
set -u
cd "$(dirname "$0")/../.."
export GYM=gym8
PY=.venv/bin/python
P=work/gym8/proof
EXPECT=dbbdc63df792467d94ea9c406ca6b0a5
$PY work/gym8/selftest.py
echo "### 1a checker: 3 good samples (expect exit 0)"
$PY work/gym3/check_batch.py work/gym8/selftest/filled/good.json --pristine work/gym8/selftest/batches; echo "exit=$?"
echo "### 1b checker: 3 broken answers (expect exit 1)"
$PY work/gym3/check_batch.py work/gym8/selftest/bad_answers.json --pristine work/gym8/selftest/batches; echo "exit=$?"
echo "### 2 no gym8 answers: SETS=gym3,gym6,gym8"
SETS=gym3,gym6,gym8 OUT=$P/font-nogym8.gba BRIDGE_DIR=/tmp/bridge_gym8_none work/font/build.sh; echo "build exit=$?"
md5 -q $P/font-nogym8.gba
echo "expected $EXPECT; recorded out/unbound-ja-font.gba: $(md5 -q out/unbound-ja-font.gba)"
if [ "$(md5 -q $P/font-nogym8.gba)" = "$EXPECT" ] && cmp -s $P/font-nogym8.gba out/unbound-ja-font.gba; then echo "MD5 MATCH + BYTE-IDENTICAL"; else echo "MISMATCH"; fi
echo "### 3 with 3 gym8 sample answers: SETS=gym3,gym6,gym8/selftest"
SETS=gym3,gym6,gym8/selftest OUT=$P/font-3samples.gba BRIDGE_DIR=/tmp/bridge_gym8_3s work/font/build.sh; echo "build exit=$?"
md5 -q $P/font-3samples.gba
echo "independent cmp -l vs the no-gym8 ROM: differing bytes"
cmp -l $P/font-nogym8.gba $P/font-3samples.gba | wc -l
echo "out/unbound-ja-font.gba md5 afterwards: $(md5 -q out/unbound-ja-font.gba)"

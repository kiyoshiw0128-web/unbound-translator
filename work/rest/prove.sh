#!/bin/bash
# Stage A proofs for round rest -> work/rest/proof/proof.log (run: work/rest/prove.sh | tee work/rest/proof/proof.log)
#  1. checker: 3 good samples exit 0, 3 broken exit 1
#  2. work/font/build.sh with SETS=gym3,gym6,gym8,rest and no rest answers -> md5 must equal 1afd0c9645fac7dbcfa8b48bdfc328eb
#     (the recorded out/unbound-ja-hof.gba); full chain: injector, post_build_reverts, font_patch, compare_roms, check_capacity, bridge x2
#  3. same with SETS=gym3,gym6,gym8,rest/selftest (3 sample answers) -> chain must pass; the ROM differs from (2) only in the new slots
# Never writes out/unbound-ja-hof.gba. Needs ~10 min.
set -u
cd "$(dirname "$0")/../.."
export GYM=rest
PY=.venv/bin/python
P=work/rest/proof
EXPECT=1afd0c9645fac7dbcfa8b48bdfc328eb
HOF_BEFORE=$(md5 -q out/unbound-ja-hof.gba)
$PY work/rest/selftest.py
echo "### 1a checker: 3 good samples (expect exit 0)"
$PY work/gym3/check_batch.py work/rest/selftest/filled/good.json --pristine work/rest/selftest/batches; echo "exit=$?"
echo "### 1b checker: 3 broken answers (expect exit 1)"
$PY work/gym3/check_batch.py work/rest/selftest/bad_answers.json --pristine work/rest/selftest/batches; echo "exit=$?"
echo "### 2 no rest answers: SETS=gym3,gym6,gym8,rest"
SETS=gym3,gym6,gym8,rest OUT=$P/font-norest.gba BRIDGE_DIR=/tmp/bridge_rest_none work/font/build.sh; echo "build exit=$?"
md5 -q $P/font-norest.gba
echo "expected $EXPECT; recorded out/unbound-ja-hof.gba: $(md5 -q out/unbound-ja-hof.gba)"
if [ "$(md5 -q $P/font-norest.gba)" = "$EXPECT" ] && cmp -s $P/font-norest.gba out/unbound-ja-hof.gba; then echo "MD5 MATCH + BYTE-IDENTICAL"; else echo "MISMATCH"; fi
echo "### 3 with 3 rest sample answers: SETS=gym3,gym6,gym8,rest/selftest"
SETS=gym3,gym6,gym8,rest/selftest OUT=$P/font-3samples.gba BRIDGE_DIR=/tmp/bridge_rest_3s work/font/build.sh; echo "build exit=$?"
md5 -q $P/font-3samples.gba
echo "independent cmp -l vs the no-rest ROM: differing bytes"
cmp -l $P/font-norest.gba $P/font-3samples.gba | wc -l
echo "out/unbound-ja-hof.gba md5 before $HOF_BEFORE after: $(md5 -q out/unbound-ja-hof.gba)"

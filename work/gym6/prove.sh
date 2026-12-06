#!/bin/bash
# Stage A proofs for round gym6 -> work/gym6/proof/proof.log (run: work/gym6/prove.sh | tee work/gym6/proof/proof.log)
#  1. checker: 3 good samples exit 0, 3 broken exit 1
#  2. build dry-run, gym3 + gym6 (no gym6 answers yet)
#  3. gym3 answers only -> must be byte-identical to out/unbound-ja-gym3.gba (md5 82036ca7...)
#  4. gym3 + 3 gym6 samples -> injector errors 0, stray 0; diff vs the gym3 ROM touches only the new slots
set -u
cd "$(dirname "$0")/../.."
export GYM=gym6
PY=.venv/bin/python
EXPECT=82036ca72db7047db9d13474f3e9057b
$PY work/gym6/selftest.py
echo "### 1a checker: 3 good samples (expect exit 0)"
$PY work/gym3/check_batch.py work/gym6/selftest/filled/good.json --pristine work/gym6/selftest/batches; echo "exit=$?"
echo "### 1b checker: 3 broken answers (expect exit 1)"
$PY work/gym3/check_batch.py work/gym6/selftest/bad_answers.json --pristine work/gym6/selftest/batches; echo "exit=$?"
echo "### 2 build dry-run (gym3 + gym6, no gym6 answers)"
$PY work/gym3/build.py --sets gym3,gym6 --dry-run | tail -5
echo "### 3 replica of gym3 (--sets gym3) vs out/unbound-ja-gym3.gba"
$PY work/gym3/build.py --sets gym3 --out work/gym6/proof/gym3-replica.gba | tail -5
md5 out/unbound-ja-gym3.gba work/gym6/proof/gym3-replica.gba
if cmp -s out/unbound-ja-gym3.gba work/gym6/proof/gym3-replica.gba; then echo "BYTE-IDENTICAL"; else echo "DIFFERENT"; fi
echo "expected md5 $EXPECT"
echo "### 4 gym3 + 3 gym6 samples"
$PY work/gym3/build.py --sets gym3,gym6/selftest --out work/gym6/proof/unbound-ja-gym6-3samples.gba | tail -7
echo "independent cmp -l vs the gym3 ROM: differing bytes"
cmp -l out/unbound-ja-gym3.gba work/gym6/proof/unbound-ja-gym6-3samples.gba | wc -l
md5 out/unbound-ja-gym3.gba work/gym6/proof/unbound-ja-gym6-3samples.gba

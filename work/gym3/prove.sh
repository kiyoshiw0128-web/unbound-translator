#!/bin/bash
# Re-runs the Stage A proofs: checker good/bad, build dry-run, real build with only the 3 good samples, byte comparison.
set -u
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
T=work/gym3/selftest
$PY work/gym3/selftest.py
$PY - <<'P'
import json
W='work/gym3/selftest/'
for n in ('good','bad'):
    f=json.load(open(W+f'filled/{n}.json'))
    json.dump({'batch':n,'translations':{r['id']:(r.get('ja_segments') or r['ja']) for r in f['entries']}},open(W+f'answers_{n}.json','w'),ensure_ascii=False,indent=1)
P
echo "### checker: 3 good (expect exit 0)"; $PY work/gym3/check_batch.py $T/answers_good.json --pristine $T/pristine; echo "exit=$?"
echo "### checker: 3 broken (expect exit 1)"; $PY work/gym3/check_batch.py $T/answers_bad.json --pristine $T/pristine; echo "exit=$?"
echo "### build dry-run (3 good only)"; $PY work/gym3/build.py --filled $T/filled --pristine $T/pristine --batches good --no-prefill --dry-run | tail -4
echo "### build (3 good only) -> out/unbound-ja-gym3.gba (moved to work/gym3/proof/)"
$PY work/gym3/build.py --filled $T/filled --pristine $T/pristine --batches good --no-prefill --out work/gym3/proof/unbound-ja-gym3-3samples.gba | tail -6
echo "### independent cmp -l vs batch04"
cmp -l out/unbound-ja-phase6-cleanup-batch04.gba work/gym3/proof/unbound-ja-gym3-3samples.gba | wc -l
md5 out/unbound-ja-phase6-cleanup-batch04.gba work/gym3/proof/unbound-ja-gym3-3samples.gba

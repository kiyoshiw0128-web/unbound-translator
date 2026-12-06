#!/usr/bin/env python3
"""Builds work/gym6/selftest/ (a round-shaped dir: batches/ + filled/) from three real gym6 rows, plus broken answers for the checker.

good : 1 normal story line (token kept), 1 FA-segmented line (3 segments), 1 trainer name (12-byte slot)
bad  : kanji + quotes, wrong FA segment count, name over its fixed slot  (checker must exit 1 on every one)
Only samples to prove the pipeline; real translations are Stage B."""
import copy
import glob
import json
from pathlib import Path

W = Path(__file__).resolve().parent
rows = {}
for f in sorted(glob.glob(str(W / "batches/*.json"))):
    for r in json.load(open(f))["entries"]:
        rows[r["id"]] = r
GOOD = {
    "scr_1EDF883": "きみの しょうりの ように きれいだ[game-token-1]",
    "scr_1F1A561": ["じりょくの ゆかが", "でんき はがねタイプを", "ぜんいん うかせる！"],
    "tbl_trainer_names_00031_23EFA4": "ガース",
}
BAD = {
    "scr_1EDF883": "きれいな 水の よう。「しょうり」",
    "scr_1F1A561": ["じりょくの ゆかが でんき はがねタイプを", "ぜんいん うかせる！"],
    "tbl_trainer_names_00031_23EFA4": "ガースガースガースガース",
}
(W / "selftest/batches").mkdir(parents=True, exist_ok=True)
(W / "selftest/filled").mkdir(parents=True, exist_ok=True)
pristine = {"batch": "good", "entries": [copy.deepcopy(rows[i]) for i in GOOD]}
(W / "selftest/batches/good.json").write_text(json.dumps(pristine, ensure_ascii=False, indent=1))
(W / "selftest/batches/bad.json").write_text(json.dumps({**pristine, "batch": "bad"}, ensure_ascii=False, indent=1))
(W / "selftest/filled/good.json").write_text(json.dumps({"batch": "good", "translations": GOOD}, ensure_ascii=False, indent=1))
(W / "selftest/bad_answers.json").write_text(json.dumps({"batch": "bad", "translations": BAD}, ensure_ascii=False, indent=1))
print("selftest written:", list(GOOD))

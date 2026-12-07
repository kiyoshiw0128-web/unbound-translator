#!/usr/bin/env python3
"""Builds work/gym8/selftest/ (a round-shaped dir: batches/ + filled/) from three real gym8 rows, plus broken answers for the checker.

good : 1 normal story line (colour token kept), 1 FA-segmented line (3 segments), 1 trainer name (12-byte slot)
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
    "scr_1EECAD0": "[color-black-1]ずかんナビが バージョンアップ！ もちものも わかるように なった！",
    "scr_1EECBB6": ["ぬまを とおる みちは", "ふたつ あるぞ。どろの みちと", "はしの みち だ。"],
    "tbl_trainer_names_00102_23FABC": "リック",
}
BAD = {
    "scr_1EECAD0": "ずかんナビが 「バージョンアップ」した。持ち物",
    "scr_1EECBB6": ["ぬまを とおる みちは ふたつ あるぞ。", "どろの みちと はしの みち だ。"],
    "tbl_trainer_names_00102_23FABC": "リックリックリックリック",
}
(W / "selftest/batches").mkdir(parents=True, exist_ok=True)
(W / "selftest/filled").mkdir(parents=True, exist_ok=True)
pristine = {"batch": "good", "entries": [copy.deepcopy(rows[i]) for i in GOOD]}
(W / "selftest/batches/good.json").write_text(json.dumps(pristine, ensure_ascii=False, indent=1))
(W / "selftest/batches/bad.json").write_text(json.dumps({**pristine, "batch": "bad"}, ensure_ascii=False, indent=1))
(W / "selftest/filled/good.json").write_text(json.dumps({"batch": "good", "translations": GOOD}, ensure_ascii=False, indent=1))
(W / "selftest/bad_answers.json").write_text(json.dumps({"batch": "bad", "translations": BAD}, ensure_ascii=False, indent=1))
print("selftest written:", list(GOOD))

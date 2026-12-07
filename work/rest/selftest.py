#!/usr/bin/env python3
"""Builds work/rest/selftest/ (a round-shaped dir: batches/ + filled/) from three real rest rows, plus broken answers for the checker.

good : 1 fixed-slot system message (Items Sector, one runtime name), 1 FA-segmented line (3 segments), 1 Pokedex description (3 lines)
bad  : kanji + quotes, wrong FA segment count, a description that wraps to 4 lines (the rejected PokeAPI text)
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
    "scr_41A220": "キーアイテムの ばしょから [buffer1-1]を つかった。",
    "scr_18671A": ["うえからは みえないけど", "はしの したに みちが", "つづいているよ！"],
    "tbl_pokedex_descriptions_00016_4452FD": "ひろい なわばりを とびまわり えものを さがす。はったつした ツメで しとめる。",
}
BAD = {
    "scr_41A220": "「[buffer1-1]」を 持ち物から つかった。",
    "scr_18671A": ["うえからは みえないけど はしの したに", "みちが つづいている。"],
    "tbl_pokedex_descriptions_00016_4452FD": rows["tbl_pokedex_descriptions_00016_4452FD"]["pokeapi_value_rejected"].split("  (")[0],
}
(W / "selftest/batches").mkdir(parents=True, exist_ok=True)
(W / "selftest/filled").mkdir(parents=True, exist_ok=True)
pristine = {"batch": "good", "entries": [copy.deepcopy(rows[i]) for i in GOOD]}
(W / "selftest/batches/good.json").write_text(json.dumps(pristine, ensure_ascii=False, indent=1))
(W / "selftest/batches/bad.json").write_text(json.dumps({**pristine, "batch": "bad"}, ensure_ascii=False, indent=1))
(W / "selftest/filled/good.json").write_text(json.dumps({"batch": "good", "translations": GOOD}, ensure_ascii=False, indent=1))
(W / "selftest/bad_answers.json").write_text(json.dumps({"batch": "bad", "translations": BAD}, ensure_ascii=False, indent=1))
print("selftest written:", list(GOOD))

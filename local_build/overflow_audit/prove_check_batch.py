#!/usr/bin/env python3
"""Show that check_batch.py rejects a Japanese default player name that overflows the 8-byte name buffer.

    .venv/bin/python local_build/overflow_audit/prove_check_batch.py

Builds a one-batch pristine/filled pair in a temp dir for scr_1F0EF10 ('Francis') and scr_1F0EF18 ('Fresia'),
shaped like a real short script row (work/gym3/batches/011.json scr_1EE79B4), fills them with names of 8 kana
(single-byte kana: 9 bytes with FF, over the 8-byte playerName buffer) and with the inventory's names that fit
(フランシス, 6 bytes; フレシア, 5 bytes), and runs check_batch.py on both. Expected: two RAM-buffer ERRORs for the
first, none for the second. (With the two-page encoding the inventory names were 10 and 9 bytes and overflowed.)
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ("work/gym3/batches/011.json", "scr_1EE79B4")
NAMES = {"scr_1F0EF10": "Francis", "scr_1F0EF18": "Fresia"}


def run(tmp, name, answers):
    tpl = next(r for r in json.loads((ROOT / TEMPLATE[0]).read_text(encoding="utf-8"))["entries"] if r["id"] == TEMPLATE[1])
    rows = []
    for i, en in NAMES.items():
        r = copy.deepcopy(tpl)
        r.update({"id": i, "en": en, "en_raw": en, "context": {}, "en_px": 0})
        r["limits"]["slot_bytes"] = len(en) + 1
        rows.append(r)
    (tmp / "batches").mkdir(exist_ok=True)
    (tmp / "batches" / f"{name}.json").write_text(json.dumps({"batch": name, "entries": rows}, ensure_ascii=False))
    filled = tmp / f"{name}.filled.json"
    filled.write_text(json.dumps({"batch": name, "translations": answers}, ensure_ascii=False))
    r = subprocess.run([sys.executable, "work/gym3/check_batch.py", str(filled), "--pristine", str(tmp / "batches")],
                       cwd=ROOT, capture_output=True, text=True)
    print(f"--- {name}: exit {r.returncode}\n{r.stdout.strip()}")
    return sum("RAM buffer" in line for line in r.stdout.splitlines() if line.startswith("ERROR"))


def main():
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        bad = run(tmp, "long", {"scr_1F0EF10": "フランシスコフランシ", "scr_1F0EF18": "フレシアフレシアフレ"})
        good = run(tmp, "fits", {"scr_1F0EF10": "フランシス", "scr_1F0EF18": "フレシア"})
    ok = bad == 2 and good == 0
    print("PROOF", "OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

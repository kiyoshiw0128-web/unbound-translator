#!/usr/bin/env python3
"""rest batch 076: the `held_back` ids of work/rest/excluded.json (Quest Log, help system, fame checker, naming screen, Pokedex rating).
Runs select_rest.py's classification with the held-back `continue` removed, in a scratch round dir work/rest76 (nothing in work/rest is touched),
keeps only the held ids, runs work/gym3/make_batches.py on it and copies the one batch to work/rest/batches/076.json.
Ids that start inside (or overlap) a translated entry of any work/*/filled are dropped to work/rest/batch076_skipped.json with the reason.
Run: .venv/bin/python work/rest/make_batch_076.py
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R, S = ROOT / "work/rest", ROOT / "work/rest76"
PY = str(ROOT / ".venv/bin/python")
held = [i for v in json.loads((R / "excluded.json").read_text())["held_back"].values() for i in v]

if S.exists():
    shutil.rmtree(S)
S.mkdir()
for f in ("proper_nouns_overlay.json", "prefilled.json", "TRANSLATOR.md", "frtext.py"):
    shutil.copy(R / f, S / f)
src = (R / "select_rest.py").read_text()
src = src.replace('W = ROOT / "work/rest"', 'W = ROOT / "work/rest76"')
marker = 'ex(i, "FireRed feature that may not be reachable (quest log, help, fame checker, naming screen, Pokedex rating)", held)\n            continue'
assert marker in src
src = src.replace(marker, "pass")
(S / "select_rest76.py").write_text(src)
env = dict(os.environ, GYM="rest")
subprocess.run([PY, str(S / "select_rest76.py")], check=True, env=env, cwd=ROOT, stdout=subprocess.DEVNULL)

# translated ranges of every round (filled answers + prefills) -> overlap filter
prep = {e["id"]: e for e in json.loads((ROOT / "work/gym3/prepared.json").read_text())["entries"]}
rng = {}
for f in sorted((ROOT / "work").glob("*/filled/*.json")):
    d = json.loads(f.read_text())
    rows = d["translations"] if "translations" in d else {r["id"]: r.get("ja") or r.get("ja_segments") for r in d["entries"]}
    for i, v in rows.items():
        if v if isinstance(v, str) else any(x.strip() for x in v or []):
            a = int(prep[i]["address"], 16)
            rng[i] = (a, a + prep[i]["byte_length"], f.parent.parent.name)
inv = json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text())["entries"]
for e in inv:
    if e["status"] == "APPLIED_JAPANESE":
        a = int(prep[e["id"]]["address"], 16)
        rng[e["id"]] = (a, a + prep[e["id"]]["byte_length"], "applied")
skipped, keep = {}, []
for i in held:
    a = int(prep[i]["address"], 16)
    b = a + prep[i]["byte_length"]
    hit = [(k, v[2]) for k, v in rng.items() if v[0] < b and a < v[1] and k != i]
    if hit:
        skipped[i] = "overlaps translated " + ", ".join(f"{k}({r})" for k, r in hit[:3])
    else:
        keep.append(i)
sel = json.loads((S / "selection.json").read_text())
missing = [i for i in keep if i not in sel["entries"]]
assert not missing, missing
sel["entries"] = {i: sel["entries"][i] for i in keep}
sel["held_back"] = sel["excluded"] = {}
(S / "selection.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1))
subprocess.run([PY, str(ROOT / "work/gym3/make_batches.py")], check=True, env=dict(os.environ, GYM="rest76"), cwd=ROOT, stdout=subprocess.DEVNULL)
# make_batches splits by segment/size; the group is one batch, so join them (rows keep their order and their one-line format)
parts = sorted((S / "batches").glob("*.json"))
head = json.loads(parts[0].read_text())
head.pop("entries")
head["batch"] = "076"
head["instructions"] = "work/rest/TRANSLATOR.md"
rows = [ln.rstrip(",") for p in parts for ln in p.read_text().splitlines()[1:-1]]
assert len(rows) == len(keep)
b = json.dumps(head, ensure_ascii=False)[:-1] + ',"entries":[\n' + ",\n".join(rows) + "\n]}\n"
json.loads(b)
(R / "batches/076.json").write_text(b)
(R / "batch076_skipped.json").write_text(json.dumps(skipped, ensure_ascii=False, indent=1))
shutil.rmtree(S)
print("held", len(held), "batched", len(keep), "skipped", len(skipped))

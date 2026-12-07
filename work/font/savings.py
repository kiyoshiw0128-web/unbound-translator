"""Throwaway: bytes saved if every Japanese-set entry is re-encoded single-byte (probe mapping)."""
import json, runpy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "work/font"))
import probe
from lib.pcs_text import Charmap
inj = runpy.run_path(str(ROOT / "005_hybrid_injector.py")); CM = Charmap("ja")
texts = {}
for e in json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text())["entries"]:
    if e["status"] == "APPLIED_JAPANESE": texts[e["id"]] = {**e["source"], "translated": e["candidate_japanese"]}
for e in json.loads((ROOT / "work/gym6/build/inject.json").read_text())["entries"]:
    if "[japanese]" in e.get("translated", ""): texts[e["id"]] = e
old = new = runs = fb = 0; short = {}
for i, row in texts.items():
    b = inj["encode_text"](CM, inj["translation_for_injection"](row), plain_script=row["category"] == "plain_scripts")
    s = probe.to_single(b); old += len(b); new += len(s); fb += s.count(b"\xFC\x15")
    if len(b) - len(s) >= 4 and len(b) <= 16: short[row["category"]] = short.get(row["category"], 0) + 1
print(f"entries {len(texts)} bytes {old} -> {new} saved {old-new} ({100*(old-new)/old:.1f}%) fallback runs {fb}")
print("short (<=16 B) entries that shrink by >=4 B, by category:", dict(sorted(short.items(), key=lambda x: -x[1])))

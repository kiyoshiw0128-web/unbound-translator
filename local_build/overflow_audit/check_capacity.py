#!/usr/bin/env python3
"""Fail when a built ROM holds a string longer than the RAM buffer the game copies it into.

    .venv/bin/python local_build/overflow_audit/check_capacity.py ROM.gba

work/gym3/ram_copy_capacity.json lists entries that game code copies into a fixed RAM buffer (capacity counts the FF).
For each one this reads the bytes the game will copy (the target of every listed "sources" word, else of every pointer
source, or the in-place bytes when the entry has no pointer) and compares their length with the capacity. check_batch.py applies the same file to new
translations; this script also covers the 2,403 inventory entries, which never pass through check_batch.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(rom_path):
    rom = Path(rom_path).read_bytes()
    caps = json.loads((ROOT / "work/gym3/ram_copy_capacity.json").read_text(encoding="utf-8"))["entries"]
    prep = {e["id"]: e for e in json.loads((ROOT / "work/gym3/prepared.json").read_text(encoding="utf-8"))["entries"]}
    bad = 0
    for i, c in caps.items():
        e = prep[i]
        words = c.get("sources") or e["pointer_sources"]
        targets = {int.from_bytes(rom[int(p, 16):int(p, 16) + 4], "little") & 0x1FFFFFF for p in words}
        targets = targets or {int(e["address"], 16)}
        n = max(rom.index(b"\xff", t) - t + 1 for t in targets)
        if n > c["capacity"]:
            bad += 1
            print(f"OVERFLOW {i}: {n} bytes > {c['capacity']}-byte {c['dest']} ({c['copy']})")
    print(f"{Path(rom_path).name}: {len(caps)} RAM-copied entries checked, {bad} too long")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1])

#!/usr/bin/env python3
"""Fail when the build rewrote a "pointer word" that is not a pointer use.

    .venv/bin/python local_build/check_pointer_words.py FINAL.gba MAP.json

A relocated string gets every recorded pointer source rewritten. A source the extractor recorded by mistake is
script code or data that happens to hold the string's address (scr_1F62908: 'xx 08 29 F6 09' = setflag 0x9F6;
0xB21C48: PCM sample bytes), and rewriting it corrupts the game (.audit/unbound-ja-bridge-crash.tsv).
Checked words: the inventory's RELOCATED recorded_sources and the injector's map.json pointer_sources whose bytes
in FINAL differ from rom/unbound.gba. Each must be, in rom/unbound.gba, one of:
  script    operand of loadpointer (0F 0x), message (67/9B), bufferstring (85 xx), trainerbattle (5C), C8
  setword   CFRU battle script 'setword gBattleStringLoader (0x0203C020), ptr'
  literal   a Thumb literal-pool word loaded by an 'ldr rX, [pc, #imm]' within 1 KB before it
  table     4-aligned with another word in the same 40-byte window that points at an extracted string start
Anything else fails the build.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATTLE_STRING_LOADER = 0x0203C020


def u32(b: bytes, p: int) -> int:
    return int.from_bytes(b[p:p + 4], "little")


def rewritten_words(src: bytes, rom: bytes, map_path: Path) -> dict[int, str]:
    words = {}
    inv = json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text(encoding="utf-8"))
    for e in inv["entries"]:
        if e["status"] == "APPLIED_JAPANESE" and e["applied_rom_verification"]["placement"] == "RELOCATED":
            for p in e["pointer_ownership"]["recorded_sources"]:
                words[int(p, 16)] = e["id"]
    for x in json.loads(map_path.read_text(encoding="utf-8"))["relocations"]:
        for p in x["pointer_sources"]:
            words[int(p, 16)] = x["id"]
    return {p: i for p, i in words.items() if rom[p:p + 4] != src[p:p + 4]}


def is_literal(src: bytes, p: int) -> bool:
    for q in range(p - 2, max(p - 1022, 0) - 1, -2):
        if 0x48 <= src[q + 1] <= 0x4F and ((q + 4) & ~3) + 4 * src[q] == p:
            return True
    return False


def kind(src: bytes, p: int, starts: set[int]) -> str | None:
    if (src[p - 2] == 0x0F and src[p - 1] < 4) or src[p - 1] in (0x67, 0x9B, 0xC8) or src[p - 2] == 0x85:
        return "script"
    if any(src[p - k] == 0x5C and src[p - k + 1] < 16 for k in (6, 10, 14)):
        return "script"
    if src[p - 5] == 0xFA and u32(src, p - 4) == BATTLE_STRING_LOADER:
        return "setword"
    if p % 4:
        return None
    if is_literal(src, p):
        return "literal"
    for d in range(4, 41, 4):
        for q in (p - d, p + d):
            w = u32(src, q)
            if w >> 24 in (8, 9) and w & 0x1FFFFFF in starts:
                return "table"
    return None


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__.splitlines()[2])
    src = (ROOT / "rom/unbound.gba").read_bytes()
    rom = Path(sys.argv[1]).read_bytes()
    starts = {int(e["address"], 16) for e in json.loads((ROOT / "work/gym3/prepared.json").read_text(encoding="utf-8"))["entries"]}
    words = rewritten_words(src, rom, Path(sys.argv[2]))
    counts, bad = collections.Counter(), []
    for p, entry in sorted(words.items()):
        k = kind(src, p, starts)
        counts[k or "NOT A POINTER USE"] += 1
        if k is None:
            bad.append((p, entry))
    print(f"{Path(sys.argv[1]).name}: {len(words)} rewritten pointer words: {dict(counts)}")
    for p, entry in bad:
        print(f"  NOT A POINTER USE 0x{p:X} ({entry}): {src[p - 6:p].hex(' ')} | {src[p:p + 4].hex(' ')} | {src[p + 4:p + 8].hex(' ')}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

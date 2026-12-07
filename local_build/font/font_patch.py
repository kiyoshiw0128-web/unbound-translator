#!/usr/bin/env python3
"""Font patch for the single-byte kana build: kana glyphs + widths into the five Latin font sheets.

    .venv/bin/python local_build/font/font_patch.py IN.gba OUT.gba

Run it last on a built ROM (after local_build/post_build_reverts.py). It does three things, all from
lib/ja_kana_page.json (the frozen slot table; origin and reasoning: work/font/DESIGN.md):

1. FONTS: for every kana slot, copy the Japanese glyph tiles into the Latin sheet of each font (raw 2bpp tiles, the
   two sheets share one format) and write that glyph's width into the Latin width table.
2. LOOKALIKES: English strings that stay English and still use a reclaimed accent glyph (À ö ‘ ...) get the plain
   letter instead, in place. Only strings the build left untouched (bytes equal to rom/unbound.gba) are rewritten.
3. KEYBOARD: the naming-screen symbol page printed ‘ (0xB3, now ぽ); that key becomes ’ (both places that hold it).

The Japanese strings need no change: Charmap("ja") already encodes them as slot bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lib.ja_kana_page import JP_TO_SLOT, LOOKALIKE, SLOT_TO_JP  # noqa: E402
from lib.pcs_text import fc_arg_count  # noqa: E402

SOURCE_MD5 = "9cad8e771940e7f7094d13911552cef0"

# font id(s) -> (Latin glyphs, Latin widths, Japanese glyphs, Japanese widths or None for fixed 8 px, glyph shape).
# Addresses come from the DecompressGlyph_* literal pools at ROM 0x6480-0x6B08 (same in the clean and the JA ROM).
FONTS = {
    "small":  (0x1EAF00, 0x1EEF00, 0x1EF100, None,     "8x16"),   # FONT_SMALL (0)
    "copy1":  (0x1F3100, 0x1FB100, 0x1FB300, None,     "16x16"),  # FONT_NORMAL_COPY_1 (1); its own JP sheet is 8x16, so glyphs come from "normal"
    "normal": (0x1FF300, 0x207300, 0x207500, 0x20F500, "16x16"),  # FONT_NORMAL (2) and FONT_NORMAL_COPY_2 (3)
    "male":   (0x20F618, 0x217618, 0x217818, 0x21F818, "16x16"),  # FONT_MALE (4)
    "female": (0x21F930, 0x227930, 0x227B30, 0x22FB30, "16x16"),  # FONT_FEMALE (5)
}

# The symbol page prints ‘ (0xB3, now ぽ) as the 4th key of its last row. Two places hold that byte:
#  0x47AAB7: the string the naming screen prints (b0 FC11 10 b1 FC11 10 b2 FC11 12 b3 FC11 12 b4 ...); this one is on screen.
#  0x3E232B: the vanilla key table (row 0x3E2320). Unbound's code never reads it (watchpoint, work/font/DESIGN.md); kept in step.
KEYBOARD_SYMBOL_KEYS = (0x47AAB7, 0x3E232B)
OPEN_SINGLE_QUOTE, CLOSE_SINGLE_QUOTE = 0xB3, 0xB4


def latin_tiles(font: str, slot: int) -> list[tuple[int, int]]:
    base, _, _, _, shape = FONTS[font]
    if shape == "8x16":
        at = base + 0x20 * slot
        return [(at, 16), (at + 0x10, 16)]
    at = base + 0x40 * slot
    return [(at + 0x10 * k, 16) for k in range(4)]


def jp_tiles(font: str, glyph: int) -> list[tuple[int, int]]:
    if font == "small":
        at = FONTS["small"][2] + 0x200 * (glyph >> 4) + 0x10 * (glyph & 0xF)
        return [(at, 16), (at + 0x100, 16)]
    at = FONTS["normal" if font == "copy1" else font][2] + 0x200 * (glyph >> 3) + 0x20 * (glyph & 7)
    return [(at, 16), (at + 0x10, 16), (at + 0x100, 16), (at + 0x110, 16)]


def jp_width(rom: bytearray, font: str, glyph: int) -> int:
    if font == "small":
        return 8
    return rom[FONTS["normal" if font == "copy1" else font][3] + glyph]


def patch_fonts(rom: bytearray) -> int:
    """Copy one glyph per slot into every font. Returns the number of slots written."""
    for font in FONTS:
        for slot, glyph in sorted(SLOT_TO_JP.items()):
            width = jp_width(rom, font, glyph)
            for (dst, size), (src, _) in zip(latin_tiles(font, slot), jp_tiles(font, glyph)):
                rom[dst:dst + size] = rom[src:src + size]
            rom[FONTS[font][1] + slot] = width
    return len(SLOT_TO_JP)


def rewrite_lookalikes(rom: bytearray, source: bytes, entries: list[dict]) -> int:
    """Replace reclaimed accent bytes in English strings the build left alone. Returns bytes rewritten."""
    rewritten = 0
    for entry in entries:
        start, length = int(entry["address"], 16), entry["byte_length"]
        if rom[start:start + length] != source[start:start + length]:
            continue
        i, end = start, start + length
        while i < end and rom[i] != 0xFF:
            byte = rom[i]
            if byte == 0xFC:
                i += 2 + fc_arg_count(rom[i + 1])
                continue
            if byte in (0xFD, 0xF7, 0xF8, 0xF9):
                i += 2
                continue
            if byte in LOOKALIKE:
                rom[i] = LOOKALIKE[byte]
                rewritten += 1
            i += 1
    return rewritten


def patch_keyboard(rom: bytearray) -> None:
    for at in KEYBOARD_SYMBOL_KEYS:
        assert rom[at] in (OPEN_SINGLE_QUOTE, CLOSE_SINGLE_QUOTE), hex(at)
        rom[at] = CLOSE_SINGLE_QUOTE


def apply(rom: bytearray, source: bytes, entries: list[dict]) -> dict:
    assert hashlib.md5(source).hexdigest() == SOURCE_MD5, "rom/unbound.gba is not the expected source ROM"
    assert len(rom) == len(source)
    assert set(JP_TO_SLOT.values()) == set(SLOT_TO_JP), "slot table is inconsistent"
    report = {"slots": patch_fonts(rom), "lookalike_bytes": rewrite_lookalikes(rom, source, entries)}
    patch_keyboard(rom)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("src")
    parser.add_argument("dst")
    args = parser.parse_args()
    rom = bytearray(Path(args.src).read_bytes())
    entries = json.loads((ROOT / "work/gym3/prepared.json").read_text(encoding="utf-8"))["entries"]
    report = apply(rom, (ROOT / "rom/unbound.gba").read_bytes(), entries)
    Path(args.dst).write_bytes(rom)
    print("font patch:", report)
    print("MD5", hashlib.md5(rom).hexdigest())


if __name__ == "__main__":
    main()

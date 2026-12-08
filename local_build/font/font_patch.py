#!/usr/bin/env python3
"""Font patch for the single-byte kana build: kana glyphs + widths into the five Latin font sheets.

    .venv/bin/python local_build/font/font_patch.py IN.gba OUT.gba

Run it last on a built ROM (after local_build/post_build_reverts.py). It does two things, all from
lib/ja_kana_page.json (the frozen slot table; origin and reasoning: work/font/DESIGN.md):

1. FONTS: for every kana slot, copy the Japanese glyph tiles into the Latin sheet of each font (raw 2bpp tiles, the
   two sheets share one format) and write that glyph's width into the Latin width table.
2. KEYBOARD: the naming-screen symbol page printed ‘ (0xB3, now ぽ); that key becomes ’ (both places that hold it).

The Japanese strings need no change: Charmap("ja") already encodes them as slot bytes.
It writes no byte of any extracted string: many prepared.json entries are not text (movement scripts, script code,
pointer words, music), and an earlier accent look-alike rewrite of untouched entries turned the movement 'face left'
at 0x750C28 (02 FE) into 0xBB FE, which froze the Bellin Town Sandslash event (.audit/unbound-ja-freeze2.tsv).
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lib.ja_kana_page import JP_TO_SLOT, SLOT_TO_JP  # noqa: E402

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


def patch_keyboard(rom: bytearray) -> None:
    for at in KEYBOARD_SYMBOL_KEYS:
        assert rom[at] in (OPEN_SINGLE_QUOTE, CLOSE_SINGLE_QUOTE), hex(at)
        rom[at] = CLOSE_SINGLE_QUOTE


def apply(rom: bytearray, source: bytes) -> dict:
    assert hashlib.md5(source).hexdigest() == SOURCE_MD5, "rom/unbound.gba is not the expected source ROM"
    assert len(rom) == len(source)
    assert set(JP_TO_SLOT.values()) == set(SLOT_TO_JP), "slot table is inconsistent"
    report = {"slots": patch_fonts(rom)}
    patch_keyboard(rom)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("src")
    parser.add_argument("dst")
    args = parser.parse_args()
    rom = bytearray(Path(args.src).read_bytes())
    report = apply(rom, (ROOT / "rom/unbound.gba").read_bytes())
    Path(args.dst).write_bytes(rom)
    print("font patch:", report)
    print("MD5", hashlib.md5(rom).hexdigest())


if __name__ == "__main__":
    main()

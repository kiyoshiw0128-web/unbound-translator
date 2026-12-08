#!/usr/bin/env python3
"""SPDX-License-Identifier: CC-BY-SA-4.0 (adapts the DexNav routine of haritos90/unbound-tl, CC BY-SA 4.0; the rest of
this repository is MIT)

DexNav HUD kana: the field HUD's sprite font learns the 153 kana slots of lib/ja_kana_page.json.

    .venv/bin/python local_build/font/dexnav_patch.py IN.gba OUT.gba

Run it after local_build/font/font_patch.py. When DexNav finds a Pokémon in the field, the HUD at the bottom of the
screen prints the chain text, "<move>/" and the ability with OutlinedFontDraw (0x9D7620), not with the text fonts.
That routine draws from its own 95-tile 4bpp sheet (0xACAE6C, 8x8 tiles, ink index 1, outline index 12) at 4 px per
character, and maps bytes to tiles with code: digits, A-z, space/colon and 13 punctuation marks; every other byte
draws tile 9. So single-byte kana drew as '9' or as the Latin glyph that used to own the slot.

The change follows haritos90/unbound-tl (profile/overlay/fonts.toml, [[sprite_font]] dexnav-hud, CC BY-SA 4.0), which
did the same for Cyrillic:
1. LOOKUP (0x9D7674, 12 B): the byte->tile code becomes `tile = table[byte]` with a 256-byte table.
2. SHEET (word 0x9D78F4): a copy of the 95 base tiles plus one tile per kana slot (248 tiles, a tile id is one byte).
   Each kana tile is the game's small Japanese glyph (8x16 cell, ink 7 rows + a shadow row): rows 4-11 of the cell,
   ink -> index 1 and shadow -> index 12. Glyphs with a (han)dakuten span 9-10 rows; their mark rows repeat, so one
   copy goes, and then the shadow-only bottom row (the body sits 1 px lower than in plain kana).
3. STEPPED ROUTINE (unbound-tl's, 352 B of Thumb + 6 words): text with any tile beyond the base 95 is drawn glyph by
   glyph at a per-byte step (kana 8 px, everything else 4 px) into a 256-byte canvas; text without one still runs the
   original code. Its second entry (call at 0x9D8C94) places the ability canvas after the move text at that step.
Bytes that keep their base tile draw exactly as before, so English HUD text is unchanged.

Everything new (routine, table, steps, sheet) goes at the top of the vetted free range 0xB2B2C0-0xB4FF1A
(lib/unbound_free_space.py), which must still be 0xFF in IN (or already hold these bytes: rerunning is a no-op).
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lib.ja_kana_page import SLOT_TO_JP  # noqa: E402
from lib.unbound_free_space import VETTED_FREE_SPACE_RANGES  # noqa: E402

ROM_BASE = 0x08000000
TILE = 32
BASE_SHEET, BASE_TILES, SHEET_WORD = 0xACAE6C, 95, 0x9D78F4
INK, OUTLINE, BASE_STEP, KANA_STEP, FALLBACK_TILE = 1, 12, 4, 8, 9
SMALL_JP_GLYPHS = 0x1EF100            # FONT_SMALL Japanese sheet (local_build/font/font_patch.py FONTS["small"])
SPACE = (0xB2B2C0, 0xB4FF1A)
assert SPACE in VETTED_FREE_SPACE_RANGES

# (ROM offset, original bytes, new code, routine entry); the address word after the code is filled in by `layout`.
LOOKUP = (0x9D7674, "13002b331b061b0e192b14d8", "014b9b5c5b0105e0", None)     # ldr r3,=table; ldrb r3,[r3,r2]; lsls r3,#5; b 0x9D7688
CALLS = (
    (0x9D7620, "f0b5442204002000", "004b1847", 0x000),                     # entry: ldr r3,=routine; bx r3
    (0x9D8C94, "4b08121831405b005b18118c9b005b18", "1218024b00f087f902e0c046", 0x102),  # ability x: adds r2,r0; bl veneer
)
# unbound-tl's stepped OutlinedFontDraw (fonts.toml routine.code). Words after it: table, sheet, steps, base tile
# count, outline index, base step. Position independent (pc-relative loads only); must be word aligned.
ROUTINE = bytes.fromhex(
    "f0b5534cff2200f092f8002b03d001231b02994204d94422040020004f4b184742464b460cb452465b460cb4c0b0ea468a0891464e4a90"
    "4644234343454ad3189b889b055b0c444a9b189b4668460022402302600430013bfbd13d4c00252078ff283cd03e49095c49013e4e7618"
    "0027fa0892007907890f8918715cfb0700d509090907090f21d07b075b0feb184b451cd2d808400180185a07920f801850440278db0709"
    "d413071b0f01d043450dd1120912010a43027008e0130901d0434504d11207120f09010a4302700137402fced320782449095c6d180134"
    "bfe7504659464a46920003680b6004300431043af9dc40b00cbc92469b460cbc90469946f0bdf5b5124c0a0000f011f8164d002000278f"
    "4207d2174e002b01d0e65dae5d80190137f5e7019a168c8319f5bd0c4d0e4e0027974208d2e35dff2b05d0eb5c0137b342f6d30123704700"
    "237047c046181d02023c0602020000010629769d08")
ROUTINE_SHA256 = "80c82a7f43b7496b13203219f5e3db55fcdcc02a1abac6418b67ce941ced2165"

# The tiles the original code chooses (0x9D7674-0x9D7733): 0xA1-0xAA digits -> 0-9, 0xBB-0xEE A-z -> 24-75,
# space and colon -> 10, ; ? - . / “ ” ‘ ’ … , ♂ ♀ -> 11-23, anything else -> 9.
PUNCTUATION = (0x36, 0xAC, 0xAE, 0xAD, 0xBA, 0xB1, 0xB2, 0xB3, 0xB4, 0xB0, 0xB8, 0xB5, 0xB6)


def base_table() -> bytearray:
    table = bytearray([FALLBACK_TILE]) * 256
    for b in range(0xA1, 0xAB):
        table[b] = b - 0xA1
    for b in range(0xBB, 0xEF):
        table[b] = b - 0xA3
    table[0x00] = table[0xF0] = 10
    for tile, b in enumerate(PUNCTUATION, 11):
        table[b] = tile
    return table


def small_glyph(rom: bytes, jp: int) -> list[list[int]]:
    """16 rows x 8 px of 2-bit values (1 ink, 2 shadow) of a Japanese FONT_SMALL glyph."""
    at = SMALL_JP_GLYPHS + 0x200 * (jp >> 4) + 0x10 * (jp & 0xF)
    rows = []
    for half in (at, at + 0x100):
        for r in range(8):
            lo, hi = rom[half + 2 * r], rom[half + 2 * r + 1]
            rows.append([(byte >> (2 * k)) & 3 for byte in (hi, lo) for k in range(3, -1, -1)])
    return rows


def kana_rows(rom: bytes, jp: int) -> list[list[int]]:
    """The 8 rows a kana keeps in an 8x8 tile (see the module docstring)."""
    rows = small_glyph(rom, jp)
    top = min(4, min(y for y, row in enumerate(rows) if any(row)))
    keep = rows[top:12]
    while len(keep) > 8:
        repeat = next((i for i in range(len(keep) - 1) if any(keep[i]) and keep[i] == keep[i + 1]), None)
        if repeat is not None:
            del keep[repeat]
        elif not any(v == 1 for v in keep[-1]):
            del keep[-1]
        else:
            raise ValueError(f"JP glyph {jp:#04x} does not fit 8 rows")
    return keep


def kana_tile(rom: bytes, jp: int) -> bytes:
    colour = {0: 0, 1: INK, 2: OUTLINE}
    out = bytearray()
    for row in kana_rows(rom, jp):
        px = [colour[v] for v in row]
        out += bytes(px[x] | px[x + 1] << 4 for x in range(0, 8, 2))
    return bytes(out)


def build(rom: bytes) -> tuple[bytes, bytes, bytes]:
    """(sheet, table, steps) for the kana slots."""
    sheet = bytearray(rom[BASE_SHEET:BASE_SHEET + BASE_TILES * TILE])
    table, steps = base_table(), bytearray([BASE_STEP]) * 256
    for slot, jp in sorted(SLOT_TO_JP.items()):
        table[slot] = len(sheet) // TILE
        steps[slot] = KANA_STEP
        sheet += kana_tile(rom, jp)
    assert len(sheet) // TILE <= 256
    return bytes(sheet), bytes(table), bytes(steps)


def layout(rom: bytes) -> dict[str, tuple[int, bytes]]:
    """Every block this patch writes: name -> (ROM offset, bytes)."""
    sheet, table, steps = build(rom)
    size = len(ROUTINE) + 24 + len(table) + len(steps) + len(sheet)
    at = (SPACE[1] - size) & ~3
    routine_at, table_at = at, at + len(ROUTINE) + 24
    steps_at, sheet_at = table_at + 256, table_at + 512
    words = (ROM_BASE + table_at, ROM_BASE + sheet_at, ROM_BASE + steps_at, BASE_TILES, OUTLINE, BASE_STEP)
    blocks = {
        "routine": (routine_at, ROUTINE + b"".join(w.to_bytes(4, "little") for w in words)),
        "table": (table_at, table),
        "steps": (steps_at, steps),
        "sheet": (sheet_at, sheet),
        "sheet_word": (SHEET_WORD, (ROM_BASE + sheet_at).to_bytes(4, "little")),
        "lookup": (LOOKUP[0], bytes.fromhex(LOOKUP[2]) + (ROM_BASE + table_at).to_bytes(4, "little")),
    }
    for at_call, _, code, entry in CALLS:
        blocks[f"call_{at_call:X}"] = (at_call, bytes.fromhex(code) + (ROM_BASE + routine_at + entry + 1).to_bytes(4, "little"))
    return blocks


def written_spans(rom: bytes) -> list[tuple[int, int]]:
    return [(at, at + len(data)) for at, data in layout(rom).values()]


def apply(rom: bytearray, source: bytes) -> dict:
    assert hashlib.sha256(ROUTINE).hexdigest() == ROUTINE_SHA256
    for at, original, code, _ in (LOOKUP,) + CALLS:
        assert source[at:at + len(original) // 2].hex() == original and len(code) // 2 + 4 == len(original) // 2, hex(at)
    blocks = layout(source)
    for name, (at, data) in blocks.items():
        current = bytes(rom[at:at + len(data)])
        if current == data:
            continue
        if name in ("routine", "table", "steps", "sheet"):
            assert current == b"\xff" * len(data), f"{name}: {at:#x} is not free in the input ROM"
        else:
            assert current == source[at:at + len(data)], f"{name}: {at:#x} is not the original code/word"
        rom[at:at + len(data)] = data
    return {name: hex(at) for name, (at, _) in blocks.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("src")
    parser.add_argument("dst")
    args = parser.parse_args()
    rom = bytearray(Path(args.src).read_bytes())
    report = apply(rom, (ROOT / "rom/unbound.gba").read_bytes())
    Path(args.dst).write_bytes(rom)
    print("dexnav patch:", report)


if __name__ == "__main__":
    main()

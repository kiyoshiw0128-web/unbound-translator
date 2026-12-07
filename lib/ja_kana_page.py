"""Single-byte kana on the Latin page (personal Japanese build).

The vanilla two-page scheme prints kana as `FC 15 <kana bytes> FC 16`. This build copies each kana glyph into an unused
slot of the Latin font sheets instead, so every kana costs one byte and no page switch is needed. lib/ja_kana_page.json
is the frozen slot table (made by work/font/probe.py, see work/font/DESIGN.md). local_build/font/font_patch.py writes the glyphs
and widths into the ROM; Charmap("ja") in lib/pcs_text.py uses `collapse_pages` to produce the bytes.
"""

from __future__ import annotations

import json
from pathlib import Path

_DATA = json.loads((Path(__file__).with_name("ja_kana_page.json")).read_text(encoding="utf-8"))

PAGE_SWITCH_JA = bytes((0xFC, 0x15))
PAGE_SWITCH_LATIN = bytes((0xFC, 0x16))

# Japanese-page byte -> Latin-page slot, for every glyph that owns or shares a slot.
JP_TO_SLOT: dict[int, int] = {int(jp, 16): int(v["slot"], 16) for jp, v in _DATA["kana"].items()}
# Latin-page slot -> Japanese-page byte that supplies its glyph (lowest byte wins when glyphs share a slot).
SLOT_TO_JP: dict[int, int] = {}
for _jp, _slot in sorted(JP_TO_SLOT.items()):
    SLOT_TO_JP.setdefault(_slot, _jp)
# Japanese-page bytes that have no slot and keep a short FC15 run.
FALLBACK_JP: frozenset[int] = frozenset(int(jp, 16) for jp in _DATA["fallback_fc15"])
# Other Japanese-page bytes whose Latin-page byte draws an acceptable glyph.
JP_PASS: dict[int, int] = {int(jp, 16): int(v, 16) for jp, v in _DATA["jp_pass"].items()}
# Latin bytes that were reclaimed for kana but are still used by English text, and the glyph that text keeps.
LOOKALIKE: dict[int, int] = {int(slot, 16): int(v, 16) for slot, v in _DATA["lookalike"].items()}
SLOT_BYTES: frozenset[int] = frozenset(SLOT_TO_JP)
# JP-page bytes 0x01-0xA0 are the kana block; every other JP byte is not a kana glyph.
_KANA_BLOCK = range(0x01, 0xA1)

_NO_ARGS = frozenset((0xFA, 0xFB, 0xFE))
_ONE_ARG = frozenset((0xFD, 0xF7, 0xF8, 0xF9))


def collapse_pages(encoded: bytes, fc_arg_count) -> bytes:
    """Re-encode one two-page string (FC15/FC16 page switches, JP-page bytes) as single-byte kana.

    Kana with a slot become that slot. Digits, Latin letters and punctuation that both pages share keep their byte.
    The 8 kana without a slot stay on the Japanese page inside a minimal FC15..FC16 run.
    `fc_arg_count` is lib.pcs_text.fc_arg_count (passed in because pcs_text imports this module)."""
    out = bytearray()
    index = 0
    jp_page = False
    in_run = False

    def close_run():
        nonlocal in_run
        if in_run:
            out.extend(PAGE_SWITCH_LATIN)
            in_run = False

    while index < len(encoded):
        byte = encoded[index]
        if byte == 0xFF:
            close_run()
            out.append(byte)
            break
        if byte == 0xFC:
            command = encoded[index + 1]
            size = 2 + fc_arg_count(command)
            if command == 0x15:
                jp_page = True
            elif command == 0x16:
                jp_page = False
            else:
                close_run()
                out.extend(encoded[index : index + size])
            index += size
            continue
        if byte in _ONE_ARG:
            close_run()
            out.extend(encoded[index : index + 2])
            index += 2
            continue
        index += 1
        if byte in _NO_ARGS or not jp_page:
            close_run()
            out.append(byte)
        elif byte in JP_TO_SLOT:
            close_run()
            out.append(JP_TO_SLOT[byte])
        elif byte in JP_PASS and byte not in _KANA_BLOCK:
            close_run()
            out.append(JP_PASS[byte])
        else:
            if not in_run:
                out.extend(PAGE_SWITCH_JA)
                in_run = True
            out.append(byte)
    return bytes(out)

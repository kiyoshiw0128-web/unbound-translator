"""Proof helpers for the single-byte kana build: the decoded text must not change.

The old ROMs store kana as `FC15 <JP-page bytes> FC16`. The new ROM stores kana as Latin-page slot bytes. Every
helper here compares what a string *says*, by decoding each side with its own decoder:
  old bytes -> lib.pcs_text.decode_pcs (page aware)      new bytes -> decode_pcs(kana_page=True)
Glyph identities that the new font merges (ヘベペ = へべぺ, ！？‥ = ! ? …, full-width space = space, ‧ = .) are folded
before comparing. Everything else, including every control code, has to be identical.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lib.pcs_text import Charmap, decode_pcs  # noqa: E402

OLD, NEW = Charmap("ja-pages"), Charmap("ja")
_FOLD = str.maketrans({"ヘ": "へ", "ベ": "べ", "ペ": "ぺ", "！": "!", "？": "?", "‥": "…", "　": " ", "‧": "."})
MAX_STRING = 8192


def canon(text: str) -> str:
    """Fold page markers and merged glyph identities; what remains is the text a player reads."""
    return text.replace("[japanese]", "").replace("[latin]", "").replace("\\.", "…").translate(_FOLD)


def c_string(rom: bytes, offset: int) -> bytes:
    """Bytes from offset up to and including the first FF."""
    return rom[offset:rom.index(b"\xff", offset) + 1]


def decoded_old(data: bytes) -> str:
    return canon(decode_pcs(data, 0, MAX_STRING).text)


def decoded_new(data: bytes) -> str:
    return canon(decode_pcs(data, 0, MAX_STRING, kana_page=True).text)


def same_text(old: bytes, new: bytes) -> bool:
    return decoded_old(old) == decoded_new(new)


def inventory_payloads(applied: list[dict], injector: dict) -> dict[str, tuple[bytes, bytes]]:
    """{entry id: (old two-page payload, new single-byte payload)} for the inventory's applied entries."""
    out = {}
    for entry in applied:
        row = {**entry["source"], "translated": entry["candidate_japanese"]}
        text = injector["translation_for_injection"](row)
        plain = row["category"] == "plain_scripts"
        out[entry["id"]] = (injector["encode_text"](OLD, text, plain_script=plain),
                            injector["encode_text"](NEW, text, plain_script=plain))
    return out

#!/usr/bin/env python3
"""Fail when a post-build step changes a byte it does not own.

    .venv/bin/python local_build/font/check_post_build.py CANDIDATE.gba FINAL.gba

CANDIDATE is the injector output that work/gym3/build.py verified (work/<round>/build/candidate.gba). Between it and
FINAL only three steps may write:
  local_build/post_build_reverts.py  bytes go back to rom/unbound.gba
  local_build/font/font_patch.py     kana glyph tiles, width table entries, the keyboard key
  local_build/font/dexnav_patch.py   its routine, tables and sheet blocks
Any other changed byte fails the build. Many entries in work/gym3/prepared.json are not text (movement scripts,
script code, pointer words, music), so a step that rewrites "strings" can corrupt game data: the removed accent
look-alike rewrite turned the movement 'face left' at 0x750C28 into 0xBB and froze the Bellin Town Sandslash event
(.audit/unbound-ja-freeze2.tsv).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_roms  # noqa: E402
import dexnav_patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def stray_bytes(candidate: bytes, final: bytes, source: bytes) -> list[int]:
    owned = bytearray(len(final))
    for a, b in compare_roms.font_spans() + dexnav_patch.written_spans(source):
        owned[a:b] = b"\x01" * (b - a)
    return [i for a, b in compare_roms.diff_ranges(candidate, final) for i in range(a, b)
            if not owned[i] and final[i] != source[i]]


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__.splitlines()[2])
    candidate, final = Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]).read_bytes()
    source = (ROOT / "rom/unbound.gba").read_bytes()
    stray = stray_bytes(candidate, final, source)
    print(f"{Path(sys.argv[2]).name}: {len(stray)} bytes changed after the injector outside the post-build steps' spans")
    for i in stray[:20]:
        print(f"  STRAY 0x{i:X}: candidate {candidate[i]:02X} final {final[i]:02X} source {source[i]:02X}")
    sys.exit(1 if stray else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Prove that a single-byte kana ROM says the same thing as the two-page ROM it replaces, and that nothing else moved.

    .venv/bin/python local_build/font/compare_roms.py OLD.gba NEW.gba [--report OUT.json]

For each of the 25,044 extracted strings (work/gym3/prepared.json) and for every pointer word that owns it (an entry
without pointer words is read in place), the string is read from both ROMs and judged:
  japanese  OLD holds an FC15 page switch (every two-page Japanese string does): NEW must decode to the same text (local_build/font/textcheck.py)
  english   OLD is plain Latin text: NEW must be byte-identical (extracted 'strings' include movement, script code and
            pointer words, so no post-build step may rewrite an untouched one)
  new       OLD is the English string and NEW differs (a string that the shorter encoding now lets the build apply)
  bad       anything else
Then every differing byte of the two ROMs has to lie inside a string slot, a string that either ROM holds for an entry,
a pointer word, a font glyph/width tile that local_build/font/font_patch.py writes, the keyboard key it fixes, or a block
that local_build/font/dexnav_patch.py writes (DexNav HUD sprite font).
Exit status 1 when there is a `bad` string or an unexplained byte.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dexnav_patch  # noqa: E402
import font_patch  # noqa: E402
import textcheck  # noqa: E402
from lib.ja_kana_page import SLOT_TO_JP  # noqa: E402
from lib.pcs_text import decode_pcs  # noqa: E402

sys.path.insert(0, str(ROOT / "work/gym3"))
from gymlib import DEX_SPECIES_CATEGORY, DEX_SUFFIX  # noqa: E402


def pointer_target(rom: bytes, source: int):
    word = int.from_bytes(rom[source:source + 4], "little")
    return word & 0x1FFFFFF if word >> 24 in (8, 9) else None


def headless_start(rom: bytes, target: int):
    """Entries scr_3DA673 and scr_3FC6AA: the pointer word is a false pointer inside data, and the build wrote the
    Japanese text a few bytes before the entry's address. Returns the start of the string that ends past `target`
    (the byte after the previous FF, at most 16 bytes back), or None when target is not inside one."""
    start = target
    while start > target - 16 and rom[start - 1] != 0xFF:
        start -= 1
    return start if start != target else None


def diff_ranges(a: bytes, b: bytes):
    out, step = [], 1 << 16
    for start in range(0, len(a), step):
        if a[start:start + step] == b[start:start + step]:
            continue
        for i in range(start, min(start + step, len(a))):
            if a[i] != b[i]:
                if out and out[-1][1] == i:
                    out[-1][1] = i + 1
                else:
                    out.append([i, i + 1])
    return out


def font_spans():
    spans = []
    for font, (_, widths, *_rest) in font_patch.FONTS.items():
        for slot in SLOT_TO_JP:
            spans.extend((at, at + size) for at, size in font_patch.latin_tiles(font, slot))
            spans.append((widths + slot, widths + slot + 1))
    spans.extend((at, at + 1) for at in font_patch.KEYBOARD_SYMBOL_KEYS)
    return spans


def compare(old: bytes, new: bytes, entries: list[dict], source: bytes) -> dict:
    counts = {"japanese": 0, "english": 0, "new": 0, "bad": 0, "skipped_non_pointer": 0}
    bad, newly, allowed = [], [], list(font_spans()) + dexnav_patch.written_spans(source)
    for entry in entries:
        address, length = int(entry["address"], 16), entry["byte_length"]
        english = textcheck.c_string(source, address)
        allowed.append((address, address + length))
        views = []
        for p in entry["pointer_sources"]:
            p = int(p, 16)
            allowed.append((p, p + 4))
            t_old, t_new = pointer_target(old, p), pointer_target(new, p)
            if t_old is None or t_new is None:
                counts["skipped_non_pointer"] += 1
                continue
            views.append((hex(p), t_old, t_new))
        if not entry["pointer_sources"]:
            views.append(("in place", address, address))
        for label, t_old, t_new in views:
            s_old, s_new = textcheck.c_string(old, t_old), textcheck.c_string(new, t_new)
            allowed.append((t_old, t_old + len(s_old)))
            allowed.append((t_new, t_new + len(s_new)))
            if "[japanese]" in decode_pcs(s_old, 0, textcheck.MAX_STRING).text:  # the two-page ROMs wrap every Japanese string in FC15 .. FC16
                kind = "japanese" if textcheck.same_text(s_old, s_new) else "bad"
                if kind == "bad" and entry["category"] == DEX_SPECIES_CATEGORY:  # intended: the dex suffix string carries ポケモン
                    o, n = textcheck.decoded_old(s_old), textcheck.decoded_new(s_new)
                    if o.endswith(DEX_SUFFIX) and n == o[:-len(DEX_SUFFIX)]:
                        kind = "japanese"
            elif s_new == s_old:
                kind = "english"
            elif s_old == english:
                kind = "new"
                newly.append({"id": entry["id"], "at": label, "new": textcheck.decoded_new(s_new)})
            else:
                kind = "bad"
                start_old, start_new = headless_start(old, t_old), headless_start(new, t_new)
                if start_old is not None and start_new is not None:
                    s_old2, s_new2 = textcheck.c_string(old, start_old), textcheck.c_string(new, start_new)
                    allowed.extend(((start_old, start_old + len(s_old2)), (start_new, start_new + len(s_new2))))
                    kind = "japanese" if textcheck.same_text(s_old2, s_new2) else "bad"
            counts[kind] += 1
            if kind == "bad":
                bad.append({"id": entry["id"], "at": label, "old": textcheck.decoded_old(s_old)[:80],
                            "new": textcheck.decoded_new(s_new)[:80]})
    covered = bytearray(len(new))
    for a, b in allowed:
        covered[a:b] = b"\x01" * (b - a)
    diffs = diff_ranges(old, new)
    stray = [(hex(a), hex(b)) for a, b in diffs if not all(covered[a:b])]
    return {"counts": counts, "bad": bad[:50], "newly_japanese": newly, "changed_ranges": len(diffs),
            "changed_bytes": sum(b - a for a, b in diffs), "stray_ranges": stray[:50], "stray": len(stray)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--report")
    args = parser.parse_args()
    old, new = Path(args.old).read_bytes(), Path(args.new).read_bytes()
    entries = json.loads((ROOT / "work/gym3/prepared.json").read_text(encoding="utf-8"))["entries"]
    report = compare(old, new, entries, (ROOT / "rom/unbound.gba").read_bytes())
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    counts = report["counts"]
    print(f"{Path(args.new).name} vs {Path(args.old).name}: strings japanese-equal {counts['japanese']}, english {counts['english']}, "
          f"newly japanese {counts['new']}, bad {counts['bad']}; {report['changed_ranges']} changed ranges "
          f"({report['changed_bytes']} bytes), unexplained {report['stray']}")
    for row in report["bad"][:10]:
        print("  BAD", row)
    for row in report["stray_ranges"][:10]:
        print("  STRAY", row)
    sys.exit(1 if counts["bad"] or report["stray"] else 0)


if __name__ == "__main__":
    main()

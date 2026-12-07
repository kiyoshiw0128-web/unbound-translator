#!/usr/bin/env python3
"""List every string that is Japanese in a built ROM, read from the ROM itself (not from the build inputs).

    .venv/bin/python local_build/overflow_audit/ja_strings.py ROM.gba OUT.json

For each extracted entry (work/gym3/prepared.json) the English bytes are read from rom/unbound.gba and the
current bytes from ROM.gba: in place at the entry's address, or at the target of its pointer sources when they
moved. An entry is listed when its bytes differ. Lengths count every byte up to and including the FF.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def cstr(rom, off):
    """Bytes from off up to and including the first FF (FC/FD argument bytes are never FF in this ROM's text)."""
    end = rom.index(b"\xff", off)
    return rom[off:end + 1]


def main(rom_path, out_path):
    src = (ROOT / "rom/unbound.gba").read_bytes()
    rom = Path(rom_path).read_bytes()
    prep = json.loads((ROOT / "work/gym3/prepared.json").read_text(encoding="utf-8"))["entries"]
    out = []
    for e in prep:
        addr = int(e["address"], 16)
        en = cstr(src, addr)
        targets = {}
        for p in e["pointer_sources"]:
            p = int(p, 16)
            w = int.from_bytes(rom[p:p + 4], "little")
            if w >> 25 != 4:  # not 0x08/0x09 ROM pointer any more: report, do not guess
                targets.setdefault("BAD", []).append(hex(p))
                continue
            targets.setdefault(w & 0x1FFFFFF, []).append(hex(p))
        moved = {t: s for t, s in targets.items() if t != addr}
        here = cstr(rom, addr)
        rows = []
        if here != en:
            rows.append((addr, here, [s for t, ss in targets.items() if t == addr for s in ss], "IN_PLACE"))
        for t, ss in moved.items():
            if t == "BAD":
                rows.append((None, b"", ss, "BAD_POINTER"))
                continue
            rows.append((t, cstr(rom, t), ss, "RELOCATED"))
        for t, b, ss, kind in rows:
            out.append({"id": e["id"], "category": e["category"], "en_addr": hex(addr), "en_len": len(en),
                        "slot": e["byte_length"], "en": e["translation_source"], "placement": kind,
                        "ja_addr": hex(t) if t is not None else None, "ja_len": len(b), "ja_hex": b.hex(),
                        "pointer_sources": ss, "table": e.get("table_name"), "table_index": e.get("table_index")})
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    grown = [r for r in out if r["ja_len"] > r["en_len"]]
    print(f"{len(out)} Japanese strings; {len(grown)} longer than English; "
          f"{sum(r['placement'] == 'RELOCATED' for r in out)} relocated; bad pointers: "
          f"{sum(r['placement'] == 'BAD_POINTER' for r in out)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])

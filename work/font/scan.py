#!/usr/bin/env python3
"""Throwaway: which Latin-page code points does English Unbound use, and which does the Japanese set use?
    .venv/bin/python work/font/scan.py  -> work/font/scan.json + summary on stdout
English: raw bytes of every extracted entry read from rom/unbound.gba (address, byte_length).
Japanese: inventory 2,403 + work/gym6/build/inject.json (gym3+gym6) encoded with the project encoder."""
import collections, json, runpy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lib.pcs_text import PCS_CHAR_TABLE, JAPANESE_PCS_CHAR_TABLE, Charmap, fc_arg_count

def walk(b):
    """yield (byte, japanese_page) for printable glyph bytes only."""
    i, jp = 0, False
    while i < len(b):
        c = b[i]; i += 1
        if c == 0xFF: break
        if c == 0xFC:
            if i >= len(b): break
            cmd = b[i]; i += 1 + fc_arg_count(cmd)
            if cmd == 0x15: jp = True
            elif cmd == 0x16: jp = False
            continue
        if c in (0xFD, 0xF7, 0xF8, 0xF9): i += 1; continue
        if c in (0xFA, 0xFB, 0xFE): continue
        yield c, jp

rom = (ROOT / "rom/unbound.gba").read_bytes()
ext = json.loads((ROOT / "work/gym3/extracted.json").read_text())["entries"]
en = collections.Counter(); en_ids = collections.defaultdict(set); en_jp = collections.Counter()
for e in ext:
    a = int(e["address"], 16)
    for c, jp in walk(rom[a:a + e["byte_length"]]):
        (en_jp if jp else en)[c] += 1
        if not jp and len(en_ids[c]) < 5: en_ids[c].add(e["id"])
        elif not jp: en_ids[c].add(e["id"]) if len(en_ids[c]) < 5 else None

inj = runpy.run_path(str(ROOT / "005_hybrid_injector.py"))
CM = Charmap("ja-pages")
texts = {}
inv = json.loads((ROOT / "out/phase7/ja_full_localization_inventory.json").read_text())
for e in inv["entries"]:
    if e["status"] == "APPLIED_JAPANESE":
        texts[e["id"]] = ({**e["source"], "translated": e["candidate_japanese"]})
for e in json.loads((ROOT / "work/gym6/build/inject.json").read_text())["entries"]:
    if "[japanese]" in e.get("translated", ""):
        texts[e["id"]] = e
ja_lat = collections.Counter(); ja_jp = collections.Counter(); ja_lat_ids = collections.defaultdict(list)
for i, row in texts.items():
    b = inj["encode_text"](CM, inj["translation_for_injection"](row), plain_script=row["category"] == "plain_scripts")
    for c, jp in walk(b):
        if jp: ja_jp[c] += 1
        else:
            ja_lat[c] += 1
            if len(ja_lat_ids[c]) < 3: ja_lat_ids[c].append(i)

used_latin = set(en) | set(ja_lat)
free = [c for c in range(0xF7) if c not in used_latin]
out = {
    "english_latin_bytes": {f"{c:02X}": [PCS_CHAR_TABLE.get(c, "?"), en[c], sorted(en_ids[c])] for c in sorted(en)},
    "english_jp_page_bytes": {f"{c:02X}": n for c, n in sorted(en_jp.items())},
    "japanese_set_entries": len(texts),
    "japanese_latin_bytes": {f"{c:02X}": [PCS_CHAR_TABLE.get(c, "?"), ja_lat[c], ja_lat_ids[c]] for c in sorted(ja_lat)},
    "japanese_jp_page_bytes": {f"{c:02X}": [JAPANESE_PCS_CHAR_TABLE.get(c, "?"), ja_jp[c]] for c in sorted(ja_jp)},
    "free_latin_codepoints": [f"{c:02X}" for c in free],
}
(ROOT / "work/font/scan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("english entries", len(ext), "latin bytes used", len(en), "jp-page bytes in english", len(en_jp))
print("japanese entries", len(texts), "latin bytes used", len(ja_lat), "jp-page glyphs used", len(ja_jp))
print("latin used (union)", len(used_latin), "free 00-F6:", len(free))
print("free:", " ".join(f"{c:02X}" for c in free))
print("jp-page glyphs used:", "".join(JAPANESE_PCS_CHAR_TABLE.get(c, "?") for c in sorted(ja_jp)))
print("english latin used:", " ".join(f"{c:02X}{PCS_CHAR_TABLE.get(c,'?')}:{en[c]}" for c in sorted(en)))
print("ja latin only:", " ".join(f"{c:02X}{PCS_CHAR_TABLE.get(c,'?')}:{ja_lat[c]}" for c in sorted(set(ja_lat) - set(en))))

# bytes still needed by English that stays English (entries not in the Japanese set)
rest = collections.Counter(); rest_ids = collections.defaultdict(list)
for e in ext:
    if e["id"] in texts: continue
    a = int(e["address"], 16)
    for c, jp in walk(rom[a:a + e["byte_length"]]):
        rest[c] += 1
        if len(rest_ids[c]) < 4: rest_ids[c].append(e["id"])
gone = sorted(set(en) - set(rest))
print("latin bytes freed because every English user is translated:", " ".join(f"{c:02X}{PCS_CHAR_TABLE.get(c,'?')}" for c in gone))
print("rare (<=60) still-English bytes:", " ".join(f"{c:02X}{PCS_CHAR_TABLE.get(c,'?')}:{rest[c]}" for c in sorted(rest) if rest[c] <= 60))
kana = collections.Counter()
for i, row in texts.items():
    b = inj["encode_text"](CM, inj["translation_for_injection"](row), plain_script=row["category"] == "plain_scripts")
    for c, jp in walk(b):
        if jp and 0x01 <= c <= 0xA0: kana[c] += 1
print("rarest kana:", " ".join(f"{JAPANESE_PCS_CHAR_TABLE[c]}:{n}" for c, n in sorted(kana.items(), key=lambda x: x[1])[:20]))
out["still_english_bytes"] = {f"{c:02X}": [PCS_CHAR_TABLE.get(c, "?"), rest[c], rest_ids[c]] for c in sorted(rest)}
out["kana_freq"] = {JAPANESE_PCS_CHAR_TABLE[c]: n for c, n in kana.most_common()}
(ROOT / "work/font/scan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

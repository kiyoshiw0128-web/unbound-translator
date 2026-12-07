#!/usr/bin/env python3
"""Throwaway prototype: single-byte kana on the Latin page.
    python3 work/font/probe.py            -> work/font/mapping.json, out/font-probe.gba
    python3 work/font/probe.py --card     -> also out/font-probe-card.gba (intro text = glyph card in all 5 fonts)
Base: out/unbound-ja-gym6.gba (md5 7e28d591...). Needs work/font/scan.json (scan.py)."""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "work/font"))
from lib.pcs_text import PCS_CHAR_TABLE, JAPANESE_PCS_CHAR_TABLE as JT, fc_arg_count
import fonts

GYM6_MD5 = "7e28d591a018add5eebd8c61beb12af3"
scan = json.loads((ROOT / "work/font/scan.json").read_text())
en_all = {int(k, 16) for k in scan["english_latin_bytes"]}
still_en = {int(k, 16): v[1] for k, v in scan["still_english_bytes"].items()}
ja_used = {int(k, 16) for k in scan["japanese_jp_page_bytes"]}

# ---- slots, in the order we are willing to spend them ----
FREE = [c for c in range(0xF7) if c not in en_all and c != 0xEF]          # EF = ▶ menu cursor, printed by code
rom0 = (ROOT / "rom/unbound.gba").read_bytes()
def blank(L):
    img = fonts.glyph_image(rom0, fonts.latin_tiles(rom0, "normal", L), "16x16")
    return not any(v in (1, 2) for v in img.getdata())
TIER_A = [c for c in FREE if blank(c)]                                     # empty glyph, no English user
TIER_B = [c for c in FREE if not blank(c)]                                 # vanilla accent/superscript glyph, no English user
TIER_C = [c for c in sorted(en_all - set(still_en)) if c not in (0x53, 0x54)]  # every English user is translated (keep PKMN)
# tier D: rare glyphs still used by English that stays English; the probe rewrites those bytes to a look-alike
D_FALLBACK = {0x01: 0xBB, 0x02: 0xBB, 0x03: 0xBB, 0x04: 0xBD, 0x05: 0xBF, 0x06: 0xBF, 0x07: 0xBF, 0x08: 0xBF,
              0x09: 0xC3, 0x0B: 0xC3, 0x0D: 0xC9, 0x10: 0xC9, 0x11: 0xCF, 0x12: 0xCF, 0x13: 0xCF, 0x14: 0xC8,
              0x15: 0xE7, 0x16: 0xD5, 0x17: 0xD5, 0x1A: 0xD9, 0x1C: 0xD9, 0x20: 0xDD, 0x21: 0xDD, 0x24: 0xE3,
              0x25: 0xE3, 0x68: 0xD5, 0xF1: 0xBB, 0xF2: 0xC9, 0xF3: 0xCF, 0xF4: 0xD5, 0xF5: 0xE3, 0xF6: 0xE9,
              0xAF: 0xAD, 0xB3: 0xB4, 0x36: 0xB8}
TIER_D = sorted(D_FALLBACK)
SLOTS = [(c, "A") for c in TIER_A] + [(c, "B") for c in TIER_B] + [(c, "C") for c in TIER_C] + [(c, "D") for c in TIER_D]

# ---- glyphs that need a slot: JP-page bytes with no Latin equivalent, most used first ----
SHARE = {"ヘ": "へ", "ベ": "べ", "ペ": "ぺ"}                                 # same shape in the JP font
freq = scan["kana_freq"]
jp_only = {0xAD: "。", 0xAE: "ー", 0xB1: "『", 0xB2: "』"}
counts = {"。": 8283, "ー": 5687, "『": 119, "』": 119}
need = [c for c in range(0x01, 0xA1)] + list(jp_only)
PARTNER = {v: k for k, v in SHARE.items()}
def uses(g):
    return counts[jp_only[g]] if g in jp_only else freq.get(JT[g], 0) + freq.get(PARTNER.get(JT[g], ""), 0)
need.sort(key=lambda g: -uses(g))
owners = [g for g in need if JT.get(g) not in SHARE]
mapping, fallback = {}, []
for g, (slot, tier) in zip(owners, SLOTS):
    mapping[g] = (slot, tier)
for g in owners[len(SLOTS):]:
    fallback.append(g)
for k, v in SHARE.items():
    kg = next(g for g in range(1, 0xA1) if JT[g] == k); vg = next(g for g in range(1, 0xA1) if JT[g] == v)
    if vg in mapping: mapping[kg] = mapping[vg]
    else: fallback.append(kg)
# JP-page bytes whose Latin byte is an acceptable rendering
PASS = {0x00: 0x00, 0xAB: 0xAB, 0xAC: 0xAC, 0xAF: 0xAD, 0xB0: 0xB0, 0xB5: 0xB5, 0xB6: 0xB6, 0xB7: 0xB7}
PASS.update({c: c for c in range(0xA1, 0xAB)}); PASS.update({c: c for c in range(0xB8, 0xF7)})


def to_single(b):
    """Re-encode one encoded string: drop FC15/FC16, kana -> Latin slot, unmapped kana keep a short FC15 run."""
    out, i, jp, fb = bytearray(), 0, False, False
    def end_fb():
        nonlocal fb
        if fb: out.extend(b"\xFC\x16"); fb = False
    while i < len(b):
        c = b[i]
        if c == 0xFF:
            end_fb(); out.append(c); break
        if c == 0xFC:
            n = 2 + fc_arg_count(b[i + 1])
            if b[i + 1] == 0x15: jp = True
            elif b[i + 1] == 0x16: jp = False
            else: end_fb(); out.extend(b[i:i + n])
            i += n; continue
        if c in (0xFD, 0xF7, 0xF8, 0xF9):
            end_fb(); out.extend(b[i:i + 2]); i += 2; continue
        if c in (0xFA, 0xFB, 0xFE) or not jp:
            end_fb(); out.append(c); i += 1; continue
        if c in mapping:
            end_fb(); out.append(mapping[c][0])
        elif c in PASS and not (1 <= c <= 0xA0):
            end_fb(); out.append(PASS[c])
        else:  # rare kana: stay on the JP page
            if not fb: out.extend(b"\xFC\x15"); fb = True
            out.append(c)
        i += 1
    return bytes(out)


def strlen(rom, a):
    return rom.index(0xFF, a) - a + 1


def patch_fonts(rom):
    for font in fonts.FONTS:
        wt = fonts.FONTS[font][1]
        for g, (slot, _) in mapping.items():
            for (d, n), (s, m) in zip(fonts.latin_tiles(rom, font, slot), fonts.jp_tiles(rom, font, g)):
                rom[d:d + n] = rom[s:s + m]
            rom[wt + slot] = fonts.jp_width(rom, font, g)


def rewrite_tier_d(rom):
    """Rare glyphs still used by English text: replace in place with the look-alike (same length)."""
    ext = json.loads((ROOT / "work/gym3/extracted.json").read_text())["entries"]
    n = 0
    for e in ext:
        a, L = int(e["address"], 16), e["byte_length"]
        if rom[a:a + L] != rom0[a:a + L]:
            continue  # translated or overwritten: not English any more at this address
        i, end = a, a + L
        while i < end and rom[i] != 0xFF:
            c = rom[i]
            if c == 0xFC: i += 2 + fc_arg_count(rom[i + 1]); continue
            if c in (0xFD, 0xF7, 0xF8, 0xF9): i += 2; continue
            if c in D_FALLBACK: rom[i] = D_FALLBACK[c]; n += 1
            i += 1
    return n


def reencode(rom, addr, slot_len=None):
    old = rom[addr:addr + strlen(rom, addr)]
    new = to_single(bytes(old))
    room = slot_len or len(old)
    assert len(new) <= room, (hex(addr), len(new), room)
    rom[addr:addr + room] = new.ljust(room, b"\xFF")
    return len(old), len(new)


def latin_bytes(text):
    """encode a kana string straight to single bytes (probe-only helper)."""
    inv = {JT[g]: s for g, (s, _) in mapping.items()}
    return bytes(inv[ch] if ch in inv else {" ": 0, "\n": 0xFE}[ch] if ch in " \n" else
                 next(k for k, v in PCS_CHAR_TABLE.items() if v == ch) for ch in text)


def main():
    rom = bytearray((ROOT / "out/unbound-ja-gym6.gba").read_bytes())
    assert hashlib.md5(rom).hexdigest() == GYM6_MD5
    patch_fonts(rom)
    nd = rewrite_tier_d(rom)
    report = {"tier_d_bytes_rewritten": nd, "strings": {}}
    for sid, addr in (("scr_1F0F64D intro", 0x1F0F64D), ("scr_1F0F874 name prompt", 0x1F0F874),
                      ("scr_1F0F9FA puzzle prompt", 0x1F0F9FA)):
        report["strings"][sid] = reencode(rom, addr)
    fire = 0xA4EB1A  # tbl_type_names_00010 FIRE, 7-byte fixed slot, English today
    rom[fire:fire + 7] = (latin_bytes("ほのお") + b"\xFF").ljust(7, b"\xFF")
    report["strings"]["FIRE type"] = ("FIRE", rom[fire:fire + 7].hex())
    (ROOT / "out/font-probe.gba").write_bytes(rom)
    report["md5"] = hashlib.md5(rom).hexdigest()
    if "--card" in sys.argv:
        card = bytearray(rom)
        kana = "".join(JT[g] for g in sorted(mapping) if 1 <= g <= 0xA0)
        body = bytearray()
        for fid in (2, 4, 5, 1, 0):  # normal, male, female, copy1, small
            body += bytes((0xFC, 0x06, fid)) + latin_bytes(f"{fid} ほのお ") + bytes([mapping[0xAD][0], mapping[0xAE][0]])
            for n, k in enumerate(range(0, len(kana), 20)):
                body += (b"\xFE" if n % 2 == 0 else b"\xFB") + latin_bytes(kana[k:k + 20])
            body += b"\xFB"
        body = body[:-1] + b"\xFF"
        # put the card in FF space and repoint the puzzle prompt (field message box, frame ~1800)
        start = 0x1FFE000  # throwaway: FF in both the clean and the gym6 ROM (asserted)
        assert all(x == 0xFF for x in card[start - 16:start + len(body) + 16]), "card space not free"
        assert all(x == 0xFF for x in rom0[start - 16:start + len(body) + 16]), "card space not free in EN"
        card[start:start + len(body)] = body
        old = (0x1F0F9FA + 0x08000000).to_bytes(4, "little"); new = (start + 0x08000000).to_bytes(4, "little")
        refs, j = [], card.find(old)
        while j != -1: refs.append(j); j = card.find(old, j + 1)
        for r in refs: card[r:r + 4] = new
        report["card"] = {"bytes": len(body), "at": hex(start), "repointed": [hex(r) for r in refs]}
        (ROOT / "out/font-probe-card.gba").write_bytes(card)
    m = {JT[g]: {"jp_byte": f"{g:02X}", "slot": f"{s:02X}", "tier": t, "was": PCS_CHAR_TABLE.get(s, "")}
         for g, (s, t) in sorted(mapping.items(), key=lambda x: x[1][0])}
    out = {"slots": {"A_blank_unused": len(TIER_A), "B_vanilla_glyph_unused": len(TIER_B),
                     "C_english_users_all_translated": len(TIER_C), "D_reclaimed_from_rare_english": len(TIER_D)},
           "mapping": m, "fallback_fc15": [JT[g] for g in fallback],
           "pass_through": {f"{k:02X}": f"{v:02X}" for k, v in PASS.items()}, "probe": report}
    (ROOT / "work/font/mapping.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({k: out[k] for k in ("slots", "fallback_fc15", "probe")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

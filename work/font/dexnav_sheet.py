"""Evidence for local_build/font/dexnav_patch.py, read back from a patched ROM (not from the plan).

    /usr/bin/python3 work/font/dexnav_sheet.py ROM.gba OUTDIR [CANVAS.bin TEXTHEX ...]

Follows the words the patch wrote (lookup -> table, 0x9D78F4 -> sheet, routine words -> steps) and
1. checks that every kana slot's table entry picks a tile equal to dexnav_patch.kana_tile(its JP glyph), and that every
   byte the original code drew still picks its base tile with step 4 (exit 1 otherwise);
2. writes OUTDIR/dexnav_lookup.png: per kana slot, the Latin small-font glyph the text engine draws for it (left) and the
   HUD tile the lookup picks (right), 16 per row in slot order;
3. writes OUTDIR/dexnav_hud.png: move + "/" and ability, drawn the way the stepped routine draws them (64 px canvases,
   pixel written over 0 or outline only), for sample species and the widest names;
4. prints the width audit: names whose drawn width passes their 64 px canvas;
5. for each CANVAS.bin TEXTHEX pair (work/font/dexnav_call.lua: the ROM's own routine run in mGBA on TEXTHEX), checks
   that the canvas equals the simulated drawing and writes OUTDIR/dexnav_emulated.png (emulated row, simulated row).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "local_build/font"))

import dexnav_patch as P  # noqa: E402
from lib.ja_kana_page import SLOT_TO_JP  # noqa: E402
from lib.pcs_text import decode_pcs  # noqa: E402

HUD_PAL = {0: (24, 40, 56), 1: (255, 255, 255), P.OUTLINE: (0, 0, 0)}
MOVES, N_MOVES, MOVE_LEN = 0xA40A10, 923, 13
ABILITIES, N_ABILITIES, ABILITY_LEN = 0xA36398, 293, 17
SLASH = 0xBA


def word(rom, at):
    return int.from_bytes(rom[at:at + 4], "little") - P.ROM_BASE


def read_back(rom):
    table_at = word(rom, P.LOOKUP[0] + 8)
    sheet_at = word(rom, P.SHEET_WORD)
    routine_at = word(rom, P.CALLS[0][0] + 4) - 1
    words = rom[routine_at + len(P.ROUTINE):routine_at + len(P.ROUTINE) + 24]
    steps_at = int.from_bytes(words[8:12], "little") - P.ROM_BASE
    assert int.from_bytes(words[0:4], "little") - P.ROM_BASE == table_at
    assert int.from_bytes(words[4:8], "little") - P.ROM_BASE == sheet_at
    return rom[table_at:table_at + 256], rom[sheet_at:sheet_at + 256 * P.TILE], rom[steps_at:steps_at + 256]


def check(rom, table, sheet, steps):
    bad = []
    for slot, jp in sorted(SLOT_TO_JP.items()):
        t = table[slot]
        if sheet[t * P.TILE:(t + 1) * P.TILE] != P.kana_tile(rom, jp) or steps[slot] != P.KANA_STEP:
            bad.append(f"slot {slot:#04x}")
    base = P.base_table()
    for b in range(256):
        if b in SLOT_TO_JP:
            continue
        if table[b] != base[b] or steps[b] != P.BASE_STEP:
            bad.append(f"byte {b:#04x}")
    if sheet[:P.BASE_TILES * P.TILE] != rom[P.BASE_SHEET:P.BASE_SHEET + P.BASE_TILES * P.TILE]:
        bad.append("base tiles")
    return bad


def tile_px(sheet, t):
    data = sheet[t * P.TILE:(t + 1) * P.TILE]
    return [[data[y * 4 + x // 2] >> 4 * (x & 1) & 15 for x in range(8)] for y in range(8)]


def draw(table, sheet, steps, text, width):
    """The stepped routine's canvas for `text` (bytes up to FF)."""
    rows = [[0] * width for _ in range(8)]
    x = 0
    for b in text:
        px = tile_px(sheet, table[b])
        for y in range(8):
            for c in range(8):
                v = px[y][c]
                if v and x + c < width and rows[y][x + c] in (0, P.OUTLINE):
                    rows[y][x + c] = v
        x += steps[b]
    return rows, x


def name(rom, at, length):
    raw = rom[at:at + length]
    return raw[:raw.index(0xFF)] if 0xFF in raw else raw


def put(img, rows, ox, oy, pal):
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            img.putpixel((ox + x, oy + y), pal.get(v, (255, 0, 255)))


def latin_small(rom, slot):
    """16x8 rows of the text engine's small-font glyph for a Latin slot (2bpp half-row tiles)."""
    at = 0x1EAF00 + 0x20 * slot
    out = []
    for half in (at, at + 0x10):
        for r in range(8):
            lo, hi = rom[half + 2 * r], rom[half + 2 * r + 1]
            out.append([(byte >> (2 * k)) & 3 for byte in (hi, lo) for k in range(3, -1, -1)])
    return out


def main():
    rom_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rom = rom_path.read_bytes()
    table, sheet, steps = read_back(rom)
    bad = check(rom, table, sheet, steps)
    print("lookup check:", "OK" if not bad else f"{len(bad)} wrong: {bad[:8]}")

    slots = sorted(SLOT_TO_JP)
    cols, cell = 16, 22
    img = Image.new("RGB", (cols * cell, (len(slots) + cols - 1) // cols * 14), (200, 230, 255))
    text_pal = {0: (255, 255, 255), 1: (0, 0, 0), 2: (160, 160, 160), 3: (255, 255, 255)}
    for i, slot in enumerate(slots):
        ox, oy = (i % cols) * cell, (i // cols) * 14
        put(img, latin_small(rom, slot)[1:13], ox, oy + 1, text_pal)
        put(img, tile_px(sheet, table[slot]), ox + 10, oy + 4, HUD_PAL)
    img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(out / "dexnav_lookup.png")

    moves = [name(rom, MOVES + i * MOVE_LEN, MOVE_LEN) for i in range(N_MOVES)]
    abilities = [name(rom, ABILITIES + i * ABILITY_LEN, ABILITY_LEN) for i in range(N_ABILITIES)]
    widths = {"move/": [(draw(table, sheet, steps, m + bytes([SLASH]), 64)[1], m) for m in moves],
              "ability": [(draw(table, sheet, steps, a, 64)[1], a) for a in abilities]}
    for kind, ws in widths.items():
        over = sorted(w for w in ws if w[0] > 64)
        print(f"{kind}: max {max(ws)[0]} px, {len(over)} over 64 px:",
              [decode_pcs(m + b'\xff', kana_page=True).text for _, m in over[-8:]])

    samples = [(33, 0), (55, 1), (85, 8), (1, 64)]   # move id, ability id
    widest_move = max(range(N_MOVES), key=lambda i: widths["move/"][i][0])
    widest_ability = max(range(N_ABILITIES), key=lambda i: widths["ability"][i][0])
    samples.append((widest_move, widest_ability))
    hud = Image.new("RGB", (240, 12 * len(samples) + 4), HUD_PAL[0])
    for k, (m, a) in enumerate(samples):
        rows, w = draw(table, sheet, steps, moves[m] + bytes([SLASH]), 64)
        put(hud, rows, 64, 4 + 12 * k, HUD_PAL)
        x = 64 + min(w, 64)
        put(hud, draw(table, sheet, steps, abilities[a], 64)[0], x, 4 + 12 * k, HUD_PAL)
    ImageDraw.Draw(hud).rectangle((175, 0, 190, hud.height), outline=(255, 200, 0))   # sight sprite position
    hud.resize((hud.width * 4, hud.height * 4), Image.NEAREST).save(out / "dexnav_hud.png")

    pairs = list(zip(sys.argv[3::2], sys.argv[4::2]))
    if pairs:
        emu = Image.new("RGB", (72, 20 * len(pairs)), HUD_PAL[0])
        for k, (canvas_path, text_hex) in enumerate(pairs):
            canvas = Path(canvas_path).read_bytes()
            got = [[canvas[(x >> 3) * 32 + y * 4 + (x & 7) // 2] >> 4 * (x & 1) & 15 for x in range(64)] for y in range(8)]
            text = bytes.fromhex(text_hex)
            want = draw(table, sheet, steps, text[:text.index(0xFF)], 64)[0]
            same = got == want
            bad += [] if same else [f"canvas {canvas_path}"]
            print(f"emulated {canvas_path}: {'equals' if same else 'DIFFERS from'} the simulated drawing of {text_hex}")
            put(emu, got, 4, 20 * k + 1, HUD_PAL)
            put(emu, want, 4, 20 * k + 10, HUD_PAL)
        emu.resize((emu.width * 6, emu.height * 6), Image.NEAREST).save(out / "dexnav_emulated.png")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

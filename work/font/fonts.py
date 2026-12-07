"""Throwaway: Unbound (BPRE/CFRU) font tables, read from the DecompressGlyph_* literal pools at ROM 0x6480-0x6B08.
Glyph data is the FireRed 2bpp 'half-row' format (DecompressGlyphTile): 16 bytes per 8x8 tile, raw-copyable between
Latin and Japanese sheets of the same font."""
from PIL import Image

# name: (latin glyphs, latin widths, japanese glyphs, japanese widths or None (fixed), kind)
FONTS = {
    "small":   (0x1EAF00, 0x1EEF00, 0x1EF100, None,     "8x16"),   # FONT_SMALL (0), JP fixed width 8
    "copy1":   (0x1F3100, 0x1FB100, 0x1FB300, None,     "16x16"),  # FONT_NORMAL_COPY_1 (1); JP page = 8x16 'tall'
    "normal":  (0x1FF300, 0x207300, 0x207500, 0x20F500, "16x16"),  # FONT_NORMAL (2) and FONT_NORMAL_COPY_2 (3)
    "male":    (0x20F618, 0x217618, 0x217818, 0x21F818, "16x16"),  # FONT_MALE (4)
    "female":  (0x21F930, 0x227930, 0x227B30, 0x22FB30, "16x16"),  # FONT_FEMALE (5)
}


def latin_tiles(rom, font, L):
    """byte ranges of the Latin glyph's tiles in sheet order (TL, TR, BL, BR) or (top, bottom)."""
    base = FONTS[font][0]
    if FONTS[font][4] == "8x16":
        o = base + 0x20 * L
        return [(o, 16), (o + 0x10, 16)]
    o = base + 0x40 * L
    return [(o, 16), (o + 0x10, 16), (o + 0x20, 16), (o + 0x30, 16)]


def jp_tiles(rom, font, g):
    base = FONTS[font][2]
    if font in ("small",):
        o = base + 0x200 * (g >> 4) + 0x10 * (g & 0xF)
        return [(o, 16), (o + 0x100, 16)]
    if font == "copy1":  # tall JP is 8x16 like small; we copy from the normal JP sheet instead
        base = FONTS["normal"][2]
    o = base + 0x200 * (g >> 3) + 0x20 * (g & 7)
    return [(o, 16), (o + 0x10, 16), (o + 0x100, 16), (o + 0x110, 16)]


def jp_width(rom, font, g):
    if font == "small":
        return 8
    w = FONTS["normal" if font == "copy1" else font][3]
    return 10 if g == 0 else rom[w + g]


def decode_tile(b):
    """16 bytes -> 8x8 list of 2-bit values. Each row: 2nd byte = left 4 px, pixel 0 in its top bits (checked visually on 'A')."""
    rows = []
    for r in range(8):
        lo, hi = b[2 * r], b[2 * r + 1]
        px = []
        for byte in (hi, lo):
            for k in range(3, -1, -1):
                px.append((byte >> (2 * k)) & 3)
        rows.append(px)
    return rows


def glyph_image(rom, tiles, kind):
    w = 8 if kind == "8x16" else 16
    img = Image.new("P", (w, 16))
    img.putpalette([255, 255, 255, 0, 0, 0, 160, 160, 160, 255, 255, 255] + [0] * 756)
    pos = [(0, 0), (0, 8)] if kind == "8x16" else [(0, 0), (8, 0), (0, 8), (8, 8)]
    for (o, n), (x, y) in zip(tiles, pos):
        for r, row in enumerate(decode_tile(rom[o:o + n])):
            for c, v in enumerate(row):
                img.putpixel((x + c, y + r), v)
    return img


def sheet(rom, font, ids, getter, scale=3, cols=16):
    kind = "8x16" if font == "small" or getter is jp_tiles and font == "small" else "16x16"
    cw = (8 if kind == "8x16" else 16) + 2
    rows = (len(ids) + cols - 1) // cols
    out = Image.new("RGB", (cols * cw, rows * 18), (200, 230, 255))
    for i, g in enumerate(ids):
        out.paste(glyph_image(rom, getter(rom, font, g), kind).convert("RGB"), ((i % cols) * cw, (i // cols) * 18))
    return out.resize((out.width * scale, out.height * scale), Image.NEAREST)

# Single-byte kana on the Latin page (step 1 probe, 案)

Goal: drop the `FC15 … FC16` page switch so that kana cost 1 byte each and short fixed slots can hold Japanese.
Status: the probe works. Everything here is throwaway (`work/font/`, `out/font-probe*.gba`). Nothing is committed.

## Result

- `out/font-probe.gba` (md5 `d80b7efb…`) is built from `out/unbound-ja-gym6.gba`. It patches the glyphs and widths of
  all five Latin font sheets and re-encodes four strings as single bytes. The strings are the intro text
  `scr_1F0F64D`, the name prompt `scr_1F0F874`, the puzzle prompt `scr_1F0F9FA` and FIRE = `ほのお`
  (`7E 18 4B FF` in the 7-byte slot at `0xA4EB1A`, which was English before).
- The bridge check passes for gender 0 and gender 1 with 0 overflows. `check_capacity.py` reports 0 entries too long.
- Screenshots: `evidence/compare_base_vs_probe.png` has three rows: gym6, the probe as a boy, and the probe as a girl.
  The page-switched strings and the single-byte strings render side by side.
- `evidence/card_contact.png` comes from `out/font-probe-card.gba`. In that ROM the puzzle prompt points to a glyph
  card that shows every mapped kana, plus `ほのお`, in fonts 2, 4, 5, 1 and 0 (switched with `FC 06 xx`).
  All glyphs are legible, including the small font.
- Re-encoding the whole Japanese set (12,696 entries) shrinks it from 469,116 to 411,032 bytes, a 12.4% cut
  (`savings.py`). Only 13 fallback runs remain.

## Fonts (ROM addresses from the `DecompressGlyph_*` literal pools, 0x6480–0x6B08)

| font id | Latin glyphs | Latin widths | JP glyphs used as the source |
|---|---|---|---|
| 0 small (8x16, 0x20 B/glyph) | 1EAF00 | 1EEF00 | small JP 1EF100, width 8 |
| 1 normal copy 1 (16x16, 0x40 B) | 1F3100 | 1FB100 | normal JP 207500 + its widths |
| 2/3 normal | 1FF300 | 207300 | normal JP 207500, widths 20F500 |
| 4 male | 20F618 | 217618 | male JP 217818, widths 21F818 |
| 5 female | 21F930 | 227930 | female JP 227B30, widths 22FB30 |

All sheets use the same 2bpp half-row format, so the probe copies glyph tiles raw with no conversion
(`fonts.py`). The glyph tables hold 512 entries, and ids 0x00–0xFF are the Latin page. The free slots in all five
sheets are either blank or hold vanilla FireRed glyphs, so Unbound has no custom art there. The bold JP font and
Braille (font 6) have no Latin page and are untouched.

## Mapping (`mapping.json`)

Each glyph is ranked by how often the Japanese set uses it, and the most-used glyph gets the safest slot.

- A, 91 slots: blank glyph, no text uses it.
- B, 21 slots: vanilla glyph (ç ë ò ¿ ¡ superscripts, and so on) that no extracted text uses.
- C, 6 slots: `=` and the Po/Ke/Bl/Lo/Ck tiles. All their English users are already translated.
  PK and MN stay.
- D, 35 slots: rare glyphs that English text still uses, namely 32 accented letters, `‧`, `‘` and `;`.
  The probe rewrites those 162 bytes in place to look-alikes (À→A, ö→o, ‘→’ and so on).

Kept: space, digits, A–Z, a–z, é, `! ? . - … “ ” ’ , $ * / : % ( ) & + ♂ ♀`, Lv, PK and MN, the arrows,
`< >`, and `▶` (0xEF, printed by code as the menu cursor). The 153 slots hold `。 ー 『 』` and 157 kana
glyphs. `ヘ ベ ペ` share the slots of `へ べ ぺ` because the shapes are the same.
`ぢ ぇ ヲ ぅ ヂ ぃ ぉ ヅ` have no slot. Together they occur 13 times in the Japanese set, and they keep a short
`FC15 x FC16` run. The JP full-width space becomes the Latin space (6 px instead of 10 px). `！ ？ ‥ 円` become
`! ? … $`, which also fixes `No$GBA` rendering as `No円GBA`.

## What can still break

- The DexNav HUD (the bar shown in the field while sneaking up on a Pokémon) prints the chain text, `<move>/` and
  the ability with its own sprite font (OutlinedFontDraw 0x9D7620, 95-tile sheet 0xACAE6C, 4 px per letter, bytes
  outside digits/A–z/13 marks draw tile 9). The DexNav menu screen itself uses the normal text fonts.
  Fixed by `local_build/font/dexnav_patch.py` (run by `build.sh`), after haritos90/unbound-tl's `dexnav-hud`:
  a 256-byte byte→tile table (12-byte lookup patch at 0x9D7674), the sheet repointed to base + 153 kana tiles
  (the small JP font, 8×8 with its drop shadow), and unbound-tl's stepped routine (calls at 0x9D7620, 0x9D8C94)
  so kana step 8 px while English keeps the original 4 px code. Evidence: `work/font/dexnav_sheet.py`
  (read-back check, glyph pairs, width audit) and `work/font/dexnav_call.lua` (runs the ROM's routine in mGBA).
  Limits: 97 of 923 moves have 8 kana, so `/` falls off the 64 px move canvas; かみなりのいななき is clipped;
  long move + ability pairs run under the sight icon; ばかぢから keeps an `FC15` run and draws wrong glyphs.
- Naming-screen keyboard (rows at 0x3E22D0): the symbols page contains `‘` (0xB3), which is tier D and now
  draws `ぽ`. Step 2 should change that key to `’` or keep 0xB3. The keyboard cannot type kana. Kana pages are
  optional later work.
- Code-printed strings that the extraction does not cover. The probe keeps every glyph that vanilla code prints
  (▶, Lv, PKMN, arrows). The superscripts 0x2C, 0x84 and 0xA0 are spent in tier B. They appear only in FRLG
  item and Union Room data, which is a small risk.
- Text that stays English loses its accents (tier D), for example the foreign-language NPC lines around
  `scr_109F0xx`. `é` and `Pokémon` are unaffected. Without tier D, 8 + 35 = 43 more kana would fall back to
  `FC15`.
- Centered text (the intro) shifts a little because the space is narrower. Layout rules that assumed a 10 px space
  must use 6 px.

## Step 2 (full switch), estimate 2–3 agent days

1. Encoder (`lib/pcs_text.py` `Charmap("ja")`): kana map to slots regardless of `[japanese]`/`[latin]`. Those
   tokens become no-ops, except around the 8 fallback kana. Update `lib/gen3_font.py` widths, the tests, and a
   fixture per tier. (0.5 day)
2. Font patch and tier-D rewrite as `patches/ja/*.py`, the project convention for language runtime changes,
   driven by `mapping.json`. Also fix the keyboard `‘`. (0.5 day)
3. Rebuild: `rebuild_from_inventory.py` and `work/gym3/build.py` assert the payload SHA-256 values of the 2,403
   entries and the base MD5 `ddaa2cff`. Both change. Re-derive the 2,403 payloads (all shrink, so in-place stays
   in place) and record the new hashes. Rerun gym3 and gym6 through `check_batch` with the new widths. Re-encoding
   is mechanical and takes minutes. (0.5–1 day, mostly proofs)
4. Capacity audit: rerun `check_capacity.py` and the overflow audit. Then translate what was left English only
   for size: type names, short battle words, box names, trade OT names and default player names. This last part
   is translation work, not engineering. (0.5–1 day)
5. Bridge check on both genders, plus a menu, summary and battle pass with the driver.

Risks: unknown code-only strings using a spent slot (mitigation: a screenshot pass of menus, summary, battle and
PC), the DexNav HUD, and English accent loss. If English text is to keep its accents, drop tier D and accept 43
fallback kana.

#!/usr/bin/env python3
"""Regenerates work/gym3/SELECTION.md (method text + maps per segment + COUNTS.md). Run after report_counts.py."""
import json, collections
from pathlib import Path
import os
assert os.environ.get('GYM', 'gym3') == 'gym3', 'the round method text is round-specific: gym6 uses make_selection_md6.py'
W = Path(__file__).resolve().parent
sel = json.loads((W / 'selection.json').read_text()); inc = sel['meta']['included_maps']
by = collections.defaultdict(lambda: collections.defaultdict(list))
for k, v in sorted(inc.items()):
    nm = v['name'] if not k.startswith('map_000_') else 'shared interiors (Pokemon Center / Mart)'
    by[v['segment']][nm].append(k.replace('map_', ''))
crash = sel['meta']['crash_excluded']
head = '''# gym3 selection: what was chosen and why (Stage A)

Counts per group/segment (after removing the 2,403 applied entries, 3 keep-English credits, the crash-related entries and
Pokedex-only text) are at the bottom and in COUNTS.md. IDs per group: targets.json. Per-entry facts (segment, maps, roles,
relocation, FA segments): selection.json.

## How the story range was decided

1. **Gym order** from the ROM's own text (web wikis were unreachable, Cloudflare): Gym Leader boards `scr_1F1EBCA` / `scr_1F1EC48` /
   `scr_1F1ECC0` list Dresco, Crater, Blizzard, Fallshore, Dehara, Antisis, Polder, Redwood; badge lines `scr_1F15FAA` (Leaf Badge, Mirskle),
   `scr_1F16852` (Vision Badge, Vega), `scr_1F171F2` (Wings Badge, Alice). Badge 1 = **Dresco Town**, 2 = **Crater Town**, 3 = **Blizzard City**.
2. **Map names** come from the ROM's live map table, decoded with the repo's Phase 7B code (XOR group table 0x00B70498; region section - 88 ->
   name table 0x003F1CAC). All 645 maps got their warps/connections, script roots (objects, coord/level scripts, bg events) and every text
   the static script walk reaches (`mapscan.py`, built on `scripts/build_ja_phase7_story_attribution.py`).
3. **Route** (`routes.json`): Frozen Heights -> Route 1 -> Bellin Town -> (Icicle Cave) -> Route 2 -> Dresco Town (warp graph);
   Dresco -> Route 4 -> Route 5 -> Crater Town (warp graph); Crater -> Valley Cave/Route 6 -> Route 7 -> Frost Mountain -> Route 8 -> Blizzard City
   (text `scr_1EED4EB` gives this order; Valley Cave needs the badge-2 per `scr_750D8E`). Dead-end or bridging side areas
   (Flower Paradise + Route 3 off Dresco; Cinder Volcano, Grim Woods, Pokemon Day Care in the Route 4/5 area; Icy Hole, Frozen Forest, Frozen Tomb
   around Blizzard) are included in the segment of the town they hang off. Names that belong to later content (Route 9/13/14/15, Tehl, Vivill,
   Dehara, Auburn Waterway, KBT Expressway, Hidden Grotto, Old Map, Battle*, Cube*, Shadow Base ...) are excluded. The raw warp graph is not
   used to cut the range: it is connected through shortcuts and the 29-warp hub map 004_009 (excluded), so cuts follow the evidence above.
   This is a judgement call at the edges; see "open risks" in the report.
4. **Start**: `map_000_005` (NEW GAME intro, settings, difficulty prompts) and `map_031_005` (prologue cutscene: war legend, "Present Day").
   The Hoopa cutscene hosts (`003_096`, `002_055`, `003_088`) contribute only the prologue block 0x01F11000-0x01F11E00.
5. **Shared interiors**: group-0 maps `000_000/001/004` (Pokemon Center, Mart, ...) when an included map warps into them.
6. **Text reached** = static walk of each script root (call/goto/trainerbattle, bounded) -> entries by pointer operand. Two extensions over the
   Phase 7B decoder (own evidence, logged in the audit trail): opcode `0x81` is read as a 1-byte prefix (after the change only 13 new parser stops
   appear, the command stream stays decodable) and CFRU `trainerbattle` modes 13/14/15 are decoded (layout from `001_extract_unbound_text.py`).
   Map->text references rose from 9,532 to 13,257. **Tier B** (`ref_tier: "B"`): pointer owner within 64 bytes after a remaining parser stop in an
   included map and not inside any decoded instruction (guess, high recall).
7. **Menu-type scope** = all unapplied entries of: names (Pokemon/move/item/ability/nature/type/habitat/map/trainer class/form/day),
   descriptions (move/item/ability), battle_messages/move_learning, every `menu_*`, setting/start-menu/trade text, missions, plus trainer
   names for trainer ids that appear in included scripts. Pokedex text is not in the requested list: kept only where PokeAPI `ja-hrkt`
   fits as-is (93 entries); 733 non-fitting Pokedex entries are dropped.

## Excluded / flagged
* **Crash** (docs/ja-phase7-runtime-crash-*.md): ''' + ', '.join(f'`{i}`' for i in crash) + '''.
  `scr_1F1194E` is the 437-byte Hoopa bridge text (owner 0x01E7093B) whose bytes match RAM 0x02039600 before the callback was overwritten; the
  other six are the him/he/son / her/she/daughter strings the scene's helper writes into buffer3/1/2. All stay English. Other scene lines
  (`scr_1F11888` selected; `scr_1F118D6`, `scr_1F11B03`, `scr_1F11B0E` already applied) are unchanged policy. Cause is not proven (English ROM was never compared).
* The 53 "story batch 01" entries (docs/ja-phase7-story-batch01-*) were never injected or played; many are prologue lines selected here
  with their old drafts as `prior_draft`.
* 10+ type names have a 7-byte slot (= 2 kana); translators may `skip`.
* PokeAPI glyph fixes: `ヴ` -> `ブ/バ/ビィ`, `・` -> `‧` (not on the kana page).

## Maps per segment (map ids are `map_<group>_<index>`)
'''
out = [head]
for s, lab in sel['meta']['segments'].items():
    out.append(f'\n### {s}: {lab}\n')
    for nm, ids in sorted(by[s].items()):
        out.append(f'- {nm}: {len(ids)} map(s) ({", ".join(ids[:14])}{" ..." if len(ids) > 14 else ""})')
out.append('\n')
out.append((W / 'COUNTS.md').read_text())
(W / 'SELECTION.md').write_text('\n'.join(out))
print('SELECTION.md written')

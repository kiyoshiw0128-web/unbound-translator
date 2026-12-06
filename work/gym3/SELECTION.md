# gym3 selection: what was chosen and why (Stage A)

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
* **Crash** (docs/ja-phase7-runtime-crash-*.md): `scr_1F1194E`, `scr_1F41B12`, `scr_1F8BEE7`, `scr_1F8DD33`, `scr_1FA7652`, `tbl_gendered_dialogue_fragments_00037_1F41B0E`, `tbl_gendered_dialogue_fragments_00048_1FA764E`.
  `scr_1F1194E` is the 437-byte Hoopa bridge text (owner 0x01E7093B) whose bytes match RAM 0x02039600 before the callback was overwritten; the
  other six are the him/he/son / her/she/daughter strings the scene's helper writes into buffer3/1/2. All stay English. Other scene lines
  (`scr_1F11888` selected; `scr_1F118D6`, `scr_1F11B03`, `scr_1F11B0E` already applied) are unchanged policy. Cause is not proven (English ROM was never compared).
* The 53 "story batch 01" entries (docs/ja-phase7-story-batch01-*) were never injected or played; many are prologue lines selected here
  with their old drafts as `prior_draft`.
* 10+ type names have a 7-byte slot (= 2 kana); translators may `skip`.
* PokeAPI glyph fixes: `ヴ` -> `ブ/バ/ビィ`, `・` -> `‧` (not on the kana page).

## Maps per segment (map ids are `map_<group>_<index>`)


### seg1: start -> badge 1 (Dresco Town, Mirskle, Leaf Badge)

- Bellin Town: 8 map(s) (001_056, 003_068, 005_000, 005_002, 005_003, 005_005, 005_006, 037_001)
- Dresco Town: 13 map(s) (003_071, 007_000, 007_001, 007_002, 007_003, 007_004, 007_005, 007_006, 007_007, 007_008, 007_009, 007_010, 007_011)
- Flower Paradise: 4 map(s) (001_004, 001_005, 001_006, 001_073)
- Frozen Heights: 11 map(s) (003_066, 004_000, 004_001, 004_002, 004_003, 004_004, 004_005, 004_006, 004_007, 004_008, 031_005)
- Icicle Cave: 10 map(s) (001_028, 001_093, 043_000, 043_001, 043_002, 043_003, 043_004, 043_005, 043_006, 043_007)
- Route 1: 1 map(s) (003_067)
- Route 2: 1 map(s) (003_069)
- Route 3: 1 map(s) (003_070)
- shared interiors (Pokemon Center / Mart): 3 map(s) (000_001, 000_004, 000_005)

### seg2: badge 1 -> badge 2 (Crater Town, Vega, Vision Badge)

- Cinder Volcano: 14 map(s) (001_029, 001_046, 001_047, 001_048, 001_049, 001_050, 001_051, 001_052, 001_053, 001_054, 006_012, 045_003, 045_004, 045_005)
- Crater Town: 11 map(s) (002_013, 003_074, 006_002, 006_003, 006_004, 006_006, 006_007, 006_008, 006_009, 006_010, 006_011)
- Grim Woods: 1 map(s) (045_001)
- Pokémon Day Care: 2 map(s) (001_094, 045_002)
- Route 4: 2 map(s) (002_027, 003_072)
- Route 5: 2 map(s) (003_073, 045_006)
- shared interiors (Pokemon Center / Mart): 1 map(s) (000_000)

### seg3: badge 2 -> badge 3 (Blizzard City, Alice, Wings Badge)

- Blizzard City: 19 map(s) (003_078, 006_001, 015_000, 015_002, 049_000, 049_001, 049_002, 049_003, 049_004, 049_005, 049_006, 049_007, 049_008, 049_009 ...)
- Frost Mountain: 4 map(s) (001_026, 048_001, 050_000, 050_001)
- Frozen Forest: 1 map(s) (001_081)
- Frozen Tomb: 2 map(s) (002_033, 002_052)
- Icy Hole: 2 map(s) (002_000, 002_014)
- Route 6: 2 map(s) (003_075, 048_003)
- Route 7: 3 map(s) (003_076, 048_000, 048_002)
- Route 8: 1 map(s) (003_077)
- Valley Cave: 5 map(s) (001_027, 047_000, 047_001, 047_002, 047_003)


# gym3 target counts (Stage A)

## Excluded before selection
- applied: 2403
- applied_alias_overlap: 0
- keep_english: 3 (tbl_credits_text_00001_41D3D8, tbl_credits_text_00003_41D414, tbl_credits_text_00005_41D448)
- crash: 7 (tbl_gendered_dialogue_fragments_00037_1F41B0E, tbl_gendered_dialogue_fragments_00048_1FA764E, scr_1F1194E, scr_1F41B12, scr_1F8BEE7, scr_1F8DD33, scr_1FA7652)
- no_text: 11
- out_of_scope: 14260
- PokeAPI-valid Pokedex-only entries dropped (text did not fit): 733

## Story/dialogue (entries referenced by scripts of the included maps) -- to translate
| segment | entries | of which FA-segmented | Tier B (guessed after parser stop) | maps (ids) | map names |
|---|---:|---:|---:|---:|---|
| seg1: start -> badge 1 (Dresco Town, Mirskle, Leaf Badge) | 637 | 207 | 4 | 52 | Bellin Town, Dresco Town, Flower Paradise, Frozen Heights, Icicle Cave, Route 1, Route 2, Route 3, shared Pokemon Center/Mart interiors (group 0) |
| seg2: badge 1 -> badge 2 (Crater Town, Vega, Vision Badge) | 459 | 120 | 6 | 33 | Cinder Volcano, Crater Town, Grim Woods, Pokémon Day Care, Route 4, Route 5, shared Pokemon Center/Mart interiors (group 0) |
| seg3: badge 2 -> badge 3 (Blizzard City, Alice, Wings Badge) | 368 | 86 | 5 | 39 | Blizzard City, Frost Mountain, Frozen Forest, Frozen Tomb, Icy Hole, Route 6, Route 7, Route 8, Valley Cave |
| total | 1464 | | | 124 | |

## Menu-type / names / battle / items / moves / abilities -- all unapplied entries in scope
| subgroup | selected | PokeAPI prefilled (skip translators) | to translate |
|---|---:|---:|---:|
| battle | 466 | 0 | 466 |
| descriptions | 1816 | 328 | 1488 |
| menu | 382 | 0 | 382 |
| mission | 116 | 0 | 116 |
| names | 3174 | 2583 | 591 |
| pokedex_prefill_only | 93 | 93 | 0 |
| trainer_names | 116 | 0 | 116 |
| total | 6163 | 3004 | 3159 |

## UI by category (to translate only)
- ability_descriptions: 195
- ability_names: 32
- battle_messages: 465
- day_names: 7
- habitat_names: 6
- item_descriptions: 650
- item_names: 85
- map_names: 76
- menu_battle: 37
- menu_common: 6
- menu_cube: 2
- menu_cube_system: 9
- menu_game_settings: 38
- menu_item_storage: 4
- menu_link_controls: 43
- menu_list_labels: 141
- menu_options: 6
- menu_pause: 1
- menu_pc: 43
- menu_pokemon: 3
- menu_pokemon_options: 2
- menu_pokemon_summary: 13
- menu_saving_messages: 1
- menu_shop: 1
- menu_standalone_labels: 1
- menu_trainer_card: 14
- mission_descriptions: 39
- mission_log: 7
- mission_names: 48
- mission_objectives: 22
- move_descriptions: 643
- move_learning: 1
- move_names: 188
- pokedex_form_names: 19
- pokemon_names: 69
- setting_names: 14
- start_menu_labels: 3
- trainer_classes: 91
- trainer_names: 116
- type_names: 18

Batches by kind: story/seg1=6, story/seg2=4, story/seg3=4, ui/-=27
## Batches: 41, entries to translate 4623; prefilled 3004

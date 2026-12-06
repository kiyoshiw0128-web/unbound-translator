# gym6 selection: badges 4-6 (Stage A)

Same method as work/gym3/SELECTION.md (static script walk per map, region-name map sets, ROM-text evidence). Differences:

1. **Gym order** from ROM text: badge lines `scr_1F17835` Fall Badge / Mel / Fallshore City (4), `scr_1F17E86` Battery Badge / Galavan /
   Dehara City (5), `scr_1F184CD` Ring Badge / Big Mo / Antisis City (6). ROM badge-line order is Leaf, Vision, Wings, Fall, Battery, Ring,
   Swamp, Time (Polder, Redwood = 7, 8), and the Gym Leader boards list Dresco, Crater, Blizzard, Fallshore, Dehara, Antisis, Polder, Redwood.
2. **Routes** (`routes.json`, evidence listed there): Route 9 -> Tehl Town -> Route 10 -> Fallshore (4); Route 11 -> Epidimy / Tarmigan Town
   (Mega Evolution, Thundercap Mt., Shadow Base) -> Route 12 -> Dehara (5); Route 13/14 + Ruins of Void (needs Surf) -> Vivill Town ->
   Great Desert -> Gurun Town -> Route 16 -> Antisis (6). Leader / town per segment is firm; the side areas are judgement calls (see report).
3. **Scope** = story/dialogue text referenced from the scripts of those maps + trainer names for the new trainer ids. Menus, names, items,
   moves, abilities were finished in gym3 (`ui_scope: false`).
4. **Excluded**: everything gym3 already translated (7,577 ids: filled answers + PokeAPI prefills), the 2,403 applied entries, 3 keep-English
   credits, the 7 crash-related entries, no-text entries.
5. **seg3b (gym3 backfill)**: entries whose pointer owner lies 65-256 bytes after a parser stop inside a gym3 map and that no gym3 or
   gym6 map decodes (`ref_tier: "C"`, guessed; gym3 used a 64-byte window). 29 entries are left after exclusions.
6. Batch context shows gym3's Japanese for neighbouring lines (`ja_applied`), so tone and names carry over.

## Maps per segment (map ids are `map_<group>_<index>`)


### seg3b: gym3-range backfill (pointer owners 65-256 bytes after a parser stop in the gym3 maps)

- (no maps: entries come from the gym3 maps)

### seg4: badge 3 -> badge 4 (Fallshore City, Mel, Fall Badge)

- Auburn Waterway: 2 map(s) (003_082, 003_083)
- Autl Woods: 2 map(s) (001_119, 001_120)
- Cave of Being: 1 map(s) (001_082)
- Fallshore City: 20 map(s) (002_056, 003_044, 003_084, 014_000, 014_001, 014_002, 014_003, 014_004, 014_005, 014_006, 014_007, 014_008, 014_009, 014_010 ...)
- KBT Expressway: 15 map(s) (002_058, 003_008, 003_026, 003_027, 003_060, 046_000, 046_001, 046_002, 046_003, 046_004, 046_005, 046_006, 046_007, 046_008 ...)
- Route 10: 1 map(s) (003_081)
- Route 9: 3 map(s) (003_079, 051_000, 051_001)
- Tehl Town: 7 map(s) (003_080, 008_000, 008_001, 008_002, 008_003, 008_004, 008_005)
- Underground Pass: 2 map(s) (001_031, 001_032)

### seg5: badge 4 -> badge 5 (Dehara City, Galavan, Battery Badge)

- Cliff Cave: 4 map(s) (002_034, 052_000, 052_001, 052_002)
- Dehara City: 20 map(s) (003_089, 010_007, 010_008, 010_009, 010_010, 010_011, 010_012, 010_013, 010_015, 010_016, 010_017, 010_018, 010_019, 010_020 ...)
- Dehara Dept.: 7 map(s) (010_000, 010_001, 010_002, 010_003, 010_004, 010_005, 010_006)
- Epidimy Town: 10 map(s) (003_086, 011_001, 011_004, 011_005, 011_006, 011_007, 011_008, 011_009, 011_010, 011_011)
- Fullmoon Island: 2 map(s) (001_000, 001_001)
- Game Corner: 1 map(s) (010_014)
- Newmoon Island: 2 map(s) (001_002, 001_003)
- Route 11: 1 map(s) (003_085)
- Route 12: 3 map(s) (003_088, 018_000, 023_000)
- Shadow Base: 9 map(s) (001_042, 001_043, 001_044, 001_045, 004_010, 004_011, 004_012, 031_006, 049_012)
- Tarmigan Mansion: 4 map(s) (001_059, 001_060, 001_061, 001_062)
- Tarmigan Town: 10 map(s) (002_036, 003_087, 012_001, 012_002, 012_003, 012_004, 012_005, 012_006, 012_007, 012_008)
- Thundercap Mt.: 21 map(s) (001_010, 001_011, 001_025, 001_096, 001_097, 002_041, 003_011, 003_032, 003_103, 053_000, 053_001, 053_002, 053_003, 053_004 ...)
- shared interiors (group 0): 5 map(s) (000_000, 000_001, 000_002, 000_003, 000_004)

### seg6: badge 5 -> badge 6 (Antisis City, Big Mo, Ring Badge)

- Antisis City: 31 map(s) (002_054, 003_037, 003_102, 006_000, 011_002, 011_003, 015_001, 016_000, 017_000, 018_001, 022_000, 022_001, 023_002, 025_000 ...)
- Antisis Port: 4 map(s) (002_035, 019_000, 054_007, 054_008)
- Antisis Sewers: 5 map(s) (001_068, 001_069, 001_070, 001_071, 001_072)
- Desert Ruins: 2 map(s) (002_032, 002_051)
- Ferrothorn Turf: 14 map(s) (002_030, 002_042, 002_043, 002_044, 002_045, 002_046, 002_047, 023_001, 054_017, 054_018, 054_019, 054_020, 054_021, 054_022)
- Great Desert: 6 map(s) (003_061, 003_062, 003_064, 003_090, 003_091, 003_092)
- Gurun Town: 9 map(s) (003_098, 009_000, 009_001, 009_002, 009_003, 009_004, 009_005, 009_006, 009_007)
- Route 13: 4 map(s) (003_035, 003_045, 003_093, 003_094)
- Route 14: 10 map(s) (002_055, 003_014, 003_023, 003_058, 003_063, 003_095, 003_096, 003_097, 032_000, 032_001)
- Route 15: 2 map(s) (003_039, 003_100)
- Route 16: 5 map(s) (003_047, 003_101, 017_001, 032_005, 054_006)
- Ruins of Void: 15 map(s) (001_107, 001_108, 001_109, 001_110, 001_111, 001_112, 001_113, 001_114, 001_115, 001_116, 001_117, 002_040, 003_030, 032_002 ...)
- Vivill Town: 12 map(s) (001_122, 003_034, 003_036, 003_099, 025_001, 032_004, 044_000, 044_001, 044_002, 044_003, 044_004, 044_005)
- Vivill Warehouse: 7 map(s) (001_100, 001_101, 001_102, 001_103, 001_104, 001_105, 001_106)
- Vivill Woods: 1 map(s) (001_099)


# gym6 target counts (Stage A)

## Excluded before selection
- applied: 2403
- applied_alias_overlap: 0
- prior_round: 7577
- keep_english: 3 (tbl_credits_text_00001_41D3D8, tbl_credits_text_00003_41D414, tbl_credits_text_00005_41D448)
- crash: 7 (tbl_gendered_dialogue_fragments_00037_1F41B0E, tbl_gendered_dialogue_fragments_00048_1FA764E, scr_1F1194E, scr_1F41B12, scr_1F8BEE7, scr_1F8DD33, scr_1FA7652)
- no_text: 11
- out_of_scope: 12324
- PokeAPI-valid Pokedex-only entries dropped (text did not fit): 0

## Story/dialogue (entries referenced by scripts of the included maps) -- to translate
| segment | entries | of which FA-segmented | Tier B (guessed after parser stop) | maps (ids) | map names |
|---|---:|---:|---:|---:|---|
| seg3b: gym3-range backfill (pointer owners 65-256 bytes after a parser stop in the gym3 maps) | 29 | 3 | 0 | 0 |  |
| seg4: badge 3 -> badge 4 (Fallshore City, Mel, Fall Badge) | 537 | 148 | 6 | 53 | Auburn Waterway, Autl Woods, Cave of Being, Fallshore City, KBT Expressway, Route 10, Route 9, Tehl Town, Underground Pass |
| seg5: badge 4 -> badge 5 (Dehara City, Galavan, Battery Badge) | 1030 | 264 | 9 | 99 | Cliff Cave, Dehara City, Dehara Dept., Epidimy Town, Fullmoon Island, Game Corner, Newmoon Island, Route 11, Route 12, Shadow Base, Tarmigan Mansion, Tarmigan Town, Thundercap Mt., shared Pokemon Center/Mart interiors (group 0) |
| seg6: badge 5 -> badge 6 (Antisis City, Big Mo, Ring Badge) | 892 | 210 | 19 | 127 | Antisis City, Antisis Port, Antisis Sewers, Desert Ruins, Ferrothorn Turf, Great Desert, Gurun Town, Route 13, Route 14, Route 15, Route 16, Ruins of Void, Vivill Town, Vivill Warehouse, Vivill Woods |
| total | 2488 | | | 279 | |

## Menu-type / names / battle / items / moves / abilities -- all unapplied entries in scope
| subgroup | selected | PokeAPI prefilled (skip translators) | to translate |
|---|---:|---:|---:|
| trainer_names | 231 | 0 | 231 |
| total | 231 | 0 | 231 |

## UI by category (to translate only)
- trainer_names: 231

Batches by kind: story/seg3b=1, story/seg4=5, story/seg5=9, story/seg6=8, ui/-=2
## Batches: 25, entries to translate 2719; prefilled 0

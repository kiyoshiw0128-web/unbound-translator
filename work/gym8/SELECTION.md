# gym8 selection: badges 7-8, Victory Road / League / Hall of Fame (Stage A)

Same method as work/gym3/SELECTION.md and work/gym6/SELECTION.md (static script walk per map, region-name map sets, ROM-text evidence). Differences:

1. **Gym order** from ROM text: badge lines `scr_1F187AF` / `scr_1F18A19` / `scr_1F18A6C` Swamp Badge / Tessy / Polder Town (7), `scr_1F190BE` /
   `scr_1F1919E` Time Badge / Benjamin / Redwood Village (8, "conquer all eight Gyms"). Redwood is last: `scr_1F0C46E` ("the sooner you beat the Gym
   there, the sooner you can challenge the Pokemon League"), `scr_1F5906A` ("always meant to be challenged last"), `scr_1F1EAC7` ("all that's left
   ... is the Pokemon League"). Boards `scr_1F1EF6D` ... and signs `scr_1F722A6` (Polder), `scr_1F72465` (Redwood) agree with the order Dresco, Crater,
   Blizzard, Fallshore, Dehara, Antisis, Polder, Redwood.
2. **Routes** (`routes.json`, evidence listed there): Route 16 -> Route 17 -> Seaport City -> S.S. Marine (S.S. Ticket, `scr_1F69E6C`) -> Polder Town /
   Cootes Bog / Magnolia Town / Safari Zone (7); Magnolia Fields -> Redwood Village, Redwood Forest <-> Cube Corp. <-> Crystal Peak, Rift Cave / Cube
   Space / Distortion World (8, with the Aklove / Cube plot); Gurun Town -> Route 18 "Victory Ascent" -> Victory Road -> Pokemon League (Elite Four,
   Champion, Hall of Fame room) (league). Leader / town per segment is firm; where the Aklove / Cube plot sits is a judgement call (see routes.json note).
   Entries that several segments reference are filed under the earliest segment (e.g. the Crystal Peak climb text shared with Cootes Bog is seg7).
3. **Scope** = story/dialogue text referenced from the scripts of those maps + trainer names for the new trainer ids + 4 Hall of Fame screen strings
   that no map script references (`routes.json` `extra_ids`, a hook added to `select_targets.py`; no effect on gym3 / gym6). Menus, names, items,
   moves, abilities were finished in gym3 (`ui_scope: false`).
4. **Excluded**: everything gym3 and gym6 already translated (10,328 ids: filled answers + PokeAPI prefills), the 2,403 applied entries, 3 keep-English
   credits, the 7 crash / bridge-helper entries (RAM-copy capacities are also enforced by the checker), no-text entries.
5. **Left out on purpose**: Hidden Grotto, Underwater, Battleground (addressed to "Champ", post-game), Battle*, Tomb of Borrius, Old Map, Island Cave,
   Navel Rock, Six Island, Lost Tunnel.
6. Batch context shows gym3's and gym6's Japanese for neighbouring lines (`ja_applied`), so tone and names carry over.

## Maps per segment (map ids are `map_<group>_<index>`)


### seg7: badge 6 -> badge 7 (Polder Town, Tessy, Swamp Badge)

- Cootes Bog: 13 map(s) (001_038, 002_016, 002_017, 002_018, 002_019, 002_020, 002_021, 002_022, 002_023, 002_024, 002_025, 003_001, 035_003)
- Magnolia Town: 7 map(s) (003_002, 035_000, 035_001, 035_002, 035_004, 035_005, 035_006)
- Polder Town: 11 map(s) (003_000, 012_000, 034_000, 034_001, 034_002, 034_003, 034_004, 034_006, 034_007, 034_008, 034_009)
- Route 17: 5 map(s) (001_037, 003_010, 003_056, 003_104, 032_006)
- S.S. Marine: 4 map(s) (001_039, 001_040, 001_041, 002_029)
- Safari Zone: 2 map(s) (020_000, 034_005)
- Seaport City: 28 map(s) (002_026, 003_009, 003_105, 025_002, 026_000, 026_001, 028_000, 029_000, 031_000, 031_002, 033_000, 033_001, 033_002, 033_003 ...)
- shared interiors (group 0): 3 map(s) (000_000, 000_001, 000_004)

### seg8: badge 7 -> badge 8 (Redwood Village, Benjamin, Time Badge) incl. the Aklove / Cube plot

- Crystal Peak: 27 map(s) (001_024, 003_007, 003_013, 003_015, 003_020, 003_021, 003_028, 003_029, 003_040, 003_041, 003_046, 003_049, 003_054, 003_055 ...)
- Cube Corp.: 1 map(s) (003_006)
- Cube Space: 1 map(s) (001_118)
- Distortion World: 7 map(s) (001_063, 001_064, 001_065, 001_066, 001_067, 003_024, 003_025)
- Magnolia Fields: 2 map(s) (003_004, 003_038)
- Redwood Forest: 2 map(s) (001_098, 003_033)
- Redwood Village: 17 map(s) (003_005, 036_000, 036_001, 036_002, 036_003, 036_004, 036_005, 036_006, 036_007, 036_008, 036_009, 036_010, 036_011, 036_012 ...)
- Rift Cave: 4 map(s) (001_033, 001_034, 001_035, 001_036)

### seg9: badge 8 -> Hall of Fame (Route 18, Victory Road, Pokemon League, Elite Four, Champion)

- Pokémon League: 12 map(s) (001_074, 001_075, 001_076, 001_077, 001_078, 001_079, 001_080, 001_091, 003_031, 003_108, 013_000, 013_001)
- Route 18: 6 map(s) (003_042, 003_043, 003_106, 003_107, 031_003, 031_004)
- Victory Road: 15 map(s) (001_030, 001_055, 001_095, 002_048, 002_049, 002_050, 055_000, 055_001, 055_002, 055_003, 055_004, 055_005, 055_006, 055_007 ...)


# gym8 target counts (Stage A)

## Excluded before selection
- applied: 2403
- applied_alias_overlap: 0
- prior_round: 10328
- keep_english: 3 (tbl_credits_text_00001_41D3D8, tbl_credits_text_00003_41D414, tbl_credits_text_00005_41D448)
- crash: 7 (tbl_gendered_dialogue_fragments_00037_1F41B0E, tbl_gendered_dialogue_fragments_00048_1FA764E, scr_1F1194E, scr_1F41B12, scr_1F8BEE7, scr_1F8DD33, scr_1FA7652)
- no_text: 11
- out_of_scope: 10834
- PokeAPI-valid Pokedex-only entries dropped (text did not fit): 0

## Story/dialogue (entries referenced by scripts of the included maps) -- to translate
| segment | entries | of which FA-segmented | Tier B (guessed after parser stop) | maps (ids) | map names |
|---|---:|---:|---:|---:|---|
| seg7: badge 6 -> badge 7 (Polder Town, Tessy, Swamp Badge) | 642 | 161 | 6 | 73 | Cootes Bog, Magnolia Town, Polder Town, Route 17, S.S. Marine, Safari Zone, Seaport City, shared Pokemon Center/Mart interiors (group 0) |
| seg8: badge 7 -> badge 8 (Redwood Village, Benjamin, Time Badge) incl. the Aklove / Cube plot | 481 | 151 | 18 | 61 | Crystal Peak, Cube Corp., Cube Space, Distortion World, Magnolia Fields, Redwood Forest, Redwood Village, Rift Cave |
| seg9: badge 8 -> Hall of Fame (Route 18, Victory Road, Pokemon League, Elite Four, Champion) | 223 | 76 | 7 | 33 | Pokémon League, Route 18, Victory Road |
| total | 1346 | | | 167 | |

## Menu-type / names / battle / items / moves / abilities -- all unapplied entries in scope
| subgroup | selected | PokeAPI prefilled (skip translators) | to translate |
|---|---:|---:|---:|
| trainer_names | 112 | 0 | 112 |
| total | 112 | 0 | 112 |

## UI by category (to translate only)
- trainer_names: 112

Batches by kind: story/seg7=6, story/seg8=5, story/seg9=3, ui/-=1
## Batches: 15, entries to translate 1458; prefilled 0

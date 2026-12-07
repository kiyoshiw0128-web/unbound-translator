# Translator brief, round rest (everything still English after gym3, gym6, gym8)

Read `work/gym3/TRANSLATOR.md` first, then `work/gym6/TRANSLATOR.md` and `work/gym8/TRANSLATOR.md`. Everything there holds (kana only, protected tokens in
order, FA segments, tone). Only these things differ in this round:

* Batch files: `work/rest/batches/NNN.json` (75). Write `work/rest/filled/NNN.json` in the same compact answer form. The batches are ordered by
  segment so work can stop after any segment (A first):

  | batches | segment | what |
  |---|---|---|
  | 001-039 | A | 001-003 start with 278 Unbound battle/field system messages (`[raw-escape-N]` = a Pokémon/item name); then 16 side-dialogue lines of non-post-game maps; then every other Unbound dialogue line by ROM address (neighbours in `context` are ROM neighbours) |
  | 040-052 | B | Pokédex: 040-045 species category (`Tiny Bird`, 12-byte slot), 046-052 descriptions (150 per batch) |
  | 053-064 | C | post-game: 053-056 map scripts (Battleground, Battle Frontier/Tower/Circus/Mine, Tomb of Borrius, Lost Tunnel, Frozen Heights), 057 lines that name those places or Battle Points, 058-064 facility tables (random trainer names, trainer speeches, tier names, boss lines) |
  | 065-075 | D | 065-066 trainer names (12-byte slot, katakana, at most 6 kana), 067 FireRed-origin UI sentences, 068-075 short labels (items, names, stats, signs; 150 per batch) |
* Checker (note the `GYM=rest`, it loads this round's batches and extra proper nouns):

  ```sh
  cd ~/dev/unbound-ja
  GYM=rest .venv/bin/python work/gym3/check_batch.py work/rest/filled/NNN.json
  ```
* Proper nouns: `work/gym3/proper_nouns.json` plus `work/rest/proper_nouns_overlay.json` (gym8's 51 terms carried over, plus BP / Battle Points,
  Leaders Gauntlet, Battle Sands, Battle Ring, Multi Battle, Zygarde Cell, Gigantamax, Rock Climb, Coin Case). Shared values never change.
  A missing term only warns.
* **Pokédex descriptions (segment B)** use the official Japanese Pokédex register: plain `です・ます`-free dictionary form ending in `。`
  (`ひろい なわばりを とびまわりながら えものを さがす。`), present tense, no kanji, no names of trainers, spaces only where a kana run is hard to read.
  Respect `limits.max_lines` (the English line count) and the box width: the checker wraps your text and rejects one extra line. A row can carry:
  * `pokeapi_value_verified`: official ja-hrkt text that already passes the checker. Copy it as `ja` unchanged.
  * `pokeapi_value_rejected`: official text plus why it failed (usually 4 lines instead of 3). Shorten it by dropping the least important clause
    rather than rewording the whole entry; keep the official Pokémon-specific terms.
  Species categories (`Tiny Bird`) are `<2-4 kana> + ポケモン` (`ことりポケモン`, at most 12 bytes); use the verified/rejected hint when there is one.
* A: `[raw-escape-N]` in a system message is a runtime Pokémon/item name drawn in the Latin font (about 5 kana wide). Messages such as
  `[raw-escape-1] was hurt by [raw-escape-2]’s [raw-escape-3]!` need the same order of the three tokens; restructure with `は/が/の` rather than reorder.
* C: Battle Frontier text is Unbound's own; keep the old gym8 wording for `Battle Tower`, `Battle Circus`, `Frontier Card`, `Frontier Brain` (overlay/shared terms).
  Random trainer names (batch 058+) are fixed slots: katakana, ≤ 6 kana, `Maya` → `マヤ`.
* D labels: keep the width near the English (`en_px`); a verb stays a verb. `Julian` and other plain first names are katakana.
* Lines that start with raw bytes shown as accented letters (`âÁ…`, `Ç`) were left out of the batches (`excluded.json`). If a line makes no sense
  alone, `skip` it with the reason.

## Special case: Pokédex category suffix (`scr_415F8F`, batch 069)
The Pokédex prints the species category followed by this string (" Pokémon"), like the Japanese originals print
`とり` + `ポケモン`. Translate `scr_415F8F` as `ポケモン`. Category entries themselves must NOT end in ポケモン
(a build step strips it from earlier rounds).

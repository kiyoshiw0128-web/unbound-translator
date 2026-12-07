# Translator brief: Pokémon Unbound → Japanese (kana only)

Personal-use localisation. You translate **one batch file** (`work/gym3/batches/NNN.json`, ~120 entries) and write an
answer file. Do not run the build, do not edit anything else, do not touch ROMs.

## 1. What to deliver

Write `work/gym3/filled/NNN.json` (same NNN as the batch):

```json
{"batch": "003",
 "translations": {
   "scr_1F1C2F4": ["…seg1…", "…seg2…", "…seg3…", "…seg4…", "…seg5…"],
   "tbl_menu_pc_00029_417BCB": "ログアウト"
 },
 "skip": {"tbl_type_names_00001_A4EADB": "fixed 7-byte slot, no 2-kana name is faithful"}}
```

* normal entry → `translations[id]` is **one string** (`ja`).
* entry that has `fa_segments` → `translations[id]` is **a list of strings**, exactly one per `fa_segments` item (see §5).
* `skip` only when no valid Japanese can exist (usually a tiny fixed slot). Give the reason. Skipped entries stay English.
* Every id in the batch needs either a translation or a skip reason.

Then run the checker and fix every ERROR until it exits 0:

```sh
cd ~/dev/unbound-ja
.venv/bin/python work/gym3/check_batch.py work/gym3/filled/NNN.json
```

Warnings are advice (e.g. a label much wider than the English one). Errors must be fixed.

## 2. Characters you may use (hard rule: kana only, **no kanji**)

The game's Japanese font page has only these glyphs. Anything else is an error.

* hiragana `ぁあぃいぅうぇえぉお…ん` (with dakuten/handakuten and small っゃゅょ), katakana `ァアィイ…ンー`
* `ー`, `！ ？ 。 … ‥ ‧`, ASCII `! ? . , - / : * $`, digits `0-9`, ASCII letters `A-Z a-z` (use sparingly: HP, PP, ID…)
* the space ` ` (also `　`). **Spaces are how kana-only Japanese separates words (分かち書き) and they are the only places
  where controlfix prefers to wrap a line (a stretch longer than 16 kana with no space is cut mid-word).** Put a space between phrases (bunsetsu), like the existing translation:
  `なるほど それでは きちんと せつめい しましょう。`
* NOT available: kanji, `「」『』`, `、`, `（）`, `～`, `・`, `ヴ`, `ゎ`, apostrophes/quotes, `%`, `&`, `#`, `+`.
  Use `バ/ビィ/ブ` for `ヴァ/ヴィ/ヴ`; use `‧` instead of `・` between name parts; use a space instead of `、`; write
  quotation as plain words. Long vowels use `ー` (katakana) or the vowel kana (hiragana).
* Write numbers with ASCII digits (`30ぴき`).

## 3. Protected tokens (most common failure)

`en` contains placeholders such as `[player-name-1]`, `[buffer1-2]`, `[color-green-3]`, `[game-token-1]` (a pause `\.`),
`[raw-escape-1]` (a runtime name), `[quote-open-1]`. The `placeholders` field maps each to its real token.

* Copy every placeholder **exactly**, the **same number of times**, and in the **same order** as in `en`.
  (Controlfix repairs by position, so a reordered `[player-name-1]` / `[buffer1-2]` would silently swap meanings; the checker
  rejects it.) Restructure your Japanese so the runtime names appear in the source order, e.g. use a passive/topic marker.
* Do not translate or alter them, do not add new ones. Colours open and close text (`[color-green-1]word[color-blue-2]`):
  keep the highlighted word between the same pair.
* Runtime names (player, Pokémon, items in a buffer) are drawn in the Latin font and count about 54 px (~5 kana). Leave
  room, and put a particle (は を の が に) right after them.
* Never type `\n`, `\l`, `\p`, real line breaks, `[japanese]`, `[latin]`. Layout is generated for you (§4).

## 4. Layout and size

* **Normal entries**: write flowing text with spaces. Controlfix wraps at **16 kana per line**, only at spaces, and builds
  pages of 3 lines (2 lines + scroll + 1). A "word" (between spaces) longer than ~14 kana cannot be broken.
* `limits.hard_max_bytes` (present only for **fixed slots**): the encoded text must fit. Every kana, space and ASCII char is 1 byte
  (no page-switch bytes), +1 terminator, and every protected token costs 1-3 bytes. So a 7-byte slot holds 6 kana, 13 bytes hold 12.
  Only ぢ ぇ ヲ ぅ ヂ ぃ ぉ ヅ cost 3 bytes each (FC15 x FC16 fallback): avoid them in tight slots.
  Without `hard_max_bytes` the text may be longer than the English; it is moved to free space (do not pad, do not go
  beyond ~2x the English length without reason).
* `limits.max_line_px` is checked on the wrapped result: field dialogue 208 px, battle 222 px. A kana is 9-10 px (the
  checker uses the patched font widths), a space 6 px, a runtime-name token 54 px.
* `limits.max_lines`: description boxes and battle messages may not use more lines (16 kana each) than the English had
  (battle: at least 2). Shorten rather than overflow. Item/move/ability descriptions end with `。`.
  Ability descriptions must stay within 46 bytes.
* Menu labels / names (`renderer: menu/label`): keep about as wide as the English (`en_px`); warnings flag > 1.6x.
* `skip` a fixed-slot entry only if truly impossible; try abbreviations first.

## 5. Entries with `fa_segments` (fixed lines and waits)

The English text has fixed display boundaries: `after` says what follows each piece (`FE` line break, `FA` wait-and-scroll
one line, `FB` wait-and-clear page, `null` end). You may not move, add or drop boundaries.

* Read `en` (whole passage) to understand the sentence, then give **one Japanese string per segment, same order and count**.
  Each piece must be a sensible chunk that reads fine on its own line; the sentence continues on the next line exactly as in
  English. Keep each piece ≤ 20 kana including spaces (≤ 208 px; a runtime-name token counts 54 px).
* Tokens stay inside the segment that has them, in order. An empty source segment stays `""`.
* A piece that is only a particle/verb ending is fine; Japanese is verb-final, so plan the split before writing.

## 6. Style (Pokémon games, kana-only edition)

* Follow the tone of the existing 2,400 entries: see `context.prev/next[*].ja_applied` in your batch and the examples:

  | EN | JA |
  |---|---|
  | `Whoa, watch out!` | `あぶない！` |
  | `[color-red-1]Alakazam! Use Psychic!` | `[color-red-1]フーディン！ サイコキネシス！` (colour token kept) |
  | `Strength [color-blue] lets you move giant boulders…` | `かいりきを つかえば ちからで おおきな いわを うごかせる！` |
  | `[player-name-2] handed [buffer1-3] over to the Scientist.` | `[player-name-2]は [buffer1-3]を けんきゅういんに わたした。` |
  | `Store` (PC menu) | `あずける` |

* Register: narration and signs → plain/da-style; shop clerks, Nurse Joy-type staff, professors, gym leaders when polite →
  です/ます; kids → casual and short; villains/rough trainers → blunt; the player is `きみ`. Keep a speaker's voice
  consistent inside a batch (names in `speaker_hint` / the dialogue itself). Keep jokes and puns' intent, not their form.
* Pokémon terms: official Japanese names. Names that the game already has are in `work/gym3/names_lookup.json`
  (`pokemon_names`, `move_names`, `item_names`, `ability_names`, `type_names`, `nature_names`, `map_names`,
  `trainer_classes`, `glossary`). Use them verbatim inside dialogue (e.g. `Rocky Helmet` → `ゴツゴツメット`).
  Official wording comes first: PokeAPI `ja-hrkt` → Bulbapedia/Pokémon Database → the FireRed JPN wording.
* `glossary` (per entry): these English terms **must** appear as the given Japanese (people, places, titles). The
  checker fails if they are missing (generic word entries only warn). The whole project glossary is `glossaries/ja.json`.
* Unknown proper nouns (new characters/places): katakana transliteration, consistent within the batch.
* `prior_draft` (some entries) is an earlier draft: reuse or improve it, never trust it blindly. `pokeapi_value_rejected`
  is the official PokeAPI Japanese that did not fit; shorten it (drop a suffix, abbreviate) and keep its spirit.
* Do not add or remove information; do not leave English words except tokens/ASCII abbreviations that already are English
  in the game (HP, PP, ID, A, B, L, R buttons are tokens).

## 7. Group tips

| group | tip |
|---|---|
| story `scripts` | natural spoken Japanese; keep sentence order flexible but tokens in source order |
| `battle_messages` | short; usually `<token> は …！`; ≤ 2 lines (≤ 32 kana total, runtime names count 5 kana) |
| `*_names` | no punctuation; katakana for loanwords; fixed slot → count bytes |
| `trainer_classes` / `trainer_names` | classes: official FRLG Japanese (e.g. `ジェントルマン`, `ミニスカート`, `たんぱんこぞう`); names: katakana |
| `*_descriptions` | ≤ English line count, final `。`, present tense, no names in kanji |
| `menu_*` / `setting_names` | very short labels; same part of speech as the English (verb ↔ verb) |
| `gendered_dialogue_fragments` | words dropped into a sentence at runtime (he/she/son/sir/madam…): short noun/pronoun that fits the neighbouring sentences; same register for both genders |
| `mission_*` | quest log tone; titles short and consistent with `glossary` |

## 8. Do / don't checklist before you run the checker

1. Every id answered (translation or `skip` + reason)?  2. No kanji, no `「」`, no `、`?  3. Tokens identical and in order?
4. FA entries: list length equals the segment count?  5. Fixed slots within `hard_max_bytes`?  6. Names from the lookup?

## 9. Proper nouns (fixed list, use verbatim)

`work/gym3/proper_nouns.json` (`{"English": "かな"}`) fixes the Japanese for every recurring character, trainer, team,
place, title and in-world term (Jax = rival, Prof. Log, gym leaders Mirskle / Véga / Alice, Shadow Warriors, Raid Den,
DexNav, Union Room, trainer classes, …). It already contains the glossary and `names_lookup.json` map/class names.

* Use the listed Japanese **exactly** (same kana; spaces inside a value may move, nothing else). Do not re-transliterate,
  shorten or "improve" a name, even if another batch's `ja_applied` or `prior_draft` spells it differently.
* A name not in the file: katakana transliteration as in §6, and keep it identical inside your batch.
* Name tables (`trainer_names`, `trainer_classes`, `map_names`, habitats): the value is already sized for the fixed slot;
  copy it. If you still skip, say so in `skip`.
* `check_batch.py` prints `warning … proper noun 'X' should appear as 'Y'` when an English key is in `en` but its Japanese is
  missing from your text. It is a warning, not an error: ignore it only if the sentence really does not name the thing
  (e.g. a pronoun is natural).

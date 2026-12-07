# Translator brief, round gym8 (badges 7-8, Victory Road / League / Hall of Fame)

Read `work/gym3/TRANSLATOR.md` first, then `work/gym6/TRANSLATOR.md`. Everything there holds (kana only, protected tokens in order,
16-kana lines, FA segments, tone). Only these things differ in this round:

* Batch files: `work/gym8/batches/NNN.json` (15). Write `work/gym8/filled/NNN.json` in the same compact answer form.
* Checker (note the `GYM=gym8`, it loads this round's batches and extra proper nouns):

  ```sh
  cd ~/dev/unbound-ja
  GYM=gym8 .venv/bin/python work/gym3/check_batch.py work/gym8/filled/NNN.json
  ```
* Proper nouns: `work/gym3/proper_nouns.json` plus `work/gym8/proper_nouns_overlay.json` (gym6's overlay terms carried over, plus 24 new
  ones: Elias, Arabella, Penny, Moleman, Artie, Krystal, Sparky, Captain Davy, Nex, Scamo, Meloetta, Swamp Badge, Time Badge, Hip Waders,
  S.S. Ticket, Shards, Safari Game, Forest Guardian, Seaport Burglar Society, Moomoo Farm, Magnolia Café, Pep Quiz, Camomons Battle House,
  Victory Ascent). Shared values never change. A missing term only warns.
* `context.prev/next[*].ja_applied` shows the Japanese gym3 and gym6 already produced for neighbouring lines. Match its wording for recurring
  characters (Jax, Prof. Log, Zeph, Ivory, Mel, Galavan, Big Mo, Tessy, Benjamin, Aklove, Marlon, Melony) and places.
* Batches: 001-006 seg7 (Seaport City, Route 17, S.S. Marine, Cootes Bog, Magnolia Town, Polder Town, Safari Zone; Tessy), 007-011 seg8
  (Magnolia Fields, Redwood Village / Forest, Cube Corp., Crystal Peak, Rift Cave, Cube Space, Distortion World; Benjamin, Aklove), 012-014
  seg9 (Route 18, Victory Road, Pokemon League: Elite Four Moleman / Elias / Arabella / Penny, the Champion, Hall of Fame room), 015 trainer
  names (12-byte slot, katakana, at most 6 kana; `Garth` -> `ガース`).
* Tessy talks in a Southern-drawl dialect in English (ya, yer, ain't, darlin'), Benjamin speaks formally, Arabella is a cheerful child, Elias a dry undead. Reflect that in plain kana, not with kanji or quotation marks.
* Batch 012 starts with 4 Hall of Fame screen strings (`scr_416008`, `scr_416090`, `scr_4160B4`, `scr_4160C8`): fixed slots (29 / 36 / 20 / 34 bytes,
  see `limits.hard_max_bytes`), drawn by game code, not by a map script. If a line makes no sense or does not fit, `skip` it with the reason.
* Seg7 contains `[game-token]` lines with sign text (e.g. `scr_1F72345` `[game-token-1]Crystal Peak`): keep the token, translate the name with
  the overlay / shared terms.
* Some seg7/seg8 entries are `ref_tier: "B"` (guessed after a parser stop). If a line makes no sense alone, `skip` it with the reason.

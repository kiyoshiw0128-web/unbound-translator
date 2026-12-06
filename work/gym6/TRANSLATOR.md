# Translator brief, round gym6 (badges 4-6)

Read `work/gym3/TRANSLATOR.md` first. Everything there holds (kana only, protected tokens in order, 16-kana lines, FA segments, tone).
Only these things differ in this round:

* Batch files: `work/gym6/batches/NNN.json` (25). Write `work/gym6/filled/NNN.json` in the same compact answer form.
* Checker (note the `GYM=gym6`, it loads this round's batches and extra proper nouns):

  ```sh
  cd ~/dev/unbound-ja
  GYM=gym6 .venv/bin/python work/gym3/check_batch.py work/gym6/filled/NNN.json
  ```
* Proper nouns: `work/gym3/proper_nouns.json` plus `work/gym6/proper_nouns_overlay.json` (new people, badges, sign epithets).
  Shared values never change. A missing term only warns.
* `context.prev/next[*].ja_applied` now also shows the Japanese gym3 already produced for neighbouring lines. Match its wording for
  recurring characters (Jax, Prof. Log, Zeph, Ivory, Mel, Galavan, Big Mo) and places.
* Batch 001 is `seg3b`: leftovers from gym3's range (guessed refs, ref_tier C). If a line makes no sense alone, `skip` it with the reason.
* Batches 024-025 are trainer names (12-byte slot, katakana, at most 6 kana; follow the gym3 style: `Garth` -> `ガース`).
* Story spoilers are fine to read but keep one voice per speaker inside a batch. Mel, Galavan and Big Mo each talk in a distinct
  dialect in English (Mel ya/yer, Galavan yo, Big Mo loud and boastful): reflect that in plain kana, not with kanji or quotation marks.
* Segments: seg4 Fallshore (Mel), seg5 Dehara (Galavan), seg6 Antisis (Big Mo).

# work/gym6 (round 2: story text for badges 4-6; menus were finished in gym3)

Tooling is shared with gym3: run it with `GYM=gym6` (env) so it reads/writes this folder. Inputs `prepared.json`, `mapscan.json`,
`proper_nouns.json`, `names_lookup.json` stay in work/gym3 (one copy).

| file | what |
|---|---|
| routes.json | segments (seg4 Fallshore/Mel, seg5 Dehara/Galavan, seg6 Antisis/Big Mo, seg3b gym3 backfill) with the ROM-text evidence |
| selection.json, targets.json, SELECTION.md, COUNTS.md | what is in scope, ids, maps and counts |
| batches/NNN.json (25) | pristine translator input; `batches_manifest.json` lists contents |
| TRANSLATOR.md | deltas to work/gym3/TRANSLATOR.md |
| proper_nouns_overlay.json | 27 new terms (make_proper_nouns_overlay.py); shared values unchanged |
| build.sh | `work/gym6/build.sh [--dry-run]` -> out/unbound-ja-gym6.gba (2,403 + gym3 answers + prefill + gym6 filled/) |
| prove.sh, selftest.py, proof/ | Stage A proofs (proof/proof.log) |

Regenerate (order): `GYM=gym6 .venv/bin/python work/gym3/{select_targets,make_batches,report_counts}.py`, then `work/gym6/make_selection_md.py`.
Check one answer file: `GYM=gym6 .venv/bin/python work/gym3/check_batch.py work/gym6/filled/NNN.json`.
`.audit/unbound-ja-gym6.tsv` is the decision trail. Nothing is committed.

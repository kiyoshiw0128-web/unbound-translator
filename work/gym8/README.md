# work/gym8 (round 3: story text for badges 7-8, Victory Road, League, Hall of Fame; menus were finished in gym3)

Tooling is shared with gym3 and gym6: run it with `GYM=gym8` (env) so it reads/writes this folder. Inputs `prepared.json`, `mapscan.json`,
`proper_nouns.json`, `names_lookup.json` stay in work/gym3 (one copy).

| file | what |
|---|---|
| routes.json | segments (seg7 Polder/Tessy, seg8 Redwood/Benjamin + Aklove/Cube plot, seg9 Route 18 / Victory Road / League) with the ROM-text evidence, `extra_ids` (4 Hall of Fame code strings) |
| selection.json, targets.json, SELECTION.md, COUNTS.md | what is in scope, ids, maps and counts |
| batches/NNN.json (15) | pristine translator input; `batches_manifest.json` lists contents |
| TRANSLATOR.md | deltas to work/gym3/TRANSLATOR.md and work/gym6/TRANSLATOR.md |
| proper_nouns_overlay.json | 51 terms: gym6's 27 + 24 new (make_proper_nouns_overlay.py); shared values unchanged |
| prefilled.json | empty (no PokeAPI-type entries in this round) |
| prove.sh, selftest.py, selftest/, proof/ | Stage A proofs (proof/proof.log) |

Build (cumulative rounds): `SETS=gym3,gym6,gym8 work/font/build.sh [--dry-run]` (env `OUT=`, `BRIDGE_DIR=` optional). Without gym8 answers the
result is byte-identical to `out/unbound-ja-font.gba` (md5 dbbdc63d...). The default `work/font/build.sh` (gym3+gym6) is unchanged.

Regenerate (order): `GYM=gym8 .venv/bin/python work/gym3/{select_targets,make_batches,report_counts}.py`, then `work/gym8/make_selection_md.py`
and `work/gym8/make_proper_nouns_overlay.py`. Do not rerun these for gym3 or gym6: their `selection.json` no longer regenerate to the recorded md5
(gym3 answers changed after gym6 stage A; gym3 itself drifts from ffa6510e even with the committed script).
Check one answer file: `GYM=gym8 .venv/bin/python work/gym3/check_batch.py work/gym8/filled/NNN.json`.
`.audit/unbound-ja-gym8.tsv` is the decision trail. Nothing is committed.

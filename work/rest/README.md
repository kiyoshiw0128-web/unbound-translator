# work/rest (round 4: everything still English after gym3, gym6, gym8)

Tooling is shared with the earlier rounds; run it with `GYM=rest`. Inputs `prepared.json`, `mapscan.json`, `proper_nouns.json`, `names_lookup.json`,
`ram_copy_capacity.json` stay in work/gym3 (one copy). Release ROM before this round: `out/unbound-ja-hof.gba`, MD5 1afd0c9645fac7dbcfa8b48bdfc328eb
(built by `SETS=gym3,gym6,gym8 OUT=out/unbound-ja-hof.gba work/font/build.sh`).

| file | what |
|---|---|
| select_rest.py | the selection: rule tables (post-game maps, facility tables, easy-chat block, FireRed-feature files, junk address range) -> selection.json, excluded.json |
| frtext.py | English FireRed strings from the decomp (`~/dev/tools/pokefirered`, normalised) = evidence that a string is vanilla FireRed wording |
| selection.json, excluded.json, SELECTION.md | in scope / not in scope with the rule name per id, counts per segment A-D |
| batches/NNN.json (75), batches_manifest.json | pristine translator input, A 001-039, B 040-052, C 053-064, D 065-075 |
| TRANSLATOR.md | deltas to work/gym3, gym6, gym8 TRANSLATOR.md (dex style, hints, segments) |
| proper_nouns_overlay.json | 61 terms: gym8's 51 + 10 new (make_proper_nouns_overlay.py); shared values unchanged |
| prefilled.json | empty on purpose: PokeAPI values are hints in the batch rows, so a build without answers stays byte-identical to the previous release |
| prove.sh, selftest.py, selftest/, proof/ | Stage A proofs (proof/proof.log) |

Build (cumulative): `SETS=gym3,gym6,gym8,rest OUT=... work/font/build.sh [--dry-run]`. With no rest answers the result is byte-identical to
`out/unbound-ja-hof.gba`.

Regenerate (order): `GYM=rest .venv/bin/python work/rest/select_rest.py`, `GYM=rest .venv/bin/python work/gym3/make_batches.py`,
`.venv/bin/python work/rest/make_selection_md.py`, `.venv/bin/python work/rest/make_proper_nouns_overlay.py`. `work/gym3/make_batches.py` gained three opt-in hooks
(`meta.order == "segment"`, `meta.batch_max_by_subgroup`, `meta.prefill_as_hint`) and a `ram_copy_capacity_bytes` limit in every row; round files of gym3/6/8 are not regenerated.
Check one answer file: `GYM=rest .venv/bin/python work/gym3/check_batch.py work/rest/filled/NNN.json`.
`.audit/unbound-ja-rest.tsv` is the decision trail. Nothing is committed.

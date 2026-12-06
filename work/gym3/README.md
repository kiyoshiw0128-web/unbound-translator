# work/gym3 (personal Japanese build: start -> badge 3 story + all menu-type text)

| file | what |
|---|---|
| SELECTION.md / COUNTS.md / targets.json / selection.json | what is in scope and why (maps, groups, counts, ids) |
| batches/NNN.json (41) | pristine translator input; `batches_manifest.json` lists contents |
| TRANSLATOR.md | brief for the translator workers (writes `filled/NNN.json`) |
| check_batch.py | validator: `.venv/bin/python work/gym3/check_batch.py work/gym3/filled/NNN.json` (exit 1 on any error) |
| build.sh / build.py | merge prefilled + filled batches -> 004 -> 005 -> `out/unbound-ja-gym3.gba` (`--dry-run` first) |
| prove.sh | re-runs the proof (3 good + 3 broken samples, 3-sample build, byte comparison) -> proof/proof.log |
| prefilled.json | 3,004 PokeAPI ja-hrkt values already validated (translators skip them) |
| names_lookup.json | EN -> JA names for dialogue (applied + PokeAPI + glossary) |
| select_targets.py, make_batches.py, mapscan.py, gymlib.py, report_counts.py, make_*.py | generators/shared code (re-runnable, in this order: mapscan, select_targets, make_batches, report_counts, make_selection_md, make_name_lookup) |

`.audit/unbound-ja-gym3.tsv` is the decision trail.

Not committed (regenerate locally, they are large or ROM-derived): `extracted.json` and `prepared.json`
(`001_extract_unbound_text.py` + `002_prepare_translation_text.py` on your own ROM, see the first rows of the audit trail),
`mapscan.json` (`mapscan.py`), `build/`, `proof/`, and every `.gba`. No ROM is in this repository; bring your own
Pokémon Unbound v2.1.1.1 (MD5 `9cad8e771940e7f7094d13911552cef0`) as `rom/unbound.gba`. The 2,403-entry base build is
described in `BUILD_JA_LOCAL.md`.

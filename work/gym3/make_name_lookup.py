#!/usr/bin/env python3
"""work/gym3/names_lookup.json : English name -> Japanese (kana) for Pokemon/moves/items/abilities/types/natures/places,
from (1) the already-applied inventory, (2) validated PokeAPI ja-hrkt prefill. Translators look names up here."""
import json
from pathlib import Path
W = Path(__file__).resolve().parent
prep = {e['id']: e for e in json.loads((W / 'prepared.json').read_text())['entries']}
inv = json.loads((W.parents[1] / 'out/phase7/ja_full_localization_inventory.json').read_text())['entries']
pf = json.loads((W / 'prefilled.json').read_text())['entries']
CATS = {'pokemon_names', 'move_names', 'item_names', 'ability_names', 'type_names', 'nature_names', 'map_names', 'trainer_classes', 'habitat_names'}
out = {}
def add(cat, en, ja, src):
    out.setdefault(cat, {})
    out[cat].setdefault(en, {'ja': ja, 'src': src})
for e in inv:
    if e['status'] == 'APPLIED_JAPANESE' and e['category'] in CATS:
        add(e['category'], e['source']['translation_source'], e['candidate_japanese'].replace('[japanese]', '').replace('[latin]', ''), 'applied')
for i, v in pf.items():
    p = prep[i]
    if p['category'] in CATS:
        add(p['category'], p['translation_source'], v['ja'], 'pokeapi')
g = json.loads((W.parents[1] / 'glossaries/ja.json').read_text())['terms']
out['glossary'] = {t['source']: {'ja': t['target'], 'src': t.get('kind', '')} for t in g if not t.get('categories') or True}
(W / 'names_lookup.json').write_text(json.dumps(out, ensure_ascii=False, indent=0))
print({k: len(v) for k, v in out.items()})

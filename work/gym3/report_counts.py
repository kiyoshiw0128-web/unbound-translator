#!/usr/bin/env python3
"""Writes work/gym3/COUNTS.md from selection.json, prefilled.json, batches/ (run after make_batches.py)."""
import json, glob, collections
from pathlib import Path
import os
SHARED = Path(__file__).resolve().parent
GYM = os.environ.get('GYM', 'gym3')
W = SHARED.parent / GYM
sel = json.loads((W / 'selection.json').read_text()); E = sel['entries']
pf = json.loads((W / 'prefilled.json').read_text())
prep = {e['id']: e for e in json.loads((SHARED / 'prepared.json').read_text())['entries']}
inv = {e['id']: e for e in json.loads((SHARED.parents[1] / 'out/phase7/ja_full_localization_inventory.json').read_text())['entries']}
scan = json.loads((SHARED / 'mapscan.json').read_text())
b = {}
for f in sorted(glob.glob(str(W / 'batches/*.json'))):
    d = json.load(open(f))
    for r in d['entries']:
        b[r['id']] = (d['batch'], r)
inc = sel['meta']['included_maps']
L = []
def w(s=''): L.append(s)
w(f'# {GYM} target counts (Stage A)'); w()
w('## Excluded before selection')
for k, v in sel['excluded'].items(): w(f'- {k}: {len(v)}' + (f' ({", ".join(v)})' if k in ('crash', 'keep_english') else ''))
w(f'- PokeAPI-valid Pokedex-only entries dropped (text did not fit): {len(pf["pokedex_dropped"])}')
w()
w('## Story/dialogue (entries referenced by scripts of the included maps) -- to translate')
w('| segment | entries | of which FA-segmented | Tier B (guessed after parser stop) | maps (ids) | map names |'); w('|---|---:|---:|---:|---:|---|')
for s, lab in sel['meta']['segments'].items():
    rows = [r for i, (n, r) in b.items() if r['group'] == 'story' and r['segment'] == s]
    fa = sum(1 for r in rows if r.get('fa_segments'))
    tb = sum(1 for r in rows if r.get('ref_tier') == 'B')
    names = sorted({v['name'] if not k.startswith('map_000_') else 'shared Pokemon Center/Mart interiors (group 0)' for k, v in inc.items() if v['segment'] == s})
    nm = sum(1 for v in inc.values() if v['segment'] == s)
    w(f'| {s}: {lab} | {len(rows)} | {fa} | {tb} | {nm} | {", ".join(names)} |')
tot = sum(1 for i, (n, r) in b.items() if r['group'] == 'story'); w(f'| total | {tot} | | | {len(inc)} | |'); w()
w('## Menu-type / names / battle / items / moves / abilities -- all unapplied entries in scope')
w('| subgroup | selected | PokeAPI prefilled (skip translators) | to translate |'); w('|---|---:|---:|---:|')
cnt = collections.defaultdict(lambda: [0, 0, 0])
dropped = set(pf['pokedex_dropped'])
for i, r in E.items():
    if r['group'] != 'ui' or i in dropped: continue
    k = r['subgroup']; cnt[k][0] += 1
    if i in pf['entries']: cnt[k][1] += 1
    elif i in b: cnt[k][2] += 1
for k, (a, p, t) in sorted(cnt.items()): w(f'| {k} | {a} | {p} | {t} |')
w(f'| total | {sum(v[0] for v in cnt.values())} | {sum(v[1] for v in cnt.values())} | {sum(v[2] for v in cnt.values())} |'); w()
w('## UI by category (to translate only)')
c = collections.Counter(r['category'] for i, (n, r) in b.items() if r['group'] == 'ui')
for k, v in sorted(c.items()): w(f'- {k}: {v}')
w()
man = json.loads((W / 'batches_manifest.json').read_text())
bs = collections.Counter()
for m in man:
    k = sorted(m['mix'], key=lambda x: -m['mix'][x])[0].split('/')
    bs[(k[0], k[1] if k[0] == 'story' else '-')] += 1
w('Batches by kind: ' + ', '.join(f'{a}/{b_}={n}' for (a, b_), n in sorted(bs.items())))
w(f'## Batches: {len(set(n for n, _ in b.values()))}, entries to translate {len(b)}; prefilled {len(pf["entries"])}')
(W / 'COUNTS.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))

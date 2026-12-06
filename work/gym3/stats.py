import json,collections,sys
from pathlib import Path
W=Path(__file__).resolve().parent
s=json.load(open(W/'selection.json')); E=s['entries']
prep={e['id']:e for e in json.load(open(W/'prepared.json'))['entries']}
inv={e['id']:e for e in json.load(open(W/'../../out/phase7/ja_full_localization_inventory.json'))['entries']}
m=json.load(open(W/'mapscan.json'))
inc=s['meta']['included_maps']
# all entries referenced by included maps (regardless of exclusion)
refd=collections.defaultdict(set)
for k,v in inc.items():
    for i in m[k]['refs']: refd[i].add(v['segment'])
print('entries referenced by included maps:',len(refd))
c=collections.Counter()
for i,sg in refd.items():
    st=inv[i]['status']; cat=prep[i]['category']
    c[(min(sg),'applied' if st=='APPLIED_JAPANESE' else 'excluded:'+('crash' if i in s['meta']['crash_excluded'] else 'other' ) if i not in E else 'selected')]+=1
for k,v in sorted(c.items()): print(k,v)
print('segments x group (selected, not-prefilled):')
cc=collections.Counter()
for i,r in E.items():
    cc[(r['segment'] or 'global', r['group'], 'prefilled' if 'pokeapi' in r else 'to_translate')]+=1
for k,v in sorted(cc.items()): print(k,v)

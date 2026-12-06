#!/usr/bin/env python3
"""Stage A target selection. Writes work/gym3/selection.json + selection_report.md.

Inputs : work/gym3/prepared.json (001+002 on clean ROM), mapscan.json, routes.json,
         out/phase7/ja_full_localization_inventory.json (applied set + prior drafts)
Groups : ui    = menu/name/item/move/ability/nature/type/battle/mission/map-name text (all unapplied)
         story = text referenced from scripts of maps between game start and badge 3
"""
import json, os, sys, collections, hashlib, runpy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lib.fa_control import parse_raw_segments
from lib.pokeapi_localizer import PokeAPILocalizer, apply_pokeapi_translations, CATEGORY_SPECS
from lib.pcs_text import Charmap

SHARED = ROOT / 'work/gym3'                       # prepared.json + mapscan.json: one copy for every round
GYM = os.environ.get('GYM', 'gym3')               # GYM=gym6 selects the next round; routes.json of that round drives it
W = ROOT / 'work' / GYM
prep = json.loads((SHARED / 'prepared.json').read_text())['entries']
byid = {e['id']: e for e in prep}
scan = json.loads((SHARED / 'mapscan.json').read_text())
routes = json.loads((W / 'routes.json').read_text())
inv = json.loads((ROOT / 'out/phase7/ja_full_localization_inventory.json').read_text())
inv_by = {e['id']: e for e in inv['entries']}
rom = (ROOT / 'rom/unbound.gba').read_bytes()
base = (ROOT / 'out/unbound-ja-phase6-cleanup-batch04.gba').read_bytes()
assert hashlib.md5(base).hexdigest() == 'ddaa2cff9931d0d0b71f3eab5fb685b9'
cm = Charmap('ja')
inj = runpy.run_path(str(ROOT / '005_hybrid_injector.py'))

# ---- exclusions -------------------------------------------------------------------------
applied = {i for i, e in inv_by.items() if e['status'] == 'APPLIED_JAPANESE'}
keep_en = {i for i, e in inv_by.items() if e['status'] == 'KEEP_ENGLISH_APPROVED'}
slots = sorted((int(byid[i]['address'], 16), int(byid[i]['address'], 16) + byid[i]['byte_length']) for i in applied)
import bisect
starts = [a for a, _ in slots]
def overlaps_applied(e):
    a = int(e['address'], 16); b = a + e['byte_length']
    k = bisect.bisect_right(starts, a) - 1
    for j in (k, k + 1):
        if 0 <= j < len(slots) and slots[j][0] < b and a < slots[j][1]:
            return True
    return False
CRASH = {
    'scr_1F1194E': 'docs/ja-phase7-runtime-crash-isolation.md + static-followup: 437-byte Hoopa bridge text at 0x01F1194E (owner 0x01E7093B) is the source of the RAM02039600 24-byte match; callback RAM02039610 overwritten (E3E800D8). Unapplied, English in the crashing ROM; excluded from translation and left English.',
}
_HELPER = ('buffer1/2/3 helper strings of the Hoopa bridge scene (opcode 0x85 writers at ROM 0x01E709DB/0x01E70A06 write him/he/son or '
           'her/she/daughter into buffer3 etc.): the unterminated-buffer3 hypothesis in docs/ja-phase7-runtime-crash-static-followup.md '
           'is about exactly these buffers, so they stay English too.')
for _i in ('scr_1F41B12', 'scr_1F8BEE7', 'scr_1F8DD33', 'scr_1FA7652', 'tbl_gendered_dialogue_fragments_00037_1F41B0E',
           'tbl_gendered_dialogue_fragments_00048_1FA764E'):
    CRASH[_i] = _HELPER

# ---- maps -> segments ---------------------------------------------------------------------
seg_of_map = {}
for sid, v in routes['segments'].items():
    for k, mv in scan.items():
        if mv['name'] in v['regions'] and k not in routes['excluded_maps']:
            seg_of_map.setdefault(k, (sid, 'region'))
for k in routes['start_maps']:
    seg_of_map[k] = ('seg1', 'start')
DEFAULT_PARTIAL = {  # gym3 only. prologue cutscene hosts: only the level-script block, not the host map's own NPC text
    'map_003_096': ('seg1', 0x1F11000, 0x1F11E00),
    'map_002_055': ('seg1', 0x1F11000, 0x1F11E00),
    'map_003_088': ('seg1', 0x1F11000, 0x1F11E00),
}
inbound = collections.defaultdict(set)
for k, v in scan.items():
    for x in set(v['warps']):
        inbound[x].add(k)
for k, v in scan.items():
    if k.startswith('map_000_') and k not in seg_of_map and inbound[k] & set(seg_of_map):
        seg_of_map[k] = (min(seg_of_map[x][0] for x in inbound[k] & set(seg_of_map)), 'shared_interior')
PARTIAL = {k: tuple(v) for k, v in routes['partial_hosts'].items()} if 'partial_hosts' in routes else DEFAULT_PARTIAL
UI_SCOPE = routes.get('ui_scope', True)           # False: later rounds translate story text only (+ trainer names), menus are done
TIERB_WINDOW = routes.get('tierB_window', 64)

story = {}  # id -> dict
for k, (sid, how) in seg_of_map.items():
    for i, r in scan[k]['refs'].items():
        s = story.setdefault(i, {'segment': sid, 'maps': {}, 'roles': set(), 'trainers': set()})
        s['segment'] = min(s['segment'], sid)
        s['maps'].setdefault(scan[k]['name'], set()).add(k)
        for kind, role, depth, *tr in r['kinds']:
            s['roles'].add(role)
            if tr and tr[0] is not None:
                s['trainers'].add(tr[0] & 0x7FFF)
for k, (sid, lo, hi) in PARTIAL.items():
    for i, r in scan[k]['refs'].items():
        a = int(byid[i]['address'], 16)
        if lo <= a < hi and any(x[0] in ('level_condition', 'level') for x in r['kinds']):
            s = story.setdefault(i, {'segment': sid, 'maps': {}, 'roles': set(), 'trainers': set()})
            s['maps'].setdefault('Prologue cutscene (' + scan[k]['name'] + ' host)', set()).add(k)
            s['segment'] = min(s['segment'], sid)
            for kind, role, depth, *tr in r['kinds']:
                s['roles'].add(role)

# Tier B: pointer owners 0..64 bytes after a parser stop (unknown Unbound opcode) inside an included map's script,
# and not inside any instruction any map walk already decoded. High-recall, lower-precision; flagged ref_tier=B.
import bisect as _b
_iv = sorted((a, b) for v in scan.values() for a, b in v.get('iv', []))
_ivs = [a for a, _ in _iv]
def _decoded(p):
    j = _b.bisect_right(_ivs, p) - 1
    return j >= 0 and _iv[j][0] <= p < _iv[j][1]
_gaps = sorted((int(off, 16), k) for k in seg_of_map for off in scan[k].get('gaps', {}))
_gs = [g for g, _ in _gaps]
SCRIPTISH = {'scripts', 'plain_scripts', 'gendered_dialogue_fragments', 'pointer_texts'}
tierB = {}
for e in prep:
    if e['category'] not in SCRIPTISH or e['id'] in story:
        continue
    for ps in e['pointer_sources']:
        p = int(ps, 16)
        j = _b.bisect_right(_gs, p) - 1
        if j >= 0 and 0 <= p - _gs[j] <= 64 and not _decoded(p):
            k = _gaps[j][1]
            tierB.setdefault(e['id'], set()).add(k)
for i, ks in tierB.items():
    sid = min(seg_of_map[k][0] for k in ks)
    story[i] = {'segment': sid, 'maps': {scan[k]['name']: {k} for k in ks}, 'roles': {'AFTER_PARSER_STOP'}, 'trainers': set(), 'tier': 'B'}

# Tier C (backfill of an earlier round): same idea with a wider window, only for the maps of that round
BF = routes.get('backfill')
if BF:
    bf_sel = json.loads((ROOT / 'work' / BF['from'] / 'selection.json').read_text())
    bf_gaps = sorted((int(off, 16), k) for k in bf_sel['meta']['included_maps'] for off in scan[k].get('gaps', {}))
    bf_gs = [g for g, _ in bf_gaps]
    for e in prep:
        if e['category'] not in SCRIPTISH or e['id'] in story:
            continue
        for ps in e['pointer_sources']:
            p = int(ps, 16)
            j = _b.bisect_right(bf_gs, p) - 1
            if j >= 0 and 0 <= p - bf_gs[j] <= BF['window'] and not _decoded(p):
                k = bf_gaps[j][1]
                s = story.setdefault(e['id'], {'segment': BF['segment'], 'maps': {}, 'roles': {'AFTER_PARSER_STOP_WIDE'}, 'trainers': set(), 'tier': 'C'})
                s['maps'].setdefault(scan[k]['name'], set()).add(k)
tierC = [i for i, s in story.items() if s.get('tier') == 'C']

# trainer ids found in story scripts -> trainer_names table rows (table_index == trainer id)
trainer_ids = set()
for s in story.values():
    trainer_ids |= s['trainers']
tn_by_idx = {e['table_index']: e['id'] for e in prep if e['category'] == 'trainer_names'}
trainer_seg = {}
for i, s in story.items():
    for t in s['trainers']:
        trainer_seg[t] = min(trainer_seg.get(t, 'seg9'), s['segment'])

# ---- UI scope ------------------------------------------------------------------------------
UI_ALL = {  # category -> subgroup label
    'pokemon_names': 'names', 'move_names': 'names', 'item_names': 'names', 'ability_names': 'names',
    'nature_names': 'names', 'type_names': 'names', 'habitat_names': 'names', 'map_names': 'names',
    'trainer_classes': 'names', 'pokedex_form_names': 'names', 'day_names': 'names',
    'move_descriptions': 'descriptions', 'item_descriptions': 'descriptions',
    'ability_descriptions': 'descriptions',
    'battle_messages': 'battle', 'move_learning': 'battle',
    'mission_names': 'mission', 'mission_descriptions': 'mission', 'mission_objectives': 'mission', 'mission_log': 'mission',
    'setting_names': 'menu', 'start_menu_labels': 'menu', 'trade_messages': 'menu',
}
UI_PREFIX = 'menu_'
POKEDEX_PREFILL_ONLY = {'pokedex_species', 'pokedex_descriptions'}

def ui_subgroup(cat):
    if not UI_SCOPE: return None
    if cat in UI_ALL: return UI_ALL[cat]
    if cat.startswith(UI_PREFIX): return 'menu'
    return None

# ids an earlier round already translated (a non-empty answer in filled/*.json, or a validated PokeAPI prefill)
prior = {}
for name in routes.get('exclude_sets', []):
    d = ROOT / 'work' / name
    for f in sorted((d / 'filled').glob('*.json')):
        doc = json.loads(f.read_text())
        rows = doc['translations'] if 'translations' in doc else {r['id']: (r.get('ja_segments') if r.get('fa_segments') else r.get('ja')) for r in doc['entries']}
        for i, v in rows.items():
            if (v if isinstance(v, str) else any(x.strip() for x in v)):
                prior[i] = name
    for i in json.loads((d / 'prefilled.json').read_text())['entries']:
        prior[i] = name
excluded = collections.OrderedDict((k, []) for k in ('applied', 'applied_alias_overlap', 'prior_round', 'keep_english', 'crash', 'no_text', 'out_of_scope'))
cands = {}
for e in prep:
    i = e['id']
    if i in applied: excluded['applied'].append(i); continue
    if i in prior: excluded['prior_round'].append(i); continue
    if i in keep_en: excluded['keep_english'].append(i); continue
    if i in CRASH: excluded['crash'].append(i); continue
    if overlaps_applied(e): excluded['applied_alias_overlap'].append(i); continue
    if not (e.get('translation_source') or '').strip(): excluded['no_text'].append(i); continue
    cat = e['category']
    sub = ui_subgroup(cat)
    rec = None
    if i in story:
        s = story[i]
        rec = {'group': 'ui' if sub else 'story', 'subgroup': sub or cat, 'segment': s['segment'],
               'maps': sorted(s['maps']), 'roles': sorted(s['roles']), 'via': 'map_script', 'ref_tier': s.get('tier', 'A'),
               'trainers': sorted(s['trainers'])}
    elif sub:
        rec = {'group': 'ui', 'subgroup': sub, 'segment': None, 'maps': [], 'roles': [], 'via': 'ui_category'}
    elif cat == 'trainer_names':
        t = e['table_index']
        if t in trainer_seg:
            rec = {'group': 'ui', 'subgroup': 'trainer_names', 'segment': trainer_seg[t], 'maps': [],
                   'roles': ['trainer_id_in_story_script'], 'via': 'trainerbattle'}
    elif UI_SCOPE and cat in POKEDEX_PREFILL_ONLY:
        rec = {'group': 'ui', 'subgroup': 'pokedex_prefill_only', 'segment': None, 'maps': [], 'roles': [], 'via': 'pokeapi_only'}
    if rec is None:
        excluded['out_of_scope'].append(i); continue
    cands[i] = rec

# ---- PokeAPI ja-hrkt prefill -----------------------------------------------------------------
pa_ids = [i for i in cands if byid[i]['category'] in CATEGORY_SPECS]
loc = PokeAPILocalizer('ja', ROOT / '.cache/pokeapi') if pa_ids else None
shadow = [dict(byid[i]) for i in pa_ids]
print('PokeAPI candidates', len(shadow), flush=True)
def prog(c, t, n):
    if c % 500 == 0: print(f'  pokeapi {c}/{t} hit {n}', flush=True)
tr, ca = apply_pokeapi_translations(shadow, loc, prog, workers=8) if shadow else (0, 0)
pokeapi = {e['id']: e['translated'] for e in shadow if e.get('translated')}
print('PokeAPI matched', tr, '/', ca)
for i, v in pokeapi.items():
    cands[i]['pokeapi'] = v
# pokedex entries without PokeAPI value are out of scope
for i in [i for i, r in cands.items() if r['subgroup'] == 'pokedex_prefill_only' and i not in pokeapi]:
    del cands[i]; excluded['out_of_scope'].append(i)

# ---- relocation facts on the *current JA base ROM* ----------------------------------------
def reloc_info(e):
    a = int(e['address'], 16)
    src = [int(x, 16) for x in (e.get('pointer_sources') or [])]
    if e.get('no_relocation') or e['category'] == 'pointer_texts' or not src:
        return False, 'fixed slot' if not src else ('no_relocation' if e.get('no_relocation') else 'pointer_texts')
    ok = all(inj['current_pointer_matches'](base, s, 0x08000000 + a) for s in src)
    if not ok: return False, 'pointer owners do not match on base ROM'
    if not all(inj['plausible_pointer_source'](base, s) for s in src): return False, 'implausible pointer owner'
    return True, 'relocatable'
for i, r in cands.items():
    e = byid[i]
    r['can_relocate'], r['reloc_note'] = reloc_info(e)
    r['slot_bytes'] = e['byte_length']
    p = inv_by[i]
    r['prior_status'] = p['status']
    if p.get('candidate_japanese') and p['status'] != 'APPLIED_JAPANESE':
        r['prior_draft'] = p['candidate_japanese']
    if p['holds'].get('primary_reason'):
        r['prior_hold'] = p['holds']['primary_reason']
    if i in story:
        pass

# FA segments (ROM-derived) for story/UI script entries whose original contains \l
fa_count = 0
for i, r in cands.items():
    e = byid[i]
    orig = e['original'][1:-1] if e['original'][:1] == '"' else e['original']
    if '\\l' in orig:
        a = int(e['address'], 16)
        segs = parse_raw_segments(rom[a:a + e['byte_length']], rom_offset=a)
        r['fa_segments'] = [{'text': s['text'], 'after': s['after_control']} for s in segs]
        fa_count += 1
print('FA entries', fa_count)

# trainer id -> name for speaker hints
trainer_info = {t: byid[tn_by_idx[t]]['translation_source'] for t in trainer_ids if t in tn_by_idx}

out = {'meta': {'tierB_count': len(tierB), 'tierC_count': len(tierC), 'prior_rounds': routes.get('exclude_sets', []), 'rom_md5': '9cad8e771940e7f7094d13911552cef0', 'base_rom_md5': 'ddaa2cff9931d0d0b71f3eab5fb685b9',
                'segments': {k: v['label'] for k, v in routes['segments'].items()},
                'included_maps': {k: {'segment': v[0], 'how': v[1], 'name': scan[k]['name']} for k, v in sorted(seg_of_map.items())},
                'partial_cutscene_hosts': {k: list(v) for k, v in PARTIAL.items()},
                'crash_excluded': CRASH},
       'excluded': {k: v for k, v in excluded.items()},
       'entries': cands, 'trainer_info': trainer_info}
(W / 'selection.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print('selected', len(cands), {k: len(v) for k, v in excluded.items()})

#!/usr/bin/env python3
"""Static map/script scan reusing the repo's Phase 7B decoders (read-only).
Writes work/gym3/mapscan.json: per map -> name, warps/connections/script-warps, text refs, trainer ids.
"""
import hashlib, json, sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.build_ja_phase7_story_attribution as A

rom = (ROOT / 'rom/unbound.gba').read_bytes()
assert hashlib.md5(rom).hexdigest() == '9cad8e771940e7f7094d13911552cef0'
ents = json.loads((ROOT / 'work/gym3/prepared.json').read_text())['entries']
offsets = defaultdict(list); spans = []
for e in ents:
    a = int(e['address'], 16); offsets[a].append(e['id']); spans.append((a, a + e['byte_length']))
starts = sorted(a for a, _ in spans); ends = {}
for a, b in spans: ends[a] = max(ends.get(a, 0), b)
class TS:
    def contains(self, pc):
        i = bisect_right(starts, pc) - 1
        return i >= 0 and pc < ends[starts[i]]
# Extension (own evidence, see audit log): Unbound hooks opcode 0x81 but every stop site is followed by a
# validly decodable command stream (81 0F 00 <ptr> 09 06 02 ; 81 21 vv vv xx xx 06 ..), i.e. 0x81 is a 1-byte prefix.
A.LENGTHS[0x81] = 1
BLOCKED = A.UNPROVED_PATCHED_OPCODES - {0x81}
_orig_decode = A.decode_command
def _decode(rom_, pc):
    # CFRU trainerbattle modes 13/14 (two text pointers at +6/+10, 14 bytes) and 15 (one text pointer at +6, 10 bytes);
    # layout taken from the project's own extractor rules (001_extract_unbound_text.py is_trainerbattle_text_pointer_source).
    if rom_[pc] == 0x5C and rom_[pc + 1] in (13, 14, 15) and pc + 14 <= len(rom_):
        size = 10 if rom_[pc + 1] == 15 else 14
        node = {**A.location(pc), 'opcode': '0x5C', 'length': size, 'bytes': rom_[pc:pc + size].hex(' '),
                'text_operands': [], 'edges': [], 'trainer_mode': rom_[pc + 1],
                'trainer_id': A.u16(rom_, pc + 2)}
        for d in ((6,) if size == 10 else (6, 10)):
            t = A.gba_pointer(rom_, pc + d)
            if t is not None:
                node['text_operands'].append({'owner': A.hx(pc + d), 'target': A.hx(t), 'role': 'TRAINERBATTLE_TEXT'})
        node['edges'].append({'kind': 'fallthrough', 'target': A.hx(pc + size)})
        return node, None
    return _orig_decode(rom_, pc)
A.decode_command = _decode
maps, roots, audit = A.collect_maps(rom)
nodes = {}
by_map = {m['map_id']: m for m in maps}
out = {}
for m in maps:
    h = int(m['header']['rom_offset'], 16)
    ev = A.gba_pointer(rom, h + 4)
    warps = []
    if ev is not None:
        n = rom[ev + 1]; p = A.gba_pointer(rom, ev + 8)
        for j in range(n):
            r = p + 8 * j
            warps.append(f'map_{rom[r+7]:03d}_{rom[r+6]:03d}')
    conns = []
    cp = A.gba_pointer(rom, h + 12)
    if cp is not None:
        cnt = int.from_bytes(rom[cp:cp + 4], 'little'); tab = A.gba_pointer(rom, cp + 4)
        if tab is not None and cnt < 16:
            for j in range(cnt):
                r = tab + 12 * j
                conns.append(f'map_{rom[r+8]:03d}_{rom[r+9]:03d}')
    out[m['map_id']] = {'name': m['map_name'], 'section': m['region_section_id'], 'warps': sorted(set(warps)),
                        'connections': sorted(set(conns)), 'script_warps': [], 'refs': {}, 'trainers': [], 'roots': len(m['root_ids'])}
ts = TS()
for root in roots:
    mid = root.get('map_id')
    if mid is None: continue
    w = A.walk_script(rom, root, offsets, nodes, ts, BLOCKED)
    o = out[mid]
    for r in w['references']:
        k = r['id']; cur = o['refs'].get(k)
        item = [root['kind'], r['role'], r['call_depth']]
        if r['role'] == 'TRAINERBATTLE_TEXT':
            item.append(nodes[r['command_offset']].get('trainer_id'))
        if cur is None: o['refs'][k] = {'kinds': [item]}
        elif item not in cur['kinds']: cur['kinds'].append(item)
    for g in w['parse_gaps']:
        if g['reason'] in ('PATCHED_HANDLER_OPERANDS_UNPROVEN','UNSUPPORTED_OPCODE_OR_MODE'):
            o.setdefault('gaps', {})[g['offset']] = [g['reason'], g.get('byte')]
    for off in w['instruction_offsets']:
        n = nodes[off]
        op = int(n['opcode'], 16)
        pc = int(off, 16)
        o.setdefault('iv', []).append([pc, pc + n['length']])
        if op in range(0x39, 0x3F):  # warp, warpmuted, warpwalk, warphole, warpteleport, warpteleport2? (bank,map,...)
            d = f'map_{rom[pc+1]:03d}_{rom[pc+2]:03d}'
            if d not in o['script_warps']: o['script_warps'].append(d)
        if op == 0x5C and 'trainer_id' in n and n['trainer_id'] not in o['trainers']:
            o['trainers'].append(n['trainer_id'])
for o in out.values():
    iv = sorted(o.get('iv', []), key=lambda x: x[0]); merged = []
    for a, b in iv:
        if merged and a <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], b)
        else: merged.append([a, b])
    o['iv'] = merged
json.dump(out, open(ROOT / 'work/gym3/mapscan.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'maps; refs total', sum(len(v['refs']) for v in out.values()))

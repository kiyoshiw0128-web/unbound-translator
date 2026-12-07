#!/usr/bin/env python3
"""Rebuild out/unbound-ja-phase6-cleanup-batch04.gba from the tracked Phase 7A inventory.

The inventory (out/phase7/ja_full_localization_inventory.json, tracked in git) records, for each of
the 2,403 applied entries, the controlfixed Japanese text, placement, destination offset and payload
SHA-256 as byte-verified against the batch04 ROM. This script re-encodes each text with the project's
own injector encoder, checks it against the recorded payload hash, and writes it into a copy of the
source ROM. Success is judged by the final MD5/SHA-256 only.
"""
import hashlib
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.pcs_text import Charmap  # noqa: E402

SOURCE_MD5 = '9cad8e771940e7f7094d13911552cef0'
EXPECTED_MD5 = 'ddaa2cff9931d0d0b71f3eab5fb685b9'
EXPECTED_SHA = '0d1d00e7b0f4f113514abbcf1907e6d8949fd12b9193bf2cb0ad764ace5559d8'
OUT = ROOT / 'out/unbound-ja-phase6-cleanup-batch04.gba'
# The inventory records one owner for these two Phase 5F buffer literals; docs/ja-phase5-final.md lists all five.
EXTRA_OWNERS = {
    'scr_1F1A9C6': ['0x1E74C91', '0x1E74CEE', '0x1E74D4B', '0x1E74DA8', '0x1E74E05'],
    'scr_1F1A9C9': ['0x1E74CBB', '0x1E74D18', '0x1E74D75', '0x1E74DD2', '0x1E74E2F'],
}


def main():
    source = (ROOT / 'rom/unbound.gba').read_bytes()
    assert hashlib.md5(source).hexdigest() == SOURCE_MD5, 'source ROM MD5 mismatch'
    inventory = json.loads((ROOT / 'out/phase7/ja_full_localization_inventory.json').read_text(encoding='utf-8'))
    assert inventory['metadata']['baseline_sha256_before_and_after'] == EXPECTED_SHA
    applied = [e for e in inventory['entries'] if e['status'] == 'APPLIED_JAPANESE']
    assert len(applied) == 2403, len(applied)
    injector, codec = runpy.run_path(str(ROOT / '005_hybrid_injector.py')), Charmap('ja-pages')
    rom = bytearray(source)
    bad = []
    for e in applied:
        v = e['applied_rom_verification']
        row = {**e['source'], 'translated': e['candidate_japanese']}
        payload = injector['encode_text'](codec, injector['translation_for_injection'](row),
                                          plain_script=row['category'] == 'plain_scripts')
        if len(payload) != v['payload_bytes'] or hashlib.sha256(payload).hexdigest() != v['payload_sha256']:
            bad.append(e['id'])
            continue
        pos, slot, dest = int(e['source']['address'], 16), e['source']['byte_length'], int(v['destination_offset'], 16)
        if v['placement'] == 'IN_PLACE':
            assert dest == pos and len(payload) <= slot
            rom[pos:pos + slot] = payload.ljust(slot, b'\xff')
        else:
            assert v['placement'] == 'RELOCATED'
            rom[dest:dest + len(payload)] = payload
            for p in EXTRA_OWNERS.get(e['id'], e['pointer_ownership']['recorded_sources']):
                p = int(p, 16)
                assert source[p:p + 4] == (pos + 0x08000000).to_bytes(4, 'little'), (e['id'], hex(p))
                rom[p:p + 4] = (dest + 0x08000000).to_bytes(4, 'little')
    print('payload mismatches:', len(bad), bad[:10])
    OUT.write_bytes(rom)
    md5, sha = hashlib.md5(rom).hexdigest(), hashlib.sha256(rom).hexdigest()
    print('MD5   ', md5, 'MATCH' if md5 == EXPECTED_MD5 else 'DIFFERS')
    print('SHA256', sha, 'MATCH' if sha == EXPECTED_SHA else 'DIFFERS')
    sys.exit(0 if md5 == EXPECTED_MD5 and not bad else 1)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Put the English default player names back into a built Japanese ROM.

    .venv/bin/python local_build/fix_default_player_names.py IN.gba OUT.gba

Unbound's new-game code (ROM 0x1EC7A0C) StringCopies "Francis" (boy) or "Fresia" (girl) into
gSaveBlock2.playerName, an 8-byte field (7 characters + FF) followed by playerGender. The Japanese
entries scr_1F0EF10 / scr_1F0EF18 encode to 10 and 9 bytes, so the copy writes 0x16 or 0xFF into
playerGender. checkplayergender then matches neither 0 nor 1, the prologue helper at 0x1E709DB never
fills [buffer3], and expanding the bridge text scr_1F1194E copies gStringVar3 into gStringVar4 without
end, over RAM up to the scanline callback at 0x02039610: the freeze on the bridge with Hoopa.

This script restores both entries to the source ROM bytes: the pointer word goes back to the English
string and the relocated payload goes back to free space (FF). It changes nothing else and refuses to
run on a ROM whose bytes there are not the inventory's Japanese payload or the English original.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_MD5 = '9cad8e771940e7f7094d13911552cef0'
PLAYER_NAME_BYTES = 8
REVERT_IDS = ('scr_1F0EF10', 'scr_1F0EF18')  # "Francis", "Fresia"


def main(src_path, dst_path):
    source = (ROOT / 'rom/unbound.gba').read_bytes()
    assert hashlib.md5(source).hexdigest() == SOURCE_MD5, 'rom/unbound.gba is not the expected source ROM'
    inventory = json.loads((ROOT / 'out/phase7/ja_full_localization_inventory.json').read_text(encoding='utf-8'))
    entries = {e['id']: e for e in inventory['entries'] if e['id'] in REVERT_IDS}
    rom = bytearray(Path(src_path).read_bytes())
    changed = []
    for eid in REVERT_IDS:
        e = entries[eid]
        v = e['applied_rom_verification']
        assert v['placement'] == 'RELOCATED', eid
        assert e['source']['byte_length'] <= PLAYER_NAME_BYTES, eid
        english, dest, size = int(e['source']['address'], 16), int(v['destination_offset'], 16), v['payload_bytes']
        for owner in e['pointer_ownership']['recorded_sources']:
            p = int(owner, 16)
            word = int.from_bytes(rom[p:p + 4], 'little')
            if word == english + 0x08000000:
                assert rom[dest:dest + size] == source[dest:dest + size], (eid, 'pointer reverted but payload still present')
                continue
            assert word == dest + 0x08000000, (eid, hex(p), hex(word))
            assert hashlib.sha256(rom[dest:dest + size]).hexdigest() == v['payload_sha256'], (eid, 'unexpected payload')
            rom[p:p + 4] = source[p:p + 4]
            rom[dest:dest + size] = source[dest:dest + size]
            changed.append((eid, hex(p), hex(dest), size))
    Path(dst_path).write_bytes(rom)
    print('reverted:', changed or 'nothing (already English)')
    print('MD5', hashlib.md5(rom).hexdigest())


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__.splitlines()[2])
    main(sys.argv[1], sys.argv[2])

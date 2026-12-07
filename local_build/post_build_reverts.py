#!/usr/bin/env python3
"""Put English bytes back where an applied inventory translation breaks the game. Run on a built Japanese ROM.

    .venv/bin/python local_build/post_build_reverts.py IN.gba OUT.gba

The 2,403 inventory entries are rebuilt as single-byte kana (work/gym3/build.py proves each decodes to the batch04 text),
so fixes to them happen here, after the build. Evidence for each item: .audit/unbound-ja-bridge-crash.tsv.

With single-byte kana the names below are 3-6 bytes, so none of them is reverted any more. A revert only happens
when the entry's bytes exceed its RAM capacity (work/gym3/ram_copy_capacity.json), so a longer future name stays safe.

ENTRY_REVERTS: the whole entry goes back to English (every pointer word to the English string, payload to FF).
  Francis / Fresia: new-game code 0x1EC7A0C StringCopies them into the 8-byte gSaveBlock2.playerName; the two-page
  Japanese (10 / 9 bytes) overwrote playerGender and the prologue bridge scene froze.
WORD_RESTORES: single pointer words go back to the source ROM bytes; the Japanese payload stays for the other words.
  In-game trade records (table 0x1FB7074, 40-byte records, OT name pointer at +4): SetMonData(MON_DATA_OT_NAME)
  keeps 7 bytes, so a Japanese name over 8 bytes (two-page encoding: 9-10) loses its closing FC 16 / FF (Tessy keeps a dangling FC, which
  makes the text reader and StringExpandPlaceholders run past the end), and the traded-Pokémon check (StringCompare at
  0x09ED80AC) never matches. The trade records keep the English OT name; dialogue keeps the Japanese.
  0xB21C48 (always restored): not a pointer but PCM sample bytes (wave 0x08B2148C) that equal the address of 'B2F'.
Refuses to touch a word that is neither the source bytes nor a pointer to the entry's inventory payload.
"""
import hashlib
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'local_build/font'))
import textcheck  # noqa: E402
SOURCE_MD5 = '9cad8e771940e7f7094d13911552cef0'
ENTRY_REVERTS = ('scr_1F0EF10', 'scr_1F0EF18')  # "Francis", "Fresia"
TRADE_OT = {'scr_1F15C64': (0x1FB72D0, 0x1FB72F8, 0x1FB7320),   # Mirskle 10 B
            'scr_1F17ADA': (0x1FB74B0, 0x1FB74D8, 0x1FB7500),   # Galavan 10 B
            'scr_1F18108': (0x1FB7528, 0x1FB7550, 0x1FB7578),   # Big Mo 10 B
            'scr_1F187A9': (0x1FB75A0, 0x1FB75C8, 0x1FB75F0)}   # Tessy 9 B
WORD_RESTORES = {**{p: i for i, ps in TRADE_OT.items() for p in ps}, 0xB21C48: 'scr_1F6F602'}  # 'B2F' false pointer


def main(src_path, dst_path):
    source = (ROOT / 'rom/unbound.gba').read_bytes()
    assert hashlib.md5(source).hexdigest() == SOURCE_MD5, 'rom/unbound.gba is not the expected source ROM'
    inventory = json.loads((ROOT / 'out/phase7/ja_full_localization_inventory.json').read_text(encoding='utf-8'))
    capacity = json.loads((ROOT / 'work/gym3/ram_copy_capacity.json').read_text(encoding='utf-8'))['entries']
    wanted = set(ENTRY_REVERTS) | set(WORD_RESTORES.values())
    entries = {e['id']: e for e in inventory['entries'] if e['id'] in wanted}
    payloads = textcheck.inventory_payloads(list(entries.values()), runpy.run_path(str(ROOT / '005_hybrid_injector.py')))
    rom = bytearray(Path(src_path).read_bytes())
    changed = []

    def payload(eid):
        v = entries[eid]['applied_rom_verification']
        assert v['placement'] == 'RELOCATED', eid
        new_payload = payloads[eid][1]
        return int(entries[eid]['source']['address'], 16), int(v['destination_offset'], 16), len(new_payload), new_payload

    def restore_word(eid, p):
        english, dest, size, expected = payload(eid)
        word = int.from_bytes(rom[p:p + 4], 'little')
        if rom[p:p + 4] == source[p:p + 4]:
            return False
        assert word == dest + 0x08000000, (eid, hex(p), hex(word))
        assert rom[dest:dest + size] == expected, (eid, 'unexpected payload')
        rom[p:p + 4] = source[p:p + 4]
        return True

    def too_long(eid):
        return eid in capacity and len(payloads[eid][1]) > capacity[eid]['capacity']

    for eid in ENTRY_REVERTS:
        if not too_long(eid):
            continue
        english, dest, size, expected = payload(eid)
        hits = [p for p in map(lambda s: int(s, 16), entries[eid]['pointer_ownership']['recorded_sources']) if restore_word(eid, p)]
        if hits:
            rom[dest:dest + size] = source[dest:dest + size]
            changed.append((eid, 'entry', [hex(p) for p in hits], hex(dest), size))
    for p, eid in WORD_RESTORES.items():
        if eid in TRADE_OT and not too_long(eid):
            continue
        assert hex(p).upper().replace('0X', '0x') in entries[eid]['pointer_ownership']['recorded_sources'], (eid, hex(p))
        if restore_word(eid, p):
            changed.append((eid, 'word', hex(p)))
    Path(dst_path).write_bytes(rom)
    print('reverted:', changed or 'nothing (already English)')
    print('MD5', hashlib.md5(rom).hexdigest())


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__.splitlines()[2])
    main(sys.argv[1], sys.argv[2])

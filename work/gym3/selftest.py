#!/usr/bin/env python3
"""Builds work/gym3/selftest/{pristine,filled_good,filled_bad}/ from real batch rows (3 good + 3 broken hand-made translations)."""
import copy, glob, json
from pathlib import Path
W = Path(__file__).resolve().parent
rows = {}
for f in sorted(glob.glob(str(W / 'batches/*.json'))):
    for r in json.load(open(f))['entries']:
        rows[r['id']] = r
GOOD = {
    'scr_1EE6082': ('ja', 'すみません。 わたしは いま おしごと ちゅうです。 ごようの ない かたは じゃまを しないで いただけますか。'),
    'scr_1EE5F36': ('ja_segments', ['てもちに あきが ないようです。', 'うまれたばかりの ポケモンを', 'つれて いけません。', 'あきを つくって また きてね。']),
    'tbl_move_names_00355_A41C17': ('ja', 'ドレインファング'),
}
BAD = {
    # 1 kanji + quotes (not on the kana page)
    'scr_1EE6082': ('ja', '今は仕事中です。「邪魔しないで」'),
    # 2 protected tokens swapped (control order changed)
    'tbl_battle_messages_00001_3FB265': ('ja', '[player-name-2]は [raw-escape-1]の けいけんちを [raw-escape-3]ポイント もらった！'),
    # 3 fixed 13-byte slot overflow
    'tbl_move_names_00467_A421C7': ('ja', 'ドレインキッスのこうげき'),
}
BAD_EXTRA = {
    'scr_1EE5F36': ('ja_segments', ['てもちに あきが ないようです。', 'うまれたばかりの ポケモンを つれていけません。 あきを つくって また きてね。']),  # wrong segment count
}
def build(name, picks, ids):
    pr = {'batch': name, 'entries': [copy.deepcopy(rows[i]) for i in ids]}
    fl = copy.deepcopy(pr)
    for r in fl['entries']:
        k, v = picks[r['id']]
        r[k] = v
    (W / 'selftest' / 'pristine').mkdir(parents=True, exist_ok=True)
    (W / 'selftest' / 'pristine' / f'{name}.json').write_text(json.dumps(pr, ensure_ascii=False, indent=1))
    (W / 'selftest' / 'filled').mkdir(parents=True, exist_ok=True)
    (W / 'selftest' / 'filled' / f'{name}.json').write_text(json.dumps(fl, ensure_ascii=False, indent=1))
build('good', GOOD, list(GOOD))
build('bad', BAD, list(BAD))
build('mixed', {**{k: v for k, v in GOOD.items()}, **{'tbl_battle_messages_00001_3FB265': BAD['tbl_battle_messages_00001_3FB265'], 'tbl_move_names_00467_A421C7': BAD['tbl_move_names_00467_A421C7']}}, list(GOOD) + ['tbl_battle_messages_00001_3FB265', 'tbl_move_names_00467_A421C7'])

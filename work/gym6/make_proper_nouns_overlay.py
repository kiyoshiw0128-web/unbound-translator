#!/usr/bin/env python3
"""Writes work/gym6/proper_nouns_overlay.json = terms the shared work/gym3/proper_nouns.json does not have (check_batch merges both).

  1. map names that gym3's filled/ answers already translated (so gym6 dialogue reuses them),
  2. NEW below: gym6 story names/places/items with no official source offline (katakana transliteration; official forms where known).
Existing shared values are never changed. Every value must pass gymlib.bad_chars (kana page) and fit the 1-key rule."""
import json
import os
import sys
from pathlib import Path

os.environ["GYM"] = "gym6"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gym3"))
from gymlib import SHARED, W, bad_chars, load_prepared, prior_translations  # noqa: E402

NEW = {
    # people (no official JP source offline: transliteration; Looker/Melony are official)
    "Lady Ivory": "レディアイボリー", "Thanasis": "サナシス", "Lixdel": "リクスデル", "Criminon": "クリミノン",
    "Skeli": "スケリ", "Golche": "ゴルチェ", "Vire": "ビレ", "Flo": "フロー", "Chad": "チャド", "Harth": "ハース",
    "Kwen": "クウェン", "Davy": "デイビー", "Mayo": "マヨ", "Looker": "ハンサム", "Melony": "メロン",
    # things
    "Battery Badge": "バッテリーバッジ", "Ring Badge": "リングバッジ", "Prison Stone": "プリズンストーン",
    "Swords of Justice": "せいけんし", "Ring Challenge": "リングチャレンジ", "Key Card": "キーカード",
    "Medicine Box": "メディシンボックス", "Dream Mist": "ドリームミスト", "Yellow Shards": "きいろいかけら",
    # place epithets on signs
    "Autumn River": "オータムリバー", "Borrius Channel": "ボーリウスかいきょう", "Thundercap Highland": "サンダーキャップこうげん",
}


def main():
    shared = json.loads((SHARED / "proper_nouns.json").read_text(encoding="utf-8"))
    taken = {k.lower() for k in shared}
    prep = load_prepared()
    out = {}
    for i, (_, ja) in sorted(prior_translations(["gym3"]).items()):
        e = prep.get(i)
        if e and e["category"] in ("map_names",) and isinstance(ja, str):
            en = (e.get("translation_source") or "").strip()
            if en and en.lower() not in taken and en not in out and "[" not in en and "\\" not in en:
                out[en] = ja
    for k, v in NEW.items():
        assert k.lower() not in taken, f"{k} is already a shared term"
        out[k] = v
    bad = {k: bad_chars(v) for k, v in out.items() if bad_chars(v)}
    assert not bad, bad
    (W / "proper_nouns_overlay.json").write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} overlay terms ({len(NEW)} new decisions, {len(out) - len(NEW)} from gym3 map-name answers)")


if __name__ == "__main__":
    main()

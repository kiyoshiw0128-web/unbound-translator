#!/usr/bin/env python3
"""Writes work/gym8/proper_nouns_overlay.json = terms the shared work/gym3/proper_nouns.json does not have (check_batch merges both).

  1. every term of work/gym6/proper_nouns_overlay.json (carried over unchanged, so one file serves the checker),
  2. map names that gym3/gym6 filled answers already translated and that nobody listed yet,
  3. NEW below: gym8 story names/places/items with no official source offline (katakana transliteration; Meloetta is official).
Existing shared and gym6 values are never changed. Every value must pass gymlib.bad_chars (kana page)."""
import json
import os
import sys
from pathlib import Path

os.environ["GYM"] = "gym8"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gym3"))
from gymlib import ROOT, SHARED, W, bad_chars, load_prepared, prior_translations  # noqa: E402

NEW = {
    # people (no official JP source offline: transliteration)
    "Elias": "エライアス", "Arabella": "アラベラ", "Penny": "ペニー", "Moleman": "モールマン", "Artie": "アーティ",
    "Krystal": "クリスタル", "Sparky": "スパーキー", "Captain Davy": "キャプテンデイビー", "Nex": "ネックス",
    "Scamo": "スカモ", "Meloetta": "メロエッタ",
    # badges, items, things
    "Swamp Badge": "スワンプバッジ", "Time Badge": "タイムバッジ", "Hip Waders": "ヒップウェーダー", "S.S. Ticket": "S.S.チケット",
    "Shards": "かけら", "Safari Game": "サファリゲーム", "Forest Guardian": "もりのしゅごしゃ",
    "Seaport Burglar Society": "シーポートどろぼうかい", "Moomoo Farm": "モーモーぼくじょう", "Magnolia Café": "マグノリアカフェ",
    "Pep Quiz": "ペップクイズ", "Camomons Battle House": "カモモンバトルハウス",
    # place epithets on signs
    "Victory Ascent": "しょうりのさか",
}


def main():
    shared = json.loads((SHARED / "proper_nouns.json").read_text(encoding="utf-8"))
    taken = {k.lower() for k in shared}
    prep = load_prepared()
    out = {}
    for k, v in json.loads((ROOT / "work/gym6/proper_nouns_overlay.json").read_text(encoding="utf-8")).items():
        assert k.lower() not in taken, f"gym6 overlay term {k} became a shared term"
        out[k] = v
    carried = len(out)
    for i, (_, ja) in sorted(prior_translations(["gym3", "gym6"]).items()):
        e = prep.get(i)
        if e and e["category"] in ("map_names",) and isinstance(ja, str):
            en = (e.get("translation_source") or "").strip()
            if en and en.lower() not in taken and en not in out and "[" not in en and "\\" not in en:
                out[en] = ja
    for k, v in NEW.items():
        assert k.lower() not in taken and k not in out, f"{k} is already a term"
        out[k] = v
    bad = {k: bad_chars(v) for k, v in out.items() if bad_chars(v)}
    assert not bad, bad
    (W / "proper_nouns_overlay.json").write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} overlay terms ({carried} carried from gym6, {len(NEW)} new decisions, {len(out) - carried - len(NEW)} from earlier map-name answers)")


if __name__ == "__main__":
    main()

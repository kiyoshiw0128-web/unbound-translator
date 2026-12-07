#!/usr/bin/env python3
"""Writes work/rest/proper_nouns_overlay.json = every term of work/gym8/proper_nouns_overlay.json (carried unchanged, so one file serves
the checker) + the new terms below. Terms of the shared work/gym3/proper_nouns.json are never overridden. Every value passes gymlib.bad_chars.
Official names (PokeAPI / SwSh / SM) where one exists; the rest is katakana transliteration."""
import json
import os
import sys
from pathlib import Path

os.environ["GYM"] = "rest"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gym3"))
from gymlib import ROOT, SHARED, W, bad_chars  # noqa: E402

NEW = {
    "BP": "BP", "Battle Points": "バトルポイント",                       # Battle Frontier currency, "14 BP" price lines
    "Leaders Gauntlet": "リーダーガントレット",                            # post-game Leaders Gauntlet (Classic/Insane)
    "Battle Sands": "バトルサンズ", "Battle Ring": "バトルリング",
    "Multi Battle": "マルチバトル",                                       # official name
    "Zygarde Cell": "ジガルデセル",                                       # 100 collectible lines, official "Zygarde Cell"
    "Gigantamax": "キョダイマックス",                                     # official
    "Rock Climb": "ロッククライム", "Coin Case": "コインケース",            # official move / item names
}


def main():
    shared = json.loads((SHARED / "proper_nouns.json").read_text(encoding="utf-8"))
    taken = {k.lower() for k in shared}
    out = {}
    for k, v in json.loads((ROOT / "work/gym8/proper_nouns_overlay.json").read_text(encoding="utf-8")).items():
        assert k.lower() not in taken, f"gym8 overlay term {k} became a shared term"
        out[k] = v
    carried = len(out)
    for k, v in NEW.items():
        assert k.lower() not in taken and k not in out, f"{k} is already a term"
        out[k] = v
    bad = {k: bad_chars(v) for k, v in out.items() if bad_chars(v)}
    assert not bad, bad
    (W / "proper_nouns_overlay.json").write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} overlay terms ({carried} carried from gym8, {len(NEW)} new)")


if __name__ == "__main__":
    main()

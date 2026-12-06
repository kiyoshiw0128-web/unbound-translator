#!/usr/bin/env python3
"""Build work/gym3/proper_nouns.json = fixed project terms + new decisions below.

Order of precedence: names_lookup.json (map_names, trainer_classes, glossary) and glossaries/ja.json are copied
verbatim; NEW only fills keys they lack. Official Pokémon name tables (pokemon/move/item/ability/type/nature) stay
in names_lookup.json and are not repeated here.
    .venv/bin/python work/gym3/make_proper_nouns.py
"""
import json
import sys
from pathlib import Path

W = Path(__file__).resolve().parent
sys.path.insert(0, str(W))
from gymlib import bad_chars  # noqa: E402

# generic glossary words / difficulty labels / UI words that are common English and would only cause noise
SKIP_SRC = {"Ace", "Log", "Medium", "Hard", "Easy", "Default", "Active", "Location", "Type", "Save", "Option", "Options",
            "Text Speed", "Difficult", "Expert", "Insane", "Challenging", "Vanilla", "Egg", "Flame", "Gem", "Gems",
            "Butterfly", "Cocoon", "Lizard", "Grudge", "Psychic", "Incense", "Shellfish", "Hairy Bug", "Poison Bee",
            "Bug-type", "Ghost-type", "Play Rough", "Antidotes", "Hard Stones", "Lucky Eggs", "Nerd", "Grunt Test",
            "Battle Difficulty", "Puzzle Difficulty", "Missions", "Black [player]", "Route [N]", "New Game \\+",
            "Qualot Berry", "Sea Salt", "Sea Shell", "SODA POP", "FRESH WATER", "LEMONADE", "Moomoo Milks"}

NEW = {
# --- people (Unbound NPCs; rival = Jax, professor = Prof. Log) ---
"Natasha Log": "ナターシャ‧ログ", "Nat Log": "ナット‧ログ", "Nat": "ナット", "Ayla": "アイラ", "Teala": "ティーラ",
"Ginger": "ジンジャー", "Willy": "ウィリー", "Candice": "スズナ", "Lily": "リリー", "Doobie": "ドゥービー",
"Bill": "マサキ", "Oak": "オーキド", "Grampa Arthur": "アーサーじいちゃん", "Grandpapa": "おじいさま",
"Clemonce": "クレモンス", "Dixon": "ディクソン", "Lyssa": "リッサ", "Mathis": "マティス", "Agent Véga": "エージェント ベガ",
# --- trainer names (<= 6 kana, 12-byte slot) ---
"Joey": "ジョーイ", "Kelly": "ケリー", "Ron": "ロン", "Don": "ドン", "George": "ジョージ", "Ben": "ベン", "Calvin": "カルビン",
"Josh": "ジョシュ", "Lola": "ロラ", "Foggy": "フォギー", "Dan": "ダン", "Tyler": "タイラー", "Eddie": "エディ", "Doug": "ダグ",
"Sammy": "サミー", "Colton": "コルトン", "Greg": "グレッグ", "Trent": "トレント", "Janice": "ジャニス", "Sally": "サリー",
"Robin": "ロビン", "Crissy": "クリッシー", "Wanda": "ワンダ", "Reli": "レリ", "Guy": "ガイ", "Ravi": "ラビ", "Haley": "ヘイリー",
"Alba": "アルバ", "Oriana": "オリアナ", "Soleil": "ソレイユ", "Max": "マックス", "Nutso": "ナッツォ", "Dylan": "ディラン",
"Liam": "リアム", "Shane": "シェーン", "Ethan": "イーサン", "Ricky": "リッキー", "Evans": "エバンス", "Diana": "ダイアナ",
"Nancy": "ナンシー", "Isabelle": "イザベル", "Mark": "マーク", "Cooper": "クーパー", "Jovan": "ジョバン", "Marcos": "マルコス",
"Franklin": "フランクリン", "Nob": "ノブ", "Wayne": "ウェイン", "Brice": "ブライス", "Clark": "クラーク", "Allen": "アレン",
"Eric": "エリック", "Jett": "ジェット", "Terrance": "テレンス", "Baily": "ベイリー", "Dale": "デイル", "Barney": "バーニー",
"Hugo": "ユーゴ", "Psiona": "サイオナ", "Kayden": "ケイデン", "Edgar": "エドガー", "Jason": "ジェイソン", "Cole": "コール",
"Sebastian": "セバスチャン", "Perry": "ペリー", "Robert": "ロバート", "Edwin": "エドウィン", "Chester": "チェスター",
"Wilton": "ウィルトン", "Keith": "キース", "Koichi": "コウイチ", "Mike": "マイク", "Hideki": "ヒデキ", "Aaron": "アーロン",
"Hitoshi": "ヒトシ", "Alexa": "アレクサ", "Thomas": "トーマス", "Patricia": "パトリシア", "Carly": "カーリー", "Jody": "ジョディ",
"Angelica": "アンジェリカ", "Laura": "ローラ", "Patty": "パティ", "Axle": "アクセル", "Jace": "ジェイス", "Vivian": "ビビアン",
"Lucian": "ルシアン", "Lia": "リア", "Angelo": "アンジェロ", "Picaso": "ピカソ", "Yale": "イェール", "Ryuzoji": "リュウゾウジ",
"Kenlawa": "ケンラワ", "Sharon": "シャロン", "Nicolas": "ニコラス", "Nikki": "ニッキ", "Anthony": "アンソニー",
"Charlie": "チャーリー", "Ruby": "ルビー", "Anna": "アンナ", "Gogh": "ゴッホ", "Foster": "フォスター",
"Rival 2": "ライバル 2", "Rival 3": "ライバル 3",
# --- gym leader epithets and gym words ---
"The Mellow Master of Flowers": "はなの おだやかな たつじん", "The Ever-following Shadow": "どこまでも ついてくる かげ",
"The High-Flying Ice Queen": "そらたかく まう こおりの じょおう", "Winning Trainers": "かった トレーナー",
"Gym Leader": "ジムリーダー", "Gym Leaders": "ジムリーダー", "Gym Badge": "ジムバッジ", "Gym Badges": "ジムバッジ",
"Gym Challenge": "ジムチャレンジ", "Gym": "ジム", "Gyms": "ジム", "Badge": "バッジ", "Badges": "バッジ",
"Dresco Town Gym": "ドレスコタウンジム", "Crater Town Gym": "クレータータウンジム", "Blizzard City Gym": "ブリザードシティジム",
"Antisis Gym": "アンティシスジム", "Polder Gym": "ポルダージム", "Redwood Gym": "レッドウッドジム",
"Vision Badge": "ビジョンバッジ", "Wings Badge": "ウイングバッジ", "Ace Trainer": "エリートトレーナー",
"Elite Four": "してんのう", "Trainer Tips": "トレーナーの ヒント", "Trainer Card": "トレーナーカード",
"Pokémon": "ポケモン", "Pokédex": "ずかん", "Trainer": "トレーナー", "Trainers": "トレーナー",
# --- organisations / groups ---
"Shadow Warriors": "シャドウせんし", "Shadow Admin": "シャドウかんぶ", "Ex Shadow Ad": "もとシャドウかんぶ",
"Shadow Base": "シャドウのアジト", "Black Emboar": "ブラックエンブオー", "Black Horizo": "ブラックホライゾ",
"Black Horizon": "ブラックホライゾン", "Sun Trio": "サントリオ", "Skiers Club": "スキークラブ",
"Archeology Society": "こうこがくきょうかい", "Cube Corp": "キューブコープ", "Cube Corp.": "キューブコープ",
"DEVON CORPORATION": "デボンコーポレーション", "Crush Kin": "クラッシュきょうだい", "AQUA ADMIN": "アクアだんかんぶ",
"MAGMA ADMIN": "マグマだんかんぶ", "Ferrothorn Turf": "ナットレイのなわばり",
# --- trainer classes (13-byte slot) ---
"Cyclist": "サイクリスト", "Nurse": "ナース", "LADY": "マダム", "Lady": "マダム", "Poké Kid": "ポケモンキッズ",
"Rich Boy": "ぼっちゃん", "Rich Girl": "おじょうさま", "Camping Duo": "キャンプコンビ", "Skier": "スキーヤー",
"Guitarist": "ギタリスト", "Kindler": "キンドラー", "Shocker": "ショッカー", "Bug Maniac": "むしマニア", "Successor": "あとつぎ",
"School Kid": "じゅくがえり", "Pokéfan": "ポケモンファン", "Rancher": "ぼくじょうしゅ", "Jogger": "ジョガー",
"Dragon Tamer": "ドラゴンつかい", "BIRD KEEPER": "とりつかい", "Bird Keeper": "とりつかい", "Bird Keepers": "とりつかい",
"Ninja Boy": "ニンジャボーイ", "Mega Trainer": "メガトレーナー", "Parasol Lady": "パラソルおねえさん", "PICNICKER": "ピクニックガール",
"Picnicker": "ピクニックガール", "Developer": "かいはつしゃ", "Boarder": "ボーダー", "Collector": "コレクター",
"Bug Catcher": "むしとりしょうねん", "HIKER": "やまおとこ", "Young Couple": "わかいふたり", "YOUNG COUPLE": "わかいふたり",
"Expert Duo": "たつじんコンビ", "Sis and Bro": "きょうだい", "SIS AND BRO": "きょうだい", "Youngster": "たんぱんこぞう",
"Lass": "ミニスカート", "Sailor": "ふなのり", "Camper": "キャンプボーイ", "Poké Maniac": "ポケモンマニア",
"Super Nerd": "スーパーおたく", "Biker": "ぼうそうぞく", "Burglar": "どろぼう", "Worker": "さぎょういん",
"Roughneck": "ふりょう", "Beauty": "おねえさん", "Rocker": "ロッカー", "Juggler": "ジャグラー", "Tamer": "けものつかい",
"Black Belt": "からておう", "Rival": "ライバル", "Boss": "ボス", "Leader": "リーダー", "Shadow": "シャドウ",
"Gentleman": "ジェントルマン", "Twins": "ふたごちゃん", "Ace Duo": "エリートコンビ", "Battle Girl": "バトルガール",
"Tuber": "うきわボーイ", "Breeder": "ブリーダー", "Ranger": "レンジャー", "Aroma Lady": "アロマなおねえさん",
"Ruin Maniac": "いせきマニア", "Painter": "がか", "Player": "プレイヤー", "Crobatman": "クロバットマン",
"Pokémon Breeder": "ポケモンブリーダー", "Pokémon Ranger": "ポケモンレンジャー",
# --- places: towns, routes, caves, buildings ---
"Vivill": "ビビル", "Magnolia Town": "マグノリアタウン", "Autl Woods": "オートルのもり", "Auburn Waterway": "オーバーンすいろ",
"Underground Pass": "ちかのぬけみち", "Victory Road": "チャンピオンロード", "Rift Cave": "さけめのどうくつ",
"Cave of Being": "そんざいのどうくつ", "Battle Mine": "バトルマイン", "Battle Tower": "バトルタワー",
"Battleground": "バトルグラウンド", "S.S. Marine": "S.S.マリン", "Desert Ruins": "さばくのいせき", "Frozen Tomb": "こおりのはか",
"Dehara Dept.": "デハラデパート", "Lost Tunnel": "まよいのトンネル", "Glimmer Isle": "グリマーとう",
"Game Corner": "ゲームコーナー", "Frozen Forest": "こおりのもり", "Cootes Bog": "クーツしっち", "Underwater": "すいちゅう",
"Antisis Sewers": "アンティシスのげすいどう", "Battle Circus": "バトルサーカス", "Vivill Warehouse": "ビビルそうこ",
"Distortion World": "やぶれたせかい", "Antisis Port": "アンティシスこう", "Newmoon Island": "しんげつじま",
"Fullmoon Island": "まんげつじま", "Island Cave": "しまのどうくつ", "Redwood Forest": "レッドウッドのもり",
"West Borrius": "にしボーリウス", "Potato Path": "ポテトみち", "Wet Valley": "ウェットバレー", "Snowy Mountain Pass": "ゆきやまとうげ",
"Ocean Lane": "オーシャンレーン", "Paradise Road": "パラダイスロード", "Island’s End": "しまのはて", "Skinny Tree": "ほそいき",
"Command Centre": "コマンドセンター", "Icicle Cave Passage": "つららのどうくつつうろ", "Cinder Volcano Passage": "シンダーかざんつうろ",
"Dream Research Lab": "ゆめのけんきゅうじょ", "Log Pokémon Research Lab": "ログポケモンけんきゅうじょ",
"Union Room": "ユニオンルーム", "UNION ROOM": "ユニオンルーム", "Cable Club": "ケーブルクラブ", "Pokémon Cable Club": "ポケモンケーブルクラブ",
"Trade Center": "トレードセンター", "Direct Corner": "ダイレクトコーナー", "DIRECT CORNER": "ダイレクトコーナー",
"Pokémon Wireless Club Direct Corner": "ポケモンワイヤレスクラブ ダイレクトコーナー",
"Pokémon Day Care": "ポケモンそだてや", "Day Care": "そだてや", "Day-Care Man": "そだてやのじいさん", "Day-Care Lady": "そだてやのおばあさん",
"Pokémon Storage System": "ポケモンあずかりシステム", "Hall of Fame": "でんどういり",
"Vivill Town": "ビビルタウン", "Kalos": "カロス", "Alola": "アローラ", "Galar": "ガラル", "Sinnoh": "シンオウ",
"Johto": "ジョウト", "Kanto": "カントー", "Hisui": "ヒスイ",
# FRLG leftovers (rarely seen)
"SEVEN ISLAND": "7のしま", "SIX ISLAND": "6のしま", "FIVE ISLAND": "5のしま", "FOUR ISLAND": "4のしま",
"THREE ISLAND": "3のしま", "TWO ISLAND": "2のしま", "SEVII ISLANDS": "ナナシマ", "RUIN VALLEY": "ルインバレー",
"CANYON ENTRANCE": "キャニオンいりぐち", "SEVAULT CANYON": "セボルトキャニオン", "TANOBY RUINS": "タノビーいせき",
"SEVII ISLE 22": "ナナシマ22", "SEVII ISLE 23": "ナナシマ23", "SEVII ISLE 24": "ナナシマ24", "NAVEL ROCK": "へそいわ",
"BERRY FOREST": "きのみのもり", "KINDLE ROAD": "キンドルロード", "MONEAN CHAMBER": "モネアンのま",
"FIVE ISLE MEADOW": "5のしまのそうげん", "MEMORIAL PILLAR": "ついとうのはしら", "MT. EMBER": "もえつきやま",
"ICEFALL CAVE": "こおりのぬけみち", "BIRTH ISLAND": "バースとう",
# --- in-world terms ---
"Raid": "レイド", "Raid Battle": "レイドバトル", "Raid Dens": "レイドの すあな", "Dynamax": "ダイマックス",
"Max Moves": "ダイマックスわざ", "Mega Evolve": "メガシンカ", "Mega Evolves": "メガシンカ", "Mega Stone": "メガストーン",
"Z-Move": "Zわざ", "Z-Moves": "Zわざ", "Z-Power": "Zパワー", "Z-Crystal": "Zクリスタル",
"Effort Values": "どりょくち", "Individual Values": "こたいち", "EVs": "どりょくち", "IVs": "こたいち",
"Egg Moves": "タマゴわざ", "Egg Move": "タマゴわざ", "Hidden Ability": "かくれとくせい", "Ability": "とくせい", "Abilities": "とくせい",
"Nature": "せいかく", "Exp. Points": "けいけんち", "Super Cube": "スーパーキューブ", "Mission Log": "ミッションログ",
"Dexnav Scan": "ずかんナビスキャン", "Mystery Gift": "ふしぎなおくりもの", "Wireless Adapter": "ワイヤレスアダプタ",
"Wireless Communication System": "ワイヤレスつうしんシステム", "Pokérus": "ポケルス", "Technical Machine": "わざマシン",
"Technical Machines": "わざマシン", "Safari Balls": "サファリボール", "Silph Scope": "シルフスコープ", "Move Deleter": "ワスレじいさん",
"Poké Ball": "モンスターボール", "COINS": "コイン", "Coins": "コイン", "Bike": "じてんしゃ", "Zygarde Cells": "ジガルデセル",
"Smogon": "スモゴン", "Camomons": "カモモンズ", "Monotype": "モノタイプ", "Little Cup": "リトルカップ",
"Bill’s PC": "マサキの パソコン", "Someone’s PC": "だれかの パソコン", "Ayla’s PC": "アイラの パソコン",
"Prof. Log’s PC": "ログはかせの パソコン", "Log Off": "ログアウト",
"BERRY CRUSH": "ベリークラッシュ", "DODRIO BERRY-PICKING": "ドードリオのきのみとり", "Pokémon JUMP": "ポケモンジャンプ",
"Expert": "エキスパート", "Psychic": "エスパー", "Old Map": "ふるいちず",
"Sea Pokémon": "うみのポケモン", "Cave Pokémon": "どうくつポケモン", "Mountain Pokémon": "やまのポケモン",
"Rough-terrain Pokémon": "あれちのポケモン", "Urban Pokémon": "まちのポケモン", "Rare Pokémon": "めずらしいポケモン",
"Pretty Wing": "きれいなハネ", "Pretty Wings": "きれいなハネ",
}


def main():
    lk = json.loads((W / "names_lookup.json").read_text(encoding="utf-8"))
    gl = json.loads((W.parent.parent / "glossaries" / "ja.json").read_text(encoding="utf-8"))["terms"]
    out = {}
    for t in gl:
        out.setdefault(t["source"].replace("'", "’"), t["target"])
    for sect in ("map_names", "trainer_classes", "glossary"):
        for k, v in lk[sect].items():
            out.setdefault(k.replace("'", "’"), v["ja"])
    out = {k: v for k, v in out.items()
           if k not in SKIP_SRC and k[0].isupper() and "[" not in k and "\\" not in k and "pokemon-glyph" not in k}
    official = {}
    for sect in ("pokemon_names", "move_names", "item_names", "ability_names", "type_names", "nature_names"):
        official.update({k.lower(): v["ja"] if isinstance(v, dict) else v for k, v in lk[sect].items()})
    clashes = []
    for k, v in NEW.items():
        if k in out and out[k] != v:
            clashes.append((k, out[k], v))
            continue
        if k.lower() in official and k not in ("Pokémon", "Black Belt"):  # Black Belt: trainer class, the item is くろおび
            clashes.append((k, "official:" + str(official[k.lower()]), v))
            continue
        out[k] = v
    bad = {k: bad_chars(v) for k, v in out.items() if bad_chars(v)}
    for c in clashes:
        print("kept existing / official for", c)
    if bad:
        sys.exit(f"disallowed glyphs: {bad}")
    (W / "proper_nouns.json").write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(out), "terms written")


if __name__ == "__main__":
    main()

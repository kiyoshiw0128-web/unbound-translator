# ローカルでの日本語（かな）ROM の作り方（個人用・案）

結果：`out/unbound-ja-phase6-cleanup-batch04.gba`
MD5 `ddaa2cff9931d0d0b71f3eab5fb685b9`、SHA-256 `0d1d00e7b0f4f113514abbcf1907e6d8949fd12b9193bf2cb0ad764ace5559d8`。
`docs/ja-phase6-final-cleanup-batch04-technical.md` に書かれた値と一致する。

## コマンド

```sh
cd ~/dev/unbound-ja        # branch japanese-support (PR #24)
cp ~/Downloads/"Pokémon Unbound (v2.1.1.1).gba" rom/unbound.gba
md5 rom/unbound.gba        # 9cad8e771940e7f7094d13911552cef0
/opt/homebrew/bin/uv venv -p 3.12 .venv
/opt/homebrew/bin/uv pip install -p .venv -r requirements-dev.txt
.venv/bin/python local_build/rebuild_from_inventory.py    # MD5/SHA-256 の一致を表示。違えば exit 1
cp out/unbound-ja-phase6-cleanup-batch04.gba ~/Downloads/"Pokemon Unbound JA (kana).gba"
```

## しくみ

フェーズを順に作り直す方法（phase4 → 5B … → cleanup batch04）は使っていない。
途中で `out/ja-phase5d-needs-context-recheck.json`（Phase 5D の96件の再確認結果）が必要になる。このファイルは git に入っておらず、作るスクリプトもない。
後のスクリプトも、gitignore された中間ファイルのハッシュ（Windows で作られたもの）を固定で確かめている。

そのかわりに、git に入っている `out/phase7/ja_full_localization_inventory.json` を使う。
これは Phase 7A で、batch04 ROM（SHA-256 0d1d00e7…）を基準に作られた一覧で、適用済みの2,403件それぞれについて次を記録している。
- controlfix 後の日本語
- 置き方（その場 1,984件 / 移動 419件）
- 書き込み先
- payload の SHA-256

`local_build/rebuild_from_inventory.py` は、各文をプロジェクトの `005_hybrid_injector.py` の encoder で符号化する。
payload のハッシュが記録と同じことを確かめてから、元 ROM の写しに書き込む。
- その場に置く文：枠を FF で埋める。
- 移動する文：移動先に書き、pointer を書き換える。

補足：`scr_1F1A9C6`（オン）と `scr_1F1A9C9`（オフ）は、一覧には pointer の持ち主が1つしか載っていない。
`docs/ja-phase5-final.md` には5つずつ載っているので、スクリプトにはそちらを書いた。

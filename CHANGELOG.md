# 変更履歴

bestnext の目立つ変更をここに書く。

形は [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) に、版の番号は [Semantic Versioning](https://semver.org/spec/v2.0.0.html) に従う。
版ごとに `v<版>` の形で git の tag を打つ。前の版へ戻す方法は README の「入れ方」の「前の版へ戻す」。

## [Unreleased]

## [0.1.0] - 2026-12-24

最初の版。

### Added

- 台帳: やれること (`items/<id>.md`)・目標 (`goals/<id>.md`)・判断の記録 (`decisions.jsonl`)・ボトルネックとブランドの文 (`state.yaml`)。ファイルは YAML frontmatter + 経緯で、データはコードと別の場所 (`BESTNEXT_DATA`) に置く
- 書く前の検証と git commit: 根拠 (`evidence`) の無い「実測」「一部実測」は「仮」に落とす、更新・状態の変更・削除は理由が必須、目標の物差し (`metric`) は変えられない、お金にならない価値 (`nonmonetary`) は1件に2個まで。書くたびに台帳の repo に commit し、`BESTNEXT_AUTOPUSH=1` のときだけ push する
- 状態: 未達・着手中・先に測る・待ち・保留・完了・やめた。保留は理由 (`hold_reason`) が必須で、`list_holds` で理由といつからかを見る。完了・保留にした日を `done_on`・`held_on` に残す。前の名前 (候補・進行中・終わり) で書かれたものも読み替える
- 毎朝の判定 (`today`): 締め切り7日以内は必須 → 数字が仮のまま手間4時間以上は「先に測る」→ ボトルネックの領域の外は下げる → (value + urgency) ÷ effort_hours。今はやらなくていいもの (理由つき) と、結果を見る日が来た判断も出す。お金にならない価値は並べて見せるだけで、点数に足さない
- 判定の調整: 効くまで60日以上かかるもの (`lead_time_days`) は urgency +2、今あるもので足りているもの (`substitute`) は urgency −2、ブランドを補強するもの (`brand_fit`) は点数 ×1.2。仕込みとブランド補強は、ボトルネックの外でも下げず、数字が仮でも「先に測る」で止めない。締め切りが30日より先で、手間から見て余裕があるものは「今は早い」。urgency 7以上はボトルネックの外でも下げない
- MCP サーバー (`bestnext mcp`): `today`・`today_text`・`measure_first`・`add_item`・`update_item`・`set_status`・`delete_item`・`list_items`・`get_item`・`list_tags`・`list_holds`・`set_goal`・`update_goal`・`list_goals`・`set_bottleneck`・`set_brand`・`log_decision`・`record_outcome`・`list_decisions`・`weekly_review`・`ingest_daily_log`
- 毎朝読む文章: MCP の `today_text` と `bestnext today` (`python3 -m bestnext.today`)
- 週の見直し (`weekly_review`): この週に完了したもの・保留 (何日目か)・古い目標・結果を見る判断・ボトルネックを決め直すか・目標に乗らないもの
- タグと語で一覧を絞る: `list_items` の `tag`・`q` と `list_tags`
- シナリオで判定を確かめる (`bestnext scenarios`)。シナリオは repo に置かず、利用者のデータ側 (`<BESTNEXT_DATA>/scenarios`) に置く
- 設定: `BESTNEXT_DATA` (既定 `$XDG_DATA_HOME/bestnext`、無ければ `~/.local/share/bestnext`)・`BESTNEXT_DAILY_DIR` (日報の置き場所)・`BESTNEXT_SCENARIOS`・`BESTNEXT_AUTOCOMMIT`・`BESTNEXT_AUTOPUSH`。ブランドの文は台帳の `state.yaml` に置く (`set_brand`)
- コマンド: `bestnext today [--json]`・`bestnext init`・`bestnext scenarios`・`bestnext mcp`・`bestnext --version`。終了コードは 0 / 1 / 2。`uv tool install .` か `pip install .` で入る
- 架空の見本: 台帳 (`examples/ledger`) とシナリオ5本 (`examples/scenarios`)
- 公開用の文書: README (プライバシーと外部送信・読み書きする場所・消し方・前の版へ戻す方法)・SECURITY.md・CONTRIBUTING.md・THIRD_PARTY_NOTICES.md・この変更履歴・issue のテンプレート

### Fixed (0.1.0 を出す前に、シナリオで見つけた誤り)

- 外の人との締め切りがあるものでも、数字が「仮」で手間が4時間以上だと「先に測る」に回していた。締め切りのあるものは測ってからにはできないので、「先に測る」に回さないようにした。開発中に書いたシナリオ (締め切りが先で手間の大きい原稿が必須に入るはず) が外れて見つかった
- 必須の枠が余ったときに、「今はやらなくていい」に入るもの (価値が小さい・ボトルネックの外) で埋めていた。埋めないようにした
- 3/5 の告知や 2/1 の支払いのように締め切りが先で手間の小さいものが、締め切りがあるという理由で今日の必須に入っていた。手間から見て余裕があるものは「今は早い」に出すようにした


[Unreleased]: https://github.com/kenimo49/bestnext/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/kenimo49/bestnext/releases/tag/v0.1.0

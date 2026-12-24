# bestnext: 既存OSS調査 (2026-12-24)

> 作る前 (2026-12-24) の調査。bestnext が採った判定は [docs/design.md](design.md)。

作る前に考えた道具(日報・issue・カレンダー・数字を読んで台帳を更新し、毎朝「今日の必須3つ」と「今はやらなくていいもの」を出す。Claudeに戦略相談もできる)に、丸ごと使える/パーツとして使える既存OSSがあるかを調査した。

**調査方法**: WebSearchで候補を洗い出し、GitHub API (`api.github.com/repos/<owner>/<repo>`) で実在・スター数・最終push日時・ライセンスを直接確認した。スター数・更新日は実際に取得した値のみを記載し、推測は書いていない。確認できなかったものは「未確認」と明記した。

---

## 1. 候補一覧 (確認日: 2026-12-24)

### 丸ごと/近い候補

| 名前 | URL | スター | 最終更新 | ライセンス | 何ができるか | 判定 |
|---|---|---|---|---|---|---|
| lifeos-template | https://github.com/seandavi/lifeos-template | 47 | 2026-11-05 | CC BY 4.0 | Claude Code 用の markdown vault テンプレート。`.claude/skills/` に `/morning`(カレンダー・メール・前日日記を読んで今日の優先3つを提案)、`/weekly-review`(直近7日の日記・inbox・GitHub状態を分析)、`/quarterly-review`、`/decide`・`/decide-revisit`(予測を書いて後で実績と照合する意思決定記録)、`/audit`(stale な目標・リンク切れ検出)を同梱 | **思想・型として丸ごと参考になる。コードとして丸ごと使うものではない** |
| quarterback | https://github.com/bobbyrgoldsmith/quarterback | 2 | 2026-10-24 (アクティブ) | MIT | 複数プロジェクト横断の優先順位付けCLI+MCPサーバー。Impact 30%/Urgency 25%/Strategic 25%/Effort 15%(逆数)/Quick-Win 5%の5要素加重スコアリング。`~/.quarterback/org-context/` に目標・制約をYAML/Markdownで保持し、MCP経由でClaude Desktop/Code/Cursorから27ツールを呼べる。外部記事を「助言文書」として組織コンテキストと照合する機能もある | **パーツとして最有力。スコアリングエンジン+MCP化の実装をフォーク/参考にできる** |
| RUOK | https://github.com/zli117/RUOK | 5 | 2026-05-11 | AGPL-3.0 | セルフホスト個人OKRシステム。年間目標→月次KR→週次計画→日次タスクの多層計画、組込みタイマーでの時間トラッキング、Fitbit等の外部データ統合、SQLite上の自分のデータをJavaScriptでクエリするプログラマブル分析エンジン、Claude/GPT/Gemini/Ollama対応。SvelteKit+SQLite+Docker | 参考。OKR主体で「やれることの台帳」とは設計思想が違う。スター少なく開発初期 |
| operately | https://github.com/operately/operately | 639 | 2026-12-23 (アクティブ) | **Other (NOASSERTION、標準OSSライセンスではない可能性あり、要確認)** | チーム向け「会社OS」。目標・プロジェクト・KPIを1枚のボードに統合。構造(ゴール→プロジェクト→KPI)は台帳設計の参考になる | チーム/組織向けで個人事業には過剰。構造の参考のみ |

### パーツ候補

| 名前 | URL | スター | 最終更新 | ライセンス | 何ができるか | 判定 |
|---|---|---|---|---|---|---|
| Taskwarrior | https://github.com/GothenburgBitFactory/taskwarrior | 6217 | 2026-12-21 | MIT | CLIタスク管理。`urgency` という多項式スコア(優先度・期日接近・ブロック中・経過日数などの係数の線形和)でタスクを自動並べ替え。係数はユーザーが自由に調整可能 | コードは流用しないが、**異種タスクを1本のスコアに落とす設計(係数を足し引きで調整)の参考として最良** |
| gray-matter | https://github.com/jonschlinkert/gray-matter | 4100 | 未確認(stars以外は未取得) | MIT | Markdownのfrontmatter(YAMLヘッダ)をパースするJS定番ライブラリ。週間DL 180万弱 | 日報 (`BESTNEXT_DAILY_DIR`) やGitHub issue本文にYAML frontmatterで期待値・確度等を埋め込み、それをパースする部品として使える |
| python-frontmatter | https://github.com/eyeseast/python-frontmatter | 409 | 未確認(12ヶ月以上更新なしと外部情報あり、要個別確認) | MIT | 同上のPython版。やや更新が停滞気味 | 同上。Python側で使うなら候補だが、メンテ状況は個別に確認してから採用 |
| gptme-contrib (gptodo) | https://github.com/gptme/gptme-contrib | 20 | 2026-12-24 (アクティブ) | MIT | gptme(LLMエージェント)用のタスクキュー生成ツール。ローカルファイル+GitHub issueからYAML frontmatterのメタデータを読み、優先度ラベル・担当に基づく作業キューを生成。マルチエージェント用のタスクロック機能もある | **GitHub issue → 優先度付きキューの変換部分がそのまま参考/流用できる** |
| todo-list-mcp | https://github.com/RegiByte/todo-list-mcp | 46 | 2025-03-13 | MIT | 教育目的で作られたシンプルなtodo管理MCPサーバー(create-todo/list-todos/get-todo等) | 自作MCPサーバーの最小構成の叩き台として参考になる。本番機能としては薄い |
| taskrepo | https://github.com/henriqueslab/taskrepo | 3 | 2026-09-09 | MIT | TaskWarrior風CLI。各タスクをgit管理下のMarkdown+YAML frontmatterファイルとして保存 | 「台帳エントリ=1ファイル、YAML frontmatterに数値」という保存形式の参考 |
| obsidian-dataview | https://github.com/blacksmithgu/obsidian-dataview | 9509 | 2025-11-17 | MIT | Markdown群をデータベース化してクエリするObsidianプラグイン。JS APIとクエリ言語でフィルタ・ソート・抽出 | クエリ言語の設計思想(Markdown frontmatterを行として扱う)は参考になるが、**Obsidianアプリ内でしか動かないため今回のCLI/Claude連携用途にはそのまま使えない** |

### 参考のみ(小規模・Obsidian専用・停滞など)

| 名前 | URL | スター | 最終更新 | ライセンス | 備考 |
|---|---|---|---|---|---|
| obsidian-tasks | https://github.com/obsidian-tasks-group/obsidian-tasks | 4171 | 2026-12-23 | MIT | Obsidian用タスク管理。期日・繰り返し・優先度タグはあるがTaskwarriorのような連続的urgencyスコアは無い模様(要個別確認) |
| obsidian-todoseq | https://github.com/scross01/obsidian-todoseq | 76 | 2026-12-22 | MIT | キーワードベースの軽量タスクトラッカー。urgencyの考え方のドキュメントあり |
| obsidian-focus-first | https://github.com/christian-luger-at/obsidian-focus-first | 3 | 2026-12-10 | MIT | 期日・優先度からEisenhowerマトリクスへ自動分類するObsidianプラグイン |
| 4D-eisenhower-matrix | https://github.com/krcaljaroslav/4D-eisenhower-matrix | 6 | 2026-10-22 | MIT | 5象限Eisenhowerマトリクス表示 |
| task-priority-ranker | https://github.com/PeterMilovcik/task-priority-ranker | 0 | 2025-03-18 | ライセンス記載なし | ペア比較方式での優先度付けObsidianプラグイン |
| AzureDevOps-WSJF-Extension | https://github.com/microsoft/AzureDevOps-WSJF-Extension | 30 | 2026-12-17 | MIT | Azure DevOps専用のWSJF自動計算フォーム拡張。WSJF計算式(Cost of Delay ÷ Job Size)の実装例として参照可 |
| okru | https://github.com/nuwandavek/okru | 11 | 2023-01-05 | ライセンス記載なし | 個人OKR+友人への説明責任ツール。**2023年初から更新なし=停滞(3年以上)** |
| Okra | https://github.com/popzelife/Okra | 9 | 2016-11-03 | MPL-2.0 | 個人/チーム向けOKRツール。**2016年から更新なし=事実上の停止** |
| okr (Frappe製) | https://github.com/aka-anoop/okr | 1 | 2025-01-03 | MIT | Frappeフレームワーク上のOKRアプリ。スター1、単体導入は過剰 |
| decision-log | https://github.com/stetho/decision-log | 0 | 2026-07-22 | ライセンス記載なし | Docker起動の意思決定ログアプリ。スター0、説明文なし、品質未確認 |
| MCP GitHub Project Manager | https://github.com/HarshKumarSharma/MCP | 0 | 2025-06-23 | MIT | GitHub issueベースのAI駆動プロジェクト管理MCPサーバーと称するが、スター0・説明欄が空で中身未確認。品質は要検証 |

### 実在を確認できなかったもの(未確認)

- **SHIP Score**(deployempathy、Strategic Heft + Income − Perspiration によるindie founder向けスコア): フレームワーク解説記事と、スキルマーケットプレイス(skillsmp.com)上の対話型スキルは実在を確認したが、**独立したOSSリポジトリ(スコア計算エンジン単体)は発見できず**。GitHub検索でも該当リポジトリを特定できなかった。
- **Founder Coach**(ProductHunt掲載のOKR+AIコーチ、Open Source を標榜): ProductHunt上の説明は実在するが、言及されているGitHubリポジトリURLが検索結果上で途中で切れており(`github.com/levarlux/foun...`)、**実URLを直接確認できなかった**。断定を避け未確認とする。

---

## 2. 結論

### 丸ごと使えるものはあるか

**無い。** 「本の執筆/サイト収益化/プロダクト課金/記事発信/案件」という異種領域を横断し、日報 (`BESTNEXT_DAILY_DIR`)・GitHub issue・カレンダー・GA4/GSC・販売の数字を束ねて、期待値(円/月)・確度(実測/一部実測/仮)・手間・締切・非金銭価値で比べて「今日の必須3つ」「今はやらなくていいもの」を出す、という組み合わせをまるごと満たすOSSは見つからなかった。近い系統は2つに分かれる。

- **OKR/ゴール管理系**(RUOK, okru, Okra, operately, Founder Coach(未確認)): 「目標→KR→週次行動」という縦の分解が主眼で、横に並んだ異種タスクの期待値比較という視点が薄い。
- **プロダクト機能の優先順位付け系**(RICE/WSJF/AzureDevOps-WSJF-Extension): 単一プロダクトのバックログ向けに設計されており、「本の執筆」と「案件」のような異種のタスクを同じ軸で比べる前提になっていない。

### パーツとしての上位3つ

1. **quarterback**(https://github.com/bobbyrgoldsmith/quarterback) — 5要素加重スコアリング(Impact/Urgency/Strategic/Effort/Quick-Win)とMCPサーバー化(Claude Code等から27ツールで操作)という実装の型をそのまま参考・フォークできる。マークダウンの「playbook」をセッション間の共有コンテキストにする発想も bestnext の「台帳」に近い。弱点は確度(実測/仮)の軸が無いこと、GA4/GSC・販売の数字のような外部数値コネクタが無いこと、開発初期でスター数が少なく将来性が未知数なこと。
2. **Taskwarrior の urgency 多項式**(https://github.com/GothenburgBitFactory/taskwarrior) — コードではなく**設計**の参考。「係数ごとの足し引きで1つのスコアに落とし、ユーザーが係数を自分で調整する」という考え方は、異種領域(本/サイト/案件)を比べる際の重み付けルール設計にそのまま使える。
3. **gptme-contrib の gptodo**(https://github.com/gptme/gptme-contrib) — ローカルファイル+GitHub issueからYAML frontmatterを読んで優先度付きキューを作る部分。日報 (`BESTNEXT_DAILY_DIR`) や GitHub の issue を読み込むETLの出発点として、ゼロから書くより読む価値がある。

次点として、gray-matter/python-frontmatter(frontmatterパーサー)と taskrepo(Markdown+YAML frontmatterでタスクを1ファイル1件git管理する保存形式)は、台帳のファイル形式を決める際の部品として軽く参照する価値がある。

### 自作すべき部分

以下は既存OSSに該当物が無く、ゼロから作る必要がある。

1. **ETL**: 日報 (`BESTNEXT_DAILY_DIR`)・GitHub issue・Googleカレンダー・GA4/GSC・販売の数字のスナップショットを束ねて台帳を更新する部分。データソースが利用者の環境に強く依存するため、既製品のコネクタでは代替できない。
2. **統一台帳スキーマ**: 作る前に考えた「領域/やること/お金の期待値/お金にならない価値/確かさ/根拠/手間/効くまでの時間/やり直せるか/締め切り/状態/次の一手」という列構成 (bestnext が採った項目は [docs/design.md](design.md) の「台帳の項目」)。quarterbackの5要素スコアにも、RICE/WSJFにも「確かさ(実測/一部実測/仮)」の軸は無く、ここがこの道具固有の価値になる。
3. **異種領域横断の重み付けロジック**: 本の執筆・サイトのSEO・プロダクトの課金・SNS発信・受託案件のように、単位も時間軸も違うタスクを同じ台帳で比較するルール。既存のRICE/WSJF/quarterbackはいずれも同種タスク(プロダクトバックログ)内の比較を前提にしており、そのままでは使えない。
4. **「今日の必須3つ」「今はやらなくていいもの」ロジック**: lifeos-templateの`/morning`が最も近い実装例(前日日記・カレンダー・メールから3つの優先事項を提案)だが、数字駆動の判定(期待値÷手間、確度でフィルタ等)はlifeos-template側にも実装が無く、自分で設計する必要がある。
5. **Claudeとの戦略相談インターフェース**: quarterbackのMCPサーバー化(27ツール)は実装例として参考になるが、この用途専用のMCPサーバー(台帳読み書き+「今はやらなくていいもの」の理由提示)は自作が必要。

**総合判断**: ゼロから作るのが基本線。出発点として、(a) lifeos-templateのClaude Code skill運用の型(`/morning`的な朝の提案、`/decide`的な意思決定記録)を台帳の運用フローの手本にし、(b) quarterbackのスコアリングエンジン+MCP実装をコード面の出発点として読み、(c) 台帳のファイル形式はMarkdown+YAML frontmatter(gray-matter/taskrepo的な発想)にする、という組み合わせが最も実装コストを下げられる。

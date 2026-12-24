# bestnext

[![test](https://github.com/kenimo49/bestnext/actions/workflows/test.yml/badge.svg)](https://github.com/kenimo49/bestnext/actions/workflows/test.yml)

![やることの山から3枚だけが前に出て光り、残りは小さな札を付けて横に置かれている、紺のトレーのイラスト](docs/images/hero.jpg)

**今日の判定の出力例と、比べ方の仕組みは紹介ページに: [kenimoto.dev/ja/products/bestnext/](https://kenimoto.dev/ja/products/bestnext/?utm_source=github&utm_medium=readme&utm_campaign=bestnext)**

## 何をするか

本・サイト・プロダクト・発信・仕事・研究の「やれること」を1つの台帳に並べ、期待値・数字の確かさ・手間・締め切り・お金にならない価値で比べて、毎朝「今日の必須」と「今はやらなくていいもの (理由つき)」を出す道具。登録と参照は MCP 経由。

台帳は手元のファイル (git の repo) に置く。bestnext は使われ方や台帳の中身を外へ送らない (例外と細かいことは下の「読み書きする場所」)。

見本の台帳 (`examples/ledger`) で、シナリオを流してから今日の判定を出したところ:

![bestnext scenarios が「シナリオ 5/5 当たり」を出し、続けて bestnext today が今日の必須3つ・先に測る・今はやらなくていいもの (理由つき) を出すターミナルの録画](docs/images/demo.gif)

### 考え方と調べたこと

| ファイル | 中身 |
|---|---|
| [docs/design.md](docs/design.md) | 考え方: なぜ作るか・台帳の項目・毎朝の判定 (順番と定数)・お金にならない価値のルール・状態・シナリオ・参考にした考え方 |
| [docs/research-oss.md](docs/research-oss.md) | 使える OSS・パーツの調査 (丸ごと使えるものは無い) |
| [docs/research-frameworks.md](docs/research-frameworks.md) | 優先順位・意思決定のフレームワーク (WSJF・制約理論・情報の価値ほか) |
| [docs/research-nonmonetary-value.md](docs/research-nonmonetary-value.md) | お金にならない価値を測るフレームワーク |

## 動く環境

- Linux・macOS・WSL2 (Windows は未確認)
- Python 3.10 以上
- git (台帳を git の repo にして、書くたびに commit する。`bestnext init` も git を使う)

## 入れ方

PyPI にはまだ出していない。clone した場所で入れる:

```bash
git clone https://github.com/kenimo49/bestnext
cd bestnext
uv tool install .        # uv が無ければ pip install .
bestnext init            # データの置き場所を作る (場所は下の「設定」)
claude mcp add bestnext -- bestnext mcp
```

repo を公開したあとは、clone せずに `uv tool install git+https://github.com/kenimo49/bestnext` でも入る。

自分の台帳を作る前に、架空の見本で試せる: `BESTNEXT_DATA=examples/ledger BESTNEXT_AUTOCOMMIT=0 bestnext today --date 2027-01-15` (clone した場所で。中身は [examples/](examples/README.md))。

入れ直し: `git pull` のあと `uv tool install --reinstall .` (pip なら `pip install .`)。入れ直すまでは古い版のままで、MCP の判定も古い。

入れずに clone した場所から直接動かすこともできる (依存の `mcp`・`PyYAML` は自分で入れる):

```bash
claude mcp add bestnext -s user -- python3 /path/to/bestnext/bestnext/mcp_server.py
```

### 前の版へ戻す

版ごとに `v<版>` の形で git の tag を打つ (例 `v0.1.0`)。版の一覧と中身は [CHANGELOG.md](CHANGELOG.md)、今入っている版は `bestnext --version` で見る。

```bash
uv tool install git+https://github.com/kenimo49/bestnext@v0.1.0
```

clone した場所なら:

```bash
git checkout v0.1.0
uv tool install --reinstall .   # pip なら pip install .
```

最新に戻すときは `git checkout main` と `git pull` のあと、同じく `uv tool install --reinstall .`。
開いたままの Claude Code のセッションでは MCP サーバーが入れ替える前の版で動いているので、開き直す。

## 使い方

### コマンド

| コマンド | 中身 |
|---|---|
| `bestnext today [--date YYYY-MM-DD] [--n N] [--json]` | 今日の必須を文章で出す (`python3 -m bestnext.today` と同じ)。下の「today」 |
| `bestnext init [PATH]` | データの置き場所を作る。`items/`・`goals/`・`scenarios/`・中身の説明の `README.md` を作り、`git init` する (commit はしない)。PATH を省くと `BESTNEXT_DATA`、無ければ既定 (下の「設定」)。既にあるファイル・フォルダは触らない。`items/` があれば何もせず「もうあります」。直下に `.git` が無ければ、外側が repo でも台帳だけの repo を作る |
| `bestnext scenarios [--dir DIR] [--verbose]` | シナリオで判定を確かめる (`python3 -m bestnext.scenarios` と同じ。下の「シナリオ」) |
| `bestnext mcp` | MCP サーバーを起動する (`claude mcp add bestnext -- bestnext mcp` で登録する) |
| `bestnext --version` | 版の番号だけを1行で出す |

`-h` / `--help` で使い方と例が出る (`bestnext today -h` のようにサブコマンドごとにも)。結果は標準出力、エラー・警告は標準エラーに出す。

### today

```bash
bestnext today                           # 今日
bestnext today --date 2026-12-24 --n 3   # 日付と必須の数を指定
bestnext today --json                    # 判定の結果をそのまま JSON で
```

`--json` のキー (MCP の `today` と同じ):

| キー | 中身 |
|---|---|
| `date` | 判定した日 (YYYY-MM-DD) |
| `bottleneck` | 今週のボトルネック (`area`・`reason`・`set_on`)。決めていなければ null |
| `brand` | ブランドの文。書いていなければ null |
| `must` | 今日の必須 |
| `measure_first` | 先に測るもの |
| `not_now` | 今はやらなくていいもの (理由は `why`) |
| `later` | 並べたが必須に入らなかったもの。点数の高い順。毎朝の文章では「先に測る」の後の節「次の候補 (必須の枠の外)」に点数つきで上位5件まで出し、6件目からは「ほか N 件」の1行にまとめる |
| `unscored` | value か effort_hours が無く並べられないもの |
| `not_yet` | まだ始められないもの (始められる日 `start_on` が先)。締め切りが近くても必須にしない。始められる日の早い順。無ければ `[]` |
| `decisions_due` | 結果を見る日が来た判断 |
| `on_hold` | 保留の件数 (中身と理由は MCP の `list_holds`) |
| `note` | 読む人への注意 (お金にならない価値は点数に足していない) |

`must`・`measure_first`・`not_now`・`later`・`unscored`・`not_yet` の1件は `id`・`title`・`area`・`status`・`next`・`confidence`・`money_direct`・`nonmonetary` と、理由の `why` (`later` では無いこともある) を持つ。点数で並べたものは `score`、締め切りで必須に入ったものは `deadline`、`not_yet` のものは `start_on` も持つ。

### 始められる日 (`start_on`)

「この日より後でないと手を付けられない」ものは、やれることに `start_on` (YYYY-MM-DD、任意) を書く。例: 郵送が 12/30 に届くまで口座の設定ができない (`start_on: 2026-12-30`)、イベントの告知は発表の日から (`start_on` = 発表の日)。`add_item`・`update_item` で書き、`update_item` に空文字を渡すと外れる。日付の形でなければ入力エラー。

- その日がまだ来ていないものは、締め切りが7日以内でも必須にせず、`today` の `not_yet` (毎朝の文章では「今はやらなくていい」の後の節「あとで (始められる日から)」) に「2026-12-30 から (あと 6 日)」の理由で出す。`start_on` が締め切りより後なら「締め切り (2026-12-27) より後から始まる」と足す
- その日が来たら (今日か過ぎた)、自動で今日の候補に戻り、今までどおり判定する
- 状態が「待ち」のものも、その日が来たら「2026-12-30 になったので再開」を理由の頭に付けて、未達と同じに並べる。状態は書き換えない (提案だけ。利用者に確かめて `set_status` で変える)
- 待ちにした日は `waited_on` に残る (道具が書く。待ちを抜けると消える)。`waited_on` が `start_on` より後のもの (例: 届いたあと、別のことでまた待ちに戻した) は、その日を待っていたのではないので再開しない。`waited_on` の無い前からの待ちは `updated` で代える
- 「再開」と並んだものがまだ待ちなら、`set_status` で待ちを渡し直す。`waited_on` が今日になり、経緯に1行残る。`start_on` より後の日に渡し直せば、再開の提案が止まる。`start_on` の当日に止めるなら、`update_item` で `start_on` を次の日付にするか外す
- `weekly_review` の `starting_soon` に、7日以内に `start_on` が来るもの (`id`・`title`・`start_on`・あと何日の `days`) が出る

台帳の項目の一覧と判定での使われ方は [docs/design.md](docs/design.md) の「台帳の項目」。

### MCP

データの置き場所は `BESTNEXT_DATA` (既定は下の「設定」)。コードにデータは入れない。

| 道具 | 中身 |
|---|---|
| `today` | 今日の必須・先に測る・今はやらなくていい (理由つき)・あとで (始められる日から)・結果を見る日が来た判断 |
| `today_text` | `today` を毎朝読む文章 (Markdown) にしたもの。CLI は `bestnext today [--date YYYY-MM-DD] [--n N]` (`python3 -m bestnext.today` でも同じ) |
| `add_item` / `update_item` / `list_items` / `get_item` | やれること。根拠の無い「実測」は「仮」に落ちる、更新は理由必須。始められる日は `start_on` (上の「始められる日」) |
| `set_goal` / `update_goal` / `list_goals` | 目標。物差しの定義は変えられない |
| `set_bottleneck` | 今週いちばん詰まっている領域 |
| `set_brand` | ブランドの文 (`brand_fit` を付けるときの基準) |
| `log_decision` / `record_outcome` / `list_decisions` | 判断と予想、結果の突き合わせ |
| `ingest_daily_log` | 日報と台帳を並べて返す (書き換えない) |
| `weekly_review` | 週1の見直し。この週に完了したもの・保留 (何日目か)・古い目標・結果を見る判断・ボトルネックを決め直すか・目標に乗らないもの・7日以内に始められる日が来るもの (書き換えない) |
| `measure_first` | 先に測るものの一覧 |

### シナリオ

「この台帳とこの日付なら、today はこう出るはず」を YAML で書き、判定を確かめる。シナリオは**この repo に置かない** (既定 `<BESTNEXT_DATA>/scenarios`、`BESTNEXT_SCENARIOS` で変更)。実際の判断から作るのでプライベートの情報が入りうるのと、実装する AI がテストに合わせて判定を直せないようにするため。形は `bestnext/scenarios.py` の先頭。架空の見本だけは [examples/scenarios/](examples/README.md) に置いてある (`bestnext scenarios --dir examples/scenarios`)。

```bash
bestnext scenarios            # 当たり・外れの数と外れた名前だけ
bestnext scenarios --verbose  # 外れた理由も (手元で直すとき)
```

`python3 -m bestnext.scenarios [--verbose]` でも同じ。シナリオが見つからないときは標準エラーに出して終了コード 2。

### 終了コード

| コード | 意味 |
|---|---|
| 0 | 成功 (`init` で置き場所がもうあるときも 0) |
| 1 | 入力・台帳のエラー (台帳が無い・日付の形が違う・git が無い・置き場所がファイル など)、シナリオの外れ |
| 2 | シナリオが見つからない、使い方の誤り (知らないサブコマンド・オプションなど) |

## 設定

環境変数で決める。空・空白だけの値は、設定が無いのと同じに扱う。置き場所の `~` は展開する。

| 環境変数 | 既定 | 中身 |
|---|---|---|
| `BESTNEXT_DATA` | `$XDG_DATA_HOME/bestnext` (`XDG_DATA_HOME` が無い・相対パスなら `~/.local/share/bestnext`) | 台帳の置き場所。無ければ書くときに作る。git repo にしておくと、書くたびに commit する |
| `BESTNEXT_DAILY_DIR` | なし | 日報の置き場所。`ingest_daily_log(date)` が `<BESTNEXT_DAILY_DIR>/<date>.md` を読む。設定が無いと入力エラー |
| `BESTNEXT_SCENARIOS` | `<BESTNEXT_DATA>/scenarios` | シナリオの置き場所 (上の「シナリオ」) |
| `BESTNEXT_AUTOCOMMIT` | `1` | `0` なら書いても commit しない (テスト用) |
| `BESTNEXT_AUTOPUSH` | `0` | `1` のときだけ、commit のあと push する |

MCP に登録するときに渡す例:

```bash
claude mcp add bestnext -s user -e BESTNEXT_DATA=/path/to/data -e BESTNEXT_DAILY_DIR=/path/to/daily \
  -- bestnext mcp
```

(入れずに動かすときは `-- bestnext mcp` を `-- python3 /path/to/bestnext/bestnext/mcp_server.py` にする)

台帳の `state.yaml` に持つもの (道具で書く。ファイルを直接書かない):

| キー | 書く道具 | 中身 |
|---|---|---|
| `brand` | `set_brand(text, reason)` | ブランドの文 (任意)。`brand_fit: true` (点数 ×1.2) は、このブランドを補強するものに付ける。`today` の `brand` で読める (書いていなければ null)。外す道具は無いので、外すときは `state.yaml` の `brand` の行を手で消す |
| `bottleneck` | `set_bottleneck(area, reason)` | 今週いちばん詰まっている領域 (`area`・`reason`・決めた日 `set_on`)。`today` はこの領域の外を下げる。`weekly_review` は7日を超えたら決め直すよう勧める |

## 読み書きする場所

### プライバシーと外部送信

bestnext は使われ方や台帳の中身を外へ送らない。外へ出るのは `BESTNEXT_AUTOPUSH=1` にしたときの `git push` (利用者が設定した remote) だけ。テレメトリは無い。

ただし、次の2つは手元に留まらない。

- **MCP の道具が返す中身**: 道具は台帳の中身を MCP クライアント (Claude Code など) に返す。`ingest_daily_log` は日報の全文も返す。bestnext 自身は送らないが、返した中身はつないだクライアントを通って AI の提供元へ届く。台帳や日報に人や会社の名前・お金の数字を書いているなら、そのつもりで読ませる
- **外側の repo への commit・push**: commit は台帳の置き場所 (`BESTNEXT_DATA`) で git を動かして打つ。置き場所の直下に `.git` が無く、別の repo の中にあると、その外側の repo に commit し、`BESTNEXT_AUTOPUSH=1` なら外側の repo の remote に push する。たとえば公開しているブログの repo の中に置くと、台帳が公開の repo に出る。`bestnext init` で台帳だけの repo にしておく (外側が repo でも直下に `.git` を作る。`items/` がもうある置き場所では何もしないので、そのときは置き場所で `git init` を打つ)

### 読むもの

| 何 | 場所 | 読むコマンド・道具 |
|---|---|---|
| 台帳 | `<BESTNEXT_DATA>` の `items/*.md`・`goals/*.md`・`state.yaml`・`decisions.jsonl` | `bestnext today` と MCP の道具 |
| シナリオ | `<BESTNEXT_SCENARIOS>/*.yaml` (既定 `<BESTNEXT_DATA>/scenarios`、`--dir` で変える) | `bestnext scenarios` |
| 日報 | `<BESTNEXT_DAILY_DIR>/<date>.md` | MCP の `ingest_daily_log` だけ (書き換えない) |

読む環境変数は上の「設定」の表のものと、既定の置き場所を決める `XDG_DATA_HOME`・`HOME`。

### 書くもの

| 場所 | 書く道具・コマンド | 中身 |
|---|---|---|
| `<BESTNEXT_DATA>/items/<id>.md` | `add_item`・`update_item`・`set_status` (`delete_item` は消す) | やれること 1件1ファイル |
| `<BESTNEXT_DATA>/goals/<id>.md` | `set_goal`・`update_goal` | 目標 1件1ファイル |
| `<BESTNEXT_DATA>/state.yaml` | `set_bottleneck`・`set_brand` | ボトルネック・ブランドの文 |
| `<BESTNEXT_DATA>/decisions.jsonl` | `log_decision`・`record_outcome` | 判断と予想・結果 |
| 台帳の git repo | 上の道具で書くたび | git commit (`BESTNEXT_AUTOCOMMIT=0` なら打たない)。置き場所の直下に `.git` が無いと、外側の repo に打つ (上の「プライバシーと外部送信」) |
| `bestnext init` の置き場所 | `bestnext init` | `items/`・`goals/`・`scenarios/`・`README.md` と `git init` (commit はしない) |
| 一時ディレクトリ | `bestnext scenarios` | シナリオごとに作る台帳。流し終えると消す。commit しない |

`bestnext today`・`today`・`today_text`・`measure_first`・`list_*`・`get_item`・`weekly_review`・`ingest_daily_log` は読むだけで書かない。
置き場所が git の repo の中に無いと commit はできないが、ファイルは書く (道具の返り値の `git` に理由が出る)。

### ネットワーク

`BESTNEXT_AUTOPUSH=1` のときだけ、commit のあとに `git push` する (台帳の repo の remote へ。置き場所の直下に `.git` が無いと外側の repo の remote へ)。ほかに通信はしない。MCP サーバーは標準入出力でクライアントとつながり、ポートを開かない。
MCP の道具が返した中身がクライアントから AI の提供元へ届くことは、上の「プライバシーと外部送信」。

## 消し方

```bash
claude mcp remove bestnext     # MCP の登録を消す (-s user で登録したなら claude mcp remove bestnext -s user)
uv tool uninstall bestnext     # pip で入れたなら pip uninstall bestnext
```

入れずに clone した場所から動かしていたなら、MCP の登録を消したあと、clone した場所を消す。

台帳の置き場所 (`BESTNEXT_DATA`。既定は `~/.local/share/bestnext`、`XDG_DATA_HOME` を設定していれば `$XDG_DATA_HOME/bestnext`) は、上のコマンドでは消えない。
消すかどうかは利用者が決める。**消すと戻らない** (git の履歴も置き場所の中の `.git` にあるので、いっしょに消える。remote に push していたなら remote 側には残る)。消すなら:

```bash
rm -rf ~/.local/share/bestnext   # BESTNEXT_DATA を設定していたなら、その場所
```

`BESTNEXT_SCENARIOS` を台帳の外に置いていたなら、そこも同じく利用者が決める。日報 (`BESTNEXT_DAILY_DIR`) は bestnext が書かないので、bestnext の分として消すものは無い。

## 貢献のしかた

運営: 合同会社 Propel-Lab

- 不具合・質問・要望: [GitHub の issue](https://github.com/kenimo49/bestnext/issues)。issue は公開なので、本物の台帳・日報・お金の数字・人や会社の名前を貼らない (再現は見本の `examples/ledger` か架空の1件で)
- 脆弱性: 公開の issue に書かず、[SECURITY.md](SECURITY.md) のとおり非公開で報告する
- issue・PR の出し方、シナリオの置き場所: [CONTRIBUTING.md](CONTRIBUTING.md)
- 変更履歴: [CHANGELOG.md](CHANGELOG.md)

テスト: `pip install -e '.[test]'` のあと `python3 -m pytest -q -p no:anyio tests`

## ライセンス

MIT ([LICENSE](LICENSE))。使っている OSS とそのライセンスは [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

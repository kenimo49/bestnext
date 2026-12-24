# bestnext への貢献

不具合の報告・質問・PR を受け付けている。運営: 合同会社 Propel-Lab。
脆弱性は公開の issue に書かず、[SECURITY.md](SECURITY.md) のとおり非公開で報告する。

## issue の出し方

- 不具合: [issue](https://github.com/kenimo49/bestnext/issues/new/choose) の「不具合の報告」から。版 (`bestnext --version`)・OS・Python の版・入れ方・再現手順・期待したこと・実際に起きたことを書く
- 質問・要望: 白紙の issue で
- **issue は公開される。本物の台帳・日報・お金の数字・人や会社の名前を貼らない。** 再現は見本の台帳 ([examples/](examples/README.md)) か、架空の1件で書く

見本の台帳を写して、起きることを確かめる例:

```bash
cp -r examples/ledger /tmp/bestnext-repro
# /tmp/bestnext-repro/items/ の1件を直すか、架空の1件を足す
BESTNEXT_DATA=/tmp/bestnext-repro BESTNEXT_AUTOCOMMIT=0 bestnext today --date 2027-01-15
```

## 手元でテストを回す

Python 3.10 以上。clone した場所で:

```bash
git clone https://github.com/kenimo49/bestnext
cd bestnext
pip install -e '.[test]'
python3 -m pytest -q -p no:anyio tests
```

- `-p no:anyio` は、mcp といっしょに入る anyio の pytest プラグインを読まないため (古い pytest では読むときに落ちる)
- テストは一時ディレクトリと見本の台帳 (`examples/ledger`、commit しない) で動く
- 判定 (`bestnext/judge.py`) を変えたら、見本のシナリオも流す: `bestnext scenarios --dir examples/scenarios`

## シナリオと台帳は利用者のデータ側に置く

- 判定を確かめるシナリオは repo に置かない。自分のシナリオは自分の台帳の `scenarios/` (`<BESTNEXT_DATA>/scenarios`、`BESTNEXT_SCENARIOS` で変える) に置く。実際の判断から作るのでプライベートの情報が入りうるのと、実装する人や AI がテストに合わせて判定を直せないようにするため
- 本物の台帳・日報・シナリオを repo に入れない (PR にも、テストのデータにも)。repo に置くのは架空の見本 (`examples/`) だけ
- 見本やテストのデータを足すときは、人・会社・サイト・本・ツールをすべて架空にし、ドメインは `example.com` にする

## PR の出し方

- 1つの PR に1つの変更
- 振る舞いを変えたら、テストを足すか直し、上のテストが通ることを確かめる
- 使い方・設定・出力が変わるなら README を直し、[CHANGELOG.md](CHANGELOG.md) の `[Unreleased]` に書く
- 依存を足すなら [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) にも足す
- 文書は日本語で書く。コードはまわりの書き方に合わせる

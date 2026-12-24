"""bestnext のコマンド — 毎朝の文章・データの置き場所づくり・シナリオ・MCP サーバー。

    bestnext today [--date YYYY-MM-DD] [--n N] [--json]   # python3 -m bestnext.today と同じ (--json は判定の結果)
    bestnext init [PATH]                                   # データの置き場所を作る
    bestnext scenarios [--dir DIR] [--verbose]             # python3 -m bestnext.scenarios と同じ
    bestnext mcp                                           # MCP サーバーを起動 (claude mcp add bestnext -- bestnext mcp)

結果は標準出力、エラー・警告は標準エラー。
終了コード: 0 成功 / 1 入力・台帳のエラー、シナリオの外れ / 2 シナリオが見つからない、使い方の誤り
"""
import argparse, json, shutil, subprocess, sys
from importlib import metadata
from pathlib import Path

from bestnext import __version__, report, scenarios, store

RAW = argparse.RawDescriptionHelpFormatter
EXIT_CODES = "終了コード: 0 成功 / 1 入力・台帳のエラー、シナリオの外れ / 2 シナリオが見つからない、使い方の誤り"

DATA_README = """# bestnext の台帳

[bestnext](https://github.com/kenimo49/bestnext) のデータの置き場所。`bestnext init` で作った。
ファイルを直接書かず、MCP の道具 (`add_item`・`set_goal` など) を通して書く。

| 置き場所 | 中身 |
|---|---|
| `items/<id>.md` | やれること 1件1ファイル (YAML frontmatter + 経緯) |
| `goals/<id>.md` | 目標 1件1ファイル |
| `scenarios/*.yaml` | シナリオ (「この台帳とこの日付なら、today はこう出るはず」)。`bestnext scenarios` で流す |
| `decisions.jsonl` | 判断と予想。あとで結果を突き合わせる (初めて書いたときにできる) |
| `state.yaml` | 今週のボトルネックの領域・ブランドの文 (初めて書いたときにできる) |

git の repo にしてあり、道具で書くたびに commit する (`BESTNEXT_AUTOCOMMIT=0` なら commit しない)。
この README.md は commit していない。残すなら自分で commit する。
判断やお金の数字が入るので、公開の repo には push しない。
"""


def version():
    """入れてあれば pyproject.toml の version、入れずに動かしているときは __version__"""
    try:
        return metadata.version("bestnext")
    except metadata.PackageNotFoundError:
        return __version__


def _err(msg):
    print(msg, file=sys.stderr)
    return 1


def _today(a):
    try:
        t = report.today(n=a.n, on=a.date)
    except store.StoreError as e:
        return _err(e)
    print(json.dumps(t, ensure_ascii=False, indent=1, default=str) if a.json else report.render(t))
    return 0


def _init(a):
    p = Path(a.path).expanduser() if a.path else store.DATA
    if p.exists() and not p.is_dir():
        return _err(f"置き場所がフォルダでない (ファイルがある): {p}")
    if (p / "items").exists():
        print(f"もうあります: {p}")
        return 0
    if shutil.which("git") is None:
        return _err("git が要る (台帳は git の repo にして、書くたびに commit する)。git を入れてから打ち直す")
    made = []
    try:
        p.mkdir(parents=True, exist_ok=True)
        # 外側が repo でも、台帳は台帳だけの repo にする (直下の .git だけを見る)
        if not (p / ".git").exists():
            r = subprocess.run(["git", "init", "-q", str(p)], capture_output=True, text=True)
            if r.returncode != 0:
                return _err(f"git init できない: {p}: {r.stderr.strip()}")
            made.append(".git")
        # items/ は最後に作る。途中で落ちても、打ち直せば続きから作る (items/ があると何もしない)
        for name in ["goals", "scenarios", "README.md", "items"]:
            q = p / name
            if q.exists():   # 既にあるものは触らない
                continue
            if name == "README.md":
                q.write_text(DATA_README)
            else:
                q.mkdir()
                name += "/"
            made.append(name)
    except OSError as e:
        return _err(f"置き場所を作れない: {e}")
    print(f"作りました: {p}")
    print(f"作ったもの: {'・'.join(made)}")
    return 0


def _scenarios(a):
    return scenarios.main((["--dir", a.dir] if a.dir else []) + (["--verbose"] if a.verbose else []))


def _mcp(a):
    from bestnext import mcp_server   # mcp を読むのは重いので、起動するときだけ
    mcp_server.mcp.run()
    return 0


def parser():
    ap = argparse.ArgumentParser(
        prog="bestnext", formatter_class=RAW,
        description="やれることの台帳から、毎朝「今日の必須」と「今はやらなくていいもの (理由つき)」を出す。",
        epilog=f"""例:
  bestnext init                            データの置き場所を作る
  bestnext today                           今日の必須を出す
  bestnext today --json --date 2026-12-24  判定の結果を JSON で出す
  bestnext scenarios --verbose             シナリオで判定を確かめる
  claude mcp add bestnext -- bestnext mcp  Claude に MCP サーバーを登録する

{EXIT_CODES}""")
    ap.add_argument("--version", action="version", version=version(), help="版の番号を出す")
    sub = ap.add_subparsers(dest="command", required=True, metavar="{today,init,scenarios,mcp}")

    t = sub.add_parser("today", formatter_class=RAW, help="今日の必須を出す (python3 -m bestnext.today と同じ)",
                       description="今日の必須・先に測る・今はやらなくていい (理由つき) を出す。"
                                   "python3 -m bestnext.today と同じ出力",
                       epilog=f"例:\n  bestnext today --date 2026-12-24 --n 3\n  bestnext today --json\n\n{EXIT_CODES}")
    t.add_argument("--date", help="判定する日 (YYYY-MM-DD)。省くと今日")
    t.add_argument("--n", type=int, default=3, help="必須の数 (既定 3)")
    t.add_argument("--json", action="store_true", help="判定の結果 (dict) を JSON で出す。キーは README の today の節")
    t.set_defaults(run=_today)

    i = sub.add_parser("init", formatter_class=RAW, help="データの置き場所を作る",
                       description="データの置き場所に items/・goals/・scenarios/・README.md を作り、git init する。"
                                   "既にあるものは触らない。items/ があれば何もしない",
                       epilog=f"例:\n  bestnext init\n  bestnext init ~/ledger\n\n{EXIT_CODES}")
    i.add_argument("path", nargs="?", metavar="PATH",
                   help="置き場所。省くと BESTNEXT_DATA、無ければ $XDG_DATA_HOME/bestnext (~/.local/share/bestnext)")
    i.set_defaults(run=_init)

    s = sub.add_parser("scenarios", formatter_class=RAW, help="シナリオで判定を確かめる (python3 -m bestnext.scenarios と同じ)",
                       description="シナリオ (この台帳とこの日付なら today はこう出るはず) を流し、当たり・外れの数を出す",
                       epilog=f"例:\n  bestnext scenarios\n  bestnext scenarios --dir ~/ledger/scenarios --verbose\n\n{EXIT_CODES}")
    s.add_argument("--dir", help="シナリオの置き場所。省くと BESTNEXT_SCENARIOS、無ければ <BESTNEXT_DATA>/scenarios")
    s.add_argument("--verbose", action="store_true", help="外れた理由も出す")
    s.set_defaults(run=_scenarios)

    m = sub.add_parser("mcp", formatter_class=RAW, help="MCP サーバーを起動する",
                       description="MCP サーバーを標準入出力で起動する。Claude に登録して使う",
                       epilog="例:\n  claude mcp add bestnext -- bestnext mcp")
    m.set_defaults(run=_mcp)
    return ap


def main(argv=None):
    a = parser().parse_args(argv)
    return a.run(a)


if __name__ == "__main__":
    sys.exit(main())

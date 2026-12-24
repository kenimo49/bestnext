import importlib, json, os, re, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ON = "2026-12-24"
KNOWN = dict(confidence="一部実測", evidence=["x"], goals=["g-money"])
ENV = ["BESTNEXT_DATA", "BESTNEXT_SCENARIOS", "BESTNEXT_DAILY_DIR", "BESTNEXT_AUTOPUSH", "XDG_DATA_HOME"]
KEYS = ["date", "bottleneck", "brand", "must", "measure_first", "not_now", "later", "unscored", "not_yet",
        "decisions_due", "on_hold", "note"]
SC_HIT = """name: x
date: 2026-12-24
goals: [{id: g-money, title: x, kind: お金, metric: m}]
items:
  - {id: near-one, title: x, area: 仕事, value: 5, effort_hours: 1, deadline: 2026-12-26, goals: [g-money]}
expect: {must_first: near-one}
"""


def _run(*args, module="bestnext.cli", **env):
    """コマンドを別のプロセスで動かす。渡さなかった置き場所の環境変数は消す (AUTOCOMMIT は 0)"""
    e = {k: v for k, v in os.environ.items() if k not in ENV}
    e.update({"BESTNEXT_AUTOCOMMIT": "0", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", **env})
    return subprocess.run([sys.executable, "-m", module, *map(str, args)], cwd=ROOT, env=e,
                          capture_output=True, text=True)


def _main(capsys, *argv):
    """同じプロセスで main(argv) を呼ぶ。argparse の終わり方 (SystemExit) も終了コードにする"""
    from bestnext import cli
    try:
        rc = cli.main(list(argv))
    except SystemExit as e:
        rc = e.code
    out = capsys.readouterr()
    return rc, out.out, out.err


def _tree(d):
    """置き場所の中身 (名前・更新時刻・ファイルの中身)。変わっていないかを比べる"""
    return {str(p.relative_to(d)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in sorted(d.rglob("*"))}


def _toplevel(d):
    return Path(subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"],
                               capture_output=True, text=True, check=True).stdout.strip())


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    d = tmp_path / "data"
    monkeypatch.setenv("BESTNEXT_DATA", str(d))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store, judge
    importlib.reload(store)
    importlib.reload(judge)
    store.set_goal("g-money", title="月100万", kind="お金", metric="全事業の手取り/月")
    store.set_bottleneck("サイト", "人は来ているが売れていない")
    store.add_item("deadline", title="撮影", area="仕事", value=9, urgency=10, effort_hours=40,
                   deadline="2026-12-28", next="台本を見る", goals=["g-money"])
    store.add_item("good", title="導線を直す", area="サイト", value=8, urgency=5, effort_hours=2,
                   nonmonetary=["権威"], **KNOWN)
    store.add_item("off", title="ボトルネック外", area="発信", value=8, effort_hours=2, **KNOWN)
    return d, judge


# ---------- 版・ヘルプ・使い方の誤り ----------

def test_version(capsys):
    from bestnext import __version__
    want = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M).group(1)
    assert want == __version__ == "0.1.0"
    rc, out, err = _main(capsys, "--version")
    assert rc == 0 and out == f"{want}\n" and err == ""   # 版の番号だけを1行


def test_help_short_and_long_are_same(capsys):
    for sub in [[], ["today"], ["init"], ["scenarios"], ["mcp"]]:
        rc_s, short, _ = _main(capsys, *sub, "-h")
        rc_l, long, _ = _main(capsys, *sub, "--help")
        assert rc_s == rc_l == 0
        assert short == long
        assert "例:" in short and "bestnext " in short.split("例:")[1]   # 使い方の例を1つ以上


def test_usage_error_exits_2(capsys):
    for argv in [[], ["no-such-command"], ["today", "--no-such-option"], ["today", "--n", "x"]]:
        rc, out, err = _main(capsys, *argv)
        assert rc == 2 and out == "" and "usage:" in err


# ---------- today ----------

def test_today_same_as_module(ledger):
    d, _ = ledger
    for args in [["--date", ON], ["--date", ON, "--n", "1"]]:
        cli, mod = _run("today", *args, BESTNEXT_DATA=d), _run(*args, module="bestnext.today", BESTNEXT_DATA=d)
        assert cli.returncode == mod.returncode == 0, cli.stderr
        assert cli.stdout == mod.stdout and cli.stderr == ""
    assert "1. 撮影 — 締め切りまで4日 (2026-12-28)" in cli.stdout


def test_today_json(ledger):
    d, judge = ledger
    r = _run("today", "--json", "--date", ON, BESTNEXT_DATA=d)
    assert r.returncode == 0 and r.stderr == ""
    t = json.loads(r.stdout)
    assert list(t) == KEYS
    assert t["date"] == ON and [m["id"] for m in t["must"]] == ["deadline", "good"]
    assert {m["id"]: m["why"] for m in t["not_now"]} == {"off": "ボトルネック (サイト) の外"}
    assert t == json.loads(json.dumps(judge.today(on=ON), default=str))   # judge.today の結果そのまま


def test_today_errors_go_to_stderr(tmp_path):
    missing = tmp_path / "no-such-dir"
    for args in [["today", "--date", ON], ["today", "--json", "--date", ON]]:
        r = _run(*args, BESTNEXT_DATA=missing)
        assert r.returncode == 1 and r.stdout == "" and str(missing) in r.stderr
    (tmp_path / "data").mkdir()
    for args in [["today", "--date", "2026/12/24"], ["today", "--json", "--date", "2026/12/24"]]:
        r = _run(*args, BESTNEXT_DATA=tmp_path / "data")
        assert r.returncode == 1 and r.stdout == "" and "YYYY-MM-DD" in r.stderr


# ---------- init ----------

def test_init_first_and_second(tmp_path):
    d = tmp_path / "ledger"
    r = _run("init", d)
    assert r.returncode == 0 and r.stderr == ""
    assert f"作りました: {d}" in r.stdout
    for name in ["items", "goals", "scenarios", ".git"]:
        assert (d / name).is_dir()
    assert "items/" in (d / "README.md").read_text()
    assert _toplevel(d) == d.resolve()
    assert subprocess.run(["git", "-C", str(d), "rev-list", "--all"], capture_output=True, text=True).stdout == ""   # commit はしない
    before = _tree(d)
    r = _run("init", d)
    assert r.returncode == 0 and r.stderr == ""
    assert r.stdout == f"もうあります: {d}\n"
    assert _tree(d) == before   # 2回目は何も変えない
    r = _run("today", "--date", ON, BESTNEXT_DATA=d)   # 作った置き場所でそのまま使える
    assert r.returncode == 0 and "今日の必須はありません" in r.stdout


def test_init_default_place(tmp_path):
    home = tmp_path / "home"
    for env, want in [({"BESTNEXT_DATA": str(tmp_path / "env")}, tmp_path / "env"),
                      ({"XDG_DATA_HOME": str(tmp_path / "xdg")}, tmp_path / "xdg" / "bestnext"),
                      ({}, home / ".local" / "share" / "bestnext")]:
        r = _run("init", HOME=str(home), **env)
        assert r.returncode == 0 and r.stderr == ""
        assert f"作りました: {want}" in r.stdout
        assert (want / "items").is_dir() and (want / ".git").is_dir()


def test_init_keeps_existing_files(tmp_path):
    d = tmp_path / "ledger"
    (d / "goals").mkdir(parents=True)
    (d / "goals" / "g-money.md").write_text("---\ntitle: x\n---\n")
    (d / "state.yaml").write_text("brand: 実測で確かめる\n")   # set_brand だけ使った台帳には items/ が無い
    (d / "README.md").write_text("自分で書いた\n")
    before = _tree(d)
    r = _run("init", d)
    assert r.returncode == 0 and r.stderr == ""
    assert r.stdout.splitlines()[1] == "作ったもの: .git・scenarios/・items/"
    assert {k: v for k, v in _tree(d).items() if k in before} == before   # 既にあるものは触らない
    assert (d / "items").is_dir() and (d / "scenarios").is_dir() and (d / ".git").is_dir()


def test_init_inside_other_repo(tmp_path):
    outer = tmp_path / "outer"
    subprocess.run(["git", "init", "-q", str(outer)], check=True)
    d = outer / "ledger"
    assert _run("init", d).returncode == 0
    assert _toplevel(d) == d.resolve()   # 外側の repo に入れず、台帳だけの repo にする


def test_init_keeps_existing_git(tmp_path):
    d = tmp_path / "ledger"
    (d / ".git").mkdir(parents=True)
    (d / ".git" / "marker").write_text("x")
    r = _run("init", d)
    assert r.returncode == 0 and "作ったもの: goals/・scenarios/・README.md・items/" in r.stdout
    assert [p.name for p in (d / ".git").iterdir()] == ["marker"]   # git init し直さない


def test_init_errors(tmp_path):
    f = tmp_path / "file"
    f.write_text("x")
    r = _run("init", f)
    assert r.returncode == 1 and r.stdout == "" and str(f) in r.stderr
    assert f.read_text() == "x"
    empty = tmp_path / "bin"
    empty.mkdir()
    d = tmp_path / "ledger"
    r = _run("init", d, PATH=str(empty))   # git が無い
    assert r.returncode == 1 and r.stdout == "" and "git が要る" in r.stderr
    assert not d.exists()   # 何も作らない


# ---------- scenarios ----------

def test_scenarios(tmp_path):
    d = tmp_path / "sc"
    d.mkdir()
    (d / "a.yaml").write_text(SC_HIT)
    r = _run("scenarios", "--dir", d)
    assert r.returncode == 0 and r.stdout == "シナリオ 1/1 当たり\n" and r.stderr == ""
    assert _run("scenarios", BESTNEXT_SCENARIOS=str(d)).stdout == r.stdout   # --dir を省くと BESTNEXT_SCENARIOS
    (d / "b.yaml").write_text(SC_HIT.replace("must_first: near-one", "not_must: [near-one]"))
    r = _run("scenarios", "--dir", d)
    assert r.returncode == 1 and r.stdout == "シナリオ 1/2 当たり\n  外れ: b\n"
    r = _run("scenarios", "--dir", d, "--verbose")
    assert r.returncode == 1 and "    - near-one が必須に入っている" in r.stdout
    assert r.stdout == _run("--dir", d, "--verbose", module="bestnext.scenarios").stdout


def test_scenarios_missing_dir(tmp_path):
    missing = tmp_path / "none"
    for r in [_run("scenarios", "--dir", missing), _run("--dir", missing, module="bestnext.scenarios")]:
        assert r.returncode == 2 and r.stdout == ""
        assert r.stderr == f"シナリオが無い: {missing}\n"


# ---------- mcp ----------

def test_mcp_runs_server(capsys, monkeypatch):
    pytest.importorskip("mcp")
    from bestnext import mcp_server
    seen = []
    monkeypatch.setattr(mcp_server.mcp, "run", lambda: seen.append("run"))
    assert _main(capsys, "mcp")[0] == 0 and seen == ["run"]

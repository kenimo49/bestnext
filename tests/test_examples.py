"""examples/ の見本 — 公開用のシナリオが全部当たり、見本の台帳で today が動く"""
import importlib, os, re, subprocess, sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
LEDGER = EXAMPLES / "ledger"
ON = "2027-01-15"   # 見本の日付 (examples/README.md)
ENV = ["BESTNEXT_DATA", "BESTNEXT_SCENARIOS", "BESTNEXT_DAILY_DIR", "BESTNEXT_AUTOPUSH", "XDG_DATA_HOME"]


def _tree(d):
    """置き場所の中身 (名前・更新時刻・ファイルの中身)。変わっていないかを比べる"""
    return {str(p.relative_to(d)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in sorted(d.rglob("*"))}


@pytest.fixture
def sample(monkeypatch):
    monkeypatch.setenv("BESTNEXT_DATA", str(LEDGER))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store, judge, report
    importlib.reload(store)
    importlib.reload(judge)
    importlib.reload(report)
    return store, report


def test_example_scenarios_all_hit(capsys):
    from bestnext import cli, scenarios
    files = sorted((EXAMPLES / "scenarios").glob("*.yaml"))
    assert len(files) >= 5
    for f in files:
        assert scenarios.run_one(yaml.safe_load(f.read_text())) == [], f.name
    assert cli.main(["scenarios", "--dir", str(EXAMPLES / "scenarios")]) == 0
    assert capsys.readouterr().out == f"シナリオ {len(files)}/{len(files)} 当たり\n"


def test_example_ledger_is_valid(sample):
    store, _ = sample
    items, goals = store.list_items(include_closed=True), store.list_goals()
    assert len(items) >= 10 and len(goals) >= 2 and (LEDGER / "state.yaml").is_file()
    for m in items:
        assert store.validate_item(dict(m)) == [], m["id"]   # 警告も出ない
    for g in goals:
        assert store.validate_goal(dict(g)) == [], g["id"]
    assert set(store.AREAS) == {m["area"] for m in items}
    assert {"未達", "着手中", "先に測る", "待ち", "保留", "完了"} <= {m["status"] for m in items}
    assert all(m.get("hold_reason") for m in items if m["status"] == "保留")
    for key in ["deadline", "brand_fit", "substitute", "lead_time_days", "nonmonetary"]:
        assert any(m.get(key) for m in items), key


def test_example_ledger_today(sample):
    _, report = sample
    before = _tree(LEDGER)
    t = report.today(on=ON)
    assert len(t["must"]) >= 1
    assert any(i.get("deadline") for i in t["must"])                     # 締め切りが近いもの
    assert any("今は早い" in i["why"] for i in t["not_now"])              # 締め切りが遠いもの
    assert t["on_hold"] == 1 and t["measure_first"]
    assert report.today_text(on=ON).startswith(f"# 今日の必須 ({ON})")
    report.today()   # 見本の日付でなくても動く
    # examples/README.md のとおりに打つ
    e = {k: v for k, v in os.environ.items() if k not in ENV}
    e.update({"BESTNEXT_DATA": "examples/ledger", "BESTNEXT_AUTOCOMMIT": "0"})
    r = subprocess.run([sys.executable, "-m", "bestnext.cli", "today", "--date", ON], cwd=ROOT, env=e,
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stderr == ""
    assert r.stdout == report.today_text(on=ON) + "\n"
    assert _tree(LEDGER) == before   # 見本を書き換えない


def test_examples_have_no_real_domains():
    hosts = set()
    for p in EXAMPLES.rglob("*"):
        if p.is_file():
            hosts |= set(re.findall(r"[a-z0-9.-]+\.(?:com|net|org|jp|io|dev|app|co)\b", p.read_text(), re.I))
    assert all(re.fullmatch(r"([a-z0-9-]+\.)*example\.(com|org)", h, re.I) for h in hosts), hosts

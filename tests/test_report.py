import importlib, json, os, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ON = "2026-12-24"
KNOWN = dict(confidence="一部実測", evidence=["x"], goals=["g-money"])


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("BESTNEXT_DATA", str(tmp_path))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store, judge, report
    importlib.reload(store)
    importlib.reload(judge)
    importlib.reload(report)
    store.set_goal("g-money", title="月100万", kind="お金", metric="全事業の手取り/月")
    return store, report


def test_today_text_with_must(env):
    store, report = env
    store.set_bottleneck("サイト", "人は来ているが売れていない")
    store.add_item("deadline", title="撮影", area="仕事", value=9, urgency=10, effort_hours=40,
                   deadline="2026-12-28", next="台本を見る", goals=["g-money"])
    store.add_item("good", title="導線を直す", area="サイト", value=8, urgency=5, effort_hours=2,
                   nonmonetary=["権威", "学び"], **KNOWN)
    store.add_item("guess", title="仮で大きい", area="サイト", value=9, effort_hours=8, goals=["g-money"])
    store.add_item("off", title="ボトルネック外", area="発信", value=8, effort_hours=2,
                   nonmonetary=["つながり"], **KNOWN)
    store.add_item("no-value", title="原稿の見直し", area="本")
    store.add_item("held", title="置いておく", area="本")
    store.set_status("held", "保留", "原稿が終わるまで")
    store.log_decision("導線を入れる", "30日でクリック率2%→4%", "2026-12-20")
    assert report.today_text(n=3, on=ON) == """# 今日の必須 (2026-12-24)
ボトルネック: サイト (人は来ているが売れていない)

## 今日の必須
1. 撮影 — 締め切りまで4日 (2026-12-28)
   次: 台本を見る
2. 導線を直す — (value 8 + urgency 5) ÷ 2h [権威・学び]

## 先に測る
- 仮で大きい — 数字が仮のまま手間が 8h。本体の前に測る (情報の価値)

## 今はやらなくていい
- ボトルネック外 — ボトルネック (サイト) の外 [つながり]

## 数字が足りず並べられない
- 原稿の見直し — value か effort_hours が無く並べられない

## 結果を見る日が来た判断
- 導線を入れる (2026-12-20) 予想: 30日でクリック率2%→4%

保留 1件 (list_holds で理由を見る)"""


def test_today_text_without_must(env):
    store, report = env
    assert report.today_text(on=ON) == "# 今日の必須 (2026-12-24)\n\n## 今日の必須\n今日の必須はありません"
    store.add_item("low", title="価値小", area="サイト", value=2, effort_hours=1, **KNOWN)
    t = report.today_text(on=ON)
    assert "## 今日の必須\n今日の必須はありません" in t
    assert "## 今はやらなくていい\n- 価値小 — 価値が小さい (value 2)" in t
    for h in ["## 先に測る", "## 数字が足りず並べられない", "## 結果を見る日が来た判断", "ボトルネック:", "保留"]:
        assert h not in t


def test_today_text_on_hold(env):
    store, report = env
    store.add_item("near", title="締め切り", area="本", value=5, effort_hours=1, deadline="2026-12-26", **KNOWN)
    assert "保留" not in report.today_text(on=ON)
    for id in ["hold-a", "hold-b"]:
        store.add_item(id, title=id, area="本")
        store.set_status(id, "保留", "今はやりたくない")
    t = report.today_text(on=ON)
    assert t.startswith("# 今日の必須 (2026-12-24)\n\n## 今日の必須\n1. 締め切り — 締め切りまで2日 (2026-12-26)")
    assert t.splitlines()[-1] == "保留 2件 (list_holds で理由を見る)"
    assert "hold-a" not in t


def test_today_text_missing_data_dir(env, tmp_path, monkeypatch):
    store, report = env
    missing = tmp_path / "no-such-dir"
    monkeypatch.setattr(store, "DATA", missing)
    with pytest.raises(store.StoreError, match="no-such-dir"):
        report.today_text(on=ON)
    from bestnext import mcp_server
    assert mcp_server.today_text(date=ON) == f"入力エラー: 台帳 {missing} がありません"


def test_today_text_mcp_and_bad_date(env):
    store, report = env
    store.add_item("near", title="締め切り", area="本", value=5, effort_hours=1, deadline="2026-12-26", **KNOWN)
    from bestnext import mcp_server
    assert mcp_server.today_text(n=3, date=ON) == report.today_text(n=3, on=ON)
    assert mcp_server.today_text(date="2026/12/24").startswith("入力エラー: 日付は YYYY-MM-DD")


def _cli(data, *args):
    e = dict(os.environ, BESTNEXT_DATA=str(data), BESTNEXT_AUTOCOMMIT="0")
    return subprocess.run([sys.executable, "-m", "bestnext.today", *args], cwd=ROOT, env=e,
                          capture_output=True, text=True)


def test_today_cli(env, tmp_path):
    store, _ = env
    store.add_item("near", title="締め切り", area="本", value=5, effort_hours=1, deadline="2026-12-26", **KNOWN)
    r = _cli(tmp_path, "--date", ON, "--n", "3")
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("# 今日の必須 (2026-12-24)\n")
    assert "1. 締め切り — 締め切りまで2日 (2026-12-26)" in r.stdout
    r = _cli(tmp_path / "no-such-dir", "--date", ON)
    assert r.returncode == 1 and r.stdout == ""
    assert str(tmp_path / "no-such-dir") in r.stderr


# ---------- 次の候補 (later) ----------

def _bestnext(data, *args):
    e = dict(os.environ, BESTNEXT_DATA=str(data), BESTNEXT_AUTOCOMMIT="0")
    return subprocess.run([sys.executable, "-m", "bestnext.cli", "today", "--date", ON, *args], cwd=ROOT, env=e,
                          capture_output=True, text=True)


def test_today_text_later_section(env, tmp_path):
    store, report = env
    store.add_item("top", title="いちばん", area="サイト", value=9, effort_hours=1, **KNOWN)
    store.add_item("mid", title="中くらい", area="サイト", value=6, urgency=3, effort_hours=2,
                   nonmonetary=["学び"], **KNOWN)
    store.add_item("brand", title="ブランド", area="発信", value=5, effort_hours=2, brand_fit=True, **KNOWN)
    store.add_item("guess", title="仮で大きい", area="サイト", value=9, effort_hours=8, goals=["g-money"])
    store.add_item("low", title="価値小", area="サイト", value=2, effort_hours=1, **KNOWN)
    store.add_item("bank", title="口座の設定", area="仕事", value=8, effort_hours=1, start_on="2026-12-30", **KNOWN)
    store.add_item("no-value", title="原稿の見直し", area="本")
    assert [r["id"] for r in report.today(n=1, on=ON)["later"]] == ["mid", "brand"]
    expected = """# 今日の必須 (2026-12-24)

## 今日の必須
1. いちばん — (value 9 + urgency 1) ÷ 1h

## 先に測る
- 仮で大きい — 数字が仮のまま手間が 8h。本体の前に測る (情報の価値)

## 次の候補 (必須の枠の外)
- 中くらい (点数 4.5)
- ブランド (点数 3.6) — ブランドを補強する (×1.2)

## 今はやらなくていい
- 価値小 — 価値が小さい (value 2)

## あとで (始められる日から)
- 口座の設定 — 2026-12-30 から (あと 6 日)

## 数字が足りず並べられない
- 原稿の見直し — value か effort_hours が無く並べられない"""
    assert report.today_text(n=1, on=ON) == expected
    r = _bestnext(tmp_path, "--n", "1")
    assert r.returncode == 0, r.stderr
    assert r.stdout == expected + "\n"


def test_today_text_later_top_five(env, tmp_path):
    store, report = env
    store.add_item("top", title="いちばん", area="サイト", value=10, effort_hours=1, **KNOWN)
    for v in range(3, 10):   # 点数は (v + 1) ÷ 2
        store.add_item(f"v{v}", title=f"候補{v}", area="サイト", value=v + 1, effort_hours=2, **KNOWN)
    later = report.today(n=1, on=ON)["later"]
    assert [r["id"] for r in later] == ["v9", "v8", "v7", "v6", "v5", "v4", "v3"]
    t = report.today_text(n=1, on=ON)
    assert ("## 次の候補 (必須の枠の外)\n"
            "- 候補9 (点数 5.5)\n- 候補8 (点数 5)\n- 候補7 (点数 4.5)\n- 候補6 (点数 4)\n- 候補5 (点数 3.5)\n"
            "- ほか 2 件") in t
    assert t.endswith("- ほか 2 件")
    assert "候補4" not in t and "候補3" not in t
    store.delete_item("v3", reason="ちょうど6件")
    assert report.today_text(n=1, on=ON).endswith("- 候補5 (点数 3.5)\n- ほか 1 件")
    store.delete_item("v4", reason="ちょうど5件")
    t = report.today_text(n=1, on=ON)
    assert t.endswith("- 候補5 (点数 3.5)") and "ほか" not in t
    # --json は今までどおり全部を持つ。キーも変わらない
    for v in [3, 4]:
        store.add_item(f"v{v}", title=f"候補{v}", area="サイト", value=v + 1, effort_hours=2, **KNOWN)
    r = _bestnext(tmp_path, "--n", "1", "--json")
    assert r.returncode == 0, r.stderr
    j = json.loads(r.stdout)
    assert list(j) == ["date", "bottleneck", "brand", "must", "measure_first", "not_now", "later",
                       "unscored", "not_yet", "decisions_due", "on_hold", "note"]
    assert [x["id"] for x in j["later"]] == ["v9", "v8", "v7", "v6", "v5", "v4", "v3"]
    assert "次の候補" not in r.stdout


def test_today_text_without_later(env):
    store, report = env
    store.add_item("first", title="一つ目", area="サイト", value=9, effort_hours=1, **KNOWN)
    store.add_item("second", title="二つ目", area="サイト", value=6, effort_hours=2, **KNOWN)
    store.add_item("low", title="価値小", area="サイト", value=2, effort_hours=1, **KNOWN)
    assert report.today(n=3, on=ON)["later"] == []
    t = report.today_text(n=3, on=ON)
    assert "次の候補" not in t and "ほか" not in t
    assert "## 今日の必須\n1. 一つ目" in t and "## 今はやらなくていい\n- 価値小" in t
    t = report.today_text(n=1, on=ON)
    assert "## 次の候補 (必須の枠の外)\n- 二つ目 (点数 3.5)\n\n## 今はやらなくていい" in t

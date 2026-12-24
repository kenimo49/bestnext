"""始められる日 (start_on) — まだ来ていないものは「あとで」、来たら今日の候補に戻す (待ちでも)"""
import importlib, inspect

import pytest

ON = "2026-12-24"
KNOWN = dict(confidence="一部実測", evidence=["x"], goals=["g-money"])
PLACES = ["must", "measure_first", "not_now", "later", "unscored"]


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("BESTNEXT_DATA", str(tmp_path))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store, judge, report, review
    for m in (store, judge, report, review):
        importlib.reload(m)
    clock = {"today": "2026-12-20"}
    monkeypatch.setattr(store, "today_str", lambda: clock["today"])

    def on(d):   # 台帳に書く日 (set_status などが記録する日) をそろえる
        clock["today"] = d

    store.set_goal("g-money", title="月100万", kind="お金", metric="全事業の手取り/月")
    return store, judge, on


def _ids(t, key):
    return [r["id"] for r in t[key]]


def _place(t, id):
    """id が today のどこに出たか"""
    return [k for k in PLACES + ["not_yet"] if id in _ids(t, k)]


# ---------- 台帳 ----------

def test_start_on_saved_and_validated(env):
    store, _, _ = env
    r = store.add_item("bank", title="口座の設定", area="仕事", start_on="2026-12-30", goals=["g-money"])
    assert r["item"]["start_on"] == "2026-12-30"
    assert "start_on: '2026-12-30'" in (store.DATA / "items" / "bank.md").read_text()
    for bad in ["2026/12/30", "12-30", "2026-13-01"]:
        with pytest.raises(store.StoreError, match="start_on"):
            store.add_item("bad-start", title="x", area="本", start_on=bad)
    with pytest.raises(store.StoreError, match="start_on"):
        store.update_item("bank", reason="直す", start_on="あした")
    r = store.update_item("bank", reason="届く日が延びた", start_on="2027-01-05")
    assert r["changed"] == ["start_on"] and r["item"]["start_on"] == "2027-01-05"
    r = store.update_item("bank", reason="もう届いた", start_on="")
    assert r["changed"] == ["start_on"] and "start_on" not in store.get_item("bank")["item"]


def test_mcp_add_and_update_have_start_on(env):
    pytest.importorskip("mcp")
    store, _, _ = env
    from bestnext import mcp_server
    for tool in [mcp_server.add_item, mcp_server.update_item]:
        assert "start_on" in inspect.signature(tool).parameters
        doc = inspect.getdoc(tool)
        assert "start_on" in doc and "郵送" in doc and "発表の日" in doc
    mcp_server.add_item(id="bank", title="口座の設定", area="仕事", start_on="2026-12-30")
    assert store.get_item("bank")["item"]["start_on"] == "2026-12-30"
    assert mcp_server.update_item(id="bank", reason="x", start_on="2026/12/31").startswith("入力エラー: start_on")
    mcp_server.update_item(id="bank", reason="届く日が延びた", start_on="2027-01-05")
    assert store.get_item("bank")["item"]["start_on"] == "2027-01-05"


# ---------- today: まだ来ていない ----------

def test_not_yet_until_start_on(env):
    store, judge, _ = env
    store.add_item("bank", title="口座の設定", area="仕事", value=9, urgency=9, effort_hours=1,
                   start_on="2026-12-30", **KNOWN)
    store.add_item("guess", title="仮で大きい", area="サイト", value=9, effort_hours=8,
                   start_on="2026-12-25", goals=["g-money"])
    store.add_item("now", title="今日から", area="仕事", value=5, effort_hours=1, start_on=ON, **KNOWN)
    t = judge.today(on=ON)
    assert _place(t, "bank") == ["not_yet"] and _place(t, "guess") == ["not_yet"]
    assert _ids(t, "not_yet") == ["guess", "bank"]   # 始められる日の早い順
    bank = t["not_yet"][1]
    assert bank["start_on"] == "2026-12-30" and "2026-12-30 から (あと 6 日)" in bank["why"]
    assert t["not_yet"][0]["why"] == "2026-12-25 から (あと 1 日)"
    assert _place(t, "now") == ["must"]   # 今日来たものは今までどおり
    t = judge.today(on="2026-12-30")
    assert _place(t, "bank") == ["must"] and t["not_yet"] == []   # その日が来たら自動で戻る
    assert _place(t, "guess") == ["measure_first"]


def test_not_yet_before_near_deadline(env):
    store, judge, _ = env
    store.add_item("announce", title="イベントの告知", area="発信", value=8, urgency=8, effort_hours=1,
                   deadline="2026-12-28", start_on="2026-12-26", **KNOWN)
    store.add_item("late", title="締め切りより後", area="仕事", value=5, effort_hours=1,
                   deadline="2026-12-27", start_on="2026-12-29", **KNOWN)
    store.add_item("waiting", title="待ちで締め切り", area="本", status="待ち",
                   deadline="2026-12-26", start_on="2026-12-25", **KNOWN)
    t = judge.today(on=ON)
    assert t["must"] == []   # 締め切りが7日以内でも、まだ手を付けられないものは必須にしない
    why = {r["id"]: r["why"] for r in t["not_yet"]}
    assert why["announce"] == "2026-12-26 から (あと 2 日)"
    assert why["late"] == "2026-12-29 から (あと 5 日) / 締め切り (2026-12-27) より後から始まる"
    assert why["waiting"] == "2026-12-25 から (あと 1 日)"
    assert _ids(judge.today(on="2026-12-26"), "must")[0] == "announce"


# ---------- today: 待ちの再開 ----------

def test_waiting_resumes_on_start_on(env):
    store, judge, on = env
    store.add_item("bank", title="口座の設定", area="仕事", value=8, urgency=5, effort_hours=1,
                   start_on="2026-12-30", next="届いた書類で設定する", **KNOWN)
    store.add_item("cover", title="表紙", area="本", value=5, effort_hours=1, deadline="2027-01-01",
                   start_on="2026-12-28", **KNOWN)
    store.add_item("guess", title="仮で大きい", area="本", value=9, effort_hours=8,
                   start_on="2026-12-29", goals=["g-money"])
    for id in ["bank", "cover", "guess"]:
        store.set_status(id, "待ち", "郵送を待つ")
    assert store.get_item("bank")["item"]["waited_on"] == "2026-12-20"
    t = judge.today(on="2026-12-30")
    assert _place(t, "bank") == ["must"]
    bank = next(r for r in t["must"] if r["id"] == "bank")
    assert bank["why"].startswith("2026-12-30 になったので再開")
    assert bank["why"] == "2026-12-30 になったので再開 / (value 8 + urgency 5) ÷ 1h"
    assert bank["status"] == "待ち" and bank["score"] == 13
    cover = next(r for r in t["must"] if r["id"] == "cover")   # 締め切りで必須。未達と同じに扱う
    assert cover["why"] == "2026-12-28 になったので再開 / 締め切りまで2日 (2027-01-01)"
    assert t["measure_first"][0]["why"].startswith("2026-12-29 になったので再開 / 数字が仮のまま")
    assert store.get_item("bank")["item"]["status"] == "待ち"   # 状態は書き換えない
    assert [i["id"] for i in store.list_items(status="待ち")] == ["bank", "cover", "guess"]


def test_waiting_resumed_goes_to_later_or_not_now(env):
    store, judge, _ = env
    store.add_item("top", title="点数が高い", area="仕事", value=9, effort_hours=1, **KNOWN)
    store.add_item("rest", title="待ちで点数が低い", area="仕事", value=4, effort_hours=2,
                   status="待ち", start_on="2026-12-30", **KNOWN)
    store.add_item("small", title="待ちで価値が小さい", area="仕事", value=2, effort_hours=1,
                   status="待ち", start_on="2026-12-30", **KNOWN)
    t = judge.today(n=1, on="2026-12-30")
    assert _ids(t, "must") == ["top"]
    assert [(r["id"], r["why"]) for r in t["later"]] == [("rest", "2026-12-30 になったので再開")]
    assert [(r["id"], r["why"]) for r in t["not_now"]] == [("small", "2026-12-30 になったので再開 / 価値が小さい (value 2)")]


def test_waiting_without_start_on_unchanged(env):
    store, judge, _ = env
    store.add_item("plain-wait", title="返事待ち", area="仕事", value=9, effort_hours=1, status="待ち", **KNOWN)
    store.add_item("wait-near", title="待ちで締め切り", area="本", value=5, effort_hours=1, status="待ち",
                   deadline="2026-12-26", **KNOWN)
    t = judge.today(on=ON)
    assert _place(t, "plain-wait") == []
    assert _ids(t, "must") == ["wait-near"]
    assert t["must"][0]["why"] == "締め切りまで2日 (2026-12-26) (待ちになっているので、待っている相手を確かめる)"


def test_waited_after_start_on_does_not_resume(env):
    store, judge, on = env
    store.add_item("bank", title="口座の設定", area="仕事", value=8, effort_hours=1,
                   start_on="2026-12-30", **KNOWN)
    on("2026-12-30")
    store.set_status("bank", "着手中", "届いた")
    on("2027-01-05")
    store.set_status("bank", "待ち", "銀行の審査待ち")   # start_on より後に、別のことで待ちに戻した
    assert store.get_item("bank")["item"]["waited_on"] == "2027-01-05"
    assert _place(judge.today(on="2027-01-06"), "bank") == []
    store.update_item("bank", reason="審査は1/20に終わる", start_on="2027-01-20")
    assert _place(judge.today(on="2027-01-19"), "bank") == ["not_yet"]
    assert _place(judge.today(on="2027-01-20"), "bank") == ["must"]   # 次の日付が来たら、また並ぶ


def test_legacy_waiting_uses_updated(env):
    store, judge, on = env
    for id, day in [("old-before", "2026-12-10"), ("old-after", "2027-01-03")]:
        on(day)
        store.add_item(id, title=id, area="仕事", value=8, effort_hours=1, start_on="2026-12-30", **KNOWN)
        p = store.DATA / "items" / f"{id}.md"   # waited_on を持つ前に、待ちにしたファイル
        p.write_text(p.read_text().replace("status: 未達", "status: 待ち"))
        assert "waited_on" not in store.get_item(id)["item"]
    t = judge.today(on="2027-01-04")
    assert _place(t, "old-before") == ["must"] and _place(t, "old-after") == []
    on("2027-01-04")
    store.update_item("old-before", reason="メモ", next="書類を確かめる")
    assert store.get_item("old-before")["item"]["waited_on"] == "2026-12-10"   # 直しても待ちにした日をずらさない


# ---------- waited_on ----------

def test_waited_on_recorded_and_cleared(env):
    store, _, on = env
    store.add_item("born-waiting", title="x", area="本", status="待ち")
    assert store.get_item("born-waiting")["item"]["waited_on"] == "2026-12-20"
    store.add_item("mail", title="x", area="本", start_on="2026-12-30")
    on("2026-12-21")
    r = store.set_status("mail", "待ち", "郵送を待つ")
    assert r["item"]["waited_on"] == "2026-12-21" and r["changed"] == ["status"]
    on("2026-12-22")
    r = store.update_item("mail", reason="メモ", next="届いたら設定する")
    assert r["changed"] == ["next"] and r["item"]["waited_on"] == "2026-12-21"   # ほかを直しても動かない
    on("2026-12-23")
    store.set_status("mail", "着手中", "届いた")
    assert "waited_on" not in store.get_item("mail")["item"]


def test_rewait_moves_waited_on_and_stops_resume(env):
    store, judge, on = env
    store.add_item("bank", title="口座の設定", area="仕事", value=8, effort_hours=1, start_on="2026-12-30", **KNOWN)
    store.set_status("bank", "待ち", "郵送を待つ")
    assert _place(judge.today(on="2026-12-31"), "bank") == ["must"]
    on("2026-12-31")
    r = store.set_status("bank", "待ち", "まだ届いていない")
    assert r["changed"] == ["waited_on"] and r["item"]["waited_on"] == "2026-12-31"
    assert r["item"]["status"] == "待ち"
    assert "- 2026-12-31 waited_on を変更: まだ届いていない" in store.get_item("bank")["body"]
    assert _place(judge.today(on="2026-12-31"), "bank") == []   # 再開の提案が止まる
    assert _place(judge.today(on="2027-01-01"), "bank") == []
    on("2027-01-02")
    r = store.update_item("bank", reason="まだ", status="待ち", next="郵便局に聞く")
    assert r["changed"] == ["next", "waited_on"] and r["item"]["waited_on"] == "2027-01-02"


# ---------- 文章 ----------

def test_today_text_not_yet_section(env):
    store, judge, _ = env
    from bestnext import report
    store.add_item("low", title="価値小", area="サイト", value=2, effort_hours=1, **KNOWN)
    store.add_item("near", title="締め切り", area="本", value=5, effort_hours=1, deadline="2026-12-26", **KNOWN)
    t = report.today_text(on=ON)
    assert "## あとで (始められる日から)" not in t   # 無ければ節ごと出さない
    store.add_item("bank", title="口座の設定", area="仕事", value=8, effort_hours=1, start_on="2026-12-30",
                   nonmonetary=["学び"], **KNOWN)
    store.add_item("no-value", title="原稿の見直し", area="本")
    t = report.today_text(on=ON)
    assert ("## 今はやらなくていい\n- 価値小 — 価値が小さい (value 2)\n\n"
            "## あとで (始められる日から)\n- 口座の設定 — 2026-12-30 から (あと 6 日)\n\n"
            "## 数字が足りず並べられない\n") in t
    assert "口座の設定" not in t.split("## あとで")[0]
    assert "## あとで" not in report.today_text(on="2026-12-30")


def test_cli_today_shows_not_yet(env):
    store, _, _ = env
    import json, os, subprocess, sys
    from pathlib import Path
    store.add_item("bank", title="口座の設定", area="仕事", value=8, effort_hours=1, start_on="2026-12-30", **KNOWN)
    e = dict(os.environ, BESTNEXT_DATA=str(store.DATA), BESTNEXT_AUTOCOMMIT="0")
    root = Path(__file__).resolve().parent.parent
    run = lambda *a: subprocess.run([sys.executable, "-m", "bestnext.cli", "today", "--date", ON, *a],
                                    cwd=root, env=e, capture_output=True, text=True)
    assert "## あとで (始められる日から)\n- 口座の設定 — 2026-12-30 から (あと 6 日)" in run().stdout
    t = json.loads(run("--json").stdout)
    assert [(r["id"], r["start_on"]) for r in t["not_yet"]] == [("bank", "2026-12-30")]


# ---------- 週の見直し ----------

def test_weekly_review_starting_soon(env):
    store, _, _ = env
    from bestnext import review
    for id, day in [("s-1", "2026-12-25"), ("s-7", "2026-12-31"), ("s-8", "2027-01-01"),
                    ("s-0", ON), ("s-past", "2026-12-20")]:
        store.add_item(id, title=id, area="本", start_on=day, goals=["g-money"])
    store.add_item("s-wait", title="待ち", area="本", status="待ち", start_on="2026-12-27", goals=["g-money"])
    store.add_item("s-done", title="完了", area="本", start_on="2026-12-26", goals=["g-money"])
    store.set_status("s-done", "完了", "先に終わった")
    store.add_item("no-start", title="日付なし", area="本", goals=["g-money"])
    r = review.weekly_review(on=ON)
    assert r["starting_soon"] == [
        {"id": "s-1", "title": "s-1", "start_on": "2026-12-25", "days": 1},
        {"id": "s-wait", "title": "待ち", "start_on": "2026-12-27", "days": 3},
        {"id": "s-7", "title": "s-7", "start_on": "2026-12-31", "days": 7},
    ]
    assert review.weekly_review(on="2027-01-10")["starting_soon"] == []


# ---------- シナリオ ----------

SC = """name: x
date: {date}
goals: [{{id: g-money, title: x, kind: お金, metric: m}}]
items:
  - {{id: bank, title: 口座の設定, area: 仕事, value: 8, effort_hours: 1, status: 待ち, start_on: {start}{waited},
     confidence: 一部実測, evidence: [x], goals: [g-money]}}
expect: {expect}
"""


def _sc(date, start, expect, waited=None):
    import yaml
    return yaml.safe_load(SC.format(date=date, start=start, expect=expect,
                                    waited=f", waited_on: {waited}" if waited else ""))


def test_scenario_uses_date_as_ledger_day(env):
    store, _, _ = env
    from bestnext import scenarios
    real = store.today_str
    # waited_on を省くと date に待ちにしたことにする。流す日 (実際の今日) で結果が変わらない
    assert scenarios.run_one(_sc("2030-01-10", "2030-01-10", "{must: [bank]}")) == []
    assert scenarios.run_one(_sc("2030-01-10", "2030-01-05", "{hidden: [bank]}")) == []
    assert scenarios.run_one(_sc("2030-01-10", "2030-01-05", "{must: [bank]}", waited="2030-01-01")) == []
    assert scenarios.run_one(_sc("2030-01-10", "2030-01-05", "{hidden: [bank]}", waited="2030-01-08")) == []
    assert scenarios.run_one(_sc("2030-01-01", "2030-01-05", "{hidden: [bank]}")) == ["bank が today に出ている"]
    assert scenarios.run_one(_sc("2030-01-10", "2030-01-05", "{}", waited="2030/01/01")) == \
        ["台帳を作れない: waited_on は YYYY-MM-DD: '2030/01/01'"]
    assert store.today_str is real   # 終わったら戻す

import importlib, json
from datetime import date

import pytest

ON = "2026-12-24"
KEYS = {"done", "holds", "stale_goals", "decisions_due", "bottleneck", "no_goal", "starting_soon"}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("BESTNEXT_DATA", str(tmp_path))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store, review
    importlib.reload(store)
    importlib.reload(review)
    clock = {"today": "2026-12-01"}
    monkeypatch.setattr(store, "today_str", lambda: clock["today"])

    def on(d):   # 台帳に書く日 (set_status などが記録する日) をそろえる
        clock["today"] = d

    store.set_goal("g-money", title="月100万", kind="お金", metric="全事業の手取り/月",
                   current="約30万", current_at="2026-12-20")
    return store, review, on


def _snapshot(store):
    return {str(p): p.read_text() for p in store.DATA.rglob("*") if p.is_file()}


def _legacy(store, id, status, **extra):
    """done_on / held_on を持つ前に、その状態にしたファイル"""
    p = store.DATA / "items" / f"{id}.md"
    text = p.read_text().replace("status: 未達", f"status: {status}")
    for k, v in extra.items():
        text = text.replace("status:", f"{k}: {v}\nstatus:", 1)
    p.write_text(text)


def test_done_on_recorded_and_cleared(env):
    store, _, on = env
    store.add_item("fin", title="x", area="本", goals=["g-money"])
    on("2026-12-20")
    r = store.set_status("fin", "完了", "終わった")
    assert r["item"]["done_on"] == "2026-12-20" and r["changed"] == ["status"]
    on("2026-12-22")
    store.update_item("fin", reason="メモ", next="振り返り")
    assert store.get_item("fin")["item"]["done_on"] == "2026-12-20"   # 完了のまま直しても動かない
    store.set_status("fin", "着手中", "やり直す")
    assert "done_on" not in store.get_item("fin")["item"]


def test_legacy_done_keeps_updated_as_done_on(env):
    store, _, on = env
    on("2026-12-10")
    store.add_item("old-fin", title="x", area="本", goals=["g-money"])
    _legacy(store, "old-fin", "完了")
    on("2026-12-22")
    before = _snapshot(store)
    assert store.update_item("old-fin", reason="同じ値", title="x")["git"]["reason"] == "変更なし"
    assert _snapshot(store) == before   # done_on の無い完了済みファイルを、それだけで書き換えない
    store.update_item("old-fin", reason="メモ", next="振り返り")
    assert store.get_item("old-fin")["item"]["done_on"] == "2026-12-10"   # 直しても完了の日をずらさない


def test_held_on_kept_while_on_hold(env):
    store, _, on = env
    store.add_item("hh", title="x", area="本", goals=["g-money"])
    on("2026-12-04")
    store.set_status("hh", "保留", "原稿が終わるまで")
    on("2026-12-20")
    r = store.set_status("hh", "保留", "年明けまで")   # 保留のまま理由だけ書き直す
    assert r["item"]["held_on"] == "2026-12-04" and r["item"]["hold_reason"] == "年明けまで"
    store.set_status("hh", "未達", "再開")
    assert "held_on" not in store.get_item("hh")["item"]


def test_weekly_review_done_window(env):
    store, review, on = env
    for id, day in [("d-0", "2026-12-24"), ("d-6", "2026-12-18"), ("d-7", "2026-12-17"), ("d-after", "2026-12-25")]:
        on("2026-12-01")
        store.add_item(id, title=id, area="本", goals=["g-money"])
        on(day)
        store.set_status(id, "完了", "終わった")
    on("2026-12-20")
    store.add_item("legacy-in", title="前から完了", area="サイト", goals=["g-money"])
    on("2026-12-10")
    store.add_item("legacy-out", title="前から完了 (古い)", area="サイト", goals=["g-money"])
    for id in ["legacy-in", "legacy-out"]:
        _legacy(store, id, "完了")
    on(ON)
    store.update_item("d-7", reason="メモ", next="振り返り")   # 完了のあとで直しても、完了の日で数える
    store.add_item("open-one", title="まだ", area="本", goals=["g-money"])

    before = _snapshot(store)
    r = review.weekly_review(on=ON)
    assert set(r) == KEYS
    done = {x["id"]: x for x in r["done"]}
    assert sorted(done) == ["d-0", "d-6", "legacy-in"]
    assert done["legacy-in"] == {"id": "legacy-in", "title": "前から完了", "area": "サイト", "done_on": "2026-12-20"}
    assert done["d-6"]["done_on"] == "2026-12-18"
    assert [x["id"] for x in review.weekly_review(on=date(2026, 12, 24), days=1)["done"]] == ["d-0"]
    assert _snapshot(store) == before   # 台帳は書き換えない


def test_weekly_review_holds(env):
    store, review, on = env
    store.add_item("h-1", title="置く", area="本", goals=["g-money"])
    on("2026-12-04")
    store.set_status("h-1", "保留", "原稿が終わるまで")
    on("2026-12-20")
    store.set_status("h-1", "保留", "年明けまで")
    on("2026-12-14")
    store.add_item("h-legacy", title="前から保留", area="本", goals=["g-money"])
    _legacy(store, "h-legacy", "保留", hold_reason="様子見")
    r = review.weekly_review(on=ON)
    holds = {h["id"]: h for h in r["holds"]}
    assert holds["h-1"] == {"id": "h-1", "title": "置く", "hold_reason": "年明けまで", "held_days": 20}
    assert holds["h-legacy"]["hold_reason"] == "様子見" and holds["h-legacy"]["held_days"] == 10
    assert all(set(h) == {"id", "title", "area", "hold_reason", "updated"} for h in store.list_holds())


def test_weekly_review_stale_goals(env):
    store, review, _ = env
    store.set_goal("g-none", title="値なし", kind="影響力", metric="m")
    store.set_goal("g-14", title="14日前", kind="お金", metric="m", current="10", current_at="2026-12-10")
    store.set_goal("g-13", title="13日前", kind="お金", metric="m", current="10", current_at="2026-12-11")
    store.set_goal("g-nodate", title="日付なし", kind="お金", metric="m", current="約¥1.5万/月")
    store.set_goal("g-blank", title="空白だけ", kind="お金", metric="m", current="　", current_at="2026-12-23")
    r = review.weekly_review(on=ON)
    sg = {g["id"]: g for g in r["stale_goals"]}
    assert sorted(sg) == ["g-14", "g-blank", "g-nodate", "g-none"]   # g-money (4日前) と g-13 は入らない
    assert sg["g-14"] == {"id": "g-14", "title": "14日前", "current_at": "2026-12-10", "stale_days": 14}
    assert all(sg[i]["stale_days"] is None for i in ["g-none", "g-nodate", "g-blank"])


def test_weekly_review_decisions_due(env):
    store, review, on = env
    on("2026-12-10")
    due = store.log_decision("導線を入れる", "30日でクリック率2%→4%", "2026-12-24")["decision"]
    store.log_decision("先の判断", "当たる", "2026-12-25")
    seen = store.log_decision("見た判断", "当たる", "2026-12-20")["decision"]
    store.record_outcome(seen["id"], "3%", "一部")
    assert [d["id"] for d in review.weekly_review(on=ON)["decisions_due"]] == [due["id"]]


def test_weekly_review_bottleneck(env):
    store, review, on = env
    b = review.weekly_review(on=ON)["bottleneck"]
    assert b["suggest_reset"] is True and b["reason"] == "まだ決めていない"
    on("2026-12-17")
    store.set_bottleneck("サイト", "人は来ているが売れていない")
    b = review.weekly_review(on=ON)["bottleneck"]
    assert b == {"area": "サイト", "reason": "人は来ているが売れていない", "set_on": "2026-12-17",
                 "days_since": 7, "suggest_reset": False}
    b = review.weekly_review(on="2026-12-25")["bottleneck"]
    assert b["days_since"] == 8 and b["suggest_reset"] is True


def test_weekly_review_no_goal(env):
    store, review, _ = env
    for id, status in [("ng-todo", "未達"), ("ng-doing", "着手中"), ("ng-measure", "先に測る"), ("ng-wait", "待ち"),
                       ("ng-hold", "保留"), ("ng-done", "完了"), ("ng-drop", "やめた")]:
        store.add_item(id, title=id, area="本")
        if status != "未達":
            store.set_status(id, status, "x")
    store.add_item("has-goal", title="目標あり", area="本", goals=["g-money"])
    r = review.weekly_review(on=ON)
    assert sorted(x["id"] for x in r["no_goal"]) == ["ng-doing", "ng-measure", "ng-todo", "ng-wait"]
    assert all(set(x) == {"id", "title"} for x in r["no_goal"])


def test_mcp_weekly_review_calls_review(env, monkeypatch):
    pytest.importorskip("mcp")
    _, review, _ = env
    from bestnext import mcp_server
    assert set(json.loads(mcp_server.weekly_review(date=ON))) == KEYS
    seen = {}
    monkeypatch.setattr(review, "weekly_review", lambda **kw: seen.update(kw) or {"ok": 1})
    assert json.loads(mcp_server.weekly_review(date=ON, days=14)) == {"ok": 1}
    assert seen == {"on": ON, "days": 14}

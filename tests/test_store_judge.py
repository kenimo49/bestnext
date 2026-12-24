import importlib
from datetime import date, timedelta

import pytest


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("BESTNEXT_DATA", str(tmp_path))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store, judge
    importlib.reload(store)
    importlib.reload(judge)
    store.set_goal("g-money", title="月100万", kind="お金", metric="全事業の手取り/月")
    return store, judge


def test_confidence_falls_to_kari_without_evidence(env):
    store, _ = env
    r = store.add_item("a-1", title="x", area="サイト", value=5, effort_hours=2,
                       confidence="実測", goals=["g-money"])
    assert r["item"]["confidence"] == "仮"
    assert any("仮" in w for w in r["warnings"])


def test_nonmonetary_max_two(env):
    store, _ = env
    with pytest.raises(store.StoreError):
        store.add_item("a-2", title="x", area="本", nonmonetary=["権威", "学び", "資産"])


def test_unknown_goal_rejected(env):
    store, _ = env
    with pytest.raises(store.StoreError):
        store.add_item("a-3", title="x", area="本", goals=["nope"])


def test_update_requires_reason_and_keeps_history(env):
    store, _ = env
    store.add_item("a-4", title="x", area="本", value=4, effort_hours=1, goals=["g-money"])
    with pytest.raises(store.StoreError):
        store.update_item("a-4", reason="", value=6)
    r = store.update_item("a-4", reason="数字を見直した", value=6)
    assert r["changed"] == ["value"]
    assert "数字を見直した" in store.get_item("a-4")["body"]


def test_goal_metric_is_fixed(env):
    store, _ = env
    with pytest.raises(store.StoreError):
        store.update_goal("g-money", reason="x", metric="別の定義")


def test_today_order(env):
    store, judge = env
    soon = (date.today() + timedelta(days=3)).isoformat()
    store.add_item("deadline", title="締め切り", area="本", value=2, effort_hours=10, deadline=soon, goals=["g-money"])
    store.add_item("guess", title="仮で大きい", area="サイト", value=9, effort_hours=8, confidence="仮", goals=["g-money"])
    store.add_item("good", title="効く", area="サイト", value=8, urgency=5, effort_hours=2,
                   confidence="一部実測", evidence=["GA4 x"], goals=["g-money"])
    store.add_item("off", title="ボトルネック外", area="発信", value=8, effort_hours=2,
                   confidence="一部実測", evidence=["x"], goals=["g-money"])
    store.add_item("low", title="価値小", area="サイト", value=2, effort_hours=1,
                   confidence="一部実測", evidence=["x"], goals=["g-money"])
    store.set_bottleneck("サイト", "人は来ているが売れていない")
    t = judge.today(n=3)
    ids = [m["id"] for m in t["must"]]
    assert ids[0] == "deadline"
    assert "good" in ids
    assert [m["id"] for m in t["measure_first"]] == ["guess"]
    nn = {m["id"]: m["why"] for m in t["not_now"]}
    assert "ボトルネック" in nn.get("off", "") or "off" in ids
    assert "low" in nn or "low" in ids


def test_decision_roundtrip(env):
    store, _ = env
    d = store.log_decision("導線を入れる", "30日でクリック率2%→4%", date.today().isoformat())["decision"]
    assert store.list_decisions(due_only=True)[0]["id"] == d["id"]
    store.record_outcome(d["id"], "3%", "一部")
    assert store.list_decisions(due_only=True) == []


def test_deadline_update_not_spurious(env):
    store, _ = env
    store.add_item("a-5", title="x", area="本", value=4, effort_hours=1, deadline="2027-03-01", goals=["g-money"])
    r = store.update_item("a-5", reason="次の一手だけ", next="原稿を見る")
    assert r["changed"] == ["next"]


def test_not_now_never_fills_must_and_kari_reason(env):
    store, judge = env
    store.add_item("kk", title="仮で小さい", area="サイト", value=8, effort_hours=1, confidence="仮", goals=["g-money"])
    store.add_item("ww", title="待ち", area="サイト", value=9, effort_hours=1, status="待ち",
                   confidence="一部実測", evidence=["x"], goals=["g-money"])
    t = judge.today(n=3)
    assert [m["id"] for m in t["must"]] == []
    assert "仮" in {m["id"]: m["why"] for m in t["not_now"]}["kk"]
    assert all(x["id"] != "ww" for x in t["must"] + t["not_now"] + t["later"])


def test_waiting_with_near_deadline_is_must(env):
    store, judge = env
    soon = (date.today() + timedelta(days=2)).isoformat()
    store.add_item("w2", title="待ちで締め切り", area="本", status="待ち", deadline=soon, goals=["g-money"])
    t = judge.today()
    assert t["must"][0]["id"] == "w2" and "待ち" in t["must"][0]["why"]


def test_adjustments(env):
    store, judge = env
    base = dict(area="サイト", value=5, urgency=3, effort_hours=2, confidence="一部実測", evidence=["x"], goals=["g-money"])
    store.add_item("plain", title="ふつう", **base)
    store.add_item("long-lead", title="新ドメイン", lead_time_days=90, **base)
    store.add_item("has-sub", title="代わりあり", substitute="既存のブログ", **base)
    store.add_item("brand", title="ブランド", brand_fit=True, **base)
    sc = {i["id"]: judge.score(i) for i in store.list_items()}
    assert sc["long-lead"] > sc["plain"] > sc["has-sub"]
    assert sc["brand"] == round(sc["plain"] * 1.2, 2)
    t = judge.today(n=4)
    why = {m["id"]: m.get("why", "") for m in t["must"]}
    assert "早く仕込む" in why["long-lead"] and "ブランド" in why["brand"]


def test_long_lead_skips_measure_first(env):
    store, judge = env
    store.add_item("new-domain", title="新ドメインの仕込み", area="サイト", value=6, effort_hours=8,
                   confidence="仮", lead_time_days=90, goals=["g-money"])
    t = judge.today()
    assert all(m["id"] != "new-domain" for m in t["measure_first"])
    assert any(m["id"] == "new-domain" for m in t["must"] + t["not_now"] + t["later"])


def test_long_lead_and_brand_exempt_from_bottleneck(env):
    store, judge = env
    store.set_bottleneck("サイト", "x")
    store.add_item("prod-new", title="新ドメイン", area="プロダクト", value=6, urgency=2, effort_hours=10,
                   confidence="仮", lead_time_days=90, goals=["g-money"])
    store.add_item("pub-brand", title="公開", area="プロダクト", value=6, urgency=3, effort_hours=4,
                   confidence="仮", brand_fit=True, goals=["g-money"])
    store.add_item("prod-plain", title="ふつう", area="プロダクト", value=6, urgency=3, effort_hours=4,
                   confidence="一部実測", evidence=["x"], goals=["g-money"])
    t = judge.today(n=3)
    ids = [m["id"] for m in t["must"]]
    assert "prod-new" in ids and "pub-brand" in ids
    assert "ボトルネック" in {m["id"]: m["why"] for m in t["not_now"]}["prod-plain"]
    assert t["measure_first"] == []


def test_status_done_hold_not_in_today(env):
    store, judge = env
    soon = (date.today() + timedelta(days=2)).isoformat()
    for id in ["done-one", "hold-one", "open-one"]:
        store.add_item(id, title=id, area="サイト", value=8, effort_hours=1, deadline=soon,
                       confidence="一部実測", evidence=["x"], goals=["g-money"])
    store.set_status("done-one", "完了", "終わった")
    store.set_status("hold-one", "保留", "いったん置く")
    t = judge.today()
    ids = [m["id"] for m in t["must"]]
    assert ids == ["open-one"] and t["on_hold"] == 1
    assert [i["id"] for i in store.list_items(status="保留")] == ["hold-one"]


def test_old_status_names_are_mapped(env):
    store, _ = env
    r = store.add_item("old-name", title="x", area="本", status="進行中")
    assert r["item"]["status"] == "着手中"


def test_delete_item(env):
    store, _ = env
    store.add_item("to-delete", title="x", area="本")
    with pytest.raises(store.StoreError):
        store.delete_item("to-delete", "")
    store.delete_item("to-delete", "重複")
    with pytest.raises(store.StoreError):
        store.get_item("to-delete")
    store.add_item("has-decision", title="x", area="本")
    store.log_decision("やる", "当たる", date.today().isoformat(), item="has-decision")
    with pytest.raises(store.StoreError):
        store.delete_item("has-decision", "x")


def test_hold_reason_required_and_listed(env):
    store, _ = env
    store.add_item("hold-r", title="x", area="本")
    with pytest.raises(store.StoreError):
        store.update_item("hold-r", reason="置く", status="保留")
    store.set_status("hold-r", "保留", "原稿が終わるまで")
    h = store.list_holds()
    assert h[0]["hold_reason"] == "原稿が終わるまで"
    assert store.list_items(status="保留")[0]["hold_reason"] == "原稿が終わるまで"
    store.set_status("hold-r", "着手中", "再開")
    assert "hold_reason" not in store.get_item("hold-r")["item"]
    assert "原稿が終わるまで" in store.get_item("hold-r")["body"]


def test_old_status_in_file_is_read_as_new(env):
    store, judge = env
    store.add_item("legacy-file", title="x", area="サイト", value=8, effort_hours=1,
                   confidence="一部実測", evidence=["x"], goals=["g-money"])
    p = store.DATA / "items" / "legacy-file.md"
    p.write_text(p.read_text().replace("status: 未達", "status: 候補"))
    assert store.list_items()[0]["status"] == "未達"
    assert any(m["id"] == "legacy-file" for m in judge.today()["must"])


def test_far_deadline_is_too_early_and_urgent_ignores_bottleneck(env):
    store, judge = env
    store.set_bottleneck("サイト", "x")
    far = (date.today() + timedelta(days=70)).isoformat()
    store.add_item("far-small", title="先の告知", area="発信", value=5, urgency=3, effort_hours=1, deadline=far, goals=["g-money"])
    store.add_item("far-big", title="先だが大きい", area="本", value=8, urgency=5, effort_hours=100, deadline=far, goals=["g-money"])
    store.add_item("urgent-off", title="お金が止まっている", area="仕事", value=8, urgency=7, effort_hours=3,
                   confidence="一部実測", evidence=["x"], goals=["g-money"])
    t = judge.today(n=5)
    nn = {m["id"]: m["why"] for m in t["not_now"]}
    ids = [m["id"] for m in t["must"]]
    assert "今は早い" in nn["far-small"]
    assert "far-big" not in nn          # 100h ÷ 2h/日 = 50日 → 余裕20日 < 30日
    assert "urgent-off" in ids


def test_scenario_runner(tmp_path, monkeypatch):
    from bestnext import scenarios
    d = tmp_path / "sc"
    d.mkdir()
    (d / "a.yaml").write_text("""name: x
date: 2026-12-24
goals: [{id: g-money, title: x, kind: お金, metric: m}]
items:
  - {id: near-one, title: x, area: 仕事, value: 5, effort_hours: 1, deadline: 2026-12-26, goals: [g-money]}
expect: {must_first: near-one}
""")
    (d / "b.yaml").write_text("""name: y
date: 2026-12-24
goals: [{id: g-money, title: x, kind: お金, metric: m}]
items:
  - {id: near-one, title: x, area: 仕事, value: 5, effort_hours: 1, deadline: 2026-12-26, goals: [g-money]}
expect: {not_must: [near-one]}
""")
    assert scenarios.main(["--dir", str(d)]) == 1
    (d / "b.yaml").unlink()
    assert scenarios.main(["--dir", str(d)]) == 0
    assert scenarios.main(["--dir", str(tmp_path / "none")]) == 2

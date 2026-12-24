"""週1の見直し — 台帳を見直す材料を1回で返す。台帳は書き換えない。

保留のままでいいか・ボトルネックを決め直すかは利用者と決める。ここは提案 (suggest_reset) だけ返す。
done_on・held_on の無いもの (日付を持つ前に完了・保留にしたもの) は updated で代える。
starting_soon は、始められる日 (start_on) が on から SOON_DAYS 日以内に来るもの (今日来たものは today に出るので入れない)。
"""
from datetime import date

from . import store

STALE_GOAL_DAYS = 14       # 目標の今の値がこの日数以上前なら取り直す
RESET_DAYS = 7             # ボトルネックを決めてからこの日数を超えたら決め直す
SOON_DAYS = 7              # 始められる日 (start_on) がこの日数以内に来るものを starting_soon に出す


def _day(v):
    return date.fromisoformat(str(v)) if v else None


def _blank(v):
    return v is None or not str(v).strip()


def weekly_review(on=None, days=7):
    """on: 見直す日 (date か YYYY-MM-DD)。省くと今日。days: 完了を数える日数 (on を含めて遡る)"""
    if isinstance(on, str):
        on = date.fromisoformat(on)
    on = on or date.today()
    items = store.list_items(include_closed=True)

    done = []
    for i in items:
        if i.get("status") != "完了":
            continue
        d = _day(i.get("done_on") or i.get("updated"))
        # on より後に完了したものは、on の時点ではまだ完了していない
        if d and 0 <= (on - d).days < days:
            done.append({"id": i["id"], "title": i["title"], "area": i.get("area"), "done_on": d.isoformat()})

    holds = []
    for i in items:
        if i.get("status") == "保留":
            d = _day(i.get("held_on") or i.get("updated"))
            holds.append({"id": i["id"], "title": i["title"], "hold_reason": i.get("hold_reason"),
                          "held_days": (on - d).days if d else None})

    soon = []
    for i in items:
        d = _day(i.get("start_on"))
        if i.get("status") in store.OPEN and d and 0 < (d - on).days <= SOON_DAYS:
            soon.append({"id": i["id"], "title": i["title"], "start_on": d.isoformat(), "days": (d - on).days})
    soon.sort(key=lambda x: x["days"])

    stale_goals = []
    for g in store.list_goals():
        d = _day(g.get("current_at"))
        # 今の値が無い・いつの値か分からないものは、日数を数えずに出す
        stale = None if _blank(g.get("current")) or not d else (on - d).days
        if stale is None or stale >= STALE_GOAL_DAYS:
            stale_goals.append({"id": g["id"], "title": g["title"], "current_at": g.get("current_at"),
                                "stale_days": stale})

    bn = store.get_state().get("bottleneck") or {}
    if bn.get("area"):
        set_on = _day(bn.get("set_on"))
        since = (on - set_on).days if set_on else None
        bottleneck = {"area": bn["area"], "reason": bn.get("reason"),
                      "set_on": set_on.isoformat() if set_on else None, "days_since": since,
                      "suggest_reset": since is None or since > RESET_DAYS}
    else:
        bottleneck = {"reason": "まだ決めていない", "suggest_reset": True}

    return {
        "done": done,
        "holds": holds,
        "stale_goals": stale_goals,
        "decisions_due": store.list_decisions(due_only=True, on=on),
        "bottleneck": bottleneck,
        "no_goal": [{"id": i["id"], "title": i["title"]} for i in items
                    if i.get("status") in store.OPEN and not i.get("goals")],
        "starting_soon": soon,
    }

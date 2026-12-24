"""毎朝の判定 — 判定のルール (考え方は docs/design.md)。

1. まだ始められないもの (start_on が先) → どこにも入れず「あとで」(not_yet)。締め切りが近くても必須にしない
2. 外の人と約束した締め切りが近いもの → 必須
3. 確かさが「仮」で手間が大きいもの → 本体でなく「先に測る」
4. ボトルネックの領域の外は下げる (締め切りがあるものは除く)
5. 残りは (value + urgency) ÷ 手間 (WSJF)
6. お金にならない価値は並べて見せるだけ。点数に足さない
7. 今はやらなくていいもの = 締め切りなし × (ボトルネック外 / 価値が小さい / 仮のまま / 目標に乗らない)
8. 必須は既定3つ

待ちのものは並べない。ただし start_on が来たもの (今日か過ぎた) は「<start_on> になったので再開」として、
未達と同じに判定する。待ちにした日 (waited_on、無ければ updated) が start_on より後なら、
その日を待っていたのではないので再開しない。状態は書き換えない (提案だけ。利用者が set_status で変える)

調整:
- 効くまでに時間がかかるもの (lead_time_days が60日以上、例: 新しいドメインは流入まで約3か月) は、
  早く仕込むほど得なので urgency +2
- 今あるもので代わりが効いているもの (substitute に書く) は急がなくていいので urgency −2
- ブランドを補強するもの (brand_fit) は点数 ×1.2。ブランド = state.yaml の brand に書いたブランド (set_brand で書く)
  お金にならない価値 (nonmonetary) は点数に足さないが、ブランドの柱に乗るかだけは利用者の判断で上げる
- 効くまで時間がかかるもの・ブランドを補強するものは、ボトルネック外でも下げず、
  数字が仮でも「先に測る」で止めない (仕込みとブランドは測ってから始めると遅れる)
"""
from datetime import date

from . import store

DEADLINE_DAYS = 7          # この日数以内の締め切りは必須に入れる
BIG_EFFORT_HOURS = 4       # 仮のまま、これ以上の手間を本体に使わない
LOW_VALUE = 3              # value がこれ以下なら「今はやらなくていい」の候補
OFF_BOTTLENECK = 0.5       # ボトルネック外の点数の掛け率
LONG_LEAD_DAYS = 60        # これ以上かかるものは早く仕込む
LEAD_BONUS = 2
SUBSTITUTE_PENALTY = 2
BRAND_BOOST = 1.2
EARLY_DAYS = 30            # 締め切りがこれより先で、手間から見て余裕があるものは「今は早い」
HOURS_PER_DAY = 2          # 余裕を見るときの、1日に割ける時間の目安
URGENT = 7                 # urgency がこれ以上 (遅らせると失うものが大きい) ならボトルネック外でも下げない


def adjustments(item):
    """urgency と点数の調整。(urgency の増減, 点数の掛け率, 理由のリスト)"""
    du, mul, why = 0, 1.0, []
    if (item.get("lead_time_days") or 0) >= LONG_LEAD_DAYS:
        du += LEAD_BONUS
        why.append(f"効くまで{item['lead_time_days']}日かかるので早く仕込む (urgency +{LEAD_BONUS})")
    if item.get("substitute"):
        du -= SUBSTITUTE_PENALTY
        why.append(f"今は「{item['substitute']}」で足りている (urgency −{SUBSTITUTE_PENALTY})")
    if item.get("brand_fit"):
        mul *= BRAND_BOOST
        why.append(f"ブランドを補強する (×{BRAND_BOOST})")
    return du, mul, why


def _days_to(d, on=None):
    return (date.fromisoformat(str(d)) - (on or date.today())).days if d else None


def exempt(item):
    """ボトルネックの減点と「先に測る」の対象から外すもの"""
    return ((item.get("lead_time_days") or 0) >= LONG_LEAD_DAYS or bool(item.get("brand_fit"))
            or (item.get("urgency") or 0) >= URGENT)


def too_early(item, on=None):
    """締め切りが先で、手間から見ても余裕がある → 今は早い。(余裕の日数) を返す"""
    days = _days_to(item.get("deadline"), on)
    if days is None or days <= EARLY_DAYS:
        return None
    need = (item.get("effort_hours") or 0) / HOURS_PER_DAY
    slack = days - need
    return int(slack) if slack > EARLY_DAYS else None


def resumes(item, on=None):
    """待ちのもので、start_on が来たもの (今日か過ぎた) → 待ちでも並べる。
    待ちにした日 (waited_on、無ければ updated) が start_on より後なら、その日を待っていたのではないので除く"""
    days = _days_to(item.get("start_on"), on)
    if item.get("status") != "待ち" or days is None or days > 0:
        return False
    since = item.get("waited_on") or item.get("updated")
    return not since or str(since) <= str(item["start_on"])


def score(item, bottleneck=None):
    v, u, e = item.get("value"), item.get("urgency") or 1, item.get("effort_hours")
    if v is None or e is None:
        return None
    du, mul, _ = adjustments(item)
    u = min(max(u + du, 1), 10)
    s = (v + u) / max(float(e), 0.5) * mul
    if bottleneck and item.get("area") != bottleneck and not item.get("deadline") and not exempt(item):
        s *= OFF_BOTTLENECK
    if not item.get("goals"):
        s *= 0.8
    return round(s, 2)


def _brief(i, **extra):
    out = {"id": i["id"], "title": i["title"], "area": i.get("area"), "status": i.get("status"),
           "next": i.get("next"), "confidence": i.get("confidence"),
           "money_direct": i.get("money_direct"), "nonmonetary": i.get("nonmonetary") or []}
    out.update({k: v for k, v in extra.items() if v is not None})
    return out


def today(n=3, on=None):
    """on: 判定する日 (date か YYYY-MM-DD)。省くと今日。シナリオの再現に使う"""
    if isinstance(on, str):
        on = date.fromisoformat(on)
    st = store.get_state()
    bn = (st.get("bottleneck") or {}).get("area")
    items = store.list_items()   # 未達 / 着手中 / 先に測る / 待ち。完了・やめた・保留は入らない
    must, measure, ranked, not_now, unscored, not_yet = [], [], [], [], [], []
    resumed = {}   # start_on が来た待ち。id → start_on

    for i in items:
        start = _days_to(i.get("start_on"), on)
        if start is not None and start > 0:
            # まだ手を付けられないものは、締め切りが近くても必須にしない
            why = f"{i['start_on']} から (あと {start} 日)"
            if i.get("deadline") and str(i["start_on"]) > str(i["deadline"]):
                why += f" / 締め切り ({i['deadline']}) より後から始まる"
            not_yet.append(_brief(i, why=why, start_on=i["start_on"]))
            continue
        if resumes(i, on):
            resumed[i["id"]] = i["start_on"]   # ここから先は未達と同じに見る
        waiting = i.get("status") == "待ち" and i["id"] not in resumed
        days = _days_to(i.get("deadline"), on)
        if days is not None and days <= DEADLINE_DAYS:
            when = f"締め切りを{-days}日過ぎている" if days < 0 else f"締め切りまで{days}日"
            wait = " (待ちになっているので、待っている相手を確かめる)" if waiting else ""
            must.append(_brief(i, why=f"{when} ({i['deadline']}){wait}", deadline=i["deadline"]))
            continue
        if waiting:
            continue
        if i.get("status") == "先に測る":
            measure.append(_brief(i, why="「先に測る」にしてある。次の一手で測ってから本体へ"))
            continue
        # 仕込みとブランドは、測るのを待つと遅れる。仮のままでも並べる
        # 外の人と約束した締め切りがあるものは、測ってからにはできない
        if (i.get("confidence") == "仮" and (i.get("effort_hours") or 0) >= BIG_EFFORT_HOURS
                and not exempt(i) and not i.get("deadline")):
            measure.append(_brief(i, why=f"数字が仮のまま手間が {i['effort_hours']}h。本体の前に測る (情報の価値)"))
            continue
        s = score(i, bn)
        if s is None:
            unscored.append(_brief(i, why="value か effort_hours が無く並べられない"))
            continue
        reasons = []
        if i.get("deadline"):
            slack = too_early(i, on)
            if slack is not None:
                not_now.append(_brief(i, score=s, why=f"締め切りは {i['deadline']}。手間から見て{slack}日の余裕があり、今は早い"))
                continue
            ranked.append((s, i, reasons))   # 締め切りが近づいてきたものは「やらなくていい」に入れない
            continue
        if bn and i.get("area") != bn and not exempt(i):
            reasons.append(f"ボトルネック ({bn}) の外")
        if i.get("confidence") == "仮" and not exempt(i):
            reasons.append("数字が仮のまま")
        if i.get("value") is not None and i["value"] <= LOW_VALUE:
            reasons.append(f"価値が小さい (value {i['value']})")
        if not i.get("goals"):
            reasons.append("どの目標にも乗っていない")
        ranked.append((s, i, reasons))

    ranked.sort(key=lambda x: -x[0])
    slots = max(n - len(must), 0)
    picked = []
    for s, i, reasons in ranked:
        if len(picked) < slots and not reasons:
            adj = adjustments(i)[2]
            picked.append(_brief(i, score=s, why=f"(value {i['value']} + urgency {i.get('urgency') or 1}) ÷ {i['effort_hours']}h"
                                 + (" / " + " / ".join(adj) if adj else "")))
        elif reasons:
            not_now.append(_brief(i, score=s, why=" / ".join(reasons + adjustments(i)[2])))
    # 枠が余っても「やらなくていい」ものでは埋めない。必須が少ない日はそのまま少なく出す
    rest = [_brief(i, score=s, why=" / ".join(adjustments(i)[2]) or None) for s, i, r in ranked
            if not r and all(p["id"] != i["id"] for p in picked)]
    for row in must + picked + measure + not_now + rest + unscored:
        if row["id"] in resumed:
            row["why"] = " / ".join([f"{resumed[row['id']]} になったので再開"] + ([row["why"]] if row.get("why") else []))
    not_yet.sort(key=lambda r: r["start_on"])

    return {
        "date": (on or date.today()).isoformat(),
        "bottleneck": st.get("bottleneck"),
        "brand": st.get("brand"),   # brand_fit を付けるときの基準。未設定なら None
        "must": must + picked,
        "measure_first": measure,
        "not_now": not_now,
        "later": rest,
        "unscored": unscored,
        "not_yet": not_yet,   # まだ始められないもの (start_on が先)
        "decisions_due": store.list_decisions(due_only=True, on=on),
        "on_hold": len(store.list_items(status="保留")),   # 中身と理由は list_holds で
        "note": "お金にならない価値は点数に足していない。必須を決める前に nonmonetary を見比べて利用者が判断する",
    }


def measure_first():
    return today(n=0)["measure_first"]

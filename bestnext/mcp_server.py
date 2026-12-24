#!/usr/bin/env python3
"""bestnext の MCP サーバー — Claude から台帳を読み書きする。

    claude mcp add bestnext -- python3 /path/to/bestnext/bestnext/mcp_server.py

データはコードと別の場所 (BESTNEXT_DATA、既定 $XDG_DATA_HOME/bestnext、無ければ ~/.local/share/bestnext)。
台帳のファイルを直接書かず、必ずこの道具を通す。書く前に検証し、書いたら commit する。
道具の説明文は Claude が読む唯一の仕様書なので、「何を守るか」を先に書く。
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.fastmcp import FastMCP
from bestnext import store, judge, report, review

mcp = FastMCP("bestnext")


def _ok(v):
    return json.dumps(v, ensure_ascii=False, indent=1, default=str)


def _run(fn, **kw):
    try:
        return _ok(fn(**{k: v for k, v in kw.items() if v is not None}))
    except store.StoreError as e:
        return f"入力エラー: {e}"


# ---------- 毎朝 ----------

@mcp.tool()
def today(n: int = 3) -> str:
    """今日の必須 (must、既定3つ)・先に測るもの・今はやらなくていいもの (理由つき)・
    結果を見る日が来た判断を返す。作業を始める前にまずこれを引く。

    判定は 締め切り7日以内 → 仮の数字で手間が大きいものは「先に測る」→
    ボトルネック外は下げる → (value + urgency) ÷ effort_hours の順。
    お金にならない価値 (nonmonetary) は点数に足していない。利用者に見せるときは
    must と not_now の両方を、理由ごと出す。not_now を省かない。
    完了・やめた・保留のものは出さない (on_hold は保留の件数だけ)。
    まだ始められないもの (start_on が先) は、締め切りが近くても必須にせず not_yet (あとで) に入る。
    待ちのものは出さないが、start_on が来たものは why の頭に「<start_on> になったので再開」と付けて並べる。
    状態は書き換えないので、利用者に確かめてから set_status で変える。
    brand は set_brand で書いたブランドの文 (書いていなければ null)。"""
    return _run(judge.today, n=n)


@mcp.tool()
def today_text(n: int = 3, date: str = None) -> str:
    """today と同じ判定を、毎朝読む文章 (Markdown) にして返す。
    利用者に見せるときはこれをそのまま使ってよい。not_now を省かない。

    節は 今日の必須 (次の一手つき)・先に測る・今はやらなくていい (理由つき)・
    あとで (始められる日から)・数字が足りず並べられない・結果を見る日が来た判断・保留の件数 の順。
    中身が空の節は出ない。
    お金にならない価値 (nonmonetary) がある項目は行末に [権威・学び] のように付く。
    date (YYYY-MM-DD) を省くと今日。"""
    try:
        return report.today_text(n=n, on=date)
    except store.StoreError as e:
        return f"入力エラー: {e}"


@mcp.tool()
def measure_first() -> str:
    """「先に測る」に回っているもの。数字が仮のまま本体に手間をかけないための一覧。"""
    return _run(judge.measure_first)


# ---------- やれること ----------

@mcp.tool()
def add_item(id: str, title: str, area: str, value: float = None, urgency: float = None,
             effort_hours: float = None, deadline: str = None, start_on: str = None, status: str = None,
             money_direct: float = None, money_linked: str = None,
             nonmonetary: list[str] = None, nonmonetary_signal: str = None,
             confidence: str = None, evidence: list[str] = None, lead_time: str = None,
             reversible: bool = None, goals: list[str] = None, next: str = None,
             brand_fit: bool = None, substitute: str = None, lead_time_days: float = None,
             tags: list[str] = None, note: str = None) -> str:
    """やれることを1件登録する。

    - id: 英小文字・数字・ハイフン (例 blog-own-domain)
    - area: 本 / サイト / プロダクト / 発信 / 仕事 / 道具・研究
    - value / urgency: 1〜10。ほかのやれることと比べた相対値 (WSJF)。urgency は「遅らせると失うもの」
    - effort_hours: 手間の時間。deadline は外の人と約束した期限だけ (自分の希望日は入れない)
    - start_on: この日より後でないと手を付けられないなら、その日 (YYYY-MM-DD)。
      例: 郵送が 12/30 に届くまで口座の設定ができない → start_on=2026-12-30、
      イベントの告知は発表の日から → start_on=発表の日。
      その日までは today の not_yet (あとで) に回り、締め切りが近くても必須にならない。その日が来たら自動で並ぶ。
      届くのを待っている (status=待ち) ものも、その日が来たら「再開」として並ぶ (状態は書き換えない)
    - confidence: 実測 / 一部実測 / 仮。evidence (数字・出どころ・日付) が無い「実測」は「仮」に落ちる
    - nonmonetary: 権威 / 学び / つながり / 選択肢 / 資産 から2個まで。nonmonetary_signal に
      3〜6か月後に確かめる先行指標を書く (書かないと警告)
    - goals: 目標の id。どの目標にも乗らないものは today で下がる
    - brand_fit: state.yaml の brand に書いたブランド (today の brand で読める) を補強するなら true (点数 ×1.2)
    - substitute: 今あるもので代わりが効いているなら、その名前 (urgency −2、急がなくていい)
    - lead_time_days: 効くまでの日数。60日以上なら早く仕込むので urgency +2 (例: 新しいドメインは約90日)
    - tags: プロダクト・サイト名など、横に束ねる印 (英小文字・ハイフン。例 csv-tool, blog)。list_items(tag=) で絞れる
    数字を推測で埋めない。分からない欄は空のまま、confidence は「仮」。"""
    return _run(store.add_item, id=id, title=title, area=area, value=value, urgency=urgency,
                effort_hours=effort_hours, deadline=deadline, start_on=start_on, status=status,
                money_direct=money_direct, money_linked=money_linked, nonmonetary=nonmonetary,
                nonmonetary_signal=nonmonetary_signal, confidence=confidence, evidence=evidence,
                lead_time=lead_time, reversible=reversible, goals=goals, next=next,
                brand_fit=brand_fit, substitute=substitute, lead_time_days=lead_time_days,
                tags=tags, note=note)


@mcp.tool()
def update_item(id: str, reason: str, title: str = None, area: str = None, value: float = None,
                urgency: float = None, effort_hours: float = None, deadline: str = None,
                start_on: str = None, status: str = None, money_direct: float = None,
                money_linked: str = None, nonmonetary: list[str] = None, nonmonetary_signal: str = None,
                confidence: str = None, evidence_add: list[str] = None, lead_time: str = None,
                reversible: bool = None, goals: list[str] = None, next: str = None,
                brand_fit: bool = None, substitute: str = None, lead_time_days: float = None,
                hold_reason: str = None, tags: list[str] = None) -> str:
    """やれることを更新する。reason (変えた理由) は必須で、経緯に1行残る。
    status: 未達 / 着手中 / 先に測る / 待ち / 保留 / 完了 / やめた。
    保留 = 登録はしておくが今はやりたくない。完了・やめた・保留は today に出ない。
    根拠は evidence_add で足す (消さない)。status=保留 にするときは hold_reason が必須。
    start_on (YYYY-MM-DD): この日より後でないと手を付けられないなら、その日。
    例: 郵送が届く日 (届くまで口座の設定ができない)・発表の日 (イベントの告知は発表の日から)。
    その日までは today の not_yet (あとで) に回る。空文字を渡すと外れる。
    待ちのものに status=待ち を渡し直すと、待ちにした日 (waited_on) が今日になる (set_status と同じ)。"""
    return _run(store.update_item, id=id, reason=reason, title=title, area=area, value=value,
                urgency=urgency, effort_hours=effort_hours, deadline=deadline, start_on=start_on,
                status=status, money_direct=money_direct, money_linked=money_linked, nonmonetary=nonmonetary,
                nonmonetary_signal=nonmonetary_signal, confidence=confidence,
                evidence_add=evidence_add, lead_time=lead_time, reversible=reversible,
                goals=goals, next=next, brand_fit=brand_fit, substitute=substitute,
                lead_time_days=lead_time_days, hold_reason=hold_reason, tags=tags)


@mcp.tool()
def list_items(area: str = None, status: str = None, confidence: str = None,
               include_closed: bool = False, tag: str = None, q: str = None) -> str:
    """やれることの一覧。各件に status (未達 / 着手中 / 先に測る / 待ち / 保留 / 完了 / やめた) が付き、
    保留のものには hold_reason (保留の理由) が付く。既定は 完了・やめた・保留 を除く
    (保留も見るなら status=保留 か include_closed=true、保留だけ理由つきで見るなら list_holds)。
    tag でタグ (例 csv-tool) に絞り、q で語 (空白区切りは全部含む) に絞る。q は id・title・next・tags を見る。
    「CSV まとめ関連のタスク」と聞かれたら tag=csv-tool、無ければ q=CSV で探す。
    戦略を相談されたらまずこれを読む。"""
    return _run(store.list_items, area=area, status=status, confidence=confidence,
                include_closed=include_closed, tag=tag, q=q)


@mcp.tool()
def list_tags() -> str:
    """使われているタグと件数。どのタグで絞れるかを見るときに使う。"""
    return _run(store.list_tags)


@mcp.tool()
def set_status(id: str, status: str, reason: str) -> str:
    """進み具合を変える。status: 未達 / 着手中 / 先に測る / 待ち / 保留 / 完了 / やめた。
    reason は必須で経緯に残る。完了・やめた・保留にしたものは today の必須に選ばれない。
    保留にするときの reason は「今はやりたくない理由」として hold_reason に入り、
    list_items / list_holds で読める。保留を抜けると hold_reason は消える (経緯には残る)。
    完了・保留・待ちにした日は done_on・held_on・waited_on に残る (抜けると消える)。
    start_on が来て「<start_on> になったので再開」と並んだものが、まだ待ちなら (例: 郵送がまだ届かない)、
    待ちのまま status=待ち を渡し直す。waited_on が今日になり、start_on より後の日なら再開の提案が止まる。
    start_on の当日に止めるなら、update_item で start_on を次の日付にする (空文字で外す)。
    利用者が「終わった」「手を付けた」「いったん置いておく」と言ったらこれを使う。"""
    return _run(store.set_status, id=id, status=status, reason=reason)


@mcp.tool()
def delete_item(id: str, reason: str) -> str:
    """やれることを台帳から消す。git の履歴には残る。reason は必須。
    間違えて登録した・重複したものに使う。やらないと決めた判断を残したいときは
    消さずに set_status(status=やめた) を使う。判断の記録が参照しているものは消せない。"""
    return _run(store.delete_item, id=id, reason=reason)


@mcp.tool()
def list_holds() -> str:
    """保留のもの (登録はしたが今はやりたくないもの) と、その理由・いつから保留か。
    週の見直しで、保留のままでいいか・戻すかを利用者と確かめるときに使う。"""
    return _run(store.list_holds)


@mcp.tool()
def get_item(id: str) -> str:
    """1件の全項目と経緯 (いつ・なぜ変えたか)。"""
    return _run(store.get_item, id=id)


# ---------- 目標 ----------

@mcp.tool()
def set_goal(id: str, title: str, kind: str, metric: str, target: str = None,
             deadline: str = None, current: str = None, current_at: str = None,
             milestones: list[str] = None, source: str = None, note: str = None) -> str:
    """目標を登録する。kind: お金 / 影響力 / アクセス / 資産。
    metric は「何をどう数えるか」を定義ごと書く (例: 読んだ人 = GA4 engaged sessions、
    Singapore 除外、1日平均)。定義はあとから変えられない。今の値が取れないなら空にして、
    その目標はまず「先に測る」。"""
    return _run(store.set_goal, id=id, title=title, kind=kind, metric=metric, target=target,
                deadline=deadline, current=current, current_at=current_at,
                milestones=milestones, source=source, note=note)


@mcp.tool()
def update_goal(id: str, reason: str, title: str = None, target: str = None,
                deadline: str = None, current: str = None, current_at: str = None,
                milestones: list[str] = None, source: str = None) -> str:
    """目標の今の値・目標値などを更新する。reason は必須。metric (定義) は変えられない。
    今の値を入れるときは current_at (いつの値か) も入れる。"""
    return _run(store.update_goal, id=id, reason=reason, title=title, target=target,
                deadline=deadline, current=current, current_at=current_at,
                milestones=milestones, source=source)


@mcp.tool()
def list_goals() -> str:
    """目標の一覧。今の値がいつのものか (stale_days) と、紐づくやれることを返す。
    stale_days が大きい目標は、比べる前に今の値を取り直す。"""
    return _run(store.list_goals)


# ---------- ボトルネック・ブランド・判断 ----------

@mcp.tool()
def set_bottleneck(area: str, reason: str) -> str:
    """今週いちばん詰まっている領域を決める (週1、制約理論)。today はこの領域の外を下げる。"""
    return _run(store.set_bottleneck, area=area, reason=reason)


@mcp.tool()
def set_brand(text: str, reason: str) -> str:
    """ブランドの文を決める (state.yaml の brand)。add_item / update_item の brand_fit (点数 ×1.2) は、
    このブランドを補強するかで付ける。today の brand で読める。
    text・reason は必須 (空・空白だけは入力エラー)。text の前後の空白は落とす。
    ブランドを外す道具は無い。外すときは state.yaml の brand の行を手で消す。"""
    return _run(store.set_brand, text=text, reason=reason)


@mcp.tool()
def log_decision(decision: str, prediction: str, check_on: str, item: str = None,
                 why: str = None) -> str:
    """判断と予想を記録する。prediction は後で当たり外れを言える形で書く
    (例:「4記事に導線を入れたら、30日で Amazon クリック率が2%→4%」)。
    check_on は結果を見る日。結果の良し悪しでなく、予想と比べて判断を評価するため。"""
    return _run(store.log_decision, decision=decision, prediction=prediction,
                check_on=check_on, item=item, why=why)


@mcp.tool()
def record_outcome(id: str, outcome: str, matched: str) -> str:
    """判断の結果を記録する。matched: 当たり / 外れ / 一部。"""
    return _run(store.record_outcome, id=id, outcome=outcome, matched=matched)


@mcp.tool()
def list_decisions(due_only: bool = False) -> str:
    """判断の記録。due_only=true なら、結果を見る日が来てまだ記録していないものだけ。"""
    return _run(store.list_decisions, due_only=due_only)


# ---------- 週の見直し ----------

@mcp.tool()
def weekly_review(date: str = None, days: int = 7) -> str:
    """週1で利用者と見直すときに使う。保留のままでいいか・ボトルネックを決め直すかを一緒に確かめる。
    この道具は台帳を書き換えない。保留やボトルネックを変えるのは利用者が決めてから
    (set_status / set_bottleneck)。date は見直す日 (YYYY-MM-DD、省くと今日)。
    - done: この days 日 (date を含めて遡る) で完了したもの
    - holds: 保留のものと、その理由・保留にしてからの日数 (held_days)
    - stale_goals: 今の値が14日以上前か、今の値・日付の無い目標。比べる前に取り直す
    - decisions_due: 結果を見る日が来て、まだ結果を記録していない判断
    - bottleneck: 今のボトルネックと決めてからの日数。7日を超えたか未設定なら suggest_reset=true
    - no_goal: やる予定 (未達・着手中・先に測る・待ち) なのに、どの目標にも乗っていないもの
    - starting_soon: 始められる日 (start_on) が7日以内に来るもの (days はあと何日)"""
    return _run(review.weekly_review, on=date, days=days)


# ---------- 日報 ----------

@mcp.tool()
def ingest_daily_log(date: str) -> str:
    """日報 (BESTNEXT_DAILY_DIR/<date>.md) と今の台帳を並べて返す。
    BESTNEXT_DAILY_DIR (日報の置き場所) が設定されていなければ入力エラー。
    この道具は台帳を書き換えない。読んだ側 (Claude) が「進んだこと・新しい候補・数字の変化」を
    更新の案にして利用者に見せ、確認が取れたものだけ add_item / update_item で書く。"""
    d = store.env_path("BESTNEXT_DAILY_DIR")
    if d is None:
        return "入力エラー: BESTNEXT_DAILY_DIR (日報の置き場所) が設定されていません"
    p = d / f"{date}.md"
    if not p.exists():
        return f"入力エラー: 日報 {p} がありません"
    items = [{"id": i["id"], "title": i["title"], "status": i.get("status"), "next": i.get("next")}
             for i in store.list_items()]
    return _ok({"date": date, "daily_log": p.read_text(), "items": items})


if __name__ == "__main__":
    mcp.run()

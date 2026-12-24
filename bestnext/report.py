"""毎朝の文章 — judge.today() の結果を、人が読む Markdown にする。

判定はしない (judge のまま)。並べ方と言い方だけを決める。
中身が空の節は出さない。「今日の必須」だけは空でも「今日の必須はありません」と出す。
お金にならない価値 (nonmonetary) がある項目は、必須と「今はやらなくていい」の行末に [権威・学び] と付ける。
「次の候補 (必須の枠の外)」(later) は点数つきで、judge の順 (点数の高い順) に LATER_ROWS 件まで。残りは「ほか N 件」の1行。
"""
from datetime import date

from . import judge, store

LATER_ROWS = 5   # 「次の候補」に出す数。6件目からは「ほか N 件」の1行にまとめる


def _line(i, tag=False, score=False):
    out = i["title"] + (f" (点数 {i['score']:g})" if score else "") + (f" — {i['why']}" if i.get("why") else "")
    nm = i.get("nonmonetary") or []
    return out + (f" [{'・'.join(nm)}]" if tag and nm else "")


def render(t):
    """judge.today() の結果 (dict) を文章にする"""
    bn = t.get("bottleneck") or {}
    head = [f"# 今日の必須 ({t['date']})"]
    if bn.get("area"):
        head.append(f"ボトルネック: {bn['area']}" + (f" ({bn['reason']})" if bn.get("reason") else ""))
    blocks = [head]

    must = ["## 今日の必須"]
    for k, i in enumerate(t["must"], 1):
        must.append(f"{k}. {_line(i, tag=True)}")
        if i.get("next"):
            must.append(f"   次: {i['next']}")
    if not t["must"]:
        must.append("今日の必須はありません")
    blocks.append(must)

    more = len(t["later"]) - LATER_ROWS
    later = [f"- {_line(i, score=True)}" for i in t["later"][:LATER_ROWS]] + ([f"- ほか {more} 件"] if more > 0 else [])
    for title, lines in [("先に測る", [f"- {_line(i)}" for i in t["measure_first"]]),
                         ("次の候補 (必須の枠の外)", later),
                         ("今はやらなくていい", [f"- {_line(i, tag=True)}" for i in t["not_now"]]),
                         ("あとで (始められる日から)", [f"- {_line(i)}" for i in t["not_yet"]]),
                         ("数字が足りず並べられない", [f"- {_line(i)}" for i in t["unscored"]])]:
        if lines:
            blocks.append([f"## {title}"] + lines)

    if t["decisions_due"]:
        blocks.append(["## 結果を見る日が来た判断"]
                      + [f"- {d['decision']} ({d['check_on']}) 予想: {d['prediction']}" for d in t["decisions_due"]])

    if t["on_hold"]:
        blocks.append([f"保留 {t['on_hold']}件 (list_holds で理由を見る)"])
    return "\n\n".join("\n".join(b) for b in blocks)


def today(n=3, on=None):
    """judge.today() の結果 (dict)。on: 判定する日 (date か YYYY-MM-DD)。省くと今日。
    台帳の置き場所 (BESTNEXT_DATA) が無いときは StoreError (空の台帳と見分けるため)"""
    if not store.DATA.is_dir():
        raise store.StoreError(f"台帳 {store.DATA} がありません")
    if isinstance(on, str):
        try:
            on = date.fromisoformat(on)
        except ValueError:
            raise store.StoreError(f"日付は YYYY-MM-DD: {on!r}")
    return judge.today(n=n, on=on)


def today_text(n=3, on=None):
    """today() を文章にしたもの。エラーは today() と同じ"""
    return render(today(n=n, on=on))

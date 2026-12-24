"""毎朝の文章 — judge.today() の結果を、人が読む Markdown にする。

判定はしない (judge のまま)。並べ方と言い方だけを決める。
中身が空の節は出さない。「今日の必須」だけは空でも「今日の必須はありません」と出す。
お金にならない価値 (nonmonetary) がある項目は、必須と「今はやらなくていい」の行末に [権威・学び] と付ける。
"""
from datetime import date

from . import judge, store


def _line(i, tag=False):
    out = i["title"] + (f" — {i['why']}" if i.get("why") else "")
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

    for title, rows, tag in [("先に測る", t["measure_first"], False),
                             ("今はやらなくていい", t["not_now"], True),
                             ("あとで (始められる日から)", t["not_yet"], False),
                             ("数字が足りず並べられない", t["unscored"], False)]:
        if rows:
            blocks.append([f"## {title}"] + [f"- {_line(i, tag)}" for i in rows])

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

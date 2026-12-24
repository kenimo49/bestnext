"""シナリオで判定を確かめる — 「この台帳とこの日付なら、today はこう出るはず」。

シナリオはコードと別の場所 (BESTNEXT_SCENARIOS、既定 <データの置き場所 BESTNEXT_DATA>/scenarios) に置く。
利用者の実際の判断から作るのでプライベートの情報が入りうる (公開する repo に置かない) のと、
実装する AI がテストに合わせて判定を直せないようにするため。

    python3 -m bestnext.scenarios            # 当たり・外れの数と、外れたシナリオの名前だけ出す
    python3 -m bestnext.scenarios --verbose  # 外れた理由も出す (手元で直すとき。loop の verify では使わない)

シナリオの形 (YAML、1ファイル1本):

    name: 締め切りが近いものは必須の先頭
    date: 2026-12-24               # 判定する日 (YAML は on を true と読むので date)
    bottleneck: サイト              # 省略可
    goals: [{id: g-money, title: 月100万, kind: お金, metric: 手取り/月}]
    items:
      - {id: client-delivery, title: 受託の納品, area: 仕事, value: 9, urgency: 10, effort_hours: 40,
         deadline: 2026-12-30, goals: [g-money]}
      # waited_on: 待ちにした日 (status: 待ち のとき。省くと date)。start_on より後なら、start_on が来ても再開しない
      - {id: bank-setup, title: 口座の設定, area: 仕事, value: 6, effort_hours: 1, status: 待ち,
         start_on: 2026-12-24, waited_on: 2026-12-20, goals: [g-money]}
    expect:
      must_first: client-delivery     # 必須の先頭
      must: [id, ...]                # 必須に入る
      not_must: [id, ...]            # 必須に入らない
      not_now: {id: "理由に含まれる語", ...}
      measure_first: [id, ...]
      hidden: [id, ...]              # どこにも出ない (完了・保留・やめた。「あとで」に出たものは出ている)
      on_hold: 1                     # 保留の件数

台帳に書く日 (created・updated・経緯・waited_on など) は、実際の今日でなく date にそろえる。
流す日が変わっても結果は同じ。
"""
import argparse, sys, tempfile
from pathlib import Path

import yaml

from bestnext import store

DEFAULT_DIR = store.env_path("BESTNEXT_SCENARIOS") or store.DATA / "scenarios"


def _ids(rows):
    return [r["id"] for r in rows]


def run_one(sc):
    """1本流して、外れた理由のリストを返す (空なら当たり)。台帳は一時ディレクトリに作る。
    台帳に書く日は date にそろえる (待ちにした日 waited_on を判定が読むので、流す日で結果を変えない)"""
    from bestnext import judge
    saved = (store.DATA, store.AUTOCOMMIT, store.AUTOPUSH, store.today_str)
    with tempfile.TemporaryDirectory() as d:
        store.DATA, store.AUTOCOMMIT, store.AUTOPUSH = Path(d), False, False
        try:
            day = str(sc["date"])
            clock = [day]
            store.today_str = lambda: clock[0]
            for g in sc.get("goals") or []:
                g = dict(g)
                store.set_goal(g.pop("id"), **g)
            for it in sc.get("items") or []:
                it = dict(it)
                iid = it.pop("id")
                status, hold = it.pop("status", None), it.pop("hold_reason", None)
                waited = store._date(it.pop("waited_on", None), "waited_on")
                store.add_item(iid, **it)
                if status and status != "未達":
                    if status == "待ち" and waited:
                        clock[0] = waited   # この日に待ちにしたことにする
                    store.set_status(iid, status, hold or "シナリオ")
                    clock[0] = day
            if sc.get("bottleneck"):
                store.set_bottleneck(sc["bottleneck"], "シナリオ")
            t = judge.today(n=sc.get("n", 3), on=day)
        except store.StoreError as e:
            return [f"台帳を作れない: {e}"]
        finally:
            store.DATA, store.AUTOCOMMIT, store.AUTOPUSH, store.today_str = saved

    ex, bad = sc.get("expect") or {}, []
    must, nn, mf = _ids(t["must"]), {r["id"]: r.get("why", "") for r in t["not_now"]}, _ids(t["measure_first"])
    seen = set(must) | set(nn) | set(mf) | set(_ids(t["later"])) | set(_ids(t["unscored"])) | set(_ids(t["not_yet"]))
    if "must_first" in ex and (not must or must[0] != ex["must_first"]):
        bad.append(f"必須の先頭が {ex['must_first']} でない (実際: {must[:1]})")
    for i in ex.get("must", []):
        if i not in must:
            bad.append(f"{i} が必須に入っていない")
    for i in ex.get("not_must", []):
        if i in must:
            bad.append(f"{i} が必須に入っている")
    for i, word in (ex.get("not_now") or {}).items():
        if i not in nn:
            bad.append(f"{i} が「今はやらなくていい」に無い")
        elif word and word not in nn[i]:
            bad.append(f"{i} の理由に「{word}」が無い (実際: {nn[i]})")
    for i in ex.get("measure_first", []):
        if i not in mf:
            bad.append(f"{i} が「先に測る」に無い")
    for i in ex.get("hidden", []):
        if i in seen:
            bad.append(f"{i} が today に出ている")
    if "on_hold" in ex and t["on_hold"] != ex["on_hold"]:
        bad.append(f"保留の件数が {ex['on_hold']} でない (実際: {t['on_hold']})")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_DIR))
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)
    d = Path(a.dir).expanduser()
    files = sorted(d.glob("*.yaml")) if d.exists() else []
    if not files:
        print(f"シナリオが無い: {d}", file=sys.stderr)
        return 2
    failed = []
    for f in files:
        sc = yaml.safe_load(f.read_text())
        bad = run_one(sc)
        if bad:
            failed.append((f.stem, bad))
    print(f"シナリオ {len(files) - len(failed)}/{len(files)} 当たり")
    for name, bad in failed:
        print(f"  外れ: {name}")
        if a.verbose:
            for b in bad:
                print(f"    - {b}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

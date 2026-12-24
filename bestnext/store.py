"""bestnext の台帳ストア — 読む・検証する・書く・commit する。

データはコードと別の場所 (BESTNEXT_DATA) に置く。
アプリ側にはデータを1行も持たない。公開してもよい作りにするため。

    BESTNEXT_DATA=/path/to/data      データの置き場所 (既定 $XDG_DATA_HOME/bestnext、無ければ ~/.local/share/bestnext)
    BESTNEXT_AUTOCOMMIT=0            書いても commit しない (テスト用)
    BESTNEXT_AUTOPUSH=1              commit のあと push する (既定は push しない)

置き場所の環境変数は、空・空白だけなら設定が無いのと同じに扱い、~ は展開する。

置き方:
    items/<id>.md      やれること 1件1ファイル (YAML frontmatter + 経緯)
    goals/<id>.md      目標 1件1ファイル
    decisions.jsonl    判断と予想、あとで結果を突き合わせる
    state.yaml         今週のボトルネックの領域・ブランドの文など
"""
import json, os, re, subprocess
from datetime import date, datetime
from pathlib import Path

import yaml


def env_path(name):
    """環境変数に書いた置き場所。空・空白だけなら None (設定が無いのと同じ)。~ は展開する"""
    v = (os.environ.get(name) or "").strip()
    return Path(v).expanduser() if v else None


def _default_data():
    # XDG の決まりどおり、XDG_DATA_HOME が無い・相対パスなら ~/.local/share
    xdg = env_path("XDG_DATA_HOME")
    return (xdg if xdg and xdg.is_absolute() else Path.home() / ".local" / "share") / "bestnext"


DATA = env_path("BESTNEXT_DATA") or _default_data()
AUTOCOMMIT = os.environ.get("BESTNEXT_AUTOCOMMIT", "1") != "0"
AUTOPUSH = os.environ.get("BESTNEXT_AUTOPUSH", "0") == "1"

AREAS = ["本", "サイト", "プロダクト", "発信", "仕事", "道具・研究"]
# 進み具合: 未達 / 着手中 / 完了。保留 = 登録はしておくが今はやりたくない (today に出さない)
STATUSES = ["未達", "着手中", "先に測る", "待ち", "保留", "完了", "やめた"]
OPEN = {"未達", "着手中", "先に測る", "待ち"}       # today が見るもの
CLOSED = {"完了", "やめた"}
# 前の名前で渡されたら読み替える
STATUS_ALIASES = {"候補": "未達", "進行中": "着手中", "終わり": "完了"}
CONFIDENCE = ["実測", "一部実測", "仮"]
NONMONETARY = ["権威", "学び", "つながり", "選択肢", "資産"]
GOAL_KINDS = ["お金", "影響力", "アクセス", "資産"]
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


class StoreError(ValueError):
    pass


def today_str():
    return date.today().isoformat()


# ---------- git ----------

def _git(*args):
    return subprocess.run(["git", "-C", str(DATA), *args], capture_output=True, text=True)


def commit(paths, message):
    """書いたファイルを commit (と push) する。失敗しても書き込みは成功しているので例外にしない。"""
    if not AUTOCOMMIT:
        return {"committed": False, "reason": "BESTNEXT_AUTOCOMMIT=0"}
    for p in paths:
        rel = str(Path(p).resolve().relative_to(DATA.resolve()))
        a = _git("add", "--", rel)
        if a.returncode != 0:
            return {"committed": False, "reason": f"git add {rel}: {a.stderr.strip()}"}
    rels = [str(Path(p).resolve().relative_to(DATA.resolve())) for p in paths]
    if not _git("diff", "--cached", "--quiet", "--", *rels).returncode:
        return {"committed": False, "reason": "差分なし"}
    c = _git("commit", "-m", message, "--", *rels)
    if c.returncode != 0:
        return {"committed": False, "reason": c.stderr.strip() or c.stdout.strip()}
    out = {"committed": True, "rev": _git("rev-parse", "--short", "HEAD").stdout.strip(), "message": message}
    if AUTOPUSH:
        p = _git("push", "-q")
        out["pushed"] = p.returncode == 0
        if p.returncode != 0:
            out["push_error"] = p.stderr.strip()[:200]
    return out


# ---------- ファイル ----------

def _split(text):
    if not text.startswith("---\n"):
        raise StoreError("frontmatter がありません")
    _, fm, body = text.split("---\n", 2)
    meta = yaml.safe_load(fm) or {}
    # YAML は YYYY-MM-DD を date 型で読む。比較と出力のために文字列へそろえる
    return {k: (v.isoformat() if isinstance(v, date) else v) for k, v in meta.items()}, body


def _dump(meta, body):
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, default_flow_style=None)
    return f"---\n{fm}---\n{body}"


def _path(kind, id):
    if not ID_RE.match(id or ""):
        raise StoreError(f"id は英小文字・数字・ハイフン (2〜61字): {id!r}")
    return DATA / kind / f"{id}.md"


def _read(kind, id):
    p = _path(kind, id)
    if not p.exists():
        raise StoreError(f"{kind}/{id} がありません")
    meta, body = _split(p.read_text())
    meta["id"] = id
    return meta, body, p


def _all(kind):
    d = DATA / kind
    out = []
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        meta, _ = _split(p.read_text())
        meta["id"] = p.stem
        if "status" in meta:   # 前の名前のまま残っているファイルも今の名前で読む
            meta["status"] = STATUS_ALIASES.get(meta["status"], meta["status"])
        out.append(meta)
    return out


def _same(a, b):
    empty = (None, "", [])
    return (a in empty and b in empty) or a == b


def _append_history(body, line):
    if "## 経緯" not in body:
        body = body.rstrip() + "\n\n## 経緯\n"
    return body.rstrip() + f"\n- {today_str()} {line}\n"


# ---------- 検証 ----------

def _date(v, field):
    if v in (None, ""):
        return None
    if isinstance(v, date):
        return v.isoformat()
    try:
        return date.fromisoformat(str(v)).isoformat()
    except ValueError:
        raise StoreError(f"{field} は YYYY-MM-DD: {v!r}")


def _num(v, field, lo=None, hi=None):
    if v in (None, ""):
        return None
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise StoreError(f"{field} は数値: {v!r}")
    if (lo is not None and n < lo) or (hi is not None and n > hi):
        raise StoreError(f"{field} は {lo}〜{hi}: {v!r}")
    return int(n) if n == int(n) else n


def validate_item(m):
    """書く前の検証。直せるものは直して warnings に入れ、直せないものは StoreError。"""
    warnings = []
    if not (m.get("title") or "").strip():
        raise StoreError("title は必須")
    if m.get("area") not in AREAS:
        raise StoreError(f"area は {AREAS} のどれか: {m.get('area')!r}")
    m.setdefault("status", "未達")
    m["status"] = STATUS_ALIASES.get(m["status"], m["status"])
    if m["status"] not in STATUSES:
        raise StoreError(f"status は {STATUSES} のどれか")
    if m["status"] == "保留":
        if not (m.get("hold_reason") or "").strip():
            raise StoreError("保留にするときは hold_reason (今はやりたくない理由) が必須")
    else:
        m.pop("hold_reason", None)   # 保留を抜けたら消す (経緯には残る)
    m.setdefault("confidence", "仮")
    if m["confidence"] not in CONFIDENCE:
        raise StoreError(f"confidence は {CONFIDENCE} のどれか")
    ev = m.get("evidence") or []
    if isinstance(ev, str):
        ev = [ev]
    m["evidence"] = ev
    if m["confidence"] in ("実測", "一部実測") and not ev:
        m["confidence"] = "仮"
        warnings.append("根拠 (evidence) が無いので confidence を「仮」に落とした")
    nm = m.get("nonmonetary") or []
    if isinstance(nm, str):
        nm = [nm]
    bad = [x for x in nm if x not in NONMONETARY]
    if bad:
        raise StoreError(f"nonmonetary は {NONMONETARY} から: {bad}")
    if len(nm) > 2:
        raise StoreError("nonmonetary は1件につき2個まで (全部に付く案件は疑う)")
    m["nonmonetary"] = nm
    if nm and m["confidence"] == "仮" and not m.get("nonmonetary_signal"):
        warnings.append("お金にならない価値に、先に動く指標 (nonmonetary_signal) が書かれていない。3〜6か月後に確かめる指標を書く")
    m["value"] = _num(m.get("value"), "value", 1, 10)
    m["urgency"] = _num(m.get("urgency"), "urgency", 1, 10)
    m["effort_hours"] = _num(m.get("effort_hours"), "effort_hours", 0)
    m["money_direct"] = _num(m.get("money_direct"), "money_direct", 0)
    m["deadline"] = _date(m.get("deadline"), "deadline")
    m["start_on"] = _date(m.get("start_on"), "start_on")
    m["lead_time_days"] = _num(m.get("lead_time_days"), "lead_time_days", 0)
    if m.get("brand_fit") not in (None, True, False):
        raise StoreError("brand_fit は true / false")
    if m["value"] is None:
        warnings.append("value (1〜10、ほかのやれることと比べた価値) が無いので today で並べられない")
    if m["effort_hours"] is None:
        warnings.append("effort_hours が無いので手間で割れない")
    tags = m.get("tags") or []
    tags = [tags] if isinstance(tags, str) else list(tags)
    bad = [t for t in tags if not ID_RE.match(str(t))]
    if bad:
        raise StoreError(f"tags は英小文字・数字・ハイフン (例 csv-tool): {bad}")
    m["tags"] = sorted(set(tags))
    goals = m.get("goals") or []
    m["goals"] = [goals] if isinstance(goals, str) else goals
    known = {g["id"] for g in _all("goals")}
    unknown = [g for g in m["goals"] if g not in known]
    if unknown:
        raise StoreError(f"goals に無い目標: {unknown}")
    if not m["goals"]:
        warnings.append("どの目標にも乗っていない (today で下がる)")
    return warnings


ITEM_KEYS = ["title", "area", "status", "value", "urgency", "effort_hours", "deadline", "start_on",
             "tags", "hold_reason", "held_on", "done_on", "waited_on", "brand_fit", "substitute", "lead_time_days",
             "money_direct", "money_linked", "nonmonetary", "nonmonetary_signal",
             "confidence", "evidence", "lead_time", "reversible", "goals", "next",
             "created", "updated"]
# その状態にした日。updated は何を直しても今日になるので、別に持つ
# (完了・保留は週の見直しで、待ちは start_on が来たものを再開するかで使う)
SINCE_KEYS = {"完了": "done_on", "保留": "held_on", "待ち": "waited_on"}


def _mark_since(before, m):
    """状態に変わったら今日を記録する。その状態のまま直しても変えず、抜けたら消す。"""
    was = STATUS_ALIASES.get(before.get("status"), before.get("status"))
    for status, key in SINCE_KEYS.items():
        if m.get("status") != status:
            m.pop(key, None)
        elif was != status:
            m[key] = today_str()
        elif not m.get(key):
            # 日付を持つ前からこの状態のものは updated で代えてきた。直しても日をずらさない
            m[key] = before.get("updated")


def _ordered(m, keys):
    return {k: m[k] for k in keys if k in m and m[k] not in (None, "", [])} | \
           {k: v for k, v in m.items() if k not in keys and k != "id" and v not in (None, "", [])}


# ---------- やれること ----------

def add_item(id, **fields):
    p = _path("items", id)
    if p.exists():
        raise StoreError(f"items/{id} はもうあります。update_item を使う")
    note = fields.pop("note", None)
    m = dict(fields)
    warnings = validate_item(m)
    _mark_since({}, m)
    m["created"] = m["updated"] = today_str()
    body = f"\n{note.strip()}\n" if note else "\n"
    body = _append_history(body, "登録")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_dump(_ordered(m, ITEM_KEYS), body))
    return {"item": get_item(id)["item"], "warnings": warnings, "git": commit([p], f"item: {id} を登録")}


def update_item(id, reason, **fields):
    if not (reason or "").strip():
        raise StoreError("reason (変えた理由) は必須")
    meta, body, p = _read("items", id)
    before = dict(meta)
    for k, v in fields.items():
        if v is None:
            continue
        if k == "evidence_add":
            meta["evidence"] = (meta.get("evidence") or []) + ([v] if isinstance(v, str) else list(v))
        else:
            meta[k] = v
    warnings = validate_item(meta)
    # done_on / held_on / waited_on は status に付いて動くので、それだけでは変更に数えない
    changed = [k for k in ITEM_KEYS if k not in ("created", "updated", *SINCE_KEYS.values())
               and not _same(before.get(k), meta.get(k))]
    # 待ちのものに待ちを渡し直したら (例: まだ届いていない)、待ちにした日を今日にする
    rewait = fields.get("status") is not None and before.get("status") == meta["status"] == "待ち"
    if rewait:
        changed.append("waited_on")
    if not changed:
        return {"item": meta, "warnings": warnings, "git": {"committed": False, "reason": "変更なし"}}
    _mark_since(before, meta)
    if rewait:
        meta["waited_on"] = today_str()
    meta["updated"] = today_str()
    body = _append_history(body, f"{', '.join(changed)} を変更: {reason.strip()}")
    p.write_text(_dump(_ordered(meta, ITEM_KEYS), body))
    return {"item": get_item(id)["item"], "changed": changed, "warnings": warnings,
            "git": commit([p], f"item: {id} {', '.join(changed)} ({reason.strip()[:40]})")}


def set_status(id, status, reason):
    """進み具合だけを変える近道。完了・やめた・保留は today に出なくなる。
    保留にするときは reason がそのまま hold_reason (保留の理由) になる。
    完了・保留・待ちにした日は done_on・held_on・waited_on に残り、その状態を抜けると消える。
    待ちのものに待ちを渡し直すと、waited_on は今日になる。"""
    extra = {"hold_reason": reason} if status == "保留" else {}
    return update_item(id, reason=reason, status=status, **extra)


def delete_item(id, reason):
    """台帳から消す。git の履歴には残る (消した理由を commit に書く)。
    やめた判断を残したいときは status=やめた を使う。"""
    if not (reason or "").strip():
        raise StoreError("reason (消す理由) は必須")
    meta, _, p = _read("items", id)
    used = [d["id"] for d in _decisions() if d.get("item") == id]
    if used:
        raise StoreError(f"判断の記録 {used} が参照している。消さずに status=やめた にする")
    p.unlink()
    if AUTOCOMMIT:
        _git("rm", "-q", "--cached", "--", str(p.resolve().relative_to(DATA.resolve())))
    return {"deleted": id, "title": meta.get("title"),
            "git": commit_removed(p, f"item: {id} を削除 ({reason.strip()[:40]})")}


def commit_removed(p, message):
    if not AUTOCOMMIT:
        return {"committed": False, "reason": "BESTNEXT_AUTOCOMMIT=0"}
    rel = str(p.resolve().relative_to(DATA.resolve()))
    c = _git("commit", "-m", message, "--", rel)
    if c.returncode != 0:
        return {"committed": False, "reason": c.stderr.strip() or c.stdout.strip()}
    out = {"committed": True, "rev": _git("rev-parse", "--short", "HEAD").stdout.strip(), "message": message}
    if AUTOPUSH:
        r = _git("push", "-q")
        out["pushed"] = r.returncode == 0
    return out


def get_item(id):
    meta, body, _ = _read("items", id)
    return {"item": meta, "body": body.strip()}


def list_tags():
    """使われているタグと件数 (完了・やめたも含む)"""
    c = {}
    for m in _all("items"):
        for t in m.get("tags") or []:
            c[t] = c.get(t, 0) + 1
    return dict(sorted(c.items()))


def list_holds():
    """保留のものと、その理由・いつから保留か。"""
    out = []
    for m in list_items(status="保留"):
        out.append({"id": m["id"], "title": m["title"], "area": m.get("area"),
                    "hold_reason": m.get("hold_reason"), "updated": m.get("updated")})
    return out


def _match(m, q):
    """q の語 (空白区切り) が、id・title・next・tags のどれかに全部入っているか。大文字小文字は区別しない"""
    hay = " ".join([m["id"], m.get("title") or "", m.get("next") or "", *(m.get("tags") or [])]).lower()
    return all(w in hay for w in q.lower().split())


def list_items(area=None, status=None, confidence=None, include_closed=False, tag=None, q=None):
    out = []
    for m in _all("items"):
        if tag and tag not in (m.get("tags") or []):
            continue
        if q and not _match(m, q):
            continue
        if area and m.get("area") != area:
            continue
        if status and m.get("status") != status:
            continue
        if confidence and m.get("confidence") != confidence:
            continue
        if not include_closed and not status and m.get("status") not in OPEN:
            continue   # 既定は 完了・やめた・保留 を出さない
        out.append(m)
    return out


# ---------- 目標 ----------

GOAL_KEYS = ["title", "kind", "metric", "current", "current_at", "target", "deadline",
             "milestones", "source", "created", "updated"]


def validate_goal(m):
    warnings = []
    if not (m.get("title") or "").strip():
        raise StoreError("title は必須")
    if m.get("kind") not in GOAL_KINDS:
        raise StoreError(f"kind は {GOAL_KINDS} のどれか")
    if not (m.get("metric") or "").strip():
        raise StoreError("metric (何をどう数えるか。定義ごと固定する) は必須")
    m["deadline"] = _date(m.get("deadline"), "deadline")
    m["current_at"] = _date(m.get("current_at"), "current_at")
    if m.get("current") in (None, ""):
        warnings.append("今の値が無い。取れないなら、この目標はまず「先に測る」")
    elif not m.get("current_at"):
        warnings.append("今の値に日付 (current_at) が無い")
    return warnings


def set_goal(id, **fields):
    p = _path("goals", id)
    if p.exists():
        raise StoreError(f"goals/{id} はもうあります。update_goal を使う")
    note = fields.pop("note", None)
    m = dict(fields)
    warnings = validate_goal(m)
    m["created"] = m["updated"] = today_str()
    body = _append_history(f"\n{note.strip()}\n" if note else "\n", "登録")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_dump(_ordered(m, GOAL_KEYS), body))
    return {"goal": _read("goals", id)[0], "warnings": warnings, "git": commit([p], f"goal: {id} を登録")}


def update_goal(id, reason, **fields):
    if not (reason or "").strip():
        raise StoreError("reason (変えた理由) は必須")
    meta, body, p = _read("goals", id)
    if fields.get("metric") and fields["metric"] != meta.get("metric"):
        raise StoreError("metric (定義) は変えられない。定義が変わるなら別の目標として作り直す")
    before = dict(meta)
    for k, v in fields.items():
        if v is not None:
            meta[k] = v
    warnings = validate_goal(meta)
    changed = [k for k in GOAL_KEYS if k not in ("created", "updated") and not _same(before.get(k), meta.get(k))]
    if not changed:
        return {"goal": meta, "warnings": warnings, "git": {"committed": False, "reason": "変更なし"}}
    meta["updated"] = today_str()
    body = _append_history(body, f"{', '.join(changed)} を変更: {reason.strip()}")
    p.write_text(_dump(_ordered(meta, GOAL_KEYS), body))
    return {"goal": _read("goals", id)[0], "changed": changed, "warnings": warnings,
            "git": commit([p], f"goal: {id} {', '.join(changed)} ({reason.strip()[:40]})")}


def list_goals():
    out = []
    for g in _all("goals"):
        g = dict(g)
        if g.get("current_at"):
            g["stale_days"] = (date.today() - date.fromisoformat(str(g["current_at"]))).days
        g["items"] = [i["id"] for i in list_items() if g["id"] in (i.get("goals") or [])]
        out.append(g)
    return out


# ---------- 状態 (ボトルネック) ----------

def _state_path():
    return DATA / "state.yaml"


def get_state():
    p = _state_path()
    return (yaml.safe_load(p.read_text()) or {}) if p.exists() else {}


def _write_state(st):
    p = _state_path()
    p.parent.mkdir(parents=True, exist_ok=True)   # 初めて使う人は置き場所がまだ無い
    p.write_text(yaml.safe_dump(st, allow_unicode=True, sort_keys=False))
    return p


def set_bottleneck(area, reason):
    if area not in AREAS:
        raise StoreError(f"area は {AREAS} のどれか")
    if not (reason or "").strip():
        raise StoreError("reason は必須")
    st = get_state()
    st["bottleneck"] = {"area": area, "reason": reason.strip(), "set_on": today_str()}
    p = _write_state(st)
    return {"state": st, "git": commit([p], f"state: ボトルネックを {area} に ({reason.strip()[:40]})")}


def set_brand(text, reason):
    """ブランドの文を書く。brand_fit (点数 ×1.2) はこのブランドを補強するかで付ける。
    前後の空白は落とす。外す道具は無い (外すときは state.yaml の brand の行を手で消す)"""
    brand = (text or "").strip()
    if not brand:
        raise StoreError("text (ブランドの文) は必須")
    if not (reason or "").strip():
        raise StoreError("reason は必須")
    st = get_state()
    st["brand"] = brand
    p = _write_state(st)
    return {"state": st, "git": commit([p], f"state: ブランドを「{brand[:30]}」に ({reason.strip()[:40]})")}


# ---------- 判断の記録 ----------

def _dec_path():
    return DATA / "decisions.jsonl"


def _decisions():
    p = _dec_path()
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def log_decision(decision, prediction, check_on, item=None, why=None):
    if not (decision or "").strip() or not (prediction or "").strip():
        raise StoreError("decision と prediction は必須 (予想が無いと後で突き合わせられない)")
    check_on = _date(check_on, "check_on")
    if not check_on:
        raise StoreError("check_on (いつ結果を見るか) は必須")
    if item:
        _read("items", item)
    ds = _decisions()
    d = {"id": f"d{len(ds) + 1:04d}", "date": today_str(), "item": item, "decision": decision.strip(),
         "why": (why or "").strip() or None, "prediction": prediction.strip(), "check_on": check_on}
    p = _dec_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps({k: v for k, v in d.items() if v is not None}, ensure_ascii=False) + "\n")
    return {"decision": d, "git": commit([p], f"decision: {d['id']} {decision.strip()[:40]}")}


def record_outcome(id, outcome, matched):
    if matched not in ("当たり", "外れ", "一部"):
        raise StoreError("matched は 当たり / 外れ / 一部")
    ds = _decisions()
    hit = next((d for d in ds if d["id"] == id), None)
    if not hit:
        raise StoreError(f"判断 {id} がありません")
    hit.update({"outcome": outcome.strip(), "matched": matched, "outcome_date": today_str()})
    p = _dec_path()
    p.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in ds))
    return {"decision": hit, "git": commit([p], f"decision: {id} の結果 ({matched})")}


def list_decisions(due_only=False, on=None):
    ds = _decisions()
    if due_only:
        t = on.isoformat() if on else today_str()
        ds = [d for d in ds if "outcome" not in d and d["check_on"] <= t]
    return ds

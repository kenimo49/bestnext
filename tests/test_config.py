import importlib, json, subprocess
from pathlib import Path

import pytest

ON = "2026-12-24"
ENV = ["BESTNEXT_DATA", "BESTNEXT_SCENARIOS", "BESTNEXT_DAILY_DIR", "BESTNEXT_AUTOPUSH", "XDG_DATA_HOME"]
NO_DAILY = "入力エラー: BESTNEXT_DAILY_DIR (日報の置き場所) が設定されていません"


def _reload(monkeypatch, **env):
    """環境変数をそろえて store を読み直す。渡さなかった変数は消す (AUTOCOMMIT は既定 0)"""
    for k in ENV:
        monkeypatch.delenv(k, raising=False)
    for k, v in {"BESTNEXT_AUTOCOMMIT": "0", **env}.items():
        monkeypatch.setenv(k, v)
    from bestnext import store
    return importlib.reload(store)


@pytest.fixture
def env(tmp_path, monkeypatch):
    store = _reload(monkeypatch, BESTNEXT_DATA=str(tmp_path / "data"))
    from bestnext import judge
    importlib.reload(judge)
    return store, judge


# ---------- ブランド ----------

def test_set_brand(env):
    store, _ = env
    assert "brand" not in store.get_state()
    with pytest.raises(store.StoreError):
        store.set_brand("実測で確かめる", "")
    for blank in ["", "   ", "　"]:   # 全角スペースだけも空
        with pytest.raises(store.StoreError):
            store.set_brand(blank, "公開に向けて")
    assert not store.DATA.exists()   # 入力エラーでは何も書かない
    store.set_bottleneck("サイト", "人は来ているが売れていない")
    r = store.set_brand("  実測で確かめる　", "公開に向けて")
    assert r["state"]["brand"] == "実測で確かめる"
    st = store.get_state()
    assert st["brand"] == "実測で確かめる" and st["bottleneck"]["area"] == "サイト"   # ボトルネックは残る
    store.set_brand("研究で確かめる", "言い方を変えた")
    assert store.get_state()["brand"] == "研究で確かめる"


def test_today_brand(env):
    store, judge = env
    assert judge.today(on=ON)["brand"] is None
    store.set_bottleneck("サイト", "x")
    assert judge.today(on=ON)["brand"] is None   # state.yaml があっても brand が無ければ None
    store.set_brand("実測で確かめる", "公開に向けて")
    t = judge.today(on=ON)
    assert t["brand"] == "実測で確かめる" and t["bottleneck"]["area"] == "サイト"


def test_mcp_set_brand_calls_store(env, monkeypatch):
    pytest.importorskip("mcp")
    store, _ = env
    from bestnext import mcp_server
    assert json.loads(mcp_server.set_brand(text="実測で確かめる", reason="公開に向けて"))["state"]["brand"] == "実測で確かめる"
    assert json.loads(mcp_server.today())["brand"] == "実測で確かめる"
    assert mcp_server.set_brand(text="実測で確かめる", reason=" ").startswith("入力エラー: reason")
    assert mcp_server.set_brand(text="　", reason="x").startswith("入力エラー: text")
    seen = {}
    monkeypatch.setattr(store, "set_brand", lambda **kw: seen.update(kw) or {"ok": 1})
    assert json.loads(mcp_server.set_brand(text="x", reason="y")) == {"ok": 1}
    assert seen == {"text": "x", "reason": "y"}


# ---------- 置き場所が無いとき ----------

def test_writes_create_missing_data_dir(env, tmp_path, monkeypatch):
    store, _ = env
    monkeypatch.setattr(store, "DATA", tmp_path / "first" / "bottleneck")   # 初めて使う人は置き場所がまだ無い
    store.set_bottleneck("サイト", "まず決める")
    assert store.get_state()["bottleneck"]["area"] == "サイト"
    monkeypatch.setattr(store, "DATA", tmp_path / "first" / "brand")
    store.set_brand("実測で確かめる", "まず決める")
    assert store.get_state() == {"brand": "実測で確かめる"}
    monkeypatch.setattr(store, "DATA", tmp_path / "first" / "decision")
    d = store.log_decision("導線を入れる", "30日でクリック率2%→4%", ON)["decision"]
    assert [x["id"] for x in store.list_decisions()] == [d["id"]]


# ---------- 日報 ----------

def test_ingest_daily_log_without_dir(env, monkeypatch):
    pytest.importorskip("mcp")
    from bestnext import mcp_server
    assert mcp_server.ingest_daily_log(ON) == NO_DAILY
    for v in ["", "  ", "　"]:   # 空・空白だけは設定が無いのと同じ
        monkeypatch.setenv("BESTNEXT_DAILY_DIR", v)
        assert mcp_server.ingest_daily_log(ON) == NO_DAILY


def test_ingest_daily_log_with_dir(env, tmp_path, monkeypatch):
    pytest.importorskip("mcp")
    store, _ = env
    from bestnext import mcp_server
    daily = tmp_path / "home" / "daily"
    daily.mkdir(parents=True)
    (daily / f"{ON}.md").write_text("# 12/24\n- 導線を直した\n")
    store.add_item("flow", title="導線を直す", area="サイト", next="計測を入れる")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    for v in [str(daily), "~/daily"]:   # ~ は展開する
        monkeypatch.setenv("BESTNEXT_DAILY_DIR", v)
        assert json.loads(mcp_server.ingest_daily_log(ON)) == {
            "date": ON, "daily_log": "# 12/24\n- 導線を直した\n",
            "items": [{"id": "flow", "title": "導線を直す", "status": "未達", "next": "計測を入れる"}]}
    assert mcp_server.ingest_daily_log("2026-12-23") == f"入力エラー: 日報 {daily / '2026-12-23.md'} がありません"


# ---------- 置き場所の既定 ----------

def test_data_default_xdg(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    assert _reload(monkeypatch, XDG_DATA_HOME=str(tmp_path / "xdg")).DATA == tmp_path / "xdg" / "bestnext"
    assert _reload(monkeypatch, XDG_DATA_HOME="~/xdg").DATA == home / "xdg" / "bestnext"
    default = home / ".local" / "share" / "bestnext"
    assert _reload(monkeypatch).DATA == default
    for v in ["", "  ", "　", "relative/xdg"]:   # 空・相対パスの XDG_DATA_HOME は使わない
        assert _reload(monkeypatch, XDG_DATA_HOME=v).DATA == default


def test_data_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    xdg = str(tmp_path / "xdg")
    assert _reload(monkeypatch, BESTNEXT_DATA=str(tmp_path / "ledger"), XDG_DATA_HOME=xdg).DATA == tmp_path / "ledger"
    assert _reload(monkeypatch, BESTNEXT_DATA="~/ledger").DATA == home / "ledger"
    assert _reload(monkeypatch, BESTNEXT_DATA="./ledger").DATA == Path("ledger")   # 相対パスは今までどおりカレントから
    for v in ["", "  ", "　"]:   # 空・空白だけは設定が無いのと同じ
        assert _reload(monkeypatch, BESTNEXT_DATA=v, XDG_DATA_HOME=xdg).DATA == tmp_path / "xdg" / "bestnext"


def test_scenarios_default(tmp_path, monkeypatch):
    from bestnext import scenarios
    home, ledger = tmp_path / "home", str(tmp_path / "ledger")
    monkeypatch.setenv("HOME", str(home))
    for env, want in [({"BESTNEXT_DATA": ledger}, tmp_path / "ledger" / "scenarios"),
                      ({}, home / ".local" / "share" / "bestnext" / "scenarios"),
                      ({"BESTNEXT_DATA": ledger, "BESTNEXT_SCENARIOS": str(tmp_path / "sc")}, tmp_path / "sc"),
                      ({"BESTNEXT_DATA": ledger, "BESTNEXT_SCENARIOS": "~/sc"}, home / "sc"),
                      ({"BESTNEXT_DATA": ledger, "BESTNEXT_SCENARIOS": "　"}, tmp_path / "ledger" / "scenarios")]:
        _reload(monkeypatch, **env)
        assert importlib.reload(scenarios).DEFAULT_DIR == want


# ---------- push ----------

def _git_ledger(tmp_path, monkeypatch):
    """一時ディレクトリに git の台帳を作る。remote が無いので push は必ず失敗し、外へは何も送らない"""
    d = tmp_path / "ledger"
    d.mkdir()
    for k, v in {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.com",
                 "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.com",
                 "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}.items():
        monkeypatch.setenv(k, v)
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    return d


def test_autopush_default_off(tmp_path, monkeypatch):
    d = _git_ledger(tmp_path, monkeypatch)
    for push in [None, "0", "true"]:   # 1 のときだけ push する
        env = {"BESTNEXT_DATA": str(d), "BESTNEXT_AUTOCOMMIT": "1"}
        if push is not None:
            env["BESTNEXT_AUTOPUSH"] = push
        store = _reload(monkeypatch, **env)
        assert store.AUTOPUSH is False
        id = f"no-push-{push or 'unset'}"
        g = store.add_item(id, title="x", area="本")["git"]
        assert g["committed"] is True and "pushed" not in g
        g = store.delete_item(id, "テスト")["git"]
        assert g["committed"] is True and "pushed" not in g


def test_autopush_on(tmp_path, monkeypatch):
    d = _git_ledger(tmp_path, monkeypatch)
    store = _reload(monkeypatch, BESTNEXT_DATA=str(d), BESTNEXT_AUTOCOMMIT="1", BESTNEXT_AUTOPUSH="1")
    assert store.AUTOPUSH is True
    g = store.add_item("push-on", title="x", area="本")["git"]
    assert g["committed"] is True and g["pushed"] is False and g["push_error"]   # remote が無いので失敗する
    g = store.delete_item("push-on", "テスト")["git"]
    assert g["committed"] is True and g["pushed"] is False

import importlib

import pytest


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("BESTNEXT_DATA", str(tmp_path))
    monkeypatch.setenv("BESTNEXT_AUTOCOMMIT", "0")
    from bestnext import store
    importlib.reload(store)
    return store


def test_tag_and_q_filter(store):
    store.add_item("csv-announce", title="CSV まとめの告知", area="発信", tags=["csv-tool"])
    store.add_item("csv-data", title="見本のデータ", area="プロダクト", tags=["csv-tool", "data"])
    store.add_item("blog-flow", title="ブログの導線", area="サイト", tags="blog")
    assert [i["id"] for i in store.list_items(tag="csv-tool")] == ["csv-announce", "csv-data"]
    assert [i["id"] for i in store.list_items(q="告知")] == ["csv-announce"]
    assert [i["id"] for i in store.list_items(q="csv DATA")] == ["csv-data"]
    assert store.list_items(tag="csv-tool", q="blog") == []
    assert store.list_tags() == {"data": 1, "blog": 1, "csv-tool": 2}


def test_tags_validated_and_updated(store):
    with pytest.raises(store.StoreError):
        store.add_item("bad-tag", title="x", area="本", tags=["CSV まとめ"])
    store.add_item("one", title="x", area="本")
    r = store.update_item("one", reason="束ねる", tags=["csv-tool"])
    assert r["changed"] == ["tags"] and r["item"]["tags"] == ["csv-tool"]

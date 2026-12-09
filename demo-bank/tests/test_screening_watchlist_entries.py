"""get_watchlist_entries: the entries of several hits in one read, and an empty list for a screening with no hit."""
from conftest import H


def test_the_entries_come_in_the_order_given_each_as_the_single_read_gives_it(client):
    answer = client.get("/screening/watchlist", headers=H, params={"entry_ids": "WL-9002, WL-9001,WL-9002"})
    assert answer.status_code == 200
    body = answer.json()
    assert body["entry_ids"] == ["WL-9002", "WL-9001"] and body["count"] == 2
    for entry in body["items"]:
        single = client.get("/screening/watchlist/%s" % entry["entry_id"], headers=H).json()
        assert entry == {k: v for k, v in single.items() if k != "demo_data"}


def test_no_id_gives_an_empty_list(client):
    for params in ({"entry_ids": ""}, None):
        body = client.get("/screening/watchlist", headers=H, params=params).json()
        assert body["count"] == 0 and body["items"] == []


def test_an_id_the_list_does_not_hold_is_refused(client):
    answer = client.get("/screening/watchlist", headers=H, params={"entry_ids": "WL-9001,WL-0000"})
    assert answer.status_code == 404 and "WL-0000" in answer.json()["detail"]


def test_the_read_needs_a_key_and_is_in_the_openapi_document(client):
    assert client.get("/screening/watchlist").status_code == 401
    doc = client.get("/screening/openapi.json").json()
    ids = [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    assert "get_watchlist_entries" in ids and len(ids) == 10

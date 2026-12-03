"""The timetabling system: draft timetables and their clashes, held to SCENARIOS.md."""
from conftest import H


def review(client, ident):
    return client.get(f"/timetabling/timetables/{ident}/clash-review", headers=H).json()["added_by_the_university"]


def test_the_rules_the_rooms_and_the_groups(client):
    body = client.get("/timetabling/rules", headers=H).json()
    assert body["count"] == 6 and len(body["rooms"]) == 5 and len(body["groups"]) == 10


def test_ttb_5601_no_clash_with_events_one_after_the_other(client):
    w = review(client, "TTB-5601")
    assert set(w["standing_by_item"].values()) == {"clear"}
    assert "which is not a clash" in w["measures"][0]["sentence"]
    assert w["measures"][3]["sentence"].count("exactly its capacity, which fits") == 2


def test_ttb_5602_to_5605_one_exception_each(client):
    assert review(client, "TTB-5602")["standing_by_item"]["TT-1"] == "clash"
    w = review(client, "TTB-5603")["standing_by_item"]
    assert (w["TT-1"], w["TT-2"], w["TT-3"]) == ("clear", "clash", "clash")
    assert review(client, "TTB-5604")["standing_by_item"]["TT-5"] == "cannot tell"
    assert review(client, "TTB-5605")["standing_by_item"]["TT-6"] == "rules silent"


def test_a_group_one_over_the_capacity_does_not_fit(client, store):
    store.data["tt_groups"]["GRP-13"]["size"] = 31
    w = review(client, "TTB-5601")
    assert w["standing_by_item"]["TT-4"] == "clash" and "1 over" in w["measures"][3]["sentence"]


def test_a_timetable_not_held_is_a_404(client):
    r = client.get("/timetabling/timetables/TTB-5699/clash-review", headers=H)
    assert r.status_code == 404 and "No timetable with id TTB-5699." in r.json()["detail"]

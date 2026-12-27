"""The passenger system, the part of Delayed Bag Follow-Up List: each station's open delayed bag files with their age,
last scan and next step. The right answers of scenarios/passenger.md proved against the service."""
from conftest import H


def read(client, sid, status=200):
    r = client.get(f"/passenger/stations/{sid}/bag-follow-up", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, sid):
    return read(client, sid)["added_by_the_system"]["standing_by_item"]


def test_each_station_gives_the_standings_of_its_scenario(client):
    assert standings(client, "STN-11") == {"DBF-8102 tag 400202": "due to declare lost",
                                           "DBF-8104 tag 400204": "in tracing", "DBF-8101 tag 400201": "to forward",
                                           "DBF-8103 tag 400203": "in tracing"}
    assert standings(client, "STN-12") == {"DBF-8112 tag 400212": "in tracing", "DBF-8111 tag 400211": "to forward"}
    assert standings(client, "STN-14") == {"DBF-8121 tag 400221": "cannot tell"}
    assert standings(client, "STN-13") == {"DBF-8131 tag 400231": "in tracing"}


def test_the_rows_come_oldest_first(client):
    rows = read(client, "STN-11")["added_by_the_system"]["rows"]
    assert [r["facts"]["age_days"] for r in rows] == [21, 20, 6, 2]


def test_the_edges_of_the_procedure(client):
    rows = {r["source"]: r for r in read(client, "STN-11")["added_by_the_system"]["rows"]}
    assert rows["DBF-8102"]["facts"]["next_step"] == "TR-4" and "Day 21, which is the day to declare it" in rows["DBF-8102"]["sentence"]
    assert rows["DBF-8104"]["facts"]["next_step"] == "TR-2"
    assert rows["DBF-8103"]["facts"]["next_step"] == "TR-1"
    assert read(client, "STN-12")["added_by_the_system"]["rows"][0]["facts"]["next_step"] == "TR-2"


def test_a_closed_file_is_not_listed(client):
    assert not any(k.startswith("DBF-8105") for k in standings(client, "STN-11"))


def test_a_station_with_no_open_file_says_so(client):
    for sid in ("STN-15", "STN-16"):
        worked = read(client, sid)["added_by_the_system"]
        assert worked["rows"] == [] and worked["standings_sentence"] == "No delayed bag file is open."


def test_a_station_not_held_answers_404(client):
    assert read(client, "STN-99", 404)["detail"] == (
        "No station with id STN-99. The passenger system holds no bag service office at a station with that id. Nothing "
        "else was looked up and nothing was saved.")


def test_the_bag_files_are_listed(client):
    assert client.get("/passenger/bag-files?station_id=STN-11", headers=H).json()["count"] == 5


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "STN-11")
    body = {"rows": [{"item": "DBF-8102 tag 400202", "what_the_records_show": "x", "mark": "due to declare lost"}],
            "proposal": "for the baggage services manager, bags to declare lost", "summary": "s"}
    r = client.post("/passenger/stations/STN-11/bag-follow-up-lists", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "STN-11")
    assert after["drafts_on_file"] == {"bag_follow_up_lists": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="declare the bag lost")
    assert client.post("/passenger/stations/STN-11/bag-follow-up-lists", json=bad, headers=H).status_code == 422

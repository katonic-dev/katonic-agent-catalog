"""The operations system, the part of Slot and Schedule Change Review: the schedule change requests and their six
constraints. The right answers of scenarios/operations.md proved against the service."""
from conftest import H


def read(client, cid, status=200):
    r = client.get(f"/operations/schedule-changes/{cid}/review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, cid):
    return list(read(client, cid)["added_by_the_system"]["standing_by_item"].values())


NA = "does not apply"


def test_each_change_gives_the_standings_of_its_scenario(client):
    assert standings(client, "SCH-6101") == ["kept", NA, "kept", NA, NA, "kept"]
    assert standings(client, "SCH-6102") == ["kept", "broken", "kept", NA, NA, "kept"]
    assert standings(client, "SCH-6103") == ["kept", "kept", "kept", "broken", NA, "kept"]
    assert standings(client, "SCH-6104") == ["kept", "kept", NA, "kept", "broken", "kept"]
    assert standings(client, "SCH-6105") == ["kept", "kept", "kept", NA, NA, "cannot tell"]


def test_a_movement_at_the_curfews_end_is_allowed(client):
    row = read(client, "SCH-6105")["added_by_the_system"]["rows"][2]
    assert row["standing"] == "kept" and "exactly at the end of the curfew" in row["sentence"]


def test_a_connection_of_exactly_the_minimum_holds(client):
    row = read(client, "SCH-6104")["added_by_the_system"]["rows"][4]
    assert row["facts"]["minutes_by_flight"] == {"Wrenmoor 123": 35, "Wrenmoor 125": 45}
    assert row["facts"]["broken"] == ["Wrenmoor 123"]


def test_a_rotation_over_midnight_counts_the_day_after(client):
    row = read(client, "SCH-6103")["added_by_the_system"]["rows"][5]
    assert row["facts"]["turnaround_minutes"] == 580


def test_a_change_not_held_answers_404(client):
    assert read(client, "SCH-6199", 404)["detail"] == (
        "No schedule change with id SCH-6199. The operations system holds no schedule change request with that id. "
        "Nothing else was looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "SCH-6102")
    body = {"rows": [{"item": "Aircraft rotation", "what_the_records_show": "x", "mark": "kept"}],
            "proposal": "for the network planning manager, a change that breaks a constraint", "summary": "s"}
    r = client.post("/operations/schedule-changes/SCH-6102/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "SCH-6102")
    assert after["drafts_on_file"] == {"schedule_change_reviews": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert after["new_departure"] == "10:15"

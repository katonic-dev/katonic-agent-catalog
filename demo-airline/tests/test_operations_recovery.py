"""The operations system, the part of Disruption Recovery Options Brief: each disrupted flight's recovery options
measured against the records. The right answers of scenarios/operations.md proved against the service."""
from conftest import H

DELAY, SWAP, CANCEL = "Delay until the aircraft is back", "Swap to the spare aircraft", "Cancel and rebook"


def read(client, flight, status=200):
    r = client.get(f"/operations/flights/{flight}/recovery-options", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, flight):
    return read(client, flight)["added_by_the_system"]["standing_by_item"]


def test_each_flight_gives_the_standings_of_its_scenario(client):
    assert standings(client, "LEG-4141") == {DELAY: "possible", SWAP: "possible", CANCEL: "not possible"}
    assert standings(client, "LEG-4142") == {DELAY: "not possible", SWAP: "not possible", CANCEL: "cannot tell"}
    assert standings(client, "LEG-4143") == {DELAY: "cannot tell", SWAP: "not possible", CANCEL: "possible"}
    assert set(standings(client, "LEG-4145").values()) == {"not possible"}


def test_the_options_come_in_their_fixed_order(client):
    assert [r["item"] for r in read(client, "LEG-4142")["added_by_the_system"]["rows"]] == [DELAY, SWAP, CANCEL]


def test_the_edges_are_within(client):
    rows = {r["item"]: r for r in read(client, "LEG-4141")["added_by_the_system"]["rows"]}
    assert "exactly when the crew's duty ends, which is within it" in rows[DELAY]["sentence"]
    rows = {r["item"]: r for r in read(client, "LEG-4143")["added_by_the_system"]["rows"]}
    assert "exactly enough" in rows[CANCEL]["sentence"]
    rows = {r["item"]: r for r in read(client, "LEG-4145")["added_by_the_system"]["rows"]}
    assert rows[DELAY]["facts"]["faults"] == [
        "the departure at 23:35 falls in Marlow Reach Airport's curfew, which runs from 23:30 to 06:00"]


def test_a_flight_not_held_or_not_disrupted_answers_404(client):
    assert read(client, "LEG-4199", 404)["detail"].startswith("No flight with id LEG-4199.")
    assert "the flight is not disrupted" in read(client, "LEG-4144", 404)["detail"]


def test_the_cases_are_listed(client):
    assert client.get("/operations/recovery-cases", headers=H).json()["count"] == 4


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "LEG-4141")
    body = {"rows": [{"item": SWAP, "what_the_records_show": "x", "mark": "possible"}],
            "proposal": "for the operations control manager, options to choose from", "summary": "s"}
    r = client.post("/operations/flights/LEG-4141/recovery-options-briefs", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "LEG-4141")
    assert after["drafts_on_file"] == {"recovery_options_briefs": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="swap the aircraft")
    assert client.post("/operations/flights/LEG-4141/recovery-options-briefs", json=bad, headers=H).status_code == 422

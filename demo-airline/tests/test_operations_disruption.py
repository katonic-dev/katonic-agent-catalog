"""Operations, the part of Flight Disruption Summary: a disrupted flight with its passengers grouped and measured, and
the drafts of the summary. The right answers of scenarios/operations.md proved against the service."""
from conftest import H

PROPOSAL = "for the duty manager, every passenger accounted for"


def read(client, fid, status=200):
    r = client.get(f"/operations/flights/{fid}/disruption", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, fid):
    return read(client, fid)["added_by_the_system"]["standing_by_item"]


def test_each_flight_gives_the_standings_of_its_scenario(client):
    assert standings(client, "LEG-4101") == {"Terminating at Marlow Reach Airport": "rebooked",
                                             "Connecting to LEG-4111 Wrenmoor 121 to Tallowby Airport": "rebooked"}
    assert list(standings(client, "LEG-4102").values()) == ["no action needed", "partly rebooked", "connection holds"]
    assert list(standings(client, "LEG-4103").values()) == ["not rebooked", "rebooked"]
    assert list(standings(client, "LEG-4104").values()) == ["cannot tell"]
    assert list(standings(client, "LEG-4105").values()) == ["no action needed", "connection holds"]


def test_a_connection_of_exactly_the_minimum_holds(client):
    row = read(client, "LEG-4102")["added_by_the_system"]["rows"][2]
    assert row["facts"]["connection_minutes"] == 45
    assert row["sentence"].endswith("It is exactly on the limit, so the connection holds.")


def test_a_missed_connection_counts_the_seats_booking_by_booking(client):
    row = read(client, "LEG-4102")["added_by_the_system"]["rows"][1]
    assert "was due to depart at 19:10, 110 minutes before it. The connection is missed." in row["sentence"]
    assert row["facts"] == {"passengers": 5, "bookings": ["BKG-5113", "BKG-5114"], "rebooked": 2}


def test_a_rebooking_onto_a_flight_not_held_cannot_be_told(client):
    row = read(client, "LEG-4104")["added_by_the_system"]["rows"][0]
    assert "is recorded as rebooked onto LEG-4999, which the operations system does not hold" in row["sentence"]


def test_the_passengers_of_the_rows_add_up_and_the_events_are_printed_once(client):
    for fid in ("LEG-4101", "LEG-4102", "LEG-4103", "LEG-4104", "LEG-4105"):
        worked = read(client, fid)["added_by_the_system"]
        assert sum(r["facts"]["passengers"] for r in worked["rows"]) == worked["passengers_booked"]
        assert ".." not in worked["detail"] and "-" not in worked["headline"].split("minutes")[0][-3:]


def test_a_flight_not_held_answers_404_with_its_id(client):
    detail = read(client, "LEG-4199", 404)["detail"]
    assert detail == ("No flight with id LEG-4199. The operations system holds no flight with that id. Nothing else was "
                      "looked up and nothing was saved.")


def test_a_draft_is_saved_with_a_version_and_changes_nothing(client):
    before = read(client, "LEG-4101")
    body = {"rows": [{"item": "Terminating at Marlow Reach Airport", "what_the_records_show": "x", "source": "-",
                      "mark": "Rebooked."}], "proposal": "Proposal: " + PROPOSAL + ".", "summary": "s", "drafted_by": "t"}
    for version in (1, 2):
        r = client.post("/operations/flights/LEG-4101/disruption-summaries", json=body, headers=H)
        assert r.status_code == 200 and r.json()["draft"]["version"] == version, r.text
    saved = r.json()["draft"]
    assert saved["proposal"] == PROPOSAL and saved["rows"][0]["mark"] == "rebooked"
    after = read(client, "LEG-4101")
    assert after["drafts_on_file"] == {"disruption_summaries": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/operations/flights/LEG-4101/disruption-summaries", headers=H).json()
    assert listed["count"] == 2
    assert "_drafts" not in str(client.get("/operations/flights/LEG-4101", headers=H).json())


def test_a_save_with_a_mark_or_proposal_not_listed_is_refused(client):
    good = {"rows": [{"item": "a", "what_the_records_show": "b", "source": "-", "mark": "rebooked"}],
            "proposal": PROPOSAL, "summary": "s", "drafted_by": "t"}
    for bad in ({**good, "proposal": "rebook them all"},
                {**good, "rows": [{**good["rows"][0], "mark": "approved"}]},
                {**good, "rows": []}):
        r = client.post("/operations/flights/LEG-4101/disruption-summaries", json=bad, headers=H)
        assert r.status_code == 422, r.text
    assert client.post("/operations/flights/LEG-4199/disruption-summaries", json=good, headers=H).status_code == 404


def test_every_flight_is_read_and_only_a_disrupted_one_asks_for_action(client):
    flights = client.get("/operations/flights", headers=H).json()["items"]
    assert {f["status"] for f in flights} == {"scheduled", "arrived", "delayed", "cancelled", "diverted"}
    for f in flights:
        worked = read(client, f["id"])["added_by_the_system"]
        if f["status"] in ("scheduled", "arrived"):
            assert set(worked["standing_by_item"].values()) <= {"no action needed"}, f["id"]
            assert "late" not in worked["headline"] and "delayed" not in worked["headline"], f["id"]


def test_a_flight_on_time_and_one_not_departed_are_said_to_be_so(client):
    assert "arrived on time. It departed 27 Nov 2026 at 07:10 and arrived 27 Nov 2026 at 08:05." in read(
        client, "LEG-4001")["added_by_the_system"]["headline"]
    assert "scheduled. It has not departed." in read(client, "LEG-4119")["added_by_the_system"]["headline"]
    assert standings(client, "LEG-4111") == {"Terminating at Tallowby Airport": "no action needed"}
    assert standings(client, "LEG-4119") == {"Terminating at Port Ilvane City Airport": "no action needed"}

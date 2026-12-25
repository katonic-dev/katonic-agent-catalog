"""The operations system, the decision on a schedule change request: the rules SCR-1 and SCR-2 and the right answers of
scenarios/operations.md proved against the service."""
from datetime import date

import pytest

from change_checks import accepted, refused, set_day
from conftest import H

REVIEW = {"rows": [{"item": "Aircraft rotation", "what_the_records_show": "x", "mark": "kept"}],
          "proposal": "for the network planning manager, every constraint kept", "summary": "s"}
IDS = ("SCH-6101", "SCH-6102", "SCH-6103", "SCH-6104", "SCH-6105")
STOPS = {"SCH-6102": ("Slot at Ostravale Airport (arrival), broken", "for 12:00, not for the new arrival at 12:45"),
         "SCH-6103": ("Curfew at Varnsea Airport (arrival), broken", "23:20"),
         "SCH-6104": ("Connections at Marlow Reach Airport, broken", "35 minutes, it is broken"),
         "SCH-6105": ("Aircraft rotation, cannot tell", "No aircraft is assigned")}

# A month end and its first days, 1 January, a weekend, the leap day, the first days of April, the last day covered.
DAYS = [date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 30), date(2027, 1, 31), date(2027, 2, 28),
        date(2027, 4, 1), date(2027, 4, 3), date(2027, 10, 31), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1),
        date(2028, 4, 2), date(2028, 12, 31)]


def path(cid):
    return f"/operations/schedule-changes/{cid}/decision"


def body(decision="approved", version=1, by="Oswin Tarrant"):
    return {"draft_version": version, "decision": decision, "reason": "The summer bank needs it.", "decided_by": by}


def review(client, cid):
    r = client.post(f"/operations/schedule-changes/{cid}/reviews", json=REVIEW, headers=H)
    assert r.status_code == 200, r.text


def get(client, address):
    return client.get(f"/operations/{address}", headers=H).json()


def test_a_change_with_every_constraint_kept_is_approved(client, store):
    review(client, "SCH-6101")
    before = {k: v for k, v in store.data["op_schedule_changes"].items() if k != "SCH-6101"}
    flights = dict(store.data["op_flights"])
    answer = accepted(client, path("SCH-6101"), body())
    assert answer["decision"] == {"by": "Oswin Tarrant", "on": "2026-11-30", "decision": "approved",
                                  "reason": "The summer bank needs it.", "draft_version": 1}
    assert get(client, "schedule-changes/SCH-6101/review")["decision"] == answer["decision"]
    listed = {c["id"]: c["decision"] for c in get(client, "schedule-changes")["items"]}
    assert listed == {"SCH-6101": "approved", **{i: None for i in IDS[1:]}}
    assert {k: v for k, v in store.data["op_schedule_changes"].items() if k != "SCH-6101"} == before
    assert store.data["op_flights"] == flights


@pytest.mark.parametrize("cid", list(STOPS))
def test_an_approval_a_constraint_stops_is_refused_and_a_rejection_is_not(client, store, cid):
    review(client, cid)
    refused(client, store, path(cid), body(), "SCR-1", *STOPS[cid], "Nothing was decided.")
    assert accepted(client, path(cid), body("rejected"))["decision"]["decision"] == "rejected"


def test_a_request_is_decided_once(client, store):
    for cid, first in (("SCH-6101", "approved"), ("SCH-6102", "rejected")):
        review(client, cid)
        accepted(client, path(cid), body(first))
        for again in ("approved", "rejected"):
            refused(client, store, path(cid), body(again, by="Someone Else"), f"{cid} was {first} by Oswin Tarrant on 30 Nov 2026", "SCR-2")


def test_a_change_that_keeps_every_constraint_may_be_rejected(client):
    review(client, "SCH-6101")
    accepted(client, path("SCH-6101"), body("rejected"))


def test_the_approval_is_measured_on_the_records_and_not_on_the_review(client, store):
    review(client, "SCH-6101")
    store.data["op_schedule_changes"]["SCH-6101"]["slots_confirmed"] = {}
    refused(client, store, path("SCH-6101"), body(), "Slot at Marlow Reach Airport (departure), broken")
    review(client, "SCH-6102")
    store.data["op_schedule_changes"]["SCH-6102"]["slots_confirmed"]["STN-14"] = "12:45"
    accepted(client, path("SCH-6102"), body())


def test_the_edges_of_a_connection_and_a_rotation(client, store):
    review(client, "SCH-6104")
    c = store.data["op_schedule_changes"]["SCH-6104"]
    c["connections_at_home"][0]["departs"] = "19:19"
    refused(client, store, path("SCH-6104"), body(), "44 minutes, it is broken")
    c["connections_at_home"][0]["departs"] = "19:20"
    c["next_departure"]["departs"] = "19:14"
    refused(client, store, path("SCH-6104"), body(), "Aircraft rotation, broken", "0:39 on the ground")
    c["next_departure"]["departs"] = "19:15"
    accepted(client, path("SCH-6104"), body())


def test_odd_input_is_refused(client, store):
    refused(client, store, path("SCH-6101"), body(), "none is saved")
    review(client, "SCH-6101")
    refused(client, store, path("SCH-6101"), body(version=2), "the one version saved is 1")
    refused(client, store, path("SCH-6101"), body(version=10 ** 30), "the one version saved is 1")
    for cid in ("SCH-6199", "%20", "\u00e9"):
        refused(client, store, path(cid), body(), "No schedule change with id", status=404)
    for wrong in ({"decision": "deferred"}, {"decision": None}, {"reason": "\u00a0 "}, {"reason": 5}, {"role": "x"}):
        refused(client, store, path("SCH-6101"), {**body(), **wrong}, status=422)


def test_the_rules_are_listed(client):
    assert [r["id"] for r in get(client, "schedule-decision-rules")["items"]] == ["SCR-1", "SCR-2"]


def test_the_cases_hold_on_every_date(client, store):
    for day in DAYS:
        set_day(store, day)
        for cid in IDS:
            review(client, cid)
        for cid, says in STOPS.items():
            refused(client, store, path(cid), body(), *says)
        assert accepted(client, path("SCH-6101"), body())["decision"]["on"] == day.isoformat()

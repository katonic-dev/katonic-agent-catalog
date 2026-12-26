"""The three changes of the access system, made in the name of a member of staff: a first appointment booked, a referral
accepted or returned, a waiting list clock restarted. Every row of the tables in scenarios/access.md, every refusal, what the
reads show afterwards, and the same answers on days to the end of 2028."""
import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from health_demo.app import create_app
from health_demo.seed import build_all
from health_demo.seed_common import long_date
from conftest import H, TODAY, make_env

HOSPITAL = "Halverne General Hospital"
BLANKS = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
NONE = "Nothing was changed."
DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31", "2027-10-31",
        "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-09-30", "2028-12-31")


def ask(client, path, body=None, status=200):
    r = client.get(f"/access{path}", headers=H) if body is None else client.post(f"/access{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def book(client, rid, day=TODAY, status=200, **extra):
    return ask(client, f"/referrals/{rid}/appointments", {"booked_by": "PRC-220", "at": f"{day}T16:00", "location": "CLN-41",
                                                          **extra}, status)


def decide(client, rid, who, status=200, **extra):
    return ask(client, f"/referrals/{rid}/decision", {"decided_by": who, "decision": "accept", **extra}, status)


def back(client, rid, who, status=200, **extra):
    return decide(client, rid, who, status, **{"decision": "return to the referrer", "reason": "Held twice.", **extra})


def restart(client, wid, apt, status=200, **extra):
    return ask(client, f"/waiting-list-entries/{wid}/clock-restart",
               {"decided_by": "PRC-201", "appointment_id": apt, "reason": "No reply to two calls.", **extra}, status)


def measured(client, rid):
    return {m["criterion"]: m for m in ask(client, f"/referrals/{rid}/triage")["added_by_the_organisation"]["criterion_measures"]}


def entry(client, wid):
    return ask(client, f"/waiting-list-entries/{wid}")


def plus(day, n):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


@pytest.fixture()
def untouched(store):
    """After each call of the fixture's function, the data and the counters are what they were at the start."""
    before, counters = copy.deepcopy(store.data), dict(store.counters)

    def check():
        assert store.data == before and dict(store.counters) == counters
    yield check
    check()


# ------------------------------------------------------------------ a first appointment
def test_a_two_week_referral_is_booked_on_its_last_day(client, store):
    b = book(client, "REF-6102", location=HOSPITAL, note="Asked for the afternoon.")
    a = b["appointment"]
    assert b["applied"] is True and b["kind"] == "change" and b["referral_id"] == "REF-6102"
    assert {k: v for k, v in a.items() if k != "booking"} == {
        "id": "APT-6401", "patient_id": "PAT-1102", "referral_id": "REF-6102", "service": "breast clinic",
        "at": f"{TODAY}T16:00", "location": HOSPITAL, "kind": "outpatient appointment", "state": "booked",
        "note": "Asked for the afternoon."}
    assert (a["booking"]["by"], a["booking"]["role"], a["booking"]["on"]) == ("PRC-220", "referral coordinator", TODAY)
    assert b["message"] == (
        "APT-6401 is booked against REF-6102 for PAT-1102, breast clinic, on 30 Nov 2026 at 16:00 at Halverne General Hospital, "
        "by PRC-220 Yusuf Brannock. The first appointment, APT-6401, is on 30 Nov 2026; the last day to book is 30 Nov 2026. A "
        "booking on the last day meets the rule.")
    assert measured(client, "REF-6102")["RC-6"]["standing"] == "met"
    assert ask(client, "/appointments/APT-6401")["added_by_the_organisation"]["location_name"] == HOSPITAL
    assert ask(client, "/referrals/REF-6102")["status"] == "received, awaiting triage"
    assert "already has a first appointment, APT-6401 on 30 Nov 2026 at 16:00" in book(client, "REF-6102", status=409)["detail"]


def test_a_day_after_the_last_day_and_a_day_past_are_refused(client, untouched):
    said = book(client, "REF-6102", "2026-12-01", 409)["detail"]
    assert "The last day to book is 30 Nov 2026" in said
    assert said.endswith("1 Dec 2026 is after the last day to book (AU-7, RC-6). Nothing was changed.")
    assert "29 Nov 2026 is before the day of booking, 30 Nov 2026." in book(client, "REF-6102", "2026-11-29", 409)["detail"]
    untouched()


def test_a_routine_referral_takes_any_later_day_and_the_flag_is_told(client):
    b = book(client, "REF-6113", "2027-03-01", location="old harbour clinic")
    assert b["appointment"]["location"] == "CLN-41" and "RC-6" not in b["message"] and "last day" not in b["message"]
    assert "a child protection plan is in place" in book(client, "REF-6104", TODAY, at="30 Nov 2026 at 00:00")["message"]


def test_who_may_not_be_booked(client, untouched):
    assert "REF-6110 is not open: its status is closed, treatment completed." in book(client, "REF-6110", status=409)["detail"]
    assert "already has a first appointment, APT-6206" in book(client, "REF-6124", status=409)["detail"]
    for rid in ("REF-6193", "REF-6198"):
        assert "asks for a procedure" in book(client, rid, status=409)["detail"]
    assert "AU-7" in book(client, "REF-6102", status=409, booked_by="PRC-221")["detail"]
    assert book(client, "REF-6102", status=404, booked_by="PRC-999")["detail"].endswith(NONE)
    assert book(client, "REF-6199", status=404)["detail"].endswith(NONE)
    for place in ("WRD-31", "BED-3101", "ORG-504", "PRC-201", "telephone", "x" * 5000):
        assert book(client, "REF-6102", status=404, location=place)["detail"].endswith(NONE), place


def test_a_service_outside_the_table_or_without_the_pathway_is_not_booked(client, store):
    store.data["ac_referrals"]["REF-6113"]["service"] = "neurosurgery"
    store.data["ac_referrals"]["REF-6114"]["urgency_on_the_form"] = "two week"
    assert "holds no service of that name" in book(client, "REF-6113", status=409)["detail"]
    assert "gastroenterology does not offer the two week pathway." in book(client, "REF-6114", status=409)["detail"]


def test_after_a_cancellation_by_the_hospital_a_first_appointment_can_be_booked(client, store):
    book(client, "REF-6113")
    store.data["ac_appointments"]["APT-6401"]["state"] = "cancelled by the hospital"
    assert book(client, "REF-6113")["appointment"]["id"] == "APT-6402"


@pytest.mark.parametrize("at", ["", " ", "2026-11-30", "16:00", "2026-11-30T16:00Z", "2026-11-30T16:00+01:00", "2026-11-31T10:00",
                                "2027-02-29T10:00", "2026-12-01T24:00", "2026-12-01T10:60", "soon at 10:00", "2026-12-01T10:30:15",
                                "\u0662026-12-01T10:30", 20261201, None, ["x"], 10 ** 400])
def test_a_time_that_is_not_one_is_refused(client, untouched, at):
    b = book(client, "REF-6113", status=422, at=at)
    assert b["applied"] is False and b["detail"].endswith(NONE)


def test_a_time_is_kept_in_one_form(client, store):
    for at in ("2026-12-01T09:30", "2026-12-01 9:30", "1 Dec 2026 at 09:30", "20261201T09:30:00"):
        assert book(client, "REF-6113", at=at)["appointment"]["at"] == "2026-12-01T09:30"
        client.post("/admin/reset/access", headers=H)
    assert book(client, "REF-6113", at="9999-12-31T23:59")["appointment"]["at"] == "9999-12-31T23:59"
    assert client.get("/access/appointments", headers=H).status_code == 200
    assert client.get("/access/referrals/REF-6113/triage", headers=H).status_code == 200


# ------------------------------------------------------------------ the decision on a referral
def test_a_referral_with_every_criterion_met_is_accepted(client, store):
    b = decide(client, "REF-6101", "PRC-201", urgency="Routine", note="Seen today.")
    assert b["message"] == ("REF-6101 is accepted by PRC-201 Dr Ansel Varro and graded routine. WLE-6331 is open on the "
                            "orthopaedics waiting list, its clock started on 27 Nov 2026, the received date (WL-1).")
    r = ask(client, "/referrals/REF-6101")
    assert (r["status"], r["state"], r["closed_on"]) == ("accepted, on the waiting list", "open", None)
    assert r["decision"] == {"by": "PRC-201", "name": "Dr Ansel Varro", "role": "consultant", "on": TODAY, "decision": "accept",
                             "urgency": "routine", "reason": "", "waiting_list_entry_id": "WLE-6331", "note": "Seen today."}
    e = entry(client, "WLE-6331")
    f = e["added_by_the_organisation"]["figures"]
    assert (f["days_counted"], f["breach_date_written_out"]) == (3, "2 Apr 2027")
    assert e["added_by_the_organisation"]["action_the_rules_give"] == "no action"
    assert set(store.data["ac_waiting_list_entries"]["WLE-6331"]) == set(store.data["ac_waiting_list_entries"]["WLE-6301"])
    assert "WLE-6331" in [x["id"] for x in ask(client, "/waiting-lists/orthopaedics")["items"]]
    note = ask(client, "/referrals/REF-6101/triage")["added_by_the_organisation"]["urgency_note"]
    assert note.endswith("PRC-201 Dr Ansel Varro, consultant, graded the referral routine on 30 Nov 2026.")
    for again in (decide(client, "REF-6101", "PRC-202", 409, urgency="urgent"), back(client, "REF-6101", "PRC-201", 409)):
        assert "already recorded on REF-6101, by PRC-201 Dr Ansel Varro on 30 Nov 2026. It is made once (AU-2)." in again["detail"]
    assert book(client, "REF-6101")["appointment"]["referral_id"] == "REF-6101"


def test_a_referral_is_not_accepted_with_a_criterion_open(client, untouched):
    for rid, who, words in (("REF-6102", "PRC-204", "RC-6 not met: No first appointment is booked"),
                            ("REF-6103", "PRC-203", "RC-4 not met: 2 required items missing"),
                            ("REF-6104", "PRC-201", "RC-8 not met: Another open referral is held"),
                            ("REF-6112", "PRC-202", "RC-8 not met: Another open referral is held"),
                            ("REF-6106", "PRC-207", "RC-3 rules silent: The criteria name referring practices only.")):
        said = decide(client, rid, who, 409, urgency="routine", reason="Seen.")["detail"]
        assert words in said and said.endswith(NONE), rid


def test_the_person_is_a_consultant_of_the_service(client, untouched):
    assert decide(client, "REF-6101", "PRC-203", 409, urgency="routine")["detail"] == (
        "PRC-203 Dr Teodor Brisk is a consultant in cardiology. Under AU-8 this decision belongs to a consultant of the service, "
        "orthopaedics (AU-1). Nothing was changed.")
    for who in ("PRC-220", "PRC-223", "PRC-298", "STF-9901"):
        assert "AU-8" in decide(client, "REF-6101", who, 409, urgency="routine")["detail"], who
        back(client, "REF-6101", who, 409)
    decide(client, "REF-6101", "Dr Ansel Varro", 404, urgency="routine")
    assert decide(client, "REF-6199", "PRC-201", 404, urgency="routine")["detail"].endswith(NONE)


def test_a_referral_decided_before_is_refused(client, untouched):
    for rid, who in (("REF-6120", "PRC-201"), ("REF-6110", "PRC-201"), ("REF-6130", "PRC-203"), ("REF-6194", "PRC-206")):
        for call in (decide(client, rid, who, 409, urgency="routine"), back(client, rid, who, 409)):
            assert "is already decided: its status is " in call["detail"] and "(AU-2)" in call["detail"], rid


def test_statements_that_differ_need_the_reason(client):
    said = decide(client, "REF-6105", "PRC-206", 409, urgency="urgent")["detail"]
    assert said.startswith("The statements of the urgency differ: urgent by the referral form") and "(AU-8)" in said
    decide(client, "REF-6105", "PRC-206", 409, urgency="urgent", reason="\u3164")
    r = decide(client, "REF-6105", "PRC-206", urgency="urgent", reason="Weight loss is recorded.")["referral"]
    assert (r["urgency_on_the_form"], r["urgency_in_the_letter"], r["decision"]["urgency"]) == ("urgent", "routine", "urgent")


def test_a_grading_of_two_week_is_measured_as_one(client, store):
    assert "RC-6 not met: orthopaedics does not offer the two week pathway." in decide(
        client, "REF-6101", "PRC-201", 409, urgency="two week")["detail"]
    ref = store.data["ac_referrals"]["REF-6106"]
    ref.update(referrer_organisation_id="ORG-504", referring_practitioner="Dr Aled Penhallow")
    said = decide(client, "REF-6106", "PRC-254", 409, urgency="two week")["detail"]
    assert "RC-4 not met: 1 required item missing from REF-6106: the two week pathway form." in said and "RC-6 not met" in said
    ref["items_attached"].append({"item": "the two week pathway form", "detail": "attached", "dated": None})
    book(client, "REF-6106")
    decide(client, "REF-6106", "PRC-254", urgency="two week")
    assert measured(client, "REF-6106")["RC-6"]["standing"] == "met"


def test_a_return_closes_the_referral_and_cancels_its_booking(client, store):
    assert "cancelled_because" not in book(client, "REF-6103", note="by phone")["appointment"]
    b = back(client, "REF-6103", "PRC-229", reason="Two items are missing.")
    assert b["message"] == ("REF-6103 is returned to the referrer by PRC-229 Dr Elodie Fenn and closed on 30 Nov 2026. Its booking "
                            "is cancelled: APT-6401.")
    r = ask(client, "/referrals/REF-6103")
    assert (r["status"], r["state"], r["closed_on"]) == ("closed, returned to the referrer", "closed", TODAY)
    assert r["decision"]["reason"] == "Two items are missing." and r["decision"]["cancelled_appointment_ids"] == ["APT-6401"]
    a = ask(client, "/appointments/APT-6401")
    assert (a["state"], a["note"], a["cancelled_because"]) == (
        "cancelled by the hospital", "by phone", "REF-6103 was returned to the referrer on 30 Nov 2026.")
    assert "is not open" in book(client, "REF-6103", status=409)["detail"]
    assert "It is made once (AU-2)" in decide(client, "REF-6103", "PRC-203", 409, urgency="routine")["detail"]
    assert not [e for e in store.data["ac_waiting_list_entries"].values() if e["referral_id"] == "REF-6103"]


def test_the_triage_of_a_decided_referral_says_how_it_was_decided(client):
    def sentence(rid):
        return ask(client, f"/referrals/{rid}/triage")["added_by_the_organisation"].get("decision_sentence")

    assert [sentence(rid) for rid in ("REF-6101", "REF-6103", "REF-6110", "REF-6120")] == [None] * 4
    decide(client, "REF-6101", "PRC-201", urgency="routine")
    back(client, "REF-6103", "PRC-203")
    assert sentence("REF-6101") == ("REF-6101 is decided: accepted and graded routine, by PRC-201 Dr Ansel Varro, consultant, on "
                                    "30 Nov 2026. Nothing is left to propose.")
    assert "REF-6103 is decided: returned to the referrer, by PRC-203" in sentence("REF-6103")


# ------------------------------------------------------------------ work that crosses the records
def test_one_of_two_open_referrals_is_returned_and_the_other_accepted(client):
    decide(client, "REF-6112", "PRC-201", 409, urgency="routine")
    back(client, "REF-6104", "PRC-201", reason="REF-6112 asks for the same.")
    x = measured(client, "REF-6112")
    assert x["RC-8"]["sentence"] == ("No other open orthopaedics referral is held for PAT-1105. REF-6104, an earlier orthopaedics "
                                     "referral, closed on 30 Nov 2026, does not count.")
    b = decide(client, "REF-6112", "PRC-201", urgency="routine")
    assert b["waiting_list_entry"]["id"] == "WLE-6331" and entry(client, "WLE-6331")["flag_kind"] == "safeguarding"


def test_the_later_of_two_referrals_is_named_as_the_later(client):
    back(client, "REF-6112", "PRC-201")
    assert "REF-6112, a later orthopaedics referral, closed on 30 Nov 2026, does not count." in (
        measured(client, "REF-6104")["RC-8"]["sentence"])
    decide(client, "REF-6104", "PRC-202", urgency="routine")


def test_a_two_week_referral_is_booked_and_then_accepted(client):
    decide(client, "REF-6102", "PRC-204", 409, urgency="two week")
    book(client, "REF-6102")
    b = decide(client, "REF-6102", "PRC-204", urgency="two week")
    assert b["waiting_list_entry"]["service"] == "breast clinic" and b["waiting_list_entry"]["clock_start"] == "2026-11-16"


def test_the_referrals_that_arrive(client):
    for _ in range(3):
        client.post("/admin/simulate/referral", headers=H)
    decide(client, "REF-6170", "PRC-208", urgency="routine")
    decide(client, "REF-6172", "PRC-203", 409, urgency="urgent")
    book(client, "REF-6171", "2026-12-15", 409)
    book(client, "REF-6171", "2026-12-14")
    decide(client, "REF-6171", "PRC-207", urgency="two week")


# ------------------------------------------------------------------ a clock restarted
def test_a_clock_is_restarted_from_the_missed_appointment_once(client, store):
    b = restart(client, "WLE-6305", "apt-6206", note="His carer was told.")
    assert b["message"] == (
        "The clock of WLE-6305 is restarted from 21 Oct 2026, the date of the missed appointment APT-6206, by PRC-201 Dr Ansel "
        "Varro. 40 days counted, 5 weeks waited, 12 weeks to breach. The breach date is 24 Feb 2027, 86 days after the day of the "
        "read.")
    e = entry(client, "WLE-6305")
    a = e["added_by_the_organisation"]
    f = a["figures"]
    assert (f["days_counted"], f["weeks_waited"], f["weeks_to_breach"], f["breach_date_written_out"]) == (40, 5, 12, "24 Feb 2027")
    assert (e["clock_start"], e["clock_restarted_from"]) == ("2026-09-01", "2026-10-21")
    assert e["clock_restart"]["appointment_id"] == "APT-6206" and e["clock_restart"]["reason"] == "No reply to two calls."
    assert a["action_the_rules_give"] == "no action" and "restart_figures" not in a
    assert a["clock_start_sentence"] == (
        "The clock start held on WLE-6305, 1 Sep 2026, is the received date of REF-6124. The clock was restarted from 21 Oct "
        "2026, the date of the missed appointment APT-6206, by PRC-201 Dr Ansel Varro on 30 Nov 2026, and the days are counted "
        "from that date (WL-5).")
    listed = {x["id"]: x for x in ask(client, "/waiting-lists/orthopaedics")["items"]}["WLE-6305"]
    assert listed["added_by_the_organisation"] == a
    kept = copy.deepcopy(store.data)
    said = restart(client, "WLE-6305", "APT-6206", 409, decided_by="PRC-202")["detail"]
    assert "A clock restart is already recorded on WLE-6305, by PRC-201 Dr Ansel Varro on 30 Nov 2026." in said
    assert store.data == kept


def test_a_restart_the_rules_do_not_give_is_refused(client, untouched):
    assert restart(client, "WLE-6303", "APT-6203", 409)["detail"] == (
        "APT-6203 on 1 Oct 2026 was cancelled by the hospital. A cancellation by the hospital neither pauses nor restarts the "
        "clock (WL-5). Nothing was changed.")
    assert "APT-6207 on 7 Sep 2026 is recorded as attended." in restart(client, "WLE-6306", "APT-6207", 409)["detail"]
    assert "is not an appointment of REF-6125" in restart(client, "WLE-6306", "APT-6206", 409)["detail"]
    assert "belongs to a consultant of the service, orthopaedics" in restart(
        client, "WLE-6305", "APT-6206", 409, decided_by="PRC-203")["detail"]
    assert "AU-16" in restart(client, "WLE-6305", "APT-6206", 409, decided_by="PRC-221")["detail"]
    for wid, apt, who in (("WLE-6399", "APT-6206", "PRC-201"), ("WLE-6305", "APT-6299", "PRC-201"),
                          ("WLE-6305", "OPA-7301", "PRC-201"), ("WLE-6305", "APT-6206", "PRC-999")):
        assert restart(client, wid, apt, 404, decided_by=who)["detail"].endswith(NONE)


def test_a_restart_waits_for_a_record_to_settle_and_for_a_reason_recorded(client, store):
    entries, apts = store.data["ac_waiting_list_entries"], store.data["ac_appointments"]
    apts["APT-6209"]["state"] = apts["APT-6210"]["state"] = "did not attend"
    said = restart(client, "WLE-6308", "APT-6209", 409)["detail"]
    assert "Both stand; neither is chosen. That is settled before a restart is decided (WL-8)." in said
    assert "(WL-2)" in restart(client, "WLE-6309", "APT-6210", 409)["detail"]
    apts["APT-6206"]["reason_given"] = "in hospital that day"
    assert "A reason is recorded for APT-6206" in restart(client, "WLE-6305", "APT-6206", 409)["detail"]
    apts["APT-6206"].pop("reason_given")
    apts["APT-6299"] = {**apts["APT-6206"], "id": "APT-6299", "at": "2026-11-10T09:00"}
    assert "is from APT-6299 on 10 Nov 2026" in restart(client, "WLE-6305", "APT-6206", 409)["detail"]
    entries["WLE-6305"]["status"] = "closed"
    assert "is not open" in restart(client, "WLE-6305", "APT-6299", 409)["detail"]
    entries["WLE-6305"].update(status="open", clock_restarted_from="2026-10-21")
    assert "was already restarted, from 21 Oct 2026" in restart(client, "WLE-6305", "APT-6299", 409)["detail"]


def test_a_pause_after_the_restart_still_counts(client, store):
    e = store.data["ac_waiting_list_entries"]["WLE-6305"]
    e["pauses"] = [{"asked_by": "the patient", "reason": "away", "starts_on": "2026-10-11", "ends_on": "2026-10-31"}]
    f = restart(client, "WLE-6305", "APT-6206")["figures"]
    assert (f["calendar_days"], f["days_paused"], f["days_counted"], f["breach_date"]) == (40, 10, 30, "2027-03-06")


# ------------------------------------------------------------------ odd bodies, reset, every day
CALLS = {
    "/referrals/REF-6113/appointments": ({"booked_by": "PRC-220", "at": "2026-12-01T09:00", "location": "CLN-41"},
                                         ("booked_by", "at", "location")),
    "/referrals/REF-6113/decision": ({"decided_by": "PRC-203", "decision": "accept", "urgency": "routine"},
                                     ("decided_by", "decision", "urgency")),
    "/waiting-list-entries/WLE-6305/clock-restart": (
        {"decided_by": "PRC-201", "appointment_id": "APT-6206", "reason": "No reply."}, ("decided_by", "appointment_id", "reason")),
}


@pytest.mark.parametrize("path", CALLS)
def test_a_misshapen_body_is_refused_and_changes_nothing(client, untouched, path):
    good, needed = CALLS[path]
    odd = [{}, [], "text", None, 7]
    odd += [{**good, field: x} for field in needed for x in (*BLANKS, None, 7, 1.5, True, [], {}, 10 ** 400, "\ud800", "A\ud800")]
    odd += [{k: v for k, v in good.items() if k != field} for field in needed] + [{**good, "amount": 1}, {**good, "note": 5}]
    for body in odd:
        r = client.post(f"/access{path}", headers={**H, "Content-Type": "application/json"},
                        content=json.dumps(body))  # a lone surrogate is sent as its escape
        assert r.status_code == 422 and r.json()["applied"] is False, (ascii(body), r.text)
        if isinstance(body, dict) and "amount" not in body:
            assert r.json()["detail"].endswith(NONE), (ascii(body), r.text)
    assert client.post(f"/access{path}", headers={**H, "Content-Type": "application/json"}, content=b"{").status_code == 422


def test_what_each_decision_needs(client, untouched):
    said = decide(client, "REF-6101", "PRC-201", 422)["detail"]
    assert "is needed to accept it" in said and said.endswith(NONE)
    said = back(client, "REF-6101", "PRC-201", 422, reason=" ")["detail"]
    assert "the reason is needed to return a referral" in said and said.endswith(NONE)
    said = back(client, "REF-6101", "PRC-201", 422, urgency="routine")["detail"]
    assert "Leave the urgency out" in said and said.endswith(NONE)
    decide(client, "REF-6101", "PRC-201", 422, urgency="soon")
    decide(client, "REF-6101", "PRC-201", 422, decision="reject")


def test_a_change_touches_its_own_records_and_a_reset_puts_them_back(client, store):
    fresh = build_all(date.fromisoformat(TODAY))
    book(client, "REF-6102")
    decide(client, "REF-6101", "PRC-201", urgency="routine")
    back(client, "REF-6104", "PRC-201")
    restart(client, "WLE-6305", "APT-6206")
    for name, records in fresh.items():
        if name not in ("ac_appointments", "ac_referrals", "ac_waiting_list_entries"):
            assert store.data[name] == records, name
    moved = {k for name in ("ac_appointments", "ac_referrals", "ac_waiting_list_entries") for k, v in store.data[name].items()
             if fresh[name].get(k) != v}
    assert moved == {"APT-6401", "WLE-6331", "REF-6101", "REF-6104", "WLE-6305"}
    assert client.get("/admin/changes", headers=H).json()["changed"] is True
    client.post("/admin/reset/access", headers=H)
    assert store.data == fresh and book(client, "REF-6102")["appointment"]["id"] == "APT-6401"


def test_the_scenarios_page_names_the_changes_and_their_cases():
    text = (Path(__file__).resolve().parent.parent / "scenarios" / "access.md").read_text(encoding="utf-8")
    section = text[text.index("### Changes made by named staff"):]
    for word in ("book_first_appointment", "decide_referral", "restart_waiting_list_clock", "AU-7", "AU-8", "AU-16", "APT-6401",
                 "WLE-6331", "REF-6101", "REF-6102", "REF-6103", "REF-6104", "REF-6105", "REF-6106", "REF-6110", "REF-6112",
                 "REF-6113", "REF-6120", "REF-6124", "REF-6171", "WLE-6303", "WLE-6305", "WLE-6306", "2 Apr 2027", "24 Feb 2027"):
        assert word in section, word


@pytest.mark.parametrize("day", DAYS)
def test_every_planted_case_stands_on_every_day(day):
    with TestClient(create_app(make_env(HEALTH_TODAY=day))) as client:
        said = book(client, "REF-6102", plus(day, 1), 409)["detail"]
        assert f"{long_date(plus(day, 1))} is after the last day to book" in said
        book(client, "REF-6102", plus(day, -1), 409)
        book(client, "REF-6110", day, 409)
        book(client, "REF-6113", plus(day, 30))
        decide(client, "REF-6102", "PRC-204", 409, urgency="two week")
        book(client, "REF-6102", day)
        decide(client, "REF-6102", "PRC-204", urgency="two week")
        decide(client, "REF-6101", "PRC-203", 409, urgency="routine")
        wid = decide(client, "REF-6101", "PRC-201", urgency="routine")["waiting_list_entry"]["id"]
        a = entry(client, wid)["added_by_the_organisation"]
        assert (a["figures"]["days_counted"], a["figures"]["breach_date"], a["action_the_rules_give"]) == (
            3, plus(day, 123), "no action")
        for rid, who in (("REF-6103", "PRC-203"), ("REF-6104", "PRC-201"), ("REF-6112", "PRC-201"), ("REF-6106", "PRC-207"),
                         ("REF-6120", "PRC-201"), ("REF-6105", "PRC-206")):
            decide(client, rid, who, 409, urgency="routine")
        decide(client, "REF-6105", "PRC-206", urgency="routine", reason="As the letter says.")
        back(client, "REF-6103", "PRC-203")
        back(client, "REF-6104", "PRC-201")
        decide(client, "REF-6112", "PRC-201", urgency="routine")
        restart(client, "WLE-6303", "APT-6203", 409)
        restart(client, "WLE-6306", "APT-6207", 409)
        f = restart(client, "WLE-6305", "APT-6206")["figures"]
        assert (f["days_counted"], f["weeks_waited"], f["weeks_to_breach"], f["breach_date"]) == (40, 5, 12, plus(day, 86))
        restart(client, "WLE-6305", "APT-6206", 409)

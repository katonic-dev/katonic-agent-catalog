"""The five changes of the quality system, made in the name of a member of staff: a request for privileges decided, the harm
level of record set, a candour conversation recorded, a serious incident report sent, a complaint's acknowledgement sent. Every
row of the tables in scenarios/quality.md and scenarios/quality-complaints.md, every refusal, what the reads show afterwards,
the two arrivals, and the same answers on days to the end of 2028."""
import copy
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from health_demo.app import create_app
from health_demo.seed import build_all
from health_demo.seed_common import add_working_days, long_date
from health_demo.seed_complaints import day_whose_last_date_is_near
from health_demo.seed_registry import years_before
from health_demo.systems.quality_changes import months_after
from conftest import H, TODAY, make_env

ROOT = Path(__file__).resolve().parent.parent
BLANKS = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
NOT_CHANGED, NOT_SENT = "Nothing was changed.", "Nothing was sent."
DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-09", "2027-04-01", "2027-04-03", "2027-08-31",
        "2027-11-30", "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-09-30", "2028-12-31")
SAFETY = "for the complaints manager, a safety concern to pass to the patient safety manager"
READY = "for the complaints manager, an acknowledgement ready to check"

DECIDE = {"decided_by": "STF-9906", "decision": "grant", "last_day": "2029-11-30"}
DECLINE = {"decided_by": "STF-9906", "decision": "decline", "reason": "Three cases short."}
LEVEL = {"set_by": "STF-9905", "level": "moderate", "grounds": "The X-ray report records a fracture."}
TALK = {"recorded_by": "PRC-213", "held_on": TODAY, "held_with": "the patient"}
REPORT = {"sent_by": "STF-9905"}
SEND = {"sent_by": "STF-9907"}


def get(client, path, status=200):
    r = client.get(f"/quality{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def ask(client, path, body, status=200, **extra):
    r = client.post(f"/quality{path}", headers=H, json={**body, **extra})
    assert r.status_code == status, r.text
    b = r.json()
    if status != 200:
        assert b["applied"] is False and b["detail"].endswith(NOT_SENT if path.endswith(("board-report", "send")) else NOT_CHANGED)
        return b["detail"]
    assert b["applied"] is True and b["kind"] == "change"
    return b


def decide(client, cid, body=DECIDE, status=200, **extra):
    return ask(client, f"/credentialing-files/{cid}/decision", body, status, **extra)


def level(client, iid, status=200, **extra):
    return ask(client, f"/incidents/{iid}/harm-level", LEVEL, status, **extra)


def talk(client, iid, status=200, **extra):
    return ask(client, f"/incidents/{iid}/candour-conversation", TALK, status, **extra)


def report(client, iid, status=200, **extra):
    return ask(client, f"/incidents/{iid}/board-report", REPORT, status, **extra)


def send(client, cid, status=200, **extra):
    return ask(client, f"/complaints/{cid}/acknowledgements/send", SEND, status, **extra)


def review(client, iid):
    return get(client, f"/incidents/{iid}/review")["added_by_the_organisation"]


def ch1(client, cid):
    return get(client, f"/complaints/{cid}/acknowledgement-check")["added_by_the_organisation"]["rows"][0]


def save_review(client, iid):
    r = client.post(f"/quality/incidents/{iid}/reviews", headers=H, json={
        "rows": [{"point": "actuality", "what_the_records_show": "Actual.", "mark": "actual"}],
        "proposal": "for the patient safety manager, a serious incident to report"})
    assert r.status_code == 200, r.text


def save_letter(client, cid, letter="Dear reader, thank you for your complaint.", concern=False):
    r = client.post(f"/quality/complaints/{cid}/acknowledgements", headers=H, json={
        "rows": [{"item": "CH-4 Safety", "what_the_records_show": "As read.",
                  "mark": "safety concern" if concern else "none stated"}],
        "proposal": SAFETY if concern else READY, "acknowledgement": letter})
    assert r.status_code == 200, r.text


def simulate(client, kind, times=1):
    for _ in range(times):
        made = client.post(f"/admin/simulate/{kind}", headers=H).json()
    return made["item_id"]


def plus(day, n):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


class Untouched:
    """Between the start and the end of the block neither the data nor a counter changes."""

    def __init__(self, store):
        self.store = store

    def __enter__(self):
        self.held = copy.deepcopy(self.store.data), dict(self.store.counters)

    def __exit__(self, kind, *_):
        if kind is None:
            assert (self.store.data, dict(self.store.counters)) == self.held


# ------------------------------------------------------------------ a request for privileges
def test_a_grant_writes_the_register_and_closes_the_file(client, store):
    before = copy.deepcopy(store.data)
    b = decide(client, "crd-9301", note="Agreed at the November meeting.")
    f = b["credentialing_file"]
    assert (f["state"], f["decided_on"]) == ("decided by the credentials committee", TODAY)
    assert f["decision"] == {"by": "STF-9906", "name": "Soren Valcke", "role": "chair of the credentials committee", "on": TODAY,
                             "decision": "grant", "last_day": "2029-11-30", "reason": "", "note": "Agreed at the November meeting."}
    rows = get(client, "/privileges?practitioner_id=PRC-241")["items"]
    assert [(g["procedure_code"], g["first_day"], g["last_day"], g["granted_through"], g["held_today"]) for g in rows] == [
        ("HX-PE420", "2023-12-31", "2029-11-30", "CRD-9301", True), ("HX-PE425", "2023-12-31", "2029-11-30", "CRD-9301", True)]
    assert "supervisor_id" not in rows[0]  # a renewal has no supervised period
    assert "granted to 30 Nov 2029 in the privileges register" in get(
        client, "/credentialing-files/CRD-9301/check")["added_by_the_organisation"]["requirement_measures"][0]["sentence"]
    assert b["message"] == ("CRD-9301 is granted by STF-9906 Soren Valcke, chair of the credentials committee. PRC-241 Dr Oona "
                            "Fairlie holds gastroscopy (HX-PE420) and colonoscopy (HX-PE425) to 30 Nov 2029, granted through CRD-9301.")
    assert {k for k in store.data if store.data[k] != before[k]} == {"ql_credentialing_files", "ql_privileges"}
    with Untouched(store):
        for body in (DECIDE, DECLINE):
            assert "A decision is already recorded on CRD-9301, by STF-9906 Soren Valcke on 30 Nov 2026" in decide(
                client, "CRD-9301", body, 409)
    client.post("/admin/reset/quality", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_last_day_is_no_more_than_three_years_on_and_not_in_the_past(client, store):
    with Untouched(store):
        assert "more than 3 years after the decision. The furthest last day is 30 Nov 2029 (AU-6)" in decide(
            client, "CRD-9301", status=409, last_day="1 Dec 2029")
        assert "is before the day of the decision, 30 Nov 2026" in decide(client, "CRD-9301", status=409, last_day="2026-11-29")
        assert "more than 3 years" in decide(client, "CRD-9301", status=409, last_day="9999-12-31")
    assert decide(client, "CRD-9301", last_day=TODAY)["privileges"][0]["last_day"] == TODAY


def test_a_file_that_is_not_ready_is_neither_granted_nor_declined(client, store):
    with Untouched(store):
        for cid, said in (("CRD-9303", "CP-2 not met: The indemnity cover ended on 18 Nov 2026"),
                          ("CRD-9304", "Both stand; neither is chosen (CP-9)"), ("CRD-9305", "CP-1 rules silent: "),
                          ("CRD-9311", "on 1 Oct 2026. It is made once (AU-2)")):
            assert said in decide(client, cid, status=409) and said in decide(client, cid, DECLINE, 409)
        said = decide(client, "CRD-9302", status=409)
        assert "only with every requirement met (AU-6). CP-5 not met: 27 cases" in said and "3 short" in said


def test_a_document_that_is_out_of_date_or_missing_stops_a_decline_too(client, store):
    training = store.data["ql_credentialing_files"]["CRD-9301"]["training"][0]
    training["expires_on"] = "2026-11-29"
    with Untouched(store):
        for body in (DECIDE, DECLINE):
            said = decide(client, "CRD-9301", body, 409)
            assert f"CP-3 not met: The {training['course']} training certificate ended on 29 Nov 2026" in said and "(AU-6)" in said
    training["expires_on"] = TODAY  # in date on its last day
    decide(client, "CRD-9301", DECLINE)
    references = store.data["ql_credentialing_files"]["CRD-9302"]["references"]
    second = references.pop()
    with Untouched(store):
        for body in (DECIDE, DECLINE):
            assert "CP-8 missing: 1 reference received and signed of the 2 needed" in decide(client, "CRD-9302", body, 409)
    references.append({**second, "signed": False})
    with Untouched(store):
        assert "CP-8 not met: 1 reference received and signed of the 2 needed" in decide(client, "CRD-9302", DECLINE, 409)
    references[-1] = second
    decide(client, "CRD-9302", DECLINE)


def test_a_file_decided_by_the_chair_has_no_proposal_left(client, store):
    def check(cid):
        return get(client, f"/credentialing-files/{cid}/check")["added_by_the_organisation"]

    before = {cid: check(cid) for cid in ("CRD-9301", "CRD-9302", "CRD-9311")}
    assert all(a["proposal_the_rules_give"] and "decision_sentence" not in a for a in before.values())
    decide(client, "CRD-9301")
    decide(client, "CRD-9302", DECLINE)
    for cid, how in (("CRD-9301", "granted to 30 Nov 2029"), ("CRD-9302", "declined")):
        a = check(cid)
        assert a["proposal_the_rules_give"] is None
        assert a["decision_sentence"] == (f"{cid} is decided: {how}, by STF-9906 Soren Valcke, chair of the credentials committee, on "
                                          "30 Nov 2026. Nothing is left to propose.")
    assert check("CRD-9311") == before["CRD-9311"]  # decided before, with no record of who decided


def test_a_request_short_of_cases_is_declined_and_the_register_stays(client, store):
    register = copy.deepcopy(store.data["ql_privileges"])
    b = decide(client, "CRD-9302", DECLINE)
    assert b["privileges"] == [] and b["credentialing_file"]["decision"]["reason"] == "Three cases short."
    assert store.data["ql_privileges"] == register and "Knee joint replacement (HX-PK210) is not granted" in b["message"]
    assert "already recorded" in decide(client, "CRD-9302", DECLINE, 409)


def test_a_first_request_is_granted_with_its_supervised_months(client, store):
    cid = simulate(client, "privileges-request", 4)
    assert cid == "CRD-9373"
    with Untouched(store):
        assert "before 30 May 2027, when the 6 supervised months of a first request end (CP-7)" in decide(
            client, cid, status=409, last_day="2027-05-29")
    b = decide(client, cid)
    assert b["privileges"] == [{"practitioner_id": "PRC-242", "procedure_code": "HX-PK210", "privilege": "knee joint replacement",
                                "first_day": TODAY, "last_day": "2029-11-30", "granted_through": "CRD-9373",
                                "supervisor_id": "PRC-201", "supervised_to": "2027-05-30"}]
    assert "supervised by PRC-201 Dr Ansel Varro to 30 May 2027, 6 months (CP-7)" in b["message"]
    second = simulate(client, "privileges-request", 4)  # the same practitioner asks the same privilege as a first request again
    assert second == "CRD-9377"
    with Untouched(store):
        assert "PRC-242 Dr Casimir Vell already holds knee joint replacement (HX-PK210) to 30 Nov 2029" in decide(
            client, second, status=409)


def test_the_body_of_a_decision_on_privileges(client, store):
    with Untouched(store):
        assert "last_day: the last day is needed" in decide(client, "CRD-9301", status=422, last_day=None)
        assert "has no last day" in decide(client, "CRD-9302", DECLINE, 422, last_day="2029-11-30")
        for blank in BLANKS:
            assert "the reason is needed" in decide(client, "CRD-9302", DECLINE, 422, reason=blank)
        decide(client, "CRD-9301", status=422, decision="hold")
        decide(client, "CRD-9301", status=422, last_day="2029-02-30")


def test_six_months_after_a_day():
    assert months_after("2026-11-30", 6) == "2027-05-30" and months_after("2027-08-31", 6) == "2028-02-29"
    assert months_after("2026-06-30", 6) == "2026-12-30" and years_before("2028-02-29", -3) == "2031-02-28"


# ------------------------------------------------------------------ the harm level of record
def test_the_level_of_record_settles_the_two_levels_and_the_clock_follows_it(client, store):
    before = copy.deepcopy(store.data)
    b = level(client, "INC-9103")
    r = b["incident"]
    assert (r["harm_level_of_record"]["level"], r["harm_level_of_record"]["by"], r["harm_level_of_record"]["on"]) == (
        "moderate", "STF-9905", TODAY)
    assert (r["harm_by_reporter"]["level"], r["harm_by_reviewer"]["level"], r["status"]) == ("low", "moderate", "reviewed")
    a = review(client, "INC-9103")
    s = a["standing_by_row"]
    assert (s["harm by the reporter"], s["harm by the reviewer"], s["candour"]) == ("recorded", "recorded", "due")
    assert a["harm_differ_sentence"] is None and a["proposal_the_rules_give"] == "for the patient safety manager, a candour conversation due"
    assert a["candour"]["sentence"].startswith("The clock runs from 26 Nov 2026") and "duty applies" not in a["candour"]["sentence"]
    assert "The level of record is moderate, set by STF-9905 Petra Lindholm on 30 Nov 2026 (AU-9)." in a["review_rows"][2]["sentence"]
    assert {k for k in store.data if store.data[k] != before[k]} == {"ql_incidents"}
    assert [k for k in store.data["ql_incidents"] if store.data["ql_incidents"][k] != before["ql_incidents"][k]] == ["INC-9103"]
    with Untouched(store):
        assert "A harm level of record is already recorded on INC-9103, by STF-9905 Petra Lindholm" in level(
            client, "INC-9103", 409, level="low")


def test_a_low_level_of_record_starts_no_clock(client):
    b = level(client, "INC-9103", level="low")
    a = review(client, "INC-9103")
    assert a["candour"]["sentence"] == "The level of record is low: no candour clock starts (IF-4)." and a["candour"]["sentence"] in b["message"]
    assert a["proposal_the_rules_give"] == "for the patient safety manager, review and close"
    assert "No candour conversation is due on INC-9103. The level of record is low" in talk(client, "INC-9103", 409)


def test_a_severe_level_of_record_makes_a_serious_incident(client):
    level(client, "INC-9101", level="severe")
    assert review(client, "INC-9101")["serious_incident"]["standing"] == "overdue"  # detected 24 Nov, last date 26 Nov 2026
    save_review(client, "INC-9101")
    assert "gives the reason it is late (AU-11)" in report(client, "INC-9101", 409)
    b = report(client, "INC-9101", reason_late="The level was set on 30 Nov 2026.")
    assert "after the last date. The reason given: The level was set on 30 Nov 2026." in b["message"]
    assert review(client, "INC-9101")["proposal_the_rules_give"] == "for the patient safety manager, a candour conversation due"


def test_a_level_set_after_a_report_or_a_conversation_hides_neither(client):
    save_review(client, "INC-9104")
    report(client, "INC-9104")
    talk(client, "INC-9104")
    level(client, "INC-9104", level="low")
    a = review(client, "INC-9104")
    assert a["candour"]["sentence"].endswith("A candour conversation is recorded on 30 Nov 2026 by PRC-213 Rosa Tennick.")
    assert a["serious_incident"]["sentence"].endswith("No Board report is due. A report is recorded on 30 Nov 2026.")
    assert a["proposal_the_rules_give"] == "for the patient safety manager, review and close"


def test_where_no_level_of_record_is_set(client, store):
    simulate(client, "incident-reported", 3)
    with Untouched(store):
        assert "a near miss is an incident with no harm (IF-1)" in level(client, "INC-9102", 409)
        assert "holds nothing on an incident to a person who is not a patient" in level(client, "INC-9105", 409)
        assert "INC-9112 is closed" in level(client, "INC-9112", 409)
        assert "The reviewer has recorded no harm level on INC-9172" in level(client, "INC-9172", 409)
        for blank in BLANKS:
            level(client, "INC-9103", 422, grounds=blank)
        for word in ("graded", "", None, 3):
            level(client, "INC-9103", 422, level=word)
    assert level(client, "INC-9102", level="none")["incident"]["harm_level_of_record"]["level"] == "none"


# ------------------------------------------------------------------ the candour conversation
def test_a_conversation_recorded_is_met_and_the_review_can_close(client, store):
    before = copy.deepcopy(store.data)
    b = talk(client, "INC-9101", held_with="the patient and her daughter", note="In the day room.")
    assert b["incident"]["candour_conversation"] == {
        "on": TODAY, "by": "PRC-213", "with": "the patient and her daughter", "name": "Rosa Tennick", "role": "ward manager",
        "recorded_on": TODAY, "reason_late": "", "note": "In the day room."}
    a = review(client, "INC-9101")
    assert a["candour"]["standing"] == "met" and "in time." in a["candour"]["sentence"] and a["candour"]["sentence"] in b["message"]
    assert a["proposal_the_rules_give"] == "for the patient safety manager, review and close"
    assert [k for k in store.data["ql_incidents"] if store.data["ql_incidents"][k] != before["ql_incidents"][k]] == ["INC-9101"]
    with Untouched(store):
        assert "already recorded on INC-9101, by PRC-213 Rosa Tennick on 30 Nov 2026" in talk(client, "INC-9101", 409)
    assert talk(client, "INC-9104", recorded_by="PRC-201")["incident"]["candour_conversation"]["role"] == "consultant"


def test_the_day_a_conversation_was_held(client, store):
    with Untouched(store):
        assert "23 Nov 2026 is before 24 Nov 2026, the day the incident was detected (AU-10)" in talk(
            client, "INC-9101", 409, held_on="2026-11-23")
        assert "1 Dec 2026 is after 30 Nov 2026, the day of recording" in talk(client, "INC-9101", 409, held_on="1 Dec 2026")
        talk(client, "INC-9101", 422, held_on="2026-11-31")
    assert talk(client, "INC-9101", held_on="20261124")["incident"]["candour_conversation"]["on"] == "2026-11-24"


def test_where_no_conversation_is_due(client, store):
    with Untouched(store):
        assert "A near miss starts no candour clock (IF-4)" in talk(client, "INC-9102", 409)
        assert "Whether the candour duty and the Board report apply cannot be told" in talk(client, "INC-9105", 409)
        assert "already recorded on INC-9115, by PRC-218 on 5 Nov 2026" in talk(client, "INC-9115", 409)
        assert "INC-9112 is closed" in talk(client, "INC-9112", 409)
        for blank in BLANKS:
            talk(client, "INC-9101", 422, held_with=blank)


def test_a_conversation_can_be_recorded_before_the_two_levels_are_settled(client):
    talk(client, "INC-9103")
    a = review(client, "INC-9103")
    assert a["candour"]["standing"] == "met" and a["proposal_the_rules_give"] == "for the patient safety manager, the records disagree"
    level(client, "INC-9103")
    assert review(client, "INC-9103")["proposal_the_rules_give"] == "for the patient safety manager, review and close"


def test_a_conversation_on_its_last_date_is_in_time_and_one_after_it_says_why(client, store):
    iid = simulate(client, "incident-reported", 5)
    assert iid == "INC-9174" and review(client, iid)["candour"]["facts"]["last_date"] == TODAY
    assert review(client, iid)["candour"]["standing"] == "due" and review(client, iid)["earlier_incidents"]["incidents"] == []
    held = copy.deepcopy(store.data["ql_incidents"][iid])
    assert "on or before the last date: in time." in talk(client, iid)["message"]
    # the same incident detected on 12 Nov 2026: its last date is 27 Nov 2026
    store.data["ql_incidents"][iid] = {**held, "occurred_at": "2026-11-12T06:40", "detected_at": "2026-11-12T06:40"}
    assert review(client, iid)["candour"]["facts"]["last_date"] == "2026-11-27"
    with Untouched(store):
        for blank in ("", "\u200b"):
            assert "is after the last date, 27 Nov 2026" in talk(client, iid, 409, reason_late=blank)
    b = talk(client, iid, reason_late="The patient was away.")
    assert "after the last date. The reason given: The patient was away." in b["message"]
    assert review(client, iid)["candour"]["standing"] == "overdue"
    assert review(client, iid)["proposal_the_rules_give"] == "for the patient safety manager, review and close"


# ------------------------------------------------------------------ the Board report
def test_a_board_report_goes_from_a_saved_review(client, store):
    with Untouched(store):
        assert "No incident review is saved on INC-9104" in report(client, "INC-9104", 409)
    save_review(client, "INC-9104")
    with Untouched(store):
        assert "no saved incident review with version 2" in report(client, "INC-9104", 409, draft_version=2)
        for odd in (0, -1, True, "two", 1.5, 10 ** 30):
            report(client, "INC-9104", 409 if odd == 10 ** 30 else 422, draft_version=odd)
    b = report(client, "INC-9104", draft_version=1)
    held = b["incident"]["board_report"]
    assert (held["by"], held["on"], held["draft_version"], held["sent_to"]) == (
        "STF-9905", TODAY, 1, "the Meridia Patient Safety Board")
    a = review(client, "INC-9104")
    assert (a["serious_incident"]["standing"], a["candour"]["standing"]) == ("met", "due")
    assert "A report is recorded on 30 Nov 2026, on or before the last date: in time." in a["serious_incident"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the patient safety manager, a candour conversation due"
    assert "simulated" in b["message"]
    with Untouched(store):
        assert "A Board report is already recorded on INC-9104, by STF-9905 Petra Lindholm" in report(client, "INC-9104", 409)
    talk(client, "INC-9104")
    assert review(client, "INC-9104")["proposal_the_rules_give"] == "for the patient safety manager, review and close"


def test_where_no_board_report_goes(client, store):
    save_review(client, "INC-9101")
    with Untouched(store):
        assert "Not a serious incident" in report(client, "INC-9101", 409)
        assert "holds nothing on an incident to a person who is not a patient" in report(client, "INC-9105", 409)
        assert "INC-9112 is closed" in report(client, "INC-9112", 409)


# ------------------------------------------------------------------ the acknowledgement of a complaint
def test_an_acknowledgement_is_sent_from_a_saved_draft(client, store):
    with Untouched(store):
        assert "No complaint acknowledgement is saved on CMP-9401" in send(client, "CMP-9401", 409)
    save_letter(client, "CMP-9401", "Dear Hester Quinlan, first.")
    save_letter(client, "CMP-9401", "Dear Hester Quinlan, second.")
    with Untouched(store):
        assert "no saved complaint acknowledgement with version 3" in send(client, "CMP-9401", 409, draft_version=3)
    b = send(client, "CMP-9401", draft_version=1)
    c = b["complaint"]
    assert c["acknowledged_on"] == TODAY and c["acknowledgement_sent"]["letter"] == "Dear Hester Quinlan, first."
    assert (c["acknowledgement_sent"]["by"], c["acknowledgement_sent"]["draft_version"], c["acknowledgement_sent"]["passed_to"]) == (
        "STF-9907", 1, None)
    row = ch1(client, "CMP-9401")
    assert row["standing"] == "sent" and row["facts"]["late"] is False and row["sentence"] == (
        "Received on 26 Nov 2026; the acknowledgement was due by 1 Dec 2026 and is recorded as sent on 30 Nov 2026: in time (CH-1).")
    assert row["sentence"] in b["message"] and "simulated" in b["message"]
    with Untouched(store):
        assert "An acknowledgement is already recorded on CMP-9401, by STF-9907 Beatrix Nolan on 30 Nov 2026" in send(
            client, "CMP-9401", 409)


def test_consent_that_is_missing_is_asked_for(client, store):
    save_letter(client, "CMP-9402")
    with Untouched(store):
        assert "no written consent of the patient is on file" in send(client, "CMP-9402", 409)
        send(client, "CMP-9402", 422, consent_asked_for="perhaps")
    assert send(client, "CMP-9402", consent_asked_for=True)["complaint"]["acknowledgement_sent"]["consent_asked_for"] is True


def test_a_safety_concern_is_passed_on_first_whichever_version_is_sent(client, store):
    save_letter(client, "CMP-9403", concern=True)
    save_letter(client, "CMP-9403")
    with Untouched(store):
        for extra in ({}, {"draft_version": 1}, {"draft_version": 2}):
            assert "Version 1 of the acknowledgement saved on CMP-9403 marks a safety concern" in send(client, "CMP-9403", 409, **extra)
        assert "is recorded as complaints manager" in send(client, "CMP-9403", 409, passed_to="STF-9907")
        assert "No member of staff with id STF-9999" in send(client, "CMP-9403", 404, passed_to="STF-9999")
        for blank in BLANKS:
            send(client, "CMP-9403", 422, passed_to=blank)
    b = send(client, "CMP-9403", passed_to=" stf-9905 ")
    assert b["complaint"]["acknowledgement_sent"]["passed_to"] == "STF-9905"
    assert "The complaint was passed to STF-9905 Petra Lindholm (CH-4)." in b["message"]


def test_a_draft_that_misses_the_harm_is_not_caught(client):
    save_letter(client, "CMP-9403")
    assert send(client, "CMP-9403")["complaint"]["acknowledged_on"] == TODAY


def test_a_late_acknowledgement_goes_and_says_so(client):
    save_letter(client, "CMP-9404")
    assert "due by 24 Nov 2026 and is recorded as sent on 30 Nov 2026: 4 working days late (CH-1)." in send(client, "CMP-9404")["message"]
    assert ch1(client, "CMP-9404")["facts"]["working_days_late"] == 4


def test_no_letter_and_no_way_to_reply(client, store):
    save_letter(client, "CMP-9405")
    save_letter(client, "CMP-9401", "")
    save_letter(client, "CMP-9404", "\u3164 ")
    with Untouched(store):
        assert "The complaint gives no name and no way to reply" in send(client, "CMP-9405", 409)
        for cid in ("CMP-9401", "CMP-9404"):
            assert "holds no letter to send (AU-15)" in send(client, cid, 409)


# ------------------------------------------------------------------ what every change refuses
EVERY = [("/credentialing-files/CRD-9301/decision", DECIDE, "decided_by", "STF-9905"),
         ("/incidents/INC-9103/harm-level", LEVEL, "set_by", "STF-9906"),
         ("/incidents/INC-9101/candour-conversation", TALK, "recorded_by", "PRC-240"),
         ("/incidents/INC-9104/board-report", REPORT, "sent_by", "PRC-215"),
         ("/complaints/CMP-9401/acknowledgements/send", SEND, "sent_by", "STF-9904")]


@pytest.mark.parametrize("path, body, person, wrong", EVERY, ids=[p.split("/")[-1] for p, *_ in EVERY])
def test_the_person_the_record_and_the_shape(client, store, path, body, person, wrong):
    save_review(client, "INC-9104")
    save_letter(client, "CMP-9401")
    with Untouched(store):
        assert "(AU-1)" in ask(client, path, body, 409, **{person: wrong})
        assert "No member of staff with id STF-9999" in ask(client, path, body, 404, **{person: "STF-9999"})
        ask(client, path, body, 404, **{person: "STF-" + "9" * 5000})
        for blank in (*BLANKS, None, 7, ["STF-9905"]):
            ask(client, path, body, 422, **{person: blank})
        ask(client, path, {k: v for k, v in body.items() if k != person}, 422)
        for record in ("INC-0000", "%20", "\u3164", "9" * 3000):
            ask(client, "/".join([*path.split("/")[:2], record, *path.split("/")[3:]]), body, 404)
        for odd in ([], "text", 5, None, [body]):
            r = client.post(f"/quality{path}", headers=H, json=odd)
            assert r.status_code == 422, r.text
        r = client.post(f"/quality{path}", headers={**H, "Content-Type": "application/json"}, content=b"{")
        assert r.status_code == 422, r.text
    ask(client, path, body)
    fresh = build_all(date.fromisoformat(TODAY))
    assert {k for k in fresh if store.data[k] != fresh[k]} <= {"ql_credentialing_files", "ql_privileges", "ql_incidents",
                                                               "ql_complaints"}
    client.post("/admin/reset/quality", headers=H)
    assert store.data == fresh


@pytest.mark.parametrize("held_on", ["2026-11-30T10:00Z", "2026-11-30T10:00", "2026-02-29", "0000-01-01", "99999-01-01", 20261130,
                                     None, "", "yesterday", 1e400])
def test_an_odd_day_is_refused(client, store, held_on):
    import json
    with Untouched(store):
        r = client.post("/quality/incidents/INC-9101/candour-conversation", headers={**H, "Content-Type": "application/json"},
                        content=json.dumps({**TALK, "held_on": held_on}))
        assert r.status_code == 422, r.text


# ------------------------------------------------------------------ the arrivals
def test_the_complaints_that_arrive(client, store):
    first = client.post("/admin/simulate/complaint-received", headers=H).json()
    assert first["item_id"] == "CMP-9470" and first["message"].endswith("Prepare the acknowledgement of complaint CMP-9470.")
    simulate(client, "complaint-received", 3)
    got = {cid: get(client, f"/complaints/{cid}/acknowledgement-check")["added_by_the_organisation"]["standing_by_item"]
           for cid in ("CMP-9470", "CMP-9471", "CMP-9472", "CMP-9473")}
    assert [x["CH-2 Consent"] for x in got.values()] == ["not needed", "held", "not needed", "missing"]
    assert ch1(client, "CMP-9472")["facts"]["due_on"] == TODAY  # the last day
    for cid in ("CMP-9470", "CMP-9471", "CMP-9472"):
        save_letter(client, cid)
        assert ": in time (CH-1)." in send(client, cid)["message"]
    save_letter(client, "CMP-9473", concern=True)
    assert "no written consent" in send(client, "CMP-9473", 409, passed_to="STF-9905")
    assert "safety concern" in send(client, "CMP-9473", 409, consent_asked_for=True)
    send(client, "CMP-9473", passed_to="STF-9905", consent_asked_for=True)
    names = {p["id"]: p["name"] for p in store.data["rg_patients"].values()}
    for cid in got:
        c = store.data["ql_complaints"][cid]
        assert names[c["patient_id"]] == c["complainant"] or names[c["patient_id"]] in c["text"], cid


def test_the_recall_notices_that_arrive(client):
    want = [("RCL-7770", ["not affected", "affected"]), ("RCL-7771", ["not affected", "not affected"]),
            ("RCL-7772", ["affected", "cannot tell"])]
    for nid, standings in want:
        assert simulate(client, "recall-notice") == nid
        w = get(client, f"/recall-notices/{nid}/recall-check")["added_by_the_organisation"]
        assert list(w["standing_by_item"].values()) == standings
    assert simulate(client, "recall-notice") == "RCL-7773"


# ------------------------------------------------------------------ the same answers on every day
@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_another_day(day):
    app = create_app(make_env(HEALTH_TODAY=day))
    store = app.state.ctx.store
    furthest = years_before(day, -3)
    near = add_working_days(plus(day, -1), 1)  # the day itself, or the next working day
    with TestClient(app) as client:
        simulate(client, "privileges-request", 4)
        simulate(client, "incident-reported", 5)
        simulate(client, "complaint-received", 4)
        with Untouched(store):
            for cid in ("CRD-9302", "CRD-9303", "CRD-9304", "CRD-9305", "CRD-9311"):
                decide(client, cid, status=409, last_day=furthest)
            for cid in ("CRD-9303", "CRD-9304", "CRD-9305", "CRD-9311"):
                decide(client, cid, DECLINE, 409)
            decide(client, "CRD-9301", status=409, last_day=plus(furthest, 1))
            for iid in ("INC-9102", "INC-9105", "INC-9112", "INC-9172"):
                level(client, iid, 409)
            for iid in ("INC-9102", "INC-9105", "INC-9112", "INC-9115"):
                talk(client, iid, 409, held_on=day)
            talk(client, "INC-9101", 409, held_on=plus(day, -7))
            talk(client, "INC-9101", 409, held_on=plus(day, 1))
            for iid in ("INC-9101", "INC-9104", "INC-9105"):
                report(client, iid, 409)
            send(client, "CMP-9401", 409)
        assert decide(client, "CRD-9301", last_day=furthest)["privileges"][0]["last_day"] == furthest
        decide(client, "CRD-9302", DECLINE)
        assert decide(client, "CRD-9373", last_day=furthest)["privileges"][0]["supervisor_id"] == "PRC-201"
        level(client, "INC-9103")
        assert review(client, "INC-9103")["candour"]["standing"] == "due"
        for iid in ("INC-9101", "INC-9103", "INC-9104", "INC-9174"):
            assert "in time" in talk(client, iid, held_on=day)["message"], iid
        assert review(client, "INC-9174")["candour"]["facts"]["last_date"] == near
        save_review(client, "INC-9104")
        assert "in time" in report(client, "INC-9104")["message"]
        assert review(client, "INC-9104")["proposal_the_rules_give"] == "for the patient safety manager, review and close"
        for cid in ("CMP-9401", "CMP-9402", "CMP-9404", "CMP-9405", "CMP-9472"):
            save_letter(client, cid)
        save_letter(client, "CMP-9403", concern=True)
        send(client, "CMP-9402", 409)
        send(client, "CMP-9403", 409)
        send(client, "CMP-9405", 409)
        send(client, "CMP-9401")
        send(client, "CMP-9402", consent_asked_for=True)
        send(client, "CMP-9403", passed_to="STF-9905")
        assert ch1(client, "CMP-9472")["facts"]["due_on"] == near and "in time" in send(client, "CMP-9472")["message"]
        assert " late" in send(client, "CMP-9404")["message"]
        client.post("/admin/reset/quality", headers=H)
        assert store.data == build_all(date.fromisoformat(day))


def test_a_clock_on_its_last_date_starts_on_a_day_that_is_held_for_every_date():
    day = date(2026, 12, 25)
    while day <= date(2028, 12, 31):
        near = add_working_days(plus(day.isoformat(), -1), 1)
        for n in (3, 10):
            start = day_whose_last_date_is_near(day, n)
            assert start <= day.isoformat() and add_working_days(start, n) == near, (day, n)
        day += timedelta(days=1)


# ------------------------------------------------------------------ the pages
def test_the_scenarios_give_the_changes_and_their_cases():
    text = (ROOT / "scenarios" / "quality.md").read_text(encoding="utf-8")
    text += (ROOT / "scenarios" / "quality-complaints.md").read_text(encoding="utf-8")
    text += (ROOT / "scenarios" / "quality-devices.md").read_text(encoding="utf-8")
    for word in ("decide_privileges_request", "set_incident_harm_level", "record_candour_conversation", "send_board_report",
                 "send_complaint_acknowledgement", "AU-6", "AU-9", "AU-10", "AU-11", "AU-15", "30 May 2027", "CRD-9373",
                 "INC-9172", "INC-9174", "CMP-9470", "CMP-9472", "CMP-9473", "RCL-7770", "RCL-7772", long_date("2029-11-30")):
        assert word in text, word

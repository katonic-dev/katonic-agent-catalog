"""The changes of the risk system, decide_regulator_notification and set_self_assessment_ratings: every case of
scenarios/risk-decisions.md, and what each refuses."""
import copy
import json
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.systems import risk_notifications, risk_selfassessment
from company_risk_compliance.systems.risk_decisions import runs_out
from conftest import H, TODAY, make_env
from test_decisions_thirdparty import DAYS, HALVES, UNSEEN, answers, back_to_the_start, call, mcp, odd_bodies, read, refused, save, without

CASE, RATINGS = "/risk/notification-cases/%s/regimes/%s/decision", "/risk/self-assessments/%s/ratings"
END_CASE, END_RATINGS = " Nothing was decided.", " Nothing was set."
WHY = "The people may be harmed, and the rest is told later."
THREE = {"RXR-17": "low", "RXR-18": "high", "RXR-19": "medium"}
NO_CONTROL = {"RXR-18": "No control treats it yet, so it stays high."}


def pack(client, cid, **marks) -> int:
    return save(client, f"/risk/notification-cases/{cid}/packs", read(client, f"/risk/notification-cases/{cid}/review"),
                risk_notifications.PROPOSALS[0], **marks)


def pre_read(client, sid, **marks) -> int:
    return save(client, f"/risk/self-assessments/{sid}/pre-reads", read(client, f"/risk/self-assessments/{sid}/review"),
                risk_selfassessment.PROPOSALS[0], **marks)


def decided(what, clock, by="EMP-3683", version=1, **more) -> dict:
    return {"decided_by": by, "draft_version": version, "decision": what, "at": clock, **more}


def rated(by="EMP-3046", version=1, **more) -> dict:
    return {"decided_by": by, "draft_version": version, "ratings": THREE, "reasons": NO_CONTROL, **more}


# ------------------------------------------------------------------ every case of the page, on any date

def every_case(client, store):
    """Each row of the two tables, in the order of the page."""
    for cid in ("RXNC-9006", "RXNC-9007", "RXNC-9008"):
        pack(client, cid)
    one = CASE % ("RXNC-9006", "RXNM-4")
    refused(client, store, one, decided("notify", "11:01"), 409, END_CASE, "The clock of RXNM-4 ran out on ", " at 11:00, before the time given, ",
            " at 11:01. To notify after it needs a reason.")
    refused(client, store, one, decided("do not notify", "11:00"), 409, END_CASE, "Met on the facts held (RX-NP-2).",
            "So Meridia Payment Systems Board cannot be left without a notification.")
    status, out = call(client, one, decided("notify", "11:00"))
    assert status == 200 and out["decision"]["in_time"] is True and out["notification_case"]["status"] == "decided"
    refused(client, store, CASE % ("RXNC-9007", "RXNM-1"), decided("notify", "09:00", "EMP-3692"), 409, END_CASE, "Wenna Rosewarne (EMP-3692), data "
            "protection officer, does not hold this decision. By RX-AU-21 it is held by the compliance officer, Benedek Carnsew (EMP-3683).")
    assert call(client, CASE % ("RXNC-9007", "RXNM-1"), decided("notify", "09:00"))[0] == 200
    refused(client, store, CASE % ("RXNC-9008", "RXNM-1"), decided("notify", "09:00"), 409, END_CASE, "Facts missing: likely effect on the people "
            "(RX-NP-3).", "To notify while facts are missing needs a reason.")
    status, out = call(client, CASE % ("RXNC-9008", "RXNM-1"), decided("notify", "09:00", reason=WHY))
    assert status == 200 and out["notification_case"]["status"] == "awaiting the compliance officer"
    status, out = call(client, CASE % ("RXNC-9008", "RXNM-4"), decided("do not notify", "09:00"))
    assert status == 200 and out["notification_case"]["status"] == "decided"

    pre_read(client, "RXW-3106")
    path = RATINGS % "RXW-3106"
    refused(client, store, path, rated("EMP-3684"), 409, END_RATINGS, "By RX-AU-22 it is held by the head of the risk unit, Ronan Gilchrest (EMP-3046).")
    refused(client, store, path, rated(ratings={"RXR-17": "low", "RXR-18": "high"}), 409, END_RATINGS, "RXR-19 has no rating")
    refused(client, store, path, rated(reasons={}), 409, END_RATINGS, "RXR-18, A fall from height on a customer's site.",
            "no control of the control library treats it (RX-SA-4)", "A risk with a register gap is rated with a reason.")
    status, out = call(client, path, rated())
    assert status == 200 and out["self_assessment"]["status"] == "held" and out["self_assessment"]["ratings"] == THREE


@pytest.mark.parametrize("day", [TODAY, *DAYS])
def test_every_case_of_the_page_holds_on_any_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        every_case(client, app.state.ctx.store)
        back_to_the_start(client, app.state.ctx.store, "risk", day)


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    with_them = answers(client)
    without(store, {"rk_notification_cases": ["RXNC-9006", "RXNC-9007", "RXNC-9008"], "rk_risks": ["RXR-17", "RXR-18", "RXR-19"],
                    "rk_self_assessments": ["RXW-3006", "RXW-3106"]})
    assert answers(client) == with_them


# ------------------------------------------------------------------ decide_regulator_notification

def test_a_decision_stands_on_its_regime_and_the_review_shows_it(client, store):
    pack(client, "RXNC-9008")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k != "rk_notification_cases"})
    measured = read(client, "/risk/notification-cases/RXNC-9008/review")["added_by_the_company"]["measures"]
    status, out = call(client, CASE % ("rxnc-9008", "rxnm-1"), decided("Notify", "09:30", "emp-3683", reason=WHY, note="Told the head."))
    first = {"item": "RXNM-1", "decision": "notify", "decided_by": "EMP-3683", "decided_on": TODAY, "as": "compliance officer",
             "rule_ids": ["RX-AU-21", "RX-NP-3"], "draft_version": 1, "reason": WHY, "note": "Told the head.",
             "decided_at": f"{TODAY}T09:30", "clock_runs_out_at": "2026-12-02T09:00", "in_time": True}
    assert status == 200 and out["kind"] == "change" and out["decision"] == first and out["regime_id"] == "RXNM-1"
    assert "RXNM-4 awaits a decision. Nothing is sent to any regulator." in out["message"]
    refused(client, store, CASE % ("RXNC-9008", "RXNM-1"), decided("notify", "10:00", reason=WHY), 409, END_CASE,
            "A decision is already recorded on RXNM-1 in RXNC-9008, by Benedek Carnsew (EMP-3683) on 30 Nov 2026: notify.")
    status, out = call(client, CASE % ("RXNC-9008", "RXNM-4"), decided("do not notify", "09:31"))
    assert status == 200 and out["decision"]["clock_runs_out_at"] is None and out["decision"]["in_time"] is None
    assert out["decision"]["rule_ids"] == ["RX-AU-21"] and "Every regime looked at is decided." in out["message"]
    shown = read(client, "/risk/notification-cases/RXNC-9008/review")
    assert shown["regime_decisions"] == [first, out["decision"]] and shown["status"] == "decided" and "pack_drafts" not in shown
    assert shown["added_by_the_company"]["measures"] == measured
    assert {k: v for k, v in store.data.items() if k != "rk_notification_cases"} == before
    back_to_the_start(client, store, "risk")


def test_a_late_notification_is_recorded_as_late(client, store):
    pack(client, "RXNC-9006")
    path = CASE % ("RXNC-9006", "RXNM-4")
    for reason in UNSEEN:
        refused(client, store, path, decided("notify", "23:59", reason=reason), 409, END_CASE, "To notify after it needs a reason.")
    status, out = call(client, path, decided("notify", "11:01", reason="The bank confirmed the loss late."))
    assert status == 200 and out["decision"]["in_time"] is False and out["decision"]["clock_runs_out_at"] == f"{TODAY}T11:00"


def test_the_criteria_decide_and_not_the_caller(client, store):
    facts = store.data["rk_notification_cases"]["RXNC-9006"]["facts"]
    path = CASE % ("RXNC-9006", "RXNM-4")
    facts["fraud_loss_usd"] = 49999
    pack(client, "RXNC-9006")
    refused(client, store, path, decided("notify", "09:00", reason=WHY), 409, END_CASE, "Not met on the facts held.", "A regulator is notified where")
    facts["fraud_loss_usd"] = None
    pack(client, "RXNC-9006")
    refused(client, store, path, decided("do not notify", "09:00", version=2, reason=WHY), 409, END_CASE, "Facts missing: the loss (RX-NP-3).",
            "cannot be left without a notification")
    refused(client, store, path, decided("notify", "09:00"), 409, END_CASE, "Version 1 marks RXNM-4 not met, and the records now show facts missing")
    assert call(client, path, decided("notify", "09:00", version=2, reason=WHY))[0] == 200


def test_a_decision_is_not_before_the_incident_was_known(client, store):
    pack(client, "RXNC-9001")  # classified on the company date at 09:15, with 4 hours from then
    path = CASE % ("RXNC-9001", "RXNM-2")
    refused(client, store, path, decided("notify", "09:14"), 409, END_CASE, "The last time on the record of RXNC-9001 is 30 Nov 2026 at 09:15, after "
            "the time given, 30 Nov 2026 at 09:14.")
    status, out = call(client, path, decided("notify", "09:15"))
    assert status == 200 and out["decision"]["clock_runs_out_at"] == f"{TODAY}T13:15"


def test_the_time_a_clock_runs_out_is_the_one_the_review_gives(client, store):
    """Each regime's own rule, worked out here from the times of the case, on a date where a month and a year turn."""
    app = create_app(make_env(COMPANY_TODAY="2027-01-01"))
    with TestClient(app) as other:
        found, matrix = 0, app.state.ctx.store.data["rk_notification_matrix"]
        for cid, c in app.state.ctx.store.data["rk_notification_cases"].items():
            occurred, aware = (datetime.fromisoformat(c[f]) for f in ("occurred_at", "aware_at"))
            major = aware + timedelta(hours=24)
            if c["classified_at"]:
                major = min(major, datetime.fromisoformat(c["classified_at"]) + timedelta(hours=4))
            ends = {"RXNM-1": aware + timedelta(hours=72), "RXNM-2": major, "RXNM-3": occurred + timedelta(days=10), "RXNM-4": aware + timedelta(days=5)}
            for m in read(other, f"/risk/notification-cases/{cid}/review")["added_by_the_company"]["measures"]:
                if m["standing"] != "not met":
                    assert runs_out(m, matrix[m["item"]]["clock"]) == ends[m["item"]].isoformat(timespec="minutes"), (cid, m["item"])
                    found += 1
        assert found >= 8


def test_a_regime_that_does_not_fit_and_one_the_matrix_does_not_hold(client, store):
    pack(client, "RXNC-9006")
    refused(client, store, CASE % ("RXNC-9006", "RXNM-1"), decided("notify", "09:00", reason=WHY), 409, END_CASE, "RXNM-1, Personal data breach, covers "
            "incidents of the kind personal data, and RXNC-9006 is of the kind payment fraud, so the regime is not looked at (RX-NP-1).")
    refused(client, store, CASE % ("RXNC-9006", "RXNM-9"), decided("notify", "09:00"), 404, END_CASE, "No regime with id RXNM-9.")


def test_the_owner_of_the_incident_does_not_decide_on_it(client, store):
    store.data["rk_notification_cases"]["RXNC-9007"]["owner_id"] = "EMP-3683"
    pack(client, "RXNC-9007")
    path = CASE % ("RXNC-9007", "RXNM-1")
    refused(client, store, path, decided("notify", "09:00"), 409, END_CASE, "owns the incident of RXNC-9007", "Thaddeus Polwhele (EMP-3681)")
    status, out = call(client, path, decided("notify", "09:00", "EMP-3681"))
    assert status == 200 and out["decision"]["rule_ids"] == ["RX-AU-21", "RX-AU-1", "RX-NP-2"]


def test_a_decision_rests_on_the_packs_row_on_its_regime(client, store):
    path = CASE % ("RXNC-9008", "RXNM-4")
    refused(client, store, path, decided("do not notify", "09:00"), 409, END_CASE, "RXNC-9008 has no saved notification readiness pack with version 1.")
    pack(client, "RXNC-9008", RXNM_4="criteria met")
    refused(client, store, path, decided("do not notify", "09:00"), 409, END_CASE, "Version 1 marks RXNM-4 criteria met, and the records now show not met")
    pack(client, "RXNC-9008", RXNM_1="not met")  # wrong on the other regime alone
    refused(client, store, CASE % ("RXNC-9008", "RXNM-1"), decided("notify", "09:00", version=2, reason=WHY), 409, END_CASE, "Version 2 marks RXNM-1 not met")
    assert call(client, path, decided("do not notify", "09:00", version=2))[0] == 200


# ------------------------------------------------------------------ set_self_assessment_ratings

def test_the_ratings_stand_on_the_self_assessment(client, store):
    pre_read(client, "RXW-3106")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k != "rk_self_assessments"})
    sent = rated("emp-3046", ratings={"rxr-19": "Medium", " RXR-17 ": "low", "RXR-18": "HIGH"}, note="Held at the site office.")
    status, out = call(client, RATINGS % "rxw-3106", sent)
    made = {"decision": "set", "decided_by": "EMP-3046", "decided_on": TODAY, "as": "head of the risk unit",
            "rule_ids": ["RX-AU-22", "RX-SA-6"], "draft_version": 1, "reason": None, "note": "Held at the site office.", "ratings": THREE,
            "reasons": NO_CONTROL}
    assert status == 200 and out["kind"] == "change" and out["decision"] == made
    assert out["self_assessment"]["held_on"] == TODAY and list(out["self_assessment"]["ratings"]) == ["RXR-17", "RXR-18", "RXR-19"]
    shown = next(x for x in read(client, "/risk/self-assessments")["items"] if x["id"] == "RXW-3106")
    assert shown["status"] == "held" and shown["ratings"] == THREE and shown["decision"] == made
    gone = client.get("/risk/self-assessments/RXW-3106/review", headers=H)
    assert gone.status_code == 404 and "The risk system holds no open self-assessment with that id." in gone.json()["detail"]
    assert "get_self_assessment_review answers 404" in out["message"]
    assert {k: v for k, v in store.data.items() if k != "rk_self_assessments"} == before
    refused(client, store, RATINGS % "RXW-3106", rated(), 409, END_RATINGS,
            "A decision is already recorded on RXW-3106, by Ronan Gilchrest (EMP-3046) on 30 Nov 2026: set.")

    # the next one of the unit compares with these ratings
    store.data["rk_self_assessments"]["RXW-3950"] = {"id": "RXW-3950", "unit_id": "RXU-3", "opened_on": TODAY, "last_self_assessment_id": "RXW-3106",
                                                     "ratings": {}, "status": "awaiting the unit head"}
    said = [m["sentence"] for m in read(client, "/risk/self-assessments/RXW-3950/review")["added_by_the_company"]["measures"]]
    assert "Rated medium at the last self-assessment, RXW-3106 of 30 Nov 2026." in said[2]
    back_to_the_start(client, store, "risk")


def test_the_next_one_opened_for_a_unit_compares_with_the_last_one_held(client, store):
    def opened() -> dict:
        """The next self-assessment opened for RXU-1. Every second arrival is of another unit."""
        while True:
            before = set(store.data["rk_self_assessments"])
            assert client.post("/admin/simulate/self-assessment", headers=H).status_code == 200
            sid, = set(store.data["rk_self_assessments"]) - before
            if store.data["rk_self_assessments"][sid]["unit_id"] == "RXU-1":
                return read(client, f"/risk/self-assessments/{sid}/review")

    def rates(sid, given):
        body = rated("EMP-3024", pre_read(client, sid), ratings={f"RXR-{n}": given for n in (1, 2, 3)}, reasons={"RXR-3": WHY, "RXR-2": WHY, "RXR-1": WHY})
        assert call(client, RATINGS % sid, body)[0] == 200

    def last(case):
        return case["last_self_assessment_id"], [m["facts"]["last_rating"] for m in case["added_by_the_company"]["measures"]]

    assert last(opened()) == ("RXW-3001", ["medium", "medium", "low"])  # nothing is held since the start
    rates("RXW-3101", "high")
    second = opened()
    assert last(second) == ("RXW-3101", ["high"] * 3)
    rates(second["id"], "low")  # held on the same day, and later
    assert last(opened()) == (second["id"], ["low"] * 3)


def test_of_two_held_on_one_day_the_one_held_last_counts(client, store):
    def arrives() -> str:
        """The next self-assessment opened for RXU-1. Every second arrival is of another unit."""
        while True:
            before = set(store.data["rk_self_assessments"])
            client.post("/admin/simulate/self-assessment", headers=H)
            sid, = set(store.data["rk_self_assessments"]) - before
            if store.data["rk_self_assessments"][sid]["unit_id"] == "RXU-1":
                return sid

    later = arrives()  # opened while RXW-3101 is open, and held before it
    for sid, given in ((later, "low"), ("RXW-3101", "high")):
        body = rated("EMP-3024", pre_read(client, sid), ratings={f"RXR-{n}": given for n in (1, 2, 3)}, reasons={f"RXR-{n}": WHY for n in (1, 2, 3)})
        assert call(client, RATINGS % sid, body)[0] == 200
    case = read(client, f"/risk/self-assessments/{arrives()}/review")
    assert case["last_self_assessment_id"] == "RXW-3101"
    assert [m["facts"]["last_rating"] for m in case["added_by_the_company"]["measures"]] == ["high"] * 3


def test_the_list_gives_the_count_of_the_drafts_and_not_the_drafts(client, store):
    def rows() -> dict:
        return {x["id"]: x for x in read(client, "/risk/self-assessments")["items"]}

    start = rows()
    assert start == store.data["rk_self_assessments"]
    pre_read(client, "RXW-3101"), pre_read(client, "RXW-3106")
    assert rows() == {**start, **{i: {**start[i], "drafts_on_file": {"self_assessment_pre_reads": 1}} for i in ("RXW-3101", "RXW-3106")}}
    assert call(client, RATINGS % "RXW-3106", rated())[0] == 200
    assert "pre_read_drafts" not in rows()["RXW-3106"] and rows()["RXW-3106"]["status"] == "held"


def test_a_self_assessment_held_at_the_start_stands(client, store):
    refused(client, store, RATINGS % "RXW-3001", rated("EMP-3024"), 409, END_RATINGS, "RXW-3001 was held on 31 Aug 2026, and its ratings stand.")


def test_a_review_is_due_on_the_day_and_overdue_the_day_after(client, store):
    pre_read(client, "RXW-3106")
    store.data["rk_risks"]["RXR-17"]["last_reviewed_on"] = "2025-11-29"  # 366 days before
    refused(client, store, RATINGS % "RXW-3106", rated(), 409, END_RATINGS, "Version 1 marks RXR-17 no change, and the records now show register gap")
    pre_read(client, "RXW-3106")
    refused(client, store, RATINGS % "RXW-3106", rated(version=2), 409, END_RATINGS, "so it is 1 day overdue (RX-SA-3)", "rated with a reason")
    both = {**NO_CONTROL, "RXR-17": "The review is planned with the workshop."}
    assert call(client, RATINGS % "RXW-3106", rated(version=2, reasons=both))[0] == 200


def test_ratings_are_for_the_open_risks_of_the_unit_alone(client, store):
    pre_read(client, "RXW-3106")
    path = RATINGS % "RXW-3106"
    for more in ("RXR-1", "RXR-99", "the crane"):
        refused(client, store, path, rated(ratings={**THREE, more: "low"}), 409, END_RATINGS, f"A rating is given for {more.upper()}, and the open risks "
                "of RXU-3 Installation are RXR-17, RXR-18 and RXR-19.")
        refused(client, store, path, rated(reasons={**NO_CONTROL, more: WHY}), 409, END_RATINGS, "A reason is given for")
    refused(client, store, path, rated(ratings={"RXR-18": "high"}), 409, END_RATINGS, "RXR-17 and RXR-19 have no rating")


def test_the_ratings_rest_on_a_pre_read_that_is_saved_and_agrees(client, store):
    path = RATINGS % "RXW-3106"
    refused(client, store, path, rated(), 409, END_RATINGS, "RXW-3106 has no saved self-assessment pre-read with version 1.")
    pre_read(client, "RXW-3106", RXR_19="changed")
    refused(client, store, path, rated(), 409, END_RATINGS, "Version 1 marks RXR-19 changed, and the records now show new")


def test_the_maps_refuse_what_is_out_of_form(client, store):
    pre_read(client, "RXW-3106")
    path = RATINGS % "RXW-3106"
    for value in ({}, None, [], "low", 1, [THREE], {**THREE, "rxr-17": "low"}, {**THREE, "\ud800": "low"}, {**THREE, "\u3164": "low"}, {**THREE, "": "low"},
                  *({**THREE, "RXR-17": x} for x in ("severe", "", None, 1, True, [], {}, "low\ud800"))):
        refused(client, store, path, rated(ratings=value), 422, "", "body.ratings")
    for value in (None, [], "x", 1, {**NO_CONTROL, "rxr-18": WHY}, *({"RXR-18": x} for x in (*UNSEEN, *HALVES, "too short", None, 1, []))):
        refused(client, store, path, rated(reasons=value), 422, "", "body.reasons")
    said = refused(client, store, path, rated(ratings={**THREE, "rxr-17": "low"}), 422, "", '"RXR-17" is given twice')
    assert "Nothing was changed." in said


# ------------------------------------------------------------------ both changes

def test_odd_input_is_refused_and_never_an_error(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        pack(client, "RXNC-9006")
        pre_read(client, "RXW-3106")
        right = decided("notify", "11:00")
        odd_bodies(client, store, CASE % ("RXNC-9006", "RXNM-4"), right, END_CASE, ("decided_by", "decision", "at", "reason", "note"))
        sent = rated()
        odd_bodies(client, store, RATINGS % "RXW-3106", {k: v for k, v in sent.items() if k != "reasons"}, END_RATINGS, ("decided_by", "note", "ratings"))
        for clock in ("24:00", "9:00", "11:60", "", "11:00:00", "11.00", f"{TODAY}T11:00"):
            refused(client, store, CASE % ("RXNC-9006", "RXNM-4"), {**right, "at": clock}, 422, "", "body.at")
        for ident in ("RXNC-0", "RXNC-9006x", "%20", "%F0%9F%98%80"):
            refused(client, store, CASE % (ident, "RXNM-4"), right, 404, END_CASE)
            refused(client, store, CASE % ("RXNC-9006", ident), right, 404, END_CASE)
            refused(client, store, RATINGS % ident, sent, 404, END_RATINGS)


def test_the_changes_answer_over_mcp_as_over_http(client, store):
    for path, ids, name, right, wrong in (
            (CASE % ("RXNC-9006", "RXNM-4"), {"notification_case_id": "RXNC-9006", "regime_id": "RXNM-4"}, "decide_regulator_notification",
             decided("notify", "11:00"), decided("notify", "11:01")),
            (RATINGS % "RXW-3106", {"self_assessment_id": "RXW-3106"}, "set_self_assessment_ratings", rated(), rated("EMP-3684"))):
        over_http = []
        for door in ("http", "mcp"):
            pack(client, "RXNC-9006")
            pre_read(client, "RXW-3106")
            if door == "http":
                over_http = [call(client, path, wrong)[1], call(client, path, right)[1]]
            else:
                failed, said = mcp(client, "risk", name, {**ids, **wrong})
                assert failed and said.startswith("HTTP 409") and over_http[0] in said
                failed, said = mcp(client, "risk", name, {**ids, **right})
                assert not failed and json.loads(said) == over_http[1]
            back_to_the_start(client, store, "risk")

"""The changes a named person makes to a change request (record_change_step, decide_change) and to a request to defer
maintenance (decide_deferral_request): each planted case allowed and refused, and what the reads give after it."""
import copy
from datetime import date, timedelta

import pytest

from check_cases import CHECKS
from conftest import H, TODAY
from decision_tools import BLANKS, DATES, changed_sets, company, data_of, refused, save_as_the_rules_give
from energy_demo.seed import build_all
from energy_demo.systems import integrity_backlog, integrity_deferrals, integrity_shutdowns, operations_changes

MOC, SDR = "/operations/changes/", "/integrity/deferral-requests/"
MANY_DATES = tuple(dict.fromkeys(DATES + ("2026-12-31", "2027-01-01", "2027-01-31", "2027-04-01", "2027-07-15", "2027-10-31",
                                          "2028-01-01", "2028-02-28", "2028-04-02", "2028-08-26")))


@pytest.fixture(scope="module")
def shared():
    with company(TODAY) as c:
        yield c


@pytest.fixture()
def c(shared):
    """One client for the whole file, on the starting data for each test."""
    assert shared.post("/admin/reset", headers=H).status_code == 200
    return shared


def day_after(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def ok(client, path, body) -> dict:
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["applied"] is True and got["kind"] == "change" and got["message"]
    return got


def gives(client, path) -> dict:
    return client.get(path, headers=H).json()["added_by_the_company"]


def standing(client, path, rule) -> list:
    return [m["standing"] for m in gives(client, path)["rule_measures"] if m["rule"] == rule]


def step(what, by, reference=None) -> dict:
    return {"step": what, "signed_by": by, "reference": reference}


def saved(client, ident) -> int:
    return save_as_the_rules_give(client, MOC + ident + "/review" if ident.startswith("MOC") else SDR + ident + "/check")


def decide(client, ident, **body) -> dict:
    """The body of a decision on a check saved as the rules give it."""
    return {"draft_version": saved(client, ident), **body}


# ------------------------------------------------------------ record_change_step

def test_the_missing_steps_of_a_high_risk_change_are_recorded_in_order(c):
    path = MOC + "MOC-3102/steps"
    refused(c, path, step("technical authority", "PER-3010"), "still needs the review by HAZOP", "Rules MC-2 and AR-8.")
    refused(c, path, step("HAZOP", "PER-3008"), "recorded with its reference", "Rule AR-8.")
    refused(c, path, step("HAZOP", "PER-3011", "HZ-1"), "process safety engineer", "Rule AR-1.")
    got = ok(c, path, step("HAZOP", "PER-3008", "HZ-1"))
    assert got["change"]["reviews"][-1] == {"review": "HAZOP", "by": "PER-3008", "on": TODAY, "reference": "HZ-1"}
    assert got["change"]["status"] == "in review" and "items missing" in got["message"]
    refused(c, path, step("HAZOP", "PER-3008", "HZ-2"), "already recorded by PER-3008 Sela Varga on 30 Nov 2026", "Rule AR-2.")
    refused(c, path, step("technical authority", "PER-3009"), "does not hold the authority of the technical authority", "Rule AR-1.")
    got = ok(c, path, step("technical authority", "PER-3010"))
    assert got["change"]["approvals"][-1] == {"approval": "technical authority", "by": "PER-3010", "on": TODAY}
    assert "ready for decision" in got["message"]
    assert gives(c, MOC + "MOC-3102/review")["proposal_the_rules_give"] == "for the change authority, ready for decision"
    assert c.get(MOC + "MOC-3102", headers=H).json()["reviews"][-1]["reference"] == "HZ-1"
    assert changed_sets(c) == {"op_changes"}


def test_a_change_in_use_gets_its_pre_start_up_review_once(c):
    path = MOC + "MOC-3104/steps"
    refused(c, path, step("pre-start-up review", "PER-3002"), "recorded with its reference", "Rule AR-8.")
    refused(c, path, step("pre-start-up review", "PER-3008", "PS-1"), "area supervisor", "Rule AR-1.")
    got = ok(c, path, step("Pre-Start-Up Review", "PER-3002", "PS-1"))
    assert got["change"]["pre_start_up_review"] == {"by": "PER-3002", "on": TODAY, "reference": "PS-1"}
    w = gives(c, MOC + "MOC-3104/review")
    assert w["proposal_the_rules_give"] == "for the change authority, ready for decision"
    assert standing(c, MOC + "MOC-3104/review", "MC-6") == ["complete"]
    refused(c, path, step("pre-start-up review", "PER-3002", "PS-2"), "already recorded", "Rule AR-2.")


def test_a_pre_start_up_review_waits_for_the_approval_and_not_for_the_use(c):
    refused(c, MOC + "MOC-3101/steps", step("pre-start-up review", "PER-3002", "PS-1"), "is in review", "Rules MC-6 and AR-8.")
    assert ok(c, MOC + "MOC-3107/steps", step("pre-start-up review", "PER-3002", "PS-1"))["change"]["status"] == "approved"


@pytest.mark.parametrize("ident, body, words", [
    ("MOC-3105", step("discipline engineer", "PER-3011"), ("no risk class", "Rule MC-1.")),
    ("MOC-3101", step("HAZOP", "PER-3008", "HZ-1"), ("medium risk change and needs no review by HAZOP", "Rule MC-2.")),
    ("MOC-3101", step("technical authority", "PER-3010"), ("needs no approval by technical authority", "Rule MC-3.")),
    ("MOC-3101", step("process safety", "PER-3008"), ("already recorded by PER-3008", "Rule AR-2.")),
    ("MOC-3103", step("area supervisor", "PER-3002"), ("already recorded by PER-3002", "Rule AR-2.")),
])
def test_a_step_the_change_does_not_take_is_refused(c, ident, body, words):
    refused(c, MOC + ident + "/steps", body, *words)


# ------------------------------------------------------------ decide_change

def test_a_ready_change_is_approved_by_the_approver_of_its_class(c):
    path = MOC + "MOC-3101/decision"
    body = {"decision": "approve", "decided_by": "PER-3009", "draft_version": 1}
    refused(c, path, body, "no saved change review with version 1", "Rule AR-3.")
    saved(c, "MOC-3101")
    refused(c, path, {**body, "decided_by": "PER-3010"}, "authority of the asset manager", "Rule AR-1.")
    refused(c, path, {**body, "draft_version": 2}, "Versions saved: 1.", "Rule AR-3.")
    got = ok(c, path, body)
    assert got["change"]["status"] == "approved"
    assert got["change"]["decision"] == {"decision": "approved", "by": "PER-3009", "on": TODAY, "draft_version": 1}
    assert "It was approved by PER-3009 Rhun Coyle on 30 Nov 2026." in gives(c, MOC + "MOC-3101/review")["headline"]
    for again in ("approve", "reject"):
        refused(c, path, {**body, "decision": again, "reason": "x"}, "A decision is already recorded", "Rule AR-2.")
    assert changed_sets(c) == {"op_changes"}


def test_the_high_risk_change_goes_from_refused_to_approved_and_the_shutdown_follows(c):
    path, scope = MOC + "MOC-3102/decision", "/integrity/shutdowns/TAR-7103/scope-review"
    body = decide(c, "MOC-3102", decision="approve", decided_by="PER-3010")
    refused(c, path, body, "Review by HAZOP, missing", "Approval by technical authority, missing", "Rules MC-2 and MC-3.")
    ok(c, MOC + "MOC-3102/steps", step("HAZOP", "PER-3008", "HZ-1"))
    ok(c, MOC + "MOC-3102/steps", step("technical authority", "PER-3010"))
    refused(c, path, body, "Version 1", "agrees with the rules first", "Rule AR-3.")
    body["draft_version"] = saved(c, "MOC-3102")
    refused(c, path, {**body, "decided_by": "PER-3009"}, "authority of the technical authority", "Rule AR-1.")
    assert gives(c, scope)["proposal_the_rules_give"] == "for the shutdown manager, items to challenge"
    ok(c, path, body)
    assert gives(c, scope)["proposal_the_rules_give"] == "for the shutdown manager, scope in line with the rules"
    assert changed_sets(c) == {"op_changes"}


def test_a_rejected_change_stays_a_query_in_the_shutdown(c):
    ok(c, MOC + "MOC-3102/decision", decide(c, "MOC-3102", decision="reject", decided_by="PER-3010", reason="no HAZOP"))
    row = gives(c, "/integrity/shutdowns/TAR-7103/scope-review")["rule_measures"][0]
    assert row["standing"] == "query" and "change MOC-3102, which is rejected, not approved" in row["sentence"]


def test_a_change_too_long_is_not_approved_by_its_owner_and_is_rejected(c):
    path = MOC + "MOC-3103/decision"
    body = decide(c, "MOC-3103", decision="approve", decided_by="PER-3002", reason="too long")
    refused(c, path, body, "120 days, more than 90 days", "PER-3002 Ines Callard owns the change", "Rules MC-4 and AR-9.")
    refused(c, path, {**body, "decision": "reject", "reason": " "}, "rejected with a reason", "Rule AR-9.")
    got = ok(c, path, {**body, "decision": "reject"})
    assert got["change"]["status"] == "rejected" and got["change"]["decision"]["reason"] == "too long"
    refused(c, MOC + "MOC-3103/steps", step("pre-start-up review", "PER-3002", "PS-1"), "is rejected", "Rule AR-2.")
    assert "The change is rejected, not in use." in str(gives(c, MOC + "MOC-3103/review"))


def test_an_owner_does_not_approve_a_change_that_is_otherwise_ready(c):
    data_of(c)["op_changes"]["MOC-3101"]["owner"] = "PER-3009"
    text = refused(c, MOC + "MOC-3101/decision", decide(c, "MOC-3101", decision="approve", decided_by="PER-3009"), "owns the change")
    assert "Rule AR-9." in text


def test_ninety_days_exactly_is_approved_and_ninety_one_is_not(c):
    r = data_of(c)["op_changes"]["MOC-3101"]
    ends = r["ends_on"]
    r["ends_on"] = day_after(ends, 1)
    refused(c, MOC + "MOC-3101/decision", decide(c, "MOC-3101", decision="approve", decided_by="PER-3009"), "91 days", "Rule MC-4.")
    r["ends_on"] = ends
    ok(c, MOC + "MOC-3101/decision", decide(c, "MOC-3101", decision="approve", decided_by="PER-3009"))


def test_a_change_with_no_risk_class_is_only_rejected(c):
    path = MOC + "MOC-3105/decision"
    body = decide(c, "MOC-3105", decision="approve", decided_by="PER-3009", reason="no risk class")
    refused(c, path, body, "No risk class is recorded", "Rules MC-1, MC-2 and MC-3.")
    refused(c, path, {**body, "decision": "reject", "decided_by": "PER-3011"}, "Rule AR-1.")
    assert ok(c, path, {**body, "decision": "reject"})["change"]["status"] == "rejected"


@pytest.mark.parametrize("ident, status", [("MOC-3107", "approved"), ("MOC-3104", "in use")])
def test_a_change_not_in_review_is_not_decided(c, ident, status):
    for decision in ("approve", "reject"):
        body = decide(c, ident, decision=decision, decided_by="PER-3009", reason="x")
        refused(c, MOC + ident + "/decision", body, f"{ident} is {status}", "Rule AR-2.")


def test_the_changes_that_arrive_are_decided_in_the_same_way(c):
    first, second = (c.post("/admin/simulate/change-raised", headers=H).json()["item_id"] for _ in range(2))
    refused(c, MOC + first + "/decision", decide(c, first, decision="approve", decided_by="PER-3009"), "Rules MC-2 and MC-3.")
    refused(c, MOC + first + "/steps", step("asset manager", "PER-3009"), "Rules MC-2 and AR-8.")
    for what, by in (("discipline engineer", "PER-3011"), ("process safety", "PER-3008"), ("asset manager", "PER-3009")):
        ok(c, MOC + first + "/steps", step(what, by))
    ok(c, MOC + first + "/decision", decide(c, first, decision="approve", decided_by="PER-3009"))
    refused(c, MOC + second + "/decision", decide(c, second, decision="approve", decided_by="PER-3010"), "Review by HAZOP, missing")


# ------------------------------------------------------------ decide_deferral_request

def test_a_complete_request_of_exactly_ninety_days_is_granted_and_its_check_reads_the_same_after(c):
    path = SDR + "SDR-1801/decision"
    before = gives(c, SDR + "SDR-1801/check")
    body = decide(c, "SDR-1801", decision="grant", decided_by="PER-3010", granted_to="2027-03-06")
    refused(c, path, {**body, "decided_by": "PER-3009"}, "authority of the technical authority", "Rule AR-1.")
    refused(c, path, {**body, "draft_version": 7}, "no saved deferral check with version 7", "Rule AR-3.")
    refused(c, path, {**body, "granted_to": None}, "names the day", "Rule AR-10.")
    refused(c, path, {**body, "granted_to": "2027-03-07"}, "later than it asks", "Rule AR-10.")
    refused(c, path, {**body, "granted_to": "9999-12-31"}, "later than it asks", "Rule AR-10.")
    refused(c, path, {**body, "granted_to": "2026-12-06"}, "due now on 6 Dec 2026", "Rule AR-10.")
    got = ok(c, path, body)
    assert got["deferral_request"]["decision"] == {
        "decision": "granted", "by": "PER-3010", "on": TODAY, "draft_version": 1, "deferral": "SDF-1870",
        "granted_to": "2027-03-06", "deferral_before": None}
    assert data_of(c)["in_work_orders"]["SWO-1414"]["deferral"] == {
        "deferral": "SDF-1870", "approved_by": "PER-3010", "approved_on": TODAY, "deferred_to": "2027-03-06", "request": "SDR-1801"}
    after = gives(c, SDR + "SDR-1801/check")
    assert after["rule_measures"] == before["rule_measures"], "the request reads as a repeat of itself"
    assert after["headline"].endswith("It was granted to 6 Mar 2027 under SDF-1870 by PER-3010 Petra Lomax on 30 Nov 2026.")
    for again in ("grant", "refuse"):
        refused(c, path, {**body, "decision": again, "reason": "x"}, "A decision is already recorded", "Rule AR-2.")
    assert changed_sets(c) == {"in_deferral_requests", "in_work_orders"}


def test_a_repeat_deferral_needs_grounds_and_moves_the_hours_of_this_week_only(c):
    path, hours = SDR + "SDR-1802/decision", "/integrity/backlog-reports/%s/hours"
    before = {r: gives(c, hours % r) for r in ("SBL-1401", "SBL-1402", "SBL-1403", "SBL-1404")}
    check = gives(c, SDR + "SDR-1802/check")["rule_measures"]
    relief = next(m for m in before["SBL-1401"]["rule_measures"] if m["item"] == "pressure relief")
    assert (relief["facts"]["overdue_hours"], relief["facts"]["deferred_hours"]) == (24, 0)
    body = decide(c, "SDR-1802", decision="grant", decided_by="PER-3010", granted_to="2026-12-30")
    refused(c, path, body, "deferred before under SDF-1413", "Rules MDR-3 and AR-10.")
    refused(c, path, {**body, "grounds": chr(0xA0)}, "written grounds", "Rules MDR-3 and AR-10.")
    refused(c, path, {**body, "grounds": "x", "granted_to": "2026-11-29"}, "not before the company date", "Rule AR-10.")
    got = ok(c, path, {**body, "grounds": "the crew is held"})
    assert got["deferral_request"]["decision"]["grounds"] == "the crew is held"
    assert got["deferral_request"]["decision"]["deferral_before"] == "SDF-1413"
    week = gives(c, hours % "SBL-1401")
    assert week["proposal_the_rules_give"] == before["SBL-1401"]["proposal_the_rules_give"]
    relief = next(m for m in week["rule_measures"] if m["item"] == "pressure relief")
    assert (relief["standing"], relief["facts"]["overdue_hours"], relief["facts"]["deferred_hours"]) == ("deferred", 0, 24)
    for other in ("SBL-1402", "SBL-1403", "SBL-1404"):
        assert gives(c, hours % other) == before[other], other
    assert gives(c, SDR + "SDR-1802/check")["rule_measures"] == check
    order = next(w for w in c.get("/integrity/work-orders", headers=H).json()["items"] if w["id"] == "SWO-1413")
    assert order["deferral"]["deferral"] == "SDF-1870" and [f["deferral"] for f in order["earlier_deferrals"]] == ["SDF-1413"]


def test_a_repeat_may_be_granted_to_the_company_date_itself(c):
    ok(c, SDR + "SDR-1802/decision", decide(c, "SDR-1802", decision="grant", decided_by="PER-3010", granted_to=TODAY, grounds="x"))


def test_an_incomplete_request_is_refused_by_the_authority_and_not_granted(c):
    path = SDR + "SDR-1803/decision"
    body = decide(c, "SDR-1803", decision="grant", decided_by="PER-3010", granted_to="2026-12-20")
    refused(c, path, body, "no risk assessment", "no measure in place", "area authority", "Rules MDR-1, MDR-2, MDR-5 and AR-10.")
    refused(c, path, {**body, "decision": "refuse"}, "refused with a reason", "Rule AR-10.")
    before = copy.deepcopy(data_of(c)["in_work_orders"])
    check = gives(c, SDR + "SDR-1803/check")["rule_measures"]
    got = ok(c, path, {**body, "decision": "refuse", "reason": "parts missing"})
    assert got["deferral_request"]["decision"]["decision"] == "refused" and "granted_to" not in got["deferral_request"]["decision"]
    after = gives(c, SDR + "SDR-1803/check")
    assert after["rule_measures"] == check and "It was refused by PER-3010" in after["headline"]
    assert data_of(c)["in_work_orders"] == before and changed_sets(c) == {"in_deferral_requests"}


def test_a_request_the_procedure_does_not_cover_is_neither_granted_nor_refused(c):
    body = decide(c, "SDR-1804", decided_by="PER-3010", granted_to="2027-01-01", grounds="x", reason="x")
    for decision in ("grant", "refuse"):
        refused(c, SDR + "SDR-1804/decision", {**body, "decision": decision}, "not on a safety-critical element", "Rule MDR-5.")


def test_a_request_over_ninety_days_is_granted_to_the_ninetieth_and_no_later(c):
    path = SDR + "SDR-1805/decision"
    body = decide(c, "SDR-1805", decision="grant", decided_by="PER-3010", granted_to="2027-03-30")
    refused(c, path, body, "108 days later", "Rules MDR-4 and AR-10.")
    refused(c, path, {**body, "granted_to": "2027-03-13"}, "91 days later", "Rules MDR-4 and AR-10.")
    assert "deferred to 12 Mar 2027 under SDF-1870" in ok(c, path, {**body, "granted_to": "2027-03-12"})["message"]


def test_a_request_asked_after_a_grant_on_the_same_work_order_is_a_repeat_and_a_new_id_is_given(c):
    d = data_of(c)
    d["in_deferral_requests"]["SDR-1850"] = {**copy.deepcopy(d["in_deferral_requests"]["SDR-1801"]), "id": "SDR-1850"}
    body = {"decision": "grant", "decided_by": "PER-3010", "granted_to": "2027-01-10"}
    ok(c, SDR + "SDR-1801/decision", {**body, "draft_version": saved(c, "SDR-1801")})
    assert standing(c, SDR + "SDR-1850/check", "MDR-3") == ["repeat deferral"]
    body = {**body, "draft_version": saved(c, "SDR-1850"), "granted_to": "2027-02-10"}
    refused(c, SDR + "SDR-1850/decision", body, "deferred before under SDF-1870", "Rules MDR-3 and AR-10.")
    assert "SDF-1871" in ok(c, SDR + "SDR-1850/decision", {**body, "grounds": "x"})["message"]
    assert standing(c, SDR + "SDR-1801/check", "MDR-3") == ["met"]


def test_a_system_put_back_decides_again(c):
    body = {"decision": "grant", "decided_by": "PER-3010", "granted_to": "2027-03-06"}
    for _ in range(2):
        assert "SDF-1870" in ok(c, SDR + "SDR-1801/decision", {**body, "draft_version": saved(c, "SDR-1801")})["message"]
        assert c.post("/admin/reset/integrity", headers=H).status_code == 200
        assert changed_sets(c) == set()


# ------------------------------------------------------------ what every one of the three refuses

GOOD = {
    MOC + "MOC-3102/steps": step("HAZOP", "PER-3008", "HZ-1"),
    MOC + "MOC-3101/decision": {"decision": "approve", "decided_by": "PER-3009", "draft_version": 1, "reason": None},
    SDR + "SDR-1801/decision": {"decision": "grant", "decided_by": "PER-3010", "draft_version": 1, "granted_to": "2027-03-06"},
}


@pytest.mark.parametrize("path", GOOD)
def test_a_person_not_held_a_blank_name_and_odd_input_are_refused(c, path):
    good, held = GOOD[path], path.split("/")[3]
    if "decision" in good:
        saved(c, held)
    by = "signed_by" if "step" in good else "decided_by"
    refused(c, path, {**good, by: "PER-3999"}, "holds no person with id PER-3999", "Rule AR-1.")
    for blank in BLANKS:
        refused(c, path, {**good, by: blank}, status=422)
    first = "step" if "step" in good else "decision"
    for field in (first, by) + (() if "step" in good else ("draft_version",)):
        refused(c, path, {k: v for k, v in good.items() if k != field}, status=422)
        for odd in (None, 5.5, [], {}, True, "??"):
            if not (field == by and odd == "??"):
                refused(c, path, {**good, field: odd}, status=422)
    for body in ([], "x", 5, None, {}):
        refused(c, path, body, status=422)
    if "draft_version" in good:
        for n in (0, -1, 10 ** 30):
            r = c.post(path, headers=H, json={**good, "draft_version": n})
            assert r.status_code in (409, 422), r.text
    if "granted_to" in good:
        for day in ("", "2027-02-29", "2027-03-06T00:00Z", "2027-03-06T10:00", "06/03/2027", 20270306):
            refused(c, path, {**good, "granted_to": day}, status=422)
    refused(c, path.replace(held, held[:4] + "9999"), good, held[:4] + "9999", "nothing was saved.", status=404)
    assert c.post(path, json=good).status_code == 401
    assert ok(c, path.replace(held, held.lower()), {**good, by: f" {good[by].lower()} "})


def test_the_integrity_system_gives_its_decision_rules_and_who_decides(c):
    got = c.get("/integrity/authority-rules", headers=H).json()
    assert [r["id"] for r in got["items"]] == ["AR-1", "AR-2", "AR-3", "AR-10"]
    assert [(a["authority"], a["person_id"]) for a in got["authorities"]] == [("technical authority", "PER-3010")]


# ------------------------------------------------------------ the same on every date

@pytest.mark.parametrize("day", MANY_DATES)
def test_every_planted_case_stands_on_every_date(day):
    with company(day) as c:
        path = MOC + "MOC-3102/"
        refused(c, path + "steps", step("technical authority", "PER-3010"), "review by HAZOP")
        ok(c, path + "steps", step("HAZOP", "PER-3008", "HZ-1"))
        ok(c, path + "steps", step("technical authority", "PER-3010"))
        ok(c, MOC + "MOC-3104/steps", step("pre-start-up review", "PER-3002", "PS-1"))
        ok(c, path + "decision", decide(c, "MOC-3102", decision="approve", decided_by="PER-3010"))
        assert gives(c, "/integrity/shutdowns/TAR-7103/scope-review")["proposal_the_rules_give"].endswith("in line with the rules")
        ok(c, MOC + "MOC-3101/decision", decide(c, "MOC-3101", decision="approve", decided_by="PER-3009"))
        body = decide(c, "MOC-3103", decision="approve", decided_by="PER-3002", reason="too long")
        refused(c, MOC + "MOC-3103/decision", body, "120 days", "owns the change")
        ok(c, MOC + "MOC-3103/decision", {**body, "decision": "reject"})
        old = {r: gives(c, f"/integrity/backlog-reports/{r}/hours") for r in ("SBL-1402", "SBL-1404")}
        for ident, to, words in (("SDR-1801", 96, None), ("SDR-1802", 30, "deferred before under SDF-1413"),
                                 ("SDR-1803", 20, "no risk assessment"), ("SDR-1804", 60, "not on a safety-critical element"),
                                 ("SDR-1805", 120, "108 days later")):
            body = decide(c, ident, decision="grant", decided_by="PER-3010", granted_to=day_after(day, to))
            if words:
                refused(c, SDR + ident + "/decision", body, words)
            else:
                ok(c, SDR + ident + "/decision", body)
        for ident, to in (("SDR-1802", 30), ("SDR-1805", 102)):
            ok(c, SDR + ident + "/decision",
               {"decision": "grant", "decided_by": "PER-3010", "draft_version": 1, "granted_to": day_after(day, to), "grounds": "x"})
        ok(c, SDR + "SDR-1803/decision", {"decision": "refuse", "decided_by": "PER-3010", "draft_version": 1, "reason": "x"})
        assert standing(c, "/integrity/backlog-reports/SBL-1401/hours", "BKL-3") == ["deferred", "deferred"]
        for r, was in old.items():
            assert gives(c, f"/integrity/backlog-reports/{r}/hours") == was, r


def test_the_checks_the_decisions_rest_on_read_the_same_on_every_day():
    """Each record's rules and standings, on every company date to the end of 2028."""
    modules = ((operations_changes, "op_changes"), (integrity_deferrals, "in_deferral_requests"),
               (integrity_shutdowns, "in_shutdowns"), (integrity_backlog, "in_backlog_reports"))
    day, seen = date(2026, 11, 30), set()
    while day <= date(2028, 12, 31):
        d = build_all(day)
        seen.add(tuple((i, tuple((x["rule"], x["standing"]) for x in m.build(d, r, day.isoformat())["rule_measures"]))
                       for m, records in modules for i, r in d[records].items()))
        day += timedelta(days=1)
    assert len(seen) == 1
    assert {i for i, _ in next(iter(seen))} >= {i for name in ("change_review", "deferral_check") for i in CHECKS[name][1]}

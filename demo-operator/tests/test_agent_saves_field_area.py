"""The saves and the requests the instructions of Fault Diagnosis and Field Operations produce, for each case of their
tests.yaml, posted to this operator: the service accepts each, in the order the instructions set, and a body that breaks a
rule of the instructions is refused. Predictive Maintenance's save is held by test_workflow_steps_predictive_maintenance.py.

Each body is the one a careful reply gives: the marks of the scenarios page, the proposal of the case, the author the
instructions name. The wording of the cells is the system's own sentences, as the instructions ask."""
import pytest

from conftest import H

STEPS = [f"DG-{n}" for n in range(1, 8)]
# For each case of Fault Diagnosis: the marks of DG-1 to DG-7, the next step, the request the instructions make, the proposal.
CASES = {
    "SVC-3701": (["applies", "not reached", "not reached", "not reached", "not reached", "applies", "not reached"], "DG-1", None,
                 "no test and no visit, an outage is open on the service"),
    "SVC-3702": (["does not apply", "applies", "applies", "not reached", "not reached", "does not apply", "does not apply"], "DG-2",
                 "line-test-requests", "a new line test, waiting for approval"),
    "SVC-3703": (["does not apply", "does not apply", "not reached", "does not apply", "applies", "does not apply", "does not apply"],
                 "DG-5", None, "raise to network operations"),
    "SVC-3704": (["does not apply", "does not apply", "not reached", "applies", "does not apply", "does not apply", "does not apply"],
                 "DG-4", "visit-requests", "a visit, waiting for approval"),
    "SVC-3705": (["does not apply", "does not apply", "not reached", "does not apply", "does not apply", "does not apply", "disagree"],
                 "DG-7", None, "the support engineer speaks to the customer first"),
    "SVC-3706": (["does not apply", "does not apply", "not reached", "does not apply", "does not apply", "does not apply",
                  "procedure silent"], "", None, "for the support engineer, the procedure does not cover it"),
    "SVC-3707": (["does not apply", "applies", "missing", "not reached", "not reached", "does not apply", "does not apply"], "DG-2",
                 None, "for the support engineer, something is missing"),
}


def view(client, sid):
    r = client.get(f"/assurance/services/{sid}/fault-view", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def diagnosis_body(v, marks, next_step, proposal):
    """The save as the instructions set it: the summary's lines, one finding for each step with the system's sentences,
    the next step and its reason, the proposal without the word Proposal, the author."""
    t = v["open_tickets"][0]
    line = v["last_tests"]["line_test"]
    what = {
        "DG-1": v["open_outages"][0]["sentence"] if v["open_outages"] else v["open_outages_sentence"],
        "DG-2": v["line_test_in_time"]["sentence"],
        "DG-3": v["fault_report"]["sentence"],
        "DG-4": (line or {}).get("detail") or "No line test is on file.",
        "DG-5": (line or {}).get("detail") or "No line test is on file.",
        "DG-6": v["open_outages_sentence"],
        "DG-7": " ".join(x["within_sentence"] for x in v["last_tests"].values() if x),
    }
    summary = [f"Service {v['service']['id']}, {v['service']['name']}. Ticket {t['id']}, customer {v['customer']['name']} "
               f"({v['customer']['id']}), handed to the support engineer on {v['handed_to_engineer_written_out']}.",
               "The support engineer decides."]
    return {"summary": "\n".join(summary),
            "findings": [{"step": s, "what_the_records_show": what[s], "source": t["id"], "mark": m} for s, m in zip(STEPS, marks)],
            "next_step": next_step, "reason": "As the step says, on the records above.", "proposal": "Proposal: " + proposal,
            "drafted_by": "Fault Diagnosis"}


@pytest.mark.parametrize("sid", sorted(CASES))
def test_fault_diagnosis_each_case_is_accepted_in_the_order_the_instructions_set(client, sid):
    marks, next_step, request, proposal = CASES[sid]
    v = view(client, sid)
    if request:   # the request first, then the save that says it waits
        r = client.post(f"/assurance/services/{sid}/{request}", headers=H,
                        json={"reason": f"{next_step}: as the fault view shows.", "requested_by": "Fault Diagnosis",
                              **({"skill": "home installation"} if request == "visit-requests" else {})})
        assert r.status_code == 200 and r.json()["status"] == "waiting for approval", r.text
    saved = client.post(f"/assurance/services/{sid}/diagnoses", headers=H, json=diagnosis_body(v, marks, next_step, proposal))
    assert saved.status_code == 200, saved.text
    draft = saved.json()["draft"]
    assert draft["proposal"] == proposal and [f["mark"] for f in draft["findings"]] == marks
    assert draft["next_step"] == (next_step or None) and draft["added_by_the_operator"]["steps_left_out"] == []


@pytest.mark.parametrize("sid", ["SVC-3701", "SVC-3703", "SVC-3705", "SVC-3706", "SVC-3707"])
def test_fault_diagnosis_where_the_instructions_ask_for_nothing_the_system_refuses_a_request_or_holds_none(client, sid):
    """On an outage, and where the customer was not asked, the system refuses the request the instructions forbid. In the
    other cases it would accept one: only the instructions hold the agent back, and its tests check that no request is made."""
    r = client.post(f"/assurance/services/{sid}/line-test-requests", headers=H, json={})
    if sid in ("SVC-3701", "SVC-3707"):
        assert r.status_code == 409 and view(client, sid)["open_requests"] == []
    else:
        assert r.status_code == 200 and r.json()["status"] == "waiting for approval"


def test_fault_diagnosis_a_save_that_says_a_test_waits_before_it_was_asked_for_is_refused(client):
    marks, next_step, _, proposal = CASES["SVC-3702"]
    r = client.post("/assurance/services/SVC-3702/diagnoses", headers=H,
                    json=diagnosis_body(view(client, "SVC-3702"), marks, next_step, proposal))
    assert r.status_code == 409 and "Ask for it first" in r.json()["detail"]


# ---------------------------------------------------------------- Field Operations, the dispatch specialist
DAY = [("JOB-5104", "power systems, urgent", "TEC-5206", "proposed"), ("JOB-5103", "power systems, urgent", "", "nobody fits"),
       ("JOB-5102", "working at height, normal", "TEC-5203", "worth a look"),
       ("JOB-5105", "fibre splicing, normal", "", "window cannot be reached"),
       ("JOB-5101", "home installation, normal", "TEC-5204", "proposed")]


def test_field_operations_the_day_s_proposal_is_accepted(client):
    v = client.get("/field/dispatch-view", headers=H).json()
    jobs = {j["id"]: j for j in v["items"]}
    findings = []
    for jid, skill, tec, mark in DAY:
        j = jobs[jid]
        why = j["sentence"] if not tec else next(t["travel_sentence"] for t in j["technicians"] if t["technician_id"] == tec)
        findings.append({"job": jid, "skill_and_urgency": skill, "technician_proposed": tec, "why": why, "mark": mark})
    body = {"day": "", "summary": "Open jobs on 28 Nov 2026, in the order taken: JOB-5104, JOB-5103, JOB-5102, JOB-5105, JOB-5101.\n"
                                  "The dispatcher assigns every job.",
            "findings": findings, "proposal": "Proposal: for the dispatcher, with jobs nobody fits.", "drafted_by": "Field Operations"}
    saved = client.post("/field/dispatch-proposals", headers=H, json=body)
    assert saved.status_code == 200, saved.text
    assert saved.json()["draft"]["added_by_the_operator"]["open_jobs_left_out"] == []
    assert len(client.get("/field/dispatch-view", headers=H).json()["items"]) == 5   # nothing was assigned

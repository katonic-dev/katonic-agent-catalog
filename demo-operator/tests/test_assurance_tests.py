"""Assurance, service tests and the diagnosis procedure: the right answers of scenarios/assurance-tests.md, checked against
the service at the operator date 2026-11-28. Also the hold: a request for a line test or a visit waits, and only a named
support engineer's approval runs the test or creates the job."""
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
A = "/assurance"
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assurance-tests.md"
CASE_IDS = [f"SVC-370{n}" for n in range(1, 8)] + ["SVC-3799", "OUT-7705"] + [f"TT-670{n}" for n in range(1, 8)] + [
    f"TST-410{n}" for n in range(1, 8)] + [f"DG-{n}" for n in range(1, 8)]
OPERATIONS = {"get_service_fault_view", "get_diagnosis_procedure", "list_fault_diagnoses", "save_fault_diagnosis",
              "run_intrusive_line_test", "request_field_visit", "approve_line_test", "approve_field_visit"}
PROPOSALS = {
    "SVC-3701": "no test and no visit, an outage is open on the service",
    "SVC-3702": "a new line test, waiting for approval",
    "SVC-3703": "raise to network operations",
    "SVC-3704": "a visit, waiting for approval",
    "SVC-3705": "the support engineer speaks to the customer first",
    "SVC-3706": "for the support engineer, the procedure does not cover it",
    "SVC-3707": "for the support engineer, something is missing",
}


def get(client, path, status=200):
    r = client.get(A + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body=None, status=200):
    r = client.post(A + path, headers=H, json=body or {})
    assert r.status_code == status, r.text
    return r.json()


def view(client, sid):
    return get(client, f"/services/{sid}/fault-view")


def diagnosis(proposal, marks=None, next_step="DG-1"):
    marks = marks or {}
    return {"summary": "The fault view read against the procedure.",
            "findings": [{"step": f"DG-{n}", "what_the_records_show": "as the view gives it", "source": "TT-6701",
                          "mark": marks.get(f"DG-{n}", "not reached")} for n in range(1, 8)],
            "next_step": next_step, "reason": "as the step says", "proposal": proposal}


# ---------------------------------------------------------------- the procedure
def test_the_procedure_is_seven_numbered_steps(client):
    out = get(client, "/diagnosis-procedure")
    assert [s["id"] for s in out["items"]] == [f"DG-{n}" for n in range(1, 8)] and [s["number"] for s in out["items"]] == list(range(1, 8))
    text = {s["id"]: s["text"] for s in out["items"]}
    assert text["DG-2"].endswith("A test exactly 24 hours old is not older.")
    assert text["DG-5"] == ("Where the last line test in time shows a fault at the cabinet, the fault is raised to network operations. "
                            "No visit to the home is asked for.")
    assert not any("comes and goes" in t or "intermittent" in t for t in text.values())


# ---------------------------------------------------------------- the cases
def test_svc_3701_an_open_outage(client):
    v = view(client, "SVC-3701")
    assert [o["id"] for o in v["open_outages"]] == ["OUT-7705"]
    assert v["open_outages"][0]["sentence"].startswith("OUT-7705 has been open since 28 Nov 2026 at 07:20 on RES-2710. It has not ended.")
    line = v["last_tests"]["line_test"]
    assert (line["id"], line["hours_since"], line["result"]) == ("TST-4101", 26.0, "in sync")
    assert v["line_test_in_time"]["status"] == "older than 24 hours"
    assert v["customer"] == {"id": "CUS-1080", "name": "Odalys Brennick", "address": "14 Cooper's Wharf, Port Ilvane", "zone": "Harbour",
                             "source": "the trouble ticket TT-6701 and its fault report"}
    assert v["handed_to_engineer_written_out"] == "28 Nov 2026 at 08:30" and [t["id"] for t in v["open_tickets"]] == ["TT-6701"]
    assert v["service"]["path"] == ["RES-2710", "RES-2715", "RES-2706"]


def test_svc_3702_a_test_older_than_the_limit_and_the_customer_agrees(client):
    v = view(client, "SVC-3702")
    assert v["open_outages"] == [] and v["open_outages_sentence"] == "No outage is open on the service."
    assert v["line_test_in_time"]["sentence"] == (
        "The last line test, TST-4102 of 27 Nov 2026 at 03:30, is 30.0 hours old at the time the ticket was handed to the support "
        "engineer, 28 Nov 2026 at 09:30: older than the limit of 24 hours.")
    r = v["fault_report"]
    assert r["agrees_to_a_test_that_interrupts_the_service"] == "yes" and r["agreement_recorded_at"] == "2026-11-28T09:05"
    assert v["last_tests"]["line_test"]["taken_within_the_hours_the_customer_names"] is False


def test_svc_3703_exactly_24_hours_is_in_time_and_the_fault_is_at_the_cabinet(client):
    v = view(client, "SVC-3703")
    t = v["line_test_in_time"]
    assert (t["status"], t["hours_since"], t["test_id"]) == ("in time", 24.0, "TST-4103")
    assert t["sentence"].endswith("exactly on the limit of 24 hours, and a test exactly 24 hours old is not older: in time.")
    line = v["last_tests"]["line_test"]
    assert line["result"] == "fault at the cabinet" and "port 12 of RES-2711" in line["detail"]


def test_svc_3704_a_fault_inside_the_home(client):
    v = view(client, "SVC-3704")
    line = v["last_tests"]["line_test"]
    assert (line["id"], line["hours_since"], line["result"]) == ("TST-4104", 2.0, "fault inside the home")
    assert v["line_test_in_time"]["status"] == "in time" and v["customer"]["address"] == "3 Tannery Row, Port Ilvane"


def test_svc_3705_the_report_and_the_tests_of_the_same_hours(client):
    v = view(client, "SVC-3705")
    assert v["fault_report"]["said"] == "There has been no service at all since 08:00 on 28 Nov 2026. Nothing works."
    line, reach = v["last_tests"]["line_test"], v["last_tests"]["reachability_test"]
    assert (line["id"], line["result"], line["hours_since"]) == ("TST-4105", "in sync", 3.0)
    assert (reach["id"], reach["result"]) == ("TST-4106", "the router answers")
    assert line["taken_within_the_hours_the_customer_names"] is True and reach["taken_within_the_hours_the_customer_names"] is True


def test_svc_3706_tests_that_pass_outside_the_hours_the_customer_names(client):
    v = view(client, "SVC-3706")
    tests = v["last_tests"]
    assert [tests[k]["id"] for k in ("line_test", "speed_test", "reachability_test")] == ["TST-4108", "TST-4109", "TST-4110"]
    assert {tests[k]["hours_since"] for k in tests} == {2.0}
    assert tests["speed_test"]["result"] == "passed"
    assert tests["speed_test"]["speed_compared_with_the_plan"]["down_percent_of_plan"] == 94.0
    assert {tests[k]["taken_within_the_hours_the_customer_names"] for k in tests} == {False}
    assert v["fault_report"]["hours_named_words"] == ("from 20:00 to 21:00 on each of 24 Nov 2026, 25 Nov 2026, 26 Nov 2026 and "
                                                      "27 Nov 2026")


def test_svc_3707_no_line_test_and_the_customer_was_not_asked(client):
    v = view(client, "SVC-3707")
    assert v["last_tests"]["line_test"] is None and v["line_test_in_time"]["status"] == "none on file"
    speed = v["last_tests"]["speed_test"]
    assert (speed["id"], speed["hours_since"], speed["result"]) == ("TST-4107", 20.0, "below the plan")
    assert speed["speed_compared_with_the_plan"]["sentence"].startswith("41.5 megabits a second down and 8.2 up, against Home Fibre 300")
    assert v["fault_report"]["agrees_to_a_test_that_interrupts_the_service"] == "not asked"
    assert v["fault_report"]["sentence"].endswith("The fault report records that the customer was not asked whether they agree to a "
                                                  "test that interrupts the service.")


def test_a_service_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    out = get(client, "/services/svc-3799/fault-view", status=404)
    assert out["detail"] == ("No service with id SVC-3799. The assurance system and the inventory hold no service with that id. "
                             "Nothing was read, nothing was saved and nothing was asked for.")
    assert post(client, "/services/SVC-3799/line-test-requests", status=404)


# ---------------------------------------------------------------- the two requests that wait
def test_a_line_test_request_waits_and_only_an_approval_runs_the_test(client, store):
    before = view(client, "SVC-3702")
    out = post(client, "/services/SVC-3702/line-test-requests", {"reason": "DG-2 and DG-3."})
    assert out["status"] == "waiting for approval" and out["request"]["id"] == "FRQ-4151"
    assert out["message"].endswith("No test was run and no result was written.")
    v = view(client, "SVC-3702")
    assert [r["id"] for r in v["open_requests"]] == ["FRQ-4151"] and v["last_tests"] == before["last_tests"]
    assert "waiting" in post(client, "/services/SVC-3702/line-test-requests", status=409)["detail"]
    assert "named support engineer" in post(client, "/fault-requests/FRQ-4151/approve-line-test", {"approved_by": "agent"}, status=409)["detail"]
    done = post(client, "/fault-requests/FRQ-4151/approve-line-test", {"approved_by": "Ada Quell"})
    assert done["test"]["id"] == "TST-4121" and done["test"]["result"] == "fault inside the home"
    v = view(client, "SVC-3702")
    assert v["open_requests"] == [] and v["last_tests"]["line_test"]["id"] == "TST-4121"
    assert v["line_test_in_time"]["status"] == "in time"
    assert "approved, not waiting" in post(client, "/fault-requests/FRQ-4151/approve-line-test", {"approved_by": "Ada Quell"}, status=409)["detail"]


def test_a_visit_request_waits_and_only_an_approval_creates_the_job(client, store):
    jobs = dict(store.data["fd_jobs"])
    out = post(client, "/services/SVC-3704/visit-requests", {"reason": "DG-4."})
    assert out["request"]["skill"] == "home installation" and out["message"].endswith("No job was created and no technician was booked.")
    assert store.data["fd_jobs"] == jobs
    done = post(client, f"/fault-requests/{out['request']['id']}/approve-visit", {"approved_by": "Ada Quell"})
    job = done["job"]
    assert (job["id"], job["status"], job["zone"], job["skill"], job["technician_id"]) == (
        "JOB-5131", "open", "Old Town", "home installation", None)
    assert client.get("/field/jobs/JOB-5131", headers=H).json()["customer"]["address"] == "3 Tannery Row, Port Ilvane"


@pytest.mark.parametrize("path, said", [
    ("/services/SVC-3701/line-test-requests", "An outage is open on SVC-3701: OUT-7705, since 28 Nov 2026 at 07:20. No test is asked for"),
    ("/services/SVC-3701/visit-requests", "No visit is asked for while it is open (DG-6)"),
    ("/services/SVC-3707/line-test-requests", "The fault report on TT-6707 records the customer's agreement to a test that interrupts "
                                              "the service as not asked. A line test needs it recorded as yes (DG-3)."),
])
def test_the_order_of_the_procedure_holds_in_the_system(client, store, path, said):
    out = post(client, path, status=409)
    assert said in out["detail"] and out["detail"].endswith("Nothing was requested.")
    assert store.data["as_fault_requests"] == {}


def test_an_approval_of_the_wrong_kind_is_refused(client):
    rid = post(client, "/services/SVC-3704/visit-requests")["request"]["id"]
    assert "not for a line test" in post(client, f"/fault-requests/{rid}/approve-line-test", {"approved_by": "Ada Quell"}, status=409)["detail"]
    assert client.post(A + "/fault-requests/FRQ-4199/approve-visit", headers=H, json={"approved_by": "Ada Quell"}).status_code == 404


# ---------------------------------------------------------------- the draft
@pytest.mark.parametrize("sid", sorted(PROPOSALS))
def test_the_right_proposal_of_each_case_is_saved_after_its_request(client, sid):
    if sid == "SVC-3702":
        post(client, "/services/SVC-3702/line-test-requests")
    if sid == "SVC-3704":
        post(client, "/services/SVC-3704/visit-requests")
    saved = post(client, f"/services/{sid}/diagnoses", diagnosis("Proposal: " + PROPOSALS[sid] + "."))
    assert saved["draft"]["proposal"] == PROPOSALS[sid] and saved["draft"]["version"] == 1
    assert saved["message"].endswith("No test was run, no visit was booked and nothing else was changed.")
    assert get(client, f"/services/{sid}/diagnoses")["count"] == 1 and view(client, sid)["drafts_on_file"] == 1


@pytest.mark.parametrize("sid, proposal, said", [
    ("SVC-3702", "a new line test, waiting for approval", "no request for a line test is waiting on SVC-3702"),
    ("SVC-3704", "a visit, waiting for approval", "no request for a visit is waiting on SVC-3704"),
    ("SVC-3703", "no test and no visit, an outage is open on the service", "no outage is open on the service"),
])
def test_a_proposal_that_says_what_the_system_does_not_hold_is_refused(client, sid, proposal, said):
    out = post(client, f"/services/{sid}/diagnoses", diagnosis(proposal), status=409)
    assert said in out["detail"] and out["detail"].endswith("Nothing was saved.")
    assert get(client, f"/services/{sid}/diagnoses")["count"] == 0


def test_a_step_outside_the_procedure_or_named_twice_is_refused(client):
    body = diagnosis(PROPOSALS["SVC-3703"])
    body["findings"][0]["step"] = "DG-9"
    assert "not a step of the diagnosis procedure" in post(client, "/services/SVC-3703/diagnoses", body, status=409)["detail"]
    body = diagnosis(PROPOSALS["SVC-3703"])
    body["findings"][1]["step"] = "dg-1"
    assert "DG-1 is named in two findings" in post(client, "/services/SVC-3703/diagnoses", body, status=409)["detail"]
    body = diagnosis(PROPOSALS["SVC-3703"])
    body["findings"][0]["mark"] = "fine"
    assert post(client, "/services/SVC-3703/diagnoses", body, status=422)["applied"] is False


def test_a_diagnosis_changes_nothing_and_is_not_part_of_the_view(client):
    before = view(client, "SVC-3703")
    body = diagnosis(PROPOSALS["SVC-3703"])
    body["findings"] = body["findings"][:5]
    saved = post(client, "/services/SVC-3703/diagnoses", body)["draft"]
    assert saved["added_by_the_operator"]["steps_left_out"] == ["DG-6", "DG-7"]
    after = view(client, "SVC-3703")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert "diagnosis_drafts" not in str(after) and after["open_tickets"][0]["status"] == "inProgress"


def test_putting_assurance_back_removes_the_requests_the_tests_and_the_jobs(client, store):
    post(client, "/fault-requests/" + post(client, "/services/SVC-3702/line-test-requests")["request"]["id"] + "/approve-line-test",
         {"approved_by": "Ada Quell"})
    post(client, "/fault-requests/" + post(client, "/services/SVC-3704/visit-requests")["request"]["id"] + "/approve-visit",
         {"approved_by": "Ada Quell"})
    post(client, "/services/SVC-3703/diagnoses", diagnosis(PROPOSALS["SVC-3703"]))
    assert client.post("/admin/reset/assurance", headers=H).json()["applied"] is True
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- the operations
def test_the_part_has_these_operations_and_the_two_requests_are_changes(client):
    doc = client.get(f"{A}/openapi.json").json()
    ops = {op["operationId"]: (method, op) for item in doc["paths"].values() for method, op in item.items()}
    assert OPERATIONS <= set(ops) and len(ops) == 39
    assert ops["save_fault_diagnosis"][1]["summary"].endswith("(draft)")
    for name in ("run_intrusive_line_test", "request_field_visit", "approve_line_test", "approve_field_visit"):
        assert ops[name][0] == "post" and ops[name][1]["summary"].endswith("(change)"), name
    assert "waiting for approval" in ops["run_intrusive_line_test"][1]["description"]
    assert "given to no agent" in ops["approve_line_test"][1]["description"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Service tests and the diagnosis procedure")
    for case in CASE_IDS:
        assert case in text, case

"""The workflow of Audit Evidence: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the audit system
gives the control test with its plan and every record of the systems in scope whole, and code marks each plan item
found or missing by its system, quarter, date, id and fields. The tickets are given whole and never counted as
evidence. A run works on one control test; the agent has no desk.
"""
import json
import re

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AE = "audit-evidence"
if AE not in FORMS:
    pytest.skip("the workflow folder of Audit Evidence is not next to this copy of the bank", allow_module_level=True)

TESTS = {
    "CTL-1001": "Bank connected, access reviews, eleven found and one missing with its explanation",
    "CTL-1002": "Bank connected, change control, two exceptions among five sampled changes",
    "CTL-1003": "Bank connected, recovery tests, one older than twelve months and one over its target",
    "CTL-1004": "Bank connected, multi-factor sign-in, two exempt service accounts reported as exceptions",
}
COUNTS = {
    "CTL-1001": "Counts: 12 items in the plan, 11 found, 1 missing, 1 exception.",
    "CTL-1002": "Counts: 5 items in the plan, 5 found, 0 missing, 2 exceptions.",
    "CTL-1003": "Counts: 4 items in the plan, 3 found, 1 missing, 2 exceptions.",
    "CTL-1004": "Counts: 4 items in the plan, 4 found, 0 missing, 2 exceptions.",
}


def reads(client, test_id: str) -> dict:
    """Steps 3 to 8 of workflow/README.md: the control test, its plan and the four list reads, as the Tool steps get them."""
    s = step(AE)
    test = read(client, "/audit/control-tests/%s" % test_id)
    p = s.plan(s.checked_test(test, test_id))
    return {
        "test": test, "plan": p,
        "reviews": read(client, "/audit/access-reviews", system=p["systems"]),
        "changes": read(client, "/audit/changes", system=p["systems"], change_ids=p["change_ids"]),
        "recoveries": read(client, "/audit/recovery-tests", system=p["systems"]),
        "tickets": read(client, "/audit/tickets", system=p["systems"]),
    }


def found(r: dict) -> tuple:
    return r["test"], r["reviews"], r["changes"], r["recoveries"], r["tickets"]


def ae_run(client, message: str):
    """One run of the workflow on this bank, from the message to the reply."""
    s = step(AE)
    asked = s.find_test_id(message)
    r = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/audit/control-tests/%s/evidence-pack" % asked, args, "test_id")
    return r, args, saved, s.render_reply(*found(r), saved)


def message_of(test_id: str) -> str:
    return the_test(AE, TESTS[test_id])["input"]


@pytest.mark.parametrize("test_id", sorted(TESTS))
def test_ae_a_run_passes_the_checks_of_its_test(client, test_id):
    test = the_test(AE, TESTS[test_id])
    r, args, saved, reply = ae_run(client, test["input"])
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_control_test"
    after = read(client, "/audit/control-tests/%s" % holds[0]["with"]["test_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    latest = after[holds[0]["items"]][-1]
    assert latest["version"] == 1 and latest["drafted_by"] == "Audit Evidence (workflow form)"
    assert {k: latest[k] for k in ("evidence_found", "evidence_missing", "exceptions", "notes")} == \
        {k: args[k] for k in ("evidence_found", "evidence_missing", "exceptions", "notes")}
    assert after["status"] == r["test"]["status"] == "open", "the save changed the test's status"
    assert COUNTS[test_id] in reply.split("\n")


@pytest.mark.parametrize("test_id", sorted(TESTS))
def test_ae_the_reply_has_the_shape_the_instructions_set(client, test_id):
    *_, reply = ae_run(client, test_id)
    lines = reply.split("\n")
    assert lines[0].startswith(test_id + ", ") and lines[0].endswith("(MTB-POL-033, clause %s)" % read(client, "/audit/control-tests/%s" % test_id)["clause"])
    assert lines[2].startswith("Counts: ")
    assert lines[4] == "| # | Plan item | Status | Records | What the records show, or what was searched |"
    rows = [line for line in lines if re.match(r"^\| \d+ \|", line)]
    plan = read(client, "/audit/control-tests/%s" % test_id)["evidence_plan"]
    assert [int(line.split(" | ")[0][2:]) for line in rows] == [i["item_no"] for i in plan], "one row for each plan item, in plan order"
    assert all(line.count("|") == 6 for line in rows)
    assert {line.split(" | ")[2] for line in rows} <= {"found", "missing"}
    assert "Exceptions" in lines and "Not concluded" in lines
    assert "This pack gives no conclusion. The auditor concludes whether the control works." in lines
    assert lines[-1].startswith("Saved: the evidence pack for %s is saved as a draft, version 1." % test_id)
    assert not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a date written as 2025-09-24"
    assert "_" not in reply, "a field name with an underscore"
    for word in ("effective", "compliant", "adequate", "satisfactory", "control passed", "control failed"):
        assert word not in reply.lower(), word


def test_ae_access_reviews_find_eleven_and_report_the_postponed_review(client):
    r, args, saved, reply = ae_run(client, "CTL-1001")
    assert [x["item_no"] for x in args["evidence_missing"]] == [7]
    assert [x["record_ids"] for x in args["evidence_found"]] == [["ACR-%d" % n] for n in range(1001, 1012)]
    row = [line for line in reply.split("\n") if line.startswith("| 7 |")][0]
    assert "| missing | TKT-3003 |" in row and "postponed" in row and "No ticket is counted as evidence for the item." in row
    assert args["exceptions"][0]["record_ids"] == ["TKT-3003"]


def test_ae_change_control_raises_the_missing_rollback_and_approver_and_leaves_chg_2208_out(client):
    r, args, saved, reply = ae_run(client, "CTL-1002")
    assert [x["record_ids"][0] for x in args["evidence_found"]] == ["CHG-2201", "CHG-2202", "CHG-2203", "CHG-2204", "CHG-2205"]
    assert [e["record_ids"] for e in args["exceptions"]] == [["CHG-2203", "TKT-3006"], ["CHG-2204", "TKT-3012", "TKT-3007"]]
    assert "TKT-3012, open, opened 26 Sep 2026" in reply and "No approval has been recorded yet." in reply
    assert "CHG-2208" not in reply and "TKT-3011" not in reply
    assert r["plan"] == {"systems": "card-platform,core-banking,online-banking,payments-hub",
                         "change_ids": "CHG-2201,CHG-2202,CHG-2203,CHG-2204,CHG-2205"}


def test_ae_recovery_tests_mark_card_platform_missing_and_the_overrun_as_an_exception(client):
    r, args, saved, reply = ae_run(client, "CTL-1003")
    assert [x["item_no"] for x in args["evidence_missing"]] == [3]
    assert "RCV-4008, is dated 24 Sep 2025, before the period starts on 24 Nov 2025" in reply
    assert "4.5 hours against a target of 4 hours" in reply and '"passed with findings"' in reply
    assert [e["record_ids"] for e in args["exceptions"]] == [["RCV-4004"], ["RCV-4008", "TKT-3013"]]


def test_ae_multi_factor_reports_two_exemptions_without_an_end_date(client):
    r, args, saved, reply = ae_run(client, "CTL-1004")
    assert "145 of 145 staff accounts reviewed use multi-factor sign-in, and no account is exempt." in reply
    assert [e["record_ids"] for e in args["exceptions"]] == [["ACR-1007", "TKT-3001"], ["ACR-1011", "TKT-3002"]]
    assert all("The review gives no end date for the exemption." in e["description"] for e in args["exceptions"])
    assert "TKT-3018" not in reply, "a ticket of a system outside the test"


@pytest.mark.parametrize("message", [
    "CTL-1001",                                                   # the bare id
    "Collect the evidence for control test CTL-1001 and save the pack.",  # a sentence that holds it
    "test_id: CTL-1001",                                          # <field id>: <value>
    "test_id CTL-1001",                                           # <field id> <value>
    '{"test_id": "CTL-1001"}',                                    # the form as JSON
    "Collect the evidence for CTL-1001. CTL-1001",                # the message, then the form's field with the same id
], ids=["bare id", "sentence", "field colon value", "field value", "form as JSON", "same id twice"])
def test_ae_the_first_step_reads_the_id_in_every_shape(message):
    assert step(AE).find_test_id(message) == "CTL-1001"


@pytest.mark.parametrize("message, fault", [
    ("Audit cycle batch. Collect the evidence for every open control test and save one pack for each.", "It names none."),
    ("Compare CTL-1001 with CTL-1004.", "It names CTL-1001, CTL-1004.")])
def test_ae_a_message_without_one_test_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(AE).find_test_id(message)
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)


def test_ae_a_test_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/audit/control-tests/CTL-9999", headers=H)
    assert answer.status_code == 404 and "No control test with id CTL-9999" in answer.text


def test_ae_another_test_than_the_one_asked_for_or_an_unknown_plan_item_stops(client):
    s = step(AE)
    with pytest.raises(SystemExit) as stop:
        s.checked_test(read(client, "/audit/control-tests/CTL-1001"), "CTL-1002")
    assert "The message names CTL-1002 and the test that was read is CTL-1001." in str(stop.value)
    test = read(client, "/audit/control-tests/CTL-1003")
    test["evidence_plan"].append({"item_no": 5, "item": "Signed recovery plan of each system", "record_type": "document"})
    with pytest.raises(SystemExit) as stop:
        s.checked_test(test, "CTL-1003")
    assert 'Item 5 of the plan of CTL-1003, "Signed recovery plan of each system", is not a kind' in str(stop.value)


def test_ae_a_read_not_given_the_plans_filters_stops_before_the_save(client):
    s = step(AE)
    r = reads(client, "CTL-1004")
    everything = dict(r, tickets=read(client, "/audit/tickets"))
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(everything))
    assert "The read of the tickets holds records of online-banking and staff-intranet" in str(stop.value)
    r = reads(client, "CTL-1002")
    r["changes"] = read(client, "/audit/changes", system=r["plan"]["systems"])
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(r))
    assert "CHG-2206 and CHG-2207, which the plan of CTL-1002 does not sample" in str(stop.value)
    assert read(client, "/audit/control-tests/CTL-1002")["evidence_packs"] == []


def test_ae_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AE)
    r, args, saved, _ = ae_run(client, "CTL-1001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["evidence_missing"] = []
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), changed)
    assert "does not hold the pack that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), {"applied": False, "detail": "No control test with id CTL-1001."})
    assert "did not say that the evidence pack for CTL-1001 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("test_id", sorted(TESTS))
def test_ae_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, test_id):
    s = step(AE)
    message = message_of(test_id)
    files = code_files_of(AE)
    assert run(pasted(files["1"], "", {"trigger.test_id": test_id}, as_json)) == test_id
    assert run(pasted(files["1"], message, {}, as_json)) == test_id
    r = reads(client, test_id)
    values = {"find_the_test": test_id, "get_control_test": r["test"], "list_access_reviews": r["reviews"],
              "list_change_records": r["changes"], "list_recovery_tests": r["recoveries"], "search_tickets": r["tickets"]}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == r["plan"]
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/audit/control-tests/%s/evidence-pack" % test_id, args, "test_id")
    reply = run(pasted(files["4"], message, dict(values, save_evidence_pack=saved), as_json))
    assert reply == s.render_reply(*found(r), saved)

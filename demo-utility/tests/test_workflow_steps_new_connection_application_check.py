"""The workflow of New Connection Application Check: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the network system's
read of a connection application gives every checklist measure with its standing and sentence, and code writes the
check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

NC = "new-connection-application-check"
if NC not in FORMS:
    pytest.skip("the workflow folder of New Connection Application Check is not next to this copy of the utility", allow_module_level=True)

APPLICATIONS = ("NC-8101", "NC-8102", "NC-8103", "NC-8104", "NC-8105")


def nc_run(client, application_id: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md. A case may be given in place of the read."""
    s = step(NC)
    asked = s.find_application_id("Check new connection application %s." % application_id)
    case = s.checked_read(case or read(client, "/network/connection-applications/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/network/connection-applications/%s/checks" % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


def _table(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and not line.startswith("| # ")]


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_nc_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(NC, "Check new connection application %s." % application_id)
    before = read(client, "/network/connection-applications/%s" % application_id)
    case, args, saved, reply = nc_run(client, application_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/network/connection-applications/%s/checks" % application_id) == []
    after = read(client, "/network/connection-applications/%s" % application_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert after["status"] == "awaiting check"


@pytest.mark.parametrize("application_id, marks", [
    ("NC-8101", ["met"] * 6), ("NC-8102", ["met"] * 4 + ["not met", "met"]), ("NC-8103", ["met"] * 3 + ["not met", "met", "met"]),
    ("NC-8104", ["met"] * 5 + ["disagree"]), ("NC-8105", ["met"] * 6)])
def test_nc_the_save_holds_one_row_for_each_item_in_order(client, application_id, marks):
    case, args, saved, reply = nc_run(client, application_id)
    rows = saved["draft"]["rows"]
    assert [r["check"] for r in rows] == ["CL-1", "CL-2", "CL-3", "CL-4", "CL-5", "CL-6"]
    assert [r["mark"] for r in rows] == marks
    assert saved["draft"]["drafted_by"] == "New Connection Application Check (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5
    table = _table(reply)
    assert [r[1].split(",")[0] for r in table] == ["CL-1", "CL-2", "CL-3", "CL-4", "CL-5", "CL-6"]
    assert table[0][1] == "CL-1, Proof of ownership of the premises, or the owner's written consent"


def test_nc_a_premises_already_connected_names_the_usage_point_and_chooses_neither(client):
    *_, args, saved, reply = nc_run(client, "NC-8104")
    row = args["rows"][5]
    assert row["source"] == "UP-4116" and row["mark"] == "disagree"
    assert "UP-4116 on TX-653 with meter MTR-5116" in row["what_the_application_shows"]
    assert "The network model holds at the address: UP-4116 (electricity); UP-4127 (water)." in reply


def test_nc_the_headroom_is_the_systems_and_no_other_application_is_taken_off_it(client):
    nc_run(client, "NC-8104")
    *_, args, saved, reply = nc_run(client, "NC-8105")
    assert "114 kVA, is exactly the headroom" in args["rows"][4]["what_the_application_shows"]
    assert "NC-8104" not in reply and "94 kVA" not in reply


def test_nc_a_usage_point_registered_for_life_support_has_a_row_of_its_own_after_cl_6(client):
    """No case of tests.yaml has one. A read with UP-4116 registered for life support gives a seventh row after CL-6,
    with CL-6's mark, which the utility saves; the summary names it."""
    case = read(client, "/network/connection-applications/NC-8104")
    case["added_by_the_utility"]["usage_points_at_the_address"][0]["life_support_registered"] = True
    *_, args, saved, reply = nc_run(client, "NC-8104", case)
    assert [r["check"] for r in saved["draft"]["rows"]][5:] == ["CL-6", "Registered for life support"]
    assert args["rows"][6] == {"check": "Registered for life support", "source": "UP-4116", "mark": "disagree", "what_the_application_shows":
                               "UP-4116, the electricity usage point at 11 Brook End, Tallowby, is registered for life support."}
    assert "UP-4116 (electricity), registered for life support" in reply
    assert _table(reply)[6][0] == "7" and _table(reply)[6][4] == "disagree"


@pytest.mark.parametrize("n, proposal", [(0, "for the connections engineer, complete"), (1, "back to the applicant"),
                                         (2, "for the connections engineer, complete")])
def test_nc_an_application_that_arrives_by_the_event_is_checked(client, n, proposal):
    """Not a test of tests.yaml: the three templates of the arrival, in turn."""
    made = [client.post("/admin/simulate/connection-application", headers=H).json() for _ in range(n + 1)][-1]
    *_, args, saved, reply = nc_run(client, made["item_id"])
    assert args["proposal"] == proposal
    assert (args["rows"][1]["mark"] == "not met") is (n == 1)


@pytest.mark.parametrize("message, fault", [("Check the application for 52 Orchard Gate.", "It names none."),
                                            ("Compare NC-8104 with NC-8105.", "It names NC-8104, NC-8105.")])
def test_nc_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(NC).find_application_id(message)
    assert fault in str(stop.value) and "Nothing was checked or saved." in str(stop.value)


def test_nc_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(NC).find_application_id("Check new connection application NC-8101. NC-8101") == "NC-8101"


def test_nc_an_application_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/network/connection-applications/NC-8199", headers=H)
    assert answer.status_code == 404 and "No connection application with id NC-8199" in answer.text and "nothing was saved" in answer.text


def test_nc_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(NC).checked_read(read(client, "/network/connection-applications/NC-8101"), "NC-8102")
    assert "The message names NC-8102 and the application that was read is NC-8101." in str(stop.value)
    assert read(client, "/network/connection-applications/NC-8102/checks")["items"] == []


def test_nc_a_read_that_lacks_an_item_of_the_checklist_stops(client):
    case = read(client, "/network/connection-applications/NC-8101")
    case["added_by_the_utility"]["checklist_measures"].pop(2)
    with pytest.raises(SystemExit) as stop:
        step(NC).checked_read(case, "NC-8101")
    assert "one measure for each item of the checklist" in str(stop.value)


def test_nc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(NC)
    case, args, saved, _ = nc_run(client, "NC-8102")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][4]["mark"] = "met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of NC-8102 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["NC-8102", "NC-8104"])
def test_nc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(NC)
    message = "Check new connection application %s." % application_id
    files = code_files_of(NC)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    case = read(client, "/network/connection-applications/%s" % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_connection_application": case, "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(client, "/network/connection-applications/%s/checks" % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_connection_application": case, "save_connection_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)

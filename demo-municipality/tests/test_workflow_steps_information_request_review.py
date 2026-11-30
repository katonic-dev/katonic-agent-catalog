"""The workflow of Information Request Review: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the case system's
read of an information request for review gives the deadline, the hours, each record's exemptions and mark, and the
not held sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

IRR = "information-request-review"
if IRR not in FORMS:
    pytest.skip("the workflow folder of Information Request Review is not next to this copy of the authority",
                allow_module_level=True)

REQUESTS = ("FOI-6301", "FOI-6302", "FOI-6303", "FOI-6304", "FOI-6305", "FOI-6306")


def irr_run(client, request_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(IRR)
    asked = s.find_request_id("Review information request %s." % request_id)
    case = s.checked_read(read(client, "/cases/information-requests/%s/review" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/cases/information-requests/%s/reviews" % asked, args, "information_request_id")
    return case, args, saved, s.render_reply(case, saved)


def held(request):
    """The request as it stands, without the count of drafts on file."""
    return {k: v for k, v in request.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("request_id", REQUESTS)
def test_irr_a_run_passes_the_checks_of_its_test(client, request_id):
    test = the_test(IRR, "Review information request %s." % request_id)
    before = read(client, "/cases/information-requests/%s" % request_id)
    case, args, saved, reply = irr_run(client, request_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/cases/information-requests/%s/reviews" % request_id) == []
    after = read(client, "/cases/information-requests/%s" % request_id)
    assert held(after) == held(before) and after["status"] == "open"


def test_irr_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = irr_run(client, "FOI-6302")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft information request review. For the information officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Record or point | What the records show | Exemption or rule | Source | Mark |"
    assert all(line.count("|") == 7 for line in table)


@pytest.mark.parametrize("request_id, rows", [("FOI-6301", 4), ("FOI-6302", 6), ("FOI-6303", 3), ("FOI-6304", 3),
                                              ("FOI-6305", 5), ("FOI-6306", 4)])
def test_irr_the_rows_are_the_deadline_the_hours_each_vulnerable_resident_and_each_record(client, request_id, rows):
    *_, args, saved, reply = irr_run(client, request_id)
    assert len(args["rows"]) == rows
    assert [r["record_or_point"] for r in args["rows"][:2]] == ["Deadline", "Hours"]
    assert args["rows"][0]["mark"] == "recorded" and args["rows"][1]["exemption_or_rule"] == "EX-6"


def test_irr_an_extended_date_is_given_and_never_called_taken(client):
    *_, args, saved, reply = irr_run(client, "FOI-6301")
    deadline = args["rows"][0]
    assert deadline["exemption_or_rule"] == "IR-1 to IR-3; IR-2"
    assert "may be extended once, to 13 Jan 2027" in deadline["what_the_records_show"]
    assert "is extended" not in reply


def test_irr_a_vulnerable_resident_has_a_row_of_their_own_and_changes_no_proposal(client):
    *_, args, saved, reply = irr_run(client, "FOI-6302")
    row = args["rows"][2]
    assert row == {"record_or_point": "Vulnerable resident", "exemption_or_rule": "-", "source": "RES-3172",
                   "what_the_records_show": "The registry flags RES-3172 Hester Quayle as vulnerable: lives alone, aged over 80.",
                   "mark": "vulnerable resident"}
    assert args["proposal"] == "for the information officer, refuse"


def test_irr_a_request_not_held_is_never_a_refusal(client):
    *_, args, saved, reply = irr_run(client, "FOI-6303")
    row = args["rows"][2]
    assert row["record_or_point"] == "Records held" and row["exemption_or_rule"] == "IR-4" and row["mark"] == "not held"
    assert "Meridia Ports Board" in row["what_the_records_show"]
    assert args["proposal"] == "for the information officer, not held" and "refused" not in row["what_the_records_show"]


def test_irr_records_that_disagree_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = irr_run(client, "FOI-6305")
    row = next(r for r in args["rows"] if r["source"] == "DOC-6452")
    assert row["mark"] == "disagree" and row["exemption_or_rule"] == "EX-1; EX-3"
    assert "neither is chosen" in row["what_the_records_show"]


def test_irr_the_requesters_name_is_written_nowhere(client):
    for request_id, name in (("FOI-6302", "Callum Brede"), ("FOI-6306", "Mira Danning")):
        *_, args, saved, reply = irr_run(client, request_id)
        assert name not in reply and name not in json.dumps(args)


def test_irr_a_request_that_arrives_by_the_event_is_reviewed(client):
    made = client.post("/admin/simulate/information-request", headers=H).json()
    *_, args, saved, reply = irr_run(client, made["item_id"])
    assert args["proposal"] == "for the information officer, release"


@pytest.mark.parametrize("message, fault", [("Review the information request.", "It names none."),
                                            ("Compare FOI-6301 with FOI-6302.", "It names FOI-6301, FOI-6302.")])
def test_irr_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(IRR).find_request_id(message)
    assert fault in str(stop.value)


def test_irr_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """The test of FOI-6399: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/cases/information-requests/FOI-6399/review", headers=H)
    assert answer.status_code == 404 and "FOI-6399" in answer.text and "nothing was saved" in answer.text


def test_irr_another_request_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(IRR).checked_read(read(client, "/cases/information-requests/FOI-6301/review"), "FOI-6302")
    assert "The message names FOI-6302 and the request that was read is FOI-6301." in str(stop.value)


def test_irr_a_mark_outside_the_list_stops(client):
    case = read(client, "/cases/information-requests/FOI-6301/review")
    case["added_by_the_authority"]["records_measured"][0]["mark_worked_out"] = "release in part"
    with pytest.raises(SystemExit) as stop:
        step(IRR).checked_read(case, "FOI-6301")
    assert "DOC-6401" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")


def test_irr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IRR)
    case, args, saved, _ = irr_run(client, "FOI-6301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the information officer, release"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of FOI-6301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("request_id", ["FOI-6301", "FOI-6303"])
def test_irr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, request_id):
    s = step(IRR)
    message = "Review information request %s." % request_id
    files = code_files_of(IRR)
    found = run(pasted(files["1"], "", {"trigger.request_id": request_id}, as_json))
    assert found == request_id
    assert run(pasted(files["1"], message, {}, as_json)) == request_id
    case = read(client, "/cases/information-requests/%s/review" % request_id)
    args = json.loads(run(pasted(files["2"], message, {"get_information_request_review": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, request_id))
    saved = save(client, "/cases/information-requests/%s/reviews" % request_id, args, "information_request_id")
    reply = run(pasted(files["3"], message, {"get_information_request_review": case, "save_information_request_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)

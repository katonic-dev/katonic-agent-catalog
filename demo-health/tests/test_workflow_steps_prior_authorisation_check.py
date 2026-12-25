"""The workflow of Prior Authorisation Check: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the revenue system's
read of a prior authorisation request's check gives every measure with its standing and sentence, each document asked
with its state, the register's flag and the proposal the rules give, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PA = "prior-authorisation-check"
if PA not in FORMS:
    pytest.skip("the workflow folder of Prior Authorisation Check is not next to this copy of the organisation",
                allow_module_level=True)

REQUESTS = ("PA-8101", "PA-8102", "PA-8103", "PA-8104", "PA-8105", "PA-8106", "PA-8115")


def message(request_id: str) -> str:
    return "Check prior authorisation %s." % request_id


def case_path(request_id: str) -> str:
    return "/revenue/authorisation-requests/%s/check" % request_id


def checks_path(request_id: str) -> str:
    return "/revenue/authorisation-requests/%s/checks" % request_id


def pa_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(PA)
    asked = s.find_request(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, checks_path(args["request_id"]), args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("request_id", REQUESTS)
def test_pa_a_run_passes_the_checks_of_its_test(client, request_id):
    test = the_test(PA, message(request_id))
    case, args, saved, reply = pa_run(client, message(request_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], checks_path(holds[0]["with"]["request_id"])) == []
    after = read(client, case_path(request_id))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["authorisation_checks"] == case["drafts_on_file"]["authorisation_checks"] + 1


def test_pa_each_row_is_the_systems_sentence_and_standing(client):
    case, args, saved, reply = pa_run(client, message("PA-8101"))
    measures = case["added_by_the_organisation"]["rule_measures"]
    assert [r["rule"] for r in args["rows"]] == [m["rule"] for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["source"] for r in args["rows"]] == [m["source"] for m in measures]
    for row, m in zip(args["rows"], measures):
        assert row["what_the_records_show"].startswith(m["sentence"])
    assert args["rows"][0]["check"] == "Coverage on the planned date"
    assert len(rows_of(reply)) == 9 and all(len(r) == 6 and not r[1].startswith("-") for r in rows_of(reply))


def test_pa_the_documents_row_lists_each_document_asked_with_its_kind_and_state(client):
    *_, args, saved, reply = pa_run(client, message("PA-8101"))
    docs = [r for r in args["rows"] if r["rule"] == "PR-4"][0]["what_the_records_show"]
    assert docs.endswith("Documents asked: referral, administrative, complete; specialist assessment, clinical, complete; "
                         "imaging report, clinical, complete; consent to share records, from the patient, complete.")
    *_, args, saved, reply = pa_run(client, message("PA-8102"))
    docs = [r for r in args["rows"] if r["rule"] == "PR-4"][0]
    assert docs["mark"] == "incomplete" and "physiotherapy assessment, clinical, incomplete" in docs["what_the_records_show"]


def test_pa_a_pended_request_stays_open_and_a_limit_met_exactly_is_met(client):
    *_, args, saved, reply = pa_run(client, message("PA-8102"))
    by = {r["rule"]: r for r in args["rows"]}
    assert by["PR-9"]["mark"] == "pended" and "stays open" in by["PR-9"]["what_the_records_show"]
    assert by["PR-1"]["mark"] == "met" and by["PR-7"]["mark"] == "met"
    assert "signed physiotherapy assessment needed" in args["summary"] and "stays open" in args["summary"]


def test_pa_an_approval_on_file_satisfies_the_request(client):
    *_, args, saved, reply = pa_run(client, message("PA-8103"))
    assert [(r["rule"], r["mark"]) for r in args["rows"]][2:4] == [("PR-6", "met"), ("PR-3", "satisfied")]
    assert "PR-3 satisfied: PA-8113" in args["summary"]


def test_pa_a_flagged_patient_has_a_row_of_their_own_and_a_summary_line(client):
    *_, args, saved, reply = pa_run(client, message("PA-8104"))
    flag = args["rows"][-1]
    assert flag == {"check": "Vulnerable patient", "what_the_records_show": flag["what_the_records_show"], "rule": "-",
                    "source": "PAT-1153", "mark": "recorded"}
    assert "a learning disability; a named carer attends appointments" in flag["what_the_records_show"]
    assert ("Flagged patient: PAT-1153 Matthias Orle, vulnerability: a learning disability; a named carer attends "
            "appointments. The flag changes no proposal.") in args["summary"]
    assert "who has no coverage and pays for themselves" in args["summary"]


def test_pa_two_records_that_disagree_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = pa_run(client, message("PA-8105"))
    pr5 = [r for r in args["rows"] if r["rule"] == "PR-5"][0]
    assert pr5["mark"] == "disagree" and "neither is chosen" in pr5["what_the_records_show"]
    assert "To settle first: PR-5, where the referral and the request name different procedures." in args["summary"]


def test_pa_rules_silent_name_no_document(client):
    *_, args, saved, reply = pa_run(client, message("PA-8106"))
    by = {r["rule"]: r for r in args["rows"]}
    assert by["PR-2"]["mark"] == by["PR-4"]["mark"] == "rules silent"
    assert "Documents asked" not in by["PR-4"]["what_the_records_show"]


def test_pa_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for request_id in REQUESTS:
        *_, args, saved, reply = pa_run(client, message(request_id))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]
        for word in ("deny", "denied", "refused"):
            assert word not in reply.replace("is not refused", "")


@pytest.mark.parametrize("n, proposal", [(0, "for the authorisation officer, ready to send"),
                                         (1, "back to the clinic for documents"),
                                         (2, "for the authorisation officer, not needed")])
def test_pa_a_request_that_arrives_is_checked_from_the_arrivals_message(client, n, proposal):
    for _ in range(n + 1):
        made = client.post("/admin/simulate/procedure-booked", headers=H).json()
    assert made["item_id"] in made["message"]
    case, args, saved, reply = pa_run(client, made["message"])
    assert case["id"] == made["item_id"]
    assert args["proposal"] == proposal


def test_pa_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """Test 9 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(PA, message("PA-8199"))
    assert step(PA).find_request(message("PA-8199")) == "PA-8199"
    answer = client.get(case_path("PA-8199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "PA-8101",
    "Check prior authorisation PA-8101.",
    "request_id: PA-8101",
    "request_id: PA-8101 PA-8101",
    "request_id PA-8101",
    '{"request_id": "PA-8101"}',
    '{"request_id": "PA-8101"} PA-8101',
    "Check prior authorisation pa-8101.",
    "Check prior authorisation PA-8101.\nrequest_id: PA-8101",
    "A procedure that may need prior authorisation was booked: PA-8101, knee joint replacement (HX-PK210) for PAT-1150, "
    "planned for 21 Dec 2026, payer ORG-502. Check prior authorisation PA-8101.",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field", "the arrival's message"])
def test_pa_the_request_is_found_in_every_shape_the_platform_sends(sent):
    assert step(PA).find_request(sent) == "PA-8101"


@pytest.mark.parametrize("sent, fault", [
    ("Check prior authorisation PA-8101 and PA-8102.", "it names PA-8101 and PA-8102."),
    ("Check the prior authorisation.", "The message names no prior authorisation request."),
    ('{"request_id": ""}', "The message names no prior authorisation request."),
    ("", "The message names no prior authorisation request."),
])
def test_pa_a_message_without_one_request_stops_first(sent, fault):
    assert fault in stopped(step(PA).find_request, sent)


def test_pa_another_request_than_the_one_asked_for_stops(client):
    said = stopped(step(PA).checked_read, read(client, case_path("PA-8101")), "PA-8102")
    assert "The message names PA-8102 and the request that was read is PA-8101." in said


def test_pa_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(PA)
    case = read(client, case_path("PA-8101"))
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "back to the clinic for documents"
    assert "the marks give the proposal" in stopped(s.checked_read, changed, "PA-8101")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["rule_measures"][0]["standing"] = "refused"
    assert 'has the standing "refused"' in stopped(s.checked_read, changed, "PA-8101")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["rule_measures"][0]["standing"] = "pended"
    assert "which that rule does not give" in stopped(s.checked_read, changed, "PA-8101")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["rule_measures"][5]
    assert "the measures are" in stopped(s.checked_read, changed, "PA-8101")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["rule_measures"][4]["facts"]["documents"][1]["state"] = "missing"
    assert "PR-4 is complete and its documents give missing" in stopped(s.checked_read, changed, "PA-8101")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["rule_measures"]
    assert "lacks rule_measures" in stopped(s.checked_read, changed, "PA-8101")
    flagged = read(client, case_path("PA-8104"))
    changed = json.loads(json.dumps(flagged))
    changed["added_by_the_organisation"]["rule_measures"].pop()
    assert "do not end with one row for the flag" in stopped(s.checked_read, changed, "PA-8104")


def test_pa_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PA)
    case, args, saved, _ = pa_run(client, message("PA-8101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the clinic for documents"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of PA-8101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("PA-8101"), message("PA-8104"), '{"request_id": "PA-8102"} PA-8102'])
def test_pa_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(PA)
    files = code_files_of(PA)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_request(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_authorisation_check": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, checks_path(args["request_id"]), args, "request_id")
    reply = run(pasted(files["3"], sent, {"get_authorisation_check": case, "save_authorisation_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)

def test_pa_a_request_that_is_with_the_payer_ends_the_run_with_nothing_saved(client):
    r = client.post("/revenue/authorisation-requests/PA-8101/send", headers=H, json={"sent_by": "STF-9901"})
    assert r.status_code == 200, r.text
    said = stopped(step(PA).checked_read, read(client, case_path("PA-8101")), "PA-8101")
    assert said.startswith("PA-8101 was sent to Harbourline Health Insurance (ORG-502) on 30 Nov 2026 by STF-9901 Casper Winlow")
    assert said.endswith("There is nothing to check before sending. Nothing was saved.")
    client.post("/admin/simulate/payer-reply", headers=H)
    *_, args, saved, reply = pa_run(client, message("PA-8101"))
    assert args["proposal"] == "for the authorisation officer, not needed"

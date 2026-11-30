"""The workflow of Coding Query Review, held to this organisation at organisation date 2026-11-30.

There is no model step: the revenue system measures every item of a coding query against the coding rules, and code
writes every row, the summary and the proposal. These tests run the steps of
../healthcare/agents/coding-query-review/workflow/step.py against the organisation's real answers, through the same
operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The general
tests of every workflow folder are in test_workflow_steps.py.
"""
import json
import re

import pytest

from conftest import H
from test_workflow_steps import code_step, failures, pasted, read, run, save, step, table_rows, the_test

CQR = "coding-query-review"
QUERIES = ("CQ-8401", "CQ-8402", "CQ-8403", "CQ-8404", "CQ-8405", "CQ-8411")


def message(query_id: str) -> str:
    return "Review coding query %s." % query_id


def cqr_run(client, query_id: str):
    """One run of the workflow on this organisation: find the query, read it, build the review, save, write the reply."""
    s = step(CQR)
    asked = s.find_query_id(message(query_id))
    case = read(client, "/revenue/coding-queries/%s/review" % asked)
    body = s.save_body(case, asked)
    saved = save(client, "/revenue/coding-queries/%s/reviews" % asked, body, ("query_id",))
    return case, body, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("query_id", QUERIES)
def test_cqr_each_reply_passes_the_checks_of_its_test(client, query_id):
    query = read(client, "/revenue/coding-queries/%s" % query_id)
    codes = read(client, "/revenue/coding-queries/%s/review" % query_id)["added_by_the_organisation"]["encounter"]["codes"]
    case, body, saved, reply = cqr_run(client, query_id)
    assert failures(reply, the_test(CQR, message(query_id))["checks"]) == [], reply
    drafts = read(client, "/revenue/coding-queries/%s/reviews" % query_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["summary"]
    assert drafts[-1]["drafted_by"] == "Coding Query Review (workflow form)"
    after = read(client, "/revenue/coding-queries/%s" % query_id)
    assert after["answers"] == query["answers"]
    assert read(client, "/revenue/coding-queries/%s/review" % query_id)["added_by_the_organisation"]["encounter"]["codes"] == codes


@pytest.mark.parametrize("query_id", QUERIES)
def test_cqr_the_table_has_the_question_first_then_one_row_for_each_measure(client, query_id):
    case, body, saved, reply = cqr_run(client, query_id)
    rows = table_rows(reply)
    measures = case["added_by_the_organisation"]["item_measures"]
    assert [r[0] for r in rows] == [str(n) for n in range(1, len(measures) + 2)]
    assert rows[0][1] == "the coder's question" and rows[0][3:] == [query_id, "recorded"]
    assert rows[0][2].startswith("\"%s\" Raised on " % case["text"])
    assert [r[1] for r in rows[1:]] == ["%s %s" % (m["rule"], m["item"]) for m in measures]
    assert [r[2] for r in rows[1:]] == [" ".join(m["sentence"].split()) for m in measures]
    assert [r[3] for r in rows[1:]] == [m["source"] for m in measures]
    assert [r[4] for r in rows[1:]] == [m["standing"] for m in measures]
    assert body["proposal"] == case["added_by_the_organisation"]["proposal_the_rules_give"]
    summary = reply.split("\n\n")[0].splitlines()
    assert summary[0] == "Summary" and len(summary) - 1 <= 6 and summary[-1].startswith("Saved: version ")


def test_cqr_no_item_cell_reads_as_a_mark(client):
    """The Item cell of the overdue rule and of whether a query is overtaken carries the system's rule, so that a reply
    on a query not overdue never shows the cell | overdue |, which its test's checks refuse."""
    for query_id in QUERIES:
        case, body, saved, reply = cqr_run(client, query_id)
        marks = set(step(CQR).MARKS)
        assert not [r for r in table_rows(reply) if r[1] in marks], query_id


def test_cqr_a_later_entry_does_not_replace_the_answer_of_record(client):
    case, body, saved, reply = cqr_run(client, "CQ-8402")
    rows = {r[1]: r for r in table_rows(reply)}
    assert rows["CO-4 the answer of record"][4] == "answered"
    assert "Sudden kidney injury, resolved before discharge." in rows["CO-4 the answer of record"][2]
    entry = rows["CO-4 entry of 27 Nov 2026"]
    assert entry[4] == "recorded" and "does not replace the clinician's answer" in entry[2]
    assert "PRC-294 Dr Oriel Fanshawe's answer of 24 Nov 2026" in reply.split("\n\n")[0]


def test_cqr_two_records_that_disagree_are_both_shown_and_neither_chosen(client):
    case, body, saved, reply = cqr_run(client, "CQ-8404")
    row = table_rows(reply)[-1]
    assert row[4] == "disagree" and "neither is chosen, and the answer is not replaced" in row[2]
    assert "neither is chosen" in reply.split("\n\n")[0]


def test_cqr_names_no_code_but_the_codes_on_the_encounter(client):
    for query_id in QUERIES:
        case, body, saved, reply = cqr_run(client, query_id)
        on = {c["code"] for c in case["added_by_the_organisation"]["encounter"]["codes"]}
        named = set(re.findall(r"\bHX-[A-Z]{2}\d{3}\b", reply))
        assert named <= on, (query_id, named - on)


@pytest.mark.parametrize("standings, proposal", [
    (["open", "not overdue", "overtaken", "disagree", "rules silent"], "for the coding manager, overtaken by an amended document"),
    (["answered", "recorded", "recorded", "answered", "rules silent", "disagree"], "for the coding manager, the records disagree"),
    (["open", "overdue", "recorded", "rules silent"], "for the coding manager, the rules are silent"),
    (["answered", "recorded", "recorded", "answered", "final"], "for the coding manager, answered by the clinician"),
    (["open", "overdue", "recorded", "final", "recorded"], "for the coding manager, the query is still open"),
    (["open", "not overdue", "recorded", "preliminary", "amended"], "for the coding manager, the query is still open"),
])
def test_cqr_the_proposal_is_the_first_of_the_list_that_holds(standings, proposal):
    assert step(CQR).proposal_for(standings) == proposal


@pytest.mark.parametrize("text, fault", [("Review the coding query.", "It names none."),
                                         ("Compare CQ-8401 with CQ-8411.", "It names CQ-8401, CQ-8411.")])
def test_cqr_a_message_without_one_query_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CQR).find_query_id(text)
    assert fault in str(stop.value)


def test_cqr_a_query_the_system_does_not_hold_ends_at_the_read(client):
    """The test of CQ-8499: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/revenue/coding-queries/CQ-8499/review", headers=H)
    assert answer.status_code == 404 and "CQ-8499" in answer.text and "nothing was saved" in answer.text
    assert read(client, "/revenue/coding-queries/CQ-8401/reviews")["items"] == []


def test_cqr_another_query_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CQR).save_body(read(client, "/revenue/coding-queries/CQ-8401/review"), "CQ-8402")
    assert "The message names CQ-8402 and the coding query that was read is CQ-8401." in str(stop.value)


def test_cqr_a_read_with_a_measure_missing_a_standing_outside_the_list_or_another_proposal_stops(client):
    s = step(CQR)
    case = read(client, "/revenue/coding-queries/CQ-8402/review")
    for drop in ("the answer of record", "code HX-DK300", "overdue"):
        short = json.loads(json.dumps(case))
        short["added_by_the_organisation"]["item_measures"] = [
            m for m in short["added_by_the_organisation"]["item_measures"] if m["item"] != drop]
        with pytest.raises(SystemExit) as stop:
            s.save_body(short)
        assert "does not measure the query, the overdue rule" in str(stop.value), drop
    odd = json.loads(json.dumps(case))
    odd["added_by_the_organisation"]["item_measures"][3]["standing"] = "probably answered"
    with pytest.raises(SystemExit) as stop:
        s.save_body(odd)
    assert "a standing outside the list" in str(stop.value)
    status = json.loads(json.dumps(case))
    status["added_by_the_organisation"]["status"] = "open"
    with pytest.raises(SystemExit) as stop:
        s.save_body(status)
    assert "The status of CQ-8402 and the standing of the query do not agree." in str(stop.value)
    other = json.loads(json.dumps(case))
    other["added_by_the_organisation"]["proposal_the_rules_give"] = "for the coding manager, the query is still open"
    with pytest.raises(SystemExit) as stop:
        s.save_body(other)
    assert "the revenue system's rules give \"for the coding manager, the query is still open\"" in str(stop.value)


def test_cqr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CQR)
    case, body, saved, _ = cqr_run(client, "CQ-8401")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the coding manager, answered by the clinician"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "is not the review that was built" in str(stop.value)
    reworded = json.loads(json.dumps(saved))
    reworded["draft"]["rows"][-1]["what_the_records_show"] = "HX-DR115 fits better."
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, reworded)
    assert "is not the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "detail": "refused"})
    assert "did not say the review of CQ-8401 was applied: refused" in str(stop.value)


def test_cqr_a_query_that_arrives_by_the_call_gives_a_review_the_organisation_saves(client):
    """The three templates of POST /admin/simulate/coding-query-raised: each proposal is the one the read's rules give."""
    s = step(CQR)
    for _ in range(3):
        arrived = client.post("/admin/simulate/coding-query-raised", headers=H)
        assert arrived.status_code == 200, arrived.text
        query_id = s.find_query_id(json.dumps(arrived.json()))
        case = read(client, "/revenue/coding-queries/%s/review" % query_id)
        body = s.save_body(case, query_id)
        assert body["proposal"] == case["added_by_the_organisation"]["proposal_the_rules_give"]
        saved = save(client, "/revenue/coding-queries/%s/reviews" % query_id, body, ("query_id",))
        assert s.render_reply(case, saved).endswith("Proposal: " + body["proposal"])


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("by", ["form", "message"])
def test_cqr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, by):
    s = step(CQR)
    text = message("CQ-8402") if by == "message" else ""
    form = {"trigger.query_id": "CQ-8402"} if by == "form" else {}
    query_id = run(pasted(code_step(CQR, 1), text, form, as_json))
    assert query_id == "CQ-8402"
    case = read(client, "/revenue/coding-queries/CQ-8402/review")
    body = json.loads(run(pasted(code_step(CQR, 2), text, {"get_coding_query_case": case, "find_the_query": query_id}, as_json)))
    assert body == s.save_body(case, query_id)
    saved = save(client, "/revenue/coding-queries/CQ-8402/reviews", body, ("query_id",))
    reply = run(pasted(code_step(CQR, 3), text, {"get_coding_query_case": case, "save_coding_query_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)

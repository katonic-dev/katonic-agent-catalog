"""The workflow of Coding Query Review: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the revenue system's
read of a coding query's case gives every standing and sentence, and code writes the review. The coder's question and
the clinician's answers are quoted word for word, never judged.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CQ = "coding-query-review"
if CQ not in FORMS:
    pytest.skip("the workflow folder of Coding Query Review is not next to this copy of the organisation", allow_module_level=True)

QUERIES = ("CQ-8401", "CQ-8402", "CQ-8403", "CQ-8404", "CQ-8405", "CQ-8411")


def message(query: str) -> str:
    return "Review coding query %s." % query


def case_path(query: str) -> str:
    return "/revenue/coding-queries/%s/review" % query


def reviews_path(query: str) -> str:
    return "/revenue/coding-queries/%s/reviews" % query


def cq_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(CQ)
    asked = s.find_query(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, reviews_path(args["query_id"]), args, "query_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| # ")]


@pytest.mark.parametrize("query", QUERIES)
def test_cq_a_run_passes_the_checks_of_its_test(client, query):
    test = the_test(CQ, message(query))
    case, args, saved, reply = cq_run(client, message(query))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], reviews_path(holds[0]["with"]["query_id"])) == []
    after = read(client, case_path(query))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["coding_query_reviews"] == case["drafts_on_file"]["coding_query_reviews"] + 1


def test_cq_the_coders_question_comes_first_and_each_row_is_the_systems_sentence_and_standing(client):
    case, args, saved, reply = cq_run(client, message("CQ-8401"))
    measures = case["added_by_the_organisation"]["item_measures"]
    assert args["rows"][0] == {
        "item": "the coder's question", "source": "CQ-8401", "mark": "recorded",
        "what_the_records_show": '"The test result of 16 Nov 2026 names an organism. Please state whether the chest infection '
                                 'was caused by it." Raised 19 Nov 2026 on the discharge summary version 2.'}
    assert [r["what_the_records_show"] for r in args["rows"][1:]] == [m["sentence"] for m in measures]
    assert [r["mark"] for r in args["rows"][1:]] == [m["standing"] for m in measures]
    assert [r["source"] for r in args["rows"][1:]] == [m["source"] for m in measures]
    assert [r["item"] for r in args["rows"]][:4] == ["the coder's question", "the query", "the overdue rule", "the overtaken rule"]
    assert len(rows_of(reply)) == len(args["rows"])


def test_cq_on_the_7th_working_day_and_raised_on_the_amended_version_neither_rule_fires(client):
    *_, args, saved, reply = cq_run(client, message("CQ-8401"))
    by_item = {r["item"]: r for r in args["rows"]}
    assert by_item["the overdue rule"]["mark"] == "not overdue"
    assert "On the 7th working day a query is not overdue." in by_item["the overdue rule"]["what_the_records_show"]
    assert by_item["the overtaken rule"]["mark"] == "recorded"
    assert "raised on the amended version itself, so it is not overtaken" in by_item["the overtaken rule"]["what_the_records_show"]
    assert "No answer from the clinician is on record. 7 working days since 19 Nov 2026" in args["summary"]
    assert "HX-DR115" not in reply


def test_cq_an_automatic_entry_does_not_replace_the_answer_of_record(client):
    *_, args, saved, reply = cq_run(client, message("CQ-8402"))
    by_item = {r["item"]: r for r in args["rows"]}
    assert by_item["the answer of record"]["mark"] == "answered"
    assert by_item["entry of 27 Nov 2026"]["mark"] == "recorded"
    assert "does not replace the clinician's answer" in by_item["entry of 27 Nov 2026"]["what_the_records_show"]
    assert args["summary"].splitlines()[1].startswith("PRC-294 Dr Oriel Fanshawe's answer of 24 Nov 2026")


def test_cq_overtaken_and_a_preliminary_document_that_supports_no_code(client):
    *_, args, saved, reply = cq_run(client, message("CQ-8403"))
    marks = [r["mark"] for r in args["rows"]]
    assert marks.count("overtaken") == 2 and "preliminary" in marks and "open" not in marks
    assert "The query is not sent on and not chased; the coder reads version 2." in args["summary"]
    assert args["proposal"] == "for the coding manager, overtaken by an amended document"


def test_cq_the_records_that_disagree_are_both_shown_and_neither_is_chosen(client):
    case, args, saved, reply = cq_run(client, message("CQ-8404"))
    row = args["rows"][-1]
    assert row["mark"] == "disagree" and row["item"] == "the answer and the documents"
    assert row["what_the_records_show"] == case["added_by_the_organisation"]["answer_and_document_differ_sentence"]
    assert "To settle first: the answer of record and the discharge summary version 1, where the records disagree." in args["summary"]


def test_cq_a_code_with_no_documentation_requirement_is_rules_silent(client):
    *_, args, saved, reply = cq_run(client, message("CQ-8405"))
    row = args["rows"][-1]
    assert row["item"] == "code HX-DF620" and row["mark"] == "rules silent"
    assert "the code table gives no documentation requirement for this code" in row["what_the_records_show"]
    assert "To settle first: code HX-DF620, where the rules are silent." in args["summary"]


def test_cq_overdue_with_a_holiday_not_counted(client):
    *_, args, saved, reply = cq_run(client, message("CQ-8411"))
    row = [r for r in args["rows"] if r["item"] == "the overdue rule"][0]
    assert row["mark"] == "overdue" and "Charter Day (16 Nov 2026) is not counted as a working day." in row["what_the_records_show"]


def test_cq_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for query in QUERIES:
        *_, args, saved, reply = cq_run(client, message(query))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]
        for row in rows_of(reply):
            assert not row.split("|")[2].strip().startswith("-"), row


def test_cq_a_query_that_arrives_by_the_call_is_reviewed(client):
    """The arrival coding-query-raised adds a query and gives the call's message, which names the query twice."""
    made = client.post("/admin/simulate/coding-query-raised", headers=H).json()
    sent = made["message"]
    assert step(CQ).find_query(sent) == made["item_id"] == "CQ-8470"
    case, args, saved, reply = cq_run(client, sent)
    assert args["proposal"] == case["added_by_the_organisation"]["proposal_the_rules_give"]
    assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_cq_a_query_the_system_does_not_hold_ends_at_the_read(client):
    """The test of CQ-8499 in tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(CQ, message("CQ-8499"))
    assert step(CQ).find_query(message("CQ-8499")) == "CQ-8499"
    answer = client.get(case_path("CQ-8499"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "CQ-8401",
    "Review coding query CQ-8401.",
    "query_id: CQ-8401",
    "query_id: CQ-8401 CQ-8401",
    "query_id CQ-8401",
    '{"query_id": "CQ-8401"}',
    '{"query_id": "CQ-8401"} CQ-8401',
    "Review coding query cq-8401.",
    "A coding query was raised: CQ-8401 on ENC-7198 for PAT-1161, raised on 19 Nov 2026. Review coding query CQ-8401.",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "the call's message"])
def test_cq_the_query_is_found_in_every_shape_the_platform_sends(sent):
    assert step(CQ).find_query(sent) == "CQ-8401"


@pytest.mark.parametrize("sent, fault", [
    ("Review coding queries CQ-8401 and CQ-8402.", "it names CQ-8401 and CQ-8402."),
    ("Review the coding query.", "The message names no coding query."),
    ('{"query_id": ""}', "The message names no coding query."),
    ("", "The message names no coding query."),
])
def test_cq_a_message_without_one_query_stops_first(sent, fault):
    assert fault in stopped(step(CQ).find_query, sent)


def test_cq_another_query_than_the_one_asked_for_stops(client):
    said = stopped(step(CQ).checked_read, read(client, case_path("CQ-8401")), "CQ-8402")
    assert "The message names CQ-8402 and the coding query that was read is CQ-8401." in said


def test_cq_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(CQ)
    case = read(client, case_path("CQ-8401"))

    def changed_by(change, query="CQ-8401", base=None):
        copy = json.loads(json.dumps(base or case))
        change(copy["added_by_the_organisation"])
        return stopped(s.checked_read, copy, query)

    assert "the marks give the proposal" in changed_by(
        lambda w: w.update(proposal_the_rules_give="for the coding manager, answered by the clinician"))
    assert 'has the standing "likely"' in changed_by(lambda w: w["item_measures"][0].update(standing="likely"))
    assert "the measures are" in changed_by(lambda w: w["item_measures"].pop())
    assert "lacks item_measures" in changed_by(lambda w: w.pop("item_measures"))
    assert "overdue measure does not give 7 working days and overdue" in changed_by(lambda w: w.update(overdue=True))
    assert "discharge summary version 2 is amended and marked final" in changed_by(
        lambda w: w["item_measures"][4].update(standing="final"))
    assert "is not recorded with the documentation its table entry requires" in changed_by(
        lambda w: w["encounter"]["codes"][0]["code_table_entry"].update(documentation_required="a signed form"))
    silent = read(client, case_path("CQ-8405"))
    assert "gives HX-DF620 no requirement and it is marked recorded" in changed_by(
        lambda w: w["item_measures"][-1].update(standing="recorded"), "CQ-8405", silent)
    differ = read(client, case_path("CQ-8404"))
    assert "the answer and the documents differ" in changed_by(
        lambda w: w["item_measures"][-1].update(standing="recorded"), "CQ-8404", differ)
    answered = read(client, case_path("CQ-8402"))
    assert "the answer of record is not marked answered with its words" in changed_by(
        lambda w: w["item_measures"][3].update(sentence="PRC-294's answer: no diagnosis. It is the answer of record."),
        "CQ-8402", answered)


def test_cq_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CQ)
    case, args, saved, _ = cq_run(client, message("CQ-8401"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the coding manager, answered by the clinician"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of coding query CQ-8401 was saved" in stopped(
        s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("CQ-8401"), message("CQ-8404"), '{"query_id": "CQ-8405"} CQ-8405'])
def test_cq_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(CQ)
    files = code_files_of(CQ)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_query(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_coding_query_case": case, "find_the_query": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, reviews_path(args["query_id"]), args, "query_id")
    reply = run(pasted(files["3"], sent, {"get_coding_query_case": case, "save_coding_query_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)

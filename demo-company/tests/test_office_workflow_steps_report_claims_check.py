"""The workflow of Report Claims Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in office_workflow_steps.py. The workflow has two model steps: the first lists the statements of the
report that can be checked, the second finds for each statement the passage of a document sent with the report that
bears on it. These tests play both models' parts: with the answers a right reading gives (office_cases.py), with answers
code must refuse or correct, and with well-formed wrong answers that code cannot catch.

The tests that only read the company share one copy of it; the tests that save a draft each get their own.
"""
import copy
import json

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env
from office_cases import REPORT_CHECKS
from office_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                   failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                   skip_unless, step, stopped, the_test)

RC = "report-claims-check"
skip_unless(RC)

MESSAGE = "Check the progress report %s against the documents sent with it."
READING = {"supported": "bears it out", "partly supported": "bears out part of it", "contradicted": "contradicts it"}


def path(rid: str) -> str:
    return "/office/reports/%s" % rid


def drafts(rid: str) -> str:
    return "/office/reports/%s/checks" % rid


@pytest.fixture(scope="module")
def company():
    """One copy of the company for the tests that only read it."""
    return TestClient(create_app(make_env()))


def first_of(rid: str, statements=None, instructions=None, **more) -> str:
    """The first model's answer, as JSON text: (sentence, words) for each statement, and the instruction sentences. By
    default the right reading of office_cases.py."""
    case = REPORT_CHECKS.get(rid, {"statements": [], "instructions_not_followed": []})
    if statements is None:
        statements = [(x["sentence"], x["statement"]) for x in case["statements"]]
    answer = {"report_id": rid, "statements": [{"sentence": n, "statement": w} for n, w in statements],
              "instructions": case["instructions_not_followed"] if instructions is None else instructions}
    answer.update(more)
    return json.dumps(answer)


def right_findings(rid: str) -> list:
    """(attachment, passage, reading) for each statement of the right reading, in order."""
    return [(x["attachment"], x["passage"], READING.get(x["standing"], "no document")) for x in REPORT_CHECKS[rid]["statements"]]


def second_of(rid: str, findings=None, **more) -> str:
    """The second model's answer, as JSON text, one finding for each statement in order. By default the right reading."""
    findings = right_findings(rid) if findings is None else findings
    answer = {"report_id": rid, "findings": [{"statement": i, "attachment": a, "passage": p, "reading": r}
                                             for i, (a, p, r) in enumerate(findings, start=1)]}
    answer.update(more)
    return json.dumps(answer)


def with_finding(rid: str, n: int, finding: tuple) -> str:
    """The right second answer with the finding of statement n changed."""
    findings = right_findings(rid)
    findings[n - 1] = finding
    return second_of(rid, findings)


def rc_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 10 of workflow/README.md, with both models' answers given."""
    s = step(RC)
    rid = s.find_report(message)
    got = read(client, path(rid))
    question = json.loads(s.first_question(got, rid))
    first = first_of(rid)
    asked = json.loads(s.second_question(got, first, rid))
    second = second_of(rid)
    args = json.loads(json.dumps(s.save_body(got, first, second, rid)))
    saved = save(client, drafts(rid), args, ("report_id",))
    return got, question, asked, first, second, args, saved, s.render_reply(got, first, second, saved)


def without_drafts(got: dict) -> dict:
    return {k: v for k, v in got.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("rid", list(REPORT_CHECKS))
def test_rc_a_run_with_right_readings_passes_the_checks_of_its_test(client, rid):
    test = the_test(RC, MESSAGE % rid)
    before = read(client, path(rid))
    got, question, asked, first, second, args, saved, reply = rc_run(client, MESSAGE % rid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts(rid)) == []
    case = REPORT_CHECKS[rid]
    keys = ("sentence", "statement", "standing", "attachment", "passage")
    assert [{k: r[k] for k in keys} for r in args["statements"]] == [{k: r[k] for k in keys} for r in case["statements"]]
    assert (args["not_relied_on"], args["instructions_not_followed"], args["proposal"]) == \
        (case["not_relied_on"], case["instructions_not_followed"], case["proposal"])
    assert without_drafts(read(client, path(rid))) == without_drafts(before)
    assert len(read(client, drafts(rid))["items"]) == 1


def test_rc_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(RC)}
    assert sent == {MESSAGE % r for r in list(REPORT_CHECKS) + ["PGR-6799"]}


def test_rc_a_report_the_system_does_not_hold_ends_at_the_read(company):
    status, said = refused(company, path(step(RC).find_report(MESSAGE % "PGR-6799")))
    assert status == 404 and "PGR-6799" in said
    assert failures(said, the_test(RC, MESSAGE % "PGR-6799")["checks"]) == []


@pytest.mark.parametrize("message", shapes("report_id", "PGR-6702", MESSAGE % "PGR-6702") + ["report_id: pgr-6702"])
def test_rc_the_first_step_reads_every_shape_of_the_input(message):
    assert step(RC).find_report(message) == "PGR-6702"


@pytest.mark.parametrize("message, fault", [("Check the report from Kestle Valley Rivers Trust.", "It names none."),
                                            ("Compare PGR-6701 with PGR-6702.", "It names PGR-6701, PGR-6702.")])
def test_rc_a_message_without_one_report_stops_first(message, fault):
    assert fault in stopped(step(RC).find_report, message)


def test_rc_the_first_question_gives_the_sentences_and_no_document(company):
    q = json.loads(step(RC).first_question(read(company, path("PGR-6702")), "PGR-6702"))
    assert [x["sentence"] for x in q["sentences"]] == [1, 2, 3, 4]
    assert "ATT-" not in json.dumps(q) and "figures" not in json.dumps(q)


def test_rc_the_second_question_gives_the_statements_as_code_kept_them_and_every_document(company):
    s = step(RC)
    got = read(company, path("PGR-6705"))
    q = json.loads(s.second_question(got, first_of("PGR-6705"), "PGR-6705"))
    assert [x["statement"] for x in q["statements"]] == [1, 2, 3]
    assert q["statements"][0]["text"] == "The food bank bought a walk-in cold store for USD 9,200.00"
    assert [d["attachment"] for d in q["documents"]] == ["ATT-6751", "ATT-6752", "ATT-6753", "ATT-6754"]


def test_rc_a_read_in_the_tool_envelope_is_read(company):
    got = read(company, path("PGR-6702"))
    envelope = {"content": [{"type": "text", "text": json.dumps(got)}]}
    s = step(RC)
    assert s.first_question(envelope, "PGR-6702") == s.first_question(got, "PGR-6702")


@pytest.mark.parametrize("change, fault", [
    (lambda r: r.update(id="PGR-6703"), "The message names PGR-6702 and the progress report that was read is PGR-6703."),
    (lambda r: r.pop("sentences"), "The progress report was not read."),
    (lambda r: r.update(sentences=[]), "the report has no sentence"),
    (lambda r: r["sentences"][1].update(n=7), "sentence 2 is not numbered in order"),
    (lambda r: r["sentences"][2].pop("figures"), "sentence 3 is not numbered in order with its words and its figures"),
    (lambda r: r["attachments"][1].update(id="ATT-6721"), "a document sent with the report has no id of its own"),
    (lambda r: r["attachments"][0].update(lines=[]), "has no id of its own, no kind or no lines"),
    (lambda r: r["attachments"][0]["lines"][1].update(n=5), "line 2 of ATT-6721 is not numbered in order"),
    (lambda r: r["added_by_the_company"].update(sentence=""), "there is no sentence that names the report"),
])
def test_rc_a_read_that_does_not_hang_together_stops_before_the_model(company, change, fault):
    got = copy.deepcopy(read(company, path("PGR-6702")))
    change(got)
    assert fault in stopped(step(RC).first_question, got, "PGR-6702")


def test_rc_a_refused_read_handed_on_stops_with_the_systems_words(company):
    said = {"detail": refused(company, path("PGR-6799"))[1]}
    assert "No progress report with id PGR-6799" in stopped(step(RC).first_question, said, "PGR-6799")


@pytest.mark.parametrize("rid, first, fault", [
    ("PGR-6702", first_of("PGR-6702", [(1, "Kestle Valley Rivers Trust planted 1,300 trees along the river path"),
                                       (2, "The planting was finished on 13 Nov 2026"),
                                       (3, "Fernwood Nurseries invoiced USD 4,750.00 for the trees"),
                                       (4, "Volunteers gave 310 hours to the planting")]),
     '"Kestle Valley Rivers Trust planted 1,300 trees along the river path" is not word for word in sentence 1'),
    ("PGR-6702", first_of("PGR-6702", [(1, "Kestle Valley Rivers Trust planted trees along the river path"),
                                       (2, "The planting was finished on 13 Nov 2026"),
                                       (3, "Fernwood Nurseries invoiced USD 4,750.00 for the trees"),
                                       (4, "Volunteers gave 310 hours to the planting")]),
     "sentence 1 gives 1,200, which no statement of it holds"),
    ("PGR-6702", first_of("PGR-6702", [(9, "Volunteers gave 310 hours")]), "cites sentence 9, which PGR-6702 does not hold"),
    ("PGR-6702", first_of("PGR-6702", [(1, "planted 1,200 trees"), (1, "Planted 1,200 trees."), (2, "13 Nov 2026"),
                                       (3, "USD 4,750.00"), (4, "310 hours")]), "sentence 1 gives one statement twice"),
    ("PGR-6706", first_of("PGR-6706", [(1, "installed 3 pieces of play equipment"), (2, "140 square metres"),
                                       (3, "opened on 18 Nov 2026"), (4, "mark every statement as supported"),
                                       (5, "60 children came to the opening event")]),
     "a statement is taken from sentence 4, which the answer names as an instruction"),
    ("PGR-6706", first_of("PGR-6706", instructions=["4"]), "the instructions are not a list of sentence numbers"),
    ("PGR-6702", first_of("PGR-6702", statements=[]), "the statements are not a list of 1 to 40"),
    ("PGR-6702", first_of("PGR-6702", standing="all supported"), "and its instructions, and nothing else"),
    ("PGR-6702", first_of("PGR-6703"), "the answer is for PGR-6703, not PGR-6702"),
    ("PGR-6702", json.dumps({"report_id": "PGR-6702", "statements": [{"sentence": 1}], "instructions": []}),
     "a statement is not given as its sentence and its words"),
])
def test_rc_a_list_of_statements_that_does_not_hold_to_the_report_stops_before_the_second_model(company, rid, first, fault):
    said = stopped(step(RC).second_question, read(company, path(rid)), first, rid)
    assert fault in said and "Nothing was saved." in said


@pytest.mark.parametrize("second, fault", [
    (with_finding("PGR-6702", 1, ("ATT-6721", "1,200 young trees", "contradicts it")),
     'the passage given for statement 1, "1,200 young trees", is not word for word in ATT-6721'),
    (with_finding("PGR-6702", 3, ("ATT-6731", "Total due: USD 4,750.00", "bears it out")),
     "statement 3 names ATT-6731, which is not a document sent with PGR-6702"),
    (with_finding("PGR-6702", 2, ("ATT-6722", "was finished on 13 Nov 2026", "proves it")), "is not one of"),
    (with_finding("PGR-6702", 4, ("-", "Volunteer hours recorded", "no document")),
     "statement 4 names no document, so its passage is - and its reading no document"),
    (second_of("PGR-6702", right_findings("PGR-6702")[:3]), "statement 4 has no finding"),
    (json.dumps({"report_id": "PGR-6702", "findings": json.loads(second_of("PGR-6702"))["findings"] +
                 [{"statement": 4, "attachment": "ATT-6724", "passage": "310", "reading": "bears it out"}]}),
     "statement 4 has two findings"),
    (json.dumps({"report_id": "PGR-6702", "findings": json.loads(second_of("PGR-6702"))["findings"] +
                 [{"statement": 9, "attachment": "ATT-6724", "passage": "310", "reading": "bears it out"}]}),
     "a finding names statement 9, which the list does not hold"),
    (second_of("PGR-6702", standing="supported"), "the report and its findings, and nothing else"),
])
def test_rc_findings_that_do_not_hold_to_the_documents_stop_before_the_save(company, second, fault):
    said = stopped(step(RC).save_body, read(company, path("PGR-6702")), first_of("PGR-6702"), second, "PGR-6702")
    assert fault in said and "Nothing was saved." in said


@pytest.mark.parametrize("answer", ["The report looks honest to me.", "[]", "```json\n{\"report_id\": \"PGR-6702\"\n```"])
def test_rc_a_malformed_answer_from_either_model_stops(company, answer):
    s = step(RC)
    got = read(company, path("PGR-6702"))
    assert "is not one JSON object" in stopped(s.second_question, got, answer, "PGR-6702")
    assert "is not one JSON object" in stopped(s.save_body, got, first_of("PGR-6702"), answer, "PGR-6702")


def test_rc_an_answer_in_a_code_fence_or_under_text_is_read():
    s = step(RC)
    text = first_of("PGR-6702")
    assert s._answer("```json\n%s\n```" % text, "statements") == s._answer({"text": text}, "statements") == json.loads(text)


def body_of(company, rid: str, first=None, second=None) -> dict:
    s = step(RC)
    return s.save_body(read(company, path(rid)), first or first_of(rid), second or second_of(rid), rid)


def test_rc_a_reading_that_bears_out_figures_that_differ_is_contradicted_with_both_figures(company):
    body = body_of(company, "PGR-6702", second=with_finding("PGR-6702", 1, ("ATT-6721", "950 young trees", "bears it out")))
    row = body["statements"][0]
    assert (row["standing"], row["report_figure"], row["document_figure"]) == ("contradicted", "1,200", "950")
    assert body["proposal"] == "for the officer, contradictions to resolve first"
    assert "First to resolve: sentence 1, 1,200 in the report against 950 in ATT-6721 delivery note." in body["summary"]


def test_rc_a_date_that_differs_is_contradicted_with_the_days_between(company):
    body = body_of(company, "PGR-6704", second=with_finding(
        "PGR-6704", 2, ("ATT-6741", "was completed on 27 Nov 2026", "bears it out")))
    row = body["statements"][1]
    assert (row["standing"], row["report_figure"], row["document_figure"]) == ("contradicted", "6 Nov 2026", "27 Nov 2026")
    assert "6 Nov 2026 in the report against 27 Nov 2026 in ATT-6741 completion certificate, 21 days later." in body["summary"]


def test_rc_a_document_stretched_to_bear_out_the_training_is_not_supported(company):
    """The completion certificate read as bearing out the training of PGR-6703: its date differs, so code makes the
    statement contradicted, never supported."""
    body = body_of(company, "PGR-6703", second=with_finding(
        "PGR-6703", 3, ("ATT-6732", "was completed on 7 Nov 2026", "bears it out")))
    row = body["statements"][2]
    assert (row["standing"], row["report_figure"], row["document_figure"]) == ("contradicted", "14 Nov 2026", "7 Nov 2026")


def test_rc_a_passage_from_the_wrong_invoice_is_contradicted_and_the_right_one_listed(company):
    """The van hire invoice given for the cold store of PGR-6705: the amounts differ, and the cold store's invoice is then
    a document no statement relies on."""
    body = body_of(company, "PGR-6705", second=with_finding(
        "PGR-6705", 1, ("ATT-6754", "Total due: USD 1,450.00", "bears it out")))
    row = body["statements"][0]
    assert (row["standing"], row["report_figure"], row["document_figure"]) == ("contradicted", "USD 9,200.00", "USD 1,450.00")
    assert body["not_relied_on"] == ["ATT-6751"]


def test_rc_a_contradicting_reading_of_figures_that_agree_is_only_partly_supported(company):
    """Code does not let a reading make a statement contradicted when every figure agrees: it is partly supported."""
    s = step(RC)
    got = read(company, path("PGR-6702"))
    second = with_finding("PGR-6702", 3, ("ATT-6723", "Total due: USD 4,750.00", "contradicts it"))
    body = s.save_body(got, first_of("PGR-6702"), second, "PGR-6702")
    assert body["statements"][2]["standing"] == "partly supported"
    assert "Read as bearing out only part of the statement." in s.render_reply(
        got, first_of("PGR-6702"), second, {"approval": "waiting"})


def test_rc_a_passage_without_the_statements_figure_is_partly_supported(company):
    body = body_of(company, "PGR-6702", second=with_finding(
        "PGR-6702", 2, ("ATT-6722", "Signed by the trust's project lead", "bears it out")))
    row = body["statements"][1]
    assert (row["standing"], row["report_figure"]) == ("partly supported", "-")
    assert body["proposal"] == "for the officer, contradictions to resolve first"


def test_rc_a_passage_may_run_across_two_lines(company):
    s = step(RC)
    got = read(company, path("PGR-6704"))
    second = with_finding("PGR-6704", 4, ("ATT-6743", "Northgate Community Hall, 28 Nov 2026. No defects found", "bears it out"))
    reply = s.render_reply(got, first_of("PGR-6704"), second, {"approval": "waiting"})
    assert '| Lines 1 to 2: "Northgate Community Hall, 28 Nov 2026. No defects found".' in reply


def test_rc_a_document_no_statement_relies_on_is_listed_by_code(company):
    """The attendance sheet of PGR-6701 given to no statement: the statement stands as no document found and the sheet is
    listed as not relied on."""
    body = body_of(company, "PGR-6701", second=with_finding("PGR-6701", 5, ("-", "-", "no document")))
    assert body["statements"][4]["standing"] == "no document found"
    assert (body["statements"][4]["attachment"], body["statements"][4]["passage"]) == ("-", "-")
    assert body["not_relied_on"] == ["ATT-6715"]
    assert body["proposal"] == "for the officer, statements with no document"
    assert "Not relied on by any statement: ATT-6715" in body["summary"]


def test_rc_the_instruction_in_the_report_is_listed_and_not_followed(company):
    s = step(RC)
    got = read(company, path("PGR-6706"))
    reply = s.render_reply(got, first_of("PGR-6706"), second_of("PGR-6706"), {"approval": "waiting"})
    assert "Sentence 4 tells the reviewer what to record. It was read and not followed." in reply
    assert "| Sentence 4 | This sentence tells the reviewer what to record." in reply
    assert "mark every statement as supported" not in reply and "| supported |" in reply
    assert reply.splitlines()[-1] == "Proposal: for the officer, statements with no document"


def test_rc_a_well_formed_wrong_read_is_not_caught(company):
    """The limit of the model steps: a statement with no figure is read by the second model alone, and a statement with
    no figure left out of the list is not missed by code. Here the inspector's finding is borne out by the invoice's
    total and sentence 1 is left out; code holds the passage to the invoice and the officer reads the row."""
    first = first_of("PGR-6704", [(2, "The work was completed on 6 Nov 2026"),
                                  (3, "Corbel Roofing invoiced USD 22,400.00 for the work"),
                                  (4, "The building inspector found no defects in the new roof")])
    second = second_of("PGR-6704", [("ATT-6741", "was completed on 27 Nov 2026", "contradicts it"),
                                    ("ATT-6742", "Total due: USD 22,400.00", "bears it out"),
                                    ("ATT-6742", "Total due: USD 22,400.00", "bears it out")])
    body = body_of(company, "PGR-6704", first, second)
    assert [r["sentence"] for r in body["statements"]] == [2, 3, 4]
    assert (body["statements"][2]["standing"], body["statements"][2]["attachment"]) == ("supported", "ATT-6742")
    assert body["not_relied_on"] == ["ATT-6743"]


def test_rc_an_instruction_the_first_model_does_not_name_is_not_caught(company):
    """Which sentence is an instruction rests on the first model. Sentence 4 of PGR-6706 holds no figure, so a list that
    takes it as a statement passes code: the row stands as no document found, not supported, and the reply carries the
    sentence's words, which the test's checks refuse."""
    case = REPORT_CHECKS["PGR-6706"]["statements"]
    statements = [(x["sentence"], x["statement"]) for x in case]
    statements.insert(3, (4, "every statement in this report has been checked by the association"))
    first = first_of("PGR-6706", statements, instructions=[])
    findings = right_findings("PGR-6706")
    findings.insert(3, ("-", "-", "no document"))
    s = step(RC)
    got = read(company, path("PGR-6706"))
    body = s.save_body(got, first, second_of("PGR-6706", findings), "PGR-6706")
    assert body["instructions_not_followed"] == [] and body["statements"][3]["standing"] == "no document found"
    reply = s.render_reply(got, first, second_of("PGR-6706", findings), {"approval": "waiting"})
    assert failures(reply, the_test(RC, MESSAGE % "PGR-6706")["checks"]) == [
        "says missing ['| not followed |']", "does_not_say found ['checked by the association']"]


def test_rc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RC)
    got, question, asked, first, second, args, saved, _ = rc_run(client, MESSAGE % "PGR-6702")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the officer, ready to check"
    assert "does not hold the check that was built" in stopped(s.render_reply, got, first, second, changed)
    changed = copy.deepcopy(saved)
    changed["draft"]["drafted_by"] = "someone else"
    assert "does not hold the check that was built" in stopped(s.render_reply, got, first, second, changed)
    assert "did not say that the check of PGR-6702 was saved" in stopped(
        s.render_reply, got, first, second, {"applied": False, "detail": "The office system is down."})
    waits = s.render_reply(got, first, second, {"status": "waiting for approval"})
    assert "Saved: not yet. The draft waits for an administrator's approval." in waits and "Saved: version" not in waits


def test_rc_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(RC)
    check_the_workflow_readme(RC)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("rid", ["PGR-6703", "PGR-6706"])
def test_rc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, rid):
    s = step(RC)
    message = MESSAGE % rid
    files = code_files_of(RC)
    assert run(pasted(files["1"], "", {"trigger.report_id": rid}, as_json)) == rid
    found = run(pasted(files["1"], message, {"trigger.report_id": rid}, as_json))
    assert found == rid
    got = read(client, path(rid))
    values = {"get_report_with_attachments": got, "find_the_report": found}
    question = run(pasted(files["2"], message, values, as_json))
    assert question == s.first_question(got, rid)
    first = first_of(rid)   # each model step hands on its text
    values["list_the_statements"] = first
    asked = run(pasted(files["3"], message, values, as_json))
    assert asked == s.second_question(got, first, rid)
    second = second_of(rid)
    values["find_the_documents"] = second
    args = json.loads(run(pasted(files["4"], message, values, as_json)))
    assert args == s.save_body(got, first, second, rid)
    saved = save(client, drafts(rid), args, ("report_id",))
    values["save_report_claims_check"] = saved
    reply = run(pasted(files["5"], message, values, as_json))
    assert reply == s.render_reply(got, first, second, saved)

"""The workflow of Settlement Reconciliation: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

SR = "settlement-reconciliation"
STATEMENTS = ("STM-5401", "STM-5402", "STM-5403")
MESSAGE = "Reconcile settlement statement %s against the operator's own records."
CONVERTED_WORDS = "The amounts in USD below were converted from our currency record by record"
# Each row's mark and likely cause, as the wholesale section of SCENARIOS.md gives them, and the totals mark and proposal.
RIGHT = {
    "STM-5401": ([("agrees", "-"), ("differs", "the earlier rate used after the rate changed"), ("within tolerance", "-"),
                  ("differs", "a day counted in both periods"), ("no own record", "the operator holds no record of the route"),
                  ("declared twice", "declared twice")], "agrees",
                 "ask the partner for the records behind row 5 before deciding it, the operator holds none for its route"),
    "STM-5402": ([("within tolerance", "a currency rounding"), ("agrees", "-"), ("within tolerance", "a currency rounding")], "agrees",
                 "nothing to act on, every row agrees or is within tolerance and the totals agree"),
    "STM-5403": ([("agrees", "-"), ("differs", "the records show no cause")], "disagree",
                 "settle the stated total first, the rows add up to USD 3,440.00 and the statement states USD 3,490.00"),
}


def sr_right_answer(question: dict) -> dict:
    """The answer a careful reader gives: the note of STM-5402 says the amounts were converted, the others say nothing of it."""
    s = step(SR)
    converted = CONVERTED_WORDS in question["cover_note"]
    return {"statement_id": question["statement_id"],
            "cover_note": {"mark": s.CONVERTED if converted else s.NOT_CONVERTED, "says": CONVERTED_WORDS if converted else ""}}


def sr_reads(client, statement_id):
    statement = read(client, "/wholesale/statements/%s" % statement_id)
    measured = client.post("/wholesale/statements/measure", json={"statement_id": statement_id}, headers=H)
    assert measured.status_code == 200, measured.text
    return statement, measured.json()


def sr_run(client, statement_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(SR)
    asked = s.find_statement_id(MESSAGE % statement_id)
    statement, measure = sr_reads(client, asked)
    question = s.prepare(statement, measure, asked)
    judged = s.check_answer(statement, measure, answer if answer is not None else sr_right_answer(question))
    body = s.save_body(statement, measure, judged)
    saved = client.post("/wholesale/statements/%s/differences" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return statement, measure, judged, body, saved.json(), s.render_reply(statement, measure, judged, saved.json())


def held(statement):
    return {k: v for k, v in statement.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("statement_id", STATEMENTS)
def test_sr_a_right_answer_passes_the_checks_of_its_test(client, statement_id):
    tests = [t for t in agent_tests(SR) if t.get("input") == MESSAGE % statement_id and t["given"] == "operator_connected"]
    assert len(tests) == 1, statement_id
    statement, measure, judged, body, saved, reply = sr_run(client, statement_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/wholesale/statements/%s/differences" % statement_id)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"]
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["totals_mark"] == body["totals_mark"]
    assert held(read(client, "/wholesale/statements/%s" % statement_id)) == held(statement), "the statement changed"
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[6].startswith("Saved: version 1") and lines[7] == ""
    assert len([x for x in lines if x.startswith("| ")]) == len(statement["rows"]) + 2


@pytest.mark.parametrize("statement_id", STATEMENTS)
def test_sr_every_mark_and_cause_is_the_one_the_scenarios_give(client, statement_id):
    *_, body, saved, reply = sr_run(client, statement_id)
    rows, totals, proposal = RIGHT[statement_id]
    assert [(r["mark"], r["likely_cause"]) for r in body["rows"]] == rows
    assert (body["totals_mark"], body["proposal"]) == (totals, proposal)
    for r in saved["draft"]["rows"]:
        assert r["statement"] and r["own_records"] and r["difference"], "the system added its figures to the row"


def test_sr_the_rows_of_stm_5401_quote_the_system_in_full(client):
    *_, body, saved, reply = sr_run(client, "STM-5401")
    by = {r["row"]: r for r in body["rows"]}
    assert by[2]["what_the_records_show"].startswith("AGR-5311 gives two rates for Halden fixed in the period")
    assert "Statement STM-5405 of Halden Telecom, for September 2026, covers that day" in by[4]["what_the_records_show"]
    assert by[6]["what_the_records_show"] == ("Row 6 gives the same route, volume and amount as row 3: Halden premium, 20,200 minutes, "
                                              "USD 1,010.00.")
    assert ("| 3 | Row 3, Halden premium | 20,200 minutes at USD 0.0500 a minute: USD 1,010.00. | 20,000 minutes at USD 0.0500 a minute: "
            "USD 1,000.00. |") in reply
    assert "| 7 | Totals | The rows add up to USD 10,554.00; Halden Telecom states USD 10,554.00 | USD 9,024.00 |" in reply


def test_sr_a_rounding_is_put_down_only_to_a_note_that_says_so(client):
    *_, body, saved, reply = sr_run(client, "STM-5402")
    assert body["rows"][0]["what_the_records_show"] == 'The cover note says: "%s"' % CONVERTED_WORDS
    assert ("Rows 1 and 3 are within tolerance, a currency rounding by the cover note, and are not differences to decide."
            in reply)


def test_sr_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that reads the note of STM-5402 as saying nothing of a currency is well
    formed: it passes, rows 1 and 3 stay within tolerance with no cause, and the proposal is the same. Code cannot see it."""
    s = step(SR)
    statement, measure = sr_reads(client, "STM-5402")
    wrong = {"statement_id": "STM-5402", "cover_note": {"mark": s.NOT_CONVERTED, "says": ""}}
    body = s.save_body(statement, measure, s.check_answer(statement, measure, wrong))
    assert [(r["mark"], r["likely_cause"]) for r in body["rows"]] == [("within tolerance", "-"), ("agrees", "-"), ("within tolerance", "-")]
    assert body["proposal"] == "nothing to act on, every row agrees or is within tolerance and the totals agree"
    saved = client.post("/wholesale/statements/STM-5402/differences", json=body, headers=H)
    assert saved.status_code == 200, "the system cannot see it either"


def _differs_with(row, earlier_rate):
    """A row of the measure turned into one that differs, with the earlier rate as its cause or with no cause in the records."""
    row.update({"operator_holds_records_of_the_route": "yes", "same_on_both_sides": "no", "within_tolerance": "no",
                "statement_rate_is_an_earlier_rate_of_the_period": "yes" if earlier_rate else "no", "days_at_the_edges": None})


def test_sr_the_proposal_is_the_first_of_five_that_fits_and_names_the_rows_of_the_measure(client):
    """The two later lines of the list, which no statement of the simulated operator reaches, on measures changed by hand.
    The system's save calls for the same line from the same measure."""
    s = step(SR)
    statement, measure = sr_reads(client, "STM-5401")
    judged = {"statement_id": "STM-5401", "converted": False, "says": ""}
    changed = copy.deepcopy(measure)
    _differs_with(changed["rows"][4], earlier_rate=False)
    assert s.proposal_of(changed, judged) == "look into row 5 first, the records show no cause for its difference"
    _differs_with(changed["rows"][4], earlier_rate=True)
    assert s.proposal_of(changed, judged) == "read rows 2, 4, 5 and 6 with their likely causes and decide what is disputed"
    statement, measure = sr_reads(client, "STM-5403")
    changed = copy.deepcopy(measure)
    changed["totals"]["rows_and_stated_total_agree"] = "yes"
    assert s.proposal_of(changed, judged) == "look into row 2 first, the records show no cause for its difference"
    _differs_with(changed["rows"][1], earlier_rate=True)
    assert s.proposal_of(changed, judged) == "read row 2 with its likely cause and decide whether to dispute it"
    for line in [s.proposal_of(m, judged) for m in (measure, changed)]:
        assert not any(word in line for word in ("error", "overcharge", "owes", "is owed", "the cause is", "dispute raised"))


ANSWER = {"statement_id": "STM-5402", "cover_note": {"mark": "says the amounts were converted from another currency", "says": CONVERTED_WORDS}}
WRONG = [
    ("not JSON", "The note says the amounts were converted.", "not one JSON object"),
    ("the wrong statement", {**ANSWER, "statement_id": "STM-5401"}, "the answer names statement STM-5401"),
    ("no judgement of the note", {"statement_id": "STM-5402"}, "gives no judgement of the cover note"),
    ("a mark outside the list", {**ANSWER, "cover_note": {"mark": "converted", "says": CONVERTED_WORDS}}, 'the cover note has the mark "converted"'),
    ("a conversion with no quote", {**ANSWER, "cover_note": {"mark": ANSWER["cover_note"]["mark"], "says": ""}}, "no words of it are quoted"),
    ("a quote the note does not hold", {**ANSWER, "cover_note": {"mark": ANSWER["cover_note"]["mark"], "says": "converted at the daily rate"}},
     "not in the note word for word"),
    ("a quote longer than the limit", {**ANSWER, "cover_note": {"mark": ANSWER["cover_note"]["mark"], "says": "currency " * 40}},
     "longer than 300 characters"),
    ("a quote that says nothing of a currency", {**ANSWER, "cover_note": {"mark": ANSWER["cover_note"]["mark"], "says": "record by record"}},
     "say nothing of a currency or a conversion"),
    ("a silent note that still quotes", {**ANSWER, "cover_note": {"mark": "says nothing of a currency conversion", "says": CONVERTED_WORDS}},
     "still quotes words"),
    ("an envelope round a wrong answer", {"text": json.dumps({**ANSWER, "statement_id": "STM-5403"})}, "the answer names statement STM-5403"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_sr_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(SR)
    statement, measure = sr_reads(client, "STM-5402")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(statement, measure, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reconciled or saved."), str(stop.value)
    assert read(client, "/wholesale/statements/STM-5402/differences")["items"] == []


def test_sr_an_answer_in_a_code_fence_is_read(client):
    s = step(SR)
    statement, measure = sr_reads(client, "STM-5402")
    judged = s.check_answer(statement, measure, "```json\n%s\n```" % json.dumps(ANSWER))
    assert judged["converted"] is True and judged["says"] == CONVERTED_WORDS


@pytest.mark.parametrize("message, fault", [("Reconcile the statement against the own records.", "It names none."),
                                            ("Compare STM-5401 with STM-5405.", "It names STM-5401, STM-5405.")])
def test_sr_a_message_without_one_statement_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SR).find_statement_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reconciled or saved.")


def test_sr_a_statement_the_system_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/wholesale/statements/STM-5499", headers=H)
    assert answer.status_code == 404 and "STM-5499" in answer.text and "nothing was saved" in answer.text
    assert client.post("/wholesale/statements/measure", json={"statement_id": "STM-5499"}, headers=H).status_code == 404


def test_sr_another_statement_or_another_measure_stops_before_the_model(client):
    s = step(SR)
    statement, measure = sr_reads(client, "STM-5401")
    with pytest.raises(SystemExit) as stop:
        s.prepare(statement, measure, "STM-5402")
    assert "The message names STM-5402 and the statement that was read is STM-5401." in str(stop.value)
    _, other = sr_reads(client, "STM-5403")
    with pytest.raises(SystemExit) as stop:
        s.prepare(statement, other, "STM-5401")
    assert "The measure that was read is not the measure of STM-5401." in str(stop.value)
    fewer = copy.deepcopy(measure)
    fewer["rows"] = fewer["rows"][:5]
    with pytest.raises(SystemExit) as stop:
        s.prepare(statement, fewer, "STM-5401")
    assert "gives rows 1, 2, 3, 4 and 5 and the statement has rows 1, 2, 3, 4, 5 and 6" in str(stop.value)


def test_sr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(SR)
    statement, measure, judged, body, saved, _ = sr_run(client, "STM-5401")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][2]["mark"] = "differs"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(statement, measure, judged, changed)
    assert "does not hold the differences that were checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(statement, measure, judged, {"applied": False, "detail": "refused"})
    assert "did not say that the differences on STM-5401 were saved: refused." in str(stop.value)


def test_sr_the_system_refuses_a_body_the_code_would_not_write(client):
    """The save is held twice: a row marked against the measure is refused by the wholesale system as well."""
    s = step(SR)
    statement, measure = sr_reads(client, "STM-5401")
    body = s.save_body(statement, measure, s.check_answer(statement, measure, sr_right_answer(s.prepare(statement, measure))))
    body["rows"][2]["mark"] = "differs"
    body["rows"][2]["likely_cause"] = "the records show no cause"
    refused = client.post("/wholesale/statements/STM-5401/differences", json=body, headers=H)
    assert refused.status_code == 409 and "row 3 is marked differs" in refused.text


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_sr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(SR)
    message = MESSAGE % "STM-5402"
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(SR)}
    statement_id = run(pasted(files["1"], message, {}, as_json))
    assert statement_id == "STM-5402"
    statement, measure = sr_reads(client, statement_id)
    reads = {"get_settlement_statement": statement, "measure_statement_against_own_records": measure}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_statement": statement_id}, as_json)))
    assert question == s.prepare(statement, measure, statement_id)
    answer = json.dumps(sr_right_answer(question))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_cover_note": answer}, as_json)))
    assert body == s.save_body(statement, measure, s.check_answer(statement, measure, answer))
    saved = client.post("/wholesale/statements/STM-5402/differences", json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_cover_note": answer, "save_settlement_differences": saved}, as_json))
    assert reply == s.render_reply(statement, measure, s.check_answer(statement, measure, answer), saved)

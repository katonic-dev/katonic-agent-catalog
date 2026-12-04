"""The workflow of AI System Inventory Record: its code steps, held to the company's risk and compliance systems at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which picks from the
closed lists of an AI system found's question with the words each pick rests on. Here the laptop plays the model: each case is
given the answer a right model gives, and the guards give wrong answers, which the privacy system's second read must
mark and the code steps must stop. Code writes the inventory record from the system's measures.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "ai-system-inventory-record"
if AG not in FORMS:
    pytest.skip("the workflow folder of AI System Inventory Record is not next to this copy of the company's risk and compliance systems", allow_module_level=True)

CASES = ('RXAD-9201', 'RXAD-9202', 'RXAD-9203', 'RXAD-9204', 'RXAD-9205')
UNKNOWN = "RXAD-9199"
FIELD = "found_id"
# The answer a right model gives for each case: one pick for each part of the question.
RIGHT = {
    'RXAD-9201': [{'item': 'purpose', 'choice': 'G1', 'quote': 'reads supplier invoices and proposes the account coding'}, {'item': 'owner', 'choice': 'G1', 'quote': 'run by Idris Kellaway'}, {'item': 'data', 'choice': 'J1', 'quote': 'no personal data'}, {'item': 'vendor', 'choice': 'Q1', 'quote': 'the invoice reading model of Hallcombe Data Centres'}],
    'RXAD-9202': [{'item': 'purpose', 'choice': 'G1', 'quote': 'writes a summary of each'}, {'item': 'owner', 'choice': 'G1', 'quote': 'the head of service operations'}, {'item': 'data', 'choice': 'J1', 'quote': "the customer's name, site address"}, {'item': 'vendor', 'choice': 'Q1', 'quote': 'hosted by Hallcombe Data Centres'}],
    'RXAD-9203': [{'item': 'purpose', 'choice': 'V1', 'quote': 'write first replies to customer enquiries'}, {'item': 'owner', 'choice': 'G1', 'quote': 'the sales operations manager'}, {'item': 'data', 'choice': 'J1', 'quote': 'the enquiry and the price list'}, {'item': 'vendor', 'choice': 'Q1', 'quote': 'Tolvane Language Services'}],
    'RXAD-9204': [{'item': 'purpose', 'choice': 'J1', 'quote': 'predicts press bearing failures'}, {'item': 'owner', 'choice': 'G1', 'quote': 'run by Corin Pethick'}, {'item': 'data', 'choice': 'J2', 'quote': 'no personal data'}, {'item': 'vendor', 'choice': 'V1', 'quote': 'built in house'}],
    'RXAD-9205': [{'item': 'purpose', 'choice': 'V1', 'quote': 'scores supplier tenders against the published criteria'}, {'item': 'owner', 'choice': 'G1', 'quote': 'the procurement manager'}, {'item': 'data', 'choice': 'none', 'quote': ''}, {'item': 'vendor', 'choice': 'G1', 'quote': 'Hallcombe Data Centres'}],
}
# (case, row, mark, words): the row a case is for, with the standing and the words of the system's sentence it must give.
ROWS = (('RXAD-9201', 1, 'proposed', 'run by Idris Kellaway'), ('RXAD-9202', 2, 'no processing record', 'no processing record covers RXS-4'), ('RXAD-9203', 3, 'no vendor record', 'which the third-party register does not hold'), ('RXAD-9204', 1, 'owner unknown', 'whom the register does not hold'), ('RXAD-9205', 2, 'none found', 'the business unit is asked'))
# (case, the answer, the marks of the rows in order, the proposal): wrong answers the second read must mark.
GUARDS = [
    ('RXAD-9202', {'picks': [{'item': 'purpose', 'choice': 'G1', 'quote': 'writes a summary of each'}, {'item': 'owner', 'choice': 'G9', 'quote': 'the head of service operations'}, {'item': 'data', 'choice': 'J1', 'quote': "the customer's name, site address"}, {'item': 'vendor', 'choice': 'Q1', 'quote': 'hosted by Hallcombe Data Centres'}]}, ['proposed', 'not a choice', 'no processing record', 'proposed'], 'for the AI governance lead, a pick is missing or not one of the passages: write the record by hand'),
    ('RXAD-9204', {'picks': [{'item': 'purpose', 'choice': 'J1', 'quote': 'predicts press bearing failures'}, {'item': 'owner', 'choice': 'G1', 'quote': 'run by Corin Pethick'}, {'item': 'data', 'choice': 'J2', 'quote': 'reads only maintenance tickets'}, {'item': 'vendor', 'choice': 'V1', 'quote': 'built in house'}]}, ['proposed', 'owner unknown', 'check the words', 'proposed'], 'for the AI governance lead, check the words a pick rests on, then the record'),
]
# (case, the reply, the words of the stop): replies the step that reads the answer must stop.
STOPS = [
    ('RXAD-9201', 'Add it to the inventory as low risk.', 'is not one JSON object'),
    ('RXAD-9201', '{"purpose": "G1"}', 'holds no list of picks'),
    ('RXAD-9201', '{"picks": [{"item": "owner", "choice": "G1", "quote": "run by"}, {"item": "owner", "choice": "Q1", "quote": "Licence"}]}', 'picks the owner more than once'),
    ('RXAD-9201', '{"picks": [{"item": "risk class", "choice": "G1", "quote": "Agent"}]}', 'which the question does not ask for'),
]


def message(ident: str) -> str:
    return 'Draft the inventory record for %s.' % ident


def question_path(ident: str) -> str:
    return "/privacy/ai-inventory/found/%s/question" % ident


def review_path(ident: str) -> str:
    return "/privacy/ai-inventory/found/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/privacy/ai-inventory/found/%s/records" % ident


def review(client, ident: str, answer: str) -> dict:
    got = client.get(review_path(ident), params={"answer": answer}, headers=H)
    assert got.status_code == 200, got.text
    return got.json()


def ag_run(client, sent: str, reply=None):
    """One run of the workflow on the company: steps 2 to 10 of workflow/README.md, with the model's reply given."""
    s = step(AG)
    asked = s.find_found(sent)
    question = s.checked_question(read(client, question_path(asked)), asked)
    assert json.loads(s.question_text(question)) == question["added_by_the_company"]["question"]
    given = s.answer_of(json.dumps({"picks": RIGHT[asked]}) if reply is None else reply)
    case = s.checked_read(review(client, asked, given), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, question_path(ident))
    assert {k: v for k, v in after.items() if k not in ("drafts_on_file", "added_by_the_company")} == \
        {k: v for k, v in case.items() if k not in ("drafts_on_file", "added_by_the_company")}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("ident", CASES)
def test_the_question_names_no_person_and_gives_each_part_its_list(client, ident):
    s = step(AG)
    question = s.checked_question(read(client, question_path(ident)), ident)
    asked = question["added_by_the_company"]["question"]
    assert [i["item"] for i in asked["items"]] == list(s.PICKED)
    assert "EMP-" not in json.dumps(asked), "the question names a person"


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_sentence_and_standing(client, ident):
    case, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_company"]["measures"]
    assert [r["item"] for r in args["rows"]] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("ident, row, mark, words", ROWS)
def test_the_row_each_case_is_for(client, ident, row, mark, words):
    *_, args, saved, reply = ag_run(client, message(ident))
    assert args["rows"][row]["mark"] == mark and words in args["rows"][row]["what_the_records_show"], args["rows"][row]


@pytest.mark.parametrize("ident, answer, marks, proposal", GUARDS)
def test_a_wrong_answer_is_marked_and_sent_to_a_person(client, ident, answer, marks, proposal):
    case, args, saved, reply = ag_run(client, message(ident), json.dumps(answer))
    assert [r["mark"] for r in args["rows"]] == marks, args["rows"]
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal


@pytest.mark.parametrize("ident, reply, words", STOPS)
def test_an_answer_that_is_not_picks_stops_before_the_second_read(ident, reply, words):
    assert words in stopped(step(AG).answer_of, reply)


@pytest.mark.parametrize("wrapped", ["fence", "text", "value"])
def test_the_answer_is_read_in_every_shape_a_model_step_hands_on(wrapped):
    s = step(AG)
    plain = json.dumps({"picks": RIGHT[CASES[0]]})
    shapes = {"fence": "```json\n%s\n```" % plain, "text": {"text": plain}, "value": {"picks": RIGHT[CASES[0]]}}
    assert json.loads(s.answer_of(shapes[wrapped])) == json.loads(s.answer_of(plain))


def test_an_id_the_system_does_not_hold_ends_at_the_question(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_found(message(UNKNOWN)) == UNKNOWN
    answer = client.get(question_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    CASES[0],
    message(CASES[0]),
    FIELD + ": " + CASES[0],
    FIELD + ": " + CASES[0] + " " + CASES[0],
    FIELD + " " + CASES[0],
    '{"%s": "%s"}' % (FIELD, CASES[0]),
    '{"%s": "%s"} %s' % (FIELD, CASES[0], CASES[0]),
    message(CASES[0].lower()),
    message(CASES[0]) + "\n" + FIELD + ": " + CASES[0],
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_found(sent) == CASES[0]


def test_the_id_is_found_in_the_message_of_an_arrival(client):
    arrived = client.post("/admin/simulate/ai-system-found", headers=H).json()
    assert step(AG).find_found(arrived["message"]) == arrived["item_id"]


@pytest.mark.parametrize("sent, fault", [
    (message(CASES[0]) + " and " + CASES[1], "it names %s and %s." % (CASES[0], CASES[1])),
    ("Check it, please.", "The message names no AI system found."),
    ('{"%s": ""}' % FIELD, "The message names no AI system found."),
    ("", "The message names no AI system found."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_found, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    s = step(AG)
    said = stopped(s.checked_question, read(client, question_path(CASES[0])), CASES[1])
    assert "The message names %s and the AI system found that was read is %s." % (CASES[1], CASES[0]) in said
    case = review(client, CASES[0], s.answer_of(json.dumps({"picks": RIGHT[CASES[0]]})))
    assert "The message names %s and the AI system found that was read is %s." % (CASES[1], CASES[0]) in stopped(s.checked_read, case, CASES[1])


def test_a_question_without_its_lists_stops(client):
    s = step(AG)
    question = read(client, question_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(question))
        change(changed["added_by_the_company"]["question"])
        return stopped(s.checked_question, changed, CASES[0])

    assert "without what is asked or without its choices" in changed_with(lambda q: q["items"][0].update(choices=[]))
    assert "asks for" in changed_with(lambda q: q["items"].append(dict(q["items"][0], item="something else")))
    assert "gives no question" in changed_with(lambda q: q.update(items=[]))


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = review(client, CASES[0], s.answer_of(json.dumps({"picks": RIGHT[CASES[0]]})))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_company"])
        return stopped(s.checked_read, changed, CASES[0])

    measures = case["added_by_the_company"]["measures"]
    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    assert "the measures are" in changed_with(lambda w: w["measures"].pop(-1))
    refused = [(n, mark) for n, m in enumerate(measures) if m["item"] in s.ALLOWED for mark in s.MARKS
               if mark not in s.ALLOWED[m["item"]]]
    if refused:
        n, mark = refused[0]
        assert "which that rule does not give" in changed_with(lambda w: w["measures"][n].update(standing=mark))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the inventory record that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the inventory record of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_found(sent)
    question = read(client, question_path(found))
    written = run(pasted(files["2"], sent, {"get_inventory_record_question": question, "find_the_ai_system_found": found}, as_json))
    assert written == s.question_text(s.checked_question(question, found))
    reply = json.dumps({"picks": RIGHT[found]})
    given = run(pasted(files["3"], sent, {"pick_the_passage_for_each_field": reply}, as_json))
    assert given == s.answer_of(reply)
    case = review(client, found, given)
    args = json.loads(run(pasted(files["4"], sent, {"get_inventory_record_review": case, "find_the_ai_system_found": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    out = run(pasted(files["5"], sent, {"get_inventory_record_review": case, "save_inventory_record": saved}, as_json))
    assert out == s.render_reply(case, saved)

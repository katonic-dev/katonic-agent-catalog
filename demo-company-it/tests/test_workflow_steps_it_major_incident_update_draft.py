"""The workflow of IT Major Incident Update Draft: its code steps, held to the company's IT systems at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which picks from the
closed lists of a major incident's question with the words each pick rests on. Here the laptop plays the model: each case is
given the answer a right model gives, and the guards give wrong answers, which the service desk system's second read must
mark and the code steps must stop. Code writes the major incident update from the system's measures.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "it-major-incident-update-draft"
if AG not in FORMS:
    pytest.skip("the workflow folder of IT Major Incident Update Draft is not next to this copy of the company's IT systems", allow_module_level=True)

CASES = ('MJI-4801', 'MJI-4802', 'MJI-4803', 'MJI-4804', 'MJI-4805')
UNKNOWN = "MJI-4899"
FIELD = "major_incident_id"
# The answer a right model gives for each case: one pick for each part of the question.
RIGHT = {
    'MJI-4801': [{'item': 'status', 'choice': 'L1', 'quote': 'The database team found the log disk of the ERP database full'}, {'item': 'impact', 'choice': 'L2', 'quote': 'No one in finance, purchasing or the order desk can open the ERP'}, {'item': 'step', 'choice': 'L3', 'quote': 'The log disk is being extended, and the database will be started after it'}, {'item': 'workaround', 'choice': 'L4', 'quote': 'The order desk takes orders on the paper form until the ERP is back'}],
    'MJI-4802': [{'item': 'status', 'choice': 'L1', 'quote': 'The second core switch at Northgate does not answer'}, {'item': 'impact', 'choice': 'L2', 'quote': 'The whole Northgate site has no network, and the handhelds cannot scan'}, {'item': 'step', 'choice': 'L3', 'quote': 'An engineer is on the way to the site with a spare switch'}, {'item': 'workaround', 'choice': 'none', 'quote': ''}],
    'MJI-4803': [{'item': 'status', 'choice': 'L1', 'quote': 'Nothing found in the logs of the mail gateway'}, {'item': 'impact', 'choice': 'L2', 'quote': 'No email is sent or received, at every site'}, {'item': 'step', 'choice': 'none', 'quote': ''}, {'item': 'workaround', 'choice': 'L3', 'quote': 'Urgent messages can go by the chat tool, which works'}],
    'MJI-4804': [{'item': 'status', 'choice': 'L1', 'quote': 'The new version was rolled back and the error rate is falling'}, {'item': 'impact', 'choice': 'L2', 'quote': 'About one customer in three sees an error page'}, {'item': 'step', 'choice': 'L3', 'quote': 'The team watches the error rate for thirty minutes'}, {'item': 'workaround', 'choice': 'none', 'quote': ''}],
    'MJI-4805': [{'item': 'status', 'choice': 'L1', 'quote': 'The primary database of the payroll system has failed'}, {'item': 'impact', 'choice': 'L1', 'quote': 'payroll staff cannot open the pay run'}, {'item': 'step', 'choice': 'L2', 'quote': 'The standby database is being started'}, {'item': 'workaround', 'choice': 'none', 'quote': ''}],
}
# (case, row, mark, words): the row a case is for, with the standing and the words of the system's sentence it must give.
ROWS = (('MJI-4801', 0, 'proposed', 'L1 of'), ('MJI-4802', 3, 'none fits', 'says what people can do meanwhile'), ('MJI-4802', 4, 'missed', '15 minutes past the hour'), ('MJI-4803', 2, 'none fits', 'says what is done next'), ('MJI-4804', 2, 'proposed', 'L3 of'), ('MJI-4805', 4, 'met', '60 minutes after it, within the hour'))
# (case, the answer, the marks of the rows in order, the proposal): wrong answers the second read must mark.
GUARDS = [
    ('MJI-4801', {'picks': [{'item': 'status', 'choice': 'L1', 'quote': 'the database has been restored'}, {'item': 'impact', 'choice': 'L2', 'quote': 'No one in finance'}, {'item': 'step', 'choice': 'L3', 'quote': 'The log disk is being extended'}, {'item': 'workaround', 'choice': 'L4', 'quote': 'takes orders on the paper form'}]}, ['check the words', 'proposed', 'proposed', 'proposed', 'met'], 'for the major incident manager, check the words a pick rests on, then the update'),
    ('MJI-4802', {'picks': [{'item': 'status', 'choice': 'L1', 'quote': 'does not answer'}, {'item': 'impact', 'choice': 'L2', 'quote': 'the handhelds cannot scan'}, {'item': 'step', 'choice': 'L6', 'quote': 'a spare switch'}, {'item': 'workaround', 'choice': 'none', 'quote': ''}]}, ['proposed', 'proposed', 'not a choice', 'none fits', 'missed'], 'for the major incident manager, a pick is missing or not one of the log entries: write the update by hand'),
    ('MJI-4805', {'picks': [{'item': 'status', 'choice': 'L1', 'quote': 'has failed'}, {'item': 'step', 'choice': 'L2', 'quote': 'The standby database is being started'}, {'item': 'workaround', 'choice': 'none', 'quote': ''}]}, ['proposed', 'not a choice', 'proposed', 'none fits', 'met'], 'for the major incident manager, a pick is missing or not one of the log entries: write the update by hand'),
]
# (case, the reply, the words of the stop): replies the step that reads the answer must stop.
STOPS = [
    ('MJI-4801', 'The status is in L1 and the next step in L3.', 'is not one JSON object'),
    ('MJI-4801', '{"status": "L1"}', 'holds no list of picks'),
    ('MJI-4801', '{"picks": [{"item": "step", "choice": "L3", "quote": "extended"}, {"item": "step", "choice": "L1", "quote": "full"}]}', 'picks the step more than once'),
    ('MJI-4801', '{"picks": [{"item": "restored_by", "choice": "11:00", "quote": "will be started"}]}', 'which the question does not ask for'),
]


def message(ident: str) -> str:
    return 'Draft the next update of major incident %s.' % ident


def question_path(ident: str) -> str:
    return "/servicedesk/major-incidents/%s/update-question" % ident


def review_path(ident: str) -> str:
    return "/servicedesk/major-incidents/%s/update-review" % ident


def drafts_path(ident: str) -> str:
    return "/servicedesk/major-incidents/%s/update-drafts" % ident


def review(client, ident: str, answer: str) -> dict:
    got = client.get(review_path(ident), params={"answer": answer}, headers=H)
    assert got.status_code == 200, got.text
    return got.json()


def ag_run(client, sent: str, reply=None):
    """One run of the workflow on the company: steps 2 to 10 of workflow/README.md, with the model's reply given."""
    s = step(AG)
    asked = s.find_major_incident(sent)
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
    assert step(AG).find_major_incident(message(UNKNOWN)) == UNKNOWN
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
    assert step(AG).find_major_incident(sent) == CASES[0]


def test_the_id_is_found_in_the_message_of_an_arrival(client):
    arrived = client.post("/admin/simulate/update-due", headers=H).json()
    assert step(AG).find_major_incident(arrived["message"]) == arrived["item_id"]


@pytest.mark.parametrize("sent, fault", [
    (message(CASES[0]) + " and " + CASES[1], "it names %s and %s." % (CASES[0], CASES[1])),
    ("Check it, please.", "The message names no major incident."),
    ('{"%s": ""}' % FIELD, "The message names no major incident."),
    ("", "The message names no major incident."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_major_incident, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    s = step(AG)
    said = stopped(s.checked_question, read(client, question_path(CASES[0])), CASES[1])
    assert "The message names %s and the major incident that was read is %s." % (CASES[1], CASES[0]) in said
    case = review(client, CASES[0], s.answer_of(json.dumps({"picks": RIGHT[CASES[0]]})))
    assert "The message names %s and the major incident that was read is %s." % (CASES[1], CASES[0]) in stopped(s.checked_read, case, CASES[1])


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
    assert "does not hold the major incident update that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the major incident update of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_major_incident(sent)
    question = read(client, question_path(found))
    written = run(pasted(files["2"], sent, {"get_major_incident_update_question": question, "find_the_major_incident": found}, as_json))
    assert written == s.question_text(s.checked_question(question, found))
    reply = json.dumps({"picks": RIGHT[found]})
    given = run(pasted(files["3"], sent, {"pick_the_log_entries": reply}, as_json))
    assert given == s.answer_of(reply)
    case = review(client, found, given)
    args = json.loads(run(pasted(files["4"], sent, {"get_major_incident_update_review": case, "find_the_major_incident": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    out = run(pasted(files["5"], sent, {"get_major_incident_update_review": case, "save_major_incident_update_draft": saved}, as_json))
    assert out == s.render_reply(case, saved)

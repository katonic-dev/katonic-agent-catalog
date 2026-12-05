"""The workflow of Wholesale Agreement Review: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

WAR = "wholesale-agreement-review"
AGREEMENTS = ("AGR-5301", "AGR-5302", "AGR-5303")
MESSAGE = "Review agreement %s against the standard terms."
FRAUD_WORDS = "Larkstone Telecom bears every loss from fraudulent traffic made by its subscribers on the network of Tessaly Mobile"
# The reading a careful reader gives: for each point, the parts of the agreement that address it with the words quoted, and
# the mark. These are the right answers of the wholesale section of SCENARIOS.md.
RIGHT = {
    "AGR-5301": {
        "RC-1": ([("clause 2", "This agreement shall remain in force for a period of thirty-six months from the date of its signature.")], "same in substance"),
        "RC-2": ([("clause 4", "The charges for roaming are those set out in Schedule A.")], "same in substance"),
        "RC-3": ([("clause 6", "Each invoice shall be paid within sixty days of the date of the invoice.")], "differs"),
        "RC-4": ([], "missing"),
        "RC-5": ([("clause 7", "notifies the other party of any breach of that data within forty-eight hours of becoming aware of it")], "same in substance"),
        "RC-6": ([("clause 8", "A party that disputes an invoice raises the dispute in writing within thirty days of the invoice date.")], "same in substance"),
        "RC-7": ([("clause 9", FRAUD_WORDS)], "differs"),
        "RC-8": ([("clause 11", "The service levels of the roaming service, and the credits for a miss, are those set out in Schedule C.")], "not on file"),
        "RC-9": ([], "neither text addresses it")},
    "AGR-5302": {
        "RC-1": ([("clause 1", "Either party may end it with 6 months' written notice.")], "same in substance"),
        "RC-2": ([("clause 2", "The rates are those of Schedule 1. A rate changes on 60 days' written notice.")], "same in substance"),
        "RC-3": ([("clause 3", "Invoices fall due for payment thirty days after the date on which they are issued.")], "same in substance"),
        "RC-4": ([("clause 4", "The total liability of either party in any year shall not exceed the charges paid under this agreement during "
                               "the twelve months immediately preceding the claim.")], "same in substance"),
        "RC-5": ([("clause 5", "tells the other of a breach within 48 hours")], "same in substance"),
        "RC-6": ([("clause 6", "A disputed invoice is raised within 30 days of its date")], "same in substance"),
        "RC-7": ([("clause 7", "the loss falls on the party whose network the traffic came from")], "same in substance"),
        "RC-8": ([("clause 8", "Each service is available 99.9 percent of each month.")], "same in substance"),
        "RC-9": ([("clause 9", "A party that comes under new ownership tells the other within 30 days")], "same in substance")},
    "AGR-5303": {
        "RC-1": ([("clause 3", "Either party may end it with 3 months' written notice.")], "differs"),
        "RC-2": ([("clause 4", "The rates are those of Schedule 1. A rate changes on 60 days' written notice.")], "same in substance"),
        "RC-3": ([("clause 5", "An invoice is paid within 30 days of its date."),
                  ("Schedule 1 paragraph 4", "An invoice is paid within forty-five days of its date.")], "disagree"),
        "RC-4": ([("clause 7", "Each party's liability in a year is capped at USD 250,000.00.")], "differs"),
        "RC-5": ([("clause 6", "tells the other of a breach within 48 hours")], "same in substance"),
        "RC-6": ([("clause 8", "A disputed invoice is raised within 30 days of its date")], "same in substance"),
        "RC-7": ([("clause 9", "A loss from fraudulent traffic is borne by the party on whose network the traffic started")], "same in substance"),
        "RC-8": ([("clause 10", "Each line is available 99.9 percent of each month.")], "same in substance"),
        "RC-9": ([], "missing")},
}
PROPOSALS = {"AGR-5301": "ask the partner for Schedule C before RC-8 is decided, it is not on file with AGR-5301",
             "AGR-5302": "decide on AGR-5302 with the legal team, every point of the checklist is the same in substance as STD-2",
             "AGR-5303": "settle which of clause 5 and Schedule 1 paragraph 4 holds for RC-3 first, the two say different things"}


def answer_for(agreement_id, change=None):
    rows = {**RIGHT[agreement_id], **(change or {})}
    return {"agreement_id": agreement_id,
            "points": [{"point": p, "parts": [{"ref": r, "says": w} for r, w in parts], "mark": m} for p, (parts, m) in rows.items()]}


def war_reads(client, agreement_id):
    return (read(client, "/wholesale/agreements/%s" % agreement_id), read(client, "/wholesale/checklist"),
            read(client, "/wholesale/standard-terms"))


def war_run(client, agreement_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(WAR)
    asked = s.find_agreement_id(MESSAGE % agreement_id)
    agreement, checklist, terms = war_reads(client, asked)
    s.prepare(agreement, checklist, terms, asked)
    judged = s.check_answer(agreement, checklist, terms, answer if answer is not None else answer_for(asked))
    body = s.save_body(agreement, checklist, terms, judged)
    saved = client.post("/wholesale/agreements/%s/reviews" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return agreement, checklist, terms, judged, body, saved.json(), s.render_reply(agreement, checklist, terms, judged, saved.json())


def held(agreement):
    return {k: v for k, v in agreement.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("agreement_id", AGREEMENTS)
def test_war_a_right_answer_passes_the_checks_of_its_test(client, agreement_id):
    tests = [t for t in agent_tests(WAR) if t.get("input") == MESSAGE % agreement_id and t["given"] == "operator_connected"]
    assert len(tests) == 1, agreement_id
    agreement, checklist, terms, judged, body, saved, reply = war_run(client, agreement_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    reviews = read(client, "/wholesale/agreements/%s/reviews" % agreement_id)["items"]
    assert len(reviews) == 1 and reviews[-1]["version"] == saved["draft"]["version"] and reviews[-1]["findings"] == body["findings"]
    assert reviews[-1]["proposal"] == PROPOSALS[agreement_id] == body["proposal"]
    assert held(read(client, "/wholesale/agreements/%s" % agreement_id)) == held(agreement), "the agreement changed"
    assert len([x for x in reply.splitlines() if x.startswith("| ")]) == 10


@pytest.mark.parametrize("agreement_id", AGREEMENTS)
def test_war_every_row_rests_on_the_parts_and_mark_the_scenarios_give(client, agreement_id):
    *_, body, saved, reply = war_run(client, agreement_id)
    want = RIGHT[agreement_id]
    assert [(f["checklist_point"], f["agreement_clauses"], f["mark"]) for f in body["findings"]] == [
        (p, "; ".join(r for r, _ in parts) or "-", m) for p, (parts, m) in want.items()]
    std = {"AGR-5301": "STD-1", "AGR-5302": "STD-2", "AGR-5303": "STD-3"}[agreement_id]
    assert [f["standard_clause"] for f in body["findings"]][:8] == ["%s clause %d" % (std, n) for n in range(1, 9)]


def test_war_the_cells_are_the_records_own_words_and_figures(client):
    *_, body, saved, reply = war_run(client, "AGR-5301")
    rc3, rc8, rc9 = body["findings"][2], body["findings"][7], body["findings"][8]
    assert rc3["the_agreement_says"] == ('AGR-5301 clause 6 (Payment), payment period 60 days: "Each invoice shall be paid within sixty days '
                                         'of the date of the invoice."')
    assert rc3["the_standard_says"] == 'STD-1 clause 3 (Payment), payment period 30 days: "An invoice is paid within 30 days of its date."'
    assert rc8["the_agreement_says"].endswith("Clause 11 refers to Schedule C. Schedule C is not on file with AGR-5301. Nothing is guessed "
                                              "about what it holds.")
    assert (rc9["the_agreement_says"], rc9["the_standard_says"], rc9["standard_clause"]) == (
        "No part of AGR-5301 addresses it.", "STD-1 has no clause on it.", "-")
    *_, body, saved, reply = war_run(client, "AGR-5303")
    assert body["findings"][2]["the_agreement_says"] == (
        'AGR-5303 clause 5 (Payment), payment period 30 days: "An invoice is paid within 30 days of its date."; AGR-5303 Schedule 1 '
        'paragraph 4 (Rates and invoicing), payment period 45 days: "An invoice is paid within forty-five days of its date." Both are '
        "given and neither is chosen.")
    assert "Where two parts of AGR-5303 disagree, both are given and neither is chosen." in reply


def test_war_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. Clause 9 of AGR-5301 marked same in substance as STD-1 clause 7 is well formed: no
    figure stands on either side to compare, it passes, and RC-7 is not listed. The proposal stays the one for a part not on
    file, because RC-8 is. A cited nothing for a point a clause addresses passes too, as missing. Code cannot see either."""
    s = step(WAR)
    agreement, checklist, terms = war_reads(client, "AGR-5301")
    judged = s.check_answer(agreement, checklist, terms, answer_for("AGR-5301", {"RC-7": ([("clause 9", FRAUD_WORDS)], "same in substance")}))
    body = s.save_body(agreement, checklist, terms, judged)
    assert body["findings"][6]["mark"] == "same in substance" and "RC-7" not in body["summary"]
    assert body["proposal"] == PROPOSALS["AGR-5301"]
    judged = s.check_answer(agreement, checklist, terms, answer_for("AGR-5301", {"RC-5": ([], "missing")}))
    assert s.save_body(agreement, checklist, terms, judged)["findings"][4]["mark"] == "missing"


def test_war_the_proposal_is_the_first_of_five_that_fits_and_the_system_calls_for_the_same(client):
    """The lines of the list that no agreement of the simulated operator reaches, on answers changed by hand. The system's
    save takes each one, and none decides a point, accepts a clause or proposes wording."""
    s = step(WAR)
    rc3 = RIGHT["AGR-5303"]["RC-3"]
    cases = [("AGR-5303", {"RC-3": ([rc3[0][0]], "differs")}, "read RC-1, RC-3, RC-4 and RC-9 beside STD-3 and decide each with the legal team"),
             ("AGR-5303", {"RC-5": ([("clause 6", "tells the other of a breach within 48 hours"), rc3[0][1]], "disagree")},
              "settle which part holds for RC-3 and RC-5 first, two parts of AGR-5303 say different things on each"),
             ("AGR-5302", {"RC-3": (RIGHT["AGR-5302"]["RC-3"][0], "differs")}, "read RC-3 beside STD-2 and decide it with the legal team")]
    for agreement_id, change, line in cases:
        agreement, checklist, terms = war_reads(client, agreement_id)
        judged = s.check_answer(agreement, checklist, terms, answer_for(agreement_id, change))
        body = s.save_body(agreement, checklist, terms, judged)
        assert body["proposal"] == line
        saved = client.post("/wholesale/agreements/%s/reviews" % agreement_id, json=body, headers=H)
        assert saved.status_code == 200 and saved.json()["draft"]["proposal"] == line, saved.text
        assert not any(word in line for word in ("accept", "reject", "sign", "acceptable", "wording", "should"))


WRONG = [
    ("not JSON", "RC-3 differs.", "not one JSON object"),
    ("the wrong agreement", {**answer_for("AGR-5301"), "agreement_id": "AGR-5302"}, "the answer names agreement AGR-5302"),
    ("no list of points", {"agreement_id": "AGR-5301", "points": "RC-1"}, "it gives no list of points"),
    ("a point missing", {**answer_for("AGR-5301"), "points": answer_for("AGR-5301")["points"][:8]}, "RC-9 is missing"),
    ("a point twice", {**answer_for("AGR-5301"), "points": answer_for("AGR-5301")["points"] + answer_for("AGR-5301")["points"][:1]},
     "RC-1 is given 2 times"),
    ("a point made up", {**answer_for("AGR-5301"), "points": answer_for("AGR-5301")["points"] + [{"point": "RC-10", "parts": [], "mark": "missing"}]},
     "RC-10 is not a point of the checklist"),
    ("a mark outside the list", answer_for("AGR-5301", {"RC-3": ([("clause 6", "sixty days")], "acceptable")}), 'RC-3 has the mark "acceptable"'),
    ("a part the agreement does not hold", answer_for("AGR-5301", {"RC-4": ([("clause 14", "liability")], "differs")}),
     "RC-4 cites clause 14, which is not a part of AGR-5301"),
    ("a part cited twice", answer_for("AGR-5301", {"RC-3": ([("clause 6", "sixty days"), ("clause 6", "sixty days")], "differs")}),
     "RC-3 cites clause 6 twice"),
    ("a part with no words", answer_for("AGR-5301", {"RC-3": ([("clause 6", "")], "differs")}), "RC-3 cites clause 6 and quotes no words"),
    ("words the part does not hold", answer_for("AGR-5301", {"RC-3": ([("clause 6", "within 60 days")], "differs")}),
     "RC-3 quotes words that clause 6 does not hold word for word"),
    ("a point no part addresses, marked otherwise", answer_for("AGR-5301", {"RC-4": ([], "differs")}),
     'RC-4 cites no part of AGR-5301 and is marked "differs": with no part, the mark is "missing"'),
    ("no part and the wrong silent mark", answer_for("AGR-5301", {"RC-9": ([], "missing")}),
     'RC-9 cites no part of AGR-5301 and is marked "missing": with no part, the mark is "neither text addresses it"'),
    ("a cited part marked missing", answer_for("AGR-5301", {"RC-6": ([("clause 8", "within thirty days")], "missing")}),
     'RC-6 cites clause 8 and is marked "missing", a mark for a point no part of the agreement addresses'),
    ("a schedule not on file marked otherwise", answer_for("AGR-5301", {"RC-8": ([("clause 11", "Schedule C")], "differs")}),
     'RC-8 cites clause 11, which refers to Schedule C, not on file, and is marked "differs": the mark is "not on file"'),
    ("not on file with no such part", answer_for("AGR-5301", {"RC-2": ([("clause 4", "Schedule A")], "not on file")}),
     'RC-2 is marked "not on file" and no part it cites refers to a schedule that is not on file'),
    ("two figures marked differs", None, 'RC-3 cites parts that give two figures for payment period, and is marked "differs"'),
    ("a disagreement with one part", None, 'RC-1 is marked "disagree" and cites one part only'),
    ("a figure off the standard marked the same", answer_for("AGR-5301", {"RC-3": ([("clause 6", "sixty days")], "same in substance")}),
     'RC-3 is marked "same in substance", and the figure payment period of clause 6 is not the figure of STD-1 clause 3'),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_war_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(WAR)
    agreement_id = "AGR-5303" if answer is None else "AGR-5301"
    if name == "two figures marked differs":
        answer = answer_for("AGR-5303", {"RC-3": (RIGHT["AGR-5303"]["RC-3"][0], "differs")})
    if name == "a disagreement with one part":
        answer = answer_for("AGR-5303", {"RC-1": (RIGHT["AGR-5303"]["RC-1"][0], "disagree")})
    agreement, checklist, terms = war_reads(client, agreement_id)
    with pytest.raises(SystemExit) as stop:
        s.check_answer(agreement, checklist, terms, json.dumps(answer) if isinstance(answer, dict) else answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved."), str(stop.value)
    assert read(client, "/wholesale/agreements/%s/reviews" % agreement_id)["items"] == []


@pytest.mark.parametrize("message, fault", [("Review the agreement against the standard terms.", "It names none."),
                                            ("Compare AGR-5301 with AGR-5302.", "It names AGR-5301, AGR-5302.")])
def test_war_a_message_without_one_agreement_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(WAR).find_agreement_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved.")


def test_war_an_agreement_the_system_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/wholesale/agreements/AGR-5399", headers=H)
    assert answer.status_code == 404 and "AGR-5399" in answer.text and "nothing was saved" in answer.text


def test_war_reads_that_are_not_what_was_asked_for_stop_before_the_model(client):
    s = step(WAR)
    agreement, checklist, terms = war_reads(client, "AGR-5301")
    with pytest.raises(SystemExit) as stop:
        s.prepare(agreement, checklist, terms, "AGR-5302")
    assert "The message names AGR-5302 and the agreement that was read is AGR-5301." in str(stop.value)
    twice = copy.deepcopy(checklist)
    twice["items"].append(twice["items"][0])
    with pytest.raises(SystemExit) as stop:
        s.prepare(agreement, twice, terms, "AGR-5301")
    assert "gives a point more than once" in str(stop.value)
    fewer = copy.deepcopy(terms)
    fewer["items"] = [t for t in fewer["items"] if t["id"] != "STD-1"]
    with pytest.raises(SystemExit) as stop:
        s.prepare(agreement, checklist, fewer, "AGR-5301")
    assert "do not hold STD-1, the standard of AGR-5301" in str(stop.value)


def test_war_the_question_gives_the_standard_clause_of_each_point_and_flags_the_schedule_not_on_file(client):
    s = step(WAR)
    q = s.prepare(*war_reads(client, "AGR-5301"), "AGR-5301")
    assert [p["point"] for p in q["points"]] == ["RC-%d" % n for n in range(1, 10)]
    assert q["points"][8]["standard_clause"] is None and q["points"][2]["standard_clause"]["ref"] == "STD-1 clause 3"
    flagged = [(x["ref"], x["refers_to_a_schedule_not_on_file"]) for x in q["agreement_parts"] if x["refers_to_a_schedule_not_on_file"]]
    assert flagged == [("clause 11", "Schedule C")]
    assert [x["ref"] for x in q["agreement_parts"]][-4:] == ["Schedule A paragraph %d" % n for n in range(1, 5)]


def test_war_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(WAR)
    agreement, checklist, terms, judged, body, saved, _ = war_run(client, "AGR-5302")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["findings"][0]["mark"] = "differs"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(agreement, checklist, terms, judged, changed)
    assert "does not hold the review that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(agreement, checklist, terms, judged, {"applied": False, "detail": "refused"})
    assert "did not say that the review of AGR-5302 was saved: refused." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_war_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(WAR)
    message = MESSAGE % "AGR-5303"
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(WAR)}
    agreement_id = run(pasted(files["1"], message, {}, as_json))
    assert agreement_id == "AGR-5303"
    agreement, checklist, terms = war_reads(client, agreement_id)
    reads = {"get_agreement": agreement, "get_review_checklist": checklist, "get_standard_terms": terms}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_agreement": agreement_id}, as_json)))
    assert question == s.prepare(agreement, checklist, terms, agreement_id)
    answer = json.dumps(answer_for(agreement_id))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_agreement": answer}, as_json)))
    assert body == s.save_body(agreement, checklist, terms, s.check_answer(agreement, checklist, terms, answer))
    saved = client.post("/wholesale/agreements/AGR-5303/reviews", json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_agreement": answer, "save_agreement_review": saved}, as_json))
    assert reply == s.render_reply(agreement, checklist, terms, s.check_answer(agreement, checklist, terms, answer), saved)

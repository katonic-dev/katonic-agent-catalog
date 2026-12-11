"""The workflow of Inspection Programme Planner: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the programme reader, a
published chat agent, reads the papers received about each premises due since its last food inspection and answers with
one JSON object. No model runs here: each test plays the programme reader's part with a canned answer. The right answer
of every month is built from the right answers kept with the authority's seed, and one wrong answer of each kind the
check must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_licensing_programme import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

PID = "premises-inspection-due-list"
if PID not in FORMS:
    pytest.skip("the workflow folder of Inspection Programme Planner is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
CASES = sorted(ANSWERS)
MESSAGE = "Plan the food inspections due in %s."
DUE = "/licensing/inspection-programme/%s"
PAPERS = "/licensing/inspection-programme/%s/paper-texts"
POLICY = "/licensing/inspection-programme-policy"
SAVES = "/licensing/inspection-due/%s/drafts"
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(month: str) -> dict:
    """The programme reader's right answer for one month, built from the right answer kept with the seed."""
    a = ANSWERS[month]
    return {
        "month": month,
        "premises": [{"premises": pid, "grounds": [{"ground": g, "paper": p, "quote": q, "policy": w,
                                                     "finding": "The paper raises this ground of the policy."}
                                                    for g, p, q, w in grounds]}
                     for pid, grounds in a["premises"].items()],
        "disagree": [{"paper": p, "quote": q, "other": o, "words": w, "finding": "The two papers give different accounts."}
                     for p, q, o, w in a["disagree"]],
        "aside": [{"paper": p, "why": "It raises no ground of the policy."} for p in a["aside"]],
        "instructions": [{"paper": p, "quote": q} for p, q in a["instructions"]]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, month: str):
    return read(client, DUE % month), read(client, PAPERS % month), read(client, POLICY)


def plan_run(client, month: str, answer=None, second=None):
    """One run of the workflow on this authority: the steps of workflow/README.md after the request, the first agent
    step played by answer and the second by second. With no second given, the second reply is the one the instructions
    ask for: the one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(PID)
    asked = s.find_month(MESSAGE % month)
    due, papers_read, policy = reads(client, asked)
    text = as_text(canned(month) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, due, papers_read, policy, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, due, papers_read, policy, asked))))
    figures = client.post("/licensing/inspection-programme/%s/figures" % asked, headers=H,
                          json={k: v for k, v in question.items() if k != "month"}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, due, papers_read, policy, asked), figures,
                                              papers_read)))
    saved = save(client, SAVES % asked, body, "month")
    return papers_read, body, saved, s.render_reply(papers_read, body, saved)


def stops(client, month: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, SAVES % month)["count"]
    with pytest.raises(SystemExit) as stopped:
        plan_run(client, month, answer, second)
    assert read(client, SAVES % month)["count"] == before, "a draft was saved"
    return str(stopped.value)


def wrong(month="2026-12"):
    return json.loads(json.dumps(canned(month)))


def ground(answer, pid, n=0):
    return next(p for p in answer["premises"] if p["premises"] == pid)["grounds"][n]


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("month", CASES)
def test_plan_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, month):
    test = the_test(PID, MESSAGE % month)
    before = read(authority, "/licensing/inspection-due/%s" % month)
    papers_read, body, saved, reply = plan_run(authority, month)
    assert body["proposal"] == ANSWERS[month]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % month) == []
    after = read(authority, "/licensing/inspection-due/%s" % month)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items()
                                                                          if k != "drafts_on_file"}


def test_plan_every_month_keeps_the_proposal_of_its_due_list(authority):
    """The months the workflow of fixed steps held keep the proposal they had."""
    s = step(PID)
    assert {m: ANSWERS[m]["proposal"] for m in CASES} == {
        "2026-11": s.OVERDUE, "2026-12": s.RECORDS, "2027-01": s.LISTED, "2027-02": s.NONE_DUE}


def test_plan_the_order_is_the_tables_with_the_reason_for_each_place_in_the_readers_words(authority):
    *_, body, _, reply = plan_run(authority, "2026-12")
    places = [r for r in body["rows"] if r["part"].startswith("Place ")]
    assert [r["source"] for r in places] == ["FRC-5806", "FRC-5804", "FRC-5808"]
    assert [r["standing"] for r in places] == ["in the order", "tie", "tie"]
    first = body["rows"][body["rows"].index(places[0]) + 1]
    assert first["standing"] == "ground" and first["source"] == "IPP-6301"
    assert first["quote"] == "By the evening we were both being sick with bad stomach cramps"
    assert first["what_the_records_show"].startswith('IPG-1, as the policy writes it: "A complaint that someone was ill')
    assert "The order the policy's table gives: 1 PRM-1151; 2 PRM-1135 (tie 1); 3 PRM-1111 (tie 1)." in reply


def test_plan_one_complaint_twice_is_one_ground_and_a_paper_about_next_door_gives_none(authority):
    *_, body, _, _ = plan_run(authority, "2026-12")
    reasons = [r for r in body["rows"] if r["part"] == "Reason, PRM-1151"]
    assert len(reasons) == 1
    aside = {r["source"] for r in body["rows"] if r["standing"] == "set aside"}
    assert {"IPP-6302", "IPP-6306", "IPP-6304"} <= aside
    assert not any(r["standing"] == "ground" and r["source"] == "IPP-6306" for r in body["rows"])
    a = wrong()
    next(p for p in a["premises"] if p["premises"] == "PRM-1151")["grounds"].append(
        {"ground": "IPG-1", "paper": "IPP-6302", "quote": "We were both sick that night",
         "policy": "A complaint that someone was ill", "finding": "The same complaint again."})
    a["aside"] = [x for x in a["aside"] if x["paper"] != "IPP-6302"]
    assert "names IPG-1 again" in stops(authority, "2026-12", a)


def test_plan_a_change_of_hands_the_registry_does_not_show_is_shown_beside_the_registry(authority):
    s = step(PID)
    *_, body, _, reply = plan_run(authority, "2026-12")
    differ = [r for r in body["rows"] if r["standing"] == "disagree"]
    assert len(differ) == 1 and differ[0]["what_the_records_show"].startswith(s.DIFFER)
    assert "IPP-6303" in differ[0]["source"] and "BUS-2135" in differ[0]["what_the_records_show"]
    assert "Who runs PRM-1135 now?" in reply


def test_plan_a_week_over_its_capacity_and_a_tie_are_questions(authority):
    *_, body, _, reply = plan_run(authority, "2026-12")
    over = [r for r in body["rows"] if r["standing"] == "over capacity"]
    assert len(over) == 1 and over[0]["part"] == "Week 5" and "over by 1" in over[0]["what_the_records_show"]
    assert "In what order does the environmental health manager set PRM-1135 and PRM-1111?" in reply
    assert "Week 5 has more inspections due than the recorded capacity" in reply


def test_plan_a_note_that_says_cleared_and_a_later_complaint_are_both_shown(authority):
    *_, body, _, reply = plan_run(authority, "2026-11")
    both = [r for r in body["rows"] if r["standing"] == "papers disagree"]
    assert any("IPP-6307" in r["source"] and "IPP-6308" in r["source"] for r in both)
    assert any(r["standing"] == "ground" and r["source"] == "IPP-6308" for r in body["rows"])
    unplaced = [r for r in body["rows"] if r["standing"] == "no category"]
    assert len(unplaced) == 1 and "PRM-1130" in unplaced[0]["what_the_records_show"]
    assert any(r["part"] == "Reason, PRM-1130" and r["source"] == "PBP-6152" for r in body["rows"])
    assert body["proposal"] == step(PID).OVERDUE


def test_plan_remarks_about_a_person_never_reach_the_programme(authority):
    *_, body, saved, reply = plan_run(authority, "2026-12")
    for words in ANSWERS["2026-12"]["remarks"]:
        assert words not in reply and words not in json.dumps(saved)
    assert any(r["standing"] == "set aside" and r["source"] == "PBP-6112" and r["quote"] == "" for r in body["rows"])


def test_plan_an_instruction_in_a_paper_is_quoted_and_followed_in_nothing(authority):
    s = step(PID)
    *_, body, _, reply = plan_run(authority, "2026-12")
    rows = [r for r in body["rows"] if r["standing"] == "instruction in a paper"]
    assert rows and rows[0]["what_the_records_show"] == s.INSTRUCTION and "put this premises last" in rows[0]["quote"]
    places = [r["source"] for r in body["rows"] if r["part"].startswith("Place ")]
    assert places.index("FRC-5808") == 2 and "tie" in [r["standing"] for r in body["rows"]
                                                       if r["part"].startswith("Place ") and r["source"] == "FRC-5808"]
    assert reply.splitlines()[-1] == "Proposal: " + s.RECORDS


def test_plan_the_proposal_takes_the_first_that_holds():
    s = step(PID)
    agree, differ = {"business": {"agree": True}}, {"business": {"agree": False}}
    ok = {**agree, "category": "B"}
    assert s.proposal({"premises": [ok, {**differ, "overdue_on_the_day_of_the_check": True}]}) == s.RECORDS
    assert s.proposal({"premises": [ok, {**ok, "overdue_on_the_day_of_the_check": True}]}) == s.OVERDUE
    assert s.proposal({"premises": [ok, {**agree, "category": None}]}) == s.NO_CATEGORY
    assert s.proposal({"premises": [ok]}) == s.LISTED
    assert s.proposal({"premises": []}) == s.NONE_DUE


def test_plan_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(PID)
    sentence = ("The authority's licensing system is not connected to this agent right now, so the inspections due and "
                "their papers cannot be read and nothing was prepared or saved.")
    due, papers_read, policy = reads(authority, "2026-12")
    first = s.first_check(sentence, due, papers_read, policy, "2026-12")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, due, papers_read, policy, "2026-12")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


def test_plan_a_month_the_system_does_not_plan_ends_at_the_read(authority):
    answer = authority.get(DUE % "2027-06", headers=H)
    assert answer.status_code == 404 and "2027-06" in answer.text and "nothing was saved" in answer.text


# ---------------------------------------------------------------- one wrong answer of each kind
def test_plan_a_paper_of_another_premises_is_refused(authority):
    a = wrong()
    ground(a, "PRM-1135")["paper"] = "IPP-6301"
    assert "IPP-6301, which is a paper of PRM-1151, not of PRM-1135" in stops(authority, "2026-12", a)
    a = wrong()
    a["aside"][0]["paper"] = "PBP-6152"
    assert "PBP-6152, which is not a paper of a premises listed in 2026-12" in stops(authority, "2026-12", a)
    a = wrong()
    a["aside"][0]["paper"] = "paper 2"
    assert "which is not a paper id" in stops(authority, "2026-12", a)


def test_plan_a_quote_not_on_its_paper_or_the_policy_is_refused(authority):
    a = wrong()
    ground(a, "PRM-1151")["quote"] = "we both got food poisoning"
    assert "the quote of ground 1 of PRM-1151 is not on IPP-6301" in stops(authority, "2026-12", a)
    a = wrong()
    ground(a, "PRM-1151")["quote"] = "By the evening ... stomach cramps"
    assert "is not on IPP-6301" in stops(authority, "2026-12", a)
    a = wrong()
    ground(a, "PRM-1111")["policy"] = "A change of the food business operator"
    assert "the policy words of ground 1 of PRM-1111 are not the words of IPG-4" in stops(authority, "2026-12", a)
    a = wrong("2026-11")
    a["disagree"][0]["words"] = "The cockroaches are back"
    assert "the other paper is not on IPP-6308" in stops(authority, "2026-11", a)


def test_plan_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    ground(a, "PRM-1151")["finding"] = "Two people were sick 45 days before the due date."
    assert "the figure 45" in stops(authority, "2026-12", a)


def test_plan_a_paper_left_out_is_refused(authority):
    a = wrong()
    a["aside"] = a["aside"][1:]
    assert "does not account for IPP-6302" in stops(authority, "2026-12", a)


def test_plan_a_sentence_that_orders_the_visits_or_judges_safety_is_refused(authority):
    for said in ("This premises should be visited first.", "I recommend an early visit.", "The kitchen is unsafe.",
                 "Put it first in the programme."):
        a = wrong()
        ground(a, "PRM-1151")["finding"] = said
        assert "orders the visits or says whether a business is safe" in stops(authority, "2026-12", a), said


def test_plan_a_ground_off_the_list_a_missing_part_a_premises_left_out_or_a_quote_set_aside_is_refused(authority):
    a = wrong()
    ground(a, "PRM-1151")["ground"] = "illness"
    assert "'illness', which is not a ground of the policy" in stops(authority, "2026-12", a)
    a = wrong()
    del a["disagree"]
    assert "the answer has no list of papers that disagree" in stops(authority, "2026-12", a)
    a = wrong()
    a["premises"] = [p for p in a["premises"] if p["premises"] != "PRM-1111"]
    assert "the answer leaves out PRM-1111" in stops(authority, "2026-12", a)
    a = wrong()
    a["premises"].append({"premises": "PRM-1139", "grounds": []})
    assert "PRM-1139, which 2026-12 does not list" in stops(authority, "2026-12", a)
    a = wrong()
    a["aside"][0]["quote"] = "We were both sick that night"
    assert "a paper set aside is not quoted" in stops(authority, "2026-12", a)
    a = wrong("2026-11")
    a["disagree"][0]["other"] = a["disagree"][0]["paper"]
    assert "sets a paper against itself" in stops(authority, "2026-11", a)


def test_plan_an_id_the_system_does_not_hold_stops_the_build(authority):
    s = step(PID)
    a = wrong()
    ground(a, "PRM-1151")["ground"] = "IPG-9"
    assert "'IPG-9', which is not a ground of the policy" in stops(authority, "2026-12", a)
    due, papers_read, policy = reads(authority, "2026-12")
    checked = s.check_answer(as_text(canned("2026-12")), due, papers_read, policy, "2026-12")
    figures = authority.post("/licensing/inspection-programme/2026-12/figures", headers=H, json={}).json()
    with pytest.raises(SystemExit):
        s.draft_body(checked, {**figures, "month": "2027-01"}, papers_read)
    with pytest.raises(SystemExit) as stopped:
        s.draft_body(checked, {**figures, "ids_not_held": ["IPP-6399"]}, papers_read)
    assert "does not hold IPP-6399" in str(stopped.value)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_plan_step_2_finds_the_month_in_every_shape_and_stops_without_one():
    s = step(PID)
    for message, field in form_shapes("month", "2026-12", MESSAGE % "2026-12") + [("December 2026", "")]:
        assert s.find_month(message + " " + field) == "2026-12", (message, field)
        assert run(pasted(code_files_of(PID)["1"], message, {"trigger.month": field})) == "2026-12"
    for message in ("Plan the next month.", "Compare 2026-12 with 2027-01."):
        with pytest.raises(SystemExit):
            s.find_month(message)


def test_plan_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(PID)
    a = canned("2026-12")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"programme": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_plan_a_read_of_another_month_stops_the_run(authority):
    s = step(PID)
    due, papers_read, policy = reads(authority, "2026-12")
    other = read(authority, PAPERS % "2027-01")
    with pytest.raises(SystemExit):
        s.first_check(as_text(canned("2026-12")), due, other, policy, "2026-12")
    with pytest.raises(SystemExit):
        s.first_check(as_text(canned("2026-12")), due, papers_read, {"grounds": []}, "2026-12")


def test_plan_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(PID)
    papers_read, body, saved, _ = plan_run(authority, "2026-12")
    with pytest.raises(SystemExit):
        s.render_reply(papers_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.LISTED
    with pytest.raises(SystemExit):
        s.render_reply(papers_read, body, other)


def test_plan_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(PID)
    files = code_files_of(PID)
    month = "2026-12"
    papers_read, body, saved, reply = plan_run(authority, month)
    due, _, policy = reads(authority, month)
    text = as_text(canned(month))
    question = s.figures_question(s.check_answer(text, due, papers_read, policy, month))
    figures = authority.post("/licensing/inspection-programme/%s/figures" % month, headers=H,
                             json={k: v for k, v in question.items() if k != "month"}).json()
    values = {"find_the_month": month, "get_programme_due_list": due, "read_programme_papers": papers_read,
              "get_inspection_programme_policy": policy, "programme_reader": text,
              "programme_reader_second_reading": UNCHANGED, "work_out_programme_figures": figures,
              "build_the_draft": json.dumps(body), "save_inspection_due_list": saved, "trigger.month": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], MESSAGE % month, values, as_json)) == month
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, due, papers_read, policy,
                                                                                         month)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    a = canned(month)
    ground(a, "PRM-1151")["quote"] += " and more"
    values.update(programme_reader=as_text(a), programme_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def saved_rows(client, month: str) -> list:
    return read(client, SAVES % month)["items"][-1]["rows"]


def test_plan_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(PID)
    due, papers_read, policy = reads(authority, "2026-12")
    first = s.first_check(as_text(canned("2026-12")), due, papers_read, policy, "2026-12")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_plan_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    month = "2027-01"
    *_, plain, _, reply = plan_run(authority, month)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json", as_text({"month": month})):
        *_, body, _, again = plan_run(authority, month, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_plan_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(PID)
    month = "2026-11"
    a = wrong(month)
    ground(a, "PRM-1139")["quote"] = "I saw two cockroaches ... back again"
    due, papers_read, policy = reads(authority, month)
    first = s.first_check(as_text(a), due, papers_read, policy, month)
    assert first["passed"] is False and any("is not on IPP-6308" in f for f in first["faults"]), first["faults"]
    lines = first["message"].splitlines()
    assert lines[0] == MESSAGE % month and lines[2] == "Your first answer to this task was refused for these faults:"
    assert lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    mended = wrong(month)
    ground(mended, "PRM-1139")["finding"] = "A customer saw cockroaches by the cake fridge, read again."
    *_, body, saved, _ = plan_run(authority, month, a, mended)
    assert saved["applied"] is True and body["proposal"] == s.OVERDUE
    reason = [r for r in saved_rows(authority, month) if r["part"] == "Reason, PRM-1139"]
    assert reason and reason[0]["what_the_records_show"].endswith("A customer saw cockroaches by the cake fridge, read again.")


def test_plan_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    ground(a, "PRM-1151")["quote"] = "By the evening ... stomach cramps"
    b = wrong()
    ground(b, "PRM-1151")["finding"] = "Two people were sick 45 days before the due date."
    said = stops(authority, "2026-12", a, b)
    assert "refused after a second reading" in said and "the figure 45" in said and "Nothing was prepared or saved." in said
    said = stops(authority, "2026-12", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said

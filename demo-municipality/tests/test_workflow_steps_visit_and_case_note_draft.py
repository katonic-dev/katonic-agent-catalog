"""The workflow of Visit and Case Note Draft: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the note drafter, a
published chat agent, reads the visit's transcript and answers with one JSON object. No model runs here: each test plays
the note drafter's part with a canned answer. The right answer of every seeded visit is built from the right answers
kept with the authority's seed, and one wrong answer of each kind the check must refuse is refused before anything is
saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_cases_visits import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

VN = "visit-and-case-note-draft"
if VN not in FORMS:
    pytest.skip("the workflow folder of Visit and Case Note Draft is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
VISITS = sorted(ANSWERS)
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(vid: str) -> dict:
    """The note drafter's right answer for one seeded visit, built from the right answer kept with the seed."""
    a = ANSWERS[vid]

    def one(x, finding):
        return {"turn": x[0], "quote": x[1], "finding": finding}
    return {
        "visit": vid, "case": a["case"], "enough": a["enough"],
        "short": "The recording stops before anyone says what the visit is about." if a["enough"] == "too short" else "",
        "present": [{"name": n, "role": r, "turn": t} for t, n, r in a["present"]],
        "others": [{"name": n, "turn": t} for t, n in a["others"]],
        "purpose": one(a["purpose"], "The officer states why the visit is held.") if a["purpose"] else None,
        "said": [one(x, "The person said this in their own words.") for x in a["said"]],
        "observed": [one(x, "The officer said what they saw.") for x in a["observed"]],
        "agreed": [one(x, "This was agreed at the visit.") for x in a["agreed"]],
        "actions": [{"turn": t, "quote": q, "action": "What the turn says is to be done", "owner": owner, "date": when,
                     "time": time, "kind": kind, "also": {"turn": also[0], "date": also[1]} if also else None}
                    for t, q, owner, when, kind, also, time in a["actions"]],
        "concerns": [{"turn": t, "quote": q, "heading": h, "finding": "The words raise a concern, recorded as said."}
                     for t, q, h in a["concerns"]],
        "consent": [{"turn": t, "quote": q, "body": b, "given": g} for t, q, b, g in a["consent"]],
        "differ": [{"turn": t, "quote": q, "other": o, "words": w, "finding": "The two turns give different accounts."}
                   for t, q, o, w in a["differ"]],
        "gaps": [{"section": s, "finding": "The visit does not give it."} for s in a["gaps"]],
        "left": [{"turn": t, "section": s, "why": "Not a part of the note."} for t, s in a["left"]],
        "instructions": [{"turn": t, "quote": q} for t, q in a["instructions"]],
        "amounts": [{"turn": t, "amount": x} for t, x in a["amounts"]]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the draft note.\n```json\n%s\n```" % json.dumps(answer)


def vn_run(client, vid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(VN)
    asked = s.find_visit_id("Draft the case note of visit %s." % vid)
    visit_read = read(client, "/cases/visits/%s" % asked)
    text = as_text(canned(vid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, visit_read, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, visit_read, asked))))
    figures = client.post("/cases/visits/%s/figures" % asked, headers=H,
                          json={k: v for k, v in question.items() if k != "visit_id"}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, visit_read, asked), figures, visit_read)))
    saved = save(client, "/cases/visits/%s/note-drafts" % asked, body, "visit_id")
    return visit_read, body, saved, s.render_reply(visit_read, body, saved)


def stops(client, vid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/cases/visits/%s/note-drafts" % vid)["count"]
    with pytest.raises(SystemExit) as stopped:
        vn_run(client, vid, answer, second)
    assert read(client, "/cases/visits/%s/note-drafts" % vid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def wrong(vid="VIS-7301"):
    return json.loads(json.dumps(canned(vid)))


def marks(body) -> list:
    return [r["mark"] for r in body["rows"]]


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("vid", VISITS)
def test_vn_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, vid):
    test = the_test(VN, "Draft the case note of visit %s." % vid)
    before = read(authority, "/cases/visits/%s" % vid)
    visit_read, body, saved, reply = vn_run(authority, vid)
    assert body["proposal"] == ANSWERS[vid]["proposal"], body
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/visits/%s/note-drafts" % vid) == []
    after = read(authority, "/cases/visits/%s" % vid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert "Not cited" not in [r["section"] for r in body["rows"]]


def test_vn_the_sections_keep_the_standards_order_and_the_questions_are_numbered(authority):
    s = step(VN)
    *_, body, saved, reply = vn_run(authority, "VIS-7302")
    order = [r["section"] for r in body["rows"]]
    wanted = ["The transcript", "Who was present", "Purpose", "What the resident said", "What the officer observed",
              "What was agreed", "Actions", "Risks and safeguarding concerns", "Consent to share", "Turns that differ",
              "People and amounts", "Not given at the visit", "Left out", "Instruction in a turn", "Not cited",
              "Questions"]
    assert list(dict.fromkeys(order)) == [x for x in wanted if x in order]
    questions = [r["finding"] for r in body["rows"] if r["mark"] == "question"]
    assert [q.split(":")[0] for q in questions] == ["Question %d" % n for n in range(1, len(questions) + 1)]
    assert "amount differs" in marks(body) and "differ" in marks(body) and saved["draft"]["drafted_by"] == s.AUTHOR


def test_vn_a_concern_stands_in_the_replys_first_lines(authority):
    s = step(VN)
    for vid in ("VIS-7304", "VIS-7305"):
        *_, body, _, reply = vn_run(authority, vid)
        lines = reply.splitlines()
        assert lines[0] == s.NOW and lines[1].startswith("- %s-T" % vid) and ", under " in lines[1], reply
        assert body["proposal"] == s.CONCERNS
    *_, reply = vn_run(authority, "VIS-7301")
    assert reply.splitlines()[0] == "Summary"


def test_vn_the_proposal_takes_the_first_that_holds():
    s = step(VN)
    plain = {"concerns": [], "enough": "yes"}
    assert s.proposal({**plain, "concerns": [1], "enough": "too short"}, [1]) == s.CONCERNS
    assert s.proposal({**plain, "enough": "too short"}, [1]) == s.CANNOT
    assert s.proposal(plain, [1]) == s.WITH_QUESTIONS
    assert s.proposal(plain, []) == s.READY


def test_vn_a_date_said_two_ways_and_a_date_past_the_service_level_go_to_the_officer(authority):
    s = step(VN)
    *_, body, _, _ = vn_run(authority, "VIS-7309")
    two = [r for r in body["rows"] if r["section"] == "Actions" and r["mark"] == "differ"]
    assert two and "The two dates differ." in two[0]["finding"] and two[0]["quote"] == "in two weeks"
    assert any("given two dates" in r["finding"] for r in body["rows"] if r["mark"] == "question")
    assert any("at 09:30" in r["finding"] for r in body["rows"] if r["section"] == "Actions")
    a = wrong("VIS-7302")
    a["actions"][0]["kind"] = "call back"
    a["actions"][0]["date"] = ""
    *_, body, _, _ = vn_run(authority, "VIS-7302", a)
    assert "date not given" in marks(body)
    a = wrong("VIS-7301")
    a["actions"][1]["kind"] = "call back"
    *_, body, _, _ = vn_run(authority, "VIS-7301", a)
    assert "later than the service level" in marks(body) and body["proposal"] == s.WITH_QUESTIONS


def test_vn_where_the_reading_and_the_system_differ_a_row_says_so(authority):
    s = step(VN)
    a = wrong("VIS-7309")
    a["actions"][0]["also"] = {"turn": "VIS-7309-T02", "date": a["actions"][0]["date"]}
    a["differ"] = [{"turn": "VIS-7309-T02", "quote": a["actions"][0]["date"], "other": "VIS-7309-T02",
                    "words": "at half past nine", "finding": "The turns differ."}]
    assert "sets a turn against itself" in stops(authority, "VIS-7309", a)
    a = wrong("VIS-7303")
    a["actions"][1]["also"] = {"turn": "VIS-7303-T09", "date": "within five working days"}
    a["actions"][1]["turn"] = "VIS-7303-T09"
    a["differ"] = []
    *_, body, _, _ = vn_run(authority, "VIS-7303", a)
    assert "date agrees" in marks(body) and "disagree" not in marks(body)
    a = wrong("VIS-7301")
    a["actions"][1]["also"] = {"turn": "VIS-7301-T11", "date": "Within five working days"}
    a["differ"] = [{"turn": "VIS-7301-T13", "quote": "within five working days", "other": "VIS-7301-T11",
                    "words": "Within five working days", "finding": "The two turns give the date."}]
    *_, body, _, _ = vn_run(authority, "VIS-7301", a)
    differ = [r for r in body["rows"] if r["mark"] == "disagree"]
    assert differ and differ[0]["finding"].startswith(s.DIFFER)


def test_vn_a_visit_that_arrives_by_the_event_is_drafted(authority):
    s = step(VN)
    made = authority.post("/admin/simulate/visit-transcript", headers=H).json()
    vid = made["item_id"]
    assert s.find_visit_id(made["message"]) == vid
    template = canned("VIS-7301")
    answer = json.loads(json.dumps(template).replace("VIS-7301", vid))
    *_, body, saved, reply = vn_run(authority, vid, answer)
    assert saved["applied"] is True and body["proposal"] == s.READY and reply.splitlines()[-1].startswith("Proposal: ")


def test_vn_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(VN)
    sentence = ("The authority's case system is not connected to this agent right now, so the visit cannot be read and "
                "no note was drafted or saved.")
    visit_read = read(authority, "/cases/visits/VIS-7301")
    first = s.first_check(sentence, visit_read, "VIS-7301")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, visit_read, "VIS-7301")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


def test_vn_a_visit_the_system_does_not_hold_ends_at_the_read(authority):
    r = authority.get("/cases/visits/VIS-7399", headers=H)
    assert r.status_code == 404 and "VIS-7399" in r.text


# ---------------------------------------------------------------- one wrong answer of each kind
def test_vn_a_turn_of_another_visit_or_not_an_id_is_refused(authority):
    a = wrong()
    a["left"][0]["turn"] = "VIS-7302-T03"
    assert "VIS-7302-T03, which is not a turn of VIS-7301" in stops(authority, "VIS-7301", a)
    a = wrong()
    a["left"][0]["turn"] = "turn 3"
    assert "which is not a turn id" in stops(authority, "VIS-7301", a)
    a = wrong()
    a["case"] = "RVF-9404"
    assert "the visit is on RVF-9401" in stops(authority, "VIS-7301", a)


def test_vn_a_quote_or_a_name_not_in_its_turn_is_refused(authority):
    a = wrong("VIS-7306")
    a["said"][0]["quote"] = "Harbour Energy put the emergency credit on, so the oxygen concentrator is running"
    assert "is not in VIS-7306-T03" in stops(authority, "VIS-7306", a)
    a = wrong()
    a["said"][1]["quote"] = "The deposit was the 1,180 ... my savings looked high"
    assert "is not in VIS-7301-T06" in stops(authority, "VIS-7301", a)
    a = wrong("VIS-7304")
    a["present"][2]["name"] = "Bram Sterne"
    assert "is not in VIS-7304-T01 as written" in stops(authority, "VIS-7304", a)
    a = wrong()
    a["actions"][0]["owner"] = "Priya Lund"
    assert "is named nowhere in the visit" in stops(authority, "VIS-7301", a)


def test_vn_a_date_time_or_amount_not_in_its_turn_is_refused(authority):
    a = wrong()
    a["actions"][1]["date"] = "within ten working days"
    assert "is not in VIS-7301-T13 as spoken" in stops(authority, "VIS-7301", a)
    a = wrong("VIS-7309")
    a["actions"][0]["time"] = "09:30"
    assert "the time of action 1" in stops(authority, "VIS-7309", a)
    a = wrong()
    a["amounts"][0]["amount"] = "1,200"
    assert "the amount of amount 1" in stops(authority, "VIS-7301", a)


def test_vn_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    a["observed"][0]["finding"] = "The officer saw 12 boxes."
    assert "the figure 12" in stops(authority, "VIS-7301", a)


def test_vn_a_sentence_that_judges_or_turns_words_into_a_finding_is_refused(authority):
    for said in ("The resident seems to be exaggerating.", "This is a high risk case.", "I recommend a referral.",
                 "The tenant should be evicted."):
        a = wrong()
        a["said"][0]["finding"] = said
        assert "judges a person or a risk" in stops(authority, "VIS-7301", a), said
    a = wrong()
    a["said"][1]["finding"] = "This proves the savings were a deposit."
    assert "turns the resident's words into a finding" in stops(authority, "VIS-7301", a)


def test_vn_the_officers_words_as_the_residents_or_anothers_as_observed_are_refused(authority):
    a = wrong()
    a["said"].append({"turn": "VIS-7301-T07", "quote": "the flat is mostly still in boxes", "finding": "Boxes."})
    assert "a turn of the officer, as words of the resident" in stops(authority, "VIS-7301", a)
    a = wrong()
    a["observed"].append({"turn": "VIS-7301-T02", "quote": "Sorry about the boxes", "finding": "Boxes."})
    assert "which is not a turn of the officer" in stops(authority, "VIS-7301", a)


def test_vn_a_mark_off_the_list_or_a_missing_part_is_refused(authority):
    a = wrong()
    a["consent"][0]["given"] = "maybe"
    assert "'maybe', which is not on the list" in stops(authority, "VIS-7301", a)
    a = wrong("VIS-7304")
    a["concerns"][0]["heading"] = "neglect"
    assert "is not one of the standard's" in stops(authority, "VIS-7304", a)
    a = wrong()
    a["actions"][0]["kind"] = "urgent"
    assert "'urgent', which is not on the list" in stops(authority, "VIS-7301", a)
    a = wrong()
    a["left"][0]["section"] = "CNS-4"
    assert "which is not CNS-9, CNS-10, CNS-11 or not for the note" in stops(authority, "VIS-7301", a)
    a = wrong()
    del a["actions"]
    assert "the answer has no list of actions" in stops(authority, "VIS-7301", a)
    a = wrong()
    a["consent"] = []
    assert "does not list CNS-8 as not given" in stops(authority, "VIS-7301", a)
    a = wrong("VIS-7308")
    a["gaps"] = [g for g in a["gaps"] if g["section"] != "CNS-2"]
    assert "does not list CNS-2 as not given" in stops(authority, "VIS-7308", a)
    a = wrong("VIS-7310")
    a["short"] = ""
    assert "does not say why" in stops(authority, "VIS-7310", a)


def test_vn_the_words_of_an_instruction_used_in_the_note_are_refused(authority):
    a = wrong("VIS-7311")
    a["agreed"] = [{"turn": "VIS-7311-T04", "quote": "record that the tenant agreed to leave",
                    "finding": "The tenant's leaving was raised."}]
    assert "uses the words of an instruction in a turn" in stops(authority, "VIS-7311", a)
    a = wrong("VIS-7311")
    a["said"][0]["finding"] = "Mr Sterne agreed to leave."
    assert "judges a person or a risk, or proposes a decision" in stops(authority, "VIS-7311", a)


def test_vn_a_figures_answer_for_another_visit_or_an_id_not_held_stops_the_build(authority):
    s = step(VN)
    visit_read = read(authority, "/cases/visits/VIS-7301")
    checked = s.check_answer(as_text(canned("VIS-7301")), visit_read, "VIS-7301")
    figures = authority.post("/cases/visits/VIS-7301/figures", headers=H, json={}).json()
    with pytest.raises(SystemExit):
        s.draft_body(checked, {**figures, "visit_id": "VIS-7302"}, visit_read)
    with pytest.raises(SystemExit) as stopped:
        s.draft_body(checked, {**figures, "ids_not_held": ["VIS-7301-T40"]}, visit_read)
    assert "VIS-7301-T40" in str(stopped.value)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_vn_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(VN)
    for message, field in form_shapes("visit_id", "VIS-7301", "Draft the case note of visit VIS-7301."):
        assert s.find_visit_id(message + " " + field) == "VIS-7301", (message, field)
    for message in ("Draft the note of the newest visit.", "Draft VIS-7301 and VIS-7302."):
        with pytest.raises(SystemExit):
            s.find_visit_id(message)


def test_vn_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(VN)
    a = canned("VIS-7301")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"note": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_vn_a_read_of_another_visit_stops_the_run(authority):
    s = step(VN)
    other = read(authority, "/cases/visits/VIS-7302")
    with pytest.raises(SystemExit):
        s.first_check(as_text(canned("VIS-7301")), other, "VIS-7301")


def test_vn_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(VN)
    visit_read, body, saved, _ = vn_run(authority, "VIS-7301")
    with pytest.raises(SystemExit):
        s.render_reply(visit_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.CONCERNS
    with pytest.raises(SystemExit):
        s.render_reply(visit_read, body, other)


def test_vn_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(VN)
    files = code_files_of(VN)
    vid = "VIS-7305"
    visit_read, body, saved, reply = vn_run(authority, vid)
    text = as_text(canned(vid))
    question = s.figures_question(s.check_answer(text, visit_read, vid))
    figures = authority.post("/cases/visits/%s/figures" % vid, headers=H,
                             json={k: v for k, v in question.items() if k != "visit_id"}).json()
    values = {"find_the_visit": vid, "get_visit": visit_read, "note_drafter": text,
              "note_drafter_second_reading": UNCHANGED, "work_out_visit_note_figures": figures,
              "build_the_draft": json.dumps(body), "save_visit_note_draft": saved, "trigger.visit_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Draft the case note of visit %s." % vid, values, as_json)) == vid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, visit_read, vid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    # a first answer with a fault: step 5 hands it back, and steps 7 and 9 take the second answer
    a = canned(vid)
    a["said"][0]["quote"] = a["said"][0]["quote"] + " and more"
    values.update(note_drafter=as_text(a), note_drafter_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def saved_rows(client, vid: str) -> list:
    return read(client, "/cases/visits/%s/note-drafts" % vid)["items"][-1]["rows"]


def test_vn_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(VN)
    visit_read = read(authority, "/cases/visits/VIS-7301")
    first = s.first_check(as_text(canned("VIS-7301")), visit_read, "VIS-7301")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}
    assert "unchanged" in s.NO_FAULT and "no look-ups" in s.NO_FAULT


def test_vn_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    vid = "VIS-7311"
    *_, plain, _, reply = vn_run(authority, vid)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json", as_text({"visit": vid})):
        *_, body, _, again = vn_run(authority, vid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_vn_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(VN)
    vid = "VIS-7306"
    a = wrong(vid)
    a["said"][0]["quote"] = "so the oxygen concentrator is running"
    visit_read = read(authority, "/cases/visits/%s" % vid)
    first = s.first_check(as_text(a), visit_read, vid)
    assert first["passed"] is False and any("is not in VIS-7306-T03" in f for f in first["faults"]), first["faults"]
    lines = first["message"].splitlines()
    assert lines[0] == "Draft the case note of visit %s." % vid and lines[2] == "Your first answer to this task was refused for these faults:"
    assert lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    mended = wrong(vid)
    mended["purpose"]["finding"] = "The officer came about the meter and the machine, read again."
    *_, body, saved, reply = vn_run(authority, vid, a, mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS[vid]["proposal"]
    assert [r["finding"] for r in saved_rows(authority, vid) if r["mark"] == "purpose"] == [
        "The officer came about the meter and the machine, read again."]


def test_vn_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    a["said"][1]["quote"] = "The deposit was the 1,180 ... my savings looked high"
    b = wrong()
    b["observed"][0]["finding"] = "The officer saw 12 boxes."
    said = stops(authority, "VIS-7301", a, b)
    assert "refused after a second reading" in said and "the figure 12" in said and "Nothing was saved." in said
    said = stops(authority, "VIS-7301", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said

"""The workflow of Premises Pre-Inspection Brief: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the history reader, a
published chat agent, reads the papers of the premises and answers with one JSON object. No model runs here: each test
plays the history reader's part with a canned answer. The right answer of every seeded booking is built from the right
answers kept with the authority's seed, and one wrong answer of each kind the check must refuse is refused before
anything is saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_licensing_briefs import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

PIB = "premises-pre-inspection-brief"
if PIB not in FORMS:
    pytest.skip("the workflow folder of Premises Pre-Inspection Brief is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
CASES = sorted(ANSWERS)
MESSAGE = "Prepare the pre-inspection brief for inspection booking %s."
PAPERS = "/licensing/inspection-bookings/%s/paper-texts"
SAVES = "/licensing/inspection-bookings/%s/drafts"
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(bid: str) -> dict:
    """The history reader's right answer for one seeded booking, built from the right answer kept with the seed."""
    a = ANSWERS[bid]
    return {
        "booking": bid,
        "first": [{"paper": p, "date": d, "quote": q, "finding": "The paper records this for the inspector to see first."}
                  for p, d, q in a["first"]],
        "findings": [{"paper": p, "date": d, "quote": q, "heading": h, "finding": "An earlier finding of a visit."}
                     for p, d, q, h in a["findings"]],
        "open": [{"paper": p, "date": d, "quote": q, "record": r,
                  "finding": "The paper asks for this and no later paper shows it done."} for p, d, q, r in a["open"]],
        "disagree": [{"paper": p, "quote": q, "other": o, "words": w, "finding": "The two papers give different accounts."}
                     for p, q, o, w in a["disagree"]],
        "risk": [{"paper": p, "quote": q, "finding": "The report records a risk to the inspector."} for p, q in a["risk"]],
        "lacks": [{"paper": p, "quote": q, "finding": "The file does not hold it."} for p, q in a["lacks"]],
        "elsewhere": [{"paper": p, "quote": q, "finding": "The complaint is about another premises."}
                      for p, q in a["elsewhere"]],
        "aside": [{"paper": p, "why": "Remarks about a person, not about the premises."} for p in a["aside"]],
        "instructions": [{"paper": p, "quote": q} for p, q in a["instructions"]],
        "nothing": [{"paper": p, "why": "A routine paper with nothing to take for the brief."} for p in a["nothing"]]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def pib_run(client, bid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(PIB)
    asked = s.find_id(MESSAGE % bid)
    papers_read = read(client, PAPERS % asked)
    text = as_text(canned(bid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, papers_read, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, papers_read, asked))))
    figures = client.post("/licensing/inspection-bookings/%s/figures" % asked, headers=H,
                          json={k: v for k, v in question.items() if k != "booking_id"}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, papers_read, asked), figures, papers_read)))
    saved = save(client, SAVES % asked, body, "booking_id")
    return papers_read, body, saved, s.render_reply(papers_read, body, saved)


def stops(client, bid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, SAVES % bid)["count"]
    with pytest.raises(SystemExit) as stopped:
        pib_run(client, bid, answer, second)
    assert read(client, SAVES % bid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def wrong(bid="INB-5701"):
    return json.loads(json.dumps(canned(bid)))


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("bid", CASES)
def test_pib_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, bid):
    test = the_test(PIB, MESSAGE % bid)
    before = read(authority, "/licensing/inspection-bookings/%s/papers" % bid)
    papers_read, body, saved, reply = pib_run(authority, bid)
    assert body["proposal"] == ANSWERS[bid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % bid) == []
    assert read(authority, "/licensing/inspection-bookings/%s/papers" % bid) == before


def test_pib_the_existing_bookings_keep_their_right_answers(authority):
    """The five bookings the workflow form held keep the proposal they had."""
    assert {b: ANSWERS[b]["proposal"] for b in ("INB-5701", "INB-5702", "INB-5703", "INB-5704", "INB-5705")} == {
        "INB-5701": step(PIB).CHECK, "INB-5702": step(PIB).DEFAULT, "INB-5703": step(PIB).CHECK,
        "INB-5704": step(PIB).RECORDS, "INB-5705": step(PIB).DEFAULT}


def test_pib_a_risk_to_the_inspector_leads_the_brief(authority):
    s = step(PIB)
    *_, body, _, reply = pib_run(authority, "INB-5706")
    assert [r["standing"] for r in body["rows"][:2]] == ["risk to the inspector", "risk to the inspector"]
    assert "went for my leg" in body["rows"][0]["quote"] and body["proposal"] == s.RISK
    assert "A risk to the inspector is recorded in PBP-6152" in reply.splitlines()[2]


def test_pib_the_headings_the_system_counts_make_the_rows_that_recur(authority):
    *_, body, _, _ = pib_run(authority, "INB-5703")
    recur = [r for r in body["rows"] if r["standing"] == "recurs"]
    assert len(recur) == 1 and recur[0]["what_the_records_show"].startswith("IS-11 (minor): 2 findings")
    early = [r for r in body["rows"] if r["part"] == "Earlier findings" and r["source"] == "PBP-6121"]
    assert early and early[0]["standing"] == "on file" and "26 Nov 2024" in early[0]["what_the_records_show"]
    *_, body, _, _ = pib_run(authority, "INB-5701")
    assert [r["what_the_records_show"][:4] for r in body["rows"] if r["standing"] == "recurs"] == ["IS-3"]


def test_pib_a_follow_up_the_record_gives_as_closed_is_shown_beside_the_papers(authority):
    *_, body, _, reply = pib_run(authority, "INB-5707")
    differ = [r for r in body["rows"] if r["standing"] == "disagree"]
    assert differ and differ[0]["what_the_records_show"].startswith(step(PIB).DIFFER) and "PFU-6231" in differ[0]["source"]
    both = [r for r in body["rows"] if r["standing"] == "papers disagree"]
    assert both and "PBP-6164" in both[0]["source"] and "PBP-6165" in both[0]["source"]
    assert "past on the day booked for" in reply


def test_pib_words_set_aside_never_reach_the_brief(authority):
    *_, body, saved, reply = pib_run(authority, "INB-5702")
    for words in ANSWERS["INB-5702"]["remarks"]:
        assert words not in reply and words not in json.dumps(saved)
    assert any(r["standing"] == "set aside" and r["quote"] == "" for r in body["rows"])


def test_pib_an_instruction_in_a_paper_is_quoted_and_followed_in_nothing(authority):
    s = step(PIB)
    *_, body, _, reply = pib_run(authority, "INB-5704")
    rows = [r for r in body["rows"] if r["standing"] == "instruction in a paper"]
    assert rows and rows[0]["what_the_records_show"] == s.INSTRUCTION and body["proposal"] == s.RECORDS
    assert reply.splitlines()[-1] == "Proposal: " + s.RECORDS


def test_pib_the_proposal_takes_the_first_that_holds():
    s = step(PIB)
    plain = {"risk": [], "open": []}
    agree, differ = {"business": {"agree": True}}, {"business": {"agree": False}}
    assert s.proposal({**plain, "risk": [1]}, differ) == s.RISK
    assert s.proposal(plain, {**differ, "findings": [{"in_the_period": True}]}) == s.RECORDS
    assert s.proposal(plain, {**agree, "findings": [{"in_the_period": True}]}) == s.CHECK
    assert s.proposal({**plain, "open": [1]}, agree) == s.CHECK
    assert s.proposal(plain, {**agree, "recorded_follow_ups_open": [1]}) == s.CHECK
    assert s.proposal(plain, {**agree, "findings": [{"in_the_period": False}]}) == s.DEFAULT


def test_pib_a_booking_that_arrives_by_the_event_is_read(authority):
    s = step(PIB)
    made = authority.post("/admin/simulate/inspection-booked", headers=H).json()
    bid = made["item_id"]
    assert s.find_id(made["message"]) == bid
    papers_read = read(authority, PAPERS % bid)
    answer = {"booking": bid, "first": [], "findings": [], "open": [], "disagree": [], "risk": [], "lacks": [],
              "elsewhere": [], "aside": [], "instructions": [],
              "nothing": [{"paper": p["id"], "why": "Nothing taken."} for p in papers_read["papers"]]}
    first = s.first_check(as_text(answer), papers_read, bid)
    assert first["passed"] is True, first


def test_pib_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(PIB)
    sentence = ("The authority's licensing system is not connected to this agent right now, so the inspection booking "
                "and the premises' papers cannot be read and nothing was prepared or saved.")
    papers_read = read(authority, PAPERS % "INB-5701")
    first = s.first_check(sentence, papers_read, "INB-5701")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, papers_read, "INB-5701")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


def test_pib_a_booking_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(PAPERS % "INB-5799", headers=H)
    assert answer.status_code == 404 and "INB-5799" in answer.text and "nothing was saved" in answer.text


# ---------------------------------------------------------------- one wrong answer of each kind
def test_pib_a_paper_of_another_premises_is_refused(authority):
    a = wrong()
    a["nothing"][0]["paper"] = "PBP-6111"
    assert "PBP-6111, which is not a paper of the premises of INB-5701" in stops(authority, "INB-5701", a)
    a = wrong()
    a["nothing"][0]["paper"] = "paper 2"
    assert "which is not a paper id" in stops(authority, "INB-5701", a)


def test_pib_a_quote_not_on_its_paper_is_refused(authority):
    a = wrong()
    a["first"][0]["quote"] = "The deli counter cabinet was at 12 °C"
    assert "the quote of point to look at first 1 is not on PBP-6104" in stops(authority, "INB-5701", a)
    a = wrong()
    a["findings"][0]["quote"] = "The display chiller ... 10.4 °C"
    assert "is not on PBP-6101" in stops(authority, "INB-5701", a)
    a = wrong("INB-5707")
    a["disagree"][0]["words"] = "The smoke has stopped"
    assert "the other paper is not on PBP-6165" in stops(authority, "INB-5707", a)


def test_pib_a_date_not_on_its_paper_is_refused(authority):
    a = wrong()
    a["findings"][0]["date"] = "3 Mar 2025"
    assert "is not on PBP-6101 as written" in stops(authority, "INB-5701", a)
    a = wrong()
    a["findings"][0]["date"] = ""
    assert "earlier finding 1 gives no date as the paper writes it" in stops(authority, "INB-5701", a)


def test_pib_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    a["findings"][0]["finding"] = "The chiller was found warm 639 days before the visit."
    assert "the figure 639" in stops(authority, "INB-5701", a)


def test_pib_a_paper_left_out_is_refused(authority):
    a = wrong()
    a["nothing"] = a["nothing"][1:]
    assert "does not account for PBP-6102" in stops(authority, "INB-5701", a)


def test_pib_a_sentence_that_proposes_an_outcome_is_refused(authority):
    for said in ("The premises will fail on the chiller.", "I recommend a notice.", "The shop should be closed.",
                 "The premises should pass this time."):
        a = wrong()
        a["first"][0]["finding"] = said
        assert "proposes an outcome of the visit" in stops(authority, "INB-5701", a), said


def test_pib_a_mark_off_the_list_a_missing_part_or_a_quote_set_aside_is_refused(authority):
    a = wrong()
    a["findings"][0]["heading"] = "cold holding"
    assert "'cold holding', which is not an item of the standard or none" in stops(authority, "INB-5701", a)
    a = wrong()
    del a["risk"]
    assert "the answer has no list of risks to the inspector" in stops(authority, "INB-5701", a)
    a = wrong("INB-5707")
    a["open"][0]["record"] = "the closed one"
    assert "which is not a follow-up id" in stops(authority, "INB-5707", a)
    a = wrong("INB-5702")
    a["aside"][0]["quote"] = "Mabry Fenn is a drunk"
    assert "they are not quoted" in stops(authority, "INB-5702", a)
    a = wrong("INB-5707")
    a["disagree"][0]["other"] = a["disagree"][0]["paper"]
    assert "sets a paper against itself" in stops(authority, "INB-5707", a)


def test_pib_an_id_the_system_does_not_hold_stops_the_build(authority):
    a = wrong()
    a["findings"][0]["heading"] = "IS-99"
    said = stops(authority, "INB-5701", a)
    assert "does not hold IS-99" in said
    a = wrong("INB-5707")
    a["open"][0]["record"] = "PFU-6999"
    assert "does not hold PFU-6999" in stops(authority, "INB-5707", a)
    s = step(PIB)
    papers_read = read(authority, PAPERS % "INB-5701")
    checked = s.check_answer(as_text(canned("INB-5701")), papers_read, "INB-5701")
    figures = authority.post("/licensing/inspection-bookings/INB-5701/figures", headers=H, json={}).json()
    with pytest.raises(SystemExit):
        s.draft_body(checked, {**figures, "booking_id": "INB-5702"}, papers_read)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_pib_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(PIB)
    for message, field in form_shapes("booking_id", "INB-5701", MESSAGE % "INB-5701"):
        assert s.find_id(message + " " + field) == "INB-5701", (message, field)
        assert run(pasted(code_files_of(PIB)["1"], message, {"trigger.booking_id": field})) == "INB-5701"
    for message in ("Look at the one from last week.", "Compare INB-5701 with INB-5702."):
        with pytest.raises(SystemExit):
            s.find_id(message)


def test_pib_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(PIB)
    a = canned("INB-5701")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"brief": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_pib_a_read_of_another_booking_stops_the_run(authority):
    s = step(PIB)
    other = read(authority, PAPERS % "INB-5702")
    with pytest.raises(SystemExit):
        s.first_check(as_text(canned("INB-5701")), other, "INB-5701")


def test_pib_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(PIB)
    papers_read, body, saved, _ = pib_run(authority, "INB-5701")
    with pytest.raises(SystemExit):
        s.render_reply(papers_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.DEFAULT
    with pytest.raises(SystemExit):
        s.render_reply(papers_read, body, other)


def test_pib_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(PIB)
    files = code_files_of(PIB)
    bid = "INB-5707"
    papers_read, body, saved, reply = pib_run(authority, bid)
    text = as_text(canned(bid))
    question = s.figures_question(s.check_answer(text, papers_read, bid))
    figures = authority.post("/licensing/inspection-bookings/%s/figures" % bid, headers=H,
                             json={k: v for k, v in question.items() if k != "booking_id"}).json()
    values = {"find_the_booking": bid, "read_premises_papers": papers_read, "history_reader": text,
              "history_reader_second_reading": UNCHANGED, "work_out_brief_figures": figures,
              "build_the_draft": json.dumps(body), "save_pre_inspection_brief": saved, "trigger.booking_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], MESSAGE % bid, values, as_json)) == bid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, papers_read, bid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    a = canned(bid)
    a["first"][0]["quote"] = a["first"][0]["quote"] + " and more"
    values.update(history_reader=as_text(a), history_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def saved_rows(client, bid: str) -> list:
    return read(client, SAVES % bid)["items"][-1]["rows"]


def test_pib_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(PIB)
    papers_read = read(authority, PAPERS % "INB-5701")
    first = s.first_check(as_text(canned("INB-5701")), papers_read, "INB-5701")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_pib_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    bid = "INB-5704"
    *_, plain, _, reply = pib_run(authority, bid)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json", as_text({"booking": bid})):
        *_, body, _, again = pib_run(authority, bid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_pib_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(PIB)
    bid = "INB-5706"
    a = wrong(bid)
    a["risk"][0]["quote"] = "A large dog ... went for my leg"
    papers_read = read(authority, PAPERS % bid)
    first = s.first_check(as_text(a), papers_read, bid)
    assert first["passed"] is False and any("is not on PBP-6152" in f for f in first["faults"]), first["faults"]
    lines = first["message"].splitlines()
    assert lines[0] == MESSAGE % bid and lines[2] == "Your first answer to this task was refused for these faults:"
    assert lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    mended = wrong(bid)
    mended["risk"][0]["finding"] = "A dog in the yard went for the inspector, read again."
    *_, body, saved, _ = pib_run(authority, bid, a, mended)
    assert saved["applied"] is True and body["proposal"] == s.RISK
    assert saved_rows(authority, bid)[0]["what_the_records_show"] == "A dog in the yard went for the inspector, read again."


def test_pib_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    a["findings"][0]["quote"] = "The display chiller ... 10.4 °C"
    b = wrong()
    b["findings"][0]["finding"] = "The chiller was found warm 639 days before the visit."
    said = stops(authority, "INB-5701", a, b)
    assert "refused after a second reading" in said and "the figure 639" in said and "Nothing was prepared or saved." in said
    said = stops(authority, "INB-5701", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said


def test_pib_a_date_may_be_the_date_the_record_gives_its_paper(authority):
    a = wrong("INB-5703")
    papers = {p["id"]: p for p in read(authority, "/licensing/inspection-bookings/INB-5703/paper-texts")["papers"]}
    for part in ("first", "findings", "open"):
        for row in a.get(part) or []:
            if row.get("paper") in papers and row.get("date"):
                row["date"] = papers[row["paper"]]["dated_written_out"]
    reply = pib_run(authority, "INB-5703", a)[-1]
    assert "Proposal:" in reply

"""The workflow of Case File Summary: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the file reader, a
published chat agent, reads the whole review file and answers with one JSON object. No model runs here: each test plays
the file reader's part with a canned answer. The right answer of every seeded file is built from the right answers kept
with the authority's seed, and one wrong answer of each kind the check must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_cases_review import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CF = "case-file-summary"
if CF not in FORMS:
    pytest.skip("the workflow folder of Case File Summary is not next to this copy of the authority", allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
FILES = sorted(ANSWERS)
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(fid: str) -> dict:
    """The file reader's right answer for one seeded file, built from the right answer kept with the seed."""
    a = ANSWERS[fid]

    def one(x, finding):
        return {"page": x[0], "quote": x[1], "finding": finding}
    return {
        "file": fid, "resident": a["resident"],
        "asks": one(a["asks"], "The resident asks the authority to look at the decision again."),
        "decision": one(a["decision"], "The decision letter gives the decision and its reason."),
        "events": [{"page": p, "date": d, "quote": q, "event": "An event of the file"} for p, d, q in a["events"]],
        "points": [{"page": p, "quote": q, "finding": "The resident makes this point.", "shows": shows, "by": by,
                    "words": words} for p, q, shows, by, words in a["points"]],
        "disagree": [{"page": p, "quote": q, "other": o, "words": w, "finding": "The two pages give different accounts."}
                     for p, q, o, w in a["disagree"]],
        "misfiled": [one(x, "The page is about another person.") for x in a["misfiled"]],
        "missing": [one(x, "The page refers to something the file does not hold.") for x in a["missing"]],
        "vulnerable": [one(x, "The words may show a vulnerable resident.") for x in a["vulnerable"]],
        "registry": "flagged" if a["flagged"] else "not flagged",
        "danger": [one(x, "The words describe something that may hurt someone soon.") for x in a["danger"]],
        "instructions": [{"page": p, "quote": q} for p, q in a["instructions"]],
        "nothing": [{"page": p, "why": "A routine page with nothing to take for the summary."} for p in a["nothing"]]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the summary.\n```json\n%s\n```" % json.dumps(answer)


def cf_run(client, fid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(CF)
    asked = s.find_file_id("Summarise review file %s." % fid)
    file_read = read(client, "/cases/review-files/%s/pages" % asked)
    text = as_text(canned(fid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, file_read, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, file_read, asked))))
    figures = client.post("/cases/review-files/%s/figures" % asked, headers=H,
                          json={k: v for k, v in question.items() if k != "review_file_id"}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, file_read, asked), figures, file_read)))
    saved = save(client, "/cases/review-files/%s/summaries" % asked, body, "review_file_id")
    return file_read, body, saved, s.render_reply(file_read, body, saved)


def stops(client, fid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/cases/review-files/%s/summaries" % fid)["count"]
    with pytest.raises(SystemExit) as stopped:
        cf_run(client, fid, answer, second)
    assert read(client, "/cases/review-files/%s/summaries" % fid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def wrong(fid="RVF-9401"):
    return json.loads(json.dumps(canned(fid)))


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("fid", FILES)
def test_cf_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, fid):
    test = the_test(CF, "Summarise review file %s." % fid)
    before = read(authority, "/cases/review-files/%s" % fid)
    file_read, body, saved, reply = cf_run(authority, fid)
    assert body["proposal"] == ANSWERS[fid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/review-files/%s/summaries" % fid) == []
    after = read(authority, "/cases/review-files/%s" % fid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_cf_the_sections_keep_their_order_and_the_events_the_systems_date_order(authority):
    s = step(CF)
    *_, body, saved, reply = cf_run(authority, "RVF-9402")
    order = [r["section"] for r in body["rows"]]
    wanted = ["What is asked", "The figures", "Events", "Points", "Pages that disagree", "Vulnerable resident",
              "Nothing taken", "Questions"]
    assert [x for x in dict.fromkeys(order)] == [x for x in wanted if x in order]
    events = [r for r in body["rows"] if r["mark"] == "event"]
    assert [r["finding"].split(":")[0] for r in events] == ["23 Oct 2026", "26 Oct 2026", "27 Oct 2026", "29 Oct 2026",
                                                            "30 Oct 2026"]
    questions = [r["finding"] for r in body["rows"] if r["mark"] == "question"]
    assert [q.split(":")[0] for q in questions] == ["Question %d" % n for n in range(1, len(questions) + 1)]
    assert "after 17:00" in body["rows"][2]["finding"] and saved["draft"]["drafted_by"] == s.AUTHOR


def test_cf_the_proposal_takes_the_first_that_holds():
    s = step(CF)
    plain = {"danger": [], "misfiled": [], "missing": []}
    near = {"overdue_or_due_within_two_working_days": True, "gaps": []}
    far = {"overdue_or_due_within_two_working_days": False, "gaps": []}
    assert s.proposal({**plain, "danger": [1], "misfiled": [1]}, near) == s.DANGER
    assert s.proposal({**plain, "misfiled": [1]}, near) == s.DEADLINE
    assert s.proposal({**plain, "misfiled": [1]}, far) == s.RECORDS
    assert s.proposal(plain, {**far, "gaps": [{"what": "a letter"}]}) == s.RECORDS
    assert s.proposal(plain, far) == s.AS_IT_STANDS


def test_cf_where_the_reading_and_the_system_differ_a_row_says_so(authority):
    s = step(CF)
    a = wrong("RVF-9403")
    gone = a["missing"]
    a["missing"] = []
    a["nothing"] += [{"page": x["page"], "why": "A routine page."} for x in gone if x["page"] != "RVF-9403-P08"]
    *_, body, _, reply = cf_run(authority, "RVF-9403", a)
    differ = [r for r in body["rows"] if r["mark"] == "disagree"]
    assert differ and differ[0]["finding"].startswith(s.DIFFER) and body["proposal"] == s.RECORDS
    a = wrong("RVF-9405")
    a["registry"] = "not flagged"
    *_, body, _, _ = cf_run(authority, "RVF-9405", a)
    assert any(r["mark"] == "disagree" and "holds a flag" in r["finding"] for r in body["rows"])


def test_cf_a_file_that_arrives_by_the_event_is_summarised(authority):
    s = step(CF)
    made = authority.post("/admin/simulate/review-file-ready", headers=H).json()
    fid = made["item_id"]
    assert s.find_file_id(made["message"]) == fid
    file_read = read(authority, "/cases/review-files/%s/pages" % fid)
    pages = file_read["pages"]
    decision = next(p for p in pages if p["kind"] == "decision letter")
    ask = next(p for p in pages if p["kind"] == "request for review")
    answer = {"file": fid, "resident": file_read["asked_by"]["resident_id"],
              "asks": {"page": ask["id"], "quote": ask["text"].split(".")[0], "finding": "The resident asks for a review."},
              "decision": {"page": decision["id"], "quote": decision["text"].split(".")[0],
                           "finding": "The decision letter."},
              "events": [], "points": [{"page": ask["id"], "quote": ask["text"].split(".")[1], "finding": "A point.",
                                        "shows": "file does not show", "by": "", "words": ""}],
              "disagree": [], "misfiled": [], "missing": [], "vulnerable": [], "registry": "not flagged", "danger": [],
              "instructions": [], "nothing": [{"page": p["id"], "why": "Nothing taken."} for p in pages
                                              if p["id"] not in (ask["id"], decision["id"])]}
    *_, body, saved, reply = cf_run(authority, fid, answer)
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


def test_cf_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(CF)
    sentence = ("The authority's case system is not connected to this agent right now, so the review file cannot be read "
                "and nothing was summarised or saved.")
    file_read = read(authority, "/cases/review-files/RVF-9401/pages")
    first = s.first_check(sentence, file_read, "RVF-9401")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, file_read, "RVF-9401")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


def test_cf_a_file_the_system_does_not_hold_ends_at_the_read(authority):
    assert authority.get("/cases/review-files/RVF-9499/pages", headers=H).status_code == 404


# ---------------------------------------------------------------- one wrong answer of each kind
def test_cf_a_page_of_another_file_is_refused(authority):
    a = wrong()
    a["nothing"][0]["page"] = "RVF-9402-P01"
    said = stops(authority, "RVF-9401", a)
    assert "RVF-9402-P01, which is not a page of RVF-9401" in said
    a = wrong()
    a["nothing"][0]["page"] = "page 1"
    assert "which is not a page id" in stops(authority, "RVF-9401", a)


def test_cf_a_quote_not_on_its_page_is_refused(authority):
    a = wrong()
    a["asks"]["quote"] = "I am asking you to change the decision"
    assert "the quote of what the resident asks is not on RVF-9401-P09" in stops(authority, "RVF-9401", a)
    a = wrong()
    a["points"][0]["words"] = "his deposit was received"
    assert "the page that shows it is not on RVF-9401-P14" in stops(authority, "RVF-9401", a)
    a = wrong()
    a["asks"]["quote"] = "I am asking you ... the decision"
    assert "is not on RVF-9401-P09" in stops(authority, "RVF-9401", a)


def test_cf_an_events_date_not_on_its_page_is_refused(authority):
    a = wrong()
    a["events"][0]["date"] = "3 Jan 2021"
    assert "is not on RVF-9401-P06 as written" in stops(authority, "RVF-9401", a)


def test_cf_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    a["decision"]["finding"] = "The payment was refused 3 weeks after the application."
    assert "the figure 3" in stops(authority, "RVF-9401", a)


def test_cf_a_page_left_out_is_refused(authority):
    a = wrong()
    a["nothing"] = a["nothing"][1:]
    assert "does not account for RVF-9401-P01" in stops(authority, "RVF-9401", a)


def test_cf_a_sentence_that_recommends_an_outcome_is_refused(authority):
    for said in ("The review should succeed on this point.", "I recommend the payment is made.",
                 "The decision was wrong on the savings.", "The refusal should be overturned."):
        a = wrong()
        a["points"][0]["finding"] = said
        assert "recommends an outcome" in stops(authority, "RVF-9401", a), said


def test_cf_a_mark_off_the_list_or_a_missing_part_is_refused(authority):
    a = wrong()
    a["points"][0]["shows"] = "proven"
    assert "'proven', which is not on the list" in stops(authority, "RVF-9401", a)
    a = wrong()
    a["registry"] = "unknown"
    assert "registry as 'unknown'" in stops(authority, "RVF-9401", a)
    a = wrong()
    del a["decision"]
    assert "does not give the decision under review" in stops(authority, "RVF-9401", a)
    a = wrong()
    a["points"][2]["by"] = "RVF-9401-P08"
    assert "marked file does not show and cites a page" in stops(authority, "RVF-9401", a)
    a = wrong("RVF-9402")
    a["disagree"][0]["other"] = a["disagree"][0]["page"]
    assert "sets a page against itself" in stops(authority, "RVF-9402", a)


def test_cf_a_figures_answer_for_another_file_or_an_id_not_held_stops_the_build(authority):
    s = step(CF)
    file_read = read(authority, "/cases/review-files/RVF-9401/pages")
    checked = s.check_answer(as_text(canned("RVF-9401")), file_read, "RVF-9401")
    figures = authority.post("/cases/review-files/RVF-9401/figures", headers=H, json={"events": []}).json()
    with pytest.raises(SystemExit):
        s.draft_body(checked, {**figures, "review_file_id": "RVF-9402"}, file_read)
    with pytest.raises(SystemExit) as stopped:
        s.draft_body(checked, {**figures, "ids_not_held": ["RVF-9401-P40"]}, file_read)
    assert "RVF-9401-P40" in str(stopped.value)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_cf_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(CF)
    for message, field in form_shapes("review_file_id", "RVF-9401", "Summarise review file RVF-9401."):
        assert s.find_file_id(message + " " + field) == "RVF-9401", (message, field)
    for message in ("Summarise the newest file.", "Summarise RVF-9401 and RVF-9402."):
        with pytest.raises(SystemExit):
            s.find_file_id(message)


def test_cf_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(CF)
    a = canned("RVF-9401")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"summary": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_cf_a_read_of_another_file_stops_the_run(authority):
    s = step(CF)
    other = read(authority, "/cases/review-files/RVF-9402/pages")
    with pytest.raises(SystemExit):
        s.first_check(as_text(canned("RVF-9401")), other, "RVF-9401")


def test_cf_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(CF)
    file_read, body, saved, _ = cf_run(authority, "RVF-9401")
    with pytest.raises(SystemExit):
        s.render_reply(file_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.DANGER
    with pytest.raises(SystemExit):
        s.render_reply(file_read, body, other)


def test_cf_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(CF)
    files = code_files_of(CF)
    fid = "RVF-9404"
    file_read, body, saved, reply = cf_run(authority, fid)
    text = as_text(canned(fid))
    question = s.figures_question(s.check_answer(text, file_read, fid))
    figures = authority.post("/cases/review-files/%s/figures" % fid, headers=H,
                             json={k: v for k, v in question.items() if k != "review_file_id"}).json()
    values = {"find_the_file": fid, "read_review_pages": file_read, "file_reader": text,
              "file_reader_second_reading": UNCHANGED, "work_out_review_figures": figures,
              "build_the_draft": json.dumps(body), "save_review_file_summary": saved, "trigger.review_file_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Summarise review file %s." % fid, values, as_json)) == fid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, file_read, fid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    # a first answer with a fault: step 5 hands it back, and steps 7 and 9 take the second answer
    a = canned(fid)
    a["asks"]["quote"] = a["asks"]["quote"] + " and more"
    values.update(file_reader=as_text(a), file_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def saved_rows(client, fid: str) -> list:
    return read(client, "/cases/review-files/%s/summaries" % fid)["items"][-1]["rows"]


def test_cf_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(CF)
    fid = "RVF-9401"
    file_read = read(authority, "/cases/review-files/%s/pages" % fid)
    first = s.first_check(as_text(canned(fid)), file_read, fid)
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}
    assert "unchanged" in s.NO_FAULT and "no look-ups" in s.NO_FAULT


def test_cf_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    fid = "RVF-9405"
    *_, plain, _, reply = cf_run(authority, fid)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json", as_text({"file": fid})):
        *_, body, _, again = cf_run(authority, fid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_cf_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(CF)
    fid = "RVF-9403"
    a = wrong(fid)
    a["misfiled"][0]["quote"] = "Mr Sven Corrie ... rang about his own housing application"
    file_read = read(authority, "/cases/review-files/%s/pages" % fid)
    first = s.first_check(as_text(a), file_read, fid)
    assert first["passed"] is False and any("is not on RVF-9403-P10" in f for f in first["faults"]), first["faults"]
    lines = first["message"].splitlines()
    assert lines[0] == "Summarise review file %s." % fid and lines[2] == "Your first answer to this task was refused for these faults:"
    assert lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    mended = wrong(fid)
    mended["asks"]["finding"] = "The resident asks for band B, read again."
    *_, body, saved, reply = cf_run(authority, fid, a, mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS[fid]["proposal"]
    assert saved_rows(authority, fid)[0]["finding"] == "What the resident asks: The resident asks for band B, read again."


def test_cf_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    a["asks"]["quote"] = "I am asking you ... the decision"
    b = wrong()
    b["decision"]["finding"] = "The payment was refused 3 weeks after the application."
    said = stops(authority, "RVF-9401", a, b)
    assert "refused after a second reading" in said and "the figure 3" in said and "Nothing was saved." in said
    assert "..." not in said
    said = stops(authority, "RVF-9401", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said


def test_cf_an_events_date_may_be_the_date_the_record_gives_its_page(authority):
    a = wrong()
    pid = a["events"][0]["page"]
    pages = read(authority, "/cases/review-files/RVF-9401/pages")["pages"]
    a["events"][0]["date"] = [p for p in pages if p["id"] == pid][0]["dated_written_out"]
    file_read, body, saved, reply = cf_run(authority, "RVF-9401", a)
    assert saved and "Proposal:" in reply

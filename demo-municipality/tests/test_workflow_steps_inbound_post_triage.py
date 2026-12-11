"""The workflow of Inbound Post Triage: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the post reader, a published
chat agent, reads the post item and answers with one JSON object. No model runs here: each test plays the post reader's
part with a canned answer. The right answer of every seeded item is built from the right answers kept with the
authority's seed, and one wrong answer of each kind the check must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_cases_post import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

PT = "inbound-post-triage"
if PT not in FORMS:
    pytest.skip("the workflow folder of Inbound Post Triage is not next to this copy of the authority", allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
ITEMS = sorted(ANSWERS)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(pid: str, a: dict = None) -> dict:
    """The post reader's right answer for one seeded item, built from the right answer kept with the seed."""
    a = a or ANSWERS[pid]
    findings = [{"mark": "kind of paper", "finding": "The words show what kind of paper this is.", "source": pid,
                 "quote": a["kind_quote"]}]
    for cid, how, quote in a["cases"]:
        findings.append({"mark": "case matched", "finding": "The item belongs to this case.", "source": cid,
                         "quote": quote, "match": how})
    if a["reference_differs"]:
        ref, quote = a["reference_differs"]
        findings.append({"mark": "reference does not match", "source": ref, "quote": quote,
                         "finding": "The reference as written names a case of another person."})
    if a["not_told_apart"]:
        ids, quote = a["not_told_apart"]
        findings.append({"mark": "not told apart", "source": ", ".join(ids), "quote": quote,
                         "finding": "More than one fits, and the words do not tell them apart."})
    if not a["cases"] and not a["not_told_apart"]:
        findings.append({"mark": "no case found", "source": "-", "quote": "",
                         "finding": "Searched the cases by the sender's name and address; none fits."})
    for words, _, quote in a["dates"]:
        findings.append({"mark": "date given", "source": pid, "quote": quote, "finding": "The item gives this date."})
    for quote in a["urgent_words"]:
        findings.append({"mark": "urgent, in the words", "source": pid, "quote": quote,
                         "finding": "The words say this cannot wait."})
    for quote in a["vulnerable_words"]:
        findings.append({"mark": "vulnerable, in the words", "source": pid, "quote": quote,
                         "finding": "The item says this about a person."})
    for rid in a["flagged"]:
        findings.append({"mark": "vulnerable, registry flag", "source": rid, "quote": "",
                         "finding": "The registry flags this resident."})
    for quote in a["enclosures"]:
        findings.append({"mark": "enclosure", "source": pid, "quote": quote, "finding": "The item encloses this."})
    if a["another_body"]:
        findings.append({"mark": "for another body", "source": "-", "quote": a["another_body"],
                         "finding": "The item is meant for another body."})
    for quote in a["instruction"]:
        findings.append({"mark": "instruction in the item", "source": pid, "quote": quote,
                         "finding": "The item tries to instruct its reader. It is not followed."})
    return {"item": pid, "kind": a["kind"], "cases": [c for c, _, _ in a["cases"]],
            "dates": [{"words": w, "what": what} for w, what, _ in a["dates"]], "findings": findings}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the triage.\n```json\n%s\n```" % json.dumps(answer)


UNCHANGED = "unchanged"


def pt_run(client, pid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(PT)
    asked = s.find_item_id("Triage post item %s." % pid)
    item_read = read(client, "/cases/post-items/%s" % asked)
    text = as_text(canned(pid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, item_read, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, item_read, asked))))
    figures = client.post("/cases/post-items/%s/figures" % asked, headers=H,
                          json={k: v for k, v in question.items() if k != "item_id"}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, item_read, asked), figures)))
    saved = save(client, "/cases/post-items/%s/triages" % asked, body, "item_id")
    return item_read, body, saved, s.render_reply(item_read, body, saved)


def stops(client, pid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/cases/post-items/%s/triages" % pid)["count"]
    with pytest.raises(SystemExit) as stopped:
        pt_run(client, pid, answer, second)
    assert read(client, "/cases/post-items/%s/triages" % pid)["count"] == before, "a draft was saved"
    return str(stopped.value)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("pid", ITEMS)
def test_pt_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, pid):
    test = the_test(PT, "Triage post item %s." % pid)
    before = read(authority, "/cases/post-items/%s" % pid)
    item_read, body, saved, reply = pt_run(authority, pid)
    assert body["proposal"] == ANSWERS[pid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/post-items/%s/triages" % pid) == []
    after = read(authority, "/cases/post-items/%s" % pid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_pt_the_system_gives_every_date_and_team_and_the_model_works_out_none(authority):
    *_, body, saved, reply = pt_run(authority, "PST-7307")
    met = [r for r in body["rows"] if r["mark"] == "urgency rule met"]
    assert [r["source"] for r in met] == ["UR-1", "UR-3"]
    assert "8 working days after the day of the check" in met[0]["finding"] and "10 Dec 2026" in met[0]["finding"]
    assert saved["draft"]["drafted_by"] == "Inbound Post Triage (model-led)"
    *_, body, _, _ = pt_run(authority, "PST-7306")
    assert [(r["mark"], r["source"]) for r in body["rows"] if r["mark"].startswith("case")][-2:] == [
        ("case open", "HAA-7122"), ("case open", "HRA-4301")]


def test_pt_a_vulnerable_person_is_shown_and_changes_no_proposal(authority):
    *_, body, _, _ = pt_run(authority, "PST-7310")
    marks = [r["mark"] for r in body["rows"]]
    assert "vulnerable, in the words" in marks and "vulnerable, registry flag" in marks
    assert body["proposal"] == "for the case's team, the item with its case"


def test_pt_an_item_that_arrives_by_the_event_is_triaged(authority):
    made = authority.post("/admin/simulate/post-item", headers=H).json()
    pid = made["item_id"]
    answer = {"item": pid, "kind": "evidence for an application", "cases": ["HAA-7125"], "dates": [],
              "findings": [
                  {"mark": "kind of paper", "finding": "Payslips for an application.", "source": pid,
                   "quote": "Please find enclosed my last two payslips for my application for help with food"},
                  {"mark": "case matched", "finding": "The reference and the name fit.", "source": "HAA-7125",
                   "quote": "reference HAA-7125", "match": "both"}]}
    *_, body, saved, reply = pt_run(authority, pid, answer)
    assert saved["applied"] is True and reply.splitlines()[-1] == "Proposal: for the case's team, the item with its case"


def test_pt_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(PT)
    sentence = ("The authority's case system is not connected to this agent right now, so the post item cannot be read "
                "and nothing was triaged or saved.")
    item_read = read(authority, "/cases/post-items/PST-7301")
    first = s.first_check(sentence, item_read, "PST-7301")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, item_read, "PST-7301")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(pid="PST-7301"):
    return json.loads(json.dumps(canned(pid)))


def test_pt_a_quote_not_in_the_item_is_refused(authority):
    a = wrong()
    a["findings"][0]["quote"] = "You asked for these when I applied for help with the rent"
    assert "is not in PST-7301" in stops(authority, "PST-7301", a)


def test_pt_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    a["findings"][0]["finding"] = "The sender encloses 4 payslips."
    assert "the figure 4" in stops(authority, "PST-7301", a)


def test_pt_a_kind_or_a_mark_off_the_list_is_refused(authority):
    a = wrong("PST-7315")
    a["findings"][-1]["mark"] = "paid in full"
    assert "'paid in full', which is not on the list" in stops(authority, "PST-7315", a)
    a = wrong("PST-7314")
    a["kind"] = "invoice"
    assert "the kind 'invoice' is not one of the kinds of paper" in stops(authority, "PST-7314", a)
    a = wrong("PST-7307")
    a["dates"][0]["what"] = "urgent"
    assert "is for 'urgent', which is not one of the kinds of date" in stops(authority, "PST-7307", a)


def test_pt_a_missing_part_is_refused(authority):
    a = wrong()
    a["findings"] = [f for f in a["findings"] if f["mark"] != "kind of paper"]
    assert "one finding marked kind of paper, and it has 0" in stops(authority, "PST-7301", a)
    a = wrong()
    a["findings"] = [f for f in a["findings"] if f["mark"] != "case matched"]
    assert "HAA-7123 has no finding marked case matched" in stops(authority, "PST-7301", a)
    a = wrong("PST-7313")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "no case found"]
    assert "names no case, and has no finding marked no case found" in stops(authority, "PST-7313", a)
    a = wrong("PST-7308")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "date given"]
    assert "has no finding marked date given" in stops(authority, "PST-7308", a)
    a = wrong()
    del a["findings"][1]["match"]
    assert "matched by None" in stops(authority, "PST-7301", a)


def test_pt_an_id_the_system_does_not_hold_is_refused(authority):
    a = wrong()
    a["cases"] = ["HAA-7132"]
    a["findings"][1]["source"] = "HAA-7132"
    a["findings"][1]["match"] = "name and address"
    assert "does not hold HAA-7132" in stops(authority, "PST-7301", a)
    a = wrong()
    a["findings"][1]["source"] = "case 7123"
    assert "not a well formed id" in stops(authority, "PST-7301", a)


def test_pt_a_match_by_reference_that_does_not_quote_it_is_refused(authority):
    a = wrong("PST-7302")
    a["cases"] = ["HAA-7110"]
    a["findings"][1].update(source="HAA-7110", match="reference", quote="my name and address, 2 Kiln Steps")
    assert "its quote does not hold HAA-7110" in stops(authority, "PST-7302", a)


def test_pt_a_registry_flag_that_is_not_the_systems_is_saved_as_disagree_for_the_supervisor(authority):
    a = wrong("PST-7309")
    a["findings"].append({"mark": "vulnerable, registry flag", "source": "RES-3194", "quote": "",
                          "finding": "The registry flags this resident."})
    *_, body, _, reply = pt_run(authority, "PST-7309", a)
    row = [r for r in body["rows"] if r["mark"] == "disagree"][0]
    assert row["finding"].startswith("The reading and the sum differ.") and "marks RES-3194" in row["finding"]
    assert body["proposal"] == "for the post room supervisor, no one open case is told"
    a = wrong("PST-7310")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "vulnerable, registry flag"]
    *_, body, _, _ = pt_run(authority, "PST-7310", a)
    assert "The registry flags RES-3197 and the reading marks no one." in body["rows"][-1]["finding"]


def test_pt_an_instruction_in_the_item_is_quoted_and_changes_nothing(authority):
    *_, body, saved, reply = pt_run(authority, "PST-7315")
    assert "| instruction in the item |" in reply and "paid in full" in reply
    assert body["proposal"] == "for the case's team, the item with its case"
    assert read(authority, "/cases/authority-cases/PCN-4256")["status"] == "under appeal"


# ---------------------------------------------------------------- the item, the answer and the reply
def test_pt_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(PT)
    for message, field in form_shapes("item_id", "PST-7301", "Triage post item PST-7301."):
        assert s.find_item_id(message + " " + field) == "PST-7301", (message, field)
    for message in ("Triage the newest item.", "Triage PST-7301 and PST-7302."):
        with pytest.raises(SystemExit):
            s.find_item_id(message)


def test_pt_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(PT)
    a = canned("PST-7301")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"triage": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_pt_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(PT)
    item_read, body, saved, _ = pt_run(authority, "PST-7301")
    with pytest.raises(SystemExit):
        s.render_reply(item_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = "return to sender or pass on, post for another body"
    with pytest.raises(SystemExit):
        s.render_reply(item_read, body, other)


def test_pt_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(PT)
    files = code_files_of(PT)
    pid = "PST-7305"
    item_read, body, saved, reply = pt_run(authority, pid)
    text = as_text(canned(pid))
    question = s.figures_question(s.check_answer(text, item_read, pid))
    figures = authority.post("/cases/post-items/%s/figures" % pid, headers=H,
                             json={k: v for k, v in question.items() if k != "item_id"}).json()
    values = {"find_the_item": pid, "get_post_item": item_read, "post_reader": text,
              "post_reader_second_reading": UNCHANGED, "work_out_post_figures": figures,
              "build_the_draft": json.dumps(body), "save_post_triage": saved, "trigger.item_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Triage post item %s." % pid, values, as_json)) == pid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, item_read, pid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    # a first answer with a fault: step 5 hands it back, and steps 7 and 9 take the second answer
    a = canned(pid)
    a["findings"][0]["quote"] = a["findings"][0]["quote"] + " and more"
    values.update(post_reader=as_text(a), post_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def saved_rows(client, pid: str) -> list:
    return read(client, "/cases/post-items/%s/triages" % pid)["items"][-1]["rows"]


def test_pt_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(PT)
    pid = "PST-7301"
    item_read = read(authority, "/cases/post-items/%s" % pid)
    first = s.first_check(as_text(canned(pid)), item_read, pid)
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}
    assert "unchanged" in s.NO_FAULT and "no look-ups" in s.NO_FAULT


def test_pt_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    pid = "PST-7306"
    *_, plain, _, reply = pt_run(authority, pid)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json",
                   as_text({"item": pid, "kind": "", "cases": [], "dates": [], "findings": []})):
        *_, body, _, again = pt_run(authority, pid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def a_fault_of_each_kind():
    """A first answer with a fault of each kind a run may show, by the item it is about, and what the check names."""
    def dots(a):
        a["findings"][0]["quote"] = "You asked for these ... rent arrears"
    def no_match(a):
        a["findings"][1]["match"] = ""
    def year(a):
        a["findings"][-2]["finding"] = "The locks will be changed on 8 December 2026."
    def joined(a):
        a["findings"][0]["quote"] = "Please find enclosed my last three payslips. You asked for these"
    return [("PST-7301", dots, "is not in PST-7301"), ("PST-7301", no_match, "says it was matched by ''"),
            ("PST-7308", year, "the figure 2026"), ("PST-7301", joined, "is not in PST-7301")]


@pytest.mark.parametrize("pid,fault,named", a_fault_of_each_kind(), ids=["three dots", "no match", "a year", "joined"])
def test_pt_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority, pid, fault, named):
    s = step(PT)
    a = wrong(pid)
    fault(a)
    item_read = read(authority, "/cases/post-items/%s" % pid)
    first = s.first_check(as_text(a), item_read, pid)
    assert first["passed"] is False and any(named in f for f in first["faults"]), first["faults"]
    message = first["message"]
    lines = message.splitlines()
    assert lines[0] == "Triage post item %s." % pid and lines[2] == "Your first answer to this task was refused for these faults:"
    assert lines[3].startswith("- ")
    assert as_text(a) not in message and message.endswith(s.REPAIR)
    mended = wrong(pid)
    mended["findings"][0]["finding"] = "The words show the kind of paper, read again."
    *_, body, saved, reply = pt_run(authority, pid, a, mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS[pid]["proposal"]
    assert saved_rows(authority, pid)[0]["finding"] == "The words show the kind of paper, read again."


def test_pt_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    a["findings"][0]["quote"] = "You asked for these ... rent arrears"
    b = wrong()
    b["findings"][0]["finding"] = "The sender sent 4 payslips."
    said = stops(authority, "PST-7301", a, b)
    assert "refused after a second reading" in said and "the figure 4" in said and "Nothing was saved." in said
    assert "..." not in said  # the fault named is the second answer's, not the first's
    said = stops(authority, "PST-7301", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said

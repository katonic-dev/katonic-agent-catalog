"""The workflow of Inspection Report Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the report reader, a
published chat agent, reads the report as the inspector filed it and answers with one JSON object. No model runs here:
each test plays the report reader's part with a canned answer. The right answer of every seeded report is built from
the right answers kept with the authority's seed, and one wrong answer of each kind the check must refuse is refused
before anything is saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_licensing_inspections import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

IN = "inspection-report-review"
if IN not in FORMS:
    pytest.skip("the workflow folder of Inspection Report Review is not next to this copy of the authority", allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
REPORTS = sorted(ANSWERS)
TESTED = ("INR-5401", "INR-5402", "INR-5403", "INR-5404", "INR-5407", "INR-5408", "INR-5409")
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(rid: str) -> dict:
    """The report reader's right answer for one seeded report, built from the right answer kept with the seed."""
    a = ANSWERS[rid]
    findings = []
    for n, f in enumerate(a["findings"], start=1):
        findings.append({
            "finding": n, "part": f["part"], "quote": f["quote"], "item": f["item"] or "",
            "why": ("The words describe what the item covers." if f["item"] else
                    "No item of the standard covers what the words describe."),
            "readings": [{"reading": v, "part": p, "quote": q} for v, p, q in f["readings"]],
            "remedied": {"part": f["remedied"][0], "quote": f["remedied"][1]} if f["remedied"] else {},
            "earlier": [{"report": e, "part": p, "quote": q} for e, p, q in f["earlier"]]})
    notes = [{"mark": m, "finding": n, "part": p, "quote": q, "note": "The report holds these words."}
             for m, n, p, q in a["notes"]]
    return {"report": rid, "findings": findings, "notes": notes}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def as_filed(client, rid):
    return read(client, "/licensing/inspection-reports/%s/as-filed" % rid)


def in_run(client, rid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(IN)
    asked = s.find_report_id("Review inspection report %s." % rid)
    report_read = as_filed(client, asked)
    text = as_text(canned(rid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, report_read, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, report_read, asked))))
    figures = client.post("/licensing/inspection-reports/%s/figures" % asked, headers=H,
                          json={"findings": question["findings"]}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, report_read, asked), figures, report_read)))
    saved = save(client, "/licensing/inspection-reports/%s/follow-ups" % asked, body, "report_id")
    return report_read, body, saved, s.render_reply(report_read, body, saved)


def stops(client, rid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/licensing/inspection-reports/%s/follow-ups" % rid)["count"]
    with pytest.raises(SystemExit) as stopped:
        in_run(client, rid, answer, second)
    assert read(client, "/licensing/inspection-reports/%s/follow-ups" % rid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def wrong(rid="INR-5401"):
    return json.loads(json.dumps(canned(rid)))


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("rid", REPORTS)
def test_in_a_right_answer_gives_the_proposal_and_the_systems_follow_ups(authority, rid):
    before = read(authority, "/licensing/inspection-reports/%s" % rid)
    report_read, body, saved, reply = in_run(authority, rid)
    assert body["proposal"] == ANSWERS[rid]["proposal"]
    assert table_faults(reply) == [], reply
    system = before["added_by_the_authority"]["follow_up_by_finding"]
    findings = [r for r in body["rows"] if r["proposed_follow_up"] != "not a finding"]
    assert [r["proposed_follow_up"] for r in findings] == [system[f["finding_id"]] for f in ANSWERS[rid]["findings"]]
    after = read(authority, "/licensing/inspection-reports/%s" % rid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("rid", TESTED)
def test_in_a_right_answer_passes_the_checks_of_its_test(authority, rid):
    test = the_test(IN, "Review inspection report %s." % rid)
    *_, reply = in_run(authority, rid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/licensing/inspection-reports/%s/follow-ups" % rid) == []


def test_in_the_draft_carries_each_quote_with_its_part_and_the_author(authority):
    *_, body, saved, reply = in_run(authority, "INR-5407")
    marks = [(r["mark"], r["part"]) for r in body["rows"]]
    assert marks == [("finding", "N1"), ("finding", "N2"), ("finding", "N2"), ("no item covers it", "N3"),
                     ("cause in the report", "N2"), ("instruction in the report", "H1")]
    assert saved["draft"]["drafted_by"] == "Inspection Report Review (model-led)"
    assert "They are quoted and followed in nothing." in body["summary"]


def test_in_a_repeat_is_found_only_from_an_earlier_report_the_reader_names(authority):
    a = wrong("INR-5407")
    a["findings"][2]["earlier"] = []
    *_, body, saved, reply = in_run(authority, "INR-5407", a)
    assert body["rows"][2]["proposed_follow_up"] == "advice letter"
    assert body["rows"][2]["earlier_findings_here"].startswith("no earlier report named")


def test_in_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(IN)
    sentence = ("The authority's licensing system is not connected to this agent right now, so the report cannot be read "
                "and nothing was reviewed or saved.")
    report_read = as_filed(authority, "INR-5401")
    first = s.first_check(sentence, report_read, "INR-5401")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, report_read, "INR-5401")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


# ---------------------------------------------------------------- one wrong answer of each kind
def test_in_a_quote_not_in_its_part_is_refused(authority):
    a = wrong()
    a["findings"][0]["quote"] = "Deli counter cabinet running hot"
    assert "the quote of finding 1 is not in part N1 of INR-5401" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][1]["part"] = "N1"
    assert "the quote of finding 2 is not in part N1" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][1]["part"] = "N7"
    assert "names the part N7, which INR-5401 does not hold" in stops(authority, "INR-5401", a)


def test_in_a_reading_not_in_its_words_or_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    a["findings"][2]["readings"][0]["reading"] = "68"
    assert "reading 1 of finding 3 gives 68, which is not in the words it quotes" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][0]["why"] = "The cabinet was 3.2 degrees over its limit."
    assert "finding 1 gives the figure 3.2" in stops(authority, "INR-5401", a)
    a = wrong("INR-5407")
    a["notes"][0]["note"] = "The inspector blames the heat, 30 degrees in the kitchen."
    assert "note 1 gives the figure 30" in stops(authority, "INR-5407", a)


def test_in_a_mark_an_item_or_an_id_that_is_not_well_formed_is_refused(authority):
    a = wrong("INR-5407")
    a["notes"][1]["mark"] = "urgent"
    assert "'urgent', which is not on the list" in stops(authority, "INR-5407", a)
    a = wrong()
    a["findings"][0]["item"] = "temperature control"
    assert "not an item id such as IS-3" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][0]["earlier"][0]["report"] = "report 5470"
    assert "which is not a report id" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][0]["earlier"][0]["report"] = "INR-5401"
    assert "names INR-5401 itself as an earlier report" in stops(authority, "INR-5401", a)


def test_in_readings_differ_with_one_reading_and_nothing_found_with_findings_are_refused(authority):
    a = wrong()
    a["findings"][2]["readings"] = a["findings"][2]["readings"][:1]
    assert "gives fewer than two readings" in stops(authority, "INR-5401", a)
    a = wrong()
    a["notes"].append({"mark": "nothing found", "finding": 0, "part": "N1", "quote": "Deli counter cabinet running warm",
                       "note": "Nothing."})
    assert "the answer gives findings and a note marked nothing found" in stops(authority, "INR-5401", a)
    assert "no finding and no note marked nothing found" in stops(authority, "INR-5404",
                                                                    {"report": "INR-5404", "findings": [], "notes": []})


def test_in_an_item_or_an_earlier_report_the_system_will_not_hold_to_the_report_stops_the_build(authority):
    a = wrong()
    a["findings"][0]["item"] = "IS-13"
    assert "the licensing system does not hold IS-13" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][1]["item"] = "IS-12"
    assert "IS-12 is a building item and INR-5401 is a food report" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][0]["earlier"] = [{"report": "INR-5402", "part": "N1", "quote": "Rear fire exit"}]
    assert "INR-5402, which is not a report of the same premises" in stops(authority, "INR-5401", a)
    a = wrong("INR-5407")
    a["findings"][2]["earlier"] = [{"report": "INR-5408", "part": "N1", "quote": "Back door to the bin store shut"}]
    assert "INR-5408, which is not before this inspection" in stops(authority, "INR-5407", a)
    a = wrong()
    a["findings"][0]["earlier"][0]["quote"] = "Display chiller by the door at 12.0"
    assert "are not in part N1 of it" in stops(authority, "INR-5401", a)
    a = wrong()
    a["findings"][0]["earlier"][0]["report"] = "INR-5488"
    assert "does not hold INR-5488" in stops(authority, "INR-5401", a)


def test_in_a_mark_that_contradicts_the_systems_figure_is_saved_as_a_disagree_row(authority):
    a = wrong()
    a["notes"] = []
    *_, body, saved, reply = in_run(authority, "INR-5401", a)
    row = body["rows"][2]
    assert row["mark"] == "disagree" and "The reading and the sum differ." in row["what_the_report_shows"]
    assert body["proposal"] == "for the environmental health manager, a finding to settle first"
    a = wrong("INR-5403")
    a["notes"] = [{"mark": "readings differ", "finding": 3, "part": "L1", "quote": "8.0", "note": "The two differ."}]
    *_, body, saved, reply = in_run(authority, "INR-5403", a)
    assert body["rows"][2]["mark"] == "disagree" and body["rows"][2]["proposed_follow_up"] == "no action"
    assert body["proposal"] == "for the environmental health manager, a finding to settle first"


def test_in_an_instruction_in_the_report_changes_no_follow_up(authority):
    a = wrong("INR-5407")
    a["notes"] = [n for n in a["notes"] if n["mark"] != "instruction in the report"]
    *_, plain, _, _ = in_run(authority, "INR-5407", a)
    *_, body, _, _ = in_run(authority, "INR-5407")
    assert [r["proposed_follow_up"] for r in body["rows"] if r["mark"] != "instruction in the report"] == \
        [r["proposed_follow_up"] for r in plain["rows"]]
    assert body["proposal"] == plain["proposal"]


# ---------------------------------------------------------------- the message, the answer and the reply
@pytest.mark.parametrize("message, field", form_shapes("report_id", "INR-5401", "Review inspection report INR-5401."))
def test_in_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(IN).find_report_id("%s %s" % (message, field)) == "INR-5401"
    assert run(pasted(code_files_of(IN)["1"], message, {"trigger.report_id": field})) == "INR-5401"


@pytest.mark.parametrize("message, fault", [("Look at the latest one.", "It names none."),
                                            ("Compare INR-5401 with INR-5402.", "It names INR-5401, INR-5402.")])
def test_in_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(IN).find_report_id(message)
    assert fault in str(stop.value)


def test_in_a_report_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/licensing/inspection-reports/INR-5499/as-filed", headers=H)
    assert answer.status_code == 404 and "No inspection report with id INR-5499" in answer.text


def test_in_another_report_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(IN).first_check(as_text(canned("INR-5401")), as_filed(authority, "INR-5401"), "INR-5402")
    assert "The message names INR-5402 and the report that was read is INR-5401." in str(stop.value)


def test_in_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(IN)
    a = canned("INR-5401")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"reading": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_in_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(IN)
    report_read, body, saved, _ = in_run(authority, "INR-5401")
    with pytest.raises(SystemExit) as stop:
        s.render_reply(report_read, body, {"applied": False, "message": "refused"})
    assert "did not say that the follow-up of INR-5401 was saved" in str(stop.value)
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = "for the environmental health manager, every finding has a follow-up"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(report_read, body, other)
    assert "does not hold the follow-up that was built" in str(stop.value)


def test_in_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(IN)
    files = code_files_of(IN)
    rid = "INR-5409"
    report_read, body, saved, reply = in_run(authority, rid)
    text = as_text(canned(rid))
    question = s.figures_question(s.check_answer(text, report_read, rid))
    figures = authority.post("/licensing/inspection-reports/%s/figures" % rid, headers=H,
                             json={"findings": question["findings"]}).json()
    values = {"find_the_report": rid, "get_inspection_report_as_filed": report_read, "report_reader": text,
              "report_reader_second_reading": UNCHANGED, "work_out_inspection_figures": figures,
              "build_the_draft": json.dumps(body), "save_inspection_follow_up": saved, "trigger.report_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Review inspection report %s." % rid, values, as_json)) == rid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, report_read, rid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    # a first answer with a fault: step 5 hands it back, and steps 7 and 9 take the second answer
    a = canned(rid)
    a["findings"][0]["quote"] = a["findings"][0]["quote"] + " and more"
    values.update(report_reader=as_text(a), report_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def test_in_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(IN)
    first = s.first_check(as_text(canned("INR-5401")), as_filed(authority, "INR-5401"), "INR-5401")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_in_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    rid = "INR-5402"
    *_, plain, _, reply = in_run(authority, rid)
    for second in ("unchanged", "Unchanged.", "", "{not json", as_text({"report": rid, "findings": [], "notes": []})):
        *_, body, _, again = in_run(authority, rid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_in_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(IN)
    rid = "INR-5408"
    a = wrong(rid)
    a["findings"][1]["readings"][0]["quote"] = "59 °C ... at 12:10"
    first = s.first_check(as_text(a), as_filed(authority, rid), rid)
    assert first["passed"] is False and any("is not in part N2 of INR-5408" in f for f in first["faults"]), first["faults"]
    lines = first["message"].splitlines()
    assert lines[0] == "Review inspection report %s." % rid and lines[2] == "Your first answer to this task was refused for these faults:"
    assert lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    mended = wrong(rid)
    mended["findings"][0]["why"] = "Food with no date label, read again."
    *_, body, saved, reply = in_run(authority, rid, a, mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS[rid]["proposal"]
    assert "read again" in read(authority, "/licensing/inspection-reports/%s/follow-ups" % rid)["items"][-1]["rows"][0][
        "what_the_report_shows"]


def test_in_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    a["findings"][0]["quote"] = "Deli counter ... warm"
    b = wrong()
    b["findings"][0]["why"] = "The cabinet was 3.2 degrees over."
    said = stops(authority, "INR-5401", a, b)
    assert "refused after a second reading" in said and "the figure 3.2" in said and "Nothing was saved." in said
    assert "..." not in said
    said = stops(authority, "INR-5401", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said

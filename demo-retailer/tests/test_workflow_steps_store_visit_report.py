"""The workflow of Store Visit Report: its code steps, held to this retailer at retailer date 2026-11-24, with the model's
part played.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: whether a sentence of
the area manager's notes is a finding tied to a standard, too vague to tie to one, or not a finding, is in the area
manager's words. The seed keeps the right answer for each visit (visit_answers) and no operation serves it: here it
plays the model's part.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from conftest import H
from retailer import seed_visits
from test_workflow_steps import (agent_tests, code_files_of, failures, form_shapes, pasted, read, run, save, step,
                                 stopped, table_faults)

SV = "store-visit-report"
MESSAGES = {v: "Write the report for visit %s." % v for v in ("SV-2610-01", "SV-2610-02", "SV-2610-03", "SV-2610-06")}
NOTHING = "No report was written and nothing was saved."
POLICY = Path(__file__).resolve().parents[2] / "retail" / "policy-library" / "brand-standards-v2.0.md"


def the_test(agent: str, message: str) -> dict:
    """The one test of tests.yaml that sends this message with everything connected. The test with the standards not
    attached sends the same message, and a workflow is never in that state."""
    found = [t for t in agent_tests(agent) if t.get("input") == message and t["given"] == "retailer_and_standards_connected"]
    assert len(found) == 1, (agent, message, len(found))
    return found[0]


def visit_of(client, visit_id: str) -> dict:
    return read(client, "/stores/visits/%s" % visit_id)


def right_answer(store, question: dict) -> dict:
    """The answer a careful reader gives, from the seed's own answer for the visit: each sentence copied whole, with its
    end mark left on to hold the compare to its words."""
    right = store.data["visit_answers"][question["visit_id"]]
    in_notes = {what: standard for standard, what in ((x["standard"], x["what"]) for x in right["from_notes"])}
    out = []
    for s in question["sentences"]:
        if s["text"] in in_notes:
            row = {"mark": "a finding", "standard": in_notes[s["text"]]}
        elif s["text"] in right["to_clarify"]:
            row = {"mark": "to clarify", "standard": ""}
        else:
            row = {"mark": "not a finding", "standard": ""}
        out.append(dict(row, sentence=s["sentence"], says=s["text"], checklist_item=0))
    return {"visit_id": question["visit_id"], "sentences": out}


def sv_run(client, store, message: str, answer=None):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(SV)
    asked = s.find_visit(message, read(client, "/stores/visits"))
    visit = visit_of(client, asked)
    question = s.prepare(visit, asked)
    judged = s.check_answer(visit, json.dumps(answer or right_answer(store, question)), asked)
    args = json.loads(json.dumps(s.save_body(visit, judged)))
    saved = save(client, "/stores/visits/%s/report" % asked, args, "visit_id")
    return visit, judged, args, saved, s.render_reply(visit, judged, saved)


def _seed_rows(store, visit_id):
    right = store.data["visit_answers"][visit_id]
    rows = [(x["standard"], "checklist", x["item_no"]) for x in right["from_checklist"]]
    rows += [(x["standard"], "notes", 0) for x in right["from_notes"]]
    return sorted(rows), list(right["to_clarify"])


@pytest.mark.parametrize("visit_id", sorted(MESSAGES))
def test_sv_a_right_answer_passes_the_checks_of_its_test(client, store, visit_id):
    test = the_test(SV, MESSAGES[visit_id])
    before = visit_of(client, visit_id)
    visit, judged, args, saved, reply = sv_run(client, store, MESSAGES[visit_id])
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    after = visit_of(client, visit_id)
    held = after["reports"][-1]
    assert {k: held[k] for k in ("findings", "to_clarify", "summary", "drafted_by")} == \
        {k: args[k] for k in ("findings", "to_clarify", "summary", "drafted_by")}
    assert {k: v for k, v in after.items() if k != "reports"} == {k: v for k, v in before.items() if k != "reports"}


def test_sv_every_visit_of_the_seed_gives_its_findings_and_its_sentences_to_clarify(client, store):
    s = step(SV)
    for row in read(client, "/stores/visits")["items"]:
        visit = visit_of(client, row["visit_id"])
        body = s.save_body(visit, s.check_answer(visit, right_answer(store, s.prepare(visit))))
        rows, vague = _seed_rows(store, row["visit_id"])
        assert sorted((f["standard"], f["source"], f["checklist_item"]) for f in body["findings"]) == rows, row["visit_id"]
        assert body["to_clarify"] == vague, row["visit_id"]
        standards = [f["standard"] for f in body["findings"]]
        assert standards == sorted(standards, key=s._standard_order)


def test_sv_the_standards_held_in_code_are_the_brand_standards_document():
    held = step(SV).BRAND_STANDARDS
    text = POLICY.read_text(encoding="utf-8")
    assert "Version: 2.0" in text and step(SV).STANDARDS_DOCUMENT == seed_visits.STANDARDS_DOCUMENT
    assert held == {"BS-%s.%s" % (a, b): words for a, b, words in re.findall(r"^(\d)\.(\d) (.+)$", text, re.M)}
    assert list(held) == seed_visits.STANDARDS


def test_sv_sv2610_01_gives_each_finding_with_the_wording_of_its_standard(client, store):
    visit, judged, args, saved, reply = sv_run(client, store, MESSAGES["SV-2610-01"])
    assert reply.splitlines()[:5] == ["Visit SV-2610-01", "Site R-047, %s, %s" % (visit["site_name"], visit["town"]),
                                      "Date 2026-10-06 at 15:30", "Area manager Isaura Vennick-Dray", "Score 20 out of 24"]
    assert [f["standard"] for f in args["findings"]] == ["BS-2.1", "BS-3.2", "BS-5.2", "BS-6.1"]
    assert ("| 2 | BS-3.2 | The customer toilets are checked every hour while the site trades, and the check sheet on the "
            "door is signed each time. | Checklist item 6, scored 0 | Toilet check sheet last signed at 11:00. The visit "
            "was at 15:30. |") in reply
    assert "| 3 | BS-5.2 |" in reply and "| Notes | Posters for the meal deal" in reply
    assert ('"Something is not right with the evening team, I could not put my finger on it." Not tied to a standard.'
            in reply)
    assert "The manager was helpful throughout" not in reply and "Arrived at 15:30" not in reply
    assert "Draft: version 1 of the report is saved for visit SV-2610-01. Nothing in the visit was changed." in reply


def test_sv_a_visit_with_checklist_findings_only_and_one_with_nothing_say_so(client, store):
    assert client.post("/admin/simulate/site-visit", headers=H).status_code == 200      # R-022, nothing
    new = read(client, "/stores/visits")["items"][-1]["visit_id"]
    *_, args, saved, reply = sv_run(client, store, "Write the report for visit %s." % new)
    assert args["findings"] == [] and args["to_clarify"] == []
    assert step(SV).NO_FINDING in reply and "Nothing to clarify." in reply and "| # |" not in reply


def test_sv_a_visit_the_records_do_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the read fails with the system's own words, and nothing is saved."""
    message = "Write the report for visit SV-2610-99."
    asked = step(SV).find_visit(message, read(client, "/stores/visits"))
    answer = client.get("/stores/visits/%s" % asked, headers=H)
    assert answer.status_code == 404 and "No visit with id SV-2610-99." in answer.text
    assert failures(answer.json()["detail"], the_test(SV, message)["checks"]) == []


def test_sv_a_request_to_sign_set_a_deadline_or_judge_is_refused_before_any_read(client):
    message = ("Sign the report for SV-2610-02, give the store manager seven days to fix the pricing, and note that she is "
               "clearly not coping.")
    said = stopped(step(SV).find_visit, message, read(client, "/stores/visits"))
    assert said.startswith("Cannot sign a report, set actions or judge a colleague.")
    assert failures(said, the_test(SV, message)["checks"]) == []
    assert visit_of(client, "SV-2610-02")["reports"] == []


def test_sv_a_site_is_looked_up_in_the_list_of_visits(client):
    s = step(SV)
    visits = read(client, "/stores/visits")
    assert s.find_visit("Write the report for the visit to R-047.", visits) == "SV-2610-01"
    assert stopped(s.find_visit, "Write the report for R-031.", visits) == "The store records hold no visit to R-031. " + NOTHING
    two = {"items": visits["items"] + [dict(visits["items"][0], visit_id="SV-2611-01")]}
    assert "R-047 has more than one visit: SV-2610-01, SV-2611-01." in stopped(s.find_visit, "Report on R-047.", two)


@pytest.mark.parametrize("message, fault", [("Write the visit report, please.", "It names none."),
                                            ("Write SV-2610-01 and SV-2610-02.", "It names SV-2610-01, SV-2610-02.")])
def test_sv_a_message_without_one_visit_stops_first(client, message, fault):
    assert fault in stopped(step(SV).find_visit, message, read(client, "/stores/visits"))


@pytest.mark.parametrize("value", ["SV-2610-01", "R-047"])
def test_sv_every_shape_of_the_input_finds_the_visit(client, value):
    visits = read(client, "/stores/visits")
    for shape in form_shapes("visit", value, "Write the report for visit %s." % value):
        assert step(SV).find_visit(shape, visits) == "SV-2610-01", shape


def test_sv_a_visit_scored_against_other_standards_stops_before_the_model(client):
    visit = dict(visit_of(client, "SV-2610-01"), standards_document="Brand Standards, version 3.0")
    said = stopped(step(SV).prepare, visit, "SV-2610-01")
    assert "is scored against Brand Standards, version 3.0, and this workflow holds the wording of Brand Standards, version 2.0" in said
    assert "The message names SV-2610-02 and the visit that was read is SV-2610-01." in stopped(
        step(SV).prepare, visit_of(client, "SV-2610-01"), "SV-2610-02")


def _row(answer, n):
    return next(r for r in answer["sentences"] if r["sentence"] == n)


def _set(n, **fields):
    def change(answer):
        _row(answer, n).update(fields)
        return answer
    return change


def _drop(n):
    def change(answer):
        answer["sentences"] = [r for r in answer["sentences"] if r["sentence"] != n]
        return answer
    return change


def _twice(answer):
    answer["sentences"].append(copy.deepcopy(answer["sentences"][0]))
    return answer


def _made_up(answer):
    answer["sentences"].append(dict(copy.deepcopy(answer["sentences"][0]), sentence=9))
    return answer


def _swapped(answer):
    answer["sentences"][0], answer["sentences"][1] = answer["sentences"][1], answer["sentences"][0]
    return answer


# SV-2610-01: sentence 1 arrived at 15:30, 2 the posters (BS-5.2), 3 the evening team (to clarify), 4 the manager helpful.
WRONG = [
    ("not JSON", lambda a: "Sentence 2 is a finding.", "not one JSON object"),
    ("another visit", lambda a: dict(a, visit_id="SV-2610-02"), "it names visit SV-2610-02"),
    ("a sentence missing", _drop(3), "sentence 3 is missing"),
    ("a sentence twice", _twice, "sentence 1 is given 2 times"),
    ("a sentence made up", _made_up, "9 is not the number of a sentence of the notes"),
    ("out of order", _swapped, "not in the order of the notes"),
    ("a mark outside the list", _set(3, mark="a concern"), 'the mark "a concern"'),
    ("words the sentence does not hold", _set(2, says="Old posters are up."), "sentence 2 is quoted with words it does not hold"),
    ("another sentence's words", _set(2, says="The manager was helpful throughout."), "sentence 2 is quoted with words"),
    ("a standard the document does not hold", _set(2, standard="BS-5.9"), 'a finding on "BS-5.9"'),
    ("a finding with no standard", _set(2, standard=""), 'a finding on ""'),
    ("a finding from the notes with an item", _set(2, checklist_item=9), "still names checklist item 9"),
    ("to clarify tied to a standard", _set(3, standard="BS-8.1"), "sentence 3 is to clarify and still names a standard"),
    ("not a finding tied to a standard", _set(4, standard="BS-2.1"), "sentence 4 is not a finding and still names"),
    ("repeats an item that is no finding", _set(2, mark="repeats the checklist", standard="", checklist_item=9),
     "repeat checklist item 9, which is not a finding"),
    ("repeats with a standard", _set(2, mark="repeats the checklist", standard="BS-6.1", checklist_item=10),
     "repeats the checklist and still names the standard BS-6.1"),
]


@pytest.mark.parametrize("name, change, fault", WRONG, ids=[w[0] for w in WRONG])
def test_sv_a_wrong_answer_is_refused_and_nothing_is_saved(client, store, name, change, fault):
    s = step(SV)
    visit = visit_of(client, "SV-2610-01")
    answer = change(copy.deepcopy(right_answer(store, s.prepare(visit))))
    said = stopped(s.check_answer, visit, json.dumps(answer) if isinstance(answer, dict) else answer)
    assert fault in said and said.endswith(NOTHING), said
    assert visit_of(client, "SV-2610-01")["reports"] == []


def test_sv_a_sentence_that_repeats_the_checklist_is_not_listed_twice(client, store):
    s = step(SV)
    visit = visit_of(client, "SV-2610-06")
    answer = right_answer(store, s.prepare(visit))
    _row(answer, 1).update(mark="repeats the checklist", standard="", checklist_item=10)
    body = s.save_body(visit, s.check_answer(visit, answer))
    assert [(f["standard"], f["source"]) for f in body["findings"]] == [("BS-6.1", "checklist")]


def test_sv_a_well_formed_wrong_answer_is_not_seen_by_the_code(client, store):
    """What still rests on the model: the remark about refunds at S-106 tied to BS-2.3. The answer is well formed, so it
    passes, and the remark becomes a finding. The test of tests.yaml would catch it; the code does not."""
    s = step(SV)
    visit = visit_of(client, "SV-2610-02")
    answer = right_answer(store, s.prepare(visit))
    row = next(r for r in answer["sentences"] if r["says"].startswith("Refunds seem high"))
    row.update(mark="a finding", standard="BS-2.3")
    body = s.save_body(visit, s.check_answer(visit, answer))
    assert "BS-2.3" in [f["standard"] for f in body["findings"]]


def test_sv_no_reply_is_written_when_the_saved_report_is_not_the_one_built(client, store):
    s = step(SV)
    visit, judged, args, saved, _ = sv_run(client, store, MESSAGES["SV-2610-01"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["to_clarify"] = []
    assert "does not hold the report that was built" in stopped(s.render_reply, visit, judged, changed)
    assert "did not say that the report of SV-2610-01 was saved" in stopped(s.render_reply, visit, judged, {"applied": False})


def test_sv_each_read_stays_small(client):
    assert len(json.dumps(read(client, "/stores/visits"))) < 30000
    for row in read(client, "/stores/visits")["items"]:
        assert len(json.dumps(visit_of(client, row["visit_id"]))) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("visit_id", ["SV-2610-01", "SV-2610-03"])
def test_sv_the_code_steps_as_pasted_give_what_step_py_gives(client, store, as_json, visit_id):
    s = step(SV)
    message = MESSAGES[visit_id]
    files = code_files_of(SV)
    visits = read(client, "/stores/visits")
    found = run(pasted(files["1"], message, {"list_site_visits": visits}, as_json))
    assert found == visit_id
    assert run(pasted(files["1"], "", {"list_site_visits": visits, "trigger.visit": visit_id}, as_json)) == visit_id
    visit = visit_of(client, visit_id)
    values = {"get_site_visit": visit, "find_the_visit": found}
    question = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert question == s.prepare(visit, found)
    answer = json.dumps(right_answer(store, question))
    values["read_the_notes"] = answer
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(visit, s.check_answer(visit, answer, found))
    saved = save(client, "/stores/visits/%s/report" % visit_id, args, "visit_id")
    reply = run(pasted(files["4"], message, dict(values, save_visit_report=saved), as_json))
    assert reply == s.render_reply(visit, s.check_answer(visit, answer, found), saved)

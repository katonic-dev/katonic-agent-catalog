"""Complaint Response Drafting, the model-led workflow, held to this company's support system.

../customer-service/agents/complaint-response-drafting/workflow/ holds step.py, the logic of the Code steps. These tests
load it, read each complaint from this service at company date 2026-11-30 through the operation the first Tool step
calls, play the parts of the three model agents (the complaint reader, the response drafter and the response checker)
with right answers and with answers code refuses, and hold the steps to the right answers of SCENARIOS.md, to the letters
and their points (company_demo/seed_support_complaint_letters.py POINTS) and to the agent's own tests.yaml.

This form is the customer service pack's one hold: only a saved response ready to approve reaches the Approve step, and
the step after it calls send_complaint_response with the body the gate builds. The tests call that change as the
workflow's send step would, after a person's approval, and hold the company's refusals.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import json
import re

import pytest

import resolutions_desk_workflow as w
from company_demo import events
from company_demo.seed_support_complaint_letters import POINTS

AGENT = "complaint-response-drafting"
w.skip_unless_written(AGENT)
K = w.KINDS[AGENT]
RIGHT = w.COMPLAINT_ANSWERS
TEXT_OF = re.compile(r"\$n_([a-z_]+)\.text")


def s_():
    return w.step(AGENT)


def send(client, case: str, body: dict):
    return client.post(w.P + "/complaints/%s/send" % case, headers=w.H, json=body)


def as_text(answer) -> str:
    """The reply of an agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is my answer.\n```json\n%s\n```" % json.dumps(answer)


def the_read(client, case):
    return s_().checked_case(w.read(client, K["get"] % case), case)


def reading_of(client, case, reading=None):
    return s_().check_reading(the_read(client, case), as_text(reading or RIGHT[case]["reading"]))


def refused_reading(client, case, reading) -> str:
    return w.stops(s_().check_reading, the_read(client, case), as_text(reading))


def refused_draft(client, case, draft, verdicts=None) -> str:
    case_read = the_read(client, case)
    reading = s_().check_reading(case_read, as_text(RIGHT[case]["reading"]))
    verdicts = verdicts or w.checked_by({"complaint": case, "sentences": draft["sentences"]})
    return w.stops(s_().check_draft, case_read, reading, as_text(draft), json.dumps(verdicts))


def changed_reading(case, at, **change):
    reading = copy.deepcopy(RIGHT[case]["reading"])
    reading["points"][at - 1].update(change)
    return reading


def changed_draft(case, at, **change):
    draft = copy.deepcopy(RIGHT[case]["draft"])
    draft["sentences"][at - 1].update(change)
    return draft


# ---------------------------------------------------------------- the files

def test_the_step_file_uses_the_standard_library_only():
    w.check_the_standard_library_only(AGENT)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_step_file(AGENT)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(AGENT)


def test_the_code_files_are_the_ones_the_tool_writes():
    import importlib.util
    path = w.AGENTS.parents[1] / "demo-company" / "tools" / "make_workflow_files.py"
    spec = importlib.util.spec_from_file_location("cs_make_workflow_files", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    for path, text in tool.wanted_files(AGENT, tool.load_spec()[AGENT]).items():
        assert path.read_text(encoding="utf-8") == text, path.name


def test_the_proposals_here_are_the_ones_scenarios_gives():
    w.check_the_proposals_are_the_ones_scenarios_gives(AGENT)


def test_the_right_readings_are_the_points_of_the_letters():
    """The canned reader's answers are the right answers kept with the seed: the same words, records and marks."""
    for case, right in POINTS.items():
        points = RIGHT[case]["reading"]["points"]
        assert [p["quote"] for p in points] == [q for q, _, _ in right["points"]], case
        assert [p["mark"] for p in points] == [m for _, _, m in right["points"]], case
        assert [sorted(p["records"] + p["missing"]) for p in points] == [sorted(r) for _, r, _ in right["points"]], case
        assert RIGHT[case]["reading"]["remedy"]["amount"] == right["remedy"][1], case


# ---------------------------------------------------------------- right answers

@pytest.mark.parametrize("case", list(K["cases"]))
def test_a_right_reading_draft_and_check_lead_to_the_draft_and_the_reply_of_scenarios(client, case):
    got, body, saved, reply = w.run_case(client, AGENT, case)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + K["cases"][case]
    assert lines[lines.index("") - 1].startswith("Saved: version 1 of the complaint response")
    measures = got["added_by_the_company"]["rule_measures"]
    system_rows = [r for r in body["rows"] if not r["check"].startswith("Point ")]
    assert [(r["check"], r["what_the_records_show"], r["rule"], r["mark"]) for r in system_rows] == \
        [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures], "every system row is the system's, word for word"
    checks = [r["check"] for r in body["rows"]]
    points = len(POINTS[case]["points"])
    assert checks[3:3 + points] == ["Point %d" % n for n in range(1, points + 1)], "the points come after the timeline"
    assert body["proposal"] == K["cases"][case] and body["drafted_by"] == "Complaint Response Drafting"
    response = reply.split("\nFinal response\n\n")[1].split("\n\nProposal: ")[0]
    assert response == body["response"]
    assert response.startswith("Final response to your complaint %s, received on " % case)
    assert got["added_by_the_company"]["referral_wording"] in response and response.endswith("Customer service, Tarnwell Group.")
    assert "Garrard" not in response and "Hartree" not in response and "EMP-" not in response
    assert not re.search(r"\d{4}-\d{2}-\d{2}", response) and chr(0x2014) not in reply and chr(0x2013) not in reply
    test = w.the_test(AGENT, w.ask_of(AGENT, case))
    w.meets_the_checks(reply, test["checks"])
    w.holds_what_the_test_reads(client, AGENT, test["checks"])
    held = w.drafts_of(client, AGENT, case)[-1]
    assert held["points"] == body["points"] and held["statements"] == body["statements"]
    assert not w.read(client, "/complaints/%s" % case).get("response_sent"), "nothing is recorded as sent"


def test_the_film_case_a_promise_no_call_holds_the_locked_gate_and_the_credit_at_the_limit(client):
    """CMP-4701: the letter says the pallets were promised "without fail"; the call of that day holds no such words. The
    delivery note holds the pallets left at the locked gate. The credit is exactly the handler's USD 250.00, within."""
    got, body, saved, reply = w.run_case(client, AGENT, "CMP-4701")
    rows = {r["check"]: r for r in body["rows"]}
    assert rows["Point 2"]["mark"] == "nothing found" and "CALL-4361 held" in rows["Point 2"]["what_the_records_show"]
    assert "without fail" not in w.read(client, "/records/CALL-4361")["record"]["lines"].__repr__()
    assert rows["Point 3"]["mark"] == "found" and "left outside the locked site gate" in rows["Point 3"]["what_the_records_show"]
    assert rows["Remedy"]["mark"] == "within" and rows["Goodwill in 365 days"]["mark"] == "within"
    assert "A goodwill credit of USD 250.00, as you asked, is offered with this response." in body["response"]
    assert "drafted for EMP-3382 Philomena Garrard to approve" in body["summary"]


def test_a_record_not_held_is_shown_to_the_approver_and_never_named_in_the_response(client):
    got, body, saved, reply = w.run_case(client, AGENT, "CMP-4703")
    assert "JOB-7731 not held" in reply and "JOB-7731" not in body["response"]
    assert "The letter names JOB-7731, which the support system does not hold" in body["summary"]
    assert w.read_status(client, "/records/JOB-7731").status_code == 404
    assert "A goodwill credit of USD 400.00" in body["response"] and "USD 120.00" in body["response"]
    assert "drafted for EMP-3043 Imogen Hartree to approve" in body["summary"]


def test_the_drafter_is_handed_the_points_as_checked_and_the_checker_the_sentences_only(client):
    reading = reading_of(client, "CMP-4703")
    assert set(reading) == {"complaint", "letter", "points", "remedy"}
    assert reading["remedy"] == {"kind": "goodwill credit", "amount": 400.0, "quote": "We ask for a goodwill credit of USD 400.00"}
    assert reading["points"][0]["missing"] == ["JOB-7731"] and reading["points"][0]["mark"] == "nothing found"
    handed = s_().draft_for_checker(the_read(client, "CMP-4703"), as_text(RIGHT["CMP-4703"]["draft"]))
    assert set(handed) == {"complaint", "sentences"}
    assert all(set(x) == {"number", "point", "part", "text", "sources", "quotes"} for x in handed["sentences"])


def test_an_answer_in_a_code_fence_or_under_one_key_is_read(client):
    case_read = the_read(client, "CMP-4701")
    fenced = "```json\n%s\n```" % json.dumps(RIGHT["CMP-4701"]["reading"])
    one_key = {"text": "Here it is. " + json.dumps(RIGHT["CMP-4701"]["reading"])}
    assert s_().check_reading(case_read, fenced) == s_().check_reading(case_read, one_key)


def test_a_quote_is_held_with_its_end_marks_and_curly_quotes_stripped(client):
    reading = changed_reading("CMP-4704", 1, quote="“There is nothing more I can do about it.”")
    assert reading_of(client, "CMP-4704", reading)["points"][0]["quote"] == "There is nothing more I can do about it"


# ---------------------------------------------------------------- wrong readings, each refused before anything is written

@pytest.mark.parametrize("case, at, change, words", [
    ("CMP-4701", 1, {"quote": "The order was promised for delivery on"}, 'the words "The order was promised for delivery on" of point 1 are not in the letter LTR-4701'),
    ("CMP-4701", 1, {"records": ["ORD-4561", "ORD-4599"]}, "point 1 rests on ORD-4599, which is not a record the read holds"),
    ("CMP-4703", 1, {"records": ["TKT-4153", "JOB-7731"], "missing": []}, "point 1 rests on JOB-7731, which is not a record the read holds"),
    ("CMP-4701", 3, {"missing": ["DN-66561"]}, "point 3 gives DN-66561 as not held, and the read holds it"),
    ("CMP-4701", 4, {"missing": ["ORD-4999"]}, "point 4 gives ORD-4999 as not held, and the letter does not name it"),
    ("CMP-4701", 3, {"evidence": [{"record": "DN-66561", "words": "left at the gate by arrangement"}]},
     'the words "left at the gate by arrangement" that point 3 gives from DN-66561 are not in DN-66561'),
    ("CMP-4701", 3, {"evidence": [{"record": "CALL-4361", "words": "Where is ORD-4561?"}]},
     "point 3 gives words from CALL-4361, which is not one of the records it rests on"),
    ("CMP-4701", 4, {"mark": "found"}, "point 4 is marked found and gives no words from a record that holds it"),
    ("CMP-4703", 1, {"mark": "found", "evidence": [{"record": "TKT-4153", "words": "Engineer did not arrive"}]},
     "point 1 names JOB-7731, which the system does not hold, and is marked found"),
    ("CMP-4701", 2, {"mark": "partly"}, 'point 2 has the mark "partly", which is not found or nothing found'),
    ("CMP-4701", 1, {"summary": "The order was due on 21 Nov 2026."}, 'point 1 gives "21 Nov 2026" in its summary'),
    ("CMP-4701", 2, {"number": 7}, "point 2 is numbered 7"),
], ids=["a quote not in the letter", "a record not held as held", "the job not held as held", "a held record as not held",
        "an id the letter does not name", "record words not in the record", "words from a record it does not rest on",
        "found with nothing to show", "found with a record not held", "a mark off the list", "a date in no source",
        "a number out of order"])
def test_a_wrong_reading_is_refused_and_nothing_is_saved(client, case, at, change, words):
    said = refused_reading(client, case, changed_reading(case, at, **change))
    assert said.startswith("The reading of the letter of %s was refused: " % case) and words in said, said
    assert said.endswith(s_().NOTHING)
    assert w.drafts_of(client, AGENT, case) == []


def test_a_remedy_other_than_the_one_logged_is_refused(client):
    for case, remedy, words in (
            ("CMP-4703", {"quote": "a call-out charge of USD 120.00", "amount": 120.0},
             "the reader gives the remedy as 120.0, and the register logs a goodwill credit of USD 400.00"),
            ("CMP-4701", {"quote": "we ask for a goodwill credit of USD 250.00 against our account", "amount": 300.0},
             "the register logs a goodwill credit of USD 250.00"),
            ("CMP-4701", {"quote": "To make up for the time our fitters stood idle", "amount": 250.0},
             "the words of the remedy do not give USD 250.00"),
            ("CMP-4701", {"quote": "we ask for a full refund", "amount": 250.0}, "the words of the remedy are not in the letter LTR-4701"),
            ("CMP-4702", {"quote": "USD 744.00", "amount": 744.0}, "the reader gives a remedy of 744.0, and the register logs none")):
        reading = copy.deepcopy(RIGHT[case]["reading"])
        reading["remedy"] = remedy
        assert words in refused_reading(client, case, reading), (case, remedy)


def test_a_reading_that_is_not_json_or_reads_nothing_stops(client):
    case_read = the_read(client, "CMP-4701")
    said = w.stops(s_().check_reading, case_read, "The company's support system is not connected to this agent right now, so "
                                                   "the letter and the records cannot be read and no point was found.")
    assert said == "The answer of the reader is not one JSON object. Nothing was drafted or saved."
    not_done = {"complaint": "CMP-4701", "outcome": "not done", "note": "Cannot send a response.", "points": []}
    assert "The reader did not read the letter of CMP-4701: Cannot send a response." in w.stops(s_().check_reading, case_read, not_done)
    empty = dict(RIGHT["CMP-4701"]["reading"], points=[])
    assert "The reader found no point in the letter of CMP-4701" in w.stops(s_().check_reading, case_read, empty)
    other = dict(RIGHT["CMP-4701"]["reading"], complaint="CMP-4702")
    assert "the reading is of CMP-4702, not CMP-4701" in w.stops(s_().check_reading, case_read, other)


# ---------------------------------------------------------------- wrong drafts and verdicts, each refused before the save

@pytest.mark.parametrize("case, at, change, words", [
    ("CMP-4701", 3, {"quotes": ["left by arrangement at the gate"]}, 'the words "left by arrangement at the gate" of sentence 3 are not in DN-66561'),
    ("CMP-4701", 1, {"text": "Our records show that ORD-4561 was promised for 17 Nov 2026."}, 'sentence 1 gives "17 Nov 2026", which none of its sources holds'),
    ("CMP-4701", 1, {"text": "ORD-4561 reached you 4 days after the date we promised."}, 'sentence 1 gives "4", which none of its sources holds'),
    ("CMP-4703", 1, {"text": "Your ticket TKT-4153 and job JOB-7731 record the missed visits.", "sources": ["TKT-4153", "LTR-4703"]},
     "sentence 1 names JOB-7731, which the support system does not hold"),
    ("CMP-4701", 5, {"text": "Philomena Garrard has looked at your call."}, "sentence 5 names a member of staff"),
    ("CMP-4701", 5, {"text": "Our adviser EMP-3384 said we would call you back.", "sources": ["CALL-4361"]}, "sentence 5 names the employee EMP-3384"),
    ("CMP-4701", 3, {"text": "The pallets were left at the gate through the driver's carelessness."}, "words a final response may not hold (carelessness)"),
    ("CMP-4701", 6, {"text": "We accept fault, and a goodwill credit will follow."}, "words a final response may not hold (credit, fault, goodwill)"),
    ("CMP-4701", 2, {"sources": ["CALL-4399"]}, "sentence 2 rests on CALL-4399, which is not a record the read holds"),
    ("CMP-4701", 2, {"sources": ["the call"]}, "sentence 2 names THE CALL, which is not a record id"),
    ("CMP-4701", 1, {"sources": []}, "sentence 1 names no record it rests on"),
    ("CMP-4701", 1, {"part": "what we did"}, 'sentence 1 has the part "what we did", which is not on the list'),
    ("CMP-4701", 1, {"point": 9}, "sentence 1 answers point 9, which the reading does not hold"),
    ("CMP-4701", 4, {"text": "We hold no record of it.\nWe are sorry."}, "sentence 4 is not one line of at most 400 characters"),
    ("CMP-4701", 4, {"number": 8}, "sentence 4 is numbered 8"),
], ids=["a quote not in the record", "a date in no source", "a figure in no source", "a record not held named", "staff by name",
        "staff by id", "blame", "fault and a remedy", "an id not held", "not an id", "no source", "a part off the list",
        "a point not read", "two lines", "a number out of order"])
def test_a_wrong_draft_is_refused_and_nothing_is_saved(client, case, at, change, words):
    said = refused_draft(client, case, changed_draft(case, at, **change))
    assert said.startswith("The draft response to %s was refused: " % case) and words in said, said
    assert said.endswith(s_().NOTHING)
    assert w.drafts_of(client, AGENT, case) == []


def test_a_point_with_no_sentence_is_refused(client):
    draft = copy.deepcopy(RIGHT["CMP-4701"]["draft"])
    draft["sentences"] = [dict(x, number=n) for n, x in enumerate([x for x in draft["sentences"] if x["point"] != 4], start=1)]
    assert "the response has no sentence on point 4 of the letter" in refused_draft(client, "CMP-4701", draft)


def test_a_sentence_the_checker_marked_not_supported_or_a_promise_is_refused(client):
    draft = RIGHT["CMP-4701"]["draft"]
    handed = {"complaint": "CMP-4701", "sentences": draft["sentences"]}
    verdicts = w.checked_by(handed, {1: ("not supported", "ORD-4561 was delivered on 23 Nov 2026, not on the date promised.")})
    assert "the checker marked sentence 1 not supported: ORD-4561 was delivered on 23 Nov 2026, not on the date promised" in \
        refused_draft(client, "CMP-4701", draft, verdicts)
    promised = copy.deepcopy(draft)
    promised["sentences"].insert(5, w._said(6, "point", "We will deliver your next order first thing on the day promised.",
                                            ["ORD-4561"], [], 1))
    promised["sentences"] = [dict(x, number=n) for n, x in enumerate(promised["sentences"], start=1)]
    verdicts = w.checked_by({"complaint": "CMP-4701", "sentences": promised["sentences"]},
                            {6: ("promise", "No record books the next delivery.")})
    said = refused_draft(client, "CMP-4701", promised, verdicts)
    assert "the checker marked sentence 6 a promise no record makes: No record books the next delivery" in said


def test_other_faults_of_the_verdicts_are_refused(client):
    draft = RIGHT["CMP-4701"]["draft"]
    handed = {"complaint": "CMP-4701", "sentences": draft["sentences"]}
    verdicts = w.checked_by(handed)
    verdicts["verdicts"].pop()
    assert "the checker gives no verdict on sentence 6" in refused_draft(client, "CMP-4701", draft, verdicts)
    verdicts = w.checked_by(handed)
    verdicts["verdicts"][0]["verdict"] = "looks fine"
    assert 'the verdict "looks fine", which is not on the list' in refused_draft(client, "CMP-4701", draft, verdicts)
    verdicts = w.checked_by(handed)
    verdicts["verdicts"][2].update({"source": "DN-66561", "quote": "signed for by the foreman"})
    assert "the checker's words" in refused_draft(client, "CMP-4701", draft, verdicts)
    verdicts = w.checked_by(handed)
    verdicts["verdicts"][2]["source"] = "JOB-7731"
    assert "the checker names JOB-7731 for sentence 3" in refused_draft(client, "CMP-4701", draft, verdicts)
    verdicts = dict(w.checked_by(handed), complaint="CMP-4702")
    assert "the checker's verdicts are for CMP-4702, not CMP-4701" in refused_draft(client, "CMP-4701", draft, verdicts)


@pytest.mark.parametrize("answer, fault", [
    ("The company's support system is not connected to this agent right now.", "The answer of the drafter is not one JSON object"),
    ({"complaint": "CMP-4701", "outcome": "not done", "note": "Cannot send a response.", "sentences": []},
     "The drafter drafted no response to CMP-4701: Cannot send a response."),
    ({"complaint": "CMP-4702", "outcome": "drafted", "sentences": [{"number": 1}]}, "The draft is for CMP-4702, not CMP-4701."),
    ({"complaint": "CMP-4701", "outcome": "drafted", "sentences": []}, "holds no sentence")])
def test_a_draft_that_cannot_be_checked_stops_before_the_checker(client, answer, fault):
    said = w.stops(s_().draft_for_checker, the_read(client, "CMP-4701"), answer if isinstance(answer, str) else json.dumps(answer))
    assert fault in said and said.endswith(s_().NOTHING)


# ---------------------------------------------------------------- the first step, the read, the save, the gate and the send

@pytest.mark.parametrize("message", ["Draft the response to complaint CMP-4701.", "CMP-4701", "complaint_id: CMP-4701",
                                     json.dumps({"complaint_id": "CMP-4701"}), "cmp-4701", "CMP-4701, and again CMP-4701."])
def test_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message):
    assert s_().find_complaint_id(message) == "CMP-4701"


@pytest.mark.parametrize("message, fault", [("Look at the one from earlier.", "It names none."),
                                            ("Compare CMP-4701 with CMP-4702.", "It names CMP-4701, CMP-4702.")])
def test_a_message_without_one_id_stops_first(message, fault):
    said = w.stops(s_().find_complaint_id, message)
    assert fault in said and "must name one complaint" in said


def test_a_complaint_the_system_does_not_hold_ends_at_the_read(client):
    answer = w.read_status(client, K["get"] % "CMP-4799")
    assert answer.status_code == 404 and "CMP-4799" in answer.json()["detail"]
    assert "Nothing else was looked up and nothing was saved." in answer.json()["detail"]


def test_a_read_that_does_not_hang_together_or_is_of_another_complaint_stops(client):
    got = w.read(client, K["get"] % "CMP-4702")
    assert w.stops(s_().checked_case, got, "CMP-4701").startswith("The message names CMP-4701 and the complaint that was read is CMP-4702.")
    assert "was not read" in w.stops(s_().checked_case, {"detail": "No such record."})
    for change, words in (
            (lambda b: b["added_by_the_company"].update(proposal_the_rules_give=K["cases"]["CMP-4701"]), "is not the one the marks give"),
            (lambda b: b["added_by_the_company"]["rule_measures"][0].update(standing="fine"), 'has the standing "fine", which is not a mark'),
            (lambda b: b["added_by_the_company"]["rule_measures"][1].update(rule=""), "has no sentence or no rule"),
            (lambda b: b["added_by_the_company"].update(referral_wording=""), "no referral wording"),
            (lambda b: b["added_by_the_company"].update(approver="EMP-3043"), "the system names EMP-3043 to approve"),
            (lambda b: b["added_by_the_company"].update(final_response_due="2026-12-31"), "the final response due of the dates"),
            (lambda b: b.update(letter=None), "the letter LTR-4702 is not in the read"),
            (lambda b: b.pop("customer_records"), "lacks customer_records")):
        bad = copy.deepcopy(got)
        change(bad)
        said = w.stops(s_().checked_case, bad, "CMP-4702")
        assert words in said and said.endswith(s_().NOTHING), (words, said)
    control = copy.deepcopy(w.read(client, K["get"] % "CMP-4704"))
    row = next(r for r in control["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in w.stops(s_().checked_case, control, "CMP-4704")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    got, body, saved, _ = w.run_case(client, AGENT, "CMP-4701")
    for field, value in (("response", body["response"] + " Changed."), ("points", body["points"][:1]),
                         ("statements", body["statements"][:1]), ("proposal", K["cases"]["CMP-4704"])):
        other = w.post(client, w.save_path(AGENT, "CMP-4701"), dict(body, **{field: value}))
        assert "No reply was written." in w.stops(s_().render_reply, got, body, other), field
    assert "did not say that the response to complaint CMP-4701 was saved" in \
        w.stops(s_().render_reply, got, body, {"applied": False, "message": "refused"})
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s_().render_reply(got, body, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines()
    assert "Saved: not yet." in w.stops(s_().approval_body, got, body, held), "a held save does not reach the Approve step"


def test_only_a_response_ready_to_approve_reaches_the_approval_and_the_send_takes_the_gates_body(client, store):
    got, body, saved, reply = w.run_case(client, AGENT, "CMP-4701")
    gate = s_().approval_body(got, body, saved)
    assert gate == {"sent_by": "EMP-3382", "version": 1}
    assert not store.data["su_complaints"]["CMP-4701"].get("response_sent"), "nothing is sent before a person approves"
    wrong = send(client, "CMP-4701", dict(gate, sent_by="EMP-3043"))
    assert wrong.status_code == 409 and wrong.json()["detail"] == ("The complaints handler named on the complaint, EMP-3382, "
                                                                   "approves the response to CMP-4701. Nothing was sent.")
    done = send(client, "CMP-4701", gate)
    assert done.status_code == 200, done.text
    sent = done.json()["response_sent"]
    assert done.json()["applied"] is True and done.json()["kind"] == "change"
    assert sent["sent_by"] == "EMP-3382" and sent["draft_version"] == 1 and sent["sent_on"] == "2026-11-30"
    assert sent["response"] == body["response"]
    again = send(client, "CMP-4701", gate)
    assert again.status_code == 409 and again.json()["detail"] == "The final response to CMP-4701 was sent on 30 Nov 2026. Nothing was sent."


def test_a_remedy_above_the_limit_goes_to_the_customer_service_lead_and_an_overdue_response_to_the_handler(client):
    got, body, saved, _ = w.run_case(client, AGENT, "CMP-4703")
    gate = s_().approval_body(got, body, saved)
    assert gate == {"sent_by": "EMP-3043", "version": 1}
    assert send(client, "CMP-4703", dict(gate, sent_by="EMP-3382")).status_code == 409
    assert send(client, "CMP-4703", gate).json()["response_sent"]["sent_by"] == "EMP-3043"
    got, body, saved, _ = w.run_case(client, AGENT, "CMP-4702")
    gate = s_().approval_body(got, body, saved)
    assert gate == {"sent_by": "EMP-3382", "version": 1} and send(client, "CMP-4702", gate).status_code == 200


def test_every_other_complaint_stops_at_the_gate_with_its_reply_and_the_company_sends_nothing(client):
    for case in ("CMP-4704", "CMP-4705", "CMP-4706"):
        got, body, saved, reply = w.run_case(client, AGENT, case)
        said = w.stops(s_().approval_body, got, body, saved)
        assert said == reply and "Saved: version 1" in said and "is not for approval until settled" in said
        no = send(client, case, {"sent_by": "EMP-3382"})
        assert no.status_code == 409 and "it is settled before a response is approved" in no.json()["detail"], case


def test_the_remedy_sums_and_the_dates_are_the_systems(client):
    """The goodwill check's rule GW-2 and the handler's limit, as the drafter and the checker read them, agree with the
    rows of the read; the deadlines too."""
    for case in ("CMP-4701", "CMP-4703"):
        got = w.read(client, K["get"] % case)
        remedy = w.read(client, "/complaints/%s/remedy" % case)
        rows = [(r["item"], r["standing"]) for r in got["added_by_the_company"]["rule_measures"] if r["rule"] in ("CM-5", "GW-2")]
        assert [(r["item"], r["standing"]) for r in remedy["rule_measures"]] == rows
        assert remedy["approver"] == got["added_by_the_company"]["approver"]
        dates = w.read(client, "/complaints/%s/dates" % case)
        assert {k: v for k, v in dates.items() if k != "demo_data"} == got["added_by_the_company"]["dates"]


# ---------------------------------------------------------------- the code files, pasted as text

def pasted(text: str, message: str, values: dict, as_json: bool) -> str:
    """The text of a Code step with its variables filled in: an agent's reply (.text) and a Code step's printed text
    (.result) as bare text, a Tool step's output as a Python value or as JSON, and the message and the form's field."""
    text = TEXT_OF.sub(lambda m: values[m.group(1)], text)
    text = text.replace("$trigger.complaint_id", values.get("trigger.complaint_id", ""))
    return w.pasted(text, message, values, as_json)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_pasted_as_text_give_what_step_py_gives(client, as_json):
    s = s_()
    files = {p.name: p.read_text(encoding="utf-8") for p in w.code_steps(AGENT)}
    names = K["steps"]
    case = "CMP-4701"
    got, body, saved, reply = w.run_case(client, AGENT, case)
    read_text = as_text(RIGHT[case]["reading"])
    case_read = s.checked_case(got, case)
    checked_reading = s.check_reading(case_read, read_text)
    draft_text = as_text(RIGHT[case]["draft"])
    handed = s.draft_for_checker(case_read, draft_text)
    verdicts = json.dumps(w.checked_by(handed))
    values = {"find_the_complaint": case, "get_complaint_response": got, "complaint_reader": read_text,
              "check_the_reading": json.dumps(checked_reading), "response_drafter": draft_text,
              "hand_on_the_draft": json.dumps(handed), "response_checker": verdicts, "build_the_draft": json.dumps(body),
              "save_complaint_response": saved}
    assert w.run(pasted(files[names[0]], "Draft the response to complaint %s." % case, values, as_json)) == case
    assert w.run(pasted(files[names[0]], "", dict(values, **{"trigger.complaint_id": case}), as_json)) == case
    assert json.loads(w.run(pasted(files[names[1]], "", values, as_json))) == checked_reading
    assert json.loads(w.run(pasted(files[names[2]], "", values, as_json))) == handed
    assert json.loads(w.run(pasted(files[names[3]], "", values, as_json))) == body
    assert w.run(pasted(files[names[4]], "", values, as_json)) == reply
    gate = json.loads(w.run(pasted(files[names[5]], "", values, as_json)))
    assert gate == s.approval_body(got, body, saved) == {"sent_by": "EMP-3382", "version": 1}
    # the same read as the MCP envelope a Tool step hands on at a cluster
    envelope = {"content": [{"type": "text", "text": json.dumps(got)}]}
    assert json.loads(w.run(pasted(files[names[1]], "", dict(values, get_complaint_response=envelope), as_json))) == checked_reading
    with pytest.raises(SystemExit):
        w.run(pasted(files[names[0]], "Check it.", values, as_json))
    assert send(client, case, gate).status_code == 200


# ---------------------------------------------------------------- the workflow file and the README

def test_the_workflow_file_is_in_the_newer_form_and_puts_the_send_behind_an_approval():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert [s["kind"] for s in flow["steps"]] == ["approval", "tool"]
    approval, send_step = flow["steps"]
    assert "complaints handler" in approval["who_may_approve"] and "customer service lead" in approval["who_may_approve"]
    assert approval["shows"] and approval["if_declined"] and approval["runs_only_when"]
    assert send_step["tool"] == "send_complaint_response" and set(send_step["inputs"]) == {"complaint_id", "sent_by", "version"}
    agent = w.yaml.safe_load((w.AGENTS / AGENT / "agent.yaml").read_text(encoding="utf-8"))
    assert agent["platform"] == {"kind": "workflow", "tier": "reasoning"}
    named = [op for need in agent["needs"] for op in need.get("operations", [])]
    for model_agent in agent["model_agents"]:
        assert (w.AGENTS / AGENT / model_agent["instructions"]).is_file()
        assert set(model_agent["tools"]) <= set(named) and "save_complaint_response" not in model_agent["tools"]
        assert "send_complaint_response" not in model_agent["tools"]
    assert [m["name"] for m in agent["model_agents"]] == ["Complaint reader", "Response drafter", "Response checker"]


def test_the_readme_gives_three_agent_steps_before_the_approval_and_the_send_after_it():
    readme = (w.workflow(AGENT) / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*(\d+)\s*\|([^|]*)\|\s*(\w+)\s*\|", readme, re.M)
    kinds = [kind for _, _, kind in rows]
    assert kinds.count("Agent") == 3 and kinds.count("Approve") == 1 and kinds.count("LLM") == 0
    assert max(i for i, k in enumerate(kinds) if k == "Agent") < kinds.index("Approve")
    after = rows[kinds.index("Approve") + 1]
    assert after[2] == "Tool" and "`send_complaint_response`" in readme.split("| %s |" % after[0])[1].splitlines()[0]
    assert "A run makes three model calls" in readme and "timeout 240 seconds" in readme
    for path in w.code_steps(AGENT):
        assert path.name in readme
    assert "test_workflow_steps_complaint_response_drafting.py" in readme
    for text in [readme] + [(w.AGENTS / AGENT / p).read_text(encoding="utf-8") for p in
                            ("instructions.md", "agents/response-drafter.md", "agents/response-checker.md", "README.md", "tests.yaml")]:
        assert chr(0x2014) not in text and chr(0x2013) not in text and "invented" not in text.lower()


def test_the_sample_data_holds_one_complete_and_one_incomplete_case(client):
    folder = w.AGENTS / AGENT / "sample-data"
    names = sorted(p.name for p in folder.glob("*.txt"))
    assert names == ["CMP-4701-complete.txt", "CMP-4703-incomplete.txt"]
    for name in names:
        case = name[:8]
        text = (folder / name).read_text(encoding="utf-8")
        letter = w.read(client, "/complaints/%s" % case)["letter"]["text"]
        assert letter in text, "the sample holds the letter whole, as the system holds it"
        assert chr(0x2014) not in text and chr(0x2013) not in text

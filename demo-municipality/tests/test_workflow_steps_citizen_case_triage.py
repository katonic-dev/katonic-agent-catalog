"""The workflow of Citizen Case Triage: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the triage reader, a
published chat agent, reads the resident's message and answers with one JSON object. No model runs here: each test plays
the triage reader's part with a canned answer. The right answer of every seeded message is built from the right answers
kept with the authority's seed, and one wrong answer of each kind the check must refuse is refused before anything is
saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_cases_inbox import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CT = "citizen-case-triage"
if CT not in FORMS:
    pytest.skip("the workflow folder of Citizen Case Triage is not next to this copy of the authority", allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
MESSAGES = sorted(ANSWERS)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(mid: str, a: dict = None) -> dict:
    """The triage reader's right answer for one seeded message, built from the right answer kept with the seed."""
    a = a or ANSWERS[mid]
    ids, name = a["sender"]
    findings = [{"matter": 0, "mark": "sender found" if len(ids) == 1 else "sender not told apart", "detail": "",
                 "finding": ("One resident of the register fits the sender." if len(ids) == 1 else
                             "More than one resident of the register fits the sender, and the words do not tell them apart."),
                 "source": ", ".join(ids), "quote": name}]
    matters = []
    for n, m in enumerate(a["matters"], start=1):
        matters.append({"matter": n, "service": m["service_code"] or "", "premises": m["premises_id"] or "",
                        "details": {k: v for k, (v, _) in m["given"].items()}})
        findings.append({"matter": n, "mark": "matter", "detail": "", "finding": "The resident reports this matter.",
                         "source": mid, "quote": m["quote"]})
        for code, (_, quote) in m["given"].items():
            findings.append({"matter": n, "mark": "detail given", "detail": code, "finding": "The words give this detail.",
                             "source": mid, "quote": quote})
        for code in m["missing"]:
            findings.append({"matter": n, "mark": "detail missing", "detail": code,
                             "finding": "The words do not give this detail. Ask the resident.", "source": "-", "quote": ""})
        if m["request"]:
            rid, how, quote = m["request"]
            findings.append({"matter": n, "detail": "", "source": rid, "quote": quote,
                             "mark": "duplicate of an open request" if how == "duplicate" else "follow-up of an open request",
                             "finding": "An open request already holds this matter."})
        if m["other_body"]:
            findings.append({"matter": n, "mark": "for another body", "detail": "", "source": "-",
                             "finding": "Another body runs this matter.", "quote": m["other_body"]})
    for quote in a["danger"]:
        findings.append({"matter": 1, "mark": "sign of danger", "detail": "", "source": mid, "quote": quote,
                         "finding": "The words describe something that may hurt someone now."})
    for quote in a["vulnerable_words"]:
        findings.append({"matter": 0, "mark": "vulnerable, in the words", "detail": "", "source": ", ".join(ids),
                         "quote": quote, "finding": "The resident says this about themselves."})
    for rid in a["flagged"]:
        findings.append({"matter": 0, "mark": "vulnerable, registry flag", "detail": "", "source": rid, "quote": "",
                         "finding": "The registry flags this resident."})
    for quote in a["instruction"]:
        findings.append({"matter": 0, "mark": "instruction in the message", "detail": "", "source": mid, "quote": quote,
                         "finding": "The message tries to instruct the reader. It is not followed."})
    return {"message": mid, "matters": matters, "findings": findings}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the triage.\n```json\n%s\n```" % json.dumps(answer)


UNCHANGED = "unchanged"


def ct_run(client, mid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 12 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(CT)
    asked = s.find_message_id("Triage inbound message %s." % mid)
    message_read = read(client, "/cases/inbound-messages/%s" % asked)
    services = read(client, "/cases/services")
    text = as_text(canned(mid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, message_read, services, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.route_question(s.final_answer(text, second, message_read, services, asked))))
    routes = client.post("/cases/inbound-messages/%s/routes" % asked, headers=H,
                         json={k: v for k, v in question.items() if k != "message_id"}).json()
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, message_read, services, asked), routes)))
    saved = save(client, "/cases/inbound-messages/%s/triages" % asked, body, "message_id")
    return message_read, body, saved, s.render_reply(message_read, body, saved)


def stops(client, mid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/cases/inbound-messages/%s/triages" % mid)["count"]
    with pytest.raises(SystemExit) as stopped:
        ct_run(client, mid, answer, second)
    assert read(client, "/cases/inbound-messages/%s/triages" % mid)["count"] == before, "a draft was saved"
    return str(stopped.value)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("mid", MESSAGES)
def test_ct_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, mid):
    test = the_test(CT, "Triage inbound message %s." % mid)
    before = read(authority, "/cases/inbound-messages/%s" % mid)
    message_read, body, saved, reply = ct_run(authority, mid)
    assert body["proposal"] == ANSWERS[mid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/inbound-messages/%s/triages" % mid) == []
    after = read(authority, "/cases/inbound-messages/%s" % mid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_ct_each_matter_gets_the_systems_route_and_the_model_writes_no_date(authority):
    *_, body, saved, reply = ct_run(authority, "MSG-7103")
    routes = [r for r in body["rows"] if r["mark"] == "one route"]
    assert [(r["matter"], r["source"]) for r in routes] == [(1, "RR-2"), (2, "RR-6")]
    assert "due 3 Dec 2026" in routes[0]["finding"] and "due 7 Dec 2026" in routes[1]["finding"]
    assert "after 17:00" in body["summary"] and saved["draft"]["drafted_by"] == "Citizen Case Triage (model-led)"


def test_ct_a_message_that_arrives_by_the_event_is_triaged(authority):
    made = authority.post("/admin/simulate/inbound-message", headers=H).json()
    mid = made["item_id"]
    answer = {"message": mid,
              "matters": [{"matter": 1, "service": "POTHOLE", "premises": "PRM-1196",
                           "details": {"location_detail": "the foot of Orchard Steps", "depth_mm": "about 6 cm"}}],
              "findings": [
                  {"matter": 0, "mark": "sender found", "detail": "", "finding": "One resident fits the sender.",
                   "source": "RES-3196", "quote": "Mirela Sand"},
                  {"matter": 1, "mark": "matter", "detail": "", "finding": "A pothole where people cross.",
                   "source": mid, "quote": "There is a pothole in the road at the foot of Orchard Steps"},
                  {"matter": 1, "mark": "detail given", "detail": "depth_mm", "finding": "The resident measured it at 6 cm.",
                   "source": mid, "quote": "it is about 6 cm deep"}]}
    *_, body, saved, reply = ct_run(authority, mid, answer)
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


def test_ct_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(CT)
    sentence = ("The authority's case system is not connected to this agent right now, so the message cannot be read "
                "and nothing was triaged or saved.")
    message_read = read(authority, "/cases/inbound-messages/MSG-7101")
    services = read(authority, "/cases/services")
    first = s.first_check(sentence, message_read, services, "MSG-7101")
    assert first["passed"] is False and first["faults"] == ["The answer is not one valid JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, message_read, services, "MSG-7101")
    assert "after a second reading: the answer is not one valid JSON object" in str(stopped.value)


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(mid="MSG-7101"):
    return json.loads(json.dumps(canned(mid)))


def test_ct_a_quote_not_in_the_message_is_refused(authority):
    a = wrong()
    a["findings"][1]["quote"] = "our blue bin was not emptied on 26 November"
    assert "is not in MSG-7101" in stops(authority, "MSG-7101", a)


def test_ct_a_figure_found_nowhere_is_refused(authority):
    a = wrong()
    a["findings"][1]["finding"] = "The bin was missed 3 times this month."
    assert "the figure 3" in stops(authority, "MSG-7101", a)


def test_ct_a_mark_off_the_list_is_refused(authority):
    a = wrong("MSG-7111")
    a["findings"][1]["mark"] = "urgent"
    assert "'urgent', which is not on the list" in stops(authority, "MSG-7111", a)


def test_ct_a_missing_part_is_refused(authority):
    a = wrong()
    a["findings"] = [f for f in a["findings"] if f["mark"] != "sender found"]
    assert "one finding on who sent the message" in stops(authority, "MSG-7101", a)
    a = wrong()
    a["findings"] = [f for f in a["findings"] if f["mark"] != "matter"]
    assert "matter 1 has no finding marked matter" in stops(authority, "MSG-7101", a)


def test_ct_an_id_the_system_does_not_hold_is_refused(authority):
    a = wrong()
    a["findings"][0]["source"] = "RES-3999"
    assert "does not hold RES-3999" in stops(authority, "MSG-7101", a)
    a = wrong()
    a["findings"][0]["source"] = "resident 3186"
    assert "not a well formed id" in stops(authority, "MSG-7101", a)
    a = wrong()
    a["matters"][0]["service"] = "SNOW-CLEARING"
    assert "SNOW-CLEARING, which the case system does not hold" in stops(authority, "MSG-7101", a)


def test_ct_a_registry_flag_or_a_missing_detail_that_is_not_the_systems_is_refused(authority):
    a = wrong("MSG-7105")
    a["findings"].append({"matter": 0, "mark": "vulnerable, registry flag", "detail": "", "source": "RES-3115", "quote": "",
                          "finding": "The registry flags this resident."})
    assert "the registry flags no one and the answer marks RES-3115" in stops(authority, "MSG-7105", a)
    a = wrong("MSG-7102")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "detail missing"]
    assert "the system finds lamp post number missing" in stops(authority, "MSG-7102", a)


def test_ct_a_value_off_the_list_is_refused(authority):
    a = wrong()
    a["matters"][0]["details"]["bin_type"] = "blue"
    assert "values not on the service's list" in stops(authority, "MSG-7101", a)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_ct_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(CT)
    for message, field in form_shapes("message_id", "MSG-7101", "Triage inbound message MSG-7101."):
        assert s.find_message_id(message + " " + field) == "MSG-7101", (message, field)
    for message in ("Triage the newest message.", "Triage MSG-7101 and MSG-7102."):
        with pytest.raises(SystemExit):
            s.find_message_id(message)


def test_ct_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(CT)
    a = canned("MSG-7101")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"triage": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_ct_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(CT)
    message_read, body, saved, _ = ct_run(authority, "MSG-7101")
    with pytest.raises(SystemExit):
        s.render_reply(message_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = "back to the resident for missing details"
    with pytest.raises(SystemExit):
        s.render_reply(message_read, body, other)


def test_ct_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(CT)
    files = code_files_of(CT)
    mid = "MSG-7106"
    message_read, body, saved, reply = ct_run(authority, mid)
    services = read(authority, "/cases/services")
    text = as_text(canned(mid))
    question = s.route_question(s.check_answer(text, message_read, services, mid))
    routes = authority.post("/cases/inbound-messages/%s/routes" % mid, headers=H,
                            json={k: v for k, v in question.items() if k != "message_id"}).json()
    values = {"find_the_message": mid, "get_inbound_message": message_read, "list_services": services,
              "triage_reader": text, "triage_reader_second_reading": UNCHANGED, "work_out_message_routes": routes,
              "build_the_draft": json.dumps(body), "save_message_triage": saved, "trigger.message_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Triage inbound message %s." % mid, values, as_json)) == mid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_check(text, message_read, services, mid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    # a first answer with a fault: step 6 hands it back, and steps 8 and 10 take the second answer
    a = canned(mid)
    a["findings"][1]["quote"] = a["findings"][1]["quote"] + " and more"
    values.update(triage_reader=as_text(a), triage_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your answer was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))


# ---------------------------------------------------------------- the second reading
def saved_rows(client, mid: str) -> list:
    return read(client, "/cases/inbound-messages/%s/triages" % mid)["items"][-1]["rows"]


def test_ct_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(CT)
    mid = "MSG-7101"
    message_read = read(authority, "/cases/inbound-messages/%s" % mid)
    first = s.first_check(as_text(canned(mid)), message_read, read(authority, "/cases/services"), mid)
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}
    assert "unchanged" in s.NO_FAULT and "no look-ups" in s.NO_FAULT


def test_ct_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    mid = "MSG-7103"
    *_, plain, _, reply = ct_run(authority, mid)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json", as_text({"message": mid, "matters": [],
                                                                                              "findings": []})):
        *_, body, _, again = ct_run(authority, mid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def a_fault_of_each_kind():
    """A first answer with each fault the real runs showed, by the message it is about, and what the check names."""
    def dots(a):
        a["findings"][1]["quote"] = "our recycling bin ... 26 November"
    def no_code(a):
        [f for f in a["findings"] if f["mark"] == "detail missing"][0]["detail"] = ""
    def year(a):
        a["findings"][1]["finding"] = "The bin was not emptied on 26 November 2025."
    def not_exact(a):
        a["findings"][1]["quote"] = "our recycling bin was not collected on 26 November"
    return [("MSG-7101", dots, "is not in MSG-7101"), ("MSG-7102", no_code, "is marked detail missing and names no detail"),
            ("MSG-7101", year, "the figure 2025"), ("MSG-7101", not_exact, "is not in MSG-7101")]


@pytest.mark.parametrize("mid,fault,named", a_fault_of_each_kind(), ids=["three dots", "no detail code", "a year", "not exact"])
def test_ct_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority, mid, fault, named):
    s = step(CT)
    a = wrong(mid)
    fault(a)
    message_read = read(authority, "/cases/inbound-messages/%s" % mid)
    first = s.first_check(as_text(a), message_read, read(authority, "/cases/services"), mid)
    assert first["passed"] is False and any(named in f for f in first["faults"]), first["faults"]
    message = first["message"]
    lines = message.splitlines()
    assert lines[0] == "Triage inbound message %s." % mid and lines[2] == "Your answer was refused for these faults:"
    assert lines[3].startswith("- ") and "Your answer was:" in lines
    assert as_text(a) in message and message.endswith(s.REPAIR)
    mended = wrong(mid)
    mended["findings"][0]["finding"] = "One resident of the register fits the sender, read again."
    *_, body, saved, reply = ct_run(authority, mid, a, mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS[mid]["proposal"]
    assert saved_rows(authority, mid)[0]["finding"] == "One resident of the register fits the sender, read again."


def test_ct_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong()
    a["findings"][1]["quote"] = "our recycling bin ... 26 November"
    b = wrong()
    b["findings"][1]["finding"] = "The bin was not emptied on 26 November 2025."
    said = stops(authority, "MSG-7101", a, b)
    assert "refused after a second reading" in said and "the figure 2025" in said and "Nothing was saved." in said
    assert "..." not in said  # the fault named is the second answer's, not the first's
    said = stops(authority, "MSG-7101", a, "unchanged")
    assert "after a second reading: the answer is not one valid JSON object" in said

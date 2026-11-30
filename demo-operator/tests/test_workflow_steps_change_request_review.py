"""The workflow of Change Request Review: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

CRR = "change-request-review"
REQUESTS = ("CHG-9001", "CHG-9002", "CHG-9003", "CHG-9004", "CHG-9005", "CHG-9006", "CHG-9007", "CHG-9008")
WORKED_ON = {("CHG-9006-MOP step 3", "RES-2041")}   # the one step of the cases that does work on equipment the request does not name


def crr_right_answer(question: dict) -> dict:
    """The answer a careful reader gives. Step 3 of CHG-9006-MOP restarts RES-2041; every other step that names other
    equipment only confirms or checks it. The notice is read from the request's own first sentence."""
    s = step(CRR)
    steps = [{"step_ref": x["step_ref"], "equipment_id": x["equipment_id"],
              "mark": s.WORKS if (x["step_ref"], x["equipment_id"]) in WORKED_ON else s.ONLY_CHECKS} for x in question["steps"]]
    notice = question["customer_notice"]
    if notice:
        first = notice["text"].split(".")[0] + "."
        mark = s.NOT_PLANNED if first.startswith("Not planned") else s.PLANNED if first.startswith("Planned") else s.NOT_SAID
        notice = {"mark": mark, "says": "" if mark == s.NOT_SAID else first}
    return {"change_id": question["change_id"], "steps": steps, "customer_notice": notice}


def crr_reads(client, change_id):
    return read(client, "/change/requests/%s" % change_id), read(client, "/change/rules")


def crr_run(client, change_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(CRR)
    asked = s.find_change_id("Check change request %s against the change rules." % change_id)
    change, rules = crr_reads(client, asked)
    question = s.prepare(change, rules, asked)
    judged = s.check_answer(change, rules, answer if answer is not None else crr_right_answer(question))
    body = s.save_body(change, rules, judged)
    saved = client.post("/change/requests/%s/reviews" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return change, rules, judged, body, saved.json(), s.render_reply(change, rules, judged, saved.json())


def held(change):
    """The request as it stands, without the count of drafts on file."""
    return {k: v for k, v in change.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("change_id", REQUESTS)
def test_crr_a_right_answer_passes_the_checks_of_its_test(client, change_id):
    tests = [t for t in agent_tests(CRR) if t.get("input") == "Check change request %s against the change rules." % change_id
             and t["given"] == "operator_connected"]
    assert len(tests) == 1, change_id
    change, rules, judged, body, saved, reply = crr_run(client, change_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    reviews = read(client, "/change/requests/%s/reviews" % change_id)["items"]
    assert len(reviews) == 1 and reviews[-1]["version"] == saved["draft"]["version"]
    assert reviews[-1]["rows"] == body["rows"] and reviews[-1]["proposal"] == body["proposal"]
    assert held(read(client, "/change/requests/%s" % change_id)) == held(change), "the request changed"
    assert [r["rule_id"] for r in body["rows"]] == ["CR-%d" % n for n in range(1, 10)]


def test_crr_code_finds_the_id_the_chat_agent_misread(client):
    """On a cluster the chat agent read RES-2041 in step 3 as RES-2014 every run. Here code compares the ids character
    for character: the model is asked about RES-2041 only, and the row quotes the step from the record."""
    s = step(CRR)
    change, rules = crr_reads(client, "CHG-9006")
    question = s.prepare(change, rules, "CHG-9006")
    assert [(x["step_ref"], x["equipment_id"]) for x in question["steps"]] == [("CHG-9006-MOP step 3", "RES-2041")]
    assert s.near("RES-2041", "RES-2014") == "has two digits of RES-2014 the other way round"
    *_, body, saved, reply = crr_run(client, "CHG-9006")
    row = body["rows"][0]
    assert row["mark"] == "disagree" and 'CHG-9006-MOP step 3 reads "Restart RES-2041 to bring the new power unit into service."' in row[
        "what_the_request_shows"] and row["what_the_request_shows"].startswith("CHG-9006 names RES-2014;")
    assert "| 1 | CR-1 Method of procedure | CHG-9006 names RES-2014;" in reply


def test_crr_a_rollback_plan_that_is_no_plan_is_quoted_whole(client):
    *_, body, saved, reply = crr_run(client, "CHG-9002")
    row = body["rows"][1]
    assert row == {"rule_id": "CR-2", "what_the_request_shows": 'CHG-9002-RBK reads "Revert if needed."; it has no steps and no time '
                   "estimate in minutes.", "source": "CHG-9002; CHG-9002-RBK", "mark": "not met"}


def test_crr_a_partners_request_names_its_documents_and_every_row_is_silent(client):
    *_, body, saved, reply = crr_run(client, "CHG-9007")
    assert {r["mark"] for r in body["rows"]} == {"rules silent"}
    assert "no method of procedure is attached; the request holds CHG-9007-NOW, notice of works from the partner operator" in body["rows"][0][
        "what_the_request_shows"]
    assert body["rows"][1]["what_the_request_shows"].startswith("No rollback plan is attached; the request holds CHG-9007-NOW")


def test_crr_steps_that_only_check_and_work_at_the_ends_of_a_link_are_no_disagreement(client):
    *_, body, saved, reply = crr_run(client, "CHG-9002")
    assert "steps 1 and 5 name RES-2062, which the request does not name, and only confirm, check or watch it" in body["rows"][0][
        "what_the_request_shows"]
    s = step(CRR)
    change, rules = crr_reads(client, "CHG-9003")
    assert s.prepare(change, rules, "CHG-9003")["steps"] == [], "the ends of the link RES-2101 are not other equipment"


def test_crr_a_core_site_approval_is_read_from_the_request(client):
    *_, body, saved, reply = crr_run(client, "CHG-9015")
    assert body["rows"][3]["mark"] == "met" and "the core network manager, " in body["rows"][3]["what_the_request_shows"]
    assert body["proposal"] == "for the change board, complete"


def test_crr_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that says step 3 of CHG-9006-MOP only confirms, checks or watches
    RES-2041 is well formed: it passes, the CR-1 row is marked met and the proposal is for the change board, complete.
    The same for a notice that says one is planned read as saying nothing: CR-6 is then not stated. Code cannot see either."""
    s = step(CRR)
    change, rules = crr_reads(client, "CHG-9006")
    answer = crr_right_answer(s.prepare(change, rules, "CHG-9006"))
    answer["steps"][0]["mark"] = s.ONLY_CHECKS
    body = s.save_body(change, rules, s.check_answer(change, rules, answer))
    assert body["rows"][0]["mark"] == "met" and body["proposal"] == "for the change board, complete"
    answer = crr_right_answer(s.prepare(change, rules, "CHG-9006"))
    answer["customer_notice"] = {"mark": s.NOT_SAID, "says": ""}
    body = s.save_body(change, rules, s.check_answer(change, rules, answer))
    assert body["rows"][5]["mark"] == "not stated"


STEP = {"step_ref": "CHG-9006-MOP step 3", "equipment_id": "RES-2041", "mark": "works on it"}
NOTICE = {"mark": "says a notice is planned", "says": "Planned."}
WRONG = [
    ("not JSON", "Step 3 restarts RES-2041.", "not one JSON object"),
    ("the wrong request", {"change_id": "CHG-9001", "steps": [STEP], "customer_notice": NOTICE}, "names change request CHG-9001"),
    ("a step missing", {"change_id": "CHG-9006", "steps": [], "customer_notice": NOTICE}, "CHG-9006-MOP step 3 on RES-2041 is missing"),
    ("a step twice", {"change_id": "CHG-9006", "steps": [STEP, STEP], "customer_notice": NOTICE}, "given 2 times"),
    ("a step made up", {"change_id": "CHG-9006", "steps": [STEP, {**STEP, "step_ref": "CHG-9006-MOP step 2", "equipment_id": "RES-2014"}],
                        "customer_notice": NOTICE}, "CHG-9006-MOP step 2 on RES-2014 is not a step the question asked about"),
    ("the id read with two digits swapped", {"change_id": "CHG-9006", "steps": [{**STEP, "equipment_id": "RES-2014"}], "customer_notice": NOTICE},
     "CHG-9006-MOP step 3 on RES-2014 is not a step the question asked about"),
    ("a step mark outside the list", {"change_id": "CHG-9006", "steps": [{**STEP, "mark": "a typing error"}], "customer_notice": NOTICE},
     "which is not one of"),
    ("no judgement of the notice", {"change_id": "CHG-9006", "steps": [STEP]}, "gives no judgement of the customer notice"),
    ("a notice mark outside the list", {"change_id": "CHG-9006", "steps": [STEP], "customer_notice": {"mark": "notice sent", "says": "Planned."}},
     'the customer notice has the mark "notice sent"'),
    ("notice words the request does not hold", {"change_id": "CHG-9006", "steps": [STEP],
                                                "customer_notice": {"mark": "says a notice is planned", "says": "A notice is planned."}},
     "quotes words that the request does not hold word for word"),
    ("notice words that say nothing of a plan", {"change_id": "CHG-9006", "steps": [STEP],
                                                 "customer_notice": {"mark": "says a notice is planned", "says": "The home customers"}},
     "say nothing of a plan"),
    ("notice words against the mark", {"change_id": "CHG-9006", "steps": [STEP],
                                       "customer_notice": {"mark": "says no notice is planned", "says": "Planned."}},
     'do not say what the mark "says no notice is planned" says'),
    ("a notice said to say nothing that still quotes", {"change_id": "CHG-9006", "steps": [STEP],
                                                        "customer_notice": {"mark": "does not say", "says": "Planned."}},
     "said to say nothing and still quotes words"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_crr_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(CRR)
    change, rules = crr_reads(client, "CHG-9006")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(change, rules, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved."), str(stop.value)
    assert read(client, "/change/requests/CHG-9006/reviews")["items"] == []


def test_crr_a_notice_judged_where_no_rule_asks_is_refused(client):
    s = step(CRR)
    change, rules = crr_reads(client, "CHG-9003")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(change, rules, {"change_id": "CHG-9003", "steps": [], "customer_notice": NOTICE})
    assert "judges a customer notice that was not asked about" in str(stop.value)


@pytest.mark.parametrize("message, fault", [("Check the change request against the change rules.", "It names none."),
                                            ("Compare CHG-9001 with CHG-9002.", "It names CHG-9001, CHG-9002.")])
def test_crr_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CRR).find_change_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved.")


def test_crr_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """Test 10 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/change/requests/CHG-9999", headers=H)
    assert answer.status_code == 404 and "CHG-9999" in answer.text and "nothing was saved" in answer.text


def test_crr_another_request_than_the_one_asked_for_stops(client):
    change, rules = crr_reads(client, "CHG-9001")
    with pytest.raises(SystemExit) as stop:
        step(CRR).prepare(change, rules, "CHG-9002")
    assert "The message names CHG-9002 and the change request that was read is CHG-9001." in str(stop.value)


def test_crr_rules_the_code_cannot_write_stop_before_the_model(client):
    change, rules = crr_reads(client, "CHG-9001")
    more = copy.deepcopy(rules)
    more["items"].append({"id": "CR-10", "title": "A new rule", "measured_by_the_system": False})
    with pytest.raises(SystemExit) as stop:
        step(CRR).prepare(change, more, "CHG-9001")
    assert "gives no measure of CR-10, or the code has no way to read it" in str(stop.value)
    twice = copy.deepcopy(rules)
    twice["items"].append(twice["items"][0])
    with pytest.raises(SystemExit) as stop:
        step(CRR).prepare(change, twice, "CHG-9001")
    assert "more than once" in str(stop.value)


def test_crr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(CRR)
    change, rules, judged, body, saved, _ = crr_run(client, "CHG-9001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "not met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(change, rules, judged, changed)
    assert "does not hold the review that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(change, rules, judged, {"applied": False, "message": "refused"})
    assert "did not say that the review" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_crr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(CRR)
    message = "Check change request CHG-9006 against the change rules."
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(CRR)}
    change_id = run(pasted(files["1"], message, {}, as_json))
    assert change_id == "CHG-9006"
    change, rules = crr_reads(client, change_id)
    reads = {"get_change_request": change, "get_change_rules": rules}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_request": change_id}, as_json)))
    assert question == s.prepare(change, rules, change_id)
    answer = json.dumps(crr_right_answer(question))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_steps": answer}, as_json)))
    assert body == s.save_body(change, rules, s.check_answer(change, rules, answer))
    saved = client.post("/change/requests/CHG-9006/reviews", json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_steps": answer, "save_change_review": saved}, as_json))
    assert reply == s.render_reply(change, rules, s.check_answer(change, rules, answer), saved)

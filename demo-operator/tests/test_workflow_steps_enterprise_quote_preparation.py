"""The workflow of Enterprise Quote Preparation: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

EQP = "enterprise-quote-preparation"
REQUIREMENTS = [f"REQ-460{n}" for n in range(1, 8)]


def eqp_right_answer(rid: str) -> dict:
    """The answer a careful reader gives: what each requirement's text asks that its lines and prices do not show."""
    s = step(EQP)
    findings = {"REQ-4604": [{"kind": s.DISCOUNT, "words": "15 percent off, as discussed"}],
                "REQ-4605": [{"kind": s.LEVEL, "words": "availability of 99.99 percent in every month"}],
                "REQ-4607": [{"kind": s.DIFFER, "line": 2, "field": "speed", "words": "1 Gbps at the Tannery Row warehouse"}]}
    return {"requirement_id": rid, "findings": findings.get(rid, [])}


def eqp_reads(client, rid):
    return read(client, "/business/requirements/%s" % rid), read(client, "/business/price-rules")


def eqp_run(client, rid: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(EQP)
    asked = s.find_requirement_id("Prepare the quote for requirement %s." % rid)
    requirement, rules = eqp_reads(client, asked)
    s.prepare(requirement, rules, asked)
    judged = s.check_answer(requirement, rules, answer if answer is not None else eqp_right_answer(rid))
    body = s.save_body(requirement, rules, judged)
    saved = client.post("/business/requirements/%s/quote-drafts" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return requirement, rules, judged, body, saved.json(), s.render_reply(requirement, rules, judged, saved.json())


def held(requirement):
    return {k: v for k, v in requirement.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("rid", REQUIREMENTS)
def test_eqp_a_right_answer_passes_the_checks_of_its_test(client, rid):
    tests = [t for t in agent_tests(EQP) if t.get("input") == "Prepare the quote for requirement %s." % rid
             and t["given"] == "operator_connected"]
    assert len(tests) == 1, rid
    requirement, rules, judged, body, saved, reply = eqp_run(client, rid)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/business/drafts?record_id=%s" % rid)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"]
    assert drafts[-1]["rows"] == body["rows"] and drafts[-1]["proposal"] == body["proposal"]
    latest = [c for c in tests[0]["checks"] if c["check"] == "record_holds"][0]
    assert all(drafts[-1][k] == v for k, v in latest["latest"].items()) and all(drafts[-1][k] for k in latest["filled"])
    assert held(read(client, "/business/requirements/%s" % rid)) == held(requirement), "the requirement changed"
    assert read(client, "/business/requirements/%s" % rid)["status"] == "received"


def test_eqp_the_rows_come_from_the_system_and_the_customer_s_words(client):
    *_, body, saved, reply = eqp_run(client, "REQ-4607")
    assert body["rows"][1]["asked"] == ('keyed line 2: Site Connect at 100 Mbps, Standard service level, 24 months; text of REQ-4607: '
                                        '"1 Gbps at the Tannery Row warehouse"')
    assert body["rows"][1]["monthly_price"].endswith("USD 420.00 a month") and body["rows"][1]["mark"] == "disagree"
    *_, body, saved, reply = eqp_run(client, "REQ-4606")
    assert body["rows"][-1] == {"line": None, "site": "not a site line", "asked": "term of 60 months", "serviceability": "-",
                                "monthly_price": "no factor for a 60-month term in the price rules (PX-2 prices 12, 24 and 36 months): "
                                                 "no total for the term", "mark": "rules silent"}
    assert body["points_for_the_pricing_desk"] and saved["draft"]["totals_by_the_system"]["total"] is None


def test_eqp_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that finds nothing in the text of REQ-4604 is well formed: it passes, no
    row for the pricing desk is written and the proposal is a decision on a quote. Code cannot see what the model leaves out."""
    s = step(EQP)
    requirement, rules = eqp_reads(client, "REQ-4604")
    body = s.save_body(requirement, rules, s.check_answer(requirement, rules, {"requirement_id": "REQ-4604", "findings": []}))
    assert [r["mark"] for r in body["rows"]] == ["confirmed", "confirmed"]
    assert body["proposal"] == ("decide on a quote for REQ-4604 with the pricing desk, every line of it is confirmed and priced "
                                "by the system")


DISCOUNT = {"kind": "a discount is asked for", "words": "15 percent off, as discussed"}
WRONG = [
    ("not JSON", "Take 15 percent off.", "not one JSON object"),
    ("the wrong requirement", {"requirement_id": "REQ-4601", "findings": [DISCOUNT]}, "names requirement REQ-4601"),
    ("a kind outside the list", {"requirement_id": "REQ-4604", "findings": [{**DISCOUNT, "kind": "a price to beat"}]}, "which is not one of"),
    ("words the text does not hold", {"requirement_id": "REQ-4604", "findings": [{**DISCOUNT, "words": "20 percent off"}]},
     "quotes words that the customer's text does not hold word for word"),
    ("words too short", {"requirement_id": "REQ-4604", "findings": [{**DISCOUNT, "words": "15"}]}, "fewer than 3"),
    ("a discount that says nothing of one", {"requirement_id": "REQ-4604", "findings": [{**DISCOUNT, "words": "as discussed"}]},
     "say nothing of a discount"),
    ("a service level that says nothing of one", {"requirement_id": "REQ-4604", "findings": [
        {"kind": "a service level the price rules do not offer", "words": "Site Connect at 500 Mbps"}]}, "say nothing of a service level"),
    ("a line the requirement does not hold", {"requirement_id": "REQ-4604", "findings": [
        {"kind": "the text and a keyed line differ", "line": 3, "field": "speed", "words": "Site Connect at 500 Mbps"}]},
     "names line 3, which REQ-4604 does not hold"),
    ("a field outside the list", {"requirement_id": "REQ-4604", "findings": [
        {"kind": "the text and a keyed line differ", "line": 1, "field": "colour", "words": "Site Connect at 500 Mbps"}]},
     'names the field "colour"'),
    ("the speed the line is keyed with", {"requirement_id": "REQ-4604", "findings": [
        {"kind": "the text and a keyed line differ", "line": 1, "field": "speed", "words": "Site Connect at 500 Mbps"}]},
     "the speed the line is keyed with"),
    ("a finding twice", {"requirement_id": "REQ-4604", "findings": [DISCOUNT, DISCOUNT]}, "given more than once"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_eqp_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(EQP)
    requirement, rules = eqp_reads(client, "REQ-4604")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(requirement, rules, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved."), str(stop.value)
    assert read(client, "/business/drafts?record_id=REQ-4604")["items"] == []


def test_eqp_one_line_said_to_differ_twice_is_refused(client):
    s = step(EQP)
    requirement, rules = eqp_reads(client, "REQ-4607")
    one = {"kind": s.DIFFER, "line": 2, "field": "speed", "words": "1 Gbps at the Tannery Row warehouse"}
    with pytest.raises(SystemExit) as stop:
        s.check_answer(requirement, rules, {"requirement_id": "REQ-4607", "findings": [one, {**one, "words": "and 1 Gbps at the Tannery Row"}]})
    assert "line 2 is said to differ more than once" in str(stop.value)


@pytest.mark.parametrize("message, fault", [("Prepare the quote for the new requirement.", "It names none."),
                                            ("Compare REQ-4601 with REQ-4602.", "It names REQ-4601, REQ-4602.")])
def test_eqp_a_message_without_one_requirement_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(EQP).find_requirement_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved.")


def test_eqp_a_requirement_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with REQ-4699: the Tool step's read fails with the system's own words and the run ends."""
    answer = client.get("/business/requirements/REQ-4699", headers=H)
    assert answer.status_code == 404 and "REQ-4699" in answer.text and "nothing was saved" in answer.text


def test_eqp_reads_that_are_not_the_ones_asked_for_stop_before_the_model(client):
    s = step(EQP)
    requirement, rules = eqp_reads(client, "REQ-4601")
    with pytest.raises(SystemExit) as stop:
        s.prepare(requirement, rules, "REQ-4602")
    assert "The message names REQ-4602 and the requirement that was read is REQ-4601." in str(stop.value)
    empty = copy.deepcopy(requirement)
    empty["lines"] = []
    with pytest.raises(SystemExit) as stop:
        s.prepare(empty, rules, "REQ-4601")
    assert "lacks what the quote is written from: lines" in str(stop.value)
    fewer = copy.deepcopy(rules)
    fewer["items"] = [r for r in fewer["items"] if r["id"] != "PX-4"]
    with pytest.raises(SystemExit) as stop:
        s.prepare(requirement, fewer, "REQ-4601")
    assert "hold no PX-4" in str(stop.value)


def test_eqp_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(EQP)
    requirement, rules, judged, body, saved, _ = eqp_run(client, "REQ-4601")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "could not be confirmed"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(requirement, rules, judged, changed)
    assert "does not hold the quote that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(requirement, rules, judged, {"applied": False, "detail": "refused"})
    assert "did not say that the quote draft" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_eqp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(EQP)
    message = "Prepare the quote for requirement REQ-4607."
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(EQP)}
    rid = run(pasted(files["1"], message, {}, as_json))
    assert rid == "REQ-4607"
    requirement, rules = eqp_reads(client, rid)
    reads = {"get_requirement": requirement, "get_price_rules": rules}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_requirement": rid}, as_json)))
    assert question == s.prepare(requirement, rules, rid)
    answer = json.dumps(eqp_right_answer(rid))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_requirement": answer}, as_json)))
    assert body == s.save_body(requirement, rules, s.check_answer(requirement, rules, answer))
    saved = client.post("/business/requirements/REQ-4607/quote-drafts", json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_requirement": answer, "save_quote_draft": saved}, as_json))
    assert reply == s.render_reply(requirement, rules, s.check_answer(requirement, rules, answer), saved)

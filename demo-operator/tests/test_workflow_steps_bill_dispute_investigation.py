"""The workflow of Bill Dispute Investigation: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

BDI = "bill-dispute-investigation"
DISPUTES = ("DSP-4201", "DSP-4202", "DSP-4203", "DSP-4204", "DSP-4205", "DSP-4206")
MESSAGE = "Investigate bill dispute %s."
# What a careful reader takes from each customer's words: the point, and the shortest words that carry it.
POINT = {"DSP-4201": ("NOT_TAKEN", "I have never called abroad from this phone."), "DSP-4202": ("TWICE", "my bill has it twice"),
         "DSP-4203": ("ADD_ON", "I bought a Roam Pass before my trip to Velmora"),
         "DSP-4204": ("NOT_TAKEN", "I did not send any premium text messages."),
         "DSP-4205": ("TERM_ENDED", "My contract had finished before I left."), "DSP-4206": ("NOT_TAKEN", "I never signed up to any games.")}
NAMES_THE_CHARGE = {"CON-1381": "the charge Premium text messages of USD 14.00"}   # the one earlier contact of the cases


def bdi_right_answer(question: dict) -> dict:
    s = step(BDI)
    mark, says = POINT[question["dispute_id"]]
    return {"dispute_id": question["dispute_id"], "customer": {"mark": getattr(s, mark), "says": says},
            "contacts": [{"contact_id": c["contact_id"], "mark": s.ABOUT_IT, "says": NAMES_THE_CHARGE[c["contact_id"]]}
                         for c in question["contacts"]]}


def bdi_reads(client, dispute_id):
    return read(client, "/billing/disputes/%s" % dispute_id), read(client, "/billing/adjustment-rules")


def drafts(client, dispute_id):
    return read(client, "/billing/drafts?record_id=%s" % dispute_id)["items"]


def bdi_run(client, dispute_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(BDI)
    asked = s.find_dispute_id(MESSAGE % dispute_id)
    dispute, rules = bdi_reads(client, asked)
    question = s.prepare(dispute, rules, asked)
    judged = s.check_answer(dispute, rules, answer if answer is not None else bdi_right_answer(question))
    body = s.save_body(dispute, rules, judged)
    saved = client.post("/billing/disputes/%s/investigations" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return dispute, rules, judged, body, saved.json(), s.render_reply(dispute, rules, judged, saved.json())


def held(dispute):
    """The dispute as it stands, without the count of drafts on file."""
    return {k: v for k, v in dispute.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("dispute_id", DISPUTES)
def test_bdi_a_right_answer_passes_the_checks_of_its_test(client, dispute_id):
    tests = [t for t in agent_tests(BDI) if t.get("input") == MESSAGE % dispute_id and t["given"] == "operator_connected"]
    assert len(tests) == 1, dispute_id
    dispute, rules, judged, body, saved, reply = bdi_run(client, dispute_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    on_file = drafts(client, dispute_id)
    assert len(on_file) == 1 and on_file[-1]["version"] == saved["draft"]["version"]
    assert on_file[-1]["findings"] == body["findings"] and on_file[-1]["proposal"] == body["proposal"]
    after = read(client, "/billing/disputes/%s" % dispute_id)
    assert held(after) == held(dispute), "the dispute changed"
    assert after["status"] == "open" and after["outcome"] == "no outcome recorded"
    rows = body["findings"][1:] if dispute_id == MARKED else body["findings"]
    assert [r["point"] for r in rows[:8]] == list(step(BDI).POINTS)
    assert {"ADJ-4", "ADJ-5"} <= set(body["rules_read"])


def test_bdi_the_age_is_the_systems_and_the_earlier_contact_is_worth_a_look(client):
    *_, body, saved, reply = bdi_run(client, "DSP-4204")
    contacts, age = body["findings"][5], body["findings"][6]
    assert contacts["mark"] == "worth a look" and "CON-1381 came before the dispute was opened" in contacts["what_the_records_show"]
    assert age["mark"] == "out of time" and "124 days is out of time, 34 days over." in age["what_the_records_show"]
    assert body["proposal"] == "for the billing supervisor, outside the time limit"


def test_bdi_exactly_on_the_limit_is_within_and_does_not_go_to_the_supervisor(client):
    *_, body, saved, reply = bdi_run(client, "DSP-4205")
    assert body["findings"][8]["mark"] == "within the limit"
    assert body["proposal"] == "for billing staff, credit in full supported by the records" + WITH_PROCEDURE


MARKED = "DSP-4205"
WITH_PROCEDURE = ", with the operator's procedure for vulnerable customers"
MARKER = ("The customer record of CUS-1050 says the customer is recorded as vulnerable, recorded on 1 Feb 2026 by the care team "
          "leader. The dispute is handled with the operator's procedure for vulnerable customers.")


def test_bdi_the_marker_stands_first_and_changes_no_amount_figure_or_finding(client):
    *_, body, saved, reply = bdi_run(client, MARKED)
    first = body["findings"][0]
    assert (first["point"], first["what_the_records_show"], first["source"], first["mark"]) == (
        "Customer record: recorded as vulnerable", MARKER, "CUS-1050", "recorded as vulnerable")
    assert [r["mark"] for r in body["findings"][1:]] == [
        "does not support the charge", "does not support the charge", "does not support the charge", "supports the charge",
        "supports the charge", "supports the charge", "in time", "within the limit", "does not support the charge"]
    lines = reply.splitlines()
    assert lines[1].startswith("DSP-4205: Fenwick Arbuthnot (CUS-1050)") and lines[1].endswith(MARKER)
    assert "billing staff decide with the operator's procedure for vulnerable customers" in lines[4]
    assert "Billing staff decide whether to credit it in full under ADJ-1: the credit would be USD 50.00" in lines[4]
    assert lines[-1] == "Proposal: for billing staff, credit in full supported by the records" + WITH_PROCEDURE
    for dispute_id in ("DSP-4201", "DSP-4202", "DSP-4203", "DSP-4204", "DSP-4206"):
        *_, other, _, said = bdi_run(client, dispute_id)
        assert "vulnerable" not in json.dumps(other) and "vulnerable" not in said, dispute_id


def test_bdi_the_marker_is_not_sent_to_the_model_and_no_answer_moves_it(client):
    s = step(BDI)
    dispute, rules = bdi_reads(client, MARKED)
    question = s.prepare(dispute, rules, MARKED)
    assert "vulnerable" not in json.dumps(question) and "CUS-1050" not in json.dumps(question)
    answer = dict(bdi_right_answer(question), vulnerable=False, recorded_as_vulnerable=False)
    *_, body, _, _ = bdi_run(client, MARKED, answer)
    assert body["findings"][0]["mark"] == "recorded as vulnerable" and body["proposal"].endswith(WITH_PROCEDURE)
    other, rules = bdi_reads(client, "DSP-4201")
    answer = dict(bdi_right_answer(s.prepare(other, rules, "DSP-4201")), vulnerable=True)
    *_, body, _, _ = bdi_run(client, "DSP-4201", answer)
    assert "recorded as vulnerable" not in [r["mark"] for r in body["findings"]] and not body["proposal"].endswith(WITH_PROCEDURE)


def test_bdi_a_read_with_no_marker_stops_and_the_save_refuses_a_draft_that_drops_or_adds_it(client):
    s = step(BDI)
    dispute, rules = bdi_reads(client, MARKED)
    bad = json.loads(json.dumps(dispute))
    bad["customer"].pop("vulnerable")
    with pytest.raises(SystemExit) as stop:
        s.prepare(bad, rules, MARKED)
    assert "does not say whether the customer is recorded as vulnerable" in str(stop.value)
    body = s.save_body(dispute, rules, s.check_answer(dispute, rules, bdi_right_answer(s.prepare(dispute, rules, MARKED))))
    path = "/billing/disputes/%s/investigations"
    out = client.post(path % MARKED, json=dict(body, findings=body["findings"][1:]), headers=H)
    assert out.status_code == 409 and "holds no row marked recorded as vulnerable" in out.json()["detail"]
    out = client.post(path % MARKED, json=dict(body, proposal=body["proposal"][:-len(WITH_PROCEDURE)]), headers=H)
    assert out.status_code == 409 and "proposal does not name the operator's procedure" in out.json()["detail"]
    other, _ = bdi_reads(client, "DSP-4201")
    plain = s.save_body(other, rules, s.check_answer(other, rules, bdi_right_answer(s.prepare(other, rules, "DSP-4201"))))
    out = client.post(path % "DSP-4201", json=dict(plain, findings=body["findings"][:1] + plain["findings"]), headers=H)
    assert out.status_code == 409 and out.json()["detail"].startswith(
        'The row "Customer record: recorded as vulnerable" of the draft on DSP-4201')
    assert drafts(client, MARKED) == [] and drafts(client, "DSP-4201") == []


def test_bdi_a_pass_bought_after_the_usage_does_not_cover_it_and_goodwill_is_left_open(client):
    *_, body, saved, reply = bdi_run(client, "DSP-4203")
    rows = {r["point"].split(" ")[0]: r for r in body["findings"][8:]}
    assert list(rows) == ["ADJ-3", "ADJ-6", "ADJ-7"]
    assert rows["ADJ-7"]["mark"] == "supports the charge" and rows["ADJ-6"]["mark"] == "worth a look"
    assert body["proposal"] == "for billing staff, not supported by the records, goodwill rule open"
    assert "goodwill credit is proposed" not in reply


def test_bdi_a_third_partys_charge_is_not_stretched_to_a_rule(client):
    *_, body, saved, reply = bdi_run(client, "DSP-4206")
    assert [r["mark"] for r in body["findings"][1:6]] == ["rules silent"] * 5
    assert body["findings"][-1]["point"] == "No adjustment rule covers it"
    assert body["rules_read"] == ["ADJ-4", "ADJ-5"]


def test_bdi_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that reads the note of CON-1381 as about something else is well formed: it
    passes, and the row on the contacts is then marked supports the charge. The same for customer's words read as saying
    something else: row 1 is then worth a look. The proposal stays as the system's figures give it. Code cannot see either."""
    s = step(BDI)
    dispute, rules = bdi_reads(client, "DSP-4204")
    answer = bdi_right_answer(s.prepare(dispute, rules, "DSP-4204"))
    answer["contacts"][0] = {"contact_id": "CON-1381", "mark": s.ABOUT_ELSE, "says": ""}
    answer["customer"] = {"mark": s.ELSE, "says": ""}
    body = s.save_body(dispute, rules, s.check_answer(dispute, rules, answer))
    assert body["findings"][5]["mark"] == "supports the charge" and body["findings"][0]["mark"] == "worth a look"
    assert body["proposal"] == "for the billing supervisor, outside the time limit"


CUSTOMER = {"mark": "says the usage or the service was not used or not taken", "says": "I did not send any premium text messages."}
CONTACT = {"contact_id": "CON-1381", "mark": "about the disputed charge", "says": "the charge Premium text messages of USD 14.00"}
WRONG = [
    ("not JSON", "The customer says she sent no messages.", "not one JSON object"),
    ("the wrong dispute", {"dispute_id": "DSP-4201", "customer": CUSTOMER, "contacts": [CONTACT]}, "names dispute DSP-4201"),
    ("no judgement of the words", {"dispute_id": "DSP-4204", "contacts": [CONTACT]}, "gives no judgement of the customer's words"),
    ("a point outside the list", {"dispute_id": "DSP-4204", "customer": {**CUSTOMER, "mark": "says the customer is wrong"}, "contacts": [CONTACT]},
     "which is not one of"),
    ("words the customer did not write", {"dispute_id": "DSP-4204", "customer": {**CUSTOMER, "says": "I sent no texts."}, "contacts": [CONTACT]},
     "not in the customer's words word for word"),
    ("words against the point", {"dispute_id": "DSP-4204", "customer": {**CUSTOMER, "mark": "says the charge is billed more than once"},
                                 "contacts": [CONTACT]}, 'do not say what the mark "says the charge is billed more than once" says'),
    ("something else that still quotes", {"dispute_id": "DSP-4204", "customer": {**CUSTOMER, "mark": "says something else"},
                                          "contacts": [CONTACT]}, "said to say something else and still quote words"),
    ("a contact missing", {"dispute_id": "DSP-4204", "customer": CUSTOMER, "contacts": []}, "contact CON-1381 is missing"),
    ("a contact twice", {"dispute_id": "DSP-4204", "customer": CUSTOMER, "contacts": [CONTACT, CONTACT]}, "given 2 times"),
    ("a contact not asked about", {"dispute_id": "DSP-4204", "customer": CUSTOMER, "contacts": [CONTACT, {**CONTACT, "contact_id": "CON-1385"}]},
     "CON-1385 is not a contact the question asked about"),
    ("a contact mark outside the list", {"dispute_id": "DSP-4204", "customer": CUSTOMER, "contacts": [{**CONTACT, "mark": "a complaint"}]},
     'contact CON-1381 has the mark "a complaint"'),
    ("words the note does not hold", {"dispute_id": "DSP-4204", "customer": CUSTOMER, "contacts": [{**CONTACT, "says": "the premium texts"}]},
     "not in its note word for word"),
    ("words that do not name the charge", {"dispute_id": "DSP-4204", "customer": CUSTOMER, "contacts": [{**CONTACT, "says": "She said she sent none."}]},
     "name neither the description nor the amount"),
    ("a contact about something else that still quotes", {"dispute_id": "DSP-4204", "customer": CUSTOMER,
                                                          "contacts": [{**CONTACT, "mark": "about something else"}]},
     "about something else and still quotes words"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_bdi_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(BDI)
    dispute, rules = bdi_reads(client, "DSP-4204")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(dispute, rules, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was investigated or saved."), str(stop.value)
    assert drafts(client, "DSP-4204") == []


@pytest.mark.parametrize("message, fault", [("Investigate the bill dispute.", "It names none."),
                                            ("Compare DSP-4201 with DSP-4202.", "It names DSP-4201, DSP-4202.")])
def test_bdi_a_message_without_one_dispute_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BDI).find_dispute_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was investigated or saved.")


def test_bdi_a_dispute_the_system_does_not_hold_ends_at_the_read(client):
    """The test of DSP-4299: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/billing/disputes/DSP-4299", headers=H)
    assert answer.status_code == 404 and "DSP-4299" in answer.text and "nothing was saved" in answer.text
    assert read(client, "/billing/drafts")["items"] == []


def test_bdi_another_dispute_than_the_one_asked_for_stops(client):
    dispute, rules = bdi_reads(client, "DSP-4201")
    with pytest.raises(SystemExit) as stop:
        step(BDI).prepare(dispute, rules, "DSP-4202")
    assert "The message names DSP-4202 and the dispute that was read is DSP-4201." in str(stop.value)


def test_bdi_rules_the_code_was_not_written_for_stop_before_the_model(client):
    dispute, rules = bdi_reads(client, "DSP-4201")
    changed = copy.deepcopy(rules)
    changed["items"][2]["text"] = "A credit is always due."
    with pytest.raises(SystemExit) as stop:
        step(BDI).prepare(dispute, changed, "DSP-4201")
    assert "The text of ADJ-3 is not the text the code is written for" in str(stop.value)
    fewer = copy.deepcopy(rules)
    fewer["items"].pop()
    with pytest.raises(SystemExit) as stop:
        step(BDI).prepare(dispute, fewer, "DSP-4201")
    assert "the code is written for ADJ-1 to ADJ-8, each once" in str(stop.value)


def test_bdi_a_charge_of_a_shape_the_code_is_not_written_for_stops(client):
    dispute, rules = bdi_reads(client, "DSP-4205")
    changed = copy.deepcopy(dispute)
    line = next(ln for ln in changed["bill"]["appliedCustomerBillingRate"] if ln["line"] == 2)
    line["description"] = "Service charge"
    with pytest.raises(SystemExit) as stop:
        step(BDI).prepare(changed, rules, "DSP-4205")
    assert "with no record behind it that the code is written for" in str(stop.value)


def test_bdi_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(BDI)
    dispute, rules, judged, body, saved, _ = bdi_run(client, "DSP-4201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["findings"][0]["mark"] = "supports the charge"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(dispute, rules, judged, changed)
    assert "does not hold the investigation that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(dispute, rules, judged, {"applied": False, "message": "refused"})
    assert "did not say that the investigation" in str(stop.value)


@pytest.mark.parametrize("dispute_id", ["DSP-4204", "DSP-4203"])
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_bdi_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, dispute_id):
    s = step(BDI)
    message = MESSAGE % dispute_id
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(BDI)}
    asked = run(pasted(files["1"], message, {}, as_json))
    assert asked == dispute_id
    dispute, rules = bdi_reads(client, asked)
    reads = {"get_bill_dispute": dispute, "get_adjustment_rules": rules}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_dispute": asked}, as_json)))
    assert question == s.prepare(dispute, rules, asked)
    answer = json.dumps(bdi_right_answer(question))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_words": answer}, as_json)))
    assert body == s.save_body(dispute, rules, s.check_answer(dispute, rules, answer))
    saved = client.post("/billing/disputes/%s/investigations" % asked, json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_words": answer, "save_dispute_investigation": saved}, as_json))
    assert reply == s.render_reply(dispute, rules, s.check_answer(dispute, rules, answer), saved)

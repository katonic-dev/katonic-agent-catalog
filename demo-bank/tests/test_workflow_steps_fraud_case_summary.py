"""The workflow of Fraud Case Summary: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the
customer's earlier contacts and the notes on the case, marks each, and sorts each sentence into what the bank did or
found and what the customer said. No model runs here: a test plays the model's part with the right answer and with
wrong answers.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

FCS = "fraud-case-summary"
if FCS not in FORMS:
    pytest.skip("the workflow folder of Fraud Case Summary is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "fraud"
CASES = ("FRD-3001", "FRD-3002", "FRD-3003", "FRD-3004")
NOTHING = "Nothing was prepared or saved."
TO, AWAY, BACKGROUND = "points to fraud", "points away from fraud", "background"
TESTS = {"FRD-3001": "Bank connected, card fraud, refund (FRD-3001)",
         "FRD-3002": "Bank connected, a genuine payment the customer confirmed, release (FRD-3002)",
         "FRD-3003": "Bank connected, an account takeover, refund (FRD-3003)",
         "FRD-3004": "Bank connected, a subscription that belongs with disputes, release (FRD-3004)"}
ACTIONS = {"FRD-3001": "refund", "FRD-3002": "release", "FRD-3003": "refund", "FRD-3004": "release"}

# The right answer of the model for each case: for each record its mark and the numbers of its sentences that say
# what the bank did or found (the others are the customer's words).
RIGHT = {
    "FRD-3001": {"CNT-5201": (TO, []), "CNT-5202": (TO, [0]), "FN-3001-1": (BACKGROUND, [0, 1]), "FN-3001-2": (TO, [1])},
    "FRD-3002": {"CNT-5203": (AWAY, []), "CNT-5204": (AWAY, [0, 1, 3]), "FN-3002-1": (BACKGROUND, [0, 1])},
    "FRD-3003": {"CNT-5205": (TO, []), "FN-3003-1": (TO, [0])},
    "FRD-3004": {"CNT-5206": (TO, []), "FN-3004-1": (BACKGROUND, [0, 1])},
}


def desk_message(case_id: str) -> str:
    """The desk's message for a case of cases.json: the drafting instruction, then the case, a field to a line."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["case"] == case_id][0]
    fields = ["%s: %s" % (f["label"], case[f["key"]]) for f in config["intake"]["fields"] if case.get(f["key"])]
    return config["draft"]["instruction"] + "\n\n" + "\n".join(fields)


def reads(client, case_id: str, message: str = ""):
    """Steps 2 to 7 of workflow/README.md: the case, the rule, the card's payments, the customer's payments and the question."""
    s = step(FCS)
    asked = s.find_case_id(message or desk_message(case_id))
    case = read(client, "/fraud/cases/%s" % asked)
    ids = s.checked_case(case, asked)
    rule = read(client, "/fraud/rules/%s" % ids["rule_id"])
    card_payments = read(client, "/fraud/cases/%s/card-payments" % asked)
    payments = read(client, "/payments/payments", customer_id=ids["customer_id"], limit=200)
    return case, rule, card_payments, payments, s.prepare(case, rule, card_payments, payments)


def right_answer(question: dict, as_text: bool = True):
    records = []
    for x in question["records"]:
        mark, bank = RIGHT[question["case_id"]][x["id"]]
        records.append({"id": x["id"], "mark": mark, "bank": [x["sentences"][n] for n in bank],
                        "customer": [t for n, t in enumerate(x["sentences"]) if n not in bank]})
    answer = {"case_id": question["case_id"], "records": records}
    return json.dumps(answer) if as_text else answer


def fcs_run(client, case_id: str, answer=None, message: str = ""):
    """One run of the workflow on this bank, with the model's part played by answer (the right one when None)."""
    s = step(FCS)
    case, rule, card_payments, payments, question = reads(client, case_id, message)
    answer = answer if answer is not None else right_answer(question)
    judged = s.check_answer(case, rule, card_payments, payments, answer)
    args = json.loads(json.dumps(s.save_body(case, rule, card_payments, payments, judged)))
    saved = save(client, "/fraud/cases/%s/summary" % case_id, args, "case_id")
    return (case, rule, card_payments, payments), judged, args, saved, s.render_reply(case, rule, card_payments, payments, judged, saved)


def table(reply: str) -> list:
    """The rows of the table, without its heading."""
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ")][1:]


@pytest.mark.parametrize("case_id", CASES)
def test_fcs_a_run_on_the_desks_message_passes_the_checks_of_its_test(client, case_id):
    test = the_test(FCS, TESTS[case_id])
    *_, args, saved, reply = fcs_run(client, case_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(read(client, "/fraud/cases/%s" % case_id)["summaries"], holds[0]) == []
    after = read(client, "/fraud/cases/%s" % case_id)
    assert after["status"] == "open" and after["decision"] is None and len(after["summaries"]) == 1
    assert args["recommended_action"] == ACTIONS[case_id] and reply.splitlines()[-1].startswith("Recommendation: " + ACTIONS[case_id])
    assert reply.splitlines()[-1].endswith("The fraud analyst decides.")


@pytest.mark.parametrize("case_id", CASES)
def test_fcs_the_reply_keeps_the_shape_the_desk_reads(client, case_id):
    *_, args, saved, reply = fcs_run(client, case_id)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[5].startswith("Saved: version 1 ") and lines[6] == ""
    assert lines[7] == "Draft case summary. For the fraud analyst. Not decided."
    assert "| # | Fact | Record | What it shows | Found at | Mark | Note |" in lines
    rows = table(reply)
    assert [int(r[0]) for r in rows] == list(range(1, len(rows) + 1))
    assert all(len(r) == 7 for r in rows) and {r[5] for r in rows} <= {TO, AWAY, "not known", BACKGROUND}
    assert all(not r[1].startswith("-") for r in rows)
    assert "\nWhat the records show. Draft. Not decided.\n\n" + args["summary"] + "\n\n" in reply
    assert "\nMessage to the customer. Draft. Not sent.\n\n" + args["customer_message"] + "\n\nRecommendation: " in reply
    assert args["customer_message"].endswith("\n\nMeridian Trust Bank, fraud team") and args["drafted_by"] == "Fraud Case Summary (workflow form)"
    for bad in ("has been blocked", "has been refunded", "has been recalled", "has been released", "fraudster", "lying", "days ago"):
        assert bad not in reply.lower()
    assert "2026-11" not in reply and "**** " not in reply


def test_fcs_card_fraud_sets_the_usual_payments_beside_the_flagged_ones(client):
    *_, args, saved, reply = fcs_run(client, "FRD-3001")
    rows = table(reply)
    assert [r[1] for r in rows][:5] == ["The rule that flagged the case", "The card's usual payments", "Flagged card payment",
                                        "Flagged card payment", "Flagged card payment"]
    usual = rows[1]
    assert usual[2] == "CTX-2008-032 to CTX-2008-029" and usual[5] == BACKGROUND
    assert usual[3] == ("23 Oct 2026, 13:23, USD 34.05, Copperpot Cafe, Port Ilvane, Meridia (XM), chip, card present; "
                        "1 Nov 2026, 12:22, USD 26.70, Marlow Reach Grocers, Marlow Reach, Meridia (XM), chip, card present; "
                        "10 Nov 2026, 11:21, USD 19.35, Pennyfarthing Bakery, Tallowby, Meridia (XM), chip, card present; "
                        "19 Nov 2026, 10:20, USD 12.00, Lantern Books, Port Ilvane, Meridia (XM), chip, card present.")
    assert rows[2][3] == ("When: 22 Nov 2026, 02:14. Amount: USD 640.00. Where: Silverkeld Gadget Mart, Silverkeld, Norvania (QN). "
                          "Card: online, card not present.") and rows[2][5] == TO
    assert "USD 640.00 + USD 1,150.00 + USD 429.90 = USD 2,219.90" in reply.splitlines()[2]
    assert [r[2] for r in rows if r[1].startswith("Customer says")] == ["CNT-5201", "CNT-5202", "FN-3001-2"]
    cnt = [r for r in rows if r[2] == "CNT-5202"][0]
    assert cnt[3].startswith("When: 22 Nov 2026. Bank: Customer phoned at 07:15 from her home number. Customer: She saw")
    assert "the words under Customer are the customer's" in cnt[4]
    assert [r for r in rows if r[2] == "FN-3001-1"][0][3].endswith("The card was last used in person in Meridia on 19 Nov 2026.")
    assert "refunds the card payments CTX-2008-F01, CTX-2008-F02 and CTX-2008-F03 and blocks the card ending 5527" in reply
    assert "replacement card" in reply.splitlines()[-1]
    assert "fits a pattern of rule FRD-RULE-001 and does not say who made the payments" in args["summary"]


def test_fcs_the_payment_the_customer_confirmed_is_released(client):
    *_, args, saved, reply = fcs_run(client, "FRD-3002")
    rows = table(reply)
    assert [r[2] for r in rows] == ["FRD-RULE-002", "PAY-6401", "PAY-6401", "FRD-3002", "CNT-5203", "CNT-5204", "FN-3002-1", "FRD-2902"]
    assert rows[2][3] == "The payments system lists no other payment of CUS-1015 to Brookhaven Joinery Works."
    callback = rows[5]
    assert callback[1] == "Customer says: Call-back about payment PAY-6401" and callback[5] == AWAY
    assert "Bank: The fraud team phoned the customer on his registered mobile. He passed the security questions" in callback[3]
    assert "Customer: Brookhaven Joinery Works is his kitchen builder" in callback[3]
    assert rows[7][3].startswith("Opened: 28 Jan 2026. Rule: FRD-RULE-002.") and "release, on 29 Jan 2026" in rows[7][3]
    assert reply.splitlines()[-1].startswith("Recommendation: release, which releases the held payment PAY-6401 for sending.")
    assert "PAY-6401 is dated 23 Nov 2026 and the records give no time for it." in reply.splitlines()[4]


def test_fcs_the_account_takeover_lists_the_events_and_the_recall(client):
    *_, args, saved, reply = fcs_run(client, "FRD-3003")
    rows = table(reply)
    events = [r for r in rows if r[1].startswith("Security event")]
    assert [r[3][:30] for r in events] == ["When: 23 Nov 2026, 10:02. Even", "When: 23 Nov 2026, 10:09. Even",
                                           "When: 23 Nov 2026, 10:15. Even", "When: 23 Nov 2026, 10:41. Even"]
    assert {r[5] for r in events} == {TO} and events[-1][6].startswith("39 minutes after the first event (10:02).")
    channel = [r for r in rows if r[1] == "How the payments were made"][0]
    assert channel[2] == "DEV-77A1C" and "Connection from: Brevnia (XB)." in channel[3] and channel[5] == TO
    last = reply.splitlines()[-1]
    assert last.startswith("Recommendation: refund, which recalls the payment PAY-6402 and blocks online banking. A recall asks "
                           "the receiving bank and does not guarantee the money comes back.")
    assert "does not guarantee that the money comes back" in args["customer_message"]


def test_fcs_the_subscription_has_its_own_row_and_goes_to_disputes(client):
    *_, args, saved, reply = fcs_run(client, "FRD-3004")
    rows = table(reply)
    same, usual, flagged = rows[1], rows[2], rows[3]
    assert same[1] == "Three earlier payments to the same merchant" and same[2] == "CTX-2006-S01 to CTX-2006-S03" and same[5] == AWAY
    assert same[3] == ("24 Aug 2026, 03:10, USD 11.99, Streamline Video Club, Port Ilvane, Meridia (XM), online, card not present; "
                       "23 Sep 2026, 03:10, USD 11.99, Streamline Video Club, Port Ilvane, Meridia (XM), online, card not present; "
                       "23 Oct 2026, 03:10, USD 11.99, Streamline Video Club, Port Ilvane, Meridia (XM), online, card not present.")
    assert usual[1] == "The card's usual payments" and "Streamline" not in usual[3] and usual[2] == "CTX-2006-H01 to CTX-2006-021"
    assert flagged[2] == "CTX-2006-S04" and flagged[5] == AWAY
    statement = [r for r in rows if r[2] == "CNT-5206"][0]
    assert statement[1] == "Customer says: Card charge not recognised" and "He says he never signed up to anything." in statement[3]
    assert "belongs with disputes in the cards system" in reply.splitlines()[-1]


@pytest.mark.parametrize("answer, fault", [
    ("The customer says the purchases are not hers.", "it is not one JSON object with a list of records"),
    (lambda a: dict(a, case_id="FRD-3002"), "it names case FRD-3002"),
    (lambda a: dict(a, records=a["records"][:-1]), "it does not answer FN-3001-2"),
    (lambda a: dict(a, records=a["records"] + a["records"][:1]), "it answers CNT-5201 twice"),
    (lambda a: dict(a, records=[dict(a["records"][0], id="CNT-5299")] + a["records"][1:]), "CNT-5299, which is not a contact or a note"),
    (lambda a: dict(a, records=[dict(a["records"][0], mark="fraud")] + a["records"][1:]), 'the mark "fraud" for CNT-5201'),
    (lambda a: dict(a, records=[dict(a["records"][0], customer=["She was at home all night and is telling the truth."])] + a["records"][1:]),
     "are not a sentence of the record, letter for letter"),
    (lambda a: dict(a, records=[dict(a["records"][0], customer=a["records"][0]["customer"][:1])] + a["records"][1:]), "CNT-5201 leaves out"),
    (lambda a: dict(a, records=[dict(a["records"][0], bank=a["records"][0]["customer"][:1])] + a["records"][1:]), "CNT-5201 gives a sentence twice"),
    (lambda a: dict(a, records=[dict(a["records"][0], bank="none")] + a["records"][1:]), '"bank" of CNT-5201 is not a list of sentences'),
], ids=["not JSON", "another case", "a record left out", "a record twice", "a record not on the case", "a mark outside the list",
        "words not in the record", "a sentence left out", "a sentence on both sides", "not a list"])
def test_fcs_a_wrong_answer_is_refused_and_nothing_is_saved(client, answer, fault):
    s = step(FCS)
    case, rule, card_payments, payments, question = reads(client, "FRD-3001")
    given = answer(right_answer(question, as_text=False)) if callable(answer) else answer
    with pytest.raises(SystemExit) as stop:
        s.check_answer(case, rule, card_payments, payments, json.dumps(given) if isinstance(given, dict) else given)
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING)
    assert read(client, "/fraud/cases/FRD-3001")["summaries"] == []


def test_fcs_a_sentence_copied_with_another_end_mark_is_the_records_sentence(client):
    s = step(FCS)
    case, rule, card_payments, payments, question = reads(client, "FRD-3001")
    answer = right_answer(question, as_text=False)
    answer["records"][0]["customer"] = [t.rstrip(".") for t in answer["records"][0]["customer"]]
    judged = s.check_answer(case, rule, card_payments, payments, {"text": json.dumps(answer)})
    assert judged["records"]["CNT-5201"]["customer"] == question["records"][0]["sentences"]


def test_fcs_a_mark_the_code_cannot_see_is_wrong_passes_and_can_turn_the_recommendation(client):
    """What still rests on the model: for FRD-3002 the call-back marked as pointing to fraud is a well-formed answer. It
    passes every check, and the recommendation turns from release to block (the payment is held). README, What still
    rests on the model."""
    s = step(FCS)
    case, rule, card_payments, payments, question = reads(client, "FRD-3002")
    answer = right_answer(question, as_text=False)
    answer["records"][1]["mark"] = TO
    *_, args, saved, reply = fcs_run(client, "FRD-3002", json.dumps(answer))
    assert args["recommended_action"] == "block" and reply.splitlines()[-1].startswith("Recommendation: block, which cancels the held payment PAY-6401.")


@pytest.mark.parametrize("message, found", [
    ("FRD-3001", "FRD-3001"),
    ("Summarise fraud case FRD-3001 and recommend block, release or refund.", "FRD-3001"),
    ("case_id: FRD-3001", "FRD-3001"),
    ("case_id FRD-3001", "FRD-3001"),
    ('{"case_id": "FRD-3001"}', "FRD-3001"),
    ("Summarise fraud case FRD-3001. FRD-3001", "FRD-3001"),
    ("summarise frd-3001", "FRD-3001"),
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice", "lower case"])
def test_fcs_the_first_step_reads_every_shape_of_input(message, found):
    assert step(FCS).find_case_id(message) == found


@pytest.mark.parametrize("case_id", CASES)
def test_fcs_the_first_step_takes_the_case_from_the_whole_desk_message(case_id):
    """The desk's account of FRD-3002 and FRD-3004 names the customer's earlier fraud case as well. Only the id is taken,
    and an id the account names as an earlier fraud case is not the case."""
    message = desk_message(case_id)
    assert "Fraud case id: %s" % case_id in message
    assert step(FCS).find_case_id(message) == case_id


@pytest.mark.parametrize("message, fault", [("Summarise the fraud case on Marguerite Oakhaven's card.", "It names none."),
                                            ("Compare FRD-3001 with FRD-3003.", "It names FRD-3001, FRD-3003.")])
def test_fcs_a_message_without_one_case_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(FCS).find_case_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_fcs_a_case_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with FRD-3999: the Tool step's read fails with the system's own words, before the model
    and before any save."""
    test = the_test(FCS, "Bank connected, a case the system does not hold")
    assert step(FCS).find_case_id(test["input"]) == "FRD-3999"
    answer = client.get("/fraud/cases/FRD-3999", headers=H)
    assert answer.status_code == 404 and "No fraud case with id FRD-3999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


def test_fcs_another_case_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(FCS).checked_case(read(client, "/fraud/cases/FRD-3001"), "FRD-3002")
    assert "The message names FRD-3002 and the fraud case that was read is FRD-3001." in str(stop.value)


def test_fcs_reads_that_do_not_belong_to_the_case_stop_before_the_model(client):
    s = step(FCS)
    case, rule, card_payments, payments, _ = reads(client, "FRD-3001")
    with pytest.raises(SystemExit) as stop:
        s.prepare(case, read(client, "/fraud/rules/FRD-RULE-002"), card_payments, payments)
    assert "The rule that was read is not FRD-RULE-001" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(case, rule, read(client, "/fraud/cases/FRD-3004/card-payments"), payments)
    assert "The card payments that were read are not those of FRD-3001" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(case, rule, card_payments, read(client, "/payments/payments", customer_id="CUS-1015"))
    assert "The payments that were read are not those of CUS-1012" in str(stop.value)


def test_fcs_a_decided_case_is_refused_by_the_save_with_the_systems_words(client):
    s = step(FCS)
    case, rule, card_payments, payments, question = reads(client, "FRD-3001")
    judged = s.check_answer(case, rule, card_payments, payments, right_answer(question))
    body = s.save_body(case, rule, card_payments, payments, judged)
    assert client.post("/fraud/cases/FRD-3001/decision", json={"decision": "refund", "decided_by": "Analyst"}, headers=H).status_code == 200
    answer = client.post("/fraud/cases/FRD-3001/summary", json={k: v for k, v in body.items() if k != "case_id"}, headers=H)
    assert answer.status_code == 409 and "already decided" in answer.text
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, rule, card_payments, payments, judged, answer.json())
    assert "did not say that the case summary of FRD-3001 was saved" in str(stop.value)


def test_fcs_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(FCS)
    reads_, judged, args, saved, _ = fcs_run(client, "FRD-3001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["recommended_action"] = "release"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*reads_, judged, changed)
    assert "does not hold the case summary that was built" in str(stop.value)


@pytest.mark.parametrize("arrival", [0, 1, 2, 3])
def test_fcs_a_case_that_arrives_by_the_event_is_summarised(client, arrival):
    """Not tests of tests.yaml: the cases of the arrival, as workflow.yaml's checks on a cluster name them. Each record
    is marked by its words: a customer abroad who told the bank, a takeover, a forgotten subscription, a denied payment."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/fraud-case", headers=H).json()
    case_id = made["item_id"]
    case, rule, card_payments, payments, question = reads(client, case_id, "Summarise fraud case %s." % case_id)
    # The record the arrival added is marked by its words; the customer's older records are background.
    added = {0: AWAY, 1: BACKGROUND, 2: TO, 3: TO}[arrival]
    def mark(x):
        return added if x["subject"] == "Travelling for work" or x["date"] >= case["opened"][:10] else BACKGROUND
    answer = {"case_id": case_id, "records": [{"id": x["id"], "mark": mark(x), "bank": [], "customer": x["sentences"]}
                                              for x in question["records"]]}
    *_, args, saved, reply = fcs_run(client, case_id, json.dumps(answer), "Summarise fraud case %s." % case_id)
    assert args["recommended_action"] == {0: "release", 1: "refund", 2: "release", 3: "block"}[arrival], reply
    assert reply.splitlines()[-1].endswith("The fraud analyst decides.")


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ["FRD-3001", "FRD-3002"])
def test_fcs_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, case_id):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(FCS)
    message = desk_message(case_id)
    files = code_files_of(FCS)
    assert run(pasted(files["1"], "", {"trigger.case_id": case_id}, as_json)) == case_id
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == case_id
    case = read(client, "/fraud/cases/%s" % found)
    ids = json.loads(run(pasted(files["2"], message, {"get_fraud_case": case, "find_the_case": found}, as_json)))
    assert ids == s.checked_case(case, case_id)
    rule = read(client, "/fraud/rules/%s" % ids["rule_id"])
    card_payments = read(client, "/fraud/cases/%s/card-payments" % found)
    payments = read(client, "/payments/payments", customer_id=ids["customer_id"], limit=200)
    given = {"get_fraud_case": case, "get_fraud_rule": rule, "list_fraud_case_card_payments": card_payments, "search_payments": payments}
    question = json.loads(run(pasted(files["3"], message, given, as_json)))
    assert question == s.prepare(case, rule, card_payments, payments)
    answer = right_answer(question)
    args = json.loads(run(pasted(files["4"].replace("$n_read_the_records", answer), message, given, as_json)))
    judged = s.check_answer(case, rule, card_payments, payments, answer)
    assert args == s.save_body(case, rule, card_payments, payments, judged)
    saved = save(client, "/fraud/cases/%s/summary" % case_id, args, "case_id")
    reply = run(pasted(files["5"].replace("$n_read_the_records", answer), message, dict(given, save_fraud_case_summary=saved), as_json))
    assert reply == s.render_reply(case, rule, card_payments, payments, judged, saved)

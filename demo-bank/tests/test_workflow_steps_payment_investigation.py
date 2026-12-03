"""The workflow of Payment Investigation: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the investigation's
read holds the payment, its timeline, its messages and the rules, and code writes every row and every sentence.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PI = "payment-investigation"
if PI not in FORMS:
    pytest.skip("the workflow folder of Payment Investigation is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "payments"
AUTHOR = "Payment Investigation (workflow form)"
TESTS = {"INV-5001": "Bank connected, a payment credited after a hold at the correspondent bank",
         "INV-5002": "Bank connected, a short payment where a charge was deducted although the sender paid all charges",
         "INV-5003": "Bank connected, a payment returned because the account is closed"}
EARLIER = "Bank connected, a question about earlier payments to the same beneficiary"


def desk_message(investigation_id: str) -> str:
    """The desk's one message: the drafting instruction for the Investigation kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == investigation_id][0]
    return config["routing"]["kinds"][case["kind"]]["instruction"] + "\n\n" + json.dumps(case, ensure_ascii=False)


def reads(client, investigation_id: str, message: str = ""):
    """Steps 2 to 5 of workflow/README.md: every read the workflow makes, in order."""
    s = step(PI)
    asked = s.find_investigation_id(message or "Investigate %s and draft the reply to the customer." % investigation_id)
    case = read(client, "/payments/investigations/%s" % asked)
    q = s.search_by(s.checked_read(case, asked))
    by_name = read(client, "/payments/payments", beneficiary_name=q["beneficiary_name"])
    return {"asked": asked, "case": case, "question": q, "by_name": by_name}


def pi_run(client, investigation_id: str, message: str = ""):
    """One run of the workflow on this bank."""
    s = step(PI)
    r = reads(client, investigation_id, message)
    worked = s.assembled(r["case"], r["by_name"])
    args = json.loads(json.dumps(s.save_body(worked)))
    saved = save(client, "/payments/investigations/%s/reply-draft" % r["asked"], args, "investigation_id")
    return r, worked, args, saved, s.render_reply(worked, saved)


@pytest.mark.parametrize("investigation_id", sorted(TESTS))
def test_pi_a_run_on_the_desk_message_passes_the_checks_of_its_test(client, investigation_id):
    test = the_test(PI, TESTS[investigation_id])
    before = read(client, "/payments/payments/%s" % read(client, "/payments/investigations/%s" % investigation_id)["payment_id"])
    r, worked, args, saved, reply = pi_run(client, investigation_id, desk_message(investigation_id))
    assert failures(reply, test["checks"]) == [], reply
    after = read(client, "/payments/investigations/%s" % investigation_id)
    for c in test["checks"]:
        if c["check"] == "record_holds":
            assert c["read"] == "get_payment_investigation" and c["with"] == {"investigation_id": investigation_id}
            assert record_holds(after[c["items"]], c) == []
    assert record_holds(after["reply_drafts"], {"latest": {"drafted_by": AUTHOR, "reply_text": args["reply_text"],
                                                           "key_findings": args["key_findings"]}}) == []
    assert after["status"] == "open"
    assert read(client, "/payments/payments/%s" % before["payment_id"]) == before


def test_pi_the_question_on_earlier_payments_is_answered_by_the_run(client):
    test = the_test(PI, EARLIER)
    r, worked, args, saved, reply = pi_run(client, "INV-5001", test["input"])
    assert r["asked"] == "INV-5001"
    assert failures(reply, test["checks"]) == [], reply
    assert [x["payment_id"] for x in r["by_name"]["items"]] == ["PAY-6001"]
    row = [x for x in worked["rows"] if x["finding"] == "Earlier payments to the same beneficiary"][0]
    assert row["mark"] == "confirmed" and row["note"].startswith("No earlier payment to Gideon Faircloth was found.")


@pytest.mark.parametrize("investigation_id, marks, rules", [
    ("INV-5001", ["confirmed"] * 6, ["No rule needed"] * 6),
    ("INV-5002", ["confirmed"] * 7 + ["to correct", "confirmed"], ["No rule needed"] * 5 + ["MTB-PAY-RULE-105"] * 3 + ["No rule needed"]),
    ("INV-5003", ["confirmed"] * 6 + ["missing", "confirmed"], ["No rule needed"] * 4 + ["MTB-PAY-RULE-106"] * 3 + ["No rule needed"]),
])
def test_pi_the_rows_are_the_right_answer_of_scenarios_md(client, investigation_id, marks, rules):
    r, worked, args, saved, reply = pi_run(client, investigation_id)
    assert [x["mark"] for x in worked["rows"]] == marks
    assert [x["rule"] for x in worked["rows"]] == rules
    assert [x["number"] for x in worked["rows"]] == list(range(1, len(marks) + 1))
    assert reply.splitlines()[-1] == "Proposal: approve the reply to the customer"
    assert len(worked["summary"]) <= 5 and saved["draft"]["version"] == 1


def test_pi_inv_5001_gives_the_date_credited_and_the_hold(client):
    r, worked, args, saved, reply = pi_run(client, "INV-5001")
    assert "It was credited to the beneficiary's account at Tessaly Mutual Bank on 21 November 2026." in args["reply_text"]
    assert "On 19 November 2026 our record of the payment says: Held at the correspondent bank" in args["reply_text"]
    assert "No record gives the amount settled or credited." in worked["rows"][0]["note"]


def test_pi_inv_5002_gives_the_shortfall_and_the_claim_not_yet_made(client):
    r, worked, args, saved, reply = pi_run(client, "INV-5002")
    row = [x for x in worked["rows"] if x["finding"] == "Amount that arrived"][0]
    assert row["what_the_records_show"] == ("Instructed USD 25,000.00<br>Settled USD 24,962.50<br>Credited USD 24,962.50 on "
                                            "18 Nov 2026<br>Difference USD 37.50")
    assert "we will claim the USD 37.50 back from the intermediary bank" in args["reply_text"]
    assert "This has not been done yet." in args["reply_text"]


def test_pi_inv_5003_names_the_account_in_the_table_and_not_in_the_reply(client):
    r, worked, args, saved, reply = pi_run(client, "INV-5003")
    assert "ACC-1006-01" in reply.split("Draft reply. Not sent.")[0]
    assert "ACC-1006-01" not in args["reply_text"] and "XQ66" not in args["reply_text"]
    assert "because the beneficiary's account is closed" in args["reply_text"]


def test_pi_an_investigation_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with INV-5999: the Tool step's read fails with the system's own words and the run ends
    before any save. Those words pass the test's checks of the reply."""
    test = the_test(PI, "Bank connected, an investigation the system does not hold")
    assert step(PI).find_investigation_id(test["input"]) == "INV-5999"
    answer = client.get("/payments/investigations/INV-5999", headers=H)
    assert answer.status_code == 404 and "No investigation with id INV-5999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


@pytest.mark.parametrize("number", [1, 2, 3, 4])
def test_pi_a_simulated_arrival_without_the_records_is_referred_and_saves_nothing(client, number):
    """The bank's simulated arrivals carry a timeline of one step and messages without the amounts: no record gives the
    date credited, the shortfall or the credit back, so each run stops before the save and guesses nothing."""
    for _ in range(number):
        made = client.post("/admin/simulate/payment-investigation", headers=H).json()
    s = step(PI)
    assert s.find_investigation_id(made["message"]) == made["item_id"]
    case = read(client, "/payments/investigations/%s" % made["item_id"])
    by_name = read(client, "/payments/payments", beneficiary_name=s.search_by(case)["beneficiary_name"])
    with pytest.raises(SystemExit) as stop:
        s.assembled(case, by_name)
    assert "refer it to a person. Nothing was saved." in str(stop.value)
    assert read(client, "/payments/investigations/%s" % made["item_id"])["reply_drafts"] == []


def _changed(case, change):
    case = json.loads(json.dumps(case))
    change(case)
    return case


@pytest.mark.parametrize("investigation_id, change, fault", [
    ("INV-5001", lambda c: c.update(rule_ids=["MTB-PAY-RULE-105"]), "lists the bank rules MTB-PAY-RULE-105"),
    ("INV-5002", lambda c: c.update(rule_ids=[]), "is answered under MTB-PAY-RULE-105"),
    ("INV-5001", lambda c: c.update(type="duplicate_payment"), "of the type duplicate_payment"),
    ("INV-5002", lambda c: c["payment"].update(charges_bearer="SHA"), "was sent with charges SHA"),
    ("INV-5002", lambda c: c["payment"]["messages"][1]["key_fields"].update(settled_amount="24950.00 USD"), "do not add up"),
    ("INV-5002", lambda c: c["rules"][0].update(text="Charges are as instructed."), "does not say that the bank claims it back"),
    ("INV-5001", lambda c: c["payment"]["messages"][1]["key_fields"].update(credited_on="2026-11-22"), "do not settle the date"),
    ("INV-5001", lambda c: c["payment"].update(timeline=c["payment"]["timeline"][:3]), "gives no date it was credited"),
    ("INV-5003", lambda c: c["payment"]["messages"][1]["key_fields"].update(return_reason="MS03"), "gives the reason MS03"),
    ("INV-5003", lambda c: c["payment"]["timeline"][3].update(note="Credited back to the sender."), "credited back in full"),
])
def test_pi_records_that_do_not_settle_the_reply_refer_the_case(client, investigation_id, change, fault):
    r = reads(client, investigation_id)
    with pytest.raises(SystemExit) as stop:
        step(PI).assembled(_changed(r["case"], change), r["by_name"])
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)


def test_pi_an_earlier_payment_of_the_same_customer_is_named(client):
    r = reads(client, "INV-5001")
    by_name = json.loads(json.dumps(r["by_name"]))
    by_name["items"].append(dict(by_name["items"][0], payment_id="PAY-5990", created="2026-10-02", amount=900.0))
    by_name["items"].append(dict(by_name["items"][0], payment_id="PAY-5991", customer_id="CUS-1099"))
    by_name["count"] = by_name["total_matches"] = 3
    worked = step(PI).assembled(r["case"], by_name)
    assert "Earlier payments of CUS-1014 to Gideon Faircloth: PAY-5990, USD 900.00, 2 Oct 2026, credited." in worked["summary"][3]
    assert "PAY-5991 is not a payment of CUS-1014" in worked["summary"][3]


def test_pi_a_search_that_does_not_return_every_match_is_unclear(client):
    r = reads(client, "INV-5001")
    by_name = dict(r["by_name"], total_matches=40)
    row = step(PI).assembled(r["case"], by_name)["rows"][-1]
    assert row["mark"] == "unclear" and "earlier payments may be missing" in row["note"]


@pytest.mark.parametrize("message, fault", [("Investigate the payment to Gideon Faircloth.", "It names none."),
                                            ("Compare INV-5001 with INV-5002.", "It names INV-5001, INV-5002.")])
def test_pi_a_message_without_one_investigation_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PI).find_investigation_id(message)
    assert fault in str(stop.value)


@pytest.mark.parametrize("message", [
    "INV-5001",
    "Investigate INV-5001 and draft the reply to the customer.",
    "investigation_id: INV-5001",
    "investigation_id INV-5001",
    json.dumps({"investigation_id": "INV-5001"}),
    "Investigate INV-5001. INV-5001",
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice"])
def test_pi_the_first_code_step_reads_every_shape_of_input(message):
    assert step(PI).find_investigation_id(message) == "INV-5001"


def test_pi_the_first_code_step_reads_the_desk_message():
    for investigation_id in TESTS:
        assert step(PI).find_investigation_id(desk_message(investigation_id)) == investigation_id


def test_pi_another_investigation_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(PI).checked_read(read(client, "/payments/investigations/INV-5001"), "INV-5002")
    assert "The message names INV-5002 and the investigation that was read is INV-5001." in str(stop.value)


def test_pi_a_closed_investigation_is_not_answered(client):
    case = dict(read(client, "/payments/investigations/INV-5001"), status="closed")
    with pytest.raises(SystemExit) as stop:
        step(PI).checked_read(case, "INV-5001")
    assert "INV-5001 is closed" in str(stop.value)


def test_pi_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PI)
    r, worked, args, saved, _ = pi_run(client, "INV-5002")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["reply_text"] = "Dear customer, the charge has been refunded."
    with pytest.raises(SystemExit) as stop:
        s.render_reply(worked, changed)
    assert "does not hold the reply that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(worked, {"applied": False, "detail": "refused"})
    assert "did not say that the draft reply for INV-5002 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("investigation_id", sorted(TESTS))
def test_pi_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, investigation_id):
    s = step(PI)
    message = desk_message(investigation_id)
    files = code_files_of(PI)
    found = run(pasted(files["1"], "", {"trigger.investigation_id": investigation_id}, as_json))
    assert found == investigation_id
    assert run(pasted(files["1"], message, {}, as_json)) == investigation_id
    r = reads(client, investigation_id, message)
    q = json.loads(run(pasted(files["2"], message, {"get_payment_investigation": r["case"], "find_the_investigation": found}, as_json)))
    assert q == r["question"]
    values = {"get_payment_investigation": r["case"], "search_by_name": r["by_name"]}
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    worked = s.assembled(r["case"], r["by_name"])
    assert args == s.save_body(worked)
    saved = save(client, "/payments/investigations/%s/reply-draft" % investigation_id, args, "investigation_id")
    reply = run(pasted(files["4"], message, dict(values, save_investigation_reply=saved), as_json))
    assert reply == s.render_reply(worked, saved)

"""The workflow of Payment Exception Repair: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which chooses a
purpose code from the payment reference under the purpose code rule and says no code is asked for under every other
rule. These tests play the model's part with the right answer and with wrong ones.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PER = "payment-exception-repair"
if PER not in FORMS:
    pytest.skip("the workflow folder of Payment Exception Repair is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "payments"
NOT_ASKED = {"mark": "no purpose code is asked for", "code": "", "says": ""}
TESTS = {"REP-7001": "Bank connected, swapped digits in an IBAN corrected from an earlier payment",
         "REP-7002": "Bank connected, a BIC that does not match the bank, corrected from the directory",
         "REP-7003": "Bank connected, a missing beneficiary address taken from an earlier payment",
         "REP-7004": "Bank connected, a missing purpose code chosen from the invoice reference, and the source named"}


def desk_message(repair_id: str) -> str:
    """The desk's one message: the drafting instruction for the Repair kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == repair_id][0]
    return config["routing"]["kinds"][case["kind"]]["instruction"] + "\n\n" + json.dumps(case, ensure_ascii=False)


def right_answer(repair_id: str, payment_id: str, code: str = "", says: str = "") -> str:
    """The model's right answer, as the text a model step gives."""
    body = dict(NOT_ASKED) if not code else {"mark": "a code from the rule's list", "code": code, "says": says}
    return json.dumps({"repair_id": repair_id, "payment_id": payment_id, **body})


def answer_for(item: dict) -> str:
    if item["rule_id"] == "MTB-PAY-RULE-104":
        return right_answer(item["repair_id"], item["payment_id"], "GDDS", "dental chair spare parts")
    return right_answer(item["repair_id"], item["payment_id"])


def reads(client, repair_id: str, message: str = ""):
    """Steps 2 to 10 of workflow/README.md: every read the workflow makes, in order."""
    s = step(PER)
    asked = s.find_repair_id(message or "Propose the repair for %s." % repair_id)
    item = read(client, "/payments/repairs/%s" % asked)
    q = s.question(s.checked_read(item, asked))
    by_name = read(client, "/payments/payments", beneficiary_name=q["beneficiary_name"])
    bank = read(client, "/payments/reference/banks", name=q["bank_name"])
    chosen = s.choose_source(item, by_name)
    earlier = read(client, "/payments/payments/%s" % chosen["payment_id"])
    checked = read(client, "/payments/reference/iban/%s" % chosen["iban"])
    by_account = read(client, "/payments/payments", beneficiary_account=chosen["iban"])
    return {"item": item, "question": q, "by_name": by_name, "bank": bank, "chosen": chosen, "earlier": earlier,
            "checked": checked, "by_account": by_account}


def per_run(client, repair_id: str, message: str = "", answer=None):
    """One run of the workflow on this bank, with the model's part played."""
    s = step(PER)
    r = reads(client, repair_id, message)
    worked = s.assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"],
                         answer if answer is not None else answer_for(r["item"]))
    args = json.loads(json.dumps(s.save_body(worked)))
    saved = save(client, "/payments/repairs/%s/proposal" % repair_id, args, "repair_id")
    return r, worked, args, saved, s.render_reply(worked, saved)


@pytest.mark.parametrize("repair_id", sorted(TESTS))
def test_per_a_run_on_the_desk_message_passes_the_checks_of_its_test(client, repair_id):
    test = the_test(PER, TESTS[repair_id])
    before = read(client, "/payments/payments/%s" % read(client, "/payments/repairs/%s" % repair_id)["payment_id"])
    r, worked, args, saved, reply = per_run(client, repair_id, desk_message(repair_id))
    assert failures(reply, test["checks"]) == [], reply
    drafts = read(client, "/payments/repairs/%s" % repair_id)["proposals"]
    assert record_holds(drafts, {"latest": {"drafted_by": "Payment Exception Repair (workflow form)",
                                            "corrections": args["corrections"], "explanation": args["explanation"]},
                                 "filled": ["corrections", "explanation"]}) == []
    after = read(client, "/payments/payments/%s" % before["payment_id"])
    assert after == before and after["status"] == "held"
    assert read(client, "/payments/repairs/%s" % repair_id)["status"] == "held"


@pytest.mark.parametrize("repair_id, field, old, new, source", [
    ("REP-7001", "beneficiary_iban", "XB82BRVN73201150000124", "XB82BRVN73201150000142", "Source: PAY-6050 beneficiary IBAN"),
    ("REP-7002", "beneficiary_bic", "QNMKXQQ1", "TESLXTT1", "Source: bank directory entry TESLXTT1 (Tessaly Mutual Bank)"),
    ("REP-7003", "beneficiary_address", "", "Smelter Row 12, Velmora, Aldoria", "Source: PAY-6051 beneficiary address"),
    ("REP-7004", "purpose_code", "", "GDDS", 'Source: payment reference "Invoice RD-88412 dental chair spare parts"')])
def test_per_the_right_answer_of_scenarios_md(client, repair_id, field, old, new, source):
    r, worked, args, saved, reply = per_run(client, repair_id)
    assert args["corrections"] == [{"field": field, "old_value": old, "new_value": new,
                                    "rule_relied_on": r["item"]["rule_id"]}]
    first = worked["rows"][0]
    assert first["mark"] == "to correct" and first["what_the_records_show"] == "Held: %s<br>Corrected: %s" % (old or "none", new)
    assert first["rule_and_source"] == "Rule: %s<br>%s" % (r["item"]["rule_id"], source)
    assert all(row["mark"] == "confirmed" for row in worked["rows"][1:])
    assert reply.splitlines()[-1].startswith("Proposal: approve the repair: ")
    assert [row["number"] for row in worked["rows"]] == list(range(1, len(worked["rows"]) + 1))


def test_per_the_searches_of_rep_7001_are_the_ones_scenarios_md_gives(client):
    r, worked, *_ = per_run(client, "REP-7001")
    assert [x["payment_id"] for x in r["by_name"]["items"]] == ["PAY-6101", "PAY-6050"]
    assert r["chosen"] == {"payment_id": "PAY-6050", "iban": "XB82BRVN73201150000142"}
    assert [x["payment_id"] for x in r["by_account"]["items"]] == ["PAY-6050"]
    assert r["checked"]["valid"] is True
    assert "finds PAY-6101 and PAY-6050" in worked["summary"][3] and "finds PAY-6050." in worked["summary"][3]


def test_per_the_searches_of_rep_7003_find_the_earlier_and_the_held_payment(client):
    r, worked, *_ = per_run(client, "REP-7003")
    assert r["chosen"] == {"payment_id": "PAY-6051", "iban": "XA28ALDB55210030008816"}
    assert sorted(x["payment_id"] for x in r["by_account"]["items"]) == ["PAY-6051", "PAY-6103"]


@pytest.mark.parametrize("repair_id", ["REP-7002", "REP-7004"])
def test_per_a_rule_that_takes_no_earlier_payment_reads_the_held_payment_itself(client, repair_id):
    r = reads(client, repair_id)
    assert r["chosen"]["payment_id"] == r["item"]["payment_id"]
    assert "Earlier payment" not in " ".join(row["field"] for row in step(PER).assembled(
        r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], answer_for(r["item"]))["rows"])


def test_per_a_repair_item_the_system_does_not_hold_ends_at_the_read(client):
    """The last test of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any
    save. Those words pass the test's checks of the reply."""
    test = the_test(PER, "Bank connected, a repair item the system does not hold")
    assert step(PER).find_repair_id(test["input"]) == "REP-7999"
    answer = client.get("/payments/repairs/REP-7999", headers=H)
    assert answer.status_code == 404 and "No repair item with id REP-7999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


@pytest.mark.parametrize("answer, fault", [
    (right_answer("REP-7004", "PAY-6104", "GDDX", "dental chair spare parts"), "it gives the code GDDX, which MTB-PAY-RULE-104 does not list"),
    (right_answer("REP-7004", "PAY-6104", "GDDS", "dental chairs"), "does not hold letter for letter"),
    (right_answer("REP-7004", "PAY-6104", "GDDS", "goods for a dental clinic"), "does not hold letter for letter"),
    (right_answer("REP-7004", "PAY-6104", "GDDS", ""), "it quotes fewer than 3"),
    (right_answer("REP-7003", "PAY-6104", "GDDS", "dental chair spare parts"), "it names repair item REP-7003"),
    (right_answer("REP-7004", "PAY-6101", "GDDS", "dental chair spare parts"), "it names payment PAY-6101"),
    (right_answer("REP-7004", "PAY-6104"), "a purpose code is asked for under MTB-PAY-RULE-104 and it says none is asked for"),
    (json.dumps({"repair_id": "REP-7004", "payment_id": "PAY-6104", "mark": "goods", "code": "GDDS", "says": ""}), 'the mark "goods"'),
    (json.dumps({"repair_id": "REP-7004", "payment_id": "PAY-6104", "mark": "the reference does not settle it", "code": "GDDS",
                 "says": ""}), "still gives a code"),
    ("GDDS, because the reference names dental chair spare parts.", "not one JSON object with a mark"),
])
def test_per_a_wrong_answer_of_the_model_is_refused_before_the_save(client, answer, fault):
    r = reads(client, "REP-7004")
    with pytest.raises(SystemExit) as stop:
        step(PER).assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], answer)
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)
    assert read(client, "/payments/repairs/REP-7004")["proposals"] == []


@pytest.mark.parametrize("answer", [
    right_answer("REP-7004", "PAY-6104", "GDDS.", "dental chair spare parts."),
    {"text": right_answer("REP-7004", "PAY-6104", "GDDS", "dental chair spare parts")},
    "Here it is: " + right_answer("REP-7004", "PAY-6104", "GDDS", "dental chair spare parts"),
], ids=["an end mark copied", "text under one key", "words before the object"])
def test_per_a_right_answer_in_another_wrapping_is_accepted_and_gives_the_same_draft(client, answer):
    r = reads(client, "REP-7004")
    s = step(PER)
    given = s.assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], answer)
    plain = s.assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], answer_for(r["item"]))
    assert given == plain


def test_per_the_reply_quotes_the_whole_reference_and_not_the_span_the_model_chose(client):
    r = reads(client, "REP-7004")
    s = step(PER)
    short = s.assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"],
                        right_answer("REP-7004", "PAY-6104", "GDDS", "spare parts"))
    assert short == s.assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], answer_for(r["item"]))
    assert "spare parts" not in json.dumps(short).replace("dental chair spare parts", "")


@pytest.mark.parametrize("repair_id", ["REP-7001", "REP-7002", "REP-7003"])
def test_per_under_another_rule_the_model_must_say_no_code_is_asked_for(client, repair_id):
    r = reads(client, repair_id)
    wrong = right_answer(repair_id, r["item"]["payment_id"], "GDDS", r["item"]["payment"]["reference"][:10])
    with pytest.raises(SystemExit) as stop:
        step(PER).assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], wrong)
    assert "no purpose code is asked for under %s" % r["item"]["rule_id"] in str(stop.value)


def test_per_a_reference_that_does_not_settle_the_code_refers_the_repair(client):
    r = reads(client, "REP-7004")
    unsettled = json.dumps({"repair_id": "REP-7004", "payment_id": "PAY-6104", "mark": "the reference does not settle it",
                            "code": "", "says": ""})
    with pytest.raises(SystemExit) as stop:
        step(PER).assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], unsettled)
    assert 'The reference of PAY-6104, "Invoice RD-88412 dental chair spare parts", does not settle' in str(stop.value)
    assert "The repair is for a person to settle. Nothing was saved" in str(stop.value)


def test_per_no_earlier_payment_gives_no_value_and_refers_the_repair(client):
    """The first simulated arrival is a wrong IBAN with no earlier payment to the same beneficiary: no record gives the
    value, so the run stops before any save and guesses nothing."""
    made = client.post("/admin/simulate/payment-repair", headers=H).json()
    s = step(PER)
    item = read(client, "/payments/repairs/%s" % made["item_id"])
    assert item["rule_id"] == "MTB-PAY-RULE-101"
    q = s.question(item)
    with pytest.raises(SystemExit) as stop:
        s.choose_source(item, read(client, "/payments/payments", beneficiary_name=q["beneficiary_name"]))
    assert "no record gives the beneficiary IBAN" in str(stop.value) and "Nothing was saved" in str(stop.value)
    assert read(client, "/payments/repairs/%s" % made["item_id"])["proposals"] == []


def test_per_a_simulated_arrival_with_a_wrong_bic_is_corrected_from_the_directory(client):
    """The second simulated arrival is a BIC that belongs to another bank: the run takes the BIC from the directory."""
    client.post("/admin/simulate/payment-repair", headers=H)
    made = client.post("/admin/simulate/payment-repair", headers=H).json()
    r, worked, args, saved, reply = per_run(client, made["item_id"], made["message"])
    assert args["corrections"][0]["field"] == "beneficiary_bic" and args["corrections"][0]["old_value"] == "ALDBXAA1"
    assert args["corrections"][0]["new_value"] == "ROVAXRR1" and saved["draft"]["version"] == 1


@pytest.mark.parametrize("message, fault", [("Propose the repair for the held payment to Alder Wharf.", "It names none."),
                                            ("Compare REP-7001 with REP-7002.", "It names REP-7001, REP-7002.")])
def test_per_a_message_without_one_repair_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PER).find_repair_id(message)
    assert fault in str(stop.value)


@pytest.mark.parametrize("message", [
    "REP-7001",
    "Propose the repair for REP-7001.",
    "repair_id: REP-7001",
    "repair_id REP-7001",
    json.dumps({"repair_id": "REP-7001"}),
    "Propose the repair for REP-7001. REP-7001",
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice"])
def test_per_the_first_code_step_reads_every_shape_of_input(message):
    assert step(PER).find_repair_id(message) == "REP-7001"


def test_per_the_first_code_step_reads_the_desk_message():
    for repair_id in TESTS:
        assert step(PER).find_repair_id(desk_message(repair_id)) == repair_id


def test_per_another_repair_item_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(PER).checked_read(read(client, "/payments/repairs/REP-7001"), "REP-7002")
    assert "The message names REP-7002 and the repair item that was read is REP-7001." in str(stop.value)


def test_per_a_released_repair_item_is_not_proposed_again(client):
    per_run(client, "REP-7002")
    client.post("/payments/repairs/REP-7002/release", json={"approved_by": "A. Tester"}, headers=H)
    with pytest.raises(SystemExit) as stop:
        step(PER).checked_read(read(client, "/payments/repairs/REP-7002"), "REP-7002")
    assert "REP-7002 is released" in str(stop.value)


def test_per_a_payment_read_in_full_that_is_not_the_one_chosen_stops(client):
    r = reads(client, "REP-7001")
    other = read(client, "/payments/payments/PAY-6051")
    with pytest.raises(SystemExit) as stop:
        step(PER).assembled(r["item"], r["by_name"], r["bank"], other, r["checked"], r["by_account"], answer_for(r["item"]))
    assert "The payment read in full is PAY-6051 and the payment chosen is PAY-6050." in str(stop.value)


def test_per_another_customers_payment_to_the_same_beneficiary_is_not_a_source(client):
    r = reads(client, "REP-7001")
    by_name = json.loads(json.dumps(r["by_name"]))
    for row in by_name["items"]:
        if row["payment_id"] == "PAY-6050":
            row["customer_id"] = "CUS-1099"
    with pytest.raises(SystemExit) as stop:
        step(PER).choose_source(r["item"], by_name)
    assert "No credited earlier payment of CUS-1011 to Alder Wharf Marine Supplies" in str(stop.value)


def test_per_two_earlier_payments_with_different_ibans_are_unclear_and_refer_the_repair(client):
    r = reads(client, "REP-7001")
    by_name = json.loads(json.dumps(r["by_name"]))
    twin = dict([x for x in by_name["items"] if x["payment_id"] == "PAY-6050"][0], payment_id="PAY-6049",
                beneficiary_account="XB45BRVN73201150000999")
    by_name["items"].append(twin)
    by_name["count"] = by_name["total_matches"] = len(by_name["items"])
    with pytest.raises(SystemExit) as stop:
        step(PER).choose_source(r["item"], by_name)
    assert "give different IBANs" in str(stop.value) and "Nothing was saved" in str(stop.value)


def test_per_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PER)
    r, worked, args, saved, _ = per_run(client, "REP-7001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["corrections"][0]["new_value"] = "XB82BRVN73201150000124"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(worked, changed)
    assert "does not hold the proposal that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(worked, {"applied": False, "detail": "refused"})
    assert "did not say that the proposal for REP-7001 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("repair_id", sorted(TESTS))
def test_per_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, repair_id):
    s = step(PER)
    message = desk_message(repair_id)
    files = code_files_of(PER)
    found = run(pasted(files["1"], "", {"trigger.repair_id": repair_id}, as_json))
    assert found == repair_id
    assert run(pasted(files["1"], message, {}, as_json)) == repair_id
    r = reads(client, repair_id, message)
    q = json.loads(run(pasted(files["2"], message, {"get_repair_item": r["item"], "find_the_repair": found}, as_json)))
    assert q == r["question"]
    chosen = json.loads(run(pasted(files["3"], message, {"get_repair_item": r["item"], "search_by_name": r["by_name"]}, as_json)))
    assert chosen == r["chosen"]
    values = {"get_repair_item": r["item"], "search_by_name": r["by_name"], "lookup_bank": r["bank"], "get_payment": r["earlier"],
              "validate_iban": r["checked"], "search_by_account": r["by_account"], "choose_the_code": json.loads(answer_for(r["item"]))}
    args = json.loads(run(pasted(files["4"], message, values, as_json)))
    worked = s.assembled(r["item"], r["by_name"], r["bank"], r["earlier"], r["checked"], r["by_account"], answer_for(r["item"]))
    assert args == s.save_body(worked)
    saved = save(client, "/payments/repairs/%s/proposal" % repair_id, args, "repair_id")
    reply = run(pasted(files["5"], message, dict(values, propose_repair=saved), as_json))
    assert reply == s.render_reply(worked, saved)



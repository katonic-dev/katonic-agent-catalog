"""Changes of one system that another system reads: an entry is paid back once whichever system pays it, and what the bank
gives back is not money paid in (SCENARIOS.md, Account servicing and Complaints). The texts a change keeps can be read and stored."""

import json

import pytest

from conftest import H, TODAY

LEAD = "Rowena Maddock-Pyle"
FEE = "TXN-100901-0019"
REFUND = {"transaction_id": FEE, "ground": "second_fee_in_month", "approved_by": LEAD, "reason": "Two fees on one day."}


def post(client, path, body, expect=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def response(**more):
    return {"response_text": "We looked into it.", "outcome": "upheld", "log_entry": "Fees, upheld.", "redress_amount": 12.0,
            "redress_account_id": "ACC-1009-01", **more}


def answer(client, complaint, **more):
    post(client, f"/complaints/complaints/{complaint}/response-draft", response(**more))
    return post(client, f"/complaints/complaints/{complaint}/send", {"approved_by": "S. Pellworth"})


def fees(client, account):
    return client.get(f"/core/accounts/{account}/fees", headers=H).json()


def of_the_customer(store, customer):
    """An open complaint of the customer that is not linked to the fee, made for the test."""
    c = store.data["complaints"]["CMP-1001"]
    assert c["customer_id"] == customer
    c["linked"]["transaction_ids"] = []
    return "CMP-1001"


def test_a_fee_named_only_in_what_a_redress_is_for_is_not_paid_back_a_second_time(client, store):
    complaint = of_the_customer(store, "CUS-1009")
    answer(client, complaint, redress_description=f"The second fee, {FEE}, paid back.")
    said = post(client, "/deposits/accounts/ACC-1009-01/fee-refunds", REFUND, expect=409)["detail"]
    assert complaint in said and FEE in said and said.endswith("Nothing was changed.")


def test_a_fee_another_complaint_paid_back_in_its_description_is_not_paid_by_a_second_complaint(client, store):
    complaint = of_the_customer(store, "CUS-1009")
    store.data["complaints"]["CMP-T1"] = {**store.data["complaints"][complaint], "complaint_id": "CMP-T1", "response_drafts": [], "sent": None,
                                          "linked": {k: list(v) for k, v in store.data["complaints"][complaint]["linked"].items()}}
    answer(client, complaint, redress_description=f"The second fee, {FEE}, paid back.")
    post(client, "/complaints/complaints/CMP-T1/response-draft", response(refund_transaction_ids=[FEE]))
    said = post(client, "/complaints/complaints/CMP-T1/send", {"approved_by": "S. Pellworth"}, expect=409)["detail"]
    assert complaint in said and said.endswith("Nothing was changed.")


def test_what_the_bank_gives_back_is_not_counted_as_paid_in(client, store):
    accounts = ("ACC-1014-01", "ACC-1011-01", "ACC-1009-01")
    before = {a: fees(client, a) for a in accounts}
    post(client, "/deposits/standing-orders/SO-3014/refunds", {"transaction_id": "TXN-101401-0013", "approved_by": LEAD, "reason": "Paid after the cancellation."})
    post(client, "/processing/chargebacks/CBK-5006/cardholder-credit", {"approved_by": "Verity Stallbrook"})
    answer(client, "CMP-1001", redress_amount=50.0)
    for a in accounts:
        after = fees(client, a)
        for key in ("paid_in_counted", "paid_in_own_accounts", "paid_in_total"):
            assert after["totals"][key] == before[a]["totals"][key], (a, key)
        assert [m["paid_in_counted"] for m in after["by_month"]] == [m["paid_in_counted"] for m in before[a]["by_month"]], a
    booked = {t["type"] for t in store.data["transactions"].values() if t["account_id"] in accounts and "-R" in t["transaction_id"]}
    assert booked == {"payment_refund", "chargeback_credit", "redress"}


# ---------------------------------------------------------------- the texts a change keeps

SAID = "The records were read."


def one(path, **body):
    """A right call: its address, its body, the text that says why and the other texts it takes, and the draft saved before it."""
    return {"path": path, "body": body, "words": "reason", "texts": (), "before": ()}


TEXTS = {
    "refund_account_fee": one("/deposits/accounts/ACC-1009-01/fee-refunds", **REFUND),
    "refund_standing_order_payment": one("/deposits/standing-orders/SO-3014/refunds", transaction_id="TXN-101401-0013", approved_by=LEAD, reason=SAID),
    "decide_direct_debit_refund_claim": {
        **one("/deposits/mandates/DDM-4001/refund-claims/decision", draft_version=1, decision="pay", decided_by=LEAD, reason=SAID),
        "before": ("/deposits/mandates/DDM-4001/refund-claims", {
            "collection_ids": ["DDC-5001"], "reason": "amount_above_mandate_limit", "amount_claimed": 446.42, "explanation": SAID})},
    "agree_loan_arrangement": {
        **one("/loans/loans/LN-9101/arrangements", draft_version=1, agreed_by="Hesper Quarmby", reason=SAID, customer_agreed_on=TODAY),
        "texts": ("customer_agreed_on",),
        "before": ("/loans/loans/LN-9101/arrangement-drafts", {"kind": "payment_deferral", "rationale": SAID})},
    "correct_loan_arrears_record": one("/loans/loans/LN-9002/arrears-correction", corrected_by="Corisande Halloway", reason=SAID),
    "claim_deducted_charge": one("/payments/investigations/INV-5002/charge-claim", amount=37.5, approved_by="Jocasta Wenlock-Dane", reason=SAID),
    "send_investigation_reply": {
        **one("/payments/investigations/INV-5001/send", draft_version=1, sent_by="Jocasta Wenlock-Dane", note=SAID), "words": None, "texts": ("note",),
        "before": ("/payments/investigations/INV-5001/reply-draft", {"reply_text": SAID})},
    "decide_referred_break": {
        **one("/recon/breaks/BRK-4006/lead-decision", draft_version=1, decision="match_net", matched_entry_ids=["LED-7601", "LED-7602"],
              decided_by="Leopold Haverstock", reason=SAID), "texts": ("matched_entry_ids",),
        "before": ("/recon/breaks/BRK-4006/proposal", {"resolution": "refer_to_person", "evidence": [SAID]})},
    "decide_loan_application": {
        **one("/lending/applications/LAP-8001/decision", draft_version=1, decision="approve", decided_by="Linnet Osgathorpe", reason=SAID),
        "texts": ("exception_reason", "message_to_applicant"),
        "before": ("/lending/applications/LAP-8001/credit-memo", {
            "memo_text": SAID, "recommendation": "approve", "ratios": [{"name": "debt_to_income", "value": 0.2}],
            "figure_sources": [{"figure": "amount", "value": "as asked", "source_document_id": "RECORD"}]})},
    "decide_supplier_assessment": one("/audit/supplier-assessments/TPA-3011/decision", draft_version=1, decision="ask_supplier",
                                      decided_by="Fenella Croxdale", reason=SAID),
    "close_monitoring_alert": {
        **one("/aml/alerts/TMA-3004/close", draft_version=1, decided_by="R. Teague", note=SAID), "words": "note",
        "before": ("/aml/alerts/TMA-3004/investigation", {
            "findings": [{"finding": SAID, "evidence_ids": ["TMA-3004"]}], "narrative": SAID, "recommendation": "no_case"})},
    "decide_compliance_referral": {
        **one("/onboarding/applications/ONB-1003/compliance-decision", draft_version=1, decision="same_person", decided_by="Thaddeus Grindleford", reason=SAID),
        "before": ("/onboarding/applications/ONB-1003/file", {
            "screening_result": {"screened_name": "The applicant", "outcome": "strong_match", "top_entry_id": "WL-9001", "top_score": 100},
            "recommendation": "refer_to_compliance"})},
    "credit_cardholder": {**one("/processing/chargebacks/CBK-5006/cardholder-credit", approved_by="Verity Stallbrook", note=SAID),
                          "words": None, "texts": ("note",)},
    "send_complaint_response": {
        **one("/complaints/complaints/CMP-1004/send", approved_by="S. Pellworth", note=SAID), "words": None, "texts": ("note",),
        "before": ("/complaints/complaints/CMP-1004/response-draft", {"response_text": SAID, "outcome": "upheld", "log_entry": SAID})},
    "decide_onboarding_application": {**one("/onboarding/applications/ONB-1001/decision", decision="approve", decided_by="A. Officer", note=SAID),
                                      "words": None, "texts": ("note", "message_to_applicant")},
    "complete_kyc_review": {
        **one("/onboarding/reviews/KYR-1001/complete", signed_off_by="P. Signer", note=SAID), "words": None,
        "texts": ("note", "rating_change_approved_by", "match_cleared_in_compliance", "match_cleared_reason"),
        "before": ("/onboarding/reviews/KYR-1001/profile-draft", {"proposed_risk_rating": "standard", "rating_reason": SAID})},
}


def ready(client, operation):
    """The case of an operation with its draft saved, and the summary that names the operation in the system's own document."""
    case = TEXTS[operation]
    if operation == "decide_supplier_assessment":
        from test_decisions_audit import save
        save(client, "TPA-3011")
    elif case["before"]:
        post(client, *case["before"])
    return case


def refused_with_422(client, store, path, body):
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    r = client.post(path, headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    assert r.status_code == 422 and r.json()["applied"] is False, (body, r.status_code, r.text[:300])
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return r.json()["detail"]


@pytest.mark.parametrize("operation", [k for k, v in TEXTS.items() if v["words"]])
def test_the_reason_a_change_keeps_can_be_read(client, store, operation):
    case = ready(client, operation)
    field = case["words"]
    for blank in (" ", "\t", "\u00a0", " \t\u00a0", "\u200b", "\u3164"):
        said = refused_with_422(client, store, case["path"], {**case["body"], field: blank})
        assert f"body.{field}: " in said and "no visible character" in said and said.endswith("Nothing was changed."), said
    refused_with_422(client, store, case["path"], {**case["body"], field: ""})
    system = case["path"].split("/")[1]
    texts = [op["description"] for item in client.get(f"/{system}/openapi.json", headers=H).json()["paths"].values() for op in item.values()
             if op["operationId"] == operation]
    assert len(texts) == 1 and f"{field} with no visible character" in texts[0], "the description names the refusal"
    post(client, case["path"], case["body"])


@pytest.mark.parametrize("operation", TEXTS)
def test_a_text_that_cannot_be_stored_is_refused_before_anything_is_changed(client, store, operation):
    """Half of a pair of characters stands for nothing, and no answer that holds it can be sent."""
    case = ready(client, operation)
    for field in filter(None, (case["words"], *case["texts"])):
        for half in ("x\ud800", "\udfff"):
            refused_with_422(client, store, case["path"], {**case["body"], field: [half] if field == "matched_entry_ids" else half})
    post(client, case["path"], case["body"])
    assert client.get("/admin/changes", headers=H).status_code == 200


# ---------------------------------------------------------------- a card payment is paid back once

CLOSE = "/processing/chargebacks/CBK-5005/close-unanswered"
CREDIT = "/processing/chargebacks/%s/cardholder-credit"
CARD_REDRESS = {"response_text": "We refund the card payment CTX-2004-016 of chargeback CBK-5005.", "redress_amount": 34.05,
                "redress_account_id": "ACC-1001-01"}


def redress_refused(client, store, complaint, *said, **more):
    post(client, f"/complaints/complaints/{complaint}/response-draft", response(**more))
    before = json.dumps(store.data, default=str)
    detail = post(client, f"/complaints/complaints/{complaint}/send", {"approved_by": "S. Pellworth"}, expect=409)["detail"]
    assert all(words in detail for words in said) and detail.endswith("Nothing was changed."), detail
    assert json.dumps(store.data, default=str) == before


def test_a_card_payment_credited_for_a_chargeback_is_not_paid_again_by_a_complaint(client, store):
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    paid = post(client, CREDIT % "CBK-5005", {"approved_by": "Ottoline Firbank"})["credit"]["transaction_id"]
    for more in (CARD_REDRESS, {**CARD_REDRESS, "response_text": "Sorry.", "redress_description": "Chargeback CBK-5005"},
                 {**CARD_REDRESS, "response_text": "Sorry.", "log_entry": "ctx-2004-016 paid back", "redress_amount": 40.0}):
        redress_refused(client, store, "CMP-1004", "CBK-5005", "CTX-2004-016", paid, "USD 34.05", **more)
    answer(client, "CMP-1004", **{**CARD_REDRESS, "response_text": "We are sorry that the card was blocked."})


def test_a_card_payment_a_fraud_case_or_another_complaint_paid_is_not_paid_again_by_a_complaint(client, store):
    t = store.data["card_transactions"]["CTX-2004-016"]
    t.update(status="refunded", refund={"case_id": "FRD-9999", "amount": 34.05})
    redress_refused(client, store, "CMP-1004", "CTX-2004-016", "fraud case FRD-9999", **CARD_REDRESS)
    t["status"] = "posted"
    first = store.data["complaints"]["CMP-1004"]
    store.data["complaints"]["CMP-T1"] = {**first, "complaint_id": "CMP-T1", "response_drafts": [], "sent": None}
    answer(client, "CMP-1004", **CARD_REDRESS)
    redress_refused(client, store, "CMP-T1", "Complaint CMP-1004", **CARD_REDRESS)


def test_a_card_payment_of_another_customer_does_not_stop_a_redress(client, store):
    post(client, CREDIT % "CBK-5006", {"approved_by": "Verity Stallbrook"})
    answer(client, "CMP-1004", **{**CARD_REDRESS, "response_text": "Unlike CTX-2007-K01, your payment was yours."})


def test_the_check_and_the_cards_system_know_that_a_card_payment_was_paid(client, store):
    post(client, CREDIT % "CBK-5006", {"approved_by": "Verity Stallbrook"})
    dispute = {"transaction_ids": ["CTX-2007-K01"], "reason": "goods_not_received"}
    before = json.dumps(store.data, default=str)
    said = post(client, "/cards/cards/CRD-2007/disputes", dispute, expect=409)["detail"]
    assert "CTX-2007-K01" in said and "CBK-5006" in said and said.endswith("Nothing was changed.")
    assert json.dumps(store.data, default=str) == before
    waiting = lambda: [f["record_ids"][0] for f in client.get("/processing/processing-check", headers=H).json()["items"] if f["kind"] == "cardholder_not_credited"]
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    assert waiting() == ["CBK-5005"]
    answer(client, "CMP-1004", **CARD_REDRESS)
    assert waiting() == [], "the complaint paid it"
    post(client, CREDIT % "CBK-5005", {"approved_by": "Ottoline Firbank"}, expect=409)


def not_credited(client):
    return [f for f in client.get("/processing/processing-check", headers=H).json()["items"] if f["kind"] == "cardholder_not_credited"]


def test_a_redress_smaller_than_the_chargeback_leaves_the_finding(client, store):
    post(client, CREDIT % "CBK-5006", {"approved_by": "Verity Stallbrook"})
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    answer(client, "CMP-1004", **{**CARD_REDRESS, "redress_amount": 10.0, "response_text": "The USD 34.05 of CBK-5005 will be credited."})
    found, = not_credited(client)
    assert found["record_ids"] == ["CBK-5005", "CMP-1004"] and found["amount"] == 34.05
    assert all(words in found["sentence"] for words in ("CMP-1004", "USD 10.00 towards the USD 34.05 of CBK-5005", "still owed")), found["sentence"]
    post(client, CREDIT % "CBK-5005", {"approved_by": "Ottoline Firbank"}, expect=409)
    sent = store.data["complaints"]["CMP-1004"]["sent"]
    for paid, left in ((34.04, True), (34.05, False), (50.0, False)):
        sent["redress_amount"] = paid
        assert bool(not_credited(client)) is left, paid
    sent["redress_entries"] = [{"type": "fee_refund", "amount": 20.0}, {"type": "redress", "amount": 30.0}]
    assert "USD 30.00 towards" in not_credited(client)[0]["sentence"], "the refund of a fee pays the fee"


@pytest.mark.parametrize("kind, booked", [("fee", "fee_refund"), ("transfer_out", "payment_refund")])
def test_a_refund_of_another_entry_does_not_pay_a_won_chargeback_the_answer_names(client, store, kind, booked):
    post(client, CREDIT % "CBK-5006", {"approved_by": "Verity Stallbrook"})
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    entries, twice = store.data["transactions"], "TXN-100101-9999"
    entries["TXN-PAY-6201"]["type"] = kind
    entries[twice] = {**entries["TXN-PAY-6201"], "transaction_id": twice}
    sent = answer(client, "CMP-1004", redress_amount=530.0, redress_account_id="ACC-1001-01", refund_transaction_ids=[twice],
                  response_text="We refund the second entry. Chargeback CBK-5005 is handled apart.")["sent"]
    assert [(e["type"], e["amount"]) for e in sent["redress_entries"]] == [(booked, 530.0)]
    found, = not_credited(client)
    assert found["record_ids"] == ["CBK-5005", "CMP-1004"] and "USD 0.00 towards the USD 34.05 of CBK-5005" in found["sentence"], found
    store.data["complaints"]["CMP-1004"].update(status="open", sent=None)
    del entries[sent["redress_transaction_id"]]
    answer(client, "CMP-1004", redress_amount=564.05, redress_account_id="ACC-1001-01", refund_transaction_ids=[twice],
           response_text="We refund the second entry and CBK-5005.")
    assert not_credited(client) == [], "the rest of the redress pays the chargeback"


def test_a_redress_that_names_two_won_chargebacks_covers_both_or_neither(client, store):
    post(client, CREDIT % "CBK-5006", {"approved_by": "Verity Stallbrook"})
    cases, cards = store.data["cp_chargebacks"], store.data["card_transactions"]
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    cards["CTX-T-1"] = {**cards["CTX-2004-016"], "card_transaction_id": "CTX-T-1"}
    cases["CBK-T1"] = {**cases["CBK-5005"], "chargeback_id": "CBK-T1", "card_transaction_id": "CTX-T-1", "amount": 10.0}
    answer(client, "CMP-1004", **{**CARD_REDRESS, "response_text": "We refund CBK-5005 and CBK-T1."})
    assert [f["record_ids"][0] for f in not_credited(client)] == ["CBK-5005", "CBK-T1"]
    assert all("USD 34.05 towards the USD 44.05 of CBK-5005, CBK-T1" in f["sentence"] for f in not_credited(client))
    store.data["complaints"]["CMP-1004"]["sent"]["redress_amount"] = 44.05
    assert not_credited(client) == []


# ---------------------------------------------------------------- an id is read however it is written

WRITTEN = ("_%s_", "**%s**", "\u2011", "\u2013")


def as_written(style, record_id):
    return style % record_id if "%s" in style else record_id.replace("-", style)


@pytest.mark.parametrize("style", WRITTEN)
@pytest.mark.parametrize("record_id", ["CBK-5005", "CTX-2004-016"])
def test_a_card_payment_is_paid_once_however_its_id_is_written(client, store, style, record_id):
    text = {**CARD_REDRESS, "response_text": f"We refund {as_written(style, record_id)}."}
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    before = json.dumps(store.data["complaints"]["CMP-1004"])
    post(client, CREDIT % "CBK-5005", {"approved_by": "Ottoline Firbank"})
    redress_refused(client, store, "CMP-1004", "CBK-5005", **text)
    post(client, "/admin/reset", {})
    post(client, CLOSE, {"closed_by": "Quentin Larkrise"})
    assert json.dumps(store.data["complaints"]["CMP-1004"]) == before
    answer(client, "CMP-1004", **text)
    said = post(client, CREDIT % "CBK-5005", {"approved_by": "Ottoline Firbank"}, expect=409)["detail"]
    assert "Complaint CMP-1004" in said and said.endswith("Nothing was changed.")


# The operations that pay an entry back, each with the entry. That of the claim is read from its collection.
PAY_BACK = {"refund_account_fee": FEE, "refund_standing_order_payment": "TXN-101401-0013", "decide_direct_debit_refund_claim": ""}


@pytest.mark.parametrize("style", WRITTEN)
@pytest.mark.parametrize("operation", PAY_BACK)
def test_an_entry_a_complaint_names_is_not_paid_back_however_its_id_is_written(client, store, operation, style):
    case = ready(client, operation)
    entry = PAY_BACK[operation] or store.data["dep_collections"]["DDC-5001"]["transaction_id"]
    c = store.data["complaints"]["CMP-1001"]
    c["linked"]["transaction_ids"] = []
    c["sent"] = {"sent_on": TODAY, "redress_amount": 12.0, "redress_currency": "USD", "response_text": f"We refund {as_written(style, entry)}.", "log_entry": ""}
    before = json.dumps(store.data, default=str)
    said = post(client, case["path"], case["body"], expect=409)["detail"]
    assert "Complaint CMP-1001" in said and entry in said and said.endswith("Nothing was changed."), said
    assert json.dumps(store.data, default=str) == before


@pytest.mark.parametrize("style", WRITTEN)
def test_a_complaint_does_not_pay_a_fee_again_however_its_id_is_written(client, store, style):
    text = {"response_text": f"We refund {as_written(style, FEE)}."}
    complaint = of_the_customer(store, "CUS-1009")
    first = store.data["complaints"][complaint]
    store.data["complaints"]["CMP-T1"] = {**first, "complaint_id": "CMP-T1", "response_drafts": [], "linked": {k: list(v) for k, v in first["linked"].items()}}
    answer(client, "CMP-T1", **text)
    redress_refused(client, store, complaint, FEE, "CMP-T1", refund_transaction_ids=[FEE])
    redress_refused(client, store, complaint, FEE, "CMP-T1", **text)
    del store.data["complaints"]["CMP-T1"]
    entry = next(k for k, t in store.data["transactions"].items() if t["narrative"] == "Complaint redress CMP-T1")
    del store.data["transactions"][entry]
    post(client, "/deposits/accounts/ACC-1009-01/fee-refunds", REFUND)
    redress_refused(client, store, complaint, FEE, "already paid back", **text)

"""The supplier's answer to a claim and to an invoice query, and the payment of an approved invoice: the Supplier Payment
Rules AP-1 to AP-5, the planted cases of SCENARIOS.md, and the same cases on other dates."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from change_checks import accepted, refused, set_day
from changes_purchasing import match_line
from conftest import H, TODAY, make_env
from retailer.app import create_app

DN, INV = "/purchasing/delivery-notes", "/purchasing/invoices"
MOZZARELLA, FLOUR, PEPPERS = "Mozzarella, shredded", "Pizza flour, 25 kg bag", "Green peppers"
CLAIMS = {"DN-4135": ("short_delivery", MOZZARELLA, 200, "kg", 4900.0), "DN-4142": ("wrong_item", "Pizza box, large", 8000, "each", 4400.0),
          "DN-4149": ("damaged", "Onions, white", 120, "kg", 336.0)}
DIFFERENCES = {"INV-88214": ("item", MOZZARELLA, "agrees", 0.0), "INV-3391": ("item", "Pizza box, medium", "agrees", 0.0),
               "INV-77102": ("price", FLOUR, "price_differs", 900.0), "INV-5120": ("quantity", PEPPERS, "quantity_differs", 496.0),
               "INV-6417": ("not_on_order", "Delivery charge", "not_on_order", 180.0),
               "INV-9034": ("not_received", MOZZARELLA, "not_received", 4900.0)}


@pytest.fixture(scope="module")
def service():
    app = create_app(make_env())
    with TestClient(app) as client:
        yield client, app.state.ctx.store


@pytest.fixture()
def shop(service):
    set_day(service[1], date.fromisoformat(TODAY))
    return service


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def post(client, path, body):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == 200, (path, r.text[:300])
    return r.json()


def today(store):
    return store.settings.retailer_today.isoformat()


def send_claim(client, number, claim=None):
    kind, item, quantity, unit, net = claim or CLAIMS[number]
    line = {"kind": kind, "item": item, "note_says": "more", "received": "less", "quantity_claimed": quantity, "unit": unit,
            "amount_claimed": net}
    post(client, f"{DN}/{number}/claim", {"lines": [line], "proposed_next_step": "send_claim", "message": "We claim the difference."})
    return post(client, f"{DN}/{number}/claim/send", {"sent_by": "F. Receiver"})


def match(client, number, *lines):
    lines = [match_line(*x) for x in lines or [DIFFERENCES[number]]]
    return post(client, f"{INV}/{number}/match", {"lines": lines, "proposed_next_step": "refer_to_the_buyer"})["draft"]["version"]


def query(client, number, *lines):
    match(client, number, *lines)
    post(client, f"{INV}/{number}/query", {"raised_by": "C. Payer", "message": "Please explain the difference."})


def approve(client, number):
    post(client, f"{INV}/{number}/approve", {"approved_by": "C. Payer"})


def claim_body(store, answer, amount, **more):
    return {"answer": answer, "amount_accepted": amount, "suppliers_words": "This is our answer.", "answered_on": today(store),
            "recorded_by": "C. Payer", **more}


def query_body(store, answer, credit=0.0, version=1, **more):
    return {"answer": answer, "credit_net": credit, "draft_version": version, "suppliers_words": "This is our answer.",
            "answered_on": today(store), "recorded_by": "C. Payer", **more}


def pay_body(store, number, amount, **more):
    return {"amount": amount, "scheduled_for": store.data["supplier_invoices"][number]["due_date"], "scheduled_by": "C. Payer", **more}


# ---------------------------------------------------------------- the answer to a claim

@pytest.mark.parametrize("number, answer, amount, status, with_tax, follows", [
    ("DN-4135", "accepted", 4900.0, "claim_accepted", 5635.0, "comes off invoice INV-9034"),
    ("DN-4135", "part_accepted", 4899.99, "claim_part_accepted", 5634.99, "comes off invoice INV-9034"),
    ("DN-4149", "part_accepted", 200.0, "claim_part_accepted", 230.0, "no invoice for PO-450164"),
    ("DN-4142", "accepted", 4400.0, "claim_accepted", 5060.0, "no invoice for PO-450161"),
    ("DN-4149", "refused", 0, "claim_refused", None, "Nothing comes off"),
])
def test_the_answer_to_a_claim_is_recorded_and_makes_a_debit_note(shop, number, answer, amount, status, with_tax, follows):
    client, store = shop
    send_claim(client, number)
    path, body = f"{DN}/{number}/claim/answer", claim_body(store, answer, amount, note="By letter.")
    r = accepted(client, path, body)
    assert r["status"] == status and follows in r["what_follows"]
    note = get(client, f"{DN}/{number}")
    held = note["claim_answer"]
    assert note == {"demo_data": True, **r["delivery_note"]} and note["status"] == status
    assert (held["answer"], held["amount_accepted"], held["recorded_by"], held["recorded_on"], held["note"]) == (
        answer, amount, "C. Payer", TODAY, "By letter.")
    if with_tax is None:
        assert held["debit_note"] is None
    else:
        debit = held["debit_note"]
        assert (debit["debit_note"], debit["net"], debit["amount"], debit["came_off"]) == ("DBN-0432", amount, with_tax, "")
        assert round(debit["net"] + debit["tax"], 2) == debit["amount"]
    assert [n["note_number"] for n in get(client, f"{DN}?status={status}")["items"]] == [number]
    refused(client, store, path, body, "already recorded by C. Payer")
    refused(client, store, path, claim_body(store, "refused", 0), "already recorded by C. Payer")
    refused(client, store, f"{DN}/{number}/claim/send", {"sent_by": "X"}, "already sent by F. Receiver")


def test_an_answer_to_a_claim_that_does_not_fit_is_refused(shop):
    client, store = shop
    path = f"{DN}/DN-4135/claim/answer"
    refused(client, store, f"{DN}/DN-4100/claim/answer", claim_body(store, "accepted", 0), "No claim was sent", "send_discrepancy_claim")
    refused(client, store, path, claim_body(store, "accepted", 4900.0), "No claim was sent")
    refused(client, store, f"{DN}/DN-0/claim/answer", claim_body(store, "accepted", 4900.0), "list_delivery_notes", status=404)
    send_claim(client, "DN-4135")
    for answer, amount in (("accepted", 5635.0), ("part_accepted", 4900.01), ("refused", 1e9)):
        refused(client, store, path, claim_body(store, answer, amount), "more than the claim of 4,900.00", "AP-5", status=422)
    for answer, amount in (("accepted", 4899.99), ("accepted", 0), ("part_accepted", 4900.0), ("part_accepted", 0),
                           ("part_accepted", 0.001), ("refused", 0.01)):
        refused(client, store, path, claim_body(store, answer, amount), "does not fit the answer", status=422)
    for day, words in (("2026-11-25", "after the retailer date"), ("2026-11-23", "before 2026-11-24, the day the claim was sent"),
                       ("2026-02-30", "is not a date"), ("2026-11-24T10:00:00+02:00", "is not a date"), ("", "is not a date")):
        refused(client, store, path, claim_body(store, "accepted", 4900.0, answered_on=day), words, status=422)
    for blank in ("", "  ", "\t", "\u00a0", "\u3164"):
        for field in ("recorded_by", "suppliers_words"):
            refused(client, store, path, claim_body(store, "accepted", 4900.0, **{field: blank}), field, status=422)


def test_the_answer_is_held_to_the_claim_that_was_sent_and_not_to_a_later_draft(shop):
    client, store = shop
    send_claim(client, "DN-4149")
    bigger = {"kind": "damaged", "item": "Onions, white", "note_says": "800 kg", "received": "0 kg", "quantity_claimed": 800,
              "unit": "kg", "amount_claimed": 2240.0}
    post(client, f"{DN}/DN-4149/claim", {"lines": [bigger], "proposed_next_step": "send_claim", "message": "More."})
    refused(client, store, f"{DN}/DN-4149/claim/answer", claim_body(store, "accepted", 2240.0), "claim of 336.00", status=422)
    accepted(client, f"{DN}/DN-4149/claim/answer", claim_body(store, "accepted", 336.0))


# ---------------------------------------------------------------- the answer to a query

@pytest.mark.parametrize("number, answer, credit, left", [
    ("INV-77102", "credit", 900.0, 30705.0), ("INV-5120", "credit", 496.0, 8031.6), ("INV-5120", "credit", 0.01, 8601.99),
    ("INV-6417", "charge_stands", 0, 7452.0), ("INV-9034", "credit", 4900.0, 8452.5)])
def test_the_answer_to_a_query_lets_the_invoice_be_approved_and_paid(shop, number, answer, credit, left):
    client, store = shop
    query(client, number)
    path, body = f"{INV}/{number}/query/answer", query_body(store, answer, credit)
    r = accepted(client, path, body)
    assert r["status"] == "query_answered" and r["invoice"]["query_answer"]["credit_net"] == credit
    assert (r["invoice"]["query_answer"]["credit"] is None) == (credit == 0)
    assert [i["invoice_number"] for i in get(client, f"{INV}?status=query_answered")["items"]] == [number]
    refused(client, store, path, body, "already recorded by C. Payer")
    refused(client, store, f"{INV}/{number}/query", {"raised_by": "D", "message": "Again."}, "already answered")
    refused(client, store, f"{INV}/{number}/payment", pay_body(store, number, left), "is not approved", "query_answered", "AP-1")
    approve(client, number)
    paid = accepted(client, f"{INV}/{number}/payment", pay_body(store, number, left))["payment"]
    assert paid["amount"] == left and (paid["deduction"] is None) == (credit == 0)
    if credit:
        assert paid["deduction"]["net"] == credit and paid["deduction"]["debit_note"] == ""


def test_an_answer_to_a_query_that_does_not_fit_is_refused(shop):
    client, store = shop
    path = f"{INV}/INV-77102/query/answer"
    refused(client, store, f"{INV}/INV-88214/query/answer", query_body(store, "charge_stands"), "No query was raised", "raise_invoice_query")
    refused(client, store, f"{INV}/INV-0/query/answer", query_body(store, "charge_stands"), "list_supplier_invoices", status=404)
    post(client, f"{INV}/INV-77102/query", {"raised_by": "C. Payer", "message": "The price differs."})
    refused(client, store, path, query_body(store, "credit", 900.0), "No match is saved", "save_invoice_match")
    match(client, "INV-77102")
    refused(client, store, path, query_body(store, "credit", 900.01), "net difference of 900.00", "AP-5", status=422)
    refused(client, store, path, query_body(store, "credit", 0), "does not fit the answer credit", status=422)
    refused(client, store, path, query_body(store, "charge_stands", 1.0), "does not fit the answer charge_stands", status=422)
    for day, words in (("2026-11-25", "after the retailer date"), ("2026-11-23", "the day the query was raised"), ("2027-02-29", "not a date")):
        refused(client, store, path, query_body(store, "credit", 900.0, answered_on=day), words, status=422)
    for blank in ("", " ", "\u00a0"):
        for field in ("recorded_by", "suppliers_words"):
            refused(client, store, path, query_body(store, "credit", 900.0, **{field: blank}), field, status=422)
    match(client, "INV-77102", ("price", FLOUR, "price_differs", 1e9))
    refused(client, store, path, query_body(store, "credit", 900.0, 1), "Version 1 is not the latest")
    refused(client, store, path, query_body(store, "credit", 27600.01, 2), "more than the net of invoice INV-77102", "AP-5", status=422)


def test_an_answer_leaves_an_approval_in_place(shop):
    client, store = shop
    query(client, "INV-77102")
    approve(client, "INV-77102")
    refused(client, store, f"{INV}/INV-77102/payment", pay_body(store, "INV-77102", 31740.0), "waiting for the supplier's answer", "AP-1")
    r = accepted(client, f"{INV}/INV-77102/query/answer", query_body(store, "credit", 900.0))
    assert r["status"] == "query_answered" and r["invoice"]["status"] == "approved"
    refused(client, store, f"{INV}/INV-77102/payment", pay_body(store, "INV-77102", 31740.0), "31,740.00", "30,705.00", "AP-2")
    accepted(client, f"{INV}/INV-77102/payment", pay_body(store, "INV-77102", 30705.0))


# ---------------------------------------------------------------- a difference is taken off once

def test_a_difference_taken_off_by_a_debit_note_is_not_credited(shop):
    client, store = shop
    send_claim(client, "DN-4135")
    query(client, "INV-9034")
    accepted(client, f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 4900.0))
    path = f"{INV}/INV-9034/query/answer"
    refused(client, store, path, query_body(store, "credit", 4900.0), "Debit note DBN-0432 of 4,900.00", "AP-4")
    refused(client, store, path, query_body(store, "credit", 0.01), "AP-4")
    accepted(client, path, query_body(store, "charge_stands"))
    approve(client, "INV-9034")
    accepted(client, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 8452.5))


def test_a_difference_taken_off_by_a_credit_is_not_accepted_on_the_claim(shop):
    client, store = shop
    send_claim(client, "DN-4135")
    query(client, "INV-9034")
    accepted(client, f"{INV}/INV-9034/query/answer", query_body(store, "credit", 2000.0))
    path = f"{DN}/DN-4135/claim/answer"
    refused(client, store, path, claim_body(store, "accepted", 4900.0), "credit of 2,000.00 net on invoice INV-9034", "AP-4")
    approve(client, "INV-9034")
    refused(client, store, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 11787.5), "DN-4135", "AP-1")
    accepted(client, path, claim_body(store, "refused", 0))
    accepted(client, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 11787.5))


@pytest.mark.parametrize("claim_first", [True, False])
def test_a_price_and_a_short_delivery_on_one_order_both_come_off(shop, claim_first):
    client, store = shop
    lines = [("price", MOZZARELLA, "price_differs", 100.0), ("not_received", " mozzarella,  SHREDDED", "not_received", 4900.0)]
    send_claim(client, "DN-4135")
    query(client, "INV-9034", *lines)
    steps = [(f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 4900.0)),
             (f"{INV}/INV-9034/query/answer", query_body(store, "credit", 100.0))]
    if claim_first:
        accepted(client, *steps[0])
        refused(client, store, steps[1][0], query_body(store, "credit", 100.01), "AP-4")
        accepted(client, *steps[1])
    else:
        for step in reversed(steps):
            accepted(client, *step)
    approve(client, "INV-9034")
    paid = accepted(client, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 8337.5))["payment"]
    assert (paid["deduction"]["net"], paid["deduction"]["amount"], paid["deduction"]["debit_note"]) == (5000.0, 5750.0, "DBN-0432")


def test_goods_named_another_way_in_the_match_are_taken_for_the_goods_of_the_claim(shop):
    client, store = shop
    send_claim(client, "DN-4135")
    query(client, "INV-9034", ("not_received", "Mozzarella", "not_received", 4900.0))
    accepted(client, f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 4900.0))
    refused(client, store, f"{INV}/INV-9034/query/answer", query_body(store, "credit", 4900.0), "AP-4")


# ---------------------------------------------------------------- the payment

def test_an_approved_invoice_that_agrees_is_scheduled_once_on_its_due_date(shop):
    client, store = shop
    path = f"{INV}/INV-88214/payment"
    refused(client, store, path, pay_body(store, "INV-88214", 13409.0), "is not approved", "AP-1", "approve_invoice_for_payment")
    match(client, "INV-88214")
    approve(client, "INV-88214")
    refused(client, store, path, pay_body(store, "INV-88214", 13409.0, scheduled_for="2026-11-30"), "2026-12-30", "AP-3", status=422)
    refused(client, store, path, pay_body(store, "INV-88214", 13409.0, scheduled_for="2026-12-31"), "AP-3", status=422)
    refused(client, store, path, pay_body(store, "INV-88214", 13409.0, scheduled_for="2026-13-01"), "not a date", status=422)
    for amount in (13408.99, 13409.01, 0, 1e9):
        refused(client, store, path, pay_body(store, "INV-88214", amount), "13,409.00", "AP-2")
    for blank in ("", " ", "\u00a0"):
        refused(client, store, path, pay_body(store, "INV-88214", 13409.0, scheduled_by=blank), "scheduled_by", status=422)
    r = accepted(client, path, pay_body(store, "INV-88214", 13409.0, note="With the December run."))
    row = get(client, "/purchasing/payments/PAY-7011")
    assert {"demo_data": True, **r["payment"]} == row
    assert set(row) - {"demo_data"} == set(store.data["supplier_payments"]["PAY-7006"])
    assert (row["status"], row["scheduled_for"], row["paid_on"], row["amount"], row["deduction"]) == ("scheduled", "2026-12-30", None, 13409.0, None)
    assert get(client, "/purchasing/payments?invoice_number=INV-88214&status=scheduled")["count"] == 1
    held = get(client, f"{INV}/INV-88214")["payment"]
    assert (held["payment_id"], held["scheduled_by"], held["scheduled_on"], held["note"]) == ("PAY-7011", "C. Payer", TODAY, "With the December run.")
    refused(client, store, path, pay_body(store, "INV-88214", 13409.0), "PAY-7011", "already scheduled")
    refused(client, store, f"{INV}/INV-3391/payment", pay_body(store, "INV-3391", 19147.5), "is not approved", "AP-1")
    refused(client, store, f"{INV}/INV-0/payment", pay_body(store, "INV-3391", 1), status=404)


def test_a_difference_that_nobody_settled_stops_the_payment(shop):
    client, store = shop
    path = f"{INV}/INV-77102/payment"
    match(client, "INV-77102")
    approve(client, "INV-77102")
    refused(client, store, path, pay_body(store, "INV-77102", 31740.0), "900.00 net", "AP-1", "save_invoice_match")
    match(client, "INV-77102", ("price", FLOUR, "price_differs", 0.0))
    refused(client, store, path, pay_body(store, "INV-77102", 31740.0), "a difference with no amount", "AP-1")
    match(client, "INV-77102", ("price", FLOUR, "price_differs", -10.0))  # the invoice charges less than the order
    accepted(client, path, pay_body(store, "INV-77102", 31740.0))


def test_a_later_match_with_a_larger_difference_than_the_supplier_answered_stops_the_payment(shop):
    client, store = shop
    query(client, "INV-77102")
    accepted(client, f"{INV}/INV-77102/query/answer", query_body(store, "charge_stands"))
    approve(client, "INV-77102")
    match(client, "INV-77102", ("price", FLOUR, "price_differs", 900.01))
    refused(client, store, f"{INV}/INV-77102/payment", pay_body(store, "INV-77102", 31740.0), "900.01 net", "AP-1")
    match(client, "INV-77102")
    accepted(client, f"{INV}/INV-77102/payment", pay_body(store, "INV-77102", 31740.0))


def test_a_claim_smaller_than_the_difference_settles_only_its_part(shop):
    client, store = shop
    send_claim(client, "DN-4135", ("short_delivery", MOZZARELLA, 100, "kg", 2450.0))
    accepted(client, f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 2450.0))
    match(client, "INV-9034")
    approve(client, "INV-9034")
    refused(client, store, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 11270.0), "2,450.00 net", "AP-1")


def test_a_claim_on_an_invoice_already_approved(shop):
    """The whole chain over two agents: delivery note, claim, answer, invoice, match, approval, payment."""
    client, store = shop
    match(client, "INV-9034")
    approve(client, "INV-9034")
    path = f"{INV}/INV-9034/payment"
    refused(client, store, path, pay_body(store, "INV-9034", 14087.5), "4,900.00 net", "AP-1")
    send_claim(client, "DN-4135")
    refused(client, store, path, pay_body(store, "INV-9034", 14087.5), "claim on delivery note DN-4135", "AP-1", "record_claim_answer")
    accepted(client, f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 4900.0))
    refused(client, store, path, pay_body(store, "INV-9034", 14087.5), "14,087.50", "8,452.50", "AP-2")
    paid = accepted(client, path, pay_body(store, "INV-9034", 8452.5))["payment"]
    assert paid["due_date"] == "2027-01-06" and paid["deduction"]["amount"] == 5635.0 and paid["deduction"]["tax"] == 735.0
    assert paid["deduction"]["debit_note"] == "DBN-0432" and paid["amount"] == round(paid["invoice_total"] - 5635.0, 2)
    assert get(client, f"{DN}/DN-4135")["claim_answer"]["debit_note"]["came_off"] == paid["payment_id"]


def test_a_claim_answered_after_the_payment_says_that_its_debit_note_came_off_nothing(shop):
    client, store = shop
    match(client, "INV-9034", ("item", MOZZARELLA, "agrees", 0.0))
    approve(client, "INV-9034")
    accepted(client, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 14087.5))
    send_claim(client, "DN-4135")
    r = accepted(client, f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 4900.0))
    assert "PAY-7011" in r["what_follows"] and r["delivery_note"]["claim_answer"]["debit_note"]["came_off"] == ""


def test_nothing_is_paid_when_the_agreed_difference_is_the_whole_invoice(shop):
    client, store = shop
    send_claim(client, "DN-4135", ("short_delivery", MOZZARELLA, 500, "kg", 12250.0))
    accepted(client, f"{DN}/DN-4135/claim/answer", claim_body(store, "accepted", 12250.0))
    match(client, "INV-9034")
    approve(client, "INV-9034")
    refused(client, store, f"{INV}/INV-9034/payment", pay_body(store, "INV-9034", 0), "Nothing is left to pay", "AP-2")


# ---------------------------------------------------------------- the rules, the arrivals and the reset

def test_the_payment_rules_are_served_with_how_to_test_each(shop):
    client, store = shop
    rules = get(client, "/purchasing/payment-rules")
    assert [r["rule_id"] for r in rules["rules"]] == ["AP-1", "AP-2", "AP-3", "AP-4", "AP-5"]
    assert all(r["how_to_test"] and r["applies_to"] and r["text"] for r in rules["rules"])
    assert (rules["payment_terms_days"], rules["tax_percent"]) == (45, 15)


def test_an_arrival_goes_through_the_same_steps(shop):
    client, store = shop
    for kind in ("supplier-invoice", "delivery-note"):
        for _ in range(2):
            ident = post(client, f"/admin/simulate/{kind}", {})["item_id"]
    assert ident == "DN-4502"
    send_claim(client, ident, ("short_delivery", "Butter, unsalted", 20, "kg", 620.0))
    assert accepted(client, f"{DN}/{ident}/claim/answer", claim_body(store, "accepted", 620.0))["delivery_note"]["claim_answer"]["debit_note"]["amount"] == 713.0
    query(client, "INV-4402", ("price", "Butter, unsalted", "price_differs", 120.0))
    accepted(client, f"{INV}/INV-4402/query/answer", query_body(store, "credit", 120.0))
    approve(client, "INV-4402")
    accepted(client, f"{INV}/INV-4402/payment", pay_body(store, "INV-4402", 2852.0))
    post(client, "/admin/reset/purchasing", {})
    assert get(client, "/purchasing/payments")["count"] == 10
    send_claim(client, "DN-4149")
    r = accepted(client, f"{DN}/DN-4149/claim/answer", claim_body(store, "accepted", 336.0))
    assert r["delivery_note"]["claim_answer"]["debit_note"]["debit_note"] == "DBN-0432"


# a month end, the turn of a year, weekend days, a leap day and the first days of April among them
DAYS = [date(*day) for day in ((2026, 12, 25), (2026, 12, 31), (2027, 1, 1), (2027, 2, 28), (2027, 4, 1), (2027, 5, 15), (2027, 8, 31),
                               (2027, 11, 17), (2028, 1, 1), (2028, 2, 29), (2028, 3, 1), (2028, 4, 2), (2028, 10, 31), (2028, 12, 31))]


def test_the_planted_cases_hold_on_other_dates(shop):
    client, store = shop
    for day in DAYS:
        set_day(store, day)
        claim, pay = f"{DN}/DN-4135/claim/answer", f"{INV}/INV-9034/payment"
        send_claim(client, "DN-4135")
        refused(client, store, claim, claim_body(store, "accepted", 5635.0), "AP-5", status=422)
        accepted(client, claim, claim_body(store, "accepted", 4900.0))
        query(client, "INV-9034")
        refused(client, store, f"{INV}/INV-9034/query/answer", query_body(store, "credit", 4900.0), "AP-4")
        accepted(client, f"{INV}/INV-9034/query/answer", query_body(store, "charge_stands"))
        approve(client, "INV-9034")
        refused(client, store, pay, pay_body(store, "INV-9034", 14087.5), "8,452.50", "AP-2")
        refused(client, store, pay, pay_body(store, "INV-9034", 8452.5, scheduled_for=today(store)), "AP-3", status=422)
        accepted(client, pay, pay_body(store, "INV-9034", 8452.5))
        refused(client, store, pay, pay_body(store, "INV-9034", 8452.5), "already scheduled")
        for number, credit, left in (("INV-77102", 900.0, 30705.0), ("INV-5120", 496.0, 8031.6), ("INV-6417", 0, 7452.0)):
            query(client, number)
            accepted(client, f"{INV}/{number}/query/answer", query_body(store, "credit" if credit else "charge_stands", credit))
            approve(client, number)
            accepted(client, f"{INV}/{number}/payment", pay_body(store, number, left))
        match(client, "INV-88214")
        approve(client, "INV-88214")
        accepted(client, f"{INV}/INV-88214/payment", pay_body(store, "INV-88214", 13409.0))
        refused(client, store, f"{INV}/INV-3391/payment", pay_body(store, "INV-3391", 19147.5), "is not approved")
        rows = store.data["supplier_payments"]
        assert list(rows)[-5:] == ["PAY-7011", "PAY-7012", "PAY-7013", "PAY-7014", "PAY-7015"]
        for p in rows.values():
            assert round(p["invoice_total"] - (p["deduction"]["amount"] if p["deduction"] else 0), 2) == p["amount"], (day, p["payment_id"])

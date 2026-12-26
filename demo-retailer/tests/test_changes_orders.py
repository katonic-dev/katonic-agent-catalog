"""The changes of the orders system that rest on a rule: the payment of an approved refund, and an order cancelled in time.
What holds for every change is in test_changes.py."""
from datetime import date

import pytest

from change_checks import EVERY_DAY, HALF, accepted, refused, set_day, state
from conftest import H, TODAY
from retailer.seed_care_desk import HELP_ARTICLES
from retailer.decisions import working_days_after
from retailer.seed_orders import CANCEL_RULE, REFUND_WORKING_DAYS, RETURNS_POLICY, build_orders, cancel_until, refund_due

# the first day, month ends and starts, the turns of the years, a leap day, the first days of April, days of a weekend
DAYS = [date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 2, 28), date(2027, 3, 1), date(2027, 4, 1), date(2027, 4, 3),
        date(2027, 7, 31), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1), date(2028, 4, 2), date(2028, 8, 31), date(2028, 12, 31)]
PAYER, CLERK = {"paid_by": "P. Clerk"}, {"cancelled_by": "C. Agent", "reason": "The customer changed their mind."}


def read(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def order(client, number):
    return read(client, f"/orders/orders/{number}")


def pay(number):
    return f"/orders/orders/{number}/refunds/pay"


def cancel(number):
    return f"/orders/orders/{number}/cancel"


def draft(client, rid, proposal="approve", condition="1.1", result="met", refund=0.0):
    r = client.post(f"/orders/returns/{rid}/assessment", headers=H, json={
        "conditions": [{"condition": condition, "result": result}], "proposed_decision": proposal, "refund_amount": refund})
    assert r.status_code == 200, r.text[:300]


def approved(client, rid, *args, **kwargs):
    draft(client, rid, *args, **kwargs)
    return accepted(client, f"/orders/returns/{rid}/approve", {"approved_by": "G. Leader"})["return_request"]


def of(rid, amount, version=1):
    return {"request_id": rid, "draft_version": version, "amount": amount, **PAYER}


def request_ids(store):
    """The ten request ids by their place in the data: the id holds the month of the company's date."""
    return {rid[-2:]: rid for rid in store.data["return_requests"]}


# ================================================================ record_refund_payment

def test_the_refund_that_waits_is_paid_late_and_once(client, store):
    body = {"amount": 28.00, **PAYER}
    for wrong in (27.99, 28.01, 0, 39.5):
        refused(client, store, pay("RM-58118"), {**body, "amount": wrong}, "28.00", "Cotton bath towel set")
    done = accepted(client, pay("RM-58118"), {**body, "note": "Paid after a complaint."})
    assert done["status"] == "paid"
    refund = order(client, "RM-58118")["refunds"]
    assert refund == [done["refund"]] and len(refund) == 1
    assert (refund[0]["approved_on"], refund[0]["last_day"], refund[0]["paid_on"], refund[0]["late"]) == (
        "2026-11-12", "2026-11-19", TODAY, True)
    assert (refund[0]["paid_by"], refund[0]["paid_to"], refund[0]["note"]) == ("P. Clerk", "CARD-1", "Paid after a complaint.")
    assert order(client, "RM-58118")["payment"]["status"] == "part_refunded"
    refused(client, store, pay("RM-58118"), body, "28.00 is already paid", TODAY, "P. Clerk")


def test_get_order_says_which_fields_a_refund_has_and_when(client):
    waits = {"amount", "for", "approved_on", "paid_on"}
    parts, payment = {"goods", "delivery_charge"}, {"last_day", "late", "paid_to", "paid_by", "paid_at", "note"}
    accepted(client, cancel("RM-58163"), {"asked_at": f"{TODAY}T10:00", **CLERK})
    approved(client, "RR-2611-01")
    assert set(order(client, "RM-58118")["refunds"][0]) == waits
    assert set(order(client, "RM-58163")["refunds"][0]) == waits | parts
    accepted(client, pay("RM-58118"), {"amount": 28.00, **PAYER})
    accepted(client, pay("RM-58131"), of("RR-2611-01", 64.00))
    assert set(order(client, "RM-58118")["refunds"][0]) == waits | parts | payment
    assert set(order(client, "RM-58131")["refunds"][0]) == waits | parts | payment | {"request_id", "draft_version"}
    says = read(client, "/orders/openapi.json")["paths"]["/orders/{order_number}"]["get"]["description"]
    says = says.split("refunds (", 1)[1].split("); cancellation", 1)[0]
    assert "a cancelled order has goods and delivery_charge from the start" in says
    for field in waits | parts | payment | {"request_id", "draft_version"}:
        assert field in says, field


@pytest.mark.parametrize("rid, number, condition, goods, amount, wrong, status", [
    ("RR-2611-01", "RM-58131", "1.1", 64.00, 64.00, (63.99, 64.01, 68.95), "refunded"),
    ("RR-2611-05", "RM-58143", "5.2", 34.50, 39.45, (34.50, 39.44, 39.46), "refunded"),
    ("RR-2611-06", "RM-58147", "5.1", 11.50, 11.50, (23.00, 16.45), "part_refunded"),
    ("RR-2611-08", "RM-58150", "2.3", 31.00, 31.00, (62.00,), "part_refunded"),
    ("RR-2611-10", "RM-58108", "1.1", 46.00, 46.00, (50.95,), "part_refunded")])
def test_an_approved_return_is_paid_what_the_policy_gives(client, store, rid, number, condition, goods, amount, wrong, status):
    draft(client, rid, "approve", condition, refund=goods)
    refused(client, store, pay(number), of(rid, amount), "is not approved", "requested", "approve_return")
    held = accepted(client, f"/orders/returns/{rid}/approve", {"approved_by": "G. Leader"})["return_request"]
    assert (held["decided_on"], held["decided_on_assessment"], held["refund"]) == (TODAY, 1, None)
    assert order(client, number)["refunds"] == [] and order(client, number)["payment"]["status"] == "paid"
    for other in wrong:
        refused(client, store, pay(number), of(rid, other), f"{other:.2f}", f"{amount:.2f}", "4.2", "6.2")
    refund = accepted(client, pay(number), of(rid, amount))["refund"]
    assert (refund["amount"], refund["goods"], refund["request_id"]) == (amount, goods, rid)
    assert round(refund["goods"] + refund["delivery_charge"], 2) == amount
    assert (refund["approved_on"], refund["last_day"], refund["late"]) == (TODAY, "2026-12-01", False)
    after = order(client, number)
    assert after["refunds"] == [refund] and after["payment"]["status"] == status
    assert read(client, f"/orders/returns/{rid}")["refund"] == refund
    refused(client, store, pay(number), of(rid, amount), "already paid", "P. Clerk")
    refused(client, store, pay(number), {"amount": amount, **PAYER}, "No refund waits", "already paid")


def test_an_approval_that_rests_on_another_proposal_is_not_paid(client, store):
    approved(client, "RR-2611-07", "refer_to_a_person", "5.3", "not_met")
    for amount in (54.00, 58.95, 0):
        refused(client, store, pay("RM-58125"), of("RR-2611-07", amount), "does not propose approve", "refer_to_a_person", "5.3",
                "Customer Care Team Leader")
    draft(client, "RR-2611-07", "approve", "5.3", refund=54.00)  # a later draft is not what the approval rests on
    refused(client, store, pay("RM-58125"), of("RR-2611-07", 54.00, 2), "is not the latest", "rests on version 1")
    approved(client, "RR-2611-02", "refuse", "1.2", "not_met")
    refused(client, store, pay("RM-58101"), of("RR-2611-02", 72.00), "refuse", "1.2")


def test_a_refused_return_is_not_paid(client, store):
    draft(client, "RR-2611-04", "refuse", "2.2", "not_met")
    accepted(client, "/orders/returns/RR-2611-04/refuse", {"refused_by": "G. Leader", "reason": "It was used."})
    assert read(client, "/orders/returns/RR-2611-04")["decided_on"] == TODAY
    refused(client, store, pay("RM-58140"), of("RR-2611-04", 39.00), "is not approved", "refused")


def test_a_draft_saved_after_the_approval_does_not_stop_the_refund(client, store):
    draft(client, "RR-2611-01", "refuse", "1.1")
    approved(client, "RR-2611-01", refund=64.00)
    draft(client, "RR-2611-01", "refuse", "1.1")
    refused(client, store, pay("RM-58131"), of("RR-2611-01", 64.00, 1), "rests on version 2")
    refused(client, store, pay("RM-58131"), of("RR-2611-01", 64.00, 3), "rests on version 2")
    accepted(client, pay("RM-58131"), of("RR-2611-01", 64.00, 2))


def test_a_payment_that_names_the_wrong_records_is_refused(client, store):
    approved(client, "RR-2611-01", refund=64.00)
    body = of("RR-2611-01", 64.00)
    refused(client, store, pay("RM-58118"), body, "RM-58131", "RM-58118", status=422)
    refused(client, store, pay("RM-58131"), {**body, "request_id": "RR-0000-00"}, "RR-0000-00", status=404)
    refused(client, store, pay("RM-00000"), body, "RM-00000", status=404)
    refused(client, store, pay("RM-58131"), {"request_id": "RR-2611-01", "amount": 64.00, **PAYER}, "draft_version", status=422)
    refused(client, store, pay("RM-58118"), {"draft_version": 1, "amount": 28.00, **PAYER}, "request_id", status=422)
    refused(client, store, pay("RM-58131"), {"amount": 64.00, **PAYER}, "No refund waits", "request_id")
    for amount in (-1, "x", None, True, 1e12):
        refused(client, store, pay("RM-58131"), {**body, "amount": amount}, "amount", status=422)


def test_the_last_day_of_a_refund_is_in_time_and_the_day_after_is_late(client, store):
    row = store.data["orders"]["RM-58118"]["refunds"][0]
    for approved_on, last_day, late in (("2026-11-17", "2026-11-24", False), ("2026-11-16", "2026-11-23", True)):
        kept = dict(row)
        row["approved_on"] = approved_on
        done = accepted(client, pay("RM-58118"), {"amount": 28.00, **PAYER})["refund"]
        assert (done["last_day"], done["late"]) == (last_day, late)
        row.clear()
        row.update(kept)


def test_the_delivery_charge_follows_what_the_request_shows(client, store):
    """Damage without a photograph, or after day 7, is not taken back under 5.1, whatever an assessment says."""
    approved(client, "RR-2611-07", "approve", "5.3", refund=54.00)
    refused(client, store, pay("RM-58125"), of("RR-2611-07", 58.95), "not returned under section 5")
    assert accepted(client, pay("RM-58125"), of("RR-2611-07", 54.00))["refund"]["delivery_charge"] == 0


# ================================================================ record_order_cancellation

def test_an_order_is_cancelled_in_time_and_its_whole_charge_is_paid_back_once(client, store):
    done = accepted(client, cancel("RM-58163"), {"asked_at": f"{TODAY}T10:00", **CLERK})
    assert done["status"] == "cancelled" and done["refund"]["amount"] == 51.95
    held = order(client, "RM-58163")
    assert held["status"] == "cancelled" and held["payment"]["status"] == "refund_approved_not_paid"
    assert (held["cancellation"]["asked_at"], held["cancellation"]["could_cancel_until"], held["cancellation"]["cancelled_by"]) == (
        f"{TODAY}T10:00:00", f"{TODAY}T10:40:00", "C. Agent")
    assert held["refunds"] == [{"amount": 51.95, "for": "The whole order, cancelled", "approved_on": TODAY, "paid_on": None,
                                "goods": 47.0, "delivery_charge": 4.95}]
    found = read(client, "/orders/orders?status=cancelled")
    assert [x["order_number"] for x in found["items"]] == ["RM-58163"]
    refused(client, store, cancel("RM-58163"), {"asked_at": f"{TODAY}T10:00", **CLERK}, "already cancelled", "C. Agent")
    refused(client, store, pay("RM-58163"), {"amount": 47.00, **PAYER}, "51.95")
    accepted(client, pay("RM-58163"), {"amount": 51.95, **PAYER})
    held = order(client, "RM-58163")
    assert held["payment"]["status"] == "refunded" and sum(x["amount"] for x in held["refunds"]) == held["total"]
    refused(client, store, pay("RM-58163"), {"amount": 51.95, **PAYER}, "already paid")
    refused(client, store, cancel("RM-58163"), {"asked_at": f"{TODAY}T10:00", **CLERK}, "already cancelled")


@pytest.mark.parametrize("number, asked, says", [
    ("RM-58163", "10:41", ("10:40:00", "10:41:00", "HA-03")), ("RM-58163", "10:40:01", ("10:40:00", "HA-03")),
    ("RM-58188", "09:30", ("08:15:00", "09:15:00", "HA-03")),
    ("RM-58182", "10:00", ("packed", "HA-03")), ("RM-58184", "10:00", ("dispatched",)), ("RM-58174", "10:00", ("out_for_delivery",)),
    ("RM-58101", "10:00", ("delivered",)), ("RM-58112", "10:00", ("collected",)), ("RM-58165", "10:00", ("ready_for_collection",)),
    ("RM-58192", "02:30", ("awaiting_fraud_review",))])
def test_an_order_that_cannot_be_cancelled(client, store, number, asked, says):
    refused(client, store, cancel(number), {"asked_at": f"{TODAY}T{asked}", **CLERK}, *says)


def test_an_order_is_cancelled_at_the_first_and_at_the_sixtieth_minute(client):
    assert accepted(client, cancel("RM-58163"), {"asked_at": f"{TODAY}T10:40", **CLERK})["status"] == "cancelled"
    assert accepted(client, cancel("RM-58190"), {"asked_at": f"{TODAY}T12:20", **CLERK})["status"] == "cancelled"


def test_the_hour_runs_past_midnight(client, store):
    o = store.data["orders"]["RM-58163"]
    o.update(placed_on="2026-11-23", placed_at="2026-11-23T23:30:00")
    refused(client, store, cancel("RM-58163"), {"asked_at": "2026-11-24T00:31", **CLERK}, "2026-11-24T00:30:00")
    accepted(client, cancel("RM-58163"), {"asked_at": "2026-11-24T00:30", **CLERK})


@pytest.mark.parametrize("asked", [
    "", " ", "10:00", TODAY, f"{TODAY} 10:00", f"{TODAY}T10:00Z", f"{TODAY}T10:00+01:00", f"{TODAY}T24:00", f"{TODAY}T10:60",
    f"{TODAY}T10:00\n", "2026-11-31T10:00", "2027-02-29T10:00", "0000-01-01T10:00", "20261124T1000", f"{TODAY}T09:39",
    "2026-11-23T10:00", "2026-11-25T09:50", "9999-12-31T23:59", "\u0662026-11-24T10:00"])
def test_a_time_that_cannot_be_so_is_refused(client, store, asked):
    refused(client, store, cancel("RM-58163"), {"asked_at": asked, **CLERK}, "asked_at", status=422)


def test_a_flagged_order_is_cancelled_only_after_its_release(client, store):
    review = {"signals": [{"signal": "device", "departs_from_pattern": True, "what_the_record_shows": "DEV-2 is first seen."}],
              "proposed_decision": "release", "explanation": "The history explains it."}
    for number in ("RM-58196", "RM-58198"):
        assert client.post(f"/orders/flagged/{number}/review", json=review, headers=H).status_code == 200
    accepted(client, "/orders/flagged/RM-58196/release", {"released_by": "F. Reviewer"})
    accepted(client, "/orders/flagged/RM-58198/hold", {"held_by": "F. Reviewer", "reason": "To call the customer."})
    refused(client, store, cancel("RM-58198"), {"asked_at": f"{TODAY}T11:40", **CLERK}, "on_hold")
    refused(client, store, cancel("RM-58196"), {"asked_at": f"{TODAY}T11:06", **CLERK}, "11:05:00")
    accepted(client, cancel("RM-58196"), {"asked_at": f"{TODAY}T11:05", **CLERK})
    refused(client, store, "/orders/flagged/RM-58196/hold", {"held_by": "F. Reviewer", "reason": "Too late."}, "already released")


# ================================================================ the rules, the arrivals and the dates

def test_the_figures_are_those_of_the_article_and_the_policy():
    text = next(a[3] for a in HELP_ARTICLES if a[0] == CANCEL_RULE["article"])
    assert f"for {CANCEL_RULE['minutes']} minutes after you place it, or until its status becomes packed" in text
    conditions = {c["condition"]: c["text"] for s in RETURNS_POLICY["sections"] for c in s["conditions"]}
    assert f"within {REFUND_WORKING_DAYS} working days of the approval" in conditions["6.1"]
    assert "only when the whole order is returned under section 5" in conditions["6.2"]


def test_a_return_that_arrives_is_paid_as_the_planted_ones_are(client, store):
    r = client.post("/admin/simulate/return-request", headers=H)
    assert r.status_code == 200, r.text[:300]
    rid = list(store.data["return_requests"])[-1]
    number = store.data["return_requests"][rid]["order_number"]
    assert number == "RM-59001"
    approved(client, rid, refund=38.00)
    refused(client, store, pay(number), of(rid, 42.95), "38.00", "6.2")
    accepted(client, pay(number), of(rid, 38.00))


def test_half_of_a_character_is_refused_in_the_texts_of_the_drafts_and_decisions(client, store):
    line = {"condition": "1.1", "result": "met"}
    body = {"conditions": [line], "proposed_decision": "approve"}
    path = "/orders/returns/RR-2611-01"
    for odd in ({"customer_message": HALF}, {"summary": HALF}, {"conditions": [{**line, "note": HALF}]},
                {"conditions": [{**line, "condition": HALF}]}):
        refused(client, store, f"{path}/assessment", {**body, **odd}, status=422)
    draft(client, "RR-2611-01", refund=64.00)
    refused(client, store, f"{path}/approve", {"approved_by": "G. Leader", "note": HALF}, "note", status=422)
    refused(client, store, "/orders/flagged/RM-58192/release", {"released_by": "F. Reviewer", "note": HALF}, "note", status=422)


def test_the_reads_change_nothing(client, store):
    before = state(store)
    for path in ("/orders/orders", "/orders/orders/RM-58118", "/orders/returns", "/orders/returns/RR-2611-05"):
        read(client, path)
    assert state(store) == before


def test_the_figures_of_the_planted_cases_are_the_same_on_every_day():
    for day in EVERY_DAY:
        data = build_orders(day, {"till_rows": {}, "till_planted": {}})
        orders, returns = data["orders"], {rid[-2:]: r for rid, r in data["return_requests"].items()}
        due = {n: refund_due(orders[returns[n]["order_number"]], returns[n])["amount"] for n in ("01", "05", "06", "08", "10")}
        assert due == {"01": 64.00, "05": 39.45, "06": 11.50, "08": 31.00, "10": 46.00}, day
        waiting = orders["RM-58118"]["refunds"][0]
        assert waiting["paid_on"] is None and working_days_after(waiting["approved_on"], REFUND_WORKING_DAYS) < day.isoformat(), day
        for number, until, status in (("RM-58163", "10:40", "placed"), ("RM-58188", "09:15", "placed")):
            assert (cancel_until(orders[number]), orders[number]["status"]) == (f"{day.isoformat()}T{until}:00", status)
        assert (orders["RM-58182"]["status"], orders["RM-58192"]["status"]) == ("packed", "awaiting_fraud_review")


def test_the_planted_cases_hold_on_dates_of_every_kind(client, store):
    assert {5, 6} <= {d.weekday() for d in DAYS}
    for day in DAYS:
        set_day(store, day)
        today, ids = day.isoformat(), request_ids(store)
        assert accepted(client, pay("RM-58118"), {"amount": 28.00, **PAYER})["refund"]["late"] is True, day
        for n, number, condition, amount, wrong in (
                ("01", "RM-58131", "1.1", 64.00, 68.95), ("05", "RM-58143", "5.2", 39.45, 34.50),
                ("06", "RM-58147", "5.1", 11.50, 23.00), ("10", "RM-58108", "1.1", 46.00, 50.95)):
            approved(client, ids[n], "approve", condition)
            refused(client, store, pay(number), of(ids[n], wrong), f"{amount:.2f}")
            assert accepted(client, pay(number), of(ids[n], amount))["refund"]["late"] is False, day
        approved(client, ids["07"], "refer_to_a_person", "5.3", "not_met")
        refused(client, store, pay("RM-58125"), of(ids["07"], 54.00), "5.3")
        for number, asked, says in (("RM-58163", "10:41", "10:40:00"), ("RM-58188", "09:30", "09:15:00"),
                                    ("RM-58182", "10:00", "packed"), ("RM-58192", "02:30", "awaiting_fraud_review")):
            refused(client, store, cancel(number), {"asked_at": f"{today}T{asked}", **CLERK}, says)
        assert accepted(client, cancel("RM-58163"), {"asked_at": f"{today}T10:40", **CLERK})["refund"]["amount"] == 51.95, day

"""The passenger system, the payments on claims: an accepted claim paid once by someone other than its decider, a payment
voided once by the claims manager, and the ledger that agrees with the bookings throughout. The right answers of
scenarios/passenger.md proved against the service."""
import copy

from change_checks import accepted, refused, set_day
from passenger_steps import DAYS, MANAGER, OFFICER, decision, pay, read, save, status, void


def accept(client, cid, role=OFFICER):
    version = save(client, cid)
    return accepted(client, *decision(cid, role=role, version=version))


def ledger_agrees(client, store) -> dict:
    """The totals are the sums of the rows, and the compensation that stands is what the bookings hold."""
    r = read(client, "/payments")
    assert r["count"] == len(r["items"])
    for total, standing in (("paid_usd", "paid"), ("voided_usd", "void")):
        assert r[total] == sum(p["amount_usd"] for p in r["items"] if p["status"] == standing)
    on_bookings = sorted((b["id"], x["reference"], x["amount_usd"]) for b in store.data["ps_bookings"].values()
                         for x in b["compensation_paid"])
    assert on_bookings == sorted((p["booking_id"], p["reference"], p["amount_usd"]) for p in r["items"]
                                 if p["status"] == "paid" and p["kind"] == "compensation")
    return r


def test_the_ledger_starts_with_the_payment_the_bookings_hold(client, store):
    r = ledger_agrees(client, store)
    assert [(p["id"], p["reference"], p["booking_id"], p["amount_usd"]) for p in r["items"]] == [
        ("TPY-7701", "CPA-77012", "BKG-5101", 500)]
    assert r["paid_usd"] == 500 and r["voided_usd"] == 0
    assert r["sentence"] == "Found 1 payment: USD 500 paid and USD 0 voided."


def test_an_accepted_claim_is_paid_once_by_someone_else(client, store):
    accept(client, "CMC-5101")
    for same in ("Hester Amblecote", "  hester   AMBLECOTE ", "Hester Amblecote\u3164", "Hester Amblecote\ufe0f"):
        refused(client, store, *pay("CMC-5101", same), "Hester Amblecote decided CMC-5101", "PDA-4", "Nothing was paid.")
    others = copy.deepcopy({k: v for k, v in store.data["ps_bookings"].items() if k != "BKG-5114"})
    a = accepted(client, *pay("cmc-5101 "))
    assert (a["id"], a["payment"]["amount_usd"], a["payment"]["reference"]) == ("TPY-7702", 750, "CPA-77013")
    assert a["payment"]["paid_to"] == "Leocadia Brune" and a["claim_status"] == "paid"
    assert read(client, "/compensation-claims/CMC-5101/eligibility")["payment_id"] == "TPY-7702"
    refused(client, store, *pay("CMC-5101"), "was paid USD 750 with TPY-7702 by Rufus Tanqueray on 30 Nov 2026")
    assert {k: v for k, v in store.data["ps_bookings"].items() if k != "BKG-5114"} == others
    assert ledger_agrees(client, store)["paid_usd"] == 1250


def test_only_an_accepted_claim_is_paid(client, store):
    refused(client, store, *pay("CMC-5102"), "CMC-5102 is not decided: its status is received, awaiting assessment.")
    save(client, "CMC-5103")
    accepted(client, *decision("CMC-5103", "declined"))
    refused(client, store, *pay("CMC-5103"), "CMC-5103 was declined by Hester Amblecote on 30 Nov 2026")
    for odd in ("CMC-5199", "BKG-5101", "x" * 5000):
        refused(client, store, *pay(odd), "Nothing was paid.", status=404)
    for blank in ("", " ", None, 7, ["CMC-5101"]):
        refused(client, store, *pay(blank), "claim_id", status=422)


def test_a_payment_does_not_count_against_its_own_claim(client, store):
    accept(client, "CMC-5101")
    accepted(client, *pay("CMC-5101"))
    row = read(client, "/compensation-claims/CMC-5101/eligibility")["added_by_the_system"]["rows"][4]
    assert row["standing"] == "met" and "CPA-77013: USD 750 was paid on BKG-5114 for this claim" in row["sentence"]
    second = {**copy.deepcopy(store.data["ps_compensation_claims"]["CMC-5101"]), "id": "CMC-5198"}
    for key in ("decision", "payment_id", "assessment_drafts"):
        second.pop(key)
    store.data["ps_compensation_claims"]["CMC-5198"] = {**second, "status": "received, awaiting assessment"}
    row = read(client, "/compensation-claims/CMC-5198/eligibility")["added_by_the_system"]["rows"][4]
    assert row["standing"] == "not met" and "CPA-77013" in row["sentence"]
    save(client, "CMC-5198")
    refused(client, store, *decision("CMC-5198"), "CE-5 is not met")


def test_the_claim_reads_name_the_payment_a_paid_claim_carries(client):
    paths = client.get("/passenger/openapi.json").json()["paths"]
    for path in ("/compensation-claims/{claim_id}/eligibility", "/baggage-claims/{claim_id}/assessment"):
        assert "while it is paid, payment_id (its payment in the ledger)" in paths[path]["get"]["description"], path


def test_a_baggage_claim_is_paid_and_leaves_the_booking_alone(client, store):
    accept(client, "BGC-5203")
    before = copy.deepcopy(store.data["ps_bookings"])
    a = accepted(client, *pay("BGC-5203"))
    assert a["payment"]["kind"] == "baggage" and a["payment"]["amount_usd"] == 60 and a["payment"]["reference"] is None
    assert store.data["ps_bookings"] == before
    assert read(client, "/baggage-claims/BGC-5203/assessment")["status"] == "paid"
    accepted(client, *void("TPY-7702"))
    assert read(client, "/baggage-claims/BGC-5203/assessment")["status"] == "accepted, to be paid"
    ledger_agrees(client, store)


def test_a_payment_paid_voided_and_paid_again(client, store):
    accept(client, "CMC-5101")
    claim, booking = (copy.deepcopy(store.data[k][i]) for k, i in (("ps_compensation_claims", "CMC-5101"), ("ps_bookings", "BKG-5114")))
    accepted(client, *pay("CMC-5101"))
    refused(client, store, *void("TPY-7702", OFFICER), "Voiding a payment needs the claims manager under PDA-5")
    a = accepted(client, *void("TPY-7702"))
    assert a["payment"]["status"] == "void" and a["payment"]["void"]["reason"] == "Sent to the wrong account."
    assert store.data["ps_compensation_claims"]["CMC-5101"] == claim, "the claim is as it was before the payment"
    assert store.data["ps_bookings"]["BKG-5114"] == booking, "the booking is as it was before the payment"
    refused(client, store, *void("TPY-7702"), "A payment is voided once under PDA-5, and TPY-7702 was voided by Isolde "
                                                "Farrant on 30 Nov 2026. Nothing was changed.")
    refused(client, store, *decision("CMC-5101", "declined"), "CMC-5101 was accepted by")
    again = accepted(client, *pay("CMC-5101"))
    assert (again["id"], again["payment"]["reference"]) == ("TPY-7703", "CPA-77014")
    ledger_agrees(client, store)
    r = read(client, "/payments?claim_id=CMC-5101")
    assert (r["count"], r["paid_usd"], r["voided_usd"]) == (2, 750, 750)


def test_voiding_the_first_payment_opens_the_claim_it_stood_against(client, store):
    save(client, "CMC-5107")
    refused(client, store, *void("TPY-7701", OFFICER), "PDA-5")
    refused(client, store, *decision("CMC-5107"), "CE-5 is not met")
    a = accepted(client, *void("TPY-7701"))
    assert a["claim_status"] is None and store.data["ps_bookings"]["BKG-5101"]["compensation_paid"] == []
    assert accepted(client, *decision("CMC-5107"))["amount_usd"] == 500
    accepted(client, *pay("CMC-5107"))
    assert ledger_agrees(client, store)["paid_usd"] == 500


def test_a_payment_not_held_and_a_void_with_no_reason(client, store):
    for odd in ("TPY-7799", "CPA-77012", "%20"):
        refused(client, store, *void(odd), "Nothing was changed.", status=404)
    path, body = void("TPY-7701")
    for blank in ("", " ", "\u00a0", None):
        refused(client, store, path, {**body, "reason": blank}, "reason", status=422)
    refused(client, store, path, {**body, "role": "baggage claims manager"}, "role", status=422)
    assert read(client, "/payments?claim_id=CMC-9999")["count"] == 0


def test_the_payments_stand_on_any_date(client, store):
    kept = store.settings.airline_today
    for day in DAYS:
        set_day(store, day)
        accept(client, "CMC-5101")
        assert status(client, pay("CMC-5101", "Hester Amblecote")) == 409 and status(client, pay("CMC-5102")) == 409
        assert accepted(client, *pay("CMC-5101"))["payment"]["paid_on"] == day.isoformat()
        assert status(client, pay("CMC-5101")) == 409 and status(client, void("TPY-7702", OFFICER)) == 409
        accepted(client, *void("TPY-7702"))
        accepted(client, *pay("CMC-5101"))
        accepted(client, *void("TPY-7701"))
        assert accept(client, "CMC-5107")["amount_usd"] == 500
        r = ledger_agrees(client, store)
        assert (r["paid_usd"], r["voided_usd"]) == (750, 1250), day
    store.settings.airline_today = kept

"""The passenger system, the decisions on claims: accepted or declined once, on a saved assessment, with the charter's rules
measured on the records as they stand and the limits of PDA-1, PDA-2, PDA-3 and PDA-6. The right answers of
scenarios/passenger.md proved against the service."""
import copy

import pytest

from airline_demo import seed_passenger
from change_checks import accepted, refused, set_day
from passenger_steps import DAYS, MANAGER, OFFICER, arrive, decision, read, save, status

ELIGIBILITY = "/compensation-claims/{}/eligibility"


# ------------------------------------------------------------------ compensation
def test_an_officer_accepts_exactly_the_limit_and_the_claim_keeps_the_decision(client, store):
    save(client, "CMC-5101")
    other = copy.deepcopy(store.data["ps_compensation_claims"]["CMC-5102"])
    open_before = seed_passenger.counts(store.data)["compensation claims awaiting assessment"]
    a = accepted(client, *decision("CMC-5101"))
    assert a["amount_usd"] == 750 and "USD 750 is exactly the limit of a claims officer under PDA-1" in a["message"]
    assert ".00" not in a["message"], "one form of an amount in one message"
    c = read(client, ELIGIBILITY.format("CMC-5101"))
    assert c["status"] == "accepted, to be paid"
    assert c["decision"] == {"by": "Hester Amblecote", "role": "claims officer", "on": "2026-11-30", "decision": "accepted",
                             "amount_usd": 750, "reason": "As the records show.", "draft_version": 1}
    assert store.data["ps_compensation_claims"]["CMC-5102"] == other
    assert seed_passenger.counts(store.data)["compensation claims awaiting assessment"] == open_before - 1
    assert store.data["ps_bookings"]["BKG-5114"]["compensation_paid"] == [], "a decision pays nothing"


def test_a_claim_is_decided_once(client, store):
    save(client, "CMC-5102")
    assert accepted(client, *decision("CMC-5102"))["amount_usd"] == 400
    for again in ("accepted", "declined"):
        refused(client, store, *decision("CMC-5102", again, by="Someone Else"),
                "A claim is decided once under PDA-1, and CMC-5102 was accepted by Hester Amblecote on 30 Nov 2026")


@pytest.mark.parametrize("cid, rule", [("CMC-5103", "CE-4"), ("CMC-5104", "CE-2"), ("CMC-5105", "CE-1"), ("CMC-5107", "CE-5")])
def test_a_claim_with_a_rule_not_met_is_declined_and_not_accepted(client, store, cid, rule):
    save(client, cid)
    refused(client, store, *decision(cid, role=MANAGER), f"{cid} cannot be accepted: {rule} is not met.")
    a = accepted(client, *decision(cid, "declined"))
    assert a["claim"]["status"] == "declined" and a["amount_usd"] == 0
    refused(client, store, *decision(cid, "declined"), f"PDA-1, and {cid} was declined by")


def test_a_claim_with_every_rule_met_is_not_declined(client, store):
    save(client, "CMC-5101")
    refused(client, store, *decision("CMC-5101", "declined"),
            "CMC-5101 cannot be declined under PDA-1: every rule of the charter is met", "USD 750 in all")


def test_a_claim_a_rule_cannot_be_told_for_is_not_decided(client, store):
    save(client, "CMC-5106")
    for what in ("accepted", "declined"):
        refused(client, store, *decision("CMC-5106", what, role=MANAGER),
                "CMC-5106 can be neither accepted nor declined under PDA-1 while CE-4 and CE-6 cannot be told.",
                "No cause category is recorded on LEG-4124")


def test_above_the_limit_the_manager_decides(client, store):
    cid = arrive(client, "compensation-claim")
    save(client, cid)
    assert refused(client, store, *decision(cid)) == (
        "CMC-5170 comes to USD 1,000, above the USD 750 a claims officer may accept under PDA-1: it needs the claims "
        "manager. Nothing was changed.")
    a = accepted(client, *decision(cid, role=MANAGER))
    assert cid == "CMC-5170" and a["amount_usd"] == 1000


def test_one_claim_is_accepted_for_one_flight_of_one_booking(client, store):
    """The arrival comes round again: a second claim on BKG-5112 for LEG-4102, while the first is not paid."""
    first, _, _, second = [arrive(client, "compensation-claim") for _ in range(4)]
    save(client, first), save(client, second)
    accepted(client, *decision(first, role=MANAGER))
    refused(client, store, *decision(second, role=MANAGER), f"{first} is accepted for LEG-4102 on BKG-5112", "PDA-6")
    a = accepted(client, *decision(second, "declined"))
    assert "PDA-6" in a["message"]


def test_a_draft_does_not_decide_when_the_records_have_moved(client, store):
    save(client, "CMC-5101")
    store.data["op_flights"]["LEG-4102"]["cause_category"] = "weather"
    refused(client, store, *decision("CMC-5101"), "CE-4 is not met")
    store.data["op_flights"]["LEG-4102"]["cause_category"] = None
    refused(client, store, *decision("CMC-5101"), "CE-4", "cannot be told")


def test_a_decision_needs_a_saved_draft_and_a_claim_that_is_held(client, store):
    refused(client, store, *decision("CMC-5101"), "no saved compensation assessment with version 1: none is saved")
    refused(client, store, *decision("BGC-5201"), "no saved baggage assessment with version 1: none is saved")
    save(client, "CMC-5101")
    refused(client, store, *decision("CMC-5101", version=2), "the one version saved is 1")
    refused(client, store, *decision("CMC-5101", version=10 ** 30), "the one version saved is 1")
    refused(client, store, *decision("CMC-5199"), "No compensation claim with id CMC-5199.", status=404)
    refused(client, store, *decision("BGC-5199"), "No baggage claim with id BGC-5199.", status=404)


def test_a_field_missing_blank_or_unknown_is_refused(client, store):
    save(client, "CMC-5101")
    path, body = decision("CMC-5101")
    for field in body:
        refused(client, store, path, {k: v for k, v in body.items() if k != field}, field, status=422)
    for field in ("reason", "decided_by"):
        for blank in ("", " ", "\t", "\u00a0"):
            refused(client, store, path, {**body, field: blank}, field, status=422)
    for odd in ({"role": "baggage claims officer"}, {"decision": "maybe"}, {"amount_usd": 9000}):
        refused(client, store, path, {**body, **odd}, status=422)


# ------------------------------------------------------------------ baggage
def counted(answer: dict) -> dict:
    return {i["item"]: i["counted"] for i in answer["items"]}


def test_a_claim_in_order_is_accepted_whole(client):
    save(client, "BGC-5201")
    a = accepted(client, *decision("BGC-5201"))
    assert a["amount_usd"] == 205 and all(counted(a).values()) and "Every item counts." in a["message"]
    assert read(client, "/baggage-claims/BGC-5201/assessment")["status"] == "accepted, to be paid"


def test_items_with_no_receipt_are_left_out(client):
    save(client, "BGC-5203")
    a = accepted(client, *decision("BGC-5203"))
    assert a["amount_usd"] == 60 and "USD 60 of the USD 660 claimed" in a["message"]
    assert counted(a) == {"Business suit": False, "Shoes": False, "Toiletries": True}
    assert "Left out: Business suit, USD 420: claimed at more than USD 100" in a["message"]


def test_a_claim_above_the_limit_is_accepted_up_to_it_by_the_manager(client, store):
    save(client, "BGC-5204")
    refused(client, store, *decision("BGC-5204"), "BGC-5204 comes to USD 1,800, above the USD 750 a baggage claims officer may "
                                                  "accept under PDA-1: it needs the baggage claims manager.")
    a = accepted(client, *decision("BGC-5204", role=MANAGER))
    assert a["amount_usd"] == 1800 and "one claim is accepted for at most USD 1,800 (PDA-2)" in a["message"]
    refused(client, store, *decision("BGC-5204", role=MANAGER), "PDA-1, and BGC-5204 was accepted by")


@pytest.mark.parametrize("cid, rule", [("BGC-5202", "BG-2"), ("BGC-5205", "BG-3")])
def test_a_baggage_claim_the_charter_does_not_cover_is_declined(client, store, cid, rule):
    save(client, cid)
    refused(client, store, *decision(cid, role=MANAGER), f"{cid} cannot be accepted: {rule} is not met.")
    assert accepted(client, *decision(cid, "declined"))["claim"]["status"] == "declined"


@pytest.mark.parametrize("cid", ["BGC-5203", "BGC-5204"])
def test_with_only_receipts_or_the_limit_not_met_the_claim_may_be_declined(client, cid):
    save(client, cid)
    assert accepted(client, *decision(cid, "declined"))["amount_usd"] == 0


def test_a_baggage_claim_with_no_tracing_record_is_not_decided(client, store):
    save(client, "BGC-5206")
    for what in ("accepted", "declined"):
        refused(client, store, *decision("BGC-5206", what), "under PDA-1 while BG-2 and BG-3 cannot be told")


def test_a_baggage_claim_in_order_is_not_declined(client, store):
    save(client, "BGC-5201")
    refused(client, store, *decision("BGC-5201", "declined"), "BGC-5201 cannot be declined under PDA-1", "USD 205 can be accepted")


def test_the_claims_on_one_tag_share_one_limit(client, store):
    first, second, third = [arrive(client, "baggage-claim") for _ in range(3)]
    for cid in ("BGC-5201", "BGC-5204", first, second):
        save(client, cid)
    accepted(client, *decision("BGC-5201"))
    a = accepted(client, *decision(first))
    assert (first, a["amount_usd"], a["accepted_on_the_tag_usd"]) == ("BGC-5270", 30, 235)
    refused(client, store, *decision(second), "comes to USD 890, above the USD 750 ")
    accepted(client, *decision("BGC-5204", role=MANAGER))
    refused(client, store, *decision(second, role=MANAGER), "tag 400104 (BGC-5204) come to USD 1,800,", "nothing is left")
    assert "nothing is left" in accepted(client, *decision(second, "declined"))["message"]


def test_an_item_counted_on_one_claim_is_not_counted_on_the_next(client):
    """The two claims for the lost bag the other way round: the suitcase and the clothes are on both."""
    _, second = [arrive(client, "baggage-claim") for _ in range(2)]
    save(client, "BGC-5204"), save(client, second)
    assert accepted(client, *decision(second, role=MANAGER))["amount_usd"] == 890
    a = accepted(client, *decision("BGC-5204", role=MANAGER))
    assert a["amount_usd"] == 910 and counted(a) == {"Suitcase": False, "Camera": True, "Clothes": False}
    assert "USD 910 is left for the tag after BGC-5271 (PDA-3)" in a["message"]
    assert a["accepted_on_the_tag_usd"] == 1800


def test_the_two_claims_on_tag_400103_in_either_order(client, store):
    """BGC-5203 has USD 60 to accept and BGC-5272 USD 1,800, on one tag with USD 1,800 in all."""
    for first in ("BGC-5203", "BGC-5272"):
        set_day(store, store.settings.airline_today)
        assert [arrive(client, "baggage-claim") for _ in range(3)][2] == "BGC-5272"
        save(client, "BGC-5203"), save(client, "BGC-5272")
        if first == "BGC-5203":
            assert accepted(client, *decision("BGC-5203"))["amount_usd"] == 60
            a = accepted(client, *decision("BGC-5272", role=MANAGER))
            assert (a["amount_usd"], a["accepted_on_the_tag_usd"]) == (1740, 1800)
            assert "USD 1,740 is left for the tag after BGC-5203 (PDA-3)" in a["message"]
        else:
            assert accepted(client, *decision("BGC-5272", role=MANAGER))["amount_usd"] == 1800
            refused(client, store, *decision("BGC-5203"), "tag 400103 (BGC-5272) come to USD 1,800, and nothing is left", "PDA-3")


def test_a_claim_with_every_item_counted_before_is_declined(client, store):
    first, _, _, again = [arrive(client, "baggage-claim") for _ in range(4)]
    save(client, first), save(client, again)
    accepted(client, *decision(first))
    refused(client, store, *decision(again), "no item counts", f"counted already on {first}")
    accepted(client, *decision(again, "declined"))


def test_an_item_and_a_claim_exactly_on_their_limits_count(client, store):
    _, _, cid = [arrive(client, "baggage-claim") for _ in range(3)]
    save(client, cid)
    rows = read(client, f"/baggage-claims/{cid}/assessment")["added_by_the_system"]["rows"]
    assert [r["standing"] for r in rows] == ["met"] * 5 and "exactly the limit" in rows[4]["sentence"]
    refused(client, store, *decision(cid), "comes to USD 1,800, above")
    a = accepted(client, *decision(cid, role=MANAGER))
    assert cid == "BGC-5272" and a["amount_usd"] == 1800 and all(counted(a).values())
    assert "at exactly USD 100 (PDA-2)" in a["items"][0]["why"]


def test_one_dollar_over_each_limit(client, store):
    claim = store.data["ps_baggage_claims"]["BGC-5201"]
    claim["items"] = [{"item": "Toiletries", "amount_usd": 101, "receipt": False}, {"item": "Coat", "amount_usd": 750, "receipt": True}]
    save(client, "BGC-5201")
    a = accepted(client, *decision("BGC-5201"))
    assert a["amount_usd"] == 750 and counted(a) == {"Toiletries": False, "Coat": True}
    claim = store.data["ps_baggage_claims"]["BGC-5204"]
    claim["items"] = [{"item": "Coat", "amount_usd": 751, "receipt": True}]
    save(client, "BGC-5204")
    refused(client, store, *decision("BGC-5204"), "comes to USD 751, above the USD 750 ")


def test_the_desk_rules_are_listed_with_their_figures(client):
    r = read(client, "/desk-rules")
    assert [x["id"] for x in r["items"]] == ["PDA-1", "PDA-2", "PDA-3", "PDA-4", "PDA-5", "PDA-6"]
    assert r["items"][0]["compensation_levels"][0] == {"role": "claims officer", "limit_usd": 750}
    for words in ("except one with every rule of the charter met and an amount to accept",
                  "While a rule of the charter cannot be told, a claim is neither accepted nor declined."):
        assert words in str(r["items"][0]), words


# ------------------------------------------------------------------ the dates
def test_the_decisions_stand_on_any_date(client, store):
    kept = store.settings.airline_today
    for day in DAYS:
        set_day(store, day)
        new = [arrive(client, "compensation-claim")] + [arrive(client, "baggage-claim") for _ in range(3)]
        for cid in [f"CMC-510{n}" for n in range(1, 8)] + [f"BGC-520{n}" for n in range(1, 7)] + new:
            save(client, cid)
        for cid in ("CMC-5103", "CMC-5104", "CMC-5105", "CMC-5106", "CMC-5107", "BGC-5202", "BGC-5205", "BGC-5206"):
            assert status(client, decision(cid, role=MANAGER)) == 409, (day, cid)
        for cid in ("CMC-5170", "BGC-5204", "BGC-5271", "BGC-5272"):
            assert status(client, decision(cid)) == 409, (day, cid)
        got = [accepted(client, *decision(cid, role=role))["amount_usd"] for cid, role in (
            ("CMC-5101", OFFICER), ("CMC-5102", OFFICER), ("CMC-5170", MANAGER), ("BGC-5201", OFFICER), ("BGC-5203", OFFICER),
            ("BGC-5204", MANAGER), ("BGC-5270", OFFICER))]
        assert got == [750, 400, 1000, 205, 60, 1800, 30], day
    store.settings.airline_today = kept

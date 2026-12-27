"""The changes of reconciliation: the decision of the Reconciliation Team lead on a break referred to a person, and the
matching rules a posting is held to (SCENARIOS.md, Reconciliation)."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from bank.systems.recon import names_reference, one_character_apart
from conftest import H, TODAY, make_env

CHANGES = {"decide_referred_break"}

LEAD, OTHER = "Leopold Haverstock", "Mirabel Stoddart-Finney"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April among them.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-10-31", "2027-12-31",
        "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-15", "2028-12-31")
NET = ["LED-7601", "LED-7602"]


def get(client, path, expect=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/recon/breaks/" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:400])
    return r.json()


def refer(client, bid, by="agent"):
    return post(client, f"{bid}/proposal", {"resolution": "refer_to_person", "evidence": ["The rules settle nothing."],
                                            "rule_relied_on": "RECON-RULE-005", "drafted_by": by})


def propose(client, bid, matched, resolution="match", rule="RECON-RULE-001", amount=0.0, debit="", credit=""):
    return post(client, f"{bid}/proposal", {"resolution": resolution, "matched_entry_ids": matched, "evidence": ["x"], "rule_relied_on": rule,
                                            "adjusting_amount": amount, "adjusting_debit_account": debit, "adjusting_credit_account": credit})


def charge(client, bid, matched, amount, debit="GL-6120", credit=None):
    account = get(client, f"/recon/breaks/{bid}/as-raised")["account"]["account_id"]
    return propose(client, bid, matched, "match_with_adjustment", "RECON-RULE-003", amount, debit, credit or account)


def decide(decision="match_net", matched=None, by=LEAD, version=1, **more):
    if matched is None:
        matched = NET if decision == "match_net" else []
    return {"draft_version": version, "decision": decision, "matched_entry_ids": matched, "decided_by": by,
            "reason": "Read against the narratives.", **more}


def refused(client, store, path, body, *said, status=409):
    """The call is refused with these words, and the records and the counters are as they were."""
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    answer = post(client, path, body, expect=status)
    assert answer["applied"] is False
    for words in said:
        assert words in answer["detail"], answer["detail"]
    if status == 409:
        assert answer["detail"].endswith("Nothing was changed."), answer["detail"]
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return answer["detail"]


def sets(client):
    return set(get(client, "/admin/changes")["record_sets"])


FOUR_SIX, FOUR_SEVEN = "BRK-4006/lead-decision", "BRK-4007/lead-decision"


# ---------------------------------------------------------------- the decision of the team lead

def test_a_statement_line_that_nets_two_entries_is_matched_by_the_lead_once(client, store):
    refused(client, store, FOUR_SIX, decide(), "There is no proposal for break BRK-4006 with version 1", "No version is on file")
    refer(client, "BRK-4006")
    entries = len(store.data["recon_ledger"])
    r = post(client, FOUR_SIX, decide(matched=["led-7601 ", "LED-7602"]))
    d = r["lead_decision"]
    assert (r["applied"], r["kind"], r["status"]) == (True, "change", "resolved")
    assert (d["decided_by"], d["role"], d["authority"], d["decided_on"]) == (LEAD, "Reconciliation Team lead", "MTB-AUTH-04", TODAY)
    assert d["matched_entry_ids"] == r["resolution"]["matched_entry_ids"] == NET and r["resolution"]["resolution"] == "match_net"
    assert get(client, "/recon/statements/STM-8601")["matched_with"] == NET
    for eid in NET:
        e = get(client, f"/recon/ledger/{eid}")
        assert (e["status"], e["matched_with"]) == ("matched", ["STM-8601"])
    assert len(store.data["recon_ledger"]) == entries, "a net match books no entry"
    b = get(client, "/recon/breaks/BRK-4006")
    assert b["status"] == "resolved" and b["lead_decisions"] == [d]
    assert "BRK-4006" not in {x["break_id"] for x in get(client, "/recon/breaks", status="open")["items"]}
    assert sets(client) == {"recon_breaks", "recon_ledger", "recon_statement"}
    refused(client, store, FOUR_SIX, decide(), "already resolved")
    client.post("/admin/reset/recon", headers=H)
    assert sets(client) == set() and get(client, "/recon/breaks/BRK-4006")["lead_decisions"] == []


def test_a_fee_above_the_limit_is_not_matched_and_the_other_bank_is_asked(client, store):
    refer(client, "BRK-4007")
    refused(client, store, FOUR_SEVEN, decide(matched=["LED-7701"]), "USD 7,035.00", "USD 7,000.00", "USD 35.00 apart", "RECON-RULE-006")
    r = post(client, FOUR_SEVEN, decide("ask_the_other_bank"))
    assert (r["status"], r["resolution"], r["lead_decision"]["bank_to_ask"]) == ("open", None, "Aldoria Commerce Bank")
    assert get(client, "/recon/ledger/LED-7701")["status"] == "unmatched" and sets(client) == {"recon_breaks"}


def test_no_decision_writes_a_break_off(client, store):
    refer(client, "BRK-4010")
    for word in ("write_off", "adjust", "match"):
        refused(client, store, "BRK-4010/lead-decision", decide(word), "decision", status=422)
    r = post(client, "BRK-4010/lead-decision", decide("keep_open"))
    assert (r["status"], r["lead_decision"]["bank_to_ask"]) == ("open", "")
    assert get(client, "/recon/breaks/BRK-4010")["lead_decisions"][0]["decision"] == "keep_open"


def test_the_same_amount_from_another_payer_is_no_match_for_the_lead_either(client, store):
    refer(client, "BRK-4008")
    refused(client, store, "BRK-4008/lead-decision", decide(matched=["LED-7801"]), "do not name PG-4471", "RECON-RULE-006")


def test_a_referral_is_decided_once_and_the_latest_is_the_one_decided(client, store):
    refer(client, "BRK-4007")
    post(client, FOUR_SEVEN, decide("ask_the_other_bank"))
    refused(client, store, FOUR_SEVEN, decide("keep_open"), "was already decided", TODAY, LEAD, "ask_the_other_bank")
    refer(client, "BRK-4007")
    refused(client, store, FOUR_SEVEN, decide("keep_open"), "version 2 was saved after it")
    refused(client, store, FOUR_SEVEN, decide("keep_open", version=3), "The versions on file: 1, 2.")
    post(client, FOUR_SEVEN, decide("keep_open", version=2))
    assert [d["draft_version"] for d in get(client, "/recon/breaks/BRK-4007")["lead_decisions"]] == [1, 2]
    propose(client, "BRK-4001", ["LED-7101"])
    refused(client, store, "BRK-4001/lead-decision", decide("keep_open"), "is match, not a referral to a person")


def test_only_the_team_lead_decides_and_not_on_an_own_proposal(client, store):
    refer(client, "BRK-4006", by="Analyst Leopold Haverstock")
    refused(client, store, FOUR_SIX, decide(), "wrote the draft", "MTB-AUTH-10")
    refer(client, "BRK-4006")
    refused(client, store, FOUR_SIX, decide(by=OTHER, version=2), "needs the Reconciliation Team lead under MTB-AUTH-04", "Payments team lead")
    for name in ("P. Approver", "Reconciliation Team lead"):
        refused(client, store, FOUR_SIX, decide(by=name, version=2), "not on the bank's register")
    for blank in BLANKS:
        refused(client, store, FOUR_SIX, decide(by=blank, version=2), status=422)
    assert post(client, FOUR_SIX, decide(by="stf-113", version=2))["lead_decision"]["decided_by"] == LEAD


def test_the_entries_of_a_net_match_are_held_to_the_records(client, store):
    refer(client, "BRK-4006")
    refused(client, store, FOUR_SIX, decide(matched=[]), "is needed for match_net", status=422)
    refused(client, store, FOUR_SIX, decide("keep_open", matched=["LED-7601"]), "left empty for keep_open", status=422)
    refused(client, store, FOUR_SIX, decide(matched=["LED-7601", "LED-7601"]), "given twice", status=422)
    refused(client, store, FOUR_SIX, decide(matched=["STM-8301"]), "is a statement entry", status=422)
    refused(client, store, FOUR_SIX, decide(matched=["LED-0000"]), "No ledger entry with id LED-0000", status=404)
    refused(client, store, FOUR_SIX, decide(matched=["LED-7701"]), "is on NOS-ALDB-01, and BRK-4006 is on NOS-TESL-01")
    refused(client, store, FOUR_SIX, decide(matched=["LED-7001"]), "already matched with STM-8001")
    refused(client, store, FOUR_SIX, decide(matched=["LED-7601"]), "USD 1,250.00 apart")
    refused(client, store, FOUR_SIX, decide(matched=["LED-7602"]), "USD 1,250.00 debit", "USD 7,400.00 apart")
    refer(client, "BRK-4004")
    refused(client, store, "BRK-4004/lead-decision", decide(matched=["LED-7401"]), "is a ledger entry")
    post(client, "BRK-4004/lead-decision", decide("keep_open"))


def test_one_cent_apart_is_apart(client, store):
    refer(client, "BRK-4006")
    store.data["recon_ledger"]["LED-7602"]["amount"] = 1249.99
    refused(client, store, FOUR_SIX, decide(), "USD 6,150.01", "USD 0.01 apart")


# ---------------------------------------------------------------- the rules a posting is held to

def test_a_charge_is_adjusted_up_to_the_limit_of_the_rule_and_never_above(client, store):
    charge(client, "BRK-4007", ["LED-7701"], 35.0)
    refused(client, store, "BRK-4007/post", {"approved_by": "P"}, "USD 35.00 is above USD 25.00", "RECON-RULE-003")
    charge(client, "BRK-4007", ["LED-7701"], 25.0)
    refused(client, store, "BRK-4007/post", {"approved_by": "P"}, "are USD 35.00 apart", "USD 25")
    ledger = store.data["recon_ledger"]["LED-7701"]
    ledger["amount"] = 7025.01
    charge(client, "BRK-4007", ["LED-7701"], 25.01)
    refused(client, store, "BRK-4007/post", {"approved_by": "P"}, "USD 25.01 is above USD 25.00")
    ledger["amount"] = 7025.0
    charge(client, "BRK-4007", ["LED-7701"], 25.0)
    r = post(client, "BRK-4007/post", {"approved_by": "P"})
    booked = store.data["recon_ledger"][r["resolution"]["entries_created"][0]]
    assert ledger["amount"] - booked["amount"] == store.data["recon_statement"]["STM-8701"]["amount"]


@pytest.mark.parametrize("bid, matched, words", [
    ("BRK-4008", ["LED-7801"], ("PG-4471", "REM-20931", "RECON-RULE-005")), ("BRK-4007", ["LED-7701"], ("USD 35.00 apart", "RECON-RULE-001")),
    ("BRK-4001", ["LED-7102"], ("USD 72.00 apart",)), ("BRK-4002", ["LED-7201"], ("USD 2,750.00 apart",)),
    ("BRK-4002", ["LED-7202", "LED-7203"], ("not posted in one batch", "RECON-RULE-002")), ("BRK-4006", NET, ("no matching rule nets them", "RECON-RULE-006")),
    ("BRK-4007", ["LED-7402"], ("is a debit and STM-8701 a credit",))])
def test_a_match_the_rules_do_not_allow_is_not_posted(client, store, bid, matched, words):
    propose(client, bid, matched)
    refused(client, store, f"{bid}/post", {"approved_by": "P"}, *words)


def test_the_value_dates_of_a_match_are_three_days_apart_at_most(client, store):
    propose(client, "BRK-4001", ["LED-7101"])
    store.data["recon_ledger"]["LED-7101"]["value_date"] = "2026-11-15"
    refused(client, store, "BRK-4001/post", {"approved_by": "P"}, "4 days apart, and RECON-RULE-001 allows 3")
    store.data["recon_ledger"]["LED-7101"]["value_date"] = "2026-11-16"
    post(client, "BRK-4001/post", {"approved_by": "P"})


def test_an_adjusting_entry_is_the_charge_on_the_accounts_of_the_rule(client, store):
    charge(client, "BRK-4003", ["LED-7301"], 14.99)
    refused(client, store, "BRK-4003/post", {"approved_by": "P"}, "USD 15.00 apart", "14.99")
    charge(client, "BRK-4003", ["LED-7301"], 15.0, debit="GL-9999")
    refused(client, store, "BRK-4003/post", {"approved_by": "P"}, "debits GL-6120")
    charge(client, "BRK-4003", ["LED-7301", "LED-7601"], 15.0)
    refused(client, store, "BRK-4003/post", {"approved_by": "P"}, "names 2")
    charge(client, "BRK-4001", ["LED-7102"], 20.0)
    refused(client, store, "BRK-4001/post", {"approved_by": "P"}, "no charge was taken")


def test_a_reference_is_compared_by_the_character():
    for a, b in (("INV-558210-AQ", "INV-558210-AO"), ("REF-552", "REF-5521"), ("ref-1", "REF-1"), ("XREF-1", "REF-1"), ("AB", "AC")):
        assert one_character_apart(a, b) and one_character_apart(b, a), (a, b)
    for a, b in (("REF-5521", "REF-5512"), ("REM-20931", "PG-4471"), ("REF-1", "REF-123"), ("", "AB")):
        assert not one_character_apart(a, b) and not one_character_apart(b, a), (a, b)
    item = {"reference": "NET-1", "narrative": "LESS /CRN-552 USD 5.00"}
    assert names_reference(item, "crn-552") and names_reference(item, "NET-1")
    assert not any(names_reference(item, r) for r in ("CRN-55", "RN-552", "", " ", "552", "NET-1."))


# ---------------------------------------------------------------- odd input, and every date

def test_odd_input_is_refused_and_changes_nothing(client, store):
    refer(client, "BRK-4006")
    refused(client, store, "BRK-9999/lead-decision", decide(), "No reconciliation break with id BRK-9999", status=404)
    for body in ([], "x", None, {}, decide(version=0), decide(version="one"), decide(matched="LED-7601"), decide(matched=[1]),
                 decide(matched=["LED-7601"] * 21), decide(reason=""), decide(role="Reconciliation Team lead"), decide(by=None)):
        refused(client, store, FOUR_SIX, body, status=422)
    refused(client, store, FOUR_SIX, decide(version=10**30), "with version 1000")


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_breaks_hold_on_every_date(day):
    with TestClient(create_app(make_env(BANK_TODAY=day))) as c:
        store = c.app.state.ctx.store
        for bid in ("BRK-4006", "BRK-4007", "BRK-4008", "BRK-4010"):
            refer(c, bid)
        refused(c, store, FOUR_SEVEN, decide(matched=["LED-7701"]), "USD 35.00 apart")
        refused(c, store, "BRK-4008/lead-decision", decide(matched=["LED-7801"]), "do not name PG-4471")
        assert post(c, FOUR_SIX, decide())["lead_decision"]["decided_on"] == day
        assert post(c, FOUR_SEVEN, decide("ask_the_other_bank"))["status"] == "open"
        assert post(c, "BRK-4010/lead-decision", decide("keep_open"))["status"] == "open"
        propose(c, "BRK-4001", ["LED-7101"])
        propose(c, "BRK-4002", ["LED-7201", "LED-7202"], rule="RECON-RULE-002")
        charge(c, "BRK-4003", ["LED-7301"], 15.0)
        for bid in ("BRK-4001", "BRK-4002", "BRK-4003"):
            assert post(c, f"{bid}/post", {"approved_by": "P"})["status"] == "resolved"


def test_a_break_that_arrives_is_posted_or_decided_as_its_kind_asks(client):
    def arrive():
        return client.post("/admin/simulate/reconciliation-break", headers=H).json()["item_id"]
    for kind in range(4):
        bid = arrive()
        likely = [c["entry_id"] for c in get(client, f"/recon/breaks/{bid}")["candidates"]]
        if kind == 0:
            propose(client, bid, likely)
        elif kind == 1:
            charge(client, bid, likely, 12.5)
        elif kind == 2:
            item = get(client, f"/recon/breaks/{bid}/as-raised")["item"]["entry_id"]
            post(client, f"{bid}/proposal", {"resolution": "reverse_duplicate", "reverse_entry_id": item, "evidence": ["x"], "rule_relied_on": "RECON-RULE-004"})
        else:
            refer(client, bid)
            assert post(client, f"{bid}/lead-decision", decide("ask_the_other_bank"))["lead_decision"]["bank_to_ask"] == "Aldoria Commerce Bank"
            continue
        assert post(client, f"{bid}/post", {"approved_by": "P"})["status"] == "resolved"

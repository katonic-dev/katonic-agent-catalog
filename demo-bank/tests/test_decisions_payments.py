"""The changes that end a payment investigation: the claim for a charge another bank deducted, and the sending of a saved
reply, which closes the investigation (SCENARIOS.md, Payments)."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from conftest import H, TODAY, make_env

CHANGES = {"claim_deducted_charge", "send_investigation_reply"}

OPERATOR, OTHER_OPERATOR, LEAD, ELSEWHERE = "Jocasta Wenlock-Dane", "Tarquin Oldershaw", "Mirabel Stoddart-Finney", "Leopold Haverstock"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April among them.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-10-31", "2027-12-31",
        "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-15", "2028-12-31")


def get(client, path, expect=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/payments/investigations/" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:400])
    return r.json()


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


def reply(client, iid, by="agent", text="What the records show."):
    return post(client, f"{iid}/reply-draft", {"reply_text": text, "drafted_by": by})["draft"]["version"]


def claim(amount, by=OPERATOR, **more):
    return {"amount": amount, "approved_by": by, "reason": "The payment was sent with charges OUR.", **more}


def send(by=OPERATOR, version=1, **more):
    return {"draft_version": version, "sent_by": by, **more}


def sets(client):
    return set(get(client, "/admin/changes")["record_sets"])


# ---------------------------------------------------------------- the claim for a charge

def test_a_charge_no_bank_is_named_for_is_claimed_from_the_correspondent_once(client, store):
    refused(client, store, "INV-5002/charge-claim", claim(37.51), "USD 37.50 (MSG-6002-2)", "USD 37.51")
    before = json.dumps([store.data["accounts"], store.data["transactions"], store.data["payments"]], default=str)
    r = post(client, "INV-5002/charge-claim", claim(37.50))
    c = r["charge_claim"]
    assert (r["applied"], r["kind"], r["status"]) == (True, "change", "open")
    assert (c["amount"], c["claimed_from"], c["bank_named"], c["rule"]) == (37.5, ["the correspondent bank"], False, "MTB-PAY-RULE-105")
    assert "names no bank" in c["sentence"]
    assert (c["approved_by"], c["role"], c["authority"], c["approved_on"]) == (OPERATOR, "Payments operator", "MTB-AUTH-03", TODAY)
    assert json.dumps([store.data["accounts"], store.data["transactions"], store.data["payments"]], default=str) == before, "a claim moves no money"
    assert get(client, "/payments/investigations/INV-5002")["charge_claim"] == c and sets(client) == {"investigations"}
    refused(client, store, "INV-5002/charge-claim", claim(37.50, LEAD), "already claimed on " + TODAY, OPERATOR, "INV-5002")
    client.post("/admin/reset/payments", headers=H)
    assert sets(client) == set() and get(client, "/payments/investigations/INV-5002")["charge_claim"] is None


def test_a_charge_above_the_operators_limit_needs_the_team_lead(client, store):
    refused(client, store, "INV-5004/charge-claim", claim(45.00), "A charge claim of USD 45.00 needs the Payments team lead under MTB-AUTH-03")
    c = post(client, "INV-5004/charge-claim", claim(45, LEAD))["charge_claim"]
    assert (c["claimed_from"], c["bank_named"], c["message_ids"]) == (["Norvania First Bank"], True, ["MSG-6004-2"])


def test_the_operators_limit_is_met_exactly(client, store):
    fields = store.data["payments"]["PAY-6002"]["messages"][1]["key_fields"]
    fields["deducted_charge"] = "40.01 USD"
    refused(client, store, "INV-5002/charge-claim", claim(40.01), "MTB-AUTH-03")
    fields["deducted_charge"] = "40.00 USD"
    post(client, "INV-5002/charge-claim", claim(40.00))


def test_a_charge_that_is_not_the_banks_to_claim_is_refused(client, store):
    refused(client, store, "INV-5008/charge-claim", claim(18.00), "charges SHA", "USD 18.00", "MTB-PAY-RULE-107")
    refused(client, store, "INV-5001/charge-claim", claim(1.00), "No message of PAY-6001 says that a charge was deducted")
    refused(client, store, "INV-5002/charge-claim", claim(37.50, ELSEWHERE), "needs the Payments operator or the Payments team lead")
    refused(client, store, "INV-5002/charge-claim", claim(37.50, "Payments team lead"), "not on the bank's register")


def test_a_second_investigation_of_the_same_payment_does_not_claim_again(client, store):
    first = store.data["investigations"]["INV-5002"]
    store.data["investigations"]["INV-5902"] = {**first, "investigation_id": "INV-5902", "reply_drafts": []}
    post(client, "INV-5002/charge-claim", claim(37.50))
    refused(client, store, "INV-5902/charge-claim", claim(37.50), "already claimed", "on INV-5002")
    reply(client, "INV-5902")
    assert post(client, "INV-5902/send", send())["status"] == "closed"


# ---------------------------------------------------------------- the reply

def test_a_reply_is_sent_and_closes_the_investigation_once(client, store):
    refused(client, store, "INV-5001/send", send(), "There is no reply on investigation INV-5001 with version 1", "No version is on file")
    reply(client, "INV-5001", text="It arrived.")
    reply(client, "INV-5001", text="It arrived on the third day.")
    refused(client, store, "INV-5001/send", send(version=3), "The versions on file: 1, 2.")
    r = post(client, "INV-5001/send", send(version=2, note="By secure message."))
    s = r["sent"]
    assert (r["applied"], r["kind"], r["status"]) == (True, "change", "closed")
    assert (s["reply_version"], s["reply_text"], s["sent_to"], s["note"]) == (2, "It arrived on the third day.", "Rosalind Heathcote-Brae", "By secure message.")
    assert (s["sent_by"], s["role"], s["authority"], s["sent_on"]) == (OPERATOR, "Payments operator", "MTB-AUTH-10", TODAY)
    inv = get(client, "/payments/investigations/INV-5001")
    assert inv["status"] == "closed" and inv["sent"] == s and len(inv["reply_drafts"]) == 2
    assert get(client, "/payments/investigations/INV-5001/as-raised")["status"] == "closed"
    assert "INV-5001" in {x["investigation_id"] for x in get(client, "/payments/investigations", status="closed")["items"]}
    assert sets(client) == {"investigations"}
    for path, body in (("send", send(LEAD, 1)), ("charge-claim", claim(1.0)), ("reply-draft", {"reply_text": "More."})):
        refused(client, store, f"INV-5001/{path}", body, "INV-5001 is already closed", TODAY, OPERATOR)
    client.post("/admin/reset/payments", headers=H)
    assert sets(client) == set() and get(client, "/payments/investigations/INV-5001")["sent"] is None


def test_a_deducted_charge_is_claimed_before_the_reply_goes_out(client, store):
    reply(client, "INV-5002")
    refused(client, store, "INV-5002/send", send(), "USD 37.50 was deducted from PAY-6002", "MTB-PAY-RULE-105", "claim_deducted_charge")
    post(client, "INV-5002/charge-claim", claim(37.50))
    assert post(client, "INV-5002/send", send())["status"] == "closed"


def test_under_sha_the_reply_goes_out_without_a_claim(client):
    reply(client, "INV-5008")
    assert post(client, "INV-5008/send", send())["sent"]["sent_to"] == "Cassius Dunmore"


def test_an_investigation_of_a_payment_with_no_end_yet_stays_open(client, store):
    reply(client, "INV-5006")
    refused(client, store, "INV-5006/send", send(), "PAY-6006 is still in transit", "cannot be closed")
    reply(client, "INV-5003")
    assert post(client, "INV-5003/send", send())["status"] == "closed", "a returned payment has come to its end"
    reply(client, "INV-5005")
    assert client.post("/payments/payments/PAY-6005/recall", json={"reason": "customer_request"}, headers=H).status_code == 200
    refused(client, store, "INV-5005/send", send(), "under a recall")
    for status in ("held", "released"):
        store.data["payments"]["PAY-6005"]["status"] = status
        refused(client, store, "INV-5005/send", send(), status)


def test_the_reply_is_sent_by_payments_operations_and_not_by_its_writer(client, store):
    reply(client, "INV-5001", by="Operator Jocasta Wenlock-Dane")
    refused(client, store, "INV-5001/send", send(), "wrote version 1", "MTB-AUTH-10")
    refused(client, store, "INV-5001/send", send(ELSEWHERE), "Payments operations", "Reconciliation Team lead")
    refused(client, store, "INV-5001/send", send("P. Signer"), "not on the bank's register")
    for blank in BLANKS:
        refused(client, store, "INV-5001/send", send(blank), status=422)
        refused(client, store, "INV-5002/charge-claim", claim(37.50, blank), status=422)
    assert post(client, "INV-5001/send", send("stf-111"))["sent"]["sent_by"] == OTHER_OPERATOR


# ---------------------------------------------------------------- odd input, arrivals and every date

def test_odd_input_is_refused_and_changes_nothing(client, store):
    reply(client, "INV-5001")
    refused(client, store, "INV-9999/send", send(), "No investigation with id INV-9999", status=404)
    refused(client, store, "INV-9999/charge-claim", claim(1.0), "No investigation with id INV-9999", status=404)
    for body in ([], "x", None, {}, send(version=0), send(version="one"), send(version=1.5), send(role="Payments team lead"), send(by=None)):
        refused(client, store, "INV-5001/send", body, status=422)
    refused(client, store, "INV-5001/send", send(version=10**30), "There is no reply")
    for body in ([], "x", None, {}, claim(0), claim(-37.50), claim(1e300), claim("much"), claim(37.504), claim(37.50, reason=""), claim(None)):
        refused(client, store, "INV-5002/charge-claim", body, status=422)
    refused(client, store, "INV-5002/charge-claim", claim(1e12), "USD 1,000,000,000,000.00")
    for value in ("NaN", "Infinity"):
        r = client.post("/payments/investigations/INV-5002/charge-claim", headers={**H, "Content-Type": "application/json"},
                        content='{"amount": %s, "approved_by": "%s", "reason": "x"}' % (value, OPERATOR))
        assert r.status_code == 422


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_investigations_hold_on_every_date(day):
    with TestClient(create_app(make_env(BANK_TODAY=day))) as c:
        store = c.app.state.ctx.store
        for n in range(1, 9):
            reply(c, f"INV-500{n}")
        for iid, words in (("INV-5002", "USD 37.50"), ("INV-5004", "USD 45.00"), ("INV-5006", "in transit")):
            refused(c, store, f"{iid}/send", send(), words)
        refused(c, store, "INV-5008/charge-claim", claim(18.0), "MTB-PAY-RULE-107")
        refused(c, store, "INV-5004/charge-claim", claim(45.0), "MTB-AUTH-03")
        assert post(c, "INV-5002/charge-claim", claim(37.5))["charge_claim"]["approved_on"] == day
        post(c, "INV-5004/charge-claim", claim(45.0, LEAD))
        for n in (1, 2, 3, 4, 5, 7, 8):
            assert post(c, f"INV-500{n}/send", send())["sent"]["sent_on"] == day
        assert [x["investigation_id"] for x in get(c, "/payments/investigations", status="open")["items"]] == ["INV-5006"]


def test_an_investigation_that_arrives_is_claimed_and_closed_as_its_kind_asks(client, store):
    for kind in range(4):
        iid = client.post("/admin/simulate/payment-investigation", headers=H).json()["item_id"]
        reply(client, iid)
        if kind == 1:
            refused(client, store, f"{iid}/send", send(), "USD 25.00 was deducted")
            post(client, f"{iid}/charge-claim", claim(25.0))
        else:
            refused(client, store, f"{iid}/charge-claim", claim(25.0), "says that a charge was deducted")
        assert post(client, f"{iid}/send", send())["status"] == "closed"

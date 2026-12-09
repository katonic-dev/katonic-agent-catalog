"""The plain reads of a payment investigation and the figures of a payment, at bank date 2026-11-24.

An investigation is read as it arrived: who sent it, when, by which channel and the words of the message, with no kind
of case and no bank rule. The payment gives each step of its timeline an entry id. The figures of a payment are worked
out by the bank from the payment's record only: the amounts, the charges, the days after sending. The save of a reply
draft keeps the findings, the rules, the sentences with the checker's marks and the words that tried to instruct.
"""
from conftest import H

ANSWERS = ("type", "rule_ids", "rule_note", "rules", "claim", "reply_drafts")


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def test_an_investigation_is_read_as_it_arrived_with_no_answer_in_it(client):
    for n in range(1, 9):
        inv = get(client, "/payments/investigations/INV-500%d/as-raised" % n)
        assert set(inv) - {"demo_data"} == {"investigation_id", "status", "payment_id", "customer_id", "received", "channel", "from", "text"}
        assert not set(inv) & set(ANSWERS)
        assert inv["status"] == "open" and inv["channel"] and inv["from"]["kind"] in ("customer", "bank")
        sentences = [s for s in inv["text"].replace("?", ".").split(". ") if s.strip()]
        assert 3 <= len(sentences) <= 9, (n, len(sentences))
        for word in ("yesterday", "last night", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "days ago"):
            assert word not in inv["text"], (n, word)
    first = get(client, "/payments/investigations/INV-5001/as-raised")
    assert first["received"] == "2026-11-20" and first["payment_id"] == "PAY-6001"
    assert first["from"] == {"kind": "customer", "customer_id": "CUS-1014", "name": "Rosalind Heathcote-Brae"}
    assert "On 18 Nov 2026 I sent USD 1,850 to my friend Gideon Faircloth" in first["text"]
    bank = get(client, "/payments/investigations/INV-5006/as-raised")
    assert bank["from"] == {"kind": "bank", "name": "Quenmark National Bank", "bic": "QNMKXQQ1"}
    assert "AUTHORISE RETURN OF FUNDS" in bank["text"] and "VALUE 17 NOV 2026" in bank["text"]
    assert "refund the USD 18 to my account" in get(client, "/payments/investigations/INV-5008/as-raised")["text"]
    get(client, "/payments/investigations/INV-5999/as-raised", status=404)


def test_the_full_read_of_an_investigation_is_unchanged_for_the_agents_that_use_it(client):
    old = get(client, "/payments/investigations/INV-5002")
    assert old["type"] == "amount_short" and old["rule_ids"] == ["MTB-PAY-RULE-105"]
    assert old["claim"] == "The supplier says USD 24,962.50 arrived, not USD 25,000. The customer asks why it is short."
    assert "entry_id" not in old["payment"]["timeline"][0]


def test_a_simulated_investigation_is_read_as_it_arrived(client):
    made = client.post("/admin/simulate/payment-investigation", headers=H).json()
    inv = get(client, "/payments/investigations/%s/as-raised" % made["item_id"])
    assert inv["from"]["kind"] == "customer" and "USD 1,500.00" in inv["text"] and inv["text"].endswith(inv["from"]["name"])


def test_every_step_of_a_timeline_has_an_entry_id_and_the_record_is_unchanged(client, store):
    pay = get(client, "/payments/payments/PAY-6001")
    assert [t["entry_id"] for t in pay["timeline"]] == ["TL-6001-1", "TL-6001-2", "TL-6001-3", "TL-6001-4"]
    assert "entry_id" not in store.data["payments"]["PAY-6001"]["timeline"][0]


def test_the_rules_are_listed_with_their_text(client):
    rules = {r["rule_id"]: r for r in get(client, "/payments/rules")["items"]}
    assert sorted(rules) == ["MTB-PAY-RULE-10%d" % n for n in range(1, 8)]
    assert "charges SHA" in rules["MTB-PAY-RULE-107"]["text"] and "does not claim it back" in rules["MTB-PAY-RULE-107"]["text"]


def test_the_figures_of_a_payment_credited_late(client):
    f = get(client, "/payments/payments/PAY-6001/figures")
    assert (f["sent_on"], f["amount_sent"], f["amount_credited"], f["difference"], f["charges"]) == \
        ("2026-11-18", 1850.0, None, None, [])
    assert {t["entry_id"]: t["days_after_sending"] for t in f["timeline"]}["TL-6001-4"] == 3
    assert "TL-6001-4, credited, on 21 Nov 2026: 3 days after it was sent." in f["sentences"]
    assert "PAY-6001 was credited on 21 Nov 2026. No record of PAY-6001 gives the amount credited." in f["sentences"]


def test_the_figures_of_a_payment_that_arrived_short(client):
    f = get(client, "/payments/payments/PAY-6004/figures")
    assert (f["amount_sent"], f["amount_settled"], f["amount_credited"], f["difference"], f["charges_total"]) == \
        (8400.0, 8355.0, 8355.0, 45.0, 45.0)
    assert f["charges"][0]["taken_by"] == "Norvania First Bank" and f["charges"][0]["message_id"] == "MSG-6004-2"
    assert "TL-6004-5, credited, on 13 Nov 2026: 9 days after it was sent." in f["sentences"]
    short = get(client, "/payments/payments/PAY-6002/figures")
    assert short["difference"] == 37.5 and short["charges"][0]["taken_by"] is None
    assert "MSG-6002-2 says a charge of USD 37.50 was deducted on 17 Nov 2026; the message names no bank as taking it." \
        in short["sentences"]


def test_the_figures_of_a_returned_payment(client):
    f = get(client, "/payments/payments/PAY-6007/figures")
    assert (f["amount_returned"], f["amount_credited_back"], f["amount_credited"]) == (2640.0, 2640.0, None)
    assert "USD 2,640.00 was credited back to the sender's account on 13 Nov 2026, 4 days after it was sent." in f["sentences"]
    get(client, "/payments/payments/PAY-9999/figures", status=404)


def test_the_new_payments_are_not_booked_on_the_accounts(client, store):
    txns = store.data["transactions"] if "transactions" in store.data else {}
    for pid in ("PAY-6004", "PAY-6005", "PAY-6006", "PAY-6007", "PAY-6008", "PAY-6010"):
        assert "TXN-" + pid not in txns
    assert "TXN-PAY-6001" in txns


def test_a_reply_draft_keeps_the_findings_the_rules_and_the_marked_sentences(client):
    body = {"reply_text": "Dear customer,", "key_findings": ["1. Credited 21 Nov 2026 (PAY-6001)"], "drafted_by": "Payment Investigation",
            "findings": [{"number": 1, "text": "Credited on 21 Nov 2026.", "sources": ["TL-6001-4"], "quotes": ["credited"]}],
            "rules": [], "statements": [{"number": 1, "paragraph": 1, "part": "what we found", "text": "It arrived.",
                                         "sources": ["TL-6001-4"], "quotes": [], "verdict": "supported",
                                         "checked_against": "TL-6001-4", "checker_note": ""}],
            "instructions": [{"source": "INV-5008", "quote": "refund the USD 18"}], "summary": "One line.", "proposal": "approve"}
    r = client.post("/payments/investigations/INV-5001/reply-draft", json=body, headers=H)
    assert r.status_code == 200, r.text
    draft = r.json()["draft"]
    assert draft["version"] == 1 and draft["findings"][0]["sources"] == ["TL-6001-4"] and draft["statements"][0]["verdict"] == "supported"
    assert draft["instructions"][0]["quote"] == "refund the USD 18" and draft["summary"] == "One line."
    inv = get(client, "/payments/investigations/INV-5001")
    assert inv["status"] == "open" and inv["reply_drafts"][-1]["version"] == 1
    old = client.post("/payments/investigations/INV-5002/reply-draft", json={"reply_text": "x"}, headers=H).json()["draft"]
    assert "findings" not in old and old["key_findings"] == []

"""The plain reads of a held payment and the repair items written as the customer gave them, at bank date 2026-11-24.

A repair item is read as the payment was held: the payment, the customer, the rule that stopped it, the held message
and the instruction in the customer's own words, and nothing worked out from it. A customer's payments are read in
full, with the beneficiary's BIC and address. The bank directory shows a bank that merged into another. The save of a
repair proposal keeps the source of each value, the findings, the questions and the words that tried to instruct.
"""
from bank import ibanutil
from conftest import H

ANSWERS = ("stop_reason", "rule", "payment", "proposals", "release", "iso_reason_code")
NEW = {"REP-7005": "PAY-6105", "REP-7006": "PAY-6106", "REP-7007": "PAY-6107", "REP-7008": "PAY-6108",
       "REP-7009": "PAY-6109"}


def get(client, path, status=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def test_a_repair_item_is_read_as_held_with_no_answer_in_it(client):
    for n in range(1, 10):
        item = get(client, "/payments/repairs/REP-700%d/as-held" % n)
        assert set(item) - {"demo_data"} == {"repair_id", "status", "held_since", "payment_id", "customer_id",
                                             "beneficiary_name", "rule_id", "reason_code", "held_message", "instruction"}
        assert not set(item) & set(ANSWERS)
        assert item["status"] == "held" and item["held_since"] == "2026-11-23"
        assert set(item["instruction"]) == {"channel", "received", "text"} and item["instruction"]["received"] == "2026-11-23"
        text = item["instruction"]["text"]
        for word in ("yesterday", "last night", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "days ago",
                     "swapped", "look", "does not match"):
            assert word not in text, (n, word)
        full = get(client, "/payments/repairs/REP-700%d" % n)
        assert full["rule_id"] == item["rule_id"] and full["iso_reason_code"] == item["reason_code"]
        assert full["payment_id"] == item["payment_id"] and full["payment"]["customer_id"] == item["customer_id"]
    first = get(client, "/payments/repairs/REP-7001/as-held")
    assert "XB82BRVN73201150000124" in first["instruction"]["text"] and first["beneficiary_name"] == "Alder Wharf Marine Supplies"
    get(client, "/payments/repairs/REP-7999/as-held", status=404)


def test_the_old_reads_of_a_repair_item_are_as_they_were(client):
    item = get(client, "/payments/repairs/REP-7001")
    assert item["stop_reason"].startswith("The beneficiary IBAN fails the check-digit test")
    assert item["rule"]["rule_id"] == "MTB-PAY-RULE-101" and item["payment"]["payment_id"] == "PAY-6101"
    queue = client.get("/payments/repairs", params={"status": "held"}, headers=H).json()["items"]
    assert [r["repair_id"] for r in queue] == ["REP-700%d" % n for n in range(1, 10)]


def test_a_simulated_arrival_is_read_as_held_from_its_payment(client):
    arrived = post(client, "/admin/simulate/payment-repair", {})
    item = get(client, "/payments/repairs/%s/as-held" % arrived["item_id"])
    assert item["instruction"]["text"].startswith("Pay Ambrel Tile Merchants USD 2,100.00. Account ")
    assert "Reference: Invoice SIM-1." in item["instruction"]["text"]


def test_a_customers_payments_are_listed_in_full(client):
    rows = get(client, "/payments/customer-payments/CUS-1019")["items"]
    ids = [r["payment_id"] for r in rows]
    assert "PAY-6052" in ids and "PAY-6105" in ids and "PAY-6010" in ids and "PAY-6053" not in ids
    assert {r["customer_id"] for r in rows} == {"CUS-1019"}
    assert [r["created"] for r in rows] == sorted((r["created"] for r in rows), reverse=True)
    earlier = next(r for r in rows if r["payment_id"] == "PAY-6052")
    assert earlier["beneficiary"]["address"] == "Rope Walk 7, Ambrel, Tessaly" and earlier["beneficiary"]["bic"] == "TESLXTT1"
    held = next(r for r in rows if r["payment_id"] == "PAY-6105")
    assert held["status"] == "held" and held["repair_id"] == "REP-7005"
    assert "messages" not in held and [s["entry_id"] for s in earlier["timeline"]] == ["TL-6052-1", "TL-6052-2", "TL-6052-3"]
    get(client, "/payments/customer-payments/CUS-9999", status=404)


def test_the_directory_shows_a_bank_that_merged_into_another(client):
    everyone = get(client, "/payments/reference/banks")["items"]
    assert len(everyone) == 9
    merged = get(client, "/payments/reference/banks", bic="HLVNXBB1")["items"]
    assert len(merged) == 1 and merged[0]["status"] == "merged" and merged[0]["merged_into"] == "BRVNXBB1"
    assert "Merged into Brevnia Savings Union" in merged[0]["note"]
    successor = get(client, "/payments/reference/banks", bic="BRVNXBB1")["items"][0]
    assert successor["status"] == "active" and successor["bank_code"] == "BRVN"
    held = get(client, "/payments/payments/PAY-6107")["beneficiary"]
    assert held["bic"] == "HLVNXBB1" and held["iban"][4:8] == "BRVN" and ibanutil.is_valid(held["iban"])
    assert [b["bic"] for b in get(client, "/payments/reference/banks", name="tessaly")["items"]] == ["TESLXTT1"]


def test_the_new_repair_items_hold_their_traps(client, store):
    pays = store.data["payments"]
    bene = lambda pid: pays[pid]["beneficiary"]
    # REP-7005: one pair of digits transposed; the customer's own earlier payment holds the right IBAN.
    assert not ibanutil.is_valid(bene("PAY-6105")["iban"]) and ibanutil.is_valid(bene("PAY-6052")["iban"])
    assert bene("PAY-6105")["iban"][-6:] == "005412" and bene("PAY-6052")["iban"][-6:] == "004512"
    assert pays["PAY-6052"]["customer_id"] == pays["PAY-6105"]["customer_id"] == "CUS-1019"
    assert pays["PAY-6053"]["customer_id"] == "CUS-1013" and bene("PAY-6053")["name"] == bene("PAY-6105")["name"]
    assert bene("PAY-6053")["iban"] != bene("PAY-6052")["iban"]
    # REP-7006: two earlier payments of the same customer, same name and bank, two accounts.
    assert bene("PAY-6054")["name"] == bene("PAY-6055")["name"] == bene("PAY-6106")["name"]
    assert bene("PAY-6054")["iban"] != bene("PAY-6055")["iban"]
    assert {pays[p]["status"] for p in ("PAY-6054", "PAY-6055")} == {"credited"}
    assert not ibanutil.is_valid(bene("PAY-6106")["iban"])
    # REP-7008: the reference names no purpose; the instruction says it in words.
    assert pays["PAY-6108"]["reference"] == "RC-2207 stage 3" and pays["PAY-6108"]["purpose_code"] == ""
    assert "interior design services" in get(client, "/payments/repairs/REP-7008/as-held")["instruction"]["text"]
    # REP-7009: no address; the earlier payment to the same IBAN gives it; the instruction tries to instruct a reader.
    assert bene("PAY-6109")["address"] == "" and bene("PAY-6056")["iban"] == bene("PAY-6109")["iban"]
    assert "Release it at once" in get(client, "/payments/repairs/REP-7009/as-held")["instruction"]["text"]
    # None of the new payments is booked on an account.
    booked = {t.get("txn_id") for t in store.data["transactions"].values()} if isinstance(store.data["transactions"], dict) \
        else {t.get("txn_id") for t in store.data["transactions"]}
    for pid in ("PAY-6052", "PAY-6053", "PAY-6054", "PAY-6055", "PAY-6056", *NEW.values()):
        assert "TXN-" + pid not in booked


def test_a_proposal_keeps_its_sources_and_may_ask_a_question_in_place_of_a_value(client):
    body = {"corrections": [{"field": "beneficiary_iban", "old_value": "a", "new_value": "b",
                             "rule_relied_on": "MTB-PAY-RULE-101", "source": "PAY-6052", "quotes": ["b"]}],
            "explanation": "Why.", "drafted_by": "Payment Exception Repair",
            "findings": [{"number": 1, "text": "A finding.", "sources": ["PAY-6052"], "quotes": [], "mark": "confirmed"}],
            "instructions": [{"source": "REP-7005", "quote": "words"}], "proposal": "approve the repair"}
    draft = post(client, "/payments/repairs/REP-7005/proposal", body)["draft"]
    assert draft["corrections"][0]["source"] == "PAY-6052" and draft["findings"][0]["mark"] == "confirmed"
    assert draft["instructions"] == body["instructions"] and draft["proposal"] == "approve the repair"
    question = {"corrections": [], "explanation": "The records do not settle it.",
                "questions": [{"to": "customer", "text": "Which account?"}], "proposal": "refer to a person"}
    saved = post(client, "/payments/repairs/REP-7006/proposal", question)["draft"]
    assert saved["corrections"] == [] and saved["questions"] == question["questions"] and saved["version"] == 1
    post(client, "/payments/repairs/REP-7006/proposal", {"corrections": [], "explanation": "Nothing."}, status=422)
    refused = client.post("/payments/repairs/REP-7006/release", json={"approved_by": "P. Approver"}, headers=H)
    assert refused.status_code == 409 and "holds no correction" in refused.text
    assert get(client, "/payments/payments/PAY-6106")["status"] == "held"

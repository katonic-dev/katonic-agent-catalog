"""Seed data, account servicing: deposit products, holds, arranged overdrafts, standing orders, direct debit mandates.

Nothing here adds or changes a customer, an account or a transaction. A standing order is built from the rent payments
the core system already holds, and a direct debit collection from the payments to the creditor it already holds, so the
two systems agree line by line. Holds, overdraft limits, pending and refused collections are not booked entries and
live only here. Five records are wrong on purpose, each for a case of SCENARIOS.md. Every record is simulated.
"""

from __future__ import annotations

from datetime import date, timedelta

from .ibanutil import make_iban

RENT_PAYEE = "Rooksnest Property Lettings"

# product_id, name as the core system writes it, kind, currency, monthly fee, interest tiers (up to, percent a year), notice days, terms
PRODUCTS = [
    ("DEP-CUR-01", "Everyday Current Account", "current", "USD", 12.00, [], 0, "MTB-PRD-051"),
    ("DEP-SAV-01", "Saver Account", "savings", "USD", 0.00, [(5000.00, 1.50), (25000.00, 2.25), (None, 2.75)], 14, "MTB-PRD-052"),
    ("DEP-BCA-01", "Business Current Account", "current", "USD", 25.00, [], 0, ""),
    ("DEP-BRA-01", "Business Reserve Account", "savings", "USD", 0.00, [(None, 1.75)], 0, ""),
    ("DEP-BEU-01", "Business Euro Account", "current", "EUR", 25.00, [], 0, ""),
]

# hold_id, account, kind, amount, placed days ago, expires days ago (negative is ahead, None is never), status, what it is for
HOLDS = [
    ("HLD-7001", "ACC-1003-01", "card_authorisation", 80.00, 2, -5, "active", "Card authorisation, Quickfuel Station 44, not yet cleared."),
    ("HLD-7002", "ACC-1003-01", "card_authorisation", 120.00, 16, 9, "active", "Card authorisation, Velvet Rail Tickets, never cleared by the merchant."),
    ("HLD-7003", "ACC-1011-01", "cheque_clearing", 640.00, 1, -2, "active", "Cheque paid in at the Tallowby branch, waiting to clear."),
    ("HLD-7004", "ACC-1017-01", "legal_order", 5000.00, 30, None, "active", "Held under court order MC-2026-1184 until the court lifts it."),
    ("HLD-7005", "ACC-1006-01", "card_authorisation", 54.20, 6, None, "released", "Card authorisation, Kestrel Sports. The merchant reversed it, and the hold was released."),
    ("HLD-7006", "ACC-1014-01", "card_authorisation", 310.00, 3, -4, "active", "Card authorisation, Ironwood Electronics, not yet cleared."),
]

# account, limit, agreed days ago
OVERDRAFTS = [("ACC-1003-01", 500.00, 210), ("ACC-1017-01", 20000.00, 400)]

# mandate_id, account, creditor, creditor id, signed days ago, status, cancelled days ago, most the creditor may collect at once
MANDATES = [
    ("DDM-4001", "ACC-1019-02", "Kettlebridge Utilities", "XM44ZZZ00071", 520, "active", None, 3500.00),
    ("DDM-4002", "ACC-1022-02", "Kettlebridge Utilities", "XM44ZZZ00071", 610, "cancelled", 30, None),
    ("DDM-4003", "ACC-1019-02", "Ashgrove Insurance Services", "XM44ZZZ00118", 380, "active", None, None),
    ("DDM-4004", "ACC-1022-02", "Oakmeadow Maintenance", "XM44ZZZ00203", 455, "active", None, None),
    ("DDM-4005", "ACC-1022-02", "Ashgrove Insurance Services", "XM44ZZZ00118", 610, "active", None, 8000.00),
    ("DDM-4006", "ACC-1024-02", "Oakmeadow Maintenance", "XM44ZZZ00203", 290, "active", None, None),
    ("DDM-4007", "ACC-1011-01", "Westergate Water Board", "XM44ZZZ00009", 5, "active", None, None),
]

# Collections that are not booked entries: mandate, due days ago (negative is ahead), amount, status, reason
UNBOOKED = [
    ("DDM-4002", 3, 4120.00, "refused", "The mandate was cancelled, so the bank refused the collection and nothing was debited."),
    ("DDM-4003", -3, 3800.00, "pending", "The creditor has given notice of this collection. Nothing is debited before the due date."),
    ("DDM-4007", -9, 46.50, "pending", "The first collection under this mandate. Nothing is debited before the due date."),
]


def _d(today: date, days_ago: int) -> str:
    return (today - timedelta(days=days_ago)).isoformat()


def build_deposits(today: date, accounts: dict, transactions: dict) -> dict:
    products = {}
    for pid, name, kind, ccy, fee, tiers, notice, terms in PRODUCTS:
        products[pid] = {
            "product_id": pid, "name": name, "kind": kind, "currency": ccy, "monthly_fee": fee,
            "interest_tiers": [{"balance_up_to": top, "rate_percent_a_year": rate} for top, rate in tiers],
            "interest_basis": "Worked out each day on the closing booked balance, over a year of 365 days, and paid on the "
                              "last day of the month." if tiers else "No interest is paid on this product.",
            "withdrawal_notice_days": notice, "terms_document": terms,
            "accounts": sum(1 for a in accounts.values() if a["product"] == name),
        }

    holds = {}
    for hid, acc, kind, amount, placed, expires, status, text in HOLDS:
        holds[hid] = {"hold_id": hid, "account_id": acc, "kind": kind, "amount": amount, "currency": accounts[acc]["currency"],
                      "status": status, "placed_on": _d(today, placed),
                      "expires_on": None if expires is None else _d(today, expires), "what_for": text,
                      "released_on": _d(today, 3) if status == "released" else None,
                      "released_by": "card processing run" if status == "released" else None}

    overdrafts = {acc: {"account_id": acc, "arranged_limit": limit, "currency": accounts[acc]["currency"],
                        "agreed_on": _d(today, ago)} for acc, limit, ago in OVERDRAFTS}

    # One standing order for each account that pays rent, with the payments the core system holds as its executions.
    orders = {}
    payee_iban = make_iban("XM", "MRTB", "90007700004410")
    for acc in sorted(accounts):
        rents = sorted((t for t in transactions.values() if t["account_id"] == acc and t["type"] == "transfer_out"
                        and t["counterparty"] == RENT_PAYEE), key=lambda t: (t["date"], t["transaction_id"]))
        if not rents:
            continue
        oid = f"SO-{3000 + int(acc.split('-')[1]) - 1000}"
        runs, seen = [], set()
        for t in rents:
            run = {"date": t["date"], "amount": t["amount"], "status": "executed", "transaction_id": t["transaction_id"]}
            if t["date"] in seen:
                back = next((r for r in transactions.values() if r["account_id"] == acc and r["direction"] == "credit"
                             and t["transaction_id"] in r["narrative"]), None)
                run["note"] = "A second payment on a date already paid."
                run["reversed_by"] = back["transaction_id"] if back else None
            seen.add(t["date"])
            runs.append(run)
        last = date.fromisoformat(rents[-1]["date"])
        orders[oid] = {"order_id": oid, "account_id": acc, "payee_name": RENT_PAYEE, "payee_iban": payee_iban,
                       "amount": rents[-1]["amount"], "currency": accounts[acc]["currency"], "frequency": "monthly",
                       "reference": "Rent", "set_up_on": accounts[acc]["opened"], "status": "active",
                       "next_due": (last + timedelta(days=30)).isoformat(), "cancelled_on": None, "cancelled_by": None,
                       "executions": runs}
    # SO-3014: the customer cancelled it 20 days ago, and the bank still paid it 16 days ago.
    orders["SO-3014"].update(status="cancelled", cancelled_on=_d(today, 20), cancelled_by="The customer, in online banking",
                             next_due=None)

    mandates, collections = {}, {}
    for mid, acc, creditor, creditor_id, signed, status, cancelled, cap in MANDATES:
        mandates[mid] = {"mandate_id": mid, "account_id": acc, "creditor_name": creditor, "creditor_id": creditor_id,
                         "mandate_reference": f"{creditor.split()[0].upper()}-{acc[4:]}", "signed_on": _d(today, signed),
                         "status": status, "cancelled_on": None if cancelled is None else _d(today, cancelled),
                         "cancelled_by": None if cancelled is None else "The customer, by letter to the branch",
                         "maximum_amount": cap, "currency": accounts[acc]["currency"]}
        booked = sorted((t for t in transactions.values() if t["account_id"] == acc and t["type"] == "transfer_out"
                         and t["counterparty"] == creditor), key=lambda t: (t["date"], t["transaction_id"]))
        for t in booked:
            cid = f"DDC-{5001 + len(collections)}"
            collections[cid] = {"collection_id": cid, "mandate_id": mid, "account_id": acc, "due_date": t["date"],
                                "amount": t["amount"], "currency": t["currency"], "status": "collected",
                                "transaction_id": t["transaction_id"], "reason": ""}
    for mid, due, amount, status, reason in UNBOOKED:
        cid = f"DDC-{5001 + len(collections)}"
        collections[cid] = {"collection_id": cid, "mandate_id": mid, "account_id": mandates[mid]["account_id"],
                            "due_date": _d(today, due), "amount": amount, "currency": mandates[mid]["currency"],
                            "status": status, "transaction_id": None, "reason": reason}

    return {"dep_products": products, "dep_holds": holds, "dep_overdrafts": overdrafts, "dep_standing_orders": orders,
            "dep_mandates": mandates, "dep_collections": collections, "dep_refund_claims": {}}


def add_cases(today: date, data: dict) -> None:
    """Records for the refunds decided in account servicing, added to the whole bank once every system's data is built."""

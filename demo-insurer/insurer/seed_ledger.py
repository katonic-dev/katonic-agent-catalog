"""Seed data, general ledger: the accounts, and one journal entry for each movement of cash in billing and in claims.

The ledger is posted from the other systems, and here it is posted almost right: four entries differ from their sources,
each for a case of SCENARIOS.md. Every record is simulated.
"""

from __future__ import annotations

from .company import C

from datetime import date

from .seed_policy import d_ago

ACCOUNTS = [
    ("1000", "Cash at bank", "asset", "debit"),
    ("2100", "Policyholder payments control", "liability", "credit"),
    ("2900", "Suspense: receipts not yet identified", "liability", "credit"),
    ("5000", "Claims paid, indemnity", "expense", "debit"),
    ("5100", "Claims paid, expense", "expense", "debit"),
]
CLAIM_ACCOUNT = {"indemnity": "5000", "expense": "5100"}


def build_ledger(today: date, payments: dict, claim_money: dict) -> dict:
    entries, moves = {}, []

    def post(on: str, text: str, source: str | None, kind: str, debit: str, credit: str, amount: float) -> None:
        moves.append((on, text, source, kind, debit, credit, amount))

    for p in sorted(payments.values(), key=lambda p: (p["received_date"], p["payment_id"])):
        post(p["received_date"], f"Premium payment {p['payment_id']} received.", p["payment_id"], "premium_receipt", "1000", "2100", p["amount"])
        if p["payment_id"] == "PAY-9105-02":   # posted twice by the posting run
            post(p["received_date"], f"Premium payment {p['payment_id']} received.", p["payment_id"], "premium_receipt", "1000", "2100", p["amount"])
        if p["status"] == "returned" and p["payment_id"] != "PAY-9108-04":   # the return of PAY-9108-04 was never posted
            post(p["returned_on"], f"Premium payment {p['payment_id']} returned by the bank.", p["payment_id"], "premium_return", "2100", "1000", p["amount"])
    for ledger in sorted(claim_money.values(), key=lambda m: m["claim_id"]):
        for cp in ledger["payments"].values():
            post(cp["issued_on"], f"Claim payment {cp['payment_id']} on {ledger['claim_id']} issued.", cp["payment_id"], "claim_payment",
                 CLAIM_ACCOUNT[cp["cost_type"]], "1000", cp["amount"])
            if cp["status"] in ("voided", "stopped") and cp["payment_id"] != "CP-4014-1":   # the void of CP-4014-1 was never posted
                post(cp["ended_on"], f"Claim payment {cp['payment_id']} {cp['status']}.", cp["payment_id"], "claim_payment_reversal",
                     "1000", CLAIM_ACCOUNT[cp["cost_type"]], cp["amount"])
    # Money in the bank that nobody has matched to a billing account.
    post(d_ago(today, 8), "Bank receipt, reference SANDERCOCK, no policy or account number. Not matched to a billing account.", None, "unidentified_receipt", "1000", "2900", 412.0)
    # The journal is numbered in the order of the posting dates. Movements of one day keep the order they were gathered
    # in: premium receipts, then claim payments, then the receipt nobody has matched.
    for on, text, source, kind, debit, credit, amount in sorted(moves, key=lambda m: m[0]):
        entry_id = f"GL-{30001 + len(entries)}"
        entries[entry_id] = {"entry_id": entry_id, "posted_on": on, "text": text, "source": source, "kind": kind,
                             "lines": [{"account": debit, "debit": amount, "credit": 0.0},
                                       {"account": credit, "debit": 0.0, "credit": amount}],
                             "posted_by": {"role": "posting run"}, "currency": C.currency}
    accounts = {f"ACC-{n}": {"account": n, "name": name, "type": kind, "normal_balance": side} for n, name, kind, side in ACCOUNTS}
    return {"gl_accounts": accounts, "gl_entries": entries,
            "gl_reconciliations": {"REC-3900": {"reconciliation_id": "REC-3900", "what": "Draft notes on the reconciliation of the ledger with billing and claims.", "note_drafts": []}}}

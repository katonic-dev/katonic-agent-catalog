"""Receivables, part 2: the dunning letters DUN- with their stages and states, and the collections rules DN-1 to DN-9.

Cases (finance/spec/03-receivables-and-planning.md, agent 2): DUN-9201 to DUN-9208. Plain: DUN-9211 to DUN-9214. Letters
sent through send_dunning_letter take DUN-9240 upward. Every letter here was sent by the credit controller, EMP-3012. No
collections list is stored: each list is worked out from the records.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

STAGES = ("first reminder", "second reminder", "final notice")
FEES = {"first reminder": 0.00, "second reminder": 25.00, "final notice": 50.00}
PAY_DAYS = {"first reminder": 14, "second reminder": 14, "final notice": 7}

# letter, customer, stage, days ago, invoices named, state
LETTERS = [
    ("DUN-9201", "CUS-602", "first reminder", 40, ["SI-9103"], "unresolved"),
    ("DUN-9202", "CUS-602", "second reminder", 20, ["SI-9103"], "unresolved"),
    ("DUN-9203", "CUS-615", "first reminder", 13, ["SI-9119"], "unresolved"),
    ("DUN-9204", "CUS-620", "final notice", 31, ["SI-9120"], "unresolved"),
    ("DUN-9205", "CUS-603", "first reminder", 17, ["SI-9107"], "unresolved"),
    ("DUN-9206", "CUS-616", "first reminder", 18, ["SI-9122"], "unresolved"),
    ("DUN-9207", "CUS-617", "first reminder", 52, ["SI-9124"], "unresolved"),
    ("DUN-9208", "CUS-617", "second reminder", 31, ["SI-9124"], "unresolved"),
    ("DUN-9211", "CUS-620", "first reminder", 70, ["SI-9120"], "unresolved"),
    ("DUN-9212", "CUS-620", "second reminder", 52, ["SI-9120"], "unresolved"),
    ("DUN-9213", "CUS-608", "first reminder", 120, ["H-608-12"], "resolved"),
    ("DUN-9214", "CUS-614", "first reminder", 95, ["an invoice paid before the SI- records"], "cancelled"),
]


def build_dunning(today: date) -> dict:
    out = {}
    for lid, cust, stage, day, invoices, state in LETTERS:
        out[lid] = {"id": lid, "customer_id": cust, "stage": stage, "invoice_ids": invoices, "sent_on": d_ago(today, day),
                    "sent_by": "EMP-3012", "state": state, "fee": FEES[stage],
                    "pay_by": d_ago(today, day - PAY_DAYS[stage]),
                    "cancelled_by": "EMP-3012" if state == "cancelled" else None,
                    "cancelled_at": at(today, day - 5, "10:15") if state == "cancelled" else None}
    return {"ar_dunning": out, "ar_list_drafts": {}}

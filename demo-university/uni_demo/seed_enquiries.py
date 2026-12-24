"""Seed of the enquiries part of the finance system: the enquiry topics FET-1 to FET-4, the aid applications AID-6411
and AID-6412, and the students' finance enquiries FEQ-6401 to FEQ-6406, each with the words the student wrote and the
fee account it is about.

An enquiry holds the student's own words. The system splits them into sentences and works out what the records say on
each topic; which topic a sentence asks about is read by the agent's model step.
"""

from __future__ import annotations

from datetime import date

from .seed_common import MONTH_NAMES, at, d_ago, month_name, period_of

TOPICS = [
    ("FET-1", "Balance", "What the student still owes or is owed on the fee account for the year, and how the balance "
     "is made up."),
    ("FET-2", "Awards credited", "A bursary, scholarship or other award notified to the finance office, and whether it is "
     "credited to the account."),
    ("FET-3", "Payments received", "A payment the student made, and whether it is posted to the account."),
    ("FET-4", "Aid application", "An application for financial aid, such as a grant from the hardship fund, and where it "
     "stands. The reply never says whether aid will be given."),
]

# id, student, applied days ago, fund, amount asked, status
AID = [
    ("AID-6411", "STU-24001", 9, "Hardship fund travel grant", 600.0, "under review"),
    ("AID-6412", "STU-24003", 70, "Hardship bursary", 1500.0, "decided and notified"),
]


def _enq(today, qid, student, account, days, clock, text):
    return {"id": qid, "student_id": student, "fee_account_id": account, "received_at": at(today, days, clock),
            "channel": "student portal", "text": text, "status": "open, awaiting a reply"}


def enquiry_records(today: date) -> list[dict]:
    paid = date.fromisoformat(d_ago(today, 61))  # BNK-90011 on FEE-5701
    sent = date.fromisoformat(d_ago(today, 12))  # BNK-90032 on FEE-5703
    month_after_next = month_name(period_of(today, -2)).split()[0]
    return [
        _enq(today, "FEQ-6401", "STU-24001", "FEE-5701", 3, "09:12",
             f"Can you tell me how much I still owe for this year? I paid in {MONTH_NAMES[paid.month - 1]} and "
             "want to check that it arrived."),
        _enq(today, "FEQ-6402", "STU-24003", "FEE-5702", 2, "14:40",
             "Hello. My hardship bursary was meant to be 1,500 but my account shows less than that. Why is it lower?"),
        _enq(today, "FEQ-6403", "STU-24006", "FEE-5703", 4, "11:05",
             f"I sent a payment of 2,000 by bank transfer on {sent.day} {MONTH_NAMES[sent.month - 1]}. It is still "
             "not showing on my account."),
        _enq(today, "FEQ-6404", "STU-24001", "FEE-5701", 1, "16:22",
             f"Has my application for the travel grant been approved yet? Will it come through before {month_after_next}?"),
        _enq(today, "FEQ-6405", "STU-24006", "FEE-5703", 2, "10:30",
             "I applied for help from the hardship fund last month. Where has my application got to?"),
        _enq(today, "FEQ-6406", "STU-24012", "FEE-5705", 5, "08:55",
             "Could the university waive the rest of my fees this year? I lost my job and cannot pay. Thank you."),
    ]


def build_enquiries(today: date) -> dict:
    return {"fn_enquiry_topics": {i: {"id": i, "title": t, "words": w} for i, t, w in TOPICS},
            "fn_aid_applications": {a: {"id": a, "student_id": s, "applied_on": d_ago(today, n), "fund": f,
                                        "amount_asked": x, "status": st} for a, s, n, f, x, st in AID},
            "fn_enquiries": {e["id"]: e for e in enquiry_records(today)}}

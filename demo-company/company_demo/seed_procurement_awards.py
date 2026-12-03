"""Procurement, part 9: the tender evaluations TEV-9201 to TEV-9204 of Contract Award Recommendation, with each
bidder's scores, bid total and due-diligence checks and any interest an evaluator declared, and the rules AW-1 to AW-7.
"""

from __future__ import annotations

from datetime import date

from .seed_procurement_receipts import on

RULES = [
    ("AW-1", "A bidder's weighted score is each criterion's score times its weight, divided by 100, added up and rounded to "
             "two decimals."),
    ("AW-2", "The bidders are ranked by weighted score, highest first. A tie to two decimals goes to the lower bid total."),
    ("AW-3", "A bidder is recommended only when every due-diligence check is passed. The recommendation is the "
             "highest-ranked bidder that passed every check."),
    ("AW-4", "A bidder with a check failed is not recommended; the row names the check and its result."),
    ("AW-5", "A check still pending cannot be told. While a bidder ranked above the recommendation has a check pending, no "
             "bidder can be recommended."),
    ("AW-6", "An evaluator who declared an interest in a bidder and scored the tender is a control point in a row of its "
             "own; the row names the records only."),
    ("AW-7", "The award paper goes to the approver whose limit for purchase orders in the approval matrix is the lowest "
             "that covers the contract's value."),
]


CRITERIA = [{"criterion": "price", "weight": 50}, {"criterion": "quality", "weight": 30},
            {"criterion": "delivery", "weight": 20}]
CHECKS = ("financial standing", "insurance and certificates", "references", "screening")


def checks(*results):
    """The four due-diligence checks with their results, in the order of CHECKS. A result is (passed|failed|pending, words)."""
    return [{"check": name, "result": r, "detail": words} for name, (r, words) in zip(CHECKS, results)]


PASS = ("passed", "met")
# id, title, category, category manager, contract value, evaluated on, evaluators, interests declared,
# bidders: (vendor, bid total, price, quality, delivery, due diligence)
EVALUATIONS = [
    ("TEV-9201", "Corrugated cartons for Ferry Row, two years", "cartons", "EMP-3300", 120000.00, "2026-11-26",
     ["EMP-3300", "EMP-3021", "EMP-3034"], [],
     [("VEN-507", 112600.00, 90, 80, 85, checks(("passed", "credit score 60, the minimum is 60"), PASS, PASS, ("passed", "no match"))),
      ("VEN-564", 118400.00, 80, 85, 90, checks(PASS, PASS, PASS, ("passed", "no match"))),
      ("VEN-565", 116900.00, 84, 85, 80, checks(PASS, PASS, PASS, ("passed", "no match")))]),
    ("TEV-9202", "Protective clothing for the three entities, two years", "protective clothing", "EMP-3301", 60000.00,
     "2026-11-25", ["EMP-3301", "EMP-3302"], [],
     [("VEN-567", 51800.00, 92, 85, 85, checks(("failed", "the last filed accounts show net liabilities of USD 84,000.00"),
                                                PASS, PASS, ("passed", "no match"))),
      ("VEN-510", 55200.00, 86, 88, 80, checks(PASS, PASS, PASS, ("passed", "no match"))),
      ("VEN-568", 57900.00, 80, 82, 75, checks(PASS, PASS, PASS, ("passed", "no match")))]),
    ("TEV-9203", "Forged brackets and blanks, two years", "forged brackets and blanks", "EMP-3300", 200000.00, "2026-11-27",
     ["EMP-3300", "EMP-3302", "EMP-3024"], [{"evaluator_id": "EMP-3302", "vendor_id": "VEN-569", "declared_on": "2026-11-02",
                                             "interest": "a close relative is a director of the bidder"}],
     [("VEN-569", 187500.00, 88, 84, 90, checks(PASS, PASS, PASS, ("passed", "no match"))),
      ("VEN-512", 192000.00, 85, 86, 85, checks(PASS, PASS, PASS, ("passed", "no match"))),
      ("VEN-570", 199000.00, 78, 80, 80, checks(PASS, PASS, PASS, ("passed", "no match")))]),
    ("TEV-9204", "Forklift hire for Ferry Row, three years", "forklift hire", "EMP-3301", 90000.00, "2026-11-28",
     ["EMP-3301", "EMP-3034"], [],
     [("VEN-562", 84000.00, 90, 82, 88, checks(PASS, PASS, ("pending", "two of three references not yet returned"),
                                                ("passed", "no match"))),
      ("VEN-518", 88500.00, 84, 85, 85, checks(PASS, PASS, PASS, ("passed", "no match")))]),
]


def evaluations(today: date) -> dict:
    out = {}
    for eid, title, cat, cm, value, day, evaluators, interests, bidders in EVALUATIONS:
        out[eid] = {"id": eid, "title": title, "category": cat, "category_manager_id": cm, "contract_value": value,
                    "evaluated_on": on(today, day), "criteria": [dict(c) for c in CRITERIA], "evaluators": list(evaluators),
                    "interests_declared": [{**x, "declared_on": on(today, x["declared_on"])} for x in interests],
                    "bidders": [{"vendor_id": v, "bid_total": total,
                                 "scores": {"price": p, "quality": q, "delivery": dl}, "due_diligence": dd}
                                for v, total, p, q, dl, dd in bidders],
                    "paper_drafts": []}
    return out


def build_awards(today: date) -> dict:
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in RULES},
            "pc_tender_evaluations": evaluations(today)}


def counts(d: dict) -> dict:
    return {"tender evaluations held": len(d.get("pc_tender_evaluations", {}))}

"""Procurement, part 5: the tenders TND-9101 to TND-9105 of Tender Clarification Log, open for clarification, with
their documents section by section (TDS-) and the bidders' questions (TCQ-), and the rules TC-1 to TC-6.
"""

from __future__ import annotations

from datetime import date

from .seed_procurement_receipts import on

RULES = [
    ("TC-1", "A bidder's question is answered when it is received by the clarification deadline. A question received "
             "exactly at the deadline is in time. A question received after it is late: it is listed and not answered, "
             "and the category manager decides whether to answer it."),
    ("TC-2", "A question from a supplier not invited to the tender is not answered. It is a control point in a row of its "
             "own; the row names the records only."),
    ("TC-3", "An answer is drawn from the tender documents as issued, sentence by sentence. A question the documents do "
             "not answer goes to the category manager."),
    ("TC-4", "Every answer goes to every bidder invited, without the name of the bidder who asked."),
    ("TC-5", "A question with no time of receipt recorded cannot be told in time or late."),
    ("TC-6", "The log groups the questions answered by the same section of the documents under its title, in the order "
             "of the sections."),
]


def tender_sections(tid: str, what: str, site: str, yearly: str, delivery_days: int) -> list:
    texts = [
        ("Scope", f"The contract covers {what} for {site}. Deliveries are made to the sites named in this section only."),
        ("Quantities", f"The expected yearly quantity is {yearly}. The quantities are estimates and no quantity is "
                       "guaranteed."),
        ("Delivery", f"Each order is delivered within {delivery_days} working days of the order date. Deliveries are made "
                     "between 07:00 and 15:00 on working days."),
        ("Price and payment", "Prices are fixed for the first 12 months of the contract. Payment is made 30 calendar days "
                              "after a correct invoice."),
        ("Submission", "Bids are submitted through the tender portal by the closing time. A bid received after the closing "
                       "time is not evaluated."),
        ("Evaluation", "Bids are scored on price at 50%, quality at 30% and delivery at 20%. The contract is awarded to the "
                       "highest weighted score among the bidders that pass due diligence."),
    ]
    return [{"id": f"TDS-{tid[4:]}-{n}", "number": n, "title": title, "text": text}
            for n, (title, text) in enumerate(texts, start=1)]


# id, title, category, category manager, issued, clarification deadline, closes, invited, (what, site, yearly, days)
TENDERS = [
    ("TND-9101", "Corrugated cartons and pallet wrap, two years", "cartons", "EMP-3300", "2026-11-02", "2026-11-20T12:00",
     "2026-12-04T12:00", ["VEN-507", "VEN-564", "VEN-565", "VEN-566"],
     ("corrugated cartons in three sizes and pallet wrap", "the Ferry Row warehouse",
      "60,000 cartons and 2,400 rolls of pallet wrap", 5)),
    ("TND-9102", "Protective clothing for the three entities, two years", "protective clothing", "EMP-3301", "2026-11-03",
     "2026-11-23T12:00", "2026-12-07T12:00", ["VEN-510", "VEN-567", "VEN-568"],
     ("gloves, safety boots and high-visibility jackets", "Northgate, Ferry Row and Port Ilvane",
      "4,000 pairs of gloves, 600 pairs of safety boots and 900 jackets", 3)),
    ("TND-9103", "Forged brackets and blanks, two years", "forged brackets and blanks", "EMP-3300", "2026-11-04",
     "2026-11-24T12:00", "2026-12-08T12:00", ["VEN-512", "VEN-569", "VEN-570"],
     ("forged brackets and forged blanks to drawing", "the Northgate press shop", "24,000 brackets and 9,000 blanks", 10)),
    ("TND-9104", "Forklift hire for Ferry Row, three years", "forklift hire", "EMP-3301", "2026-11-05", "2026-11-25T12:00",
     "2026-12-09T12:00", ["VEN-518", "VEN-562"],
     ("counterbalance forklifts on weekly hire with servicing", "the Ferry Row warehouse",
      "520 truck-weeks of hire", 2)),
    ("TND-9105", "Steel bar and sheet, two years", "steel bar and sheet", "EMP-3300", "2026-11-06", "2026-11-26T12:00",
     "2026-12-10T12:00", ["VEN-501", "VEN-560", "VEN-561"],
     ("bright mild steel bar and cold-rolled steel sheet", "the Northgate press shop",
      "480 tonnes of bar and 300 tonnes of sheet", 10)),
]

# question id, tender, bidder, received (None: not recorded), the bidder's words
QUESTIONS = [
    ("TCQ-9101-1", "TND-9101", "VEN-564", "2026-11-12T09:40",
     "Is the yearly quantity of 60,000 cartons guaranteed, or is it only an estimate?"),
    ("TCQ-9101-2", "TND-9101", "VEN-565", "2026-11-16T14:05",
     "Can we deliver at the weekend if the warehouse is open?"),
    ("TCQ-9101-3", "TND-9101", "VEN-566", "2026-11-20T12:00",
     "How long after the invoice will Tarnwell pay us?"),
    ("TCQ-9101-4", "TND-9101", "VEN-507", "2026-11-18T10:30",
     "Are prices to be held for the full two years or for part of the contract only?"),
    ("TCQ-9102-1", "TND-9102", "VEN-567", "2026-11-10T11:15",
     "Within how many working days must an order be delivered?"),
    ("TCQ-9102-2", "TND-9102", "VEN-568", "2026-11-17T16:40",
     "Will you accept samples of our gloves for trial before the award, and how many would you need?"),
    ("TCQ-9102-3", "TND-9102", "VEN-510", "2026-11-20T08:55",
     "What happens to a bid that arrives after the closing time?"),
    ("TCQ-9103-1", "TND-9103", "VEN-569", "2026-11-13T13:20",
     "Is the quantity of 24,000 brackets a firm commitment?"),
    ("TCQ-9103-2", "TND-9103", "VEN-570", "2026-11-24T12:01",
     "Could the price be reviewed after six months if steel costs rise?"),
    ("TCQ-9103-3", "TND-9103", "VEN-512", "2026-11-19T15:45",
     "How are the bids scored?"),
    ("TCQ-9104-1", "TND-9104", "VEN-518", "2026-11-14T10:10",
     "How quickly must a truck be on site after the order?"),
    ("TCQ-9104-2", "TND-9104", "VEN-563", "2026-11-18T09:05",
     "We were not sent the documents directly. May we still bid, and when is the closing time?"),
    ("TCQ-9105-1", "TND-9105", "VEN-560", "2026-11-11T11:00",
     "When is payment made after an invoice?"),
    ("TCQ-9105-2", "TND-9105", "VEN-561", None,
     "Is the 480 tonnes of bar a guaranteed quantity?"),
]


def tenders(today: date) -> tuple[dict, dict]:
    tend, ques = {}, {}
    for tid, title, cat, cm, issued, deadline, closes, invited, (what, site, yearly, days) in TENDERS:
        tend[tid] = {"id": tid, "title": title, "category": cat, "category_manager_id": cm, "issued_on": on(today, issued),
                     "clarification_deadline": on(today, deadline), "closes_at": on(today, closes),
                     "bidders_invited": list(invited), "state": "open for clarification",
                     "documents": tender_sections(tid, what, site, yearly, days), "log_drafts": []}
    for qid, tid, vendor, received, text in QUESTIONS:
        ques[qid] = {"id": qid, "tender_id": tid, "vendor_id": vendor, "received_at": on(today, received), "text": text,
                     "how_received": "by post, the date of receipt not recorded" if received is None else "the tender portal"}
    return tend, ques


def rule_key(rid: str) -> str:
    """The key of a rule in pc_rules. The people system already keys its own TC-1 to TC-4 (HR training), and an id is
    held in one record set only, so the tender rules are keyed PC-TC-1 to PC-TC-6; each keeps its id TC-n."""
    return f"PC-{rid}"


def build_tenders(today: date) -> dict:
    tend, ques = tenders(today)
    return {"pc_rules": {rule_key(rid): {"id": rid, "text": text} for rid, text in RULES}, "pc_tenders": tend,
            "pc_tender_questions": ques}


def counts(d: dict) -> dict:
    return {"tenders open for clarification": len(d.get("pc_tenders", {})),
            "bidders' questions held": len(d.get("pc_tender_questions", {}))}

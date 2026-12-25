"""Seed data, who may decide what: the register of staff who decide, and the rules MTB-AUTH-01 to MTB-AUTH-10.

The rules are the bank's own and simulated, and so is every person. Each limit of a rule is one row: the case it is for,
the most it covers (None for no limit), the role that decides and the other roles that may. Rows of one case go from the
lowest limit up, and the last has no limit, so every amount finds a row.
"""

from __future__ import annotations

# staff_id, name, role, team
STAFF = [
    ("STF-101", "Idony Fairweather-Croll", "Servicing officer", "Account servicing"),
    ("STF-102", "Caspian Thurlbeck", "Servicing officer", "Account servicing"),
    ("STF-103", "Rowena Maddock-Pyle", "Servicing team lead", "Account servicing"),
    ("STF-104", "Auberon Leitch-Varley", "Head of Retail Banking", "Retail banking"),
    ("STF-105", "Hesper Quarmby", "Collections team lead", "Collections"),
    ("STF-106", "Corisande Halloway", "Business lending manager", "Business lending"),
    ("STF-107", "Linnet Osgathorpe", "Lending officer", "Retail lending"),
    ("STF-108", "Barnaby Trewhitt", "Lending officer", "Retail lending"),
    ("STF-109", "Evadne Colquhoun-Rees", "Credit Committee chair", "Credit Committee"),
    ("STF-110", "Jocasta Wenlock-Dane", "Payments operator", "Payments operations"),
    ("STF-111", "Tarquin Oldershaw", "Payments operator", "Payments operations"),
    ("STF-112", "Mirabel Stoddart-Finney", "Payments team lead", "Payments operations"),
    ("STF-113", "Leopold Haverstock", "Reconciliation Team lead", "Reconciliation"),
    ("STF-114", "M. Okonjo-Vale", "Monitoring analyst", "Financial crime"),
    ("STF-115", "R. Teague", "Monitoring analyst", "Financial crime"),
    ("STF-116", "Clemency Arkwright-Moss", "Head of Financial Crime", "Financial crime"),
    ("STF-117", "Thaddeus Grindleford", "Head of Compliance", "Compliance"),
    ("STF-118", "Ottoline Firbank", "Disputes officer", "Card disputes"),
    ("STF-119", "Quentin Larkrise", "Disputes officer", "Card disputes"),
    ("STF-120", "Verity Stallbrook", "Disputes team lead", "Card disputes"),
    ("STF-121", "Fenella Croxdale", "Head of Procurement", "Procurement"),
    ("STF-122", "Montague Selwyn-Thorpe", "Risk Committee chair", "Risk Committee"),
    ("STF-123", "S. Pellworth", "Complaints team lead", "Complaints"),
]


def _row(what: str, role: str, up_to: float | None = None, case: str = "", also: tuple = ()) -> dict:
    return {"case": case, "what": what, "up_to": up_to, "role": role, "also": list(also)}


# rule_id, subject, text, limits
AUTHORITIES = [
    ("MTB-AUTH-01", "refunds",
     "A refund to a customer's account is decided by a servicing officer up to USD 50.00, by the Servicing team lead up to USD 2,000.00, "
     "and by the Head of Retail Banking above that. An amount in another currency counts by its figure.",
     [_row("A refund", "Servicing officer", 50.00, also=("Servicing team lead", "Head of Retail Banking")),
      _row("A refund", "Servicing team lead", 2000.00, also=("Head of Retail Banking",)),
      _row("A refund", "Head of Retail Banking")]),
    ("MTB-AUTH-02", "loan_arrangements",
     "An arrangement on a loan, and a correction of the arrears on record, is decided by the Collections team lead for a loan to a person "
     "(personal, car and home loans) and by the Business lending manager for a loan to a company.",
     [_row("An arrangement or a correction on a loan to a person", "Collections team lead", case="person"),
      _row("An arrangement or a correction on a loan to a company", "Business lending manager", case="company")]),
    ("MTB-AUTH-03", "charge_claims",
     "A charge claimed back from another bank is approved by a payments operator up to USD 40.00 and by the Payments team lead above that.",
     [_row("A charge claim", "Payments operator", 40.00, also=("Payments team lead",)), _row("A charge claim", "Payments team lead")]),
    ("MTB-AUTH-04", "referred_breaks",
     "A reconciliation break referred to a person under RECON-RULE-003 or RECON-RULE-005 is decided by the Reconciliation Team lead only.",
     [_row("A referred break", "Reconciliation Team lead")]),
    ("MTB-AUTH-05", "credit",
     "A loan application is decided by a lending officer up to USD 25,000.00 for a personal loan and by the Business lending manager up to "
     "USD 100,000.00 for a loan to a company. The Credit Committee decides above these, and decides any approval outside a ratio of the "
     "credit policy, whatever the amount. Its chair records its decision.",
     [_row("A personal loan", "Lending officer", 25000.00, "personal_loan", ("Credit Committee chair",)),
      _row("A personal loan", "Credit Committee chair", None, "personal_loan"),
      _row("A loan to a company", "Business lending manager", 100000.00, "business_loan_small", ("Credit Committee chair",)),
      _row("A loan to a company", "Credit Committee chair", None, "business_loan_small"),
      _row("An approval outside a ratio", "Credit Committee chair", None, "outside_a_ratio")]),
    ("MTB-AUTH-06", "suppliers",
     "A supplier is approved as MTB-STD-041, clauses 7.4 and 7.5, says: tier 1 by the Risk Committee, tier 2 by the Head of Procurement, and "
     "a requirement that is not met only as an exception of the Risk Committee. The committee's chair records its decision.",
     [_row("A tier 1 supplier", "Risk Committee chair", case="tier_1"), _row("A tier 2 supplier", "Head of Procurement", case="tier_2"),
      _row("An exception to a requirement", "Risk Committee chair", case="exception")]),
    ("MTB-AUTH-07", "monitoring_alerts",
     "A transaction monitoring alert is closed without a case by a monitoring analyst when its priority is low or medium, and by the Head of "
     "Financial Crime when it is high.",
     [_row("Closing a low priority alert without a case", "Monitoring analyst", case="low", also=("Head of Financial Crime",)),
      _row("Closing a medium priority alert without a case", "Monitoring analyst", case="medium", also=("Head of Financial Crime",)),
      _row("Closing a high priority alert without a case", "Head of Financial Crime", case="high")]),
    ("MTB-AUTH-08", "watchlist_matches",
     "A strong watchlist match on an applicant or a customer is decided by the Head of Compliance only.",
     [_row("A strong watchlist match", "Head of Compliance")]),
    ("MTB-AUTH-09", "cardholder_credits",
     "A credit to a cardholder for a chargeback is approved by a disputes officer up to USD 50.00 and by the Disputes team lead above that. "
     "An amount in another currency counts by its figure.",
     [_row("A cardholder credit", "Disputes officer", 50.00, also=("Disputes team lead",)), _row("A cardholder credit", "Disputes team lead")]),
    ("MTB-AUTH-10", "own_drafts",
     "The person who decides is not the person who wrote the draft, whatever the role.", []),
]


def build_authority() -> dict:
    return {
        "bank_staff": {sid: {"staff_id": sid, "name": name, "role": role, "team": team} for sid, name, role, team in STAFF},
        "bank_authorities": {rid: {"rule_id": rid, "subject": subject, "text": text, "currency": "USD", "limits": [dict(r) for r in limits]}
                             for rid, subject, text, limits in AUTHORITIES},
    }

"""Seed of who decides: the rules AU-1 to AU-17 and the staff who hold a role the register of practitioners does not.

Every change made in the name of a member of staff is made by a person whose role the rule of that change names. The
consultants, the ward managers, the referral coordinator and the safeguarding lead are read from the register of
practitioners by their PRC ids. The people below hold the other roles and have STF ids. They are not practitioners, so the
register of practitioners does not list them.
"""

from __future__ import annotations

from .seed_common import usd

BILLING_OFFICER_LIMIT = 300.0  # the most the billing officer accepts for one claim, that amount included

AUTHORITIES = [
    # id, name, role, the most the person accepts for one claim, the same in words
    ("STF-9901", "Casper Winlow", "authorisation officer", None, None),
    ("STF-9902", "Amos Trevick", "billing officer", BILLING_OFFICER_LIMIT,
     f"accepts an adjustment of up to {usd(BILLING_OFFICER_LIMIT)} for a claim, that amount included"),
    ("STF-9903", "Greta Paxford", "revenue manager", None, "accepts an adjustment of any amount"),
    ("STF-9904", "Ilka Warren", "billing team leader", None, None),
    ("STF-9905", "Petra Lindholm", "patient safety manager", None, None),
    ("STF-9906", "Soren Valcke", "chair of the credentials committee", None, None),
    ("STF-9907", "Beatrix Nolan", "complaints manager", None, None),
    ("STF-9908", "Orla Benwick", "staffing manager", None, None),
]

DECISION_RULES = [
    # id, title, the roles the decision belongs to (none for a rule on every decision), text
    ("AU-1", "Who decides", [], "A decision names the person who makes it by id. That person holds the role the decision "
     "belongs to."),
    ("AU-2", "Once", [], "A decision is made once. A second one on the same record is refused, not written over."),
    ("AU-3", "The check on the day", [], "A decision that rests on a check reads the check again on the day it is made."),
    ("AU-4", "Authorisation requests", ["authorisation officer"], "An authorisation request goes to the payer only when the "
     "check says it is ready to send. The authorisation officer sends it."),
    ("AU-5", "Denied claims", ["billing officer", "revenue manager"], "A denied claim takes the step its rules give, on or "
     f"before the last filing date. The billing officer accepts an adjustment of up to {usd(BILLING_OFFICER_LIMIT)} for a "
     "claim, that amount included. The revenue manager accepts more."),
    ("AU-6", "Privileges", ["chair of the credentials committee"], "A privilege is granted only with every requirement met, to "
     "a last day no more than 3 years after the decision. The chair of the credentials committee records the decision."),
    ("AU-7", "First appointments", ["referral coordinator"], "The referral coordinator books a first appointment on or after "
     "the day of booking and, for a two week referral, on or before the last day to book."),
    ("AU-8", "Referrals", ["consultant"], "A consultant of the service grades and accepts a referral, or returns it to the "
     "referrer. Where its statements of urgency differ, the consultant writes the reason for the grading."),
    ("AU-9", "Harm level of record", ["patient safety manager"], "The patient safety manager sets the level of record once "
     "both levels are recorded. From then on the clocks follow the level of record."),
    ("AU-10", "Candour conversations", ["consultant", "ward manager"], "A candour conversation is recorded by a consultant or "
     "a ward manager, on a day from the day detected to the day of recording. One held after the last date says why."),
    ("AU-11", "Board reports", ["patient safety manager"], "The patient safety manager sends the Board report, once. One sent "
     "after its last date says why."),
    ("AU-12", "Discharge", ["consultant"], "The consultant responsible approves a discharge, with every criterion met or not "
     "needed. Where a later record may disagree, the consultant writes how it was settled."),
    ("AU-13", "Safeguarding plans", ["safeguarding lead"], "The safeguarding lead signs off a safeguarding plan the ward has "
     "drafted."),
    ("AU-14", "Bills", ["billing team leader"], "A bill is corrected only to the amounts the complete claim response gives. "
     "The billing team leader corrects it. The due date is not moved."),
    ("AU-15", "Complaint acknowledgements", ["complaints manager"], "The complaints manager sends an acknowledgement from a "
     "saved draft. It asks for consent where that is missing, and a safety concern is passed on first."),
    ("AU-16", "Waiting list clocks", ["consultant"], "A consultant of the service restarts a clock, from the date of the "
     "missed appointment."),
    ("AU-17", "Unfilled shifts", ["staffing manager"], "The staffing manager covers a shift on a published rota with staff of "
     "its own grade, up to the number short."),
]


def build_authority() -> dict:
    return {
        "rg_authorities": {i: {"id": i, "name": name, "role": role, "accepts_up_to": limit, "limit_in_words": words}
                           for i, name, role, limit, words in AUTHORITIES},
        "rg_decision_rules": {i: {"id": i, "title": title, "text": text, "decided_by": list(roles)}
                              for i, title, roles, text in DECISION_RULES},
    }


def person_of(d: dict, person_id: str | None) -> dict | None:
    """The member of staff with this id: a practitioner of the register (PRC) or a holder of another role (STF)."""
    key = str(person_id or "").strip().upper()
    return d.get("rg_authorities", {}).get(key) or d.get("rg_practitioners", {}).get(key)


def holders_of(d: dict, role: str) -> list[dict]:
    """Everyone who holds a role, in the order the register holds them."""
    return [x for part in ("rg_authorities", "rg_practitioners") for x in d.get(part, {}).values() if x.get("role") == role]

"""Seed of the theatre lists, part of the inpatient system: the theatre readiness rules TR-1 to TR-4 and the theatre lists
THL-4101 to THL-4105, each a session of one theatre on the day after the organisation date, with its cases in order and
the records behind each rule: the consent form, the pre-assessment, the equipment the case lists and the theatre store's
confirmations.

Every patient is one of the register's. A date is counted from the organisation date, so the same organisation date
gives the same lists.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ahead, long_date

PRE_ASSESSMENT_DAYS = 84
THEATRE_MANAGER = "the theatre manager"

THEATRE_RULES = [
    ("TR-1", "Consent", "A consent form for the procedure on the list is held, signed by the patient, or by the person the "
     "record names where the patient cannot give consent, before the day of the list. A form that is printed and not signed "
     "does not meet the rule."),
    ("TR-2", "Pre-assessment", "A pre-assessment with the outcome fit for the procedure is held, done no more than 84 days "
     "before the day of the list. A pre-assessment exactly 84 days before the day of the list meets the rule."),
    ("TR-3", "Equipment", "Every item of equipment the case lists is confirmed by the theatre store for the day of the list. "
     "A case that needs no equipment says so. Where the case does not say what equipment it needs, the rule cannot be "
     "checked and the case cannot be told ready."),
    ("TR-4", "A case ready", "A case is ready when TR-1, TR-2 and TR-3 are met. The theatre manager decides whether a case "
     "that is not ready stays on the list; this check moves, cancels and books nothing."),
]


def _consent(today, days, signed_by="the patient", status="signed") -> dict:
    return {"status": status, "signed_by": signed_by if status == "signed" else None, "at": at(today, days, "11:00")}


def _pre(today, days, outcome="fit for the procedure", by="PRC-249") -> dict:
    return {"outcome": outcome, "at": at(today, days, "10:00"), "by": by}


def _case(order, patient, procedure, consent, pre, equipment, confirmed=(), *, stated=True, store_note=None) -> dict:
    return {"order": order, "patient_id": patient, "procedure": procedure, "consent": consent, "pre_assessment": pre,
            "equipment_stated": stated, "equipment": list(equipment), "store_confirmations": list(confirmed),
            "store_note": store_note}


def _confirmed(today, item, days=3, clock="15:00") -> dict:
    return {"item": item, "confirmed_at": at(today, days, clock)}


def theatre_list_records(today: date) -> list[dict]:
    day = d_ahead(today, 1)

    def tl(lid, theatre, session, surgeon, cases):
        return {"id": lid, "list_date": day, "theatre": theatre, "session": session, "lead_surgeon_id": surgeon,
                "cases": cases}

    # A pre-assessment n days before the day of the list is (n - 1) days before the organisation date.
    def before_list(n):
        return n - 1

    return [
        tl("THL-4101", "Theatre 1", "morning", "PRC-201", [
            _case(1, "PAT-1107", "a knee arthroscopy", _consent(today, 10), _pre(today, before_list(84)),
                  ["arthroscopy stack"], [_confirmed(today, "arthroscopy stack")]),
            _case(2, "PAT-1109", "a carpal tunnel release", _consent(today, 6), _pre(today, before_list(21)), []),
            _case(3, "PAT-1116", "removal of metalwork from the ankle", _consent(today, 12), _pre(today, before_list(29)),
                  ["small fragment removal set"], [_confirmed(today, "small fragment removal set", 2, "10:30")]),
        ]),
        tl("THL-4102", "Theatre 2", "morning", "PRC-205", [
            _case(1, "PAT-1126", "a hernia repair", _consent(today, 8), _pre(today, before_list(30)),
                  ["mesh pack"], [_confirmed(today, "mesh pack")]),
            _case(2, "PAT-1127", "a gallbladder removal", _consent(today, 4, status="printed, not signed"),
                  _pre(today, before_list(15)), ["laparoscopy stack"], [_confirmed(today, "laparoscopy stack")]),
        ]),
        tl("THL-4103", "Theatre 3", "morning", "PRC-204", [
            _case(1, "PAT-1133", "a breast lump excision", _consent(today, 9), _pre(today, before_list(40)), []),
            _case(2, "PAT-1134", "a skin lesion excision", _consent(today, 7), _pre(today, before_list(85)), []),
        ]),
        tl("THL-4104", "Theatre 4", "afternoon", "PRC-202", [
            _case(1, "PAT-1138", "a hip replacement", _consent(today, 14), _pre(today, before_list(35)),
                  ["hip implant set, size 3", "cement mixing system"],
                  [_confirmed(today, "cement mixing system", 1, "16:00")],
                  store_note={"at": at(today, 1, "16:00"),
                              "says": f"Hip implant set, size 3, is on order; delivery is expected on {long_date(d_ahead(today, 2))}."}),
            _case(2, "PAT-1137", "a bunion correction", _consent(today, 11), _pre(today, before_list(50)),
                  ["small bone power tools"], [_confirmed(today, "small bone power tools")]),
        ]),
        tl("THL-4105", "Theatre 5", "afternoon", "PRC-250", [
            _case(1, "PAT-1128", "a laparoscopic hernia repair", _consent(today, 5), _pre(today, before_list(20)), [],
                  stated=False),
            _case(2, "PAT-1119", "a pilonidal sinus excision", _consent(today, 6), _pre(today, before_list(25)), []),
        ]),
    ]


def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_theatre(today: date) -> dict:
    return {
        "ip_theatre_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in THEATRE_RULES},
        "ip_theatre_lists": _keyed(theatre_list_records(today)),
    }

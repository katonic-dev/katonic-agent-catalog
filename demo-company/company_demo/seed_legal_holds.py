"""Legal, Litigation Hold Check: legal hold notices LHN-5201 to LHN-5205 with each matter's custodian list
(lg_hold_notices), with the rules LH-1 to LH-5. Every record is simulated: no law, regulator, court, registry or person
here is real. Every date is written as it reads for 30 Nov 2026 and built the same number of days from the company date,
so the data moves with the company date."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import DISPUTES, w

LH_RULES = [
    ("LH-1", "A hold notice names its matter, the day it was issued and the records it covers. Every custodian on the "
             "matter's custodian list is sent the notice."),
    ("LH-2", "A custodian on the list who was not sent the notice is not notified."),
    ("LH-3", "A custodian acknowledges the notice within 7 calendar days of the day it was sent. Acknowledged: an "
             "acknowledgement is recorded. Awaiting: none is recorded and 7 days or fewer have passed (exactly 7 days is "
             "awaiting). Not acknowledged: none is recorded and more than 7 days have passed."),
    ("LH-4", "A hold notice whose matter has no custodian list on record: who must be sent the notice cannot be told. Not "
             "recorded."),
    ("LH-5", "The check names the records only and judges no custodian. Disputes counsel decides whom to chase and whether "
             "the hold is complete; nothing is sent."),
]
RULES = LH_RULES


def hold_notices(today: date) -> dict:
    def h(hid, matter, issued, covers, custodians, sent):
        return {"id": hid, "matter_id": matter, "issued_on": w(today, issued), "issued_by": DISPUTES, "covers": covers,
                "custodian_list": custodians,
                "sent": [{"employee_id": e, "sent_on": w(today, s), "acknowledged_on": w(today, a) if a else None}
                         for e, s, a in sent]}

    rows = [
        h("LHN-5201", "MAT-4401", "12 Nov 2026", "records about the hire and return of the plant",
          ["EMP-3033", "EMP-3034", "EMP-3035"],
          [("EMP-3033", "12 Nov 2026", "13 Nov 2026"), ("EMP-3034", "12 Nov 2026", "12 Nov 2026"),
           ("EMP-3035", "12 Nov 2026", "16 Nov 2026")]),
        h("LHN-5202", "MAT-4402", "18 Nov 2026", "records about the Dellow Construction works at Northgate",
          ["EMP-3024", "EMP-3028", "EMP-3030"],
          [("EMP-3024", "18 Nov 2026", "19 Nov 2026"), ("EMP-3030", "18 Nov 2026", "20 Nov 2026")]),
        h("LHN-5203", "MAT-4403", "16 Nov 2026", "records about the Vellacott Engineering installations",
          ["EMP-3046", "EMP-3047", "EMP-3050"],
          [("EMP-3046", "16 Nov 2026", "17 Nov 2026"), ("EMP-3047", "16 Nov 2026", None),
           ("EMP-3050", "16 Nov 2026", "18 Nov 2026")]),
        h("LHN-5204", "MAT-4404", "23 Nov 2026", "records about the Rushmere Haulage deliveries",
          ["EMP-3036", "EMP-3037"],
          [("EMP-3036", "23 Nov 2026", "24 Nov 2026"), ("EMP-3037", "23 Nov 2026", None)]),
        h("LHN-5205", "MAT-4405", "25 Nov 2026", "records about the Quenby Industrial Estates premises", None,
          [("EMP-3054", "25 Nov 2026", "26 Nov 2026"), ("EMP-3055", "25 Nov 2026", None)]),
    ]
    return {x["id"]: x for x in rows}


def build_holds(today: date) -> dict:
    return {"lg_hold_notices": hold_notices(today)}


def counts(d: dict) -> dict:
    return {"hold notices": len(d.get("lg_hold_notices", {}))}

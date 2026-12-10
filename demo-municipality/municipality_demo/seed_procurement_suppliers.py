"""Seed of the procurement system, the suppliers' part: the debarment list (DEB-), the suppliers' compliance documents
(the tax clearance certificate and the public liability insurance, CMP-), the contracts with the authority (CON-) with
their milestones and performance record, and the due diligence rules SD-1 to SD-7. Merged in seed_procurement.

A supplier is a business of the registry; its owner and beneficial owners, with their personal identifiers, are read from
there. Nothing here excludes or clears a supplier.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

REVENUE_OFFICE = "Meridia Revenue Office"

DUE_DILIGENCE_RULES = [
    ("SD-1", "Debarment", "The supplier has no entry on the debarment list active on the day of the check. An entry runs "
                          "from its start date to the end of its end date. An entry whose end date is before the day of the "
                          "check has expired: it is recorded, and does not count."),
    ("SD-2", "Tax clearance", "The supplier holds a tax clearance certificate of the Meridia Revenue Office in date on the "
                              "day of the check. A certificate whose expiry date is the day of the check is in date."),
    ("SD-3", "Insurance", "The supplier holds public liability insurance in date on the day of the check, with cover of at "
                          "least the tender's minimum. Cover equal to the minimum meets it."),
    ("SD-4", "Money owed", "No money owed to the authority by the supplier or its owner is unpaid past its due date. A debt "
                           "due on the day of the check is not past its due date."),
    ("SD-5", "Terminations", "No contract of the supplier with the authority was terminated for the supplier's default in "
                             "the 36 months up to the day of the check (on or after the same date 36 months before)."),
    ("SD-6", "Late milestones", "Fewer than 3 milestones were delivered late across the supplier's contracts with the "
                                "authority in the same 36 months. Exactly 3 does not meet it."),
    ("SD-7", "Declared interests", "No beneficial owner of the supplier is named in a staff interest declaration whose "
                                   "identifier (scheme and id) matches the owner's. A match names the declared staff member "
                                   "and whether they sit on the tender's evaluation committee. A match on name alone, with a "
                                   "different identifier or none, is not a match."),
]


# The name and the number each supplier is registered under at the Meridia Companies Register, as the procurement system
# records them. A former name is not recorded here: a supplier gives it in its own declaration.
REGISTRATIONS = {
    "BUS-2108": ("Northgate Civil Works Ltd", "MC-310874"), "BUS-2154": ("Coldharbour Paving Ltd", "MC-402266"),
    "BUS-2155": ("Brightwater Highways Ltd", "MC-377015"), "BUS-2156": ("Ashcombe Roadworks Ltd", "MC-447120"),
    "BUS-2157": ("Pellmoor Contracting Ltd", "MC-421937"), "BUS-2158": ("Wetherby Drainage Services Ltd", "MC-395548"),
    "BUS-2159": ("Calvara Coatings A/S, Port Ilvane branch", "MC-507712"), "BUS-2160": ("Tidy Quay Cleaning Ltd", "MC-463380"),
    "BUS-2161": ("Saltwind Facilities Ltd", "MC-412094"), "BUS-2162": ("Kestrel Building Services Ltd", "MC-436651"),
    "BUS-2163": ("Rivermouth Painters Ltd", "MC-429803"), "BUS-2164": ("Lumen Kiosk Systems Ltd", "MC-488216"),
    "BUS-2165": ("Shelfwise Library Supplies Ltd", "MC-529871"), "BUS-2166": ("Northlight Self-Service Ltd", "MC-541102"),
    "BUS-2170": ("Quayside Scaffolds Ltd", "MC-502233"),
}

# The day an award is planned on each tender in evaluation, in days after the authority date.
AWARD_PLANNED_IN_DAYS = {"TND-9101": 21, "TND-9102": 28, "TND-9103": 35, "TND-9104": 21, "TND-9105": 30}


def debarment_records(today: date) -> list[dict]:
    def deb(did, supplier, start, end, reason, name, number):
        return {"id": did, "supplier_id": supplier, "start_date": d_ago(today, start), "end_date": d_ago(today, end),
                "reason_recorded": reason, "name_listed": name, "registered_number_listed": number}

    return [
        deb("DEB-91", "BUS-2108", 1370, 640, "sub-contractors left unpaid on a city contract, 2022",
            "Northgate Civil Works Ltd", "MC-310874"),
        deb("DEB-93", "BUS-2156", 150, -214, "a false statement in a tender declaration", "Ashcombe Roadworks Ltd",
            "MC-447120"),
        deb("DEB-95", "BUS-2170", 90, -275, "unsafe scaffolding left standing on a city site", "Quayside Scaffolds Ltd",
            "MC-502233"),
        # Listed under names the registry holds no business by: the list does not link them to a supplier.
        deb("DEB-97", None, 400, -330, "trenches left open and unguarded on a city site", "Pellmoor Groundworks Ltd", None),
        deb("DEB-98", None, 120, -245, "goods supplied that did not meet the contract's safety standard",
            "Shelfwise Library Systems Ltd", "MC-618305"),
    ]


def compliance_records(today: date) -> list[dict]:
    out = []

    def tax(supplier, expires, issued=None):
        out.append({"id": f"CMP-{supplier[-4:]}-1", "supplier_id": supplier, "kind": "tax clearance certificate",
                    "issuer": REVENUE_OFFICE, "issued_on": d_ago(today, issued if issued is not None else expires + 365),
                    "expires_on": d_ago(today, expires), "cover_usd": None, "says": None})

    def insurance(supplier, cover, expires):
        out.append({"id": f"CMP-{supplier[-4:]}-2", "supplier_id": supplier, "kind": "public liability insurance",
                    "issuer": "the supplier's insurer", "issued_on": d_ago(today, expires + 365),
                    "expires_on": d_ago(today, expires), "cover_usd": cover, "says": None})

    tax("BUS-2108", -120)
    insurance("BUS-2108", 10000000.0, -45)
    tax("BUS-2154", 0)
    insurance("BUS-2154", 5000000.0, -200)
    tax("BUS-2155", -100)
    insurance("BUS-2155", 5000000.0, 12)
    tax("BUS-2156", -150)
    insurance("BUS-2156", 6000000.0, -90)
    tax("BUS-2157", -210)
    insurance("BUS-2157", 5000000.0, -160)
    tax("BUS-2158", -60)
    insurance("BUS-2158", 5000000.0, -180)
    out.append({"id": "CMP-2159-1", "supplier_id": "BUS-2159", "kind": "tax residence letter",
                "issuer": "the tax office of Calvara", "issued_on": d_ago(today, 31), "expires_on": None, "cover_usd": None,
                "says": "The branch's parent company is resident in Calvara for tax and has filed its returns."})
    insurance("BUS-2159", 3000000.0, -120)
    for supplier, t, i in (("BUS-2160", -140, -100), ("BUS-2161", -90, -220), ("BUS-2162", -27, -130),
                           ("BUS-2163", -80, -150), ("BUS-2164", -200, -96), ("BUS-2165", -110, -240),
                           ("BUS-2166", -130, -70)):
        tax(supplier, t)
        insurance(supplier, 5000000.0, i)
    return out


def _milestone(today, n, title, due, delivered):
    return {"number": n, "title": title, "due_on": d_ago(today, due),
            "delivered_on": d_ago(today, delivered) if delivered is not None else None}


def contract_records(today: date) -> list[dict]:
    def con(cid, title, supplier, value, start, end, milestones, *, status="completed", tender=None, termination=None,
            attached=None):
        return {"id": cid, "title": title, "supplier_id": supplier, "buyer": "Port Ilvane Municipality", "tender_id": tender,
                "value_usd": value, "period": {"startDate": d_ago(today, start), "endDate": d_ago(today, end)},
                "status": status, "milestones": [_milestone(today, *m) for m in milestones],
                "termination": termination, "documents_attached": attached or []}

    close_out = {"title": "contract manager's close-out report", "dated": d_ago(today, 295), "late_milestones": 2,
                 "says": ("Two milestones were delivered late. The third, milestone 4, was moved at the authority's request, "
                          "and was delivered on the date then agreed; it is not counted as late.")}
    return [
        con("CON-9301", "Northgate road resurfacing 2024", "BUS-2108", 610000.0, 860, 420, [
            (1, "site set-up", 800, 800), (2, "first section", 720, 712), (3, "second section", 640, 640),
            (4, "drainage works", 560, 560), (5, "third section", 480, 470), (6, "road markings", 420, 421)]),
        con("CON-9302", "Quay Street resurfacing 2025", "BUS-2108", 380000.0, 430, 250, [
            (1, "site set-up", 400, 401), (2, "first half", 350, 352), (3, "second half", 300, 300),
            (4, "road markings", 250, 250)]),
        con("CON-9305", "Saltmarsh drainage works", "BUS-2155", 295000.0, 560, 402, [
            (1, "survey", 520, 520), (2, "first culvert", 470, 455), (3, "second culvert", 420, None),
            (4, "reinstatement", 380, None)], status="terminated",
            termination={"terminated_on": d_ago(today, 402), "for_supplier_default": True,
                         "reason_recorded": "terminated for the supplier's default: work stopped on site for six weeks"}),
        con("CON-9310", "Gully cleaning 2025", "BUS-2158", 92000.0, 480, 300, [
            (1, "first round", 450, 445), (2, "second round", 400, 396), (3, "third round", 350, 350),
            (4, "fourth round", 310, 302)], attached=[close_out]),
        con("CON-9312", "Footway repairs, Kiln Quarter 2025", "BUS-2154", 140000.0, 330, 200, [
            (1, "first street", 300, 300), (2, "second street", 271, 268), (3, "third street", 240, 240),
            (4, "fourth street", 220, 220), (5, "snagging", 200, 201)]),
        con("CON-9320", "Grounds maintenance of city parks 2025", "BUS-2161", 180000.0, 480, 115, [
            (1, "spring works", 400, 401), (2, "summer works", 300, 300), (3, "autumn works", 200, 202),
            (4, "close-out", 115, 116)], tender="TND-9110"),
        con("CON-9321", "Repainting of the market hall 2025", "BUS-2163", 64000.0, 440, 330, [
            (1, "scaffold and preparation", 400, 400), (2, "painting", 360, 361), (3, "close-out", 330, 330)],
            tender="TND-9111"),
        con("CON-9323", "Library catalogue screens 2025", "BUS-2164", 58000.0, 360, 250, [
            (1, "delivery of the screens", 330, 330), (2, "installation", 290, None), (3, "acceptance", 260, None)],
            status="terminated",
            termination={"terminated_on": d_ago(today, 250), "for_supplier_default": True,
                         "reason_recorded": "terminated for the supplier's default: the screens delivered failed the "
                                            "acceptance tests twice"}),
    ]


def build_suppliers(today: date) -> dict:
    return {
        "pr_debarments": {r["id"]: r for r in debarment_records(today)},
        "pr_compliance_documents": {r["id"]: r for r in compliance_records(today)},
        "pr_contracts": {r["id"]: r for r in contract_records(today)},
        "pr_due_diligence_rules": {rid: {"id": rid, "title": title, "rule": text} for rid, title, text in DUE_DILIGENCE_RULES},
        # Lists, not keyed by id: the supplier and the tender are records of their own sets.
        "pr_supplier_registrations": [{"supplier_id": bid, "registered_name": name, "registered_number": number}
                                      for bid, (name, number) in REGISTRATIONS.items()],
        "pr_award_plans": [{"tender_id": tid, "award_planned_on": d_ago(today, -n)}
                           for tid, n in AWARD_PLANNED_IN_DAYS.items()],
        "pr_due_diligence_checks": {},
    }


def counts(d: dict) -> dict:
    return {"debarment entries": len(d.get("pr_debarments", {}))}

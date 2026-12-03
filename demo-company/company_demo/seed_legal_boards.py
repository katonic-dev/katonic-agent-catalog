"""Legal, Board Resolution Preparation: decisions requested BDR-5301 to BDR-5305 (lg_decision_requests) and the boards of
the three entities with their declared interests (lg_boards), with the rules BD-1 to BD-8. Every record is simulated: no
law, regulator, court, registry or person here is real. Every date is written as it reads for 30 Nov 2026 and built the
same number of days from the company date, so the data moves with the company date."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import w

BD_RULES = [
    ("BD-1", "A decision requested is of one kind of the delegation of authority: a lease; a bank account opened or "
             "closed; borrowing; the appointment or removal of a director; the sale of property."),
    ("BD-2", "Reserved to the board of the entity: a bank account opened or closed; the appointment or removal of a "
             "director; the sale of property; a lease with a total rent above USD 500,000.00; borrowing above USD "
             "1,000,000.00."),
    ("BD-3", "Delegated: a lease with a total rent up to and including USD 500,000.00, to the entity's managing director; "
             "borrowing up to and including USD 1,000,000.00, to the chief financial officer (EMP-3001). A value exactly "
             "on a limit is delegated. A delegated decision needs no board resolution."),
    ("BD-4", "A board resolution is a written resolution of the entity's board, signed by every director of that board."),
    ("BD-5", "A director who has declared an interest in a party to the decision is a control point in a row of its own. "
             "The general counsel decides how the board deals with it. It names no motive."),
    ("BD-6", "A lease or borrowing whose value is not given cannot be placed: the request is incomplete, and no resolution "
             "is drafted. Not recorded."),
    ("BD-7", "A decision of a kind outside BD-1: the delegation holds nothing on it."),
    ("BD-8", "The draft resolution is the company's form for the kind, with the entity and the decision as the request "
             "gives them. The board decides it; nothing is signed or filed."),
]
RULES = BD_RULES


def decision_requests(today: date) -> dict:
    def r(rid, entity, by, received, kind, decision, party=None, value=None):
        return {"id": rid, "entity_id": entity, "requested_by": by, "received_on": w(today, received), "kind": kind,
                "decision": decision, "party": party, "value": value, "currency": "USD" if value is not None else None,
                "state": "submitted"}

    rows = [
        r("BDR-5301", "ENT-2", "EMP-3033", "25 Nov 2026", "lease",
          "enter into a lease of Unit 4, Ferry Row Trading Estate, from Ferry Row Estates (VEN-522) for five years at a "
          "total rent of USD 720,000.00", party="Ferry Row Estates (VEN-522)", value=720000.00),
        r("BDR-5302", "ENT-3", "EMP-3054", "26 Nov 2026", "lease",
          "enter into a lease of the Port Ilvane depot from Ilvane Harbour Properties for four years at a total rent of "
          "USD 500,000.00", party="Ilvane Harbour Properties", value=500000.00),
        r("BDR-5303", "ENT-1", "EMP-3030", "24 Nov 2026", "lease",
          "enter into a lease of the Northgate east yard from Ashworthy Holdings for five years at a total rent of USD "
          "640,000.00", party="Ashworthy Holdings", value=640000.00),
        r("BDR-5304", "ENT-1", "EMP-3001", "27 Nov 2026", "borrowing",
          "borrow under a revolving credit facility from Kesterby Bank", party="Kesterby Bank"),
        r("BDR-5305", "ENT-3", "EMP-3056", "27 Nov 2026", "charitable donation",
          "give USD 15,000.00 to the Port Ilvane Harbour Trust", party="the Port Ilvane Harbour Trust", value=15000.00),
    ]
    return {x["id"]: x for x in rows}


def boards(today: date) -> dict:
    def b(entity, md, interests=()):
        return {"id": f"BOARD-{entity}", "entity_id": entity, "chair_id": "EMP-3060",
                "directors": ["EMP-3060", "EMP-3001", md],
                "interests": [{"director_id": d, "party": p, "interest": i, "declared_on": w(today, on)}
                              for d, p, i, on in interests]}

    rows = [b("ENT-1", "EMP-3023", [("EMP-3023", "Ashworthy Holdings", "a shareholder", "3 Mar 2025")]),
            b("ENT-2", "EMP-3032"), b("ENT-3", "EMP-3045")]
    return {x["id"]: x for x in rows}


def build_boards(today: date) -> dict:
    return {"lg_decision_requests": decision_requests(today), "lg_boards": boards(today)}


def counts(d: dict) -> dict:
    return {"decisions requested": sum(1 for x in d.get("lg_decision_requests", {}).values() if x.get("state") == "submitted")}

"""People, part 1: requisitions with their criteria and the headcount budgets, candidates with their applications, the
documents seen, references and interviews, and offers (agents 1 to 3).

Cases: REQ-5101 to REQ-5105, CAN-5201 to CAN-5206, OFR-5301 to OFR-5305. Plain: REQ-5110 to REQ-5115 and the starters'
filled requisitions REQ-5116 to REQ-5122; CAN-5210 to CAN-5216 and CAN-5220 to CAN-5226; OFR-5310 to OFR-5316. Arrivals:
REQ-5170, CAN-5270 and OFR-5370 upward. The facts the people system holds beside the register for group 1's employees
(leaving dates, a leave category, an earlier employment) are here too. A date written in the area file is built with
written_to_date, so it moves with the company date; the start date of an offer that is not yet on the register moves on to a
working day as well.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_people_rules import working_day_from
from .seed_registry import written_to_date

RECRUITER, HRBP, HRBP_NAME = "EMP-3108", "EMP-3015", "Dorian Elsdon"

# position, drives for work, its task list, the courses it requires (group 3 reads the courses)
POSITION_FACTS = [
    ("POS-2101", True, ["plan maintenance visits for field teams", "keep the computerised maintenance system up to date",
                        "visit sites to agree work plans"], ["induction"]),
    ("POS-2102", False, ["lead a shift team", "drive a counterbalance forklift", "plan the shift's picking"], ["induction"]),
    ("POS-2103", True, ["manage service contracts", "price maintenance contracts", "visit customer sites"], ["induction"]),
    ("POS-2104", False, ["coordinate installation projects", "keep project plans", "report progress to customers"],
     ["induction"]),
    ("POS-2105", False, ["answer customers by phone", "enter orders in the order system"], ["induction"]),
    ("POS-2110", False, ["plan delivery routes", "allocate drivers to routes"], ["induction"]),
    ("POS-2111", False, ["schedule the press line", "build the weekly production plan"], ["induction"]),
    ("POS-2112", False, ["log and route service calls", "keep the service desk's queue"], ["induction"]),
    ("POS-2113", False, ["keep personnel records", "prepare contracts from templates"], ["induction", "data protection"]),
    ("POS-2114", False, ["pick and pack orders", "drive a counterbalance forklift"], ["induction", "manual handling"]),
    ("POS-2115", False, ["pick and pack orders", "drive a counterbalance forklift"], ["induction", "manual handling"]),
    ("POS-2131", True, ["maintain fittings at customer sites"], ["induction"]),
]

# cost centre: budget for the year, filled seats, the new positions it counts
BUDGETS = {
    "CC-115": (40, 38, ["POS-2102"]), "CC-121": (18, 17, []), "CC-124": (12, 9, ["POS-2104"]), "CC-126": (10, 8, []),
    "CC-127": (9, 8, []), "CC-117": (6, 4, ["POS-2145"]), "CC-109": (30, 27, []), "CC-103": (8, 6, []),
    "CC-110": (20, 18, ["POS-2140"]), "CC-111": (12, 10, ["POS-2141"]), "CC-113": (10, 8, ["POS-2142"]),
    "CC-105": (8, 6, ["POS-2143"]), "CC-107": (6, 5, ["POS-2144"]), "CC-119": (14, 12, ["POS-2146"]),
    "CC-125": (16, 14, ["POS-2147"]), "CC-128": (6, 5, ["POS-2148"]), "CC-112": (6, 5, ["POS-2149"]),
}


def crit(n, text, shown_by, months=None, kind=None, document=None):
    return {"number": n, "text": text, "shown_by": shown_by, "months": months, "kind": kind, "document": document}


REQ_5101_CRITERIA = [
    crit(1, "Holds the level 4 certificate in maintenance planning.", "document",
         document="level 4 certificate in maintenance planning"),
    crit(2, "At least 36 months planning maintenance visits for field teams.", "experience", 36,
         "planning maintenance visits"),
    crit(3, "Has planned work in a computerised maintenance system.", "interview"),
    crit(4, "Holds a full driving licence (the position drives for work).", "document", document="full driving licence"),
    crit(5, "Explains a work plan to a field team clearly.", "interview"),
]
WAREHOUSE_CRITERIA = [
    crit(1, "Holds a counterbalance forklift licence.", "document", document="counterbalance forklift licence"),
    crit(2, "At least 12 months working in a warehouse.", "experience", 12, "warehouse work"),
    crit(3, "Follows a pick list accurately.", "interview"),
]


def simple_criteria(months, kind, ask):
    return [crit(1, f"At least {months} months {kind}.", "experience", months, kind), crit(2, ask, "interview")]


# id, position, entity, cost centre, grade stated, bottom, top, positions, contract, term months, days a week, reason,
# leaver, requester, approver, raised (day, time), approved (day, time) or None, state, criteria
REQUISITIONS = [
    ("REQ-5101", "POS-2101", "ENT-3", "CC-127", "G3", 44000, 50000, 1, "permanent", None, None, "replacement", "EMP-3101",
     "EMP-3054", "EMP-3045", (45, "10:00"), (42, "11:30"), "approved", REQ_5101_CRITERIA),
    ("REQ-5102", "POS-2102", "ENT-2", "CC-115", "G4", 48000, 56000, 1, "permanent", None, None, "new position", None,
     "EMP-3033", "EMP-3033", (0, "09:15"), None, "raised",
     [crit(1, "At least 24 months leading a shift team in a warehouse.", "experience", 24, "leading a shift team"),
      crit(2, "Holds a counterbalance forklift licence.", "document", document="counterbalance forklift licence"),
      crit(3, "Aged between 25 and 40.", "interview")]),
    ("REQ-5103", "POS-2103", "ENT-3", "CC-126", "G5", 64000, 75000, 1, "permanent", None, None, "replacement", None,
     "EMP-3050", "EMP-3100", (2, "14:10"), None, "raised",
     [crit(1, "At least 60 months managing service contracts.", "experience", 60, "managing service contracts"),
      crit(2, "Prices maintenance contracts from a cost model.", "interview"),
      crit(3, "Holds a full driving licence (the position drives for work).", "document", document="full driving licence")]),
    ("REQ-5104", "POS-2104", "ENT-3", "CC-124", "G4", 48000, 56000, 1, "permanent", None, None, "new position", None,
     "EMP-3046", "EMP-3045", (1, "11:40"), None, "raised",
     [crit(1, "At least 24 months coordinating installation projects.", "experience", 24, "coordinating installation projects"),
      crit(2, "Keeps a project plan in a scheduling tool.", "interview"),
      crit(3, "Reports project progress to a customer clearly.", "interview")]),
    ("REQ-5105", "POS-2105", "ENT-2", "CC-121", "G1", 24000, 28000, 1, "fixed term", 9, None, "cover", None,
     "EMP-3043", "EMP-3032", (1, "15:25"), None, "raised",
     [crit(1, "At least 12 months answering customers by phone.", "experience", 12, "answering customers by phone"),
      crit(2, "Uses an order system.", "interview")]),
    ("REQ-5110", "POS-2110", "ENT-2", "CC-117", "G3", 40000, 48000, 1, "permanent", None, None, "new position", None,
     "EMP-3036", "EMP-3032", (40, "10:00"), (37, "09:30"), "approved",
     simple_criteria(24, "planning delivery routes", "Allocates drivers to routes with a route planning tool.")),
    ("REQ-5111", "POS-2111", "ENT-1", "CC-109", "G4", 50000, 58000, 1, "permanent", None, None, "new position", None,
     "EMP-3025", "EMP-3024", (41, "10:00"), (38, "09:30"), "approved",
     simple_criteria(24, "scheduling production on a press line", "Builds a weekly production plan.")),
    ("REQ-5112", "POS-2112", "ENT-3", "CC-127", "G3", 40000, 46000, 1, "permanent", None, None, "new position", None,
     "EMP-3054", "EMP-3100", (39, "10:00"), (36, "09:30"), "approved",
     simple_criteria(24, "coordinating a service desk", "Logs and routes service calls accurately.")),
    ("REQ-5113", "POS-2113", "ENT-1", "CC-103", "G2", 30000, 36000, 1, "part time", None, 3, "new position", None,
     "EMP-3015", "EMP-3014", (38, "10:00"), (35, "09:30"), "approved",
     simple_criteria(12, "in an HR or office administration role", "Keeps personnel records accurately.")),
    ("REQ-5114", "POS-2114", "ENT-2", "CC-115", "G1", 24000, 28000, 1, "permanent", None, None, "new position", None,
     "EMP-3034", "EMP-3032", (30, "10:00"), (28, "09:30"), "approved", WAREHOUSE_CRITERIA),
    ("REQ-5115", "POS-2115", "ENT-2", "CC-115", "G1", 24000, 28000, 1, "permanent", None, None, "new position", None,
     "EMP-3034", "EMP-3032", (30, "10:20"), (28, "09:40"), "approved", WAREHOUSE_CRITERIA),
]

# The starters of agent 4: employee, their candidate, offer and filled requisition, salary, notice weeks, day sent
STARTERS = [
    ("EMP-3131", "Kenver Doust", "CAN-5220", "OFR-5310", "REQ-5116", "POS-2131", "ENT-3", "CC-125", "G2", 32000, 2, 40,
     "EMP-3050", "EMP-3045"),
    ("EMP-3132", "Aldous Pengelly", "CAN-5221", "OFR-5311", "REQ-5117", "POS-2132", "ENT-2", "CC-116", "G1", 25000, 1, 45,
     "EMP-3034", "EMP-3032"),
    ("EMP-3133", "Briony Clemow", "CAN-5222", "OFR-5312", "REQ-5118", "POS-2133", "ENT-1", "CC-111", "G2", 31000, 2, 20,
     "EMP-3028", "EMP-3023"),
    ("EMP-3134", "Caradoc Venning", "CAN-5223", "OFR-5313", "REQ-5119", "POS-2134", "ENT-2", "CC-119", "G4", 52000, 2, 30,
     "EMP-3039", "EMP-3032"),
    ("EMP-3135", "Ottoline Rouse", "CAN-5224", "OFR-5314", "REQ-5120", "POS-2135", "ENT-1", "CC-105", "G3", 41000, 1, 25,
     "EMP-3018", "EMP-3001"),
    ("EMP-3136", "Gawen Trebilcock", "CAN-5225", "OFR-5315", "REQ-5121", "POS-2136", "ENT-2", "CC-117", "G2", 30000, 2, 35,
     "EMP-3036", "EMP-3032"),
    ("EMP-3137", "Merryn Kitto", "CAN-5226", "OFR-5316", "REQ-5122", "POS-2137", "ENT-3", "CC-123", "G3", 43000, 2, 60,
     "EMP-3046", "EMP-3045"),
]
START_WRITTEN = {"EMP-3131": "7 Dec 2026", "EMP-3132": "1 Dec 2026", "EMP-3133": "14 Dec 2026", "EMP-3134": "9 Dec 2026",
                 "EMP-3135": "3 Dec 2026", "EMP-3136": "15 Dec 2026", "EMP-3137": "23 Nov 2026"}
RIGHT_TO_WORK = {"EMP-3132": "work permit, expiry date held"}  # the others are citizens
GRADE_BENEFITS = {"G1": (22, 5, 3), "G2": (22, 5, 3), "G3": (24, 6, 6), "G4": (24, 6, 6), "G5": (26, 7, 6)}


def requisition(today, row):
    (rid, pos, ent, cc, grade, lo, hi, n, contract, months, days, reason, leaver, requester, approver, raised, approved,
     state, criteria) = row
    return {"id": rid, "position_id": pos, "entity_id": ent, "cost_centre_id": cc, "grade": grade, "range_bottom": float(lo),
            "range_top": float(hi), "positions_asked": n, "contract_type": contract, "fixed_term_months": months,
            "days_a_week": days, "reason": reason, "leaver_id": leaver, "requester_id": requester, "approver_id": approver,
            "raised_at": at(today, *raised), "approved_at": at(today, *approved) if approved else None, "state": state,
            "filled_by_offer_id": None, "criteria": [dict(c) for c in criteria]}


# ------------------------------------------------------------------ candidates
def role(today, title, start, end, kinds, employer="an earlier employer"):
    return {"role": title, "employer": employer, "from": written_to_date(today, start),
            "to": written_to_date(today, end) if end else None, "marked_as_the_kind_of_criterion": list(kinds)}


def seen(today, n, document, day):
    return {"criterion": n, "document": document, "seen_on": d_ago(today, day), "seen_by": RECRUITER,
            "holds_what_the_criterion_names": True}


def interview(today, day, clock, scores, expected=None, panel=("EMP-3054", "EMP-3055"), outcome_day=None):
    exp = expected or [(3, 3.0, 13, "09:00"), (5, 3.5, 13, "09:00")]
    return {"start": at(today, day, clock), "panel": list(panel),
            "expected_ratings": [{"criterion": c, "rating": r, "recorded_at": at(today, dd, cl), "recorded_by": panel[0]}
                                 for c, r, dd, cl in exp],
            "scores": [{"criterion": c, "panellist": panel[i], "score": s} for c, pair in scores for i, s in enumerate(pair)],
            "outcome": "cleared", "outcome_recorded_on": d_ago(today, outcome_day if outcome_day is not None else max(day - 1, 0))}


def application(today, day, history, notice, statements=(), protected=None, right_to_work="citizen"):
    return {"submitted_at": at(today, day, "18:30"), "right_to_work_category": right_to_work, "notice_weeks": notice,
            "work_history": history, "statements": [{"criterion": c, "text": t, "states_not_held": True}
                                                    for c, t in statements],
            "protected": protected or {"date_of_birth": written_to_date(today, "12 May 1988"), "sex": "held",
                                       "marital_status": "held", "nationality": "held", "photo": "held", "health": "held"}}


def candidate(cid, name, rid, state, app, docs, refs, iv, notes=()):
    return {"id": cid, "name": name, "requisition_id": rid, "state": state, "application": app, "documents_seen": docs,
            "references": refs, "interview": iv, "panel_notes": [{"personal_details": True, "text": t} for t in notes]}


def case_candidates(today) -> dict:
    W = lambda s: written_to_date(today, s)  # noqa: E731
    out = {}
    cert, lic = REQ_5101_CRITERIA[0]["document"], REQ_5101_CRITERIA[3]["document"]
    out["CAN-5201"] = candidate(
        "CAN-5201", "Isolde Penhallow", "REQ-5101", "offer drafted",
        application(today, 20, [role(today, "maintenance planner", "1 Mar 2021", "30 Apr 2025", [2], "a facilities contractor"),
                                role(today, "field supervisor", "1 May 2025", None, [], "a facilities contractor")], 4),
        [seen(today, 1, cert, 7), seen(today, 4, lic, 7)], [],
        interview(today, 6, "10:00", [(3, (4, 4)), (5, (4, 3))], outcome_day=4))
    out["CAN-5202"] = candidate(
        "CAN-5202", "Elric Vanstone", "REQ-5101", "interviewed",
        application(today, 19, [role(today, "maintenance planner", "1 Jan 2019", "31 Dec 2020", [2]),
                                role(today, "planning coordinator", "1 Mar 2022", "28 Feb 2023", [2])], 4,
                    statements=[(1, "working towards the level 4 certificate; exam booked")]),
        [seen(today, 4, lic, 6)], [], interview(today, 5, "10:00", [(3, (3, 2)), (5, (4, 4))]),
        notes=["A remark on the candidate's family plans."])
    twin_history = [role(today, "maintenance planner", "1 Jun 2020", "31 Jul 2025", [2], "a building services company")]
    out["CAN-5203"] = candidate(
        "CAN-5203", "Maura Kenwyn", "REQ-5101", "interviewed",
        application(today, 18, twin_history, 4, protected={"date_of_birth": W("14 Mar 1991"), "sex": "female",
                                                           "marital_status": "held", "nationality": "held",
                                                           "photo": "held", "health": "held"}),
        [seen(today, 4, lic, 6)], [], interview(today, 4, "10:00", [(3, (4, 3))]))
    out["CAN-5204"] = candidate(
        "CAN-5204", "Silas Penrice", "REQ-5101", "interviewed",
        application(today, 18, [dict(r) for r in twin_history], 4,
                    protected={"date_of_birth": W("9 Jul 1974"), "sex": "male", "marital_status": "held",
                               "nationality": "held", "photo": "held", "health": "held"}),
        [seen(today, 4, lic, 6)], [], interview(today, 4, "14:00", [(3, (4, 3))]))
    out["CAN-5205"] = candidate(
        "CAN-5205", "Odile Carnsew", "REQ-5101", "interviewed",
        application(today, 21, [role(today, "maintenance planner", "1 Sep 2020", "31 Aug 2025", [2], "a lift maintenance firm")],
                    4),
        [seen(today, 1, cert, 8), seen(today, 4, lic, 8)],
        [{"from": "the lift maintenance firm", "received_on": d_ago(today, 5),
          "roles": [role(today, "technician", "1 Sep 2020", "30 Jun 2023", [], "the lift maintenance firm"),
                    role(today, "planner", "1 Jul 2023", "31 Aug 2025", [2], "the lift maintenance firm")]}],
        interview(today, 7, "10:00", [(3, (4, 4)), (5, (3, 4))]))
    out["CAN-5206"] = candidate(
        "CAN-5206", "Barnabas Hext", "REQ-5101", "interviewed",
        application(today, 17, [role(today, "maintenance planner", "1 Feb 2019", "31 Jan 2024", [2])], 4),
        [seen(today, 1, cert, 6), seen(today, 4, lic, 6)], [],
        interview(today, 4, "14:00", [(3, (3, 3)), (5, (4, 3))],
                  expected=[(3, 3.0, 4, "15:10"), (5, 3.5, 13, "09:00")]))
    return out


def plain_candidate(today, cid, name, req, state, notice, day, panel, outcome_day, right_to_work="citizen"):
    """A candidate with nothing to flag: every criterion of the requisition shown and met."""
    hist, docs, scores, exp = [], [], [], []
    for c in req["criteria"]:
        if c["shown_by"] == "document":
            docs.append(seen(today, c["number"], c["document"], day + 2))
        elif c["shown_by"] == "experience":
            hist.append(role(today, "a role of the kind", "1 Jan 2019", "31 Dec 2023", [c["number"]]))
        else:
            scores.append((c["number"], (4, 4)))
            exp.append((c["number"], 3.0, day + 8, "09:00"))
    return candidate(cid, name, req["id"], state,
                     application(today, day + 12, hist, notice, right_to_work=right_to_work), docs, [],
                     interview(today, day, "10:00", scores, expected=exp, panel=panel, outcome_day=outcome_day))


PLAIN_CANDIDATES = [  # id, name, requisition, state, notice weeks, interview day, panel
    ("CAN-5210", "Ivor Tregellas", "REQ-5110", "offer drafted", 2, 9, ("EMP-3036", "EMP-3037")),
    ("CAN-5211", "Linnet Spargo", "REQ-5111", "offer drafted", 4, 9, ("EMP-3024", "EMP-3025")),
    ("CAN-5212", "Ferris Quayle", "REQ-5112", "offer drafted", 4, 8, ("EMP-3054", "EMP-3055")),
    ("CAN-5213", "Cressida Moyse", "REQ-5113", "offer drafted", 1, 8, ("EMP-3015", "EMP-3016")),
    ("CAN-5214", "Davey Rescorla", "REQ-5114", "interviewed", 2, 6, ("EMP-3034", "EMP-3033")),
    ("CAN-5215", "Hollis Pendarves", "REQ-5115", "interviewed", 4, 6, ("EMP-3034", "EMP-3033")),
    ("CAN-5216", "Marigold Treen", "REQ-5114", "interviewed", 1, 5, ("EMP-3034", "EMP-3033")),
]


# ------------------------------------------------------------------ offers
def offer(today, oid, cid, name, rid, pos, ent, grade, contract, salary, start, template, benefits, probation, drafted_by,
          approver, state, days_a_week=None, paid=None, sent_day=None, drafted_day=3, reply_forms=()):
    send = d_ago(today, sent_day) if sent_day is not None else today.isoformat()
    leave, pension, car = benefits
    return {"id": oid, "candidate_id": cid, "candidate_name": name, "requisition_id": rid, "position_id": pos,
            "entity_id": ent, "grade": grade, "contract_type": contract, "days_a_week": days_a_week,
            "salary_full_time": float(salary), "salary_paid": float(paid if paid is not None else salary),
            "start_date": working_day_from(written_to_date(today, start)) if " " in start else start,
            "template": template, "benefits": {"annual_leave_days": leave, "pension_company_share_percent": pension,
                                               "car_allowance": car},
            "probation_months": probation, "drafted_by": drafted_by,
            "drafted_at": at(today, sent_day + 3 if sent_day is not None else drafted_day, "14:00"),
            "approver_id": approver, "planned_send_date": send, "state": state,
            "sent_by": HRBP_NAME if state in ("awaiting response", "accepted") else None,
            "sent_on": send if state in ("awaiting response", "accepted") else None,
            "reply_forms": [{"received_on": d_ago(today, dd), "notice_weeks": w} for dd, w in reply_forms]}


def case_offers(today) -> dict:
    o = {}
    o["OFR-5301"] = offer(today, "OFR-5301", "CAN-5201", "Isolde Penhallow", "REQ-5101", "POS-2101", "ENT-3", "G3", "permanent",
                          46000, "29 Dec 2026", "permanent v4", (24, 6, 3600.0), 6, RECRUITER, "EMP-3045", "ready to send")
    o["OFR-5302"] = offer(today, "OFR-5302", "CAN-5210", "Ivor Tregellas", "REQ-5110", "POS-2110", "ENT-2", "G3", "permanent",
                          52000, "4 Jan 2027", "permanent v4", (24, 6, None), 6, "EMP-3036", "EMP-3036", "ready to send")
    o["OFR-5303"] = offer(today, "OFR-5303", "CAN-5211", "Linnet Spargo", "REQ-5111", "POS-2111", "ENT-1", "G4", "permanent",
                          52000, "11 Jan 2027", "fixed term v3", (24, 6, None), 3, RECRUITER, "EMP-3024", "ready to send")
    o["OFR-5304"] = offer(today, "OFR-5304", "CAN-5212", "Ferris Quayle", "REQ-5112", "POS-2112", "ENT-3", "G3", "permanent",
                          44000, "4 Jan 2027", "permanent v4", (24, 6, None), 6, RECRUITER, "EMP-3100", "ready to send",
                          reply_forms=[(3, 8)])
    o["OFR-5305"] = offer(today, "OFR-5305", "CAN-5213", "Cressida Moyse", "REQ-5113", "POS-2113", "ENT-1", "G2", "part time",
                          33000, "14 Dec 2026", "part time v2", (13, 5, None), 3, RECRUITER, "EMP-3014", "ready to send",
                          days_a_week=3, paid=19800)
    return o


# ------------------------------------------------------------------ the facts beside the register (group 1's employees)
def employee_facts(today) -> dict:
    W = lambda s: written_to_date(today, s)  # noqa: E731
    rows = {
        "EMP-3101": {"leaving_date": W("18 Dec 2026"), "leaving_reason": "resigned"},
        "EMP-3103": {"leaving_date": W("18 Nov 2026"), "leaving_reason": "resigned"},
        "EMP-3105": {"leave_category": "long-term leave", "on_leave_since": d_ago(today, 20)},
        "EMP-3135": {"rejoining": True, "earlier_employment": {"from": W("2 Mar 2020"), "to": W("31 Jul 2026")}},
    }
    return {f"EF-{e}": {"employee_id": e, **v} for e, v in rows.items()}


def build_hiring(today: date) -> dict:
    reqs = {r[0]: requisition(today, r) for r in REQUISITIONS}
    cands = case_candidates(today)
    for cid, name, rid, state, notice, day, panel in PLAIN_CANDIDATES:
        cands[cid] = plain_candidate(today, cid, name, reqs[rid], state, notice, day, panel, max(day - 1, 0))
    offers = case_offers(today)
    for emp, name, cid, oid, rid, pos, ent, cc, grade, salary, notice, sent, requester, approver in STARTERS:
        reqs[rid] = requisition(today, (rid, pos, ent, cc, grade, salary - 4000, salary + 4000, 1, "permanent", None, None,
                                        "new position", None, requester, approver, (sent + 30, "10:00"),
                                        (sent + 25, "09:30"), "filled",
                                        simple_criteria(12, "in a role of the same kind",
                                                        "Explains the work to a colleague clearly.")))
        reqs[rid]["filled_by_offer_id"] = oid
        cands[cid] = plain_candidate(today, cid, name, reqs[rid], "hired", notice, sent + 6, (requester, HRBP), sent + 4,
                                     RIGHT_TO_WORK.get(emp, "citizen"))
        leave, pension, prob = GRADE_BENEFITS[grade]
        car = 3600.0 if pos == "POS-2131" and grade in ("G3", "G4") else None
        start = written_to_date(today, START_WRITTEN[emp])  # the register's start date, as it stands
        offers[oid] = offer(today, oid, cid, name, rid, pos, ent, grade, "permanent", salary, start, "permanent v4",
                            (leave, pension, car), prob, RECRUITER, approver, "accepted", sent_day=sent)
    budgets = {f"HCB-{cc}": {"id": f"HCB-{cc}", "cost_centre_id": cc, "year": today.year, "budget": b, "filled": f,
                             "new_positions_counted": list(new),
                             "note": "Filled counts every seat with a holder, a holder on leave or with a leaving date "
                                     "ahead included."}
               for cc, (b, f, new) in BUDGETS.items()}
    facts = {f"PF-{p}": {"position_id": p, "drives_for_work": drives, "tasks": list(tasks), "courses_required": list(courses)}
             for p, drives, tasks, courses in POSITION_FACTS}
    return {"pp_requisitions": reqs, "pp_headcount_budgets": budgets, "pp_position_facts": facts, "pp_candidates": cands,
            "pp_offers": offers, "pp_employee_facts": employee_facts(today)}


# ------------------------------------------------------------------ arrivals
NEW_SEATS = [("POS-2140", "ENT-1", "CC-110", "G1", 23000, 27000, "EMP-3025", "EMP-3024"),
             ("POS-2141", "ENT-1", "CC-111", "G2", 29000, 33000, "EMP-3028", "EMP-3023"),
             ("POS-2143", "ENT-1", "CC-105", "G3", 38000, 44000, "EMP-3018", "EMP-3001"),
             ("POS-2146", "ENT-2", "CC-119", "G4", 48000, 54000, "EMP-3039", "EMP-3032")]


def requisition_raised(store, n: int):
    today = store.settings.company_today
    reqs = store.data.setdefault("pp_requisitions", {})
    pos, ent, cc, grade, lo, hi, requester, approver = NEW_SEATS[n % len(NEW_SEATS)]
    rid = store.next_free("requisition", 5170, reqs, lambda k: f"REQ-{k}")
    reqs[rid] = requisition(today, (rid, pos, ent, cc, grade, lo, hi, 1, "permanent", None, None, "new position", None,
                                    requester, approver, (0, f"{10 + n % 6:02d}:05"), None, "raised",
                                    simple_criteria(12 + 12 * (n % 2), "in a role of the same kind",
                                                    "Explains the work to a colleague clearly.")))
    return rid, f"A job requisition was raised: {rid} for {pos}. Check job requisition {rid}."


ARRIVAL_NAMES = ["Petroc Annear", "Wenna Kitto", "Jory Hambly", "Elowyn Spry"]


def application_complete(store, n: int):
    today = store.settings.company_today
    d = store.data
    cands = d.setdefault("pp_candidates", {})
    rid = ("REQ-5114", "REQ-5115")[n % 2]
    req = d.get("pp_requisitions", {}).get(rid) or requisition(today, next(r for r in REQUISITIONS if r[0] == rid))
    cid = store.next_free("candidate", 5270, cands, lambda k: f"CAN-{k}")
    c = plain_candidate(today, cid, ARRIVAL_NAMES[n % len(ARRIVAL_NAMES)], req, "interviewed", 1 + n % 4, 0,
                        ("EMP-3034", "EMP-3033"), 0)
    c["interview"]["start"] = at(today, 0, f"{9 + n % 6:02d}:30")
    c["application"]["submitted_at"] = at(today, 9, "18:30")
    if n % 3 == 1:  # a criterion not shown: the licence not yet seen
        c["documents_seen"] = []
    cands[cid] = c
    return cid, f"An application is complete: {cid} for {rid}. Summarise candidate {cid} for requisition {rid}."


def offer_drafted(store, n: int):
    today = store.settings.company_today
    d = store.data
    offers = d.setdefault("pp_offers", {})
    offered = {x["candidate_id"] for x in offers.values()}
    n = next((k for k in range(n, n + 3) if f"CAN-{5214 + k % 3}" not in offered), None)
    if n is None:
        from .common import conflict  # the seed is built before the systems' shared pieces are

        raise conflict("CAN-5214, CAN-5215 and CAN-5216 each hold an offer. No offer was drafted.")
    cid = f"CAN-{5214 + n % 3}"
    cand = d.get("pp_candidates", {}).get(cid, {})
    rid = cand.get("requisition_id", "REQ-5114")
    pos = {"REQ-5114": "POS-2114", "REQ-5115": "POS-2115"}.get(rid, "POS-2114")
    oid = store.next_free("offer", 5370, offers, lambda k: f"OFR-{k}")
    salary = (25000, 27000, 31000)[n % 3]  # the third is over the requisition's range
    offers[oid] = offer(today, oid, cid, cand.get("name", "the candidate"), rid, pos, "ENT-2", "G1", "permanent", salary,
                        ("4 Jan 2027", "11 Jan 2027", "18 Jan 2027")[n % 3], "permanent v4", (22, 5, None), 3, RECRUITER,
                        "EMP-3032", "ready to send", drafted_day=0)
    offers[oid]["drafted_at"] = at(today, 0, f"{9 + n % 6:02d}:45")
    return oid, f"An offer was drafted: {oid} for {cid}. Check offer {oid}."


EVENTS = {"requisition-raised": requisition_raised, "application-complete": application_complete,
          "offer-drafted": offer_drafted}

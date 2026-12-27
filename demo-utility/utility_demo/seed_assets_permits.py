"""Assets, part 4: contractors' requests for a permit to work, the isolation records and the contractors' competency
records they are checked against, and the permit rules PW-1 to PW-4.

A request names the work, the planned start, the points of isolation the work needs, the permit holder and the
workers. An isolation record says whether a point is locked off and earthed. A competency record holds a worker's cards,
each with the date it expires; a card that expires on the planned start is still in date that day. A named permit issuer
issues or refuses the permit; nothing here applies an isolation or changes a competency record.

Every contractor and worker named here is simulated.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

RULES = [  # id, title, what is checked
    ("PW-1", "Each point of isolation is locked off and earthed",
     "Every point of isolation the request names has an isolation record that is locked off and earthed."),
    ("PW-2", "The permit holder is authorised for the voltage",
     "The permit holder holds an authorised person card for the voltage of the work, in date on the planned start."),
    ("PW-3", "Each worker holds every competency the work needs",
     "Each worker named holds a card for every competency the work needs, in date on the planned start. A card that "
     "expires on the planned start is in date that day."),
    ("PW-4", "The method statement is approved", "The request names a method statement and the utility has approved it."),
]

# worker id, name, employer, cards: (competency, card number, expires in days from the utility date)
WORKERS = [
    ("CW-1101", "Tamsin Ord", "Hatherby Line Services", [("authorised person, 11 kV", "AP-30411", 190), ("first aid at work", "FA-77120", 300)]),
    ("CW-1102", "Joss Wrenfield", "Hatherby Line Services", [("overhead line work", "OL-55102", 400), ("first aid at work", "FA-77121", 220)]),
    ("CW-1103", "Pell Garrow", "Hatherby Line Services", [("overhead line work", "OL-55103", 150), ("first aid at work", "FA-77122", 5)]),
    ("CW-1104", "Idris Calloway", "Brannock Cabling", [("authorised person, low voltage", "AP-30502", 240), ("cable jointing", "CJ-21904", 330)]),
    ("CW-1105", "Rhona Sallis", "Orrin Tree and Line", [("authorised person, 11 kV", "AP-30617", -28), ("tree work near live lines", "TW-60311", 120)]),
    ("CW-1106", "Benno Kett", "Orrin Tree and Line", [("chainsaw use", "CS-41120", 200)]),
    ("CW-1107", "Mara Lusk", "Orrin Tree and Line", [("tree work near live lines", "TW-60312", 260), ("chainsaw use", "CS-41121", 260)]),
    ("CW-1108", "Oswin Tarrant", "Saltings Electrical", [("authorised person, 11 kV", "AP-30733", 400), ("overhead line work", "OL-55210", 400)]),
]

# isolation id, point, locked off, earthed, applied days ago, applied by
ISOLATIONS = [
    ("ISL-6101", "FUS-1212, Kiln Street", True, True, 1, "the utility's control engineer"),
    ("ISL-6102", "the 11 kV line at pole 8, Kiln Street", True, True, 1, "the utility's control engineer"),
    ("ISL-6103", "the low voltage board of TX-633, Weir Lane", True, False, 2, "the utility's control engineer"),
    ("ISL-6104", "the 11 kV line at pole 2, Cooper's Yard", True, True, 1, "the utility's control engineer"),
    ("ISL-6105", "FUS-1121, Saltings Road", True, True, 1, "the utility's control engineer"),
]

# request id, contractor, work, place, voltage, starts in days, points of isolation (point, isolation id or None),
# permit holder, workers, competencies the work needs, method statement (reference, approved)
REQUESTS = [
    ("PRQ-5101", "Hatherby Line Services", "Replace the cross-arms on poles 6 and 7", "Kiln Street, Marlow Reach", "11 kV", 5,
     [("FUS-1212, Kiln Street", "ISL-6101"), ("the 11 kV line at pole 8, Kiln Street", "ISL-6102")],
     "CW-1101", ["CW-1102", "CW-1103"], ["overhead line work", "first aid at work"], ("HLS-MS-0412", True)),
    ("PRQ-5102", "Brannock Cabling", "Joint a new low voltage cable onto the board of TX-633", "Weir Lane, Marlow Reach", "low voltage", 3,
     [("the low voltage board of TX-633, Weir Lane", "ISL-6103"), ("FUS-1222, Weir Lane", None)],
     "CW-1104", ["CW-1104"], ["cable jointing"], ("BC-MS-0087", True)),
    ("PRQ-5103", "Orrin Tree and Line", "Cut back trees from the 11 kV line", "Cooper's Yard, Marlow Reach", "11 kV", 4,
     [("the 11 kV line at pole 2, Cooper's Yard", "ISL-6104")],
     "CW-1105", ["CW-1106", "CW-1107"], ["tree work near live lines", "chainsaw use"], ("OTL-MS-0219", True)),
    ("PRQ-5104", "Saltings Electrical", "Replace the fuse carrier at FUS-1121", "Saltings Road, Port Ilvane", "11 kV", 6,
     [("FUS-1121, Saltings Road", "ISL-6105")],
     "CW-1108", ["CW-1108", "CW-1109"], ["overhead line work"], ("SE-MS-0033", True)),
]


def build_assets_permits(today: date) -> dict:
    workers = {wid: {"id": wid, "name": n, "employer": e,
                     "cards": [{"competency": c, "card_number": no, "expires_on": d_ahead(today, days)} for c, no, days in cards]}
               for wid, n, e, cards in WORKERS}
    isolations = {iid: {"id": iid, "point": p, "locked_off": lk, "earthed": ea, "applied_on": d_ago(today, days), "applied_by": by}
                  for iid, p, lk, ea, days, by in ISOLATIONS}
    requests = {}
    for rid, firm, work, place, volts, days, points, holder, crew, needs, (ms, ok) in REQUESTS:
        requests[rid] = {"id": rid, "status": "awaiting check", "contractor": firm, "work": work, "place": place, "voltage": volts,
                         "received_on": d_ago(today, 2), "planned_start": d_ahead(today, days),
                         "points_of_isolation": [{"point": p, "isolation_id": i} for p, i in points],
                         "permit_holder_id": holder, "worker_ids": list(crew), "competencies_needed": list(needs),
                         "method_statement": {"reference": ms, "approved_by_the_utility": ok}}
    rules = {i: {"id": i, "title": t, "what_is_checked": w} for i, t, w in RULES}
    return {"am_permit_requests": requests, "am_isolations": isolations, "am_contractor_workers": workers, "am_permit_rules": rules}


def counts(d: dict) -> dict:
    return {"permit requests awaiting check": sum(1 for r in d.get("am_permit_requests", {}).values() if r.get("status") == "awaiting check")}

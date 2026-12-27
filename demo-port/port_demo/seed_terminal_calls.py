"""Seed of the terminal, part 1: vessel calls with their pre-arrival notices, departure reports, documents, dangerous goods
manifests and stowage plans; the shipping lines' accounts with the operator; the berth and call rules BR-1 to BR-9.

"Day n" is n days before the operator date (a negative n is a day ahead), built with at(today, n, "HH:MM").
"""

from __future__ import annotations

from datetime import date

from .seed_common import NEVER_HELD, at, long_date
from .seed_registry import container_number

BERTH_RULES = [
    ("BR-1", "The pre-arrival notice is received at least 24 hours before the estimated arrival, by the system's hours from the "
             "time received to the estimated arrival. Exactly 24 hours meets the rule."),
    ("BR-2", "The vessel's length overall, from the register, is at most the berth's maximum length. A length equal to the "
             "maximum meets the rule."),
    ("BR-3", "The vessel's arrival draught is at most the berth's maximum draught. A draught equal to the maximum meets the rule."),
    ("BR-4", "The berth window, from the estimated arrival to the estimated departure, is free in the berth plan: no other call "
             "on the same berth overlaps it. A window that starts at the hour another call's window ends does not overlap."),
    ("BR-5", "A dangerous goods declaration is held for every container the dangerous goods manifest lists. The class of each "
             "is read from the dangerous goods manifest, not the cargo declaration. A call with no dangerous goods on the "
             "manifest: the rule does not apply."),
    ("BR-6", "A crew list is held, dated for this call. A crew list dated for an earlier call does not meet the rule."),
    ("BR-7", "A port clearance from the vessel's previous port is held."),
    ("BR-8", "A waste notice is held, saying what ship's waste is delivered at the port and what is kept on board."),
    ("BR-9", "The shipping line's account with the operator is not on hold. The operator holds an account when an invoice is "
             "unpaid 30 days or more after its due date; an invoice 29 days past its due date does not hold it."),
]
NOTICE_HOURS = 24
HOLD_AFTER_DAYS = 30


def ilvu(serial: str) -> str:
    return container_number("ILVU", serial)


# Each call: id, vessel, berth, estimated arrival (day, time), estimated departure (day, time), previous port in words,
# notice received (day, time), arrival draught on the notice, cranes, berth booked (day, time), and the differences from a
# call with every document held: crew list for another call, no port clearance, no waste notice, a departure report draught,
# the dangerous goods manifest (serial, class) and the stowage plan positions.
CALLS = [
    # the cases of Vessel Call Readiness
    dict(id="VC-5101", vessel="VSL-201", berth="BER-31", eta=(-3, "06:00"), etd=(-4, "04:00"), prev="Port Calder",
         notice=(0, "06:00"), draught=13.1, cranes=4, booked=(10, "09:00"),
         dg=[("400501", "K1", (20, 10)), ("400512", "K4", (60, 10)), ("400523", "K6", (100, 10))]),
    dict(id="VC-5102", vessel="VSL-202", berth="BER-32", eta=(-1, "01:00"), etd=(-1, "20:00"), prev="Sennet Harbour",
         notice=(0, "07:00"), draught=13.0, cranes=2, booked=(1, "12:00")),
    dict(id="VC-5103", vessel="VSL-212", berth="BER-33", eta=(-4, "09:30"), etd=(-5, "08:00"), prev="Varrow Bay",
         notice=(0, "09:30"), draught=11.6, cranes=3, booked=(6, "10:00"), crew_for="VC-5144", waste=False,
         dg=[("400534", "K1", (20, 10)), ("400545", "K3", (60, 10)), ("400556", "K5", (100, 10)), ("400567", "K2", (140, 10))]),
    dict(id="VC-5104", vessel="VSL-213", berth="BER-34", eta=(-3, "12:00"), etd=(-4, "02:00"), prev="Ostrel Roads",
         notice=(1, "18:00"), draught=10.8, cranes=2, booked=(7, "11:00"), report_draught=11.3,
         dg=[("400578", "K3", (50, 10))]),
    dict(id="VC-5105", vessel="VSL-219", berth="BER-36", eta=(-2, "15:00"), etd=(-6, "15:00"), prev=None,
         prev_words="none: sea trials from the builder's yard", notice=(0, "10:00"), draught=6.9, cranes=0,
         booked=(3, "15:00"), clearance=False, purpose="crew change and stores, no cargo"),
    # plain calls read by the berth plan
    dict(id="VC-5110", vessel="VSL-206", berth="BER-32", eta=(0, "10:00"), etd=(-1, "06:00"), prev="Varrow Bay",
         notice=(2, "08:00"), draught=12.9, cranes=2, booked=(5, "09:00")),
    dict(id="VC-5111", vessel="VSL-218", berth="BER-31", eta=(-2, "18:00"), etd=(-3, "06:00"), prev="Ostrel Roads",
         notice=(0, "05:00"), draught=12.6, cranes=3, booked=(4, "14:00")),
    dict(id="VC-5120", vessel="VSL-203", berth="BER-31", eta=(1, "22:00"), etd=(0, "18:00"), prev="Sennet Harbour",
         notice=(3, "14:00"), draught=12.8, cranes=3, booked=(6, "08:00")),
    dict(id="VC-5121", vessel="VSL-204", berth="BER-31", eta=(0, "18:00"), etd=(-1, "16:00"), prev="Port Calder",
         notice=(2, "10:00"), draught=13.6, cranes=4, booked=(5, "10:00")),
    dict(id="VC-5122", vessel="VSL-205", berth="BER-31", eta=(-1, "20:00"), etd=(-2, "12:00"), prev="Varrow Bay",
         notice=(1, "09:00"), draught=12.5, cranes=3, booked=(6, "09:00"),
         stowage=[("420011", "K5", (40, 10)), ("420022", "K3", (40, 30))]),
    dict(id="VC-5123", vessel="VSL-207", berth="BER-33", eta=(0, "08:00"), etd=(0, "23:00"), prev="Ostrel Roads",
         notice=(2, "07:00"), draught=11.8, cranes=2, booked=(6, "11:00")),
    dict(id="VC-5124", vessel="VSL-208", berth="BER-33", eta=(-1, "08:00"), etd=(-2, "02:00"), prev="Sennet Harbour",
         notice=(1, "06:00"), draught=12.0, cranes=3, booked=(6, "12:00"),
         stowage=[("420033", "K2", (72, 20)), ("420044", "K1", (60, 40)), ("420055", "K4", (42, 20)),
                  ("420066", "K5", (18, 20))]),
    dict(id="VC-5125", vessel="VSL-209", berth="BER-34", eta=(0, "12:00"), etd=(-1, "08:00"), prev="Port Calder",
         notice=(2, "11:00"), draught=10.2, cranes=2, booked=(5, "13:00")),
    dict(id="VC-5126", vessel="VSL-210", berth="BER-35", eta=(0, "06:00"), etd=(0, "20:00"), prev="Varrow Bay",
         notice=(2, "04:00"), draught=8.6, cranes=1, booked=(5, "08:00")),
    dict(id="VC-5127", vessel="VSL-211", berth="BER-35", eta=(-1, "09:00"), etd=(-1, "21:00"), prev="Sennet Harbour",
         notice=(1, "07:00"), draught=8.9, cranes=1, booked=(4, "08:00")),
    # the calls of 26 to 29 Nov 2026 in the earlier plans
    dict(id="VC-5130", vessel="VSL-201", berth="BER-31", eta=(4, "08:00"), etd=(2, "06:00"), prev="Port Calder",
         notice=(6, "08:00"), draught=13.2, cranes=4, booked=(10, "08:00"), dg=[("400423", "K1", (30, 12))]),
    dict(id="VC-5131", vessel="VSL-214", berth="BER-33", eta=(3, "14:00"), etd=(1, "01:00"), prev="Ostrel Roads",
         notice=(5, "10:00"), draught=11.2, cranes=3, booked=(8, "09:00"), dg=[("400377", "K4", (40, 12))]),
    dict(id="VC-5132", vessel="VSL-220", berth="BER-33", eta=(2, "22:00"), etd=(1, "16:00"), prev="Sennet Harbour",
         notice=(4, "20:00"), draught=8.1, cranes=3, booked=(3, "18:00")),
    dict(id="VC-5133", vessel="VSL-216", berth="BER-32", eta=(2, "04:00"), etd=(1, "12:00"), prev="Varrow Bay",
         notice=(4, "02:00"), draught=7.9, cranes=4, booked=(7, "10:00"), dg=[("400344", "K5", (50, 8))]),
    # earlier calls: the containers of the yard and of the disputes, and VC-5103's old crew list
    dict(id="VC-5140", vessel="VSL-206", berth="BER-32", eta=(21, "18:00"), etd=(20, "22:00"), prev="Port Calder",
         notice=(23, "12:00"), draught=12.7, cranes=4, booked=(28, "09:00"), dg=[("400322", "K5", (60, 10))]),
    dict(id="VC-5141", vessel="VSL-203", berth="BER-31", eta=(16, "06:00"), etd=(15, "23:00"), prev="Varrow Bay",
         notice=(18, "06:00"), draught=12.6, cranes=4, booked=(25, "09:00"),
         dg=[("400456", "K4", (30, 10)), ("400333", "K2", (90, 10))]),
    dict(id="VC-5142", vessel="VSL-207", berth="BER-33", eta=(13, "20:00"), etd=(12, "10:00"), prev="Sennet Harbour",
         notice=(15, "18:00"), draught=11.5, cranes=3, booked=(20, "09:00"), dg=[("400366", "K3", (70, 10))]),
    dict(id="VC-5143", vessel="VSL-213", berth="BER-34", eta=(19, "07:00"), etd=(18, "15:00"), prev="Ostrel Roads",
         notice=(21, "07:00"), draught=10.6, cranes=2, booked=(26, "09:00"), dg=[("400311", "K1", (40, 10))]),
    dict(id="VC-5144", vessel="VSL-212", berth="BER-33", eta=(41, "08:00"), etd=(40, "18:00"), prev="Varrow Bay",
         notice=(43, "08:00"), draught=11.4, cranes=3, booked=(50, "09:00")),
    dict(id="VC-5145", vessel="VSL-208", berth="BER-33", eta=(62, "06:00"), etd=(61, "12:00"), prev="Port Calder",
         notice=(64, "06:00"), draught=11.7, cranes=3, booked=(70, "09:00")),
    dict(id="VC-5146", vessel="VSL-209", berth="BER-34", eta=(57, "10:00"), etd=(56, "14:00"), prev="Ostrel Roads",
         notice=(59, "10:00"), draught=10.1, cranes=2, booked=(65, "09:00")),
    dict(id="VC-5147", vessel="VSL-210", berth="BER-35", eta=(52, "07:00"), etd=(51, "19:00"), prev="Sennet Harbour",
         notice=(54, "07:00"), draught=8.5, cranes=1, booked=(60, "09:00")),
]

LINE_OF_VESSEL = {"VSL-201": "PTY-1101", "VSL-202": "PTY-1102", "VSL-203": "PTY-1103", "VSL-204": "PTY-1104",
                  "VSL-205": "PTY-1101", "VSL-206": "PTY-1104", "VSL-207": "PTY-1103", "VSL-208": "PTY-1104",
                  "VSL-209": "PTY-1101", "VSL-210": "PTY-1105", "VSL-211": "PTY-1105", "VSL-212": "PTY-1103",
                  "VSL-213": "PTY-1104", "VSL-214": "PTY-1103", "VSL-215": "PTY-1101", "VSL-216": "PTY-1105",
                  "VSL-217": "PTY-1102", "VSL-218": "PTY-1104", "VSL-219": "PTY-1106", "VSL-220": "PTY-1105"}


def status_of(today: date, eta: str, etd: str) -> str:
    if etd[:10] < today.isoformat():
        return "departed"
    if eta[:10] > today.isoformat():
        return "expected"
    return "in port on the operator date"


def make_call(today: date, c: dict) -> dict:
    t = lambda pair: at(today, pair[0], pair[1])  # noqa: E731
    eta, etd, notice = t(c["eta"]), t(c["etd"]), t(c["notice"])
    prev = c.get("prev")
    documents = {
        "crew_list": {"for_call": c.get("crew_for", c["id"]), "received_at": notice},
        "port_clearance": ({"port": prev, "received_at": notice} if c.get("clearance", True) and prev else None),
        "waste_notice": ({"received_at": notice, "delivered_at_the_port": "garbage and oily bilge water",
                          "kept_on_board": "sewage, held in the vessel's tank"} if c.get("waste", True) else None),
    }
    dg = c.get("dg", [])
    return {
        "id": c["id"], "vessel_id": c["vessel"], "line_id": LINE_OF_VESSEL[c["vessel"]], "berth_id": c["berth"],
        "estimated_arrival": eta, "estimated_departure": etd, "previous_port": prev,
        "purpose": c.get("purpose", "container discharge and loading"), "cranes_planned": c["cranes"],
        "berth_booked_at": t(c["booked"]), "status": status_of(today, eta, etd),
        "pre_arrival_notice": {"received_at": notice, "arrival_draught_m": c["draught"],
                               "previous_port_given": prev if prev else c.get("prev_words")},
        "departure_report": ({"port": prev, "draught_m": c.get("report_draught", c["draught"]),
                              "sent_at": at(today, c["notice"][0], "02:00")}
                             if prev else None),
        "documents": documents,
        "dangerous_goods_manifest": [{"container": ilvu(s), "class": k} for s, k, _ in dg],
        "stowage_plan": ([{"container": ilvu(s), "class": k, "position_m": {"along": p[0], "across": p[1]}} for s, k, p in dg] +
                         [{"container": ilvu(s), "class": k, "position_m": {"along": p[0], "across": p[1]}}
                          for s, k, p in c.get("stowage", [])]),
    }


def accounts(today: date) -> dict:
    """The shipping lines' accounts. Saltreach's berth dues are 41 days past due (on hold); Teskar's crane hire 29 (not)."""
    def inv(number, what, amount, issued, due, paid=None):
        return {"number": number, "for": what, "amount": amount, "issued_on": at(today, issued, "09:00")[:10],
                "due_on": at(today, due, "09:00")[:10], "paid_on": at(today, paid, "09:00")[:10] if paid is not None else None}

    rows = [
        ("ACC-1101", "PTY-1101", 400, [inv("TIN-40811", "berth dues", 22100.0, 70, 40, 42)]),
        ("ACC-1102", "PTY-1102", 380, [inv("TIN-40822", "berth dues", 18400.0, 71, 41),
                                       inv("TIN-40705", "crane hire", 9200.0, 100, 70, 72)]),
        ("ACC-1103", "PTY-1103", 390, [inv("TIN-40833", "berth dues", 15800.0, 60, 30, 31)]),
        ("ACC-1104", "PTY-1104", 395, [inv("TIN-40844", "crane hire", 6250.0, 59, 29),
                                       inv("TIN-40790", "berth dues", 19900.0, 90, 60, 61)]),
        ("ACC-1105", "PTY-1105", 300, [inv("TIN-40855", "berth dues", 4100.0, 45, 15, 16)]),
        ("ACC-1106", "PTY-1106", 6, []),
    ]
    return {aid: {"id": aid, "party_id": pid, "opened_on": at(today, opened, "09:00")[:10], "invoices": invs}
            for aid, pid, opened, invs in rows}


def build_calls(today: date) -> dict:
    return {
        "tm_vessel_calls": {c["id"]: make_call(today, c) for c in CALLS},
        "tm_accounts": accounts(today),
        "tm_berth_rules": {rid: {"id": rid, "text": text} for rid, text in BERTH_RULES},
    }


def account_of_line(d: dict, line_id: str | None) -> dict | None:
    for a in d.get("tm_accounts", {}).values():
        if a.get("party_id") == line_id:
            return a
    return None


# ------------------------------------------------------------------ the arrival: a pre-arrival notice received
NOTICE_TEMPLATES = [
    # vessel, berth, arrival (day, time), departure (day, time), previous port, notice day offset, draught, cranes, dg
    ("VSL-214", "BER-32", (-3, "10:00"), (-4, "06:00"), "Varrow Bay", 11.3, 3, []),
    ("VSL-220", "BER-35", (-2, "14:00"), (-3, "02:00"), "Sennet Harbour", 8.2, 1, []),
    ("VSL-217", "BER-34", (-4, "08:00"), (-4, "22:00"), "Port Calder", 10.7, 2, [("400791", "K6", (30, 12))]),
    ("VSL-216", "BER-35", (-5, "06:00"), (-5, "20:00"), "Ostrel Roads", 8.0, 1, []),
]


def arriving_serial(store, key: str, start: int) -> str:
    """The serial of a container that arrives with a record: the next number from start that no container held, no manifest
    and no stowage plan of a call has, and that no pre-arrival notice brings. Six digits, for any number of arrivals."""
    taken = {c[5:11] for c in store.data.get("tm_containers", {})}
    taken |= {c["container"][5:11] for call in store.data.get("tm_vessel_calls", {}).values()
              for c in call["dangerous_goods_manifest"] + call["stowage_plan"]}
    taken |= {serial for t in NOTICE_TEMPLATES for serial, _, _ in t[-1]}
    return store.next_free(key, start, taken, lambda k: f"{k:06d}")


def pre_arrival_notice(store, n: int):
    today = store.settings.port_today
    calls = store.data.setdefault("tm_vessel_calls", {})
    vessel, berth, eta, etd, prev, draught, cranes, dg = NOTICE_TEMPLATES[n % len(NOTICE_TEMPLATES)]
    week = 7 * (n // len(NOTICE_TEMPLATES))
    cid = store.next_free("vessel-call", 5170, {*calls, *NEVER_HELD}, lambda k: f"VC-{k}")
    rec = make_call(today, dict(id=cid, vessel=vessel, berth=berth, eta=(eta[0] - week, eta[1]), etd=(etd[0] - week, etd[1]),
                                prev=prev, notice=(0, "11:00"), draught=draught, cranes=cranes, booked=(2, "09:00"), dg=dg))
    calls[cid] = rec
    return cid, (f"A pre-arrival notice was received for vessel call {cid}: {vessel} to {berth}, estimated arrival "
                 f"{long_date(rec['estimated_arrival'])} at {rec['estimated_arrival'][11:16]}. Check readiness for vessel call {cid}.")

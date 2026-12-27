"""Seed of the terminal, part 4: customer contracts with their free time, the containers of the demurrage and detention
disputes with their gate records and holds, the terminal closures, the dispute cases with the invoice and the customer's
claim, and the charge rules DD-1 to DD-9 with the tariff.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import MERIDIA_HOLIDAYS, NEVER_HELD, at, long_date, usd
from .seed_registry import container_number
from .seed_terminal_calls import arriving_serial, make_call

CHARGE_RULES = [
    ("DD-1", "Demurrage runs on a full import container inside the terminal. Its days are the calendar days from the day after "
             "the actual discharge to the day of gate-out, both included. Free time starts on the day after discharge, whatever "
             "the hour of discharge."),
    ("DD-2", "Detention runs on the container outside the terminal. Its days are the calendar days from the day after gate-out "
             "to the day of the empty return, both included."),
    ("DD-3", "The free days are the customer's contract's, for demurrage and for detention. Days not counted under DD-4 and DD-5 "
             "are taken out first; the free days are then used from the first day left. Chargeable days are the days left after "
             "the free days, and never fewer than none."),
    ("DD-4", "For demurrage, a day is not counted when the terminal was closed at any time that day (by the closure record), or "
             "when the container was under a customs hold or a terminal hold at any time that day. A day with two reasons is "
             "taken out once."),
    ("DD-5", "A public holiday of Meridia counts or does not count as the contract says. Where the contract says nothing about "
             "public holidays, the rules are silent, and the system gives the figures both ways."),
    ("DD-6", "Demurrage per chargeable day, by the chargeable day's number: days 1 to 5, days 6 to 10, day 11 and after. A 20 ft "
             "container USD 40, 75, 120; a 40 ft container USD 80, 150, 240."),
    ("DD-7", "Detention per chargeable day: days 1 to 5, day 6 and after. A 20 ft container USD 25, 50; a 40 ft container USD 50, "
             "100."),
    ("DD-8", "The gate-out time is the terminal's gate records: the gate transaction record and the gate camera record. Where "
             "they give different times, both stand."),
    ("DD-9", "The reply to the customer states the system's figures and the rule behind each difference from the invoice and "
             "from the claim. It promises no waiver, credit or new invoice; those are the commercial manager's."),
]
# (first chargeable day number of the band, price) for each size
DEMURRAGE_TARIFF = {"20 ft": [(1, 40), (6, 75), (11, 120)], "40 ft": [(1, 80), (6, 150), (11, 240)]}
DETENTION_TARIFF = {"20 ft": [(1, 25), (6, 50)], "40 ft": [(1, 50), (6, 100)]}
COMMERCIAL_MANAGER = "Talia Vossberg"

CONTRACTS = [
    # customer, demurrage free days, detention free days, public holidays (counted, not counted, or None: says nothing)
    ("PTY-1112", 5, 4, "counted"), ("PTY-1114", 4, 4, "not counted"), ("PTY-1116", 3, 3, "counted"),
    ("PTY-1118", 5, 5, None), ("PTY-1117", 7, 5, "counted"), ("PTY-1119", 5, 5, "not counted"), ("PTY-1120", 6, 4, "counted"),
    ("PTY-1135", 5, 4, "counted"), ("PTY-1136", 4, 4, "counted"), ("PTY-1137", 5, 5, "not counted"),
    ("PTY-1138", 4, 3, "counted"), ("PTY-1139", 4, 4, "counted"), ("PTY-1140", 5, 4, "not counted"),
]


def contract_words(dem: int, det: int, holidays: str | None) -> str:
    base = f"Demurrage free time {dem} calendar days; detention free time {det} calendar days."
    if holidays == "counted":
        return base + " Public holidays count as days of free time and as chargeable days."
    if holidays == "not counted":
        return base + " Public holidays of Meridia are not counted."
    return base


def ilvu(serial: str) -> str:
    return container_number("ILVU", serial)


def gate_out(today: date, n: int, hm: str, camera: tuple | None = None) -> list[dict]:
    """The two gate records of a gate-out: the gate transaction record, and the gate camera record (the same time unless given)."""
    cam = camera or (n, hm)
    return [{"event": "gate out", "at": at(today, n, hm), "call_id": None, "record": "gate transaction record"},
            {"event": "gate out", "at": at(today, cam[0], cam[1]), "call_id": None, "record": "gate camera record"}]


def box(today, serial, size, customer, call, discharged, out=None, camera=None, empty=None, holds=()):
    events = [{"event": "discharged", "at": at(today, discharged[0], discharged[1]), "call_id": call, "record": "crane record"}]
    if out:
        events += gate_out(today, out[0], out[1], camera)
    if empty:
        events.append({"event": "empty returned", "at": at(today, empty[0], empty[1]), "call_id": None, "depot_id": empty[2],
                       "record": "depot receipt"})
    return {"id": ilvu(serial), "size": size, "kind": "dry", "full": True, "direction": "import", "customer_id": customer,
            "call_id": call, "dangerous_goods": None, "yard": None, "events": events, "holds": list(holds)}


def hold(today, kind, reason, placed, lifted, check=None) -> dict:
    out = {"kind": kind, "for": reason, "placed_at": at(today, placed[0], placed[1]),
           "lifted_at": at(today, lifted[0], lifted[1]) if lifted else None}
    if check:
        out["check_record"] = {"done_at": at(today, check[0], check[1]), "finding": check[2]}
    return out


def stay_back(today: date) -> int:
    """How many days further back the stay of DND-5304 lies than its days on the page: none where a public holiday falls in
    the days left to count, 16 to 7 days back; otherwise the fewest that bring one into them. The stay then has a vessel call
    and a terminal closure of its own (VC-5148, TCL-10), 18 and 17 days back of it. It starts after the days of VC-5143 and
    TCL-11, and its closure falls in the days of no other dispute (60 to 44 days back)."""
    back = 0
    while not holidays_in(today, back + 16, back + 7) or 0 < back < 11 or 44 <= back + 17 <= 60:
        back += 1
    return back


def containers(today: date) -> list[dict]:
    back = stay_back(today)
    return [
        box(today, "410201", "40 ft", "PTY-1112", "VC-5140", (20, "14:30"), out=(2, "10:15"),
            holds=[hold(today, "terminal hold", "seal check", (18, "09:00"), (9, "11:00"), (18, "15:40", "no finding"))]),
        box(today, "410212", "20 ft", "PTY-1114", "VC-5141", (15, "22:10"), out=(3, "09:00")),
        box(today, "410223", "20 ft", "PTY-1114", "VC-5141", (15, "22:10"), out=(3, "13:30")),
        box(today, "410234", "40 ft", "PTY-1116", "VC-5142", (12, "06:40"), out=(6, "23:52"), camera=(5, "00:07"),
            empty=(1, "15:00", "DEP-53")),
        box(today, "410245", "20 ft", "PTY-1118", "VC-5148" if back else "VC-5143", (back + 18, "11:00"),
            out=(back + 7, "14:20")),
        box(today, "410256", "20 ft", "PTY-1117", "VC-5145", (61, "10:00"), out=(50, "09:30")),
        box(today, "410267", "40 ft", "PTY-1119", "VC-5146", (56, "12:00"), out=(47, "11:00")),
        box(today, "410278", "20 ft", "PTY-1120", "VC-5147", (51, "15:00"), out=(44, "08:40"), empty=(39, "16:00", "DEP-51")),
    ]


def invoice(today, number, issued, lines) -> dict:
    lines = [{"container": ilvu(s), "charge": charge, "chargeable_days": days, "amount": amount} for s, charge, days, amount in lines]
    return {"number": number, "issued_on": at(today, issued, "09:00")[:10], "lines": lines,
            "total": float(sum(x["amount"] for x in lines))}


def holidays_in(today: date, first: int, last: int) -> list[date]:
    """The public holidays of Meridia from the day first to the day last, both counted back from the operator date."""
    days = [today - timedelta(days=n) for n in range(first, last - 1, -1)]
    return [x for x in days if (x.month, x.day) in MERIDIA_HOLIDAYS]


def billed(today: date, serial: str, discharged: int, out: int, size: str, free: int) -> tuple[str, str, int, float]:
    """An invoice line of demurrage as the contract gives it, where public holidays are not counted and no closure or hold
    falls in the days: the days from the day after discharge to gate-out, less the holidays and the free days, priced by band."""
    days = discharged - out - len(holidays_in(today, discharged - 1, out)) - free
    bands = DEMURRAGE_TARIFF[size]
    return serial, "demurrage", days, float(sum(next(p for first, p in reversed(bands) if n >= first)
                                                for n in range(1, days + 1)))


def day_claimed(today: date) -> str:
    """What the customer of DND-5304 says of one day it was charged for: the public holiday in the days left to count."""
    back = stay_back(today)
    day = holidays_in(today, back + 16, back + 7)[0]
    return f"{long_date(day.isoformat())} was {MERIDIA_HOLIDAYS[(day.month, day.day)]}"


def cases(today: date) -> list[dict]:
    coffee = billed(today, "410267", 56, 47, "40 ft", 5)  # the bill of DND-5311
    sent = lambda n, text: {"sent_by": COMMERCIAL_MANAGER, "role": "commercial manager",  # noqa: E731
                            "sent_on": at(today, n, "15:00")[:10], "draft_version": 1, "approval_note": "Approved.", "text": text}
    return [
        dict(id="DND-5301", customer_id="PTY-1112", charge="demurrage", containers=[ilvu("410201")], status="open",
             invoice=invoice(today, "DDI-9301", 1, [("410201", "demurrage", 13, 1870.0)]),
             claim={"received_at": at(today, 1, "11:20"), "amount": 240.0,
                    "words": f"The container sat under your hold from {long_date(at(today, 18, '09:00'))} to "
                             f"{long_date(at(today, 9, '11:00'))} and we could not collect it. We accept the days after. "
                             "The charge should be USD 240."}, replies_sent=[]),
        dict(id="DND-5302", customer_id="PTY-1114", charge="demurrage", containers=[ilvu("410212"), ilvu("410223")],
             status="open",
             invoice=invoice(today, "DDI-9302", 2, [billed(today, s, 15, 3, "20 ft", 4) for s in ("410212", "410223")]),
             claim={"received_at": at(today, 1, "14:05"), "amount": 400.0,
                    "words": "Free time should not count Saturdays and Sundays. The charge should be USD 400."}, replies_sent=[]),
        dict(id="DND-5303", customer_id="PTY-1116", charge="demurrage and detention", containers=[ilvu("410234")],
             status="open",
             invoice=invoice(today, "DDI-9303", 1, [("410234", "demurrage", 4, 320.0), ("410234", "detention", 1, 50.0)]),
             claim={"received_at": at(today, 0, "08:40"), "amount": 340.0,
                    "words": f"The container left on {long_date(at(today, 6, '23:52'))} before midnight. The charge should "
                             "be USD 340."}, replies_sent=[]),
        dict(id="DND-5304", customer_id="PTY-1118", charge="demurrage", containers=[ilvu("410245")], status="open",
             invoice=invoice(today, "DDI-9304", stay_back(today) + 4, [("410245", "demurrage", 5, 200.0)]),
             claim={"received_at": at(today, 2, "10:15"), "amount": 160.0,
                    "words": f"{day_claimed(today)} and should not count. The charge should be USD 160."},
             replies_sent=[]),
        dict(id="DND-5310", customer_id="PTY-1117", charge="demurrage", containers=[ilvu("410256")], status="answered",
             invoice=invoice(today, "DDI-9310", 48, [("410256", "demurrage", 4, 160.0)]),
             claim={"received_at": at(today, 45, "10:00"), "amount": 120.0,
                    "words": "We count three chargeable days, not four. The charge should be USD 120."},
             replies_sent=[sent(40, "The charge stands at USD 160.00 for 4 chargeable days under DD-1 and DD-3.")]),
        dict(id="DND-5311", customer_id="PTY-1119", charge="demurrage", containers=[ilvu("410267")], status="answered",
             invoice=invoice(today, "DDI-9311", 45, [coffee]),
             claim={"received_at": at(today, 41, "10:00"), "amount": coffee[3],
                    "words": f"Please confirm how the {('three', 'four')[coffee[2] - 3]} days were counted."},
             replies_sent=[sent(36, f"The {coffee[2]} chargeable days and {usd(coffee[3])} are worked out under DD-1, DD-3 and DD-6.")]),
        dict(id="DND-5312", customer_id="PTY-1120", charge="demurrage and detention", containers=[ilvu("410278")],
             status="answered",
             invoice=invoice(today, "DDI-9312", 36, [("410278", "demurrage", 1, 40.0), ("410278", "detention", 1, 25.0)]),
             claim={"received_at": at(today, 33, "10:00"), "amount": 25.0,
                    "words": "We returned the empty within the free time. The charge should be USD 25 at most."},
             replies_sent=[sent(30, "Detention is 5 days with 4 free under DD-2 and DD-3: 1 chargeable day, USD 25.00.")]),
    ]


def closures(today: date) -> dict:
    back = stay_back(today)
    rows = [("TCL-10", back + 17)] if back else []
    return {i: {"id": i, "from": at(today, n, "02:00"), "to": at(today, n, "09:00"), "reason": "high winds"}
            for i, n in rows + [("TCL-11", 17)]}


def stay_calls(today: date) -> dict:
    """The vessel call of the stay of DND-5304, where the stay lies further back than VC-5143."""
    back = stay_back(today)
    if not back:
        return {}
    return {"VC-5148": make_call(today, dict(
        id="VC-5148", vessel="VSL-213", berth="BER-34", eta=(back + 19, "07:00"), etd=(back + 18, "15:00"), prev="Ostrel Roads",
        notice=(back + 21, "07:00"), draught=10.6, cranes=2, booked=(back + 26, "09:00")))}


def build_dnd(today: date) -> dict:
    return {
        "tm_contracts": {f"CTR-{c[0][4:]}": {"id": f"CTR-{c[0][4:]}", "customer_id": c[0], "demurrage_free_days": c[1],
                                             "detention_free_days": c[2], "public_holidays": c[3],
                                             "words": contract_words(c[1], c[2], c[3])} for c in CONTRACTS},
        "tm_closures": closures(today),
        "tm_dispute_cases": {c["id"]: c for c in cases(today)},
        "tm_charge_rules": {rid: {"id": rid, "text": text} for rid, text in CHARGE_RULES},
        "dnd_containers": containers(today), "dnd_calls": stay_calls(today),
    }


def contract_of(d: dict, customer_id: str | None) -> dict | None:
    """The contract of a customer, by its party id, or by the contract's own id."""
    raw = str(customer_id or "")
    return d.get("tm_contracts", {}).get(f"CTR-{raw[4:]}" if raw.startswith("PTY-") else raw)


# ------------------------------------------------------------------ the arrival: a customer disputes a charge
DND_TEMPLATES = [
    # customer, size, discharging call, discharged (day, time), gate-out (day, time), hold or None, words, claimed amount,
    # invoice chargeable days and amount
    ("PTY-1135", "20 ft", "VC-5142", (12, "07:30"), (4, "09:00"), None,
     "We collected the container as soon as we could. The charge should be USD 40.", 40.0, 3, 120.0),
    ("PTY-1139", "40 ft", "VC-5141", (15, "22:40"), (5, "10:00"), ("customs hold", "documents check", (13, "08:00"), (10, "16:00")),
     "The container was held by customs for days. Those days should not be charged.", 400.0, 6, 550.0),
]


def dd_dispute(store, n: int):
    today = store.settings.port_today
    cases_ = store.data.setdefault("tm_dispute_cases", {})
    boxes = store.data.setdefault("tm_containers", {})
    customer, size, call, dis, out, hld, words, claimed, days, amount = DND_TEMPLATES[n % len(DND_TEMPLATES)]
    cid = store.next_free("dispute-case", 5370, {*cases_, *NEVER_HELD}, lambda k: f"DND-{k}")
    serial = arriving_serial(store, "dispute-container", 410870)
    holds = [hold(today, hld[0], hld[1], hld[2], hld[3])] if hld else []
    rec = box(today, serial, size, customer, call, dis, out=out, holds=holds)
    boxes[rec["id"]] = rec
    cases_[cid] = dict(id=cid, customer_id=customer, charge="demurrage", containers=[rec["id"]], status="open",
                       invoice=invoice(today, f"DDI-{9300 + int(cid[4:]) - 5300}", 1, [(serial, "demurrage", days, amount)]),
                       claim={"received_at": at(today, 0, "09:00"), "amount": claimed, "words": words}, replies_sent=[])
    return cid, (f"A customer disputes a demurrage charge: case {cid} from {customer} on {rec['id']}, invoice "
                 f"{cases_[cid]['invoice']['number']}. Review demurrage and detention case {cid}.")

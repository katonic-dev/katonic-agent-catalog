"""Seed of the freight system, part 4: driver duty records DTY- with the drivers' logs, licences and medical certificates,
vehicle inspections and defects, and the fleet rules FL-1 to FL-9 (Driver Hours and Vehicle Check).

A driver's log is built from a few segments a case names (driving and other duty, each with its times) and the rest entries
that fill the time between them; a period the case leaves empty on purpose ("gap") holds no entry at all. Each entry is
entered at its end, the rest that runs to the planned start at its own start. A day of the check reads the records as they
stood at 05:00 on its date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at

CHECK_CLOCK = "05:00"
SAFETY_CATEGORIES = ["brakes", "tyres", "steering", "lights"]
FLEET_MANAGER = "the fleet manager"
MERIDIA_OFFICE = "the licensing office of Meridia"
CALVARO_OFFICE = "the licensing office of Calvaro"

FLEET_RULES = [
    ("FL-1", "A driver's driving time in the 24 hours up to 05:00 on the day of the check is at most 10 hours. Exactly 10 hours "
             "meets the rule."),
    ("FL-2", "A driver's driving time in the 7 days up to 05:00 on the day of the check is at most 56 hours. Exactly 56 hours "
             "meets the rule."),
    ("FL-3", "The daily rest before the planned start, the unbroken rest entries ending at the planned start, is at least 11 "
             "hours. Exactly 11 hours meets the rule."),
    ("FL-4", "A gap is a period of 30 minutes or more in the 7 days with no log entry. A gap is a question for the driver, not a "
             "breach: the system counts it as neither driving nor rest, and no rule is marked not met because of it. Where a "
             "rule's answer turns on the gap, the system gives the figure without and with it, and the row is a question. A "
             "period under 30 minutes is not a gap."),
    ("FL-5", "The driver holds a Meridia heavy goods licence in date on the day. A licence expiring on the day is in date."),
    ("FL-6", "The driver holds a medical certificate in date on the day. A certificate expiring on the day is in date."),
    ("FL-7", "A load of dangerous goods (a class of the class table) needs a driver trained for dangerous goods and a vehicle "
             "equipped for them."),
    ("FL-8", "The vehicle's next inspection is due on or after the day. An inspection due on the day is in date; a due date "
             "before the day is out of inspection."),
    ("FL-9", "An open defect (reported and not closed) on the vehicle is named. A defect in a safety category (brakes, tyres, "
             "steering, lights) is a safety point; another is recorded."),
]


def d_(n, hm1, hm2):
    return ("driving", n, hm1, hm2)


def o_(n, hm1, hm2):
    return ("other duty", n, hm1, hm2)


def g_(n, hm1, hm2):
    return ("gap", n, hm1, hm2)


# duty record, check day (days before the operator date), driver, vehicle, planned start, shipment, goods, class, the log:
# window 1 (the 24 hours up to 05:00) and windows 2 to 7, each a number of hours (a plain working day) or segments.
DUTIES = [
    ("DTY-7401", 0, "DRV-602", "VEH-707", "06:00", "SHP-7141", "solvent cleaner, flammable, QMILV to DEP-58", "K1",
     [d_(1, "06:00", "10:00"), o_(1, "10:00", "10:45"), d_(1, "10:45", "14:45"), o_(1, "14:45", "17:30")],
     [0, 7.5, 8, 7, 6.5, 7.5]),
    ("DTY-7402", 0, "DRV-603", "VEH-703", "07:00", "SHP-7142", "general freight, office furniture", None,
     [d_(1, "05:30", "10:00"), o_(1, "10:00", "10:45"), d_(1, "10:45", "14:15"), o_(1, "14:15", "15:00"),
      d_(1, "15:00", "17:00"), o_(1, "17:00", "18:00")],
     [0, 9, 8.5, 9, 8, 7]),
    ("DTY-7403", 0, "DRV-604", "VEH-704", "06:00", None, "general freight", None,
     [d_(1, "06:00", "10:30"), o_(1, "10:30", "11:15"), d_(1, "11:15", "15:45"), o_(1, "15:45", "19:00")],
     [8.75, 9.5, 10, 9, 6, 6]),
    ("DTY-7404", 0, "DRV-606", "VEH-713", "08:00", None, "general freight", None,
     [d_(1, "09:00", "13:00"), o_(1, "13:00", "13:45"), d_(1, "13:45", "17:45"), o_(1, "17:45", "19:30"),
      g_(1, "19:30", "22:00")],
     [0, 7, 7, 6.5, 8, 7]),
    ("DTY-7405", 0, "DRV-607", "VEH-705", "07:30", None, "general freight", None,
     [d_(1, "06:00", "10:00"), o_(1, "10:00", "10:45"), d_(1, "10:45", "14:15"), o_(1, "14:15", "17:30")],
     [0, [d_(3, "06:30", "10:30"), o_(3, "10:30", "11:15"), d_(3, "11:15", "12:10"), g_(3, "12:10", "12:30"),
          d_(3, "12:30", "15:35"), o_(3, "15:35", "16:05")], 8, 0, 8.5, 8]),
    ("DTY-7406", 0, "DRV-609", "VEH-714", "09:00", None, "general freight", None,
     [d_(1, "09:00", "12:00"), o_(1, "12:00", "12:45"), d_(1, "12:45", "15:45"), o_(1, "15:45", "18:00")],
     [0, 8, 8, 8, 8, 0]),
    ("DTY-7407", 0, "DRV-640", "VEH-715", "10:00", None, "general freight", None,
     [d_(1, "10:00", "12:30"), o_(1, "12:30", "13:15"), d_(1, "13:15", "15:45"), o_(1, "15:45", "18:00")],
     [0, 6, 6, 6.5, 6.5, 0]),
    # 29 Nov 2026
    ("DTY-7410", 1, "DRV-610", "VEH-714", "06:00", None, "general freight", None, 7, [0, 8, 8, 7.5, 7, 0]),
    ("DTY-7411", 1, "DRV-611", "VEH-708", "06:30", None, "general freight", None, 9, [8.5, 8, 9, 8, 7.5, 6]),
    ("DTY-7412", 1, "DRV-612", "VEH-706", "07:00", None, "general freight", None, 8, [0, 7, 7, 8, 6, 0]),
    # 28 Nov 2026
    ("DTY-7413", 2, "DRV-613", "VEH-711", "06:00", None, "general freight", None, 8,
     [[d_(4, "06:30", "10:30"), o_(4, "10:30", "11:15"), d_(4, "11:15", "12:30"), g_(4, "12:30", "13:45"),
       d_(4, "13:45", "15:30"), o_(4, "15:30", "16:00")], 8, 0, 8, 7, 6]),
    ("DTY-7414", 2, "DRV-601", "VEH-701", "07:00", None, "general freight", None, 7, [7, 0, 8, 8, 6, 0]),
    # 27 Nov 2026
    ("DTY-7415", 3, "DRV-614", "VEH-716", "06:00", None, "general freight", None, 8, [0, 7, 7, 8, 0, 6]),
    ("DTY-7416", 3, "DRV-605", "VEH-709", "07:00", "SHP-7131", "timber, QMILV to the customer's yard on Kiln Road", None, 6,
     [0, 8, 8, 7, 7, 0]),
]

# driver, licence (issuer, expires day), medical expires day; extra records
LICENCES = {"DRV-602": -400, "DRV-603": -700, "DRV-604": -520, "DRV-606": -610, "DRV-607": -15, "DRV-609": -450,
            "DRV-610": -380, "DRV-611": -900, "DRV-612": -300, "DRV-613": -665, "DRV-601": -720, "DRV-614": -480,
            "DRV-605": -560}
MEDICALS = {"DRV-602": -200, "DRV-603": -90, "DRV-604": -150, "DRV-606": -240, "DRV-607": -180, "DRV-609": 5,
            "DRV-610": -210, "DRV-611": -120, "DRV-612": -260, "DRV-613": -170, "DRV-601": -230, "DRV-614": -190,
            "DRV-605": -140, "DRV-640": -220}
INSPECTIONS = {"VEH-707": -20, "VEH-703": 0, "VEH-704": -60, "VEH-713": -45, "VEH-705": 2, "VEH-714": -30, "VEH-715": -100,
               "VEH-708": -50, "VEH-706": -70, "VEH-711": -80, "VEH-701": -40, "VEH-716": -10, "VEH-709": -90}


def _t(today: date, days_ago: int, hm: str) -> datetime:
    return datetime.fromisoformat(at(today, days_ago, hm))


def plain_day(today: date, window_day: int, hours: float) -> list[tuple]:
    """A plain working day of the window that starts at 05:00 on window_day: driving from 06:30 in two parts with a 45 minute
    break of other duty between them, and 30 minutes of other duty at the end."""
    minutes = int(round(hours * 60))
    if not minutes:
        return []
    first = (minutes // 2) // 15 * 15
    a = _t(today, window_day, "06:30")
    b = a + timedelta(minutes=first)
    c = b + timedelta(minutes=45)
    e = c + timedelta(minutes=minutes - first)
    return [("driving", a, b), ("other duty", b, c), ("driving", c, e), ("other duty", e, e + timedelta(minutes=30))]


def build_log(today: date, check_day: int, start_hm: str, window1, windows) -> list[dict]:
    segs: list[tuple] = []
    for k, spec in enumerate([window1] + list(windows), start=1):
        if isinstance(spec, list):
            segs += [(kind, _t(today, n, a), _t(today, n, b)) for kind, n, a, b in spec]
        else:
            segs += plain_day(today, check_day + k, spec)
    segs.sort(key=lambda s: s[1])
    cursor = _t(today, check_day + 8, CHECK_CLOCK)
    start = _t(today, check_day, start_hm)
    entries: list[list] = []

    def add(kind, a, b):
        if entries and kind == "rest" and entries[-1][0] == "rest" and entries[-1][2] == a:
            entries[-1][2] = b
        else:
            entries.append([kind, a, b])

    for kind, a, b in segs:
        if a > cursor:
            add("rest", cursor, a)
        if kind != "gap":
            add(kind, a, b)
        cursor = b
    if start > cursor:
        add("rest", cursor, start)
    out = []
    for i, (kind, a, b) in enumerate(entries):
        last = i == len(entries) - 1
        out.append({"kind": kind, "start": a.isoformat(timespec="minutes"), "end": b.isoformat(timespec="minutes"),
                    "entered_at": (a if last else b).isoformat(timespec="minutes")})
    return out


def build_fleet(today: date) -> dict:
    t = today
    duties, logs = {}, {}
    for did, day, driver, vehicle, start, sid, goods, klass, w1, rest in DUTIES:
        duties[did] = {"id": did, "date": at(t, day, "00:00")[:10], "driver_id": driver, "vehicle_id": vehicle,
                       "planned_start": at(t, day, start), "shipment_id": sid,
                       "load": {"goods": goods, "dangerous_goods_class": klass}}
        logs[f"LOG-{driver[4:]}"] = {"id": f"LOG-{driver[4:]}", "driver_id": driver,
                                     "entries": build_log(t, day, start, w1, rest)}
    docs = {}
    for driver, n in LICENCES.items():
        docs[f"LIC-{driver[4:]}"] = {"id": f"LIC-{driver[4:]}", "driver_id": driver, "kind": "heavy goods licence",
                                     "issuer": MERIDIA_OFFICE, "country": "Meridia", "expires_on": at(t, n, "00:00")[:10],
                                     "record": "the fleet file", "on_file_from": at(t, 400, "00:00")[:10]}
    docs["LIC-640"] = {"id": "LIC-640", "driver_id": "DRV-640", "kind": "heavy goods licence", "issuer": CALVARO_OFFICE,
                       "country": "Calvaro", "expires_on": at(t, -800, "00:00")[:10], "record": "the fleet file",
                       "on_file_from": at(t, 400, "00:00")[:10]}
    for driver, n in MEDICALS.items():
        docs[f"MED-{driver[4:]}"] = {"id": f"MED-{driver[4:]}", "driver_id": driver, "kind": "medical certificate",
                                     "issuer": "the occupational health clinic", "expires_on": at(t, n, "00:00")[:10],
                                     "record": "the copy in the fleet file", "on_file_from": at(t, 400, "00:00")[:10]}
    docs["MED-609-B"] = {"id": "MED-609-B", "driver_id": "DRV-609", "kind": "medical certificate",
                         "issuer": "the occupational health clinic", "expires_on": at(t, -360, "00:00")[:10],
                         "record": "a letter from the occupational health clinic", "dated": at(t, 3, "00:00")[:10],
                         "on_file_from": at(t, 3, "00:00")[:10],
                         "text": "The clinic confirms a renewed medical certificate for the driver."}
    inspections = {f"INS-{v[4:]}": {"id": f"INS-{v[4:]}", "vehicle_id": v, "next_due": at(t, n, "00:00")[:10],
                                    "record": "the fleet system's record", "on_file_from": at(t, 300, "00:00")[:10]}
                   for v, n in INSPECTIONS.items()}
    inspections["INS-716-B"] = {"id": "INS-716-B", "vehicle_id": "VEH-716", "next_due": at(t, 4, "00:00")[:10],
                                "record": "the inspection station's certificate", "on_file_from": at(t, 200, "00:00")[:10]}
    defects = {
        "DEF-7801": {"id": "DEF-7801", "vehicle_id": "VEH-705", "description": "cab heater not working",
                     "category": "cab heating", "reported_by": "DRV-607", "reported_at": at(t, 4, "15:00"), "closed_at": None},
        "DEF-7802": {"id": "DEF-7802", "vehicle_id": "VEH-714", "description": "brake warning light comes on under load",
                     "category": "brakes", "reported_by": "DRV-610", "reported_at": at(t, 1, "16:40"), "closed_at": None},
        "DEF-7803": {"id": "DEF-7803", "vehicle_id": "VEH-713", "description": "wiper blade split", "category": "wipers",
                     "reported_by": "DRV-606", "reported_at": at(t, 9, "08:10"), "closed_at": at(t, 8, "11:00")},
    }
    return {"fr_duty_records": duties, "fr_driver_logs": logs, "fr_driver_documents": docs,
            "fr_vehicle_inspections": inspections, "fr_vehicle_defects": defects,
            "fr_fleet_rules": {rid: {"id": rid, "text": text} for rid, text in FLEET_RULES},
            "fr_fleet_check_drafts": {}}

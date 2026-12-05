"""Outage, part 3: the quarterly reliability return to the Meridia Energy and Water Commission (simulated), its format, and
the interruption records of the two quarters that the outages of part 1 do not cover.

A quarter is the three whole months that end on the last day of the last full month before the utility date (for the
utility date 30 Nov 2026: 1 Aug 2026 to 31 Oct 2026), and the quarter before it. The interruptions of a quarter are the
electricity outages of the outage system whose start falls in it, with the interruption records held here. The interruption
records are dated from the first day of their quarter, so each quarter holds the same records whatever the utility date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import long_date
from .seed_network import build_network, customers_behind

REGULATOR = "Meridia Energy and Water Commission"
DUE_DAYS = 45
MOMENTARY_UNDER_MINUTES = 3


def month_start(day: date, months: int) -> date:
    """The first day of the month, months after the month of day (before it when negative)."""
    m = day.month - 1 + months
    return date(day.year + m // 12, m % 12 + 1, 1)


def quarter(today: date, back: int = 0) -> tuple[str, str]:
    """The quarter that ended on the last day of the last full month before the utility date (back=0), or one before it."""
    end_next = month_start(today, -3 * back)
    start = month_start(end_next, -3)
    return start.isoformat(), (end_next - timedelta(days=1)).isoformat()


def _when(start: str, offset_days: int, hm: str) -> str:
    day = date.fromisoformat(start) + timedelta(days=offset_days)
    hour, minute = hm.split(":")
    return datetime(day.year, day.month, day.day, int(hour), int(minute)).isoformat(timespec="minutes")


def _step(when, action, device_id, restored, recorded_by) -> dict:
    return {"at": when, "action": action, "device_id": device_id, "customers_restored": restored, "recorded_by": recorded_by,
            "device_event_id": None}


def _interruption(iid, *, kind, title, description, region, start, end, device_id, customers, basis, steps, cause=None,
                  crew_id=None) -> dict:
    return {"id": iid, "kind": kind, "service": "electricity", "status": "restored", "title": title, "description": description,
            "region": region, "start": start, "end": end, "device_id": device_id, "area_id": None, "main_id": None,
            "switching_plan_id": None, "customers_affected": customers, "customers_affected_basis": basis,
            "restoration_steps": steps, "cause_recorded_by_crew": cause, "crew_id": crew_id, "recorded_by": "the control room",
            "held_for": "the reliability return"}


def build_outage_reliability(today: date) -> dict:
    net = build_network(today)
    on_device = "customers behind the device, as the network model counts them"
    q1, q1_end = quarter(today, 0)
    q2, q2_end = quarter(today, 1)
    recs = {}

    def add(rec):
        recs[rec["id"]] = rec

    def w(q, n, hm):
        return _when(q, n, hm)

    # ---------------------------------------------------------------- the last quarter (REL-301)
    add(_interruption(
        "OUT-7013", kind="unplanned", title="Fuse FUS-1312 at Brook End operated", region="Tallowby",
        description="Fuse FUS-1312 operated and the Brook End transformer lost supply.",
        start=w(q1, 41, "10:20"), end=w(q1, 41, "13:05"), device_id="FUS-1312", customers=customers_behind(net, "FUS-1312"),
        basis=on_device, crew_id="CRW-26",
        steps=[_step(w(q1, 41, "13:05"), "FUS-1312 replaced and closed by the crew", "FUS-1312", 70, "CRW-26")],
        cause="A branch on the line near Brook End bridge."))
    add(_interruption(
        "OUT-7014", kind="unplanned", title="Trip of recloser REC-1221 at Tanner Row", region="Marlow Reach",
        description="Recloser REC-1221 tripped and did not reclose on its own. The control room closed it from the control system.",
        start=w(q1, 63, "22:47"), end=w(q1, 63, "22:50"), device_id="REC-1221", customers=customers_behind(net, "REC-1221"),
        basis=on_device,
        steps=[_step(w(q1, 63, "22:50"), "REC-1221 closed by the control room", "REC-1221", 126, "the control room")]))
    add(_interruption(
        "OUT-7015", kind="unplanned", title="Trip and reclose of recloser REC-1111 at Quay Terrace", region="Port Ilvane",
        description="Recloser REC-1111 tripped in a storm and reclosed on its own.",
        start=w(q1, 20, "15:31"), end=w(q1, 20, "15:33"), device_id="REC-1111", customers=customers_behind(net, "REC-1111"),
        basis=on_device,
        steps=[_step(w(q1, 20, "15:33"), "REC-1111 reclosed on its own", "REC-1111", 138, "the control system")]))
    add(_interruption(
        "OUT-7016", kind="planned", title="Planned interruption for a cable box replacement on TX-652 at Tallowby Down",
        region="Tallowby", description="Supply from TX-652 was off for planned work; the customers had written notice.",
        start=w(q1, 54, "09:00"), end=w(q1, 54, "13:00"), device_id="TX-652", customers=customers_behind(net, "TX-652"),
        basis=on_device, crew_id="CRW-26",
        steps=[_step(w(q1, 54, "13:00"), "TX-652 back in service after the planned work", "TX-652", 49, "CRW-26")]))
    add(_interruption(
        "OUT-7017", kind="unplanned", title="Trip of breaker CB-131 on the Orchard Gate feeder", region="Tallowby",
        description="Breaker CB-131 tripped and the whole Orchard Gate feeder lost supply. Supply came back in two stages.",
        start=w(q1, 75, "14:10"), end=w(q1, 75, "15:45"), device_id="CB-131", customers=customers_behind(net, "CB-131"),
        basis=on_device, crew_id="CRW-26",
        steps=[_step(w(q1, 75, "14:45"), "CB-131 closed by the control room with FUS-1312 left open", "CB-131", 112,
                     "the control room"),
               _step(w(q1, 75, "15:45"), "FUS-1312 closed by the crew after a patrol of the Brook End section", "FUS-1312", 70,
                     "CRW-26")],
        cause="A failed insulator on the Brook End section."))

    # ---------------------------------------------------------------- the quarter before (REL-302)
    add(_interruption(
        "OUT-7018", kind="unplanned", title="Fuse FUS-1213 at Cooper's Yard operated", region="Marlow Reach",
        description="Fuse FUS-1213 operated and the Cooper's Yard transformer lost supply.",
        start=w(q2, 33, "07:40"), end=w(q2, 33, "09:10"), device_id="FUS-1213", customers=customers_behind(net, "FUS-1213"),
        basis=on_device, crew_id="CRW-21",
        steps=[_step(w(q2, 33, "09:10"), "FUS-1213 replaced and closed by the crew", "FUS-1213", 146, "CRW-21")]))
    add(_interruption(
        "OUT-7019", kind="unplanned", title="Lockout of recloser REC-1311 at Orchard Gate", region="Tallowby",
        description="Recloser REC-1311 locked out. The crew patrolled the line and the control room closed it.",
        start=w(q2, 52, "18:05"), end=w(q2, 52, "18:50"), device_id="REC-1311", customers=customers_behind(net, "REC-1311"),
        basis=on_device, crew_id="CRW-26",
        steps=[_step(w(q2, 52, "18:50"), "REC-1311 closed by the control room", "REC-1311", 112, "the control room")]))
    add(_interruption(
        "OUT-7020", kind="unplanned", title="Fuse FUS-1121 at Saltings Road operated", region="Port Ilvane",
        description="Fuse FUS-1121 operated and the Saltings Road transformer lost supply.",
        start=w(q2, 71, "11:30"), end=w(q2, 71, "13:30"), device_id="FUS-1121", customers=customers_behind(net, "FUS-1121"),
        basis=on_device, crew_id="CRW-22",
        steps=[_step(w(q2, 71, "13:30"), "FUS-1121 replaced and closed by the crew", "FUS-1121", 38, "CRW-22")]))
    add(_interruption(
        "OUT-7021", kind="unplanned", title="Calls of no supply from Ferry Lane", region="Port Ilvane",
        description=("Opened by the control room from calls of no supply at Ferry Lane. Supply came back before a crew arrived. "
                     "The outage was closed without the device or the number of customers off being recorded."),
        start=w(q2, 80, "20:15"), end=w(q2, 80, "21:25"), device_id=None, customers=None,
        basis="not recorded: no device is named, so the network model gives no count",
        steps=[_step(w(q2, 80, "21:25"), "Supply back; no device recorded", None, None, "the control room")]))

    returns = {}
    for rid, (start, end), note in (
            ("REL-301", (q1, q1_end), "Prepared from the outage records each quarter."),
            ("REL-302", (q2, q2_end), "Not filed by its due date.")):
        due = (date.fromisoformat(end) + timedelta(days=DUE_DAYS)).isoformat()
        returns[rid] = {"id": rid, "title": "Quarterly electricity reliability return", "regulator": REGULATOR,
                        "period_start": start, "period_end": end,
                        "period_written_out": f"{long_date(start)} to {long_date(end)}", "due_on": due, "status": "to prepare",
                        "format_id": "RRF-1", "note": note}

    lines = [  # number, title, what the return asks, how the system works it out
        (1, "Reporting period", "The first and last day of the quarter.",
         "The three whole months that end on the last day of the last full month before the utility date."),
        (2, "Customers served", "The electricity customers the utility serves.",
         "The sum of the customers behind every distribution transformer of the network model."),
        (3, "Unplanned interruptions counted", "The number of interruptions that count in the indices.",
         "The interruptions of the quarter that are not planned, not momentary and can be counted."),
        (4, "Customer interruptions", "The customers interrupted, summed over the counted interruptions.",
         "The sum of the customers off in each counted interruption."),
        (5, "Customer minutes interrupted", "The minutes each customer was off, summed over the counted interruptions.",
         "For each counted interruption, the sum over its restoration steps of the customers back at the step times the minutes "
         "from the start; with no step holding a count, the customers off times the minutes from start to end."),
        (6, "SAIDI", "System average interruption duration index, in minutes.",
         "Customer minutes interrupted over customers served, to two decimals."),
        (7, "SAIFI", "System average interruption frequency index, in interruptions per customer.",
         "Customer interruptions over customers served, to two decimals."),
        (8, "CAIDI", "Customer average interruption duration index, in minutes.",
         "SAIDI over SAIFI, worked out before either is rounded (so customer minutes over customer interruptions), to two "
         "decimals."),
        (9, "Planned interruptions", "Planned interruptions, reported on their own line and left out of the indices.",
         "The number of planned interruptions of the quarter, with their customers and customer minutes."),
        (10, "Momentary interruptions", "Interruptions under 3 minutes, left out of the indices.",
         "The number of interruptions shorter than 3 minutes from start to end. Exactly 3 minutes is not momentary."),
        (11, "Interruptions that cannot be counted", "Interruptions the records do not let the utility count.",
         "The interruptions with no end time or no customer count, by id."),
        (12, "Signed for the utility by", "The name and role of the person who files the return.",
         "Not held in the records: the person who files the return signs it."),
    ]
    fmt = {"RRF-1": {
        "id": "RRF-1", "title": "Quarterly electricity reliability return", "regulator": REGULATOR,
        "covers": "the electricity distribution network",
        "lines": [{"line": n, "title": t, "what_the_return_asks": a, "worked_out_as": how} for n, t, a, how in lines],
        "definitions": {
            "interruption": "An outage of the electricity network whose start falls in the quarter.",
            "momentary": "An interruption shorter than 3 minutes from start to end. Exactly 3 minutes is not momentary.",
            "planned": "An interruption with notice for planned work. Reported on its own line; not in the indices.",
            "cannot be counted": "An interruption with no end time or no customer count. Listed by id; not in the indices.",
            "rounding": "Each index to two decimals, a half rounded away from zero.",
            "other services": "Water and gas outages are not part of this return.",
        },
        "order_of_the_tests": ("An interruption with no end time or no customer count cannot be counted, whatever its kind; "
                               "otherwise a planned interruption is planned; otherwise one under 3 minutes is momentary; every "
                               "other interruption is counted."),
        "due": f"The return is due {DUE_DAYS} days after the last day of the quarter."}}
    return {"ou_returns": returns, "ou_return_format": fmt, "ou_interruptions": recs}


def counts(d: dict) -> dict:
    return {"reliability returns to prepare": sum(1 for r in d.get("ou_returns", {}).values() if r.get("status") == "to prepare")}

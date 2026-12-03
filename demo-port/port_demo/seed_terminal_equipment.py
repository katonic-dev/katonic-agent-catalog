"""Seed of the terminal's equipment groups (Equipment Maintenance Due Check): cranes and yard vehicles with their hour meter
readings and the reading at their last service, against the maintenance schedule's service interval for each kind. The rules
EM-1 to EM-6. EQG-5501 to EQG-5505 are the cases; EQG-5599 is never held.

Every date is counted back from the operator date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

MAINTENANCE_PLANNER = "the maintenance planner"
DUE_WITHIN_HOURS = 50
STALE_AFTER_DAYS = 7
INTERVALS = {"quay crane": 500, "straddle carrier": 300, "reach stacker": 400, "terminal tractor": 250}

EQUIPMENT_RULES = [
    ("EM-1", "Each kind's service interval is the maintenance schedule's: " + "; ".join(f"{k} {v} hours"
                                                                                   for k, v in INTERVALS.items()) + "."),
    ("EM-2", "The hours since service are the hour meter reading minus the reading at the last service."),
    ("EM-3", f"Equipment is due when {DUE_WITHIN_HOURS} hours or fewer are left to the interval. Exactly on the interval is "
             "due, not overdue."),
    ("EM-4", "Equipment is overdue when the hours since service are more than the interval."),
    ("EM-5", f"An hour meter reading taken more than {STALE_AFTER_DAYS} days before the operator date is too old to tell "
             "from: the records give no answer."),
    ("EM-6", "A kind of equipment the maintenance schedule does not hold: the rules hold nothing for it."),
]


def _eq(t, eid, kind, meter, read_ago, last_hours, last_ago):
    return {"equipment_id": eid, "kind": kind, "hour_meter": meter, "read_on": d_ago(t, read_ago),
            "last_service_hours": last_hours, "last_service_on": d_ago(t, last_ago)}


def equipment_groups(t: date) -> dict:
    out = [
        ("EQG-5501", "quay cranes of berths BER-31 and BER-32", [
            _eq(t, "QC-01", "quay crane", 41230, 0, 40920, 40), _eq(t, "QC-02", "quay crane", 38770, 0, 38321, 35),
            _eq(t, "QC-03", "quay crane", 40112, 1, 39830, 30)]),
        ("EQG-5502", "straddle carriers of yard block BLK-A", [
            _eq(t, "SC-11", "straddle carrier", 22480, 0, 22180, 21), _eq(t, "SC-12", "straddle carrier", 19905, 0, 19640, 19),
            _eq(t, "SC-13", "straddle carrier", 21050, 1, 20890, 12)]),
        ("EQG-5503", "terminal tractors of the import yard", [
            _eq(t, "TR-21", "terminal tractor", 9840, 0, 9560, 26), _eq(t, "TR-22", "terminal tractor", 10215, 0, 10050, 14)]),
        ("EQG-5504", "reach stackers of the empty yard", [
            _eq(t, "RS-31", "reach stacker", 15320, 1, 15100, 20), _eq(t, "RS-32", "reach stacker", 16890, 9, 16540, 40)]),
        ("EQG-5505", "gantries of the rail yard", [
            _eq(t, "RG-41", "rail-mounted gantry", 7010, 0, 6650, 30), _eq(t, "TR-23", "terminal tractor", 8020, 0, 7900, 9)]),
    ]
    return {gid: {"id": gid, "name": name, "state": "in service", "equipment": eqs} for gid, name, eqs in out}


def build_equipment(t: date) -> dict:
    return {"tm_equipment_groups": equipment_groups(t),
            "tm_equipment_rules": {rid: {"id": rid, "text": text} for rid, text in EQUIPMENT_RULES}}

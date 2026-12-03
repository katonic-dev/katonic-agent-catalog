"""Meter data: one meter for each usage point of the network model, and the events the meters sent (last gasp, power
restored, power present, and for water meters continuous flow).

MTR-5116 stays on UP-4116 here although work order WO-9010 of the assets system records it as exchanged for MTR-5199.
The meter system holds no MTR-5199. That disagreement is on purpose: a later case reads it.
"""

from __future__ import annotations

from datetime import date

from . import seed_meter_reads
from . import seed_meter_rollout
from .seed_common import at, d_ago
from .seed_network import USAGE_POINTS

KINDS = {
    "electricity": "smart electricity meter, two-way communication",
    "water": "smart water meter with a flow alarm",
    "gas": "smart gas meter",
}

# Years in service, so that each meter's fitted date moves with the utility date.
FITTED_DAYS_AGO = {"electricity": 1460, "water": 1095, "gas": 2190}

EVENT_TEXT = {
    "last gasp": "The meter lost supply and sent its last message on its stored energy.",
    "power restored": "The meter's supply came back.",
    "power present": "The meter answered a poll from the head-end system: supply is present at the meter.",
    "continuous flow": "Water has flowed through the meter without stopping for 24 hours.",
}


def build_meter(today: date) -> dict:
    def a(n: int, hm: str) -> str:
        return at(today, n, hm)

    meters = {}
    for i, (up, conn, service, premises, klass, meter, _life, _contact) in enumerate(USAGE_POINTS):
        meters[meter] = {"id": meter, "usage_point_id": up, "service": service, "kind": KINDS[service],
                         "premises": premises, "status": "in service",
                         "fitted_on": d_ago(today, FITTED_DAYS_AGO[service] + 7 * i),
                         "communicates": True}

    rows = [
        # OUT-7001, day 0
        ("MTR-5101", "last gasp", a(0, "06:52")),
        ("MTR-5103", "last gasp", a(0, "06:52")),
        ("MTR-5106", "last gasp", a(0, "06:52")),
        # OUT-7002, day 0
        ("MTR-5109", "last gasp", a(0, "05:38")),
        ("MTR-5111", "power present", a(0, "05:50")),
        # OUT-7003, day 0
        ("MTR-5115", "power present", a(0, "08:15")),
        # OUT-7004, day 3
        ("MTR-5101", "last gasp", a(3, "16:20")),
        ("MTR-5103", "last gasp", a(3, "16:20")),
        ("MTR-5106", "last gasp", a(3, "16:20")),
        ("MTR-5101", "power restored", a(3, "18:05")),
        ("MTR-5103", "power restored", a(3, "18:05")),
        ("MTR-5106", "power restored", a(3, "19:40")),
        # OUT-7007, day 9
        ("MTR-5115", "last gasp", a(9, "02:14")),
        ("MTR-5119", "last gasp", a(9, "02:14")),
        ("MTR-5115", "power restored", a(9, "02:55")),
        ("MTR-5119", "power restored", a(9, "02:55")),
        # water
        ("MTR-5123", "continuous flow", a(1, "02:00")),
    ]
    events = {}
    for n, (meter, kind, when) in enumerate(rows):
        eid = f"MEV-{5501 + n}"
        events[eid] = {"id": eid, "meter_id": meter, "usage_point_id": meters[meter]["usage_point_id"], "kind": kind,
                       "at": when, "text": EVENT_TEXT[kind], "source": "the head-end system"}
    reads = seed_meter_reads.build_meter_reads(today)
    return {"md_meters": meters, **reads, "md_events": {**events, **reads["md_events"]},
            **seed_meter_rollout.build_meter_rollout(today)}


def counts(d: dict) -> dict:
    return {"meters": len(d.get("md_meters", {})), "meter events": len(d.get("md_events", {})), **seed_meter_reads.counts(d), **seed_meter_rollout.counts(d)}

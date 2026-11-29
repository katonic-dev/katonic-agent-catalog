"""Meter data, part 2: the reads of the meters, the exceptions the validation run held back, grouped in batches, and the
continuous flow events of the water meter MTR-5124.

Every bill of the customer system is made from two reads held here. The read of RX-6104 names meter MTR-5199, which the
meter system does not hold: it keeps MTR-5116 on UP-4116, although work order WO-9010 records the exchange. That is on
purpose. So is BIL-5104: the bill says 18,402 for its closing read, and the read held here for that day is 18,240.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_date
from .seed_network import USAGE_POINTS

UNITS = {"electricity": "kWh", "water": "cubic metre", "gas": "cubic metre"}
SERVICE_OF_METER = {u[5]: u[2] for u in USAGE_POINTS}
UP_OF_METER = {u[5]: u[0] for u in USAGE_POINTS}

HEAD_END = "the head-end system"
READER = "a meter reader"
ESTIMATE = "estimated by the billing system"
VALID, HELD, ACCEPTED = "validated", "held back by validation", "accepted after review"

# meter: rows of (days before the utility date, value, a for actual, e for estimated or n for no value, source, status,
# and a note where the source's own note does not fit). A read with no value holds None: it is never a read of zero.
METER_READS: dict[str, list[tuple]] = {
    "MTR-5101": [(335, 10200, "a", HEAD_END, VALID), (257, 10980, "a", HEAD_END, VALID), (213, 11420, "a", READER, VALID),
                 (152, 12030, "a", HEAD_END, VALID), (91, 12274, "e", ESTIMATE, VALID), (31, 12514, "e", ESTIMATE, VALID),
                 (1, 13534, "a", READER, HELD)],
    "MTR-5102": [(379, 5490, "a", HEAD_END, VALID), (318, 6065, "a", HEAD_END, VALID), (257, 6655, "a", HEAD_END, VALID),
                 (211, 7100, "a", HEAD_END, VALID), (150, 7700, "a", HEAD_END, VALID), (89, 8290, "a", HEAD_END, VALID),
                 (28, 8898, "a", HEAD_END, VALID)],
    "MTR-5103": [(435, 21450, "a", HEAD_END, VALID), (374, 22017, "a", HEAD_END, VALID), (313, 22569, "a", HEAD_END, VALID),
                 (249, 23164, "a", HEAD_END, VALID), (157, 23855, "e", ESTIMATE, VALID), (96, 24313, "e", ESTIMATE, VALID),
                 (4, 25391, "a", READER, VALID)],
    "MTR-5104": [(130, 41200, "a", HEAD_END, VALID), (69, 43890, "a", HEAD_END, VALID), (8, 46655, "a", HEAD_END, VALID)],
    "MTR-5105": [(379, 27490, "a", HEAD_END, VALID), (318, 28360, "a", HEAD_END, VALID), (257, 29240, "a", HEAD_END, VALID),
                 (196, 30100, "a", HEAD_END, VALID), (135, 30990, "a", HEAD_END, VALID), (74, 31893, "a", HEAD_END, VALID),
                 (13, 32931, "a", HEAD_END, VALID)],
    "MTR-5106": [(430, 13945, "a", HEAD_END, VALID), (369, 14550, "a", HEAD_END, VALID), (313, 15138, "a", HEAD_END, VALID),
                 (248, 15820, "a", HEAD_END, VALID), (187, 16432, "a", HEAD_END, VALID), (126, 17022, "a", HEAD_END, VALID),
                 (65, 17620, "a", HEAD_END, VALID), (4, 18240, "a", HEAD_END, VALID)],
    "MTR-5108": [(153, 7840, "a", HEAD_END, VALID), (92, 8300, "a", HEAD_END, VALID), (31, 8760, "a", HEAD_END, VALID),
                 (1, 8670, "a", HEAD_END, HELD)],
    "MTR-5109": [(376, 7505, "a", HEAD_END, VALID), (315, 8135, "a", HEAD_END, VALID), (254, 8750, "a", HEAD_END, VALID),
                 (193, 9400, "a", HEAD_END, VALID), (132, 10040, "a", HEAD_END, VALID), (71, 10695, "a", HEAD_END, VALID),
                 (10, 11397, "a", HEAD_END, VALID)],
    "MTR-5110": [(384, 9880, "a", HEAD_END, VALID), (323, 10480, "a", HEAD_END, VALID), (257, 11130, "a", HEAD_END, VALID),
                 (201, 11680, "a", HEAD_END, VALID), (140, 12300, "a", HEAD_END, VALID), (79, 12910, "a", HEAD_END, VALID),
                 (18, 13535, "a", HEAD_END, VALID)],
    "MTR-5113": [(201, 4510, "a", HEAD_END, VALID), (140, 5120, "a", READER, VALID), (61, 5120, "a", READER, VALID),
                 (31, 5120, "a", HEAD_END, VALID), (1, 5120, "a", HEAD_END, HELD)],
    "MTR-5115": [(125, 5800, "a", HEAD_END, VALID), (64, 6330, "a", HEAD_END, VALID), (3, 6862, "a", HEAD_END, VALID)],
    "MTR-5116": [(174, 22700, "a", HEAD_END, VALID), (113, 23290, "a", HEAD_END, VALID), (52, 23880, "a", HEAD_END, VALID)],
    "MTR-5119": [(192, 3100, "a", HEAD_END, VALID), (131, 3466, "a", HEAD_END, VALID), (70, 3832, "a", HEAD_END, VALID),
                 (8, 5022, "a", HEAD_END, ACCEPTED)],
    "MTR-5121": [(100, 2410, "a", HEAD_END, VALID), (9, 2452, "a", HEAD_END, VALID)],
    "MTR-5124": [(431, 1210, "a", HEAD_END, VALID), (340, 1251, "a", HEAD_END, VALID), (249, 1287, "a", HEAD_END, VALID),
                 (186, 1311, "a", HEAD_END, VALID), (95, 1349, "a", HEAD_END, VALID), (4, 1467, "a", HEAD_END, VALID)],
    "MTR-5125": [(440, 8400, "a", HEAD_END, VALID), (379, 8525, "a", HEAD_END, VALID), (318, 8785, "a", HEAD_END, VALID),
                 (258, 9025, "a", HEAD_END, VALID), (197, 9195, "a", HEAD_END, VALID), (136, 9325, "a", HEAD_END, VALID),
                 (75, 9453, "a", HEAD_END, VALID), (14, 9584, "a", HEAD_END, VALID)],
    "MTR-5127": [(191, 880, "a", HEAD_END, VALID), (100, 912, "a", READER, VALID), (69, 912, "a", HEAD_END, VALID),
                 (38, 912, "a", HEAD_END, VALID), (8, 912, "a", HEAD_END, ACCEPTED)],
    # The read a meter reader took at UP-4116 names a meter the meter system does not hold.
    "MTR-5199": [(1, 305, "a", READER, HELD)],
    # Batch RXB-613: a read lower than the last actual read, and a read day with no value to be had.
    "MTR-5114": [(125, 3300, "a", HEAD_END, VALID), (64, 3790, "a", HEAD_END, VALID), (3, 3709, "a", HEAD_END, HELD)],
    "MTR-5120": [(125, 61200, "a", HEAD_END, VALID), (64, 64250, "a", HEAD_END, VALID),
                 (3, None, "n", READER, HELD, "No read came from the meter through the head-end system for the read date, and the "
                                              "meter reader recorded no access: the gate of the cold store was locked.")],
}
READ_UP = {"MTR-5199": "UP-4116"}
READ_SERVICE = {"MTR-5199": "electricity"}

_IDS: dict = {}
for _meter, _rows in METER_READS.items():
    for _n in range(len(_rows)):
        _IDS[(_meter, _n)] = f"RD-{80001 + len(_IDS)}"


def read_id_of(meter: str, n: int) -> str:
    return _IDS[(meter, n)]


def read_id_on(meter: str, days_ago: int) -> str:
    n = next(i for i, row in enumerate(METER_READS[meter]) if row[0] == days_ago)
    return read_id_of(meter, n)


KINDS = {"a": "actual", "e": "estimated", "n": "no value"}

NOTES = {
    ESTIMATE: "No read came from the meter for the read date, so the billing system estimated the read from the meter's "
              "earlier use.",
    READER: "Read on site by a meter reader.",
    HEAD_END: "Sent by the meter through the head-end system.",
}

# The validation rules the run applies, in the words the reads are held back under.
RULES = {
    "high read": "Use per day since the read before is more than 3 times the meter's daily average. The daily average is the "
                 "use per day between the first and the last actual read of the 12 months before the read. Exactly 3 times "
                 "is not a high read.",
    "lower than the last actual read": "The read is lower than the last actual read of the same meter.",
    "no use on three reads in a row": "The read shows no use since the read before, and so did the two reads before it.",
    "meter not on the usage point": "The read names a meter that the meter system does not hold on that usage point.",
    "no value read": "The read holds no value: no read came from the meter and the meter reader could not read it.",
}

# id, batch, the meter as the read names it, days ago of the read, the rule, outcome (days ago, text) or None
EXCEPTIONS = [
    ("RX-6101", "RXB-611", "MTR-5101", 1, "high read", None),
    ("RX-6102", "RXB-611", "MTR-5108", 1, "lower than the last actual read", None),
    ("RX-6103", "RXB-611", "MTR-5113", 1, "no use on three reads in a row", None),
    ("RX-6104", "RXB-611", "MTR-5199", 1, "meter not on the usage point", None),
    ("RX-6105", "RXB-612", "MTR-5119", 8, "high read",
     (4, "A meter reader visited and found the display at 5,071, in line with the read; the read was accepted.")),
    ("RX-6106", "RXB-612", "MTR-5127", 8, "no use on three reads in a row",
     (6, "No account is open on UP-4127 since the move-out; no use is expected; the read was accepted.")),
    ("RX-6107", "RXB-613", "MTR-5120", 3, "no value read", None),
    ("RX-6108", "RXB-613", "MTR-5114", 3, "lower than the last actual read", None),
]

BATCHES = [  # id, created days ago, time, reads of days ago, reads checked, status
    ("RXB-611", 0, "05:30", 1, 1214, "awaiting review"),
    ("RXB-612", 7, "05:30", 8, 1198, "settled"),
    ("RXB-613", 2, "05:30", 3, 1206, "awaiting review"),
]

FLOW_TEXT = "Water has flowed through the meter without stopping for 24 hours."
FLOW_DAYS = range(45, 4, -1)  # MTR-5124 sent continuous flow each day from day 45 to day 5: 41 days


def build_meter_reads(today: date) -> dict:
    reads = {}
    for meter, rows in METER_READS.items():
        up = READ_UP.get(meter) or UP_OF_METER[meter]
        service = READ_SERVICE.get(meter) or SERVICE_OF_METER[meter]
        for n, (days, value, kind, source, status, *note) in enumerate(rows):
            rid = read_id_of(meter, n)
            reads[rid] = {"id": rid, "meter_id": meter, "usage_point_id": up, "service": service, "read_on": d_ago(today, days),
                          "value": value, "unit": UNITS[service], "kind": KINDS[kind],
                          "source": source, "status": status, "note": note[0] if note else NOTES[source]}
    exceptions = {}
    for xid, batch, meter, days, rule, outcome in EXCEPTIONS:
        rid = read_id_on(meter, days)
        exceptions[xid] = {"id": xid, "batch_id": batch, "read_id": rid, "meter_id": meter,
                           "usage_point_id": reads[rid]["usage_point_id"], "rule": rule, "rule_text": RULES[rule],
                           "status": "settled" if outcome else "held back",
                           "outcome": ({"decided_on": d_ago(today, outcome[0]), "decided_by": "the meter data team",
                                        "text": outcome[1]} if outcome else None)}
    batches = {}
    for bid, created, hm, of_day, checked, status in BATCHES:
        batches[bid] = {"id": bid, "created_at": at(today, created, hm), "raised_by": "the validation run",
                        "reads_of": d_ago(today, of_day), "reads_checked": checked, "status": status,
                        "exception_ids": [x[0] for x in EXCEPTIONS if x[1] == bid], "validation_rules": dict(RULES),
                        "note": f"The validation run of {long_date(at(today, created, hm))} checked the reads of "
                                f"{long_date(d_ago(today, of_day))}."}
    events = {}
    for k, days in enumerate(FLOW_DAYS):
        eid = f"MEV-{5551 + k}"
        events[eid] = {"id": eid, "meter_id": "MTR-5124", "usage_point_id": "UP-4124", "kind": "continuous flow",
                       "at": at(today, days, "02:00"), "text": FLOW_TEXT, "source": "the head-end system"}
    return {"md_reads": reads, "md_exception_batches": batches, "md_exceptions": exceptions, "md_events": events}


def counts(d: dict) -> dict:
    batches = d.get("md_exception_batches", {}).values()
    return {"meter reads": len(d.get("md_reads", {})),
            "read exception batches awaiting review": sum(1 for b in batches if b.get("status") == "awaiting review")}


EVENTS: dict = {}

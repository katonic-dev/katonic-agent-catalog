"""Seed of the compliance part of the assets system: the compliance rules IT-DC-1 to IT-DC-4, the shared desktops of the
plant, the exceptions on file for them, and the compliance scans DCS-8301 to DCS-8306.

A shared desktop has no holder: it stands in one place of the plant and a named person keeps it. A compliance scan is
device management's weekly scan of the shared devices of one place. It lists, by id, each device that is out of
compliance and each device an exception is on file for. An exception names its device, what it is an exception from,
who asked, who approved it and when, and the day it ends; one that follows another for the same device names that one.
The rules are ITP-12.

A part of the assets system may add exceptions of its own in a record set named as_compliance_exceptions_<part>: the
helper exceptions reads every set whose name starts with as_compliance_exceptions.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

RULES = [
    ("IT-DC-1", "In compliance", "A company device is encrypted and managed, and has checked in with device management in "
     "the 30 days before the scan. (ITP-12)"),
    ("IT-DC-2", "An exception", "A device out of compliance is brought into compliance, or holds an exception approved by "
     "the IT compliance lead. (ITP-12)"),
    ("IT-DC-3", "The end date", "An exception has an end date at most 90 days after the day it was approved. (ITP-12)"),
    ("IT-DC-4", "An exception that has ended", "An exception that has ended holds no longer. (ITP-12)"),
]
CHECK_IN_DAYS = 30
EXCEPTION_DAYS = 90
COMPLIANCE_LEAD = "EMP-3613"
SET = "as_devices_compliance"

# device, place, kept by, bought days ago, encrypted, managed, last check-in (days ago, clock)
SHARED = [
    ("DVC-9201", "Press shop", "EMP-3025", 820, False, True, (0, "05:50")),
    ("DVC-9202", "Press shop", "EMP-3025", 820, True, True, (30, "14:10")),
    ("DVC-9203", "Finishing line", "EMP-3024", 640, True, False, (1, "06:15")),
    ("DVC-9204", "Finishing line", "EMP-3024", 640, True, True, (31, "15:30")),
    ("DVC-9205", "Goods-in bay", "EMP-3034", 510, False, True, (0, "06:40")),
    ("DVC-9206", "Goods-in bay", "EMP-3034", 510, False, True, (1, "06:42")),
    ("DVC-9207", "Quality laboratory", "EMP-3028", 430, True, False, (0, "07:55")),
    ("DVC-9208", "Quality laboratory", "EMP-3028", 430, False, True, (0, "07:58")),
    ("DVC-9209", "Tool room", "EMP-3030", 700, False, True, (1, "13:05")),
    ("DVC-9210", "Paint shop", "EMP-3024", 640, False, True, (1, "06:40")),
]

# exception, device, from what, why, approved by, approved days ago, ends days ahead (negative: it has ended), follows
EXCEPTIONS = [
    ("DCX-1", "DVC-9201", "encryption", "The press control software does not start from an encrypted disk.",
     COMPLIANCE_LEAD, 30, 60, None),
    ("DCX-2", "DVC-9202", "check-in", "The desktop was switched off while the press line was rebuilt.",
     COMPLIANCE_LEAD, 20, 40, None),
    ("DCX-3", "DVC-9205", "encryption", "The label printer software is being replaced.", COMPLIANCE_LEAD, 65, -5, None),
    ("DCX-4", "DVC-9206", "encryption", "The label printer software is being replaced.", COMPLIANCE_LEAD, 45, 0, None),
    ("DCX-5", "DVC-9207", "management", "The measuring machine's vendor installs its own agent.", "EMP-3018", 12, 48, None),
    ("DCX-6", "DVC-9208", "encryption", "The spectrometer software needs a new licence to run encrypted.",
     COMPLIANCE_LEAD, 10, 81, None),
    ("DCX-7", "DVC-9209", "encryption", "The tool presetter's software does not start from an encrypted disk.",
     COMPLIANCE_LEAD, 100, -10, None),
    ("DCX-8", "DVC-9209", "encryption", "The tool presetter's software does not start from an encrypted disk.",
     COMPLIANCE_LEAD, 10, 80, "DCX-7"),
]

# scan, place, the devices the scan finds
SCANS = [
    ("DCS-8301", "Press shop", ["DVC-9201", "DVC-9202"]),
    ("DCS-8302", "Finishing line", ["DVC-9203", "DVC-9204"]),
    ("DCS-8303", "Goods-in bay", ["DVC-9205", "DVC-9206"]),
    ("DCS-8304", "Quality laboratory", ["DVC-9207", "DVC-9208"]),
    ("DCS-8305", "Tool room", ["DVC-9209"]),
    ("DCS-8306", "Paint shop", ["DVC-9210"]),
]
ARRIVAL_PLACES = ["Finishing line", "Goods-in bay", "Quality laboratory"]


def exceptions(d: dict) -> dict:
    """Every exception on file, from every exception set (as_compliance_exceptions and as_compliance_exceptions_<part>)."""
    out = {}
    for k, v in sorted(d.items()):
        if (k == "as_compliance_exceptions" or k.startswith("as_compliance_exceptions_")) and isinstance(v, dict):
            out.update(v)
    return out


def out_of_compliance(device: dict, today: str) -> bool:
    last = device.get("last_check_in")
    late = last is None or (date.fromisoformat(today) - date.fromisoformat(last[:10])).days > CHECK_IN_DAYS
    return not device.get("encrypted") or not device.get("managed") or late


def found(shared: dict, exceptions: dict, today: str, place: str) -> list:
    """What the scan lists: the shared devices of the place that are out of compliance or have an exception on file."""
    with_exception = {e["device_id"] for e in exceptions.values()}
    return sorted(i for i, x in shared.items()
                  if x.get("location") == place and (out_of_compliance(x, today) or i in with_exception))


def scan(today: date, sid: str, place: str, ids: list) -> dict:
    return {"id": sid, "place": place, "scanned_on": d_ago(today, 0), "devices_found": list(ids),
            "status": "awaiting the IT compliance lead"}


def build(today: date) -> dict:
    shared = {}
    for did, place, keeper, bought, encrypted, managed, seen in SHARED:
        shared[did] = {"id": did, "model_id": "MDL-4", "kind": "desktop", "serial": f"TW-D4-{did[4:]}1",
                       "assigned_to": None, "status": "shared", "location": place, "kept_by": keeper,
                       "purchased_on": d_ago(today, bought), "warranty_until": d_ago(today, bought - 365 * 5),
                       "os_version": "desktop OS 24.2", "encrypted": encrypted, "managed": managed,
                       "last_check_in": at(today, *seen)}
    exceptions = {}
    for xid, device, what, why, approver, approved, ends, follows in EXCEPTIONS:
        if device not in shared:
            raise ValueError(f"{xid} is for {device}, which this part does not hold")
        exceptions[xid] = {"id": xid, "device_id": device, "exception_from": what, "reason": why,
                           "asked_by": shared[device]["kept_by"], "approved_by": approver,
                           "approved_on": d_ago(today, approved), "ends_on": d_ago(today, -ends), "follows": follows}
    scans = {}
    for sid, place, ids in SCANS:
        scanned = found(shared, exceptions, today.isoformat(), place)
        if scanned != ids:
            raise ValueError(f"{sid} lists {ids}, and the scan finds {scanned}")
        scans[sid] = scan(today, sid, place, ids)
    return {
        "as_compliance_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        SET: shared,
        "as_compliance_exceptions": exceptions,
        "as_compliance_scans": scans,
    }


def counts(d: dict) -> dict:
    return {"compliance scans": len(d.get("as_compliance_scans", {})), "compliance exceptions": len(exceptions(d))}


def _arrive(store, n: int):
    """A new compliance scan: the weekly scan of the shared devices of one place run again."""
    place = ARRIVAL_PLACES[n % len(ARRIVAL_PLACES)]
    today = store.settings.company_today
    ids = found(store.data[SET], exceptions(store.data), today.isoformat(), place)
    sid = f"DCS-{8901 + n}"
    store.data["as_compliance_scans"][sid] = scan(today, sid, place, ids)
    return sid, f"A compliance scan, {sid}, arrived for the {place}. It awaits the IT compliance lead."


EVENTS = {"compliance-scan": _arrive}

"""Seed of the terminal's release requests (Container Release Check): a haulier asks for an import container to be released
for collection, and the terminal holds the line's delivery order, the holds placed on the container and the charges due on
it. The rules CR-1 to CR-7. RRQ-5401 to RRQ-5406 are the cases, RRQ-5470 upward arrive; RRQ-5499 is never held.

Every date is counted from the operator date: the collection of every case is planned for the operator date itself.
"""

from __future__ import annotations

from datetime import date

from .seed_common import NEVER_HELD, at, d_ago, long_date
from .seed_registry import container_number, named
from .seed_terminal_calls import arriving_serial

RELEASE_DESK = "the release desk officer"
HOLD_KINDS = ("customs", "terminal", "line")

RELEASE_RULES = [
    ("CR-1", "A delivery order is held for the container. With no delivery order the container is not released."),
    ("CR-2", "The delivery order names the container on the request and is issued to the consignee of the request."),
    ("CR-3", "The delivery order is valid on the day the collection is planned. The day it is valid until is included."),
    ("CR-4", "Every customs, terminal and line hold placed on the container is released. A hold still in place blocks "
             "release."),
    ("CR-5", "Every charge due on the container is paid in full. A charge paid exactly in full meets the rule; any amount "
             "outstanding blocks release."),
    ("CR-6", "A charge whose amount is not recorded cannot be told paid or not: the records give no answer."),
    ("CR-7", "A hold of a kind other than customs, terminal or line: the rules hold nothing for it."),
]


def _do(t, number, consignee, box, valid_days_ago, line="PTY-1101"):
    return {"number": number, "issued_by_id": line, "issued_to_id": consignee, "container": box,
            "valid_until": d_ago(t, valid_days_ago)}


def _hold(t, hold_id, kind, placed_days, placed_clock, reason, released_days=None, released_clock=None):
    return {"hold": hold_id, "kind": kind, "placed_at": at(t, placed_days, placed_clock), "reason": reason,
            "released_at": at(t, released_days, released_clock) if released_days is not None else None}


def _charge(t, charge, amount, paid, paid_days=None):
    return {"charge": charge, "amount": amount, "paid": paid, "paid_on": d_ago(t, paid_days) if paid_days is not None else None}


def _request(t, rid, serial, consignee, haulier, do, holds, charges):
    box = container_number("ILVU", serial)
    if do and do.get("container") is None:
        do["container"] = box
    return {"id": rid, "state": "asked", "container": box, "consignee_id": consignee, "requested_by_id": haulier,
            "requested_at": at(t, 1, "14:10"), "collection_planned_on": d_ago(t, 0), "delivery_order": do,
            "holds": holds, "charges": charges}


def release_requests(t: date) -> dict:
    out = [
        _request(t, "RRQ-5401", "540101", "PTY-1112", "PTY-1129", _do(t, "CVL-DO-44101", "PTY-1112", None, 0),
                 [_hold(t, "HLD-5401", "customs", 4, "09:00", "a documentary check", 2, "11:30")],
                 [_charge(t, "storage", 180.0, 180.0, 1), _charge(t, "terminal handling", 95.0, 95.0, 1)]),
        _request(t, "RRQ-5402", "540112", "PTY-1116", "PTY-1130", _do(t, "CVL-DO-44102", "PTY-1116", None, -5),
                 [_hold(t, "HLD-5402", "customs", 5, "08:40", "a documentary check", 3, "10:00"),
                  _hold(t, "HLD-5403", "line", 2, "16:20", "freight unpaid to the line")],
                 [_charge(t, "terminal handling", 95.0, 95.0, 2)]),
        _request(t, "RRQ-5403", "540123", "PTY-1118", "PTY-1132", _do(t, "TSK-DO-20931", "PTY-1118", None, -3, "PTY-1104"),
                 [],
                 [_charge(t, "storage", 240.0, 0.0), _charge(t, "terminal handling", 95.0, 95.0, 3),
                  _charge(t, "demurrage", 150.0, 150.0, 3)]),
        _request(t, "RRQ-5404", "540134", "PTY-1121", "PTY-1131", _do(t, "SRS-DO-77310", "PTY-1121", None, 2, "PTY-1102"),
                 [_hold(t, "HLD-5404", "terminal", 6, "07:15", "a seal check", 5, "12:00")],
                 [_charge(t, "terminal handling", 95.0, 95.0, 4)]),
        _request(t, "RRQ-5405", "540145", "PTY-1122", "PTY-1133", _do(t, "CVL-DO-44105", "PTY-1122", None, -7),
                 [],
                 [_charge(t, "terminal handling", 95.0, 95.0, 2), _charge(t, "reefer power", None, 0.0)]),
        _request(t, "RRQ-5406", "540156", "PTY-1124", "PTY-1129", _do(t, "BSL-DO-61002", "PTY-1124", None, -4, "PTY-1103"),
                 [_hold(t, "HLD-5406", "port health", 2, "13:30", "a plant health check")],
                 [_charge(t, "terminal handling", 95.0, 95.0, 1)]),
    ]
    return {x["id"]: x for x in out}


def build_release(t: date) -> dict:
    return {"tm_release_requests": release_requests(t),
            "tm_release_rules": {rid: {"id": rid, "text": text} for rid, text in RELEASE_RULES}}


# ------------------------------------------------------------------ the arrival
REQUEST_TEMPLATES = [
    # consignee, haulier, line, the line's letters, a customs hold released or none, storage due, storage paid
    ("PTY-1114", "PTY-1130", "PTY-1101", "CVL", True, 60.0, 60.0),
    ("PTY-1120", "PTY-1131", "PTY-1104", "TSK", False, 360.0, 0.0),
]


def release_request(store, n: int):
    today = store.settings.port_today
    held = store.data.setdefault("tm_release_requests", {})
    consignee, haulier, line, letters, hold, due, paid = REQUEST_TEMPLATES[n % len(REQUEST_TEMPLATES)]
    rid = store.next_free("release-request", 5470, {*held, *NEVER_HELD}, lambda k: f"RRQ-{k}")
    number = rid[4:]
    rec = _request(today, rid, arriving_serial(store, "release-container", 540170), consignee, haulier,
                   _do(today, f"{letters}-DO-9{number}", consignee, None, -2, line),
                   [_hold(today, f"HLD-{number}", "customs", 3, "10:20", "a documentary check", 1, "15:45")] if hold else [],
                   [_charge(today, "storage", due, paid, 0 if paid else None), _charge(today, "terminal handling", 95.0, 95.0, 0)])
    rec["requested_at"] = at(today, 0, "08:30")
    held[rid] = rec
    return rid, (f"A haulier asks to collect an import container: {named(store.data, haulier)} for "
                 f"{named(store.data, consignee)}, {rec['container']}, collection planned for "
                 f"{long_date(rec['collection_planned_on'])}. Check container release request {rid}.")


EVENTS: dict = {"release-request": release_request}  # kind -> maker; seed_terminal adds them to the system's

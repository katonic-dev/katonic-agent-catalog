"""Seed of the freight arm's reefer shipments (Cold Chain Excursion Review): a temperature-controlled shipment with its
product, the product sheet's limit and the reefer unit's temperature log, a reading every 15 minutes for 12 hours. The rules
CC-1 to CC-6. RFS-7701 to RFS-7705 are the cases; RFS-7799 is never held. The arrival reefer-delivery adds one from RFS-7770
upward.

Every time is counted from the operator date: the log of a case runs from 18:00 two days before it to 05:45 the day before, the
log of an arrival from 18:00 the day before to 05:45 on the date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import NEVER_HELD, at

QUALITY_MANAGER = "the quality manager"
ALLOWANCE_MINUTES = 30
GAP_MINUTES = 30
READINGS = 48
EVERY_MINUTES = 15

COLD_CHAIN_RULES = [
    ("CC-1", "The product's limit is the range on its product sheet. A reading exactly on a limit is within it."),
    ("CC-2", "An excursion is a run of readings outside the limit, timed from the first reading outside to the first reading "
             "back within, or to the last reading where none comes back."),
    ("CC-3", f"An excursion of {ALLOWANCE_MINUTES} minutes or less is within the product's allowance: a brief excursion, "
             "recorded."),
    ("CC-4", f"An excursion of more than {ALLOWANCE_MINUTES} minutes is beyond the allowance."),
    ("CC-5", f"Where two readings are more than {GAP_MINUTES} minutes apart, the temperature between them cannot be told."),
    ("CC-6", "A product whose sheet holds no limit: the rules hold nothing for it."),
]


def _log(t: date, base: float, changes: dict, missing=(), days_ago: int = 2) -> list:
    start = datetime.fromisoformat(at(t, days_ago, "18:00"))
    out = []
    for i in range(READINGS):
        if i in missing:
            continue
        temp = changes.get(i, base + (0.3 if i % 3 == 0 else 0.0))
        out.append([(start + timedelta(minutes=EVERY_MINUTES * i)).isoformat(timespec="minutes"), round(temp, 1)])
    return out


def _ship(sid, customer, serial, product, low, high, readings):
    from .seed_registry import container_number
    return {"id": sid, "state": "delivered", "customer_id": customer, "container": container_number("ILVU", serial),
            "product": product, "limit": None if low is None else {"low": low, "high": high},
            "logged_by": "the container's reefer unit", "readings": readings}


def reefer_shipments(t: date) -> dict:
    out = [
        _ship("RFS-7701", "PTY-1175", "770101", "vaccines for animal health", 2.0, 8.0, _log(t, 5.0, {10: 8.0, 30: 2.0})),
        _ship("RFS-7702", "PTY-1177", "770112", "dairy desserts", 2.0, 8.0,
              _log(t, 5.0, {20: 9.5, 21: 10.2, 22: 10.8, 23: 9.9, 24: 9.1})),
        _ship("RFS-7703", "PTY-1179", "770123", "fresh fish", 0.0, 4.0,
              _log(t, 2.0, {14: 4.6, 15: 4.4, 36: -1.2, 37: -1.5, 38: -0.6})),
        _ship("RFS-7704", "PTY-1175", "770134", "insulin pens", 2.0, 8.0, _log(t, 5.0, {}, missing=(20, 21, 22, 23))),
        _ship("RFS-7705", "PTY-1171", "770145", "cut flowers, mixed", None, None, _log(t, 6.0, {})),
    ]
    return {x["id"]: x for x in out}


def build_coldchain(t: date) -> dict:
    return {"fr_reefer_shipments": reefer_shipments(t),
            "fr_cold_chain_rules": {rid: {"id": rid, "text": text} for rid, text in COLD_CHAIN_RULES}}


# ------------------------------------------------------------------ the arrival: a reefer shipment is delivered and its log closed
# customer, product, the sheet's limit, the usual temperature, the readings that differ (number of the reading: temperature)
REEFER_TEMPLATES = [
    ("PTY-1177", "chilled cream", 2.0, 8.0, 4.0, {}),
    ("PTY-1175", "eye drops", 2.0, 8.0, 5.0, {12: 8.4, 13: 8.7}),  # above from 21:00, back within at 21:30: 30 minutes
]


def reefer_delivery(store, n: int):
    held = store.data.setdefault("fr_reefer_shipments", {})
    customer, product, low, high, base, changes = REEFER_TEMPLATES[n % len(REEFER_TEMPLATES)]
    rid = store.next_free("reefer-delivery", 7770, {*held, *NEVER_HELD}, lambda k: f"RFS-{k}")
    held[rid] = _ship(rid, customer, f"77{int(rid[4:]) % 10000:04d}", product, low, high,
                      _log(store.settings.port_today, base, changes, days_ago=1))
    return rid, (f"Reefer shipment {rid} was delivered and its temperature log is closed. Review the temperature log of reefer "
                 f"shipment {rid}.")


EVENTS: dict = {"reefer-delivery": reefer_delivery}  # kind -> maker; seed_freight adds them to the system's

"""Small pieces the parts of the freight system share: times and durations written out, the customer's contract, the promised
time (EX-2) and the reading of a shipment's events. Words, proposals and measures are the terminal's (terminal_shared), money
the customs system's (customs_shared), read the same way."""

from __future__ import annotations

from datetime import datetime, timedelta

from ..seed_common import clock, long_date, minutes_between
from ..seed_freight import APPOINTMENTS, contract_id


def when(iso: str | None) -> str:
    """2026-12-01T14:00 -> 1 Dec 2026 14:00; a date alone -> 1 Dec 2026."""
    if not iso:
        return "no time held"
    return long_date(iso) if len(iso) <= 10 else f"{long_date(iso)} {clock(iso)}"


def hm(minutes: int) -> str:
    """760 -> 12 hours 40; 85 -> 1 hour 25; 50 -> 50 minutes; 1440 -> 24 hours."""
    minutes = abs(int(minutes))
    h, m = divmod(minutes, 60)
    if not h:
        return f"{m} minute" if m == 1 else f"{m} minutes"
    text = f"{h} hour" if h == 1 else f"{h} hours"
    return f"{text} {m:02d}" if m else text


def h_mm(minutes: int) -> str:
    """480 -> 8 h 00."""
    h, m = divmod(abs(int(minutes)), 60)
    return f"{h} h {m:02d}"


def plus_hours(iso: str, hours: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(hours=hours)).isoformat(timespec="minutes")


def contract_of(d: dict, party_id: str | None) -> dict | None:
    return d.get("fr_customer_contracts", {}).get(contract_id(party_id or "PTY-0000"))


def unit_for(count: int, unit: str) -> str:
    """The unit as written beside a count: pallets, and pallet for one."""
    return unit if count != 1 else unit[:-2] if unit.endswith("xes") else unit.removesuffix("s")


def actual(s: dict, *kinds: str) -> list[dict]:
    return [e for e in s.get("events", []) if e.get("classifier") == "actual" and e.get("event") in kinds]


def estimated(s: dict, *kinds: str) -> list[dict]:
    return [e for e in s.get("events", []) if e.get("classifier") == "estimated" and e.get("event") in kinds]


def promised_of(d: dict, s: dict) -> dict:
    """EX-2: the actual collection plus the service level's hours, or the appointment where the contract gives appointments."""
    c = contract_of(d, s.get("customer_id"))
    if not c:
        return {"promised": None, "basis": None,
                "sentence": "The freight system holds no contract for the customer, so the promised time cannot be told."}
    if c.get("service_level") == APPOINTMENTS:
        appt = s.get("delivery_appointment")
        if not appt:
            return {"promised": None, "basis": "delivery appointment", "sentence": "The contract gives delivery appointments "
                    "and the shipment holds no appointment, so the promised time cannot be told."}
        return {"promised": appt, "basis": "delivery appointment", "promised_written_out": when(appt),
                "sentence": f"The contract gives delivery appointments: the appointment on the shipment, {when(appt)}, is the "
                            "promised time."}
    collected = actual(s, "collected")
    hours = c.get("service_level_hours")
    if not collected or not hours:
        return {"promised": None, "basis": c.get("service_level"),
                "sentence": "No actual collection is held, so the promised time cannot be told."}
    p = plus_hours(collected[0]["at"], hours)
    return {"promised": p, "basis": c.get("service_level"), "collected_at": collected[0]["at"], "service_level_hours": hours,
            "promised_written_out": when(p),
            "sentence": f"Collected (actual) {when(collected[0]['at'])}, plus {hours} hours for {c.get('service_level')}: "
                        f"promised {when(p)}."}


def against_promise(promised: str, at: str) -> tuple[int, str]:
    """Minutes late (negative: early) and the words: 12 hours 40 late; 1 hour before; exactly at the promised time."""
    m = minutes_between(promised, at)
    if m > 0:
        return m, f"{hm(m)} late"
    if m < 0:
        return m, f"{hm(m)} before the promised time"
    return 0, "exactly at the promised time"


def with_written_out(record: dict, *keys: str) -> dict:
    """Each ISO date or time named, followed by the same written out (2026-11-28 -> 28 Nov 2026)."""
    out = {}
    for k, v in record.items():
        out[k] = v
        if k in keys and v:
            out[f"{k}_written_out"] = when(v)
    return out

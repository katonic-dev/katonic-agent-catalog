"""Seed of the airport system: Marlow Reach Airport, the airline's home base, as the airline's station and the airport
company keep it. The ground handling service levels with the handler's monthly records, and what each agent of the
airport desk adds.

The ground handler reports each month, for each service level, how many movements or passengers it measured and how
many met the standard; a figure it has not reported is left empty. The months are counted back from the company date.
Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_airport_billing import billing, new_tenant_invoice
from .seed_ap_credit import build_credit
from .seed_common import month_back

HANDLER = "Marlow Reach Ground Services"

# The service levels of the ground handling agreement: id, title, what is measured, the target and its direction.
SERVICE_LEVELS = [
    ("SLA-1", "First bag on the belt", "arrivals with the first bag on the belt within 15 minutes of on-blocks", 90.0, "at least"),
    ("SLA-2", "Last bag on the belt", "arrivals with the last bag on the belt within 30 minutes of on-blocks", 90.0, "at least"),
    ("SLA-3", "Turnaround on time", "departures ready for boarding by the scheduled time", 95.0, "at least"),
    ("SLA-4", "Bags loaded as checked", "bags loaded on the flight they were checked for", 99.5, "at least"),
    ("SLA-5", "Ramp equipment ready", "turnarounds with every piece of ramp equipment at the stand on time", 98.0, "at least"),
]

# (measured, met) for each service level, by how many months back; None for a figure the handler has not reported.
MONTHLY = {
    0: {"SLA-1": (412, 355), "SLA-2": (412, 380), "SLA-3": (406, 392), "SLA-4": (14820, 14760), "SLA-5": (406, 401)},
    1: {"SLA-1": (430, 397), "SLA-2": (430, 399), "SLA-3": (400, 380), "SLA-4": (15210, 15160), "SLA-5": (400, 396)},
    2: {"SLA-1": (418, 386), "SLA-2": None, "SLA-3": (410, 395), "SLA-4": (14990, 14935), "SLA-5": (410, 405)},
    3: {"SLA-1": (440, 409), "SLA-2": (440, 415), "SLA-3": (432, 421), "SLA-4": (15630, 15590), "SLA-5": (432, 428)},
}


def build_airport(today: date) -> dict:
    from .seed_ap_turnaround import build_turnaround  # it reads HANDLER from this module
    from .seed_ap_stands import build_stands

    months = {}
    for k, figures in MONTHLY.items():
        period = month_back(today, k)
        months[period] = {"id": period, "handler": HANDLER, "reported": {
            sid: ({"measured": v[0], "met": v[1]} if v else None) for sid, v in figures.items()}}
    return {
        "ap_service_levels": {sid: {"id": sid, "title": title, "measure": what, "target_percent": target,
                                    "direction": direction} for sid, title, what, target, direction in SERVICE_LEVELS},
        "ap_handling_months": months,
        **billing(today),
        **build_credit(),
        **build_turnaround(today),
        **build_stands(today),
    }


def counts(d: dict) -> dict:
    return {"months of ground handling records": len(d.get("ap_handling_months", {})),
            "tenant invoices": len(d.get("ap_invoices", {}))}


EVENTS: dict = {"tenant-invoice": new_tenant_invoice}

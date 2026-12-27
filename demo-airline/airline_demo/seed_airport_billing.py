"""Seed of the airport system, the part of Airport Tenant Billing Check: the tenants of the terminal at Marlow Reach
Airport, their leases, the electricity meter readings, the monthly turnover statements and the invoices TBI-7101 to
TBI-7105 for the month before the company's month. TBI-7199 is not held.

A lease sets the monthly base rent and service charge, the electricity rate, any turnover rent (a percentage of the
month's turnover above a threshold) and the charges it allows. An invoice line names a charge and an amount. Each
function takes the company date, so every month is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, month_back

RENT, SERVICE, POWER, TURNOVER = "base rent", "service charge", "electricity", "turnover rent"


def _tenant(tid, name, unit) -> dict:
    return {"id": tid, "name": name, "unit": unit}


def _lease(lid, tenant, rent, service, rate, turnover=None) -> dict:
    allowed = [RENT, SERVICE, POWER] + ([TURNOVER] if turnover else [])
    return {"id": lid, "tenant_id": tenant, "base_rent_monthly": rent, "service_charge_monthly": service,
            "electricity_rate_per_kwh": rate, "turnover_rent": turnover, "charges_allowed": allowed}


def tenants() -> list[dict]:
    return [
        _tenant("TNT-7101", "Reach Coffee House", "Unit A4, departures"),
        _tenant("TNT-7102", "Skylark Books and News", "Unit A7, departures"),
        _tenant("TNT-7103", "Harbourline Duty Free", "Unit B1, departures"),
        _tenant("TNT-7104", "Meridia Travel Money", "Unit C2, arrivals"),
        _tenant("TNT-7105", "Tallow and Thyme Kitchen", "Unit B5, departures"),
    ]


def leases() -> list[dict]:
    return [
        _lease("LSE-7101", "TNT-7101", 6200.00, 850.00, 0.21, {"percent": 8, "above": 40000.00}),
        _lease("LSE-7102", "TNT-7102", 4800.00, 640.00, 0.21),
        _lease("LSE-7103", "TNT-7103", 18500.00, 2100.00, 0.19, {"percent": 10, "above": 150000.00}),
        _lease("LSE-7104", "TNT-7104", 3900.00, 420.00, 0.21),
        _lease("LSE-7105", "TNT-7105", 7400.00, 910.00, 0.21, {"percent": 7, "above": 60000.00}),
    ]


def _line(charge, amount) -> dict:
    return {"charge": charge, "amount": amount}


def billing(today: date) -> dict:
    period = month_back(today, 1)
    meters = [
        {"id": "MRE-7101", "lease_id": "LSE-7101", "period": period, "opening_kwh": 18240, "closing_kwh": 21480},
        {"id": "MRE-7102", "lease_id": "LSE-7102", "period": period, "opening_kwh": 9310, "closing_kwh": 10710},
        {"id": "MRE-7103", "lease_id": "LSE-7103", "period": period, "opening_kwh": 40250, "closing_kwh": 47650},
        {"id": "MRE-7104", "lease_id": "LSE-7104", "period": period, "opening_kwh": 5120, "closing_kwh": 5980},
        {"id": "MRE-7105", "lease_id": "LSE-7105", "period": period, "opening_kwh": 22600, "closing_kwh": 26100},
    ]
    statements = [
        {"id": "TOS-7101", "lease_id": "LSE-7101", "period": period, "turnover": 52500.00},
        {"id": "TOS-7103", "lease_id": "LSE-7103", "period": period, "turnover": 212400.00},
        # LSE-7105 has turnover rent and has sent no statement for the month
    ]
    issued = max(d_ago(today, 25), today.replace(day=1).isoformat())  # not before the month billed has ended
    invoices = [
        # every line agrees: rent, service charge, 3,240 kWh at 0.21 and 8% of 12,500.00 above the threshold
        {"id": "TBI-7101", "lease_id": "LSE-7101", "period": period, "issued": issued,
         "lines": [_line(RENT, 6200.00), _line(SERVICE, 850.00), _line(POWER, 680.40), _line(TURNOVER, 1000.00)]},
        # electricity billed on 1,600 kWh; the meter shows 1,400 kWh
        {"id": "TBI-7102", "lease_id": "LSE-7102", "period": period, "issued": issued,
         "lines": [_line(RENT, 4800.00), _line(SERVICE, 640.00), _line(POWER, 336.00)]},
        # turnover rent billed at 10% of the whole turnover, not of the part above the threshold
        {"id": "TBI-7103", "lease_id": "LSE-7103", "period": period, "issued": issued,
         "lines": [_line(RENT, 18500.00), _line(SERVICE, 2100.00), _line(POWER, 1406.00), _line(TURNOVER, 21240.00)]},
        # a marketing levy the lease does not allow
        {"id": "TBI-7104", "lease_id": "LSE-7104", "period": period, "issued": issued,
         "lines": [_line(RENT, 3900.00), _line(SERVICE, 420.00), _line(POWER, 180.60),
                   _line("terminal marketing levy", 250.00)]},
        # turnover rent billed with no turnover statement for the month
        {"id": "TBI-7105", "lease_id": "LSE-7105", "period": period, "issued": issued,
         "lines": [_line(RENT, 7400.00), _line(SERVICE, 910.00), _line(POWER, 735.00), _line(TURNOVER, 1540.00)]},
    ]
    return {"ap_tenants": {t["id"]: t for t in tenants()}, "ap_leases": {x["id"]: x for x in leases()},
            "ap_meter_readings": meters, "ap_turnover_statements": statements,
            "ap_invoices": {x["id"]: x for x in invoices}}


# ------------------------------------------------------------------ the arrivals
INVOICE_TEMPLATES = [
    # lease, base rent billed, service charge billed
    ("LSE-7103", 19500.00, 2100.00),  # one line over, by exactly what a property accountant may credit
    ("LSE-7105", 8100.00, 1310.00),   # two lines over, by USD 700.00 and USD 400.00
    ("LSE-7102", 4600.00, 640.00),    # one line under, a re-bill and not a credit
]


def new_tenant_invoice(store, n: int):
    """The arrival tenant-invoice: the rent and the service charge of the company's own month, issued on the company date."""
    today = store.settings.airline_today
    d = store.data
    lease, rent, service = INVOICE_TEMPLATES[n % len(INVOICE_TEMPLATES)]
    iid = store.next_free("tenant-invoice", 7170, d["ap_invoices"], lambda k: f"TBI-{k}")
    d["ap_invoices"][iid] = {"id": iid, "lease_id": lease, "period": month_back(today, 0), "issued": d_ago(today, 0),
                             "lines": [_line(RENT, rent), _line(SERVICE, service)]}
    tenant = d["ap_tenants"][d["ap_leases"][lease]["tenant_id"]]
    return iid, f"A tenant invoice was issued: {iid}, to {tenant['name']}. Check it against the lease."

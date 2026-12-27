"""The hydrocarbons system's starting data: the Tolland Deep joint venture and its partners, the monthly production
allocations, the joint interest billings of the non-operated Harl North venture with its operating agreement and budgets,
the monthly flaring, venting and fuel records, and the cargo nominations with the entitlements, the lifting schedule and the
vessels.

Every date and every period is built from the company date. The right answers in scenarios/hydrocarbons.*.md are written for
2026-11-30, when the last closed month is October 2026.
"""

from __future__ import annotations

import copy
from datetime import date, timedelta

from .seed_common import d_ago, d_ahead, usd
from . import (seed_hydrocarbons_deferment, seed_hydrocarbons_interventions, seed_hydrocarbons_production,
               seed_hydrocarbons_meters, seed_hydrocarbons_returns)
from .seed_integrity import add_months

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
               "December")
PARTNERS = {"PTN-501": ("Varrowby Energy", 50), "PTN-502": ("Corrow Petroleum", 30), "PTN-503": ("Linmouth Resources", 20)}
WELLS = {"AST-2201": "well TA-03", "AST-2208": "well TA-05", "AST-2202": "well TA-07"}
FISCAL_METER = "FM-01 export oil meter"
WELL_TOLERANCE, METER_TOLERANCE, PARTNER_TOLERANCE_BBL, WELL_TEST_DAYS = 1.0, 0.5, 1, 90

ALLOCATION_RULES = [
    ("HA-1", "Fiscal meter", "The wells' allocated volumes add up to the fiscal export meter's total for the month, within "
                             "0.5% of the meter's total."),
    ("HA-2", "Wells", "Each well is allocated the meter's total in proportion to its theoretical volume (its well test rate "
                      "times its producing days), within 1.0%. A difference of exactly 1.0% is within tolerance."),
    ("HA-3", "Partners", "Each partner is allocated its equity share of the meter's total, within 1 barrel."),
    ("HA-4", "Well tests", "A well is allocated by these rules only with a valid well test, taken no more than 90 days before "
                           "the month ends. The rules give no way to allocate a well without one."),
]


def period(today: date, months_back: int) -> tuple[str, str, date, date]:
    first = add_months(today.replace(day=1), -months_back)
    nxt = add_months(first, 1)
    return f"{first.year}-{first.month:02d}", f"{MONTH_NAMES[first.month - 1]} {first.year}", first, nxt


def allocations(today: date) -> dict:
    out = {}

    def alloc(back, rates, statement, partners, test_ages=None):
        fiscal = seed_hydrocarbons_deferment.FIELD_OIL_BBL[back]
        pid, words, first, nxt = period(today, back)
        days = (nxt - first).days
        last = nxt - timedelta(days=1)
        tests = {w: {"rate_bbl_per_day": r, "producing_days": dd,
                     "tested_on": (last - timedelta(days=(test_ages or {}).get(w, 20))).isoformat()}
                 for w, (r, dd) in rates(days).items()}
        out[pid] = {"id": pid, "period": words, "field": "Tolland Deep", "days_in_month": days, "fiscal_meter": FISCAL_METER,
                    "fiscal_total_bbl": fiscal, "well_tests": tests,
                    "statement": {"wells": statement, "partners": partners},
                    "closed_on": min(nxt + timedelta(days=4), today).isoformat()}

    # Each well's test rate and its producing days, from the days of the month n.
    alloc(1, lambda n: {"AST-2201": (5000, n - 1), "AST-2208": (3000, n - 1), "AST-2202": (2000, n - 1)},
          {"AST-2201": 151500, "AST-2208": 89100, "AST-2202": 59400},
          {"PTN-501": 150000, "PTN-502": 90000, "PTN-503": 60000})
    alloc(2, lambda n: {"AST-2201": (5000, n - 1), "AST-2208": (3000, n), "AST-2202": (2200, n - n // 6)},
          {"AST-2201": 147000, "AST-2208": 89100, "AST-2202": 53900},
          {"PTN-501": 145000, "PTN-502": 88000, "PTN-503": 57000})
    alloc(3, lambda n: {"AST-2201": (5000, n), "AST-2208": (3000, n), "AST-2202": (2000, n)},
          {"AST-2201": 150000, "AST-2208": 90000, "AST-2202": 60000},
          {"PTN-501": 155000, "PTN-502": 93000, "PTN-503": 62000})
    alloc(4, lambda n: {"AST-2201": (5000, n), "AST-2208": (3000, n), "AST-2202": (1000, n)},
          {"AST-2201": 155000, "AST-2208": 93000, "AST-2202": 32000},
          {"PTN-501": 140000, "PTN-502": 84000, "PTN-503": 56000}, test_ages={"AST-2202": 130})
    return out


# ---------------------------------------------------------------- joint interest billing
AGREEMENT = {
    "venture": "Harl North joint venture", "operator": "Corrow Petroleum", "our_share_percent": 25,
    "chargeable": ["drilling and workover", "operations", "maintenance", "insurance"],
    "not_chargeable": ["fines and penalties", "entertainment", "head office costs"],
    "overhead_percent": 2,
}
BILLING_RULES = [
    ("JV-1", "Chargeable costs", "A cost is charged to the venture only in a category the operating agreement makes "
                                 "chargeable: drilling and workover, operations, maintenance and insurance. Fines and "
                                 "penalties, entertainment and head office costs are not chargeable."),
    ("JV-2", "Approved budget", "A charge against an approved budget (AFE) fits in what is left of it after what was billed "
                                "before and the lines above it on the same billing. A charge exactly equal to what is left "
                                "fits."),
    ("JV-3", "Overhead", "Overhead is charged at 2% of the chargeable direct costs of the billing."),
    ("JV-4", "Our share", "Varrowby Energy is billed 25% of the gross charges and overhead, to the cent."),
]
BUDGETS = {
    "AFE-6201": {"id": "AFE-6201", "title": "Harl North well HN-2 workover", "approved_gross": 2400000.0,
                 "billed_before": 2000000.0},
    "AFE-6202": {"id": "AFE-6202", "title": "Harl North platform operations", "approved_gross": 12000000.0,
                 "billed_before": 10500000.0},
    "AFE-6203": {"id": "AFE-6203", "title": "Harl North gas compressor overhaul", "approved_gross": 900000.0,
                 "billed_before": 820000.0},
}


def budgets(today: date) -> dict:
    """The approved budgets. The platform operations budget is titled with the year or years of the billed months."""
    years = sorted({period(today, back)[2].year for back in (1, 4)})
    out = copy.deepcopy(BUDGETS)
    out["AFE-6202"]["title"] += ", " + " and ".join(str(y) for y in years)
    return out


def jib_for(today: date, bid: str, back: int, days_ago: int, lines, overhead: float, billed: float) -> dict:
    """One billing of the month so many months back. It is never received before that month is over."""
    _, words, _, nxt = period(today, back)
    return {"id": bid, "venture": AGREEMENT["venture"], "operator": AGREEMENT["operator"], "period": words,
            "received_on": max(d_ago(today, days_ago), nxt.isoformat()),
            "lines": [{"line": f"L{n}", "description": d_, "category": c, "afe": a, "gross": g}
                      for n, (d_, c, a, g) in enumerate(lines, 1)],
            "overhead_gross": overhead, "billed_to_varrowby": billed}


def billings(today: date) -> dict:
    def platform(back):
        return f"Platform operations, {MONTH_NAMES[period(today, back)[2].month - 1]}"

    def jib(bid, back, lines, overhead, billed):
        return jib_for(today, bid, back, 6, lines, overhead, billed)

    return {b["id"]: b for b in [
        jib("JIB-5101", 1, [(platform(1), "operations", "AFE-6202", 300000.0),
                            ("Workover rig and crew, well HN-2", "drilling and workover", "AFE-6201", 400000.0)],
            14000.0, 178500.0),
        jib("JIB-5102", 2, [(platform(2), "operations", "AFE-6202", 450000.0),
                            ("Partners' dinner at the operator's conference", "entertainment", "AFE-6202", 30000.0)],
            9600.0, 125000.0),
        jib("JIB-5103", 3, [("Compressor overhaul, phase 2", "maintenance", "AFE-6203", 120000.0),
                            (platform(3), "operations", "AFE-6202", 380000.0)],
            15000.0, 128750.0),
        jib("JIB-5104", 4, [(platform(4), "operations", "AFE-6202", 360000.0),
                            ("Harl harbour school sponsorship", "community donations", "AFE-6202", 20000.0)],
            7200.0, 96800.0),
    ]}


# ---------------------------------------------------------------- emissions
FACTORS = {"flaring": 2.6, "venting": 13.5, "fuel gas": 2.0}
FLARE_LIMIT_KSM3 = 1500.0
RETURN_RULES = [
    ("ER-1", "Flaring", "Flared gas is the sum of the flare meter's daily readings, in thousand standard cubic metres "
                        "(ksm3), every day of the month read."),
    ("ER-2", "Venting", "Vented gas is the sum of the vent events of the month, each with its estimated volume."),
    ("ER-3", "Fuel gas", "Fuel gas is the fuel gas meter's total for the month."),
    ("ER-4", "Flaring consent", "Flaring stays within the consent's 1,500.0 ksm3 a month. Exactly the limit is within it."),
    ("ER-5", "Emission factors", "Each stream is turned into tonnes of CO2 equivalent with its factor: flaring 2.6, venting "
                                 "13.5 and fuel gas 2.0 tonnes for each ksm3. The rules give no factor for any other stream."),
]


def emissions(today: date) -> dict:
    out = {}

    def month(back, flare, vents, fuel, extra=None):
        pid, words, first, nxt = period(today, back)
        n = (nxt - first).days
        readings = []
        for i in range(n):
            day = (first + timedelta(days=i)).isoformat()
            readings.append({"on": day, "ksm3": flare(i, n)})
        out[pid] = {"id": pid, "period": words, "installation": "Tolland Alpha", "flare_meter": "FL-01 flare gas meter",
                    "flare_readings": readings,
                    "vent_events": [{"event": e, "on": (first + timedelta(days=dd)).isoformat(),
                                     "what": w, "ksm3": v} for e, dd, w, v in vents],
                    "fuel_gas_ksm3": fuel, "other_streams": extra or []}

    # Exactly the consent's limit for the last closed month and over it for the third month back, whatever the month's length.
    month(1, lambda i, n: FLARE_LIMIT_KSM3 - 48.0 * (n - 1) if i == 0 else 48.0,
          [("VNT-6101", 4, "compressor seal vent", 2.5), ("VNT-6102", 18, "tank blanket vent", 1.5)], 820.0)
    month(2, lambda i, n: None if i in (11, 12) else 45.0, [("VNT-6111", 9, "compressor seal vent", 2.0),
                                                            ("VNT-6112", 21, "pig receiver depressurised", None)], 790.0)
    month(3, lambda i, n: 52.0 if n > 28 else 54.0, [("VNT-6121", 3, "tank blanket vent", 1.0)], 805.0)
    month(4, lambda i, n: 40.0, [("VNT-6131", 15, "compressor seal vent", 2.0)], 810.0,
          extra=[{"stream": "well test flaring", "ksm3": 85.0, "record": "WT-6141"}])
    return out


# ---------------------------------------------------------------- liftings
GRADE = "Tolland Blend"
PARCEL_MIN, PARCEL_MAX = 300000, 650000
LIFTING_RULES = [
    ("LN-1", "Entitlement", "A partner nominates no more than its entitlement available on the day of the nomination: what it "
                            "is entitled to, less what it has lifted. Exactly the entitlement available is within it."),
    ("LN-2", "Lifting schedule", "The nominated laycan falls inside a slot the lifting schedule gives to that partner."),
    ("LN-3", "Vessel", "The vessel is on the terminal's register with its vetting in date on the first day of the laycan. "
                       "Vetting is in date on its expiry date."),
    ("LN-4", "Parcel size", "A cargo is from 300,000 to 650,000 barrels."),
    ("LN-5", "Grade", "The lifting agreement covers the grade Tolland Blend and no other."),
]


def liftings(today: date) -> dict:
    entitlement = {e["id"]: e for e in [
        {"id": "ENT-5601", "partner": "PTN-501", "entitled_bbl": 4200000, "lifted_bbl": 3600000},
        {"id": "ENT-5602", "partner": "PTN-502", "entitled_bbl": 2520000, "lifted_bbl": 1920000},
        {"id": "ENT-5603", "partner": "PTN-503", "entitled_bbl": 1680000, "lifted_bbl": 1260000},
    ]}
    slots = {s["slot"]: s for s in [
        {"slot": "LS-5701", "partner": "PTN-502", "from": d_ahead(today, 10), "to": d_ahead(today, 14)},
        {"slot": "LS-5702", "partner": "PTN-503", "from": d_ahead(today, 18), "to": d_ahead(today, 22)},
        {"slot": "LS-5703", "partner": "PTN-501", "from": d_ahead(today, 26), "to": d_ahead(today, 30)},
        {"slot": "LS-5704", "partner": "PTN-502", "from": d_ahead(today, 34), "to": d_ahead(today, 38)},
    ]}
    vessels = {v["id"]: v for v in [
        {"id": "VSL-5801", "name": "Morven Spirit", "vetting_expires": d_ahead(today, 200)},
        {"id": "VSL-5802", "name": "Calder Wave", "vetting_expires": d_ahead(today, 12)},
        {"id": "VSL-5803", "name": "Ostra Venture", "vetting_expires": d_ahead(today, 20)},
    ]}

    def nom(nid, partner, qty, frm, to, vessel, grade=GRADE):
        return {"id": nid, "partner": partner, "grade": grade, "quantity_bbl": qty, "laycan_from": d_ahead(today, frm),
                "laycan_to": d_ahead(today, to), "vessel": vessel, "received_on": d_ago(today, 1), "terminal": "Brackwater terminal"}

    noms = {n["id"]: n for n in [
        nom("NOM-5501", "PTN-502", 600000, 10, 12, "VSL-5801"),
        nom("NOM-5502", "PTN-503", 500000, 15, 17, "VSL-5803"),
        nom("NOM-5503", "PTN-501", 550000, 26, 28, "VSL-5802"),
        nom("NOM-5504", "PTN-502", 400000, 34, 36, "VSL-5801", grade="Tolland condensate"),
    ]}
    # The cargoes accepted nominations are held as, in the order they were accepted. None at the start.
    return {"hc_entitlements": entitlement, "hc_lifting_slots": slots, "hc_vessels": vessels, "hc_nominations": noms,
            "hc_cargoes": {}}


def build_hydrocarbons(today: date) -> dict:
    return {
        "hc_partners": {k: {"id": k, "name": n, "equity_percent": e} for k, (n, e) in PARTNERS.items()},
        "hc_allocations": allocations(today),
        "hc_allocation_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in ALLOCATION_RULES},
        "hc_billings": billings(today),
        "hc_budgets": budgets(today),
        "hc_agreement": copy.deepcopy(AGREEMENT),
        "hc_billing_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in BILLING_RULES},
        "hc_emissions": emissions(today),
        "hc_return_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in RETURN_RULES},
        **liftings(today),
        "hc_lifting_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in LIFTING_RULES},
        **seed_hydrocarbons_production.build(today),
        **seed_hydrocarbons_deferment.build(today),
        **seed_hydrocarbons_interventions.build(today),
        **seed_hydrocarbons_returns.build(today),
        **seed_hydrocarbons_meters.build(today),
    }


def counts(d: dict) -> dict:
    return {"closed allocations": len(d.get("hc_allocations", {})), "joint interest billings": len(d.get("hc_billings", {})),
            "emissions months": len(d.get("hc_emissions", {})), "cargo nominations": len(d.get("hc_nominations", {}))}


def nomination_received(store, n: int):
    """A cargo nomination arrives. Two templates in turn: Corrow Petroleum's cargo of NOM-5501 (in line) and Varrowby
    Energy's cargo of NOM-5503 on a vessel whose vetting ends before the laycan."""
    template = ("NOM-5501", "NOM-5503")[n % 2]
    records = store.data["hc_nominations"]
    new_id = store.next_free("NOM", 5570, records, lambda k: f"NOM-{k}")
    r = copy.deepcopy(build_hydrocarbons(store.settings.energy_today)["hc_nominations"][template])
    r["id"] = new_id
    records[new_id] = r
    return new_id, f"A cargo nomination was received: {new_id}, {r['quantity_bbl']:,} barrels for {r['partner']}. Check nomination {new_id}."


def billing_received(store, n: int):
    """A joint interest billing arrives from Corrow Petroleum. Two templates in turn: a second invoice for the workover of
    well HN-2, exactly what is left of its budget until another billing against it is approved, and the month's helicopters
    and supply vessels, billed at exactly USD 150,000.00."""
    lines, overhead, billed = (
        ([("Workover rig and crew, well HN-2, second invoice", "drilling and workover", "AFE-6201", 400000.0)], 8000.0,
         102000.0),
        ([("Helicopters and supply vessels", "operations", "AFE-6202", 588235.29)], 11764.71, 150000.0))[n % 2]
    records = store.data["hc_billings"]
    new_id = store.next_free("JIB", 5170, records, lambda k: f"JIB-{k}")
    records[new_id] = r = jib_for(store.settings.energy_today, new_id, 1, 0, lines, overhead, billed)
    return new_id, (f"A joint interest billing was received: {new_id}, {usd(billed)} billed by {r['operator']} for "
                    f"{r['period']}. Check billing {new_id}.")


def well_test_recorded(store, n: int):
    """A well test is recorded and waits for its decision. Two templates in turn: a complete test of well TA-09, and a test of
    well TA-07 stopped after 4 hours."""
    records = store.data["hc_well_tests"]
    new_id = store.next_free("WTR", 1270, records, lambda k: f"WTR-{k}")
    records[new_id] = r = seed_hydrocarbons_production.arriving_test(store.settings.energy_today, new_id, n)
    well = seed_hydrocarbons_production.PRODUCING_WELLS[r["well"]]
    return new_id, (f"A well test was recorded: {new_id}, well {well} ({r['well']}), {r['duration_hours']} hours. Validate well "
                    f"test {new_id}.")


EVENTS = {"nomination-received": nomination_received, "billing-received": billing_received,
          "well-test-recorded": well_test_recorded}

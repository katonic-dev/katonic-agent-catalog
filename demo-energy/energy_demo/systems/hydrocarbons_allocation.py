"""Hydrocarbons, part 1: the reconciliation of a month's production allocation against the allocation rules HA-1 to HA-4
(Production Allocation Reconciliation).

For a closed month the system adds up the wells' allocated volumes against the fiscal meter, works out each well's share
from its well test rate and producing days and each partner's equity share, and gives every difference in barrels and in
percent against its tolerance. A well with no valid well test cannot be allocated by the rules. It closes no month and
corrects no statement.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import days_between, long_date
from ..seed_hydrocarbons import FISCAL_METER, METER_TOLERANCE, PARTNER_TOLERANCE_BBL, WELL_TEST_DAYS, WELL_TOLERANCE, WELLS
from .shared import Check, measure, num, register_check

SILENT = "for the hydrocarbon accountant, the allocation rules are silent"
OVER = "for the hydrocarbon accountant, differences over tolerance to investigate"
WITHIN = "for the hydrocarbon accountant, within tolerance"
MARKS = ("within tolerance", "over tolerance", "rules silent")


def pct(part, whole) -> Decimal:
    return (Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def signed(n) -> str:
    return f"+{num(n)}" if n > 0 else (f"-{num(-n)}" if n < 0 else "0")


def build(d: dict, r: dict, today: str) -> dict:
    ms, fiscal, st = [], r["fiscal_total_bbl"], r["statement"]
    end = date.fromisoformat(r["id"] + "-01").replace(day=r["days_in_month"]).isoformat()
    total = sum(st["wells"].values())
    diff = total - fiscal
    p = pct(abs(diff), fiscal)
    standing = "within tolerance" if p <= Decimal(str(METER_TOLERANCE)) else "over tolerance"
    ms.append(measure("Wells against the fiscal meter", "HA-1", standing,
                      f"{FISCAL_METER}: {num(fiscal)} bbl; the wells' allocated volumes add up to {num(total)} bbl, a difference "
                      f"of {signed(diff)} bbl, {p}% of the meter's total, against a tolerance of {METER_TOLERANCE}%.",
                      FISCAL_METER.split()[0], difference_bbl=diff, percent=float(p)))
    tests = r["well_tests"]
    valid = {w: t for w, t in tests.items() if days_between(t["tested_on"], end) <= WELL_TEST_DAYS}
    theo = {w: t["rate_bbl_per_day"] * t["producing_days"] for w, t in valid.items()}
    unallocable = sum(v for w, v in st["wells"].items() if w not in valid)
    pool = fiscal - unallocable
    less = (f" (the meter's total less the {num(unallocable)} bbl the statement gives the wells the rules cannot allocate)"
            if unallocable else "")
    for w, allocated in st["wells"].items():
        item = f"{WELLS[w]} ({w})"
        t = tests[w]
        if w not in valid:
            ms.append(measure(item, "HA-4", "rules silent", f"The last well test of {WELLS[w]} was on {long_date(t['tested_on'])}, "
                              f"{days_between(t['tested_on'], end)} days before the month ended, more than {WELL_TEST_DAYS}: "
                              f"no valid well test, so the rules give no way to allocate it. The statement gives "
                              f"{num(allocated)} bbl.", w))
            continue
        share = Decimal(pool) * theo[w] / sum(theo.values())
        expected = int(share.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        d_ = allocated - expected
        p = pct(abs(d_), expected)
        standing = "within tolerance" if p <= Decimal(str(WELL_TOLERANCE)) else "over tolerance"
        exact = f" Exactly {WELL_TOLERANCE}% is within tolerance." if p == Decimal(str(WELL_TOLERANCE)) else ""
        ms.append(measure(item, "HA-2", standing, f"Well test {num(t['rate_bbl_per_day'])} bbl a day for "
                          f"{t['producing_days']} producing days, {num(theo[w])} bbl theoretical; its share of the meter{less} is "
                          f"{num(expected)} bbl and the statement gives {num(allocated)} bbl, {signed(d_)} bbl, {p}%, against "
                          f"a tolerance of {WELL_TOLERANCE}%.{exact}", w, expected_bbl=expected, difference_bbl=d_,
                          percent=float(p)))
    for pid, allocated in st["partners"].items():
        partner = d["hc_partners"][pid]
        expected = int((Decimal(fiscal) * partner["equity_percent"] / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        d_ = allocated - expected
        standing = "within tolerance" if abs(d_) <= PARTNER_TOLERANCE_BBL else "over tolerance"
        ms.append(measure(f"{partner['name']} ({pid})", "HA-3", standing, f"{partner['equity_percent']}% of {num(fiscal)} bbl is "
                          f"{num(expected)} bbl; the statement gives {num(allocated)} bbl, {signed(d_)} bbl, against a "
                          f"tolerance of {PARTNER_TOLERANCE_BBL} bbl.", pid, expected_bbl=expected, difference_bbl=d_))
    headline = (f"{r['id']}: the allocation of {r['period']} for the {r['field']} field, closed on "
                f"{long_date(r['closed_on'])}; {FISCAL_METER} {num(fiscal)} bbl; {len(st['wells'])} wells and "
                f"{len(st['partners'])} partners.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="allocation reconciliation", op="allocation_reconciliation", records="hc_allocations",
    path="/allocations/{period}/reconciliation", id_param="period", id_example="2026-10", kind="closed allocation",
    system_words="hydrocarbons system", marks=MARKS, proposals=((SILENT, ("rules silent",)), (OVER, ("over tolerance",))),
    default=WITHIN, unchanged="The allocation is unchanged: no month was closed or reopened and no statement was corrected.",
    build=build, not_found_words="No closed allocation for the period {id}.",
    case_description=("the fiscal meter's total against the wells' allocated volumes; for each well its test rate, producing "
                      "days, theoretical volume, its share of the meter and the difference in barrels and percent; for each "
                      "partner its equity share and the difference; and each well with no valid well test"),
    who="the hydrocarbon accountant", rules_words="the allocation rules HA-1 to HA-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/allocations/{period}", "get_allocation", "Get one month's allocation as held",
         "Read one closed month's allocation as held: the period (YYYY-MM), the month in words, the field, the days in the "
         "month, the fiscal meter and its total in barrels, each well's test rate, producing days and test date, and the "
         "allocation statement to wells and partners. A month the system holds no closed allocation for answers 404. It "
         "reads only and works nothing out.")
    def get_allocation(period: str = Path(..., description="The month, for example 2026-10.")):
        r = st.data["hc_allocations"].get(period.strip())
        if r is None:
            raise HTTPException(404, f"No closed allocation for the period {period.strip()}. Nothing was saved.")
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

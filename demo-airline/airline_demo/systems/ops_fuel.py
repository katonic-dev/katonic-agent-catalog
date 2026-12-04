"""Operations, the part of Fuel Uplift Reconciliation: one read of a day's fuel uplifts, each reconciled across the
litres planned, uplifted and invoiced, and the drafts of the reconciliation.

An uplift is reconciled when the invoice is within 1% of the uplifted litres and the uplift within 5% of the planned
litres; a difference of exactly the share is within it. The invoice differs when it is further from the receipt than
1%, and the uplift differs from the plan when it is further from the plan than 5%; where both apply, the invoice comes
first. An uplift with no receipt or no invoice on file cannot be told. The rows come in uplift order, and the read gives
the day's litres planned, uplifted and invoiced.

Nothing here queries an invoice, approves a payment or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_operations import name_of
from ..seed_ops_fuel import INVOICE_TOLERANCE_PCT, PLAN_TOLERANCE_PCT
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"fuel_reconciliation_drafts": "fuel_uplift_reconciliations"}
MARKS = ("reconciled", "invoice differs", "differs from plan", "cannot tell")
PROPOSALS = ("for the fuel manager, invoices to query",
             "for the fuel manager, fuel records to complete",
             "for the fuel manager, uplifts against plan to review",
             "for the fuel manager, every uplift reconciled")
LAST = "last"


def day_or_404(d: dict, today: date, day: str) -> dict:
    asked = (day or "").strip().lower()
    when = (today - timedelta(days=1)).isoformat() if asked == LAST else asked
    held = next((x for x in d.get("op_fuel_days", []) if x["id"] == when), None)
    if held is None:
        named = long_date(when) if re.fullmatch(r"20\d\d-\d\d-\d\d", when) else when
        raise not_found("day", when, f"The operations system holds no fuel uplifts for {named}. Nothing else was looked "
                                     "up and nothing was saved.")
    return held


def litres(n: int) -> str:
    return f"{n:,} litres"


def pct(diff: int, base: int) -> str:
    return f"{diff * 100 / base:.1f}%".replace(".0%", "%")


def measure(d: dict, x: dict) -> dict:
    item = f"{x['id']} {x['flight_number']}"
    planned, up, inv = x["planned_litres"], x["uplifted_litres"], x["invoiced_litres"]
    head = (f"{x['flight_number']}, {x['aircraft_id']} at {name_of(d, x['station_id'])}: planned "
            f"{litres(planned) if planned is not None else 'not on file'}, uplifted "
            f"{litres(up) if up is not None else 'not on file'}, invoiced {litres(inv) if inv is not None else 'not on file'}.")
    facts = dict(planned_litres=planned, uplifted_litres=up, invoiced_litres=inv, invoice_difference=None,
                 plan_difference=None)
    missing = [w for w, v in (("no fuel receipt", up), ("no invoice", inv), ("no planned figure", planned)) if v is None]
    if missing:
        return row(item, "cannot tell", f"{head} {'; '.join(missing).capitalize()} on file, so the uplift cannot be "
                                        "reconciled.", x["id"], **facts)
    facts.update(invoice_difference=inv - up, plan_difference=up - planned)
    inv_out = abs(inv - up) * 100 > INVOICE_TOLERANCE_PCT * up
    plan_out = abs(up - planned) * 100 > PLAN_TOLERANCE_PCT * planned
    inv_edge = abs(inv - up) * 100 == INVOICE_TOLERANCE_PCT * up and inv != up
    plan_edge = abs(up - planned) * 100 == PLAN_TOLERANCE_PCT * planned and up != planned
    inv_words = (f"The invoice is {litres(abs(inv - up))} {'over' if inv > up else 'under'} the receipt, "
                 f"{pct(abs(inv - up), up)}")
    plan_words = (f"The uplift is {litres(abs(up - planned))} {'over' if up > planned else 'under'} the plan, "
                  f"{pct(abs(up - planned), planned)}")
    if inv_out:
        more = f" {plan_words}, beyond {PLAN_TOLERANCE_PCT}% as well." if plan_out else ""
        return row(item, "invoice differs", f"{head} {inv_words}, beyond {INVOICE_TOLERANCE_PCT}%.{more}", x["id"], **facts)
    if plan_out:
        return row(item, "differs from plan", f"{head} {plan_words}, beyond {PLAN_TOLERANCE_PCT}%.", x["id"], **facts)
    notes = []
    if inv_edge:
        notes.append(f"{inv_words}, exactly the {INVOICE_TOLERANCE_PCT}% allowed, which is within it.")
    if plan_edge:
        notes.append(f"{plan_words}, exactly the {PLAN_TOLERANCE_PCT}% allowed, which is within it.")
    return row(item, "reconciled", " ".join([head, *notes, "Reconciled."]), x["id"], **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    ups = sorted((x for x in d.get("op_fuel_uplifts", {}).values() if x["day"] == rec["id"]), key=lambda x: x["id"])
    rows = [measure(d, x) for x in ups]

    def total(k: str) -> int:
        return sum(x[k] or 0 for x in ups)

    return {**as_received(rec, OWN), "day": rec["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Fuel uplifts of {long_date(rec['id'])}: {plural(len(rows), 'uplift')}; {litres(total('planned_litres'))} "
                     f"planned, {litres(total('uplifted_litres'))} uplifted and {litres(total('invoiced_litres'))} invoiced, "
                     f"as on file."),
        "detail": (f"The invoice may differ from the receipt by {INVOICE_TOLERANCE_PCT}% of the uplifted litres, and the "
                   f"uplift from the plan by {PLAN_TOLERANCE_PCT}% of the planned litres; exactly the share is within it."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system queries no invoice, approves no payment and changes no record: the fuel manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/fuel-uplifts", "list_fuel_uplifts", "List the fuel uplifts",
         "List the fuel uplifts: id, day, flight number, aircraft, station, and the litres planned, uplifted and invoiced, "
         "each empty where not on file. It reads only.")
    def list_fuel_uplifts():
        items = list(d().get("op_fuel_uplifts", {}).values())
        return listing(items, sentence=f"Found {plural(len(items), 'fuel uplift')}.")

    @reg(app, "get", "/fuel-days/{day}/uplift-reconciliation", "get_fuel_uplift_reconciliation",
         "Get a day's fuel uplifts reconciled across planned, uplifted and invoiced litres",
         "Read one day's fuel uplifts for the reconciliation, in one call. The day is YYYY-MM-DD, or last for the day "
         "before the company date; the read names the day it read. Under added_by_the_system: a headline with the day's "
         "litres planned, uplifted and invoiced, the tolerances (the invoice within 1% of the receipt, the uplift within "
         "5% of the plan, exactly the share within), and rows: one for each uplift, in uplift order, each with a standing "
         "(reconciled, invoice differs, differs from plan, cannot tell), a sentence with the three figures and each "
         "difference, the uplift as its source, and the facts. Where both differ, the invoice comes first. An uplift with "
         "no receipt or no invoice on file cannot be told. standing_by_item gives the standing of each. The read decides "
         "nothing. A day the system holds no uplifts for answers 404 with the day written out.")
    def get_fuel_uplift_reconciliation(day: str = Path(..., description="The day as YYYY-MM-DD, for example 2026-11-28, or last.")):
        return whole(d(), day_or_404(d(), st.settings.airline_today, day), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/fuel-days/{day}/uplift-reconciliations",
                    find=lambda i: day_or_404(d(), st.settings.airline_today, i),
                    field="fuel_reconciliation_drafts", noun="fuel uplift reconciliation",
                    list_op="list_fuel_uplift_reconciliations", save_op="save_fuel_uplift_reconciliation",
                    id_name="day", id_param="day", id_desc="The day as YYYY-MM-DD, for example 2026-11-28, or last.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The uplift, by id and flight number, for example: FUL-5101 Wrenmoor 101.",
                    who="the fuel manager",
                    unchanged="The fuel uplifts and invoices stay as they were, and no invoice is queried.")

"""Operations, the part of Catering Uplift Reconciliation: one read of a day's departures from the home base with the
meals the caterer loaded measured against the meals ordered, and the drafts of the reconciliation.

The meals ordered are one for each passenger who flew and each crew member on board. A load of up to the spare
allowance over the order matches (exactly the allowance matches); more is over-loaded; fewer than the order is
short-loaded; a load not recorded cannot be told. Nothing here pays, credits or queries the caterer. Every save is a
draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, not_found, reg
from ..seed_common import long_date
from ..seed_operations import name_of
from ..seed_ops_catering import SPARE_MEALS
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"reconciliation_drafts": "catering_reconciliations"}
MARKS = ("matches", "over-loaded", "short-loaded", "cannot tell")
PROPOSALS = ("for the catering accountant, a flight over-loaded", "for the catering accountant, a flight short-loaded",
             "for the catering accountant, uplift records to complete", "for the catering accountant, every flight matches")
LAST = "last"


def day_or_404(d: dict, today: date, day: str) -> dict:
    asked = (day or "").strip().lower()
    when = (today - timedelta(days=1)).isoformat() if asked == LAST else asked
    rec = d.get("op_catering_days", {}).get(when)
    if rec is None:
        named = long_date(when) if re.fullmatch(r"20\d\d-\d\d-\d\d", when) else when
        raise not_found("day", when, f"The operations system holds no catering uplift records for {named}. Nothing else "
                                     "was looked up and nothing was saved.")
    return rec


def measure(d: dict, u: dict) -> dict:
    item = f"{u['flight_number']} at {u['departure']} to {name_of(d, u['destination'])}"
    ordered = u["passengers_flown"] + u["crew_on_board"]
    base = (f"{u['passengers_flown']} passengers and {u['crew_on_board']} crew: {ordered} meals ordered, with up to "
            f"{SPARE_MEALS} spares allowed")
    loaded = u["meals_loaded"]
    if loaded is None:
        return row(item, "cannot tell", f"{base}. The caterer has recorded no load, so the uplift cannot be reconciled.",
                   u["id"], meals_ordered=ordered)
    facts = dict(meals_ordered=ordered, meals_loaded=loaded, difference=loaded - ordered)
    gap = loaded - ordered
    if gap < 0:
        return row(item, "short-loaded", f"{base}. {loaded} loaded, {-gap} short of the order.", u["id"], **facts)
    if gap > SPARE_MEALS:
        return row(item, "over-loaded", f"{base}. {loaded} loaded, {gap} over the order, {gap - SPARE_MEALS} beyond the "
                                         "spares allowed.", u["id"], **facts)
    if gap == SPARE_MEALS:
        return row(item, "matches", f"{base}. {loaded} loaded, {gap} over the order: exactly the spares allowed, which "
                                    "matches.", u["id"], **facts)
    if gap:
        return row(item, "matches", f"{base}. {loaded} loaded, {gap} over the order, within the spares allowed.", u["id"],
                   **facts)
    return row(item, "matches", f"{base}. {loaded} loaded, exactly the order.", u["id"], **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    rows = [measure(d, u) for u in rec["uplifts"]]
    return {**as_received(rec, OWN), "day": rec["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Catering uplift for {long_date(rec['id'])}: {plural(len(rows), 'departure')} from "
                     f"{name_of(d, 'STN-11')}, loaded by {rec['caterer']}."),
        "detail": (f"One meal is ordered for each passenger who flew and each crew member on board; up to {SPARE_MEALS} "
                   "spares over the order are allowed."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system pays, credits and queries no one: the catering accountant decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/catering-days/{day}/reconciliation", "get_catering_reconciliation",
         "Get a day's catering uplift measured against the meals ordered",
         "Read one day for its catering reconciliation, in one call. The day is YYYY-MM-DD, or last for the day before the "
         "company date. First the day's uplift records as the caterer and departure control recorded them. Then, under "
         "added_by_the_system: a headline (the day, the departures and the caterer), the rule of the order and the "
         "spares, and rows: one for each departure from the home base, in time order, each with a standing (matches, "
         "over-loaded, short-loaded, cannot tell), a sentence with the meals ordered and loaded, the uplift record as its "
         "source, and the facts. A load of exactly the spares allowed over the order matches. A load not recorded cannot "
         "be told. standing_by_item gives the standing of each. A day the system holds no records for answers 404 with the "
         "day written out.")
    def get_catering_reconciliation(day: str = Path(..., description="The day as YYYY-MM-DD, for example 2026-11-29, or last.")):
        return whole(d(), day_or_404(d(), st.settings.airline_today, day), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/catering-days/{day}/reconciliations",
                    find=lambda i: day_or_404(d(), st.settings.airline_today, i),
                    field="reconciliation_drafts", noun="catering reconciliation", list_op="list_catering_reconciliations",
                    save_op="save_catering_reconciliation", id_name="day", id_param="day",
                    id_desc="The day as YYYY-MM-DD, for example 2026-11-29, or last.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The departure, for example: Wrenmoor 101 at 07:10 to Port Ilvane City Airport.",
                    who="the catering accountant",
                    unchanged="The uplift records stay as they were, and nothing is paid, credited or queried.")

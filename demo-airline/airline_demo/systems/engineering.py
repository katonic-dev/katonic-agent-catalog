"""Engineering: the airline's maintenance and safety system. The deferred defects of each aircraft with the deferral
categories, and the parts of the engineering and safety desk's agents (the modules named in PARTS), which register
their operations on the same app. The part of Aircraft Defect Deferral Review is here: one read of an aircraft with
each open deferral measured against its last day, and the drafts of the review.

A deferral is within its limit while its last day is after the company date, due on its last day, and overdue after
it. A deferral with no category recorded cannot be told. An extension the maintenance controller recorded moves the
last day. A closed deferral is not counted. The review and its drafts close nothing and extend nothing. A named person
extends a deferral or closes a defect with the changes of en_deferral_control.py, and files a mandatory occurrence with
the one of en_authority.py. Nothing here releases an aircraft to service.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_operations import aircraft_of
from . import (en_authority, en_damage, en_deferral_control, en_directives, en_due, en_package, en_repeats, en_safety,
               en_techlog, en_trend)
from .shared import as_received, plural, register_drafts, row, tally

KEY = "engineering"
TITLE = "Engineering"
LINE = "Maintenance and safety: deferred defects with their categories and limits, and the safety reports."
PARTS: list = [en_safety, en_due, en_package, en_techlog, en_repeats, en_trend, en_damage, en_directives,  # an agent's operations
               en_deferral_control, en_authority]  # the changes of a named person
OWN = {"review_drafts": "deferral_reviews"}
MARKS = ("within limit", "due", "overdue", "cannot tell")
PROPOSALS = ("for the maintenance controller, a deferral overdue", "for the maintenance controller, a deferral record to complete",
             "for the maintenance controller, a deferral due today", "for the maintenance controller, every deferral within its limit")


def aircraft_or_404(d: dict, aid: str) -> dict:
    a = aircraft_of(d, aid)
    held = None if a is None else next((f for f in d.get("en_review_files", []) if f["id"] == a["id"]), None)
    if held is None:
        raise not_found("aircraft", aid.strip().upper(), "The engineering system holds no aircraft with that id. Nothing "
                                                          "else was looked up and nothing was saved.")
    return held


def measure(d: dict, x: dict, today: str) -> dict:
    item = f"{x['id']} {x['title']}"
    cat = d.get("en_deferral_categories", {}).get(x.get("category") or "")
    head = f"Deferred on {long_date(x['deferred_on'])}"
    if cat is None:
        return row(item, "cannot tell", f"{head} with no deferral category recorded, so no last day can be counted.",
                   x["id"], category=None)
    last = date.fromisoformat(x["deferred_on"]) + timedelta(days=cat["interval_days"])
    said = f"{head}, category {cat['category']}, {cat['interval_days']} days: the last day under the category is {long_date(last.isoformat())}"
    ext = x.get("extension")
    if ext:
        last = last + timedelta(days=ext["days"])
        said += (f"; extended by {plural(ext['days'], 'day')} under {ext['reference']}, {en_deferral_control.granted_by(ext)} on "
                 f"{long_date(ext['granted_on'])}, to {long_date(last.isoformat())}")
    left = days_between(today, last.isoformat())
    if left > 0:
        standing, tail = "within limit", f", {plural(left, 'day')} left."
    elif left == 0:
        standing, tail = "due", ", the day of the review: 0 days left. It is due today and not yet overdue."
    else:
        standing, tail = "overdue", f", {plural(-left, 'day')} ago. It is overdue."
    return row(item, standing, said + tail, x["id"] + (f" and {ext['reference']}" if ext else ""),
               category=cat["category"], last_day=last.isoformat(), days_left=left)


def whole(d: dict, rec: dict, today: str) -> dict:
    a = aircraft_of(d, rec["id"])
    open_ = sorted((x for x in d.get("en_defects", {}).values() if x["aircraft_id"] == rec["id"] and x["status"] == "open"),
                   key=lambda x: x["id"])
    closed = [x["id"] for x in d.get("en_defects", {}).values() if x["aircraft_id"] == rec["id"] and x["status"] != "open"]
    rows = [measure(d, x, today) for x in open_]
    cats = "; ".join(f"{c['category']} {c['interval_days']} days" for c in d.get("en_deferral_categories", {}).values())
    return {**as_received(rec, OWN), "aircraft": a, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{a['id']} {a['name']}, {a['kind']}: {plural(len(rows), 'open deferred defect')} on "
                     f"{long_date(today)}." + (f" Closed and not counted: {', '.join(sorted(closed))}." if closed else "")),
        "detail": f"Deferral categories: {cats}, counted in calendar days from the day of deferral.",
        "categories": list(d.get("en_deferral_categories", {}).values()),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows) if rows else "No deferred defect is open.",
        "note": "This read releases no aircraft to service, closes no defect and grants no extension: the maintenance "
                "controller decides."}}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The maintenance and safety system of the simulated airline Wrenmoor Airways. It holds the deferred defects of "
        "each aircraft (each with what was found, the deferral category, the day of deferral, the status and any "
        "extension), the deferral categories of the airline's deferral scheme, and the safety reports. What the system "
        "works out sits under added_by_the_system. The saves are drafts for the person who decides. Three operations change "
        "a record in the name of a member of staff, within the rules DER-1 to DER-5 and AOR-1 to AOR-3: one extends a "
        "deferral, one closes a deferred defect and takes its parts from stores, and one records the filing of a mandatory "
        "occurrence with the authority. Nothing here releases an aircraft to service or sends anything to anyone."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/deferred-defects", "list_deferred_defects", "List the deferred defects",
         "List the deferred defects: id, aircraft_id, title, category (empty when none was recorded), deferred_on, status "
         "(open or closed), extension, deferred_by and, for one closed by close_deferred_defect, its closure with the "
         "rectification, the signature and the parts taken. A filter by aircraft is optional. It reads only.")
    def list_deferred_defects(aircraft_id: str | None = Query(
            None, description="Only the defects of this aircraft, by its id, for example ACF-301. Leave empty for every aircraft.")):
        items = [x for x in d().get("en_defects", {}).values()
                 if not aircraft_id or x["aircraft_id"] == aircraft_id.strip().upper()]
        return listing(items, sentence=f"Found {plural(len(items), 'deferred defect')}.")

    @reg(app, "get", "/aircraft/{aircraft_id}/deferral-review", "get_deferral_review",
         "Get an aircraft with each open deferral measured against its last day",
         "Read one aircraft for its deferral review, in one call. First the aircraft. Then, under added_by_the_system: a "
         "headline (the aircraft, the open deferred defects and any closed ones not counted), the deferral categories, "
         "and rows: one for each open deferred defect in id order, each with a standing (within limit, due, overdue, "
         "cannot tell), a sentence with the day of deferral, the category, the last day, any extension and the days left, "
         "the defect as its source, and the facts. A deferral on its last day is due and not yet overdue. A deferral with "
         "no category cannot be told. standing_by_item gives the standing of each. The read releases nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_deferral_review(aircraft_id: str = Path(..., description="The aircraft's id, for example ACF-301.")):
        return whole(d(), aircraft_or_404(d(), aircraft_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/aircraft/{aircraft_id}/deferral-reviews", find=lambda i: aircraft_or_404(d(), i),
                    field="review_drafts", noun="deferral review", list_op="list_deferral_reviews",
                    save_op="save_deferral_review", id_name="aircraft", id_param="aircraft_id",
                    id_desc="The aircraft's id, for example ACF-301.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The deferred defect, by its id and title, for example: DFR-3101 Cabin reading light at row 14 inoperative.",
                    who="the maintenance controller",
                    unchanged="The aircraft and its deferred defects stay as they were: nothing is released, closed or extended.")
    for part in PARTS:
        part.register(app, ctx)
    return app

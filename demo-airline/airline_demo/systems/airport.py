"""Airport: Marlow Reach Airport, the airline's home base, as the airline's station and the airport company keep it. The
ground handling service levels with the handler's monthly records, and the parts of the airport desk's agents (the
modules named in PARTS). The part of Ground Handling Service Level Report is here: one read of a month with every
service level measured against its target, and the drafts of the report.

A percentage exactly on its target meets it; the comparison is made on the whole figures, not on the rounded
percentage. A figure the handler has not reported cannot be told. Nothing here pays, credits or penalises the handler.
The property accountant or the property manager can issue a credit note to a tenant (ap_credit); every other save is a
draft.
"""

from __future__ import annotations

import re
from fractions import Fraction

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date, long_month, month_back
from . import ap_billing, ap_credit, ap_stands, ap_turnaround
from .shared import as_received, register_drafts, row, tally

KEY = "airport"
TITLE = "Airport"
LINE = "The home base: ground handling service levels with the handler's monthly records, and the tenants' billing."
# the modules that register an agent's operations, and those of the named staff's changes, on this app
PARTS: list = [ap_billing, ap_credit, ap_turnaround, ap_stands]
OWN = {"report_drafts": "service_level_reports"}
MARKS = ("met target", "below target", "cannot tell")
PROPOSALS = ("for the ground operations manager, a service level below target",
             "for the ground operations manager, handling records to complete",
             "for the ground operations manager, every service level met")
LAST = "last"


def month_or_404(d: dict, today, month: str) -> dict:
    asked = (month or "").strip().lower()
    period = month_back(today, 1) if asked == LAST else asked
    m = d.get("ap_handling_months", {}).get(period)
    if m is None:
        named = long_month(period) if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period) else period
        raise not_found("month", period, f"The airport system holds no ground handling records for {named}. Nothing "
                                         "else was looked up and nothing was saved.")
    return m


def measure(sl: dict, figures: dict | None) -> dict:
    item = f"{sl['id']} {sl['title']}"
    target = sl["target_percent"]
    if not figures:
        return row(item, "cannot tell", f"The handler has not reported the {sl['measure']} for the month, so the service "
                                        f"level against its target of {target:g}% cannot be told.", sl["id"])
    measured, met = figures["measured"], figures["met"]
    share = Fraction(met * 100, measured)
    shown = f"{float(share):.1f}%"
    said = f"{met:,} of {measured:,} {sl['measure']}: {shown}, against a target of at least {target:g}%"
    if share == Fraction(str(target)):
        return row(item, "met target", said + ": exactly the target, which meets it.", sl["id"], measured=measured,
                   met=met, percent=round(float(share), 1))
    if share > Fraction(str(target)):
        return row(item, "met target", said + ".", sl["id"], measured=measured, met=met, percent=round(float(share), 1))
    return row(item, "below target", said + ", so it is below the target.", sl["id"], measured=measured, met=met,
               percent=round(float(share), 1))


def whole(d: dict, m: dict, today: str) -> dict:
    levels = list(d.get("ap_service_levels", {}).values())
    rows = [measure(sl, m["reported"].get(sl["id"])) for sl in levels]
    return {**as_received(m, OWN), "period": m["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Ground handling at Marlow Reach Airport for {long_month(m['id'])}, as {m['handler']} reported it: "
                     f"{len(rows)} service levels."),
        "detail": "Targets: " + "; ".join(f"{sl['id']} at least {sl['target_percent']:g}%" for sl in levels) + ".",
        "service_levels": levels,
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system pays, credits and penalises no one: the ground operations manager decides."}}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The airport system of the simulated Marlow Reach Airport, the home base of the simulated airline Wrenmoor "
        "Airways. It holds the ground handling service levels SLA-1 to SLA-5 with the ground handler's monthly records, "
        "and the airport's tenants with their leases, meter readings, turnover statements, invoices and credit notes. "
        "What the system works out sits under added_by_the_system. The saves are drafts for the ground operations manager, "
        "the stand planner or the property accountant. One operation changes a record, in the name of a member of staff and "
        "refused where a rule forbids it: a credit note is issued for one charge of a tenant invoice. Nothing here pays or "
        "penalises the handler, bills a tenant or changes an invoice."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/service-levels", "list_service_levels", "List the ground handling service levels",
         "List the service levels of the ground handling agreement, SLA-1 to SLA-5: id, title, what is measured and the "
         "target percentage. It reads only.")
    def list_service_levels():
        return listing(list(d().get("ap_service_levels", {}).values()), sentence="The service levels SLA-1 to SLA-5.")

    @reg(app, "get", "/handling-months/{month}/service-levels", "get_service_level_report",
         "Get a month's ground handling measured against every service level",
         "Read one month for its service level report, in one call. The month is YYYY-MM, or last for the month before "
         "the company's month. First the month as the handler reported it. Then, under added_by_the_system: a headline, "
         "the targets, and rows: one for each service level SLA-1 to SLA-5, each with a standing (met target, below "
         "target, cannot tell), a sentence with the counts, the percentage and the target, the service level as its "
         "source, and the facts. A percentage exactly on its target meets it, compared on the whole figures. A figure the "
         "handler has not reported cannot be told. standing_by_item gives the standing of each. A month the system holds "
         "no records for answers 404 with the month written out.")
    def get_service_level_report(month: str = Path(..., description="The month as YYYY-MM, for example 2026-11, or last.")):
        return whole(d(), month_or_404(d(), st.settings.airline_today, month), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/handling-months/{month}/service-level-reports",
                    find=lambda i: month_or_404(d(), st.settings.airline_today, i),
                    field="report_drafts", noun="service level report", list_op="list_service_level_reports",
                    save_op="save_service_level_report", id_name="month", id_param="month",
                    id_desc="The month as YYYY-MM, for example 2026-11, or last.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The service level, by its id and title, for example: SLA-1 First bag on the belt.",
                    who="the ground operations manager",
                    unchanged="The handler's records stay as they were, and nothing is paid, credited or penalised.")
    for part in PARTS:
        part.register(app, ctx)
    return app

"""Crew: the airline's crew management system. The crew members, the duty limits of the flight time limitations scheme
and the duty records as crew control records them, and the part of Crew Duty Time Check: one read of a month with every
crew member's duties measured against the limits, and the drafts of the check.

Nothing in this file rosters, releases, stands down or clears a crew member, and every save in it is a draft. The two
changes of the system, to a planned duty and to a roster's publication, are in cr_publish.py.
"""

from __future__ import annotations

import re

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import hm, long_date, long_month, minutes_between, month_back
from ..seed_crew import crew_member_of
from . import cr_publish, cr_quals, cr_roster
from .shared import as_received, plural, register_drafts, row, tally

KEY = "crew"
TITLE = "Crew"
LINE = "Crew management: crew members, the duty limits and the duty records, with each month's duties measured."
PARTS: list = [cr_roster, cr_quals, cr_publish]
OWN = {"check_drafts": "duty_checks"}
MARKS = ("within limits", "at the limit", "over a limit", "cannot tell")
PROPOSALS = ("for the crew control manager, crew over a limit", "for the crew control manager, duty records to complete",
             "for the crew control manager, crew at a limit", "for the crew control manager, every crew member within limits")
LAST = "last"


def month_or_404(d: dict, today, month: str) -> dict:
    asked = (month or "").strip().lower()
    period = month_back(today, 1) if asked == LAST else asked
    m = d.get("cr_months", {}).get(period)
    if m is None:
        named = long_month(period) if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period) else period
        raise not_found("month", period, f"The crew system holds no duty records for {named}. Nothing else was looked "
                                         "up and nothing was saved.")
    return m


def measure(d: dict, member: dict, period: str) -> dict:
    limits = {x["id"]: x["limit_minutes"] for x in d.get("cr_duty_limits", {}).values()}
    every = sorted((x for x in d.get("cr_duties", []) if x["crew_id"] == member["id"]), key=lambda x: x["start"])
    mine = [x for x in every if x["day"][:7] == period]
    item = f"{member['id']} {member['name']}"
    open_ = [x for x in mine if not x["end"]]
    known = [x for x in mine if x["end"]]
    longest = max(known, key=lambda x: minutes_between(x["start"], x["end"]), default=None)
    long_min = minutes_between(longest["start"], longest["end"]) if longest else 0
    rests = []
    for prev, nxt in zip(every, every[1:]):
        if nxt["day"][:7] == period and prev["end"]:
            rests.append((minutes_between(prev["end"], nxt["start"]), nxt))
    shortest = min(rests, key=lambda r: r[0], default=None)
    flown = sum(x["flight_minutes"] for x in mine)
    over, at = [], []

    def judged(value, limit, most: bool):
        if (value > limit) if most else (value < limit):
            over.append(1)
            by = value - limit if most else limit - value
            return f"over the limit of {hm(limit)} by {hm(by)}"
        if value == limit:
            at.append(1)
            return f"exactly the limit of {hm(limit)}"
        return f"within the limit of {hm(limit)}"

    parts = [f"{member['name']}, {member['role']}: {plural(len(mine), 'duty', 'duties')} in {long_month(period)}."]
    if longest:
        parts.append(f"Longest duty {hm(long_min)} on {long_date(longest['day'])}, {judged(long_min, limits['DL-1'], True)}.")
    if shortest:
        parts.append(f"Shortest rest before a duty {hm(shortest[0])}, before the duty of {long_date(shortest[1]['day'])}, "
                     f"{judged(shortest[0], limits['DL-2'], False)}.")
    parts.append(f"Flight time {hm(flown)} in the month, {judged(flown, limits['DL-3'], True)}.")
    if open_:
        parts.append(f"The duty of {long_date(open_[0]['day'])} has no end recorded, so its length and the rest after it "
                     "cannot be told.")
    standing = ("over a limit" if over else "cannot tell" if open_ else "at the limit" if at else "within limits")
    return row(item, standing, " ".join(parts), member["id"], duties=len(mine), longest_duty_minutes=long_min,
               shortest_rest_minutes=shortest[0] if shortest else None, flight_minutes=flown,
               duties_without_end=len(open_))


def whole(d: dict, m: dict, today: str) -> dict:
    period = m["id"]
    ids = [c for c in d.get("cr_crew", {}) if any(x["crew_id"] == c and x["day"][:7] == period for x in d.get("cr_duties", []))]
    rows = [measure(d, d["cr_crew"][c], period) for c in ids]
    records = [x for x in d.get("cr_duties", []) if x["day"][:7] == period]
    limits = "; ".join(f"{x['id']} {x['title'].lower()} {hm(x['limit_minutes'])}" for x in d.get("cr_duty_limits", {}).values())
    return {**as_received(m, OWN), "period": period, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Crew duty check for {long_month(period)}: {plural(len(rows), 'crew member')} with duties, "
                     f"{plural(len(records), 'duty record')}, as crew control recorded them up to "
                     f"{long_date(max(x['day'] for x in records))}."),
        "detail": f"Limits: {limits}.",
        "limits": list(d.get("cr_duty_limits", {}).values()),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "This read rosters, releases and clears no one: the crew control manager decides."}}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The crew management system of the simulated airline Wrenmoor Airways. It holds the crew members, the duty limits "
        "of the airline's flight time limitations scheme (DL-1 to DL-3) and the duty records as crew control records them: "
        "each with the crew member, the day, the start and end of the duty and the flight time flown. What the system "
        "works out sits under added_by_the_system. The saves are drafts for a person to decide on. Two operations are "
        "changes, each made in the name of a member of staff and kept to the roster rules CRR-1 to CRR-4: one moves a "
        "planned duty of a draft roster, one publishes a roster. Nothing here releases, stands down or clears a crew "
        "member."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/crew-members", "list_crew_members", "List the crew members",
         "List the crew members: id, name, role (captain, first officer, cabin crew) and base. It reads only.")
    def list_crew_members():
        items = list(d().get("cr_crew", {}).values())
        return listing(items, sentence=f"The crew system holds {plural(len(items), 'crew member')}.")

    @reg(app, "get", "/crew-members/{crew_id}", "get_crew_member", "Get one crew member",
         "Read one crew member: id, name, role and base, and the duty records of the crew member: the company's month "
         "first, then each month before it, in day order within a month, and last any record that arrived since. An id the "
         "system does not hold answers 404 with the id written out. It reads only.")
    def get_crew_member(crew_id: str = Path(..., description="The crew member's id, for example CRM-2101.")):
        c = crew_member_of(d(), crew_id)
        if c is None:
            raise not_found("crew member", crew_id.strip().upper(), "The crew system holds no crew member with that id.")
        return {**c, "duties": [x for x in d().get("cr_duties", []) if x["crew_id"] == c["id"]]}

    @reg(app, "get", "/duty-limits", "list_duty_limits", "List the duty limits",
         "List the duty limits of the flight time limitations scheme, DL-1 to DL-3: id, title, the text and the limit in "
         "minutes. It reads only.")
    def list_duty_limits():
        return listing(list(d().get("cr_duty_limits", {}).values()), sentence="The duty limits DL-1 to DL-3.")

    @reg(app, "get", "/duty-months/{month}/check", "get_crew_duty_check",
         "Get a month's crew duties measured against the duty limits",
         "Read one month for its crew duty check, in one call. The month is YYYY-MM, or last for the month before the "
         "company's month. Under added_by_the_system: a headline (the month, the crew members with duties and the duty "
         "records), the limits DL-1 to DL-3, and rows: one for each crew member with duties in the month, in the crew "
         "list's order, each with a standing (within limits, at the limit, over a limit, cannot tell), a sentence with the "
         "longest duty, the shortest rest before a duty and the flight time, each against its limit, the crew member as "
         "the source, and the facts. A value exactly on its limit is at the limit and within it. A duty with no end "
         "recorded cannot be told. standing_by_item gives the standing of each crew member. The read clears no one. A "
         "month the system holds no duty records for answers 404 with the month written out.")
    def get_crew_duty_check(month: str = Path(..., description="The month as YYYY-MM, for example 2026-11, or last.")):
        return whole(d(), month_or_404(d(), st.settings.airline_today, month), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/duty-months/{month}/checks",
                    find=lambda i: month_or_404(d(), st.settings.airline_today, i),
                    field="check_drafts", noun="crew duty check", list_op="list_crew_duty_checks",
                    save_op="save_crew_duty_check", id_name="month", id_param="month",
                    id_desc="The month as YYYY-MM, for example 2026-11, or last.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The crew member, by id and name, for example: CRM-2101 Captain Idris Fallowfield.",
                    who="the crew control manager",
                    unchanged="The duty records and the roster stay as they were, and no crew member is cleared or stood down.")
    for part in PARTS:
        part.register(app, ctx)
    return app

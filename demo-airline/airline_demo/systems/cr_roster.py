"""Crew, the part of Crew Roster Rule Check: one read of a month's draft roster with every crew member's planned duties
measured against the duty limits DL-1 to DL-3, and the drafts of the check.

The draft roster is what crew planning has prepared for a month after the company's month. The longest
planned duty is measured against DL-1, the shortest rest between two planned duties of the month against DL-2, and the
planned flight time of the month against DL-3. A value exactly on its limit is at the limit and within it. A planned
duty with no end planned leaves its length and the rest after it untold. The rest before the first planned duty of the
month is not measured here: the duties before it are in another month.

Nothing in this file publishes, changes or approves a roster, and every save in it is a draft. A planned duty is changed
and a roster is published in cr_publish.py, and the headline of the read says whether the roster is published.
"""

from __future__ import annotations

import re

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import hm, long_date, long_month, minutes_between
from ..seed_cr_roster import month_ahead
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"rule_check_drafts": "roster_rule_checks"}
MARKS = ("within limits", "at the limit", "over a limit", "cannot tell")
PROPOSALS = ("for the crew planning manager, planned duties over a limit to change",
             "for the crew planning manager, planned duties to complete",
             "for the crew planning manager, crew planned at a limit",
             "for the crew planning manager, every crew member within limits")
NEXT = "next"


def roster_or_404(d: dict, today, month: str, nothing: str = "Nothing was saved.") -> dict:
    asked = (month or "").strip().lower()
    period = month_ahead(today, 1) if asked == NEXT else asked
    m = d.get("cr_rosters", {}).get(period)
    if m is None:
        named = long_month(period) if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period) else period
        raise not_found("month", period, f"The crew system holds no draft roster for {named}. Nothing else was looked "
                                         f"up and {nothing[0].lower()}{nothing[1:]}")
    return m


def measure(d: dict, member: dict, period: str) -> dict:
    limits = {x["id"]: x["limit_minutes"] for x in d.get("cr_duty_limits", {}).values()}
    mine = sorted((x for x in d.get("cr_planned_duties", []) if x["crew_id"] == member["id"] and x["day"][:7] == period),
                  key=lambda x: x["start"])
    item = f"{member['id']} {member['name']}"
    open_ = [x for x in mine if not x["end"]]
    known = [x for x in mine if x["end"]]
    longest = max(known, key=lambda x: minutes_between(x["start"], x["end"]), default=None)
    long_min = minutes_between(longest["start"], longest["end"]) if longest else 0
    rests = [(minutes_between(prev["end"], nxt["start"]), nxt) for prev, nxt in zip(mine, mine[1:]) if prev["end"]]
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
            return f"exactly the limit of {hm(limit)}, which is at the limit and within it"
        return f"within the limit of {hm(limit)}"

    parts = [f"{member['name']}, {member['role']}: {plural(len(mine), 'planned duty', 'planned duties')} in "
             f"{long_month(period)}."]
    if longest:
        parts.append(f"Longest planned duty {hm(long_min)} on {long_date(longest['day'])}, "
                     f"{judged(long_min, limits['DL-1'], True)}.")
    if shortest:
        parts.append(f"Shortest rest between planned duties {hm(shortest[0])}, before the duty of "
                     f"{long_date(shortest[1]['day'])}, {judged(shortest[0], limits['DL-2'], False)}.")
    parts.append(f"Planned flight time {hm(flown)} in the month, {judged(flown, limits['DL-3'], True)}.")
    if open_:
        parts.append(f"The planned duty of {long_date(open_[0]['day'])} has no end planned, so its length and the rest "
                     "after it cannot be told.")
    standing = ("over a limit" if over else "cannot tell" if open_ else "at the limit" if at else "within limits")
    return row(item, standing, " ".join(parts), member["id"], planned_duties=len(mine), longest_duty_minutes=long_min,
               shortest_rest_minutes=shortest[0] if shortest else None, flight_minutes=flown,
               duties_without_end=len(open_))


def whole(d: dict, m: dict, today: str) -> dict:
    period = m["id"]
    ids = [c for c in d.get("cr_crew", {})
           if any(x["crew_id"] == c and x["day"][:7] == period for x in d.get("cr_planned_duties", []))]
    rows = [measure(d, d["cr_crew"][c], period) for c in ids]
    planned = [x for x in d.get("cr_planned_duties", []) if x["day"][:7] == period]
    limits = "; ".join(f"{x['id']} {x['title'].lower()} {hm(x['limit_minutes'])}" for x in d.get("cr_duty_limits", {}).values())
    done = m.get("publication")
    roster = (f"Roster for {long_month(period)}, as crew planning prepared it, published by {done['by']} on {long_date(done['on'])}"
              if done else f"Draft roster for {long_month(period)}, as crew planning prepared it and not yet published")
    return {**as_received(m, OWN), "month": period, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{roster}: "
                     f"{plural(len(rows), 'crew member')} with planned duties, {plural(len(planned), 'planned duty', 'planned duties')}."),
        "detail": (f"Limits: {limits}. The rest is measured between planned duties of the month; the rest before the "
                   "first planned duty of the month is not."),
        "limits": list(d.get("cr_duty_limits", {}).values()),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "This read publishes, changes and approves no roster: the crew planning manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/planned-duties", "list_planned_duties", "List the planned duties of the draft rosters",
         "List the planned duties of the draft rosters crew planning has prepared, a roster that is published among them: "
         "crew member, day, planned start and end (an end left empty where none is planned yet) and planned flight time "
         "in minutes. A duty that was moved carries changes: who moved it, on which day, why, and its times before and "
         "after. A filter by month (YYYY-MM) is optional. It reads only.")
    def list_planned_duties(month: str | None = Query(None, description="Only the planned duties of this month, as YYYY-MM, for example 2026-12.")):
        items = [x for x in d().get("cr_planned_duties", []) if not month or x["day"][:7] == month.strip()]
        return listing(items, sentence=f"Found {plural(len(items), 'planned duty', 'planned duties')}.")

    @reg(app, "get", "/roster-months/{month}/rule-check", "get_roster_rule_check",
         "Get a month's draft roster measured against the duty limits",
         "Read one month's draft roster for its rule check, in one call. The month is YYYY-MM, or next for the month "
         "after the company's month; the read names the month it read. Under added_by_the_system: a headline (the month, "
         "the crew members with planned duties and the planned duties), the limits DL-1 to DL-3, and rows: one for each "
         "crew member with planned duties in the month, in the crew list's order, each with a standing (within limits, "
         "at the limit, over a limit, cannot tell), a sentence with the longest planned duty, the shortest rest between "
         "planned duties and the planned flight time, each against its limit, the crew member as the source, and the "
         "facts. A value exactly on its limit is at the limit and within it. A planned duty with no end planned cannot be "
         "told. standing_by_item gives the standing of each crew member. A roster that is published says so in the headline "
         "and carries publication: who published it, on which day, on which saved check and with which warnings on "
         "qualifications. The read changes no roster. A month the system "
         "holds no draft roster for answers 404 with the month written out.")
    def get_roster_rule_check(month: str = Path(..., description="The month as YYYY-MM, for example 2026-12, or next.")):
        return whole(d(), roster_or_404(d(), st.settings.airline_today, month), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/roster-months/{month}/rule-checks",
                    find=lambda i: roster_or_404(d(), st.settings.airline_today, i),
                    field="rule_check_drafts", noun="roster rule check", list_op="list_roster_rule_checks",
                    save_op="save_roster_rule_check", id_name="month", id_param="month",
                    id_desc="The month as YYYY-MM, for example 2026-12, or next.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The crew member, by id and name, for example: CRM-2101 Captain Idris Fallowfield.",
                    who="the crew planning manager",
                    unchanged="The roster stays as it was: it is not published by this, and no planned duty is changed.")

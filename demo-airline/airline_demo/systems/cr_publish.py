"""Crew, the two changes to a roster and the rules they keep: the start or the end of one planned duty moved, and a
draft roster published, each in the name of a member of staff.

Both measure the planned duties as they stand, with the limits DL-1 to DL-3 and never with the words of a saved check:
a check saved before a duty was moved still names the roster it was made for. A change is refused whole or made whole.
"""

from __future__ import annotations

import re
from typing import Annotated

from fastapi import Path
from pydantic import BeforeValidator, Field, model_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import clock, hm, long_date, long_month, long_time, minutes_between
from ..seed_cr_quals import ITEMS
from ..seed_cr_roster import planned_times
from ..seed_crew import crew_member_of
from .cr_roster import measure, roster_or_404
from .decisions import (NOTHING, DraftVersion, StaffName, WrittenText, applied, refuse, register_rules, saved_draft,
                        stamp, taken_before)
from .shared import day_named, join, plural

NOT_PUBLISHED = "Nothing was published."
MONTH = "The month as YYYY-MM, for example 2026-12, or next for the month after the company's month."


def _a_clock_time(value):
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", text):
        raise ValueError(f"a time of day is needed as HH:MM, from 00:00 to 23:59. {NOTHING}")
    return text


ClockTime = Annotated[str, BeforeValidator(_a_clock_time)]


class PlannedDutyChange(ForgivingModel):
    start: ClockTime | None = Field(None, description="The start of the duty on its day, as HH:MM, for example 07:00. "
                                                      "Left out, the start stays as planned.")
    end: ClockTime | None = Field(None, description="The end of the duty as HH:MM, for example 15:00. An end at or before "
                                                    "the start is on the day after. Left out, the end stays as planned.")
    reason: WrittenText = Field(..., description="Why the duty is moved, in one line.")
    changed_by: StaffName = Field(..., description="The name of the member of crew planning who makes the change.")

    @model_validator(mode="after")
    def _one_time_at_least(self):
        if self.start is None and self.end is None:
            raise ValueError(f"a start, an end or both are needed. {NOTHING}")
        return self


class RosterPublication(ForgivingModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved roster rule check the publication "
                                                         "stands on, for example 1.")
    published_by: StaffName = Field(..., description="The name of the crew planning manager who publishes the roster.")


# ------------------------------------------------------------------ what the rules look at
def duty_or_404(d: dict, m: dict, crew_id: str, day: str) -> tuple[dict, dict]:
    member = crew_member_of(d, crew_id)
    if member is None:
        raise not_found("crew member", crew_id.strip().upper(),
                        f"The crew system holds no crew member with that id. {NOTHING}")
    day = day.strip()
    duty = next((x for x in d.get("cr_planned_duties", [])
                 if x["crew_id"] == member["id"] and x["day"] == day and day[:7] == m["id"]), None)
    if duty is None:
        raise not_found("planned duty", f"{member['id']} {day}", (
            f"The roster of {long_month(m['id'])} plans no duty for {member['name']} on {day_named(day)}. {NOTHING}"))
    return member, duty


def _against(minutes: int, limit: dict, most: bool) -> tuple[bool, str]:
    """Whether a value keeps its limit, and the words that say so. Exactly on the limit is within it."""
    value, name = limit["limit_minutes"], f"the limit {limit['id']} of {hm(limit['limit_minutes'])}"
    if minutes == value:
        return True, f"exactly {name}, which is at the limit and within it"
    if (minutes < value) if most else (minutes > value):
        return True, f"within {name}"
    return False, f"{'over' if most else 'short of'} {name} by {hm(abs(minutes - value))}"


def after_the_change(d: dict, duty: dict, start: str, end: str | None) -> tuple[list[str], list[str]]:
    """The duty and the rest on either side of it as they would be: what is within the limits, and what is not or
    cannot be told."""
    limits = d.get("cr_duty_limits", {})
    others = [x for x in d.get("cr_planned_duties", []) if x["crew_id"] == duty["crew_id"] and x is not duty]
    before = max((x for x in others if x["day"] < duty["day"]), key=lambda x: x["start"], default=None)
    after = min((x for x in others if x["day"] > duty["day"]), key=lambda x: x["start"], default=None)
    kept, broken = [], []

    def judged(minutes: int, limit_id: str, most: bool, what: str) -> None:
        within, words = _against(minutes, limits[limit_id], most)
        (kept if within else broken).append(f"{what} is {hm(minutes)}, {words}")

    if end is None:
        broken.append("the duty has no end planned and none was sent, so its length and the rest after it cannot be told")
    else:
        length = minutes_between(start, end)
        judged(length, "DL-1", True, "the duty")
        if length < duty["flight_minutes"]:
            broken.append(f"the duty is {hm(length)}, shorter than its planned flight time of {hm(duty['flight_minutes'])}")
    if before is not None and before["end"] is None:
        broken.append(f"the duty of {long_date(before['day'])} has no end planned, so the rest before this duty cannot be told")
    elif before is not None:
        rest = minutes_between(before["end"], start)
        if rest < 0:
            broken.append(f"the duty would start before the duty of {long_date(before['day'])} ends")
        else:
            judged(rest, "DL-2", False, f"the rest before it, after the duty of {long_date(before['day'])},")
    if after is not None and end is not None:
        rest = minutes_between(end, after["start"])
        if rest < 0:
            broken.append(f"the duty would end after the duty of {long_date(after['day'])} starts")
        else:
            judged(rest, "DL-2", False, f"the rest after it, before the duty of {long_date(after['day'])},")
    return kept, broken


def crew_planned_in(d: dict, period: str) -> list[dict]:
    planned = {x["crew_id"] for x in d.get("cr_planned_duties", []) if x["day"][:7] == period}
    return [c for cid, c in d.get("cr_crew", {}).items() if cid in planned]


def qualification_warnings(d: dict, period: str) -> list[dict]:
    """Under CRR-4: each qualification that does not cover every planned duty of its holder in the month, or that has no
    date recorded, in the order of the crew list and of the qualifications."""
    out = []
    held = {(q["crew_id"], q["item"]): q["valid_to"] for q in d.get("cr_qualifications", [])}
    for member in crew_planned_in(d, period):
        days = sorted(x["day"] for x in d.get("cr_planned_duties", [])
                      if x["crew_id"] == member["id"] and x["day"][:7] == period)
        for item in ITEMS[member["role"]]:
            valid_to = held.get((member["id"], item))
            past = days if valid_to is None else [x for x in days if x > valid_to]
            if not past:
                continue
            duties = plural(len(past), "planned duty", "planned duties")
            said = (f"no date of validity is recorded, so whether it covers the {duties} of the month cannot be told"
                    if valid_to is None else
                    f"valid to {long_date(valid_to)}, with {duties} of the month after that day, the first on {long_date(past[0])}")
            out.append({"crew_id": member["id"], "qualification": item, "valid_to": valid_to, "planned_duties": len(past),
                        "first_duty": past[0], "sentence": f"{member['id']} {member['name']}, {item}: {said}."})
    return out


# ------------------------------------------------------------------ the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    register_rules(app, ctx, path="/roster-rules", op="list_roster_rules", record_set="cr_roster_rules",
                   title="roster rules", about="CRR-1 to CRR-4, what a change to a planned duty must leave behind it and "
                                               "what a draft roster must meet to be published.")

    @reg(app, "post", "/roster-months/{month}/planned-duties/{crew_id}/{day}", "change_planned_duty",
         "Move the start or the end of one planned duty on a draft roster (change)",
         "Move the start, the end or both of one planned duty on a draft roster, in the name of the member of crew "
         "planning who decided it, with the reason. The times are HH:MM; an end at or before the start is on the day "
         "after. The answer gives the duty as planned before and after, what the duty and the rest on either side of it "
         "come to against the limits, and the crew member measured again for the month. The planned flight time stays as "
         "it is. Under CRR-1 the change leaves the duty within DL-1 (at most 13:00) and the rest on either side of it "
         "within DL-2 (at least 12:00), exactly on a limit included. Refused with 404 when the system holds no roster "
         "for the month, no such crew member, or no planned duty of the crew member that day. Refused with 409 when the "
         "roster is published (CRR-2); when the duty is planned at those times already; and under CRR-1 when the duty "
         "would be over DL-1, a rest under DL-2, the duty shorter than its planned flight time, or one of them cannot be "
         "told because an end is not planned. Refused with 422 when neither time is sent, a time is not HH:MM, or the "
         "reason or the name is blank. A refusal changes nothing. It publishes no roster.")
    def change_planned_duty(body: PlannedDutyChange, month: str = Path(..., description=MONTH),
                            crew_id: str = Path(..., description="The crew member's id, for example CRM-2102."),
                            day: str = Path(..., description="The day of the planned duty as YYYY-MM-DD, for example 2026-12-09.")):
        with st.lock:
            d = st.data
            m = roster_or_404(d, st.settings.airline_today, month, NOTHING)
            member, duty = duty_or_404(d, m, crew_id, day)
            if m["published"]:
                raise taken_before("Under CRR-2 a published roster is not changed, and the roster of "
                                   f"{long_month(m['id'])} was published", m["publication"])
            was = {"start": duty["start"], "end": duty["end"]}
            start, end = planned_times(duty["day"], body.start or clock(duty["start"]),
                                       body.end or (clock(duty["end"]) if duty["end"] else None))
            whose = f"the duty of {member['id']} {member['name']} on {long_date(duty['day'])}"
            if {"start": start, "end": end} == was:
                raise refuse(f"{whose[0].upper()}{whose[1:]} is planned at those times already")
            kept, broken = after_the_change(d, duty, start, end)
            if broken:
                raise refuse(f"Under CRR-1 {whose} cannot run {_span(start, end)}: {'; '.join(broken)}")
            duty["start"], duty["end"] = start, end
            duty.setdefault("changes", []).append(stamp(ctx, body.changed_by, reason=body.reason, was=was,
                                                        now={"start": start, "end": end}))
            st.save()
            measured = measure(d, member, m["id"])
            return applied(f"{member['id']} {duty['day']}", (
                f"The duty of {member['id']} {member['name']} on {long_date(duty['day'])} is planned {_span(start, end)}. "
                f"The month of the crew member reads: {measured['standing']}. The roster is not published."),
                month=m["id"], crew_id=member["id"], day=duty["day"], planned_before=was,
                planned_after={"start": start, "end": end}, against_the_limits=kept, crew_member_measured_again=measured,
                changed=dict(duty["changes"][-1]))

    @reg(app, "post", "/roster-months/{month}/publication", "publish_roster", "Publish a month's draft roster (change)",
         "Publish one month's draft roster in the name of the crew planning manager, on a saved roster rule check. The "
         "roster becomes published with the day and the person, and no planned duty of it is changed after that. The "
         "answer gives the crew members at a limit and qualification_warnings: each qualification whose last day is "
         "before a planned duty of the month, or that has no date recorded. Under CRR-4 a warning does not stop the "
         "publication. The planned duties are measured again as they stand, whatever the saved check says. Refused with "
         "404 when the system holds no roster for the month. Refused with 409 when the roster is published already, with "
         "who published it and when (CRR-3); when the month has no saved roster rule check with that version; and under "
         "CRR-3 when a crew member is over a limit or cannot be told, each named with the figures. Exactly on a limit is "
         "within it. Refused with 422 when the version is not a whole number of 1 or more, or the name is blank. A "
         "refusal publishes nothing. It sends no message to a crew member.")
    def publish_roster(body: RosterPublication, month: str = Path(..., description=MONTH)):
        with st.lock:
            d = st.data
            m = roster_or_404(d, st.settings.airline_today, month, NOT_PUBLISHED)
            named = long_month(m["id"])
            if m["published"]:
                raise taken_before(f"Under CRR-3 a roster is published once, and the roster of {named} was published",
                                   m["publication"], NOT_PUBLISHED)
            saved_draft(m, "rule_check_drafts", body.draft_version, "roster rule check", NOT_PUBLISHED)
            rows = [measure(d, member, m["id"]) for member in crew_planned_in(d, m["id"])]
            stops = [r for r in rows if r["standing"] in ("over a limit", "cannot tell")]
            if stops:
                raise refuse(f"Under CRR-3 the roster of {named} cannot be published: " + " ".join(
                    f"{r['source']} {'cannot be told' if r['standing'] == 'cannot tell' else 'is ' + r['standing']}. {r['sentence']}" for r in stops), NOT_PUBLISHED)
            warnings = qualification_warnings(d, m["id"])
            at = [r["item"] for r in rows if r["standing"] == "at the limit"]
            m["status"], m["published"] = "published", True
            m["publication"] = stamp(ctx, body.published_by, draft_version=body.draft_version,
                                     qualification_warnings=[w["sentence"] for w in warnings])
            st.save()
            return applied(m["id"], (
                f"The roster of {named} is published by {body.published_by} on {long_date(m['publication']['on'])}. "
                + (f"At a limit, which is within it: {join(at)}. " if at else "No crew member is at a limit. ")
                + (f"{plural(len(warnings), 'qualification')} to look at." if warnings
                   else "Every qualification covers the planned duties.")),
                status=m["status"], publication=dict(m["publication"]),
                standing_by_item={r["item"]: r["standing"] for r in rows}, qualification_warnings=warnings)


def _span(start: str, end: str | None) -> str:
    if end is None:
        return f"from {clock(start)} with no end"
    return f"from {clock(start)} to {clock(end) if end[:10] == start[:10] else long_time(end)}"

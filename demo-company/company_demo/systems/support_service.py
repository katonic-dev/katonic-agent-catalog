"""Support, group 4: the service desk's six later agents, registered on the support app (support.py).

- Service Level Breach Review: the end-of-day queue of a day, each ticket's first response and resolution against its
  targets (SV-1, SV-2, SLB-1 to SLB-6), the breached and the about to breach with the reason.

Each agent has one read that gives the whole case with every rule measured, the list of the drafts saved on it and the
save of a draft, as every other part of the support system has. Nothing here sends, credits, assigns, flags, changes a
template or hands a case over.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import HTTPException

from ..common import Ctx, not_found
from .support_shared import (FIRST_RESPONSE_HOURS, RESOLUTION_DAYS, customer_name, join, long_date, long_time,
                             measure, period_operations, plural, plus_days, plus_hours)

# ================================================================ reading a day
MONTH_NAMES = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


def read_day(value) -> str:
    """A day as 2026-11-25, 25 Nov 2026 or 25 November 2026. Anything else is refused with 422 and nothing is read."""
    text = str(value or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    try:
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        m = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})", text)
        if m and m.group(2)[:3].lower() in MONTH_NAMES:
            return date(int(m.group(3)), MONTH_NAMES.index(m.group(2)[:3].lower()) + 1, int(m.group(1))).isoformat()
    except ValueError:
        pass
    raise HTTPException(422, f"'{value}' is not a day. Write it as 2026-11-25 or 25 Nov 2026. Nothing was read.")


def next_day(iso: str) -> str:
    return (date.fromisoformat(iso[:10]) + timedelta(days=1)).isoformat()


# ================================================================ Service Level Breach Review
BREACH_MARKS = ("within", "about to breach", "breached", "cannot tell")
BREACH_PROPOSALS = ("for the team leader, the tickets with no priority first",
                    "for the team leader, the breached tickets first",
                    "for the team leader, the tickets about to breach first",
                    "for the team leader, every ticket within its targets")
WORSE = ("breached", "about to breach", "within")


def standing_of(due: str, done: str | None, day: str) -> tuple[str, str]:
    """SLB-2 to SLB-4: a target's standing at the close of the day reviewed, and the words that say why."""
    if done:
        if done <= due:
            return "within", f"given {long_time(done)}, within"
        return "breached", f"given {long_time(done)}, after the time due"
    if due[:10] < day:
        return "breached", "none recorded by the close of the day, a date before it"
    if due[:10] == day:
        return "about to breach", "none recorded, due on the day reviewed"
    if due[:10] == next_day(day):
        return "about to breach", "none recorded, due on the next calendar day"
    return "within", "not yet due"


def breach_row(d: dict, t: dict, day: str) -> dict:
    head = f"{t['id']} for {customer_name(d, t['customer_id'])} ({t['customer_id']}), {t['team']}"
    if not t.get("priority"):
        return measure(t["id"], "SLB-5", "cannot tell",
                       f"{head}, opened {long_time(t['opened_at'])}, holds no priority, so neither target can be set and "
                       "the ticket cannot be told (SLB-5).", "su_queue_days", ticket=t["id"])
    p = t["priority"]
    fr_due = plus_hours(t["opened_at"], FIRST_RESPONSE_HOURS[p])
    rs_due = plus_days(t["opened_at"], RESOLUTION_DAYS[p])
    fr, fr_why = standing_of(fr_due, t.get("first_response_at"), day)
    rs, rs_why = standing_of(rs_due, None, day)
    if rs_why == "not yet due":
        rs_why = "not yet resolved, not yet due"
    elif rs == "breached":
        rs_why = "not resolved by the close of the day, a date before it"
    elif rs == "about to breach":
        rs_why = "not yet resolved, " + rs_why.split(", ", 1)[1]
    mark = next(w for w in WORSE if w in (fr, rs))
    sentence = (f"{head}, {p}, opened {long_time(t['opened_at'])}: first response due {long_time(fr_due)}, {fr_why}; "
                f"resolution due {long_time(rs_due)}, {rs_why} (SLB-2, SLB-3, SLB-4).")
    return measure(t["id"], "SLB-2; SLB-3; SLB-4", mark, sentence, "su_queue_days", ticket=t["id"], priority=p,
                   first_response_due=fr_due, first_response=fr, resolution_due=rs_due, resolution=rs)


def breach_check(d: dict, day: str, rec: dict, today: str) -> dict:
    rows = [breach_row(d, t, day) for t in sorted(rec["tickets"], key=lambda x: x["id"])]
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = BREACH_PROPOSALS[0]
    elif "breached" in marks:
        proposal = BREACH_PROPOSALS[1]
    elif "about to breach" in marks:
        proposal = BREACH_PROPOSALS[2]
    else:
        proposal = BREACH_PROPOSALS[3]
    teams = sorted({t["team"] for t in rec["tickets"]})
    head = (f"The open queue at the close of {long_date(day)} holds {plural(len(rows), 'ticket')} of "
            f"{plural(len(teams), 'team')}: {join(teams)}.")
    return {"rows": rows, "proposal": proposal, "head_sentence": head, "day": day}


def resolve_breach_day(d: dict, value, today: str):
    if value in (None, ""):
        raise HTTPException(422, "Name the day to review, as 2026-11-25 or 25 Nov 2026. Nothing was read.")
    day = read_day(value)
    rec = d.get("su_queue_days", {}).get(day)
    if rec is None:
        raise HTTPException(404, f"The support system holds no end-of-day queue for {long_date(day)}. Nothing else was "
                                 "looked up and nothing was saved.")
    return day, long_date(day), rec


# ================================================================ registering
def register(app, ctx: Ctx) -> None:
    period_operations(
        app, ctx, base="/service-levels/breach-review", param="day", what="service level breach review",
        param_help="The day whose end-of-day queue is reviewed, as 2026-11-25 or 25 Nov 2026.",
        resolve=resolve_breach_day, check=breach_check, set_name="su_breach_reviews", name="BreachReview",
        name_field="ticket", name_help="The ticket's id, as the system gives it (QTK-0000).",
        marks=BREACH_MARKS, proposals=BREACH_PROPOSALS,
        ops=("get_service_level_breach_review", "list_service_level_breach_reviews", "save_service_level_breach_review"),
        read_help=("Read the open queue the ticketing system recorded at the close of one day, with every service level "
                   "rule worked out (SV-1, SV-2, SLB-1 to SLB-6): for each ticket open at that close, its customer, team, "
                   "priority and opening time, the first response due and its standing, the resolution due and its "
                   "standing, and the ticket's mark, the worse of the two: within, about to breach, breached, or cannot "
                   "tell where no priority is recorded. Under added_by_the_company: head_sentence, rule_measures (one per "
                   "ticket, in the order of the ids), then proposal_the_rules_give. A day the system holds no queue for "
                   "answers 404 with the day written out."),
        save_help=("Save the review as a draft for the team leader: one row per ticket with the ticket, what the records "
                   "show, the rule and a mark (within, about to breach, breached, cannot tell), the proposal and a "
                   "summary. Nothing is assigned or escalated."),
        decider="The team leader decides what to do about each ticket.")


__all__ = ["register", "read_day", "breach_check", "BREACH_MARKS", "BREACH_PROPOSALS"]

"""Support, group 4: the service desk's six later agents, registered on the support app (support.py).

- Service Level Breach Review: the end-of-day queue of a day, each ticket's first response and resolution against its
  targets (SV-1, SV-2, SLB-1 to SLB-6), the breached and the about to breach with the reason.
- Repeat Contact Analysis: the contacts logged in a month, the customers who came back on the same matter within 7 days
  and the reason recorded, the month's repeat rate against its target (RPC-1 to RPC-6).

Each agent has one read that gives the whole case with every rule measured, the list of the drafts saved on it and the
save of a draft, as every other part of the support system has. Nothing here sends, credits, assigns, flags, changes a
template or hands a case over.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import HTTPException

from ..common import Ctx, not_found
from .support_shared import (FIRST_RESPONSE_HOURS, RESOLUTION_DAYS, customer_name, days_between, join, long_date,
                             long_time, measure, month_ended, month_label, percent, period_operations, plural, plus_days,
                             plus_hours, read_month)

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


# ================================================================ Repeat Contact Analysis
REPEAT_MARKS = ("within target", "above target", "repeat", "cannot tell")
REPEAT_PROPOSALS = ("for the service quality lead, the contacts with no matter first",
                    "for the service quality lead, the repeat rate above target first",
                    "for the service quality lead, the repeat contacts to review",
                    "for the service quality lead, no repeat contact in the month")
REPEAT_TARGET = 10.0
REPEAT_DAYS = 7


def repeats_of(log: dict) -> dict:
    """RPC-2: each contact that is a repeat, with the contact before it on the same matter and the days between."""
    out, last = {}, {}
    for x in sorted(log.values(), key=lambda x: (x["at"], x["id"])):
        if not x.get("matter"):
            continue
        key = (x["customer_id"], x["matter"])
        before = last.get(key)
        if before is not None:
            days = days_between(before["at"], x["at"])
            if days <= REPEAT_DAYS:
                out[x["id"]] = (before, days)
        last[key] = x
    return out


def contact_words(x: dict) -> str:
    return f"{x['id']} on {long_time(x['at'])} ({x['channel']})"


def repeat_check(d: dict, month: str, rec, today: str) -> dict:
    log = d.get("su_contact_log", {})
    inside = sorted((x for x in log.values() if x["at"][:7] == month), key=lambda x: (x["at"], x["id"]))
    repeats = {k: v for k, v in repeats_of(log).items() if log[k]["at"][:7] == month}
    rate = percent(len(repeats), len(inside))
    label = month_label(month)
    if rate > REPEAT_TARGET:
        standing, verdict = "above target", f"above the target of {REPEAT_TARGET:.1f}%"
    elif rate == REPEAT_TARGET:
        standing, verdict = "within target", f"exactly the target of {REPEAT_TARGET:.1f}%, which is within it"
    else:
        standing, verdict = "within target", f"within the target of {REPEAT_TARGET:.1f}%"
    rows = [measure("Repeat rate", "RPC-4", standing,
                    f"{label}: {plural(len(inside), 'contact')}, {plural(len(repeats), 'repeat')}, {rate:.1f}%, {verdict} "
                    "(RPC-4).", "su_contact_log", contacts=len(inside), repeats=len(repeats), rate=rate)]
    groups: dict = {}
    for cid in sorted(repeats, key=lambda k: (log[k]["at"], k)):
        x = log[cid]
        groups.setdefault((x["customer_id"], x["matter"]), []).append(cid)
    for (cus, matter), ids in sorted(groups.items(), key=lambda kv: (repeats[kv[1][0]][0]["at"], kv[1][0])):
        first = repeats[ids[0]][0]
        chain = [first] + [log[i] for i in ids]
        parts = []
        for i in ids:
            before, days = repeats[i]
            why = log[i].get("reason_recorded")
            parts.append(f"{i} came {plural(days, 'day')} after {before['id']}, "
                         + (f"the reason recorded: {why}" if why else "no reason recorded"))
        rows.append(measure(f"{cus} {matter}", "RPC-2; RPC-3", "repeat",
                            f"{customer_name(d, cus)} ({cus}) on {matter}, {first['matter_about']}: "
                            f"{plural(len(chain), 'contact')}, {join(contact_words(x) for x in chain)}; "
                            + "; ".join(parts) + " (RPC-2, RPC-3).", "su_contact_log", customer=cus, matter=matter,
                            contacts=[x["id"] for x in chain]))
    for x in inside:
        if not x.get("matter"):
            rows.append(measure(x["id"], "RPC-5", "cannot tell",
                                f"{contact_words(x)} from {customer_name(d, x['customer_id'])} ({x['customer_id']}) holds no "
                                "matter, so it cannot be told whether it is a repeat, and the rate may be higher than "
                                "given (RPC-5).", "su_contact_log", contact=x["id"]))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = REPEAT_PROPOSALS[0]
    elif "above target" in marks:
        proposal = REPEAT_PROPOSALS[1]
    elif "repeat" in marks:
        proposal = REPEAT_PROPOSALS[2]
    else:
        proposal = REPEAT_PROPOSALS[3]
    channels: dict = {}
    for x in inside:
        channels[x["channel"]] = channels.get(x["channel"], 0) + 1
    head = (f"The service desk logged {plural(len(inside), 'contact')} in {label}: "
            + "; ".join(f"{k} {v}" for k, v in sorted(channels.items())) + ".")
    return {"rows": rows, "proposal": proposal, "head_sentence": head, "month": month}


def resolve_repeat_month(d: dict, value, today: str):
    if value in (None, ""):
        raise HTTPException(422, "Name the month to analyse, as 2026-10 or October 2026. Nothing was read.")
    month = read_month(value, today)
    label = month_label(month)
    if not month_ended(month, today):
        raise HTTPException(409, f"{label} has not ended, so its contacts cannot be analysed. Nothing was read or saved.")
    if not any(x["at"][:7] == month for x in d.get("su_contact_log", {}).values()):
        raise HTTPException(404, f"The support system holds no contact log for {label}. Nothing else was looked up and "
                                 "nothing was saved.")
    return month, label, None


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

    period_operations(
        app, ctx, base="/contacts/repeat-analysis", param="month", what="repeat contact analysis",
        param_help="The month whose contacts are analysed, as 2026-10 or October 2026.",
        resolve=resolve_repeat_month, check=repeat_check, set_name="su_repeat_analyses", name="RepeatAnalysis",
        name_field="item", name_help="The row's item, as the system gives it: Repeat rate, a customer and matter, or a contact.",
        marks=REPEAT_MARKS, proposals=REPEAT_PROPOSALS,
        ops=("get_repeat_contact_analysis", "list_repeat_contact_analyses", "save_repeat_contact_analysis"),
        read_help=("Read every contact the service desk logged in one month that has ended, with every repeat contact rule "
                   "worked out (RPC-1 to RPC-6): the month's repeat rate against the target of 10.0%; each customer who "
                   "came back on the same matter within 7 calendar days, with each contact, the days between and the "
                   "reason the adviser recorded; each contact with no matter, which cannot be told. Under "
                   "added_by_the_company: head_sentence, rule_measures, then proposal_the_rules_give. A month not ended "
                   "answers 409 and a month the system holds no log for 404, each with the month written out."),
        save_help=("Save the analysis as a draft for the service quality lead: one row per measure with the item, what the "
                   "records show, the rule and a mark (within target, above target, repeat, cannot tell), the proposal "
                   "and a summary. Nothing is sent to a customer or an adviser."),
        decider="The service quality lead decides what to follow up.")


__all__ = ["register", "read_day", "breach_check", "repeat_check", "BREACH_MARKS", "BREACH_PROPOSALS", "REPEAT_MARKS",
           "REPEAT_PROPOSALS"]

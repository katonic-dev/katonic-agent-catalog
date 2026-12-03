"""Support, group 4: the service desk's six later agents, registered on the support app (support.py).

- Service Level Breach Review: the end-of-day queue of a day, each ticket's first response and resolution against its
  targets (SV-1, SV-2, SLB-1 to SLB-6), the breached and the about to breach with the reason.
- Repeat Contact Analysis: the contacts logged in a month, the customers who came back on the same matter within 7 days
  and the reason recorded, the month's repeat rate against its target (RPC-1 to RPC-6).
- Goodwill Credit Check: a proposed goodwill credit against the proposer's limit, the customer's goodwill in 365 days,
  the reasons the rule allows and the ticket it names (GW-1 to GW-6).
- Vulnerable Customer Flag Review: one conversation, whole, with whether it was recorded whole and any flag on file for
  the customer, and the indicators VI-1 to VI-6 with the handling step of each (VF-1 to VF-6). Which indicator a line
  holds is read by the workflow's one model step, and code checks that answer against the lines.
- Macro and Template Audit: one template set, each template's quoted policy values against the values in force and its
  last review against the 180 days allowed (TPA-1 to TPA-6).
- Handover Note Preparation: one handover, each item handed over with its state against the handover time: done, open,
  overdue, waiting on customer, or cannot tell where no time due is recorded (HN-1 to HN-6).

Each agent has one read that gives the whole case with every rule measured, the list of the drafts saved on it and the
save of a draft, as every other part of the support system has. Nothing here sends, credits, assigns, flags, changes a
template or hands a case over.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import HTTPException

from ..common import Ctx, not_found
from .support_shared import (FIRST_RESPONSE_HOURS, c, case_operations, employee_name, money_c, one, RESOLUTION_DAYS, customer_name, days_between, join, long_date,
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


# ================================================================ Goodwill Credit Check
GOODWILL_MARKS = ("within", "over the limit", "cannot tell")
GOODWILL_PROPOSALS = ("for the team leader, the missing record first",
                      "for the customer service lead, over the limit",
                      "for the team leader, within the limits")
GOODWILL_REASONS = ("a late delivery", "a missed visit", "a service failure", "damage in delivery")
ADVISER_LIMIT = 25000  # cents
TEAM_LEADER_LIMIT = 100000
CUSTOMER_LIMIT = 150000
GOODWILL_DAYS = 365


def proposer_limit(title: str) -> tuple[int | None, str]:
    if title.startswith("customer service adviser"):
        return ADVISER_LIMIT, "a customer service adviser"
    if title.startswith("team leader"):
        return TEAM_LEADER_LIMIT, "a team leader"
    if title == "customer service lead":
        return None, "the customer service lead"
    return 0, f"a {title}, who may propose none"


def goodwill_check(d: dict, x: dict, today: str) -> dict:
    amount = c(x["amount"])
    title = d.get("rg_employees", {}).get(x["proposed_by"], {}).get("title", "")
    limit, who = proposer_limit(title)
    by = f"{employee_name(d, x['proposed_by'])} ({x['proposed_by']}), {who}"
    rows = []
    if limit is None:
        rows.append(measure("Proposer's limit", "GW-1", "within",
                            f"Proposed by {by}, who may propose any amount; {money_c(amount)} (GW-1).", "su_goodwill_credits"))
    elif amount <= limit:
        exact = ", exactly the limit, which is within it" if amount == limit else ", within it"
        rows.append(measure("Proposer's limit", "GW-1", "within",
                            f"Proposed by {by}, who may propose up to and including {money_c(limit)}; {money_c(amount)}"
                            f"{exact} (GW-1).", "su_goodwill_credits"))
    else:
        rows.append(measure("Proposer's limit", "GW-1", "over the limit",
                            f"Proposed by {by}, who may propose up to and including {money_c(limit)}; {money_c(amount)} is "
                            f"{money_c(amount - limit)} over it (GW-1).", "su_goodwill_credits"))
    def back(g):
        return days_between(g["given_on"], x["proposed_on"])

    held = [g for g in d.get("su_goodwill_credits", {}).values()
            if g["customer_id"] == x["customer_id"] and g["state"] == "given" and g["given_on"]]
    given = sorted((g for g in held if 0 <= back(g) <= GOODWILL_DAYS), key=lambda g: g["given_on"])
    older = sorted((g for g in held if back(g) > GOODWILL_DAYS), key=lambda g: g["given_on"])
    before = sum(c(g["amount"]) for g in given)
    total = before + amount
    listed = (join(f"{g['id']}, {money_c(c(g['amount']))} on {long_date(g['given_on'])}" for g in given)
              if given else "no goodwill credit")
    not_counted = (" " + join(f"{g['id']} ({long_date(g['given_on'])}, {days_between(g['given_on'], x['proposed_on'])} days "
                              "before)" for g in older) + " is not counted.") if older else ""
    head = (f"{customer_name(d, x['customer_id'])} ({x['customer_id']}) was given {listed} in the 365 days before "
            f"{long_date(x['proposed_on'])}, {money_c(before)}; with this credit {money_c(total)}")
    if total <= CUSTOMER_LIMIT:
        exact = ", exactly the limit, which is within it" if total == CUSTOMER_LIMIT else ", within it"
        rows.append(measure("Customer's 365 days", "GW-2", "within",
                            f"{head}, against the limit of {money_c(CUSTOMER_LIMIT)}{exact} (GW-2).{not_counted}",
                            "su_goodwill_credits", given=[g["id"] for g in given], total=total))
    else:
        rows.append(measure("Customer's 365 days", "GW-2", "over the limit",
                            f"{head}, {money_c(total - CUSTOMER_LIMIT)} over the limit of {money_c(CUSTOMER_LIMIT)} (GW-2)."
                            f"{not_counted}", "su_goodwill_credits", given=[g["id"] for g in given], total=total))
    if x["reason"] in GOODWILL_REASONS:
        rows.append(measure("Reason", "GW-3", "within", f"The reason given is {x['reason']}, one the rule allows (GW-3).",
                            "su_goodwill_credits"))
    else:
        rows.append(measure("Reason", "GW-3", "cannot tell",
                            f"The reason given is {x['reason']}; the rules hold nothing on it, so it cannot be told (GW-3).",
                            "su_goodwill_credits"))
    tk = d.get("su_tickets", {}).get(x.get("ticket_id") or "")
    if not x.get("ticket_id"):
        rows.append(measure("Ticket", "GW-4", "cannot tell",
                            f"{x['id']} names no ticket, so the failure it is for cannot be checked (GW-4).",
                            "su_goodwill_credits"))
    elif tk is None or tk.get("customer_id") != x["customer_id"]:
        rows.append(measure("Ticket", "GW-4", "cannot tell",
                            f"{x['id']} names {x['ticket_id']}, which is not a ticket held for "
                            f"{customer_name(d, x['customer_id'])}, so the failure cannot be checked (GW-4).",
                            "su_goodwill_credits"))
    else:
        rows.append(measure("Ticket", "GW-4", "within",
                            f"{x['id']} names {tk['id']}, {tk['subject']}, opened {long_time(tk['opened_at'])} for "
                            f"{customer_name(d, x['customer_id'])} (GW-4).", "su_goodwill_credits", ticket=tk["id"]))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = GOODWILL_PROPOSALS[0]
    elif "over the limit" in marks:
        proposal = GOODWILL_PROPOSALS[1]
    else:
        proposal = GOODWILL_PROPOSALS[2]
    head_sentence = (f"{x['id']}: a goodwill credit of {money_c(amount)} to {customer_name(d, x['customer_id'])} "
                     f"({x['customer_id']}) for {x['reason']}, proposed by {employee_name(d, x['proposed_by'])} "
                     f"({x['proposed_by']}) on {long_date(x['proposed_on'])}, naming "
                     f"{x.get('ticket_id') or 'no ticket'}.")
    return {"rows": rows, "proposal": proposal, "head_sentence": head_sentence}


def find_goodwill(d: dict, ident, today: str) -> dict:
    x = one(d, "su_goodwill_credits", "goodwill credit", ident)
    if x["state"] != "proposed":
        raise HTTPException(409, f"{x['id']} was given on {long_date(x['given_on'])}; only a proposed credit is checked. "
                                 "Nothing was saved.")
    return x


# ================================================================ Vulnerable Customer Flag Review
FLAG_READ_MARKS = ("clear", "cannot tell", "flag on file")
FLAG_MARKS = ("urgent", "cannot tell", "flag on file", "indicator", "clear")
FLAG_PROPOSALS = ("for the customer service lead today, a risk of harm",
                  "for the customer service lead, the part not recorded first",
                  "for the customer service lead, against the flag on file",
                  "for the customer service lead, a flag to decide",
                  "for the customer service lead, no flag proposed")


def length_words(seconds: int) -> str:
    m, sec = divmod(int(seconds), 60)
    parts = ([plural(m, "minute")] if m else []) + ([plural(sec, "second")] if sec else [])
    return " ".join(parts) or "0 seconds"


def flag_check(d: dict, x: dict, today: str) -> dict:
    who = f"{x['contact_name']} of {customer_name(d, x['customer_id'])} ({x['customer_id']})"
    head = (f"{x['id']}: a {x['channel']} with {who} on {long_time(x['started_at'])}, {length_words(x['length_seconds'])}, "
            f"{plural(len(x['lines']), 'line')}.")
    gap = x.get("recording_gap")
    if gap:
        rows = [measure("Conversation", "VF-5", "cannot tell",
                        f"The recording of {x['id']} paused from {length_words(gap['from_second'])} in for "
                        f"{length_words(gap['seconds'])}, so whether an indicator was said in that part cannot be told "
                        "(VF-5).", "su_service_conversations", from_second=gap["from_second"], seconds=gap["seconds"])]
    else:
        rows = [measure("Conversation", "VF-5", "clear",
                        f"{x['id']} was recorded whole: {plural(len(x['lines']), 'line')} over "
                        f"{length_words(x['length_seconds'])} (VF-5).", "su_service_conversations")]
    held = [f for f in d.get("su_vulnerability_flags", {}).values() if f["customer_id"] == x["customer_id"]]
    names = d.get("su_vulnerability_indicators", {})
    if held:
        f = held[0]
        rows.append(measure("Flag on file", "VF-4", "flag on file",
                            f"{f['id']} is on file for {customer_name(d, x['customer_id'])} ({x['customer_id']}), set on "
                            f"{long_date(f['set_on'])} by {employee_name(d, f['set_by'])} ({f['set_by']}), for "
                            + join(f"{i}, {names[i]['name']}" for i in f["indicators"])
                            + ". No second flag is proposed (VF-4).", "su_vulnerability_flags", flag=f["id"]))
    else:
        rows.append(measure("Flag on file", "VF-4", "clear",
                            f"No flag is on file for {customer_name(d, x['customer_id'])} ({x['customer_id']}) (VF-4).",
                            "su_vulnerability_flags"))
    marks = [r["standing"] for r in rows]
    proposal = (FLAG_PROPOSALS[1] if "cannot tell" in marks else FLAG_PROPOSALS[2] if "flag on file" in marks
                else FLAG_PROPOSALS[4])
    indicators = [{"id": i["id"], "name": i["name"], "means": i["means"], "handling_step": i["handling_step"]}
                  for i in sorted(names.values(), key=lambda i: int(i["id"].split("-")[1]))]
    return {"rows": rows, "proposal": proposal, "head_sentence": head, "indicators": indicators,
            "speakers_who_count": ["customer", "third party"],
            "flag_on_file": held[0]["id"] if held else None}


def find_conversation(d: dict, ident, today: str) -> dict:
    return one(d, "su_service_conversations", "conversation", ident)


# ================================================================ Macro and Template Audit
TEMPLATE_MARKS = ("current", "out of date", "review due", "cannot tell")
TEMPLATE_PROPOSALS = ("for the service quality lead, the templates that cannot be told first",
                      "for the service quality lead, the out of date templates first",
                      "for the service quality lead, the reviews due",
                      "for the service quality lead, every template current")
REVIEW_DAYS = 180
WORST = ("cannot tell", "out of date", "review due", "current")


def template_row(d: dict, t: dict, today: str) -> dict:
    policies = d.get("su_policy_values", {})
    parts, marks = [], []
    for q in t["quotes"]:
        pv = policies.get(q["policy"])
        if pv is None:
            parts.append(f"quotes {q['policy']}, \"{q['value']}\", a policy the policy list does not hold, so it cannot "
                         "be told (TPA-3)")
            marks.append("cannot tell")
        elif q["value"] == pv["value"]:
            changed = (f", changed on {long_date(pv['in_force_from'])} from \"{pv['value_before']}\"; the value quoted is "
                       "the one in force (TPA-4)") if pv.get("value_before") and t.get("last_reviewed") and \
                pv["in_force_from"] > t["last_reviewed"] else ""
            parts.append(f"quotes {pv['what']} ({pv['id']}) as \"{q['value']}\", the value in force{changed} (TPA-1)")
            marks.append("current")
        else:
            parts.append(f"quotes {pv['what']} ({pv['id']}) as \"{q['value']}\"; the value in force since "
                         f"{long_date(pv['in_force_from'])} is \"{pv['value']}\" (TPA-1)")
            marks.append("out of date")
    if not t["quotes"]:
        parts.append("quotes no policy value")
    if not t.get("last_reviewed"):
        parts.append("has no review recorded, so whether its review is due cannot be told (TPA-3)")
        marks.append("cannot tell")
    else:
        days = days_between(t["last_reviewed"], today)
        if days <= REVIEW_DAYS:
            exact = ", exactly the 180 allowed, which is within them" if days == REVIEW_DAYS else ""
            parts.append(f"was last reviewed on {long_date(t['last_reviewed'])}, {plural(days, 'day')} before "
                         f"{long_date(today)}{exact} (TPA-2)")
            marks.append("current")
        else:
            parts.append(f"was last reviewed on {long_date(t['last_reviewed'])}, {plural(days, 'day')} before "
                         f"{long_date(today)}, more than the 180 allowed, so its review is due (TPA-2)")
            marks.append("review due")
    standing = next(w for w in WORST if w in marks)
    return measure(t["id"], "TPA-1; TPA-2" if standing != "cannot tell" else "TPA-3", standing,
                   f"{t['id']}, {t['title']}: " + "; ".join(parts) + ".", "su_template_sets", template=t["id"])


def template_check(d: dict, x: dict, today: str) -> dict:
    rows = [template_row(d, t, today) for t in x["templates"]]
    marks = [r["standing"] for r in rows]
    proposal = next(p for w, p in zip(WORST, TEMPLATE_PROPOSALS) if w in marks)
    head = (f"{x['id']}, {x['name']}: {plural(len(x['templates']), 'template')}, owned by "
            f"{employee_name(d, x['owner'])} ({x['owner']}), audited on {long_date(today)}.")
    return {"rows": rows, "proposal": proposal, "head_sentence": head}


def find_template_set(d: dict, ident, today: str) -> dict:
    return one(d, "su_template_sets", "template set", ident)


# ================================================================ Handover Note Preparation
HANDOVER_MARKS = ("done", "open", "overdue", "waiting on customer", "cannot tell")
HANDOVER_PROPOSALS = ("for the adviser taking over, the items with no time due first",
                      "for the adviser taking over, the overdue items first",
                      "for the adviser taking over, the open items by time due",
                      "for the adviser taking over, the items waiting on customers",
                      "for the adviser taking over, nothing left open")
HANDOVER_ORDER = ("cannot tell", "overdue", "open", "waiting on customer")


def handover_row(d: dict, x: dict, i: dict) -> dict:
    who = f"{customer_name(d, i['customer_id'])} ({i['customer_id']})"
    last = (f"; last contact with the customer {long_time(i['last_contact_at'])}" if i.get("last_contact_at")
            else "; no contact with the customer recorded")
    head = f"{i['id']}, {i['subject']}, for {who}"
    if i["state"] == "resolved":
        return measure(i["id"], "HN-2", "done", f"{head}: resolved before the handover{last} (HN-2).", "su_handovers")
    if i["state"] == "waiting on customer":
        due = f", due {long_time(i['due_at'])} before it waited" if i.get("due_at") else ""
        return measure(i["id"], "HN-4", "waiting on customer",
                       f"{head}: waiting on the customer{due}; the time due starts again when the customer answers{last} "
                       "(HN-4).", "su_handovers")
    if not i.get("due_at"):
        return measure(i["id"], "HN-5", "cannot tell",
                       f"{head}: open, with no time due recorded, so whether it is overdue cannot be told{last} (HN-5).",
                       "su_handovers")
    if i["due_at"] <= x["handover_at"]:
        exact = ", exactly the handover time, which counts as overdue" if i["due_at"] == x["handover_at"] else \
            ", before the handover time"
        return measure(i["id"], "HN-3", "overdue", f"{head}: open, due {long_time(i['due_at'])}{exact}{last} (HN-3).",
                       "su_handovers")
    return measure(i["id"], "HN-3", "open", f"{head}: open, due {long_time(i['due_at'])}, after the handover time{last} "
                   "(HN-3).", "su_handovers")


def handover_check(d: dict, x: dict, today: str) -> dict:
    items = sorted(x["items"], key=lambda i: (i.get("due_at") is None, i.get("due_at") or "", i["id"]))
    rows = [handover_row(d, x, i) for i in items]
    marks = [r["standing"] for r in rows]
    proposal = next((p for w, p in zip(HANDOVER_ORDER, HANDOVER_PROPOSALS) if w in marks), HANDOVER_PROPOSALS[4])
    head = (f"{x['id']}: {employee_name(d, x['from_employee'])} ({x['from_employee']}) hands over to "
            f"{employee_name(d, x['to_employee'])} ({x['to_employee']}) on {long_time(x['handover_at'])}, "
            f"{plural(len(items), 'item')}.")
    return {"rows": rows, "proposal": proposal, "head_sentence": head}


def find_handover(d: dict, ident, today: str) -> dict:
    return one(d, "su_handovers", "handover", ident)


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

    case_operations(
        app, ctx, base="/goodwill-credits", param="credit_id", example="GWC-4851", what="goodwill credit",
        find=find_goodwill, check=goodwill_check, drafts=("drafts_goodwill", "goodwill checks"), name="GoodwillCheck",
        name_field="check", name_help="The check, as the system names it: Proposer's limit, Customer's 365 days, Reason, Ticket.",
        marks=GOODWILL_MARKS, proposals=GOODWILL_PROPOSALS,
        ops=("get_goodwill_credit_check", "list_goodwill_credit_checks", "save_goodwill_credit_check"),
        read_help=("Read a proposed goodwill credit with every goodwill rule worked out (GW-1 to GW-6): the proposer's limit "
                   "by their role (a customer service adviser up to and including USD 250.00, a team leader up to and "
                   "including USD 1,000.00), the customer's goodwill credits given in the 365 days up to the day proposed "
                   "with this one against USD 1,500.00, the reason against the reasons the rule allows, and the ticket it "
                   "names. Under added_by_the_company: head_sentence, rule_measures, then proposal_the_rules_give. A credit "
                   "already given answers 409."),
        save_help=("Save the check as a draft for the team leader: one row per check with what the records show, the rule "
                   "and a mark (within, over the limit, cannot tell), the proposal and a summary. Nothing is credited."),
        decider="The team leader approves a credit within the limits and the customer service lead decides one over a limit.")

    case_operations(
        app, ctx, base="/conversations", param="conversation_id", example="CNV-4902", what="conversation",
        find=find_conversation, check=flag_check, drafts=("drafts_flag_review", "flag reviews"), name="FlagReview",
        name_field="item", name_help="The row's item: Conversation, Flag on file, or an indicator found, as VI-3 at line 5.",
        marks=FLAG_MARKS, proposals=FLAG_PROPOSALS, read_path="flag-review", drafts_path="flag-reviews",
        ops=("get_vulnerable_customer_flag_review", "list_vulnerable_customer_flag_reviews",
             "save_vulnerable_customer_flag_review"),
        read_help=("Read one conversation whole, line by line with who spoke each line (customer, third party, adviser), "
                   "with the rules of a vulnerable customer flag worked out where the records settle them (VF-1 to VF-6): "
                   "whether the conversation was recorded whole, and any flag already on file for the customer. Under "
                   "added_by_the_company: head_sentence, rule_measures, proposal_the_rules_give (from those two rows "
                   "only), the indicators VI-1 to VI-6 with what each means and its handling step, and the speakers whose "
                   "lines count. Which indicator a line holds is not worked out here: that is read from the lines."),
        save_help=("Save the review as a draft for the customer service lead: one row per item with what the records "
                   "show, the rule and a mark (urgent, cannot tell, flag on file, indicator, clear), the proposal and a "
                   "summary with the handling note. No flag is set and the customer is told nothing."),
        decider="The customer service lead decides whether a flag is set.")

    case_operations(
        app, ctx, base="/template-sets", param="set_id", example="TPS-4951", what="template set",
        find=find_template_set, check=template_check, drafts=("drafts_template_audit", "template audits"),
        name="TemplateAudit", name_field="template", name_help="The template's id, as the system gives it (TPL-0000).",
        marks=TEMPLATE_MARKS, proposals=TEMPLATE_PROPOSALS, read_path="audit", drafts_path="audits",
        ops=("get_macro_and_template_audit", "list_macro_and_template_audits", "save_macro_and_template_audit"),
        read_help=("Read one set of reply templates with every template rule worked out (TPA-1 to TPA-6): for each "
                   "template, each policy value it quotes against the value in force, and its last review against the "
                   "180 days allowed, with its mark, the worst of its checks: current, out of date, review due, or cannot "
                   "tell where it quotes a policy the list does not hold or has no review recorded. Under "
                   "added_by_the_company: head_sentence, rule_measures (one per template, in the set's order), then "
                   "proposal_the_rules_give."),
        save_help=("Save the audit as a draft for the service quality lead: one row per template with the template, what "
                   "the records show, the rule and a mark (current, out of date, review due, cannot tell), the proposal "
                   "and a summary. No template is changed."),
        decider="The service quality lead decides each change to a template.")

    case_operations(
        app, ctx, base="/handovers", param="handover_id", example="HND-4962", what="handover",
        find=find_handover, check=handover_check, drafts=("drafts_handover_note", "handover notes"), name="HandoverNote",
        name_field="item", name_help="The item's id, as the system gives it (HNI-0000).",
        marks=HANDOVER_MARKS, proposals=HANDOVER_PROPOSALS, read_path="note", drafts_path="notes",
        ops=("get_handover_note", "list_handover_notes", "save_handover_note"),
        read_help=("Read one handover with every handover rule worked out (HN-1 to HN-6): each item handed over, in the "
                   "order of its time due, with its customer, its state against the handover time (done, open, overdue, "
                   "waiting on customer, or cannot tell where no time due is recorded) and the last contact with the "
                   "customer. Under added_by_the_company: head_sentence, rule_measures, then proposal_the_rules_give."),
        save_help=("Save the note as a draft for the adviser taking over: one row per item with the item, what the records "
                   "show, the rule and a mark (done, open, overdue, waiting on customer, cannot tell), the proposal and a "
                   "summary. No item changes owner."),
        decider="The adviser taking over works the items; the team leader decides any change of owner.")


__all__ = ["register", "read_day", "breach_check", "repeat_check", "BREACH_MARKS", "BREACH_PROPOSALS", "REPEAT_MARKS",
           "REPEAT_PROPOSALS"]

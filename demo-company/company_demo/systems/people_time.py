"""People, part 5 (HR group 2, hr/spec/02-pay-and-time.md): Leave Request Check (LR-1 to LR-8) and Timesheet and Overtime
Exceptions (TO-1 to TO-7), registered on the people app.

For a leave request the system counts the days on the employee's work week with the public holidays named and left out,
works out the balance before and after, the notice in working days, the run against the longest run, whether evidence is
needed, the request's days on a block list and whether the approver named is on it, and the team's members at work on each
day. For a week of time sheets it works out each day's hours with the break applied, the week's hours against the limit,
the overtime and the hours pre-approved, each late entry and early exit beyond the grace period, each missing day, each
rest between shifts, and the overtime split at the threshold of the assignment's conditions with the pay at each
multiplier. Nothing here approves, declines or changes leave, approves overtime or corrects a time sheet.
"""

from __future__ import annotations

from datetime import date, timedelta
from fractions import Fraction

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_common import MERIDIA_HOLIDAYS, clock, is_working_day, minutes_between
from ..seed_people_rules import ROSTERS_TEXT
from ..seed_registry import employee_of, named
from .people_shared import (days_text, draft_model, facts_of, first_that_applies, frac_to_float, grade_row, join,
                            long_date, long_time, measure, money, not_held, plural, read_date, row_model, strip, who,
                            words)

# ------------------------------------------------------------------ words of the area file
LR_MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "personal data point")
LR_PROPOSALS = ("for the line manager, every rule met", "back to the employee for the evidence the leave type asks",
                "for the line manager, a rule not met", "for the line manager, the records disagree",
                "for the line manager, the rules do not cover it")
TO_MARKS = ("exception", "overtime to pay", "disagree", "rules silent", "personal data point", "no exception")
TO_PROPOSALS = ("for the line manager and payroll, no exceptions", "for the line manager, exceptions to clear before payroll",
                "for payroll, overtime to pay as approved", "for the line manager and payroll, the records disagree",
                "for the line manager and payroll, the rules do not cover it")
GRACE = 10  # minutes (TO-3, TO-4)
WEEK_LIMIT = 48 * 60  # minutes (TO-1)
REST = 11 * 60  # minutes (TO-7)
WEEKDAY_WORDS = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh"}


# ------------------------------------------------------------------ small pieces
def iso(day: date) -> str:
    return day.isoformat()


def days_from(first: str, last: str) -> list[date]:
    out, day, end = [], date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    while day <= end:
        out.append(day)
        day += timedelta(days=1)
    return out


def holiday_name(day: date) -> str | None:
    return MERIDIA_HOLIDAYS.get((day.month, day.day))


def written_list(days) -> str:
    return join(long_date(x if isinstance(x, str) else iso(x)) for x in days)


def hm(minutes: int) -> str:
    return f"{minutes // 60} h {minutes % 60:02d}"


def work_week(d: dict, emp: str) -> list[int]:
    return list(facts_of(d, emp).get("work_week_days") or [1, 2, 3, 4, 5])


def week_words(week: list[int]) -> str:
    if week == [1, 2, 3, 4, 5]:
        return "the first five days of the week"
    return "the " + join(WEEKDAY_WORDS[n] for n in week) + " days of the week"


def working_days_strictly_between(first: str, second: str) -> int:
    """Working days after the first date and before the second, both left out (public holidays of Meridia left out)."""
    return sum(1 for day in days_from(first, second)[1:-1] if is_working_day(day))


def covers(lv: dict, day: str) -> bool:
    return lv["first_day"] <= day <= lv["last_day"]


def leave_on(d: dict, emp: str, day: str, states=("approved",), skip: str | None = None) -> dict | None:
    for lv in d.get("pp_leave_requests", {}).values():
        if lv.get("employee_id") == emp and lv.get("state") in states and lv["id"] != skip and covers(lv, day):
            return lv
    return None


def team_of(d: dict, emp: str) -> dict | None:
    return next((t for t in d.get("pp_teams", {}).values() if any(m["employee_id"] == emp for m in t["members"])), None)


def block_lists_for(d: dict, emp: dict) -> list[dict]:
    return [b for b in d.get("pp_block_lists", {}).values()
            if emp.get("cost_centre_id") in b.get("cost_centre_ids", []) or emp.get("department_id") == b.get("department_id")]


# ------------------------------------------------------------------ Leave Request Check
def count_days(first: str, last: str, week: list[int]) -> tuple[list[str], list[str]]:
    """The days of a request on the work week, public holidays left out; and each holiday inside it, named."""
    counted, named_h = [], []
    for day in days_from(first, last):
        if day.isoweekday() not in week:
            continue
        name = holiday_name(day)
        if name:
            named_h.append(f"{name}, {long_date(iso(day))}")
        else:
            counted.append(iso(day))
    return counted, named_h


def months_accrued(year: int, upto_month: int, start: str | None) -> int:
    return sum(1 for m in range(1, upto_month + 1) if not start or date(year, m, 1).isoformat() >= start[:10])


def booked_days(d: dict, lv: dict, today: str, week: list[int]) -> tuple[float, list[dict]]:
    total, recs = 0, []
    year = lv["first_day"][:4]
    for x in d.get("pp_leave_requests", {}).values():
        if (x.get("employee_id") != lv["employee_id"] or x["id"] == lv["id"] or x.get("state") != "approved"
                or x.get("leave_type") != lv["leave_type"] or x["last_day"] <= today or x["first_day"][:4] != year):
            continue
        days, _ = count_days(max(x["first_day"], (date.fromisoformat(today) + timedelta(days=1)).isoformat()),
                             x["last_day"], week)
        total += len(days)
        recs.append({"id": x["id"], "first_day": x["first_day"], "last_day": x["last_day"], "days": float(len(days)),
                     "approved_by": x.get("approved_by")})
    return float(total), recs


def sheet_days_for(d: dict, emp: str, first: str, last: str) -> list[dict]:
    """Each day of a time sheet of the employee inside the request's days, with the times entered."""
    out = []
    for ts in d.get("pp_time_sheets", {}).values():
        if ts.get("employee_id") != emp:
            continue
        for e in ts.get("days", []):
            if first <= e["date"] <= last:
                start, end = day_bounds(e)
                out.append({"time_sheet_id": ts["id"], "date": e["date"], "start": start, "end": end,
                            "hours": hm(worked_minutes(e))})
    return sorted(out, key=lambda x: x["date"])


def leave_check(d: dict, lv: dict, today: str) -> dict:
    lv = {**lv, "approver_named_id": lv.get("approver_named_id") or lv.get("approved_by")}
    emp = employee_of(d, lv["employee_id"]) or {}
    kind = lv["leave_type"]
    lt = d.get("pp_leave_types", {}).get(kind, {})
    week = work_week(d, lv["employee_id"])
    counted, holidays = count_days(lv["first_day"], lv["last_day"], week)
    n = len(counted)
    worked = [x for x in sheet_days_for(d, lv["employee_id"], lv["first_day"], lv["last_day"]) if x["date"] in counted]
    n_by_sheet = n - len({x["date"] for x in worked})
    disagree = bool(worked)
    annual, sick, family = kind == "annual leave", kind == "sick leave", kind == "family care leave"
    rows, stand = [], {}
    added: dict = {}

    def add(rule, standing, sentence, source, **facts):
        rows.append(measure(rule, rule, standing, sentence, source, **facts))
        stand[rule] = standing

    # LR-1
    span = f"{long_date(lv['first_day'])} to {long_date(lv['last_day'])}"
    hol_text = (f"{join(holidays)} named and not counted" if holidays else "no public holiday inside")
    on_week = "" if week == [1, 2, 3, 4, 5] else f" on the employee's work week ({week_words(week)})"
    if disagree:
        ws = worked[0]
        add("LR-1", "disagree",
            f"By {lv['id']}, {plural(n, 'working day')}{on_week} ({written_list(counted)}), {hol_text}. By "
            f"{ws['time_sheet_id']}, {long_date(ws['date'])} worked, {clock(ws['start'])} to {clock(ws['end'])}, "
            f"{ws['hours']}, so {plural(n_by_sheet, 'working day')}. Neither is chosen.",
            f"the leave request and {join(sorted({x['time_sheet_id'] for x in worked}))}",
            days_by_the_request=n, days_by_the_time_sheet=n_by_sheet, holidays_named=holidays,
            days_worked_by_the_time_sheet=[x["date"] for x in worked])
    else:
        add("LR-1", "met", f"{plural(n, 'working day')}{on_week}, {span}, {hol_text}.", "the leave request",
            days_counted=n, holidays_named=holidays)
    added.update(days_counted=n, days_counted_list=counted, holidays_named=holidays, work_week_days=week,
                 work_week=week_words(week))
    if disagree:
        added["days_by_the_time_sheet"] = n_by_sheet

    # LR-2
    year = int(lv["first_day"][:4])
    rec = d.get("pp_leave_records", {}).get(f"LB-{lv['employee_id']}-{year}")
    booked, booked_recs = booked_days(d, lv, today, week)
    balance: dict = {"booked": booked, "booked_records": booked_recs}
    if sick:
        add("LR-2", "does not apply", "Sick leave takes no balance check.", "the leave type")
    elif rec is None:
        add("LR-2", "rules silent", f"The people system holds no leave record for {year}: the balance cannot be told.",
            "the leave record")
    elif annual:
        days = grade_row(d, emp.get("grade")).get("annual_leave_days")
        carried = min(Fraction(str(rec.get("carried_over") or 0)), 5)
        taken = Fraction(str(rec.get("taken") or 0))
        if week != [1, 2, 3, 4, 5] or days is None:
            add("LR-2", "rules silent",
                f"The grade table's {days} days are for a full-time contract, and it says nothing about a part-time "
                f"contract's leave: the accrual to date and the balance cannot be told. The leave record gives taken "
                f"{days_text(float(taken))} and carried over {days_text(float(carried))}; nothing is worked out from a "
                "guess.", "the grade table and the leave record", accrual_to_date="cannot be told",
                taken=float(taken), carried_over=float(carried), balance_before="cannot be told",
                balance_after="cannot be told")
            balance.update(accrual_to_date="cannot be told", carried_over=float(carried), taken=float(taken),
                           balance_before="cannot be told", balance_after="cannot be told")
        else:
            months = months_accrued(year, int(lv["first_day"][5:7]), emp.get("start_date"))
            accrual = Fraction(days * months, 12)
            before = accrual + carried - taken - Fraction(str(booked))
            after = before - n
            ok = after >= -3
            each = Fraction(days, 12)
            booked_text = join(f"{r['id']}, {long_date(r['first_day'])} to {long_date(r['last_day'])}" for r in booked_recs)
            tail =("inside the minus 3.0 the type allows" if ok and after < 0 else "at or above zero" if ok
                    else f"below the minus 3.0 the type allows, by {days_text(frac_to_float(-3 - after))}")
            add("LR-2", "met" if ok else "not met",
                f"Accrual to date {days_text(frac_to_float(accrual))} ({months} accruals of {days_text(frac_to_float(each))}), "
                f"carried over {days_text(float(carried))}, taken {days_text(float(taken))}, booked {days_text(booked)}"
                + (f" ({booked_text})" if booked_recs else "")
                + f": balance before {days_text(frac_to_float(before))}, after the request's {plural(n, 'day')} "
                f"{'minus ' + days_text(frac_to_float(-after)) if after < 0 else days_text(frac_to_float(after))}, {tail}.",
                "the leave record and the grade table", accrual_to_date=frac_to_float(accrual), accruals=months,
                carried_over=float(carried), taken=float(taken), booked=booked, balance_before=frac_to_float(before),
                balance_after=frac_to_float(after), lowest_allowed=-3.0)
            balance.update(accrual_to_date=frac_to_float(accrual), carried_over=float(carried), taken=float(taken),
                           balance_before=frac_to_float(before), balance_after=frac_to_float(after))
    else:  # family care leave
        granted = Fraction(str(rec.get("family_care_granted", 5.0)))
        taken = Fraction(str(rec.get("family_care_taken") or 0))
        before = granted - taken - Fraction(str(booked))
        after = before - n
        ok = after >= 0
        add("LR-2", "met" if ok else "not met",
            f"Granted {days_text(float(granted))}, taken {days_text(float(taken))}, booked {days_text(booked)}: balance "
            f"before {days_text(frac_to_float(before))}, after the request's {plural(n, 'day')} {days_text(frac_to_float(after))}"
            + ("." if ok else ", below 0."), "the leave record", granted=float(granted), taken=float(taken), booked=booked,
            balance_before=frac_to_float(before), balance_after=frac_to_float(after), lowest_allowed=0.0)
        balance.update(granted=float(granted), taken=float(taken), balance_before=frac_to_float(before),
                       balance_after=frac_to_float(after))
    added["balance"] = balance

    # LR-3
    notice = working_days_strictly_between(lv["submitted_at"][:10], lv["first_day"]) if lv.get("submitted_at") else None
    added["notice_working_days"] = notice if notice is not None else "cannot be told"
    if annual and notice is None:
        add("LR-3", "rules silent", "The request holds no time of submission: the notice cannot be told.",
            "the leave request")
    elif annual:
        need = lt.get("notice_working_days_short", 2) if n <= lt.get("short_request_up_to_working_days", 5) \
            else lt.get("notice_working_days_long", 10)
        ok = notice >= need
        diff = notice - need
        add("LR-3", "met" if ok else "not met",
            f"Submitted {long_time(lv['submitted_at'])}: {plural(notice, 'working day')}' notice before "
            f"{long_date(lv['first_day'])} against {need}"
            + (f", {diff} more." if diff > 0 else ", exactly the notice." if ok else f", short by {-diff}."),
            "the leave request", notice_working_days=notice, notice_needed=need)
        added["notice_needed"] = need
    else:
        add("LR-3", "does not apply", f"{kind.capitalize()} needs no notice.", "the leave type")

    # LR-4
    limit = lt.get("longest_run_working_days")
    if limit is None:
        add("LR-4", "does not apply", "Sick leave holds no longest run.", "the leave type")
    else:
        ok = n <= limit
        add("LR-4", "met" if ok else "not met", f"{n} working {'day' if n == 1 else 'days'} against {limit}" + ("." if ok else f", {n - limit} over."),
            "the leave type", run=n, longest_run=limit)
    added["longest_run"] = limit

    # LR-5
    above = lt.get("evidence_needed_above_working_days")
    ev = lv.get("evidence") or {}
    if above is None:
        add("LR-5", "does not apply", "Annual leave needs no evidence.", "the leave type")
        added["evidence_needed"] = False
    else:
        counts = [n] + ([n_by_sheet] if disagree else [])
        needed = [c > above for c in counts]
        kind_ev = lt.get("evidence_kind")
        cat = f" The category only: \"{ev.get('category')}\"." if ev.get("category") else ""
        if not any(needed):
            under = "Under both counts, " if disagree else ""
            add("LR-5", "met", f"{under}{' and '.join(str(c) for c in counts)} working {'day' if counts == [1] else 'days'}, not more than {above}: no "
                f"{kind_ev[2:] if kind_ev.startswith('a ') else kind_ev} needed.{cat}", "the leave request",
                evidence_needed=False, evidence_category=ev.get("category"), evidence_held=ev.get("held"))
            added["evidence_needed"] = False
        else:
            held = bool(ev.get("held"))
            add("LR-5", "met" if held else "not met",
                f"{n} working {'day' if n == 1 else 'days'}, more than {above}: {kind_ev} is needed and it is "
                f"{'held' if held else 'not held'}.{cat}", "the leave request", evidence_needed=True,
                evidence_category=ev.get("category"), evidence_held=held)
            added["evidence_needed"] = True

    # LR-6
    blocks = block_lists_for(d, emp) if annual else []
    on_block, approver_ok, block_names = [], None, []
    if not annual:
        add("LR-6", "does not apply", f"{kind.capitalize()}: block days do not apply.", "the leave type")
    elif not blocks:
        team = team_of(d, lv["employee_id"])
        add("LR-6", "does not apply", f"The team{' ' + team['name'] if team else ''} holds no block list.", "the block lists")
    else:
        for b in blocks:
            days_b = [x for x in counted if b["first_day"] <= x <= b["last_day"]]
            if days_b:
                on_block += days_b
                block_names.append(b)
        if not on_block:
            add("LR-6", "does not apply", f"No day of the request is on a block list ({join(b['name'] for b in blocks)}).",
                "the block list")
        else:
            approvers = sorted({a for b in block_names for a in b.get("approver_ids", [])})
            approver_ok = lv.get("approver_named_id") in approvers
            add("LR-6", "met" if approver_ok else "not met",
                f"{written_list(on_block)} {'is' if len(on_block) == 1 else 'are'} on the {join(b['name'] for b in block_names)} "
                f"block list; the approver named, {who(d, lv.get('approver_named_id'))}, "
                + ("is on it." if approver_ok else f"is not on it; the list names {join(who(d, a) for a in approvers)}."),
                "the block list", block_days=on_block, approvers_on_the_list=approvers, approver_on_the_list=approver_ok)
    added.update(block_days=on_block, approver_named_on_the_block_list=approver_ok)

    # LR-7
    by_day = []
    team = team_of(d, lv["employee_id"])
    if not annual:
        add("LR-7", "does not apply", f"{kind.capitalize()}: team cover does not apply.", "the leave type")
    elif team is None:
        add("LR-7", "rules silent", "The people system holds no team for the employee: the cover cannot be told.", "the teams")
    else:
        minimum = team["minimum_at_work"]
        for day in counted:
            members = [m["employee_id"] for m in team["members"]
                       if m["employee_id"] != lv["employee_id"] and (not m.get("member_from") or m["member_from"] <= day)]
            away = [(m, leave_on(d, m, day)) for m in members]
            away = [(m, x) for m, x in away if x]
            at_work = len(members) - len(away)
            by_day.append({"date": day, "at_work": at_work, "minimum": minimum,
                           "away": [{"employee_id": m, "leave_id": x["id"]} for m, x in away],
                           "standing": "met" if at_work >= minimum else "not met"})
        short = [x for x in by_day if x["at_work"] < minimum]
        exact = [x for x in by_day if x["at_work"] == minimum]
        others = [x for x in by_day if x["at_work"] > minimum]
        parts = []
        for x in short:
            parts.append(f"{x['at_work']} at work on {long_date(x['date'])} against {minimum}, short by {minimum - x['at_work']}")
        if exact:
            parts.append(f"{exact[0]['at_work']} at work on {written_list(x['date'] for x in exact)}, exactly the minimum, met")
        if others:
            counts = sorted({x["at_work"] for x in others})
            parts.append(f"{' or '.join(str(c) for c in counts)} on the other days" if short or exact
                         else f"{' or '.join(str(c) for c in counts)} at work on every day against {minimum}")
        add("LR-7", "not met" if short else "met",
            f"Team {team['name']}, {len(team['members'])} members, minimum {minimum}: " + "; ".join(parts) + ".",
            "the team and its approved leave", team=team["name"], minimum=minimum,
            short_days=[x["date"] for x in short], days_exactly_at_the_minimum=[x["date"] for x in exact])
    added["members_at_work_by_day"] = by_day

    # LR-8
    mgr = emp.get("manager_id")
    ok = lv.get("approver_named_id") == mgr
    add("LR-8", "met" if ok else "not met",
        f"The approver named, {who(d, lv.get('approver_named_id'))}, "
        + ("is the line manager on the register." if ok else f"is not the line manager on the register, {who(d, mgr)}."),
        "the register", approver_named=lv.get("approver_named_id"), line_manager=mgr)

    withheld = sum(1 for x in lv.get("notes", []) if x.get("personal_details"))
    if withheld:
        rows.append(measure("Note on the request", "personal data", "personal data point",
                            f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                            "the leave request"))
    found = list(stand.values())
    not_met = [r for r, s in stand.items() if s == "not met"]
    order = "silent" if "rules silent" in found else "disagree" if "disagree" in found else \
        "rule" if any(r != "LR-5" for r in not_met) else "evidence" if not_met else "met"
    proposal = {"silent": LR_PROPOSALS[4], "disagree": LR_PROPOSALS[3], "rule": LR_PROPOSALS[2],
                "evidence": LR_PROPOSALS[1], "met": LR_PROPOSALS[0]}[order]
    return {"rows": rows, "proposal": proposal, "notes_withheld": withheld, "added": added, "worked": worked}


LR_ROW = row_model("LeaveRequestCheckRow", "rule", "The rule, for example LR-2 balance, or Note on the request. Never a "
                   "hyphen.", "what_the_request_shows", "source",
                   "The record the row rests on (the leave request, the leave record, the team, the block list, the register). "
                   "A hyphen when there is none.", LR_MARKS)
LR_DRAFT = draft_model("LeaveRequestCheck", LR_ROW, LR_PROPOSALS,
                       "LR-1 to LR-8 a row each, in order; then a personal data point row for a withheld note.")


# ------------------------------------------------------------------ time sheets
def day_bounds(e: dict) -> tuple[str, str]:
    if e.get("parts"):
        return e["parts"][0]["start"], e["parts"][-1]["end"]
    return e["start"], e["end"]


def part_minutes(start: str, end: str) -> tuple[int, int]:
    span = minutes_between(start, end)
    brk = 30 if span > 5 * 60 else 0
    return span - brk, brk


def worked_minutes(e: dict) -> int:
    parts = e.get("parts") or [{"start": e["start"], "end": e["end"]}]
    return sum(part_minutes(p["start"], p["end"])[0] for p in parts)


def break_minutes(e: dict) -> int:
    parts = e.get("parts") or [{"start": e["start"], "end": e["end"]}]
    return sum(part_minutes(p["start"], p["end"])[1] for p in parts)


def rostered_times(roster: dict, day: str) -> tuple[str, str]:
    first, last = roster["parts"][0], roster["parts"][-1]
    end_day = day
    if last["end"] < last["start"]:
        end_day = iso(date.fromisoformat(day) + timedelta(days=1))
    return f"{day}T{first['start']}", f"{end_day}T{last['end']}"


def base_salary(d: dict, emp: str) -> tuple[float | None, str | None]:
    slips = [s for s in d.get("py_payslips", {}).values() if s.get("employee_id") == emp]
    if not slips:
        return None, None
    latest = max(slips, key=lambda s: s.get("period", ""))
    return latest.get("base_salary_yearly"), latest.get("id")


def cents(f: Fraction) -> float:
    return float(int(f * 100 + Fraction(1, 2)) / 100)


def analyse(d: dict, ts: dict, days: list[dict]) -> dict:
    """Every figure of one time sheet worked out from the days given (the sheet's own or with a second record's day)."""
    roster = d.get("pp_rosters", {}).get(ts["roster"], {})
    cond_name = roster.get("overtime_conditions")
    cond = d.get("py_overtime_conditions", {}).get(cond_name) if cond_name else None
    emp = employee_of(d, ts["employee_id"]) or {}
    week = [date.fromisoformat(ts["week_start"]) + timedelta(days=i) for i in range(7)]
    holidays = {iso(x): holiday_name(x) for x in week if holiday_name(x) and x.isoweekday() <= 5}
    rostered = [iso(x) for x in week if x.isoweekday() in roster.get("days_of_the_week", []) and iso(x) not in holidays]
    entries = sorted(days, key=lambda e: day_bounds(e)[0])
    by_date = {e["date"]: e for e in entries}
    per_day = [{"date": e["date"], "start": day_bounds(e)[0], "end": day_bounds(e)[1], "break_minutes": break_minutes(e),
                "worked": hm(worked_minutes(e)), "worked_minutes": worked_minutes(e),
                **({"parts": e["parts"]} if e.get("parts") else {})} for e in entries]
    total = sum(x["worked_minutes"] for x in per_day)
    special_days = [x for x in per_day if x["date"] in holidays or date.fromisoformat(x["date"]).isoweekday() == 7]
    special = sum(x["worked_minutes"] for x in special_days)
    contracted = 8 * 60 * len(rostered)
    regular_ot = max(0, total - special - contracted)
    ot = regular_ot + special
    # when the overtime work started: the first day on a seventh day, a holiday, a day off the roster, or longer than 8 hours
    ot_starts = [x["start"] for x in per_day if x["date"] in holidays or date.fromisoformat(x["date"]).isoweekday() == 7
                 or x["date"] not in rostered or x["worked_minutes"] > 8 * 60]
    ot_start = min(ot_starts) if ot_starts else None
    approvals = [a for a in d.get("py_overtime_approvals", {}).values() if a.get("time_sheet_id") == ts["id"]]
    valid = [a for a in approvals if ot_start and a["recorded_at"] < ot_start and a.get("approver_id") == emp.get("manager_id")]
    approved_minutes = int(sum(a["hours_approved"] for a in valid) * 60)
    pre = min(ot, approved_minutes)
    leave = {}
    for day in [iso(x) for x in week]:
        lv = leave_on(d, ts["employee_id"], day, states=("approved", "submitted"))
        if lv:
            leave[day] = lv
    late, early, missing, rests, conflicts = [], [], [], [], []
    for x in per_day:
        if x["date"] in rostered:
            r_start, r_end = rostered_times(roster, x["date"])
            after = minutes_between(r_start, x["start"])
            before = minutes_between(x["end"], r_end)
            if after > GRACE:
                late.append({"date": x["date"], "start": x["start"], "minutes_after_the_roster": after,
                             "minutes_beyond_the_grace": after - GRACE})
            if before > GRACE:
                early.append({"date": x["date"], "end": x["end"], "minutes_before_the_roster_end": before,
                              "minutes_beyond_the_grace": before - GRACE})
        if x["date"] in leave:
            conflicts.append({"date": x["date"], "leave_id": leave[x["date"]]["id"],
                              "leave_type": leave[x["date"]]["leave_type"], "start": x["start"], "end": x["end"],
                              "worked": x["worked"]})
    for day in rostered:
        if day not in by_date and day not in leave:
            missing.append(day)
    for a, b in zip(per_day, per_day[1:]):
        gap = minutes_between(a["end"], b["start"])
        rests.append({"from": a["end"], "to": b["start"], "minutes": gap, "rest": hm(gap), "rule_standing": "met" if gap >= REST
                      else "not met", "short_by": hm(REST - gap) if gap < REST else None})
    salary, slip = base_salary(d, ts["employee_id"])
    pay = None
    if cond and ot:
        thr = int(cond["threshold_hours"] * 60)
        at15 = min(regular_ot, thr)
        at20 = regular_ot - at15 + special
        rate = Fraction(str(salary)) / 2080 if salary else None
        pay = {"conditions": cond_name, "threshold_hours": cond["threshold_hours"], "minutes_at_1_5": at15,
               "minutes_at_2_0": at20, "at_1_5": hm(at15), "at_2_0": hm(at20),
               "minutes_on_seventh_day_or_public_holiday": special,
               "hourly_rate": cents(rate) if rate is not None else "cannot be told",
               "pay_at_1_5": cents(rate * Fraction(3, 2) * Fraction(at15, 60)) if rate is not None else "cannot be told",
               "pay_at_2_0": cents(rate * 2 * Fraction(at20, 60)) if rate is not None else "cannot be told"}
        if rate is not None:
            pay["total"] = round(pay["pay_at_1_5"] + pay["pay_at_2_0"], 2)
    return {"per_day": per_day, "total": total, "contracted": contracted, "overtime": ot, "regular_overtime": regular_ot,
            "special": special, "pre_approved": pre, "not_pre_approved": ot - pre, "approvals": approvals,
            "approvals_counted": valid, "late": late, "early": early, "missing": missing, "rests": rests,
            "conflicts": conflicts, "pay": pay, "conditions": cond_name, "holidays": holidays, "rostered": rostered,
            "salary": salary, "payslip": slip, "overtime_started": ot_start, "leave": leave}


def split_text(p: dict) -> str:
    bits = []
    if p["minutes_at_1_5"]:
        bits.append(f"{p['at_1_5']} at 1.5, {money(p['pay_at_1_5'])[4:]}" if isinstance(p["pay_at_1_5"], float)
                    else f"{p['at_1_5']} at 1.5")
    if p["minutes_at_2_0"]:
        bits.append(f"{p['at_2_0']} at 2.0, {money(p['pay_at_2_0'])[4:]}" if isinstance(p["pay_at_2_0"], float)
                    else f"{p['at_2_0']} at 2.0")
    return "; ".join(bits)


def sheet_rows(d: dict, ts: dict) -> list[dict]:
    """The rows of one time sheet: each exception, the overtime to pay, a disagreement, a silence and a note withheld."""
    a = analyse(d, ts, ts["days"])
    emp = ts["employee_id"]
    rows = []

    def row(rule, standing, sentence, source, **facts):
        rows.append({"time_sheet_id": ts["id"], "employee_id": emp, "employee": named(d, emp),
                     **measure(f"{ts['id']} {named(d, emp)}", rule, standing, sentence, source, **facts)})

    alt = None
    for sec in ts.get("second_records", []):
        days = [e for e in ts["days"] if e["date"] != sec["date"]] + [{k: sec[k] for k in ("date", "start", "end")}]
        alt = (sec, analyse(d, ts, days))
    differs = alt and (alt[1]["total"], alt[1]["overtime"], alt[1]["not_pre_approved"]) != (
        a["total"], a["overtime"], a["not_pre_approved"])
    split_shift = a["conditions"] is None
    ot_text = lambda x: (f"{hm(x['total'])} in the week, {hm(x['overtime'])} overtime"  # noqa: E731
                         + (f", {hm(x['not_pre_approved'])} not pre-approved" if x["not_pre_approved"] else
                            ", inside the approval" if x["overtime"] else ""))
    if not differs:
        if a["total"] > WEEK_LIMIT:
            row("TO-1", "exception", f"{hm(a['total'])} in the week, {hm(a['total'] - WEEK_LIMIT)} over 48.", "the time sheet",
                week_hours=hm(a["total"]), over_by=hm(a["total"] - WEEK_LIMIT))
        if a["not_pre_approved"]:
            row("TO-2", "exception", f"{hm(a['overtime'])} overtime, {hm(a['pre_approved'])} pre-approved, "
                f"{hm(a['not_pre_approved'])} not.", "the time sheet and the overtime approvals",
                overtime=hm(a["overtime"]), pre_approved=hm(a["pre_approved"]), not_pre_approved=hm(a["not_pre_approved"]))
    for x in a["late"]:
        row("TO-3", "exception", f"Late entry {long_time(x['start'])}, {x['minutes_after_the_roster']} minutes after the "
            f"roster, beyond the {GRACE} minutes' grace.", "the time sheet and the roster", **x)
    for x in a["early"]:
        row("TO-4", "exception", f"Early exit {long_time(x['end'])}, {x['minutes_before_the_roster_end']} minutes before the "
            "roster's end.", "the time sheet and the roster", **x)
    for day in a["missing"]:
        row("TO-5", "exception", f"{long_date(day)} rostered, no entry, no leave or absence record.",
            "the time sheet, the roster and the leave records", date=day)
    if not split_shift:
        for r in a["rests"]:
            if r["rule_standing"] == "not met":
                row("TO-7", "exception", f"Rest of {r['rest']} between {long_time(r['from'])} and {clock(r['to'])}"
                    + (f" on {long_date(r['to'])}" if r["to"][:10] != r["from"][:10] else "")
                    + f", {r['short_by']} short of 11 hours.", "the time sheet", **r)
    if a["overtime"] and a["pay"] and not differs:
        p = a["pay"]
        approved = ("all pre-approved" if not a["not_pre_approved"] else
                    f"{hm(a['pre_approved'])} pre-approved, {hm(a['not_pre_approved'])} not")
        rate = p["hourly_rate"]
        extra = []
        if a["special"]:
            extra.append(f"{hm(a['special'])} on {'a public holiday' if any(x['date'] in a['holidays'] for x in a['per_day']) else 'the seventh day of the week'} at 2.0")
        if p["minutes_at_1_5"] == int(p["threshold_hours"] * 60) and not p["minutes_at_2_0"]:
            extra.append(f"exactly at the {p['conditions']} threshold, none at 2.0")
        row("TO-6", "overtime to pay",
            f"{hm(a['total'])} in the week, contracted {hm(a['contracted'])}, {hm(a['overtime'])} overtime, {approved}; "
            f"{p['conditions']} conditions, threshold {p['threshold_hours']} h; rate "
            f"{money(rate)[4:] if isinstance(rate, float) else rate}; " + split_text(p)
            + (f"; total {money(p['total'])[4:]}" if "total" in p else "") + (f" ({'; '.join(extra)})" if extra else "")
            + (" as worked" if a["not_pre_approved"] else "") + ".",
            "the time sheet, the overtime conditions, the approvals and the payslip",
            week_hours=hm(a["total"]), contracted_hours=hm(a["contracted"]), overtime=hm(a["overtime"]),
            pre_approved=hm(a["pre_approved"]), not_pre_approved=hm(a["not_pre_approved"]), payslip=a["payslip"], **p)
    if differs:
        sec, b = alt

        def account(x):
            p = x["pay"] or {}
            return ot_text(x) + (f", {split_text(p)}" if p else "")
        row("TO-1, TO-2, TO-6", "disagree",
            f"{long_date(sec['date'])}: by the time sheet {clock(day_bounds(next(e for e in ts['days'] if e['date'] == sec['date']))[0])} "
            f"to {clock(day_bounds(next(e for e in ts['days'] if e['date'] == sec['date']))[1])}, {account(a)}; by "
            f"{sec['record']} {clock(sec['start'])} to {clock(sec['end'])}, {account(b)}. Neither is chosen.",
            f"the time sheet and {sec['record']}",
            by_the_time_sheet={"week_hours": hm(a["total"]), "overtime": hm(a["overtime"]),
                               "not_pre_approved": hm(a["not_pre_approved"]), "pay": a["pay"]},
            by_the_second_record={"record": sec["record"], "week_hours": hm(b["total"]), "overtime": hm(b["overtime"]),
                                  "not_pre_approved": hm(b["not_pre_approved"]), "pay": b["pay"]})
    for c in a["conflicts"]:
        row("TO-5", "disagree", f"{long_date(c['date'])}: by {ts['id']} worked {c['worked']}, {clock(c['start'])} to "
            f"{clock(c['end'])}; by {c['leave_id']}, {c['leave_type']}. Neither is chosen.",
            f"the time sheet and {c['leave_id']}", **c)
    if split_shift and a["overtime"]:
        row("TO-6, TO-7", "rules silent",
            f"{hm(a['total'])} in the week, {hm(a['overtime'])} overtime, "
            + ("pre-approved" if not a["not_pre_approved"] else f"{hm(a['not_pre_approved'])} not pre-approved")
            + f". The overtime conditions hold nothing for a split shift ({ts['roster']}), so there is no threshold and no "
            "split, and no pay figure is given; TO-7 does not say whether the hours between the two parts of a day are a "
            "rest between shifts.", "the overtime conditions and the roster", week_hours=hm(a["total"]),
            overtime=hm(a["overtime"]), pre_approved=hm(a["pre_approved"]))
    withheld = sum(1 for n in ts.get("notes", []) if n.get("personal_details"))
    if withheld:
        row("personal data", "personal data point", f"{plural(withheld, 'note')} withheld by the system as holding personal "
            "details, and not used; no reason is given for any time.", "the time sheet")
    return rows


def monday_of(day: str) -> str:
    x = date.fromisoformat(day)
    return iso(x - timedelta(days=x.isoweekday() - 1))


def week_exceptions(d: dict, monday: str) -> dict:
    sheets = sorted((ts for ts in d.get("pp_time_sheets", {}).values()
                     if ts.get("week_start") == monday and ts.get("state") == "closed"), key=lambda t: t["id"])
    rows, quiet = [], []
    for ts in sheets:
        r = sheet_rows(d, ts)
        rows += r
        if not r:
            quiet.append(ts["id"])
    if sheets and not rows:
        rows.append({"time_sheet_id": join(t["id"] for t in sheets), "employee_id": None, "employee": "all time sheets",
                     **measure(f"{join(t['id'] for t in sheets)}", "TO-1 to TO-7", "no exception",
                               f"{plural(len(sheets), 'closed time sheet')}, each as rostered: nothing to report.",
                               "the time sheets")})
    marks = [r["standing"] for r in rows]
    proposal = first_that_applies(marks, [("exception", TO_PROPOSALS[1]), ("disagree", TO_PROPOSALS[3]),
                                          ("rules silent", TO_PROPOSALS[4]), ("overtime to pay", TO_PROPOSALS[2]),
                                          ("", TO_PROPOSALS[0])])
    tally = {m: marks.count(m) for m in TO_MARKS}
    summary = (f"{plural(tally['exception'], 'exception')}, {plural(tally['overtime to pay'], 'overtime to pay row')}, "
               f"{plural(tally['disagree'], 'record')} to settle, {plural(tally['rules silent'], 'rule')} silent and "
               f"{plural(tally['personal data point'], 'note')} withheld, across {plural(len(sheets), 'closed time sheet')}"
               + (f" ({join(quiet)} take no row)." if quiet and rows and tally["no exception"] == 0 else "."))
    return {"sheets": sheets, "rows": rows, "proposal": proposal, "tally": tally, "quiet": quiet, "summary": summary}


TO_ROW = row_model("TimeSheetExceptionRow", "employee", "The time sheet and employee, for example TS-5603 Hamish Corrigall "
                   "(EMP-3035), or all time sheets. Never a hyphen.", "what_the_time_sheet_shows", "rule",
                   "The rule the row turns on, for example TO-2, or TO-6 for overtime to pay. A hyphen when there is none.",
                   TO_MARKS)
TO_DRAFT = draft_model("TimeSheetExceptions", TO_ROW, TO_PROPOSALS,
                       "One row per exception, one overtime to pay row per time sheet with overtime, then the rows for a "
                       "disagreement, a silence and a note withheld; one no exception row when nothing is found.",
                       extra={"week": (str, Field("", description=(
                           "The Monday of the week, as 2026-11-23 or 23 Nov 2026. Empty, today or a hyphen is the latest week "
                           "ended."))),
                           "time_sheet_id": (str, Field("", description=(
                               "A time sheet id when the review was asked for one time sheet; its week is read. May be "
                               "empty.")))})


# ------------------------------------------------------------------ the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def leave_or_404(leave_id: str) -> dict:
        key = leave_id.strip().upper()
        lv = d().get("pp_leave_requests", {}).get(key)
        if lv is None:
            raise not_held("leave request", key, "Nothing else was looked up and nothing was saved.")
        return lv

    def sheet_or_404(ts_id: str) -> dict:
        key = ts_id.strip().upper()
        ts = d().get("pp_time_sheets", {}).get(key)
        if ts is None:
            raise not_held("time sheet", key, "Nothing else was looked up and nothing was saved.")
        return ts

    def person(emp_id: str) -> dict:
        emp = employee_of(d(), emp_id) or {}
        return {"employee": named(d(), emp_id), "position_id": emp.get("position_id"), "title": emp.get("title"),
                "grade": emp.get("grade"), "cost_centre_id": emp.get("cost_centre_id"),
                "line_manager": who(d(), emp.get("manager_id")) if emp.get("manager_id") else None,
                "line_manager_id": emp.get("manager_id"), "start_date": emp.get("start_date")}

    def read_week(week: str | None, ts_id: str | None) -> tuple[str, str]:
        if ts_id and ts_id.strip():
            ts = sheet_or_404(ts_id)
            return ts["week_start"], f"Read the week of {ts['id']}, the week of {long_date(ts['week_start'])}."
        text = str(week or "").strip()
        if text.lower() in ("", "today", "-"):
            monday = iso(date.fromisoformat(monday_of(today())) - timedelta(days=7))
            return monday, (f"Read the latest week ended, the week of {long_date(monday)} (from {text or 'an empty value'!r}).")
        day, _ = read_date(text, st.settings.company_today)
        monday = monday_of(day)
        return monday, f"Read the week of {long_date(monday)}, the first day of the week to the seventh, from {text!r}."

    def week_not_ended(monday: str) -> bool:
        return iso(date.fromisoformat(monday) + timedelta(days=6)) >= today()

    # ----- leave
    @reg(app, "get", "/leave-and-time-rules", "list_leave_and_time_rules",
         "List the leave types, teams, block lists, rosters and the leave and time rules",
         "List what the leave and time checks read: the three leave types (annual leave, sick leave, family care leave), "
         "each with its balance, notice, longest run, evidence (recorded as a category only) and whether block days and team "
         "cover apply, with the figures as fields; the teams, each with its cost centre, line manager, members (with the day "
         "a member joins the team, where given) and minimum at work on each working day; the block lists, each with its "
         "cost centres, first and last day, reason and the approvers it names; the rosters, each with its days of the week "
         "as numbers (1 the first day of the week), the parts of a day, the unpaid break and the overtime conditions it "
         "takes (none for a split shift), and the rosters as text; and the leave rules LR-1 to LR-8 and the time rules TO-1 "
         "to TO-7 with their texts. It reads only.")
    def list_leave_and_time_rules():
        x = d()
        return {"leave_types": list(x.get("pp_leave_types", {}).values()), "teams": list(x.get("pp_teams", {}).values()),
                "block_lists": list(x.get("pp_block_lists", {}).values()), "rosters": list(x.get("pp_rosters", {}).values()),
                "rosters_text": ROSTERS_TEXT, "rules": list(x.get("pp_leave_and_time_rules", {}).values()),
                "sentence": "Three leave types, the teams, the block lists, the rosters and the rules LR-1 to LR-8 and "
                            "TO-1 to TO-7."}

    @reg(app, "get", "/leave-requests", "list_leave_requests", "List or find leave requests",
         "Find leave requests by employee, team, leave type or state. Each comes with its id, the employee, the leave type, "
         "the first and last day, the time submitted, the approver named, the state (submitted, approved) and who approved "
         "it. The evidence is given as its category only, and notes are never listed. Filters, all optional: employee_id "
         "(EMP-3048), team (installation crews, packing and returns, order desk; any word matches), leave_type (annual "
         "leave, sick leave, family care leave) and state. With no filter every request is listed. A search that finds "
         "nothing answers 200 with an empty list and a sentence saying what was looked for. It reads only.")
    def list_leave_requests(employee_id: str | None = Query(None, description="An employee id, for example EMP-3048."),
                            team: str | None = Query(None, description="A team's name; any word matches."),
                            leave_type: str | None = Query(None, description="annual leave, sick leave or family care leave."),
                            state: str | None = Query(None, description="submitted or approved.")):
        members: set | None = None
        if team and team.strip():
            want = set(words(team))
            hit = [t for t in d().get("pp_teams", {}).values() if want & set(words(t["name"]))]
            members = {m["employee_id"] for t in hit for m in t["members"]}
        items = []
        for lv in sorted(d().get("pp_leave_requests", {}).values(), key=lambda x: x["id"]):
            if employee_id and lv["employee_id"] != employee_id.strip().upper():
                continue
            if members is not None and lv["employee_id"] not in members:
                continue
            if leave_type and lv["leave_type"] != " ".join(leave_type.lower().split()):
                continue
            if state and lv["state"] != state.strip().lower():
                continue
            items.append({**strip(lv, "notes", "check_drafts", "evidence"), "employee": named(d(), lv["employee_id"]),
                          "evidence_category": (lv.get("evidence") or {}).get("category")})
        looked = "; ".join(f"{k.replace('_', ' ')} {v}" for k, v in
                           (("employee_id", employee_id), ("team", team), ("leave_type", leave_type), ("state", state)) if v) \
            or "every leave request"
        return {"count": len(items), "items": items,
                "sentence": (f"Looked for: {looked}. Found {plural(len(items), 'leave request')}." if items else
                             f"Looked for: {looked}. The people system holds no leave request that matches.")}

    @reg(app, "get", "/leave-requests/{leave_id}/check", "get_leave_request_check",
         "Get a leave request with each leave rule measured",
         "Read one leave request whole, in one call: the request (leave type, first and last day, time submitted, approver "
         "named, the evidence as its category and whether it is held), the employee from the register (position, grade, cost "
         "centre, line manager, start date) and the employee's work week (days of the week as numbers); the leave type's "
         "row; the employee's leave record for the year (carried over, taken, family care granted and taken) with the "
         "records behind it and the approved requests booked; the team with its members, its minimum and each other "
         "member's approved leave on the request's days; the block lists that cover the employee's cost centre, with their "
         "days and the approvers they name; and the time sheet days the people system holds for the request's days. Notes "
         "on the request are never in the read; the count withheld as holding personal details is given. Under "
         "added_by_the_company: the days counted on the work week (Saturdays, Sundays, days off the work week and public "
         "holidays left out) with each public holiday inside the request named; the balance before and after (accrual to "
         "date, one twelfth of the grade's days for each month employed up to and including the first day of the month the "
         "leave starts, plus carried over capped at 5, less taken, less booked, less the request; for a part-time work week "
         "the accrual and balance cannot be told); the notice in working days (submission day and first day both left out); "
         "the run against the longest run; whether evidence is needed; the request's days on a block list and whether the "
         "approver named is on it; the members at work on each day against the minimum; and rule_measures, one row per rule "
         "LR-1 to LR-8 in order, then a personal data point row for a withheld note. Each row has a standing (met, not met, "
         "does not apply, disagree, rules silent, personal data point), a sentence with the figures, the source and the "
         "facts. A value exactly on a limit meets the rule: a balance of minus 3.0 for annual leave or 0 for family care "
         "leave, a notice equal to the notice, a run equal to the longest run, a run equal to the evidence number, members "
         "at work equal to the minimum. Where a time sheet shows a day of the request worked, LR-1 gives each count after "
         "its record, neither chosen. Then proposal_the_rules_give. It approves, declines and changes no leave. An id not "
         "held answers 404.")
    def get_leave_request_check(leave_id: str = Path(..., description="The leave request's id, for example LV-5501.")):
        lv = leave_or_404(leave_id)
        r = leave_check(d(), lv, today())
        year = lv["first_day"][:4]
        team = team_of(d(), lv["employee_id"])
        emp = employee_of(d(), lv["employee_id"]) or {}
        team_out = None
        if team:
            others = []
            for m in team["members"]:
                if m["employee_id"] == lv["employee_id"]:
                    continue
                away = [x for x in d().get("pp_leave_requests", {}).values()
                        if x["employee_id"] == m["employee_id"] and x.get("state") == "approved"
                        and x["first_day"] <= lv["last_day"] and x["last_day"] >= lv["first_day"]]
                others.append({"employee": named(d(), m["employee_id"]), "member_from": m.get("member_from"),
                               "approved_leave_on_the_request_days": [
                                   {"id": x["id"], "first_day": x["first_day"], "last_day": x["last_day"],
                                    "approved_by": x.get("approved_by")} for x in away]})
            team_out = {**team, "other_members": others}
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        rec = d().get("pp_leave_records", {}).get(f"LB-{lv['employee_id']}-{year}")
        return {**strip(lv, "notes", "check_drafts"), **{"employee_from_the_register": person(lv["employee_id"])},
                "work_week_days": work_week(d(), lv["employee_id"]),
                "leave_type_row": d().get("pp_leave_types", {}).get(lv["leave_type"]),
                "leave_record": rec, "team": team_out,
                "block_lists": block_lists_for(d(), emp),
                "time_sheet_days_on_the_request": sheet_days_for(d(), lv["employee_id"], lv["first_day"], lv["last_day"]),
                "notes_withheld": r["notes_withheld"],
                "drafts_on_file": {"leave_request_checks": len(lv.get("check_drafts", []))},
                "added_by_the_company": {**r["added"], "rule_measures": r["rows"],
                                         "rules_silent_sentence": " ".join(silent) if silent else
                                         "The leave rules cover every point of the request.",
                                         "proposal_the_rules_give": r["proposal"],
                                         "note": "The system names the records only. The line manager, or the approver a "
                                                 "block list names, decides on leave, and the employee changes a request."}}

    @reg(app, "get", "/leave-requests/{leave_id}/checks", "list_leave_request_checks",
         "List the leave request checks saved on a request",
         "Read every leave request check saved on one request, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is empty and "
         "a sentence says so. An id not held answers 404.")
    def list_leave_request_checks(leave_id: str = Path(..., description="The leave request's id, for example LV-5501.")):
        lv = leave_or_404(leave_id)
        items = lv.get("check_drafts", [])
        return {"count": len(items), "items": items, "leave_id": lv["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {lv['id']}." if items else f"No check is saved on {lv['id']}."}

    @reg(app, "post", "/leave-requests/{leave_id}/checks", "save_leave_request_check",
         "Save a leave request check for the line manager (draft)",
         "Save the check of one leave request: the rows (rule, what the request shows, the source, and a mark: "
         + ", ".join(LR_MARKS) + "), the proposal (" + "; ".join(LR_PROPOSALS) + ") and an optional summary. This is a "
         "draft: kept on the request with who wrote it, a time and a version number, earlier versions kept. It approves, "
         "declines and changes no leave. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above or no row is sent; 404 for a request not held.")
    def save_leave_request_check(body: LR_DRAFT, leave_id: str = Path(..., description="The leave request's id.")):  # type: ignore[valid-type]
        lv = leave_or_404(leave_id)
        v = st.add_draft(lv, "check_drafts", {"leave_id": lv["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "leave_id": lv["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {lv['id']}. No leave was approved or changed."}

    # ----- time sheets
    @reg(app, "get", "/time-sheets/exceptions", "get_time_sheet_exceptions",
         "Get a week's closed time sheets with every time rule measured",
         "Read one week of time sheets whole, in one call, as closed at 07:00 on the first day of the week after. The week is "
         "given by its Monday (2026-11-23 or 23 Nov 2026; any day of the week reads that week); empty, today or a hyphen "
         "reads the latest week ended, and week_read names the week read. Given a time_sheet_id, the read takes that time "
         "sheet's week. For each time sheet: the employee from the register (position, cost centre, line manager), the "
         "roster and its conditions, each day's start, end and break as entered, any second record of a day's times, the "
         "yearly base salary from the latest payslip, the overtime approvals with their hours, approver and time recorded, "
         "the leave and absence records of the week, and the public holidays of the week. Notes are never in the read; the "
         "count withheld is given. Under added_by_the_company, per time sheet: each day's hours worked (a 30 minute unpaid "
         "break taken from any part of more than 5 hours), the week's hours against the limit of 48 (exactly 48 meets it), "
         "the contracted hours (8 for each rostered day that is not a public holiday), the overtime (hours above the "
         "contracted on other days, plus every hour on the seventh day of the week or a public holiday) and the hours "
         "pre-approved (an approval by the line manager recorded before the overtime work started), each late entry and "
         "early exit more than 10 minutes from the roster (10 minutes or less is inside the grace period and takes no row), "
         "each rostered day with no entry and no leave record, each rest between shifts (exactly 11 hours meets the rule), "
         "and the overtime split at the threshold of the conditions (day shift 4 hours, night shift 2, field crew 6; an hour "
         "up to and including the threshold at 1.5, the rest at 2.0, the seventh day and public holidays at 2.0 outside "
         "the threshold) with the hourly rate (yearly base salary over 2,080) and the pay at each multiplier. Then "
         "exception_rows: one row per exception (TO-1, TO-2, TO-3, TO-4, TO-5, TO-7, standing exception), one overtime to "
         "pay row (TO-6) per time sheet with overtime, a disagree row where a second record or a leave record gives the day "
         "otherwise (each account after its record, neither chosen), a rules silent row where the conditions hold nothing "
         "(a split shift), a personal data point row for a withheld note; a time sheet with nothing to report takes no row, "
         "and when none takes a row one row names all, standing no exception. Then the summary counts and "
         "proposal_the_rules_give. A week not ended answers 200 with no time sheet and the sentence that the week has not "
         "ended. It approves no overtime and corrects no time sheet. A time sheet id not held answers 404.")
    def get_time_sheet_exceptions(week: str | None = Query(None, description=(
            "The Monday of the week, 2026-11-23 or 23 Nov 2026. Empty, today or a hyphen reads the latest week ended.")),
            time_sheet_id: str | None = Query(None, description="A time sheet id, for example TS-5603; its week is read.")):
        monday, read = read_week(week, time_sheet_id)
        if week_not_ended(monday):
            return {"week_start": monday, "week_read": read, "week_ended": False, "count": 0, "time_sheets": [],
                    "sentence": f"The week of {long_date(monday)} has not ended, and no time sheet for it is closed. "
                                "Nothing was saved."}
        w = week_exceptions(d(), monday)
        if not w["sheets"]:
            return {"week_start": monday, "week_read": read, "week_ended": True, "count": 0, "time_sheets": [],
                    "sentence": f"The people system holds no closed time sheet for the week of {long_date(monday)}."}
        out = []
        for ts in w["sheets"]:
            a = analyse(d(), ts, ts["days"])
            emp = employee_of(d(), ts["employee_id"]) or {}
            out.append({**strip(ts, "notes"), "employee_from_the_register": person(ts["employee_id"]),
                        "roster_held": d().get("pp_rosters", {}).get(ts["roster"]),
                        "overtime_conditions": d().get("py_overtime_conditions", {}).get(a["conditions"]) if a["conditions"]
                        else None,
                        "base_salary_yearly": a["salary"] if a["salary"] is not None else "cannot be told",
                        "payslip_read": a["payslip"], "overtime_approvals": a["approvals"],
                        "leave_and_absence_records": [{"date": k, "leave_id": v["id"], "leave_type": v["leave_type"],
                                                       "state": v["state"]} for k, v in sorted(a["leave"].items())],
                        "notes_withheld": sum(1 for n in ts.get("notes", []) if n.get("personal_details")),
                        "added_by_the_company": {
                            "days": a["per_day"], "week_hours": hm(a["total"]), "week_minutes": a["total"],
                            "contracted_hours": hm(a["contracted"]), "overtime": hm(a["overtime"]),
                            "pre_approved": hm(a["pre_approved"]), "not_pre_approved": hm(a["not_pre_approved"]),
                            "overtime_started": a["overtime_started"],
                            "approvals_counted": [x["recorded_at"] for x in a["approvals_counted"]],
                            "late_entries": a["late"], "early_exits": a["early"], "missing_days": a["missing"],
                            "rests": a["rests"], "overtime_split": a["pay"],
                            "manager_id": emp.get("manager_id")}})
        holidays = sorted({f"{v}, {long_date(k)}" for ts in w["sheets"] for k, v in analyse(d(), ts, ts["days"])["holidays"].items()})
        drafts = d().get("pp_time_sheet_reviews", {}).get(f"week of {monday}", {}).get("drafts", [])
        return {"week_start": monday, "week_end": iso(date.fromisoformat(monday) + timedelta(days=6)), "week_read": read,
                "week_ended": True, "count": len(out), "time_sheets": out, "public_holidays_of_the_week": holidays,
                "drafts_on_file": {"time_sheet_exception_reviews": len(drafts)},
                "added_by_the_company": {"exception_rows": w["rows"], "summary": w["summary"], "tally": w["tally"],
                                         "time_sheets_taking_no_row": w["quiet"],
                                         "proposal_the_rules_give": w["proposal"],
                                         "note": "The line manager approves overtime, and the employee corrects a time sheet. "
                                                 "The system names the records only."}}

    @reg(app, "get", "/time-sheets/exception-reviews", "list_time_sheet_exception_reviews",
         "List the time sheet exception reviews saved for a week",
         "Read every time sheet exception review saved for one week, oldest first, each with its version number, who wrote "
         "it and when, its rows, its proposal and its summary. The week is given as in the read of the week's exceptions "
         "(empty reads the latest week ended). With none saved the list is empty and a sentence says so.")
    def list_time_sheet_exception_reviews(week: str | None = Query(None, description="The Monday of the week; empty reads "
                                                                                      "the latest week ended.")):
        monday, read = read_week(week, None)
        items = d().get("pp_time_sheet_reviews", {}).get(f"week of {monday}", {}).get("drafts", [])
        return {"count": len(items), "items": items, "week_start": monday, "week_read": read,
                "sentence": (f"{plural(len(items), 'review')} saved for the week of {long_date(monday)}." if items else
                             f"No review is saved for the week of {long_date(monday)}.")}

    @reg(app, "post", "/time-sheets/exception-reviews", "save_time_sheet_exceptions",
         "Save a week's time sheet exceptions for the line managers and payroll (draft)",
         "Save the exceptions of one week: the week (its Monday; empty reads the latest week ended) or a time sheet id whose "
         "week is read, the rows (employee, what the time sheet shows, the rule, and a mark: " + ", ".join(TO_MARKS) + "), "
         "the proposal (" + "; ".join(TO_PROPOSALS) + ") and an optional summary. This is a draft: kept for the week with "
         "who wrote it, a time and a version number, earlier versions kept. It approves no overtime and corrects no time "
         "sheet. Refused with 409, and nothing saved, when the week has not ended or holds no closed time sheet; 422 when a "
         "mark or the proposal is not one of the words above or no row is sent; 404 for a time sheet id not held.")
    def save_time_sheet_exceptions(body: TO_DRAFT):  # type: ignore[valid-type]
        monday, _ = read_week(body.week, body.time_sheet_id or None)
        if week_not_ended(monday):
            raise conflict(f"The week of {long_date(monday)} has not ended, and no time sheet for it is closed. Nothing was "
                           "saved.")
        if not week_exceptions(d(), monday)["sheets"]:
            raise conflict(f"The people system holds no closed time sheet for the week of {long_date(monday)}. Nothing was "
                           "saved.")
        with st.lock:
            book = d().setdefault("pp_time_sheet_reviews", {})
            holder = book.setdefault(f"week of {monday}", {"week_start": monday})
        v = st.add_draft(holder, "drafts", {"week_start": monday, "rows": [r.model_dump() for r in body.rows],
                                            "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "week_start": monday, "draft": v,
                "message": f"Review version {v['version']} is saved for the week of {long_date(monday)}. No overtime was "
                           "approved and no time sheet was changed."}

    @reg(app, "get", "/time-sheets/{time_sheet_id}", "get_time_sheet", "Get one time sheet as entered",
         "Read one time sheet as entered: the employee, the roster, the week (its first and seventh day), the state and the "
         "time it closed, each day's start and end (a split shift's two parts), and any second record of a day's times (the "
         "depot's sign-out record). Notes are never in the read; the count withheld as holding personal details is given. "
         "The figures of the week are worked out by the read of the week's exceptions. An id not held answers 404.")
    def get_time_sheet(time_sheet_id: str = Path(..., description="The time sheet's id, for example TS-5603.")):
        ts = sheet_or_404(time_sheet_id)
        return {**strip(ts, "notes"), "employee": named(d(), ts["employee_id"]),
                "notes_withheld": sum(1 for n in ts.get("notes", []) if n.get("personal_details"))}


__all__ = ["register", "leave_check", "week_exceptions", "analyse", "hm", "HTTPException"]

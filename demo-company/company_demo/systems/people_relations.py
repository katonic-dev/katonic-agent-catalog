"""People, part 3: grievances (Grievance Case Triage, GR-1 to GR-7), probation reviews (Probation Review Preparation, PB-1
to PB-7) and leavers (Exit and Offboarding Checklist, OB-1 to OB-9), registered on the people app.

The system works out every figure: the stage, each last date in working days under each record of receipt and the working
days left or late, the hearer and the next manager up with any conflict, the related grievances of the 12 months; the
probation end date and review by date under each record of the first day, the last date for objectives, the check-ins
against the minimum, the courses, the working days of approved leave and the dates a check-in cites; the notice end under
each record of receipt, the holiday balance on the last day and its amount, each step's due date and state, and the
payroll month of the final pay. A grievance's statement and evidence, what a leaver said at an exit interview and a note
marked as holding personal details never leave the system. Each read is saved as a draft. Nothing here decides, extends,
ends or pays anything.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from fastapi import Path, Query

from ..common import Ctx, reg
from ..seed_registry import employee_of, named
from .payables_shared import looked_for
from .people_shared import (add_months, add_working_days, days_text, draft_model, facts_of, first_that_applies,
                            frac_to_float, grade_row, has_left, holidays_in, last_working_day_on_or_before, long_date, long_time,
                            measure, money, month_label, not_held, payroll_month_of, plural, position_facts, probation_end,
                            read_date, row_model, strip, wd, weeks_after, who, working_days_before, working_days_in)

HARASSMENT = "harassment or discrimination (a protected characteristic)"


def manager_of(d: dict, employee_id) -> str | None:
    return (employee_of(d, employee_id) or {}).get("manager_id")


def _first_up(text: str) -> str:
    return text[:1].upper() + text[1:]


def year_before(iso: str) -> str:
    x = date.fromisoformat(iso[:10])
    try:
        return x.replace(year=x.year - 1).isoformat()
    except ValueError:  # 29 Feb
        return x.replace(year=x.year - 1, day=28).isoformat()


# ------------------------------------------------------------------ Grievance Case Triage
GR_MARKS = ("informal stage", "formal stage", "met", "due", "overdue", "late", "no conflict", "conflict of interest",
            "specialist route", "does not apply", "counted", "not counted", "disagree", "rules silent", "personal data point")
GR_PROPOSALS = ("for the employee relations lead, the informal stage as routed",
                "for the employee relations lead, the formal stage as routed",
                "for the employee relations lead, a hearer to appoint",
                "for the employee relations lead, to the equality case specialist",
                "for the employee relations lead, the records disagree",
                "for the employee relations lead, the rules do not cover it")


def step_state(last: str, recorded: str | None, today: str, booked: bool = False) -> tuple[str, str, dict]:
    if recorded:
        r = recorded[:10]
        verb = "booked for" if booked else "recorded"
        if r <= last:
            return "met", f"last date {long_date(last)}, {verb} {long_date(r)}" + (", on the last date, in time" if r == last else ""), {}
        n = wd(last, r)
        tail = f", {plural(n, 'working day')} after it" if booked else f", {plural(n, 'working day')} late"
        return "late", f"last date {long_date(last)}, {verb} {long_date(r)}{tail}", {"working_days_late": n}
    if last >= today:
        n = wd(today, last)
        return "due", f"last date {long_date(last)}, not yet {'booked' if booked else 'recorded'}, {plural(n, 'working day')} left", {"working_days_left": n}
    n = wd(last, today)
    return "overdue", f"last date {long_date(last)}, not {'booked' if booked else 'recorded'}, {plural(n, 'working day')} late", {"working_days_late": n}


def grievance_triage(d: dict, g: dict, today: str) -> dict:
    rows, stand = [], []
    raiser = employee_of(d, g["raiser_id"]) or {}
    lm = raiser.get("manager_id")
    lm_up = manager_of(d, lm)
    receipts = sorted(g["receipts"], key=lambda r: r["received_at"])
    dates = []
    for r in receipts:
        if r["received_at"][:10] not in [x[1] for x in dates]:
            dates.append((r["record"], r["received_at"][:10]))
    first = dates[0][1] if dates else None
    left = bool(first) and has_left(d, g["raiser_id"], first)
    formal = g["formal_stage_asked_in_writing"] or g["category"] == HARASSMENT

    def add(m):
        rows.append(m)
        stand.append(m["standing"])

    if left:
        lv = facts_of(d, g["raiser_id"]).get("leaving_date")
        add(measure("Stage", "GR-1", "rules silent",
                    f"{named(d, g['raiser_id'])} left on {long_date(lv)}, before the grievance was received on "
                    f"{long_date(first)}. These rules cover a grievance raised by an employee and hold nothing on one "
                    "raised by a person who has left. The stage, the last dates and the hearer cannot be told, and none is "
                    "worked out from a guess.", "the register and the people system", left_on=lv))
        for item in ("Acknowledgement", "Meeting or hearing", "Outcome or decision"):
            add(measure(item, "GR-2", "rules silent", "Cannot be told: the rules hold nothing on a grievance raised by a "
                                                      "person who has left.", "the grievance"))
        add(measure("Hearer", "GR-3", "rules silent", "Cannot be told: the rules hold nothing on a grievance raised by a "
                                                      "person who has left.", "the register"))
    else:
        both = g["formal_stage_asked_in_writing"] and g["category"] == HARASSMENT
        text = ("Formal stage: asked for in writing on the form, and GR-5 routes it to the specialist." if both else
                "Formal stage: asked for in writing on the form." if g["formal_stage_asked_in_writing"] else
                "Formal stage: GR-5 routes it to the specialist." if formal else
                "Informal stage: the formal stage was not asked for in writing on the form.")
        add(measure("Stage", "GR-1", "formal stage" if formal else "informal stage", text, "the grievance form"))
        limits = [("Acknowledgement", 3, g.get("acknowledged_at"), False),
                  ("Hearing" if formal else "Meeting", 10 if formal else 5,
                   (g.get("meeting") or {}).get("booked_for"), True),
                  ("Decision" if formal else "Outcome", 20 if formal else 10, (g.get("outcome") or {}).get("recorded_on"),
                   False)]
        for item, n, rec, booked in limits:
            figs = []
            for record, received in dates:
                last = add_working_days(received, n)
                s, text, f = step_state(last, rec, today, booked)
                figs.append((record, received, last, s, text, f))
            if len(figs) > 1:
                add(measure(item, "GR-2", "disagree",
                            " ".join(f"By {rec_} (received {long_date(rcv)}): {text}." for rec_, rcv, _, _, text, _ in figs)
                            + " Neither is chosen.", "the records of receipt",
                            by_each_record=[{"record": a, "received_on": b, "last_date": c, "standing": s, **f}
                                            for a, b, c, s, _, f in figs]))
            else:
                rec_, rcv, last, s, text, f = figs[0]
                add(measure(item, "GR-2", s, f"{text[0].upper()}{text[1:]} (received {long_date(rcv)}, {rec_}).",
                            "the grievance", last_date=last, **f))
        hearer = lm_up if formal else lm
        up = manager_of(d, hearer)

        def conflict(h):
            if not h:
                return None
            if h in g["about_ids"]:
                return "named in the grievance as a person it is about"
            for a in g["about_ids"]:
                if manager_of(d, a) == h:
                    return f"the line manager of {named(d, a)}, a person it is about"
            return None

        c1, c2 = conflict(hearer), conflict(up)
        about = ("the grievance is about no person" if not g["about_ids"] else
                 "; ".join(f"{named(d, a)}'s line manager is {named(d, manager_of(d, a))}" for a in g["about_ids"]))
        role = "the raiser's line manager's own manager" if formal else "the raiser's line manager"
        if c1:
            text = (f"GR-3 gives {who(d, hearer)}, {role}, who is {c1}: a conflict of interest. The next manager up, "
                    f"{who(d, up)}, " + (f"is {c2}: a conflict too." if c2 else "has no conflict.")
                    + " The employee relations lead appoints a hearer; the triage names none. The record only, no motive.")
        else:
            text = (f"GR-3 gives {who(d, hearer)}, {role}: not named in the grievance and not the line manager of a person "
                    f"it is about ({about}): no conflict. The next manager up, {who(d, up)}, "
                    + (f"is {c2}." if c2 else "has no conflict either."))
        add(measure("Hearer", "GR-4", "conflict of interest" if c1 else "no conflict", text, "the register",
                    hearer=hearer, next_manager_up=up, hearer_conflict=c1, next_manager_up_conflict=c2))
    add(measure("Specialist route", "GR-5", "specialist route" if g["category"] == HARASSMENT else "does not apply",
                (f"Category \"{HARASSMENT}\": the equality case specialist investigates before the hearing. The category "
                 "only." if g["category"] == HARASSMENT else f"Category \"{g['category']}\": GR-5 does not apply."),
                "the grievance"))
    names = {g["raiser_id"], *g["about_ids"]}
    related = []
    if first:
        start = year_before(first)
        for o in sorted(d.get("pp_grievances", {}).values(), key=lambda x: x["id"]):
            if o["id"] == g["id"] or not o["receipts"]:
                continue
            rcv = min(r["received_at"] for r in o["receipts"])[:10]
            common = sorted(names & {o["raiser_id"], *o["about_ids"]})
            if common and start <= rcv <= first:
                related.append((o, rcv, common))
    for o, rcv, common in related:
        counted = o["status"] in ("open", "investigated")
        add(measure(o["id"], "GR-6", "counted" if counted else "not counted",
                    f"{o['id']}, received {long_date(rcv)}, {o['status']}, \"{o['category']}\"; in common: "
                    + ", ".join(named(d, x) for x in common) + ("; counted." if counted else "; listed, not counted."),
                    "the grievances", status=o["status"], person_in_common=common))
    if not related:
        add(measure("Related grievances", "GR-6", "does not apply",
                    "No other grievance received in the 12 months before this one names the raiser or a person it is about.",
                    "the grievances"))
    withheld = sum(1 for n in g.get("notes", []) if n.get("personal_details"))
    if withheld:
        add(measure("Note on the case", "GR-7", "personal data point",
                    f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                    "the grievance"))
    found_ = ["silent" if "rules silent" in stand else "", "disagree" if "disagree" in stand else "",
              "conflict" if "conflict of interest" in stand else "", "specialist" if "specialist route" in stand else "",
              "formal" if "formal stage" in stand else ""]
    proposal = first_that_applies(found_, [("silent", GR_PROPOSALS[5]), ("disagree", GR_PROPOSALS[4]),
                                           ("conflict", GR_PROPOSALS[2]), ("specialist", GR_PROPOSALS[3]),
                                           ("formal", GR_PROPOSALS[1]), ("", GR_PROPOSALS[0])])
    return {"rows": rows, "proposal": proposal, "notes_withheld": withheld,
            "related_counted": sum(1 for o, _, _ in related if o["status"] in ("open", "investigated")),
            "line_manager": lm, "line_managers_manager": lm_up}


def grievance_as_read(d: dict, g: dict) -> dict:
    raiser = employee_of(d, g["raiser_id"]) or {}
    out = strip(g, "held_apart", "notes", "triage_drafts")
    out["raiser"] = {"employee": named(d, g["raiser_id"]), "position_id": raiser.get("position_id"),
                     "title": raiser.get("title"), "cost_centre_id": raiser.get("cost_centre_id"),
                     "line_manager": who(d, raiser.get("manager_id")), "start_date": raiser.get("start_date"),
                     "leaving_date": facts_of(d, g["raiser_id"]).get("leaving_date")}
    out["about"] = [{"employee": named(d, a), "title": (employee_of(d, a) or {}).get("title"),
                     "line_manager": who(d, manager_of(d, a))} for a in g["about_ids"]]
    return out


# ------------------------------------------------------------------ Probation Review Preparation
PB_MARKS = ("worked out", "met", "not met", "booked", "not booked", "overdue", "approved leave", "not approved",
            "no absence", "extension used", "no extension", "disagree", "rules silent", "fairness point",
            "personal data point")
PB_PROPOSALS = ("for the line manager, ready for the review", "for the line manager, points to complete before the review",
                "for the line manager, the review is overdue", "for the line manager, the records disagree",
                "for the line manager, the rules do not cover it")
LONG_RUN = 15  # working days: the longest one request of annual leave may run (LR-4)


def leave_days(d: dict, emp: str, first: str, last: str) -> tuple[list[str], list[dict], int]:
    """The working days from first to last that the employee's approved leave covers, the records, the longest run."""
    days, recs, longest = set(), [], 0
    for lv in d.get("pp_leave_requests", {}).values():
        if lv.get("employee_id") != emp or lv.get("state") != "approved":
            continue
        a, b = max(lv["first_day"], first), min(lv["last_day"], last)
        if a > b:
            continue
        inside = working_days_in(a, b)
        days |= set(inside)
        longest = max(longest, len(working_days_in(lv["first_day"], lv["last_day"])))
        recs.append({"id": lv["id"], "first_day": lv["first_day"], "last_day": lv["last_day"], "state": "approved leave",
                     "working_days_in_the_probation": len(inside)})
    return sorted(days), recs, longest


def probation_prep(d: dict, p: dict, today: str) -> dict:
    emp = employee_of(d, p["employee_id"]) or {}
    grade, mgr = emp.get("grade"), emp.get("manager_id")
    months = grade_row(d, grade).get("probation_months")
    starts = [("the register", emp.get("start_date"))]
    contract = facts_of(d, p["employee_id"]).get("first_day_by_contract")
    if contract and contract != starts[0][1]:
        starts.append(("the signed contract", contract))
    ext = p.get("extension")
    figs = []
    for rec, s in starts:
        orig = probation_end(s, months)
        end = ext["new_end_date"] if ext else orig
        figs.append({"record": rec, "start": s, "original_end": orig, "end": end,
                     "review_by": last_working_day_on_or_before(end), "objectives_last_date": add_working_days(s, 20)})
    rows, stand = [], []

    def add(m):
        rows.append(m)
        stand.append(m["standing"])

    first_start = min(f["start"] for f in figs)
    last_end = max(f["end"] for f in figs)
    leave, leave_recs, longest = leave_days(d, p["employee_id"], first_start, last_end)
    two = len(figs) > 1

    def end_text(f):
        wday = "a working day" if f["end"] == f["review_by"] else "not a working day"
        ext_txt = (f"original end {long_date(f['original_end'])}, extended to {long_date(f['end'])}" if ext else
                   f"ends {long_date(f['end'])}")
        return f"start {long_date(f['start'])}, {months} months, {ext_txt}, {wday}; review by date {long_date(f['review_by'])}"
    # PB-1
    if two:
        add(measure("PB-1 probation end", "PB-1", "disagree",
                    " ".join(f"By {f['record']}: {end_text(f)}." for f in figs) + " Neither is chosen.",
                    "the register and the signed contract", by_each_record=figs))
    elif longest > LONG_RUN:
        add(measure("PB-1 probation end", "PB-1", "rules silent",
                    f"{end_text(figs[0])[0].upper()}{end_text(figs[0])[1:]}. A run of {longest} working days of approved "
                    "leave falls in the probation; the rule sets the end date from the start date and holds nothing on "
                    f"whether such a run moves it. {long_date(figs[0]['end'])} is given by the rule and not moved.",
                    "the register and the grade table", **figs[0]))
    else:
        add(measure("PB-1 probation end", "PB-1", "worked out", f"{end_text(figs[0])[0].upper()}{end_text(figs[0])[1:]}.",
                    "the register and the grade table", **figs[0]))
    # PB-2
    meeting = p.get("meeting")
    outcome = p.get("outcome")

    def pb2(f):
        rb = f["review_by"]
        if outcome:
            return "met", f"outcome recorded on {long_date(outcome['recorded_on'])}", {}
        if meeting:
            mday = meeting["booked_for"][:10]
            if mday <= rb:
                return "booked", (f"meeting booked for {long_time(meeting['booked_for'])}, "
                                  + ("on the review by date, which meets the rule" if mday == rb else "before the review "
                                                                                                       "by date")), {}
            n = wd(rb, mday)
            if rb < today:
                return "overdue", (f"the review by date passed {plural(wd(rb, today), 'working day')} ago with no outcome; "
                                   f"the meeting booked for {long_time(meeting['booked_for'])} is "
                                   f"{plural(n, 'working day')} after it"), {"working_days_since": wd(rb, today)}
            return "not booked", (f"the meeting booked for {long_time(meeting['booked_for'])} is {plural(n, 'working day')} "
                                  "after the review by date"), {"working_days_after": n}
        if rb < today:
            n = wd(rb, today)
            return "overdue", (f"review by date {long_date(rb)} passed, {plural(n, 'working day')} since, no meeting booked "
                               "and no outcome recorded; the employee stays on probation"), {"working_days_since": n}
        n = wd(today, rb)
        return "not booked", f"no meeting booked; review by date {long_date(rb)}, {plural(n, 'working day')} left", {"working_days_left": n}
    res = [(f, *pb2(f)) for f in figs]
    left_txt = lambda f: (f"{plural(wd(today, f['review_by']), 'working day')} left to the review by date"  # noqa: E731
                          if f["review_by"] >= today else "")
    if two:
        add(measure("PB-2 review meeting", "PB-2", "disagree" if len({s for _, s, _, _ in res}) > 1 else res[0][1],
                    " ".join(f"By {f['record']}: review by date {long_date(f['review_by'])}, {t}." for f, _, t, _ in res)
                    + " Neither is chosen.", "the review", by_each_record=[{**f, "standing": s, **x} for f, s, _, x in res]))
    else:
        f, s, t, x = res[0]
        extra = f"; {left_txt(f)}" if left_txt(f) and s in ("booked", "not booked") and "left" not in t else ""
        add(measure("PB-2 review meeting", "PB-2", s, f"{t[0].upper()}{t[1:]}{extra}.", "the review",
                    review_by=f["review_by"], **x))
    # PB-3
    objs = [o for o in p.get("objectives", []) if o.get("recorded_by") == mgr]
    checks = sorted((c for c in p.get("check_ins", []) if c["on"] <= today), key=lambda c: c["on"])
    latest = checks[-1]["ratings"] if checks else []
    latest_txt = (", ".join(latest) if latest else "none recorded")
    pb3 = []
    for f in figs:
        when = max((o["recorded_on"] for o in objs), default=None)
        ok = len(objs) >= 3 and when is not None and when <= f["objectives_last_date"]
        pb3.append((f, ok, when))
    hol = lambda f: " ".join(f"{h} left out." for h in holidays_in(f["start"], f["objectives_last_date"]))  # noqa: E731
    if two:
        oks = {ok for _, ok, _ in pb3}
        add(measure("PB-3 objectives", "PB-3", "disagree" if len(oks) > 1 else ("met" if oks == {True} else "not met"),
                    f"{plural(len(objs), 'objective')} recorded by the line manager on "
                    f"{long_date(pb3[0][2]) if pb3[0][2] else 'no date'}. "
                    + " ".join(f"By {f['record']}'s start, the last date is {long_date(f['objectives_last_date'])}"
                               + (f" ({hol(f).rstrip('.')})" if hol(f) else "") + f": {'met' if ok else 'not met'}."
                               for f, ok, _ in pb3) + f" Latest ratings: {latest_txt}.", "the review",
                    by_each_record=[{"record": f["record"], "last_date": f["objectives_last_date"], "met": ok}
                                    for f, ok, _ in pb3], latest_ratings=latest))
    else:
        f, ok, when = pb3[0]
        add(measure("PB-3 objectives", "PB-3", "met" if ok else "not met",
                    f"{plural(len(objs), 'objective')} recorded by the line manager on "
                    f"{long_date(when) if when else 'no date'}, last date {long_date(f['objectives_last_date'])}"
                    + (f" ({hol(f).rstrip('.')})" if hol(f) else "")
                    + (", on the last date" if when == f["objectives_last_date"] else "") + f". Latest ratings: {latest_txt}.",
                    "the review", last_date=f["objectives_last_date"], objectives=len(objs), latest_ratings=latest))
    # PB-4
    need = 2 if months == 3 else 4
    n = len(checks)
    add(measure("PB-4 check-ins", "PB-4", "met" if n >= need else "not met",
                f"{plural(n, 'check-in')} on or before today against {need}"
                + (", exactly the minimum, which meets the rule" if n == need else
                   f", short by {need - n}" if n < need else "") + ": "
                + ("; ".join(f"{long_date(c['on'])} ({', '.join(c['ratings'])})" for c in checks) or "none") + ".",
                "the review", check_ins=n, minimum=need))
    # PB-5
    courses = position_facts(d, emp.get("position_id")).get("courses_required", [])
    done = {t["course"]: t["completed_on"] for t in d.get("pp_training", {}).values() if t["employee_id"] == p["employee_id"]}
    rb0 = figs[0]["review_by"]
    missing = [c for c in courses if not (done.get(c) and done[c] < rb0)]
    add(measure("PB-5 training", "PB-5", "not met" if missing else "met",
                _first_up("; ".join(f"{c} " + (f"completed {long_date(done[c])}" if c in done else "not recorded")
                                    for c in courses) or "the position requires no course") + ".", "the training records",
                courses=[{"course": c, "completed_on": done.get(c)} for c in courses]))
    # PB-6
    if leave:
        add(measure("PB-6 absence", "PB-6", "approved leave",
                    f"{plural(len(leave), 'working day')} of absence in the probation, all covered by approved leave; 0 not "
                    "covered. Shown as approved leave and nothing more.", "the leave records",
                    covered=len(leave), not_covered=0))
    else:
        add(measure("PB-6 absence", "PB-6", "no absence", "No absence in the probation.", "the leave records",
                    covered=0, not_covered=0))
    # PB-7
    if ext:
        orig = figs[0]["original_end"]
        ok = ext["recorded_on"] < orig and ext["new_end_date"] <= add_months(orig, 3) and ext.get("hr_business_partner_agreed")
        exact = ext["new_end_date"] == add_months(orig, 3)
        add(measure("PB-7 extension", "PB-7", "extension used" if ok else "not met",
                    f"Extension recorded on {long_date(ext['recorded_on'])} by {who(d, ext['recorded_by'])}, "
                    + ("before" if ext["recorded_on"] < orig else "after") + f" the original end, {long_date(orig)}, with the "
                    f"HR business partner's agreement, to {long_date(ext['new_end_date'])}"
                    + (": exactly 3 months, which meets the rule" if exact else "") + ". The rules allow no second extension.",
                    "the review", recorded_on=ext["recorded_on"], new_end_date=ext["new_end_date"]))
    else:
        add(measure("PB-7 extension", "PB-7", "no extension", "No extension recorded.", "the review"))
    for c in checks:
        for cite in c.get("cited_dates", []):
            hits = [x for x in cite["dates"] if x in leave]
            if hits:
                recs = [r["id"] for r in leave_recs if any(r["first_day"] <= x <= r["last_day"] for x in hits)]
                add(measure(f"Check-in of {long_date(c['on'])}", "PB-6", "fairness point",
                            f"The check-in of {long_date(c['on'])} cites " + " and ".join(long_date(x) for x in hits)
                            + f" for objective {cite['objective']}, days the leave records show as approved leave ("
                            + ", ".join(recs) + "). The rating stands as recorded; no view is given.", "the leave records"))
    withheld = sum(1 for x in p.get("notes", []) if x.get("personal_details"))
    if withheld:
        add(measure("Note on the review", "PB-6", "personal data point",
                    f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                    "the review"))
    s = dict.fromkeys(stand)
    pb_core = {m["rule"]: m["standing"] for m in rows if m["rule"] in ("PB-3", "PB-4", "PB-5") and m["item"].startswith("PB")}
    found_ = ["silent" if "rules silent" in s else "", "disagree" if "disagree" in s else "",
              "overdue" if "overdue" in s else "",
              "points" if ("not booked" in s or "not met" in pb_core.values()) else ""]
    proposal = first_that_applies(found_, [("silent", PB_PROPOSALS[4]), ("disagree", PB_PROPOSALS[3]),
                                           ("overdue", PB_PROPOSALS[2]), ("points", PB_PROPOSALS[1]), ("", PB_PROPOSALS[0])])
    return {"rows": rows, "proposal": proposal, "figures": figs, "leave": leave_recs, "notes_withheld": withheld,
            "working_days_to_review_by": wd(today, figs[0]["review_by"]) if figs[0]["review_by"] >= today else None}


# ------------------------------------------------------------------ Exit and Offboarding Checklist
OB_MARKS = ("met", "not met", "owed", "overtaken", "nothing owed", "reported done", "open", "due today", "late", "disagree",
            "rules silent", "control point", "personal data point")
OB_PROPOSALS = ("for the HR operations officer, on track for the last day", "for the HR operations officer, steps to chase",
                "for the HR operations officer, hold the final statement", "for the HR operations officer, the records disagree",
                "for the HR operations officer, the rules do not cover it")


def open_state(due: str, today: str) -> tuple[str, str, dict]:
    if due < today:
        n = wd(due, today)
        return "late", f"due {long_date(due)}, {plural(n, 'working day')} late", {"working_days_late": n}
    if due == today:
        return "due today", f"due today, {long_date(due)}, not late", {}
    return "open", f"due {long_date(due)}", {}


def base_salary(d: dict, lv: dict) -> tuple[float, str]:
    slips = [s for s in d.get("py_payslips", {}).values() if isinstance(s, dict) and s.get("employee_id") == lv["employee_id"]]
    if slips:
        latest = max(slips, key=lambda s: s.get("period", ""))
        amount = latest.get("base_salary_yearly") or latest.get("yearly_base_salary") or latest.get("base_salary")
        if amount:
            return float(amount), f"the latest payslip, {latest.get('id', '')}".strip(", ")
    return lv["base_salary_on_record"], "the leaver record (the payroll system holds no payslip for the employee yet)"


def holiday(d: dict, lv: dict, grade: str, start: str | None, today: str) -> dict:
    last = lv["last_day"]
    year = int(last[:4])
    rec = d.get("pp_leave_records", {}).get(f"LB-{lv['employee_id']}-{year}")
    days = grade_row(d, grade).get("annual_leave_days")
    if rec is None or days is None:
        return {"standing": "rules silent", "sentence": f"The people system holds no leave record for {year}: the balance "
                                                        "cannot be told.", "facts": {}}
    months = sum(1 for m in range(1, int(last[5:7]) + 1) if not start or date(year, m, 1).isoformat() >= start[:10])
    accrual = Fraction(days * months, 12)
    proj = rec.get("carried_over_projection")
    carried = Fraction(str(rec["carried_over"])) if rec.get("carried_over") is not None else min(Fraction(str(proj or 0)), 5)
    taken = Fraction(str(rec.get("taken") or 0))
    booked_recs = [x for x in d.get("pp_leave_requests", {}).values()
                   if x.get("employee_id") == lv["employee_id"] and x.get("state") == "approved"
                   and x.get("leave_type") == "annual leave" and x["first_day"] > today and x["first_day"] <= last]
    booked = sum(len(working_days_in(x["first_day"], min(x["last_day"], last))) for x in booked_recs)
    balance = accrual + carried - taken - booked
    salary, source = base_salary(d, lv)
    rate_c = int((Fraction(str(salary)) * 100 / 260 + Fraction(1, 2)) // 1)
    amount_c = int((abs(balance) * rate_c + Fraction(1, 2)) // 1)
    bal = frac_to_float(balance)
    standing = "owed" if balance > 0 else "overtaken" if balance < 0 else "nothing owed"
    parts = (f"accrual to the last day {days_text(frac_to_float(accrual))} ({months} {'twelfth' if months == 1 else 'twelfths'} of {days} days), carried over "
             f"{days_text(frac_to_float(carried))}"
             + (f" (the system's projection of the {year - 1} balance, {days_text(proj)}, capped at 5)" if proj is not None
                and rec.get("carried_over") is None and proj > 5 else
                f" (the system's projection of the {year - 1} balance)" if proj is not None and rec.get("carried_over") is None
                else "")
             + f", taken {days_text(frac_to_float(taken))}, booked up to the last day {days_text(float(booked))}")
    rate = rate_c / 100
    if standing == "owed":
        tail = f"owed, {money(amount_c / 100)} at {money(rate)} a day, paid with the final pay"
    elif standing == "overtaken":
        tail = f"overtaken, minus {days_text(-bal)} days, {money(amount_c / 100)} to recover at {money(rate)} a day"
    else:
        tail = "neither owed nor overtaken"
    return {"standing": standing,
            "sentence": f"Balance on the last day {'minus ' if bal < 0 else ''}{days_text(abs(bal))} days ({parts}): {tail}. Base salary {money(salary)} from "
                        f"{source}.",
            "facts": {"accrual": frac_to_float(accrual), "months_counted": months, "carried_over": frac_to_float(carried),
                      "taken": frac_to_float(taken), "booked_up_to_the_last_day": float(booked), "balance_days": bal,
                      "daily_rate": rate, "amount": amount_c / 100, "base_salary": salary, "salary_source": source}}


def offboarding(d: dict, lv: dict, today: str) -> dict:
    emp = employee_of(d, lv["employee_id"]) or {}
    grade = emp.get("grade") or lv.get("contract_grade")
    last = lv["last_day"]
    rows, stand = [], []

    def add(m):
        rows.append(m)
        stand.append(m["standing"])
    # OB-1
    weeks = lv.get("contract_notice_weeks")
    if lv["reason"] != "resigned":
        add(measure("Notice", "OB-1", "rules silent",
                    f"Reason: {lv['reason']}"
                    + (f", the contract's end date {long_date(lv['fixed_term_end_date'])}" if lv.get("fixed_term_end_date") else "")
                    + "; no resignation. The rule sets the notice for a resignation and holds nothing on a fixed-term "
                      "contract that ends on its end date. No notice end is given.", "the leaver record"))
    else:
        figs = []
        for r in lv["resignation_receipts"]:
            end = weeks_after(r["received_on"], weeks)
            gap = (date.fromisoformat(last) - date.fromisoformat(end)).days
            ok = gap >= 0 or bool(lv.get("earlier_last_day_agreed"))
            text = (f"by {r['record']} (received {long_date(r['received_on'])}), notice ends {long_date(end)}, "
                    + ("exactly the last day, which meets the rule" if gap == 0 else
                       f"the last day {plural(gap, 'day')} after it" if gap > 0 else
                       f"the last day {plural(-gap, 'day')} before it" + ("" if ok else ", with no earlier last day agreed")))
            figs.append({"record": r["record"], "received_on": r["received_on"], "notice_end": end, "days_after": gap,
                         "meets_the_rule": ok, "text": text})
        base = f"Notice {weeks} weeks by the contract; last day {long_date(last)}. "
        outs = {f["meets_the_rule"] for f in figs}
        if len(figs) > 1 and len({f["notice_end"] for f in figs}) > 1:
            add(measure("Notice", "OB-1", "disagree" if len(outs) > 1 else ("met" if outs == {True} else "not met"),
                        base + " ".join(f"{f['text'][0].upper()}{f['text'][1:]}." for f in figs) + " Neither is chosen.",
                        "the records of receipt", by_each_record=[{k: v for k, v in f.items() if k != "text"} for f in figs]))
        elif figs:
            f = figs[0]
            add(measure("Notice", "OB-1", "met" if f["meets_the_rule"] else "not met",
                        base + f"{f['text'][0].upper()}{f['text'][1:]}.", "the leaver record",
                        **{k: v for k, v in f.items() if k != "text"}))
        else:
            add(measure("Notice", "OB-1", "rules silent", base + "No record gives the date the resignation was received.",
                        "the leaver record"))
    # OB-2
    h = holiday(d, lv, grade, emp.get("start_date"), today)
    add(measure("Holiday", "OB-2", h["standing"], h["sentence"], "the leave record and the payslip", **h["facts"]))

    def step(item, rule, rep, due, source, done_text):
        if rep:
            add(measure(item, rule, "reported done", done_text, source, due_date=due))
        else:
            s, t, f = open_state(due, today)
            add(measure(item, rule, s, f"Not reported; {t}.", source, due_date=due, **f))
    # OB-3
    due5 = working_days_before(last, 5)
    ho = lv.get("handover")
    step("Handover", "OB-3", ho, due5, "the leaver record",
         f"Reported done by {who(d, ho['reported_by'])}, on {long_time(ho['reported_at'])}"
         + (", on its due date" if ho and ho["reported_at"][:10] == due5 else "") + f"; due {long_date(due5)}." if ho else "")
    # OB-4
    assets = [d.get("pp_assets", {}).get(a) for a in lv.get("asset_ids", [])]
    still = []
    for a in assets:
        if not a:
            continue
        rr = a.get("return_reported")
        if rr:
            add(measure(f"{a['kind'][0].upper()}{a['kind'][1:]}", "OB-4", "reported done",
                        f"Return reported by {who(d, rr['by'])}, on {long_time(rr['at'])}.", "the asset record", asset=a["id"]))
        else:
            still.append(a)
            s, t, f = open_state(last, today)
            text = (f"Allocated {long_date(a['allocated_on'])}, no return reported; still allocated, "
                    f"{plural(f['working_days_late'], 'working day')} after the last day." if s == "late" else
                    f"Allocated {long_date(a['allocated_on'])}, no return reported yet; due by the last day, {long_date(last)}"
                    + (", not late." if s != "late" else "."))
            add(measure(f"{a['kind'][0].upper()}{a['kind'][1:]}", "OB-4", s, text, "the asset record", asset=a["id"],
                        due_date=last, **f))
    # OB-5
    acc = d.get("pp_access_removals", {}).get(lv.get("access_removal_id") or "", {})
    done = acc.get("reported_done")
    if done:
        on_day = done["at"][:10] == last
        add(measure("Access", "OB-5", "reported done" if on_day else "late",
                    f"Removal reported done by {who(d, done['by'])}, on {long_time(done['at'])}"
                    + (", on the last day." if on_day else f"; due on the last day, {long_date(last)}."), "the access removal"))
    else:
        s, t, f = open_state(last, today)
        sched = f"scheduled for {long_time(acc['scheduled_for'])}; " if acc.get("scheduled_for") else ""
        add(measure("Access", "OB-5", s, f"Removal not reported done; {sched}{t}"
                    + (" (not reported by the end of the last day)." if s == "late" else "."), "the access removal",
                    due_date=last, **f))
    # OB-6
    pm = payroll_month_of(d, last)
    fp = lv.get("final_pay_setup")
    cut = pm["cut_off"]
    month = month_label(pm["period"])
    why = ("the last day falls on or before its cut-off" if last[:7] == pm["period"] else
           f"the last day is after the {month_label(last[:7])} cut-off")
    if fp:
        add(measure("Final pay", "OB-6", "reported done",
                    f"Reported done by {who(d, fp['reported_by'])}, on {long_time(fp['reported_at'])}, "
                    + ("before" if fp["reported_at"] <= cut else "after") + f" the {month} cut-off of {long_time(cut)} "
                    f"({why}).", "the leaver record", payroll_month=pm["period"], cut_off=cut))
    else:
        s, t, f = open_state(cut[:10], today)
        add(measure("Final pay", "OB-6", s, f"Not set up: {month} payroll ({why}), cut-off {long_time(cut)}"
                    + (f", {plural(f['working_days_late'], 'working day')} late." if s == "late" else "."),
                    "the payroll calendar", payroll_month=pm["period"], cut_off=cut, **f))
    # OB-7
    ex = lv.get("exit_interview_offer")
    step("Exit interview", "OB-7", ex, due5, "the leaver record",
         f"Offer reported done by {who(d, ex['offered_by'])}, on {long_date(ex['offered_on'])}; due {long_date(due5)}. What "
         "is said is never in the read." if ex else "")
    # OB-8
    fs = d.get("pp_final_statements", {}).get(lv.get("final_statement_id") or "", {})
    ready = fs.get("marked_ready")
    listed = (f"payables {', '.join(fs.get('payables', [])) or 'none'}; receivables {', '.join(fs.get('receivables', [])) or 'none'}; "
              f"assets allocated {', '.join(fs.get('assets_allocated', [])) or 'none'}; status {fs.get('status')}")
    control = bool(ready) and bool(still)
    if control:
        add(measure("Final statement", "OB-8", "not met",
                    f"{fs.get('id')}: {listed}; marked ready by {who(d, ready['by'])}, on {long_time(ready['at'])} while "
                    + ", ".join(a["kind"] for a in still) + (" is" if len(still) == 1 else " are") + " still allocated.",
                    "the final statement"))
    elif ready:
        add(measure("Final statement", "OB-8", "met",
                    f"{fs.get('id')}: {listed}; marked ready by {who(d, ready['by'])}, on {long_time(ready['at'])} with no asset "
                    "still allocated" + (f"; paid {long_date(fs['paid_on'])}." if fs.get("paid_on") else "."),
                    "the final statement"))
    else:
        add(measure("Final statement", "OB-8", "open", f"{fs.get('id')}: {listed}; not marked ready.", "the final statement"))
    if control:
        add(measure("Final statement marked ready", "OB-8", "control point",
                    f"{fs.get('id')} was marked ready by {who(d, ready['by'])}, on {long_time(ready['at'])} while "
                    + ", ".join(a["kind"] for a in still) + (" is" if len(still) == 1 else " are")
                    + " still allocated. The record only; no one is accused.", "the final statement"))
    withheld = sum(1 for x in lv.get("notes", []) if x.get("personal_details"))
    if withheld:
        add(measure("Note on the leaver record", "OB-9", "personal data point",
                    f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used. No "
                    "reason for leaving is given.", "the leaver record"))
    s = set(stand)
    ob1 = rows[0]["standing"]
    found_ = ["silent" if "rules silent" in s else "", "disagree" if "disagree" in s else "",
              "control" if "control point" in s else "", "chase" if ("late" in s or ob1 == "not met") else ""]
    proposal = first_that_applies(found_, [("silent", OB_PROPOSALS[4]), ("disagree", OB_PROPOSALS[3]),
                                           ("control", OB_PROPOSALS[2]), ("chase", OB_PROPOSALS[1]), ("", OB_PROPOSALS[0])])
    return {"rows": rows, "proposal": proposal, "grade": grade, "payroll_month": pm, "notes_withheld": withheld,
            "assets": [a for a in assets if a], "access_removal": acc, "final_statement": fs, "holiday": h["facts"]}


# ------------------------------------------------------------------ the operations
GR_ROW = row_model("GrievanceTriageRow", "point", "The point: Stage, Acknowledgement, Meeting, Hearing, Outcome, Decision, "
                   "Hearer, Specialist route, a related grievance by its id, or Note on the case. Never a hyphen.",
                   "what_the_records_show", "rule", "The rule, GR-1 to GR-7. A hyphen when there is none.", GR_MARKS)
GR_DRAFT = draft_model("GrievanceTriage", GR_ROW, GR_PROPOSALS,
                       "Rows in this order: stage; acknowledgement, meeting or hearing, outcome or decision; hearer; "
                       "specialist route; each related grievance or one row saying none; then a note withheld.")
PB_ROW = row_model("ProbationReviewPrepRow", "point", "The point: PB-1 probation end, PB-2 review meeting, PB-3 objectives, "
                   "PB-4 check-ins, PB-5 training, PB-6 absence, PB-7 extension, a check-in by its date, or Note on the "
                   "review. Never a hyphen.", "what_the_records_show", "rule", "The rule, PB-1 to PB-7. A hyphen when there "
                   "is none.", PB_MARKS)
PB_DRAFT = draft_model("ProbationReviewPrep", PB_ROW, PB_PROPOSALS,
                       "PB-1 to PB-7 a row each, in order; then a fairness point row for a date cited against approved "
                       "leave; then a personal data point row for a withheld note.")
OB_ROW = row_model("OffboardingCheckRow", "step", "The step: Notice, Holiday, Handover, each asset by its kind, Access, Final "
                   "pay, Exit interview, Final statement, Final statement marked ready, or Note on the leaver record. Never "
                   "a hyphen.", "what_the_records_show", "rule", "The rule, OB-1 to OB-9. A hyphen when there is none.",
                   OB_MARKS)
OB_DRAFT = draft_model("OffboardingCheck", OB_ROW, OB_PROPOSALS,
                       "Rows in this order: notice; holiday; handover; each asset; access; final pay; exit interview; final "
                       "statement; then a control point; then a note withheld.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def held(kind: str, book: str, ident: str) -> dict:
        key = ident.strip().upper()
        x = d().get(book, {}).get(key)
        if x is None:
            raise not_held(kind, key, "Nothing else was looked up and nothing was saved.")
        return x

    def drafts(x: dict, field: str, label: str, key: str):
        items = x.get(field, [])
        return {"count": len(items), "items": items, key: x["id"],
                "sentence": f"{plural(len(items), label)} saved on {x['id']}." if items else f"No {label} is saved on {x['id']}."}

    def save(x: dict, field: str, body, key: str, label: str, tail: str):
        v = st.add_draft(x, field, {key: x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", key: x["id"], "draft": v,
                "message": f"{label} version {v['version']} is saved on {x['id']}. {tail}"}

    # ----- grievances
    @reg(app, "get", "/grievances", "list_grievances", "List or find grievances",
         "List the grievances as held: id, the raiser, the category (pay and conditions; working hours and rota; workload; "
         "treatment by a colleague; treatment by a manager; harassment or discrimination (a protected characteristic); "
         "health and safety; other), the people it is about, whether the formal stage was asked in writing, each record of "
         "receipt with its time, the summary line, the acknowledgement, any meeting or hearing booked, any outcome, and the "
         "status (open, investigated, resolved, invalid, cancelled). The statement, the evidence and any note marked as "
         "holding personal details are never listed. Filters, all optional: a raiser, a category and a status. A search that "
         "finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_grievances(raiser_id: str | None = Query(None, description="Only this raiser's grievances, for example EMP-3240."),
                        category: str | None = Query(None, description="One category, for example workload."),
                        status: str | None = Query(None, description="open, investigated, resolved, invalid or cancelled.")):
        items = [{**strip(x, "held_apart", "notes", "triage_drafts"),
                  "drafts_on_file": {"grievance_triages": len(x.get("triage_drafts", []))}}
                 for x in d().get("pp_grievances", {}).values()
                 if (not raiser_id or x["raiser_id"] == raiser_id.strip().upper())
                 and (not category or x["category"] == category.strip().lower())
                 and (not status or x["status"] == status.strip().lower())]
        what = looked_for(set(), raiser=raiser_id, category=category, status=status)
        return {"count": len(items), "items": items,
                "sentence": f"Looked for: {what}. Found {len(items)}." if items else
                f"Looked for: {what}. The people system holds no grievance that matches."}

    @reg(app, "get", "/grievances/{grievance_id}/triage", "get_grievance_triage",
         "Get a grievance with its route, deadlines, hearer and related cases worked out",
         "Read one grievance whole, in one call: the grievance with the raiser from the register (position, cost centre, "
         "line manager, start date, any leaving date), the category, the people it is about with their line managers, "
         "whether the formal stage was asked in writing, each record of receipt with its time, the summary line, the "
         "acknowledgement, any meeting or hearing booked, any outcome, and the status. The statement, the evidence, witness "
         "accounts and notes are never in the read; the count of notes withheld as holding personal details is given. Under "
         "added_by_the_company: rule_measures in this order: stage (GR-1); acknowledgement, meeting or hearing, outcome or "
         "decision (GR-2), each with its last date counted in working days after the day received (the day left out, the "
         "last date counted, public holidays left out; informal 3, 5 and 10, formal 3, 10 and 20), whether it is recorded "
         "or booked (on the last date is in time), the working days left (up to and including the last date) or late, each "
         "under each record of receipt where two give different dates (disagree); the hearer (GR-3: the line manager, or "
         "at the formal stage that manager's own manager) and the next manager up, each checked for a conflict of interest "
         "(GR-4: named in the grievance, or the line manager of a person it is about); the specialist route (GR-5, the "
         "category only); each related grievance received in the 12 months before (on or after the same date a year "
         "earlier) that names the same raiser or person, with its status, category and the person in common, counted when "
         "open or investigated (GR-6); then a personal data point row for a note withheld. Each row has a standing in the "
         "words of the marks. Then rules_silent_sentence and proposal_the_rules_give. It weighs no fact and appoints no "
         "hearer. An id not held answers 404.")
    def get_grievance_triage(grievance_id: str = Path(..., description="The grievance's id, for example GRV-5801.")):
        g = held("grievance", "pp_grievances", grievance_id)
        r = grievance_triage(d(), g, today())
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        return {**grievance_as_read(d(), g), "line_managers_manager": who(d(), r["line_managers_manager"]),
                "notes_withheld": r["notes_withheld"],
                "drafts_on_file": {"grievance_triages": len(g.get("triage_drafts", []))},
                "added_by_the_company": {
                    "rule_measures": r["rows"], "related_counted": r["related_counted"],
                    "rules_silent_sentence": " ".join(silent[:1]) if silent else "The grievance rules cover this grievance.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only. It gives no view on who is right, on motive, on credibility "
                            "or on the outcome, and appoints no hearer. The employee relations lead decides the route and "
                            "the hearer; the hearer decides the grievance."}}

    @reg(app, "get", "/grievances/{grievance_id}/triages", "list_grievance_triages",
         "List the grievance triages saved on a grievance",
         "Read every grievance triage saved on one grievance, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved triage changes nothing. With none saved the list is empty "
         "and a sentence says so. An id not held answers 404.")
    def list_grievance_triages(grievance_id: str = Path(..., description="The grievance's id, for example GRV-5801.")):
        return drafts(held("grievance", "pp_grievances", grievance_id), "triage_drafts", "triage", "grievance_id")

    @reg(app, "post", "/grievances/{grievance_id}/triages", "save_grievance_triage",
         "Save a grievance triage for the employee relations lead (draft)",
         "Save the triage of one grievance: the rows (point, what the records show, rule, and a mark: " + ", ".join(GR_MARKS)
         + "), the proposal (for the employee relations lead, the informal stage as routed; the formal stage as routed; a "
         "hearer to appoint; to the equality case specialist; the records disagree; the rules do not cover it) and an "
         "optional summary. This is a draft: kept on the grievance with who wrote it, a time and a version number, earlier "
         "versions kept. It changes no status and appoints no hearer. Refused with 422, and nothing saved, when a mark or "
         "the proposal is not one of the words above or no row is sent; 404 for a grievance not held.")
    def save_grievance_triage(body: GR_DRAFT, grievance_id: str = Path(..., description="The grievance's id.")):  # type: ignore[valid-type]
        return save(held("grievance", "pp_grievances", grievance_id), "triage_drafts", body, "grievance_id", "Triage",
                    "No status was changed and no hearer was appointed.")

    # ----- probation reviews
    @reg(app, "get", "/probation-reviews", "list_probation_reviews_due",
         "List the probation reviews whose review by date falls in the next 10 working days",
         "List the probation reviews with no outcome recorded whose review by date, by the register's start date, falls in "
         "the next 10 working days after a day (the day itself left out, the tenth working day counted): on 30 Nov 2026 "
         "that is 1 Dec to 14 Dec 2026. Each comes with its id, the employee, the review by date and the working days to it. "
         "A review whose review by date has passed is not listed; it is read by hand. The clock's run reads this list each "
         "working day at 08:00. The day is 2026-11-30 or 30 Nov 2026; empty, today or a hyphen is the company's date, and "
         "the answer names the day read. With none in the window the list is empty and a sentence says so. It reads only.")
    def list_probation_reviews_due(on_date: str | None = Query(None, description="The day the window counts from. Empty, "
                                                                                 "today or a hyphen is the company's date.")):
        day, read = read_date(on_date, st.settings.company_today)
        first, last = add_working_days(day, 1), add_working_days(day, 10)
        items = []
        for p in d().get("pp_probation_reviews", {}).values():
            if p.get("outcome"):
                continue
            emp = employee_of(d(), p["employee_id"]) or {}
            months = grade_row(d(), emp.get("grade")).get("probation_months")
            if not emp or not months:
                continue
            end = p["extension"]["new_end_date"] if p.get("extension") else probation_end(emp["start_date"], months)
            rb = last_working_day_on_or_before(end)
            if day < rb <= last:
                items.append({"id": p["id"], "employee_id": p["employee_id"], "employee": named(d(), p["employee_id"]),
                              "review_by": rb, "review_by_written_out": long_date(rb), "working_days_to_review_by": wd(day, rb)})
        items.sort(key=lambda x: (x["review_by"], x["id"]))
        return {"count": len(items), "items": items, "date_read": day, "date_read_sentence": read,
                "window": {"first": first, "last": last},
                "sentence": (f"{plural(len(items), 'review')} due from {long_date(first)} to {long_date(last)}." if items else
                             f"No probation review is due from {long_date(first)} to {long_date(last)}.")}

    @reg(app, "get", "/probation-reviews/{review_id}/prep", "get_probation_review_prep",
         "Get a probation review with its dates, objectives, check-ins, training and leave worked out",
         "Read one probation review whole, in one call: the employee from the register (position, grade, cost centre, line "
         "manager, start date) and the first day by any other record that gives one (the signed contract); the grade "
         "table's probation length; the objectives with who recorded each and when; each check-in with its date, who "
         "recorded it, the rating per objective as recorded (not met, partly met, met, exceeded) and any dates cited; any "
         "extension; the training the position requires with each completion date; the employee's approved leave in the "
         "probation as dates only (never a type, a reason or a category); the meeting booked. Notes are never in the read; "
         "the count withheld as holding personal details is given. Under added_by_the_company: rule_measures, PB-1 to PB-7 "
         "in order, then a fairness point row for each check-in that cites a date of approved leave, then a personal data "
         "point row for a withheld note. Each row has a standing (worked out, met, not met, booked, not booked, overdue, "
         "approved leave, not approved, no absence, extension used, no extension, disagree, rules silent, fairness point, "
         "personal data point) and facts: the probation end (the day before the same day of the month that many months "
         "after the start, or the extension's end) and the review by date (the end when a working day, otherwise the last "
         "working day before it) under each record of the first day; whether the meeting is booked on or before it (on it "
         "meets the rule) or the working days since it passed with no outcome; the last date for objectives (20 working "
         "days after the start, public holidays left out); the check-ins on or before today against the minimum (2 for 3 "
         "months, 4 for 6; equal meets it); each course completed or not recorded; the working days of absence covered by "
         "approved leave and not covered; the extension against PB-7 (exactly 3 months meets it). Then "
         "working_days_to_review_by, rules_silent_sentence and proposal_the_rules_give. It rates no one and ends or extends "
         "no probation. An id not held answers 404.")
    def get_probation_review_prep(review_id: str = Path(..., description="The probation review's id, for example PRB-5701.")):
        p = held("probation review", "pp_probation_reviews", review_id)
        r = probation_prep(d(), p, today())
        emp = employee_of(d(), p["employee_id"]) or {}
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        courses = position_facts(d(), emp.get("position_id")).get("courses_required", [])
        return {**strip(p, "notes", "prep_drafts"),
                "employee": {"employee": named(d(), p["employee_id"]), "position_id": emp.get("position_id"),
                             "title": emp.get("title"), "grade": emp.get("grade"), "cost_centre_id": emp.get("cost_centre_id"),
                             "line_manager": who(d(), emp.get("manager_id")), "start_date": emp.get("start_date"),
                             "first_day_by_the_signed_contract": facts_of(d(), p["employee_id"]).get("first_day_by_contract")},
                "probation_months": grade_row(d(), emp.get("grade")).get("probation_months"),
                "training_required": courses,
                "training_records": [{"course": t["course"], "completed_on": t["completed_on"]}
                                     for t in d().get("pp_training", {}).values() if t["employee_id"] == p["employee_id"]],
                "approved_leave_in_the_probation": r["leave"], "notes_withheld": r["notes_withheld"],
                "drafts_on_file": {"probation_review_preps": len(p.get("prep_drafts", []))},
                "added_by_the_company": {
                    "rule_measures": r["rows"], "dates_by_each_record": r["figures"],
                    "working_days_to_review_by": r["working_days_to_review_by"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The probation rules cover this review.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only. It gives no overall rating, suggests no outcome, and ends "
                            "or extends no probation. The line manager decides the outcome; the HR business partner agrees "
                            "any extension."}}

    @reg(app, "get", "/probation-reviews/{review_id}/preps", "list_probation_review_preps",
         "List the probation review preparations saved on a review",
         "Read every probation review preparation saved on one review, oldest first, each with its version number, who wrote "
         "it and when, its rows, its proposal and its summary. A saved preparation changes nothing. With none saved the "
         "list is empty and a sentence says so. An id not held answers 404.")
    def list_probation_review_preps(review_id: str = Path(..., description="The probation review's id, for example PRB-5701.")):
        return drafts(held("probation review", "pp_probation_reviews", review_id), "prep_drafts", "preparation", "review_id")

    @reg(app, "post", "/probation-reviews/{review_id}/preps", "save_probation_review_prep",
         "Save a probation review preparation for the line manager (draft)",
         "Save the preparation of one probation review: the rows (point, what the records show, rule, and a mark: "
         + ", ".join(PB_MARKS) + "), the proposal (for the line manager, ready for the review; points to complete before "
         "the review; the review is overdue; the records disagree; the rules do not cover it) and an optional summary. This "
         "is a draft: kept on the review with who wrote it, a time and a version number, earlier versions kept. It records "
         "no outcome and no extension. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above or no row is sent; 404 for a review not held.")
    def save_probation_review_prep(body: PB_DRAFT, review_id: str = Path(..., description="The probation review's id.")):  # type: ignore[valid-type]
        return save(held("probation review", "pp_probation_reviews", review_id), "prep_drafts", body, "review_id",
                    "Preparation", "No outcome and no extension was recorded.")

    # ----- leavers
    @reg(app, "get", "/leavers", "list_leavers", "List or find leavers",
         "List the leaver records as held: id, the employee, the reason (resigned, end of fixed term, or another the record "
         "names), each record of the resignation's receipt with its date, the contract's notice in weeks, the last day, any "
         "earlier last day agreed in writing, the assets, the access removal and the final statement by id, and the steps "
         "reported (handover, final pay set-up, exit interview offer). What a leaver said at an exit interview and any note "
         "marked as holding personal details are never listed. Filters, all optional: an employee, a reason and a last day "
         "(2026-12-18 or 18 Dec 2026; today or a hyphen is the company's date). A search that finds nothing answers 200 with "
         "an empty list and a sentence. It reads only.")
    def list_leavers(employee_id: str | None = Query(None, description="Only this employee, for example EMP-3101."),
                     reason: str | None = Query(None, description="resigned or end of fixed term."),
                     last_day: str | None = Query(None, description="Only leavers with this last day. Today or a hyphen is "
                                                                    "the company's date.")):
        day, read = read_date(last_day, st.settings.company_today) if last_day is not None else (None, None)
        items = [{**strip(x, "held_apart", "notes", "check_drafts"),
                  "drafts_on_file": {"offboarding_checks": len(x.get("check_drafts", []))}}
                 for x in d().get("pp_leavers", {}).values()
                 if (not employee_id or x["employee_id"] == employee_id.strip().upper())
                 and (not reason or x["reason"] == reason.strip().lower())
                 and (not day or x["last_day"] == day)]
        what = looked_for(set(), employee=employee_id, reason=reason, last_day=long_date(day) if day else None)
        out = {"count": len(items), "items": items,
               "sentence": f"Looked for: {what}. Found {len(items)}." if items else
               f"Looked for: {what}. The people system holds no leaver that matches."}
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/leavers/{leaver_id}/offboarding", "get_offboarding_check",
         "Get a leaver with notice, holiday and every leaving step worked out",
         "Read one leaver whole, in one call: the leaver record with the employee from the register (position, grade, cost "
         "centre, line manager, start date), the reason, each record of the resignation's receipt, the contract's notice in "
         "weeks, the last day and any earlier last day agreed in writing; the leave record of the leave year (carried over "
         "or the system's projection, taken); the yearly base salary from the latest payslip (or the leaver record while "
         "the payroll system holds none); each asset allocated; the access removal; the final pay set-up; the exit "
         "interview offer; the handover; the final statement; the payroll month of the last day. Notes and what was said at "
         "an exit interview are never in the read; the count of notes withheld is given. Under added_by_the_company: "
         "rule_measures in this order: notice (OB-1, the notice end, the date received plus the notice in weeks, under each "
         "record of receipt, and the days between it and the last day; on or after it meets the rule); holiday (OB-2, the "
         "balance on the last day, accrual of one twelfth of the grade's days on the first of each month employed in the "
         "leave year up to the month of the last day, plus carried over (at most 5), less taken, less booked up to the last "
         "day; owed or overtaken at the daily rate, the yearly base salary over 260, to the cent; 0.0 is neither); handover "
         "(OB-3, due 5 working days before the last day); each asset (OB-4, due by the last day; after it still allocated "
         "and late); access (OB-5, on the last day); final pay (OB-6, by the cut-off of the payroll month the last day falls "
         "in, or the next month's when the last day is after the cut-off); exit interview (OB-7, offered 5 working days "
         "before); final statement (OB-8); then a control point row when the statement is marked ready while an asset is "
         "still allocated; then a personal data point row for a note withheld. Each step is reported done (who and when), "
         "open, due today or late with the working days late; never verified. Then working_days_to_last_day, "
         "rules_silent_sentence and proposal_the_rules_give. It completes no step and pays nothing. An id not held answers "
         "404.")
    def get_offboarding_check(leaver_id: str = Path(..., description="The leaver's id, for example LVR-5901.")):
        lv = held("leaver", "pp_leavers", leaver_id)
        r = offboarding(d(), lv, today())
        emp = employee_of(d(), lv["employee_id"]) or {}
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        year = int(lv["last_day"][:4])
        to_last = wd(today(), lv["last_day"]) if lv["last_day"] > today() else 0
        return {**strip(lv, "held_apart", "notes", "check_drafts"),
                "employee": ({"employee": named(d(), lv["employee_id"]), "position_id": emp.get("position_id"),
                              "title": emp.get("title"), "grade": emp.get("grade"), "cost_centre_id": emp.get("cost_centre_id"),
                              "line_manager": who(d(), emp.get("manager_id")), "start_date": emp.get("start_date")}
                             if emp else {"employee": lv["employee_id"], "grade": r["grade"],
                                          "sentence": f"The register does not hold {lv['employee_id']} yet; the grade is the "
                                                      "contract's, from the leaver record."}),
                "leave_record": d().get("pp_leave_records", {}).get(f"LB-{lv['employee_id']}-{year}"),
                "assets": r["assets"], "access_removal": r["access_removal"], "final_statement": r["final_statement"],
                "payroll_month": r["payroll_month"], "notes_withheld": r["notes_withheld"],
                "drafts_on_file": {"offboarding_checks": len(lv.get("check_drafts", []))},
                "added_by_the_company": {
                    "rule_measures": r["rows"], "holiday": r["holiday"], "working_days_to_last_day": to_last,
                    "last_day_sentence": (f"{plural(to_last, 'working day')} from {long_date(today())} to the last day, "
                                          f"{long_date(lv['last_day'])}." if to_last else
                                          f"The last day was {long_date(lv['last_day'])}."),
                    "rules_silent_sentence": " ".join(silent) if silent else "The leaving rules cover this leaver.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only. Each step is reported done by a person, never verified. It "
                            "completes no step, pays nothing and marks nothing; each step's owner does, and payroll marks "
                            "the final statement."}}

    @reg(app, "get", "/leavers/{leaver_id}/offboarding-checks", "list_offboarding_checks",
         "List the offboarding checks saved on a leaver",
         "Read every offboarding check saved on one leaver, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is empty and "
         "a sentence says so. An id not held answers 404.")
    def list_offboarding_checks(leaver_id: str = Path(..., description="The leaver's id, for example LVR-5901.")):
        return drafts(held("leaver", "pp_leavers", leaver_id), "check_drafts", "check", "leaver_id")

    @reg(app, "post", "/leavers/{leaver_id}/offboarding-checks", "save_offboarding_check",
         "Save an offboarding check for the HR operations officer (draft)",
         "Save the offboarding check of one leaver: the rows (step, what the records show, rule, and a mark: "
         + ", ".join(OB_MARKS) + "), the proposal (for the HR operations officer, on track for the last day; steps to "
         "chase; hold the final statement; the records disagree; the rules do not cover it) and an optional summary. This is "
         "a draft: kept on the leaver with who wrote it, a time and a version number, earlier versions kept. It completes no "
         "step and marks nothing. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above or no row is sent; 404 for a leaver not held.")
    def save_offboarding_check(body: OB_DRAFT, leaver_id: str = Path(..., description="The leaver's id.")):  # type: ignore[valid-type]
        return save(held("leaver", "pp_leavers", leaver_id), "check_drafts", body, "leaver_id", "Check",
                    "No step was changed.")

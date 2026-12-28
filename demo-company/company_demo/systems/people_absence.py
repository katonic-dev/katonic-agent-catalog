"""People, part 8: Absence Pattern Review (AB-1 to AB-5), registered on the people app.

As at a date (the company date when none is given) the system reads every employee's absence records (or one
employee's) over the 26 weeks up to and including that date, counts the spells of sickness absence that start inside them
and the working days of sickness absence inside them (Saturdays, Sundays and the public holidays of Meridia left out),
and the working days of unauthorised absence, and measures each against its trigger. An absence with no last day
recorded cannot be counted in days. A reason is never held, and a note marked as holding personal details is counted,
never read. Nothing here starts a review, records a meeting or changes a record.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Query
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_registry import named
from .people_checks import employee_or_404, first_of, period_drafts, person, read_day
from .people_shared import draft_model, holidays_in, join, long_date, measure, plural, row_model, working_days_in

AB_MARKS = ("trigger reached", "cannot tell", "personal data point", "none reached")
AB_PROPOSALS = ("for the line managers, no trigger reached", "for the line managers and the HR officer, triggers reached to review",
                "for the HR officer, absence records to complete")
WEEKS = 26
SPELLS, DAYS = 3, 8
BOOK = "pp_absence_pattern_reviews"


def first_day_of_window(as_at: str) -> str:
    return (date.fromisoformat(as_at) - timedelta(days=7 * WEEKS - 1)).isoformat()


def absences_of(d: dict, emp: str) -> list[dict]:
    return sorted((a for a in d.get("pp_absence_records", {}).values() if a["employee_id"] == emp), key=lambda a: a["first_day"])


def employees_for(d: dict, employee_id: str | None) -> list[str]:
    if employee_id:
        return [employee_id]
    return sorted({a["employee_id"] for a in d.get("pp_absence_records", {}).values()})


def spell_text(a: dict, start: str, end: str) -> str:
    """'ABR-5904 5 Oct 2026 to 14 Oct 2026, 7 working days, Lantern Day, 12 Oct 2026, not counted'."""
    last = a["last_day"]
    span = long_date(a["first_day"]) if a["first_day"] == last else f"{long_date(a['first_day'])} to {long_date(last)}"
    days = working_days_in(max(a["first_day"], start), min(last, end))
    hol = holidays_in(max(a["first_day"], start), min(last, end))
    return f"{a['id']} {span}, {plural(len(days), 'working day')}" + (f", {join(hol)} not counted" if hol else "")


def review(d: dict, as_at: str, employee_id: str | None) -> dict:
    start = first_day_of_window(as_at)
    rows, quiet, tally = [], [], {m: 0 for m in AB_MARKS}
    people = employees_for(d, employee_id)
    for emp in people:
        item = named(d, emp)
        held = absences_of(d, emp)
        inside = [a for a in held if a["first_day"] <= as_at and (a["last_day"] is None or a["last_day"] >= start)]
        before_window = [a for a in held if a["last_day"] is not None and a["last_day"] < start]
        sick = [a for a in inside if a["kind"] == "sickness absence"]
        spells = [a for a in sick if a["first_day"] >= start]
        open_ = [a for a in sick if a["last_day"] is None]
        counted = [a for a in sick if a["last_day"] is not None]
        days = sum(len(working_days_in(max(a["first_day"], start), min(a["last_day"], as_at))) for a in counted)
        away = [a for a in inside if a["kind"] == "unauthorised absence" and a["last_day"] is not None]
        away_days = sum(len(working_days_in(max(a["first_day"], start), min(a["last_day"], as_at))) for a in away)
        before = len(rows)
        window = f"in the 26 weeks from {long_date(start)} to {long_date(as_at)}"
        if len(spells) >= SPELLS:
            rows.append(measure(item, "AB-1", "trigger reached",
                                f"{plural(len(spells), 'spell')} of sickness absence starting {window} "
                                f"({'; '.join(spell_text(a, start, as_at) for a in spells if a['last_day'])}"
                                + ("; " if any(a["last_day"] for a in spells) and any(not a["last_day"] for a in spells) else "")
                                + "; ".join(f"{a['id']} from {long_date(a['first_day'])}, no last day recorded" for a in spells if not a["last_day"])
                                + f"), {'at' if len(spells) == SPELLS else 'over'} the spells trigger of {SPELLS}.",
                                "the absence records", spells=len(spells), working_days=days))
        if open_:
            rows.append(measure(item, "AB-5", "cannot tell",
                                f"{join(a['id'] + ', sickness absence from ' + long_date(a['first_day']) for a in open_)} with no "
                                f"last day recorded: its working days cannot be counted, so the days trigger cannot be told; "
                                f"{plural(len(spells), 'spell')} {window}"
                                + (f", under the spells trigger of {SPELLS}." if len(spells) < SPELLS else "."),
                                "the absence records", spells=len(spells), working_days="cannot be told"))
        elif days >= DAYS:
            rows.append(measure(item, "AB-2", "trigger reached",
                                f"{plural(days, 'working day')} of sickness absence {window} "
                                f"({'; '.join(spell_text(a, start, as_at) for a in counted)}), "
                                f"{'at' if days == DAYS else 'over'} the days trigger of {DAYS}"
                                + (f"; {plural(len(spells), 'spell')}, under the spells trigger of {SPELLS}." if len(spells) < SPELLS else "."),
                                "the absence records", spells=len(spells), working_days=days))
        if away_days:
            rows.append(measure(item, "AB-3", "trigger reached",
                                f"{plural(away_days, 'working day')} of unauthorised absence {window} "
                                f"({'; '.join(spell_text(a, start, as_at) for a in away)}), at the trigger of any day.",
                                "the absence records", unauthorised_days=away_days))
        withheld = sum(1 for a in held for n in a.get("notes", []) if n.get("personal_details"))
        if len(rows) == before:
            if employee_id:
                outside = (f"; {join(a['id'] + ' (' + long_date(a['first_day']) + ' to ' + long_date(a['last_day']) + ')' for a in before_window)} "
                           "falls before the 26 weeks and is not counted" if before_window else "")
                rows.append(measure(item, "AB-1, AB-2, AB-3", "none reached",
                                    f"{plural(len(spells), 'spell')} and {plural(days, 'working day')} of sickness absence "
                                    f"{window}, under the triggers of {SPELLS} spells and {DAYS} days; no "
                                    + (f"working day of unauthorised absence ({'; '.join(spell_text(a, start, as_at) for a in away)})"
                                       if away else "unauthorised absence") + f"{outside}.", "the absence records", spells=len(spells), working_days=days))
            elif not withheld:
                quiet.append(emp)
        if withheld:
            rows.append(measure(item, "personal data", "personal data point",
                                f"{plural(withheld, 'note')} on the absence records withheld by the system as holding personal "
                                "details, and not used.", "the absence records"))
    for row in rows:
        tally[row["standing"]] += 1
    if people and not rows:
        rows.append(measure(join(named(d, e) for e in people), "AB-1, AB-2, AB-3", "none reached",
                            f"{plural(len(people), 'employee')} with absence recorded, none at a trigger {window}.",
                            "the absence records"))
        quiet = []
    reached = sorted({r["item"] for r in rows if r["standing"] == "trigger reached"})
    summary = (f"{plural(tally['trigger reached'], 'trigger')} reached by {plural(len(reached), 'employee')}, "
               f"{tally['cannot tell']} that cannot be told and {plural(tally['personal data point'], 'note')} withheld, "
               f"across {plural(len(people), 'employee')}"
               + (f"; under every trigger: {join(named(d, e) for e in quiet)}." if quiet else "."))
    proposal = first_of([x["standing"] for x in rows], [("trigger reached", AB_PROPOSALS[1]), ("cannot tell", AB_PROPOSALS[2])],
                        AB_PROPOSALS[0])
    return {"people": people, "rows": rows, "quiet": quiet, "summary": summary, "proposal": proposal, "tally": tally,
            "first_day": start}


AB_ROW = row_model("AbsenceReviewRow", "employee", "The employee, for example Ewan Stallard (EMP-3031). Never a hyphen.",
                   "what_the_records_show", "rule", "The trigger's rule (AB-1 to AB-5), or a hyphen when there is none.",
                   AB_MARKS)
AB_DRAFT = draft_model("AbsencePatternReview", AB_ROW, AB_PROPOSALS,
                       "One row for each row the system gives, in its order; one none reached row when nothing is found.",
                       {"as_at": (str, Field("", description="The date of the review, 30 Nov 2026 or 2026-11-30. Empty: "
                                                             "the company date.")),
                        "employee_id": (str, Field("", description="An employee id when one employee was reviewed, for "
                                                                   "example EMP-3031. Empty: every employee."))})


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.company_today

    def scope(emp: str | None) -> str:
        return named(d(), emp) if emp else "every employee"

    def stop_sentence(as_at: str, emp: str | None) -> str | None:
        if as_at > today().isoformat():
            return (f"The review reads absence up to the company date, {long_date(today().isoformat())}; {long_date(as_at)} "
                    "is after it. Nothing was reviewed or saved.")
        if not employees_for(d(), emp):
            return "The people system holds no absence record. Nothing was reviewed or saved."
        return None

    @reg(app, "get", "/absence/pattern-review", "get_absence_pattern_review",
         "Get every employee's absence over the 26 weeks up to a date, each trigger measured",
         "Read the absence records of every employee who has one, in one call, or one employee's, over the 26 weeks up to "
         "and including a date. The date is given as 30 Nov 2026 or 2026-11-30; empty, today or a hyphen reads the company "
         "date, and as_at_read names it. Given an employee_id (EMP-3031), only that employee is read, with or without an "
         "absence; an employee the register does not hold answers 404. For each employee: the employee from the register "
         "(position, title, grade, cost centre, line manager), each absence record with its kind (sickness absence or "
         "unauthorised absence), first and last day, and the count of notes withheld (notes are never in the read; a reason "
         "is never held). Under added_by_the_company: the first day of the 26 weeks, and one row for each finding, each "
         "with an item (the employee), a rule, a standing (trigger reached, cannot tell, personal data point, or none "
         "reached), a sentence with the spells, the working days and the dates, and a source: 3 spells of sickness "
         "absence starting in the 26 weeks reach the spells trigger, 8 working days the days trigger (exactly on a trigger "
         "reaches it), any day of unauthorised absence its trigger; an absence with no last day cannot be counted in days. "
         "Then the summary sentence, the employees under every trigger and proposal_the_rules_give. A date after the "
         "company date answers 200 with no employee and a sentence. It starts no review and changes no record.")
    def get_absence_pattern_review(as_at: str | None = Query(None, description="The date of the review, 30 Nov 2026 or "
                                                                                 "2026-11-30. Empty reads the company date."),
                                   employee_id: str | None = Query(None, description="One employee, for example EMP-3031. "
                                                                                     "Empty reads every employee.")):
        emp = employee_or_404(d(), employee_id)
        day, read = read_day(as_at, today())
        base = {"as_at": day, "as_at_read": read, "first_day_of_the_26_weeks": first_day_of_window(day), "employee_id": emp,
                "employee_from_the_register": person(d(), emp) if emp else None}
        said = stop_sentence(day, emp)
        if said:
            return {**base, "count": 0, "employees": [], "sentence": said}
        r = review(d(), day, emp)
        out = [{"employee_id": e, "employee_from_the_register": person(d(), e),
                "absence_records": [{k: v for k, v in a.items() if k != "notes"} for a in absences_of(d(), e)],
                "notes_withheld": sum(1 for a in absences_of(d(), e) for n in a.get("notes", []) if n.get("personal_details"))}
               for e in r["people"]]
        return {**base, "count": len(out), "employees": out, "rules": list(d().get("pp_absence_rules", {}).values()),
                "drafts_on_file": {"absence_pattern_reviews": len(period_drafts(d(), BOOK, f"{day}|{emp or ''}"))},
                "added_by_the_company": {"rows": r["rows"], "summary": r["summary"], "tally": r["tally"],
                                         "employees_taking_no_row": r["quiet"], "proposal_the_rules_give": r["proposal"],
                                         "note": "A trigger reached starts a review by the line manager with the HR officer "
                                                 "and decides nothing. The system names the records only."}}

    @reg(app, "get", "/absence/pattern-reviews", "list_absence_pattern_reviews",
         "List the absence pattern reviews saved for a date",
         "Read every absence pattern review saved for one date (and one employee, when given), oldest first, each with its "
         "version number, who wrote it and when, its rows, its proposal and its summary. The date is given as in the read "
         "(empty reads the company date). With none saved the list is empty and a sentence says so.")
    def list_absence_pattern_reviews(as_at: str | None = Query(None, description="The date of the review; empty reads "
                                                                                   "the company date."),
                                     employee_id: str | None = Query(None, description="One employee, or empty.")):
        emp = employee_or_404(d(), employee_id)
        day, read = read_day(as_at, today())
        items = period_drafts(d(), BOOK, f"{day}|{emp or ''}")
        return {"count": len(items), "items": items, "as_at": day, "employee_id": emp, "as_at_read": read,
                "sentence": (f"{plural(len(items), 'review')} saved for {long_date(day)}, {scope(emp)}." if items
                             else f"No review is saved for {long_date(day)}, {scope(emp)}.")}

    @reg(app, "post", "/absence/pattern-reviews", "save_absence_pattern_review",
         "Save an absence pattern review for the line managers and the HR officer (draft)",
         "Save the absence pattern review of one date: the date (empty reads the company date), the employee_id when one "
         "employee was reviewed, the rows (employee, what the records show, the rule, and a mark: " + ", ".join(AB_MARKS)
         + "), the proposal (" + "; ".join(AB_PROPOSALS) + ") and an optional summary. This is a draft: kept for the date "
         "with who wrote it, a time and a version number, earlier versions kept. It starts no review and changes no "
         "record. Refused with 409, and nothing saved, for a date after the company date; 422 when a mark or the proposal "
         "is not one of the words above or no row is sent; 404 for an employee the register does not hold.")
    def save_absence_pattern_review(body: AB_DRAFT):  # type: ignore[valid-type]
        emp = employee_or_404(d(), body.employee_id)
        day, _ = read_day(body.as_at, today())
        said = stop_sentence(day, emp)
        if said:
            raise conflict(said)
        with st.lock:
            holder = d().setdefault(BOOK, {}).setdefault(f"{day}|{emp or ''}", {"as_at": day, "employee_id": emp})
        v = st.add_draft(holder, "drafts", {"as_at": day, "employee_id": emp, "rows": [r.model_dump() for r in body.rows],
                                            "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "as_at": day, "employee_id": emp, "draft": v,
                "message": f"Review version {v['version']} is saved for {long_date(day)}, {scope(emp)}. No review was "
                           "started and no record was changed."}


__all__ = ["register", "review", "AB_MARKS", "AB_PROPOSALS"]

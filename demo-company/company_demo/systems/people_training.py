"""People, part 6: Training Compliance Check (TC-1 to TC-4), registered on the people app.

For a month the system reads every mandatory training record (or one employee's), works out each course's due date from
the latest completion recorded and the course's renewal period, and measures it against the month: overdue when due
before the month's first day, due this month when due inside it, cannot be told when no completion is recorded or no
renewal period is held. A note marked as holding personal details is counted, never read. Nothing here books a course or
changes a record.
"""

from __future__ import annotations

from datetime import date

from fastapi import Query
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_registry import named
from .people_checks import employee_or_404, first_of, last_day_of, month_after, month_words, period_drafts, person, read_month
from .people_shared import add_months, draft_model, join, long_date, measure, plural, row_model

TC_MARKS = ("overdue", "due this month", "cannot tell", "personal data point", "none due")
TC_PROPOSALS = ("for the line managers, nothing overdue or due this month", "for the line managers, overdue training to book now",
                "for the line managers, training falling due this month to book", "for the HR officer, training records to complete")
BOOK = "pp_training_compliance_reviews"


def scope_words(d: dict, employee_id: str | None) -> str:
    return named(d, employee_id) if employee_id else "every employee"


def records_for(d: dict, employee_id: str | None) -> list[dict]:
    held = [r for r in d.get("pp_mandatory_training", {}).values() if not employee_id or r["employee_id"] == employee_id]
    return sorted(held, key=lambda r: (r["employee_id"], r["id"]))


def due_date(record: dict, course: dict) -> str | None:
    if not record.get("completions") or course.get("renewal_months") is None:
        return None
    return add_months(max(record["completions"]), course["renewal_months"])


def month_check(d: dict, period: str, employee_id: str | None) -> dict:
    first, last = period + "-01", last_day_of(period)
    courses = d.get("pp_mandatory_courses", {})
    rows, quiet, tally = [], [], {m: 0 for m in TC_MARKS}
    records = records_for(d, employee_id)
    for r in records:
        c = courses.get(r["course_id"], {"name": r["course_id"], "renewal_months": None})
        item = f"{r['id']} {named(d, r['employee_id'])}"
        due = due_date(r, c)
        booked = f"; booked for {long_date(r['booked_on'])}, not yet completed" if r.get("booked_on") else ""
        before = len(rows)
        if not r.get("completions"):
            rows.append(measure(item, "TC-4", "cannot tell", f"No completion of the {c['name']} is recorded: the due date "
                                "cannot be told.", "the training record", course=c["name"], due_date="cannot be told"))
        elif c.get("renewal_months") is None:
            rows.append(measure(item, "TC-4", "cannot tell", f"The {c['name']} was last completed {long_date(max(r['completions']))}; "
                                "the people system holds no renewal period for the course: the due date cannot be told.",
                                "the training record and the course", course=c["name"], due_date="cannot be told"))
        else:
            done = (f"The {c['name']} was last completed {long_date(max(r['completions']))}, renewed every "
                    f"{plural(c['renewal_months'], 'month')}: due {long_date(due)}")
            if due < first:
                rows.append(measure(item, "TC-2", "overdue", f"{done}, before {long_date(first)}, so overdue{booked}.",
                                    "the training record and the course", course=c["name"], due_date=due))
            elif due <= last:
                on_first = ", the month's first day, so due in the month and not overdue" if due == first else ", in the month"
                rows.append(measure(item, "TC-3", "due this month", f"{done}{on_first}{booked}.",
                                    "the training record and the course", course=c["name"], due_date=due))
        withheld = sum(1 for n in r.get("notes", []) if n.get("personal_details"))
        if withheld:
            rows.append(measure(item, "personal data", "personal data point",
                                f"{plural(withheld, 'note')} on the record withheld by the system as holding personal details, "
                                "and not used.", "the training record"))
        if len(rows) == before:
            quiet.append(r["id"])
    for row in rows:
        tally[row["standing"]] += 1
    employees = sorted({r["employee_id"] for r in records})
    if records and not rows:
        rows.append(measure(join(r["id"] for r in records) + (f" {named(d, employee_id)}" if employee_id else ""), "-",
                            "none due", f"{plural(len(records), 'record')}, each current beyond {long_date(last)}: nothing "
                            "overdue and nothing due in the month.", "the training records"))
        quiet = []
    summary = (f"{tally['overdue']} overdue, {tally['due this month']} due this month, {tally['cannot tell']} that cannot be "
               f"told and {plural(tally['personal data point'], 'note')} withheld, across {plural(len(records), 'record')} of "
               f"{plural(len(employees), 'employee')}" + (f"; taking no row: {join(sorted(quiet))}." if quiet else "."))
    proposal = first_of([x["standing"] for x in rows], [("overdue", TC_PROPOSALS[1]), ("cannot tell", TC_PROPOSALS[3]),
                                                       ("due this month", TC_PROPOSALS[2])], TC_PROPOSALS[0])
    return {"records": records, "rows": rows, "quiet": quiet, "summary": summary, "proposal": proposal, "tally": tally}


TC_ROW = row_model("TrainingComplianceRow", "record", "The training record and the employee, for example TRR-5701 Emrys "
                   "Collander (EMP-3026). Never a hyphen.", "what_the_records_show", "rule",
                   "The rule (TC-2, TC-3, TC-4), or a hyphen when there is none.", TC_MARKS)
TC_DRAFT = draft_model("TrainingCompliance", TC_ROW, TC_PROPOSALS,
                       "One row for each row the system gives, in its order; one none due row when nothing is found.",
                       {"month": (str, Field("", description="The month checked, Dec 2026 or 2026-12. Empty: the month "
                                                             "after the company's month.")),
                        "employee_id": (str, Field("", description="An employee id when one employee was checked, for "
                                                                   "example EMP-3035. Empty: every employee."))})


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.company_today

    def stop_sentence(period: str, employee_id: str | None) -> str | None:
        furthest = month_after(today().isoformat()[:7])
        if period > furthest:
            return (f"The people system checks a month up to the month after the company's month, {month_words(furthest)}; "
                    f"{month_words(period)} is further ahead. Nothing was checked or saved.")
        if not records_for(d(), employee_id):
            return f"The people system holds no mandatory training record for {scope_words(d(), employee_id)}. Nothing was checked or saved."
        return None

    @reg(app, "get", "/training-compliance", "get_training_compliance",
         "Get a month's mandatory training with each course measured",
         "Read every mandatory training record for one month, in one call, or one employee's. The month is given as Dec 2026, "
         "2026-12 or any date of it; empty, today or a hyphen reads the month after the company's month, and month_read "
         "names the month read. Given an employee_id (EMP-3035), only that employee's records are read; an employee the "
         "register does not hold answers 404. For each record: the employee from the register (position, title, grade, cost "
         "centre, line manager), the course with its renewal period in months, every completion recorded, any booking, and "
         "the count of notes withheld as holding personal details (notes are never in the read). Under added_by_the_company: "
         "one row for each finding, each with an item (the record and the employee), a rule, a standing (overdue, due this "
         "month, cannot tell, personal data point, or one none due row naming every record when nothing is found), a "
         "sentence with the dates and a source; the due date is the same day of the month the renewal period after the "
         "latest completion; overdue when before the month's first day, due this month when inside the month (a due date on "
         "the first day is due, not overdue); a booking is not a completion. Then the summary sentence, the records taking "
         "no row and proposal_the_rules_give. A month after the month after the company's month, or a scope with no record, "
         "answers 200 with no record and a sentence. It books no course and changes no record.")
    def get_training_compliance(month: str | None = Query(None, description="The month, Dec 2026 or 2026-12. Empty reads the "
                                                                              "month after the company's month."),
                                employee_id: str | None = Query(None, description="One employee, for example EMP-3035. "
                                                                                  "Empty reads every employee.")):
        emp = employee_or_404(d(), employee_id)
        period, read = read_month(month, today(), "next")
        base = {"month": period, "month_read": read, "month_first_day": period + "-01", "month_last_day": last_day_of(period),
                "employee_id": emp, "employee_from_the_register": person(d(), emp) if emp else None}
        said = stop_sentence(period, emp)
        if said:
            return {**base, "count": 0, "records": [], "sentence": said}
        m = month_check(d(), period, emp)
        courses = d().get("pp_mandatory_courses", {})
        out = [{**{k: v for k, v in r.items() if k != "notes"}, "employee_from_the_register": person(d(), r["employee_id"]),
                "course": courses.get(r["course_id"]),
                "notes_withheld": sum(1 for n in r.get("notes", []) if n.get("personal_details"))} for r in m["records"]]
        return {**base, "count": len(out), "records": out,
                "rules": list(d().get("pp_training_rules", {}).values()),
                "drafts_on_file": {"training_compliance_reviews": len(period_drafts(d(), BOOK, f"{period}|{emp or ''}"))},
                "added_by_the_company": {"rows": m["rows"], "summary": m["summary"], "tally": m["tally"],
                                         "records_taking_no_row": sorted(m["quiet"]), "proposal_the_rules_give": m["proposal"],
                                         "note": "The line manager books a course and the employee completes it. The HR "
                                                 "officer completes a record. The system names the records only."}}

    @reg(app, "get", "/training-compliance/reviews", "list_training_compliance_reviews",
         "List the training compliance checks saved for a month",
         "Read every training compliance check saved for one month (and one employee, when given), oldest first, each with "
         "its version number, who wrote it and when, its rows, its proposal and its summary. The month is given as in the "
         "read (empty reads the month after the company's month). With none saved the list is empty and a sentence says so.")
    def list_training_compliance_reviews(month: str | None = Query(None, description="The month; empty reads the month "
                                                                                       "after the company's month."),
                                         employee_id: str | None = Query(None, description="One employee, or empty.")):
        emp = employee_or_404(d(), employee_id)
        period, read = read_month(month, today(), "next")
        items = period_drafts(d(), BOOK, f"{period}|{emp or ''}")
        return {"count": len(items), "items": items, "month": period, "employee_id": emp, "month_read": read,
                "sentence": (f"{plural(len(items), 'check')} saved for {month_words(period)}, {scope_words(d(), emp)}." if items
                             else f"No check is saved for {month_words(period)}, {scope_words(d(), emp)}.")}

    @reg(app, "post", "/training-compliance/reviews", "save_training_compliance",
         "Save a month's training compliance check for the line managers (draft)",
         "Save the training compliance check of one month: the month (empty reads the month after the company's month), the "
         "employee_id when one employee was checked, the rows (record, what the records show, the rule, and a mark: "
         + ", ".join(TC_MARKS) + "), the proposal (" + "; ".join(TC_PROPOSALS) + ") and an optional summary. This is a "
         "draft: kept for the month with who wrote it, a time and a version number, earlier versions kept. It books no "
         "course and changes no record. Refused with 409, and nothing saved, for a month further ahead than the month after "
         "the company's month or a scope with no record; 422 when a mark or the proposal is not one of the words above or no "
         "row is sent; 404 for an employee the register does not hold.")
    def save_training_compliance(body: TC_DRAFT):  # type: ignore[valid-type]
        emp = employee_or_404(d(), body.employee_id)
        period, _ = read_month(body.month, today(), "next")
        said = stop_sentence(period, emp)
        if said:
            raise conflict(said)
        with st.lock:
            holder = d().setdefault(BOOK, {}).setdefault(f"{period}|{emp or ''}", {"month": period, "employee_id": emp})
        v = st.add_draft(holder, "drafts", {"month": period, "employee_id": emp, "rows": [r.model_dump() for r in body.rows],
                                            "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "month": period, "employee_id": emp, "draft": v,
                "message": f"Check version {v['version']} is saved for {month_words(period)}, {scope_words(d(), emp)}. No "
                           "course was booked and no record was changed."}


__all__ = ["register", "month_check", "TC_MARKS", "TC_PROPOSALS"]

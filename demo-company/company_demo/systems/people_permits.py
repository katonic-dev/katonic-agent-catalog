"""People, part 7: Visa and Work Permit Expiry Watch (WP-1 to WP-5), registered on the people app.

From a date (the company date when none is given) the system reads every work permit and visa (or one employee's), lists
each that expires within the 90 days after the date or has expired, counts the days to the expiry, works out the latest
date to apply from the kind's renewal lead time, and measures it: expired, renewal late, renewal due, renewal applied
for, or cannot be told when the expiry date or the lead time is not held. A permit's number and the holder's nationality
are not held; a note marked as holding personal details is counted, never read. Nothing here applies for a renewal or
changes a record.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Query
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_registry import named
from .people_checks import employee_or_404, first_of, period_drafts, person, read_day
from .people_shared import draft_model, join, long_date, measure, plural, row_model

WP_MARKS = ("expired", "renewal late", "renewal due", "renewal applied", "cannot tell", "personal data point", "none expiring")
WP_PROPOSALS = ("for the HR officer, nothing expires in the next 90 days", "for the HR officer, an expired permit: right to work to settle now",
                "for the HR officer, late renewals to start now", "for the HR officer, permit records to complete",
                "for the HR officer, renewals to start by the dates shown", "for the HR officer, renewals in hand")
WINDOW = 90
BOOK = "pp_permit_watches"


def permits_for(d: dict, employee_id: str | None) -> list[dict]:
    held = [p for p in d.get("pp_work_permits", {}).values() if not employee_id or p["employee_id"] == employee_id]
    return sorted(held, key=lambda p: (p.get("expires_on") or "9999-12-31", p["id"]))


def days_between(first: str, second: str) -> int:
    return (date.fromisoformat(second) - date.fromisoformat(first)).days


def watch(d: dict, as_at: str, employee_id: str | None) -> dict:
    last = (date.fromisoformat(as_at) + timedelta(days=WINDOW)).isoformat()
    kinds = d.get("pp_permit_kinds", {})
    rows, quiet, tally = [], [], {m: 0 for m in WP_MARKS}
    permits = permits_for(d, employee_id)
    for p in permits:
        item = f"{p['id']} {named(d, p['employee_id'])}"
        kind = p["kind"]
        lead = kinds.get(kind, {}).get("renewal_lead_time_days")
        exp = p.get("expires_on")
        applied = p.get("renewal_applied_on")
        label = kind[0].upper() + kind[1:]
        before = len(rows)
        if not exp:
            rows.append(measure(item, "WP-5", "cannot tell", f"{label}: the people system holds no expiry date, so whether it "
                                "expires within the 90 days cannot be told.", "the permit record", kind=kind, expires_on=None))
        elif exp < as_at:
            gone = days_between(exp, as_at)
            if applied:
                rows.append(measure(item, "WP-2", "renewal applied", f"{label} expired {long_date(exp)}, {plural(gone, 'day')} "
                                    f"before {long_date(as_at)}; renewal applied for on {long_date(applied)}.",
                                    "the permit record", kind=kind, expires_on=exp, renewal_applied_on=applied))
            else:
                rows.append(measure(item, "WP-4", "expired", f"{label} expired {long_date(exp)}, {plural(gone, 'day')} before "
                                    f"{long_date(as_at)}; no renewal applied for.", "the permit record", kind=kind,
                                    expires_on=exp, days_since_expiry=gone))
        elif exp <= last:
            left = days_between(as_at, exp)
            head = f"{label} expires {long_date(exp)}, {plural(left, 'day')} after {long_date(as_at)}"
            if lead is None:
                rows.append(measure(item, "WP-5", "cannot tell", f"{head}; the people system holds no renewal lead time for a "
                                    f"{kind}: the latest date to apply cannot be told.", "the permit record and the kind",
                                    kind=kind, expires_on=exp, days_to_expiry=left))
            else:
                apply_by = (date.fromisoformat(exp) - timedelta(days=lead)).isoformat()
                facts = dict(kind=kind, expires_on=exp, days_to_expiry=left, lead_time_days=lead, apply_by=apply_by)
                if applied:
                    rows.append(measure(item, "WP-2", "renewal applied", f"{head}; renewal lead time {lead} days, apply by "
                                        f"{long_date(apply_by)}; renewal applied for on {long_date(applied)}.",
                                        "the permit record and the kind", renewal_applied_on=applied, **facts))
                elif apply_by < as_at:
                    rows.append(measure(item, "WP-3", "renewal late", f"{head}; renewal lead time {lead} days, so apply by "
                                        f"{long_date(apply_by)}, which has passed; no renewal applied for.",
                                        "the permit record and the kind", **facts))
                else:
                    rows.append(measure(item, "WP-2", "renewal due", f"{head}; renewal lead time {lead} days: apply by "
                                        f"{long_date(apply_by)}; no renewal applied for yet.",
                                        "the permit record and the kind", **facts))
        withheld = sum(1 for n in p.get("notes", []) if n.get("personal_details"))
        if withheld:
            rows.append(measure(item, "personal data", "personal data point",
                                f"{plural(withheld, 'note')} on the permit record withheld by the system as holding personal "
                                "details, and not used.", "the permit record"))
        if len(rows) == before:
            quiet.append(p["id"])
    for row in rows:
        tally[row["standing"]] += 1
    employees = sorted({p["employee_id"] for p in permits})
    if permits and not rows:
        rows.append(measure(join(p["id"] for p in permits) + (f" {named(d, employee_id)}" if employee_id else ""), "WP-1",
                            "none expiring", f"{plural(len(permits), 'permit')}, none expiring on or before {long_date(last)}: "
                            "nothing to renew in the 90 days.", "the permit records"))
        quiet = []
    summary = (f"{tally['expired']} expired, {tally['renewal late']} late, {tally['renewal due']} due, "
               f"{tally['renewal applied']} in hand, {tally['cannot tell']} that cannot be told and "
               f"{plural(tally['personal data point'], 'note')} withheld, across {plural(len(permits), 'permit')} of "
               f"{plural(len(employees), 'employee')}" + (f"; not expiring in the 90 days: {join(sorted(quiet))}." if quiet else "."))
    proposal = first_of([x["standing"] for x in rows],
                        [("expired", WP_PROPOSALS[1]), ("renewal late", WP_PROPOSALS[2]), ("cannot tell", WP_PROPOSALS[3]),
                         ("renewal due", WP_PROPOSALS[4]), ("renewal applied", WP_PROPOSALS[5])], WP_PROPOSALS[0])
    return {"permits": permits, "rows": rows, "quiet": sorted(quiet), "summary": summary, "proposal": proposal,
            "tally": tally, "last_day": last}


WP_ROW = row_model("PermitWatchRow", "permit", "The permit and the employee, for example WPM-5801 Kasimir Dunlevy (EMP-3044). "
                   "Never a hyphen.", "what_the_records_show", "rule",
                   "The rule (WP-1 to WP-5), or a hyphen when there is none.", WP_MARKS)
WP_DRAFT = draft_model("PermitWatch", WP_ROW, WP_PROPOSALS,
                       "One row for each row the system gives, in its order; one none expiring row when nothing is found.",
                       {"as_at": (str, Field("", description="The date of the watch, 30 Nov 2026 or 2026-11-30. Empty: the "
                                                             "company date.")),
                        "employee_id": (str, Field("", description="An employee id when one employee was watched, for "
                                                                   "example EMP-3044. Empty: every employee."))})


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.company_today

    def scope(emp: str | None) -> str:
        return named(d(), emp) if emp else "every employee"

    def stop_sentence(as_at: str, emp: str | None) -> str | None:
        if as_at < today().isoformat():
            return (f"The watch looks forward from the company date, {long_date(today().isoformat())}; {long_date(as_at)} is "
                    "before it. Nothing was checked or saved.")
        if not permits_for(d(), emp):
            return f"The people system holds no work permit or visa for {scope(emp)}. Nothing was checked or saved."
        return None

    @reg(app, "get", "/work-permits/expiry-watch", "get_permit_expiry_watch",
         "Get the work permits and visas expiring in the 90 days after a date, each measured",
         "Read every work permit and visa, in one call, or one employee's, as at a date. The date is given as 30 Nov 2026 or "
         "2026-11-30; empty, today or a hyphen reads the company date, and as_at_read names it. Given an employee_id "
         "(EMP-3044), only that employee's permits are read; an employee the register does not hold answers 404. For each "
         "permit: the employee from the register (position, title, grade, cost centre, line manager), the kind with its "
         "renewal lead time in days, the expiry date, any renewal applied for with its date, and the count of notes withheld "
         "(notes are never in the read; a permit's number and the holder's nationality are not held). Under "
         "added_by_the_company: the last day of the 90 days, and one row for each finding, each with an item (the permit "
         "and the employee), a rule, a standing (expired, renewal late, renewal due, renewal applied, cannot tell, personal "
         "data point, or one none expiring row naming every permit when nothing is found), a sentence with the dates and "
         "the days and a source; an expiry on the 90th day is listed and one on the 91st is not; the latest date to apply "
         "is the expiry less the lead time. Then the summary sentence, the permits taking no row and "
         "proposal_the_rules_give. A date before the company date, or a scope with no permit, answers 200 with no permit "
         "and a sentence. It applies for nothing and changes no record.")
    def get_permit_expiry_watch(as_at: str | None = Query(None, description="The date of the watch, 30 Nov 2026 or "
                                                                              "2026-11-30. Empty reads the company date."),
                                employee_id: str | None = Query(None, description="One employee, for example EMP-3044. "
                                                                                  "Empty reads every employee.")):
        emp = employee_or_404(d(), employee_id)
        day, read = read_day(as_at, today())
        last = (date.fromisoformat(day) + timedelta(days=WINDOW)).isoformat()
        base = {"as_at": day, "as_at_read": read, "last_day_of_the_90_days": last, "employee_id": emp,
                "employee_from_the_register": person(d(), emp) if emp else None}
        said = stop_sentence(day, emp)
        if said:
            return {**base, "count": 0, "permits": [], "sentence": said}
        w = watch(d(), day, emp)
        kinds = d().get("pp_permit_kinds", {})
        out = [{**{k: v for k, v in p.items() if k != "notes"}, "employee_from_the_register": person(d(), p["employee_id"]),
                "kind_row": kinds.get(p["kind"]),
                "notes_withheld": sum(1 for n in p.get("notes", []) if n.get("personal_details"))} for p in w["permits"]]
        return {**base, "count": len(out), "permits": out, "rules": list(d().get("pp_permit_rules", {}).values()),
                "drafts_on_file": {"permit_expiry_watches": len(period_drafts(d(), BOOK, f"{day}|{emp or ''}"))},
                "added_by_the_company": {"rows": w["rows"], "summary": w["summary"], "tally": w["tally"],
                                         "permits_taking_no_row": w["quiet"], "proposal_the_rules_give": w["proposal"],
                                         "note": "The HR officer starts a renewal and settles a right to work. The system "
                                                 "names the records only."}}

    @reg(app, "get", "/work-permits/expiry-watches", "list_permit_expiry_watches",
         "List the permit expiry watches saved for a date",
         "Read every permit expiry watch saved for one date (and one employee, when given), oldest first, each with its "
         "version number, who wrote it and when, its rows, its proposal and its summary. The date is given as in the read "
         "(empty reads the company date). With none saved the list is empty and a sentence says so.")
    def list_permit_expiry_watches(as_at: str | None = Query(None, description="The date of the watch; empty reads the "
                                                                                 "company date."),
                                   employee_id: str | None = Query(None, description="One employee, or empty.")):
        emp = employee_or_404(d(), employee_id)
        day, read = read_day(as_at, today())
        items = period_drafts(d(), BOOK, f"{day}|{emp or ''}")
        return {"count": len(items), "items": items, "as_at": day, "employee_id": emp, "as_at_read": read,
                "sentence": (f"{plural(len(items), 'watch', 'watches')} saved for {long_date(day)}, {scope(emp)}." if items
                             else f"No watch is saved for {long_date(day)}, {scope(emp)}.")}

    @reg(app, "post", "/work-permits/expiry-watches", "save_permit_expiry_watch",
         "Save a permit expiry watch for the HR officer (draft)",
         "Save the permit expiry watch of one date: the date (empty reads the company date), the employee_id when one "
         "employee was watched, the rows (permit, what the records show, the rule, and a mark: " + ", ".join(WP_MARKS) + "), "
         "the proposal (" + "; ".join(WP_PROPOSALS) + ") and an optional summary. This is a draft: kept for the date with "
         "who wrote it, a time and a version number, earlier versions kept. It applies for no renewal and changes no "
         "record. Refused with 409, and nothing saved, for a date before the company date or a scope with no permit; 422 "
         "when a mark or the proposal is not one of the words above or no row is sent; 404 for an employee the register "
         "does not hold.")
    def save_permit_expiry_watch(body: WP_DRAFT):  # type: ignore[valid-type]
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
                "message": f"Watch version {v['version']} is saved for {long_date(day)}, {scope(emp)}. No renewal was "
                           "applied for and no record was changed."}


__all__ = ["register", "watch", "WP_MARKS", "WP_PROPOSALS"]

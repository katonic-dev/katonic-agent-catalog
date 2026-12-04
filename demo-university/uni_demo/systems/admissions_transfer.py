"""Admissions, the transfer credit part: the credit rules TCE-1 to TCE-6, the articulation table and the transfer credit
requests. One read measures every incoming course of a request against the table and the rules, and the credit proposed
against the limit. Nothing here awards credit or changes an application: the registrar decides.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import course_of, programme_of
from ..seed_transfer import CREDIT_LIMIT, RECENT_YEARS
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed match", "not met", "not in the table", "cannot tell", "rules silent", "within the limit",
         "over the limit")
PROPOSALS = ("for the registrar, the rules do not cover a course",
             "for the registrar, a course to complete before it is judged",
             "for the registrar, credit over the limit",
             "for the registrar, matches proposed with courses left unmatched",
             "for the registrar, every course has a proposed match")
DRAFTS = {"evaluation_drafts": "transfer_credit_evaluations"}


def _years_before(day: str, years: int) -> str:
    d = date.fromisoformat(day)
    try:
        return d.replace(year=d.year - years).isoformat()
    except ValueError:
        return d.replace(year=d.year - years, day=28).isoformat()


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def req_or_404(ident: str) -> dict:
        r = d().get("ad_transfer_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("transfer credit request", ident.strip().upper(),
                            "The admissions system holds no transfer credit request with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def entry_for(r, code):
        for a in d().get("ad_articulation", {}).values():
            if a["institution_id"] == r["institution_id"] and a["code"] == code:
                return a
        return None

    def course_row(r, c):
        inst = d()["ad_institutions"][r["institution_id"]]["name"]
        grade = "no grade" if c["grade"] is None else f"grade {c['grade']}"
        credits = "no credits" if c["credits"] is None else plural(c["credits"], "credit")
        said = f"{c['code']} {c['title']} from {inst}, {credits}, {grade}, completed on {long_date(c['completed_on'])}"
        a = entry_for(r, c["code"])
        if a is None:
            return measure(c["code"], c["title"], "not in the table", f"{said}. The articulation table lists no course "
                           f"{c['code']} for {inst}, so it is left unmatched under TCE-1.", r["id"], credits=0)
        mod = course_of(d(), a["module_id"]) or {}
        to = (f"the articulation table ({a['id']}) pairs it with {mod.get('id')} {mod.get('title')}, "
              f"{plural(mod.get('credits', 0), 'credit')}, minimum grade {a['minimum_grade']}")
        if c["grade"] is None or c["credits"] is None:
            return measure(c["code"], c["title"], "cannot tell", f"{said}; {to}. The transcript gives "
                           f"{'no grade' if c['grade'] is None else 'no credits'}, so under TCE-6 the course cannot be "
                           "judged.", a["id"], credits=0)
        if isinstance(c["grade"], str):
            return measure(c["code"], c["title"], "rules silent", f"{said}; {to}. The course is graded {c['grade']} and "
                           "not out of 100. The table sets a minimum mark and says nothing of a pass or fail grade, so "
                           "TCE-2 holds nothing for the case.", a["id"], credits=0)
        faults = []
        if c["grade"] < a["minimum_grade"]:
            faults.append(f"the grade {c['grade']} is below the minimum of {a['minimum_grade']} (TCE-2)")
        if c["credits"] < mod.get("credits", 0):
            faults.append(f"{plural(c['credits'], 'credit')} are fewer than the module's {mod.get('credits')} (TCE-3)")
        if c["completed_on"] < _years_before(r["received_on"], RECENT_YEARS):
            faults.append(f"it was completed more than {RECENT_YEARS} years before the request (TCE-4)")
        if faults:
            return measure(c["code"], c["title"], "not met", f"{said}; {to}. Not proposed: "
                           f"{'; '.join(faults)}.", a["id"], credits=0)
        on = " exactly on the minimum" if c["grade"] == a["minimum_grade"] else ""
        return measure(c["code"], c["title"], "proposed match", f"{said}; {to}. The grade{on}, the credits and the date "
                       f"meet TCE-1 to TCE-4, so {mod.get('id')} is proposed for {plural(mod.get('credits', 0), 'credit')}.",
                       a["id"], credits=mod.get("credits", 0))

    def limit_row(r, rows):
        total = sum(m["facts"]["credits"] for m in rows)
        n = sum(1 for m in rows if m["standing"] == "proposed match")
        said = f"The courses proposed for {r['id']} come to {plural(total, 'credit')} from {plural(n, 'course')}"
        title = d()["ad_transfer_rules"]["TCE-5"]["title"]
        if total > CREDIT_LIMIT:
            return measure("TCE-5", title, "over the limit", f"{said}, {total - CREDIT_LIMIT} more than the limit of "
                           f"{CREDIT_LIMIT} credits for one request.", r["id"], credits=total)
        on = ", exactly the limit," if total == CREDIT_LIMIT else ","
        return measure("TCE-5", title, "within the limit", f"{said}{on} within the limit of {CREDIT_LIMIT} credits for "
                       "one request.", r["id"], credits=total)

    def whole(r: dict) -> dict:
        prog = programme_of(d(), r["programme_id"]) or {}
        rows = [course_row(r, c) for c in r["courses"]]
        measures = rows + [limit_row(r, rows)]
        facts = [("applicant", r["applicant_name"]), ("programme", f"{prog.get('id')} {prog.get('name')}"),
                 ("from", d()["ad_institutions"][r["institution_id"]]["name"]),
                 ("received", long_date(r["received_on"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system awards no credit and changes no application: the registrar decides.")}

    @reg(app, "get", "/transfer-credit/rules", "get_transfer_credit_rules",
         "Get the credit rules and the articulation table",
         "Read the credit rules TCE-1 to TCE-6, each with its id, title and words, the institutions, and the articulation "
         "table: each entry with its id, the institution, the external course code and title, the module it is paired "
         "with and the minimum grade. It judges no request.")
    def get_transfer_credit_rules():
        return listing(list(d().get("ad_transfer_rules", {}).values()),
                       institutions=list(d().get("ad_institutions", {}).values()),
                       articulation=list(d().get("ad_articulation", {}).values()),
                       sentence="The credit rules are TCE-1 to TCE-6.")

    tcr_p = Path(..., description="The transfer credit request's id, for example TCR-6201.")

    @reg(app, "get", "/transfer-credit/requests/{request_id}/review", "get_transfer_credit_review",
         "Get one transfer credit request with every course measured",
         "Read one transfer credit request whole, in one call. First the request as held: the applicant, the programme, "
         "the institution, the day it was received and each course of the incoming transcript with its code, title, "
         "credits, grade and the day it was completed. Then, under added_by_the_university: the day of the review; the "
         "facts the reply opens with (applicant, programme, from, received, status); and measures, one for each course "
         "in the transcript's order and a last one for TCE-5, each with a standing in the words of the marks (proposed "
         "match, not met, not in the table, cannot tell, rules silent, within the limit, over the limit), a sentence "
         "with the module, the grade and the credits, and a source. A grade exactly on the minimum meets it, and exactly "
         "120 credits is within the limit. The read changes nothing. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_transfer_credit_review(request_id: str = tcr_p):
        return whole(req_or_404(request_id))

    draft_operations(app, st, path="/transfer-credit/requests/{request_id}/evaluations", id_name="request_id",
                     id_example="TCR-6201", record_or_404=req_or_404, field="evaluation_drafts",
                     label="transfer_credit_evaluations", what="transfer credit evaluation",
                     list_op="list_transfer_credit_evaluations", save_op="save_transfer_credit_evaluation",
                     for_whom="registrar", marks=MARKS, proposals=PROPOSALS,
                     item_words="an incoming course or a credit rule", model_name="TransferCreditEvaluation",
                     unchanged="The request is unchanged; no credit is awarded and no application is changed.")

"""Records, the graduation part: the graduation requirements GRQ-1 to GRQ-4, each programme's requirements and the
graduation applications. One read measures every requirement for one application. Nothing here clears a student to
graduate or confers an award: the awards officer decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import programme_of, student_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("met", "unmet", "in progress", "cannot tell", "rules silent")
PROPOSALS = ("for the awards officer, the requirements do not cover it",
             "for the awards officer, a record to confirm",
             "for the awards officer, requirements unmet",
             "for the awards officer, requirements still in progress",
             "for the awards officer, every requirement is met")
DRAFTS = {"audit_drafts": "graduation_requirement_audits"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def gra_or_404(ident: str) -> dict:
        g = d().get("rc_graduation_applications", {}).get(ident.strip().upper())
        if g is None:
            raise not_found("graduation application", ident.strip().upper(),
                            "The records system holds no graduation application with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return g

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["rc_graduation_rules"][rid]["title"], standing, sentence, source, **facts)

    def credit_rule(rid, g, need, rows, what):
        passed = sum(r["passed"] for r in rows)
        going = sum(r["in_progress"] for r in rows)
        prov = sum(r["provisional"] for r in rows)
        said = (f"{g['student_id']} has passed {plural(passed, 'credit')} {what}"
                + (f", with {plural(prov, 'credit')} provisional" if prov else "")
                + (f" and {plural(going, 'credit')} in progress" if going else "")
                + f", against the {plural(need, 'credit')} the programme requires")
        if passed >= need:
            return m(rid, "met", f"{said}.", g["id"], passed=passed)
        if passed + prov >= need:
            return m(rid, "cannot tell", f"{said}. The total turns on provisional credits, so it cannot be told until an "
                                         "exam board confirms them.", g["id"], passed=passed)
        if passed + prov + going >= need:
            return m(rid, "in progress", f"{said}. The requirement is met only if the credits in progress are passed.",
                     g["id"], passed=passed)
        return m(rid, "unmet", f"{said}, {plural(need - passed - prov - going, 'credit')} short.", g["id"], passed=passed)

    def grq2(g, req):
        failed, going, silent, untaken = [], [], [], []
        for r in req["required_modules"]:
            got = g["required_modules"].get(r["module_id"], "not taken")
            name = f"{r['module_id']} {r['title']}"
            if got == "passed":
                continue
            if not r["offered"]:
                silent.append(name)
            elif got == "in progress":
                going.append(name)
            elif got == "failed":
                failed.append(name)
            else:
                untaken.append(name)
        names = join(f"{r['module_id']} {r['title']}" for r in req["required_modules"])
        if silent:
            return m("GRQ-2", "rules silent", f"The programme requires {names}. {join(silent)} is no longer offered and "
                                              f"{g['student_id']} has not taken it; the requirements name no substitute, "
                                              "so they hold nothing for the case.", g["id"])
        if failed or untaken:
            parts = ([f"{join(failed)} not passed"] if failed else []) + ([f"{join(untaken)} not taken"] if untaken else [])
            return m("GRQ-2", "unmet", f"The programme requires {names}; {g['student_id']} has {join(parts)}.", g["id"])
        if going:
            return m("GRQ-2", "in progress", f"The programme requires {names}; {join(going)} is in progress.", g["id"])
        return m("GRQ-2", "met", f"{g['student_id']} has passed every module the programme requires: {names}.", g["id"])

    def grq4(g):
        if not g["holds"]:
            return m("GRQ-4", "met", f"The record of {g['student_id']} carries no hold.", g["student_id"])
        return m("GRQ-4", "unmet", f"The record of {g['student_id']} carries "
                                   f"{join(h['id'] + ', placed by ' + h['placed_by'] + ': ' + h['reason'] for h in g['holds'])}.",
                 ", ".join(h["id"] for h in g["holds"]))

    def whole(g: dict) -> dict:
        stu = student_of(d(), g["student_id"]) or {}
        prog = programme_of(d(), g["programme_id"]) or {}
        req = d()["rc_programme_requirements"]["requirements of " + g["programme_id"]]
        final = [r for r in g["credits"] if r["year"] == req["final_year"]]
        measures = [credit_rule("GRQ-1", g, req["total_credits"], g["credits"], "in all"), grq2(g, req),
                    credit_rule("GRQ-3", g, req["final_year_credits"], final, f"in year {req['final_year']}"), grq4(g)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("programme", f"{prog.get('id')} {prog.get('name')}"),
                 ("applied", long_date(g["applied_on"])), ("status:", g["status"])]
        return {**received_only(g, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system clears no student to graduate and confers no award: the awards officer decides.")}

    @reg(app, "get", "/graduation/rules", "get_graduation_requirements",
         "Get the graduation requirements and each programme's figures",
         "Read the graduation requirements GRQ-1 to GRQ-4, each with its id, title and words, and each programme's "
         "requirements: the total credits, the credits in the final year and the required modules, with whether each is "
         "still offered. It judges no application.")
    def get_graduation_requirements():
        return listing(list(d().get("rc_graduation_rules", {}).values()),
                       programmes=list(d().get("rc_programme_requirements", {}).values()),
                       sentence="The graduation requirements are GRQ-1 to GRQ-4.")

    gra_p = Path(..., description="The graduation application's id, for example GRA-6301.")

    @reg(app, "get", "/graduation/applications/{application_id}/review", "get_graduation_audit",
         "Get one graduation application with every requirement measured",
         "Read one graduation application whole, in one call, with each of GRQ-1 to GRQ-4 measured. First the "
         "application as held: the student, the programme, the day it was made, the credits by year of study (passed, in "
         "progress and provisional), the state of each required module and any hold. Then, under added_by_the_university: "
         "the day of the review; the facts the reply opens with (student, programme, applied, status); and measures, one "
         "for each requirement with a standing in the words of the marks (met, unmet, in progress, cannot tell, rules "
         "silent), a sentence with every count, and a source. Credits exactly on the total meet it. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_graduation_audit(application_id: str = gra_p):
        return whole(gra_or_404(application_id))

    draft_operations(app, st, path="/graduation/applications/{application_id}/audits", id_name="application_id",
                     id_example="GRA-6301", record_or_404=gra_or_404, field="audit_drafts",
                     label="graduation_requirement_audits", what="graduation requirements audit",
                     list_op="list_graduation_audits", save_op="save_graduation_audit",
                     for_whom="awards officer", marks=MARKS, proposals=PROPOSALS, item_words="a graduation requirement",
                     model_name="GraduationAudit",
                     unchanged="The application is unchanged; no student is cleared to graduate and no award is conferred.")

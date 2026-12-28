"""Admissions: the entry requirements ER-1 to ER-7 with each programme's figures and the table of qualifications, the
applications for the next intake, and (in admissions_awards) the scholarship awards and their applications.

For an application the system measures each requirement: the qualification against the table, converted to points out
of 100; the required subject; the English language test where the qualification was not taken in Meridia; the documents;
the age on the start date; the closing date; and the portfolio. Nothing here makes an offer or rejects an application.
Two changes record what a named member of staff decides: a conditional offer confirmed or withdrawn (admissions_offers)
and transfer credit awarded (admissions_transfer).
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date, long_time, one_place, whole_years_on
from ..seed_records import programme_of
from .decisions import decision_rules_read
from .shared import draft_operations, join, measure, received_only, worked

KEY = "admissions"
TITLE = "Admissions"
LINE = ("Applications with the entry requirements ER-1 to ER-7 and the table of qualifications; scholarship awards with "
        "their criteria and the scholarship applications.")

CHECK_DRAFTS = {"check_drafts": "application_checks"}
CHECK_MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
CHECK_PROPOSALS = ("for the admissions officer, the rules do not cover it", "for the admissions tutor, a requirement not met",
                   "for the admissions officer, ask the applicant for what is missing",
                   "for the admissions tutor, every requirement met")

# The parts of the admissions system after applications, each a module with install(app, ctx).
from . import (admissions_awards, admissions_enquiries, admissions_offers, admissions_transcripts,  # noqa: E402
               admissions_transfer)

PARTS: list = [admissions_awards, admissions_transfer, admissions_offers, admissions_enquiries, admissions_transcripts]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The admissions system of the simulated university. It holds the entry requirements ER-1 to ER-7, each "
        "programme's minimum overall result, required subject and portfolio, the table of qualifications with the most "
        "points each gives, the dates of the next intake, and the applications received with their results, documents "
        "and dates. For an application one read measures every requirement, under added_by_the_university. Beside the "
        "applications it holds the scholarship awards with their criteria SC-1 to SC-7 and the scholarship applications. "
        "The saves are drafts for a named member of staff: nothing here makes an offer, rejects an application or awards "
        "a scholarship. Two operations are changes, made in the name of a member of staff and kept to the decision rules "
        "ADR-1 to ADR-5: a conditional offer is confirmed or withdrawn, and transfer credit is awarded."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.university_today.isoformat()

    def app_or_404(application_id: str) -> dict:
        a = d().get("ad_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("application", application_id.strip().upper(), "The admissions system holds no application "
                                                                           "with that id. Nothing else was looked up and "
                                                                           "nothing was saved.")
        return a

    def title(rid: str) -> str:
        return d().get("ad_entry_requirements", {}).get(rid, {}).get("title", rid)

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, title(rid), standing, sentence, source, **facts)

    # ------------------------------------------------------------ the measures
    def er1(a, entry):
        table = d().get("ad_qualifications", {}).get(a["qualification"])
        if table is None:
            return m("ER-1", "rules silent", f"{a['id']} gives the qualification {a['qualification']}, taken in "
                                             f"{a['qualification_country']}, with an overall result of {a['overall_result']}. "
                                             "The table of qualifications does not list it, so the requirements hold "
                                             "nothing for it and no points are worked out.", a["id"],
                     qualification=a["qualification"])
        points = one_place(a["overall_result"] * 100 / table["most_points"])
        least = entry["minimum_overall"]
        on = " exactly on the minimum, which meets it" if points == least else ""
        standing = "met" if points >= least else "not met"
        return m("ER-1", standing, f"{a['id']} gives the {a['qualification']} with an overall result of "
                                   f"{a['overall_result']} out of {table['most_points']}: {points} points out of 100, "
                                   f"against the minimum of {least} for {a['programme_id']}{on}.", a["id"],
                 points=points, minimum=least)

    def er2(a, entry):
        subject = entry["required_subject"]
        if not subject:
            return m("ER-2", "does not apply", f"{a['programme_id']} names no required subject, so the requirement does "
                                               "not apply.", a["programme_id"])
        result = (a.get("subject_results") or {}).get(subject)
        if result is None:
            return m("ER-2", "missing", f"{a['programme_id']} requires {subject} at {entry['minimum_subject']} or above. "
                                        f"{a['id']} gives no result in {subject}.", a["id"])
        least = entry["minimum_subject"]
        if result == least:
            return m("ER-2", "met", f"{a['id']} gives {subject} at {result}, exactly on the minimum of {least} for "
                                    f"{a['programme_id']}, which meets it.", a["id"], result=result, minimum=least)
        if result > least:
            return m("ER-2", "met", f"{a['id']} gives {subject} at {result}, above the minimum of {least} for "
                                    f"{a['programme_id']}.", a["id"], result=result, minimum=least)
        return m("ER-2", "not met", f"{a['id']} gives {subject} at {result}, below the minimum of {least} for "
                                    f"{a['programme_id']}: {least - result} points short.", a["id"], result=result,
                 minimum=least)

    def er3(a, prog):
        table = d().get("ad_qualifications", {}).get(a["qualification"]) or {}
        if a["qualification_country"] == "Meridia" and table.get("taken_in_meridia"):
            return m("ER-3", "met", f"The qualification of {a['id']} was taken in Meridia, which exempts the applicant from "
                                    "an English language test.", a["id"], exempt=True)
        least = 6.5 if prog.get("level", "").startswith("postgraduate") else 6.0
        score = a.get("english_test_score")
        if score is None:
            return m("ER-3", "missing", f"The qualification of {a['id']} was taken in {a['qualification_country']}, so an "
                                        f"English language test certificate with an overall score of {least} or above is "
                                        "needed. None is attached.", a["id"], minimum=least)
        if score >= least:
            on = ", exactly on the minimum, which meets it" if score == least else ""
            return m("ER-3", "met", f"{a['id']} carries an English language test certificate with an overall score of "
                                    f"{score}, against the minimum of {least}{on}.", a["id"], score=score, minimum=least)
        return m("ER-3", "not met", f"{a['id']} carries an English language test certificate with an overall score of "
                                    f"{score}, below the minimum of {least}.", a["id"], score=score, minimum=least)

    def er4(a):
        held = [x for x in ("an academic transcript", "a personal statement", "a reference") if x in a["documents_attached"]]
        lacking = [x for x in ("an academic transcript", "a personal statement", "a reference") if x not in held]
        if lacking:
            return m("ER-4", "missing", f"{len(lacking)} of the 3 documents missing from {a['id']}: {join(lacking)}. "
                                        f"Held: {join(held)}.", a["id"], missing=lacking)
        return m("ER-4", "met", f"{a['id']} carries all 3 documents: {join(held)}.", a["id"])

    def er5(a):
        start = d()["ad_intake"]["start_date"]
        age = whole_years_on(a["date_of_birth"], start)
        birthday = a["date_of_birth"][5:] == start[5:]
        on = (": the birthday falls on that date, which gives the new age, exactly on the limit, and meets it"
              if birthday and age == 17 else "")
        standing = "met" if age >= 17 else "not met"
        return m("ER-5", standing, f"The applicant of {a['id']} is {age} in whole years on the start date, "
                                   f"{long_date(start)}, against 17 or over{on}.", a["id"], age=age)

    def er6(a, entry):
        intake = d()["ad_intake"]
        closing = intake["early_closing_date"] if entry["portfolio"] else intake["closing_date"]
        which = "early closing date" if entry["portfolio"] else "main closing date"
        got = a["received_at"][:10]
        if got < closing:
            return m("ER-6", "met", f"{a['id']} was received on {long_date(got)}, before the {which} of "
                                    f"{long_date(closing)}.", a["id"])
        if got == closing:
            return m("ER-6", "met", f"{a['id']} was received on {long_date(got)}, the {which} itself, which is in time.",
                     a["id"])
        late = days_between(closing, got)
        return m("ER-6", "not met", f"{a['id']} was received on {long_date(got)}, {late} days after the {which} of "
                                    f"{long_date(closing)}.", a["id"], days_late=late)

    def er7(a, entry):
        if not entry["portfolio"]:
            return m("ER-7", "does not apply", f"{a['programme_id']} asks for no portfolio, so the requirement does not "
                                               "apply.", a["programme_id"])
        if a.get("portfolio_received"):
            return m("ER-7", "met", f"{a['programme_id']} asks for a portfolio, and the portfolio of {a['id']} is "
                                    "received.", a["id"])
        return m("ER-7", "missing", f"{a['programme_id']} asks for a portfolio, and none is received for {a['id']}.", a["id"])

    def whole(a: dict) -> dict:
        prog = programme_of(d(), a["programme_id"]) or {}
        entry = d().get("ad_programme_entry", {}).get("entry of " + a["programme_id"])
        measures = [er1(a, entry), er2(a, entry), er3(a, prog), er4(a), er5(a), er6(a, entry), er7(a, entry)]
        facts = [("applicant", a["applicant_name"]), ("programme", f"{a['programme_id']} {prog.get('name')}"),
                 ("qualification", f"{a['qualification']}, taken in {a['qualification_country']}"),
                 ("received", long_date(a["received_at"])), ("status:", a["status"])]
        return {**received_only(a, CHECK_DRAFTS), "added_by_the_university": worked(
            long_date(today()), facts, measures, received_written_out=long_time(a["received_at"]),
            programme_entry=entry, intake={k: long_date(v) for k, v in d()["ad_intake"].items()},
            decision_note="This read makes no offer and rejects nothing: the admissions tutor decides.")}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/entry-requirements", "get_entry_requirements", "Get the entry requirements and the table of qualifications",
         "Read the entry requirements ER-1 to ER-7, each with its id, title and words; each programme's minimum overall "
         "result in points out of 100, its required subject with the minimum subject result, and whether it asks for a "
         "portfolio; the table of qualifications with the most points each gives and whether it is taken in Meridia; and the "
         "dates of the next intake. It judges no application: the check read of an application does that.")
    def get_entry_requirements():
        return listing(list(d().get("ad_entry_requirements", {}).values()),
                       programme_entry=list(d().get("ad_programme_entry", {}).values()),
                       qualifications=list(d().get("ad_qualifications", {}).values()),
                       intake=d().get("ad_intake", {}),
                       sentence="The entry requirements are ER-1 to ER-7.")

    app_p = Path(..., description="The application's id, for example APP-5101.")

    @reg(app, "get", "/applications/{application_id}", "get_application", "Get one application as received",
         "Read one application as the applicant sent it: id, applicant_name, date_of_birth, programme_id, qualification, "
         "qualification_country, overall_result on the qualification's own scale, subject_results, english_test_score "
         "(empty when no certificate is attached), documents_attached, portfolio_received, received_at and status. Nothing "
         "is worked out here: the check read measures each requirement. Saved checks are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_application(application_id: str = app_p):
        return received_only(app_or_404(application_id), CHECK_DRAFTS)

    @reg(app, "get", "/applications/{application_id}/check", "get_application_check",
         "Get one application with every entry requirement measured",
         "Read one application whole, in one call, with each of ER-1 to ER-7 measured. First the application as received. "
         "Then, under added_by_the_university: the day of the review; the facts the reply opens with (applicant, programme, "
         "qualification, received, status); the programme's entry figures; the dates of the intake; and measures, one for "
         "each requirement with a standing in the words of the marks (met, not met, missing, rules silent, does not apply), a "
         "sentence, a source and the facts it turns on: the overall result converted to points out of 100 by the table, the "
         "subject result, the English language test, the documents held and missing, the age in whole years on the start "
         "date (a birthday on that date gives the new age), the received date against the programme's closing date (the "
         "closing date itself is in time) and the portfolio. A result exactly on a minimum meets it. standings_sentence lists "
         "the requirements by standing. The read makes no offer and rejects nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_application_check(application_id: str = app_p):
        return whole(app_or_404(application_id))

    draft_operations(app, st, path="/applications/{application_id}/checks", id_name="application_id",
                     id_example="APP-5101", record_or_404=app_or_404, field="check_drafts", label="application_checks",
                     what="application check", list_op="list_application_checks", save_op="save_application_check",
                     for_whom="admissions tutor", marks=CHECK_MARKS, proposals=CHECK_PROPOSALS,
                     item_words="an entry requirement", model_name="ApplicationCheck",
                     unchanged="The application and its status are unchanged; no offer is made and nothing is rejected.")

    decision_rules_read(app, st, path="/decisions/rules", op="get_admissions_decision_rules",
                        rule_set="ad_decision_rules", of_what="admissions")

    for part in PARTS:
        part.install(app, ctx)
    return app

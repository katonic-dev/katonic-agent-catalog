"""Admissions, the scholarships part: the awards AWD-61 to AWD-63, the criteria SC-1 to SC-7 and the scholarship
applications. One read measures every criterion for one application. Nothing here awards or refuses a scholarship.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, usd
from ..seed_records import programme_of, student_of
from .shared import draft_operations, join, measure, received_only, worked

DRAFTS = {"assessment_drafts": "scholarship_assessments"}
MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
PROPOSALS = ("for the scholarships officer, the rules do not cover it", "for the scholarships panel, a criterion not met",
             "for the scholarships officer, ask the student for what is missing",
             "for the scholarships panel, every criterion met")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def sca_or_404(ident: str) -> dict:
        a = d().get("ad_scholarship_applications", {}).get(ident.strip().upper())
        if a is None:
            raise not_found("scholarship application", ident.strip().upper(),
                            "The admissions system holds no scholarship application with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return a

    def m(cid, standing, sentence, source, **facts):
        return measure(cid, d()["ad_scholarship_criteria"][cid]["title"], standing, sentence, source, **facts)

    def sc1(a, award, prog):
        level = "postgraduate" if prog.get("level", "").startswith("postgraduate") else "undergraduate"
        ok = level == award["level"]
        return m("SC-1", "met" if ok else "not met",
                 f"{a['student_id']} studies on {prog.get('id')} {prog.get('name')}, an {level} programme; "
                 f"{award['id']} is for {award['level']} students.", a["student_id"], level=level)

    def sc2(a, stu):
        if stu["mode"] == "full-time":
            return m("SC-2", "met", f"{a['student_id']} studies full-time, as {a['award_id']} asks.", a["student_id"])
        return m("SC-2", "rules silent", f"{a['student_id']} studies {stu['mode']}. {a['award_id']} is for students "
                                         "studying full-time, and the criteria say nothing of a student who studies "
                                         "part-time, so they hold nothing for the case.", a["student_id"], mode=stu["mode"])

    def sc3(a, award, stu):
        if not award["fee_status"]:
            return m("SC-3", "does not apply", f"{award['id']} names no fee status, so the criterion does not apply.",
                     award["id"])
        ok = stu["fee_status"] == award["fee_status"]
        return m("SC-3", "met" if ok else "not met",
                 f"The register gives {a['student_id']} the {stu['fee_status']} fee status; {award['id']} is for the "
                 f"{award['fee_status']} fee status.", a["student_id"], fee_status=stu["fee_status"])

    def sc4(a, award):
        mark, least = a["average_mark_last_year"], award["minimum_average"]
        if mark is None:
            return m("SC-4", "missing", f"{a['id']} gives no average mark for the last completed year.", a["id"])
        if mark == least:
            return m("SC-4", "met", f"{a['id']} gives an average mark of {mark} for the last completed year, exactly on "
                                    f"the minimum of {least} for {award['id']}, which meets it.", a["id"], mark=mark)
        if mark > least:
            return m("SC-4", "met", f"{a['id']} gives an average mark of {mark} for the last completed year, above the "
                                    f"minimum of {least} for {award['id']}.", a["id"], mark=mark)
        return m("SC-4", "not met", f"{a['id']} gives an average mark of {mark} for the last completed year, below the "
                                    f"minimum of {least} for {award['id']}: {least - mark} marks short.", a["id"], mark=mark)

    def sc5(a, award):
        limit = award["income_threshold"]
        if limit is None:
            return m("SC-5", "does not apply", f"{award['id']} does not turn on household income, so the criterion does "
                                               "not apply.", award["id"])
        if not a["income_statement_attached"]:
            return m("SC-5", "missing", f"{award['id']} turns on household income, at or below {usd(limit)}. {a['id']} "
                                        "carries no income statement, so no income is read.", a["id"])
        got = a["household_income"]
        if got == limit:
            return m("SC-5", "met", f"The income statement of {a['id']} gives a household income of {usd(got)}, exactly "
                                    f"on the threshold of {usd(limit)}, which meets it.", a["id"], income=got)
        if got < limit:
            return m("SC-5", "met", f"The income statement of {a['id']} gives a household income of {usd(got)}, below the "
                                    f"threshold of {usd(limit)}.", a["id"], income=got)
        return m("SC-5", "not met", f"The income statement of {a['id']} gives a household income of {usd(got)}, above the "
                                    f"threshold of {usd(limit)} by {usd(got - limit)}.", a["id"], income=got)

    def sc6(a):
        held = [x for x in ("a personal statement", "a supporting statement from the personal tutor")
                if x in a["statements_attached"]]
        lacking = [x for x in ("a personal statement", "a supporting statement from the personal tutor") if x not in held]
        if lacking:
            return m("SC-6", "missing", f"{a['id']} lacks {join(lacking)}.", a["id"], missing=lacking)
        return m("SC-6", "met", f"{a['id']} carries {join(held)}.", a["id"])

    def sc7(a, award):
        others = [o for o in d().get("ad_scholarship_applications", {}).values()
                  if o["student_id"] == a["student_id"] and o["id"] != a["id"]
                  and o["status"] == f"awarded for {award['year']}"]
        if others:
            o = others[0]
            other = d()["ad_awards"][o["award_id"]]
            return m("SC-7", "not met", f"{a['student_id']} already holds the {other['name']} ({o['award_id']}) for "
                                        f"{award['year']}, awarded on {o['id']}.", o["id"], other=o["id"])
        return m("SC-7", "met", f"{a['student_id']} holds no other scholarship of the university for {award['year']}.",
                 a["student_id"])

    def whole(a: dict) -> dict:
        award = d()["ad_awards"][a["award_id"]]
        stu = student_of(d(), a["student_id"]) or {}
        prog = programme_of(d(), stu.get("programme_id")) or {}
        measures = [sc1(a, award, prog), sc2(a, stu), sc3(a, award, stu), sc4(a, award), sc5(a, award), sc6(a),
                    sc7(a, award)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("award", f"{award['id']} {award['name']}"),
                 ("programme", f"{prog.get('id')} {prog.get('name')}, year {stu.get('year_of_study')}, {stu.get('mode')}"),
                 ("received", long_date(a["received_at"])), ("status:", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            received_written_out=long_time(a["received_at"]), award={**award, "amount_written_out": usd(award["amount"])},
            student={k: stu.get(k) for k in ("id", "name", "programme_id", "year_of_study", "mode", "fee_status")},
            decision_note="The system awards nothing and refuses nothing: the scholarships panel decides.")}

    @reg(app, "get", "/scholarships/criteria", "get_scholarship_criteria", "Get the scholarship criteria and the awards",
         "Read the scholarship criteria SC-1 to SC-7, each with its id, title and words, and the awards AWD-61 to AWD-63 "
         "with the level of study, the fee status, the minimum average mark, the household income threshold (empty for "
         "an award that does not turn on income), the amount and the year. It judges no application.")
    def get_scholarship_criteria():
        return listing(list(d().get("ad_scholarship_criteria", {}).values()),
                       awards=list(d().get("ad_awards", {}).values()),
                       sentence="The scholarship criteria are SC-1 to SC-7; the awards are AWD-61 to AWD-63.")

    sca_p = Path(..., description="The scholarship application's id, for example SCA-5201.")

    @reg(app, "get", "/scholarships/applications/{scholarship_application_id}/assessment",
         "get_scholarship_assessment", "Get one scholarship application with every criterion measured",
         "Read one scholarship application whole, in one call, with each of SC-1 to SC-7 measured. First the application "
         "as received: the student's id, the award's id, the average mark for the last completed year, the household "
         "income (empty without an income statement), the statements attached, the received time and the status. Then, "
         "under added_by_the_university: the day of the review; the facts the reply opens with (student, award, "
         "programme, received, status); the award; the student as the register holds them; and measures, one for each "
         "criterion with a standing in the words of the marks (met, not met, missing, rules silent, does not apply), a "
         "sentence, a source and the facts. A mark or an income exactly on its limit meets it. The read awards nothing. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_scholarship_assessment(scholarship_application_id: str = sca_p):
        return whole(sca_or_404(scholarship_application_id))

    draft_operations(app, st, path="/scholarships/applications/{scholarship_application_id}/assessments",
                     id_name="scholarship_application_id", id_example="SCA-5201", record_or_404=sca_or_404,
                     field="assessment_drafts", label="scholarship_assessments", what="scholarship assessment",
                     list_op="list_scholarship_assessments", save_op="save_scholarship_assessment",
                     for_whom="scholarships panel", marks=MARKS, proposals=PROPOSALS, item_words="a scholarship criterion",
                     model_name="ScholarshipAssessment",
                     unchanged="The scholarship application and its status are unchanged; nothing is awarded or refused.")

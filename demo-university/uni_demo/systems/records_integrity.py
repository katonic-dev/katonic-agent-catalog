"""Records, the academic integrity part: the procedure's steps AI-1 to AI-7 and the referred cases. One read measures
every step for one case, as the case file the panel works from. Nothing here finds a breach, penalises or decides: the
system writes of an allegation, never of what a student did.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import add_working_days, long_date, working_days_after
from ..seed_integrity import EVIDENCE
from ..seed_records import course_of, student_of, who
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("in order", "not in order", "outstanding", "rules silent", "does not apply")
PROPOSALS = ("for the academic integrity officer, the procedure does not cover it",
             "for the academic integrity officer, a step not in order",
             "for the academic integrity officer, a step still outstanding",
             "for the academic integrity panel, the case file is ready")
DRAFTS = {"file_drafts": "integrity_case_files"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.university_today.isoformat()

    def case_or_404(ident: str) -> dict:
        c = d().get("rc_integrity_cases", {}).get(ident.strip().upper())
        if c is None:
            raise not_found("academic integrity case", ident.strip().upper(),
                            "The records system holds no academic integrity case with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return c

    def m(sid, standing, sentence, source, **facts):
        return measure(sid, d()["rc_integrity_steps"][sid]["title"], standing, sentence, source, **facts)

    def ai1(c):
        n = working_days_after(c["marked_on"], c["referred_on"])
        said = (f"The work was marked on {long_date(c['marked_on'])} and the case referred on "
                f"{long_date(c['referred_on'])}, {n} working days later")
        if n == 10:
            return m("AI-1", "in order", f"{said}: the 10th working day, which is in time.", c["id"], working_days=n)
        if n < 10:
            return m("AI-1", "in order", f"{said}, within 10 working days.", c["id"], working_days=n)
        return m("AI-1", "not in order", f"{said}, {n - 10} working days after the 10 the procedure allows.", c["id"],
                 working_days=n)

    def ai2(c):
        lacking = [e for e in EVIDENCE if e not in c["evidence_with_referral"]]
        if lacking:
            return m("AI-2", "outstanding", f"The referral of {c['id']} lacks {join(lacking)}.", c["id"])
        return m("AI-2", "in order", f"The referral of {c['id']} carries {join(EVIDENCE)}.", c["id"])

    def ai3(c):
        if not c["notice_sent_on"]:
            return m("AI-3", "outstanding", f"No notice of the allegation has been sent to {c['student_id']}.", c["id"])
        return m("AI-3", "in order", f"The notice of the allegation, with the evidence, was sent to {c['student_id']} on "
                                     f"{long_date(c['notice_sent_on'])}.", c["id"])

    def ai4(c):
        if not c["notice_sent_on"]:
            return m("AI-4", "outstanding", "The response period has not started: no notice has been sent.", c["id"])
        last = add_working_days(c["notice_sent_on"], 10)
        got = c["response_received_on"]
        if got:
            if got == last:
                return m("AI-4", "in order", f"The response of {c['student_id']} was received on {long_date(got)}, the "
                                             "last day of the 10 working days, which is in time.", c["id"])
            if got < last:
                return m("AI-4", "in order", f"The response of {c['student_id']} was received on {long_date(got)}, within "
                                             f"the 10 working days that end on {long_date(last)}.", c["id"])
            return m("AI-4", "in order", f"The response of {c['student_id']} was received on {long_date(got)}, after the "
                                         f"period ended on {long_date(last)}; the panel decides how it is read.", c["id"])
        if last >= today():
            left = working_days_after(today(), last)
            return m("AI-4", "outstanding", f"No response from {c['student_id']} is in. The 10 working days from the notice "
                                            f"end on {long_date(last)}: {left} working days left, so the period is still "
                                            "running.", c["id"], working_days_left=left)
        return m("AI-4", "in order", f"No response from {c['student_id']} was received, and the 10 working days ended on "
                                     f"{long_date(last)}.", c["id"])

    def ai5(c, stu):
        conflicts = []
        for sid in c["panel_ids"]:
            why = (["marked the work"] if sid == c["marker_id"] else []) + (
                ["is the student's personal tutor"] if sid == stu.get("personal_tutor_id") else [])
            if why:
                conflicts.append(f"{who(d(), sid)} {join(why)}")
        names = join([who(d(), s) for s in c["panel_ids"]])
        if len(c["panel_ids"]) != 3:
            return m("AI-5", "not in order", f"The panel named is {names}: {len(c['panel_ids'])} members, not 3.", c["id"])
        if conflicts:
            return m("AI-5", "not in order", f"The panel named is {names}, and {join(conflicts)}, which the procedure does not allow.",
                     c["id"])
        return m("AI-5", "in order", f"The panel named is {names}: three members of staff, none of whom marked the work "
                                     "or is the student's personal tutor.", c["id"])

    def ai6(c):
        earlier = [o for o in d().get("rc_integrity_cases", {}).values()
                   if o["student_id"] == c["student_id"] and o["id"] != c["id"] and o["status"] == "closed last year"]
        if earlier:
            return m("AI-6", "in order", f"{c['student_id']} has an earlier case, {earlier[0]['id']}, closed last year; it "
                                         "is listed for the panel.", earlier[0]["id"])
        return m("AI-6", "in order", f"{c['student_id']} has no earlier case.", c["student_id"])

    def ai7(c):
        if c["group_work"]:
            return m("AI-7", "rules silent", f"The work in {c['id']} was submitted by a group. The procedure is written for "
                                             "work submitted by one student and says nothing of group work, so it holds "
                                             "nothing for the case.", c["id"])
        return m("AI-7", "does not apply", f"The work in {c['id']} was submitted by one student, so the question of group "
                                           "work does not arise.", c["id"])

    def whole(c: dict) -> dict:
        stu = student_of(d(), c["student_id"]) or {}
        course = course_of(d(), c["course_id"]) or {}
        measures = [ai1(c), ai2(c), ai3(c), ai4(c), ai5(c, stu), ai6(c), ai7(c)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"),
                 ("course", f"{course.get('id')} {course.get('title')}"), ("marker", who(d(), c["marker_id"])),
                 ("referred", long_date(c["referred_on"])), ("status:", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_university": worked(
            long_date(today()), facts, measures,
            decision_note="The system finds nothing and decides nothing: the academic integrity panel hears the case.")}

    @reg(app, "get", "/integrity/steps", "get_integrity_procedure", "Get the academic integrity procedure",
         "Read the steps AI-1 to AI-7 of the academic integrity procedure, each with its id, title and words. It judges no "
         "case.")
    def get_integrity_procedure():
        return listing(list(d().get("rc_integrity_steps", {}).values()),
                       sentence="The steps of the procedure are AI-1 to AI-7.")

    aic_p = Path(..., description="The academic integrity case's id, for example AIC-5501.")

    @reg(app, "get", "/integrity/cases/{integrity_case_id}/file", "get_integrity_case_file",
         "Get one academic integrity case with every step measured",
         "Read one referred academic integrity case whole, in one call, with each step AI-1 to AI-7 measured. First the "
         "case as held: the student, the course, the marker, whether the work was a group's, the day it was marked and "
         "referred, the evidence with the referral, the notice to the student, the response and the panel named. Then, "
         "under added_by_the_university: the day of the review; the facts the reply opens with (student, course, marker, "
         "referred, status); and measures, one for each step with a standing in the words of the marks (in order, not in "
         "order, outstanding, rules silent, does not apply), a sentence, a source and the facts. A referral on the 10th "
         "working day and a response on the last day are in time. The read holds an allegation, not a finding. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_integrity_case_file(integrity_case_id: str = aic_p):
        return whole(case_or_404(integrity_case_id))

    draft_operations(app, st, path="/integrity/cases/{integrity_case_id}/files", id_name="integrity_case_id",
                     id_example="AIC-5501", record_or_404=case_or_404, field="file_drafts", label="integrity_case_files",
                     what="case file", list_op="list_integrity_case_files", save_op="save_integrity_case_file",
                     for_whom="academic integrity panel", marks=MARKS, proposals=PROPOSALS,
                     item_words="a step of the procedure", model_name="IntegrityCaseFile",
                     unchanged="The case and its status are unchanged; nothing is found, decided or sent.")

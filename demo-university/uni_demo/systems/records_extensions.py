"""Records, the extensions part: the extension rules EX-1 to EX-6, the assessments with their deadlines, and the
extension requests. One read measures every rule for one request. Nothing here grants or refuses an extension.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_extensions import EVIDENCE
from ..seed_records import course_of, student_of
from .shared import draft_operations, join, measure, plural, received_only, worked


def add_days(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
PROPOSALS = ("for the extensions officer, the rules do not cover it", "for the extensions officer, a rule not met",
             "for the extensions officer, ask the student for the evidence", "for the extensions officer, every rule met")
DRAFTS = {"review_drafts": "extension_reviews"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def exr_or_404(ident: str) -> dict:
        r = d().get("rc_extension_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("extension request", ident.strip().upper(),
                            "The records system holds no extension request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["rc_extension_rules"][rid]["title"], standing, sentence, source, **facts)

    def ex1(r, a):
        made, deadline = r["made_at"][:10], a["deadline"]
        if made == deadline:
            return m("EX-1", "met", f"{r['id']} was made on {long_date(made)}, the deadline day of {a['id']} itself, which "
                                    "is in time.", r["id"])
        if made < deadline:
            return m("EX-1", "met", f"{r['id']} was made on {long_date(made)}, {plural(days_between(made, deadline), 'day')} "
                                    f"before the deadline of {a['id']}, {long_date(deadline)}.", r["id"])
        return m("EX-1", "not met", f"{r['id']} was made on {long_date(made)}, {plural(days_between(deadline, made), 'day')} "
                                    f"after the deadline of {a['id']}, {long_date(deadline)}.", r["id"])

    def ex2(r, a):
        if a["kind"] == "coursework":
            return m("EX-2", "met", f"{a['id']} {a['title']} is coursework, which may be extended.", a["id"])
        return m("EX-2", "not met", f"{a['id']} {a['title']} is an examination, which is not extended under these rules.",
                 a["id"])

    def ex3(r, a):
        asked, new = r["days_asked"], add_days(a["deadline"], r["days_asked"])
        if asked == 7:
            return m("EX-3", "met", f"{r['id']} asks for 7 days, to {long_date(new)}, exactly the most of 7 days, which "
                                    "keeps to it.", r["id"], days=asked)
        if asked < 7:
            return m("EX-3", "met", f"{r['id']} asks for {plural(asked, 'day')}, to {long_date(new)}, within the most of 7 "
                                    "days.", r["id"], days=asked)
        return m("EX-3", "not met", f"{r['id']} asks for {asked} days, to {long_date(new)}, {plural(asked - 7, 'day')} more "
                                    "than the most of 7 days.", r["id"], days=asked)

    def ex4(r):
        if r["grounds"] in EVIDENCE:
            return m("EX-4", "met", f"{r['id']} gives {r['grounds']} as its grounds, which the rules list.", r["id"])
        return m("EX-4", "rules silent", f"{r['id']} gives {r['grounds']} as its grounds. The rules list illness, "
                                         "bereavement, a disability adjustment and jury service, and say nothing of "
                                         "other grounds, so they hold nothing for the case.", r["id"])

    def ex5(r):
        need = EVIDENCE.get(r["grounds"])
        if need is None:
            return m("EX-5", "does not apply", f"The rules name no evidence for {r['grounds']}, so the rule does not "
                                               f"apply. {r['id']} carries {join(r['evidence_attached'])}.", r["id"])
        if need in r["evidence_attached"]:
            return m("EX-5", "met", f"{r['grounds'][0].upper()}{r['grounds'][1:]} needs {need}, and {r['id']} carries it.",
                     r["id"])
        return m("EX-5", "missing", f"{r['grounds'][0].upper()}{r['grounds'][1:]} needs {need}, and {r['id']} carries "
                                    "none.", r["id"])

    def ex6(r, a):
        others = [o for o in d().get("rc_extension_requests", {}).values()
                  if o["student_id"] == r["student_id"] and o["assessment_id"] == a["id"] and o["id"] != r["id"]
                  and o["status"] == "granted"]
        if others:
            return m("EX-6", "not met", f"{r['student_id']} already holds an extension on {a['id']}, granted on "
                                        f"{others[0]['id']}.", others[0]["id"])
        return m("EX-6", "met", f"{r['student_id']} holds no other extension on {a['id']}.", r["student_id"])

    def whole(r: dict) -> dict:
        a = d()["rc_assessments"][r["assessment_id"]]
        stu = student_of(d(), r["student_id"]) or {}
        course = course_of(d(), a["course_id"]) or {}
        measures = [ex1(r, a), ex2(r, a), ex3(r, a), ex4(r), ex5(r), ex6(r, a)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"),
                 ("assessment", f"{a['id']} {a['title']}, {course.get('id')} {course.get('title')}"),
                 ("deadline", long_date(a["deadline"])), ("asked", plural(r["days_asked"], "day")),
                 ("made", long_date(r["made_at"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            made_written_out=long_time(r["made_at"]), assessment=a,
            decision_note="The system grants nothing and refuses nothing: the extensions officer decides.")}

    @reg(app, "get", "/extensions/rules", "get_extension_rules", "Get the extension rules and the assessments",
         "Read the extension rules EX-1 to EX-6, each with its id, title and words, the evidence each listed ground needs, "
         "and the assessments with their course, kind (coursework or examination) and deadline. It judges no request.")
    def get_extension_rules():
        return listing(list(d().get("rc_extension_rules", {}).values()), evidence=EVIDENCE,
                       assessments=list(d().get("rc_assessments", {}).values()),
                       sentence="The extension rules are EX-1 to EX-6.")

    exr_p = Path(..., description="The extension request's id, for example EXR-5401.")

    @reg(app, "get", "/extensions/requests/{extension_request_id}/review", "get_extension_review",
         "Get one extension request with every rule measured",
         "Read one extension request whole, in one call, with each of EX-1 to EX-6 measured. First the request as made: "
         "the student's id, the assessment's id, the days asked for, the grounds, the evidence attached, when it was "
         "made and its status. Then, under added_by_the_university: the day of the review; the facts the reply opens "
         "with (student, assessment, deadline, asked, made, status); the assessment; and measures, one for each rule "
         "with a standing in the words of the marks (met, not met, missing, rules silent, does not apply), a sentence, a "
         "source and the facts. A request made on the deadline day is in time, and exactly 7 days keeps to the most. The "
         "read grants nothing. An id the system does not hold answers 404 with the id written out.")
    def get_extension_review(extension_request_id: str = exr_p):
        return whole(exr_or_404(extension_request_id))

    draft_operations(app, st, path="/extensions/requests/{extension_request_id}/reviews",
                     id_name="extension_request_id", id_example="EXR-5401", record_or_404=exr_or_404,
                     field="review_drafts", label="extension_reviews", what="extension review",
                     list_op="list_extension_reviews", save_op="save_extension_review", for_whom="extensions officer",
                     marks=MARKS, proposals=PROPOSALS, item_words="an extension rule", model_name="ExtensionReview",
                     unchanged="The extension request and its status are unchanged; nothing is granted or refused.")

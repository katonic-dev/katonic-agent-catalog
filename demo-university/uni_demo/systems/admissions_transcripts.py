"""Admissions, the transcripts part: the grade entry rules TGR-1 to TGR-3 and the transcript uploads. One read gives an
upload's lines, and the grades keyed on its application as fields, each with the keyed value. Which line gives which
field is not worked out here. Nothing here corrects an application or judges an applicant: the admissions officer
decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_records import programme_of
from .shared import draft_operations, measure, received_only, worked

MARKS = ("matches", "differs", "cannot be read", "not on the transcript")
PROPOSALS = ("for the admissions officer, keyed grades to correct",
             "for the admissions officer, a transcript line to read",
             "for the admissions officer, a grade the transcript does not show",
             "for the admissions officer, every keyed grade matches the transcript")
DRAFTS = {"check_drafts": "transcript_grade_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def upload_or_404(ident: str) -> dict:
        u = d().get("ad_transcript_uploads", {}).get(ident.strip().upper())
        if u is None:
            raise not_found("transcript upload", ident.strip().upper(),
                            "The admissions system holds no transcript upload with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return u

    def fields(a):
        out = [("Overall result", "the overall result of the qualification", a["overall_result"])]
        out += [(f"{s} result", f"the result in {s}", v) for s, v in a["subject_results"].items()]
        return [{"id": f"F{n}", "title": t, "words": w, "keyed": v} for n, (t, w, v) in enumerate(out, start=1)]

    def whole(u: dict) -> dict:
        a = d()["ad_applications"][u["application_id"]]
        prog = programme_of(d(), a["programme_id"]) or {}
        fs = fields(a)
        measures = [measure(f["id"], f["title"], "keyed", f"Keyed on {a['id']} as {f['keyed']}.", a["id"], keyed=f["keyed"])
                    for f in fs]
        facts = [("applicant", a["applicant_name"]), ("application", a["id"]),
                 ("programme", f"{prog.get('id')} {prog.get('name')}"), ("qualification", a["qualification"]),
                 ("uploaded", long_time(u["uploaded_at"])), ("status:", u["status"])]
        return {**received_only(u, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            fields=[{"id": f["id"], "title": f["title"], "words": f["words"]} for f in fs],
            lines_to_read=[{"id": f"L{n}", "text": t} for n, t in enumerate(u["lines"], start=1)],
            decision_note="The system corrects no application and judges no applicant: the admissions officer decides.")}

    @reg(app, "get", "/transcripts/rules", "get_transcript_grade_rules", "Get the grade entry rules",
         "Read the grade entry rules TGR-1 to TGR-3, each with its id, title and words. It judges no upload.")
    def get_transcript_grade_rules():
        return listing(list(d().get("ad_transcript_rules", {}).values()),
                       sentence="The grade entry rules are TGR-1 to TGR-3.")

    tge_p = Path(..., description="The transcript upload's id, for example TGE-6901.")

    @reg(app, "get", "/transcripts/{upload_id}/review", "get_transcript_grade_review",
         "Get one transcript upload with the grades keyed on its application",
         "Read one transcript upload whole, in one call. First the upload as held: the application, when and by what "
         "channel it was uploaded, and the transcript's text, line by line. Then, under added_by_the_university: the day "
         "of the review; the facts the reply opens with (applicant, application, programme, qualification, uploaded, "
         "status); measures, one for each grade keyed on the application, F1 for the overall result and then each subject "
         "result, with its title, the standing keyed, a sentence with the keyed value and a source; the fields with what "
         "each is; and the transcript's lines, L1, L2 and so on. Which line gives which field, and whether it matches, is "
         "not worked out here. The read changes nothing. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_transcript_grade_review(upload_id: str = tge_p):
        return whole(upload_or_404(upload_id))

    draft_operations(app, st, path="/transcripts/{upload_id}/checks", id_name="upload_id", id_example="TGE-6901",
                     record_or_404=upload_or_404, field="check_drafts", label="transcript_grade_checks",
                     what="transcript grade check", list_op="list_transcript_grade_checks",
                     save_op="save_transcript_grade_check", for_whom="admissions officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a keyed grade", model_name="TranscriptGradeCheck",
                     unchanged="The application is unchanged; no grade is corrected and no applicant is judged.")

"""Records, the exam boards part: the readiness rules EBR-1 to EBR-4 and the exam boards. One read measures every module
a board considers: the marks entered, the moderation and the mark changes made after it. Nothing here changes a mark or
decides progression: the exam board decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import course_of, programme_of, staff_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("ready", "marks missing", "not moderated", "changed after moderation", "cannot tell")
PROPOSALS = ("for the exam board secretary, a record to confirm",
             "for the exam board secretary, marks to enter before the board",
             "for the exam board secretary, a mark change to review",
             "for the exam board secretary, modules to moderate",
             "for the exam board secretary, every module ready for the board")
DRAFTS = {"check_drafts": "exam_board_readiness_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def board_or_404(ident: str) -> dict:
        b = d().get("rc_exam_boards", {}).get(ident.strip().upper())
        if b is None:
            raise not_found("exam board", ident.strip().upper(),
                            "The records system holds no exam board with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return b

    def who(sid):
        return f"{sid} {(staff_of(d(), sid) or {}).get('name', '')}".strip()

    def change_words(c):
        return (f"{c['student_id']} from {c['from']} to {c['to']} on {long_date(c['on'])} by {who(c['by'])}, "
                f"\"{c['reason']}\"")

    def module_row(b, m):
        mod = course_of(d(), m["module_id"]) or {}
        title = mod.get("title", m["module_id"])
        mo = m["moderation"]
        entered = m["enrolled"] - len(m["missing_marks"])
        parts = [f"{entered} of {plural(m['enrolled'], 'student')} enrolled have a mark entered"]
        faults = []
        if m["missing_marks"]:
            parts.append(f"no mark is entered for {join(m['missing_marks'])}")
            faults.append("marks missing")
        if mo["status"] == "moderated":
            parts.append(f"moderated on {long_date(mo['on'])} by {who(mo['by'])}")
            after = [c for c in m["changes"] if c["on"] > mo["on"]]
            same = [c for c in m["changes"] if c["on"] == mo["on"]]
            before = [c for c in m["changes"] if c["on"] < mo["on"]]
            if after:
                parts.append(f"changed after moderation: {join(change_words(c) for c in after)}")
                faults.append("changed after moderation")
            if same:
                parts.append(f"changed on the day of the moderation, which the log gives no time for: "
                             f"{join(change_words(c) for c in same)}")
                faults.append("cannot tell")
            if before:
                parts.append(f"changed before moderation, and so moderated: {join(change_words(c) for c in before)}")
        elif mo["status"] == "not moderated":
            parts.append("not moderated: the records hold no moderation")
            faults.append("not moderated")
        else:
            parts.append(f"moderation {mo['status']}, with {who(mo['by'])}")
            faults.append("cannot tell")
        order = ["cannot tell", "marks missing", "changed after moderation", "not moderated"]
        standing = next((s for s in order if s in faults), "ready")
        sentence = "; ".join(parts) + "."
        sentence = sentence[0].upper() + sentence[1:]
        if standing == "ready":
            sentence += " Every rule EBR-1 to EBR-3 is met."
        return measure(m["module_id"], title, standing, sentence, b["id"])

    def whole(b: dict) -> dict:
        prog = programme_of(d(), b["programme_id"]) or {}
        measures = [module_row(b, m) for m in b["modules"]]
        facts = [("programme", f"{prog.get('id')} {prog.get('name')}"), ("year of study", str(b["year_of_study"])),
                 ("board meets", long_date(b["meets_on"])), ("modules", str(len(b["modules"]))),
                 ("status:", b["status"])]
        return {**received_only(b, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system changes no mark and decides no progression: the exam board decides.")}

    @reg(app, "get", "/exam-boards/rules", "get_exam_board_readiness_rules", "Get the exam board readiness rules",
         "Read the readiness rules EBR-1 to EBR-4, each with its id, title and words. It judges no board.")
    def get_exam_board_readiness_rules():
        return listing(list(d().get("rc_board_rules", {}).values()),
                       sentence="The exam board readiness rules are EBR-1 to EBR-4.")

    exb_p = Path(..., description="The exam board's id, for example EXB-6701.")

    @reg(app, "get", "/exam-boards/{board_id}/review", "get_exam_board_readiness_review",
         "Get one exam board with every module's marks, moderation and changes measured",
         "Read one exam board whole, in one call. First the board as held: the programme, the year of study, the day it "
         "meets and each module it considers, with the students enrolled, the students without a mark, the moderation "
         "record and the log of mark changes. Then, under added_by_the_university: the day of the review; the facts the "
         "reply opens with (programme, year of study, board meets, modules, status); and measures, one for each module in "
         "the board's order, each with a standing in the words of the marks (ready, marks missing, not moderated, changed "
         "after moderation, cannot tell), a sentence with the marks entered, the moderation and every change, and a "
         "source. A change made before the moderation is part of what was moderated. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_exam_board_readiness_review(board_id: str = exb_p):
        return whole(board_or_404(board_id))

    draft_operations(app, st, path="/exam-boards/{board_id}/checks", id_name="board_id", id_example="EXB-6701",
                     record_or_404=board_or_404, field="check_drafts", label="exam_board_readiness_checks",
                     what="exam board readiness check", list_op="list_exam_board_readiness_checks",
                     save_op="save_exam_board_readiness_check", for_whom="exam board secretary", marks=MARKS,
                     proposals=PROPOSALS, item_words="a module the board considers",
                     model_name="ExamBoardReadinessCheck",
                     unchanged="The board's records are unchanged; no mark is changed and no progression is decided.")

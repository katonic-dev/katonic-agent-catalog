"""Records, the attendance part: the attendance rules AR-1 to AR-5 and one month's attendance, one measure for each
student with attendance held in the month. The system works out every percentage and standing. Nothing here contacts
a student, warns or withdraws anyone.
"""

from fastapi import HTTPException, Path

from ..common import Ctx, listing, reg
from ..seed_common import long_date, month_name, one_place
from ..seed_records import student_of
from .shared import draft_operations, measure, plural, worked

MARKS = ("clear", "first threshold", "second threshold", "cannot tell", "not monitored")
PROPOSALS = ("for the student attendance officer, a second threshold reached",
             "for the student attendance officer, a first threshold reached",
             "for the student attendance officer, registers missing",
             "for the student attendance officer, no threshold reached")
DRAFTS = {"review_drafts": "attendance_reviews"}


def _pc(value: float) -> str:
    return f"{value:.1f}%"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def month_or_404(period: str) -> dict:
        p = str(period).strip()
        mo = d().get("rc_attendance_months", {}).get(p)
        if mo is None:
            raise HTTPException(404, f"No attendance is held for {p}. The records system holds attendance for "
                                     f"{', '.join(sorted(d().get('rc_attendance_months', {})))} only. Nothing else was "
                                     "looked up and nothing was saved.")
        mo.setdefault("id", p)
        return mo

    def one(period: str, row: dict) -> dict:
        sid = row["student_id"]
        stu = student_of(d(), sid) or {}
        name = stu.get("name", sid)
        held, attended = row["sessions_held"], row["sessions_attended"]
        authorised, unregistered = row["authorised_absences"], row["sessions_without_register"]
        month = month_name(period)
        if stu.get("mode") != "full-time":
            return measure(sid, name, "not monitored", f"{sid} studies {stu.get('mode')}, so attendance is not monitored "
                                                       f"(AR-1). No percentage is worked out for {month}.", sid,
                           mode=stu.get("mode"))
        share = one_place(unregistered * 100 / held) if held else 0.0
        if unregistered * 4 > held:
            return measure(sid, name, "cannot tell", f"{unregistered} of the {held} sessions held for {sid} in {month} "
                                                     f"have no register taken, {_pc(share)}, more than a quarter: the "
                                                     "attendance cannot be told (AR-5).", sid, share_unregistered=share)
        counted = held - unregistered - authorised
        pc = one_place(attended * 100 / counted)
        parts = [f"{sid} attended {attended} of {counted} sessions counted in {month}"]
        if authorised:
            parts.append(f"after {plural(authorised, 'authorised absence')} taken out")
        if unregistered:
            exactly = ", exactly a quarter, which can still be told" if unregistered * 4 == held else ""
            parts.append(f"with {unregistered} of {held} sessions held without a register{exactly}")
        head = ", ".join(parts) + f": {_pc(pc)}"
        facts = dict(percentage=pc, counted=counted, attended=attended)
        if pc < 60:
            return measure(sid, name, "second threshold", f"{head}, below 60%: the second threshold (AR-4).", sid, **facts)
        if pc == 60:
            return measure(sid, name, "first threshold", f"{head}, exactly 60%, which is not below 60%, and below 80%: "
                                                         "the first threshold only (AR-3, AR-4).", sid, **facts)
        if pc < 80:
            return measure(sid, name, "first threshold", f"{head}, below 80%: the first threshold (AR-3).", sid, **facts)
        if pc == 80:
            return measure(sid, name, "clear", f"{head}, exactly 80%, which is not below 80%: no threshold reached "
                                               "(AR-3).", sid, **facts)
        return measure(sid, name, "clear", f"{head}, above 80%: no threshold reached.", sid, **facts)

    def whole(mo: dict) -> dict:
        period = mo["id"]
        measures = [one(period, r) for r in mo["students"].values()]
        monitored = [m for m in measures if m["standing"] != "not monitored"]
        facts = [("month", month_name(period)), ("students with attendance held", str(len(measures))),
                 ("monitored", str(len(monitored)))]
        record = {"id": period, "period": period, "month": month_name(period),
                  "students": list(mo["students"].values()),
                  "drafts_on_file": {"attendance_reviews": len(mo.get("review_drafts", []))}}
        return {**record, "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            rules=list(d().get("rc_attendance_rules", {}).values()),
            decision_note="The system contacts no student and warns no one: the student attendance officer decides.")}

    @reg(app, "get", "/attendance/rules", "get_attendance_rules", "Get the attendance rules",
         "Read the attendance rules AR-1 to AR-5, each with its id, title and words, and the months the records system "
         "holds attendance for, as YYYY-MM. It judges no student.")
    def get_attendance_rules():
        return listing(list(d().get("rc_attendance_rules", {}).values()),
                       months=sorted(d().get("rc_attendance_months", {})),
                       sentence="The attendance rules are AR-1 to AR-5.")

    period_p = Path(..., description="The month as year and month, YYYY-MM, for example 2026-10.")

    @reg(app, "get", "/attendance/{month}/review", "get_attendance_review",
         "Get one month's attendance with every student measured",
         "Read one month's attendance whole, in one call. First the month (id and period as YYYY-MM, the month written "
         "out) and each student's counts: sessions held, sessions attended, authorised absences and sessions with no "
         "register taken. Then, under added_by_the_university: the day of the review; the facts the reply opens with "
         "(month, students with attendance held, monitored); the rules; and measures, one for each student with the "
         "student's name as the title, a standing in the words of the marks (clear, first threshold, second threshold, "
         "cannot tell, not monitored), a sentence with the percentage and the counts, and a source. 80.0% is not below "
         "80% and 60.0% is not below 60%. A month the system holds no attendance for answers 404 with the months it "
         "holds. It reads only.")
    def get_attendance_review(month: str = period_p):
        return whole(month_or_404(month))

    draft_operations(app, st, path="/attendance/{month}/reviews", id_name="month", id_example="2026-10",
                     record_or_404=month_or_404, field="review_drafts", label="attendance_reviews",
                     what="attendance review", list_op="list_attendance_reviews", save_op="save_attendance_review",
                     for_whom="student attendance officer", marks=MARKS, proposals=PROPOSALS, item_words="a student",
                     model_name="AttendanceReview",
                     unchanged="No student is contacted, warned or withdrawn, and the attendance is unchanged.")

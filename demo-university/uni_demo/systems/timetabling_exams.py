"""Timetabling, the exams part: the exam timetabling rules ECR-1 to ECR-4 and the draft exam timetables. One read
measures every rule over a timetable's exams: the clashes and the exams back to back of each student group, the rooms
too small for the students registered and the exams that cannot be checked. Nothing here changes a timetable.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_exams import SESSIONS
from ..seed_records import course_of, school_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("clear", "clash", "back to back", "over capacity", "cannot tell")
PROPOSALS = ("for the exams officer, clashes to resolve", "for the exams officer, exams back to back to review",
             "for the exams officer, rooms too small", "for the exams officer, exams to complete",
             "for the exams officer, no clash found")
DRAFTS = {"check_drafts": "exam_clash_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def exs_or_404(ident: str) -> dict:
        t = d().get("tt_exam_timetables", {}).get(ident.strip().upper())
        if t is None:
            raise not_found("exam timetable", ident.strip().upper(),
                            "The timetabling system holds no exam timetable with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return t

    def m(rid, standing, sentence, source):
        return measure(rid, d()["tt_exam_rules"][rid]["title"], standing, sentence, source)

    def complete(x: dict) -> bool:
        return all(x.get(k) for k in ("room_id", "day", "session"))

    def group_name(g: str) -> str:
        return f"{g} {d()['tt_groups'][g]['name']}"

    def pairs(exams, same):
        found = []
        for i, a in enumerate(exams):
            for b in exams[i + 1:]:
                for g in a["group_ids"]:
                    if g in b["group_ids"] and same(a, b):
                        found.append((g, a, b))
        return found

    def skipped_note(exams, ok):
        n = len(exams) - len(ok)
        return f" {plural(n, 'exam')} without a room, a day or a session could not be checked." if n else ""

    def ecr1(exams, ok):
        found = pairs(ok, lambda a, b: a["day"] == b["day"] and a["session"] == b["session"])
        note = skipped_note(exams, ok)
        if found:
            words = [f"{group_name(g)} sits {a['id']} ({a['module_id']}) and {b['id']} ({b['module_id']}), both "
                     f"{a['day']} {a['session']}" for g, a, b in found]
            return m("ECR-1", "clash", f"{plural(len(found), 'clash', 'clashes')}: {'; '.join(words)}.{note}",
                     ", ".join(sorted({x["id"] for _, a, b in found for x in (a, b)})))
        return m("ECR-1", "clear", f"No student group sits two exams in one session. Exams checked: {len(ok)}.{note}",
                 "-")

    def ecr2(ok):
        found = pairs(ok, lambda a, b: a["day"] == b["day"] and a["session"] != b["session"])
        if found:
            words = []
            for g, a, b in found:
                first, then = sorted((a, b), key=lambda x: SESSIONS.index(x["session"]))
                words.append(f"{group_name(g)} sits {first['id']} ({first['module_id']}) in the morning and "
                             f"{then['id']} ({then['module_id']}) in the afternoon of {a['day']}")
            return m("ECR-2", "back to back", f"{plural(len(found), 'pair', 'pairs')} back to back: {'; '.join(words)}.",
                     ", ".join(sorted({x["id"] for _, a, b in found for x in (a, b)})))
        nxt = []
        for g, a, b in pairs(ok, lambda a, b: True):
            for x, y in ((a, b), (b, a)):
                dx, dy = int(x["day"].split()[-1]), int(y["day"].split()[-1])
                if dy == dx + 1 and x["session"] == "afternoon" and y["session"] == "morning":
                    nxt.append(f"{g} sits {x['id']} in the afternoon of {x['day']} and {y['id']} the next morning")
        tail = f" {'; '.join(nxt)}, which is not back to back." if nxt else ""
        return m("ECR-2", "clear", f"No student group sits two exams on the same exam day.{tail}", "-")

    def ecr3(ok):
        over, exact = [], []
        for x in ok:
            room = d()["tt_rooms"][x["room_id"]]
            n = sum(d()["tt_groups"][g]["size"] for g in x["group_ids"])
            groups = join(x["group_ids"])
            if n > room["capacity"]:
                over.append(f"{x['id']} ({x['module_id']}) has {n} students registered ({groups}) in {room['id']} "
                            f"{room['name']}, capacity {room['capacity']}, {n - room['capacity']} over")
            elif n == room["capacity"]:
                exact.append(f"{x['id']} has {n} students registered in {room['id']}, exactly its capacity, which fits")
        if over:
            return m("ECR-3", "over capacity", f"{plural(len(over), 'room too small', 'rooms too small')}: "
                                               f"{'; '.join(over)}.", ", ".join(o.split()[0] for o in over))
        return m("ECR-3", "clear", "Every room checked holds the students registered." +
                 (f" {'; '.join(exact)}." if exact else ""), "-")

    def ecr4(exams):
        lacking = [x for x in exams if not complete(x)]
        if lacking:
            words = [f"{x['id']} ({x['module_id']}, {x.get('day') or 'no day'} {x.get('session') or 'no session'}) has no "
                     f"{join([w for k, w in (('room_id', 'room'), ('day', 'exam day'), ('session', 'session')) if not x.get(k)])}"
                     for x in lacking]
            return m("ECR-4", "cannot tell", f"{'; '.join(words)}, so it cannot be checked.",
                     ", ".join(x["id"] for x in lacking))
        return m("ECR-4", "clear", f"All {plural(len(exams), 'exam')} have a room, an exam day and a session.", "-")

    def whole(t: dict) -> dict:
        exams = t["exams"]
        ok = [x for x in exams if complete(x)]
        measures = [ecr1(exams, ok), ecr2(ok), ecr3(ok), ecr4(exams)]
        school = school_of(d(), t["school_id"]) or {}
        facts = [("school", f"{t['school_id']} {school.get('name')}"), ("period", t["period"]),
                 ("exams", str(len(exams))), ("status:", t["status"])]
        modules = [{"id": x["module_id"], "name": (course_of(d(), x["module_id"]) or {}).get("title"),
                    "students_registered": sum(d()["tt_groups"][g]["size"] for g in x["group_ids"])} for x in exams]
        return {**received_only(t, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            rooms=[d()["tt_rooms"][r] for r in sorted({x["room_id"] for x in exams if x.get("room_id")})],
            groups=[d()["tt_groups"][g] for g in sorted({g for x in exams for g in x["group_ids"]})],
            modules=modules,
            decision_note="The system moves no exam and books no room: the exams officer decides.")}

    @reg(app, "get", "/exams/rules", "get_exam_timetabling_rules", "Get the exam timetabling rules",
         "Read the exam timetabling rules ECR-1 to ECR-4, each with its id, title and words. It judges no exam "
         "timetable.")
    def get_exam_timetabling_rules():
        return listing(list(d().get("tt_exam_rules", {}).values()),
                       sentence="The exam timetabling rules are ECR-1 to ECR-4.")

    exs_p = Path(..., description="The exam timetable's id, for example EXS-7201.")

    @reg(app, "get", "/exams/{exam_timetable_id}/review", "get_exam_timetable_review",
         "Get one draft exam timetable with every rule measured",
         "Read one school's draft exam timetable whole, in one call. First the timetable as held: the school, the exam "
         "period, the status and the exams, each with its module, the student groups registered on it, the room, the "
         "exam day and the session. Then, under added_by_the_university: the day of the review; the facts the reply opens "
         "with (school, period, exams, status); the rooms, the groups and the modules with the students registered; and "
         "measures, one for each rule ECR-1 to ECR-4 in order, each with a standing in the words of the marks (clear or "
         "clash for ECR-1, clear or back to back for ECR-2, clear or over capacity for ECR-3, clear or cannot tell for "
         "ECR-4), a sentence that names every exam concerned, and a source. An exam in the afternoon and another the next "
         "morning are not back to back, and a number of students exactly a room's capacity fits. An exam without a room, "
         "a day or a session is left out of the other checks and named under ECR-4. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_exam_timetable_review(exam_timetable_id: str = exs_p):
        return whole(exs_or_404(exam_timetable_id))

    draft_operations(app, st, path="/exams/{exam_timetable_id}/checks", id_name="exam_timetable_id",
                     id_example="EXS-7201", record_or_404=exs_or_404, field="check_drafts", label="exam_clash_checks",
                     what="exam clash check", list_op="list_exam_clash_checks", save_op="save_exam_clash_check",
                     for_whom="exams officer", marks=MARKS, proposals=PROPOSALS, item_words="an exam timetabling rule",
                     model_name="ExamClashCheck",
                     unchanged="The exam timetable is unchanged; no exam is moved and no room is booked.")

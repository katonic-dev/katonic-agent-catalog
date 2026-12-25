"""Timetabling, the exams part: the exam timetabling rules ECR-1 to ECR-4 and the draft exam timetables. One read
measures every rule over a timetable's exams: the clashes and the exams back to back of each student group, the rooms
too small for the students registered and the exams that cannot be checked. One change, made in the name of the exams
officer, gives an exam another room, day or session.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_exams import SESSIONS
from ..seed_records import course_of, school_of
from . import decisions as dc
from .shared import draft_operations, join, measure, plural, received_only, worked
from .timetabling_adjustments import room_lacks

MARKS = ("clear", "clash", "back to back", "over capacity", "cannot tell")
PROPOSALS = ("for the exams officer, clashes to resolve", "for the exams officer, exams back to back to review",
             "for the exams officer, rooms too small", "for the exams officer, exams to complete",
             "for the exams officer, no clash found")
DRAFTS = {"check_drafts": "exam_clash_checks"}
EXAM_DAYS = ("exam day 1", "exam day 2", "exam day 3", "exam day 4", "exam day 5")  # the days of the exam period


class ExamBooking(ForgivingModel):
    room_id: str | None = Field(None, description="The room to book, for example RM-105. Leave it out to keep the room.")
    day: Literal[EXAM_DAYS] | None = Field(None, description=(  # type: ignore[valid-type]
        "The exam day, exam day 1 to exam day 5. Leave it out to keep the day."))
    session: Literal[SESSIONS] | None = Field(None, description=(  # type: ignore[valid-type]
        "morning or afternoon. Leave it out to keep the session."))
    other_arrangement: str = Field("", description=(
        "How each approved adjustment the room does not provide is met another way. Needed only where a new room does not "
        "provide one, and refused where the room provides them all."))
    changed_by: str = Field(..., description="The staff id of the exams officer, for example STF-417.")


def _booked(x: dict) -> str:
    return f"{x.get('room_id') or 'no room'}, {x.get('day') or 'no day'} {x.get('session') or 'no session'}"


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

    def measures_of(t: dict) -> list:
        exams = t["exams"]
        ok = [x for x in exams if complete(x)]
        return [ecr1(exams, ok), ecr2(ok), ecr3(ok), ecr4(exams)]

    def whole(t: dict) -> dict:
        exams, measures = t["exams"], measures_of(t)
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
            decision_note="This read moves no exam and books no room: the exams officer decides.")}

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
         "a day or a session is left out of the other checks and named under ECR-4. Once a booking "
         "has been changed the timetable carries booking_changes, each with who made it, when, and the booking before and "
         "after. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_exam_timetable_review(exam_timetable_id: str = exs_p):
        return whole(exs_or_404(exam_timetable_id))

    draft_operations(app, st, path="/exams/{exam_timetable_id}/checks", id_name="exam_timetable_id",
                     id_example="EXS-7201", record_or_404=exs_or_404, field="check_drafts", label="exam_clash_checks",
                     what="exam clash check", list_op="list_exam_clash_checks", save_op="save_exam_clash_check",
                     for_whom="exams officer", marks=MARKS, proposals=PROPOSALS, item_words="an exam timetabling rule",
                     model_name="ExamClashCheck",
                     unchanged="The exam timetable is unchanged; no exam is moved and no room is booked.")

    def others_of(x: dict) -> list:
        """Every other exam of every exam timetable, each with its timetable."""
        return [(t, y) for t in d()["tt_exam_timetables"].values() for y in t["exams"] if y["id"] != x["id"]]

    def meetings(x: dict) -> dict:
        """Where the student groups of an exam sit another in its session, or in the other session of its day."""
        found = {}
        if not x.get("day") or not x.get("session"):
            return found
        for t, y in others_of(x):
            if y.get("day") != x["day"] or not y.get("session"):
                continue
            same = y["session"] == x["session"]
            for g in x["group_ids"]:
                if g in y["group_ids"]:
                    found[("ECR-1" if same else "ECR-2", g, y["id"])] = (
                        f"{'ECR-1' if same else 'ECR-2'}: {group_name(g)} sits {y['id']} ({y['module_id']}, {t['id']}) on "
                        f"{y['day']} {y['session']}, " + ("the same session." if same else "back to back with it."))
        return found

    def booking_faults(x: dict, then: dict) -> list:
        """What the change itself would bring about, and not a fault the exam had before it."""
        faults = []
        room = d()["tt_rooms"].get(then["room_id"] or "")
        if room and then["room_id"] != x.get("room_id"):
            n = sum(d()["tt_groups"][g]["size"] for g in x["group_ids"])
            if n > room["capacity"]:
                faults.append(f"ECR-3: {x['id']} has {plural(n, 'student')} registered and {room['id']} {room['name']} holds "
                              f"{room['capacity']}, {n - room['capacity']} too few.")
        if room and complete(then):
            faults += [f"TDR-6: {room['id']} {room['name']} is booked for {y['id']} ({y['module_id']}, {t['id']}) on "
                       f"{y['day']} {y['session']}." for t, y in others_of(x)
                       if all(y.get(k) == then[k] for k in ("room_id", "day", "session"))]
        before = meetings(x)
        return faults + [words for key, words in meetings(then).items() if key not in before]

    def not_provided(t: dict, x: dict, room: dict | None) -> dict:
        """The approved adjustments of an exam that a room does not provide, by id, each in words."""
        found = {}
        for listed in d()["tt_adjustment_lists"].values():
            for entry in listed["entries"] if room and listed["exam_timetable_id"] == t["id"] else []:
                adj = d()["tt_exam_adjustments"][entry["adjustment_id"]]
                if entry["exam_id"] == x["id"] and adj["status"] == "approved":
                    lacking, _ = room_lacks(d(), adj, room)
                    if lacking:
                        found[adj["id"]] = f"{adj['id']} of {adj['student_id']} needs {join(lacking)}"
        return found

    @reg(app, "post", "/exams/{exam_timetable_id}/exams/{exam_id}/booking", "change_exam_booking",
         "Change the room, day or session of an exam (change)",
         "Give one exam of a draft exam timetable another room, exam day or session, in the name of the exams officer. What "
         "is left out stays as it is. The timetable keeps each change under booking_changes, with the booking before and "
         "after. Where the room does not provide an approved adjustment, other_arrangement says how it is met another way: "
         "the words are kept on the exam and shown in the adjustment review, whose standing stays not provided, until "
         "the exam gets another room. The rooms and the student groups are looked at across all the exam timetables. "
         "A fault the exam had before, and the change does not make, does not stop it. A "
         "refusal gives the reason and changes nothing. 404: an exam timetable, an exam in it, a room or a member of "
         "staff not held. 422: changed_by or room_id blank, or none of room_id, day and session given. 409: the person is "
         "not the exams officer (TDR-1); the exam has that room, day and session already; a new room too small for the "
         "students registered (ECR-3); the room is booked for another exam in that session (TDR-6); a student group would "
         "sit two exams in one session (ECR-1) or back to back (ECR-2); a new room does not provide an approved "
         "adjustment and other_arrangement is blank (TDR-7); other_arrangement given where no approved adjustment lacks "
         "anything.")
    def change_exam_booking(body: ExamBooking, exam_timetable_id: str = exs_p,
                            exam_id: str = Path(..., description="The exam's id, for example EXM-72042.")):
        with st.lock:
            t = exs_or_404(exam_timetable_id)
            ident = exam_id.strip().upper()
            x = next((y for y in t["exams"] if y["id"] == ident), None)
            if x is None:
                raise not_found("exam", ident, f"{t['id']} holds {join(y['id'] for y in t['exams'])}. {dc.NOTHING}")
            if body.room_id is not None and not dc.said(body.room_id):
                raise dc.not_valid("room_id is blank. Give the id of a room, or leave it out to keep the room.")
            if body.room_id is None and body.day is None and body.session is None:
                raise dc.not_valid("Nothing to change is given. Give a room_id, a day or a session.")
            person = dc.named_staff(d(), body.changed_by, field="changed_by", act="changes the booking of an exam",
                                    roles=dc.roles_of(d(), "tt_decision_rules", "change_exam_booking"))
            new_room = dc.said(body.room_id).upper()
            if new_room and new_room not in d()["tt_rooms"]:
                raise not_found("room", new_room, f"The rooms are {join(d()['tt_rooms'])}. {dc.NOTHING}")
            then = {**x, "room_id": new_room or x.get("room_id"), "day": body.day or x.get("day"),
                    "session": body.session or x.get("session")}
            if then == x:
                raise dc.refused(f"{x['id']} is booked as asked already: {_booked(x)}.")
            faults = booking_faults(x, then)
            if faults:
                raise dc.refused(f"{x['id']} cannot be booked for {_booked(then)}. {' '.join(faults)}")
            room = d()["tt_rooms"].get(then["room_id"] or "")
            lacking, other = not_provided(t, x, room), dc.said(body.other_arrangement)
            same_room = then["room_id"] == x.get("room_id")
            if lacking and not other and not same_room:
                raise dc.refused(f"TDR-7: {room['id']} {room['name']} does not provide every approved adjustment of "
                                 f"{x['id']}. {'; '.join(lacking.values())}. Book another room, or say in other_arrangement "
                                 "how it is met another way.")
            if other and not lacking:
                why = (f"{room['id']} provides every approved adjustment of {x['id']}" if room else
                       f"{x['id']} has no room")
                raise dc.refused(f"other_arrangement says how an adjustment the room does not provide is met another way, "
                                 f"and {why}. Leave it out.")

            note = dc.signed(st, person, exam_id=x["id"],
                             before={k: x.get(k) for k in ("room_id", "day", "session")},
                             after={k: then[k] for k in ("room_id", "day", "session")})
            words = f"{x['id']} is changed by {dc.signed_words(note)}, from {_booked(x)} to {_booked(then)}."
            if other:
                note["other_arrangement"] = other
                then["other_arrangement"] = dc.signed(st, person, words=other, adjustment_ids=list(lacking))
                words += f" {room['id']} does not provide {join(lacking)}, which the exams officer meets another way."
            elif not same_room:
                x.pop("other_arrangement", None)
                then.pop("other_arrangement", None)
            left = [w for k, w in (("room_id", "room"), ("day", "exam day"), ("session", "session")) if not then[k]]
            if left:
                words += f" It still has no {join(left)}."
            x.update(then)
            t.setdefault("booking_changes", []).append(note)
            st.save()
            return dc.applied(words, exam_timetable_id=t["id"], exam=dict(x),
                              standing_by_item={y["item"]: y["standing"] for y in measures_of(t)})

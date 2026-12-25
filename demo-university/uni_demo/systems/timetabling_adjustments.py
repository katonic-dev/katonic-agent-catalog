"""Timetabling, the exam adjustments part: the exam adjustment rules EAR-1 to EAR-4, what each room provides, the
adjustments recorded for students and the adjustment lists. One read measures, for each student with an adjustment in a
draft exam timetable, whether the room booked for the exam provides every arrangement, and gives beside it how the exams
officer meets one another way, where the booking says so. Nothing here grants or changes an adjustment; the booking of
an exam is changed in timetabling_exams.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_adjustments import NEEDS, SMALL_ROOM_MOST
from ..seed_common import long_date
from ..seed_records import school_of, student_of
from .decisions import signed_words
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("provided", "not provided", "not yet approved", "cannot tell")
PROPOSALS = ("for the exams officer, arrangements the room does not provide",
             "for the exams officer, exams without a room",
             "for the disability adviser, adjustments awaiting approval",
             "for the exams officer, every arrangement provided")
DRAFTS = {"list_drafts": "exam_adjustment_lists"}


def room_lacks(d: dict, adj: dict, room: dict) -> tuple[list, list]:
    """What a room does not provide of an adjustment's arrangements, and the notes on the rest."""
    has = d["tt_room_facilities"][f"facilities of {room['id']}"]["provides"]
    lacking, notes = [], []
    for a in adj["arrangements"]:
        if a == "a small room":
            if room["capacity"] > SMALL_ROOM_MOST:
                lacking.append(f"a small room ({room['id']} holds {room['capacity']}, more than {SMALL_ROOM_MOST})")
            elif room["capacity"] == SMALL_ROOM_MOST:
                notes.append(f"{room['id']} holds exactly {SMALL_ROOM_MOST}, which is a small room")
        elif NEEDS[a] is None:
            notes.append(f"{a} asks nothing of the room; the invigilator times it")
        elif NEEDS[a] not in has:
            lacking.append(f"{a} ({room['id']} has no {NEEDS[a]})")
    return lacking, notes


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def ead_or_404(ident: str) -> dict:
        r = d().get("tt_adjustment_lists", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("adjustment list", ident.strip().upper(),
                            "The timetabling system holds no adjustment list with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def exam_of(t: dict, exam_id: str) -> dict:
        return next(x for x in t["exams"] if x["id"] == exam_id)

    def met_another_way(x: dict, adjustment_id: str) -> str:
        other = x.get("other_arrangement")
        if not other or adjustment_id not in other["adjustment_ids"]:
            return ""
        return f" How it is met another way, by {signed_words(other)}: {other['words']}"

    def row(entry: dict, t: dict) -> dict:
        adj = d()["tt_exam_adjustments"][entry["adjustment_id"]]
        stu = student_of(d(), adj["student_id"]) or {}
        x = exam_of(t, entry["exam_id"])
        title = f"{adj['student_id']} {stu.get('name')}"
        head = (f"{adj['student_id']} {stu.get('name')} sits {x['id']} ({x['module_id']}), {x['day']} {x['session']}, "
                f"with {join(adj['arrangements'])}")
        if adj["status"] != "approved":
            return measure(adj["id"], title, "not yet approved",
                           f"{head}; the adjustment is {adj['status']}, so it is not yet due under EAR-3; it is for the disability "
                           "adviser.", adj["id"])
        if not x.get("room_id"):
            return measure(adj["id"], title, "cannot tell",
                           f"{head}; the exam has no room booked, so whether the arrangements are provided cannot be "
                           "told under EAR-4.", f"{adj['id']}, {x['id']}")
        room = d()["tt_rooms"][x["room_id"]]
        where = f"{room['id']} {room['name']}"
        lacking, notes = room_lacks(d(), adj, room)
        tail = f"; {'; '.join(notes)}" if notes else ""
        if lacking:
            return measure(adj["id"], title, "not provided",
                           f"{head}, due under EAR-1. The room booked, {where}, does not provide {join(lacking)}{tail}."
                           + met_another_way(x, adj["id"]),
                           f"{adj['id']}, {x['id']}")
        return measure(adj["id"], title, "provided",
                       f"{head}, due under EAR-1. The room booked, {where}, provides every arrangement{tail}.",
                       f"{adj['id']}, {x['id']}")

    def whole(r: dict) -> dict:
        t = d()["tt_exam_timetables"][r["exam_timetable_id"]]
        measures = [row(e, t) for e in r["entries"]]
        school = school_of(d(), t["school_id"]) or {}
        facts = [("exam timetable", f"{t['id']}, {t['period']}"), ("school", f"{t['school_id']} {school.get('name')}"),
                 ("students with an adjustment", str(len(r["entries"]))), ("status:", r["status"])]
        rooms = sorted({exam_of(t, e["exam_id"]).get("room_id") for e in r["entries"]} - {None})
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            rooms=[{**d()["tt_rooms"][x], "provides": d()["tt_room_facilities"][f"facilities of {x}"]["provides"]}
                   for x in rooms],
            adjustments=[d()["tt_exam_adjustments"][e["adjustment_id"]] for e in r["entries"]],
            decision_note="This read grants no adjustment and books no room: the exams officer arranges the rooms and "
                          "the disability adviser approves adjustments.")}

    @reg(app, "get", "/adjustments/rules", "get_exam_adjustment_rules", "Get the exam adjustment rules",
         "Read the exam adjustment rules EAR-1 to EAR-4, each with its id, title and words. It judges no list.")
    def get_exam_adjustment_rules():
        return listing(list(d().get("tt_adjustment_rules", {}).values()),
                       sentence="The exam adjustment rules are EAR-1 to EAR-4.")

    ead_p = Path(..., description="The adjustment list's id, for example EAD-7301.")

    @reg(app, "get", "/adjustments/{list_id}/review", "get_exam_adjustment_review",
         "Get one adjustment list with every student's arrangements measured",
         "Read one adjustment list whole, in one call. First the list as held: the draft exam timetable and, for each "
         "student with an adjustment, the adjustment's id and the exam the student sits. Then, under "
         "added_by_the_university: the day of the review; the facts the reply opens with (exam timetable, school, students "
         "with an adjustment, status); the rooms booked with what each provides; the adjustments as recorded; and "
         "measures, one for each adjustment in the list's order, each with the student as its title, a standing in the "
         "words of the marks (provided, not provided, not yet approved, cannot tell), a sentence that names the exam, the "
         "arrangements and the room, and a source. A room of exactly 30 is a small room, and extra time asks nothing of "
         "the room. Where the exams officer has said how an adjustment the room does not provide is met another way, the "
         "sentence ends with those words and the standing stays not provided. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_exam_adjustment_review(list_id: str = ead_p):
        return whole(ead_or_404(list_id))

    draft_operations(app, st, path="/adjustments/{list_id}/lists", id_name="list_id", id_example="EAD-7301",
                     record_or_404=ead_or_404, field="list_drafts", label="exam_adjustment_lists",
                     what="exam adjustment arrangement list", list_op="list_exam_adjustment_lists",
                     save_op="save_exam_adjustment_list", for_whom="exams officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a student's adjustment", model_name="ExamAdjustmentList",
                     unchanged="The adjustments and the exam timetable are unchanged; no adjustment is granted or "
                               "changed and no room is booked.")

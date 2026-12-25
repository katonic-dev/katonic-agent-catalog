"""Timetabling: the rooms, the student groups, the timetabling rules TT-1 to TT-6 and the draft timetables, and (in
timetabling_workload) the workload model with each member of staff's allocation.

For a timetable the system measures each rule over its events: the clashes of rooms, staff and groups, the room sizes,
the events that cannot be checked and the kinds of event the rules do not cover. Nothing here changes a timetable.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date
from ..seed_records import school_of, who
from .decisions import decision_rules_read
from .shared import draft_operations, join, measure, plural, received_only, worked

KEY = "timetabling"
TITLE = "Timetabling and workload"
LINE = ("Draft timetables with their events, rooms and student groups, checked against the timetabling rules TT-1 to "
        "TT-6; the workload model and each member of staff's allocation.")

MARKS = ("clear", "clash", "cannot tell", "rules silent")
PROPOSALS = ("for the timetabling officer, the rules do not cover it", "for the timetabling officer, clashes to resolve",
             "for the timetabling officer, events to complete", "for the timetabling officer, no clash found")
DRAFTS = {"review_drafts": "clash_reviews"}
KINDS = ("lecture", "seminar", "laboratory class")
DAYS = ("day 1", "day 2", "day 3", "day 4", "day 5")  # the days of the teaching week

# The parts of the timetabling system after the timetables, each a module with install(app, ctx).
from . import timetabling_adjustments, timetabling_exams, timetabling_workload  # noqa: E402

PARTS: list = [timetabling_workload, timetabling_exams, timetabling_adjustments]


def _overlap(a: dict, b: dict) -> bool:
    return a["day"] == b["day"] and a["start"] < b["end"] and b["start"] < a["end"]


def _when(e: dict) -> str:
    return f"{e['day']} {e['start']} to {e['end']}"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The timetabling system of the simulated university. It holds the rooms with their capacity, the student groups "
        "with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term with "
        "its events. For a timetable one read measures every rule, under added_by_the_university. Beside the timetables "
        "it holds the workload model and each member of staff's allocated hours. The saves are drafts for a named member "
        "of staff: nothing here changes a timetable or an allocation."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def ttb_or_404(ident: str) -> dict:
        t = d().get("tt_timetables", {}).get(ident.strip().upper())
        if t is None:
            raise not_found("timetable", ident.strip().upper(), "The timetabling system holds no timetable with that "
                                                                "id. Nothing else was looked up and nothing was saved.")
        return t

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["tt_rules"][rid]["title"], standing, sentence, source, **facts)

    def complete(e: dict) -> bool:
        return all(e.get(k) for k in ("room_id", "staff_id", "day", "start", "end"))

    def clashes(every, key, what, rid, name_of):
        events = [e for e in every if complete(e)]
        found = []
        for i, a in enumerate(events):
            for b in events[i + 1:]:
                if a.get(key) and a.get(key) == b.get(key) and _overlap(a, b):
                    found.append(f"{name_of(a[key])} is in {a['id']} and {b['id']}, {a['day']} {a['start']} to "
                                 f"{a['end']} and {b['start']} to {b['end']}")
        skipped = len(every) - len(events)
        note = f" {plural(skipped, 'event')} without a room, a member of staff or a time could not be checked." if skipped else ""
        if found:
            return m(rid, "clash", f"{plural(len(found), what + ' clash', what + ' clashes')}: {'; '.join(found)}.{note}",
                     ", ".join(sorted({x.strip(",.") for f in found for x in f.split() if x.startswith("EVT-")})),
                     clashes=len(found))
        backs = [f"{a['id']} and {b['id']}" for i, a in enumerate(events) for b in events[i + 1:]
                 if a.get(key) and a.get(key) == b.get(key) and a["day"] == b["day"]
                 and (a["end"] == b["start"] or b["end"] == a["start"])]
        tail = (f" {join(backs)} follow one another, one starting as the other ends, which is not a clash." if backs else "")
        return m(rid, "clear", f"No {what} clash among the {plural(len(events), 'event')} "
                               f"checked.{tail}{note}", "-")

    def tt4(events):
        over, exact = [], []
        for e in events:
            room, group = d()["tt_rooms"].get(e.get("room_id") or ""), d()["tt_groups"].get(e.get("group_id") or "")
            if not room or not group:
                continue
            if group["size"] > room["capacity"]:
                over.append(f"{e['id']} puts {group['id']} ({group['size']} students) in {room['id']} {room['name']} "
                            f"(capacity {room['capacity']}), {group['size'] - room['capacity']} over")
            elif group["size"] == room["capacity"]:
                exact.append(f"{e['id']} puts {group['id']} ({group['size']} students) in {room['id']}, exactly its "
                             "capacity, which fits")
        if over:
            return m("TT-4", "clash", f"{plural(len(over), 'room too small', 'rooms too small')}: {'; '.join(over)}.",
                     ", ".join(x.split()[0] for x in over))
        return m("TT-4", "clear", "Every room checked holds its group." + (f" {'; '.join(exact)}." if exact else ""), "-")

    def tt5(events):
        lacking = [e for e in events if not complete(e)]
        if lacking:
            words = [f"{e['id']} ({e['course_id']} {e['kind']}, {_when(e)}) has no "
                     f"{join([k.replace('_id', '').replace('staff', 'member of staff') for k in ('room_id', 'staff_id') if not e.get(k)])}"
                     for e in lacking]
            return m("TT-5", "cannot tell", f"{'; '.join(words)}, so it cannot be checked for clashes.",
                     ", ".join(e["id"] for e in lacking))
        return m("TT-5", "clear", f"All {plural(len(events), 'event')} have a room, a member of staff, a day and a time.", "-")

    def tt6(events):
        other = [e for e in events if e["kind"] not in KINDS]
        if other:
            return m("TT-6", "rules silent", f"{'; '.join(e['id'] + ' is a ' + e['kind'] for e in other)}. The rules are "
                                             "written for lectures, seminars and laboratory classes and say nothing of "
                                             "other kinds, so they hold nothing for it.",
                     ", ".join(e["id"] for e in other))
        return m("TT-6", "clear", "Every event is a lecture, a seminar or a laboratory class.", "-")

    def whole(t: dict) -> dict:
        events = t["events"]
        ok = [e for e in events if complete(e)]
        room_name = lambda r: f"{r} {d()['tt_rooms'][r]['name']}"  # noqa: E731
        group_name = lambda g: f"{g} {d()['tt_groups'][g]['name']}"  # noqa: E731
        measures = [clashes(events, "room_id", "room", "TT-1", room_name),
                    clashes(events, "staff_id", "staff", "TT-2", lambda s: who(d(), s)),
                    clashes(events, "group_id", "group", "TT-3", group_name),
                    tt4(ok), tt5(events), tt6(events)]
        school = school_of(d(), t["school_id"]) or {}
        facts = [("school", f"{t['school_id']} {school.get('name')}"), ("term", t["term"]),
                 ("events", str(len(events))), ("status:", t["status"])]
        return {**received_only(t, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            rooms=[d()["tt_rooms"][r] for r in sorted({e["room_id"] for e in events if e.get("room_id")})],
            groups=[d()["tt_groups"][g] for g in sorted({e["group_id"] for e in events if e.get("group_id")})],
            decision_note="The system moves no event and books no room: the timetabling officer decides.")}

    @reg(app, "get", "/rules", "get_timetabling_rules", "Get the timetabling rules, the rooms and the groups",
         "Read the timetabling rules TT-1 to TT-6, each with its id, title and words; the rooms with their capacity; and the "
         "student groups with their size. It judges no timetable.")
    def get_timetabling_rules():
        return listing(list(d().get("tt_rules", {}).values()), rooms=list(d().get("tt_rooms", {}).values()),
                       groups=list(d().get("tt_groups", {}).values()),
                       sentence="The timetabling rules are TT-1 to TT-6.")

    ttb_p = Path(..., description="The timetable's id, for example TTB-5601.")

    @reg(app, "get", "/timetables/{timetable_id}/clash-review", "get_timetable_clash_review",
         "Get one draft timetable with every rule measured",
         "Read one school's draft timetable whole, in one call, with each of TT-1 to TT-6 measured. First the timetable as "
         "held: the school, the term, the status and the events, each with its course, kind, room, member of staff, "
         "student group, day and times. Then, under added_by_the_university: the day of the review; the facts the reply "
         "opens with (school, term, events, status); the rooms and groups it uses; and measures, one for each rule with a "
         "standing in the words of the marks (clear, clash, cannot tell, rules silent), a sentence that names every event "
         "concerned, and a source. An event that starts when another ends does not clash with it, and a group exactly a "
         "room's capacity fits. An event without a room or a member of staff is left out of the clash checks and named "
         "under TT-5. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_timetable_clash_review(timetable_id: str = ttb_p):
        return whole(ttb_or_404(timetable_id))

    draft_operations(app, st, path="/timetables/{timetable_id}/clash-reviews", id_name="timetable_id",
                     id_example="TTB-5601", record_or_404=ttb_or_404, field="review_drafts", label="clash_reviews",
                     what="clash review", list_op="list_timetable_clash_reviews", save_op="save_timetable_clash_review",
                     for_whom="timetabling officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a timetabling rule", model_name="ClashReview",
                     unchanged="The timetable is unchanged; no event is moved and no room is booked.")

    decision_rules_read(app, st, path="/decisions/rules", op="get_timetabling_decision_rules",
                        rule_set="tt_decision_rules", of_what="timetabling")

    for part in PARTS:
        part.install(app, ctx)
    return app

"""Timetabling: the rooms, the student groups, the timetabling rules TT-1 to TT-6 and the draft timetables, and (in
timetabling_workload) the workload model with each member of staff's allocation.

For a timetable the system measures each rule over its events: the clashes of rooms, staff and groups, the room sizes,
the events that cannot be checked and the kinds of event the rules do not cover. The timetabling officer moves an event
of a draft timetable and publishes a timetable, and in timetabling_exams the exams officer changes the booking of an exam.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date
from ..seed_records import school_of, who
from . import decisions as dc
from .shared import StoredModel, draft_operations, join, measure, plural, received_only, worked

KEY = "timetabling"
TITLE = "Timetabling and workload"
LINE = ("Draft timetables with their events, rooms and student groups, checked against the timetabling rules TT-1 to "
        "TT-6; the workload model and each member of staff's allocation.")

MARKS = ("clear", "clash", "cannot tell", "rules silent")
PROPOSALS = ("for the timetabling officer, the rules do not cover it", "for the timetabling officer, clashes to resolve",
             "for the timetabling officer, events to complete", "for the timetabling officer, no clash found")
DRAFTS = {"review_drafts": "clash_reviews"}
PUBLISHED = "published"
KINDS = ("lecture", "seminar", "laboratory class")
DAYS = ("day 1", "day 2", "day 3", "day 4", "day 5")  # the days of the teaching week

# The parts of the timetabling system after the timetables, each a module with install(app, ctx).
from . import timetabling_adjustments, timetabling_exams, timetabling_workload  # noqa: E402

PARTS: list = [timetabling_workload, timetabling_exams, timetabling_adjustments]


CLOCK = r"^([01][0-9]|2[0-3]):[0-5][0-9]$"  # a time of day, 00:00 to 23:59


class EventMove(StoredModel):
    room_id: str | None = Field(None, description="The room to move to, for example RM-102. Leave it out to keep the room.")
    day: Literal[DAYS] | None = Field(None, description=(  # type: ignore[valid-type]
        "The day of the teaching week, day 1 to day 5. Leave it out to keep the day."))
    start: str | None = Field(None, pattern=CLOCK, description="The start as HH:MM, for example 09:00. Leave it out to "
                                                               "keep the start.")
    end: str | None = Field(None, pattern=CLOCK, description="The end as HH:MM, for example 11:00. Leave it out to keep "
                                                             "the end.")
    moved_by: str = Field(..., description="The staff id of the timetabling officer, for example STF-407.")


class Publication(StoredModel):
    draft_version: int = Field(..., ge=1, description="The version of the saved clash review the publication follows.")
    reason_for_other_events: str = Field("", description=(
        "Why the timetable is published with an event of a kind the rules do not cover. Needed where TT-6 is rules "
        "silent, and refused where it is clear."))
    published_by: str = Field(..., description="The staff id of the timetabling officer, for example STF-407.")


def _overlap(a: dict, b: dict) -> bool:
    return a["day"] == b["day"] and a["start"] < b["end"] and b["start"] < a["end"]


def _when(e: dict) -> str:
    return f"{e['day']} {e['start']} to {e['end']}"


def _place(e: dict) -> str:
    return f"{e.get('room_id') or 'no room'}, {_when(e)}"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The timetabling system of the simulated university. It holds the rooms with their capacity, the student groups "
        "with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term with "
        "its events. For a timetable one read measures every rule, under added_by_the_university. Beside the timetables "
        "it holds the workload model and each member of staff's allocated hours, and the exam timetables with the exam "
        "adjustments. The saves are drafts for a named member of staff. Three operations change a record, each in the "
        "name of a member of staff and under the decision rules TDR-1 to TDR-7: the timetabling officer moves an event "
        "and publishes a timetable, and the exams officer changes the booking of an exam. Nothing here changes an "
        "allocation."))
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

    def measures_of(t: dict) -> list:
        events = t["events"]
        ok = [e for e in events if complete(e)]
        room_name = lambda r: f"{r} {d()['tt_rooms'][r]['name']}"  # noqa: E731
        group_name = lambda g: f"{g} {d()['tt_groups'][g]['name']}"  # noqa: E731
        return [clashes(events, "room_id", "room", "TT-1", room_name),
                clashes(events, "staff_id", "staff", "TT-2", lambda s: who(d(), s)),
                clashes(events, "group_id", "group", "TT-3", group_name),
                tt4(ok), tt5(events), tt6(events)]

    def whole(t: dict) -> dict:
        events, measures = t["events"], measures_of(t)
        school = school_of(d(), t["school_id"]) or {}
        facts = [("school", f"{t['school_id']} {school.get('name')}"), ("term", t["term"]),
                 ("events", str(len(events))), ("status:", t["status"])]
        return {**received_only(t, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            rooms=[d()["tt_rooms"][r] for r in sorted({e["room_id"] for e in events if e.get("room_id")})],
            groups=[d()["tt_groups"][g] for g in sorted({e["group_id"] for e in events if e.get("group_id")})],
            decision_note="This read moves no event and books no room: the timetabling officer decides.")}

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
         "under TT-5. Once an event has been moved the timetable carries moves, and once published it carries "
         "publication, each with who did it and when. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_timetable_clash_review(timetable_id: str = ttb_p):
        return whole(ttb_or_404(timetable_id))

    draft_operations(app, st, path="/timetables/{timetable_id}/clash-reviews", id_name="timetable_id",
                     id_example="TTB-5601", record_or_404=ttb_or_404, field="review_drafts", label="clash_reviews",
                     what="clash review", list_op="list_timetable_clash_reviews", save_op="save_timetable_clash_review",
                     for_whom="timetabling officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a timetabling rule", model_name="ClashReview",
                     unchanged="The timetable is unchanged; no event is moved and no room is booked.")

    dc.decision_rules_read(app, st, path="/decisions/rules", op="get_timetabling_decision_rules",
                           rule_set="tt_decision_rules", of_what="timetabling")

    def published(term: str, but: str) -> list:
        """The published timetables of a term, but for the one named."""
        return [t for t in d()["tt_timetables"].values() if t.get("publication") and t["term"] == term and t["id"] != but]

    def shares(e: dict, events: list, of: str = "") -> list:
        """The room, member of staff or student group an event shares with others at overlapping times, in words."""
        found = []
        for o in events:
            if not (o.get("day") and o.get("start") and o.get("end")) or not _overlap(e, o):
                continue
            for rid, key, name in (("TT-1", "room_id", lambda r: f"{r} {d()['tt_rooms'][r]['name']}"),
                                   ("TT-2", "staff_id", lambda s: who(d(), s)),
                                   ("TT-3", "group_id", lambda g: f"{g} {d()['tt_groups'][g]['name']}")):
                if e.get(key) and e[key] == o.get(key):
                    found.append((rid, f"{name(e[key])} is in {o['id']}{of}, {_when(o)}"))
        return found

    @reg(app, "post", "/timetables/{timetable_id}/events/{event_id}/move", "move_timetable_event",
         "Move an event of a draft timetable (change)",
         "Give one event of a draft timetable another room, day, start or end, in the name of the timetabling officer. What "
         "is left out stays as it is. The timetable keeps each move under moves, with the place before and after. A clash "
         "between other events does not stop it, and an event that starts when another ends does not clash. A refusal gives "
         "the reason and changes nothing. 404: a timetable, an event in it, a room or a member of staff not held. 422: "
         "moved_by or room_id blank, none of room_id, day, start and end given, a time not written HH:MM, or an end that is "
         "not after the start. 409: the person is not the timetabling officer (TDR-1); the timetable is published (TDR-5); "
         "the event is in that place already; the room, the member of staff or the student group of the event would be in "
         "another event at an overlapping time, in this timetable or in a published one of the same term (TT-1 to TT-3, "
         "TDR-2); the room does not hold the group (TT-4).")
    def move_timetable_event(body: EventMove, timetable_id: str = ttb_p,
                             event_id: str = Path(..., description="The event's id, for example EVT-60203.")):
        with st.lock:
            t = ttb_or_404(timetable_id)
            ident = event_id.strip().upper()
            e = next((x for x in t["events"] if x["id"] == ident), None)
            if e is None:
                raise not_found("event", ident, f"{t['id']} holds {join(x['id'] for x in t['events'])}. {dc.NOTHING}")
            if body.room_id is not None and not dc.said(body.room_id):
                raise dc.not_valid("room_id is blank. Give the id of a room, or leave it out to keep the room.")
            if all(v is None for v in (body.room_id, body.day, body.start, body.end)):
                raise dc.not_valid("Nothing to change is given. Give a room_id, a day, a start or an end.")
            person = dc.named_staff(d(), body.moved_by, field="moved_by", act="moves an event",
                                    roles=dc.roles_of(d(), "tt_decision_rules", "move_timetable_event"))
            new_room = dc.said(body.room_id).upper()
            if new_room and new_room not in d()["tt_rooms"]:
                raise not_found("room", new_room, f"The rooms are {join(d()['tt_rooms'])}. {dc.NOTHING}")
            if t.get("publication"):
                raise dc.refused(f"TDR-5: {t['id']} was published by {dc.signed_words(t['publication'])}, and a published "
                                 "timetable is not changed.")
            then = {**e, "room_id": new_room or e.get("room_id"), "day": body.day or e["day"],
                    "start": body.start or e["start"], "end": body.end or e["end"]}
            if then["end"] <= then["start"]:
                raise dc.not_valid(f"The end, {then['end']}, is not after the start, {then['start']}.")
            if then == e:
                raise dc.refused(f"{e['id']} is in that place already: {_place(e)}.")
            found = shares(then, [x for x in t["events"] if x is not e])
            for other in published(t["term"], t["id"]):
                found += shares(then, other["events"], f" of {other['id']}, which is published")
            room, group = d()["tt_rooms"].get(then["room_id"] or ""), d()["tt_groups"][e["group_id"]]
            if room and group["size"] > room["capacity"]:
                found.append(("TT-4", f"{group['id']} has {plural(group['size'], 'student')} and {room['id']} {room['name']} "
                                      f"holds {room['capacity']}, {group['size'] - room['capacity']} too few"))
            if found:
                raise dc.refused(f"{e['id']} cannot be moved to {_place(then)} under TDR-2. "
                                 + " ".join(f"{rid}: {words}." for rid, words in found))
            places = ("room_id", "day", "start", "end")
            note = dc.signed(st, person, event_id=e["id"], before={k: e.get(k) for k in places},
                             after={k: then[k] for k in places})
            message = f"{e['id']} is moved by {dc.signed_words(note)}, from {_place(e)} to {_place(then)}."
            if not then["room_id"]:
                message += " It still has no room."
            e.update(then)
            t.setdefault("moves", []).append(note)
            st.save()
            return dc.applied(message, timetable_id=t["id"], event=dict(e),
                              standing_by_item={x["item"]: x["standing"] for x in measures_of(t)})

    @reg(app, "post", "/timetables/{timetable_id}/publication", "publish_timetable",
         "Publish a draft timetable (change)",
         "Publish one school's draft timetable for its term, in the name of the timetabling officer, on a saved clash "
         "review. The status goes to published, the timetable keeps who published it and when, and its events cannot "
         "be moved. A refusal gives the reason and publishes nothing. 404: a timetable or a member of staff not held. "
         "422: published_by blank. 409: the person is not the timetabling officer (TDR-1); the timetable is published "
         "already; the draft version is not saved, or does not agree with the records: a mark that differs, a rule with no "
         "row, or a row about nothing the records measure; a rule finds a clash "
         "(TT-1 to TT-4) or an event is not complete (TT-5); the timetable holds an event of a kind the rules do not cover "
         "and reason_for_other_events is blank (TT-6), or that reason is given where there is no such event (TDR-3); the "
         "school has another published timetable for the term (TDR-3); a room, a member of staff or a student group is in "
         "an event of another published timetable of the term at an overlapping time (TDR-4).")
    def publish_timetable(body: Publication, timetable_id: str = ttb_p):
        nothing = "Nothing was published."
        with st.lock:
            t = ttb_or_404(timetable_id)
            person = dc.named_staff(d(), body.published_by, field="published_by", act="publishes a timetable",
                                    roles=dc.roles_of(d(), "tt_decision_rules", "publish_timetable"), nothing=nothing)
            dc.only_once(t.get("publication"), f"{t['id']} was published", nothing)
            draft = dc.saved_draft(t, "review_drafts", body.draft_version, "clash review", nothing)
            measures = measures_of(t)
            dc.draft_agrees(draft, measures, "clash review", nothing=nothing)
            reason = dc.said(body.reason_for_other_events)
            faults = [f"{x['item']}: {x['sentence']}" for x in measures if x["standing"] in ("clash", "cannot tell")]
            silent = next((x for x in measures if x["standing"] == "rules silent"), None)
            if silent and not reason:
                faults.append(f"{silent['item']}: {silent['sentence']} The timetabling officer says in "
                              "reason_for_other_events why the timetable is published with it (TDR-3).")
            if reason and not silent:
                faults.append(f"TDR-3: reason_for_other_events is for an event of a kind the rules do not cover, and "
                              f"{t['id']} holds none. Leave it out.")
            others = published(t["term"], t["id"])
            school = school_of(d(), t["school_id"]) or {}
            faults += [f"TDR-3: {t['school_id']} {school.get('name')} has a published timetable for the {t['term']}, "
                       f"{o['id']}." for o in others if o["school_id"] == t["school_id"]]
            faults += [f"TDR-4: {words}, at a time that overlaps {e['id']}, {_when(e)}." for e in t["events"] for o in others
                       for _, words in shares(e, o["events"], f" of {o['id']}, which is published")]
            if faults:
                raise dc.refused(f"{t['id']} cannot be published. {' '.join(faults)}", nothing)
            facts = {"reason_for_other_events": reason} if silent else {}
            t["publication"] = note = dc.signed(st, person, draft_version=body.draft_version, **facts)
            t["status"] = PUBLISHED
            st.save()
            return dc.applied(f"{t['id']}, the {t['term']} timetable of {t['school_id']} {school.get('name')}, is published by "
                              f"{dc.signed_words(note)}, on version {body.draft_version} of the clash review.",
                              timetable_id=t["id"], timetable=received_only(t, DRAFTS))

    for part in PARTS:
        part.install(app, ctx)
    return app

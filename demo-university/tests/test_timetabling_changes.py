"""The changes of the timetabling system, held to the Decisions part of its scenario page: an event moved, a timetable
published and the booking of an exam changed."""
import copy

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from uni_demo.app import create_app
from uni_demo.seed_common import long_date

BLANKS = ["", "   ", "\t\n", "\u00a0", "\u200b \ufeff", "\u3164", "\u2800 \u115f\u1160", "\uffa0", "\u0301 \ufe0f"]
# Every kind of day: a month end, 1 January, weekends, public holidays, 29 February, the first days of April, year ends.
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-01-31", "2027-03-09", "2027-04-01", "2027-04-04", "2027-06-22",
         "2027-11-30", "2028-02-29", "2028-03-01", "2028-04-02", "2028-07-15", "2028-12-31"]


class Timetabling:
    """The calls of the three changes, each with what a correct call holds, so that a test says only what differs."""

    def __init__(self, client, store):
        self.c, self.st = client, store

    def get(self, path):
        r = self.c.get("/timetabling" + path, headers=H)
        assert r.status_code == 200, r.text
        return r.json()

    def post(self, path, body):
        return self.c.post("/timetabling" + path, headers=H, json=body)

    def save(self, ident, **wrong):
        """Save the draft an agent would: one row for each rule, its mark the standing, except the marks in wrong."""
        measures = self.get(f"/timetables/{ident}/clash-review")["added_by_the_university"]["measures"]
        rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
                 "mark": wrong.get(m["item"].replace("-", "_"), m["standing"])} for m in measures]
        r = self.post(f"/timetables/{ident}/clash-reviews",
                      {"rows": rows, "proposal": "for the timetabling officer, no clash found"})
        assert r.status_code == 200, r.text
        return r.json()["draft"]["version"]

    def move(self, timetable, event, **body):
        return self.post(f"/timetables/{timetable}/events/{event}/move", {"moved_by": "STF-407", **body})

    def publish(self, ident, **body):
        return self.post(f"/timetables/{ident}/publication", {"draft_version": 1, "published_by": "STF-407", **body})

    def book(self, timetable, exam, **body):
        return self.post(f"/exams/{timetable}/exams/{exam}/booking", {"changed_by": "STF-417", **body})

    def clashes(self, ident):
        return self.get(f"/timetables/{ident}/clash-review")["added_by_the_university"]["standing_by_item"]

    def exams(self, ident):
        return self.get(f"/exams/{ident}/review")["added_by_the_university"]["standing_by_item"]

    def adjustments(self, ident):
        return {m["item"]: m for m in self.get(f"/adjustments/{ident}/review")["added_by_the_university"]["measures"]}


@pytest.fixture()
def tt(app):
    with TestClient(app) as client:
        yield Timetabling(client, app.state.ctx.store)


def refused(tt, call, status=409, *words, ending="Nothing was changed."):
    """Make the call, and check that it is refused with these words and that no record is any different."""
    before, counters = copy.deepcopy(tt.st.data), dict(tt.st.counters)
    r = call()
    assert r.status_code == status, r.text
    body = r.json()
    assert body["applied"] is False and body["detail"].endswith(ending), body
    for w in words:
        assert w in body["detail"], (w, body["detail"])
    assert tt.st.data == before and tt.st.counters == counters
    return body["detail"]


def unpublished(tt, call, *words, status=409):
    return refused(tt, call, status, *words, ending="Nothing was published.")


def done(r):
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


# ------------------------------------------------------------------ moving an event
def test_evt_60203_moves_to_a_room_where_another_event_ends_as_it_starts(tt):
    body = done(tt.move("ttb-5602 ", " evt-60203", room_id=" rm-102 "))
    assert body["message"] == ("EVT-60203 is moved by STF-407 Petronella Ashby on 30 Nov 2026, from RM-104, day 2 10:00 to "
                               "11:00 to RM-102, day 2 10:00 to 11:00.")
    assert set(body["standing_by_item"].values()) == {"clear"} and set(tt.clashes("TTB-5602").values()) == {"clear"}
    held = tt.get("/timetables/TTB-5602/clash-review")
    assert held["events"][2]["room_id"] == "RM-102" and held["status"] == "draft, not published"
    assert held["moves"] == [{"by": "STF-407", "name": "Petronella Ashby", "role": "timetabling officer", "on": TODAY,
                              "event_id": "EVT-60203",
                              "before": {"room_id": "RM-104", "day": "day 2", "start": "10:00", "end": "11:00"},
                              "after": {"room_id": "RM-102", "day": "day 2", "start": "10:00", "end": "11:00"}}]
    refused(tt, lambda: tt.move("TTB-5602", "EVT-60203", room_id="RM-102"), 409, "in that place already")


def test_evt_60302_is_not_moved_onto_its_teacher_and_clears_both_clashes_elsewhere(tt):
    refused(tt, lambda: tt.move("TTB-5603", "EVT-60302", day="day 1", start="09:00", end="11:00"), 409, "TDR-2",
            "TT-2: STF-422", "EVT-60301, day 1 09:00 to 11:00")
    done(tt.move("TTB-5603", "EVT-60302", day="Day 2", start="13:00", end="15:00"))
    assert set(tt.clashes("TTB-5603").values()) == {"clear"}


def test_evt_60402_needs_a_room_that_holds_its_group(tt):
    refused(tt, lambda: tt.move("TTB-5604", "EVT-60402", room_id="RM-102"), 409,
            "TT-4: GRP-31 has 60 students and RM-102 Seminar Room 2.04 holds 30, 30 too few.")
    done(tt.move("TTB-5604", "EVT-60402", room_id="RM-101"))
    assert tt.clashes("TTB-5604")["TT-5"] == "clear"


def test_a_group_exactly_the_capacity_fits_and_one_more_does_not(tt):
    tt.st.data["tt_groups"]["GRP-13"]["size"] = 31
    refused(tt, lambda: tt.move("TTB-5601", "EVT-60104", room_id="RM-104"), 409, "1 too few")
    tt.st.data["tt_groups"]["GRP-13"]["size"] = 30
    done(tt.move("TTB-5601", "EVT-60104", room_id="RM-104"))


def test_one_minute_of_overlap_is_a_clash_and_none_is_not(tt):
    refused(tt, lambda: tt.move("TTB-5601", "EVT-60102", start="10:59"), 409, "TT-1: RM-101", "TT-3: GRP-11", "EVT-60101")
    done(tt.move("TTB-5601", "EVT-60102", start="11:01"))
    done(tt.move("TTB-5601", "EVT-60102", start="11:00"))


def test_a_clash_between_other_events_does_not_stop_a_move(tt):
    done(tt.move("TTB-5602", "EVT-60204", start="14:00", end="15:00"))
    assert tt.clashes("TTB-5602")["TT-1"] == "clash"


def test_an_event_without_a_room_still_holds_its_teacher_and_its_group(tt):
    refused(tt, lambda: tt.move("TTB-5604", "EVT-60403", day="day 3", start="11:00", end="13:00"), 409, "TT-2: STF-426",
            "TT-3: GRP-31", "EVT-60402")
    assert done(tt.move("TTB-5604", "EVT-60402", start="09:00"))["message"].endswith("It still has no room.")


def test_a_move_is_held_against_a_published_timetable_and_not_against_a_draft(tt):
    done(tt.move("TTB-5605", "EVT-60503", room_id="RM-101", day="day 1", start="09:00", end="10:00"))  # as in TTB-5601
    done(tt.move("TTB-5605", "EVT-60503", room_id="RM-104", day="day 4", start="10:00", end="11:00"))
    tt.save("TTB-5601")
    done(tt.publish("TTB-5601"))
    refused(tt, lambda: tt.move("TTB-5605", "EVT-60503", room_id="RM-101", day="day 1", start="09:00", end="10:00"), 409,
            "EVT-60101 of TTB-5601, which is published")


@pytest.mark.parametrize("body, status, words", [
    ({}, 422, "Nothing to change is given"),
    ({"room_id": None, "day": None}, 422, "Nothing to change is given"),
    ({"room_id": "RM-199"}, 404, "No room with id RM-199. The rooms are RM-101"),
    ({"room_id": "R" * 5000}, 404, "No room"),
    ({"start": "11:00"}, 422, "The end, 11:00, is not after the start, 11:00."),
    ({"start": "13:00", "end": "09:00"}, 422, "is not after"),
    ({"day": "day 2", "room_id": "RM-104"}, 409, "in that place already"),
    ({"room_id": "RM-102", "moved_by": "STF-417"}, 409, "Merryn Falk holds the role of exams officer. The timetabling officer"),
    ({"room_id": "RM-102", "moved_by": "STF-499"}, 404, "No member of staff"),
])
def test_a_move_that_cannot_be_made(tt, body, status, words):
    refused(tt, lambda: tt.move("TTB-5602", "EVT-60203", **body), status, words)


# ------------------------------------------------------------------ publishing a timetable
def test_ttb_5601_is_published_once_and_is_not_changed_after(tt):
    unpublished(tt, lambda: tt.publish("TTB-5601"), "No clash review is saved on TTB-5601")
    tt.save("TTB-5601")
    unpublished(tt, lambda: tt.publish("TTB-5601", reason_for_other_events="A visit."), "holds none")
    was = tt.st.counts()["draft timetables"]
    body = done(tt.publish("TTB-5601"))
    assert body["message"] == ("TTB-5601, the spring term 2027 timetable of SCL-11 School of Engineering and Computing, is "
                               "published by STF-407 Petronella Ashby on 30 Nov 2026, on version 1 of the clash review.")
    held = tt.get("/timetables/TTB-5601/clash-review")
    assert held["status"] == "published" and held["publication"]["draft_version"] == 1
    assert {"label": "status:", "value": "published"} in held["added_by_the_university"]["facts"]
    assert tt.st.counts()["draft timetables"] == was - 1
    unpublished(tt, lambda: tt.publish("TTB-5601"), "TTB-5601 was published by STF-407 Petronella Ashby on 30 Nov 2026")
    refused(tt, lambda: tt.move("TTB-5601", "EVT-60104", room_id="RM-104"), 409, "TDR-5")


def test_ttb_5602_is_published_after_the_move_on_a_new_review(tt):
    tt.save("TTB-5602")
    unpublished(tt, lambda: tt.publish("TTB-5602"), "TT-1", "EVT-60202 and EVT-60203")
    done(tt.move("TTB-5602", "EVT-60203", room_id="RM-102"))
    unpublished(tt, lambda: tt.publish("TTB-5602"), "Version 1 marks TT-1 clash; the records show clear.")
    assert tt.save("TTB-5602") == 2
    done(tt.publish("TTB-5602", draft_version=2))


def test_a_draft_with_a_wrong_mark_is_refused(tt):
    tt.save("TTB-5602", TT_1="clear")
    unpublished(tt, lambda: tt.publish("TTB-5602"), "Version 1 marks TT-1 clear; the records show clash.")


def test_ttb_5603_is_refused_with_its_clashes_gone_as_the_school_has_its_timetable(tt):
    tt.save("TTB-5601")
    done(tt.publish("TTB-5601"))
    refused(tt, lambda: tt.move("TTB-5603", "EVT-60302", start="12:00", end="09:00"), 422, "is not after")
    done(tt.move("TTB-5603", "EVT-60302", day="day 2", start="13:00", end="15:00"))
    assert set(tt.clashes("TTB-5603").values()) == {"clear"}
    tt.save("TTB-5603")
    unpublished(tt, lambda: tt.publish("TTB-5603"), "TDR-3: SCL-11", "TTB-5601")


def test_ttb_5604_lacks_a_room_and_then_shares_one_with_the_published_timetable(tt):
    tt.save("TTB-5601")
    done(tt.publish("TTB-5601"))
    tt.save("TTB-5604")
    unpublished(tt, lambda: tt.publish("TTB-5604"), "TT-5: EVT-60402", "TDR-4")
    done(tt.move("TTB-5604", "EVT-60402", room_id="RM-101"))
    assert set(tt.clashes("TTB-5604").values()) == {"clear"}
    tt.save("TTB-5604")
    said = unpublished(tt, lambda: tt.publish("TTB-5604", draft_version=2),
                       "TDR-4: RM-101 Hartwell Lecture Theatre is in EVT-60101 of TTB-5601, which is published, day 1 09:00 to "
                       "11:00, at a time that overlaps EVT-60401")
    assert "TT-5" not in said
    done(tt.move("TTB-5604", "EVT-60401", room_id="RM-105"))
    tt.save("TTB-5604")
    done(tt.publish("TTB-5604", draft_version=3))


def test_another_term_and_another_school_do_not_stop_a_publication(tt):
    tt.save("TTB-5601")
    done(tt.publish("TTB-5601"))
    tt.st.data["tt_timetables"]["TTB-5601"]["term"] = "spring term 2020"
    done(tt.move("TTB-5604", "EVT-60402", room_id="RM-101"))
    tt.save("TTB-5604")
    done(tt.publish("TTB-5604"))


def test_ttb_5605_needs_the_reason_for_its_studio_session(tt):
    tt.save("TTB-5605")
    for blank in BLANKS:
        unpublished(tt, lambda: tt.publish("TTB-5605", reason_for_other_events=blank), "TT-6: EVT-60502 is a studio session")
    done(tt.publish("TTB-5605", reason_for_other_events=" The studio is taught weekly. "))
    note = tt.get("/timetables/TTB-5605/clash-review")["publication"]
    assert note["reason_for_other_events"] == "The studio is taught weekly."


# ------------------------------------------------------------------ changing the booking of an exam
def test_exm_72042_gets_the_one_room_that_holds_it_and_has_a_rest_area(tt):
    refused(tt, lambda: tt.book("EXS-7204", "EXM-72042", room_id="RM-104"), 409, "ECR-3", "60 students", "30 too few")
    refused(tt, lambda: tt.book("EXS-7204", "EXM-72042", room_id="RM-101"), 409, "TDR-7", "EAJ-7331 of STU-24006",
            "RM-101 has no rest area")
    body = done(tt.book("exs-7204", "exm-72042 ", room_id="rm-105"))
    assert body["message"] == ("EXM-72042 is changed by STF-417 Merryn Falk on 30 Nov 2026, from no room, exam day 5 "
                               "afternoon to RM-105, exam day 5 afternoon.")
    assert tt.exams("EXS-7204")["ECR-4"] == "clear" and tt.adjustments("EAD-7303")["EAJ-7331"]["standing"] == "provided"
    held = tt.get("/exams/EXS-7204/review")["booking_changes"]
    assert [(c["exam_id"], c["before"]["room_id"], c["after"]["room_id"]) for c in held] == [("EXM-72042", None, "RM-105")]
    refused(tt, lambda: tt.book("EXS-7204", "EXM-72042", room_id="RM-105"), 409, "booked as asked already")


def test_exm_72051_finds_rm_101_taken_by_another_school(tt):
    refused(tt, lambda: tt.book("EXS-7205", "EXM-72051", room_id="RM-101"), 409, "TDR-6", "EXM-72032 (MOD-303, EXS-7203)")
    done(tt.book("EXS-7205", "EXM-72051", room_id="RM-105"))
    assert set(tt.exams("EXS-7205").values()) == {"clear"}
    assert tt.adjustments("EAD-7304")["EAJ-7341"]["standing"] == "not yet approved"


def test_exm_72033_is_booked_with_the_words_of_the_exams_officer(tt):
    for blank in BLANKS:
        refused(tt, lambda: tt.book("EXS-7203", "EXM-72033", room_id="RM-105", other_arrangement=blank), 409, "TDR-7",
                "EAJ-7321 of STU-24010 needs a computer (RM-105 has no computers)")
    words = "A laptop is set up at the desk of STU-24010."
    done(tt.book("EXS-7203", "EXM-72033", room_id="RM-105", other_arrangement=words))
    assert tt.exams("EXS-7203")["ECR-3"] == "clear"
    row = tt.adjustments("EAD-7302")["EAJ-7321"]
    assert row["standing"] == "not provided"
    assert row["sentence"].endswith(f"How it is met another way, by STF-417 Merryn Falk on 30 Nov 2026: {words}")
    assert words not in tt.adjustments("EAD-7302")["EAJ-7322"]["sentence"]
    # another day keeps the room and the words; another room drops them
    done(tt.book("EXS-7203", "EXM-72033", day="exam day 5", session="morning"))
    assert words in tt.adjustments("EAD-7302")["EAJ-7321"]["sentence"]
    done(tt.book("EXS-7203", "EXM-72033", room_id="RM-101", other_arrangement="Room 3.12 is kept beside it."))
    sentence = tt.adjustments("EAD-7302")["EAJ-7321"]["sentence"]
    assert words not in sentence and "Room 3.12" in sentence


def test_a_room_that_provides_every_adjustment_takes_the_words_off_the_exam(tt):
    held = next(x for x in tt.st.data["tt_exam_timetables"]["EXS-7203"]["exams"] if x["id"] == "EXM-72033")
    done(tt.book("EXS-7203", "EXM-72033", room_id="RM-105", other_arrangement="A laptop is set up at the desk."))
    assert "other_arrangement" in held
    for group in ("GRP-11", "GRP-12"):
        tt.st.data["tt_groups"][group]["size"] = 20
    tt.st.data["tt_room_facilities"]["facilities of RM-103"]["provides"].append("rest area")
    body = done(tt.book("EXS-7203", "EXM-72033", room_id="RM-103"))
    assert "other_arrangement" not in body["exam"] and "other_arrangement" not in held
    row = tt.adjustments("EAD-7302")["EAJ-7321"]
    assert row["standing"] == "provided" and "another way" not in row["sentence"]


def test_exm_72023_is_not_moved_back_to_back_nor_onto_another_school(tt):
    refused(tt, lambda: tt.book("EXS-7202", "EXM-72023", session="afternoon"), 409, "ECR-2: GRP-22", "EXM-72022")
    said = refused(tt, lambda: tt.book("EXS-7202", "EXM-72023", day="exam day 1", session="afternoon"), 409,
                   "ECR-1: GRP-23", "EXM-72051 (MOD-307, EXS-7205)")
    assert "GRP-22" not in said
    done(tt.book("EXS-7202", "EXM-72023", day="Exam day 3", session="Morning"))
    assert set(tt.exams("EXS-7202").values()) == {"clear"}


def test_a_fault_the_change_does_not_make_does_not_stop_it(tt):
    done(tt.book("EXS-7202", "EXM-72022", room_id="RM-104"))  # its clash with EXM-72023 stays
    assert tt.exams("EXS-7202")["ECR-1"] == "clash"
    done(tt.book("EXS-7203", "EXM-72033", session="afternoon"))  # RM-103 stays too small, and has no rest area
    assert tt.exams("EXS-7203")["ECR-3"] == "over capacity"


def test_candidates_exactly_the_capacity_fit_and_one_more_do_not(tt):
    tt.st.data["tt_groups"]["GRP-13"]["size"] = 31
    refused(tt, lambda: tt.book("EXS-7201", "EXM-72011", room_id="RM-104"), 409, "ECR-3", "1 too few")
    tt.st.data["tt_groups"]["GRP-13"]["size"] = 30
    done(tt.book("EXS-7201", "EXM-72011", room_id="RM-104"))
    assert "exactly 30, which is a small room" in tt.adjustments("EAD-7301")["EAJ-7312"]["sentence"]


@pytest.mark.parametrize("body, status, words", [
    ({}, 422, "Nothing to change is given"),
    ({"other_arrangement": "A laptop."}, 422, "Nothing to change is given"),
    ({"room_id": "RM-199"}, 404, "No room with id RM-199"),
    ({"room_id": "RM-105", "other_arrangement": "A laptop."}, 409, "RM-105 provides every approved adjustment of EXM-72042"),
    ({"day": "exam day 4", "other_arrangement": "A laptop."}, 409, "EXM-72042 has no room"),
    ({"day": "exam day 5"}, 409, "booked as asked already"),
    ({"room_id": "RM-105", "changed_by": "STF-407"}, 409, "Petronella Ashby holds the role of timetabling officer"),
    ({"room_id": "RM-105", "changed_by": "Merryn Falk"}, 404, "No member of staff"),
])
def test_a_booking_that_cannot_be_changed(tt, body, status, words):
    refused(tt, lambda: tt.book("EXS-7204", "EXM-72042", **body), status, words)


def test_an_exam_moved_without_a_room_still_lacks_it(tt):
    assert done(tt.book("EXS-7204", "EXM-72042", day="exam day 4"))["message"].endswith("It still has no room.")
    assert tt.exams("EXS-7204")["ECR-4"] == "cannot tell"


# ------------------------------------------------------------------ all three
def test_a_blank_is_no_member_of_staff_and_no_room(tt):
    tt.save("TTB-5601")
    for b in BLANKS:
        refused(tt, lambda: tt.move("TTB-5602", "EVT-60203", room_id="RM-102", moved_by=b), 422, "moved_by is blank")
        refused(tt, lambda: tt.move("TTB-5602", "EVT-60203", room_id=b), 422, "room_id is blank")
        refused(tt, lambda: tt.book("EXS-7204", "EXM-72042", room_id="RM-105", changed_by=b), 422, "changed_by is blank")
        refused(tt, lambda: tt.book("EXS-7204", "EXM-72042", room_id=b), 422, "room_id is blank")
        unpublished(tt, lambda: tt.publish("TTB-5601", published_by=b), "published_by is blank", status=422)


def test_an_id_not_held_is_a_404(tt):
    refused(tt, lambda: tt.move("TTB-5602", "EVT-60101", room_id="RM-102"), 404, "No event with id EVT-60101. TTB-5602 holds")
    refused(tt, lambda: tt.book("EXS-7204", "EXM-72011", room_id="RM-105"), 404, "No exam with id EXM-72011. EXS-7204 holds")
    for call in (lambda: tt.move("TTB-5699", "EVT-60101", room_id="RM-102"), lambda: tt.publish("TTB-5699"),
                 lambda: tt.book("EXS-7299", "EXM-72011", room_id="RM-105")):
        refused(tt, call, 404, ending="nothing was saved.")


def test_odd_input_is_refused_and_changes_nothing(tt):
    paths = {"/timetables/TTB-5602/events/EVT-60203/move": {"moved_by": "STF-407", "room_id": "RM-102"},
             "/timetables/TTB-5601/publication": {"published_by": "STF-407", "draft_version": 1},
             "/exams/EXS-7204/exams/EXM-72042/booking": {"changed_by": "STF-417", "room_id": "RM-105"}}
    bad = {"room_id": [5, [], {}, True], "day": ["day 0", "day 6", "exam day 6", "", "Monday", 1, []],
           "start": ["9:00", "24:00", "09:00Z", "09:00+01:00", "09:60", "2027-02-30T09:00", "", "09:00\n", "\u0660\u0669:00", 9],
           "end": ["25:00", "11", 10**30], "session": ["evening", "", 3], "draft_version": [0, -1, 1.5, "one", None, 10**400],
           "published_by": [None, 7], "moved_by": [None, 7], "changed_by": [None, ["STF-417"]], "another": [1]}
    tt.save("TTB-5601")
    before = copy.deepcopy(tt.st.data)
    for path, good in paths.items():
        bodies = [[good], "text", 5, None, {}] + [{**good, k: v} for k, values in bad.items() for v in values]
        for body in bodies:
            r = tt.post(path, body)
            assert 400 <= r.status_code < 500 and r.json()["applied"] is False, (path, body, r.text)
            assert tt.st.data == before, (path, body)
    assert tt.publish("TTB-5601", draft_version=10**30).status_code == 409
    assert tt.c.post("/timetabling/timetables/TTB-5601/publication", json=paths["/timetables/TTB-5601/publication"]
                     ).status_code == 401
    assert tt.st.data == before


def test_a_reset_puts_back_all_three(tt):
    start = copy.deepcopy(tt.st.data)
    tt.save("TTB-5601")
    done(tt.publish("TTB-5601"))
    done(tt.move("TTB-5602", "EVT-60203", room_id="RM-102"))
    done(tt.book("EXS-7204", "EXM-72042", room_id="RM-105"))
    assert tt.c.post("/admin/reset/timetabling", headers=H).status_code == 200
    assert tt.st.data == start


@pytest.mark.parametrize("day", DATES)
def test_the_planted_cases_hold_on_every_date(day):
    app = create_app(make_env(UNI_TODAY=day))
    with TestClient(app) as client:
        tt = Timetabling(client, app.state.ctx.store)
        assert f"on {long_date(day)}" in done(tt.move("TTB-5602", "EVT-60203", room_id="RM-102"))["message"]
        assert tt.move("TTB-5603", "EVT-60302", start="09:00", end="11:00").status_code == 409
        done(tt.move("TTB-5603", "EVT-60302", day="day 2", start="13:00", end="15:00"))
        assert tt.move("TTB-5604", "EVT-60402", room_id="RM-102").status_code == 409
        done(tt.move("TTB-5604", "EVT-60402", room_id="RM-101"))
        for ident in ("TTB-5601", "TTB-5602", "TTB-5603", "TTB-5604", "TTB-5605"):
            tt.save(ident)
        done(tt.publish("TTB-5601"))
        done(tt.publish("TTB-5602"))
        assert "TDR-3" in tt.publish("TTB-5603").json()["detail"]
        assert "TDR-4" in tt.publish("TTB-5604").json()["detail"]
        assert "TT-6" in tt.publish("TTB-5605").json()["detail"]
        done(tt.publish("TTB-5605", reason_for_other_events="Taught weekly."))
        for exams, exam, no, words, yes in (
                ("EXS-7204", "EXM-72042", {"room_id": "RM-104"}, "ECR-3", {"room_id": "RM-105"}),
                ("EXS-7205", "EXM-72051", {"room_id": "RM-101"}, "TDR-6", {"room_id": "RM-105"}),
                ("EXS-7203", "EXM-72033", {"room_id": "RM-105"}, "TDR-7",
                 {"room_id": "RM-105", "other_arrangement": "A laptop."}),
                ("EXS-7202", "EXM-72023", {"session": "afternoon"}, "ECR-2", {"day": "exam day 3"})):
            r = tt.book(exams, exam, **no)
            assert r.status_code == 409 and words in r.json()["detail"], (exam, r.text)
            done(tt.book(exams, exam, **yes))

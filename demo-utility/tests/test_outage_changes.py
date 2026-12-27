"""The changes made by staff in the outage system: customers back on supply, phone calls, estimates, and what a send records."""
import copy
import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all
from utility_demo.seed_common import at, long_date
from utility_demo.systems.outage import last_day_to_send

ENGINEER = "STF-208"  # Perrin Ashlock, the control room engineer
BLANKS = ("", " ", "\t", "\u00a0", "\u200b")
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-31", "2027-04-01", "2027-06-19", "2027-10-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-08-31", "2028-11-16", "2028-12-31"]
STEP, CALL, ESTIMATE = "restoration-steps", "phone-calls", "estimates"


class Desk:
    """One client on one utility date. A time is written as HH:MM of that date, or as days ago and HH:MM."""

    def __init__(self, client, today):
        self.client, self.today = client, date.fromisoformat(today)
        self.store = client.app.state.ctx.store

    def at(self, hm, ago=0):
        return at(self.today, ago, hm)

    def get(self, path, status=200):
        answer = self.client.get(f"/outage{path}", headers=H)
        assert answer.status_code == status, answer.text
        return answer.json()

    def post(self, path, body, status=200):
        """A POST. A refusal says that nothing was done, and leaves every record as it was."""
        before = copy.deepcopy(self.store.data) if status != 200 else None
        answer = self.client.post(f"/outage{path}", headers=H, json=body)
        assert answer.status_code == status, answer.text
        if status != 200:
            assert self.store.data == before and answer.json()["applied"] is False
        return answer.json()

    def step(self, oid, hm, n, status=200, **extra):
        body = {"at": hm if "T" in hm else self.at(hm), "action": "Closed by the control room", "customers_restored": n,
                "recorded_by": ENGINEER, **extra}
        return self.post(f"/outages/{oid}/{STEP}", body, status)

    def call(self, oid, uid, hm, status=200, **extra):
        body = {"usage_point_id": uid, "called_at": hm if "T" in hm else self.at(hm), "called_by": ENGINEER, "answered": "yes", **extra}
        return self.post(f"/outages/{oid}/{CALL}", body, status)

    def estimate(self, oid, hm, given, status=200, **extra):
        body = {"estimated_restoration": hm if "T" in hm else self.at(hm), "given_at": given if "T" in given else self.at(given),
                "given_by": ENGINEER, **extra}
        return self.post(f"/outages/{oid}/{ESTIMATE}", body, status)

    def case(self, oid):
        return self.get(f"/outages/{oid}/notice-case")["added_by_the_utility"]

    def rows(self, oid):
        return [(r["usage_point_id"], r["rule_id"], r["standing"]) for r in self.case(oid)["rows"]]

    def timeline(self, oid):
        return self.get(f"/outages/{oid}/timeline")["added_by_the_utility"]

    def draft(self, oid):
        """Save the notices the case asks for, row by row, as the notification agent does."""
        rows = [{"who_is_told": r["who_is_told"], "how": r["how"], "rule_id": r["rule_id"], "last_time_to_send": r["last_time_to_send"],
                 "mark": r["standing"], "template_id": r["template_id"], "notice_text": r["template_text_with_the_values"]}
                for r in self.case(oid)["rows"]]
        return self.post(f"/outages/{oid}/notices", {"rows": rows, "proposal": "for the duty manager to approve and send"})["draft"]

    def send(self, oid, status=200, **extra):
        return self.post(f"/outages/{oid}/notices/send", {"sent_by": "Ines Varga", **extra}, status)


@pytest.fixture(scope="module")
def running():
    with TestClient(create_app(make_env())) as client:
        yield client


@pytest.fixture()
def desk(running):
    assert running.post("/admin/reset", headers=H).status_code == 200
    return Desk(running, TODAY)


def says(answer, *words, end="Nothing was changed."):
    text = answer["detail"]
    assert all(w in text for w in words) and text.endswith(end), text


# ------------------------------------------------------------ customers back on supply
def test_two_steps_restore_out_7001_and_open_its_review(desk):
    first = desk.step("OUT-7001", "09:40", 266, device_id="rec-1211", note=" by remote control ")
    assert (first["kind"], first["status"], first["customers_back"], first["customers_still_off"]) == ("change", "open", 266, 146)
    assert first["restoration_step"] == {
        "at": desk.at("09:40"), "action": "Closed by the control room", "device_id": "REC-1211", "customers_restored": 266,
        "recorded_by": "Perrin Ashlock", "staff_id": ENGINEER, "role": "control room engineer", "recorded_on": TODAY,
        "device_event_id": None, "note": "by remote control"}
    assert desk.get("/outages/OUT-7001")["end"] is None and desk.timeline("OUT-7001")["restored"] is False
    last = desk.step("OUT-7001", "11:45", 146)
    assert (last["status"], last["end"], last["customers_still_off"]) == ("restored", desk.at("11:45"), 0)
    assert "is restored on 30 Nov 2026 at 11:45" in last["message"]
    t = desk.timeline("OUT-7001")
    assert t["customer_minutes_interrupted"] == 87466 == 266 * 168 + 146 * 293 and t["customers_back_agrees_with_customers_affected"] is True
    assert [(g["rule_id"], g["figure"]) for g in t["gaps"]] == [("NR-2", None), ("NR-2", None), (None, 15)]
    assert t["cause_recorded_by_the_crew"] is None and "None" not in json.dumps([r["what_happened"] for r in t["timeline"]])
    assert desk.case("OUT-7001")["rows"] == []
    review = {"rows": [{"what_happened": "REC-1211 locked out.", "mark": "recorded"}],
              "proposal": "for the network operations manager, the records name no cause"}
    assert desk.post("/outages/OUT-7001/reviews", review)["draft"]["version"] == 1
    says(desk.step("OUT-7001", "11:50", 0, 409), "OUT-7001 is restored")


def test_a_step_brings_back_no_more_customers_than_are_off(desk):
    says(desk.step("OUT-7001", "09:40", 413, 409), "412 of the 412 customers of OUT-7001 are still off")
    says(desk.step("OUT-7001", "09:40", 10 ** 30, 409), "still off")
    desk.step("OUT-7001", "09:40", 266)
    says(desk.step("OUT-7001", "09:45", 147, 409), "146 of the 412 customers")
    assert desk.step("OUT-7001", "09:45", 146)["status"] == "restored"


def test_a_step_that_brings_nobody_back_is_recorded_and_the_outage_stays_open(desk):
    assert desk.step("OUT-7001", "08:30", 0, action="FUS-1213 opened", device_id="FUS-1213")["customers_still_off"] == 412


def test_a_step_on_a_restored_a_planned_or_an_uncounted_outage_is_refused(desk):
    says(desk.step("OUT-7004", "09:40", 1, 409), "OUT-7004 is restored")
    says(desk.step("OUT-7005", "09:40", 1, 409), "OUT-7005 is planned")
    for oid in ("OUT-7002", "OUT-7003"):
        says(desk.step(oid, "09:40", 1, 409), f"No device is named on {oid}", "not known")
    assert "OUT-7099" in desk.step("OUT-7099", "09:40", 1, 404)["detail"]


def test_the_time_of_a_step_lies_after_the_start_and_the_last_step_and_not_after_the_utility_date(desk):
    says(desk.step("OUT-7001", "06:51", 1, 409), "before the start of OUT-7001")
    desk.step("OUT-7001", "06:52", 1)
    desk.step("OUT-7001", "09:40", 1)
    says(desk.step("OUT-7001", "09:39", 1, 409), "before the last step on OUT-7001")
    desk.step("OUT-7001", "09:40", 1, action="FUS-1212 closed")
    says(desk.step("OUT-7001", desk.at("00:00", -1), 1, 409), "after the utility date 30 Nov 2026")
    says(desk.step("OUT-7001", "9999-12-31T23:59", 1, 409), "after the utility date")
    desk.step("OUT-7001", "23:59", 409)


def test_the_same_step_sent_again_is_refused_and_a_step_that_differs_is_taken(desk):
    same = {"action": "FUS-1212 closed.", "device_id": "FUS-1212"}
    desk.step("OUT-7001", "09:40", 100, **same)
    says(desk.step("OUT-7001", "09:40", 100, 409, **same), "is already recorded on OUT-7001", "FUS-1212 closed", "09:40")
    says(desk.step("OUT-7001", "09:40", 100, 409, action=" fus-1212  Closed ", device_id="fus-1212"), "already recorded")
    assert len(desk.get("/outages/OUT-7001")["restoration_steps"]) == 1
    desk.step("OUT-7001", "09:40", 99, **same)
    desk.step("OUT-7001", "09:40", 100, action="FUS-1212 closed")
    desk.step("OUT-7001", "09:40", 1, action="FUS-1213 closed", device_id="FUS-1212")
    assert desk.step("OUT-7001", "09:41", 100, **same)["customers_still_off"] == 12
    says(desk.step("OUT-7001", "09:40", 100, 409, **same), "already recorded")


def test_the_last_customers_are_not_back_before_the_last_entry_on_the_record(desk):
    says(desk.step("OUT-7001", "08:04", 412, 409), "before the last entry on the record of OUT-7001, 30 Nov 2026 at 08:05")
    assert desk.step("OUT-7001", "08:05", 412)["status"] == "restored"


def test_the_device_of_a_step_is_one_of_the_outage(desk):
    says(desk.step("OUT-7001", "09:40", 1, 404, device_id="REC-9999"), "no device with id REC-9999")
    says(desk.step("OUT-7001", "09:40", 1, 409, device_id="TX-641"), "not on the path of REC-1211")
    says(desk.step("OUT-7006", "09:40", 1, 409, device_id="WM-805"), "is not the main of OUT-7006, which is WM-804")
    says(desk.step("OUT-7006", "09:40", 1, 404, device_id="REC-1211"), "no water main")
    done = desk.step("OUT-7006", "10:10", 180, device_id="WM-804")
    assert done["status"] == "restored" and desk.timeline("OUT-7006")["customer_minutes_interrupted"] == 180 * 240


# ------------------------------------------------------------ phone calls
def test_an_answered_call_exactly_30_minutes_after_the_start_is_in_time_and_no_call_is_due_after_it(desk):
    done = desk.call("OUT-7001", "up-4105", "07:22")
    assert (done["rule_id"], done["minutes_from_the_start"], done["within_the_term"]) == ("NR-2", 30, True)
    assert done["phone_call"]["called_by"] == "Perrin Ashlock" and "within the 30 minutes" in done["message"]
    assert desk.rows("OUT-7001") == [("UP-4105", "NR-2", "no notice needed"), ("UP-4117", "NR-2", "due now"), (None, "NR-3", "due now")]
    row = desk.case("OUT-7001")["rows"][0]
    assert row["template_id"] is None and row["template_text_with_the_values"] == "" and "30 minutes after the start, within" in row["sentence"]
    says(desk.call("OUT-7001", "UP-4105", "07:40", 409), "already recorded, made on 30 Nov 2026 at 07:22")
    late = desk.call("OUT-7001", "UP-4117", "07:23")
    assert (late["minutes_from_the_start"], late["within_the_term"]) == (31, False)
    desk.step("OUT-7001", "11:30", 412)
    assert [(g["rule_id"], g["figure"]) for g in desk.timeline("OUT-7001")["gaps"]] == [("NR-2", 31)]


def test_a_call_nobody_answered_is_recorded_and_the_call_is_still_owed(desk):
    done = desk.call("OUT-7001", "UP-4105", "07:00", answered="no")
    assert done["within_the_term"] is None and "still owed" in done["message"]
    row = desk.case("OUT-7001")["rows"][0]
    assert row["standing"] == "due now" and row["template_id"] == "TPL-U4" and "The call at 07:00 was not answered" in row["sentence"]
    says(desk.call("OUT-7001", "UP-4105", "07:00", 409), "not after the last call to UP-4105")
    says(desk.call("OUT-7001", "UP-4105", "06:59", 409, answered="no"), "not after the last call")
    desk.call("OUT-7001", "UP-4105", "07:05", answered=False)
    assert "The calls at 07:00 and 07:05 were not answered" in desk.case("OUT-7001")["rows"][0]["sentence"]
    desk.step("OUT-7001", "11:30", 412)
    t = desk.timeline("OUT-7001")
    assert [g["rule_id"] for g in t["gaps"]] == ["NR-2", "NR-2"] and "No answered phone call to UP-4105" in t["gaps"][0]["sentence"]
    assert sum("not answered" in r["what_happened"] for r in t["timeline"]) == 2


def test_an_answered_call_after_one_nobody_answered_meets_the_rule(desk):
    desk.call("OUT-7001", "UP-4105", "07:00", answered="no")
    assert desk.call("OUT-7001", "UP-4105", "07:10", answered="Yes")["within_the_term"] is True
    assert desk.rows("OUT-7001")[0] == ("UP-4105", "NR-2", "no notice needed")


def test_a_call_to_somebody_the_rules_name_no_call_for_is_refused(desk):
    says(desk.call("OUT-7001", "UP-4112", "07:22", 409), "UP-4112", "not behind REC-1211")
    says(desk.call("OUT-7001", "UP-4101", "07:22", 409), "registered neither for life support nor for priority")
    says(desk.call("OUT-7006", "UP-4122", "07:22", 409), "registered neither")
    says(desk.call("OUT-7006", "UP-4105", "07:22", 409), "not among the usage points off supply in OUT-7006")
    says(desk.call("OUT-7001", "UP-4199", "07:22", 404), "no usage point with id UP-4199")
    says(desk.call("OUT-7002", "UP-4109", "07:22", 409), "No device is named on OUT-7002")
    says(desk.call("OUT-7004", "UP-4105", "07:22", 409), "OUT-7004 is restored")
    assert "OUT-7099" in desk.call("OUT-7099", "UP-4105", "07:22", 404)["detail"]


def test_the_time_of_a_call_lies_between_the_start_and_the_end_of_the_utility_date(desk):
    says(desk.call("OUT-7001", "UP-4105", "06:51", 409), "before the start of OUT-7001")
    says(desk.call("OUT-7001", "UP-4105", desk.at("00:00", -1), 409), "after the utility date")
    assert desk.call("OUT-7001", "UP-4105", "06:52")["minutes_from_the_start"] == 0


def test_a_water_priority_customer_is_called_under_nr_5(desk):
    done = desk.call("OUT-7006", "UP-4121", "07:30")
    assert (done["rule_id"], done["within_the_term"]) == ("NR-5", None) and "NR-5 is met" in done["message"]
    assert desk.rows("OUT-7006") == [("UP-4121", "NR-5", "no notice needed"), (None, "NR-4", "due now")]


def test_a_call_about_planned_work_is_recorded_on_the_day_it_is_made(desk):
    says(desk.call("OUT-7005", "UP-4112", desk.at("10:00", 1), 409), "not on the utility date 30 Nov 2026")
    says(desk.call("OUT-7005", "UP-4112", desk.at("09:00", -3), 409), "not on the utility date")
    done = desk.call("OUT-7005", "UP-4112", "10:00")
    assert done["within_the_term"] is False and "27 Nov 2026" in done["message"]
    assert desk.rows("OUT-7005") == [("UP-4112", "NR-1", "term missed"), ("UP-4112", "NR-2", "no notice needed"), (None, "NR-1", "term missed")]
    assert "minutes before the start" in json.dumps(desk.timeline("OUT-7005")) and " -" not in json.dumps(desk.timeline("OUT-7005"))


def test_a_call_may_name_the_saved_set_that_holds_its_text(desk):
    says(desk.call("OUT-7001", "UP-4105", "07:22", 409, draft_version=1), "no saved set of notices with version 1")
    desk.draft("OUT-7001")
    assert desk.call("OUT-7001", "UP-4105", "07:22", draft_version=1)["phone_call"]["draft_version"] == 1


# ------------------------------------------------------------ estimates
def test_an_estimate_60_minutes_from_the_one_customers_were_told_needs_no_update_and_61_does(desk):
    desk.draft("OUT-7001")
    desk.send("OUT-7001")
    done = desk.estimate("OUT-7001", "12:30", "10:00")
    assert (done["moved_minutes_from_the_one_before"], done["notice_due"]) == (60, None)
    assert done["estimate"]["given_by"] == "Perrin Ashlock" and "NR-3 asks for nothing more now" in done["message"]
    assert desk.rows("OUT-7001")[-1] == (None, "NR-3", "no notice needed")
    desk.client.post("/admin/reset/outage", headers=H)
    desk.draft("OUT-7001")
    desk.send("OUT-7001")
    done = desk.estimate("OUT-7001", "12:31", "10:00")
    assert (done["moved_minutes_from_the_one_before"], done["notice_due"]) == (61, "update")
    assert desk.rows("OUT-7001")[-1] == (None, "NR-3", "due now")


def test_a_move_of_one_minute_and_of_none_read_right(desk):
    desk.estimate("OUT-7001", "12:30", "08:20")
    done = desk.estimate("OUT-7001", "12:31", "08:25")
    assert done["moved_minutes_from_the_one_before"] == 1 and "It is 1 minute later than the one before." in done["message"]
    assert ": 1 minute later." in desk.case("OUT-7001")["estimates_worked_out"][-1]["sentence"]
    assert "It is 1 minute earlier than the one before." in desk.estimate("OUT-7001", "12:30", "08:30")["message"]
    done = desk.estimate("OUT-7001", "12:30", "08:35")
    assert done["moved_minutes_from_the_one_before"] == 0 and "It is the same as the one before." in done["message"]
    assert "given again at 08:35, the same as the one before" in desk.case("OUT-7001")["estimates_worked_out"][-1]["sentence"]
    assert "1 minute after the start" in desk.call("OUT-7001", "UP-4105", "06:53")["message"]
    desk.step("OUT-7001", "12:31", 412)
    whole = json.dumps([desk.case("OUT-7001"), desk.timeline("OUT-7001")])
    assert " 1 minutes" not in whole and " 0 minutes later" not in whole and "came back at 12:31, 1 minute after the estimate" in whole


def test_a_long_move_in_two_short_ones_still_asks_for_an_update(desk):
    desk.draft("OUT-7001")
    desk.send("OUT-7001")
    assert desk.estimate("OUT-7001", "12:20", "10:00")["notice_due"] is None
    done = desk.estimate("OUT-7001", "13:10", "11:00")
    assert (done["moved_minutes_from_the_one_before"], done["notice_due"]) == (50, "update") and "100 minutes from 11:30" in done["message"]
    case = desk.case("OUT-7001")
    assert "asks for an update" in case["estimates_worked_out"][-1]["sentence"] and case["rows"][-1]["standing"] == "due now"


def test_a_small_move_does_not_hide_an_update_that_was_never_sent(desk):
    done = desk.estimate("OUT-7001", "11:35", "09:00")
    assert (done["moved_minutes_from_the_one_before"], done["notice_due"]) == (5, "update") and "125 minutes from 09:30" in done["message"]


def test_a_set_saved_before_the_estimate_moved_does_not_count_as_the_update(desk):
    desk.draft("OUT-7001")
    desk.estimate("OUT-7001", "13:00", "10:00")
    desk.send("OUT-7001")
    assert desk.get("/outages/OUT-7001")["notices_sent"][-1]["estimated_restoration"] == desk.at("11:30")
    assert desk.rows("OUT-7001")[-1] == (None, "NR-3", "due now")


def test_a_first_estimate_moves_the_area_row_from_nr_4_to_nr_3(desk):
    assert desk.rows("OUT-7006")[-1] == (None, "NR-4", "due now")
    done = desk.estimate("OUT-7006", "12:00", "08:30", next_update_at=desk.at("10:30"))
    assert done["moved_minutes_from_the_one_before"] is None and done["notice_due"] == "first notice"
    assert done["next_update_at"] == desk.at("10:30") == desk.get("/outages/OUT-7006")["next_update_at"]
    assert desk.rows("OUT-7006")[-1] == (None, "NR-3", "due now")


def test_customers_told_of_no_restoration_time_get_one_once_an_estimate_is_held(desk):
    desk.draft("OUT-7006")
    desk.send("OUT-7006")
    assert desk.rows("OUT-7006")[-1] == (None, "NR-4", "no notice needed")
    assert desk.estimate("OUT-7006", "12:00", "08:30")["notice_due"] == "first notice"


def test_an_estimate_the_record_does_not_allow_is_refused(desk):
    says(desk.estimate("OUT-7004", "12:00", "10:00", 409), "OUT-7004 is restored")
    says(desk.estimate("OUT-7005", "12:00", "10:00", 409), "OUT-7005 is planned")
    says(desk.estimate("OUT-7001", "09:59", "10:00", 409), "before the time the estimate is given")
    says(desk.estimate("OUT-7001", "12:00", "08:04", 409), "before the last estimate on OUT-7001")
    says(desk.estimate("OUT-7001", "11:30", "08:05", 409), "already recorded")
    says(desk.estimate("OUT-7006", "12:00", "06:09", 409), "before the start of OUT-7006")
    says(desk.estimate("OUT-7001", desk.at("12:00", -1), desk.at("00:00", -1), 409), "after the utility date")
    says(desk.estimate("OUT-7001", desk.at("10:01", -14), "10:00", 409), "more than 14 days")
    says(desk.estimate("OUT-7001", "12:00", "10:00", 409, next_update_at=desk.at("09:59")), "The next update")
    assert "OUT-7099" in desk.estimate("OUT-7099", "12:00", "10:00", 404)["detail"]
    desk.step("OUT-7001", "09:40", 266)
    says(desk.estimate("OUT-7001", "12:00", "09:39", 409), "before the last restoration step")
    desk.estimate("OUT-7001", "09:40", "09:40")
    says(desk.estimate("OUT-7001", "09:40", "09:40", 409), "already recorded")
    desk.estimate("OUT-7001", desk.at("10:00", -14), "10:00")


# ------------------------------------------------------------ what a send records
def test_a_send_feeds_the_notice_case(desk):
    desk.draft("OUT-7001")
    sent = desk.send("OUT-7001")
    assert sent["sent"]["notice_count"] == 3 and sent["sent"]["written_notices_recorded"] == 1
    o = desk.get("/outages/OUT-7001")
    assert len(o["notices_sent"]) == 2 and o["phone_calls"] == []
    assert o["notices_sent"][-1] == {"sent_at": desk.at("08:05"), "rule_id": "NR-3", "template_id": "TPL-U1",
                                     "channel": "each customer's chosen channel", "customers": 410,
                                     "what": "Notice with the estimate of 11:30.", "estimated_restoration": desk.at("11:30")}
    assert desk.rows("OUT-7001") == [("UP-4105", "NR-2", "due now"), ("UP-4117", "NR-2", "due now"), (None, "NR-3", "no notice needed")]


@pytest.mark.parametrize("oid, customers, left", [
    ("OUT-7005", [1, 37], [("UP-4112", "NR-1", "no notice needed"), ("UP-4112", "NR-2", "term missed"), (None, "NR-1", "no notice needed")]),
    ("OUT-7006", [179], [("UP-4121", "NR-5", "due now"), (None, "NR-4", "no notice needed")]),
    ("OUT-7008", [61], [(None, "NR-1", "no notice needed")])])
def test_a_send_on_the_other_kinds_of_outage(desk, oid, customers, left):
    desk.draft(oid)
    desk.send(oid)
    assert [n["customers"] for n in desk.get(f"/outages/{oid}")["notices_sent"]] == customers and desk.rows(oid) == left
    if oid == "OUT-7005":
        assert "after the last day, 27 Nov 2026, so the term was missed" in desk.case(oid)["rows"][0]["sentence"]
        assert desk.case(oid)["rule_measures"][0]["term_missed"] is True
    if oid == "OUT-7008":
        assert "inside the term, whose last day is 4 Dec 2026" in desk.case(oid)["rows"][0]["sentence"]


def one_notice(desk, oid, who, rule, template):
    """Save and send a set of one written notice."""
    row = {"who_is_told": who, "how": "text message", "rule_id": rule, "mark": "due now", "template_id": template, "notice_text": "Supply is off."}
    desk.post(f"/outages/{oid}/notices", {"rows": [row], "proposal": "for the duty manager to approve and send"})
    desk.send(oid)
    return desk.get(f"/outages/{oid}")["notices_sent"][-1]


def test_a_notice_to_one_customer_leaves_the_area_notice_due(desk):
    for oid, who, rule, template in (("OUT-7001", "UP-4101", "NR-3", "TPL-U1"), ("OUT-7006", "UP-4122", "NR-4", "TPL-U2")):
        before = desk.rows(oid)
        assert before[-1] == (None, rule, "due now")
        note = one_notice(desk, oid, f"{who} the customer who asked", rule, template)
        assert (note["usage_point_id"], note["customers"]) == (who, 1) and desk.rows(oid) == before
        desk.draft(oid)
        desk.send(oid)
        assert desk.rows(oid)[-1] == (None, rule, "no notice needed")
    assert "to 1 customer by" in json.dumps(desk.timeline("OUT-7001"))


@pytest.mark.parametrize("oid, rule, uid", [("OUT-7001", "NR-3", "UP-4101"), ("OUT-7005", "NR-1", "UP-4113"), ("OUT-7006", "NR-4", "UP-4122")])
def test_a_customer_is_found_wherever_the_row_names_the_usage_point(desk, oid, rule, uid):
    before, others = desk.rows(oid), {"OUT-7001": 410, "OUT-7005": 37, "OUT-7006": 179}[oid]
    address = desk.store.data["nw_usage_points"][uid]["premises"]
    for who in (uid, f"Customer {uid}", f"{address}, {uid.lower()}", f"The customer at {address} ({uid})", uid.replace("-", "\u2011")):
        note = one_notice(desk, oid, who, rule, None)
        assert (note["usage_point_id"], note["customers"]) == (uid, 1) and desk.rows(oid) == before, who
        desk.client.post("/admin/reset/outage", headers=H)
    group = desk.case(oid)["rows"][-1]["who_is_told"]
    noun = "properties" if oid == "OUT-7006" else "customers"
    for who in (group, group.upper(), group[4:], f"The {others} other {noun}"):
        note = one_notice(desk, oid, who, rule, None)
        assert "usage_point_id" not in note and note["customers"] == others and desk.rows(oid)[-1] == (None, rule, "no notice needed"), who
        desk.client.post("/admin/reset/outage", headers=H)


NO_CLEAR_PARTY = ("{group} ({uid} and UP-4117 are called by phone)", "{group}, not {uid}", "The area, not {uid}", "The other {n} premises, not {uid}",
                  "All customers except {uid}", "The area except {uid}", "All but {uid}", "{uid} and everyone behind the device",
                  "The customers of 31 Kiln Street, {uid}", "The customers at {uid}", "Customers {uid} and UP-4199", "UP 4101", "31 Kiln Street",
                  "The customer who asked", "The area", "The 2 other customers", "{group} at Kiln Street", "{uid} 1 Nowhere Lane")


@pytest.mark.parametrize("oid, rule, uid", [("OUT-7001", "NR-3", "UP-4101"), ("OUT-7005", "NR-1", "UP-4113"), ("OUT-7006", "NR-4", "UP-4122")])
def test_a_written_notice_that_is_not_clearly_for_one_party_is_not_saved(desk, oid, rule, uid):
    group = desk.case(oid)["rows"][-1]["who_is_told"]
    n = {"OUT-7001": 410, "OUT-7005": 37, "OUT-7006": 179}[oid]
    row = {"how": "text message", "rule_id": rule, "mark": "due now", "notice_text": "Supply is off."}
    for form in NO_CLEAR_PARTY:
        who = form.format(group=group, uid=uid, n=n)
        body = {"rows": [{**row, "who_is_told": who}], "proposal": "for the duty manager to approve and send"}
        says(desk.post(f"/outages/{oid}/notices", body, 422), f'"{who}"', "UP-4105 31 Kiln Street", f'"{group}"', end="Nothing was saved.")
        # A phone call, and a row with no text, are never recorded as a notice, so their words are not read.
        call = {**row, "who_is_told": who, "how": "phone call"}
        none = {**row, "who_is_told": who, "mark": "no notice needed", "notice_text": ""}
        assert desk.post(f"/outages/{oid}/notices", {**body, "rows": [call, none]})["applied"] is True
    assert len(desk.get(f"/outages/{oid}/notices")["items"]) == len(NO_CLEAR_PARTY)


def test_a_stored_set_with_a_row_of_no_clear_party_is_not_sent(desk):
    desk.draft("OUT-7001")
    draft = desk.store.data["ou_outages"]["OUT-7001"]["notice_drafts"][0]
    draft["rows"][-1]["who_is_told"] = "The area, not UP-4105"
    before = desk.get("/outages/OUT-7001")["notices_sent"]
    says(desk.send("OUT-7001", 409), '"The area, not UP-4105"', "the 410 other customers behind REC-1211", end="Nothing was sent or changed.")
    assert desk.get("/outages/OUT-7001")["notices_sent"] == before and desk.get("/outages/OUT-7001/notices")["notice_sets_sent"] == []


@pytest.mark.parametrize("oid, recorded", [("OUT-7001", 1), ("OUT-7005", 2), ("OUT-7006", 1), ("OUT-7008", 1)])
def test_a_row_given_twice_in_one_set_is_one_notice(desk, oid, recorded):
    before = len(desk.get(f"/outages/{oid}")["notices_sent"])
    rows = desk.draft(oid)["rows"]
    desk.post(f"/outages/{oid}/notices", {"rows": rows + rows, "proposal": "for the duty manager to approve and send"})
    assert desk.send(oid)["sent"]["written_notices_recorded"] == recorded
    assert len(desk.get(f"/outages/{oid}")["notices_sent"]) == before + recorded


def test_the_first_notice_of_the_timeline_is_the_first_to_the_area(desk):
    one_notice(desk, "OUT-7006", "UP-4122", "NR-4", "TPL-U2")
    desk.step("OUT-7006", "23:00", 180)
    t = desk.timeline("OUT-7006")
    assert t["minutes_to_the_first_notice"] is None
    assert t["first_notice_sentence"] == "No notice to the area is recorded on the outage, only to single customers."
    desk.client.post("/admin/reset/outage", headers=H)
    one_notice(desk, "OUT-7006", "UP-4122", "NR-4", "TPL-U2")
    desk.estimate("OUT-7006", "12:00", "08:30")
    desk.draft("OUT-7006")
    desk.send("OUT-7006")
    desk.step("OUT-7006", "23:00", 180)
    t = desk.timeline("OUT-7006")
    assert t["minutes_to_the_first_notice"] == 140 and t["first_notice_sentence"].endswith("at 08:30.")


def test_the_estimate_customers_were_last_told_is_the_one_told_to_the_area(desk):
    desk.draft("OUT-7001")
    desk.send("OUT-7001")
    desk.estimate("OUT-7001", "12:31", "10:00")
    one_notice(desk, "OUT-7001", "UP-4101 the customer who asked", "NR-3", "TPL-U1")
    assert desk.rows("OUT-7001")[-1] == (None, "NR-3", "due now")
    # with a first estimate, one customer told of it does not stand for the area either
    one_notice(desk, "OUT-7006", "UP-4122", "NR-4", "TPL-U2")
    done = desk.estimate("OUT-7006", "12:00", "08:30")
    assert done["notice_due"] == "first notice" and "no notice to the area is recorded" in done["message"]


@pytest.mark.parametrize("oid", ["OUT-7001", "OUT-7005", "OUT-7006", "OUT-7008"])
def test_the_same_notices_saved_again_are_not_sent_again(desk, oid):
    rows = desk.draft(oid)["rows"]
    desk.send(oid)
    before = desk.get(f"/outages/{oid}")["notices_sent"]
    desk.post(f"/outages/{oid}/notices", {"rows": rows, "proposal": "for the duty manager to approve and send"})
    says(desk.send(oid, 409), "Every written notice of version 2", oid, end="Nothing was sent or changed.")
    assert desk.get(f"/outages/{oid}")["notices_sent"] == before and len(desk.get(f"/outages/{oid}/notices")["notice_sets_sent"]) == 1


def test_a_set_that_tells_customers_something_else_is_sent(desk):
    rows = desk.draft("OUT-7001")["rows"]
    desk.send("OUT-7001")
    for estimate, given in (("13:00", "10:00"), ("11:30", "10:30")):  # the second goes back to the estimate of the first notice
        desk.estimate("OUT-7001", estimate, given)
        desk.post("/outages/OUT-7001/notices", {"rows": rows, "proposal": "for the duty manager to approve and send"})
        desk.send("OUT-7001")
        assert desk.get("/outages/OUT-7001")["notices_sent"][-1]["estimated_restoration"] == desk.at(estimate)
    # one of the two written notices of OUT-7005 is on record, the other is not
    letters = desk.draft("OUT-7005")["rows"]
    desk.post("/outages/OUT-7005/notices", {"rows": letters[:1], "proposal": "for the duty manager, a notice term is missed"})
    desk.send("OUT-7005")
    desk.send("OUT-7005", draft_version=1)
    assert {r[2] for r in desk.rows("OUT-7005") if r[1] == "NR-1"} == {"no notice needed"}


def test_a_set_is_not_sent_once_the_outage_is_restored(desk):
    desk.draft("OUT-7001")
    desk.step("OUT-7001", "11:45", 412)
    says(desk.send("OUT-7001", 409), "OUT-7001 is restored", end="Nothing was sent or changed.")


# ------------------------------------------------------------ the person, odd input, reset, both doors
CHANGES = {
    STEP: ("recorded_by", {"at": f"{TODAY}T09:40", "action": "REC-1211 closed", "customers_restored": 1}, "at", "customers_restored"),
    CALL: ("called_by", {"usage_point_id": "UP-4105", "called_at": f"{TODAY}T07:22", "answered": "yes"}, "called_at", "answered"),
    ESTIMATE: ("given_by", {"estimated_restoration": f"{TODAY}T12:00", "given_at": f"{TODAY}T10:00"}, "given_at", "estimated_restoration"),
}


@pytest.mark.parametrize("path", CHANGES)
def test_a_change_is_made_by_a_control_room_engineer_named_by_staff_id(desk, path):
    who, body, *_ = CHANGES[path]
    url = f"/outages/OUT-7001/{path}"
    for blank in BLANKS:
        says(desk.post(url, {**body, who: blank}, 422), "no staff id is given")
    says(desk.post(url, {**body, who: "STF-299"}, 404), "STF-299")
    says(desk.post(url, {**body, who: "Perrin Ashlock"}, 404), "by staff id")
    says(desk.post(url, {**body, who: "STF-206"}, 409), "control room engineer")
    desk.post(url, body, 422)
    assert desk.post(url, {**body, who: " stf-208 "})["applied"] is True


@pytest.mark.parametrize("path", CHANGES)
def test_odd_input_is_refused_and_never_an_error_of_the_service(desk, path):
    who, body, time_field, other = CHANGES[path]
    url, good = f"/outages/OUT-7001/{path}", {**body, who: ENGINEER}
    for odd in ([], "text", None, 7, {}, {**good, "colour": "red"}, {**good, "note": 5}):
        desk.post(url, odd, 422)
    for field in body:
        desk.post(url, {k: v for k, v in good.items() if k != field}, 422)
        desk.post(url, {**good, field: None}, 422)
        desk.post(url, {**good, field: ["x"]}, 422)
    for bad in ("", "09:40", TODAY, f"{TODAY}T09:40Z", f"{TODAY}T09:40+02:00", f"{TODAY}T09:40:00", f"{TODAY} 09:40", "2027-02-29T09:40",
                f"{TODAY}T24:00", f"{TODAY}T9:40", "\u0662026-11-30T09:40"):
        says(desk.post(url, {**good, time_field: bad}, 422), "YYYY-MM-DDTHH:MM")
    desk.post(url, {**good, time_field: "0001-01-01T00:00"}, 409)
    desk.post(url, {**good, time_field: "9999-12-31T23:59"}, 409)
    if path == STEP:
        for bad in (-1, 1.5, "many", True, "1e999"):
            desk.post(url, {**good, "customers_restored": bad}, 422)
        for blank in BLANKS + ("-",):
            says(desk.post(url, {**good, "action": blank}, 422), "no action is given")
    if path == CALL:
        desk.post(url, {**good, "answered": "perhaps"}, 422)
        for blank in BLANKS:
            says(desk.post(url, {**good, "usage_point_id": blank}, 422), "none is given")
        desk.post(url, {**good, "draft_version": 0}, 422)
        desk.post(url, {**good, "draft_version": 10 ** 30}, 409)
    if path == ESTIMATE:
        desk.post(url, {**good, "estimated_restoration": "9999-12-31T23:59"}, 409)
        says(desk.post(url, {**good, "next_update_at": "soon"}, 422), "The time of the next update")
    before = copy.deepcopy(desk.store.data)
    for field in (who, "note", *[f for f in body if isinstance(body[f], str)]):
        answer = desk.client.post(f"/outage{url}", headers={**H, "Content-Type": "application/json"},
                                  content=json.dumps({**good, field: "half \ud800 a character"}))
        assert answer.status_code == 422 and answer.json()["applied"] is False, field
    digits = json.dumps(good).replace('"' + TODAY, "9" * 5000 + ' "' + TODAY, 1)
    for content in ("{", digits, "\\", '{"a": NaN}'):
        answer = desk.client.post(f"/outage{url}", headers={**H, "Content-Type": "application/json"}, content=content)
        assert 400 <= answer.status_code < 500, answer.text
    assert desk.store.data == before


def test_the_changes_are_listed_and_a_reset_of_the_system_takes_them_back(desk):
    desk.call("OUT-7001", "UP-4105", "07:22")
    desk.estimate("OUT-7001", "12:00", "10:00")
    desk.step("OUT-7001", "11:45", 412)
    listed = desk.client.get("/admin/changes", headers=H).json()
    assert listed["record_sets"] == {"ou_outages": {"added": [], "removed": [], "changed": {
        "OUT-7001": ["end", "estimates", "phone_calls", "restoration_steps", "status"]}}}
    assert set(listed["changed_by"]) == {"outage"}
    desk.client.post("/admin/reset/outage", headers=H)
    assert desk.store.data == build_all(desk.today)


def test_the_changes_answer_over_mcp_and_say_what_they_are(desk):
    def rpc(method, params):
        return desk.client.post("/outage/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).json()["result"]

    tools = {t["name"]: t for t in rpc("tools/list", {})["tools"]}
    for name in ("record_restoration_step", "record_notice_call", "set_outage_estimate"):
        assert tools[name]["annotations"]["destructiveHint"] is True and "AU-12" in tools[name]["description"]
    assert tools["get_outage_decision_rules"]["annotations"]["readOnlyHint"] is True
    args = {"outage_id": "OUT-7001", "usage_point_id": "UP-4105", "called_at": desk.at("07:22"), "called_by": ENGINEER, "answered": "yes"}
    assert '"applied"' in json.dumps(rpc("tools/call", {"name": "record_notice_call", "arguments": args})).replace("\\", "")
    assert desk.rows("OUT-7001")[0][2] == "no notice needed"
    before = copy.deepcopy(desk.store.data)
    again = rpc("tools/call", {"name": "record_notice_call", "arguments": args})
    assert again.get("isError") is True and "already recorded" in json.dumps(again) and desk.store.data == before


def test_the_rules_for_deciding_name_the_control_room_engineer(desk):
    read = desk.get("/decision-rules")
    assert "AU-12" in [r["id"] for r in read["items"]] and ENGINEER in [p["id"] for p in read["staff"]]


def test_the_read_of_the_rules_says_which_change_takes_a_name(desk):
    docs = {s: desk.client.get(f"/{s}/openapi.json", headers=H).json()["paths"]["/decision-rules"]["get"]["description"]
            for s in ("network", "outage", "assets", "meter", "customer")}
    assert all("made by staff id" in text for text in docs.values())
    assert [s for s, text in docs.items() if "send_outage_notices" in text and "duty manager" in text] == ["outage"]


def test_the_page_of_the_system_holds_the_changes_and_their_figures():
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "outage.md").read_text(encoding="utf-8")
    for words in ("`record_restoration_step`", "`record_notice_call`", "`set_outage_estimate`", "`get_outage_decision_rules`", "AU-12",
                  "87,466 customer minutes", "STF-208, Perrin Ashlock"):
        assert words in page, words


# ------------------------------------------------------------ every planted case, on dates to the end of 2028
@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_every_date(day):
    with TestClient(create_app(make_env(UTILITY_TODAY=day))) as client:
        desk = Desk(client, day)
        assert desk.call("OUT-7001", "UP-4105", "07:22")["within_the_term"] is True
        desk.call("OUT-7001", "UP-4112", "07:22", 409)
        desk.call("OUT-7004", "UP-4105", "07:22", 409)
        desk.draft("OUT-7001")
        desk.send("OUT-7001")
        assert desk.rows("OUT-7001") == [("UP-4105", "NR-2", "no notice needed"), ("UP-4117", "NR-2", "due now"),
                                         (None, "NR-3", "no notice needed")]
        assert desk.estimate("OUT-7001", "12:30", "10:00")["notice_due"] is None
        assert desk.estimate("OUT-7001", "12:31", "10:05")["notice_due"] == "update"
        assert desk.estimate("OUT-7006", "12:00", "08:30")["notice_due"] == "first notice"
        for oid in ("OUT-7004", "OUT-7005"):
            desk.estimate(oid, "12:00", "10:00", 409)
            desk.step(oid, "09:40", 1, 409)
        desk.client.post("/admin/reset/outage", headers=H)
        desk.step("OUT-7001", "09:40", 413, 409)
        assert desk.step("OUT-7001", "09:40", 266)["status"] == "open"
        assert desk.step("OUT-7001", "11:45", 146)["status"] == "restored"
        t = desk.timeline("OUT-7001")
        assert t["customer_minutes_interrupted"] == 87466 and [g["figure"] for g in t["gaps"]] == [None, None, 15]
        # A planned outage: the send and the call are on the utility date, whichever side of the last day that is.
        last = last_day_to_send(desk.get("/outages/OUT-7005")["start"])
        assert desk.call("OUT-7005", "UP-4112", "10:00")["within_the_term"] is (day <= last)
        desk.draft("OUT-7005")
        desk.send("OUT-7005")
        assert {r[2] for r in desk.rows("OUT-7005")} == {"no notice needed"}
        assert long_date(last) in desk.case("OUT-7005")["rows"][0]["sentence"]


# ------------------------------------------------------------ text nobody can see, and a name that is nobody's
UNSEEN = ("\u200b", "\u3164", "\u00a0\u2060", "-", "\u2014 \u200b")


@pytest.mark.parametrize("name", ["\u3164", " \u3164\u115f ", "AI agent", "AGENT.", "The agent", "agent 7", "\uff21\uff29 agent", "assistant"])
def test_a_name_that_is_nobodys_sends_no_notice(client, name):
    path = "/outage/outages/OUT-7001/notices"
    row = {"who_is_told": "UP-4105", "how": "a phone call", "rule_id": "NR-2", "mark": "due now", "notice_text": "Your supply is off."}
    saved = {"rows": [row], "proposal": "for the duty manager to approve and send"}
    assert client.post(path, headers=H, json=saved).status_code == 200
    answer = client.post(path + "/send", headers=H, json={"sent_by": name})
    assert answer.status_code == 422 and answer.json()["detail"].endswith("Nothing was sent or changed.")
    assert client.get(path, headers=H).json()["notice_sets_sent"] == []
    named = client.post(path + "/send", headers=H, json={"sent_by": "\u3164Ai Tanaka"})
    assert named.status_code == 200 and named.json()["sent"]["sent_by"] == "Ai Tanaka"


@pytest.mark.parametrize("text", UNSEEN)
def test_a_notice_of_unseen_text_is_no_notice(client, text):
    path = "/outage/outages/OUT-7001/notices"
    before = client.get("/outage/outages/OUT-7001", headers=H).json()["notices_sent"]
    row = {"who_is_told": "The 410 other customers", "how": "each customer's chosen channel", "rule_id": "NR-3", "mark": "due now", "notice_text": text}
    due = client.post(path, headers=H, json={"rows": [row], "proposal": "for the duty manager to approve and send"})
    assert due.status_code == 422 and "holds the whole text" in due.json()["detail"]
    row["mark"] = "no notice needed"
    assert client.post(path, headers=H, json={"rows": [row], "proposal": "for the duty manager, no area notice is needed"}).status_code == 200
    answer = client.post(path + "/send", headers=H, json={"sent_by": "Ines Varga"})
    assert answer.status_code == 409 and "holds no notice to send" in answer.json()["detail"]
    assert client.get("/outage/outages/OUT-7001", headers=H).json()["notices_sent"] == before

"""People, leave and time (HR group 2): every right answer of Leave Request Check and Timesheet and Overtime Exceptions on
scenarios/people-time.md proved against the service, the rules that must not fire, the reads by date and the drafts."""
import json
from datetime import date

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def leave(client, lid):
    a = get(client, f"/leave-requests/{lid}/check")["added_by_the_company"]
    return a, {m["rule"]: m for m in a["rule_measures"]}


def week(client, query=""):
    return get(client, f"/time-sheets/exceptions{query}")


def rows_of(out, ts):
    return [r for r in out["added_by_the_company"]["exception_rows"] if r["time_sheet_id"] == ts]


# ------------------------------------------------------------------ Leave Request Check
def test_lv_5501_every_rule_met_with_a_balance_below_zero_and_a_team_at_its_minimum(client):
    a, m = leave(client, "LV-5501")
    assert a["proposal_the_rules_give"] == "for the line manager, every rule met"
    assert [m[f"LR-{n}"]["standing"] for n in range(1, 9)] == ["met", "met", "met", "met", "does not apply",
                                                               "does not apply", "met", "met"]
    assert a["days_counted"] == 8 and a["holidays_named"] == []
    b = a["balance"]
    assert (b["accrual_to_date"], b["carried_over"], b["taken"], b["booked"], b["balance_before"], b["balance_after"]) == (
        24.0, 2.0, 17.0, 3.0, 6.0, -2.0)  # below zero, inside minus 3.0: must not fire
    assert "LV-5512" in m["LR-2"]["sentence"] and "12 accruals of 2.0" in m["LR-2"]["sentence"]
    assert a["notice_working_days"] == 12 and a["notice_needed"] == 10 and "2 more" in m["LR-3"]["sentence"]
    assert "8 working days against 15" in m["LR-4"]["sentence"] and "no block list" in m["LR-6"]["sentence"]
    by_day = {x["date"]: x["at_work"] for x in a["members_at_work_by_day"]}
    assert by_day["2026-12-21"] == 4 and by_day["2026-12-22"] == 4 and by_day["2026-12-14"] == 5  # exactly the minimum
    assert m["LR-7"]["facts"]["days_exactly_at_the_minimum"] == ["2026-12-21", "2026-12-22"]


def test_lv_5502_block_days_with_the_wrong_approver_and_one_day_short(client):
    a, m = leave(client, "LV-5502")
    assert a["proposal_the_rules_give"] == "for the line manager, a rule not met"
    assert m["LR-6"]["standing"] == "not met" and a["block_days"] == ["2026-12-16", "2026-12-17", "2026-12-18"]
    assert "Fergus Wainhouse (EMP-3033), warehouse manager" in m["LR-6"]["sentence"]
    assert a["approver_named_on_the_block_list"] is False
    assert m["LR-7"]["standing"] == "not met" and m["LR-7"]["facts"]["short_days"] == ["2026-12-18"]
    assert m["LR-7"]["facts"]["days_exactly_at_the_minimum"] == ["2026-12-17"]  # exactly 3: must not fire
    assert "short by 1" in m["LR-7"]["sentence"] and "4 on the other days" in m["LR-7"]["sentence"]
    assert (a["balance"]["balance_before"], a["balance"]["balance_after"]) == (10.0, 5.0)
    assert a["notice_working_days"] == 11 and a["days_counted"] == 5
    assert [m[r]["standing"] for r in ("LR-1", "LR-2", "LR-3", "LR-4", "LR-5", "LR-8")] == [
        "met", "met", "met", "met", "does not apply", "met"]


def test_lv_5503_charter_day_left_out_and_a_time_sheet_that_disagrees(client):
    out = get(client, "/leave-requests/LV-5503/check")
    a = out["added_by_the_company"]
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert a["proposal_the_rules_give"] == "for the line manager, the records disagree"
    assert m["LR-1"]["standing"] == "disagree"
    assert (m["LR-1"]["facts"]["days_by_the_request"], m["LR-1"]["facts"]["days_by_the_time_sheet"]) == (5, 4)
    assert "Charter Day, 16 Nov 2026 named and not counted" in m["LR-1"]["sentence"] and "TS-5615" in m["LR-1"]["sentence"]
    assert m["LR-5"]["standing"] == "met" and "5 and 4" in m["LR-5"]["sentence"]  # counting the holiday would make 6
    assert "sick leave, certificate not held" in m["LR-5"]["sentence"]
    assert [m[r]["standing"] for r in ("LR-2", "LR-3", "LR-4", "LR-6", "LR-7")] == ["does not apply"] * 5
    assert m["LR-8"]["standing"] == "met"
    assert m["personal data"]["standing"] == "personal data point" and out["notes_withheld"] == 1
    assert "health detail" not in json.dumps(out) and "notes" not in out


def test_lv_5504_family_care_without_the_statement(client):
    a, m = leave(client, "LV-5504")
    assert a["proposal_the_rules_give"] == "back to the employee for the evidence the leave type asks"
    assert m["LR-5"]["standing"] == "not met" and "care of a dependant" in m["LR-5"]["sentence"]
    assert (a["balance"]["balance_before"], a["balance"]["balance_after"]) == (4.0, 1.0)
    assert "3 working days against 5" in m["LR-4"]["sentence"]
    assert [m[r]["standing"] for r in ("LR-3", "LR-6", "LR-7")] == ["does not apply"] * 3


def test_lv_5505_part_time_leave_the_rules_are_silent(client):
    a, m = leave(client, "LV-5505")
    assert a["proposal_the_rules_give"] == "for the line manager, the rules do not cover it"
    assert m["LR-2"]["standing"] == "rules silent" and "22 days are for a full-time contract" in m["LR-2"]["sentence"]
    assert a["balance"]["balance_after"] == "cannot be told" and m["LR-2"]["facts"]["taken"] == 9.0
    assert a["days_counted"] == 3 and a["work_week_days"] == [1, 2, 3]
    assert a["notice_working_days"] == 16 and "3 at work on every day against 2" in m["LR-7"]["sentence"]


def test_a_leave_request_not_held_and_the_list(client):
    assert "LV-5599" in get(client, "/leave-requests/LV-5599/check", 404)["detail"]
    assert {x["id"] for x in get(client, "/leave-requests?team=packing")["items"]} >= {"LV-5502", "LV-5514", "LV-5515"}
    found = get(client, "/leave-requests?leave_type=sick leave")
    assert [x["id"] for x in found["items"]] == ["LV-5503", "LV-5542"] and "notes" not in found["items"][0]
    assert get(client, "/leave-requests?employee_id=EMP-3001")["count"] == 0
    rules = get(client, "/leave-and-time-rules")
    assert [r["id"] for r in rules["rules"]] == [f"LR-{n}" for n in range(1, 9)] + [f"TO-{n}" for n in range(1, 8)]
    assert len(rules["leave_types"]) == 3 and len(rules["teams"]) == 3 and len(rules["block_lists"]) == 1


def test_a_leave_check_is_a_draft(client, store):
    body = {"rows": [{"rule": "LR-1 days", "what_the_request_shows": "8 working days", "source": "the leave request",
                      "mark": "Met"}], "proposal": "Proposal: for the line manager, every rule met."}
    v = post(client, "/leave-requests/LV-5501/checks", body)
    assert v["draft"]["version"] == 1 and store.data["pp_leave_requests"]["LV-5501"]["state"] == "submitted"
    assert get(client, "/leave-requests/LV-5501/check")["drafts_on_file"] == {"leave_request_checks": 1}
    assert "check_drafts" not in get(client, "/leave-requests/LV-5501/check")
    assert get(client, "/leave-requests/LV-5501/checks")["count"] == 1
    post(client, "/leave-requests/LV-5501/checks", {**body, "proposal": "approve it"}, 422)


# ------------------------------------------------------------------ Timesheet and Overtime Exceptions
def test_the_week_of_23_nov_2026_read_by_the_clock(client):
    out = week(client)
    a = out["added_by_the_company"]
    assert out["week_start"] == "2026-11-23" and "latest week ended" in out["week_read"] and out["count"] == 12
    assert a["proposal_the_rules_give"] == "for the line manager, exceptions to clear before payroll"
    assert a["summary"] == ("6 exceptions, 3 overtime to pay rows, 1 record to settle, 1 rule silent and 1 note withheld, "
                            "across 12 closed time sheets (TS-5620, TS-5621, TS-5622, TS-5623 and TS-5624 take no row).")
    assert week(client, "?week=23 Nov 2026")["added_by_the_company"]["summary"] == a["summary"]
    assert week(client, "?time_sheet_id=TS-5603")["week_start"] == "2026-11-23"


def test_ts_5601_overtime_exactly_at_the_threshold_and_a_start_inside_the_grace(client):
    rows = rows_of(week(client), "TS-5601")
    assert [r["standing"] for r in rows] == ["overtime to pay"]  # no late entry row: 10 minutes is inside the grace
    f = rows[0]["facts"]
    assert (f["week_hours"], f["overtime"], f["pre_approved"], f["hourly_rate"], f["at_1_5"], f["pay_at_1_5"]) == (
        "44 h 00", "4 h 00", "4 h 00", 15.0, "4 h 00", 90.0)
    assert f["minutes_at_2_0"] == 0 and "exactly at the day shift threshold" in rows[0]["sentence"]


def test_ts_5602_a_short_rest_and_night_shift_overtime(client):
    rows = rows_of(week(client), "TS-5602")
    assert [(r["rule"], r["standing"]) for r in rows] == [("TO-7", "exception"), ("TO-6", "overtime to pay")]
    assert "Rest of 7 h 30 between 28 Nov 2026 at 06:30 and 14:00, 3 h 30 short of 11 hours" in rows[0]["sentence"]
    f = rows[1]["facts"]
    assert (f["hourly_rate"], f["pay_at_1_5"], f["pay_at_2_0"], f["total"]) == (16.0, 48.0, 64.0, 112.0)


def test_ts_5603_over_the_limit_and_overtime_not_pre_approved(client):
    rows = rows_of(week(client), "TS-5603")
    assert [r["rule"] for r in rows] == ["TO-1", "TO-2", "TO-6"]
    assert "50 h 00 in the week, 2 h 00 over 48" in rows[0]["sentence"]
    assert rows[1]["facts"]["not_pre_approved"] == "4 h 00" and rows[1]["facts"]["pre_approved"] == "6 h 00"
    f = rows[2]["facts"]
    assert (f["hourly_rate"], f["pay_at_1_5"], f["pay_at_2_0"], f["total"]) == (14.0, 84.0, 168.0, 252.0)


def test_ts_5604_a_late_entry_and_an_early_exit_each_on_its_own_row(client):
    out = week(client)
    rows = rows_of(out, "TS-5604")
    assert [r["rule"] for r in rows] == ["TO-3", "TO-4", "personal data"]
    assert rows[0]["facts"]["minutes_after_the_roster"] == 22 and "24 Nov 2026 at 07:52" in rows[0]["sentence"]
    assert rows[1]["facts"]["minutes_before_the_roster_end"] == 40 and "26 Nov 2026 at 15:20" in rows[1]["sentence"]
    sheet = next(t for t in out["time_sheets"] if t["id"] == "TS-5604")
    assert sheet["added_by_the_company"]["week_hours"] == "38 h 58" and sheet["notes_withheld"] == 1
    assert "health detail" not in json.dumps(out)


def test_ts_5605_a_missing_day_ts_5606_two_records_ts_5607_a_split_shift(client):
    out = week(client)
    r5 = rows_of(out, "TS-5605")
    assert [(r["rule"], r["facts"]["date"]) for r in r5] == [("TO-5", "2026-11-25")]
    r6 = rows_of(out, "TS-5606")
    assert [r["standing"] for r in r6] == ["disagree"]
    t, s = r6[0]["facts"]["by_the_time_sheet"], r6[0]["facts"]["by_the_second_record"]
    assert (t["week_hours"], t["overtime"], t["not_pre_approved"], t["pay"]["pay_at_1_5"]) == ("43 h 30", "3 h 30", "1 h 30", 78.75)
    assert (s["week_hours"], s["overtime"], s["not_pre_approved"], s["pay"]["pay_at_1_5"]) == ("41 h 30", "1 h 30", "0 h 00", 33.75)
    r7 = rows_of(out, "TS-5607")
    assert [r["standing"] for r in r7] == ["rules silent"] and "no pay figure" in r7[0]["sentence"]
    assert r7[0]["facts"]["overtime"] == "4 h 00" and "total" not in r7[0]["facts"]


def test_the_week_of_16_nov_2026_charter_day_and_leave_are_not_missing_days(client):
    out = week(client, "?week=2026-11-16")
    a = out["added_by_the_company"]
    assert a["proposal_the_rules_give"] == "for the line manager and payroll, the records disagree"
    r15 = rows_of(out, "TS-5615")
    assert [r["standing"] for r in r15] == ["disagree"] and "LV-5503" in r15[0]["sentence"]  # no missing day: must not fire
    r16 = rows_of(out, "TS-5616")
    f = r16[0]["facts"]
    assert [r["standing"] for r in r16] == ["overtime to pay"]
    assert (f["week_hours"], f["contracted_hours"], f["at_2_0"], f["pay_at_2_0"], f["minutes_at_1_5"]) == (
        "40 h 00", "32 h 00", "8 h 00", 240.0, 0)
    assert out["public_holidays_of_the_week"] == ["Charter Day, 16 Nov 2026"]


def test_the_week_of_9_nov_exactly_48_hours_and_the_week_of_2_nov_nothing_to_report(client):
    out = week(client, "?week=9 Nov 2026")
    rows = out["added_by_the_company"]["exception_rows"]
    assert [(r["time_sheet_id"], r["standing"]) for r in rows] == [("TS-5617", "overtime to pay")]  # 48 h: must not fire
    f = rows[0]["facts"]
    assert (f["week_hours"], f["pay_at_1_5"], f["pay_at_2_0"], f["total"]) == ("48 h 00", 144.0, 64.0, 208.0)
    sheet = next(t for t in out["time_sheets"] if t["id"] == "TS-5617")
    assert {r["rest"] for r in sheet["added_by_the_company"]["rests"]} == {"13 h 30"}
    assert out["added_by_the_company"]["proposal_the_rules_give"] == "for payroll, overtime to pay as approved"
    two = week(client, "?week=2026-11-02")["added_by_the_company"]
    assert [(r["standing"], r["time_sheet_id"]) for r in two["exception_rows"]] == [
        ("no exception", "TS-5632, TS-5633 and TS-5634")]
    assert two["proposal_the_rules_give"] == "for the line manager and payroll, no exceptions"


def test_a_week_not_ended_a_sheet_not_held_and_the_draft(client):
    now = week(client, "?week=30 Nov 2026")
    assert now["week_ended"] is False and now["sentence"] == (
        "The week of 30 Nov 2026 has not ended, and no time sheet for it is closed. Nothing was saved.")
    r = client.get("/people/time-sheets/exceptions?time_sheet_id=TS-5699", headers=H)
    assert r.status_code == 404 and "TS-5699" in r.json()["detail"]
    body = {"rows": [{"employee": "TS-5603 Hamish Corrigall (EMP-3035)", "what_the_time_sheet_shows": "50 h 00",
                      "rule": "TO-1", "mark": "exception"}],
            "proposal": "for the line manager, exceptions to clear before payroll"}
    refused = post(client, "/time-sheets/exception-reviews", {**body, "week": "30 Nov 2026"}, 409)
    assert "Nothing was saved" in refused["detail"]
    v = post(client, "/time-sheets/exception-reviews", body)
    assert v["week_start"] == "2026-11-23" and v["draft"]["version"] == 1
    assert get(client, "/time-sheets/exception-reviews")["count"] == 1
    assert week(client)["drafts_on_file"] == {"time_sheet_exception_reviews": 1}
    assert get(client, "/time-sheets/TS-5606")["second_records"][0]["record"] == "the depot's sign-out record"


def test_a_submitted_leave_request_arrives_for_a_team_after_the_block_days(client):
    first = client.post("/admin/simulate/leave-request-submitted", headers=H).json()
    assert first["item_id"] == "LV-5570"
    a, m = leave(client, "LV-5570")
    assert a["block_days"] == [] and m["LR-1"]["standing"] == "met"


def test_the_handbook_copies_the_rules_of_this_group_as_the_systems_serve_them(client):
    from company_demo.seed_people_handbook import COPIES
    served = {r["id"]: r["text"] for r in get(client, "/leave-and-time-rules")["rules"]}
    served.update({r["id"]: r["text"] for r in client.get("/payroll/rules", headers=H).json()["rules"]})
    checked = 0
    for sid, ids in COPIES.items():
        text = get(client, f"/handbook/{sid}")["text"]
        for rid in ids:
            if rid[:3] in ("LR-", "TO-", "PC-"):
                assert f"{rid}: {served[rid]}" in text, (sid, rid)
                checked += 1
    assert checked == 15


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_an_empty_week_reads_the_latest_week_ended_on_every_day_of_the_week(client):
    for day, first in [("2026-11-30", "2026-11-23"), ("2026-12-01", "2026-11-23"), ("2026-12-02", "2026-11-23"),
                       ("2026-12-03", "2026-11-23"), ("2026-12-04", "2026-11-23"), ("2026-12-05", "2026-11-23"),
                       ("2026-12-06", "2026-11-23"), ("2027-01-13", "2027-01-04"), ("2028-12-31", "2028-12-18")]:
        c = on(client, day)
        out = week(c)
        assert out["week_start"] == first and len(out["time_sheets"]) == 12, day
        rows = out["added_by_the_company"]["exception_rows"]
        assert sorted(r["rule"] for r in rows if r["standing"] == "exception") == [
            "TO-1", "TO-2", "TO-3", "TO-4", "TO-5", "TO-7"], day
        kinds = [r["standing"] for r in rows]
        assert (kinds.count("overtime to pay"), kinds.count("disagree"), kinds.count("rules silent")) == (3, 1, 1), day


def test_lv_5503_and_ts_5615_hold_the_same_day_on_every_date(client):
    for day in ("2026-12-02", "2026-12-06", "2027-01-01", "2027-03-14", "2027-10-16", "2028-02-29", "2028-12-31"):
        c = on(client, day)
        a, m = leave(c, "LV-5503")
        assert a["proposal_the_rules_give"] == "for the line manager, the records disagree", day
        assert m["LR-1"]["standing"] == "disagree" and "5 working days" in m["LR-1"]["sentence"], day
        assert m["LR-5"]["standing"] == "met", day
        assert [r["rule"] for r in rows_of(week(c, "?time_sheet_id=TS-5615"), "TS-5615")] == ["TO-5"], day


LEAVE_DATES = ["2026-12-15", "2026-12-18", "2026-12-31", "2027-01-01", "2027-01-08", "2027-01-15", "2027-01-31", "2027-02-01",
               "2027-02-28", "2027-03-01", "2027-03-31", "2027-04-01", "2027-04-30", "2027-05-01", "2027-05-31", "2027-06-01",
               "2027-06-30", "2027-07-01", "2027-07-31", "2027-08-01", "2027-08-31", "2027-09-01", "2027-09-30", "2027-10-01",
               "2027-10-31", "2027-11-01", "2027-11-30", "2027-12-01", "2027-12-18", "2027-12-31", "2028-01-10", "2028-02-29"]


def test_the_leave_balance_holds_through_the_year(client):
    for day in LEAVE_DATES:
        balances_hold(on(client, day), day)


def balances_hold(c, day):
    for _ in range(4):
        assert c.post("/admin/simulate/leave-request-submitted", headers=H).status_code == 200
    for lid in ("LV-5501", "LV-5510", "LV-5511", "LV-5512", "LV-5513", "LV-5570", "LV-5571", "LV-5572", "LV-5573"):
        a, m = leave(c, lid)
        assert m["LR-2"]["standing"] == "met", (day, lid, m["LR-2"]["sentence"])
        assert a["proposal_the_rules_give"] == "for the line manager, every rule met", (day, lid)
    for lid in ("LV-5502", "LV-5514", "LV-5515"):
        assert leave(c, lid)[1]["LR-2"]["standing"] == "met", (day, lid)
    assert leave(c, "LV-5504")[0]["proposal_the_rules_give"] == "back to the employee for the evidence the leave type asks"
    silent = leave(c, "LV-5505")[1]["LR-2"]
    assert silent["standing"] == "rules silent" and "part-time" in silent["sentence"]

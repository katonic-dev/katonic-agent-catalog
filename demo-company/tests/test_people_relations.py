"""People, employee relations: every right answer of Grievance Case Triage, Probation Review Preparation and Exit and
Offboarding Checklist on scenarios/people-relations.md proved against the service, the clock's window, the rules that must
not fire, what never leaves the system, and the drafts."""
import pytest
import json
import re
from datetime import date
from pathlib import Path

from conftest import H


def design_notes(path):
    """The design notes a test compares with. They are not shipped with every copy of the service."""
    if not path.is_file():
        pytest.skip("the design notes are not next to this copy of the service")
    return path.read_text(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def read(client, path):
    a = get(client, path)["added_by_the_company"]
    return a, [(m["item"], m["standing"]) for m in a["rule_measures"]], {m["item"]: m for m in a["rule_measures"]}


# ------------------------------------------------------------------ Grievance Case Triage
def test_grv_5801_informal_with_the_meeting_on_its_last_date(client):
    a, order, m = read(client, "/grievances/GRV-5801/triage")
    assert a["proposal_the_rules_give"] == "for the employee relations lead, the informal stage as routed"
    assert order == [("Stage", "informal stage"), ("Acknowledgement", "met"), ("Meeting", "met"), ("Outcome", "due"),
                     ("Hearer", "no conflict"), ("Specialist route", "does not apply"), ("GRV-5810", "not counted")]
    assert m["Acknowledgement"]["facts"]["last_date"] == "2026-12-01"
    assert m["Meeting"]["facts"]["last_date"] == "2026-12-03" and "in time" in m["Meeting"]["sentence"]  # must not fire
    assert m["Outcome"]["facts"]["last_date"] == "2026-12-10" and m["Outcome"]["facts"]["working_days_left"] == 8
    assert m["Hearer"]["facts"]["hearer"] == "EMP-3025"


def test_grv_5802_the_hearer_and_the_next_manager_up_both_conflict(client):
    a, order, m = read(client, "/grievances/GRV-5802/triage")
    assert a["proposal_the_rules_give"] == "for the employee relations lead, a hearer to appoint"
    assert [(m[i]["facts"]["last_date"], m[i]["facts"]["working_days_left"]) for i in ("Acknowledgement", "Meeting", "Outcome")] \
        == [("2026-12-02", 2), ("2026-12-04", 4), ("2026-12-11", 9)]
    h = m["Hearer"]
    assert h["standing"] == "conflict of interest" and h["facts"]["hearer"] == "EMP-3050"
    assert h["facts"]["next_manager_up"] == "EMP-3045" and h["facts"]["next_manager_up_conflict"]
    assert "names none" in h["sentence"]
    assert order[-1] == ("Related grievances", "does not apply")


def test_grv_5803_routed_to_the_specialist_by_its_category_alone(client):
    body = get(client, "/grievances/GRV-5803/triage")
    a, order, m = read(client, "/grievances/GRV-5803/triage")
    assert a["proposal_the_rules_give"] == "for the employee relations lead, to the equality case specialist"
    assert m["Stage"]["standing"] == "formal stage"
    ack = m["Acknowledgement"]
    assert ack["standing"] == "met" and ack["facts"]["last_date"] == "2026-11-27" and "on the last date" in ack["sentence"]
    assert (m["Hearing"]["facts"]["last_date"], m["Hearing"]["facts"]["working_days_left"]) == ("2026-12-08", 6)
    assert (m["Decision"]["facts"]["last_date"], m["Decision"]["facts"]["working_days_left"]) == ("2026-12-22", 16)
    assert m["Hearer"]["standing"] == "no conflict" and m["Hearer"]["facts"]["hearer"] == "EMP-3032"  # must not fire
    assert m["Specialist route"]["standing"] == "specialist route"
    assert m["GRV-5811"]["standing"] == "counted" and m["GRV-5811"]["facts"]["person_in_common"] == ["EMP-3243"]
    assert "EMP-3244" not in m["GRV-5811"]["sentence"]  # its raiser is not named
    assert "GRV-5812" not in m  # outside the 12 months, must not fire
    assert order[-1] == ("Note on the case", "personal data point") and a["related_counted"] == 1
    assert "characteristic the raiser named" not in json.dumps(body) and "statement" not in json.dumps(body["raiser"])


def test_grv_5804_the_two_records_of_receipt_disagree(client):
    a, order, m = read(client, "/grievances/GRV-5804/triage")
    assert a["proposal_the_rules_give"] == "for the employee relations lead, the records disagree"
    by = {i: m[i]["facts"]["by_each_record"] for i in ("Acknowledgement", "Hearing", "Decision")}
    assert [(x["last_date"], x["standing"]) for x in by["Acknowledgement"]] == [("2026-11-24", "late"), ("2026-11-26", "met")]
    assert by["Acknowledgement"][0]["working_days_late"] == 1
    assert [(x["last_date"], x["standing"]) for x in by["Hearing"]] == [("2026-12-03", "late"), ("2026-12-07", "met")]
    assert [(x["last_date"], x["working_days_left"]) for x in by["Decision"]] == [("2026-12-17", 13), ("2026-12-21", 15)]
    assert m["Hearer"]["facts"]["hearer"] == "EMP-3032" and m["Hearer"]["standing"] == "no conflict"


def test_grv_5805_raised_by_a_person_who_has_left_is_silent(client):
    a, order, m = read(client, "/grievances/GRV-5805/triage")
    assert a["proposal_the_rules_give"] == "for the employee relations lead, the rules do not cover it"
    assert m["Stage"]["standing"] == "rules silent" and "18 Nov 2026" in m["Stage"]["sentence"]
    assert [s for i, s in order if i in ("Acknowledgement", "Meeting or hearing", "Outcome or decision", "Hearer")] == \
        ["rules silent"] * 4
    assert m["Specialist route"]["standing"] == "does not apply"


def test_grv_5806_charter_day_is_left_out_of_every_count(client):
    a, order, m = read(client, "/grievances/GRV-5806/triage")
    assert a["proposal_the_rules_give"] == "for the employee relations lead, the formal stage as routed"
    assert m["Acknowledgement"]["facts"]["last_date"] == "2026-11-18" and m["Acknowledgement"]["standing"] == "met"
    assert m["Hearing"]["standing"] == "overdue" and m["Hearing"]["facts"]["last_date"] == "2026-11-27"
    assert m["Hearing"]["facts"]["working_days_late"] == 1
    assert m["Decision"]["facts"]["last_date"] == "2026-12-11" and m["Decision"]["facts"]["working_days_left"] == 9
    assert m["Hearer"]["facts"]["hearer"] == "EMP-3023"


def test_grievances_listed_and_one_not_held(client):
    assert "GRV-5899" in get(client, "/grievances/GRV-5899/triage", 404)["detail"]
    assert {x["id"] for x in get(client, "/grievances?raiser_id=EMP-3240")["items"]} == {"GRV-5801", "GRV-5810"}
    listed = json.dumps(get(client, "/grievances"))
    assert "held_apart" not in listed and "personal_details" not in listed


# ------------------------------------------------------------------ Probation Review Preparation
def test_the_clock_lists_four_reviews(client):
    out = get(client, "/probation-reviews")
    assert [(x["id"], x["review_by_written_out"]) for x in out["items"]] == [
        ("PRB-5703", "1 Dec 2026"), ("PRB-5701", "4 Dec 2026"), ("PRB-5705", "7 Dec 2026"), ("PRB-5702", "11 Dec 2026")]
    assert "PRB-5704" not in json.dumps(out) and "PRB-5710" not in json.dumps(out)


def test_prb_5701_ready_with_check_ins_exactly_the_minimum(client):
    a, order, m = read(client, "/probation-reviews/PRB-5701/prep")
    assert a["proposal_the_rules_give"] == "for the line manager, ready for the review"
    assert m["PB-1 probation end"]["facts"]["end"] == "2026-12-06" and m["PB-1 probation end"]["facts"]["review_by"] == "2026-12-04"
    assert a["working_days_to_review_by"] == 4 and m["PB-2 review meeting"]["standing"] == "booked"
    assert m["PB-3 objectives"]["facts"]["last_date"] == "2026-10-05" and "9 Sep 2026" in m["PB-3 objectives"]["sentence"]
    assert m["PB-3 objectives"]["facts"]["latest_ratings"] == ["met", "met", "met"]
    pb4 = m["PB-4 check-ins"]
    assert pb4["standing"] == "met" and pb4["facts"]["check_ins"] == 2 == pb4["facts"]["minimum"]  # must not fire
    assert "7 Oct 2026" in pb4["sentence"] and "6 Nov 2026" in pb4["sentence"]
    assert m["PB-6 absence"]["standing"] == "approved leave" and m["PB-6 absence"]["facts"]["covered"] == 3
    assert not [i for i, s in order if s == "fairness point"]  # approved leave is no point, must not fire
    assert m["PB-7 extension"]["standing"] == "no extension"


def test_prb_5702_points_to_complete_and_a_fairness_point(client):
    a, order, m = read(client, "/probation-reviews/PRB-5702/prep")
    assert a["proposal_the_rules_give"] == "for the line manager, points to complete before the review"
    assert m["PB-1 probation end"]["facts"]["review_by"] == "2026-12-11" and a["working_days_to_review_by"] == 9
    assert m["PB-2 review meeting"]["standing"] == "not booked"
    assert m["PB-3 objectives"]["facts"]["last_date"] == "2026-10-13" and "Lantern Day" in m["PB-3 objectives"]["sentence"]
    assert m["PB-4 check-ins"]["standing"] == "not met" and "short by 1" in m["PB-4 check-ins"]["sentence"]
    assert m["PB-5 training"]["standing"] == "not met" and "data protection not recorded" in m["PB-5 training"]["sentence"]
    assert m["PB-6 absence"]["facts"]["covered"] == 2
    fp = m["Check-in of 14 Oct 2026"]
    assert fp["standing"] == "fairness point" and "1 Oct 2026 and 2 Oct 2026" in fp["sentence"] and "LV-5541" in fp["sentence"]


def test_prb_5703_the_register_and_the_contract_disagree_on_the_first_day(client):
    a, order, m = read(client, "/probation-reviews/PRB-5703/prep")
    assert a["proposal_the_rules_give"] == "for the line manager, the records disagree"
    by = m["PB-1 probation end"]["facts"]["by_each_record"]
    assert [(x["record"], x["end"], x["review_by"]) for x in by] == [
        ("the register", "2026-12-01", "2026-12-01"), ("the signed contract", "2026-12-08", "2026-12-08")]
    pb2 = m["PB-2 review meeting"]
    assert pb2["standing"] == "disagree" and "3 working days after" in pb2["sentence"]
    pb3 = m["PB-3 objectives"]
    assert pb3["standing"] == "met" and [x["last_date"] for x in pb3["facts"]["by_each_record"]] == ["2026-07-01", "2026-07-08"]
    assert "Harbour Day" in pb3["sentence"]  # counting it would make them a day late, must not fire
    assert m["PB-4 check-ins"]["facts"]["check_ins"] == 5 and m["PB-6 absence"]["standing"] == "no absence"


def test_prb_5704_the_extension_is_used_and_the_review_overdue(client):
    a, order, m = read(client, "/probation-reviews/PRB-5704/prep")
    assert a["proposal_the_rules_give"] == "for the line manager, the review is overdue"
    f = m["PB-1 probation end"]["facts"]
    assert (f["original_end"], f["end"], f["review_by"]) == ("2026-08-03", "2026-11-03", "2026-11-03")
    pb2 = m["PB-2 review meeting"]
    assert pb2["standing"] == "overdue" and pb2["facts"]["working_days_since"] == 18 and "stays on probation" in pb2["sentence"]
    pb7 = m["PB-7 extension"]
    assert pb7["standing"] == "extension used" and "exactly 3 months" in pb7["sentence"] and "28 Jul 2026" in pb7["sentence"]
    assert m["PB-3 objectives"]["facts"]["last_date"] == "2026-06-01" and m["PB-4 check-ins"]["facts"]["check_ins"] == 4


def test_prb_5705_a_long_run_of_approved_leave_is_silent(client):
    body = get(client, "/probation-reviews/PRB-5705/prep")
    a, order, m = read(client, "/probation-reviews/PRB-5705/prep")
    assert a["proposal_the_rules_give"] == "for the line manager, the rules do not cover it"
    pb1 = m["PB-1 probation end"]
    assert pb1["standing"] == "rules silent" and pb1["facts"]["review_by"] == "2026-12-07" and "not moved" in pb1["sentence"]
    assert m["PB-2 review meeting"]["standing"] == "booked" and "on the review by date" in m["PB-2 review meeting"]["sentence"]
    assert m["PB-6 absence"]["facts"]["covered"] == 25 and m["PB-3 objectives"]["facts"]["last_date"] == "2026-07-07"
    assert order[-1] == ("Note on the review", "personal data point")
    text = json.dumps(body).lower()
    assert "sick" not in text and "health" not in text  # the leave as approved leave only, never its type


def test_reviews_plain_and_not_held(client):
    a, _, _ = read(client, "/probation-reviews/PRB-5710/prep")
    assert a["proposal_the_rules_give"] == "for the line manager, ready for the review"
    assert "PRB-5799" in get(client, "/probation-reviews/PRB-5799/prep", 404)["detail"]


# ------------------------------------------------------------------ Exit and Offboarding Checklist
def test_lvr_5901_on_track_with_holiday_owed(client):
    a, order, m = read(client, "/leavers/LVR-5901/offboarding")
    assert a["proposal_the_rules_give"] == "for the HR operations officer, on track for the last day"
    assert a["working_days_to_last_day"] == 14
    assert m["Notice"]["facts"]["notice_end"] == "2026-12-04" and m["Notice"]["facts"]["days_after"] == 14
    h = m["Holiday"]["facts"]
    assert (h["balance_days"], h["amount"], h["daily_rate"]) == (5.0, 900.0, 180.0) and m["Holiday"]["standing"] == "owed"
    assert m["Handover"]["standing"] == "open" and m["Handover"]["facts"]["due_date"] == "2026-12-11"
    assert [m[k]["standing"] for k in ("Laptop", "Phone", "Badge", "Access")] == ["open"] * 4  # not late, must not fire
    assert m["Final pay"]["facts"]["payroll_month"] == "2026-12" and m["Final pay"]["facts"]["cut_off"] == "2026-12-18T18:00"
    assert m["Exit interview"]["standing"] == "reported done" and "27 Nov 2026" in m["Exit interview"]["sentence"]
    assert m["Final statement"]["standing"] == "open"


def test_lvr_5902_the_statement_marked_ready_while_the_tablet_is_allocated(client):
    a, order, m = read(client, "/leavers/LVR-5902/offboarding")
    assert a["proposal_the_rules_give"] == "for the HR operations officer, hold the final statement"
    assert m["Notice"]["facts"]["days_after"] == 0 and m["Notice"]["standing"] == "met"  # exactly the last day, must not fire
    assert m["Holiday"]["standing"] == "nothing owed" and m["Holiday"]["facts"]["balance_days"] == 0.0  # must not fire
    assert m["Handover"]["standing"] == "reported done" and m["Handover"]["facts"]["due_date"] == "2026-11-12"  # Charter Day out
    assert m["Tablet"]["standing"] == "late" and m["Tablet"]["facts"]["working_days_late"] == 6
    assert m["Access"]["standing"] == "reported done" and m["Final pay"]["facts"]["payroll_month"] == "2026-11"
    assert m["Final statement"]["standing"] == "not met"
    cp = m["Final statement marked ready"]
    assert cp["standing"] == "control point" and "27 Nov 2026 at 11:20" in cp["sentence"] and "tablet" in cp["sentence"]
    assert "11 Nov 2026" in m["Exit interview"]["sentence"]


def test_lvr_5903_notice_short_holiday_overtaken_and_steps_late(client):
    body = get(client, "/leavers/LVR-5903/offboarding")
    a, order, m = read(client, "/leavers/LVR-5903/offboarding")
    assert a["proposal_the_rules_give"] == "for the HR operations officer, steps to chase"
    assert m["Notice"]["standing"] == "not met" and m["Notice"]["facts"]["notice_end"] == "2026-12-16"
    assert m["Notice"]["facts"]["days_after"] == -19
    h = m["Holiday"]["facts"]
    assert m["Holiday"]["standing"] == "overtaken" and (h["balance_days"], h["amount"], h["daily_rate"]) == (-2.0, 200.0, 100.0)
    assert m["Handover"]["standing"] == "reported done" and m["Handover"]["facts"]["due_date"] == "2026-11-20"
    assert m["Handheld scanner"]["facts"]["working_days_late"] == 1 and m["Access"]["facts"]["working_days_late"] == 1
    assert m["Final pay"]["standing"] == "open" and m["Final pay"]["facts"]["payroll_month"] == "2026-12"
    assert m["Exit interview"]["standing"] == "late" and m["Exit interview"]["facts"]["working_days_late"] == 6
    assert m["Final statement"]["standing"] == "open" and "Final statement marked ready" not in m  # must not fire
    assert order[-1] == ("Note on the leaver record", "personal data point")
    assert "family" not in json.dumps(body).lower() and "reason for leaving, with" not in json.dumps(body)


def test_lvr_5904_the_two_records_of_receipt_disagree(client):
    a, order, m = read(client, "/leavers/LVR-5904/offboarding")
    assert a["proposal_the_rules_give"] == "for the HR operations officer, the records disagree"
    by = m["Notice"]["facts"]["by_each_record"]
    assert [(x["notice_end"], x["meets_the_rule"]) for x in by] == [("2027-01-08", True), ("2027-01-15", False)]
    h = m["Holiday"]["facts"]
    assert (h["balance_days"], h["amount"], h["carried_over"]) == (7.0, 1400.0, 5.0)
    assert m["Handover"]["facts"]["due_date"] == "2027-01-01" == m["Exit interview"]["facts"]["due_date"]
    assert m["Final pay"]["facts"]["cut_off"] == "2027-01-20T18:00"


def test_lvr_5905_a_fixed_term_end_is_silent_on_notice(client):
    a, order, m = read(client, "/leavers/LVR-5905/offboarding")
    assert a["proposal_the_rules_give"] == "for the HR operations officer, the rules do not cover it"
    assert a["working_days_to_last_day"] == 9 and m["Notice"]["standing"] == "rules silent"
    h = m["Holiday"]["facts"]
    assert (h["balance_days"], h["amount"], h["daily_rate"]) == (4.5, 432.0, 96.0)
    assert m["Handover"]["facts"]["due_date"] == "2026-12-04" and m["Exit interview"]["standing"] == "reported done"


def test_leavers_plain_and_not_held(client):
    a, _, _ = read(client, "/leavers/LVR-5910/offboarding")
    assert a["proposal_the_rules_give"] == "for the HR operations officer, on track for the last day"
    assert "LVR-5999" in get(client, "/leavers/LVR-5999/offboarding", 404)["detail"]
    assert get(client, "/leavers?last_day=18 Dec 2026")["items"][0]["id"] == "LVR-5901"
    assert "held_apart" not in json.dumps(get(client, "/leavers"))


# ------------------------------------------------------------------ drafts
def test_the_three_saves_are_drafts(client, store):
    g = post(client, "/grievances/GRV-5802/triages", {"rows": [{"point": "Hearer", "what_the_records_show": "x",
                                                                "rule": "GR-4", "mark": "Conflict of interest"}],
                                                       "proposal": "for the employee relations lead, a hearer to appoint"})
    assert g["draft"]["version"] == 1 and store.data["pp_grievances"]["GRV-5802"]["status"] == "open"
    assert get(client, "/grievances/GRV-5802/triage")["drafts_on_file"] == {"grievance_triages": 1}
    p = post(client, "/probation-reviews/PRB-5704/preps", {"rows": [{"point": "PB-2 review meeting",
                                                                     "what_the_records_show": "x", "mark": "overdue"}],
                                                           "proposal": "for the line manager, the review is overdue"})
    assert p["draft"]["version"] == 1 and store.data["pp_probation_reviews"]["PRB-5704"]["outcome"] is None
    o = post(client, "/leavers/LVR-5902/offboarding-checks", {"rows": [{"step": "Tablet", "what_the_records_show": "x",
                                                                        "mark": "late"}],
                                                              "proposal": "for the HR operations officer, hold the final statement"})
    o2 = post(client, "/leavers/LVR-5902/offboarding-checks", {"rows": [{"step": "Tablet", "what_the_records_show": "y",
                                                                         "mark": "late"}],
                                                               "proposal": "for the HR operations officer, hold the final statement"})
    assert (o["draft"]["version"], o2["draft"]["version"]) == (1, 2)
    assert get(client, "/leavers/LVR-5902/offboarding-checks")["items"][0]["rows"][0]["what_the_records_show"] == "x"
    assert store.data["pp_assets"]["AST-5902-3"]["return_reported"] is None
    post(client, "/leavers/LVR-5902/offboarding-checks", {"rows": [{"step": "Tablet", "what_the_records_show": "y",
                                                                    "mark": "verified"}], "proposal": "x"}, 422)
    client.post("/admin/reset/people", headers=H)
    assert "check_drafts" not in store.data["pp_leavers"]["LVR-5902"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    import re
    area = design_notes(ROOT.parent / "hr" / "spec" / "03-employee-relations.md")
    page = (ROOT / "scenarios" / "people-relations.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"\b(?:GRV-58\d{2}|PRB-57\d{2}|LVR-59\d{2})\b", area))
    assert ids and not sorted(i for i in ids if i not in page)


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_no_sentence_counts_0_working_days_late(client):
    for day, path in [("2027-01-02", "/grievances/GRV-5801/triage"), ("2026-12-31", "/grievances/GRV-5801/triage"),
                      ("2027-02-28", "/probation-reviews/PRB-5703/prep"), ("2026-12-25", "/probation-reviews/PRB-5710/prep")]:
        text = json.dumps(get(on(client, day), path))
        assert "with no working day" in text, (day, path)
        for words in ("0 working days late", "0 working days after", "0 working days ago", "0 working days since"):
            assert not re.search(rf"(?<!\d){words}", text), (day, path)


def test_a_resignation_keeps_the_leave_record_held(client):
    c = on(client, "2027-02-16")
    book = c.app.state.ctx.store.data["pp_leave_records"]
    held = {k: dict(v) for k, v in book.items()}
    assert "LB-EMP-3049-2027" in held and "LB-EMP-3209-2027" in held
    for _ in range(3):
        assert c.post("/admin/simulate/leaver-recorded", headers=H).status_code == 200
    book = c.app.state.ctx.store.data["pp_leave_records"]
    assert {k: book[k] for k in held} == held


def test_an_employee_holds_one_leaver_record(client, store):
    made = [client.post("/admin/simulate/leaver-recorded", headers=H).json()["item_id"] for _ in range(3)]
    assert len({store.data["pp_leavers"][i]["employee_id"] for i in made}) == 3
    refused = client.post("/admin/simulate/leaver-recorded", headers=H)
    assert refused.status_code == 409 and refused.json()["detail"].endswith("No resignation was recorded.")
    assert "LVR-5973" not in store.data["pp_leavers"]


def test_an_empty_last_day_is_left_out(client):
    everyone = get(client, "/leavers")
    out = get(client, "/leavers?last_day=")
    assert out["count"] == everyone["count"] > 0 and "date_read" not in out
    assert get(client, "/leavers?last_day=today")["date_read"] == "2026-11-30"

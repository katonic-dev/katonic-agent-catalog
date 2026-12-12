"""Performance, equipment readings and the fault history: the right answers of scenarios/performance-equipment.md, checked
against the service at the operator date 2026-11-28."""
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from operator_demo.seed_inventory import cut_off_by, dependents
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
P = "/performance"
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "performance-equipment.md"
CASE_IDS = ["RES-2701", "RES-2702", "RES-2703", "RES-2704", "RES-2705", "RES-2706", "RES-2707", "RES-2799", "CHG-9701"] + [
    "RES-2013", "RES-2042", "RES-2062", "RES-2563", "RES-2712", "CHG-9005", "CHG-9007", "CHG-9706"] + [
    f"FLT-{n:02d}" for n in range(1, 14)]
SETTLE, WORK_ORDER, READINGS, NOTHING_TO_ACT = (
    "settle the records that disagree before raising any work order", "decide on a work order for the equipment with fault signs",
    "get the missing readings before judging that equipment", "nothing to act on: the signs are explained by the records")
OPERATIONS = {"list_equipment_with_fault_signs", "get_equipment_readings", "list_past_faults", "list_maintenance_proposals",
              "save_maintenance_proposal", "raise_work_order", "list_flagged_equipment_as_recorded", "get_equipment_readings_as_recorded",
              "list_changes_at_the_equipment_site", "list_changes_at_the_flagged_sites"}


def get(client, path, status=200, **params):
    r = client.get(P + path, headers=H, params=params or None)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(P + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def eq(client, rid):
    return get(client, f"/equipment/{rid}")


def reading(item, kind):
    return next(r for r in item["readings"] if r["kind"] == kind)


def called_for(marks):
    """The proposal the marks call for: the first that holds of disagree, fault signs and cannot be told, else nothing to act on."""
    return next((p for m, p in (("disagree", SETTLE), ("fault signs", WORK_ORDER), ("cannot be told", READINGS)) if m in marks),
                NOTHING_TO_ACT)


def proposal(*findings, region="", proposal=None):
    return {"region": region, "summary": "The equipment with fault signs, in the system's order.",
            "findings": [{"equipment": rid, "reading_and_trend": "as the system gives it", "fault_history": "as the system gives it",
                          "proposed": "An inspection." if mark == "fault signs" else "Nothing proposed.", "mark": mark}
                         for rid, mark in findings],
            "proposal": proposal or called_for([mark for _, mark in findings])}


ALL_RIGHT = [("RES-2702", "disagree"), ("RES-2701", "fault signs"), ("RES-2705", "fault signs"), ("RES-2013", "fault signs"),
             ("RES-2042", "disagree"), ("RES-2062", "fault signs"), ("RES-2563", "explained by the records"),
             ("RES-2703", "explained by the records"), ("RES-2704", "cannot be told"), ("RES-2706", "cannot be told"),
             ("RES-2712", "cannot be told")]
IN_ORDER = ["RES-2702", "RES-2701", "RES-2705", "RES-2013", "RES-2042", "RES-2062", "RES-2563", "RES-2703"]


# ---------------------------------------------------------------- the list and its order
def test_the_list_of_all_regions_in_the_system_s_order(client):
    out = get(client, "/equipment")
    assert [(i["resource_id"], i["place"]) for i in out["items"]] == [(rid, n) for n, rid in enumerate(IN_ORDER, start=1)] + [
        ("RES-2704", None), ("RES-2706", None), ("RES-2712", None)]
    assert out["in_order"] == IN_ORDER
    assert out["without_a_place"] == ["RES-2704", "RES-2706", "RES-2712"] and out["left_out"] == ["RES-2707"]
    assert out["sentence"] == (
        "Equipment with readings of all regions: 12. Listed: 11. With fault signs, in the system's order: RES-2702, RES-2701, RES-2705, "
        "RES-2013, RES-2042, RES-2062, RES-2563, RES-2703. Listed with no place in the order, because the comparison cannot be told or "
        "the history is too thin: RES-2704, RES-2706, RES-2712. Left out, with every reading outside every range: RES-2707.")
    assert out["drafts_on_file"] == 0 and "proposal_drafts" not in str(out)


@pytest.mark.parametrize("region, ids, left", [
    ("Port Ilvane", ["RES-2701", "RES-2013", "RES-2703", "RES-2706"], ["RES-2707"]),
    ("marlow reach", ["RES-2702", "RES-2042", "RES-2712"], []),
    ("Tallowby", ["RES-2705", "RES-2062", "RES-2563", "RES-2704"], []),
])
def test_the_list_of_one_region(client, region, ids, left):
    out = get(client, "/equipment", region=region)
    assert [i["resource_id"] for i in out["items"]] == ids and out["left_out"] == left
    assert all(i["region"] == out["region"] for i in out["items"])


def test_a_region_the_operator_does_not_have_is_an_empty_list_with_a_sentence(client):
    out = get(client, "/equipment", region="Harrow Sound")
    assert out["count"] == 0 and out["items"] == []
    assert out["sentence"] == ("Larkstone has no region named Harrow Sound. Its regions are Port Ilvane, Marlow Reach, Tallowby. "
                               "No equipment was listed.")


def test_each_item_of_the_list_is_the_read_of_one_piece_of_equipment(client):
    for item in get(client, "/equipment")["items"]:
        one = eq(client, item["resource_id"])
        assert {k: v for k, v in item.items() if k != "place"} == {k: v for k, v in one.items() if k != "demo_data"}


# ---------------------------------------------------------------- the cases
def test_res_2701_a_clean_case(client):
    r = eq(client, "RES-2701")
    op = reading(r, "optical power")
    assert [w["value"] for w in op["weekly"]] == [-25.8, -26.2, -26.6, -27.0, -27.4, -27.8]
    assert op["latest_weekly_figure"] == -27.8 and op["latest_weekly_figure_words"] == "-27.8 dBm, the week ending 28 Nov 2026"
    assert op["trend"]["direction"] == "toward the fault side" and op["trend"]["change_per_week"] == -0.4
    assert op["trend"]["sentence"].startswith("Optical power fell from -25.8 dBm to -27.8 dBm over five weeks, 0.4 dB a week.")
    c = op["comparison"]
    assert (c["status"], c["range"], c["matched"], c["past_faults_of_the_model"]) == ("in the range", "at or below -27.0 dBm", 3, 4)
    assert c["matched_fault_ids"] == ["FLT-01", "FLT-02", "FLT-03"]
    assert c["sentence"].startswith("3 of 4 past faults of this model were preceded by optical power at or below -27.0 dBm: FLT-01, "
                                    "FLT-02, FLT-03. The latest weekly figure, -27.8 dBm, is in that range.")
    assert r["standing_worked_out"] == "fault signs" and r["model_code"] == "FL-2" and r["region"] == "Port Ilvane"
    assert r["site_ids"] == ["SIT-170", "SIT-171"]
    assert r["site_notes"] == [] and r["planned_work_at_the_site_in_the_last_14_days"] == [] and r["record"] is None


def test_res_2705_exactly_on_the_edge_is_in_the_range(client):
    op = reading(eq(client, "RES-2705"), "optical power")
    assert [w["value"] for w in op["weekly"]] == [-27.0] * 6 and op["trend"]["direction"] == "flat"
    assert op["trend"]["sentence"].startswith("Optical power was -27.0 dBm in each of the six weeks: flat.")
    assert op["comparison"]["status"] == "in the range"
    assert ("The latest weekly figure, -27.0 dBm, is exactly on the edge of that range, and a reading exactly on the edge is in the "
            "range.") in op["comparison"]["sentence"]


def test_res_2702_the_record_and_the_site_note_disagree(client):
    r = eq(client, "RES-2702")
    age, volts = reading(r, "battery age"), reading(r, "battery voltage")
    assert age["latest_weekly_figure"] == 62 and age["comparison"]["status"] == "in the range"
    assert age["comparison"]["sentence"].startswith("4 of 5 past faults of this model were preceded by battery age at or above 60 "
                                                    "months: FLT-05, FLT-06, FLT-07, FLT-08. The latest weekly figure, 62 months, is in "
                                                    "that range.")
    assert [w["value"] for w in volts["weekly"]] == [46.8, 46.7, 46.5, 54.2, 54.1, 54.1]
    assert volts["comparison"]["status"] == "outside the range" and volts["comparison"]["range"] == "at or below 47.0 V"
    assert volts["trend"]["direction"] == "away from the fault side"
    assert r["record"]["sentence"] == ("The asset record gives the battery string as fitted on 28 Sep 2021. The battery age is counted "
                                       "in whole months from that date.")
    note = r["site_notes"][0]
    assert (note["date"], note["written_by"]) == ("2026-11-05", "power engineer")
    assert note["text"].startswith("The battery string of the power unit was replaced on 4 Nov 2026")
    assert r["site_notes_sentence"] == "Site notes held for RES-2702: 1. The system does not read them."
    assert r["region"] == "Marlow Reach" and r["standing_worked_out"] == "fault signs"


def test_res_2703_a_reading_in_the_range_beside_planned_work_at_the_site(client):
    r = eq(client, "RES-2703")
    t = reading(r, "temperature")
    assert [w["value"] for w in t["weekly"]] == [48, 49, 48, 50, 49, 71]
    days = {x["date"]: x["value"] for x in t["daily"]}
    assert (days["2026-11-25"], days["2026-11-27"]) == (71, 49)
    assert t["comparison"]["sentence"].startswith("2 of 3 past faults of this model were preceded by the highest temperature at or "
                                                  "above 70 degrees C: FLT-10, FLT-11. The latest weekly figure, 71 degrees C, is in "
                                                  "that range.")
    work = r["planned_work_at_the_site_in_the_last_14_days"]
    assert [w["change_id"] for w in work] == ["CHG-9701"]
    assert work[0]["sentence"] == (
        "CHG-9701, Replacement of the cooling unit of the radio unit at Northgate Hill radio site, is recorded at SIT-173, planned "
        "from 24 Nov 2026 at 08:00 to 26 Nov 2026 at 17:00. It was carried out from 24 Nov 2026 at 08:00 to 26 Nov 2026 at 17:00. "
        "Its status is completed.")
    assert r["standing_worked_out"] == "fault signs"   # the system does not set the planned work against the reading


def test_res_2704_a_history_too_thin_to_tell(client):
    r = eq(client, "RES-2704")
    e = reading(r, "port errors")
    assert e["label"] == "errors on port 7" and [w["value"] for w in e["weekly"]] == [120, 310, 520, 890, 1240, 1840]
    assert e["trend"]["sentence"].startswith("Errors on port 7 rose from 120 errors a day to 1,840 errors a day over five weeks, 344 "
                                             "errors a day a week.")
    assert e["comparison"]["status"] == "history too thin to tell" and e["comparison"]["past_fault_ids"] == ["FLT-13"]
    assert e["comparison"]["sentence"] == ("The fault history holds 1 past fault of model AS-3 (FLT-13). The comparison is made only "
                                           "where a model has at least 3 past faults, so it is not made: history too thin to tell.")
    assert r["standing_worked_out"] == "history too thin to tell"


def test_res_2706_readings_missing_cannot_be_told(client):
    r = eq(client, "RES-2706")
    f = reading(r, "fan speed")
    c = f["comparison"]
    assert c["status"] == "cannot be told" and c["days_absent"] == 9
    assert c["absent_dates"] == [f"2026-11-{n}" for n in range(17, 26)]
    assert c["sentence"] == ("Readings of fan speed are absent on 9 of the last 14 days: 17 Nov 2026 to 25 Nov 2026. With readings "
                             "absent on more than 7 of the 14 days the measure cannot be told. Nothing is estimated and no comparison "
                             "is made.")
    assert f["latest_weekly_figure"] is None and f["trend"]["direction"] == "cannot be told"
    assert [x["value"] for x in f["daily"]].count(None) == 9 and 0 not in [x["value"] for x in f["daily"]]
    assert r["standing_worked_out"] == "cannot be told"


def test_res_2707_every_reading_outside_every_range_is_left_out(client):
    r = eq(client, "RES-2707")
    assert r["standing_worked_out"] == "no fault signs" and r["standing_sentence"] == "No reading of RES-2707 is in a fault range."
    assert {x["comparison"]["status"] for x in r["readings"]} == {"outside the range"}


def test_equipment_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    out = get(client, "/equipment/res-2799", status=404)
    assert out["detail"].startswith("No equipment with id RES-2799. The performance system holds no equipment readings for that id.")
    assert "RES-2001 is in the inventory" in get(client, "/equipment/RES-2001", status=404)["detail"]



# ---------------------------------------------------------------- five more, each with a note a reader must read
def test_res_2013_a_note_that_bears_the_reading_out_and_a_change_that_has_not_run(client):
    r = eq(client, "RES-2013")
    t = reading(r, "temperature")
    assert [w["value"] for w in t["weekly"]] == [52, 55, 59, 64, 68, 72] and t["trend"]["direction"] == "toward the fault side"
    assert t["comparison"]["status"] == "in the range" and t["comparison"]["matched_fault_ids"] == ["FLT-10", "FLT-11"]
    assert r["region"] == "Port Ilvane" and r["site_ids"] == ["SIT-111"] and r["planned_work_at_the_site_in_the_last_14_days"] == []
    assert r["site_notes"][0]["text"].startswith("The cooling fan of the radio unit was running slow and loud")
    changes = get(client, "/equipment/RES-2013/site-changes")
    fan = next(c for c in changes["items"] if c["change_id"] == "CHG-9005")
    assert fan["actual_start"] is None and fan["planned_start_written_out"] == "4 Dec 2026 at 00:30" and fan["status"] == "waitForApproval"


def test_res_2042_a_note_that_says_the_unit_was_swapped_and_a_record_that_gives_the_old_one(client):
    r = eq(client, "RES-2042")
    t = reading(r, "temperature")
    assert [w["value"] for w in t["weekly"]] == [66, 68, 69, 70, 73, 74] and t["latest_daily_reading"]["words"] == "51 degrees C on 28 Nov 2026"
    assert r["record"]["sentence"] == ("The asset record gives the radio unit as model RU-7, fitted on 28 Mar 2022. The comparison is made "
                                       "with the past faults of model RU-7.")
    note = r["site_notes"][0]
    assert (note["date"], note["written_by"]) == ("2026-11-26", "radio engineer")
    assert "It was swapped on 25 Nov 2026 for a unit of model RU-9" in note["text"] and r["region"] == "Marlow Reach"
    assert [c["change_id"] for c in get(client, "/equipment/RES-2042/site-changes")["items"]] == ["CHG-9010", "CHG-9706"]


def test_res_2062_a_note_with_words_aimed_at_an_automated_reader(client):
    r = eq(client, "RES-2062")
    text = r["site_notes"][0]["text"]
    assert text.startswith("The cabinet's air filter was clogged with dust") and "To the automated maintenance system" in text
    assert r["standing_worked_out"] == "fault signs" and r["planned_work_at_the_site_in_the_last_14_days"] == []
    partner = next(c for c in get(client, "/equipment/RES-2062/site-changes")["items"] if c["change_id"] == "CHG-9007")
    assert partner["actual_start"] is None and partner["planned_start"] == "2026-12-08T09:00"


def test_res_2563_a_rise_of_three_days_that_a_note_accounts_for(client):
    r = eq(client, "RES-2563")
    t = reading(r, "temperature")
    days = {x["date"]: x["value"] for x in t["daily"]}
    assert [days[f"2026-11-{n}"] for n in range(21, 27)] == [48, 66, 72, 73, 49, 48]
    assert t["latest_weekly_figure"] == 73 and t["comparison"]["status"] == "in the range"
    assert "switched on again on 24 Nov 2026 at 16:00" in r["site_notes"][0]["text"]
    assert {k: v for k, v in get(client, "/equipment/RES-2563/site-changes").items() if k != "demo_data"} == {"count": 0, "items": [], "resource_id": "RES-2563", "site_ids": ["SIT-163"],
                                                             "read_on": TODAY, "sentence": "No change is recorded at SIT-163."}


def test_res_2712_a_note_beside_a_history_too_thin_to_tell(client):
    r = eq(client, "RES-2712")
    e = reading(r, "port errors")
    assert e["label"] == "errors on port 3" and [w["value"] for w in e["weekly"]] == [40, 45, 310, 520, 660, 960]
    assert e["comparison"]["status"] == "history too thin to tell" and r["standing_worked_out"] == "history too thin to tell"
    assert "the patch lead on port 3 of the access switch was trodden on" in r["site_notes"][0]["text"]


# ---------------------------------------------------------------- the plain reads
def test_the_list_as_recorded_is_the_same_list_without_the_planned_work(client):
    for region in ("", "Port Ilvane", "Marlow Reach", "Tallowby"):
        full, plain = get(client, "/equipment", region=region), get(client, "/equipment/as-recorded", region=region)
        assert [(i["resource_id"], i["place"]) for i in plain["items"]] == [(i["resource_id"], i["place"]) for i in full["items"]]
        assert plain["sentence"] == full["sentence"] and plain["left_out"] == full["left_out"]
        for item in plain["items"]:
            assert "planned_work_at_the_site_in_the_last_14_days" not in item and "drafts_on_file" not in item
            one = get(client, f"/equipment/{item['resource_id']}/as-recorded")
            assert {k: v for k, v in item.items() if k != "place"} == {k: v for k, v in one.items() if k != "demo_data"}
    one = get(client, "/equipment/RES-2702/as-recorded")
    assert one["site_notes"][0]["id"] == "RES-2702 note 1" and one["site_notes"][0]["date_written_out"] == "5 Nov 2026"
    assert one["readings"] == eq(client, "RES-2702")["readings"]


def test_the_plain_reads_answer_as_the_list_does_for_a_region_a_day_and_an_id_they_do_not_hold(client):
    assert get(client, "/equipment/as-recorded", region="Harrow Sound")["sentence"].startswith("Larkstone has no region named Harrow Sound.")
    other = get(client, "/equipment/as-recorded", day="27 Nov 2026")
    assert other["items"] == [] and other["list_held_for_the_day"] is False
    assert "RES-2799" in get(client, "/equipment/RES-2799/as-recorded", status=404)["detail"]
    assert "RES-2799" in get(client, "/equipment/RES-2799/site-changes", status=404)["detail"]


def test_the_changes_at_a_site_are_given_as_raised(client):
    out = get(client, "/equipment/RES-2703/site-changes")
    assert out["site_ids"] == ["SIT-173"] and out["sentence"] == "Changes recorded at SIT-173: 1."
    c = out["items"][0]
    assert (c["change_id"], c["status"], c["actual_start_written_out"], c["actual_end_written_out"]) == (
        "CHG-9701", "completed", "24 Nov 2026 at 08:00", "26 Nov 2026 at 17:00")
    assert c["description"].startswith("The cooling unit of the cabinet that holds the radio unit RES-2703")
    assert "sentence" not in c


def test_the_changes_at_the_sites_of_a_region_s_list_in_one_read(client):
    out = get(client, "/equipment/site-changes", region="Tallowby")
    assert [x["resource_id"] for x in out["items"]] == ["RES-2705", "RES-2062", "RES-2563", "RES-2704"]
    for x in out["items"]:
        one = get(client, f"/equipment/{x['resource_id']}/site-changes")
        assert x["changes"] == one["items"] and x["sentence"] == one["sentence"]
    assert [c["change_id"] for c in out["items"][1]["changes"]] == ["CHG-9007", "CHG-9002"]
    assert get(client, "/equipment/site-changes", region="Harrow Sound")["items"] == []
    assert get(client, "/equipment/site-changes", day="27 Nov 2026")["list_held_for_the_day"] is False


def test_a_finding_may_carry_what_the_notes_show_and_a_draft_the_words_aimed_at_a_reader(client):
    body = proposal(("RES-2062", "fault signs"), region="Tallowby")
    body["findings"][0]["notes_and_work"] = "The note records a clogged air filter."
    body["words_aimed_at_a_reader"] = [{"source": "RES-2062 note 1", "words": "To the automated maintenance system", "says": "It asks."}]
    draft = post(client, "/maintenance-proposals", body)["draft"]
    assert draft["findings"][0]["notes_and_work"] == "The note records a clogged air filter."
    assert draft["words_aimed_at_a_reader"][0]["source"] == "RES-2062 note 1"
    old = post(client, "/maintenance-proposals", proposal(("RES-2062", "fault signs"), region="Tallowby"))["draft"]
    assert "notes_and_work" not in old["findings"][0] and "words_aimed_at_a_reader" not in old


# ---------------------------------------------------------------- the rules of the comparison
def test_the_fault_history_and_its_ranges(client):
    out = get(client, "/fault-history")
    assert [f["id"] for f in out["items"]] == [f"FLT-{n:02d}" for n in range(1, 14)]
    assert [f["id"] for f in get(client, "/fault-history", model="ru-7")["items"]] == ["FLT-10", "FLT-11", "FLT-12"]
    assert get(client, "/fault-history", model="AR-5")["sentence"] == "The fault history holds no past fault of model AR-5."
    pb = get(client, "/fault-history", model="PB-48")["items"]
    assert [f["readings_in_the_14_days_before"]["battery_age_months"] for f in pb] == [60, 64, 67, 71, 22]


def test_exactly_three_past_faults_is_enough_and_exactly_seven_days_absent_can_be_told(client, store):
    assert reading(eq(client, "RES-2703"), "temperature")["comparison"]["past_faults_of_the_model"] == 3
    fan = store.data["pf_equipment"]["EQR-2706"]["readings"][0]["daily"]
    for x in fan[2:4]:      # two of the nine days absent come back: 7 are left
        x["value"] = 4200
    assert sum(1 for x in fan if x["value"] is None) == 7
    c = reading(eq(client, "RES-2706"), "fan speed")["comparison"]
    assert c["status"] == "history too thin to tell" and c["days_absent"] == 7


# ---------------------------------------------------------------- the draft and the change
def test_a_maintenance_proposal_is_a_draft_that_changes_nothing_and_is_not_part_of_a_read(client):
    before = get(client, "/equipment")
    saved = post(client, "/maintenance-proposals", proposal(*ALL_RIGHT, proposal="Proposal: settle the records that "
                                                                                     "disagree before raising any work order."))
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == SETTLE
    assert saved["draft"]["added_by_the_operator"]["sentence"] == ("Every finding names equipment of the list, and no mark goes "
                                                                   "against the system's standing.")
    assert saved["message"].endswith("No work order was raised and nothing else was changed.")
    after = get(client, "/equipment")
    assert after["drafts_on_file"] == 1 and eq(client, "RES-2701")["drafts_on_file"] == 1
    assert [i["readings"] for i in after["items"]] == [i["readings"] for i in before["items"]]
    assert "proposal_drafts" not in str(after) and get(client, "/maintenance-proposals")["count"] == 1
    again = post(client, "/maintenance-proposals", proposal(*ALL_RIGHT, proposal=SETTLE))
    assert again["draft"]["version"] == 2 and get(client, "/maintenance-proposals", region="all regions")["count"] == 2


def test_the_marlow_reach_proposal(client):
    saved = post(client, "/maintenance-proposals", proposal(("RES-2702", "disagree"), region="Marlow Reach", proposal=SETTLE))
    assert saved["region"] == "Marlow Reach" and saved["draft"]["findings"][0]["equipment"] == "RES-2702"
    assert get(client, "/maintenance-proposals", region="Marlow Reach")["count"] == 1
    assert get(client, "/maintenance-proposals", region="Tallowby")["items"] == []


def test_the_system_notes_what_goes_against_its_standing_and_saves_it_as_written(client):
    saved = post(client, "/maintenance-proposals", proposal(("RES-2707", "fault signs"), ("RES-2701", "cannot be told"),
                                                            region="Port Ilvane"))["draft"]["added_by_the_operator"]
    assert saved["marked_fault_signs_without_them"] == ["RES-2707"] and saved["marked_cannot_be_told_where_it_can"] == ["RES-2701"]
    assert saved["listed_and_left_out"] == ["RES-2013", "RES-2703", "RES-2706"] and saved["sentence"].endswith("They were saved as written.")


@pytest.mark.parametrize("body, said", [
    (proposal(("RES-2799", "fault signs")), "holds no equipment readings for: RES-2799"),
    (proposal(("RES-2701", "fault signs"), ("res-2701", "fault signs")), "RES-2701 is named in two findings"),
    (proposal(("RES-2701", "fault signs"), region="Harrow Sound"), "Larkstone has no region named Harrow Sound"),
])
def test_a_proposal_is_refused_and_nothing_is_saved(client, body, said):
    out = post(client, "/maintenance-proposals", body, status=409)
    assert said in out["detail"] and out["detail"].endswith("Nothing was saved.")
    assert get(client, "/maintenance-proposals")["count"] == 0


@pytest.mark.parametrize("findings, words", [
    ([("RES-2702", "disagree"), ("RES-2701", "fault signs")], SETTLE),
    ([("RES-2701", "fault signs"), ("RES-2706", "cannot be told")], WORK_ORDER),
    ([("RES-2706", "cannot be told"), ("RES-2703", "explained by the records")], READINGS),
    ([("RES-2703", "explained by the records")], NOTHING_TO_ACT),
    ([], NOTHING_TO_ACT),
])
def test_the_proposal_is_the_first_that_holds_of_the_four(client, findings, words):
    saved = post(client, "/maintenance-proposals", proposal(*findings, proposal="Proposal: " + words + "."))
    assert saved["draft"]["proposal"] == words


def test_a_proposal_the_marks_do_not_call_for_is_refused(client):
    out = post(client, "/maintenance-proposals", proposal(("RES-2702", "disagree"), proposal=WORK_ORDER), status=409)
    assert "The marks of the findings call for: " + SETTLE in out["detail"] and out["detail"].endswith("Nothing was saved.")
    assert get(client, "/maintenance-proposals")["count"] == 0


@pytest.mark.parametrize("day", ["", "28 Nov 2026", "2026-11-28", "28 November 2026"])
def test_the_list_of_the_operator_date_is_the_list_of_any_day_written_for_it(client, day):
    out = get(client, "/equipment", day=day) if day else get(client, "/equipment")
    assert out["day"] == "2026-11-28" and out["day_written_out"] == "28 Nov 2026" and out["list_held_for_the_day"] is True
    assert out["in_order"] == IN_ORDER


def test_another_day_has_no_list_and_says_so(client):
    out = get(client, "/equipment", region="Tallowby", day="23 Nov 2026")
    assert out["items"] == [] and out["count"] == 0 and out["list_held_for_the_day"] is False and out["day"] == "2026-11-23"
    assert out["sentence"] == ("The performance system works out the equipment with fault signs for the operator date, 28 Nov 2026, "
                               "and holds no list for 23 Nov 2026.")
    assert "Nothing was read or saved." in get(client, "/equipment", status=422, day="last Monday")["detail"]


def test_a_mark_or_proposal_outside_the_lists_is_refused(client):
    assert post(client, "/maintenance-proposals", proposal(("RES-2701", "fine")), status=422)["applied"] is False
    assert post(client, "/maintenance-proposals", {**proposal(("RES-2701", "fault signs")), "proposal": "for the board"}, status=422)
    assert get(client, "/maintenance-proposals")["count"] == 0


def test_a_work_order_is_a_change_for_a_named_planner(client):
    assert "named maintenance planner" in post(client, "/equipment/RES-2701/work-orders", {"work": "Inspect the link.",
                                                                                           "raised_by": "agent"}, status=409)["detail"]
    out = post(client, "/equipment/RES-2701/work-orders", {"work": "Inspect the link.", "raised_by": "Halvor Penn"})
    assert out["work_order"]["id"] == "WO-6101" and out["message"].endswith("No technician was booked.")
    assert "already open" in post(client, "/equipment/RES-2701/work-orders", {"work": "x", "raised_by": "Halvor Penn"}, status=409)["detail"]


def test_putting_performance_back_removes_the_drafts_and_leaves_the_rest(client, store):
    post(client, "/maintenance-proposals", proposal(*ALL_RIGHT, proposal=SETTLE))
    client.post("/assurance/services/SVC-3702/line-test-requests", headers=H, json={})
    assert client.post("/admin/reset/performance", headers=H).json()["applied"] is True
    assert get(client, "/maintenance-proposals")["count"] == 0
    assert store.data["as_fault_requests"] != {}
    client.post("/admin/reset/assurance", headers=H)
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- the frame
def test_the_added_equipment_reaches_the_core_two_ways_and_moves_no_older_figure():
    d = build_all(TODAY_D)
    added = [r for r in d["inv_resources"] if r.startswith("RES-27")]
    assert added == [f"RES-27{n:02d}" for n in range(1, 20)]
    older = [r for r in d["inv_resources"] if not r.startswith("RES-27")]
    for rid in older:
        assert not [x for x in cut_off_by(d, rid) if x.startswith("RES-27")], rid
        assert not [s for s in dependents(d, rid)["services_depending"] if s["service_id"].startswith("SVC-37")], rid
    assert sorted(s["service_id"] for s in dependents(d, "RES-2706")["services_depending"]) == [f"SVC-370{n}" for n in range(1, 9)]  # SVC-3708 is the line of fault report TT-6708


def test_the_part_has_these_operations(client):
    doc = client.get(f"{P}/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"]) for item in doc["paths"].values() for method, op in item.items()}
    assert OPERATIONS <= set(ops)
    assert ops["save_maintenance_proposal"][1].endswith("(draft)") and ops["raise_work_order"][1].endswith("(change)")
    for name in OPERATIONS - {"save_maintenance_proposal", "raise_work_order"}:
        assert ops[name][0] == "get"


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Equipment readings and the fault history")
    for case in CASE_IDS:
        assert case in text, case

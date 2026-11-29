"""The licensing system, part 3: inspection reports, the inspection standard and the follow-up table. Every right answer
of scenarios/licensing-inspections.md proved against the service, and every refusal."""
import copy
from pathlib import Path

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "licensing-inspections.md"
EHM, BCO = "for the environmental health manager to consider a notice", "for the building control officer to consider a notice"


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def findings(client, rid):
    return {m["finding_id"]: m for m in get(client, f"/inspection-reports/{rid}")["added_by_the_authority"]["finding_measures"]}


def test_the_standard_and_the_follow_up_table(client):
    b = get(client, "/inspection-standard")
    assert [i["id"] for i in b["items"]] == [f"IS-{n}" for n in range(1, 13)]
    assert [i["severity"] for i in b["items"]][:4] == ["critical", "major", "major", "major"]
    assert b["items"][2]["reading_limit"] == {"most_c": 8.0} and b["items"][3]["reading_limit"] == {"least_c": 63.0}
    assert [r["id"] for r in b["follow_up_rules"]] == [f"FU-{n}" for n in range(1, 7)]


def test_the_clock_run_lists_the_reports_filed_the_working_day_before(client):
    run = get(client, "/inspection-reports")
    assert [r["id"] for r in run["items"]] == ["INR-5401", "INR-5402", "INR-5403"]
    assert run["sentence"] == ("Looked for: reports filed on 27 Nov 2026, the working day before the authority date. Found 3.")
    assert "findings" not in run["items"][0] and run["items"][0]["findings_count"] == 5
    assert [r["id"] for r in get(client, "/inspection-reports?filed_on=26 Nov 2026")["items"]] == ["INR-5404", "INR-5405",
                                                                                                   "INR-5406"]
    assert [r["id"] for r in get(client, "/inspection-reports?premises_id=PRM-1107")["items"]] == ["INR-5402", "INR-5481",
                                                                                                   "INR-5482"]
    none = get(client, "/inspection-reports?filed_on=2026-11-28")
    assert none["count"] == 0 and "holds no inspection report that matches" in none["sentence"]
    assert "is not a date" in get(client, "/inspection-reports?filed_on=someday")["sentence"]


def test_a_report_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/inspection-reports/INR-5499", "/inspection-reports/INR-5499/follow-ups"):
        assert get(client, path, 404)["detail"] == ("No inspection report with id INR-5499. The licensing system holds no "
                                                    "inspection report with that id. Nothing else was looked up and nothing "
                                                    "was saved.")


def test_inr_5401_a_repeat_a_minor_two_findings_to_settle_and_one_put_right(client):
    b = get(client, "/inspection-reports/INR-5401")["added_by_the_authority"]
    assert b["for_whom"] == "the environmental health manager" and b["inspector"]["name"] == "Ravi Penhallow"
    assert b["follow_up_by_finding"] == {"FND-5501": EHM, "FND-5502": "advice letter", "FND-5503": "records disagree",
                                         "FND-5504": "standard silent", "FND-5505": "no action"}
    assert b["findings_to_settle_first"] == ["FND-5503", "FND-5504"]
    f = {m["finding_id"]: m for m in b["finding_measures"]}
    assert (f["FND-5501"]["severity"], f["FND-5501"]["repeat"], f["FND-5501"]["follow_up_rule"]) == ("major", True, "FU-5")
    assert f["FND-5501"]["repeat_window_starts"] == "2024-11-26"
    assert f["FND-5501"]["earlier_findings"][0]["finding_id"] == "FND-5580"
    assert f["FND-5501"]["earlier_findings"][0]["inspected_written_out"] == "3 Mar 2025"
    assert (f["FND-5502"]["severity"], f["FND-5502"]["repeat"], f["FND-5502"]["follow_up_rule"]) == ("minor", False, "FU-2")
    assert f["FND-5503"]["severity"] is None and [r["reading_c"] for r in f["FND-5503"]["readings"]] == [58.0, 66.0]
    assert f["FND-5503"]["sentence"] == ("IS-4. The inspector's note gives 58.0 °C; the probe log PL-5401-3 at 10:35 gives "
                                         "66.0 °C. The two records disagree; neither is chosen and no severity is applied.")
    assert f["FND-5504"]["sentence"] == ("No item of the inspection standard covers this finding, so the standard gives no "
                                         "severity and no follow-up.")
    assert (f["FND-5505"]["severity"], f["FND-5505"]["follow_up_rule"]) == ("minor", "FU-1")


def test_inr_5402_re_inspection_dates_and_a_repeat_that_must_not_fire(client):
    f = findings(client, "INR-5402")
    assert (f["FND-5511"]["follow_up"], f["FND-5511"]["re_inspection_by"]) == ("re-inspection by 11 Dec 2026", "2026-12-11")
    assert (f["FND-5512"]["repeat"], f["FND-5512"]["follow_up_rule"], f["FND-5512"]["follow_up"]) == (
        True, "FU-3", "re-inspection by 18 Dec 2026")
    assert f["FND-5512"]["repeat_window_starts_written_out"] == "27 Nov 2024"
    assert f["FND-5513"]["repeat"] is False and f["FND-5513"]["follow_up"] == "advice letter"
    assert f["FND-5513"]["earlier_findings"][0]["inside_the_window"] is False
    assert f["FND-5513"]["earlier_findings"][0]["inspected_written_out"] == "26 Nov 2024"
    b = get(client, "/inspection-reports/INR-5402")["added_by_the_authority"]
    assert b["for_whom"] == "the building control officer" and b["findings_to_settle_first"] == []


def test_a_finding_on_the_first_day_of_the_window_is_a_repeat(client, store):
    store.data["lc_inspection_reports"]["INR-5482"]["inspected_on"] = "2024-11-27"
    f = findings(client, "INR-5402")["FND-5513"]
    assert f["repeat"] is True and f["follow_up"] == "re-inspection by 18 Dec 2026"


def test_inr_5403_critical_major_and_a_reading_exactly_on_the_limit(client):
    f = findings(client, "INR-5403")
    assert (f["FND-5521"]["severity"], f["FND-5521"]["follow_up"]) == ("critical", EHM)
    assert f["FND-5522"]["follow_up"] == "re-inspection by 10 Dec 2026"
    assert (f["FND-5523"]["severity"], f["FND-5523"]["follow_up"]) == ("meets the item", "no action")
    assert f["FND-5523"]["sentence"] == ("IS-3: 8.0 °C is at or below the limit of 8.0 °C, exactly on the limit, so the reading "
                                         "meets the item. FU-1: no action.")


def test_a_reading_just_above_the_limit_is_major(client, store):
    finding = store.data["lc_inspection_reports"]["INR-5403"]["findings"][2]
    finding["reading_c"], finding["attachment"]["reading_c"] = 8.1, 8.1
    f = findings(client, "INR-5403")["FND-5523"]
    assert f["severity"] == "major" and f["follow_up"] == "re-inspection by 10 Dec 2026"


def test_a_building_repeat_of_a_major_item_goes_to_the_building_control_officer(client, store):
    store.data["lc_inspection_reports"]["INR-5481"]["findings"][0]["standard_item"] = "IS-9"
    assert findings(client, "INR-5402")["FND-5511"]["follow_up"] == BCO


def test_a_follow_up_is_a_draft_that_takes_the_words_an_agent_writes(client):
    before = copy.deepcopy(get(client, "/inspection-reports/INR-5402"))
    rows = [{"finding": "FND-5511", "what_the_report_shows": "Pallets block the rear fire exit.",
             "proposed_follow_up": "Re-inspection by 11 Dec 2026."},
            {"finding": "FND-5513", "what_the_report_shows": "A loose handrail.", "proposed_follow_up": "Advice Letter"}]
    saved = post(client, "/inspection-reports/INR-5402/follow-ups",
                 {"rows": rows, "proposal": "Proposal: for the building control officer, every finding has a follow-up."})
    assert saved["kind"] == "draft" and [r["proposed_follow_up"] for r in saved["draft"]["rows"]] == [
        "re-inspection by 11 Dec 2026", "advice letter"]
    after = get(client, "/inspection-reports/INR-5402")
    assert after["drafts_on_file"] == {"inspection_follow_ups": 1} and "follow_up_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    bad = [{"finding": "FND-5511", "what_the_report_shows": "x", "proposed_follow_up": "serve a notice"}]
    assert post(client, "/inspection-reports/INR-5402/follow-ups",
                {"rows": bad, "proposal": "for the building control officer, every finding has a follow-up"}, 422)["applied"] is False
    assert post(client, "/inspection-reports/INR-5402/follow-ups", {"rows": rows, "proposal": "serve the notice"}, 422)
    assert get(client, "/inspection-reports/INR-5402/follow-ups")["count"] == 1


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Inspection reports")
    for cid in ("INR-5401", "INR-5402", "INR-5403", "INR-5499", "INR-5404", "INR-5405", "INR-5406", "FND-5501", "FND-5502",
                "FND-5503", "FND-5504", "FND-5505", "FND-5511", "FND-5512", "FND-5513", "FND-5521", "FND-5522", "FND-5523",
                "FND-5580", "FND-5591", "FND-5592"):
        assert cid in text, cid
    for figure in ("11 Dec 2026", "18 Dec 2026", "10 Dec 2026", "26 Nov 2024", "27 Nov 2024", "8.0 °C", "| # |"):
        assert figure in text, figure

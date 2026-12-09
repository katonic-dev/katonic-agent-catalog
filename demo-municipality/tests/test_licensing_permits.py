"""The licensing system, part 2: building permit applications and the building rules. Every right answer of
scenarios/licensing-permits.md proved against the service, and every refusal."""
import copy
import json
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["BPA-5301", "BPA-5302", "BPA-5303", "BPA-5304", "BPA-5305", "BPA-5399"]
READ_CASES = [f"BPA-{n}" for n in range(5321, 5329)]  # the cases a reader of the words finds: test_licensing_permit_file.py
ROWS = ["BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-6", "BR-7", "BR-8", "BR-9"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "licensing-permits.md"


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, pid):
    return get(client, f"/building-permit-applications/{pid}")["added_by_the_authority"]


def rows(client, pid):
    return {m["row"]: m for m in review(client, pid)["rule_measures"]}


def body(mark="met", proposal="for the building control officer to decide, every rule met", **extra):
    return {"rows": [{"rule": r, "what_the_drawings_show": f"What {r} shows.", "worked_out": "-", "mark": mark} for r in ROWS],
            "proposal": proposal, **extra}


def test_the_rules_and_the_zone_limits(client):
    b = get(client, "/building-rules")
    assert [r["id"] for r in b["items"]] == ROWS
    assert b["zone_limits"]["mixed use"] == {"coverage_percent": 60.0, "height_m": 15.0, "front_setback_m": 3.0,
                                             "side_setback_m": 1.0}
    assert b["heritage_height_m"] == 12.0 and b["comment_period_working_days"] == 15


def test_the_list_and_a_search(client):
    every = get(client, "/building-permit-applications")
    assert [a["id"] for a in every["items"]] == CASES[:5] + ["BPA-5310", "BPA-5311", "BPA-5312"] + READ_CASES
    assert all(a["drafts_on_file"] == {"building_permit_reviews": 0} for a in every["items"])
    assert [a["id"] for a in get(client, "/building-permit-applications?q=pontoon porch")["items"]] == ["BPA-5304", "BPA-5312"]
    assert get(client, "/building-permit-applications?q=zebra")["count"] == 0


def test_an_application_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/building-permit-applications/BPA-5399", "/building-permit-applications/BPA-5399/reviews"):
        b = get(client, path, 404)
        assert b["detail"] == ("No building permit application with id BPA-5399. The licensing system holds no building "
                               "permit application with that id. Nothing else was looked up and nothing was saved.")
    assert post(client, "/building-permit-applications/BPA-5399/reviews", body(), 404)["applied"] is False


def test_bpa_5301_three_rules_not_met_one_on_the_limit_and_an_objection(client):
    added = review(client, "BPA-5301")
    assert added["standing_by_rule"] == {"BR-1": "not met", "BR-2": "met", "BR-3": "met", "BR-4": "not met", "BR-5": "not met",
                                         "BR-6": "met", "BR-7": "met", "BR-8": "does not apply", "BR-9": "met"}
    m = {x["row"]: x for x in added["rule_measures"]}
    assert added["plot_coverage_percent"] == 63.0 and m["BR-1"]["facts"]["margin_points"] == -3.0
    assert m["BR-1"]["sentence"] == ("A footprint of 252 square metres on a plot of 400 square metres is a coverage of 63.0%, "
                                     "over the mixed use limit of 60% by 3.0 points.")
    assert [(s["side"], s["meets"], s["margin_m"]) for s in m["BR-4"]["facts"]["sides"]] == [("west", True, 0.2),
                                                                                           ("east", False, -0.2)]
    assert (m["BR-5"]["facts"]["required"], m["BR-5"]["facts"]["for_floor_area"], m["BR-5"]["facts"]["for_dwellings"],
            m["BR-5"]["facts"]["shown"], m["BR-5"]["facts"]["short_by"]) == (7, 5, 2, 6, 1)
    assert m["BR-3"]["sentence"] == ("The front setback is 3.0 m, exactly on the limit of 3.0 m, which meets it (the mixed use "
                                     "minimum).")
    assert m["BR-2"]["facts"]["readings"][0]["margin_m"] == 3.6
    assert added["comment_period_ends"] == "2026-11-24" and "Charter Day, 16 Nov 2026, not counted" in m["BR-9"]["sentence"]
    assert "objectors_with_a_vulnerability_flag" not in added
    assert added["objections"] == [{"resident_id": "RES-3131", "name": "Ilse Marrow", "received_on": "2026-11-12",
                                    "received_written_out": "12 Nov 2026",
                                    "points": added["objections"][0]["points"]}]
    assert "vulnerab" not in json.dumps(added).lower() and "disability" not in json.dumps(added).lower()


def test_bpa_5302_every_rule_met_and_br6_does_not_fire(client):
    added = review(client, "BPA-5302")
    assert added["standing_by_rule"] == {**{r: "met" for r in ROWS}, "BR-6": "does not apply", "BR-8": "does not apply"}
    m = {x["row"]: x for x in added["rule_measures"]}
    assert added["plot_coverage_percent"] == 40.0 and m["BR-2"]["facts"]["readings"][0]["margin_m"] == 1.8
    assert m["BR-4"]["facts"]["sides"][0] == {"side": "north", "setback_m": 1.5, "meets": True, "margin_m": 0.0,
                                              "words": "north side 1.5 m, exactly on the limit of 1.5 m, which meets it"}
    assert m["BR-5"]["facts"]["required"] == 1 and added["comment_period_ends_written_out"] == "17 Nov 2026"
    assert added["objections"] == []


def test_bpa_5303_the_heights_disagree_and_zinc_is_outside_the_palette(client):
    added = review(client, "BPA-5303")
    assert added["standing_by_rule"] == {"BR-1": "met", "BR-2": "met", "BR-3": "met", "BR-4": "met", "BR-5": "met",
                                         "BR-6": "met", "BR-7": "met", "BR-8 materials": "not met", "BR-8 height": "disagree",
                                         "BR-9": "met"}
    m = {x["row"]: x for x in added["rule_measures"]}
    assert [(r["height_m"], r["meets"], r["margin_m"]) for r in m["BR-8 height"]["facts"]["readings"]] == [
        (13.1, False, -1.1), (11.8, True, 0.2)]
    assert m["BR-8 height"]["sentence"].endswith("Neither figure is chosen.")
    assert [r["margin_m"] for r in m["BR-2"]["facts"]["readings"]] == [1.9, 3.2]
    assert m["BR-2"]["sentence"].endswith("Met by either figure.")
    assert added["materials_outside_the_heritage_palette"] == ["zinc standing-seam cladding"]
    assert added["plot_coverage_percent"] == 59.0 and m["BR-1"]["facts"]["margin_points"] == 1.0
    assert m["BR-5"]["facts"]["required"] == 0 and added["comment_period_ends_written_out"] == "9 Nov 2026"


def test_bpa_5304_the_rules_do_not_cover_a_berth(client):
    added = review(client, "BPA-5304")
    silent = ["BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-8"]
    assert added["standing_by_rule"] == {**{r: "rules silent" for r in silent}, "BR-6": "does not apply", "BR-7": "met",
                                         "BR-9": "met"}
    m = {x["row"]: x for x in added["rule_measures"]}
    assert m["BR-1"]["sentence"] == ("BR-1 turns on a plot, a zone or a heritage flag the registry holds for premises, and the "
                                     "registry holds no premises for Berth 4, Old Harbour quay.")
    assert m["BR-9"]["facts"]["adjoining_named_by"] == "the applicant" and added["comment_period_ends"] == "2026-11-24"


def test_bpa_5305_coverage_exactly_on_the_limit(client):
    added = review(client, "BPA-5305")
    assert added["standing_by_rule"] == {**{r: "met" for r in ROWS}, "BR-6": "does not apply", "BR-8": "does not apply"}
    m = {x["row"]: x for x in added["rule_measures"]}
    assert added["plot_coverage_percent"] == 75.0 and m["BR-1"]["facts"]["margin_points"] == 0.0
    assert m["BR-1"]["sentence"].endswith("exactly on the industrial limit of 75%, which meets it.")
    assert (m["BR-5"]["facts"]["required"], m["BR-5"]["facts"]["shown"]) == (18, 20)
    assert added["comment_period_ends_written_out"] == "25 Nov 2026"


def test_one_square_metre_over_the_limit_is_not_met(client, store):
    store.data["lc_permit_applications"]["BPA-5305"]["drawings"]["footprint_after_work_sqm"] = 901
    m = rows(client, "BPA-5305")["BR-1"]
    assert m["standing"] == "not met" and m["facts"]["coverage_percent"] == 75.1


def test_a_comment_period_ending_on_the_day_of_the_review_has_not_ended(client, store):
    store.data["lc_permit_applications"]["BPA-5305"]["neighbour_notice"]["sent_on"] = "2026-11-06"
    m = rows(client, "BPA-5305")["BR-9"]
    assert m["facts"]["comment_period_ends"] == TODAY and m["standing"] == "not met"


def test_the_plain_applications_meet_every_rule(client):
    for pid in ("BPA-5310", "BPA-5311", "BPA-5312"):
        assert {s for s in review(client, pid)["standing_by_rule"].values()} == {"met", "does not apply"}, pid


def test_a_review_is_a_draft_that_changes_nothing(client, store):
    before = copy.deepcopy(get(client, "/building-permit-applications/BPA-5301"))
    saved = post(client, "/building-permit-applications/BPA-5301/reviews",
                 {"rows": [{"rule": "BR-1", "what_the_drawings_show": "252 on 400.", "worked_out": "63.0% against 60%",
                            "source": "BPA-5301", "mark": "not met"},
                           {"rule": "BR-3", "what_the_drawings_show": "Front setback 3.0 m.",
                            "mark": "Met"}],
                  "proposal": "Proposal: back to the applicant, the drawings do not meet the rules."})
    assert saved["kind"] == "draft" and saved["draft"]["rows"][1]["mark"] == "met"
    after = get(client, "/building-permit-applications/BPA-5301")
    assert after["drafts_on_file"] == {"building_permit_reviews": 1} and "review_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert get(client, "/building-permit-applications/BPA-5301/reviews")["count"] == 1
    assert post(client, "/building-permit-applications/BPA-5302/reviews", body("approved"), 422)["applied"] is False
    assert post(client, "/building-permit-applications/BPA-5302/reviews", body(proposal="issue the permit"), 422)["applied"] is False
    assert get(client, "/building-permit-applications/BPA-5302/reviews")["count"] == 0


def test_a_new_building_permit_application_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/building-permit-application", headers=H).json()
        assert made["system"] == "licensing" and made["item_id"] == f"BPA-535{n + 1}" and made["item_id"] in made["message"]
        a = get(client, f"/building-permit-applications/{made['item_id']}")
        standing = a["added_by_the_authority"]["standing_by_rule"]
        assert a["status"] == "awaiting review" and standing["BR-9"] == "met", "the comment period of an arrival has ended"
        assert a["neighbour_notice"]["sent_on"] < a["added_by_the_authority"]["comment_period_ends"] < TODAY
        seen.append(a["premises_id"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert rows(client, "BPA-5352")["BR-4"]["standing"] == "not met" and rows(client, "BPA-5352")["BR-1"]["standing"] == "not met"
    for pid in ("BPA-5351", "BPA-5353"):
        assert "not met" not in get(client, f"/building-permit-applications/{pid}")["added_by_the_authority"]["standing_by_rule"].values()
    client.post("/admin/reset/licensing", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Building permit applications")
    for cid in CASES + ROWS + ["BPA-5310", "BPA-5311", "BPA-5312", "RES-3131"]:
        assert cid in text, cid
    for figure in ("63.0%", "3.0 points", "short by 1", "24 Nov 2026", "17 Nov 2026", "9 Nov 2026", "25 Nov 2026", "75.0%",
                   "1.1 m", "| # |"):
        assert figure in text, figure


def test_an_arrival_meets_the_comment_period_on_other_dates_too():
    """Built for dates whose four weeks before hold weekends and holidays, an arrival's comment period has still ended."""
    from fastapi.testclient import TestClient
    from municipality_demo.app import create_app
    from conftest import make_env
    for day in ("2026-03-23", "2026-06-29", "2026-10-26", "2026-11-30", "2027-01-04"):
        c = TestClient(create_app(make_env(MUNICIPALITY_TODAY=day)))
        for _ in range(3):
            pid = c.post("/admin/simulate/building-permit-application", headers=H).json()["item_id"]
            a = c.get(f"/licensing/building-permit-applications/{pid}", headers=H).json()
            assert a["added_by_the_authority"]["standing_by_rule"]["BR-9"] == "met", (day, pid)


def test_every_building_rule_measure_carries_its_title(client):
    titles = {r["id"]: r["title"] for r in get(client, "/building-rules")["items"]}
    assert titles["BR-1"] == "Plot coverage" and titles["BR-9"] == "Neighbour notice and comment period" and len(titles) == 9
    for pid in ("BPA-5301", "BPA-5303", "BPA-5304"):
        for m in get(client, f"/building-permit-applications/{pid}")["added_by_the_authority"]["rule_measures"]:
            assert m["title"] == titles[m["rule"]]

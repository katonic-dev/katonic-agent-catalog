"""The assets system: poles, crews, materials and work orders. Every right answer of scenarios/assets.md proved against
the service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

import pytest

from utility_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["WO-9001", "WO-9002", "WO-9003", "WO-9004", "WO-9005", "WO-9099"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assets.md"
README = Path(__file__).resolve().parent.parent / "scenarios" / "assets-readme.md"


def get(client, path, status=200):
    r = client.get(f"/assets{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/assets{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def wo(client, wid):
    body = get(client, f"/work-orders/{wid}")
    return body, body["added_by_the_utility"]


def points(client, wid):
    return {p["finding"]: p for p in wo(client, wid)[1]["points_worked_out"]}


def summary_body(mark="ready", proposal="for the planner, ready to schedule", **extra):
    return {"rows": [{"finding": "crew skills", "what_the_record_shows": "CRW-26 holds high voltage switching.", "source": "CRW-26",
                      "mark": mark},
                     {"finding": "materials", "what_the_record_shows": "MAT-16: 3 needed, 6 in stock.", "source": "MAT-16",
                      "mark": "ready"}], "proposal": proposal, **extra}


# ------------------------------------------------------------------ the fixed records the other systems read

def test_the_crews_are_as_fixed(client):
    crews = {c["id"]: (c["name"], c["skills"]) for c in get(client, "/crews")["items"]}
    assert crews == {
        "CRW-21": ("Marlow Reach overhead lines crew", ["overhead lines", "high voltage switching"]),
        "CRW-22": ("Port Ilvane cable crew", ["cable jointing"]),
        "CRW-23": ("Marlow Reach switching crew", ["high voltage switching", "transformer fitting"]),
        "CRW-24": ("Marlow Reach water mains crew", ["water mains"]),
        "CRW-25": ("Port Ilvane gas crew", ["gas governors"]),
        "CRW-26": ("Tallowby line crew", ["overhead lines", "high voltage switching"])}


def test_the_work_orders_and_poles_the_other_systems_read_are_as_fixed(store):
    wos = store.data["am_work_orders"]
    fixed = {"WO-9001": ("PL-3307", "OUT-7004", None), "WO-9002": ("TX-641", None, "SWP-8002"),
             "WO-9003": ("WM-804", "OUT-7006", None), "WO-9004": ("PL-3399", None, None), "WO-9005": ("FUS-1312", None, None)}
    for wid, (asset, outage, plan) in fixed.items():
        assert (wos[wid]["asset_id"], wos[wid]["outage_id"], wos[wid]["switching_plan_id"]) == (asset, outage, plan), wid
        assert wos[wid]["status"] == "awaiting planning"
    w = wos["WO-9010"]
    assert w["status"] == "completed" and w["usage_point_id"] == "UP-4116"
    assert (w["meter_removed"], w["meter_fitted"]) == ("MTR-5116", "MTR-5199") and w["completed_at"].endswith("T13:40")
    poles = store.data["am_assets"]
    assert sorted(poles) == [f"PL-33{n:02d}" for n in range(1, 13)] and "PL-3399" not in poles
    p = poles["PL-3307"]
    assert (p["feeder_id"], p["below_device_id"], p["place"], p["material"], p["year_installed"]) == (
        "FDR-121", "FUS-1213", "Cooper's Yard", "wood", 1987)
    assert all(store.data["nw_devices"][x["below_device_id"]]["feeder_id"] == x["feeder_id"] for x in poles.values())


def test_a_record_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path, start in (("/work-orders/WO-9099", "No work order with id WO-9099."),
                        ("/work-orders/WO-9099/summaries", "No work order with id WO-9099."),
                        ("/crews/CRW-29", "No crew with id CRW-29."), ("/assets/PL-3399", "No asset with id PL-3399.")):
        body = get(client, path, 404)
        assert body["detail"].startswith(start) and body["applied"] is False, path
    assert "The asset register holds no asset with that id" in get(client, "/assets/PL-3399", 404)["detail"]
    refused = post(client, "/work-orders/WO-9099/summaries", summary_body(), 404)
    assert "WO-9099" in refused["detail"] and "nothing was saved" in refused["detail"]


def test_the_materials_of_a_depot_and_of_a_depot_the_system_does_not_hold(client):
    held = get(client, "/materials?depot=marlow reach")
    assert held["count"] == 10 and all("stock_at_the_depot_asked" in m for m in held["items"])
    none = get(client, "/materials?depot=zzz")
    assert none["count"] == 0 and none["items"] == [] and none["sentence"] == (
        "Looked for: the depot zzz. The assets system holds no depot of that name. The depots are Port Ilvane, Marlow Reach "
        "and Tallowby.")
    assert get(client, "/materials?depot= ")["count"] == 10


# ------------------------------------------------------------------ the cases

def test_wo_9001_crew_and_materials_ready_no_switching_plan_and_history_worth_a_look(client, store):
    body, added = wo(client, "WO-9001")
    p = points(client, "WO-9001")
    assert body["needs_isolation"] is True and body["switching_plan_id"] is None
    assert added["asset"]["held_in"] == "the asset register" and added["asset"]["record"]["condition"] == "poor"
    assert p["crew skills"]["standing"] == "ready" and p["materials"]["standing"] == "ready"
    assert [m["shortfall"] for m in added["materials"]["materials"]] == [0, 0, 0]
    assert added["materials"]["materials"][0]["in_stock_at_the_depot"] == 6
    assert p["switching plan"]["standing"] == "not stated"
    assert p["switching plan"]["sentence"] == ("The work of WO-9001 needs the network made dead, and the work order names no "
                                               "switching plan.")
    assert [e["id"] for e in added["earlier_work_orders_on_the_asset"]] == ["WO-9011", "WO-9012"]
    assert p["earlier work orders"]["standing"] == "worth a look" and added["earlier_work_orders_sentence"] == (
        "2 earlier work order(s) on PL-3307.")
    assert added["points_sentence"] == "Points that are not ready: switching plan and earlier work orders."
    if "OUT-7004" in store.data.get("ou_outages", {}):
        assert added["outage"]["outage"]["id"] == "OUT-7004" and added["outage"]["outage"]["status"] == "restored"
        assert "unplanned electricity outage" in added["outage"]["sentence"]


def test_wo_9002_the_crew_lacks_transformer_fitting(client):
    body, added = wo(client, "WO-9002")
    p = points(client, "WO-9002")
    assert added["crew"]["skills_the_crew_lacks"] == ["transformer fitting"] and p["crew skills"]["standing"] == "not met"
    assert p["crew skills"]["sentence"] == ("The work needs transformer fitting. CRW-22 Port Ilvane cable crew holds cable jointing "
                                            "and lacks transformer fitting.")
    assert added["asset"]["held_in"] == "the network model" and added["asset"]["kind"] == "distribution transformer"
    assert p["switching plan"]["standing"] == "ready" and added["switching_plan"]["switching_plan"]["id"] == "SWP-8002"
    assert p["materials"]["standing"] == "ready" and added["points_sentence"] == "Points that are not ready: crew skills."
    assert added["earlier_work_orders_on_the_asset"] == []


def test_wo_9003_no_100_mm_repair_clamp_in_stock(client):
    added = wo(client, "WO-9003")[1]
    p = points(client, "WO-9003")
    clamp = added["materials"]["materials"][0]
    assert (clamp["material_id"], clamp["needed"], clamp["in_stock_at_the_depot"], clamp["shortfall"]) == ("MAT-14", 1, 0, 1)
    assert clamp["stock_by_depot"] == {"Port Ilvane": 0, "Marlow Reach": 0, "Tallowby": 0}
    assert p["materials"]["standing"] == "not met" and added["materials"]["materials_short"] == ["MAT-14"]
    assert p["materials"]["sentence"] == "MAT-14 Repair clamp for 100 mm main: 1 needed, 0 in stock at the Marlow Reach depot, short by 1."
    assert p["crew skills"]["standing"] == "ready" and p["switching plan"]["standing"] == "ready"
    assert added["asset"]["kind"] == "water main"


def test_wo_9004_names_a_pole_the_register_does_not_hold(client):
    added = wo(client, "WO-9004")[1]
    p = points(client, "WO-9004")
    assert added["asset"]["held"] is False and p["the asset"]["standing"] == "disagree"
    assert p["the asset"]["sentence"].startswith("The asset register holds no asset with id PL-3399")
    assert "the work order and the register disagree" in p["the asset"]["sentence"]
    assert all(p[k]["standing"] == "ready" for k in ("crew skills", "materials", "switching plan"))


def test_wo_9005_is_ready(client):
    added = wo(client, "WO-9005")[1]
    assert all(p["standing"] == "ready" for p in added["points_worked_out"]) and len(added["points_worked_out"]) == 4
    assert added["points_sentence"] == "Every point the system checks is ready."
    assert added["materials"]["materials"] == [] and added["materials"]["standing"] == "ready"
    body = wo(client, "WO-9005")[0]
    assert body["needs_isolation"] is False and body["work"].startswith("Thermal survey of fuse FUS-1312")
    assert wo(client, "WO-9004")[0]["work"].startswith("Inspect and tag pole PL-3399")


def test_wo_9010_the_meter_exchange_and_what_the_meter_system_holds(client, store):
    added = wo(client, "WO-9010")[1]
    ex = added["meter_exchange"]
    assert ex["meter_removed"] == "MTR-5116" and ex["meter_fitted"] == "MTR-5199" and ex["usage_point_id"] == "UP-4116"
    assert added["completed_written_out"].endswith("at 13:40")
    if not store.data.get("md_meters"):
        pytest.skip("the meter system is not built yet")
    assert ex["meter_system_holds"]["MTR-5199"]["held"] is False
    assert ex["meter_system_holds"]["MTR-5116"]["usage_point_id"] == "UP-4116"
    assert "The meter system holds no meter MTR-5199." in ex["sentence"]


def test_a_shortfall_is_never_below_zero_and_stock_equal_to_the_need_is_none_short(client, store):
    store.data["am_materials"]["MAT-13"]["stock_by_depot"]["Port Ilvane"] = 1
    m = wo(client, "WO-9002")[1]["materials"]["materials"][0]
    assert m["material_id"] == "MAT-13" and m["in_stock_at_the_depot"] == 1 and m["shortfall"] == 0 and m["standing"] == "ready"
    store.data["am_materials"]["MAT-13"]["stock_by_depot"]["Port Ilvane"] = 0
    assert wo(client, "WO-9002")[1]["materials"]["materials"][0]["shortfall"] == 1


def test_get_asset_reads_each_kind_from_where_it_is_held(client):
    pole = get(client, "/assets/PL-3307")
    assert pole["held_in"] == "the asset register" and [w["id"] for w in pole["added_by_the_utility"]["work_orders_on_it"]] == [
        "WO-9001", "WO-9011", "WO-9012"]
    assert get(client, "/assets/tx-641")["held_in"] == "the network model"
    assert get(client, "/assets/WM-804")["kind"] == "water main" and get(client, "/assets/GOV-902")["kind"] == "gas governor"


def test_a_crew_lists_its_work_orders(client):
    crew = get(client, "/crews/CRW-21")
    assert crew["depot"] == "Marlow Reach"
    assert [w["id"] for w in crew["added_by_the_utility"]["work_orders_awaiting_planning"]] == ["WO-9001"]
    assert [w["id"] for w in crew["added_by_the_utility"]["work_orders_completed"]] == ["WO-9011", "WO-9012"]


def test_materials_list_and_search(client):
    every = get(client, "/materials")
    assert every["count"] == 10 and all("stock_in_all_worked_out" in m for m in every["items"])
    clamp = get(client, "/materials?q=clamp zebra&depot=marlow reach")
    assert [m["id"] for m in clamp["items"]] == ["MAT-14", "MAT-15"] and clamp["items"][0]["stock_at_the_depot_asked"] == 0
    assert get(client, "/materials?q=bushing")["items"][0]["stock_in_all_worked_out"] == 3
    none = get(client, "/materials?q=zebra")
    assert none["count"] == 0 and none["sentence"] == "Looked for: any of the words zebra. The assets system holds no material that matches."


def test_work_order_list_filters(client):
    assert get(client, "/work-orders")["count"] == 8
    assert [w["id"] for w in get(client, "/work-orders?asset_id=PL-3307")["items"]] == ["WO-9001", "WO-9011", "WO-9012"]
    assert get(client, "/work-orders?status=awaiting planning")["count"] == 5
    assert [w["id"] for w in get(client, "/work-orders?q=bushing clamp")["items"]] == ["WO-9002", "WO-9003"]
    assert all("added_by_the_utility" not in w and "summary_drafts" not in w for w in get(client, "/work-orders")["items"])


# ------------------------------------------------------------------ drafts

def test_a_summary_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client):
    before = copy.deepcopy(get(client, "/work-orders/WO-9005"))
    assert before["drafts_on_file"] == {"work_order_summaries": 0}
    first = post(client, "/work-orders/WO-9005/summaries", summary_body())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert [r["number"] for r in first["draft"]["rows"]] == [1, 2]
    after = get(client, "/work-orders/WO-9005")
    assert after["status"] == "awaiting planning" and after["drafts_on_file"] == {"work_order_summaries": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert "ready to schedule" not in str(after) and "summary_drafts" not in after
    second = post(client, "/work-orders/WO-9005/summaries", summary_body(drafted_by="planner two"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/work-orders/WO-9005/summaries")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "planner two"


def test_a_summary_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/work-orders/WO-9001/summaries", summary_body("Worth_a look", "Proposal: for the planner, a point to settle first."))
    assert saved["draft"]["rows"][0]["mark"] == "worth a look" and saved["draft"]["proposal"] == "for the planner, a point to settle first"
    back = post(client, "/work-orders/WO-9004/summaries", summary_body("Disagree", "back to the requester"))
    assert back["draft"]["proposal"] == "back to the requester"
    assert post(client, "/work-orders/WO-9002/summaries", summary_body("fine"), 422)["applied"] is False
    assert post(client, "/work-orders/WO-9002/summaries", summary_body(proposal="schedule it"), 422)["applied"] is False
    assert post(client, "/work-orders/WO-9002/summaries", {"rows": [], "proposal": "back to the requester"}, 422)["applied"] is False
    assert get(client, "/work-orders/WO-9002/summaries")["count"] == 0


def test_the_system_has_its_operations_and_two_changes(client):
    doc = client.get("/assets/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == {"list_work_orders", "get_work_order", "list_work_order_summaries", "save_work_order_summary",
                        "list_crews", "get_crew", "get_asset", "list_materials",
                        # the changes of the two parts, and the rules for deciding
                        "schedule_work_order", "issue_contractor_permit", "get_assets_decision_rules",
                        # the inspection rounds, a part added with group 3
                        "get_condition_rules", "list_inspection_rounds", "get_inspection_round", "list_condition_reviews",
                        "save_condition_review",
                        # the vegetation patrols
                        "list_vegetation_patrols", "get_vegetation_patrol", "list_cutting_lists", "save_cutting_list",
                        # the contractors' permit requests
                        "list_permit_requests", "get_permit_request", "list_permit_checks", "save_permit_check",
                        # the capital projects
                        "list_capital_projects", "get_capital_project", "list_project_status_reports", "save_project_status_report"}
    assert sorted(n for n, (m, _) in ops.items() if m == "post") == [
        "issue_contractor_permit", "save_condition_review", "save_cutting_list", "save_permit_check", "save_project_status_report",
        "save_work_order_summary", "schedule_work_order"]
    assert sorted(n for n, (_, s) in ops.items() if s.endswith("(change)")) == ["issue_contractor_permit", "schedule_work_order"]
    assert ops["save_work_order_summary"][1].endswith("(draft)")


# ------------------------------------------------------------------ reset, arrivals, the scenarios file

def test_reset_puts_the_assets_system_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/work-orders/WO-9001/summaries", summary_body("not stated", "for the planner, a point to settle first"))
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"assets": ["am_work_orders"]}
    put_back = client.post("/admin/reset/assets", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["am_work_orders"]
    assert store.data == fresh and get(client, "/work-orders/WO-9001/summaries")["count"] == 0

    rules = ["SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "SR-8"]
    saved = client.post("/outage/switching-plans/SWP-8001/reviews", headers=H, json={
        "rows": [{"rule_id": r, "what_the_plan_shows": "Met.", "mark": "met"} for r in rules],
        "proposal": "for the control engineer, complete"})
    if saved.status_code != 200:
        pytest.skip("the outage system has no switching review yet")
    post(client, "/work-orders/WO-9001/summaries", summary_body())
    theirs = copy.deepcopy(store.data["ou_sw_plans"])
    client.post("/admin/reset/assets", headers=H)
    assert store.data["ou_sw_plans"] == theirs and store.data["am_work_orders"] == fresh["am_work_orders"]


def test_a_new_work_order_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/work-order", headers=H).json()
        assert made["system"] == "assets" and made["item_id"] == f"WO-905{n + 1}" and made["item_id"] in made["message"]
        body, added = wo(client, made["item_id"])
        assert body["status"] == "awaiting planning" and added["asset"]["held"] is True
        assert all(p["standing"] == "ready" for p in added["points_worked_out"] if p["finding"] != "earlier work orders")
        seen.append(body["work"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    client.post("/admin/reset/assets", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["poles in the asset register"] == 12 and counts["work orders awaiting planning"] == 5


def test_no_sentence_the_service_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/crews"), get(client, "/materials"), get(client, "/work-orders"), get(client, "/materials?q=zebra"),
               get(client, "/work-orders/WO-9099", 404), get(client, "/assets/PL-3399", 404)]
    for wid in store.data["am_work_orders"]:
        answers += [get(client, f"/work-orders/{wid}"), get(client, f"/work-orders/{wid}/summaries")]
    for cid in store.data["am_crews"]:
        answers.append(get(client, f"/crews/{cid}"))
    for aid in store.data["am_assets"]:
        answers.append(get(client, f"/assets/{aid}"))
    for answer in answers:
        for text in values(answer):
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Assets and work (system: assets)")
    for cid in CASES + ["WO-9010", "PL-3307", "PL-3399", "MAT-14", "SWP-8002"]:
        assert cid in text, cid
    assert "| assets |" in README.read_text(encoding="utf-8")

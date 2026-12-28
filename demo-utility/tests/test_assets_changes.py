"""A work order scheduled with a crew, and the delivery of a material: every row of the table in scenarios/assets.md, every
refusal, and the same answers on other utility dates."""
import copy
import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all
from utility_demo.seed_common import MERIDIA_HOLIDAYS, add_working_days, is_working_day

TODAY_D = date.fromisoformat(TODAY)
PASK, STAVRIN = "STF-217", "STF-216"
BLANKS = ("", " ", "\t\n", "\u00a0", "\u200b", "-")
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-10-10", "2028-01-01", "2028-02-29",
         "2028-03-05", "2028-04-02", "2028-06-22", "2028-08-31", "2028-12-31"]


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


def refused(client, store, status, *args, says=(), **kwargs):
    """The call is refused, and neither the data nor a counter differs after it."""
    before = copy.deepcopy((store.data, store.counters))
    body = ACT(client, *args, status=status, **kwargs)
    assert (store.data, store.counters) == before and body["applied"] is False
    for words in says:
        assert words in body["detail"], body["detail"]
    assert body["detail"].startswith("The request is not valid.") or body["detail"].endswith("Nothing was changed.")
    return body["detail"]


def arrive(client, kind, n=1):
    return [client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(n)][-1]


def mcp(client, system, name, **arguments):
    reply = client.post(f"/{system}/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                           "params": {"name": name, "arguments": arguments}}).json()
    return json.dumps(reply), reply["result"].get("isError", False)


def odd_input(client, store, url, good, odd, held):
    """Every odd body answers 422, half a character too; an unknown id 404; no key 401. Nothing changes."""
    before = copy.deepcopy((store.data, store.counters))
    for body in [[], "yes", None, 7, {}, *odd, *({**good, **x} for x in (
            {"draft_version": 0}, {"draft_version": -1}, {"draft_version": 1.5}, {"draft_version": "one"}, {"note": ["x"]},
            {"status": "done"}))]:
        assert client.post(url, headers=H, json=body).status_code == 422, body
    assert client.post(url, headers=H, json={**good, "draft_version": 10 ** 30}).status_code == 409
    raw = json.dumps({**good, "note": "a@b"}).replace("@", "\\ud800")
    assert client.post(url, headers={**H, "Content-Type": "application/json"}, content=raw).status_code == 422
    assert client.post(url, json=good).status_code == 401
    for ident in ("%00", "x" * 500, "%C2%A0", held.split("-")[1]):
        assert client.post(url.replace(held, ident), headers=H, json=good).status_code == 404, ident
    assert (store.data, store.counters) == before


def schedule(client, wid, crew="CRW-26", on="2026-12-01", who=PASK, status=200, **extra):
    r = client.post(f"/assets/work-orders/{wid}/schedule", headers=H,
                    json={"crew_id": crew, "planned_on": on, "scheduled_by": who, **extra})
    assert r.status_code == status, r.text
    return r.json()


ACT = schedule


def get(client, path):
    r = client.get(f"/assets{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def points(client, wid):
    return {p["finding"]: p for p in get(client, f"/work-orders/{wid}")["added_by_the_utility"]["points_worked_out"]}


def material(client, mid):
    return next(m for m in get(client, "/materials")["items"] if m["id"] == mid)


def test_wo_9005_is_scheduled_once_and_the_reads_show_it(client, store):
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "am_work_orders"})
    done = schedule(client, "wo-9005", " crw-26 ", " 2026-12-01 ", " stf-217 ", note=" Bring the camera. ")
    assert done["applied"] is True and done["kind"] == "change" and done["status"] == "scheduled"
    assert done["schedule"] == {"decision": "scheduled", "staff_id": PASK, "name": "Edlyn Pask", "role": "work planner", "on": TODAY,
                                "planned_on": "2026-12-01", "crew_id": "CRW-26", "depot": "Tallowby", "materials_reserved": [],
                                "note": "Bring the camera."}
    assert done["message"] == ("WO-9005 is scheduled with CRW-26 Tallowby line crew for 1 Dec 2026, by Edlyn Pask, work planner, on "
                               "30 Nov 2026. It needs no material.")
    held = get(client, "/work-orders/WO-9005")
    assert held["status"] == "scheduled" and held["schedule"] == done["schedule"]
    assert held["added_by_the_utility"]["points_sentence"] == "Every point the system checks is ready."
    crew = get(client, "/crews/CRW-26")["added_by_the_utility"]
    assert [(w["id"], w["planned_on"]) for w in crew["work_orders_scheduled"]] == [("WO-9005", "2026-12-01")]
    assert [w["id"] for w in crew["work_orders_awaiting_planning"]] == ["WO-9004"]
    assert crew["sentence"].endswith("Scheduled: WO-9005 on 1 Dec 2026.")
    assert [w["id"] for w in get(client, "/work-orders?status=scheduled")["items"]] == ["WO-9005"]
    assert client.get("/admin/state", headers=H).json()["counts"]["work orders awaiting planning"] == 4
    assert {k: v for k, v in store.data.items() if k != "am_work_orders"} == others
    refused(client, store, 409, "WO-9005", on="2026-12-02", says=["already decided: scheduled, by Edlyn Pask on 30 Nov 2026", "(AU-10)"])


def test_a_crew_has_one_work_order_a_day(client, store):
    schedule(client, "WO-9005")
    assert arrive(client, "work-order", 2) == "WO-9052"
    refused(client, store, 409, "WO-9052", says=["CRW-26 Tallowby line crew has WO-9005 on 1 Dec 2026.", "(AU-8)"])
    schedule(client, "WO-9052", on="2026-12-02")


def test_wo_9001_needs_a_switching_plan_and_earlier_work_does_not_stand_in_the_way(client, store):
    text = refused(client, store, 409, "WO-9001", "CRW-21", says=["Switching plan, not stated: The work of WO-9001 needs the network made dead"])
    assert "Earlier work orders" not in text and "earlier" not in text
    store.data["am_work_orders"]["WO-9001"]["needs_isolation"] = False
    assert points(client, "WO-9001")["earlier work orders"]["standing"] == "worth a look"
    done = schedule(client, "WO-9001", "CRW-21")
    assert done["message"].endswith("Reserved at the Marlow Reach depot: 1 of MAT-11, 3 of MAT-12 and 1 of MAT-18.")


def test_wo_9002_the_crew_and_the_plan(client, store):
    text = refused(client, store, 409, "WO-9002", "CRW-22", "2026-12-03", says=["Crew skills, not met", "lacks transformer fitting",
                                                                           "SWP-8002 is not approved: its status is submitted for checking"])
    assert "Materials" not in text
    text = refused(client, store, 409, "WO-9002", "CRW-23", "2026-12-03", says=["SWP-8002 is not approved"])
    assert "Crew skills" not in text and "Materials" not in text


def test_with_an_approved_plan_the_work_is_scheduled_in_its_window_and_moves_to_the_other_crew(client, store):
    store.data["ou_sw_plans"]["SWP-8002"]["status"] = "approved"
    for day in ("2026-12-02", "2026-12-04"):
        refused(client, store, 409, "WO-9002", "CRW-23", day, says=["SWP-8002 is for 3 Dec 2026 at 09:00 to 3 Dec 2026 at 13:00", "outside that window"])
    done = schedule(client, "WO-9002", "CRW-23", "2026-12-03")
    assert done["schedule"]["crew_named_when_raised"] == "CRW-22"
    held = get(client, "/work-orders/WO-9002")
    assert (held["crew_id"], held["depot"]) == ("CRW-23", "Marlow Reach")
    # The last bushing at the depot is this work order's own, so its points stay ready.
    assert points(client, "WO-9002")["materials"]["standing"] == "ready"
    bushing = material(client, "MAT-13")
    assert bushing["stock_by_depot"]["Marlow Reach"] == 1 and bushing["reserved_by_depot"] == {"Marlow Reach": 1}


def test_a_plan_the_outage_system_does_not_hold_stands_in_the_way(client, store):
    store.data["am_work_orders"]["WO-9002"]["switching_plan_id"] = "SWP-8099"
    refused(client, store, 409, "WO-9002", "CRW-23", says=["Switching plan, not stated", "holds no plan with that id"])


def test_wo_9003_waits_for_the_clamp_and_the_delivery_makes_it_ready(client, store):
    refused(client, store, 409, "WO-9003", "CRW-24", says=["Materials, not met", "short by 1"])
    made = client.post("/admin/simulate/material-delivery", headers=H).json()
    assert made["system"] == "assets" and made["message"] == (
        "A delivery arrived: DLV-4401, 1 of MAT-14 Repair clamp for 100 mm main at the Marlow Reach depot, received on 30 Nov 2026. "
        "The depot has 1 in stock.")
    clamp = material(client, "MAT-14")
    assert clamp["stock_by_depot"] == {"Port Ilvane": 0, "Marlow Reach": 1, "Tallowby": 0}
    assert clamp["deliveries"] == [{"id": "DLV-4401", "depot": "Marlow Reach", "quantity": 1, "received_on": TODAY}]
    assert get(client, "/work-orders/WO-9003")["added_by_the_utility"]["points_sentence"] == "Every point the system checks is ready."
    assert schedule(client, "WO-9003", "CRW-24", TODAY)["schedule"]["materials_reserved"] == [{"material_id": "MAT-14", "quantity": 1}]
    assert arrive(client, "material-delivery") == "DLV-4402" and material(client, "MAT-14")["stock_by_depot"]["Marlow Reach"] == 2
    client.post("/admin/reset/assets", headers=H)
    assert store.data == build_all(TODAY_D) and arrive(client, "material-delivery") == "DLV-4401"


def test_reserved_materials_run_out(client, store):
    """MAT-15 has 3 at Marlow Reach. The third work order takes the last one, and the fourth is short by 1."""
    assert arrive(client, "work-order", 12) == "WO-9062"
    for wid, day in (("WO-9053", "2026-12-01"), ("WO-9056", "2026-12-02")):
        schedule(client, wid, "CRW-24", day)
    assert points(client, "WO-9059")["materials"]["sentence"] == (
        "MAT-15 Repair clamp for 150 mm main: 1 needed, 3 in stock at the Marlow Reach depot, 2 of it reserved for other work orders, none short.")
    schedule(client, "WO-9059", "CRW-24", "2026-12-03")
    assert material(client, "MAT-15")["reserved_by_depot"] == {"Marlow Reach": 3}
    refused(client, store, 409, "WO-9062", "CRW-24", "2026-12-04", says=["Materials, not met", "3 of it reserved for other work orders, short by 1"])


def test_wo_9004_names_an_asset_the_register_does_not_hold(client, store):
    refused(client, store, 409, "WO-9004", says=["The asset, disagree: The asset register holds no asset with id PL-3399"])


def test_the_day_is_a_working_day_from_the_utility_date_to_a_year_on(client, store):
    refused(client, store, 409, "WO-9005", on="2026-11-27", says=["is before the utility date, 30 Nov 2026"])
    for rest in ("2026-12-05", "2026-12-06", "2027-03-09"):
        refused(client, store, 409, "WO-9005", on=rest, says=["is not a working day"])
    refused(client, store, 409, "WO-9005", on="2027-12-01", says=["is more than 365 days after the utility date"])
    refused(client, store, 409, "WO-9005", on="9999-12-31", says=["is more than 365 days"])
    for bad in (*BLANKS, "2027-02-29", "2026-12-01T09:00", "2026-12-01Z", "1 Dec 2026", "0000-01-01", "20261201"):
        refused(client, store, 422, "WO-9005", on=bad, says=["The day of the work is a date of the calendar"])
    assert schedule(client, "WO-9005", on="2027-11-30")["schedule"]["planned_on"] == "2027-11-30"


def test_the_utility_date_itself_is_allowed(client):
    assert schedule(client, "WO-9005", on=TODAY)["status"] == "scheduled"


def test_who_schedules_the_crew_and_the_saved_summary(client, store):
    for blank in BLANKS:
        refused(client, store, 422, "WO-9005", who=blank, says=["no staff id is given"])
        refused(client, store, 422, "WO-9005", blank, says=["no crew id is given"])
    refused(client, store, 404, "WO-9005", who="STF-299", says=["STF-299"])
    refused(client, store, 409, "WO-9005", who=STAVRIN, says=["permit issuer", "This is for the work planner."])
    refused(client, store, 404, "WO-9005", "CRW-29", says=["No crew with id CRW-29."])
    refused(client, store, 404, "WO-9099", says=["No work order with id WO-9099."])
    for wid in ("WO-9010", "WO-9011", "WO-9012"):
        refused(client, store, 409, wid, says=[f"{wid} is completed"])
    refused(client, store, 409, "WO-9005", draft_version=1, says=["WO-9005 has no saved summary with version 1."])
    saved = client.post("/assets/work-orders/WO-9005/summaries", headers=H, json={
        "rows": [{"finding": "crew skills", "what_the_record_shows": "Held.", "mark": "ready"}],
        "proposal": "for the planner, ready to schedule"})
    assert saved.status_code == 200
    assert schedule(client, "WO-9005", draft_version=1)["schedule"]["summary_version"] == 1


def test_odd_input_is_refused_and_never_an_error_of_the_service(client, store):
    good = {"crew_id": "CRW-26", "planned_on": "2026-12-01", "scheduled_by": PASK}
    odd_input(client, store, "/assets/work-orders/WO-9005/schedule", good, [
        *({k: v for k, v in good.items() if k != name} for name in good), *({**good, **x} for x in (
            {"crew_id": None}, {"crew_id": 26}, {"planned_on": None}, {"planned_on": 20261201}, {"planned_on": ["2026-12-01"]},
            {"scheduled_by": None}, {"scheduled_by": 217}, {"depot": "Tallowby"}))], "WO-9005")


def test_the_rules_read_names_who_decides(client):
    body = get(client, "/decision-rules")
    assert [r["id"] for r in body["items"]] == ["AU-7", "AU-8", "AU-10"] and [p["id"] for p in body["staff"]] == [STAVRIN, PASK]


def test_the_change_is_listed_works_over_mcp_and_reset_puts_it_back(client, store):
    text, wrong = mcp(client, "assets", "schedule_work_order", work_order_id="WO-9004", crew_id="CRW-26", planned_on="2026-12-01", scheduled_by=PASK)
    assert wrong and "Nothing was changed." in text
    assert mcp(client, "assets", "schedule_work_order", work_order_id="WO-9005", crew_id="CRW-26", planned_on="2026-12-01",
               scheduled_by=PASK)[1] is False
    body = client.get("/admin/changes", headers=H).json()
    assert body["changed_by"] == {"assets": ["am_work_orders"]}
    assert body["record_sets"]["am_work_orders"]["changed"] == {"WO-9005": ["schedule", "status"]}
    op = client.get("/assets/openapi.json").json()["paths"]["/work-orders/{work_order_id}/schedule"]["post"]
    assert op["x-effect"] == "change"
    client.post("/admin/reset/assets", headers=H)
    assert store.data == build_all(TODAY_D)


@pytest.mark.parametrize("day", [*DATES, "2027-03-08", "2028-10-12"])
def test_the_cases_stand_on_other_utility_dates(day):
    today = date.fromisoformat(day)
    first, second = (add_working_days(day, n) for n in (1, 2))
    app = create_app(make_env(UTILITY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as c:
        if is_working_day(today):
            schedule(c, "WO-9005", on=day)
            taken = day
        else:
            refused(c, store, 409, "WO-9005", on=day, says=["is not a working day"])
            schedule(c, "WO-9005", on=first)
            taken = first
        arrive(c, "work-order", 2)
        refused(c, store, 409, "WO-9052", on=taken, says=["has WO-9005 on"])
        schedule(c, "WO-9052", on=second)
        refused(c, store, 409, "WO-9001", "CRW-21", first, says=["names no switching plan"])
        refused(c, store, 409, "WO-9002", "CRW-22", first, says=["lacks transformer fitting"])
        refused(c, store, 409, "WO-9002", "CRW-23", first, says=["SWP-8002 is not approved"])
        refused(c, store, 409, "WO-9003", "CRW-24", first, says=["short by 1"])
        refused(c, store, 409, "WO-9004", on=second, says=["PL-3399"])
        arrive(c, "material-delivery")
        schedule(c, "WO-9003", "CRW-24", first)
        arrive(c, "work-order")
        for n in range(-1, 370):
            on = today + timedelta(days=n)
            if n < 0 or n > 365:
                refused(c, store, 409, "WO-9053", "CRW-24", on.isoformat(), says=["the utility date"])
                if n > 365:
                    break
            elif on.isoformat()[5:] in {f"{m:02d}-{d:02d}" for m, d in MERIDIA_HOLIDAYS}:
                refused(c, store, 409, "WO-9053", "CRW-24", on.isoformat(), says=["is not a working day"])

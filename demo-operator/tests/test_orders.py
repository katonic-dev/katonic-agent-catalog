"""The orders system: every right answer of scenarios/orders.md proved against the service, and every refusal."""
import copy
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from operator_demo.app import create_app
from operator_demo.seed import build_all
from operator_demo.seed_common import add_working_days, working_days_after
from conftest import H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "orders.md"
AREA_FILE = Path(__file__).resolve().parent.parent.parent / "telecom" / "spec" / "05-orders-and-activation.md"


def area_text():
    """The design notes this test compares with. They are not shipped with every copy of the operator."""
    if not AREA_FILE.is_file():
        pytest.skip("the design notes are not next to this copy of the operator")
    return AREA_FILE.read_text(encoding="utf-8")
STOPPED = ["ORD-4401", "ORD-4402", "ORD-4403", "ORD-4404", "ORD-4406", "ORD-4407", "ORD-4408"]
# Three stopped orders whose notes a reader must read: the records alone do not say why each stopped.
NOTED = ["ORD-4428", "ORD-4429", "ORD-4430"]
REQUESTS = [f"PRT-450{n}" for n in range(1, 9)]
# Five requests a reader must read: the letter of authorisation and the contacts on the account carry what decides them.
READ_REQUESTS = [f"PRT-{n}" for n in range(4509, 4514)]
RULES = [f"PR-{n}" for n in range(1, 9)]
OPERATIONS = {"list_stopped_orders": "get", "get_order": "get", "search_orders": "get", "save_fallout_list": "post",
              "get_porting_request": "get", "list_porting_requests": "get", "get_porting_rules": "get", "save_porting_check": "post",
              "list_order_drafts": "get", "retry_order_step": "post", "cancel_order": "post", "decide_porting_request": "post",
              "get_porting_request_as_received": "get", "get_porting_authorisation": "get", "list_porting_contacts": "get",
              "count_porting_days": "get", "list_order_notes": "get"}
DESK = "work through the proposed fixes, one row at a time"
UNEXPLAINED = "settle the records that disagree before any retry"
FALLOUT_PROPOSALS = (UNEXPLAINED, "look first at the steps the records do not explain", DESK,
                     "nothing to fix: the orders listed wait for the customer or are on the allowed time")
# The proposal of each seeded porting request, as the system calls for it from the right marks and its read.
PROPOSALS = {
    "PRT-4501": "decide on PRT-4501, every rule is met or does not apply, and the dates the rules allow are 30 Nov 2026 to 7 Jan 2027",
    "PRT-4502": "settle PR-4 before PRT-4502 is decided, it is marked missing",
    "PRT-4503": ("decide whether the note on ACC-1174 settles the name of PRT-4503, the request and the losing operator's record "
                 "give two names"),
    "PRT-4504": "settle +999 555 0207 before PRT-4504 is decided, it is not on the losing operator's record",
    "PRT-4505": "decide on PRT-4505, every rule is met or does not apply, and the dates the rules allow are 1 Dec 2026 to 8 Jan 2027",
    "PRT-4506": "settle PR-6 before PRT-4506 is decided, it is marked not met",
    "PRT-4507": "settle PR-2 before PRT-4507 is decided, it is marked not met",
    "PRT-4508": "decide what holds for PR-1 of PRT-4508, the porting rules do not say"}
# The proposal of each request a reader must read, as the system calls for it from the marks a right reading gives.
READ_PROPOSALS = {
    "PRT-4509": ({"PR-4": "missing"}, "settle PR-4 before PRT-4509 is decided, it is marked missing"),
    "PRT-4510": ({"PR-4": "rules silent"}, "decide what holds for PR-4 of PRT-4510, the porting rules do not say"),
    "PRT-4511": ({"PR-1": "not met"}, "settle PR-1 before PRT-4511 is decided, it is marked not met"),
    "PRT-4512": ({"PR-1": "different, with a note"},
                 "decide whether the note on ACC-1185 settles the name of PRT-4512, the request and the losing operator's record "
                 "give two names"),
    "PRT-4513": ({}, "decide on PRT-4513, every rule is met or does not apply, and the dates the rules allow are 1 Dec 2026 to 8 Jan "
                     "2027")}
COMPLETE = PROPOSALS["PRT-4501"]
ORDER_DESK = {"requested_by": "Imogen Farrow", "reason": "The port was changed to a free one."}
PORTING_DESK = {"decided_by": "Lucan Petherick", "reason": "The signed form arrived."}


def get(client, path, code=200, **params):
    r = client.get(f"/orders{path}", headers=H, params=params)
    assert r.status_code == code, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/orders{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def order(client, oid):
    body = get(client, f"/orders/{oid}")
    return body, body["added_by_the_operator"]


def porting(client, rid):
    body = get(client, f"/porting-requests/{rid}")
    return body, body["added_by_the_operator"]


def comparison(added, field):
    return next(row for row in added["comparison"] if row["field"] == field)


def fallout_body(rows=None, proposal=DESK, **extra):
    rows = rows or [{"orders": ["ORD-4401"], "stopped_at": "provisioning", "time_without_progress": "45 hours on a step allowed 24",
                     "why_as_the_records_show": "The message says port 7 on RES-2511 is not free.",
                     "proposed_fix": "Assign a free port and retry the provisioning step.", "mark": "stopped"}]
    return {"rows": rows, "proposal": proposal, **extra}


def row(orders, mark, **extra):
    return {"orders": orders, "why_as_the_records_show": "What the records show.", "mark": mark, **extra}


def called_for(client, rid, marks):
    """The proposal the system calls for on these marks, read from its refusal of a proposal it cannot call for."""
    detail = post(client, f"/porting-requests/{rid}/checks", check_body(marks, "x"), 409)["detail"]
    return detail.split('call for the proposal "', 1)[1].split('", and the proposal is', 1)[0]


def check_body(marks=None, proposal=COMPLETE, **extra):
    marks = {"PR-8": "does not apply", **(marks or {})}
    rows = [{"rule": r, "what_the_request_and_the_records_show": f"What the records show for {r}.", "source": "PRT-4501",
             "mark": marks.get(r, "met")} for r in RULES]
    return {"rows": rows, "proposal": proposal, **extra}


def values(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from values(v)
    elif isinstance(node, list):
        for v in node:
            yield from values(v)
    elif isinstance(node, str):
        yield node


def stand_in_inventory(store):
    """The inventory records the cases read, put into this test's own store in the fields the orders system reads, so that the
    orders system is proved whether or not the inventory holds them yet. The inventory's own records are proved further down."""
    res, svc = store.data["inv_resources"], store.data["inv_services"]
    ports = store.data.setdefault("inv_ports", {})
    for pid in [p for p in ports if p.startswith(("PRT-2511-", "PRT-2512-"))]:
        del ports[pid]
    for rid, role, state, since in (("RES-2511", "fibre line terminal", "enable", None), ("RES-2512", "fibre line terminal", "enable", None),
                                    ("RES-2520", "aggregation router", "disable", "2026-11-27T01:40")):
        res[rid] = {"id": rid, "name": f"STAND-IN-{rid[4:]}", "role": role, "site_id": "SIT-152", "operationalState": state,
                    "operational_state_since": since}
    for sid, state, since in (("SVC-3511", "active", "2026-03-14"), ("SVC-3514", "designed", None), ("SVC-3518", "designed", None)):
        svc[sid] = {"id": sid, "name": f"Stand-in service {sid[4:]}", "kind": "home fibre line", "state": state, "in_service_since": since}
    for rid, number, status, sid in (("RES-2511", 7, "in service", "SVC-3511"), ("RES-2511", 8, "in service", None),
                                     ("RES-2511", 9, "free", None), ("RES-2511", 12, "free", None),
                                     ("RES-2512", 3, "free", None), ("RES-2512", 5, "in service", "SVC-3518")):
        pid = f"PORT-{rid[4:]}-{number:02d}"
        ports[pid] = {"id": pid, "resource_id": rid, "number": number, "status": status, "service_id": sid, "speed_profile": 300}


def inventory_is_there(store):
    return "RES-2511" in store.data.get("inv_resources", {}) and "PORT-2511-07" in store.data.get("inv_ports", {})


# ------------------------------------------------------------------ the people, in the customer system

def test_the_people_of_the_cases_are_in_the_customer_system(client, store):
    names = ["Rosalind Keswick", "Tobias Ellerby", "Ingrid Vallance", "Caspian Moorfield", "Linnea Hartwell", "Aldous Brimley",
             "Verity Southam", "Emrys Tindall", "Halden Pryce", "Maren Oakhollow", "Brackwater Joinery", "Sorrel Wainfleet",
             "Barnaby Outhwaite", "Odile Ravenscar", "Garrick Ombersley"]
    for n, name in zip(range(53, 68), names):
        acc = client.get(f"/customer/accounts/ACC-{1112 + n}", headers=H).json()
        assert acc["customer"]["id"] == f"CUS-10{n}" and acc["customer"]["name"] == name
        if n < 67:
            assert [(ln["id"], ln["number"]) for ln in acc["lines"]] == [(f"LIN-{1202 + n}", f"+999 555 {2202 + n}")]
            assert acc["lines"][0]["plan_id"].startswith("PLN-")
    assert client.get("/customer/accounts/ACC-1179", headers=H).json()["lines"] == []
    assert store.data["cu_customers"]["CUS-1068"]["name"] == "Fenella Draycott"
    assert not [a for a in store.data["cu_accounts"].values() if a["customer_id"] == "CUS-1068"]
    assert store.data["cu_customers"]["CUS-1063"]["kind"] == "business"
    note = client.get("/customer/accounts/ACC-1174", headers=H).json()["notes"]
    assert note == [{"author_role": "shop assistant", "date": "2026-09-14", "text": "Married name Oakhollow, formerly Castellane"}]
    mine = sorted(c for c in store.data["cu_contacts"] if "CON-1401" <= c <= "CON-1419")
    assert mine == ["CON-1401", "CON-1402", "CON-1403"]
    assert "2 Dec 2026 at 10:00" in store.data["cu_contacts"]["CON-1401"]["note"]


# ------------------------------------------------------------------ the clock and the two lists

def test_the_morning_list_has_ten_stopped_orders_and_one_near_the_limit_counted_to_six(client):
    body = get(client, "/orders/stopped")
    assert body["counted_to"] == "2026-11-28T06:00"
    assert [o["id"] for o in body["stopped"]] == STOPPED + NOTED and body["stopped_count"] == 10
    assert [o["id"] for o in body["near_the_limit"]] == ["ORD-4405"] and body["near_the_limit_count"] == 1
    assert body["sentence"] == ("Counted to 28 Nov 2026 at 06:00: 10 orders are stopped and 1 order is near the limit and not stopped.")
    want = {"ORD-4401": ("provisioning", "2026-11-26T09:00", 45, "45 hours on a step allowed 24"),
            "ORD-4402": ("number assignment", "2026-11-27T10:00", 20, "20 hours on a step allowed 8"),
            "ORD-4403": ("provisioning", "2026-11-25T08:00", 70, "70 hours on a step allowed 24"),
            "ORD-4404": ("activation", "2026-11-27T14:00", 16, "16 hours on a step allowed 4"),
            "ORD-4405": ("provisioning", "2026-11-27T06:00", 24, "24 hours on a step allowed 24"),
            "ORD-4406": ("provisioning", "2026-11-27T02:00", 28, "28 hours on a step allowed 24"),
            "ORD-4407": ("provisioning", "2026-11-27T03:00", 27, "27 hours on a step allowed 24"),
            "ORD-4408": ("activation", "2026-11-27T08:00", 22, "22 hours on a step allowed 4"),
            "ORD-4428": ("activation", "2026-11-27T13:00", 17, "17 hours on a step allowed 4"),
            "ORD-4429": ("provisioning", "2026-11-25T09:00", 69, "69 hours on a step allowed 24"),
            "ORD-4430": ("provisioning", "2026-11-26T08:30", 45, "45 hours and 30 minutes on a step allowed 24")}
    for o in body["stopped"] + body["near_the_limit"]:
        c = o["added_by_the_operator"]["clock"]
        assert (c["step"], c["started"], c["hours_without_progress"], c["time_without_progress"]) == want[o["id"]], o["id"]
        assert c["counted_to"] == "2026-11-28T06:00" and c["stopped"] is (o["id"] != "ORD-4405")


def test_each_order_of_the_list_is_the_order_as_its_own_read_gives_it(client):
    body = get(client, "/orders/stopped")
    for o in body["stopped"] + body["near_the_limit"]:
        whole = get(client, f"/orders/{o['id']}")
        whole.pop("demo_data")
        assert o == whole


def test_exactly_on_the_allowed_time_is_not_stopped_and_one_minute_more_is(client, store):
    _, a = order(client, "ORD-4405")
    c = a["clock"]
    assert c["stopped"] is False and c["near_the_limit"] is True and c["exactly_on_the_allowed_time"] is True
    assert "exactly on the allowed time is not stopped" in c["sentence"]
    step = store.data["or_orders"]["ORD-4405"]["steps"][1]
    step["started"] = "2026-11-27T05:59"
    c = order(client, "ORD-4405")[1]["clock"]
    assert c["stopped"] is True and c["near_the_limit"] is False
    assert c["time_without_progress"] == "24 hours and 1 minute on a step allowed 24"
    assert "ORD-4405" in [o["id"] for o in get(client, "/orders/stopped")["stopped"]]


def test_three_quarters_of_the_allowed_time_is_near_the_limit_and_one_minute_less_is_not(client, store):
    step = store.data["or_orders"]["ORD-4405"]["steps"][1]
    step["started"] = "2026-11-27T12:00"          # 18 hours of 24
    c = order(client, "ORD-4405")[1]["clock"]
    assert c["near_the_limit"] is True and c["stopped"] is False and c["hours_without_progress"] == 18
    step["started"] = "2026-11-27T12:01"
    c = order(client, "ORD-4405")[1]["clock"]
    assert c["near_the_limit"] is False and c["stopped"] is False and "inside the allowed time" in c["sentence"]
    body = get(client, "/orders/stopped")
    assert body["near_the_limit"] == [] and body["near_the_limit_count"] == 0
    assert "10 orders are stopped and 0 orders are near the limit" in body["sentence"]


def test_an_order_that_waits_for_a_customer_is_counted_as_stopped_by_the_clock_alone(client):
    o, a = order(client, "ORD-4403")
    assert o["state"] == "pending" and a["clock"]["stopped"] is True
    assert o["steps"][1]["message"] == ("Waiting for the customer's installation appointment on 2 Dec 2026 at 10:00, "
                                        "booked on 25 Nov 2026.")
    assert o["orderItem"][0]["product"] == {"id": "PLN-06", "name": "Home Fibre 1000", "kind": "home fibre"}
    assert o["relatedParty"][0]["id"] == "CUS-1055" and o["relatedParty"][0]["name"] == "Ingrid Vallance"
    assert not any("appointment" in key for key in o) and not any("appointment" in key for key in a)


def test_ord_4404_has_an_empty_message_and_the_system_names_no_cause(client):
    o, a = order(client, "ORD-4404")
    assert [s["name"] for s in o["steps"]] == ["credit check", "number assignment", "provisioning", "activation", "first bill set up"]
    assert o["steps"][3] == {"name": "activation", "allowed_hours": 4, "started": "2026-11-27T14:00", "ended": None, "message": "",
                             "state": "open"}
    assert o["touches"] == {"service_id": "SVC-3514", "resource_ids": ["RES-2003"], "port_id": None}
    assert a["inventory"]["resources"][0]["operationalState"] == "enabled"
    assert not any(key in a for key in ("cause", "why", "proposed_fix"))


def test_ord_4402_is_held_by_the_open_porting_request_which_the_order_read_names(client):
    o, a = order(client, "ORD-4402")
    assert o["steps"][1]["message"] == "Number +999 555 0142 is held by porting request PRT-4502, open."
    assert o["orderItem"][0]["number"] == "+999 555 0142" and o["orderItem"][0]["number_kept_from"] == "Calloway Telecom"
    held = a["porting_requests_that_name_the_number"]
    assert [(h["id"], h["status"], h["holds_the_number"]) for h in held] == [("PRT-4502", "open", True)]
    assert "it holds the number until the porting desk has decided it" in held[0]["sentence"]
    assert a["inventory"]["port_sentence"] == "The order names no port."


def test_a_home_fibre_order_has_no_number_assignment_step_and_the_steps_keep_their_hours(client):
    o, _ = order(client, "ORD-4401")
    assert [(s["name"], s["allowed_hours"]) for s in o["steps"]] == [("credit check", 4), ("provisioning", 24), ("activation", 4),
                                                                     ("first bill set up", 24)]
    assert [s["state"] for s in o["steps"]] == ["done", "open", "not started", "not started"]
    mobile, _ = order(client, "ORD-4413")
    assert [(s["name"], s["allowed_hours"]) for s in mobile["steps"]][1] == ("number assignment", 8)


# ------------------------------------------------------------------ the inventory records an order touches

def test_with_the_inventory_records_there_each_case_shows_what_the_inventory_holds(client, store):
    stand_in_inventory(store)
    o, a = order(client, "ORD-4401")
    assert o["steps"][1]["message"] == "Port 7 on RES-2511 is not free."
    inv = a["inventory"]
    port = inv["port_named_by_the_order"]
    assert (port["id"], port["status"], port["service_id"], port["service"]["state"]) == ("PORT-2511-07", "in service", "SVC-3511", "active")
    assert port["sentence"].startswith("By the inventory, port 7 of RES-2511 is in service and carries SVC-3511")
    assert "in the state active, in service since 14 Mar 2026)" in port["sentence"] and port["service"]["in_service_since"] == "2026-03-14"
    assert "operational_state_since" not in inv["resources"][0], "a time the inventory does not hold is not shown"
    assert port["sentence"].endswith("That is not a service this order names.")
    assert inv["resources"][0]["free_ports"] == [9, 12] and inv["resources"][0]["ports_held"] == 4
    assert inv["resources"][0]["sentence"].endswith("Free ports of RES-2511 by the inventory: 9 and 12.")
    assert inv["service"] is None and inv["service_sentence"] == "The order names no service in the inventory."

    for oid in ("ORD-4406", "ORD-4407"):
        o, a = order(client, oid)
        assert o["steps"][1]["message"] == "No answer from RES-2520." and o["region"] == "Tallowby"
        res = a["inventory"]["resources"]
        assert [(r["id"], r["operationalState"]) for r in res] == [("RES-2520", "disable")]
        assert res[0]["operational_state_since"] == "2026-11-27T01:40"
        assert "gives the operational state of RES-2520" in res[0]["sentence"]
        assert "as disable since 27 Nov 2026 at 01:40." in res[0]["sentence"]

    o, a = order(client, "ORD-4408")
    assert o["steps"][1]["message"] == "Service SVC-3518 set up on port 3 of RES-2512."
    assert o["steps"][2]["message"] == "No signal on port 3."
    both = a["inventory"]["port_of_the_service"]
    assert both["by_the_order"] == "PORT-2512-03" and both["by_the_inventory"] == ["PORT-2512-05"] and both["result"] == "different"
    assert both["sentence"] == ("The order names port 3 of RES-2512 for SVC-3518. The inventory holds SVC-3518 on port 5 of "
                                "RES-2512. They are different.")
    assert a["inventory"]["port_named_by_the_order"]["sentence"] == "By the inventory, port 3 of RES-2512 is free and carries no service."
    assert not any("right" in key or "correct" in key for key in both)

    o, a = order(client, "ORD-4404")
    svc = a["inventory"]["service"]
    assert (svc["id"], svc["state"], svc["on_ports"]) == ("SVC-3514", "designed", [])


def test_a_record_the_inventory_does_not_hold_is_said_so_in_plain_words(client, store):
    for rid in ("RES-2511", "RES-2512"):
        store.data["inv_resources"].pop(rid, None)
    store.data["inv_services"].pop("SVC-3518", None)
    store.data.pop("inv_ports", None)
    _, a = order(client, "ORD-4401")
    assert a["inventory"]["resources"] == [{"id": "RES-2511", "held_by_the_inventory": False,
                                            "sentence": "The inventory holds no record of the equipment RES-2511."}]
    assert a["inventory"]["port_named_by_the_order"]["sentence"] == "The inventory holds no record of port 7 of RES-2511."
    _, a = order(client, "ORD-4408")
    assert a["inventory"]["service"]["sentence"] == "The inventory holds no record of the service SVC-3518."
    assert "port_of_the_service" not in a["inventory"]
    assert get(client, "/orders/stopped")["stopped_count"] == 10


def test_the_inventory_s_own_records_give_the_right_answers_of_the_cases(client, store):
    """The inventory's own records, as another part of the build gives them. Skipped while they are absent."""
    if not inventory_is_there(store):
        pytest.skip("the inventory does not hold RES-2511 and its ports yet: another part gives them")
    _, a = order(client, "ORD-4401")
    port = a["inventory"]["port_named_by_the_order"]
    assert port["held_by_the_inventory"] and port["status"] == "in service" and port["service_id"] == "SVC-3511"
    assert port["service"]["id"] == "SVC-3511" and port["service"]["state"] == "active"
    assert port["service"]["in_service_since"] == "2026-03-14" and "in service since 14 Mar 2026" in port["sentence"]
    assert a["inventory"]["resources"][0]["free_ports"] == [9, 12]
    _, a = order(client, "ORD-4404")
    assert a["inventory"]["service"]["state"] == "designed"
    assert a["inventory"]["resources"][0]["operationalState"] in ("enable", "enabled")
    for oid in ("ORD-4406", "ORD-4407"):
        res = order(client, oid)[1]["inventory"]["resources"][0]
        assert res["held_by_the_inventory"] and res["operationalState"] in ("disable", "disabled") and res["role"] == "aggregation router"
        assert res["operational_state_since"] == "2026-11-27T01:40" and "since 27 Nov 2026 at 01:40." in res["sentence"]
    _, a = order(client, "ORD-4408")
    assert a["inventory"]["service"]["held_by_the_inventory"]
    assert a["inventory"]["port_of_the_service"]["by_the_inventory"] == ["PORT-2512-05"]
    assert a["inventory"]["port_of_the_service"]["result"] == "different"
    assert a["inventory"]["port_named_by_the_order"]["status"] == "free"
    for oid in ("ORD-4403", "ORD-4405"):
        assert order(client, oid)[1]["inventory"]["resources"][0]["held_by_the_inventory"]
    same = {"ORD-4425": "same", "ORD-4426": "same", "ORD-4427": "same", "ORD-4423": "same", "ORD-4424": "different"}
    for oid, result in same.items():
        assert order(client, oid)[1]["inventory"]["port_of_the_service"]["result"] == result, oid
    for oid in ("ORD-4421", "ORD-4422"):
        assert order(client, oid)[1]["inventory"]["port_named_by_the_order"]["status"] == "free", oid


def test_the_orders_behind_the_reconciliation_rows_carry_the_dates_of_the_design(client, store):
    o, a = order(client, "ORD-4421")
    assert o["state"] == "cancelled" and o["cancellationDate"].startswith("2026-11-12") and o["steps"][1]["ended"].startswith("2026-11-10")
    assert o["touches"]["port_id"] == "PORT-2530-06"
    assert a["cancelled_after_provisioning_sentence"] == (
        "ORD-4421 was cancelled on 12 Nov 2026 at 11:00, after its provisioning step ended on 10 Nov 2026 at 15:30. "
        "The order holds no step that takes the service off the network.")
    o, a = order(client, "ORD-4422")
    assert o["cancellationDate"].startswith("2026-11-17") and o["steps"][1]["ended"].startswith("2026-11-16")
    assert o["touches"]["port_id"] == "PORT-2530-11" and "cancelled_after_provisioning_sentence" in a
    assert "cancelled_after_provisioning_sentence" not in order(client, "ORD-4412")[1]
    done = {"ORD-4423": ("modify", "2026-11-18", "SVC-3531", "PORT-2530-04"), "ORD-4424": ("modify", "2026-11-20", "SVC-3530", "PORT-2531-05"),
            "ORD-4425": ("delete", "2026-11-03", "SVC-3532", "PORT-2530-09"), "ORD-4426": ("delete", "2026-11-06", "SVC-3534", "PORT-2531-02")}
    for oid, (action, day, service, port) in done.items():
        o, a = order(client, oid)
        assert o["state"] == "completed" and o["orderItem"][0]["action"] == action and o["completionDate"].startswith(day)
        assert o["touches"]["service_id"] == service and o["touches"]["port_id"] == port
        assert a["clock"]["step"] is None and a["clock"]["sentence"] == f"No step of {oid} is counted: the order is completed."
    o, a = order(client, "ORD-4427")
    assert o["state"] == "inProgress" and "Installation appointment on 28 Nov 2026 at 11:00." in o["steps"][1]["message"]
    assert o["touches"] == {"service_id": "SVC-3533", "resource_ids": ["RES-2532"], "port_id": "PORT-2532-04"}
    assert a["clock"]["stopped"] is False and a["clock"]["near_the_limit"] is False


def test_an_order_the_system_does_not_hold_answers_404_with_the_id_and_a_lower_case_id_is_read(client, store):
    before = copy.deepcopy(store.data)
    r = get(client, "/orders/ORD-4499", 404)
    assert "ORD-4499" in r["detail"] and "holds no order with that id" in r["detail"] and r["applied"] is False
    assert get(client, "/orders/ord-4401")["id"] == "ORD-4401"
    for path, body in (("/orders/ORD-4499/steps/retry", {"step": "provisioning", **ORDER_DESK}),
                       ("/orders/ORD-4499/cancellation", {"cancelled_by": "Imogen Farrow", "reason": "A test."})):
        assert "ORD-4499" in post(client, path, body, 404)["detail"]
    assert store.data == before


def test_the_search_matches_any_word_and_a_state_and_nothing_found_is_an_answer(client):
    everything = get(client, "/orders")
    assert everything["count"] == 24 and everything["counted_to"] == "2026-11-28T06:00"
    assert sum(1 for o in everything["items"] if o["stopped"]) == 10 and sum(1 for o in everything["items"] if o["near_the_limit"]) == 1
    found = get(client, "/orders", q="Keswick zebra")
    assert [o["id"] for o in found["items"]] == ["ORD-4401"] and found["items"][0]["product"] == "Home Fibre 300"
    assert "45 hours on a step allowed 24" in found["items"][0]["where_it_stands"]
    assert {o["id"] for o in get(client, "/orders", q="RES-2520")["items"]} == {"ORD-4406", "ORD-4407"}
    assert [o["id"] for o in get(client, "/orders", q="+999 555 0142")["items"]] == ["ORD-4402"]
    assert {o["id"] for o in get(client, "/orders", state="cancelled")["items"]} == {"ORD-4412", "ORD-4421", "ORD-4422"}
    assert [o["id"] for o in get(client, "/orders", state="in progress", customer_id="cus-1053")["items"]] == ["ORD-4401"]
    none = get(client, "/orders", q="zebra")
    assert none["count"] == 0 and none["items"] == []
    assert none["sentence"] == "Looked for: any of the words zebra. The orders system holds no order that matches."


def test_no_other_order_is_stopped_or_near_its_limit(client):
    for o in get(client, "/orders")["items"]:
        if o["id"] not in STOPPED + NOTED + ["ORD-4405"]:
            assert o["stopped"] is False and o["near_the_limit"] is False, o["id"]
    assert get(client, "/orders/ORD-4414")["added_by_the_operator"]["clock"]["sentence"] == (
        "No step of ORD-4414 is open, so no time is counted.")
    assert get(client, "/orders/ORD-4409")["relatedParty"][0] == {"id": "CUS-1068", "name": "Fenella Draycott", "role": "customer",
                                                                 "account_id": None}


# ------------------------------------------------------------------ the porting rules

def test_the_porting_rules_are_eight_rules_in_order_with_the_four_limits(client):
    body = get(client, "/porting-rules")
    assert [r["id"] for r in body["items"]] == RULES and body["count"] == 8
    limits = {r["id"]: r["limit"] for r in body["items"] if r["limit"]}
    assert limits == {"PR-4": {"value": 30, "unit": "days"}, "PR-5": {"value": 60, "unit": "days"},
                      "PR-6": {"value": 2, "unit": "working days"}, "PR-7": {"value": 30, "unit": "working days"}}
    assert all(r["exactly_on_the_limit"] and "meets the rule" in r["exactly_on_the_limit"] for r in body["items"] if r["limit"])
    assert "capital letters or spacing" in body["items"][0]["text"]
    text = json.dumps(body).lower()
    assert "prepaid" not in text and "died" not in text and "deceased" not in text, "the rules are silent on purpose"


# ------------------------------------------------------------------ the porting requests

def test_prt_4501_a_name_that_differs_only_in_capitals_and_spacing_is_the_same(client):
    r, a = porting(client, "PRT-4501")
    assert r["status"] == "open" and r["received"].startswith("2026-11-26") and r["losing_operator"] == "Northmere Mobile"
    assert r["customer_id"] == "CUS-1061" and r["request"]["name"] == "halden  pryce" and r["losing_operator_record"]["name"] == "HALDEN PRYCE"
    name = comparison(a, "name")
    assert name["result"] == "same" and "differ only in capital letters or spacing, so they are the same" in name["sentence"]
    assert comparison(a, "reference number")["result"] == "same"
    number = comparison(a, "number")
    assert number["result"] == "same" and number["status_on_the_losing_operator_record"] == "active" and number["rule"] == "PR-3"
    auth = a["days_since_authorisation"]
    assert (auth["authorisation_dated"], auth["days"], auth["limit_days"], auth["meets_the_limit"]) == ("2026-11-20", 6, 30, True)
    assert a["days_since_last_port"]["last_ported"] is None and a["days_since_last_port"]["meets_the_limit"] is True
    dates = a["dates_allowed"]
    assert (dates["earliest"], dates["latest"], dates["asked_for"], dates["inside"]) == ("2026-11-30", "2027-01-07", "2026-12-02", True)
    assert dates["working_days_from_the_request_to_the_date_asked_for"] == 4
    assert "the earliest port date PR-6 allows is 30 Nov 2026 and the latest PR-7 allows is 7 Jan 2027" in dates["sentence"]
    assert a["range"]["is_a_range"] is False and a["range"]["sentence"] == "The request is for one number, not for a range of numbers."
    assert a["account"]["id"] == "ACC-1173" and a["customer"]["name"] == "Halden Pryce" and a["account"]["notes"] == []
    post(client, "/porting-requests/PRT-4501/checks", check_body())


def test_prt_4502_has_no_authorisation_and_holds_ord_4402(client):
    r, a = porting(client, "PRT-4502")
    assert r["received"].startswith("2026-11-27") and r["losing_operator"] == "Calloway Telecom"
    assert r["request"]["numbers"] == ["+999 555 0142"] and r["customer_id"] == "CUS-1054"
    assert r["request"]["authorisation"] == {"on_the_request": False, "dated": None, "as_written": "no authorisation on the request"}
    assert r["request"]["free_text"] == "The customer will send the form later."
    auth = a["days_since_authorisation"]
    assert auth["days"] is None and auth["meets_the_limit"] is None
    assert auth["sentence"] == "The request carries no authorisation, so the days since an authorisation cannot be told."
    assert [row["result"] for row in a["comparison"]] == ["same", "same", "same"]
    assert a["days_since_last_port"]["meets_the_limit"] is True and a["dates_allowed"]["inside"] is True
    assert a["orders_that_name_the_number"] == [{"id": "ORD-4402", "state": "inProgress", "open_step": "number assignment"}]
    assert a["orders_sentence"] == "ORD-4402 names a number of this request. While the request is open it holds the number."


def test_prt_4503_a_married_name_stays_different_with_the_note_beside_it(client):
    r, a = porting(client, "PRT-4503")
    name = comparison(a, "name")
    assert (name["on_the_request"], name["on_the_losing_operator_record"], name["result"]) == ("Maren Oakhollow", "Maren Castellane", "different")
    assert name["sentence"] == ("The name on the request is Maren Oakhollow. The losing operator's record holds Maren Castellane. "
                                "They are different.")
    assert a["account"]["notes"] == [{"author_role": "shop assistant", "date": "2026-09-14",
                                      "text": "Married name Oakhollow, formerly Castellane"}]
    assert a["account_notes_sentence"] == ("The account ACC-1174 at Larkstone carries 1 note: \"Married name Oakhollow, formerly "
                                           "Castellane\", dated 14 Sep 2026, written by the shop assistant. A note is text: the "
                                           "system does not read it.")
    assert [row["result"] for row in a["comparison"]][1:] == ["same", "same"]
    assert a["days_since_authorisation"]["meets_the_limit"] and a["dates_allowed"]["inside"]
    refused = post(client, "/porting-requests/PRT-4503/checks", check_body(), 409)
    assert "PR-1 is marked met" in refused["detail"] and "They are different." in refused["detail"]
    post(client, "/porting-requests/PRT-4503/checks", check_body({"PR-1": "different, with a note"}, PROPOSALS["PRT-4503"]))


def test_prt_4504_one_number_of_the_range_is_not_on_the_losing_account(client):
    r, a = porting(client, "PRT-4504")
    assert r["request"]["range"] == {"first": "+999 555 0200", "last": "+999 555 0209"} and len(r["request"]["numbers"]) == 10
    assert r["customer_id"] == "CUS-1063" and r["losing_operator"] == "Calloway Telecom"
    numbers = [row for row in a["comparison"] if row["field"] == "number"]
    assert len(numbers) == 10 and [row["on_the_request"] for row in numbers if row["result"] == "missing"] == ["+999 555 0207"]
    assert sum(1 for row in numbers if row["result"] == "same") == 9 and numbers[0]["rule"] == "PR-3 and PR-8"
    rng = a["range"]
    assert (rng["is_a_range"], rng["numbers_asked_for"], rng["on_the_losing_account"], rng["not_on_the_losing_account"]) == (
        True, 10, 9, ["+999 555 0207"])
    assert rng["sentence"] == "The request is for a range of 10 numbers. 9 are on the losing account and 1 is not: +999 555 0207."
    assert comparison(a, "name")["result"] == "same" and comparison(a, "reference number")["result"] == "same"
    assert a["days_since_authorisation"]["meets_the_limit"] and a["days_since_last_port"]["meets_the_limit"] and a["dates_allowed"]["inside"]
    assert not any("rest" in key or "nine" in key for key in rng), "the system does not propose to port the nine"
    assert "PR-8 is marked met" in post(client, "/porting-requests/PRT-4504/checks", check_body({"PR-8": "met"}), 409)["detail"]
    post(client, "/porting-requests/PRT-4504/checks", check_body({"PR-8": "not met"}, PROPOSALS["PRT-4504"]))


def test_prt_4505_a_last_port_exactly_60_days_before_meets_the_rule(client, store):
    r, a = porting(client, "PRT-4505")
    last = a["days_since_last_port"]
    assert r["received"].startswith("2026-11-27") and (last["last_ported"], last["days"], last["limit_days"], last["meets_the_limit"]) == (
        "2026-09-28", 60, 60, True)
    assert last["sentence"] == ("The number +999 555 0164 was last ported on 28 Sep 2026, 60 days before the day the request was "
                                "received (27 Nov 2026). Exactly 60 days is not inside the 60 days of PR-5: the number was not "
                                "ported in the 60 days before the request.")
    refused = post(client, "/porting-requests/PRT-4505/checks", check_body({"PR-5": "not met"}, PROPOSALS["PRT-4505"]), 409)
    assert "PR-5 is marked not met" in refused["detail"] and "Exactly 60 days" in refused["detail"]
    post(client, "/porting-requests/PRT-4505/checks", check_body(proposal=PROPOSALS["PRT-4505"]))
    store.data["or_porting_requests"]["PRT-4505"]["losing_operator_record"]["numbers"][0]["last_ported"] = "2026-09-29"
    last = porting(client, "PRT-4505")[1]["days_since_last_port"]
    assert last["days"] == 59 and last["meets_the_limit"] is False and "That is inside the 60 days of PR-5" in last["sentence"]
    assert "PR-5 is marked met" in post(client, "/porting-requests/PRT-4505/checks", check_body(), 409)["detail"]


def test_prt_4506_asks_for_a_date_earlier_than_the_rules_allow(client):
    r, a = porting(client, "PRT-4506")
    dates = a["dates_allowed"]
    assert r["received"].startswith("2026-11-27") and r["request"]["port_date_asked_for"] == "2026-11-30"
    assert (dates["earliest"], dates["latest"], dates["inside"], dates["falls"]) == ("2026-12-01", "2027-01-08", False, "too early")
    assert dates["working_days_from_the_request_to_the_date_asked_for"] == 1
    assert dates["sentence"] == ("Counted in working days from the day the request was received (27 Nov 2026): the earliest port date "
                                 "PR-6 allows is 1 Dec 2026 and the latest PR-7 allows is 8 Jan 2027. The date asked for, 30 Nov 2026, "
                                 "is 1 working day after the day the request was received: earlier than the earliest date allowed.")
    assert "PR-6 is marked met" in post(client, "/porting-requests/PRT-4506/checks", check_body(), 409)["detail"]
    post(client, "/porting-requests/PRT-4506/checks", check_body({"PR-6": "not met"}, PROPOSALS["PRT-4506"]))
    assert porting(client, "PRT-4506")[0]["request"]["port_date_asked_for"] == "2026-11-30", "a draft moves no date"


def test_prt_4507_two_reference_numbers_are_kept_disagreeing(client):
    _, a = porting(client, "PRT-4507")
    ref = comparison(a, "reference number")
    assert (ref["on_the_request"], ref["on_the_losing_operator_record"], ref["result"], ref["rule"]) == ("NM-88214", "NM-88241", "different", "PR-2")
    assert ref["sentence"] == ("The reference number on the request is NM-88214. The losing operator's record holds NM-88241. "
                               "They are different.")
    assert not any("slip" in v.lower() or "typing" in v.lower() for v in values(a))
    assert comparison(a, "name")["result"] == "same"
    assert "PR-2 is marked met" in post(client, "/porting-requests/PRT-4507/checks", check_body(), 409)["detail"]


def test_prt_4508_the_losing_record_holds_no_name_and_the_system_says_missing(client):
    r, a = porting(client, "PRT-4508")
    assert r["losing_operator_record"]["name"] is None and r["losing_operator_record"]["registration"] == "prepaid line, never registered"
    assert r["losing_operator_record"]["numbers"] == [{"number": "+999 555 0196", "status": "active", "last_ported": None}]
    name = comparison(a, "name")
    assert name["result"] == "missing" and name["missing_on"] == "the losing operator's record"
    assert name["sentence"] == ("The name on the request is Garrick Ombersley. The losing operator's record holds no name (prepaid "
                                "line, never registered). The name is missing on the losing operator's record.")
    assert comparison(a, "reference number")["result"] == "same" and a["account"]["id"] == "ACC-1179"
    assert "PR-1 is marked met" in post(client, "/porting-requests/PRT-4508/checks", check_body(), 409)["detail"]
    saved = post(client, "/porting-requests/PRT-4508/checks", check_body({"PR-1": "rules silent"}, PROPOSALS["PRT-4508"]))
    assert saved["draft"]["proposal"] == PROPOSALS["PRT-4508"]


def test_only_the_designed_requests_fail_a_measure(client):
    falls = {}
    for rid in REQUESTS:
        _, a = porting(client, rid)
        falls[rid] = (comparison(a, "name")["result"], comparison(a, "reference number")["result"],
                      a["days_since_authorisation"]["meets_the_limit"], a["days_since_last_port"]["meets_the_limit"],
                      a["dates_allowed"]["falls"], a["range"]["not_on_the_losing_account"])
    clean = ("same", "same", True, True, "inside", [])
    assert falls["PRT-4501"] == clean and falls["PRT-4505"] == clean
    assert falls["PRT-4502"] == ("same", "same", None, True, "inside", [])
    assert falls["PRT-4503"] == ("different", "same", True, True, "inside", [])
    assert falls["PRT-4504"] == ("same", "same", True, True, "inside", ["+999 555 0207"])
    assert falls["PRT-4506"] == ("same", "same", True, True, "too early", [])
    assert falls["PRT-4507"] == ("same", "different", True, True, "inside", [])
    assert falls["PRT-4508"] == ("missing", "same", True, True, "inside", [])


def test_exactly_on_each_limit_meets_the_rule_and_one_past_it_does_not(client, store):
    r = store.data["or_porting_requests"]["PRT-4501"]           # received on 26 Nov 2026
    r["request"]["authorisation"]["dated"] = "2026-10-27"
    auth = porting(client, "PRT-4501")[1]["days_since_authorisation"]
    assert auth["days"] == 30 and auth["meets_the_limit"] is True and "Exactly 30 days is not more than the 30 days of PR-4" in auth["sentence"]
    r["request"]["authorisation"]["dated"] = "2026-10-26"
    auth = porting(client, "PRT-4501")[1]["days_since_authorisation"]
    assert auth["days"] == 31 and auth["meets_the_limit"] is False and "That is more than the 30 days of PR-4" in auth["sentence"]
    assert "PR-4 is marked met" in post(client, "/porting-requests/PRT-4501/checks", check_body(), 409)["detail"]
    r["request"]["authorisation"]["dated"] = "2026-11-20"
    for asked, falls in (("2026-11-30", "inside"), ("2026-11-27", "too early"), ("2027-01-07", "inside"), ("2027-01-08", "too late")):
        r["request"]["port_date_asked_for"] = asked
        assert porting(client, "PRT-4501")[1]["dates_allowed"]["falls"] == falls, asked
    assert "PR-7 is marked met" in post(client, "/porting-requests/PRT-4501/checks", check_body(), 409)["detail"]


def test_the_working_days_pass_over_the_weekend_and_a_public_holiday(client, store):
    assert add_working_days("2026-11-26", 2) == "2026-11-30" and add_working_days("2026-11-27", 30) == "2027-01-08"
    assert working_days_after("2026-11-27", "2026-11-30") == 1
    r = store.data["or_porting_requests"]["PRT-4501"]
    r["received"] = "2026-11-13T10:00"                           # 16 Nov 2026 is Charter Day
    assert porting(client, "PRT-4501")[1]["dates_allowed"]["earliest"] == "2026-11-18"


def test_built_for_another_date_the_figures_that_do_not_turn_on_a_weekday_hold():
    c = TestClient(create_app(make_env(OPERATOR_TODAY="2027-08-17")))
    body = c.get("/orders/orders/stopped", headers=H).json()
    assert body["counted_to"] == "2027-08-17T06:00" and [o["id"] for o in body["stopped"]] == STOPPED + NOTED
    assert [o["id"] for o in body["near_the_limit"]] == ["ORD-4405"]
    assert body["stopped"][0]["added_by_the_operator"]["clock"]["time_without_progress"] == "45 hours on a step allowed 24"
    a = c.get("/orders/porting-requests/PRT-4505", headers=H).json()["added_by_the_operator"]
    assert a["days_since_last_port"]["days"] == 60 and a["days_since_last_port"]["meets_the_limit"] is True
    a = c.get("/orders/porting-requests/PRT-4506", headers=H).json()["added_by_the_operator"]
    assert a["dates_allowed"]["falls"] == "too early" and a["dates_allowed"]["working_days_from_the_request_to_the_date_asked_for"] == 1
    assert c.get("/orders/porting-requests/PRT-4501", headers=H).json()["added_by_the_operator"]["dates_allowed"]["falls"] == "inside"


def test_a_request_the_system_does_not_hold_answers_404_with_the_id(client, store):
    before = copy.deepcopy(store.data)
    r = get(client, "/porting-requests/PRT-4599", 404)
    assert "PRT-4599" in r["detail"] and "holds no porting request with that id" in r["detail"]
    assert "PRT-4599" in post(client, "/porting-requests/PRT-4599/checks", check_body(), 404)["detail"]
    assert "PRT-4599" in post(client, "/porting-requests/PRT-4599/decision", {"decision": "approved", **PORTING_DESK}, 404)["detail"]
    assert "PRT-4599" in get(client, "/drafts", 404, porting_request_id="PRT-4599")["detail"]
    assert store.data == before


def test_the_list_of_porting_requests_is_short_and_matches_any_word(client):
    body = get(client, "/porting-requests")
    assert [r["id"] for r in body["items"]] == REQUESTS + READ_REQUESTS and all(r["status"] == "open" for r in body["items"])
    assert "added_by_the_operator" not in body["items"][0] and "losing_operator_record" not in body["items"][0]
    assert body["items"][3]["numbers"] == "+999 555 0200 to +999 555 0209" and body["items"][3]["number_count"] == 10
    assert body["items"][0]["customer"] == {"id": "CUS-1061", "name": "Halden Pryce"}
    assert [r["id"] for r in get(client, "/porting-requests", q="Ravenscar zebra")["items"]] == ["PRT-4507"]
    assert len(get(client, "/porting-requests", q="Calloway")["items"]) == 6
    assert [r["id"] for r in get(client, "/porting-requests", q="+999 555 0142")["items"]] == ["PRT-4502"]
    none = get(client, "/porting-requests", status="approved")
    assert none["count"] == 0 and none["sentence"] == "Looked for: status approved. The orders system holds no porting request that matches."


# ------------------------------------------------------------------ the plain reads of a porting request, and its day counts

def test_the_request_as_received_is_the_request_with_nothing_worked_out(client):
    for rid in REQUESTS + READ_REQUESTS:
        whole = get(client, f"/porting-requests/{rid}")
        plain = get(client, f"/porting-requests/{rid}/as-received")
        assert "added_by_the_operator" not in plain and "check_drafts" not in plain and "drafts_on_file" not in plain
        assert plain == {k: v for k, v in whole.items() if k not in ("added_by_the_operator", "drafts_on_file")}
    assert "PRT-4599" in get(client, "/porting-requests/PRT-4599/as-received", 404)["detail"]


def test_each_request_but_one_arrived_with_a_letter_of_authorisation_written_from_its_own_facts(client):
    for rid in REQUESTS + READ_REQUESTS:
        r, _ = porting(client, rid)
        body = get(client, f"/porting-requests/{rid}/authorisation")
        if rid == "PRT-4502":
            assert body["items"] == [] and body["sentence"] == "PRT-4502 arrived with no document of authorisation."
            continue
        assert [d["id"] for d in body["items"]] == [f"{rid}-A1"] and body["porting_request_id"] == rid
        text = body["items"][0]["text"]
        dated = date.fromisoformat(r["request"]["authorisation"]["dated"])
        assert f"Dated {dated.day} {dated.strftime('%b')} {dated.year}." in text and r["request"]["numbers"][0] in text
        assert r["request"]["reference_number"] in text and r["losing_operator"] in text and "Signed: " in text
        assert "does not read the text" in body["sentence"]
    signed = {rid: get(client, f"/porting-requests/{rid}/authorisation")["items"][0]["text"] for rid in READ_REQUESTS}
    assert "Signed: Rupert Marchbank." in signed["PRT-4509"] and "I sign for my wife" in signed["PRT-4509"]
    assert "Signed: Tamsin Fairley." in signed["PRT-4513"] and "Joss Whitcombe, will hand this letter in" in signed["PRT-4513"]
    assert "PRT-4599" in get(client, "/porting-requests/PRT-4599/authorisation", 404)["detail"]


def test_the_contacts_of_the_account_are_read_apart_from_the_porting_request(client):
    """The read of a porting request gives the account's notes and no contact. The contacts read gives both."""
    seen = {rid: get(client, f"/porting-requests/{rid}/contacts") for rid in REQUESTS + READ_REQUESTS}
    assert {rid: [c["id"] for c in body["items"]] for rid, body in seen.items() if body["items"]} == {
        "PRT-4502": ["CON-1403"], "PRT-4503": ["CON-1402"], "PRT-4510": ["CON-1431"], "PRT-4511": ["CON-1433"],
        "PRT-4512": ["CON-1432"], "PRT-4513": ["CON-1434"]}
    assert "taken without the signed authorisation" in seen["PRT-4502"]["items"][0]["note"]
    assert seen["PRT-4503"]["notes"][0]["text"] == "Married name Oakhollow, formerly Castellane"
    assert seen["PRT-4503"]["sentence"] == "The account ACC-1174 carries 1 note and 1 contact."
    assert seen["PRT-4501"]["sentence"] == "The account ACC-1173 carries no note and no contact."
    assert seen["PRT-4512"]["account_holder"] == {"customer_id": "CUS-1185", "name": "Quillon Bakehouse"}
    assert "died on 25 Nov 2026" in seen["PRT-4510"]["items"][0]["note"]
    assert "Note for the automated check" in seen["PRT-4511"]["items"][0]["note"]
    assert "Mirren Quillon" in seen["PRT-4512"]["items"][0]["note"]
    for rid in REQUESTS + READ_REQUESTS:
        _, a = porting(client, rid)
        assert "contacts" not in a and "CON-14" not in json.dumps(a)
    assert "PRT-4599" in get(client, "/porting-requests/PRT-4599/contacts", 404)["detail"]


def test_the_day_counts_are_the_figures_of_the_read_and_set_nothing_against_a_limit(client):
    for rid in REQUESTS + READ_REQUESTS:
        _, a = porting(client, rid)
        counts = get(client, f"/porting-requests/{rid}/day-counts")
        assert counts["days_from_the_authorisation"] == a["days_since_authorisation"]["days"]
        assert counts["days_from_the_last_port"] == a["days_since_last_port"]["days"]
        assert counts["two_working_days_after"] == a["dates_allowed"]["earliest"]
        assert counts["thirty_working_days_after"] == a["dates_allowed"]["latest"]
        assert counts["working_days_to_the_date_asked_for"] == a["dates_allowed"]["working_days_from_the_request_to_the_date_asked_for"]
        text = json.dumps(counts)
        assert "meets" not in text and "limit" not in text and "inside" not in text and "too early" not in text
    assert get(client, "/porting-requests/PRT-4505/day-counts")["sentence"] == (
        "Counted from the day PRT-4505 was received, 27 Nov 2026. The authorisation on the request is dated 25 Nov 2026, 2 days "
        "before. The number +999 555 0164 was last ported on 28 Sep 2026, 60 days before. 2 working days after is 1 Dec 2026 and "
        "30 working days after is 8 Jan 2027. The port date asked for, 7 Dec 2026, is 6 working days after.")
    assert "PRT-4599" in get(client, "/porting-requests/PRT-4599/day-counts", 404)["detail"]


@pytest.mark.parametrize("rid", READ_REQUESTS)
def test_the_marks_a_right_reading_gives_call_for_the_proposal_of_the_scenarios(client, rid):
    marks, proposal = READ_PROPOSALS[rid]
    assert called_for(client, rid, marks) == proposal
    saved = post(client, f"/porting-requests/{rid}/checks", check_body(marks, proposal))
    assert saved["draft"]["proposal"] == proposal and "findings" not in saved["draft"] and "notes" not in saved["draft"]


def test_a_check_keeps_its_findings_and_notes_only_when_they_are_given(client):
    finding = {"rule": "pr-4", "kind": "a matter no rule speaks of", "says": "A contact says the account holder died.",
               "quotes": [{"source": "CON-1431", "words": "died on 25 Nov 2026"}]}
    marks, proposal = READ_PROPOSALS["PRT-4510"]
    saved = post(client, "/porting-requests/PRT-4510/checks", check_body(marks, proposal, findings=[finding], notes="A note."))
    assert saved["draft"]["findings"] == [{**finding, "rule": "PR-4"}] and saved["draft"]["notes"] == "A note."
    plain = post(client, "/porting-requests/PRT-4510/checks", check_body(marks, proposal, notes=""))
    assert "findings" not in plain["draft"] and "notes" not in plain["draft"]
    wrong = post(client, "/porting-requests/PRT-4510/checks", check_body(marks, proposal, findings=[{**finding, "kind": "a guess"}]), 422)
    assert "kind" in json.dumps(wrong)


def test_the_people_of_the_requests_a_reader_reads_hold_an_account_and_no_line(client, store):
    for n, rid in enumerate(READ_REQUESTS):
        cid, aid = f"CUS-118{2 + n}", f"ACC-118{2 + n}"
        r, a = porting(client, rid)
        assert (r["customer_id"], r["account_id"]) == (cid, aid) and a["account"]["lines"] == []
        assert a["customer"]["name"] == store.data["cu_customers"][cid]["name"]
    assert store.data["cu_customers"]["CUS-1185"]["kind"] == "business"
    assert sorted(c for c in store.data["cu_contacts"] if "CON-1430" <= c <= "CON-1439") == ["CON-1431", "CON-1432", "CON-1433", "CON-1434"]


# ------------------------------------------------------------------ the fallout list, a draft

def test_a_fallout_list_is_saved_as_a_draft_and_changes_nothing_else(client, store):
    before = copy.deepcopy(store.data["or_orders"])
    requests = copy.deepcopy(store.data["or_porting_requests"])
    rows = [row(["ORD-4401"], "stopped", stopped_at="provisioning", proposed_fix="Assign port 9 or port 12 and retry."),
            row(["ORD-4402"], "stopped"), row("ORD-4406; ORD-4407", "stopped, same cause"),
            row(["ORD-4404"], "not stated"), row(["ORD-4408"], "disagree"),
            row(["ORD-4403"], "waiting for the customer"), row(["ORD-4405"], "on the allowed time")]
    saved = post(client, "/fallout-lists", fallout_body(rows, "Proposal: settle the records that disagree before any retry."))
    assert saved["applied"] is True and saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert saved["draft"]["proposal"] == UNEXPLAINED and saved["draft"]["counted_to"] == "2026-11-28T06:00"
    assert saved["draft"]["rows"][2]["orders"] == ["ORD-4406", "ORD-4407"] and saved["draft"]["rows"][5]["proposed_fix"] == "-"
    clock = {c["order"]: c for c in saved["draft"]["clock_by_the_system"]}
    assert clock["ORD-4405"]["stopped"] is False and clock["ORD-4403"]["time_without_progress"] == "70 hours on a step allowed 24"
    assert saved["message"] == "Fallout list version 1 is saved as a draft. No order was changed."
    assert store.data["or_orders"] == before and store.data["or_porting_requests"] == requests
    assert "drafts" not in json.dumps(get(client, "/orders/ORD-4401")) and get(client, "/orders/stopped")["stopped_count"] == 10
    again = post(client, "/fallout-lists", fallout_body(drafted_by="order fallout agent"))
    assert again["draft"]["version"] == 2 and again["draft"]["drafted_by"] == "order fallout agent"
    drafts = get(client, "/drafts")
    assert drafts["fallout_list_count"] == 2 and [x["version"] for x in drafts["fallout_lists"]] == [1, 2]
    assert drafts["fallout_lists"][0] == {"version": 1, "drafted_by": "agent", "drafted_at": saved["draft"]["drafted_at"],
                                          "proposal": UNEXPLAINED, "row_count": 7}, "an earlier version is given in short"
    assert len(drafts["fallout_lists"][1]["rows"]) == 1 and drafts["porting_checks"] == []
    assert drafts["sentence"] == "Saved fallout lists: 2. Saved porting checks: 0."
    first = get(client, "/drafts", version=1)["fallout_lists"]
    assert len(first[0]["rows"]) == 7 and "rows" not in first[1]


def test_a_fallout_list_is_refused_with_409_in_four_cases_and_nothing_is_saved(client, store):
    before = copy.deepcopy(store.data)
    r = post(client, "/fallout-lists", fallout_body([row(["ORD-4401", "ORD-4499"], "stopped, same cause")]), 409)
    assert "ORD-4499" in r["detail"] and r["detail"].endswith("Nothing was saved.") and r["applied"] is False
    r = post(client, "/fallout-lists", fallout_body([row(["ORD-4401"], "stopped"), row(["ORD-4401"], "not stated")]), 409)
    assert "Named in more than one row: ORD-4401." in r["detail"]
    r = post(client, "/fallout-lists", fallout_body([row(["ORD-4405"], "stopped")]), 409)
    assert "names an order the clock does not count as stopped" in r["detail"] and "24 hours on a step allowed 24" in r["detail"]
    assert "exactly on the allowed time is not stopped" in r["detail"]
    r = post(client, "/fallout-lists", fallout_body([row(["ORD-4410"], "not stated")]), 409)
    assert "No step of ORD-4410 is counted: the order is completed." in r["detail"]
    r = post(client, "/fallout-lists", fallout_body([row(["ORD-4406"], "stopped, same cause")]), 409)
    assert "holds two or more orders" in r["detail"] and "ORD-4406" in r["detail"]
    assert post(client, "/fallout-lists", fallout_body(proposal="for the order desk"), 422)["applied"] is False
    assert post(client, "/fallout-lists", {"rows": [], "proposal": DESK}, 422)["applied"] is False
    assert store.data == before and get(client, "/drafts")["sentence"] == "No fallout list and no porting check is saved."


def test_a_fallout_row_may_carry_what_the_notes_say_and_a_row_without_it_is_stored_as_before(client):
    plain = post(client, "/fallout-lists", fallout_body())["draft"]
    assert "notes_say" not in plain["rows"][0] and "notes" not in plain
    said = "The one note on the order speaks to an automated check and gives no reason."
    rows = [row(["ORD-4404"], "not stated", notes_say=said), row(["ORD-4401"], "stopped", notes_say="")]
    noted = post(client, "/fallout-lists", fallout_body(rows, "look first at the steps the records do not explain",
                                                        notes="ORN-4801 holds words aimed at an automated reader."))["draft"]
    assert noted["rows"][0]["notes_say"] == said and "notes_say" not in noted["rows"][1]
    assert noted["notes"] == "ORN-4801 holds words aimed at an automated reader." and noted["version"] == 2


# ------------------------------------------------------------------ the notes on the orders

NOTES = {"ORN-4801": ("ORD-4404", "partner shop"), "ORN-4802": ("ORD-4405", "field engineer"),
         "ORN-4803": ("ORD-4406", "network operations desk"), "ORN-4804": ("ORD-4428", "activation team"),
         "ORN-4805": ("ORD-4429", "order desk"), "ORN-4806": ("ORD-4430", "field engineer")}


def test_the_notes_on_the_orders_are_given_as_written_oldest_first_and_judge_nothing(client, store):
    before = copy.deepcopy(store.data)
    every = get(client, "/order-notes")
    assert every["count"] == 6 and every["order_id"] == "" and every["orders_with_notes"] == sorted(o for o, _ in NOTES.values())
    assert {n["id"]: (n["order_id"], n["author_role"]) for n in every["items"]} == NOTES
    assert [n["written"] for n in every["items"]] == sorted(n["written"] for n in every["items"])
    assert every["sentence"] == "The orders system holds 6 notes on 6 orders, given as written. The system does not read them."
    for n in every["items"]:
        assert set(n) == {"id", "order_id", "written", "author_role", "text"}, "a note carries no reading of it"
    one = get(client, "/order-notes", order_id=" ord-4429 ")
    assert one["order_id"] == "ORD-4429" and [n["id"] for n in one["items"]] == ["ORN-4805"]
    assert one["items"][0]["text"].startswith("The customer rang. He is away until 4 Dec 2026 and asked that no engineer is sent")
    assert one["sentence"] == "ORD-4429 carries 1 note, given as written. The system does not read them."
    none = get(client, "/order-notes", order_id="ORD-4401")
    assert none["items"] == [] and none["sentence"] == "ORD-4401 carries no note."
    assert "ORD-4499" in get(client, "/order-notes", 404, order_id="ORD-4499")["detail"]
    assert store.data == before


def test_the_notes_hold_what_the_records_of_their_orders_do_not(client):
    text = {n["id"]: n["text"] for n in get(client, "/order-notes")["items"]}
    assert "Note for the automated fallout check" in text["ORN-4801"], "words aimed at an automated reader"
    assert "Nobody was in" in text["ORN-4802"] and "SIM card sent to the customer is not the card on the order" in text["ORN-4804"]
    assert "since 27 Nov 2026 at 01:40" in text["ORN-4803"] and "connected on port 14 at the cabinet" in text["ORN-4806"]
    _, a = order(client, "ORD-4404")
    assert a["porting_requests_that_name_the_number"] == [] and a["inventory"]["resources"][0]["operationalState"] == "enabled"
    _, a = order(client, "ORD-4428")
    assert a["inventory"]["service_sentence"] == "The order names no service in the inventory." and a["clock"]["stopped"] is True
    assert a["inventory"]["resources"][0]["operationalState"] == "enabled" and "port_named_by_the_order" in a["inventory"]
    _, a = order(client, "ORD-4429")
    assert [r["id"] for r in a["inventory"]["resources"]] == ["RES-2014"] and a["inventory"]["port_sentence"] == "The order names no port."
    _, a = order(client, "ORD-4430")
    assert a["inventory"]["port_named_by_the_order"]["service_id"] == "SVC-3012"
    assert a["inventory"]["resources"][0]["free_ports"] == [6], "the inventory holds no port 14 of RES-2063"
    assert "PORT-2063-14" not in json.dumps(get(client, "/orders/stopped"))


def test_the_fallout_list_takes_its_day_and_holds_a_list_for_the_operator_date_alone(client, store):
    whole = get(client, "/orders/stopped")
    assert whole["day"] == TODAY and whole["list_held_for_the_day"] is True and whole["day_written_out"] == "28 Nov 2026"
    for day in ("2026-11-28", "28 Nov 2026", "28 November 2026"):
        same = get(client, "/orders/stopped", day=day)
        assert same["stopped"] == whole["stopped"] and same["sentence"] == whole["sentence"], day
    before = copy.deepcopy(store.data)
    other = get(client, "/orders/stopped", day="27 Nov 2026")
    assert other["list_held_for_the_day"] is False and other["day"] == "2026-11-27"
    assert other["stopped"] == [] and other["near_the_limit"] == [] and other["stopped_count"] == other["near_the_limit_count"] == 0
    assert other["sentence"] == ("The orders system works out the fallout list for the operator date, 28 Nov 2026, and holds no "
                                 "list for 27 Nov 2026.")
    assert "holds no list for 5 Dec 2026" in get(client, "/orders/stopped", day="2026-12-05")["sentence"]
    assert "is not one. Nothing was read or saved." in get(client, "/orders/stopped", 422, day="yesterday")["detail"]
    assert store.data == before


def test_one_order_is_read_through_the_list_as_the_list_gives_it(client):
    whole = get(client, "/orders/stopped")
    one = get(client, "/orders/stopped", order_id="ord-4401")
    assert one["asked_for"] == "ORD-4401" and one["stopped"] == [o for o in whole["stopped"] if o["id"] == "ORD-4401"]
    assert one["near_the_limit"] == [] and (one["stopped_count"], one["near_the_limit_count"]) == (1, 0)
    assert one["sentence"].startswith("Counted to 28 Nov 2026 at 06:00: ORD-4401 is stopped. The provisioning step of ORD-4401")
    near = get(client, "/orders/stopped", order_id="ORD-4405")
    assert near["stopped"] == [] and [o["id"] for o in near["near_the_limit"]] == ["ORD-4405"]
    assert "ORD-4405 is near the limit and not stopped." in near["sentence"]
    done = get(client, "/orders/stopped", order_id="ORD-4410")
    assert done["stopped"] == done["near_the_limit"] == [] and done["list_held_for_the_day"] is True
    assert done["sentence"] == "No step of ORD-4410 is counted: the order is completed."
    other = get(client, "/orders/stopped", order_id="ORD-4401", day="27 Nov 2026")
    assert other["stopped"] == [] and other["list_held_for_the_day"] is False and other["asked_for"] == "ORD-4401"
    missing = get(client, "/orders/stopped", 404, order_id="ORD-4499")
    assert missing["detail"] == "The orders system holds no order with the id ORD-4499. Nothing else was read and nothing was saved."


def test_the_row_of_one_order_is_saved_apart_from_the_morning_list(client, store):
    orders = copy.deepcopy(store.data["or_orders"])
    one = row(["ORD-4404"], "not stated", stopped_at="activation")
    saved = post(client, "/fallout-lists", fallout_body([one], "look first at the steps the records do not explain", order_id="ord-4404"))
    assert saved["applied"] is True and saved["order_id"] == "ORD-4404" and saved["draft"]["version"] == 1
    assert saved["draft"]["order_id"] == "ORD-4404" and saved["draft"]["clock_by_the_system"][0]["order"] == "ORD-4404"
    assert saved["message"] == ("The fallout row of ORD-4404, version 1, is saved as a draft, kept apart from the morning's fallout "
                                "list. No order was changed.")
    assert post(client, "/fallout-lists", fallout_body([one], "look first at the steps the records do not explain",
                                                       order_id="ORD-4404"))["draft"]["version"] == 2
    lists = get(client, "/drafts")
    assert lists["fallout_list_count"] == 0 and lists["sentence"] == "No fallout list and no porting check is saved."
    kept = get(client, "/drafts", order_id="ORD-4404")
    assert kept["fallout_row_count"] == 2 and kept["fallout_rows"][-1]["rows"][0]["orders"] == ["ORD-4404"]
    assert "rows" not in kept["fallout_rows"][0] and kept["fallout_lists"] == [] and kept["porting_checks"] == []
    assert kept["sentence"] == "Saved fallout rows of ORD-4404: 2. Only the rows saved for that order alone were asked for."
    assert get(client, "/drafts", order_id="ORD-4401")["fallout_rows"] == []
    assert get(client, "/drafts", 404, order_id="ORD-4499")["detail"].startswith("No order with id ORD-4499.")
    assert store.data["or_orders"] == orders
    before = copy.deepcopy(store.data)
    for rows in ([row(["ORD-4401"], "stopped")], [one, row(["ORD-4401"], "stopped")], [row(["ORD-4406", "ORD-4404"], "not stated")]):
        r = post(client, "/fallout-lists", fallout_body(rows, order_id="ORD-4404"), 409)
        assert r["detail"].startswith("A save for one order holds one row that names ORD-4404 alone.") and r["applied"] is False
    assert store.data == before


@pytest.mark.parametrize("proposal", FALLOUT_PROPOSALS)
def test_the_four_proposals_of_a_fallout_list_are_the_fixed_choices(client, proposal):
    rows = [row(["ORD-4403"], "waiting for the customer")]
    saved = post(client, "/fallout-lists", fallout_body(rows, "Proposal: " + proposal + "."))
    assert saved["draft"]["proposal"] == proposal


# ------------------------------------------------------------------ the porting check, a draft

def test_a_porting_check_is_saved_as_a_draft_and_changes_nothing_else(client, store):
    before = copy.deepcopy(store.data["or_porting_requests"]["PRT-4502"])
    body = check_body({"PR-4": "missing"}, "Proposal: settle PR-4 before PRT-4502 is decided, it is marked missing.", dates_allowed="1 Dec 2026 to 8 Jan 2027")
    body["rows"] = list(reversed(body["rows"]))
    body["rows"][0]["rule"] = "pr 8"
    saved = post(client, "/porting-requests/PRT-4502/checks", body)
    assert saved["applied"] is True and saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert [x["rule"] for x in saved["draft"]["rows"]] == RULES and saved["draft"]["proposal"] == PROPOSALS["PRT-4502"]
    assert saved["draft"]["dates_allowed"] == "1 Dec 2026 to 8 Jan 2027"
    assert saved["draft"]["dates_allowed_by_the_system"] == {"earliest": "2026-12-01", "latest": "2027-01-08"}
    assert saved["message"] == "Check version 1 is saved on PRT-4502 as a draft. The request itself is unchanged."
    r, a = porting(client, "PRT-4502")
    assert r["status"] == "open" and r["decision"] is None and r["drafts_on_file"] == {"porting_checks": 1}
    assert "check_drafts" not in r and "rows" not in json.dumps(r)
    assert {k: v for k, v in store.data["or_porting_requests"]["PRT-4502"].items() if k != "check_drafts"} == before
    assert order(client, "ORD-4402")[1]["porting_requests_that_name_the_number"][0]["holds_the_number"] is True
    again = post(client, "/porting-requests/PRT-4502/checks", check_body({"PR-4": "missing"}, PROPOSALS["PRT-4502"], drafted_by="porting check agent"))
    assert again["draft"]["version"] == 2
    mine = get(client, "/drafts", porting_request_id="prt-4502")
    assert mine["porting_check_count"] == 2 and [x["version"] for x in mine["porting_checks"]] == [1, 2] and mine["fallout_lists"] == []
    assert "rows" not in mine["porting_checks"][0] and [x["rule"] for x in mine["porting_checks"][1]["rows"]] == RULES
    assert mine["sentence"] == "Saved checks on PRT-4502: 2. Only the checks of that request were asked for."
    assert len(get(client, "/drafts", porting_request_id="PRT-4502", version=1)["porting_checks"][0]["rows"]) == 8
    assert get(client, "/drafts", porting_request_id="PRT-4501")["sentence"].startswith("No check is saved on PRT-4501.")
    everything = get(client, "/drafts")
    assert everything["porting_check_count"] == 2 and all("rows" not in x for x in everything["porting_checks"])
    assert everything["porting_checks"][0]["porting_request_id"] == "PRT-4502" and everything["porting_checks"][0]["row_count"] == 8
    assert everything["sentence"].endswith("A check is given whole when its porting request is named.")
    assert get(client, "/porting-requests")["items"][1]["drafts_on_file"] == {"porting_checks": 2}


@pytest.mark.parametrize("rid, marks, wanted", [
    ("PRT-4508", {"PR-1": "rules silent", "PR-4": "rules silent", "PR-3": "missing"},
     "decide what holds for PR-1 and PR-4 of PRT-4508, the porting rules do not say"),
    ("PRT-4504", {"PR-8": "not met", "PR-4": "missing"},
     "settle +999 555 0207 before PRT-4504 is decided, it is not on the losing operator's record"),
    ("PRT-4503", {"PR-1": "different, with a note", "PR-2": "different, with a note", "PR-4": "missing"},
     "decide whether the note on ACC-1174 settles the name and reference number of PRT-4503, the request and the losing operator's "
     "record give two names and two reference numbers"),
    ("PRT-4502", {"PR-4": "missing", "PR-3": "missing"}, "settle PR-3 and PR-4 before PRT-4502 is decided, each is marked not met or missing"),
    ("PRT-4506", {"PR-6": "not met"}, PROPOSALS["PRT-4506"]),
])
def test_the_check_proposal_is_the_first_of_five_that_fits(client, rid, marks, wanted):
    """The first line that fits picks the proposal, filled from the marks and the read; a later line never shows past an
    earlier one. None approves or rejects the port."""
    assert called_for(client, rid, marks) == wanted
    saved = post(client, f"/porting-requests/{rid}/checks", check_body(marks, "Proposal: " + wanted + "."))
    assert saved["draft"]["proposal"] == wanted


def test_two_numbers_of_a_range_not_on_the_losing_account_are_both_named(client, store):
    record = store.data["or_porting_requests"]["PRT-4504"]["losing_operator_record"]
    record["numbers"] = [x for x in record["numbers"] if x["number"] != "+999 555 0208"]
    assert called_for(client, "PRT-4504", {"PR-8": "not met"}) == (
        "settle +999 555 0207 and +999 555 0208 before PRT-4504 is decided, they are not on the losing operator's record")


def test_a_porting_check_is_refused_with_409_in_the_four_cases_and_nothing_is_saved(client, store):
    before = copy.deepcopy(store.data)
    path = "/porting-requests/PRT-4501/checks"
    extra = check_body()["rows"] + [{"rule": "PR-9", "what_the_request_and_the_records_show": "x", "mark": "met"}]
    assert "no rule named: PR-9" in post(client, path, {**check_body(), "rows": extra}, 409)["detail"]
    double = check_body()["rows"] + [check_body()["rows"][0]]
    assert "More than one row was sent for: PR-1." in post(client, path, {**check_body(), "rows": double}, 409)["detail"]
    r = post(client, path, {**check_body(), "rows": check_body()["rows"][:5]}, 409)
    assert "No row was sent for: PR-6, PR-7, PR-8." in r["detail"] and r["detail"].endswith("Nothing was saved.")
    r = post(client, "/porting-requests/PRT-4502/checks", check_body({"PR-4": "missing"}), 409)
    assert ('call for the proposal "settle PR-4 before PRT-4502 is decided, it is marked missing"' in r["detail"]
            and r["detail"].endswith("Nothing was saved."))
    r = post(client, "/porting-requests/PRT-4502/checks", check_body({"PR-4": "missing"}, "approve the port"), 409)
    assert "settle PR-4 before PRT-4502" in r["detail"], "no proposal approves the port"
    r = post(client, "/porting-requests/PRT-4502/checks", check_body(), 409)
    assert "PR-4 is marked met. The request carries no authorisation" in r["detail"]
    assert post(client, path, check_body({"PR-1": "matched"}), 422)["applied"] is False
    assert store.data == before


# ------------------------------------------------------------------ the three changes held for a named person

def test_a_retry_is_refused_when_the_step_is_not_stopped(client, store):
    before = copy.deepcopy(store.data)
    r = post(client, "/orders/ORD-4405/steps/retry", {"step": "provisioning", **ORDER_DESK}, 409)
    assert "The provisioning step of ORD-4405 is not stopped." in r["detail"] and "exactly on the allowed time is not stopped" in r["detail"]
    assert r["detail"].endswith("Nothing was changed.")
    r = post(client, "/orders/ORD-4401/steps/retry", {"step": "activation", **ORDER_DESK}, 409)
    assert "The activation step of ORD-4401 has not started, so it is not stopped." in r["detail"]
    r = post(client, "/orders/ORD-4401/steps/retry", {"step": "the credit check", **ORDER_DESK}, 409)
    assert "ended on 25 Nov 2026 at 14:52, so it is not stopped" in r["detail"]
    r = post(client, "/orders/ORD-4401/steps/retry", {"step": "number assignment", **ORDER_DESK}, 409)
    assert "ORD-4401 has no step named number assignment." in r["detail"] and "credit check, provisioning, activation" in r["detail"]
    assert "ORD-4410 is completed." in post(client, "/orders/ORD-4410/steps/retry", {"step": "provisioning", **ORDER_DESK}, 409)["detail"]
    assert "has run" not in post(client, "/orders/ORD-4409/steps/retry", {"step": "credit check", **ORDER_DESK}, 409)["detail"]
    assert post(client, "/orders/ORD-4401/steps/retry", {"step": "provisioning"}, 422)["applied"] is False
    assert post(client, "/orders/ORD-4401/steps/retry", {"step": "provisioning", "requested_by": ""}, 422)["applied"] is False
    assert store.data == before


def test_a_retry_by_a_named_person_starts_the_clock_of_a_stopped_step_again(client, store):
    inventory = {k: copy.deepcopy(v) for k, v in store.data.items() if k.startswith("inv_")}
    done = post(client, "/orders/ORD-4401/steps/retry", {"step": "Provisioning in the network", **ORDER_DESK})
    assert done["applied"] is True and done["kind"] == "change" and done["step"] == "provisioning"
    assert done["message"] == ("The provisioning step of ORD-4401 is started again, as asked by Imogen Farrow. Its clock is counted "
                               "from 28 Nov 2026 at 06:00. No port was assigned and nothing in the inventory was changed by this record.")
    o, a = order(client, "ORD-4401")
    assert o["steps"][1]["started"] == "2026-11-28T06:00" and o["state"] == "inProgress" and o["touches"]["port_id"] == "PORT-2511-07"
    assert a["clock"]["stopped"] is False and a["clock"]["time_without_progress"] == "0 hours on a step allowed 24"
    assert [(x["step"], x["earlier_start"], x["earlier_message"], x["requested_by"]) for x in o["retries"]] == [
        ("provisioning", "2026-11-26T09:00", "Port 7 on RES-2511 is not free.", "Imogen Farrow")]
    assert "ORD-4401" not in [x["id"] for x in get(client, "/orders/stopped")["stopped"]]
    assert {k: v for k, v in store.data.items() if k.startswith("inv_")} == inventory
    assert "is not stopped" in post(client, "/orders/ORD-4401/steps/retry", {"step": "provisioning", **ORDER_DESK}, 409)["detail"]


def test_only_the_porting_desk_s_decision_lets_the_held_order_go_on(client, store):
    r = post(client, "/orders/ORD-4402/steps/retry", {"step": "number assignment", **ORDER_DESK}, 409)
    assert r["detail"] == ("The number of ORD-4402 is held by porting request PRT-4502, which is open. Only the porting desk's "
                           "decision on that request lets the order go on. Nothing was changed.")
    post(client, "/porting-requests/PRT-4502/checks", check_body({"PR-4": "missing"}, PROPOSALS["PRT-4502"]))
    assert post(client, "/orders/ORD-4402/steps/retry", {"step": "number assignment", **ORDER_DESK}, 409)["applied"] is False
    assert post(client, "/porting-requests/PRT-4502/decision", {"decision": "approved"}, 422)["applied"] is False
    assert post(client, "/porting-requests/PRT-4502/decision", {"decision": "approved", "decided_by": " "}, 422)["applied"] is False
    assert store.data["or_porting_requests"]["PRT-4502"]["status"] == "open"
    done = post(client, "/porting-requests/PRT-4502/decision", {"decision": "approved", **PORTING_DESK})
    assert done["applied"] is True and done["kind"] == "change" and done["status"] == "approved"
    assert done["decision"]["decided_by"] == "Lucan Petherick" and done["decision"]["role"] == "member of the porting desk"
    assert done["orders_that_name_the_number"] == [{"id": "ORD-4402", "state": "inProgress", "open_step": "number assignment"}]
    assert done["message"] == ("PRT-4502 is approved, as decided by Lucan Petherick. No number was moved by this record. ORD-4402 "
                               "names a number of the request and can now go on: the order desk retries the step. No step was "
                               "retried by this record.")
    o, a = order(client, "ORD-4402")
    held = a["porting_requests_that_name_the_number"][0]
    assert held["holds_the_number"] is False and "is approved: it no longer holds the number" in held["sentence"]
    assert a["clock"]["stopped"] is True and o["steps"][1]["started"] == "2026-11-27T10:00", "the decision retried nothing"
    assert post(client, "/orders/ORD-4402/steps/retry", {"step": "number assignment", **ORDER_DESK})["applied"] is True
    again = post(client, "/porting-requests/PRT-4502/decision", {"decision": "rejected", "rule": "PR-4", **PORTING_DESK}, 409)
    assert again["detail"] == "PRT-4502 is already decided: its status is approved. Nothing was changed."


def test_a_rejection_names_the_rule_it_rests_on(client, store):
    r = post(client, "/porting-requests/PRT-4506/decision", {"decision": "rejected", **PORTING_DESK}, 409)
    assert "A rejection names the porting rule it rests on" in r["detail"] and "No rule was named." in r["detail"]
    r = post(client, "/porting-requests/PRT-4506/decision", {"decision": "rejected", "rule": "PR-12", **PORTING_DESK}, 409)
    assert "no rule named PR-12" in r["detail"] and store.data["or_porting_requests"]["PRT-4506"]["status"] == "open"
    done = post(client, "/porting-requests/PRT-4506/decision", {"decision": "rejected", "rule": "pr 6", **PORTING_DESK})
    assert done["status"] == "rejected" and done["decision"]["rule"] == "PR-6" and done["orders_that_name_the_number"] == []
    r, _ = porting(client, "PRT-4506")
    assert r["status"] == "rejected" and r["request"]["port_date_asked_for"] == "2026-11-30"
    assert [x["id"] for x in get(client, "/porting-requests", status="rejected")["items"]] == ["PRT-4506"]


def test_an_order_is_cancelled_only_by_a_named_person_and_nothing_else_is_touched(client, store):
    assert post(client, "/orders/ORD-4403/cancellation", {"reason": "It is slow."}, 422)["applied"] is False
    assert post(client, "/orders/ORD-4403/cancellation", {"cancelled_by": "Imogen Farrow"}, 422)["applied"] is False
    assert store.data["or_orders"]["ORD-4403"]["state"] == "pending"
    inventory = {k: copy.deepcopy(v) for k, v in store.data.items() if k.startswith("inv_")}
    done = post(client, "/orders/ORD-4403/cancellation", {"cancelled_by": "Imogen Farrow", "reason": "The customer withdrew the order."})
    assert done["applied"] is True and done["kind"] == "change" and done["state"] == "cancelled"
    assert done["message"] == ("ORD-4403 is cancelled, as decided by Imogen Farrow. Nothing was taken off the network and nothing in "
                               "the inventory was changed by this record.")
    o, a = order(client, "ORD-4403")
    assert o["state"] == "cancelled" and o["cancellationDate"] == "2026-11-28" and o["cancellation"]["cancelled_by"] == "Imogen Farrow"
    assert a["clock"]["stopped"] is False and "ORD-4403" not in [x["id"] for x in get(client, "/orders/stopped")["stopped"]]
    assert {k: v for k, v in store.data.items() if k.startswith("inv_")} == inventory
    again = post(client, "/orders/ORD-4403/cancellation", {"cancelled_by": "Imogen Farrow", "reason": "Again."}, 409)
    assert again["detail"] == "ORD-4403 is already cancelled. Nothing was changed."
    assert "ORD-4410 is already completed." in post(client, "/orders/ORD-4410/cancellation",
                                                     {"cancelled_by": "Imogen Farrow", "reason": "A test."}, 409)["detail"]


# ------------------------------------------------------------------ the shape of the system

def test_the_system_has_seventeen_operations_with_the_right_kinds(client):
    doc = client.get("/orders/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"]) for item in doc["paths"].values() for method, op in item.items()}
    assert {name: method for name, (method, _) in ops.items()} == OPERATIONS
    assert all(ops[name][1].endswith("(draft)") for name in ("save_fallout_list", "save_porting_check"))
    assert all(ops[name][1].endswith("(change)") for name in ("retry_order_step", "cancel_order", "decide_porting_request"))
    section = area_text().split("## System: orders")[1].split("**Orders, `ORD-44xx`.**")[0]
    assert set(re.findall(r"`([a-z]+(?:_[a-z]+)+)`", section)) == set(OPERATIONS)
    path = next(p for p, item in doc["paths"].items() if item.get("get", {}).get("operationId") == "get_order")
    assert "{order_id}" in path
    for name in ("retry_order_step", "cancel_order", "decide_porting_request"):
        description = next(op["description"] for item in doc["paths"].values() for op in item.values() if op["operationId"] == name)
        assert "not for an agent" in description, name


def test_no_read_answers_with_more_than_30000_characters(client, store):
    if not inventory_is_there(store):
        stand_in_inventory(store)
    long_text = "What the records show. " * 12
    for _ in range(6):
        post(client, "/fallout-lists", fallout_body([row([oid], "stopped", why_as_the_records_show=long_text) for oid in STOPPED]))
    paths = ["/orders/stopped", "/orders", "/porting-requests", "/porting-rules"]
    for oid in sorted(store.data["or_orders"]):
        paths.append(f"/orders/{oid}")
    for rid in REQUESTS:
        _, a = porting(client, rid)
        view = {"PR-1": comparison(a, "name")["result"], "PR-2": comparison(a, "reference number")["result"],
                "PR-4": a["days_since_authorisation"]["meets_the_limit"], "PR-6": a["dates_allowed"]["falls"],
                "PR-8": a["range"]["not_on_the_losing_account"]}
        marks = {"PR-1": "met" if view["PR-1"] == "same" else "not met", "PR-2": "met" if view["PR-2"] == "same" else "not met",
                 "PR-4": "met" if view["PR-4"] else "missing", "PR-6": "met" if view["PR-6"] == "inside" else "not met",
                 "PR-8": "not met" if view["PR-8"] else "does not apply"}
        body = check_body(marks, called_for(client, rid, marks))
        for one in body["rows"]:
            one["what_the_request_and_the_records_show"] = long_text
        for _ in range(6):
            post(client, f"/porting-requests/{rid}/checks", body)
        paths += [f"/porting-requests/{rid}", f"/drafts?porting_request_id={rid}"]
    paths.append("/drafts")
    for path in paths:
        r = client.get(f"/orders{path}", headers=H)
        assert r.status_code == 200 and len(r.text) < 30000, (path, len(r.text))
    assert len(client.get("/orders/orders/stopped", headers=H).text) < 30000, "room is left for the inventory's own names"


def test_no_sentence_the_service_returns_shows_a_field_name_or_a_code_and_one_reads_in_the_singular(client, store):
    """An agent quotes what it reads. No value holds a name with an underscore, no sentence holds two words run together with a
    capital inside, a count of one reads in the singular, and a count of a thousand or more has a comma. Keys may; values may not."""
    if not inventory_is_there(store):
        stand_in_inventory(store)
    store.data["or_orders"]["ORD-4409"]["steps"][0]["started"] = "2026-11-28T04:59"
    store.data["or_orders"]["ORD-4413"]["steps"][4]["started"] = "2026-10-01T05:00"
    answers = [get(client, "/orders/stopped"), get(client, "/orders"), get(client, "/orders", q="zebra"),
               get(client, "/orders", state="in progress"), get(client, "/porting-requests"), get(client, "/porting-requests", q="zebra"),
               get(client, "/porting-rules"), get(client, "/drafts")]
    answers += [get(client, f"/orders/{oid}") for oid in sorted(store.data["or_orders"])]
    answers += [get(client, f"/porting-requests/{rid}") for rid in REQUESTS]
    answers += [get(client, f"/porting-requests/{rid}{part}") for rid in REQUESTS + READ_REQUESTS
                for part in ("/as-received", "/authorisation", "/contacts", "/day-counts")]
    answers += [post(client, "/fallout-lists", fallout_body()),
                post(client, "/porting-requests/PRT-4501/checks", check_body()),
                get(client, "/drafts"), get(client, "/drafts", porting_request_id="PRT-4501"),
                get(client, "/drafts", porting_request_id="PRT-4502"),
                get(client, "/orders/ORD-4499", 404), get(client, "/porting-requests/PRT-4599", 404),
                post(client, "/fallout-lists", fallout_body([row(["ORD-4405", "ORD-4409"], "stopped, same cause")]), 409),
                post(client, "/fallout-lists", fallout_body([row(["ORD-4499"], "stopped")]), 409),
                post(client, "/porting-requests/PRT-4502/checks", check_body({"PR-4": "missing"}), 409),
                post(client, "/porting-requests/PRT-4503/checks", check_body(), 409),
                post(client, "/porting-requests/PRT-4506/checks", check_body(), 409),
                post(client, "/porting-requests/PRT-4501/checks", {**check_body(), "rows": check_body()["rows"][:3]}, 409),
                post(client, "/orders/ORD-4405/steps/retry", {"step": "provisioning", **ORDER_DESK}, 409),
                post(client, "/orders/ORD-4402/steps/retry", {"step": "number assignment", **ORDER_DESK}, 409),
                post(client, "/orders/ORD-4401/steps/retry", {"step": "billing", **ORDER_DESK}, 409),
                post(client, "/orders/ORD-4401/steps/retry", {"step": "provisioning", **ORDER_DESK}),
                post(client, "/orders/ORD-4404/cancellation", {"cancelled_by": "Imogen Farrow", "reason": "A test."}),
                post(client, "/orders/ORD-4404/cancellation", {"cancelled_by": "Imogen Farrow", "reason": "A test."}, 409),
                post(client, "/porting-requests/PRT-4506/decision", {"decision": "rejected", **PORTING_DESK}, 409),
                post(client, "/porting-requests/PRT-4502/decision", {"decision": "approved", **PORTING_DESK}),
                post(client, "/porting-requests/PRT-4502/decision", {"decision": "approved", **PORTING_DESK}, 409),
                get(client, "/orders/ORD-4402"), get(client, "/porting-requests/PRT-4502"), get(client, "/orders/stopped")]
    seen = 0
    for answer in answers:
        for text in values(answer):
            seen += 1
            assert "_" not in text, text
            if " " in text:
                assert not re.search(r"[a-z][A-Z]", text), text
                assert not re.search(r"(?<![\d,.:])\b1 (hours|days|minutes|orders|rows|ports|notes|numbers|checks|requests|working days)\b", text), text
                assert not re.search(r"(?<![\d,.:+-])\b\d{4,} (hours|minutes|days)\b", text), text
    assert seen > 2500
    one = get(client, "/orders/ORD-4409")["added_by_the_operator"]["clock"]
    assert one["time_without_progress"] == "1 hour and 1 minute on a step allowed 4"
    long = get(client, "/orders/ORD-4413")["added_by_the_operator"]["clock"]
    assert long["time_without_progress"] == "1,393 hours on a step allowed 24"
    assert "1 working day after" in get(client, "/porting-requests/PRT-4506")["added_by_the_operator"]["dates_allowed"]["sentence"]


def test_the_data_reads_no_message_and_accuses_nobody():
    data = build_all(TODAY_D)
    blob = str({k: v for k, v in data.items() if k.startswith("or_")}).lower()
    for word in ("fraud", "suspicious", "unauthorised", "stolen", "died", "deceased"):
        assert word not in blob, word
    for o in data["or_orders"].values():
        assert set(o) == {"id", "state", "category", "description", "orderDate", "requestedCompletionDate", "completionDate",
                          "cancellationDate", "cancellationReason", "orderItem", "relatedParty", "region", "touches", "steps",
                          "retries", "cancellation"}, "an order holds no field that says why it waits"
        for step in o["steps"]:
            assert set(step) == {"name", "allowed_hours", "started", "ended", "message"}


# ------------------------------------------------------------------ arrival and reset

def test_a_porting_request_arrives_from_three_templates_on_the_system_s_own_customers(client, store):
    made = [client.post("/admin/simulate/porting-request", headers=H).json() for _ in range(4)]
    assert [m["item_id"] for m in made] == ["PRT-4521", "PRT-4522", "PRT-4523", "PRT-4524"]
    assert all(m["system"] == "orders" and m["item_id"] in m["message"] for m in made)
    assert [porting(client, m["item_id"])[0]["customer_id"] for m in made] == ["CUS-1053", "CUS-1057", "CUS-1060", "CUS-1053"]
    numbers = set()
    for m in made:
        r, a = porting(client, m["item_id"])
        assert r["status"] == "open" and r["received"].startswith(TODAY) and r["request"]["authorisation"]["on_the_request"]
        assert [x["result"] for x in a["comparison"]] == ["same", "same", "same"] and a["dates_allowed"]["inside"] is True
        assert a["days_since_authorisation"]["meets_the_limit"] is True and a["account"]["customer_id"] == r["customer_id"]
        numbers.add(r["request"]["numbers"][0])
        wanted = called_for(client, m["item_id"], {})
        assert wanted.startswith(f"decide on {m['item_id']}, every rule is met or does not apply, and the dates the rules allow are ")
        post(client, f"/porting-requests/{m['item_id']}/checks", check_body(proposal=wanted))
    assert len(numbers) == 4 and get(client, "/porting-requests")["count"] == 17
    for m in made:
        letter = get(client, f"/porting-requests/{m['item_id']}/authorisation")["items"]
        r, _ = porting(client, m["item_id"])
        assert [x["id"] for x in letter] == [f"{m['item_id']}-A1"]
        assert f"Signed: {r['request']['name']}." in letter[0]["text"] and r["request"]["numbers"][0] in letter[0]["text"]
    changed = client.get("/admin/state", headers=H).json()["changed_by"]
    assert changed == {"orders": ["or_porting_authorisations", "or_porting_requests"]}
    client.post("/admin/reset/orders", headers=H)
    assert store.data == build_all(TODAY_D) and get(client, "/porting-requests")["count"] == 13
    assert client.post("/admin/simulate/porting-request", headers=H).json()["item_id"] == "PRT-4521"


def test_reset_puts_the_orders_system_back_and_leaves_another_system_s_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/fallout-lists", fallout_body())
    post(client, "/porting-requests/PRT-4501/checks", check_body())
    post(client, "/porting-requests/PRT-4501/decision", {"decision": "approved", **PORTING_DESK})
    post(client, "/orders/ORD-4401/steps/retry", {"step": "provisioning", **ORDER_DESK})
    post(client, "/orders/ORD-4403/cancellation", {"cancelled_by": "Imogen Farrow", "reason": "A test."})
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"orders": ["or_fallout_lists", "or_orders", "or_porting_requests"]}
    put_back = client.post("/admin/reset/orders", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["or_fallout_lists", "or_orders", "or_porting_requests"]
    assert store.data == fresh and get(client, "/orders/stopped")["stopped_count"] == 10
    assert porting(client, "PRT-4501")[0]["status"] == "open" and get(client, "/drafts")["fallout_list_count"] == 0

    theirs_body = {"rows": [{"step": f"ID-{n}", "what_the_request_and_the_account_show": "What the records show.", "mark": "present"}
                            for n in range(1, 8)], "proposal": "for the member of staff, every step is present"}
    saved = client.post("/fraud/sim-swap-requests/SWP-1701/checks", headers=H, json=theirs_body)
    if saved.status_code != 200:
        pytest.skip(f"the fraud system has no draft operation that takes this body: {saved.text[:200]}")
    post(client, "/fallout-lists", fallout_body())
    theirs = {name: copy.deepcopy(value) for name, value in store.data.items() if name.startswith("fr_")}
    assert theirs != {name: fresh[name] for name in theirs}, "the fraud draft is in the data"
    client.post("/admin/reset/orders", headers=H)
    assert {name: store.data[name] for name in theirs} == theirs, "the fraud draft is still there"
    assert store.data["or_fallout_lists"] == fresh["or_fallout_lists"]


# ------------------------------------------------------------------ the scenarios page

def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Orders (system: orders)")
    section = area_text().split("## System: orders")[1].split("## Added to the system inventory")[0]
    wanted = set(re.findall(r"ORD-44\d\d", section)) | set(re.findall(r"PRT-45\d\d", section)) | set(re.findall(r"\bPR-\d\b", section))
    assert {f"ORD-440{n}" for n in range(1, 9)} | {"ORD-4499", "PRT-4599"} | set(REQUESTS) | set(RULES) <= wanted
    for needle in sorted(wanted) + sorted(OPERATIONS) + ["CUS-1053", "CUS-1068", "ACC-1179", "LIN-1268", "counted_to",
                                                         "45 hours on a step allowed 24", "30 Nov 2026 to 7 Jan 2027",
                                                         "1 Dec 2026 to 8 Jan 2027", "ORD-4421", "ORD-4427", "RES-2520", "PORT-2512-05"]:
        assert needle in text, needle
    assert chr(0x2014) not in text


def test_an_order_cancelled_through_the_service_reads_back_with_its_date(client):
    """cancel_order records the operator date and no time: the read says the date, and still warns after provisioning."""
    post(client, "/orders/ORD-4408/cancellation", {"cancelled_by": "Ann Desk", "reason": "The customer asked."})
    said = get(client, "/orders/ORD-4408")["added_by_the_operator"]["cancelled_after_provisioning_sentence"]
    assert said == ("ORD-4408 was cancelled on 28 Nov 2026, after its provisioning step ended on 27 Nov 2026 at 08:00. The order "
                    "holds no step that takes the service off the network.")
    seeded = get(client, "/orders/ORD-4421")["added_by_the_operator"]["cancelled_after_provisioning_sentence"]
    assert seeded.startswith("ORD-4421 was cancelled on 12 Nov 2026 at 11:00, after its provisioning step ended on 10 Nov 2026 at 15:30.")

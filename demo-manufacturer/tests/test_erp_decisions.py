"""The changes named staff make in the ERP: a production order released with its components reserved, an exception message
acted on, and the change board's decision on an engineering change. Every case of the pages, allowed and refused, on the
date of the pages and on dates to the end of 2028."""
import copy
from datetime import date
from pathlib import Path

import pytest

from cases_erp import CASES
from conftest import H, TODAY, client_on
from manufacturer_demo.seed_common import d_ago, d_ahead, long_date

DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-04-01", "2027-06-20", "2027-10-12", "2027-12-31", "2028-01-01",
        "2028-02-28", "2028-02-29", "2028-03-01", "2028-04-02", "2028-11-30", "2028-12-31"]
RELEASE = "for the production planner, ready to release"
HOLD = "for the production planner, hold: not ready"
AFFECTED = "for the change board, orders and stock affected to decide"
ANSWERS_6101 = ("order PRO-7110", "order PRO-7106", "stock ITM-2207", "purchase order POR-6201")
CHANGES = [
    ("/production-orders/PRO-7101/release", {"released_by": "EMP-401", "draft_version": 1}),
    ("/exception-messages/PEX-7711/action", {"acted_by": "EMP-401", "action": "pull in"}),
    ("/engineering-changes/ECN-6102/decision", {"decided_by": "EMP-416", "draft_version": 1, "decision": "approve"}),
]


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def check(client, path):
    return get(client, f"{path}/check")["added_by_the_company"]


def held(client):
    """The data as the service holds it. TestClient(app).app is the app, on any date."""
    return client.app.state.ctx.store.data


def draft(client, record_id, proposal=None):
    """Save the check of an order or a change as an agent would, or with another proposal. Gives its version."""
    path, saves, mark = {"PRO": (f"/production-orders/{record_id}", "readiness-checks", "ready"),
                         "ECN": (f"/engineering-changes/{record_id}", "reviews", "recorded")}[record_id[:3]]
    r = client.post(f"/erp{path}/{saves}", headers=H, json={
        "rows": [{"point": "first", "what_the_records_show": "as the system gives it", "mark": mark}],
        "proposal": proposal or check(client, path)["proposal_the_rules_give"]})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def release(client, order_id, by="EMP-401", version=None):
    return client.post(f"/erp/production-orders/{order_id}/release", headers=H, json={
        "released_by": by, "draft_version": draft(client, order_id) if version is None else version})


def act(client, message_id, action, by="EMP-401", **more):
    return client.post(f"/erp/exception-messages/{message_id}/action", headers=H, json={"acted_by": by, "action": action, **more})


def decide(client, change_id, decision="approve", answers=(), by="EMP-416", version=None, reason=""):
    return client.post(f"/erp/engineering-changes/{change_id}/decision", headers=H, json={
        "decision": decision, "decided_by": by, "draft_version": draft(client, change_id) if version is None else version,
        "row_answers": [{"item": a, "answer": f"what happens to {a}"} for a in answers], "reason": reason})


def refused(client, call, *args, says=(), end="Nothing was changed.", **kw):
    """The change is refused with 409, says why, and leaves the data as it was."""
    if args and args[0][:3] in ("PRO", "ECN") and "version" not in kw:
        kw["version"] = draft(client, args[0])
    before = copy.deepcopy(held(client))
    r = call(client, *args, **kw)
    assert r.status_code == 409, r.text
    detail = r.json()["detail"]
    assert detail.endswith(end) and r.json()["applied"] is False
    for words in ([says] if isinstance(says, str) else says):
        assert words in detail, detail
    assert held(client) == before
    return detail


def not_released(client, *args, **kw):
    return refused(client, release, *args, end="Nothing was released.", **kw)


def material(client, order_id, item_id):
    return next(r for r in check(client, f"/production-orders/{order_id}")["check_rows"] if r["item"] == f"material {item_id}")


def sets_changed(client):
    return client.get("/admin/changes", headers=H).json()["record_sets"]


# ------------------------------------------------------------ the cases of the pages, on any date

def orders_released(client, day):
    today = date.fromisoformat(day)
    not_released(client, "PRO-7102", says=("material ITM-2214 short", "short by 4", "(DR-12)"))
    not_released(client, "PRO-7103", says=("tooling TL-605 not ready", "(DR-12)"))
    not_released(client, "PRO-7104", by="EMP-402", says=("routing not ready", "in draft", "(DR-12)"))
    not_released(client, "PRO-7105", says=("labour OP-20 not ready", "(DR-12)"))
    not_released(client, "PRO-7106", says=("3 rows not ready", "no roster is published", "(DR-12)"))
    not_released(client, "PRO-7207", says=("holds no stock record", "(DR-12)"))
    not_released(client, "PRO-7110", says=("PRO-7110 is in progress", "(DR-12)"))
    not_released(client, "PRO-7101", by="EMP-402", says=("works at PLT-2", "(DR-1)"))
    assert client.post("/admin/simulate/order-planned", headers=H).json()["item_id"] == "PRO-7170"
    assert check(client, "/production-orders/PRO-7170")["proposal_the_rules_give"] == RELEASE
    r = release(client, "PRO-7101")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["order_id"] == "PRO-7101" and body["status"] == "released"
    assert body["release"] == {"draft_version": 2, "by": "EMP-401", "on": day}  # version 1 is the draft of the refusal above
    assert [(x["item_id"], x["quantity"]) for x in body["reservations"]] == [
        ("ITM-2201", 20), ("ITM-2202", 20), ("ITM-2203", 20), ("ITM-2204", 20), ("ITM-2205", 40), ("ITM-2206", 20), ("ITM-2207", 20)]
    assert [(x["order_id"], x["item_id"], x["short_by"], x["next_purchase_order"], x["next_due"])
            for x in body["orders_left_short"]] == [
        ("PRO-7105", "ITM-2207", 8, "POR-6201", d_ahead(today, 7)), ("PRO-7170", "ITM-2207", 10, "POR-6201", d_ahead(today, 7)),
        ("PRO-7106", "ITM-2207", 5, "POR-6201", d_ahead(today, 7))]
    not_released(client, "PRO-7170", says=("material ITM-2207 short", "20 reserved for PRO-7101", "short by 10", "(DR-12)"))
    not_released(client, "PRO-7101", says=("already recorded on PRO-7101, by EMP-401 Odette Varnell", "(DR-2)"))
    r = release(client, "PRO-7202")
    assert r.status_code == 200 and [(x["order_id"], x["short_by"]) for x in r.json()["orders_left_short"]] == [("PRO-7203", 7)]


def messages_acted_on(client, day):
    today = date.fromisoformat(day)
    refused(client, act, "PEX-7711", "pull in", by="EMP-402", says=("works at PLT-2", "(DR-1)"))
    refused(client, act, "PEX-7711", "push out", says=("asks for pull in, not push out", "(DR-13)"))
    refused(client, act, "PEX-7711", "pull in", new_due=d_ahead(today, 5), says=("only to a past due order", "(DR-13)"))
    for message, action, by, why in [
            ("PEX-7731", "pull in", "EMP-401", "does not stand"), ("PEX-7732", "cancel", "EMP-401", "POR-6316 is cancelled"),
            ("PEX-7741", "push out", "EMP-402", "holds no order POR-6399"),
            ("PEX-7742", "pull in", "EMP-402", "holds no stock record for ITM-2466")]:
        refused(client, act, message, action, by=by, says=(why, "(DR-13)"))
    refused(client, act, "PEX-7751", "new due day", new_due=d_ahead(today, 3), says=("does not stand", long_date(day)))
    refused(client, act, "PEX-7722", "new due day", by="EMP-402", says=("no new due day is given", "(DR-13)"))
    refused(client, act, "PEX-7722", "new due day", by="EMP-402", new_due=d_ago(today, 1),
            says=("before the company date", "(DR-13)"))
    for message, action, by, more, order, holds in [
            ("PEX-7711", "pull in", "EMP-401", {}, "POR-6311", ("open", d_ahead(today, 4))),
            ("PEX-7712", "push out", "EMP-401", {}, "POR-6312", ("open", d_ahead(today, 15))),
            ("PEX-7752", "pull in", "EMP-401", {}, "POR-6319", ("open", d_ahead(today, 2))),
            ("PEX-7721", "cancel", "EMP-402", {}, "POR-6313", ("cancelled", d_ahead(today, 9))),
            ("PEX-7722", "new due day", "EMP-402", {"new_due": d_ahead(today, 4)}, "POR-6314", ("open", d_ahead(today, 4)))]:
        r = act(client, message, action, by=by, **more)
        assert r.status_code == 200, r.text
        now = next(p for p in get(client, "/purchase-orders")["items"] if p["id"] == order)
        assert (now["status"], now["due"]) == holds and r.json()["purchase_order"] == now
        refused(client, act, message, action, by=by, says=(f"already recorded on {message}", "(DR-2)"), **more)
    for run in ("MPR-7701", "MPR-7702", "MPR-7705"):
        assert set(check(client, f"/planning-runs/{run}")["standing_by_row"].values()) == {"settled"}


def changes_decided(client, day):
    refused(client, decide, "ECN-6102", by="EMP-406", says=("EMP-406 Halvard Penn is quality engineer", "(DR-1)"))
    r = decide(client, "ECN-6102")
    assert r.status_code == 200 and r.json()["status"] == "approved" and r.json()["board_decision"]["row_answers"] == []
    refused(client, decide, "ECN-6103", says=("2 rows are left without an answer: order PRO-7104 and order PRO-7111", "(DR-16)"))
    assert decide(client, "ECN-6103", answers=("PRO-7104", "PRO-7111")).status_code == 200
    refused(client, decide, "ECN-6101", answers=ANSWERS_6101[:3], says="1 row is left without an answer: purchase order POR-6201")
    refused(client, decide, "ECN-6101", answers=ANSWERS_6101 + ("order PRO-7101",), says='"order PRO-7101" is not a row')
    r = decide(client, "ECN-6101", answers=ANSWERS_6101)
    assert r.status_code == 200 and [a["item"] for a in r.json()["board_decision"]["row_answers"]] == list(ANSWERS_6101)
    refused(client, decide, "ECN-6104", answers=("stock ITM-2214",),
            says=("ITM-2215", "part approval submitted", "(DR-16, AS-1)"))
    refused(client, decide, "ECN-6105", says=("no effectivity date", "(DR-16)"))
    refused(client, decide, "ECN-6105", "reject", says=("No reason is given", "(DR-16)"))
    r = decide(client, "ECN-6105", "reject", reason="No day is set for it.")
    assert r.status_code == 200 and r.json()["board_decision"] == {
        "decision": "reject", "draft_version": 3, "row_answers": [], "reason": "No day is set for it.", "by": "EMP-416", "on": day}
    refused(client, decide, "ECN-6105", says=("already recorded on ECN-6105", "(DR-2)"))


@pytest.mark.parametrize("day", [TODAY, *DAYS])
def test_every_case_of_the_pages_holds_on_any_date(day):
    with client_on(day) as client:
        orders_released(client, day)
        messages_acted_on(client, day)
        changes_decided(client, day)


# ------------------------------------------------------------ releasing an order

def test_a_release_changes_the_order_and_the_reservations_only(client):
    assert get(client, "/reservations") == {"demo_data": True, "count": 0, "items": [], "sentence": "No component is reserved."}
    release(client, "PRO-7101")
    found = sets_changed(client)
    assert set(found) == {"erp_production_orders", "erp_reservations"}
    assert found["erp_production_orders"]["changed"] == {"PRO-7101": ["readiness_drafts", "release", "status"]}
    assert found["erp_reservations"]["added"] == [f"RSV-{n}" for n in range(9401, 9408)]
    order = get(client, "/production-orders/PRO-7101")
    assert order["status"] == "released" and order["release"]["by"] == "EMP-401"
    assert "PRO-7101" in [o["id"] for o in get(client, "/production-orders?status=released")["items"]]
    one = get(client, "/reservations?order_id=pro-7101&item_id=itm-2207")
    assert one["sentence"] == "1 reservation for PRO-7101 of ITM-2207."
    assert one["items"] == [{"id": "RSV-9407", "order_id": "PRO-7101", "item_id": "ITM-2207", "quantity": 20, "by": "EMP-401",
                             "on": TODAY}]
    assert get(client, "/reservations?order_id=PRO-7102")["sentence"] == "No component is reserved for PRO-7102."


def test_of_two_ready_orders_the_first_released_goes(client):
    client.post("/admin/simulate/order-planned", headers=H)
    saved = draft(client, "PRO-7101")
    assert release(client, "PRO-7170").status_code == 200
    not_released(client, "PRO-7101", version=saved, says=("10 reserved for PRO-7170 (DR-12), 10 available; short by 10", "(DR-12)"))


def test_a_reservation_counts_for_every_order_but_its_own(client):
    before = material(client, "PRO-7101", "ITM-2207")
    release(client, "PRO-7101")
    assert material(client, "PRO-7101", "ITM-2207") == before
    after = check(client, "/production-orders/PRO-7101")
    assert after["decides"] == ("The order is released, by EMP-401 Odette Varnell on 30 Nov 2026, and its components are "
                                "reserved for it.")
    row = material(client, "PRO-7105", "ITM-2207")
    assert row["facts"] == {"needed": 8, "available": 0, "reserved": 20, "short_by": 8} and row["standing"] == "short"
    assert "15 allocated to other orders, 20 reserved for PRO-7101 (DR-12), 0 available; short by 8." in row["sentence"]
    bearings = material(client, "PRO-7102", "ITM-2205")
    assert bearings["standing"] == "ready" and bearings["facts"]["available"] == 50
    stock = check(client, "/alternate-proposals/ALT-8101")["check_rows"][-1]
    assert stock["sentence"].startswith("ITM-2207 Casing gasket, CP-40 35 on hand, 15 allocated, 20 reserved for PRO-7101 (DR-12); ")


def test_exactly_the_quantity_left_is_enough_and_one_more_is_not(client, store):
    release(client, "PRO-7101")
    client.post("/admin/simulate/order-planned", headers=H)
    store.data["erp_stock"]["STK-2207"]["on_hand"] = 44
    not_released(client, "PRO-7170", says="short by 1")
    store.data["erp_stock"]["STK-2207"]["on_hand"] = 45
    r = release(client, "PRO-7170")
    assert r.status_code == 200
    row = material(client, "PRO-7105", "ITM-2207")
    assert row["facts"]["reserved"] == 30 and "30 reserved for PRO-7101 and PRO-7170 (DR-12)" in row["sentence"]


def test_an_order_in_the_outlook_is_counted_once_and_another_order_takes_from_the_stock(client, store):
    before = check(client, "/planning-groups/PLG-6102")["check_rows"]
    assert release(client, "PRO-7202").status_code == 200
    assert check(client, "/planning-groups/PLG-6102")["check_rows"] == before
    store.data["erp_reservations"]["RSV-1"] = {"id": "RSV-1", "order_id": "PRO-7208", "item_id": "ITM-2453", "quantity": 16,
                                              "by": "EMP-401", "on": TODAY}
    row = check(client, "/planning-groups/PLG-6102")["check_rows"][0]
    assert row["standing"] == "short" and row["facts"]["held_up"] == ["PRO-7202"]
    assert "22 on hand, 4 allocated, 16 reserved for PRO-7208 (DR-12), 2 available" in row["sentence"]


def test_a_release_rests_on_a_saved_check_that_still_holds(client):
    not_released(client, "PRO-7101", version=1, says=("no readiness check with version 1, none saved", "(DR-3)"))
    assert draft(client, "PRO-7101", HOLD) == 1
    not_released(client, "PRO-7101", version=1, says=(HOLD, RELEASE, "(DR-3)"))
    assert draft(client, "PRO-7102", RELEASE) == 1
    not_released(client, "PRO-7102", version=1, says="short by 4")
    draft(client, "PRO-7101")
    assert release(client, "PRO-7101", version=2).status_code == 200


def test_another_planner_of_the_same_plant_does_not_release_the_order(client, store):
    store.data["erp_people"]["EMP-402"]["plant_id"] = "PLT-1"
    not_released(client, "PRO-7101", by="EMP-402", says=("PRO-7101 is planned by EMP-401 Odette Varnell", "(DR-1)"))
    refused(client, act, "PEX-7711", "pull in", by="EMP-402", says=("the run of EMP-401 Odette Varnell", "(DR-1)"))


def test_a_release_leaves_nobody_short_when_enough_is_left(client):
    r = release(client, "PRO-7101").json()
    assert r["message"].endswith("It leaves 2 planned orders short: PRO-7105 and PRO-7106.")
    client.post("/admin/reset", headers=H)
    assert get(client, "/reservations")["count"] == 0 and get(client, "/production-orders/PRO-7101")["status"] == "planned"


# ------------------------------------------------------------ acting on a message

def test_an_action_changes_the_message_and_its_order_only(client):
    r = act(client, "PEX-7711", "Pull In").json()
    assert r["action_taken"] == {
        "action": "pull in", "order_id": "POR-6311", "order_was": {"status": "open", "due": "2026-12-10"},
        "order_is": {"status": "open", "due": "2026-12-04"}, "by": "EMP-401", "on": TODAY}
    found = sets_changed(client)
    assert {n: x["changed"] for n, x in found.items()} == {
        "erp_exception_messages": {"PEX-7711": ["action_taken"]}, "erp_purchase_orders": {"POR-6311": ["due"]}}
    listed = {m["id"]: m for m in get(client, "/exception-messages")["items"]}
    assert listed["PEX-7711"]["action_taken"] == r["action_taken"] and "action_taken" not in listed["PEX-7712"]


@pytest.mark.parametrize("ahead, words", [(0, "the order is due 30 Nov 2026, the company date, so not past due"),
                                          (4, "the order is due 4 Dec 2026, after the company date, so not past due")])
def test_a_past_due_order_takes_a_day_from_the_company_date_on(client, ahead, words):
    assert act(client, "PEX-7722", "new due day", by="EMP-402", new_due=d_ahead(date.fromisoformat(TODAY), ahead)).status_code == 200
    row = check(client, "/planning-runs/MPR-7702")["check_rows"][1]
    assert row["standing"] == "settled" and words in row["sentence"]


def test_the_message_on_an_order_due_on_the_company_date_reads_as_before(client):
    assert "the order is due 30 Nov 2026, the company date, so not past due." in check(client, "/planning-runs/MPR-7705")[
        "check_rows"][0]["sentence"]


# ------------------------------------------------------------ deciding an engineering change

def test_a_decision_changes_the_engineering_change_only(client):
    before = (get(client, "/purchase-orders"), get(client, "/production-orders"))
    assert decide(client, "ECN-6101", answers=("PRO-7110", "pro-7106", "ITM-2207", "POR-6201")).status_code == 200
    found = sets_changed(client)
    assert {n: x["changed"] for n, x in found.items()} == {"erp_changes": {"ECN-6101": ["board_decision", "review_drafts", "status"]}}
    assert (get(client, "/purchase-orders"), get(client, "/production-orders")) == before
    held_now = get(client, "/engineering-changes/ECN-6101")
    assert held_now["status"] == "approved" and held_now["board_decision"]["row_answers"][0] == {
        "item": "order PRO-7110", "answer": "what happens to PRO-7110"}
    assert check(client, "/engineering-changes/ECN-6101")["decides"] == (
        "The decision of the change board is recorded: the change is approved, by EMP-416 Felix Tarrant on 30 Nov 2026.")


def test_a_row_is_answered_once_and_a_rejection_answers_none(client):
    refused(client, decide, "ECN-6103", answers=("PRO-7104", "order PRO-7104", "PRO-7111"), says="answered twice")
    refused(client, decide, "ECN-6102", answers=("open orders",), says="The review has no row to answer")
    refused(client, decide, "ECN-6103", "reject", answers=("PRO-7104",), reason="Not wanted.", says=("no row is answered", "(DR-16)"))
    refused(client, decide, "ECN-6103", "reject", reason="\u00a0\t", says="No reason is given")


def test_a_decision_rests_on_a_saved_review_that_still_holds(client):
    refused(client, decide, "ECN-6102", version=1, says=("no change review with version 1, none saved", "(DR-3)"))
    draft(client, "ECN-6102", AFFECTED)
    refused(client, decide, "ECN-6102", version=1, says=(AFFECTED, "(DR-3)"))


def test_a_component_comes_in_only_with_both_approvals(client, store):
    approvals = store.data["erp_item_approvals"]
    approvals["IAP-2215"]["part_approval"] = "approved"
    approvals["IAP-2215"]["engineering"] = "pending"
    refused(client, decide, "ECN-6104", answers=("ITM-2214",), says="engineering pending, part approval approved")
    approvals["IAP-2215"]["engineering"] = "approved"
    assert decide(client, "ECN-6104", answers=("ITM-2214",)).status_code == 200
    store.data["erp_changes"]["ECN-6105"]["effective_from"] = TODAY
    refused(client, decide, "ECN-6105", says="ITM-2209 Shaft sleeve, CP-40: engineering none, part approval none")
    store.data["erp_changes"]["ECN-6105"]["lines"][0]["component_id"] = "ITM-9999"
    refused(client, decide, "ECN-6105", says="the item master holds no item ITM-9999")


# ------------------------------------------------------------ the pages

def test_the_pages_of_the_erp_name_every_case_and_every_change():
    pages = "".join(p.read_text(encoding="utf-8") for p in (Path(__file__).resolve().parent.parent / "scenarios").glob("erp*.md"))
    for name in [*CASES, "release_production_order", "act_on_exception_message", "decide_engineering_change", "list_reservations"]:
        assert name in pages, name
    assert chr(0x2014) not in pages


# ------------------------------------------------------------ odd input

@pytest.mark.parametrize("path, body", CHANGES)
def test_odd_input_is_refused_and_changes_nothing(client, store, path, body):
    before = copy.deepcopy(store.data)
    by = next(k for k in body if k.endswith("_by"))
    odd = [{k: v for k, v in body.items() if k != name} for name in body]
    odd += [{**body, by: x} for x in ("", "  ", "\t", "\u00a0", None, 401, ["EMP-401"])]
    odd += [{**body, "surprise": 1}]
    if "draft_version" in body:
        odd += [{**body, "draft_version": x} for x in (0, -1, 10 ** 30, 1.5, "one", None, True)]
    if "action" in body:
        odd += [{**body, "action": x} for x in ("", "expedite", None, 3)]
        odd += [{**body, "action": "new due day", "new_due": x} for x in (
            "2026-02-30", "2026-12-04T10:00:00+02:00", "4 Dec", "", 20261204, "9999-12-31")]
    if "decision" in body:
        odd += [{**body, "decision": "wait"}, {**body, "row_answers": "PRO-7110"}, {**body, "row_answers": [7]},
                {**body, "row_answers": [{"item": "PRO-7110"}]}, {**body, "row_answers": [{"item": "PRO-7110", "answer": " "}]},
                {**body, "reason": 5}, {**body, "row_answers": [{"item": "x", "answer": "y"}] * 201}]
    for sent in odd:
        r = client.post(f"/erp{path}", headers=H, json=sent)
        assert r.status_code == 422, f"{sent}: {r.status_code} {r.text[:200]}"
    held_id = path.split("/")[2]
    for unknown in ("NOPE-1", "%20", "PRO-7199", "x" * 300):
        r = client.post(f"/erp{path.replace(held_id, unknown)}", headers=H, json=body)
        assert r.status_code == 404, r.text[:200]
    r = client.post(f"/erp{path}", headers=H, json={**body, by: "EMP-999"})
    assert r.status_code == 409 and "holds no person with id EMP-999 (DR-1)" in r.json()["detail"]
    assert store.data == before


def test_the_reads_change_nothing(client, store):
    release(client, "PRO-7101")
    act(client, "PEX-7711", "pull in")
    before = copy.deepcopy(store.data)
    for path in ("/reservations", "/production-orders/PRO-7101/check", "/production-orders/PRO-7105/check",
                 "/planning-groups/PLG-6101/check", "/planning-runs/MPR-7701/check", "/engineering-changes/ECN-6101/check",
                 "/alternate-proposals/ALT-8101/check", "/exception-messages", "/production-orders"):
        get(client, path)
    assert store.data == before

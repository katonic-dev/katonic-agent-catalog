"""The CMMS: every right answer of scenarios/cmms*.md proved against the service, the refusals, the limits and the arrivals."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cmms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cmms{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, wid):
    return get(client, f"/work-orders/{wid}/check")["added_by_the_company"]


def marks(client, wid):
    return {r["item"]: r["standing"] for r in worked(client, wid)["check_rows"]}


# ---------------------------------------------------------------- Maintenance Work Order Enrichment

def test_each_work_order_and_its_proposal(client):
    assert [worked(client, w)["proposal_the_rules_give"] for w in ("MWO-5101", "MWO-5102", "MWO-5103", "MWO-5104", "MWO-5105")] == [
        "for the maintenance planner, ready to schedule", "for the maintenance planner, not ready to schedule",
        "for the maintenance planner, not ready to schedule",
        "for the maintenance planner, ready, with a repeat failure to look at",
        "for the maintenance planner, cannot tell: isolation points missing"]
    assert marks(client, "MWO-5101") == {"asset": "recorded", "history": "no repeat", "part SPR-5201": "in stock",
                                         "permit isolation permit": "issued", "isolation": "recorded"}
    assert marks(client, "MWO-5102")["part SPR-5203"] == "short"
    m = marks(client, "MWO-5103")
    assert m["permit work at height permit"] == "issued" and m["permit hot work permit"] == "not issued"


def test_the_limits_of_history_and_permits(client):
    w = worked(client, "MWO-5104")
    history = w["check_rows"][1]
    assert history["standing"] == "repeat" and history["facts"] == {"count": 2, "ids": ["MWO-5112", "MWO-5111"]}
    assert w["history_window_starts"] == "31 Aug 2026"
    assert marks(client, "MWO-5104")["permit isolation permit"] == "issued"  # runs to the planned day, which holds it
    old = worked(client, "MWO-5101")["check_rows"][1]
    assert old["facts"]["count"] == 0 and "MWO-5113" in old["sentence"] and "outside the window" in old["sentence"]
    assert marks(client, "MWO-5105")["isolation"] == "cannot tell"


def test_rules_lists_and_a_work_order_not_held(client):
    assert [x["id"] for x in get(client, "/mw-rules")["items"]] == [f"MW-{n}" for n in range(1, 7)]
    assert get(client, "/assets")["count"] == 10
    assert get(client, "/work-orders")["count"] == 8
    assert get(client, "/work-orders/MWO-5199/check", 404)["detail"] == (
        "No maintenance work order with id MWO-5199. The CMMS holds no maintenance work order with that id. Nothing else "
        "was looked up and nothing was saved.")


def test_a_job_pack_is_a_draft_that_schedules_nothing(client):
    body = {"rows": [{"point": "part SPR-5203", "what_the_records_show": "1 needed, 0 on hand.", "mark": "short"}],
            "proposal": "for the maintenance planner, not ready to schedule"}
    before = get(client, "/work-orders/MWO-5102")
    saved = post(client, "/work-orders/MWO-5102/job-packs", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert post(client, "/work-orders/MWO-5102/job-packs", body)["draft"]["version"] == 2
    after = get(client, "/work-orders/MWO-5102")
    assert after["status"] == before["status"] == "open" and after["drafts_on_file"] == {"job_packs": 2}
    assert get(client, "/work-orders/MWO-5102/job-packs")["count"] == 2
    post(client, "/work-orders/MWO-5102/job-packs", {**body, "proposal": "schedule it tomorrow"}, 422)


def test_a_work_order_that_arrives(client):
    made = client.post("/admin/simulate/maintenance-work-order-raised", headers=H).json()
    assert made["item_id"] == "MWO-5170" and "MWO-5170" in made["message"]
    m = marks(client, "MWO-5170")
    assert m["permit isolation permit"] == "not issued"
    assert worked(client, "MWO-5170")["proposal_the_rules_give"] == "for the maintenance planner, not ready to schedule"


def test_the_history_says_which_work_orders_it_reads(client):
    row = worked(client, "MWO-5101")["check_rows"][1]
    assert row["sentence"].startswith("No earlier maintenance work order on AST-5001 with failure code BELT-WORN")
    held = [x["id"] for x in get(client, "/work-order-history")["items"] if x["asset_id"] == "AST-5001"]
    assert "MWH-8501" in held  # a corrective work order, read by the repeat failure review and not here
    rule = next(x for x in get(client, "/mw-rules")["items"] if x["id"] == "MW-2")
    assert "(MWO)" in rule["text"] and "(MWH) is read by the repeat failure review, not here" in rule["text"]


def test_a_closed_work_order_with_no_planned_day_has_its_job_pack(client):
    for wid in ("MWO-5111", "MWO-5112", "MWO-5113"):
        w = worked(client, wid)
        assert "no planned day recorded" in w["headline"] and "status closed" in w["headline"], wid
        assert w["check_rows"][0]["standing"] == "recorded"


def test_a_permit_cannot_hold_a_planned_day_that_is_not_recorded(client, store):
    store.data["cmms_work_orders"]["MWO-5101"]["planned_day"] = None
    row = next(r for r in worked(client, "MWO-5101")["check_rows"] if r["item"] == "permit isolation permit")
    assert row["standing"] == "not issued" and "no planned day is recorded for a permit to hold" in row["sentence"]


def test_the_part_of_an_arriving_work_order_belongs_to_its_job(client):
    client.post("/admin/simulate/maintenance-work-order-raised", headers=H)
    row = next(r for r in worked(client, "MWO-5170")["check_rows"] if r["item"].startswith("part "))
    assert row["sentence"] == "SPR-5207 Coolant nozzle block: 1 needed, 2 on hand." and row["standing"] == "in stock"

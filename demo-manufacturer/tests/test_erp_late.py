"""The ERP's late order list: every read of the late order sections of scenarios/erp-4-late.md, proved against the
service, and the 404 of an id not held."""
import pytest

from conftest import H, client_on


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Late Production Order List

def late(client, gid):
    return get(client, f"/planning-groups/{gid}/late/check")["added_by_the_company"]


def marks(client, gid):
    return {r["item"]: r["standing"] for r in late(client, gid)["check_rows"]}


def test_an_order_past_its_due_day_is_late(client):
    assert marks(client, "PLG-6101") == {"order PRO-7211": "late", "order PRO-7212": "on time"}
    row = late(client, "PLG-6101")["check_rows"][0]
    assert row["facts"]["behind"] == "OP-20" and row["facts"]["hours"] == 0.75 and "CSO-6201" in row["sentence"]
    assert late(client, "PLG-6101")["proposal_the_rules_give"] == "for the production planner, late orders to act on"


def test_fewer_working_days_than_needed_is_likely_late(client):
    row = late(client, "PLG-6102")["check_rows"][0]
    assert row["standing"] == "likely late" and row["facts"]["needed"] == 2 and row["facts"]["available"] == 1


def test_exactly_enough_is_on_time_and_a_complete_order_is_not_listed(client):
    assert marks(client, "PLG-6103") == {"order PRO-7214": "on time", "order PRO-7216": "on time"}
    row = {r["item"]: r for r in late(client, "PLG-6103")["check_rows"]}["order PRO-7216"]
    assert row["facts"]["needed"] == row["facts"]["available"] == 3
    assert late(client, "PLG-6103")["proposal_the_rules_give"] == "for the production planner, no order late or likely late"


def test_no_due_day_cannot_be_told_and_no_order_is_none(client):
    assert marks(client, "PLG-6104") == {"order PRO-7217": "cannot tell"}
    assert late(client, "PLG-6104")["proposal_the_rules_give"] == "for the production planner, cannot tell: records missing"
    assert marks(client, "PLG-6105") == {"orders": "none"}


def test_the_late_orders_stay_out_of_the_shortage_outlook(client):
    o = get(client, "/planning-groups/PLG-6103/check")["added_by_the_company"]
    assert o["orders_in_the_outlook"] == ["PRO-7204"]


def test_the_rules_the_records_and_a_group_not_held(client):
    assert [r["id"] for r in get(client, "/pj-rules")["items"]] == ["PJ-1", "PJ-2", "PJ-3", "PJ-4", "PJ-5"]
    assert get(client, "/customer-orders")["count"] == 4
    assert get(client, "/confirmations")["count"] == 8
    missing = get(client, "/planning-groups/PLG-6199/late/check", 404)
    assert missing["detail"].startswith("No planning group with id PLG-6199.") and "nothing was saved" in missing["detail"]


def test_a_saved_list_is_a_draft_and_changes_nothing(client):
    before = get(client, "/planning-groups/PLG-6101/late/check")
    body = {"rows": [{"point": "order PRO-7211", "what_the_records_show": "late", "mark": "late"}],
            "proposal": "Proposal: for the production planner, late orders to act on."}
    saved = client.post("/erp/planning-groups/PLG-6101/late/late-order-lists", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/planning-groups/PLG-6101/late/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"late_order_lists": 1}
    assert get(client, "/planning-groups/PLG-6101")["drafts_on_file"] == {"shortage_outlooks": 0}
    assert "late_drafts" not in get(client, "/planning-groups/PLG-6101")
    refused = client.post("/erp/planning-groups/PLG-6101/late/late-order-lists", json={**body, "proposal": "move it"},
                          headers=H)
    assert refused.status_code == 422


@pytest.mark.parametrize("day", ["2026-12-25", "2026-12-27", "2026-12-28", "2027-03-08", "2027-03-09"])
def test_exactly_enough_working_days_holds_on_other_dates(day):
    # a Friday, a Sunday, a Monday, the day before Founding Day, and Founding Day itself
    with client_on(day) as c:
        assert marks(c, "PLG-6103") == {"order PRO-7214": "on time", "order PRO-7216": "on time"}
        row = {r["item"]: r for r in late(c, "PLG-6103")["check_rows"]}["order PRO-7216"]
        assert row["facts"]["needed"] == row["facts"]["available"] == 3

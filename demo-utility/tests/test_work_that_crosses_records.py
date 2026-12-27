"""The chains of the page's section on work that crosses records, from the data as it is at the start, on several dates."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import ALL_SYSTEMS, H, TODAY, make_env
from utility_demo.app import create_app

PAGE = Path(__file__).resolve().parent.parent / "scenarios" / "staff-and-rules.md"


@pytest.fixture(params=[TODAY, "2026-12-25", "2028-02-29", "2028-12-31"])
def desk(request):
    with TestClient(create_app(make_env(UTILITY_TODAY=request.param))) as client:
        def call(path, body=None):
            answer = client.get(path, headers=H) if body is None else client.post(path, headers=H, json=body)
            assert answer.status_code == 200, answer.text
            return answer.json()
        call.today = request.param
        yield call


def notices(call, outage):
    """The notices the case asks for, saved as the agent saves them and sent as the duty manager sends them."""
    rows = [{"who_is_told": r["who_is_told"], "how": r["how"], "rule_id": r["rule_id"], "mark": r["standing"], "template_id": r["template_id"],
             "notice_text": r["template_text_with_the_values"]} for r in case(call, outage)]
    call(f"/outage/outages/{outage}/notices", {"rows": rows, "proposal": "for the duty manager to approve and send"})
    call(f"/outage/outages/{outage}/notices/send", {"sent_by": "Ines Varga"})


def case(call, outage):
    return call(f"/outage/outages/{outage}/notice-case")["added_by_the_utility"]["rows"]


def test_a_planned_outage_and_its_notices(desk):
    desk("/admin/simulate/switching-plan", {})
    plan = "/outage/switching-plans/SWP-8051"
    assert desk(f"{plan}/planned-outage", {"scheduled_by": "STF-203"})["outage_id"] == "OUT-7051"
    assert desk(f"{plan}/decision", {"decision": "approve", "decided_by": "STF-206"})["applied"] is True
    row, = case(desk, "OUT-7051")
    assert (row["who_is_told"], row["rule_id"], row["standing"]) == ("the 77 customers behind TX-613", "NR-1", "inside the term")
    notices(desk, "OUT-7051")
    assert [r["standing"] for r in case(desk, "OUT-7051")] == ["no notice needed"]


def test_an_outage_from_the_first_notice_to_the_review(desk):
    notices(desk, "OUT-7001")
    path = "/outage/outages/OUT-7001"
    for up in ("UP-4105", "UP-4117"):
        desk(f"{path}/phone-calls", {"usage_point_id": up, "called_at": f"{desk.today}T07:22", "called_by": "STF-208", "answered": "yes"})
    assert {r["standing"] for r in case(desk, "OUT-7001")} == {"no notice needed"}
    for at, n in (("09:40", 266), ("11:45", 146)):
        desk(f"{path}/restoration-steps", {"at": f"{desk.today}T{at}", "action": "Closed.", "customers_restored": n, "recorded_by": "STF-208"})
    assert desk(path)["status"] == "restored"
    timeline = desk(f"{path}/timeline")["added_by_the_utility"]
    assert "87,466" in str(timeline) and len(timeline["gaps"]) == 1 and "15 minutes" in str(timeline["gaps"])
    saved = desk(f"{path}/reviews", {"rows": [{"what_happened": "Supply lost.", "mark": "recorded"}],
                                     "proposal": "for the network operations manager, the records name no cause"})
    assert saved["draft"]["version"] == 1


def test_a_payment_and_the_arrangement_after_it(desk):
    desk("/customer/accounts/ACC-3005/payments", {"amount_usd": 300, "method": "card", "received_on": desk.today, "received_by": "STF-209"})
    agreed = desk("/customer/arrangement-requests/PAR-7101/decision", {"decision": "agree", "instalments": 6, "decided_by": "STF-209"})
    assert "ARR-3005-2" in agreed["message"] and "5 of USD 57.01 and a last of USD 57.05" in agreed["message"]


def test_a_batch_of_held_back_reads(desk):
    for xid, outcome in (("RX-6107", "estimate"), ("RX-6108", "meter check")):
        assert desk("/meter/read-exception-batches/RXB-613")["status"] != "settled"
        desk(f"/meter/read-exceptions/{xid}/outcome", {"outcome": outcome, "reason": "As the review proposes.", "settled_by": "STF-214"})
    batch = desk("/meter/read-exception-batches/RXB-613")
    assert batch["status"] == "settled"
    assert [r["status"] for r in desk("/meter/reads?status=held back by validation")["items"] if r["meter_id"] == "MTR-5114"] == ["held back by validation"]


def test_a_corrected_bill(desk):
    path = "/customer/bills/BIL-5104"
    desk(f"{path}/corrections", {"reason": "The closing read differs from the meter system's."})
    assert "The balance of ACC-3004 is USD 245.70." in desk(f"{path}/corrections/approve", {"draft_version": 1, "approved_by": "STF-212"})["message"]
    assert "explained" in str(desk(f"{path}/comparison")["added_by_the_utility"])


def test_a_delivery_and_a_work_order(desk):
    from datetime import date, timedelta
    from utility_demo.seed_common import is_working_day
    day = date.fromisoformat(desk.today)
    while not is_working_day(day):
        day += timedelta(days=1)
    desk("/admin/simulate/material-delivery", {})
    order = desk("/assets/work-orders/WO-9003/schedule", {"crew_id": "CRW-24", "planned_on": day.isoformat(), "scheduled_by": "STF-217"})
    assert "MAT-14" in str(order)


def test_the_page_lists_every_change_with_its_kind_and_the_reads_of_the_rules(client):
    text = PAGE.read_text(encoding="utf-8")
    for system in ALL_SYSTEMS:
        for item in client.get(f"/{system}/openapi.json").json()["paths"].values():
            for op in item.values():
                if op["x-effect"] == "change":
                    assert f"| `{op['operationId']}` | change |" in text, op["operationId"]
        assert f"`get_{system}_decision_rules`" in text
    for words in ("SWP-8051", "87,466 customer minutes", "USD 342.10 left", "77 customers behind TX-613", "USD 245.70"):
        assert words in text, words

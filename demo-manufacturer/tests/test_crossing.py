"""Work that crosses the systems: the three chains of scenarios/crossing.md, step by step, on the date of the page and on
others."""
from datetime import date, timedelta

import pytest

from conftest import H, TODAY, client_on

DATES = [TODAY, "2026-12-25", "2027-01-01", "2028-02-29", "2028-12-31"]


@pytest.fixture(params=DATES)
def work(request):
    with client_on(request.param) as client:
        yield Work(client, date.fromisoformat(request.param))


class Work:
    def __init__(self, client, today):
        self.client, self.today = client, today

    def day(self, n):
        return (self.today + timedelta(days=n)).isoformat()

    def check(self, path):
        r = self.client.get(f"{path}/check", headers=H)
        assert r.status_code == 200, r.text
        return r.json()["added_by_the_company"]

    def proposal(self, path):
        return self.check(path)["proposal_the_rules_give"]

    def save(self, path, drafts):
        """Save the draft an agent would, and give its version."""
        r = self.client.post(f"{path}/{drafts}", headers=H, json={
            "rows": [{"point": r["item"], "what_the_records_show": r["sentence"], "mark": r["standing"]}
                     for r in self.check(path)["check_rows"]], "proposal": self.proposal(path)})
        assert r.status_code == 200, r.text
        return r.json()["draft"]["version"]

    def do(self, path, **body):
        r = self.client.post(path, headers=H, json=body)
        assert r.status_code == 200 and r.json()["applied"] is True, r.text
        return r.json()

    def refused(self, path, rule, **body):
        before = self.client.get("/admin/changes?values=true", headers=H).json()
        r = self.client.post(path, headers=H, json=body)
        assert r.status_code == 409 and f"({rule})" in r.json()["detail"], r.text
        assert self.client.get("/admin/changes?values=true", headers=H).json() == before
        return r.json()["detail"]


def test_from_a_request_to_a_scheduled_job(work):
    request, order = "/cmms/requests/MNR-5406", "/cmms/work-orders/MWO-5201"
    accept = {"decision": "accept", "decided_by": "EMP-409", "priority": 1, "planned_day": work.day(2),
              "failure_code": "BRAKE-WEAR", "hazards": ["electrical isolation", "work at height"]}
    work.refused(f"{request}/decision", "DR-3", draft_version=1, **accept)
    made = work.do(f"{request}/decision", draft_version=work.save(request, "request-reviews"), **accept)
    assert made["work_order"]["id"] == "MWO-5201" and [p["id"] for p in made["permits"]] == ["PTW-5311", "PTW-5312"]

    schedule = {"planned_day": work.day(2), "technician": "EMP-410", "scheduled_by": "EMP-409"}
    first = work.save(order, "job-packs")
    assert "PTW-5311 is requested, not issued" in work.refused(f"{order}/schedule", "DR-10", draft_version=first, **schedule)
    for permit in ("PTW-5311", "PTW-5312"):
        work.do(f"/cmms/permits/{permit}/issue", issued_by="EMP-411", valid_from=work.day(0), valid_to=work.day(2))
    assert work.proposal(order) == "for the maintenance planner, ready to schedule"
    work.refused(f"{order}/schedule", "DR-3", draft_version=first, **schedule)
    work.do(f"{order}/schedule", draft_version=work.save(order, "job-packs"), **schedule)
    assert "scheduled, technician EMP-410" in work.check(order)["headline"]


def test_from_a_containment_to_a_disposition(work):
    report = "/qms/non-conformances/NCR-8103"
    scrap = {"disposition": "scrap", "decided_by": "EMP-407"}
    first = work.save(report, "reviews")
    work.refused(f"{report}/disposition", "DR-4", draft_version=first, **scrap)
    work.do(f"{report}/containment", action="Lot held in the quarantine cage.", recorded_by="EMP-407")
    assert work.proposal(report) == "for the quality engineer, disposition to decide, no rework instruction on file"
    work.refused(f"{report}/disposition", "DR-3", draft_version=first, **scrap)
    second = work.save(report, "reviews")
    work.refused(f"{report}/disposition", "DR-4", draft_version=second, **{**scrap, "disposition": "rework"})
    work.do(f"{report}/disposition", draft_version=second, **scrap)
    work.refused(f"{report}/disposition", "DR-2", draft_version=second, **scrap)


def test_two_orders_are_ready_and_one_can_go(work):
    first, second = "/erp/production-orders/PRO-7101", "/erp/production-orders/PRO-7170"
    release = {"released_by": "EMP-401"}
    made = work.do(f"{first}/release", draft_version=work.save(first, "readiness-checks"), **release)
    assert [(x["order_id"], x["short_by"]) for x in made["orders_left_short"]] == [("PRO-7105", 8), ("PRO-7106", 5)]
    assert {x["next_purchase_order"] for x in made["orders_left_short"]} == {"POR-6201"}
    assert work.client.post("/admin/simulate/order-planned", headers=H).json()["item_id"] == "PRO-7170"
    row = next(r for r in work.check(second)["check_rows"] if r["standing"] == "short")
    assert "ITM-2207" in row["item"] and "20 reserved for PRO-7101" in row["sentence"]
    said = work.refused(f"{second}/release", "DR-12", draft_version=work.save(second, "readiness-checks"), **release)
    assert "short by 10" in said and said.endswith("Nothing was released.")
    held = work.client.get("/erp/reservations?item_id=ITM-2207", headers=H).json()["items"]
    assert [(x["order_id"], x["quantity"]) for x in held] == [("PRO-7101", 20)]

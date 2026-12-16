"""Producers and commissions: the check finds each planted line, and a statement with findings cannot be approved."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/producers" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post("/producers" + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_plan_and_the_producers(client):
    plan = get(client, "/plan")
    assert plan["rates"] == {"private_motor": 0.10, "home": 0.15} and [r["rule"] for r in plan["rules"]] == ["CP-1", "CP-2", "CP-3", "CP-4", "CP-5"]
    assert get(client, "/producers")["count"] == 3
    p = get(client, "/producers/PRD-7103")
    assert {l["line"]: l["in_force_today"] for l in p["licences"]} == {"motor": True, "home": False} and "POL-2013" not in p["policies"]
    get(client, "/producers/PRD-0", 404)


def test_the_check_finds_each_planted_line(client):
    assert get(client, "/statements")["count"] == 4
    found = {s: get(client, f"/statements/{s}/check") for s in ("CST-7200", "CST-7201", "CST-7202", "CST-7203")}
    assert found["CST-7200"]["agrees_with_the_plan"] is True
    assert [(f["kind"], f["rule"], f["transaction_id"], f["difference"]) for f in found["CST-7201"]["findings"]] == [
        ("paid_before", "CP-3", "PTX-5011", 139.8), ("line_missing", "CP-2", "PTX-5015", 28.16)]
    assert (found["CST-7201"]["statement_total"], found["CST-7201"]["total_by_the_plan"], found["CST-7201"]["overpaid_by"]) == (961.3, 793.34, 167.96)
    assert [(f["kind"], f["line_id"], f["amount_by_the_plan"], f["difference"]) for f in found["CST-7202"]["findings"]] == [("amount_differs", "CST-7202-01", 93.0, 46.5)]
    assert [(f["kind"], f["rule"], f["transaction_id"], f["difference"]) for f in found["CST-7203"]["findings"]] == [("licence_not_in_force", "CP-4", "PTX-5018", 108.9)]
    for s in found.values():
        assert round(sum(f["difference"] for f in s["findings"]), 2) == s["overpaid_by"] and s["saved"] is False
    get(client, "/statements/CST-0/check", 404)


def test_a_statement_with_findings_cannot_be_approved(client, store):
    body = {"status": "approved", "reason": "Checked.", "decided_by": "Greta Lindqvist"}
    assert "2 findings" in post(client, "/statements/CST-7201/status", body, 409)["detail"]
    assert post(client, "/statements/CST-7201/status", {**body, "status": "held"})["status"] == "held"
    post(client, "/statements/CST-7201/status", {**body, "status": "held"}, 409)
    post(client, "/statements/CST-7200/status", body, 409)
    assert store.data["pd_statements"]["CST-7201"]["status_history"][0]["by"] == {"name": "Greta Lindqvist"}


def test_a_statement_that_agrees_can_be_approved(client, store):
    """With the held line taken off, the statement agrees with the plan and can be approved."""
    st = store.data["pd_statements"]["CST-7203"]
    st["lines"] = [l for l in st["lines"] if l["transaction_id"] != "PTX-5018"]
    st["total"] = round(sum(l["amount"] for l in st["lines"]), 2)
    assert get(client, "/statements/CST-7203/check")["agrees_with_the_plan"] is True
    assert post(client, "/statements/CST-7203/status", {"status": "approved", "reason": "Agrees.", "decided_by": "Greta Lindqvist"})["status"] == "approved"


def test_a_review_is_a_draft(client, store):
    saved = post(client, "/statements/CST-7202/reviews", {"finding": "CST-7202-01 pays PTX-5012 at 0.15; the plan gives 0.10.", "recommendation": "Hold."})
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert get(client, "/statements/CST-7202/reviews")["count"] == 1 and store.data["pd_statements"]["CST-7202"]["status"] == "prepared"

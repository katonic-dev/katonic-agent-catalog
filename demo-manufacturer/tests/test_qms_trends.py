"""The QMS's warranty failure trends: every read of the trend sections of scenarios/qms-11-trends.md, proved against the
service, the first day of the six months, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Warranty Failure Trend Report

def report(client, sid):
    return get(client, f"/warranty-scopes/{sid}/check")["added_by_the_company"]


def marks(client, sid):
    return {r["item"]: r["standing"] for r in report(client, sid)["check_rows"]}


def test_a_component_and_a_lot_over_threshold(client):
    m = marks(client, "WFT-8801")
    assert m["component ITM-2204"] == "over threshold" and m["lot LOT-25401"] == "over threshold"
    assert m["component ITM-2205"] == "under threshold" and m["lot LOT-25403"] == "under threshold"
    rows = {r["item"]: r for r in report(client, "WFT-8801")["check_rows"]}
    assert rows["component ITM-2204"]["facts"]["count"] == 4 and rows["component ITM-2204"]["facts"]["months"] == [5, 6, 6, 5]
    assert rows["lot LOT-25401"]["facts"]["rate_percent"] == 2.0 and rows["lot LOT-25403"]["facts"]["rate_percent"] == 1.3
    r = report(client, "WFT-8801")
    assert r["window_from"] == "2026-05-30" and "not counted, before 30 May 2026: WCH-8907" in r["headline"]
    assert r["proposal_the_rules_give"] == "for the quality manager, components or lots over threshold to review"


def test_every_row_under_threshold(client):
    assert set(marks(client, "WFT-8802").values()) == {"under threshold"}
    assert report(client, "WFT-8802")["proposal_the_rules_give"] == "for the quality manager, nothing over threshold in the six months"


def test_a_claim_with_no_component_and_a_lot_not_held_cannot_be_told(client):
    m = marks(client, "WFT-8803")
    assert m["component not recorded"] == "cannot tell" and m["lot LOT-25429"] == "cannot tell"
    assert m["lot LOT-25421"] == "under threshold"
    assert report(client, "WFT-8803")["proposal_the_rules_give"] == "for the quality manager, cannot tell: records missing"


def test_the_rules_the_history_and_a_scope_not_held(client):
    assert [r["id"] for r in get(client, "/wt-rules")["items"]] == ["WT-1", "WT-2", "WT-3", "WT-4", "WT-5"]
    assert get(client, "/warranty-history")["count"] == 12
    assert get(client, "/warranty-scopes/WFT-8803")["lots"] == [{"lot": "LOT-25421", "units_built": 120}]
    missing = get(client, "/warranty-scopes/WFT-8899/check", 404)
    assert missing["detail"].startswith("No warranty trend scope with id WFT-8899.") and "nothing was saved" in missing["detail"]


def test_a_saved_report_is_a_draft_and_changes_nothing(client):
    before = get(client, "/warranty-scopes/WFT-8801/check")
    body = {"rows": [{"point": "component ITM-2204", "what_the_records_show": "4 claims", "mark": "over threshold"}],
            "proposal": "Proposal: for the quality manager, components or lots over threshold to review."}
    saved = client.post("/qms/warranty-scopes/WFT-8801/warranty-trend-reports", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/warranty-scopes/WFT-8801/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"warranty_trend_reports": 1}
    assert get(client, "/warranty-history")["items"][0]["status"] == "closed"
    refused = client.post("/qms/warranty-scopes/WFT-8801/warranty-trend-reports", json={**body, "proposal": "reject them"},
                          headers=H)
    assert refused.status_code == 422

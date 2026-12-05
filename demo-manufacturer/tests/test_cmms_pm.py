"""The CMMS's preventive maintenance compliance: every read of the compliance sections of scenarios/cmms-3-pm.md, proved
against the service, the week's first day, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cmms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Preventive Maintenance Compliance Report

def report(client, sid):
    return get(client, f"/pm-scopes/{sid}/check")["added_by_the_company"]


def marks(client, sid):
    return {r["item"]: r["standing"] for r in report(client, sid)["check_rows"]}


def test_a_line_below_target_and_an_overdue_critical_task(client):
    assert marks(client, "PMR-8201") == {"line LN-11": "below target", "line LN-12": "on target",
                                         "overdue PMT-8215": "overdue critical"}
    rows = {r["item"]: r for r in report(client, "PMR-8201")["check_rows"]}
    assert rows["line LN-11"]["facts"]["compliance"] == 75.0 and rows["overdue PMT-8215"]["facts"]["days_overdue"] == 12
    assert report(client, "PMR-8201")["proposal_the_rules_give"] == (
        "for the maintenance planner, overdue tasks on critical assets to reschedule")


def test_backlog_on_an_asset_not_critical_is_not_listed_on_its_own(client):
    r = report(client, "PMR-8202")
    assert marks(client, "PMR-8202") == {"line LN-13": "on target"}
    assert r["check_rows"][0]["facts"]["backlog"] == ["PMT-8234"] and r["week_from"] == "2026-11-23"
    assert r["proposal_the_rules_give"] == "for the maintenance planner, on target, nothing overdue on a critical asset"


def test_a_completion_with_no_day_cannot_be_told(client):
    assert marks(client, "PMR-8203")["line LN-22"] == "cannot tell"
    assert report(client, "PMR-8203")["proposal_the_rules_give"] == "for the maintenance planner, cannot tell: records missing"


def test_the_rules_the_tasks_and_a_scope_not_held(client):
    assert [r["id"] for r in get(client, "/pm-rules")["items"]] == ["PM-1", "PM-2", "PM-3", "PM-4", "PM-5"]
    assert get(client, "/pm-tasks")["count"] == 15
    assert get(client, "/pm-scopes/PMR-8201")["line_ids"] == ["LN-11", "LN-12"]
    missing = get(client, "/pm-scopes/PMR-8299/check", 404)
    assert missing["detail"].startswith("No maintenance report scope with id PMR-8299.") and "nothing was saved" in missing["detail"]


def test_a_saved_report_is_a_draft_and_changes_nothing(client):
    before = get(client, "/pm-scopes/PMR-8201/check")
    body = {"rows": [{"point": "overdue PMT-8215", "what_the_records_show": "12 days overdue", "mark": "overdue critical"}],
            "proposal": "Proposal: for the maintenance planner, overdue tasks on critical assets to reschedule."}
    saved = client.post("/cmms/pm-scopes/PMR-8201/pm-reports", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/pm-scopes/PMR-8201/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"pm_reports": 1}
    task = next(t for t in get(client, "/pm-tasks")["items"] if t["id"] == "PMT-8215")
    assert task["status"] == "open" and task["completed_on"] is None
    refused = client.post("/cmms/pm-scopes/PMR-8201/pm-reports", json={**body, "proposal": "move it"}, headers=H)
    assert refused.status_code == 422

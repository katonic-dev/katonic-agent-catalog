"""The EHS system: every right answer of scenarios/ehs*.md proved against the service, the refusals, the limits and the
arrivals."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/ehs{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/ehs{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, iid):
    return get(client, f"/incidents/{iid}/check")["added_by_the_company"]


def marks(client, iid):
    return {r["item"]: r["standing"] for r in worked(client, iid)["check_rows"]}


# ---------------------------------------------------------------- Safety Incident Report Review

def test_each_report_and_its_proposal(client):
    assert [worked(client, i)["proposal_the_rules_give"] for i in ("SIR-2101", "SIR-2102", "SIR-2103", "SIR-2104", "SIR-2105")] == [
        "for the safety manager, report complete", "for the safety manager, a regulator report overdue",
        "for the safety manager, cannot tell: days lost not recorded",
        "for the safety manager, a regulator report to file by its due date", "for the safety manager, report incomplete"]
    assert marks(client, "SIR-2102") == {"reported": "in time", "reportable to the regulator": "reportable", "regulator report": "overdue",
                                         "witness statements": "recorded", "immediate actions": "recorded"}
    assert marks(client, "SIR-2105") == {"reported": "late", "reportable to the regulator": "not reportable", "immediate actions": "missing"}


def test_the_limits_of_time_days_and_due_dates(client):
    assert marks(client, "SIR-2101")["reportable to the regulator"] == "not reportable"  # exactly 7 days lost
    assert "regulator report" not in marks(client, "SIR-2101")
    exact = worked(client, "SIR-2104")["check_rows"][0]
    assert exact["facts"]["minutes"] == 1440 and exact["standing"] == "in time"
    due = worked(client, "SIR-2104")["check_rows"][2]
    assert due["standing"] == "due" and due["facts"]["due"] == "2026-12-11"
    over = worked(client, "SIR-2102")["check_rows"][2]
    assert over["facts"]["due"] == "2026-11-25" and over["facts"]["days_past_due"] == 5
    assert marks(client, "SIR-2103")["reportable to the regulator"] == "cannot tell"


def test_rules_lists_and_a_report_not_held(client):
    assert [x["id"] for x in get(client, "/si-rules")["items"]] == [f"SI-{n}" for n in range(1, 7)]
    assert get(client, "/incidents")["count"] == 5
    assert get(client, "/incidents/SIR-2199/check", 404)["detail"] == (
        "No safety incident report with id SIR-2199. The EHS system holds no safety incident report with that id. Nothing "
        "else was looked up and nothing was saved.")


def test_a_review_is_a_draft_that_files_nothing(client):
    body = {"rows": [{"point": "regulator report", "what_the_records_show": "Due by 25 Nov 2026.", "mark": "overdue"}],
            "proposal": "for the safety manager, a regulator report overdue"}
    saved = post(client, "/incidents/SIR-2102/reviews", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/incidents/SIR-2102")
    assert after["regulator_report"] is None and after["status"] == "open"
    assert after["drafts_on_file"] == {"incident_reviews": 1}
    post(client, "/incidents/SIR-2102/reviews", {**body, "proposal": "file it now"}, 422)


def test_a_report_that_arrives(client):
    made = client.post("/admin/simulate/safety-incident-reported", headers=H).json()
    assert made["item_id"] == "SIR-2170" and "SIR-2170" in made["message"]
    assert worked(client, "SIR-2170")["proposal_the_rules_give"] == "for the safety manager, report complete"
    made = client.post("/admin/simulate/safety-incident-reported", headers=H).json()
    assert marks(client, made["item_id"])["witness statements"] == "missing"


def test_one_hour_is_written_as_one_hour(client):
    assert "1 hour 20 minutes after, within 24 hours" in worked(client, "SIR-2102")["check_rows"][0]["sentence"]
    client.post("/admin/simulate/safety-incident-reported", headers=H)
    assert ": 1 hour after, within 24 hours" in worked(client, "SIR-2170")["check_rows"][0]["sentence"]

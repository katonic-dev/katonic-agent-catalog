"""The QMS's first article reports: every read of the first article sections of scenarios/qms-10-first-article.md, proved
against the service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- First Article Inspection Check

def check(client, fid):
    return get(client, f"/first-articles/{fid}/check")["added_by_the_company"]


def marks(client, fid):
    return {r["item"]: r["standing"] for r in check(client, fid)["check_rows"]}


def test_a_first_article_in_tolerance_with_a_value_on_its_limit(client):
    assert marks(client, "FAI-8001") == {"drawing": "revision checked", "balloon 1": "in tolerance",
                                         "balloon 2": "in tolerance", "balloon 3": "in tolerance"}
    assert check(client, "FAI-8001")["proposal_the_rules_give"] == (
        "for the quality engineer, every characteristic in tolerance, ready to accept")


def test_out_of_tolerance_and_not_measured(client):
    assert marks(client, "FAI-8002")["balloon 1"] == "out of tolerance"
    assert check(client, "FAI-8002")["proposal_the_rules_give"] == "for the quality engineer, characteristics out of tolerance"
    assert marks(client, "FAI-8003")["balloon 2"] == "not measured"
    assert check(client, "FAI-8003")["proposal_the_rules_give"] == "for the quality engineer, characteristics not measured"


def test_the_wrong_revision_comes_first(client):
    assert marks(client, "FAI-8004")["drawing"] == "wrong revision"
    assert check(client, "FAI-8004")["proposal_the_rules_give"] == (
        "for the quality engineer, first article inspected to the wrong revision")


def test_a_gauge_out_of_calibration_and_a_drawing_not_held(client):
    rows = {r["item"]: r for r in check(client, "FAI-8005")["check_rows"]}
    assert rows["balloon 1"]["standing"] == "cannot tell" and rows["balloon 1"]["facts"]["gauge_due"] == "2026-11-20"
    assert marks(client, "FAI-8006") == {"drawing": "cannot tell"}
    assert check(client, "FAI-8006")["proposal_the_rules_give"] == "for the quality engineer, cannot tell: records missing"


def test_the_rules_the_report_and_a_report_not_held(client):
    assert [r["id"] for r in get(client, "/fa-rules")["items"]] == ["FA-1", "FA-2", "FA-3", "FA-4", "FA-5"]
    assert get(client, "/first-articles/FAI-8001")["drawing_revision"] == "B"
    missing = get(client, "/first-articles/FAI-8099/check", 404)
    assert missing["detail"].startswith("No first article report with id FAI-8099.") and "nothing was saved" in missing["detail"]


def test_a_first_article_arrives_from_fai_8070(client):
    r = client.post("/admin/simulate/first-article-submitted", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "FAI-8070"
    assert check(client, "FAI-8070")["proposal_the_rules_give"] == (
        "for the quality engineer, every characteristic in tolerance, ready to accept")


def test_a_saved_check_is_a_draft_and_changes_nothing(client):
    before = get(client, "/first-articles/FAI-8002/check")
    body = {"rows": [{"point": "balloon 1", "what_the_records_show": "31.990, outside", "mark": "out of tolerance"}],
            "proposal": "Proposal: for the quality engineer, characteristics out of tolerance."}
    saved = client.post("/qms/first-articles/FAI-8002/first-article-checks", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/first-articles/FAI-8002/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"first_article_checks": 1}
    assert get(client, "/first-articles/FAI-8002")["status"] == "submitted"
    refused = client.post("/qms/first-articles/FAI-8002/first-article-checks", json={**body, "proposal": "accept it"},
                          headers=H)
    assert refused.status_code == 422

"""The QMS's part approval packages: every read of the part approval sections of scenarios/qms-8-approvals.md, proved
against the service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Production Part Approval Check

def approval(client, pid):
    return get(client, f"/part-approvals/{pid}/check")["added_by_the_company"]


def marks(client, pid):
    return {r["item"]: r["standing"] for r in approval(client, pid)["check_rows"]}


def test_a_complete_package_with_a_value_on_its_limit_and_an_index_of_1_67(client):
    m = marks(client, "PAP-7901")
    assert set(m.values()) == {"present"} and len(m) == 7
    assert approval(client, "PAP-7901")["proposal_the_rules_give"] == (
        "for the supplier quality engineer, complete for the level, ready to decide")


def test_a_result_outside_and_an_index_below_fail(client):
    rows = {r["item"]: r for r in approval(client, "PAP-7902")["check_rows"]}
    assert rows["dimensional results"]["standing"] == "failing" and rows["dimensional results"]["facts"]["outside"] == [1]
    assert rows["capability study"]["standing"] == "failing" and rows["capability study"]["facts"]["below"] == [1]
    assert approval(client, "PAP-7902")["proposal_the_rules_give"] == "for the supplier quality engineer, elements failing the drawing"


def test_a_balloon_without_a_result_and_documents_missing(client):
    m = marks(client, "PAP-7903")
    assert m["dimensional results"] == "missing" and m["control plan"] == "missing" and m["process flow"] == "missing"
    assert approval(client, "PAP-7903")["proposal_the_rules_give"] == "for the supplier quality engineer, elements missing for the level"


def test_an_earlier_drawing_revision_fails_and_level_2_asks_no_capability(client):
    m = marks(client, "PAP-7904")
    assert m["drawing"] == "failing" and "capability study" not in m
    assert marks(client, "PAP-7905")["material results"] == "missing"


def test_a_drawing_not_held_cannot_be_told(client):
    assert marks(client, "PAP-7906") == {"drawing": "cannot tell", "warrant": "present"}
    assert approval(client, "PAP-7906")["proposal_the_rules_give"] == "for the supplier quality engineer, cannot tell: records missing"


def test_the_rules_the_drawings_and_a_package_not_held(client):
    assert [r["id"] for r in get(client, "/pa-rules")["items"]] == ["PA-1", "PA-2", "PA-3", "PA-4", "PA-5"]
    assert get(client, "/drawings")["count"] == 10
    assert get(client, "/part-approvals/PAP-7901")["level"] == 3
    missing = get(client, "/part-approvals/PAP-7999/check", 404)
    assert missing["detail"].startswith("No part approval package with id PAP-7999.") and "nothing was saved" in missing["detail"]


def test_a_package_arrives_from_pap_7970(client):
    r = client.post("/admin/simulate/part-approval-submitted", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "PAP-7970"
    assert set(marks(client, "PAP-7970").values()) == {"present"}


def test_a_saved_check_is_a_draft_and_changes_nothing(client):
    before = get(client, "/part-approvals/PAP-7902/check")
    body = {"rows": [{"point": "dimensional results", "what_the_records_show": "3.86, outside", "mark": "failing"}],
            "proposal": "Proposal: for the supplier quality engineer, elements failing the drawing."}
    saved = client.post("/qms/part-approvals/PAP-7902/part-approval-checks", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/part-approvals/PAP-7902/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"part_approval_checks": 1}
    assert get(client, "/part-approvals/PAP-7902")["status"] == "submitted"
    refused = client.post("/qms/part-approvals/PAP-7902/part-approval-checks", json={**body, "proposal": "approve it"},
                          headers=H)
    assert refused.status_code == 422

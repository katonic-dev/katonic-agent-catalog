"""The QMS inspection lots: every read of the inspection readiness sections of scenarios/qms-6-inspection.md, proved
against the service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Inspection Readiness Check

def ready(client, lid):
    return get(client, f"/inspection-lots/{lid}/check")["added_by_the_company"]


def marks(client, lid):
    return {r["item"]: r["standing"] for r in ready(client, lid)["check_rows"]}


def test_a_lot_ready_on_every_point(client):
    assert set(marks(client, "ILT-7601").values()) == {"ready"}
    assert ready(client, "ILT-7601")["proposal_the_rules_give"] == "for the quality engineer, ready to inspect"


def test_a_gauge_due_on_the_day_of_the_lot_is_ready_and_the_day_before_is_not(client):
    m = marks(client, "ILT-7602")
    assert m["gauge GAU-323"] == "ready" and m["gauge GAU-324"] == "not ready"
    assert ready(client, "ILT-7602")["proposal_the_rules_give"] == \
        "for the quality engineer, not ready: items to clear before the inspection"


def test_a_specification_moved_on_is_not_ready(client):
    row = {r["item"]: r for r in ready(client, "ILT-7603")["check_rows"]}["specification SPC-8215"]
    assert row["standing"] == "not ready" and row["facts"] == {"revision": "B", "wanted": "A"}


def test_an_authorisation_that_lapses_before_the_lot_does_not_cover_it(client):
    row = {r["item"]: r for r in ready(client, "ILT-7604")["check_rows"]}["inspector"]
    assert row["standing"] == "not ready" and row["facts"]["needed"] == "critical" and row["facts"]["covered"] is False


def test_a_plan_not_held_cannot_be_told_and_a_draft_is_not_ready(client):
    assert marks(client, "ILT-7605") == {"plan": "cannot tell", "inspector": "cannot tell"}
    assert ready(client, "ILT-7605")["proposal_the_rules_give"] == "for the quality engineer, cannot tell: records missing"
    m = marks(client, "ILT-7606")
    assert m["plan"] == "not ready" and m["inspector"] == "not ready"


def test_the_rules_the_records_and_a_lot_not_held(client):
    assert [r["id"] for r in get(client, "/ik-rules")["items"]] == ["IK-1", "IK-2", "IK-3", "IK-4", "IK-5"]
    assert get(client, "/inspection-plans")["count"] == 5
    assert get(client, "/inspector-authorisations")["count"] == 4
    assert get(client, "/inspection-lots/ILT-7601")["plan_id"] == "IPL-7601"
    missing = get(client, "/inspection-lots/ILT-7699/check", 404)
    assert missing["detail"].startswith("No inspection lot with id ILT-7699.") and "nothing was saved" in missing["detail"]


def test_an_inspection_lot_arrives_from_ilt_7670(client):
    r = client.post("/admin/simulate/inspection-lot-created", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "ILT-7670"
    assert set(marks(client, "ILT-7670").values()) == {"ready"}


def test_a_saved_check_is_a_draft_and_changes_nothing(client):
    before = get(client, "/inspection-lots/ILT-7602/check")
    body = {"rows": [{"point": "gauge GAU-324", "what_the_records_show": "due before", "mark": "not ready"}],
            "proposal": "Proposal: for the quality engineer, not ready: items to clear before the inspection."}
    saved = client.post("/qms/inspection-lots/ILT-7602/readiness-checks", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/inspection-lots/ILT-7602/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"inspection_readiness_checks": 1}
    refused = client.post("/qms/inspection-lots/ILT-7602/readiness-checks", json={**body, "proposal": "start it"}, headers=H)
    assert refused.status_code == 422

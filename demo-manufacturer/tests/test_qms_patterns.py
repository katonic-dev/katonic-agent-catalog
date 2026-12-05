"""The QMS's quality review areas: every read of the repeat non-conformance pattern sections of scenarios/qms-7-patterns.md,
proved against the service, the window's first day, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Repeat Non-Conformance Pattern List

def patterns(client, aid):
    return get(client, f"/review-areas/{aid}/check")["added_by_the_company"]


def marks(client, aid):
    return {r["item"]: r["standing"] for r in patterns(client, aid)["check_rows"]}


def test_patterns_by_characteristic_work_centre_and_supplier(client):
    m = marks(client, "QRA-7801")
    assert m["characteristic SPC-8221"] == "pattern" and m["work centre WC-111"] == "pattern"
    assert m["supplier SUP-3105"] == "pattern" and m["work centre WC-121"] == "below the count"
    assert patterns(client, "QRA-7801")["proposal_the_rules_give"] == (
        "for the quality manager, corrective actions to propose: patterns over the count")


def test_the_first_day_of_the_window_counts_and_the_day_before_does_not(client):
    p = patterns(client, "QRA-7801")
    assert p["window_from"] == "2026-09-01"
    rows = {r["item"]: r for r in p["check_rows"]}
    assert rows["characteristic SPC-8221"]["facts"]["reports"] == ["NCR-7813", "NCR-7812", "NCR-7811"]
    assert "not counted, raised before 1 Sep 2026: NCR-8112, NCR-7814" in p["headline"]


def test_repeats_under_every_count(client):
    assert set(marks(client, "QRA-7802").values()) == {"below the count"}
    assert patterns(client, "QRA-7802")["proposal_the_rules_give"] == "for the quality manager, no pattern over the counts"


def test_a_specification_not_held_and_an_area_with_no_report(client):
    assert marks(client, "QRA-7803")["characteristic SPC-8299"] == "cannot tell"
    assert patterns(client, "QRA-7803")["proposal_the_rules_give"] == "for the quality manager, cannot tell: records missing"
    assert marks(client, "QRA-7804") == {"reports": "none"}


def test_the_rules_the_areas_and_an_area_not_held(client):
    assert [r["id"] for r in get(client, "/rn-rules")["items"]] == ["RN-1", "RN-2", "RN-3", "RN-4", "RN-5"]
    assert get(client, "/review-areas")["count"] == 4
    assert get(client, "/review-areas/QRA-7801")["work_centre_ids"][0] == "WC-111"
    missing = get(client, "/review-areas/QRA-7899/check", 404)
    assert missing["detail"].startswith("No quality review area with id QRA-7899.") and "nothing was saved" in missing["detail"]


def test_a_saved_list_is_a_draft_and_changes_nothing(client):
    before = get(client, "/review-areas/QRA-7801/check")
    body = {"rows": [{"point": "characteristic SPC-8221", "what_the_records_show": "3 reports", "mark": "pattern"}],
            "proposal": "Proposal: for the quality manager, corrective actions to propose: patterns over the count."}
    saved = client.post("/qms/review-areas/QRA-7801/pattern-lists", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/review-areas/QRA-7801/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"pattern_lists": 1}
    assert "pattern_drafts" not in get(client, "/review-areas")["items"][0]
    assert get(client, "/non-conformances/NCR-7811")["status"] == "open"
    refused = client.post("/qms/review-areas/QRA-7801/pattern-lists", json={**body, "proposal": "open it"}, headers=H)
    assert refused.status_code == 422

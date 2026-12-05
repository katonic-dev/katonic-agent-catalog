"""The QMS's declaration gaps: every read of the declaration sections of scenarios/qms-12-declarations.md, proved against
the service, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Material Compliance Declaration Gap List

def gaps(client, sid):
    return get(client, f"/compliance-scopes/{sid}/check")["added_by_the_company"]


def marks(client, sid):
    return {r["item"]: r["standing"] for r in gaps(client, sid)["check_rows"]}


def test_a_declaration_expired_and_a_component_with_none(client):
    assert marks(client, "MCG-9001") == {"item ITM-1001": "expired", "item ITM-1002": "missing"}
    rows = {r["item"]: r for r in gaps(client, "MCG-9001")["check_rows"]}
    assert rows["item ITM-1001"]["facts"]["expired"] == ["ITM-2204"] and rows["item ITM-1001"]["facts"]["components"] == 7
    assert rows["item ITM-1002"]["facts"]["missing"] == ["ITM-2212"] and rows["item ITM-1002"]["source"] == "ITM-1002/B"
    assert gaps(client, "MCG-9001")["proposal_the_rules_give"] == (
        "for the quality manager, finished items with a declaration failing, expired or missing to follow up")


def test_a_substance_over_its_limit_comes_before_a_result_not_given(client):
    row = gaps(client, "MCG-9002")["check_rows"][0]
    assert row["standing"] == "failing" and row["facts"]["failing"] == ["ITM-2223"] and row["facts"]["incomplete"] == ["ITM-2224"]
    assert "cadmium 150 ppm, limit 100 ppm" in row["sentence"]


def test_an_incomplete_declaration_cannot_be_told_and_a_full_one_is_declared(client):
    assert marks(client, "MCG-9003") == {"item ITM-2201": "cannot tell", "item ITM-2203": "declared"}
    assert gaps(client, "MCG-9003")["proposal_the_rules_give"] == "for the quality manager, cannot tell: declarations incomplete"


def test_the_rules_the_lists_and_a_scope_not_held(client):
    assert [r["id"] for r in get(client, "/mc-rules")["items"]] == ["MC-1", "MC-2", "MC-3", "MC-4", "MC-5"]
    assert get(client, "/restricted-substances")["count"] == 5
    assert get(client, "/declarations")["count"] == 16
    assert get(client, "/compliance-scopes/MCG-9003")["item_ids"] == ["ITM-2201", "ITM-2203"]
    missing = get(client, "/compliance-scopes/MCG-9099/check", 404)
    assert missing["detail"].startswith("No compliance scope with id MCG-9099.") and "nothing was saved" in missing["detail"]


def test_a_saved_list_is_a_draft_and_changes_nothing(client):
    before = get(client, "/compliance-scopes/MCG-9001/check")
    body = {"rows": [{"point": "item ITM-1001", "what_the_records_show": "MDC-9014 expired", "mark": "expired"}],
            "proposal": "Proposal: for the quality manager, finished items with a declaration failing, expired or missing to "
                        "follow up."}
    saved = client.post("/qms/compliance-scopes/MCG-9001/declaration-gap-lists", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/compliance-scopes/MCG-9001/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"declaration_gap_lists": 1}
    refused = client.post("/qms/compliance-scopes/MCG-9001/declaration-gap-lists", json={**body, "proposal": "write to them"},
                          headers=H)
    assert refused.status_code == 422

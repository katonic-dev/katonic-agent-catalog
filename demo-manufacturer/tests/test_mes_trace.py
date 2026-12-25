"""The MES lot genealogy: every read of the lot trace sections of scenarios/mes-5-trace.md, proved against the service,
the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/mes{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Lot Trace and Recall Scope

def trace(client, lot):
    return get(client, f"/lots/{lot}/check")["added_by_the_company"]


def marks(client, lot):
    return {r["item"]: r["standing"] for r in trace(client, lot)["check_rows"]}


def test_units_with_customers_units_in_the_plant_and_stock(client):
    assert marks(client, "LOT-7501") == {"lot": "recorded", "stock LOT-7501 at PLT-1": "in stock", "in plant PLT-1": "in plant",
                                         "customer CUS-5101": "shipped", "customer CUS-5102": "shipped"}
    rows = {r["item"]: r for r in trace(client, "LOT-7501")["check_rows"]}
    assert rows["customer CUS-5101"]["facts"] == {"serials": ["SN-40-26101", "SN-40-26102"], "count": 2}
    assert trace(client, "LOT-7501")["proposal_the_rules_give"] == \
        "for the quality manager, containment and recall scope: units with customers"


def test_the_trace_follows_a_lot_made_from_the_suspect_lot(client):
    rows = {r["item"]: r for r in trace(client, "LOT-7502")["check_rows"]}
    assert rows["made lot LOT-7512"]["facts"] == {"from_lot": "LOT-7502"}
    assert rows["stock LOT-7512 at PLT-1"]["facts"]["quantity"] == 16 and rows["in plant PLT-1"]["facts"]["count"] == 4
    assert trace(client, "LOT-7502")["proposal_the_rules_give"] == "for the quality manager, containment scope: inside the plants"


def test_stock_only_and_nothing_to_contain(client):
    assert marks(client, "LOT-7503") == {"lot": "recorded", "stock LOT-7503 at PLT-1": "in stock",
                                         "stock LOT-7503 at LN-12": "in stock"}
    assert marks(client, "LOT-7506") == {"lot": "recorded", "use": "none"}
    assert trace(client, "LOT-7506")["proposal_the_rules_give"] == "for the quality manager, nothing to contain"


def test_a_use_naming_a_serial_not_held_cannot_be_told(client):
    assert marks(client, "LOT-7504")["use USE-7522"] == "cannot tell"
    assert trace(client, "LOT-7504")["proposal_the_rules_give"] == "for the quality manager, cannot tell: records missing"


def test_every_unit_with_one_customer(client):
    assert marks(client, "LOT-7505") == {"lot": "recorded", "customer CUS-5103": "shipped"}


def test_the_rules_the_records_and_a_lot_not_held(client):
    assert [r["id"] for r in get(client, "/ry-rules")["items"]] == ["RY-1", "RY-2", "RY-3", "RY-4", "RY-5"]
    assert get(client, "/lot-uses?lot_id=LOT-7501")["count"] == 6
    assert get(client, "/serials")["count"] == 14
    assert get(client, "/lots/LOT-7501")["status"] == "suspect"
    missing = get(client, "/lots/LOT-7599/check", 404)
    assert missing["detail"].startswith("No lot with id LOT-7599.") and "nothing was saved" in missing["detail"]


def test_a_suspect_lot_arrives_from_lot_7570(client):
    r = client.post("/admin/simulate/lot-held-as-suspect", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "LOT-7570"
    assert marks(client, "LOT-7570") == {"lot": "recorded", "stock LOT-7570 at PLT-1": "in stock"}


def test_a_saved_trace_is_a_draft_and_changes_nothing(client):
    before = get(client, "/lots/LOT-7501/check")
    body = {"rows": [{"point": "customer CUS-5101", "what_the_records_show": "2 units", "mark": "shipped"}],
            "proposal": "Proposal: for the quality manager, containment and recall scope: units with customers."}
    saved = client.post("/mes/lots/LOT-7501/lot-traces", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/lots/LOT-7501/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"lot_traces": 1}
    refused = client.post("/mes/lots/LOT-7501/lot-traces", json={**body, "proposal": "recall them"}, headers=H)
    assert refused.status_code == 422


def test_the_uses_of_a_lot_are_found_however_its_id_is_written(client):
    held = get(client, "/lot-uses?lot_id=LOT-7501")
    assert get(client, "/lot-uses?lot_id=lot-7501") == get(client, "/lot-uses?lot_id=%20LOT-7501%20") == held
    assert get(client, "/lot-uses?lot_id=")["count"] == get(client, "/lot-uses")["count"]


def test_what_a_lot_received_is_what_was_used_and_what_is_left(client):
    for lot in ("LOT-7501", "LOT-7502", "LOT-7503", "LOT-7504", "LOT-7505", "LOT-7512"):
        held = get(client, f"/lots/{lot}")
        used = sum(u["quantity"] for u in get(client, f"/lot-uses?lot_id={lot}")["items"])
        assert held["quantity"] == used + sum(s["quantity"] for s in held["stock"]), lot

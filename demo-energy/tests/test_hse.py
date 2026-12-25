"""The HSE system: the records as held. Each check has its cases in check_cases.py and its agent's step test."""
from conftest import H


def test_a_permit_an_incident_names_was_running_when_it_happened(store):
    for i in store.data["hs_incidents"].values():
        if i["permit_id"]:
            p = store.data["op_permits"][i["permit_id"]]
            assert p["start_at"] <= i["occurred_at"] <= p["end_at"], i["id"]


def test_the_search_names_the_places_the_procedures_cover(client):
    first = client.get("/hse/procedures/SP-1", headers=H).json()["text"]
    said = client.get("/hse/openapi.json").json()["paths"]["/procedures"]["get"]["description"]
    for place in ("Tolland Alpha installation", "Brackwater terminal"):
        assert place in first and place in said
    assert "retail" not in first and "retail" not in said

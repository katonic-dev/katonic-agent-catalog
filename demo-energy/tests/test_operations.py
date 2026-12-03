"""The operations system: the records as held. The checks of a permit and of a change have their own tests below."""
from conftest import H


def test_a_person_is_read_with_their_competences(client):
    p = client.get("/operations/people/PER-3006", headers=H).json()
    assert p["name"] == "Marit Osgood" and {c["competence"] for c in p["competences"]} == {"gas tester", "performing authority"}


def test_the_people_are_found_by_any_word(client):
    found = client.get("/operations/people", params={"q": "gas tester"}, headers=H).json()
    assert {p["id"] for p in found["items"]} >= {"PER-3004", "PER-3006"}


def test_a_permit_is_read_as_held_without_its_drafts(client):
    p = client.get("/operations/permits/PTW-4101", headers=H).json()
    assert p["permit_type"] == "hot work" and p["asset_id"] == "AST-2203" and len(p["isolations"]) == 2
    assert not any(k.endswith("_drafts") for k in p)


def test_the_rules_and_the_procedure_are_read_whole(client):
    assert [r["id"] for r in client.get("/operations/control-of-work-rules", headers=H).json()["items"]] == \
        [f"CW-{n}" for n in range(1, 7)]
    assert [r["id"] for r in client.get("/operations/change-procedure", headers=H).json()["items"]] == \
        [f"MC-{n}" for n in range(1, 7)]


def test_a_change_is_read_as_held(client):
    c = client.get("/operations/changes/MOC-3102", headers=H).json()
    assert c["risk_class"] == "high" and c["status"] == "in review"


def test_an_id_the_system_does_not_hold_is_named(client):
    for path, ident in (("/operations/permits/PTW-4199", "PTW-4199"), ("/operations/changes/MOC-3199", "MOC-3199"),
                        ("/operations/people/PER-3999", "PER-3999")):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and ident in r.json()["detail"] and "nothing was saved" in r.json()["detail"]

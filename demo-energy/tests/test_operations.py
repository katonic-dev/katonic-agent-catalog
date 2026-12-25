"""The operations system: the records as held. The checks of a permit and of a change have their own tests below."""
from pathlib import Path

from conftest import H, TODAY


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


def test_a_change_is_raised_before_its_reviews_and_approvals(store):
    for c in store.data["op_changes"].values():
        for step in c["reviews"] + c["approvals"]:
            assert c["raised_on"] <= step["on"], c["id"]
        assert c["status"] != "in use" or c["raised_on"] <= c["starts_on"], c["id"]


def test_a_permit_that_arrives_was_requested_on_the_company_date(client):
    for _ in range(2):
        made = client.post("/admin/simulate/permit-requested", headers=H).json()
        p = client.get(f"/operations/permits/{made['item_id']}", headers=H).json()
        assert p["requested_at"] == TODAY + "T08:10" and p["start_at"][:10] > TODAY


def test_a_change_that_arrives_is_raised_on_the_company_date_with_no_review_or_approval(client):
    for title, risk in (("Temporary clamp", "medium"), ("New chemical injection point", "high")) * 2:
        made = client.post("/admin/simulate/change-raised", headers=H).json()
        c = client.get(f"/operations/changes/{made['item_id']}", headers=H).json()
        assert c["title"].startswith(title) and c["risk_class"] == risk and c["status"] == "in review"
        assert c["raised_on"] == TODAY and c["reviews"] == [] and c["approvals"] == [] and c["starts_on"] > TODAY
        worked = client.get(f"/operations/changes/{made['item_id']}/review", headers=H).json()["added_by_the_company"]
        assert worked["proposal_the_rules_give"] == "for the change authority, items missing before decision"
        assert "raised 30 Nov 2026" in worked["headline"]


def test_every_hot_work_permit_that_arrives_is_ready_for_review(client):
    for n in range(60):
        made = client.post("/admin/simulate/permit-requested", headers=H).json()
        worked = client.get(f"/operations/permits/{made['item_id']}/review", headers=H).json()["added_by_the_company"]
        wanted = ("ready for review", "items missing before review")[n % 2]
        assert worked["proposal_the_rules_give"] == f"for the area authority, {wanted}", made["item_id"]
        assert "conflict" not in worked["rules_by_standing"], made["item_id"]


def test_the_page_lists_every_competence_a_person_holds(store):
    lines = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8").splitlines()
    for p in store.data["op_people"].values():
        row = next((x for x in lines if x.startswith(f"| {p['id']} {p['name']} |")), "")
        assert row or not p["competences"], p["id"]
        for c in p["competences"]:
            assert c["competence"] in row, f"{p['id']}: {c['competence']}"

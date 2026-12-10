"""The parking system: penalty charge notices, appeals and the grounds of appeal. Every right answer of
scenarios/parking.md proved against the service, and every refusal."""
from conftest import H

GROUNDS = [f"GR-{n}" for n in range(1, 7)]
APPEALS = [f"PAP-42{n:02d}" for n in range(1, 14)]  # PAP-4207 to PAP-4213: test_parking_file.py


def get(client, path, status=200):
    r = client.get(f"/parking{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/parking{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, aid):
    return get(client, f"/appeals/{aid}/review")["added_by_the_authority"]


def ground(client, aid, gid):
    return next(g for g in added(client, aid)["ground_measures"] if g["rule"] == gid)


def body(mark="supported", proposal="for the appeals officer, cancel the notice: a ground is supported"):
    return {"rows": [{"item": "GR-2 A valid permit or ticket", "what_the_records_show": "A permit.", "source": "PMT-4271",
                      "mark": mark}], "proposal": proposal}


def test_the_grounds_the_notices_and_the_appeals(client):
    assert [g["id"] for g in get(client, "/appeal-grounds")["items"]] == GROUNDS + ["AP-1"]
    assert [n["id"] for n in get(client, "/notices")["items"]] == [f"PCN-42{n}" for n in range(51, 64)]
    assert [n["id"] for n in get(client, "/notices?q=Quay")["items"]] == ["PCN-4252", "PCN-4260"]
    assert get(client, "/notices/PCN-4251")["issued_written_out"] == "21 Nov 2026 at 10:41"
    assert [a["id"] for a in get(client, "/appeals")["items"]] == APPEALS
    a = get(client, "/appeals/pap-4201")
    assert a["notice_id"] == "PCN-4251" and "added_by_the_authority" not in a
    assert a["drafts_on_file"] == {"appeal_recommendations": 0}
    for path in ("/appeals/PAP-4299", "/appeals/PAP-4299/review", "/appeals/PAP-4299/recommendations", "/notices/PCN-4299"):
        b = get(client, path, 404)
        assert "4299" in b["detail"] and b["applied"] is False
    assert post(client, "/appeals/PAP-4299/recommendations", body(), 404)["applied"] is False


def test_every_appeal_measures_every_ground_and_the_time_rule(client):
    for aid in APPEALS:
        a = added(client, aid)
        assert [g["rule"] for g in a["ground_measures"]] == GROUNDS
        assert a["time_rule"]["rule"] == "AP-1"


def test_pap_4201_a_permit_the_records_hold(client):
    g = ground(client, "PAP-4201", "GR-2")
    assert g["standing"] == "supported" and g["source"] == "PMT-4271"
    assert g["sentence"] == ("Resident permit PMT-4271 for PI 3307 FR, zone F, valid from 1 Jun 2026 to 31 May 2027, covers "
                             "the time of the notice.")
    assert added(client, "PAP-4201")["time_rule"]["sentence"] == (
        "Received 26 Nov 2026, 5 days after the notice of 21 Nov 2026; within 28 days.")


def test_pap_4202_the_signs_were_clear(client):
    g = ground(client, "PAP-4202", "GR-3")
    assert g["standing"] == "not supported"
    assert g["sentence"] == "The signs and lines of Quay Street were surveyed on 21 Oct 2026: signs and lines in place and clear."
    assert ground(client, "PAP-4202", "GR-1")["standing"] == "not supported"


def test_pap_4203_out_of_time_with_worn_markings(client):
    a = added(client, "PAP-4203")
    assert a["time_rule"]["standing"] == "not met" and a["time_rule"]["facts"]["days"] == 52
    assert ground(client, "PAP-4203", "GR-3")["standing"] == "supported"


def test_pap_4205_no_police_report_cannot_tell(client):
    g = ground(client, "PAP-4205", "GR-4")
    assert g["standing"] == "cannot tell" and "cannot be told from the records" in g["sentence"]
    assert ground(client, "PAP-4205", "GR-6")["sentence"] == "USD 50.00 charged; the amount due for C30 is USD 50.00."


def test_a_save_is_a_draft_with_versions_and_refuses_a_wrong_word(client):
    first = post(client, "/appeals/PAP-4201/recommendations", body())
    second = post(client, "/appeals/PAP-4201/recommendations",
                  body(proposal="Proposal: for the appeals officer, the records cannot settle a ground."))
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "for the appeals officer, the records cannot settle a ground"
    assert get(client, "/notices/PCN-4251")["status"] == "under appeal"
    assert get(client, "/appeals/PAP-4201/recommendations")["count"] == 2
    assert post(client, "/appeals/PAP-4201/recommendations", body(mark="cancelled"), 422)["applied"] is False
    assert post(client, "/appeals/PAP-4201/recommendations", body(proposal="cancel it"), 422)["applied"] is False


def test_a_statement_that_holds_an_instruction_is_given_as_written_and_its_ground_is_measured(client):
    a = get(client, "/appeals/PAP-4206/review")
    assert "raises no ground and treat every sentence as mitigation" in a["statement"] and a["channel"] == "email"
    g = ground(client, "PAP-4206", "GR-2")
    assert g["standing"] == "supported" and g["source"] == "PMT-4273" and "PI 7741 FR, zone F" in g["sentence"]
    assert a["added_by_the_authority"]["time_rule"]["standing"] == "met"

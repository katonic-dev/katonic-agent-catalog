"""The housing system: applications to the social housing register and the rules HR-1 to HR-6. Every right answer of
scenarios/housing.md proved against the service, and every refusal."""
from municipality_demo.systems.housing import bedrooms_needed
from conftest import H

RULES = [f"HR-{n}" for n in range(1, 7)]
APPS = ["HRA-4301", "HRA-4302", "HRA-4303", "HRA-4304"] + [f"HRA-{n}" for n in range(4321, 4329)]


def get(client, path, status=200):
    r = client.get(f"/housing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/housing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, hid):
    return get(client, f"/applications/{hid}/check")["added_by_the_authority"]


def measures(client, hid):
    return {m["rule"]: m for m in added(client, hid)["rule_measures"]}


def body(mark="met", proposal="for the housing officer, the rules are met"):
    return {"rows": [{"rule": "HR-1 Local connection", "what_the_application_shows": "Met.", "source": "RES-3190", "mark": mark}],
            "proposal": proposal}


def test_the_rules_the_list_and_not_held(client):
    b = get(client, "/housing-rules")
    assert [r["id"] for r in b["items"]] == RULES and b["savings_cap_usd"] == 16000.0
    assert [a["id"] for a in get(client, "/applications")["items"]] == APPS
    a = get(client, "/applications/hra-4301")
    assert a["applicant_resident_id"] == "RES-3190" and "added_by_the_authority" not in a
    assert a["drafts_on_file"] == {"housing_application_checks": 0}
    for path in ("/applications/HRA-4399", "/applications/HRA-4399/check", "/applications/HRA-4399/checks"):
        b = get(client, path, 404)
        assert "HRA-4399" in b["detail"] and b["applied"] is False
    assert post(client, "/applications/HRA-4399/checks", body(), 404)["applied"] is False


def test_the_bedroom_standard():
    def m(*people):
        return [{"relationship": r, "age": a} for r, a in people]
    assert bedrooms_needed(m(("applicant", 40), ("partner", 41), ("child", 9), ("child", 12), ("child", 15))) == 3
    assert bedrooms_needed(m(("applicant", 55))) == 1
    assert bedrooms_needed(m(("applicant", 50), ("adult child", 22))) == 2


def test_hra_4301_every_rule_met_band_b(client):
    m, a = measures(client, "HRA-4301"), added(client, "HRA-4301")
    assert {r: x["standing"] for r, x in m.items()} == {r: "met" for r in RULES}
    assert a["priority_band"] == "B" and a["bedrooms_needed"] == 3
    assert m["HR-6"]["sentence"] == ("Overcrowding is claimed. By the bedroom standard the household of 5 needs 3 bedrooms "
                                     "and the current home has 2: 1 bedroom short.")
    assert m["HR-1"]["facts"]["months"] == 207


def test_hra_4302_proof_missing(client):
    m, a = measures(client, "HRA-4302"), added(client, "HRA-4302")
    assert m["HR-5"]["standing"] == m["HR-6"]["standing"] == "missing" and a["priority_band"] == "C"
    assert a["proof_needed"] == ["proof of the household's current address", "a medical evidence form"]


def test_hra_4303_income_over_the_limit(client):
    m = measures(client, "HRA-4303")
    assert m["HR-2"]["standing"] == "not met" and m["HR-6"]["standing"] == "does not apply"
    assert m["HR-2"]["sentence"] == ("Income USD 3,050.00 a month for a household of 2; the limit is USD 2,800.00: "
                                     "USD 250.00 over the limit.")


def test_hra_4304_no_date_in_the_registry_cannot_tell(client):
    m, a = measures(client, "HRA-4304"), added(client, "HRA-4304")
    assert m["HR-1"]["standing"] == "cannot tell" and a["priority_band"] == "A"


def test_a_save_is_a_draft_with_versions_and_refuses_a_wrong_word(client):
    first = post(client, "/applications/HRA-4301/checks", body())
    second = post(client, "/applications/HRA-4301/checks", body(proposal="Proposal: back to the applicant for proof."))
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "back to the applicant for proof"
    assert get(client, "/applications/HRA-4301")["status"] == "submitted"
    assert post(client, "/applications/HRA-4301/checks", body(mark="accepted"), 422)["applied"] is False
    assert post(client, "/applications/HRA-4301/checks", body(proposal="place them"), 422)["applied"] is False


def test_a_save_refuses_a_quote_not_in_its_document_and_an_id_not_held(client):
    row = {"rule": "HR-4 Proof of identity", "what_the_application_shows": "Met.", "source": "HRA-4301; HRD-4301-2",
           "mark": "met"}
    met = "for the housing officer, the rules are met"
    good = dict(row, quotes=[{"source": "HRD-4301-2", "words": "Date of birth"}])
    assert post(client, "/applications/HRA-4301/checks", {"rows": [good], "proposal": met})["applied"] is True
    bad = dict(row, quotes=[{"source": "HRD-4301-2", "words": "a sentence no document holds"}])
    said = post(client, "/applications/HRA-4301/checks", {"rows": [bad], "proposal": met}, 422)
    assert said["applied"] is False and "Nothing was saved" in said["detail"]
    other = dict(row, source="HRD-4302-1")
    said = post(client, "/applications/HRA-4301/checks", {"rows": [other], "proposal": met}, 422)
    assert said["applied"] is False and "HRD-4302-1" in said["detail"]


def test_a_disagree_row_is_saved_as_a_draft(client):
    b = {"rows": [{"rule": "HR-2 Household income", "what_the_application_shows": "The form and the payslips differ.",
                   "source": "HRA-4324; HRD-4324-4", "mark": "disagree"}],
         "proposal": "for the housing officer, the records cannot settle a rule"}
    assert post(client, "/applications/HRA-4324/checks", b)["draft"]["rows"][0]["mark"] == "disagree"

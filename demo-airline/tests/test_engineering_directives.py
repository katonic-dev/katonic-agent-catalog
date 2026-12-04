"""The engineering system, the part of Airworthiness Directive Applicability Pack: one read of a new directive with its
text in sentences, the date to comply by and the parts installed on the fleet, and the drafts of the pack."""
from conftest import H


def inputs(client, did: str):
    return client.get("/engineering/directives/%s/applicability-inputs" % did, headers=H)


def test_the_read_gives_the_directive_its_sentences_and_the_date_to_comply_by(client):
    answer = inputs(client, "dir-0603")
    assert answer.status_code == 200
    case = answer.json()
    worked = case["added_by_the_system"]
    assert case["id"] == "DIR-0603" and case["drafts_on_file"] == {"applicability_packs": 0}
    assert worked["comply_by"] == "2027-02-18"
    assert worked["headline"] == ("DIR-0603 Main landing gear side brace actuator, effective 20 Nov 2026, to be complied "
                                  "with within 90 days: by 18 Feb 2027.")
    assert worked["sentences"][0] == "Airworthiness directive DIR-0603."
    assert worked["sentences"][3] == "It does not apply to an actuator on which modification MOD-32-77 has been embodied."
    assert " ".join(worked["sentences"]) == case["text"]


def test_the_read_gives_every_installed_part_in_aircraft_order_and_judges_nothing(client):
    worked = inputs(client, "DIR-0604").json()["added_by_the_system"]
    parts = worked["installed_parts"]
    assert len(parts) == 12
    assert [(p["aircraft_id"], p["position"]) for p in parts] == sorted((p["aircraft_id"], p["position"]) for p in parts)
    held = {(p["aircraft_id"], p["position"]): p for p in parts}
    assert held[("ACF-303", "right")]["serial_number"] is None
    assert held[("ACF-304", "right")]["modifications"] is None
    assert held[("ACF-302", "right")]["modifications"] == ["MOD-32-77"]
    assert "rows" not in worked and "standing_by_item" not in worked


def test_a_directive_not_held_or_already_assessed_answers_404(client):
    answer = inputs(client, "DIR-0699")
    assert answer.status_code == 404
    assert answer.json()["detail"] == ("No directive with id DIR-0699. The engineering system holds no directive with that "
                                       "id. Nothing else was looked up and nothing was saved.")
    answer = inputs(client, "DIR-0601")
    assert answer.status_code == 404 and "already assessed" in answer.json()["detail"]


def test_the_lists_read_only(client):
    assert len(client.get("/engineering/new-directives", headers=H).json()["items"]) == 2
    assert len(client.get("/engineering/installed-parts", headers=H).json()["items"]) == 12


def test_a_draft_is_saved_with_its_version_and_changes_nothing_else(client):
    before = inputs(client, "DIR-0603").json()
    body = {"rows": [{"item": "ACF-302 left main landing gear side brace actuator, part 32-3110, s/n 2150",
                      "what_the_records_show": "Serial 2150 is within 2100 to 2199, both included.", "source": "DIR-0603 sentence 3",
                      "mark": "applies"}],
            "proposal": "for the engineer, an engineering order to raise", "summary": "One line.", "drafted_by": "a test"}
    saved = client.post("/engineering/directives/DIR-0603/applicability-packs", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = inputs(client, "DIR-0603").json()
    assert after["drafts_on_file"] == {"applicability_packs": 1}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/engineering/directives/DIR-0603/applicability-packs", headers=H).json()["items"]
    assert listed[-1]["proposal"] == "for the engineer, an engineering order to raise"


def test_a_draft_with_a_mark_or_a_proposal_not_in_the_lists_is_refused(client):
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "mark": "affected"}],
            "proposal": "for the engineer, an engineering order to raise"}
    assert client.post("/engineering/directives/DIR-0603/applicability-packs", json=body, headers=H).status_code == 422
    body["rows"][0]["mark"] = "applies"
    body["proposal"] = "ground the aircraft"
    assert client.post("/engineering/directives/DIR-0603/applicability-packs", json=body, headers=H).status_code == 422

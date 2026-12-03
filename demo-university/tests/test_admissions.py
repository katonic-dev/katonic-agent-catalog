"""The admissions system: applications and entry requirements, held to SCENARIOS.md."""
from conftest import H


def check(client, ident):
    return client.get(f"/admissions/applications/{ident}/check", headers=H).json()["added_by_the_university"]


def test_the_entry_requirements_and_the_table(client):
    body = client.get("/admissions/entry-requirements", headers=H).json()
    assert "ER-7" in str(body) and "Tessaly Leaving Award" not in str(body)


def test_app_5101_every_requirement_met_with_a_subject_exactly_on_the_minimum(client):
    w = check(client, "APP-5101")
    assert w["standing_by_item"] == {"ER-1": "met", "ER-2": "met", "ER-3": "met", "ER-4": "met", "ER-5": "met",
                                     "ER-6": "met", "ER-7": "does not apply"}
    assert "exactly on the minimum of 70" in w["measures"][1]["sentence"]


def test_app_5102_a_subject_below_the_minimum(client):
    w = check(client, "APP-5102")
    assert w["standing_by_item"]["ER-2"] == "not met" and "6 points short" in w["measures"][1]["sentence"]


def test_app_5103_a_certificate_and_a_reference_missing(client):
    w = check(client, "APP-5103")
    assert w["standing_by_item"]["ER-3"] == "missing" and w["standing_by_item"]["ER-4"] == "missing"
    assert "a reference" in w["measures"][3]["sentence"]


def test_app_5104_a_qualification_the_table_does_not_list_is_rules_silent(client):
    w = check(client, "APP-5104")
    assert w["standing_by_item"]["ER-1"] == "rules silent" and w["standing_by_item"]["ER-3"] == "met"
    assert "exactly on the minimum" in w["measures"][2]["sentence"]


def test_app_5105_late_for_the_early_closing_date_and_17_on_the_start_date(client):
    w = check(client, "APP-5105")
    assert w["standing_by_item"]["ER-6"] == "not met" and w["standing_by_item"]["ER-5"] == "met"
    assert "2 days after the early closing date of 21 Nov 2026" in w["measures"][5]["sentence"]
    assert "exactly on the limit" in w["measures"][4]["sentence"]


def test_an_application_not_held_is_a_404_that_writes_out_the_id(client):
    r = client.get("/admissions/applications/APP-5199/check", headers=H)
    assert r.status_code == 404 and "No application with id APP-5199." in r.json()["detail"]


def test_a_check_is_saved_as_a_draft_with_versions(client):
    w = check(client, "APP-5101")
    body = {"application_id": "APP-5101", "summary": "s", "drafted_by": "t",
            "proposal": "for the admissions tutor, every requirement met",
            "rows": [{"item": m["item"], "what_the_records_show": m["sentence"], "source": m["source"], "mark": m["standing"]}
                     for m in w["measures"]]}
    first = client.post("/admissions/applications/APP-5101/checks", json=body, headers=H)
    second = client.post("/admissions/applications/APP-5101/checks", json=body, headers=H)
    assert first.status_code == 200, first.text
    assert second.json()["draft"]["version"] == first.json()["draft"]["version"] + 1
    assert client.get("/admissions/applications/APP-5101", headers=H).json()["status"] == "received, awaiting a decision"


def test_the_arrival_adds_an_application(client, store):
    from uni_demo import events
    events.simulate(store, "application-received", wait=True)
    assert client.get("/admissions/applications/APP-5170", headers=H).status_code == 200

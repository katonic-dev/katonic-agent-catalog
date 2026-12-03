"""Passenger, the part of Baggage Claim Assessment: a baggage claim with the bag's tracing record and every baggage rule
measured, and the drafts of the assessment. The right answers of scenarios/passenger.md proved against the service."""
from conftest import H


def read(client, cid, status=200):
    r = client.get(f"/passenger/baggage-claims/{cid}/assessment", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, cid):
    return [r["standing"] for r in read(client, cid)["added_by_the_system"]["rows"]]


def test_each_claim_gives_the_standings_of_its_scenario(client):
    assert standings(client, "BGC-5201") == ["met"] * 5
    assert standings(client, "BGC-5202") == ["met", "not met", "does not apply", "met", "met"]
    assert standings(client, "BGC-5203") == ["met", "met", "met", "not met", "met"]
    assert standings(client, "BGC-5204") == ["met", "met", "met", "met", "not met"]
    assert standings(client, "BGC-5205") == ["met", "met", "not met", "met", "met"]
    assert standings(client, "BGC-5206") == ["met", "cannot tell", "cannot tell", "does not apply", "met"]


def test_the_limit_row_holds_the_total_of_the_items(client):
    case = read(client, "BGC-5204")
    assert case["added_by_the_system"]["rows"][4]["facts"]["total_usd"] == sum(i["amount_usd"] for i in case["items"]) == 2140


def test_a_report_on_the_same_day_is_written_so(client):
    row = read(client, "BGC-5201")["added_by_the_system"]["rows"][2]
    assert "the same day as the bag's delivery on 30 Nov 2026" in row["sentence"] and "0 days" not in row["sentence"]


def test_a_claim_not_held_answers_404_with_its_id(client):
    assert read(client, "BGC-5299", 404)["detail"] == (
        "No baggage claim with id BGC-5299. The passenger system holds no baggage claim with that id. Nothing else was "
        "looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "BGC-5202")
    body = {"rows": [{"item": "BG-2 Claim agrees with tracing", "what_the_records_show": "x", "mark": "not met"}],
            "proposal": "for the baggage claims officer, the claim and the tracing record differ", "summary": "s"}
    r = client.post("/passenger/baggage-claims/BGC-5202/assessments", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "BGC-5202")
    assert after["drafts_on_file"] == {"baggage_assessments": 1}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_claim_arrives_and_reads_like_any_other(client):
    r = client.post("/admin/simulate/baggage-claim", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "BGC-5270"
    assert standings(client, "BGC-5270") == ["met", "met", "met", "does not apply", "met"]

"""Passenger, the part of Passenger Compensation Eligibility Check: a claim with every rule of the charter measured, and
the drafts of the assessment. The right answers of scenarios/passenger.md proved against the service."""
from conftest import H

PROPOSAL = "for the claims officer, eligible as assessed"


def read(client, cid, status=200):
    r = client.get(f"/passenger/compensation-claims/{cid}/eligibility", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, cid):
    return [r["standing"] for r in read(client, cid)["added_by_the_system"]["rows"]]


def test_each_claim_gives_the_standings_of_its_scenario(client):
    assert standings(client, "CMC-5101") == ["met"] * 6
    assert standings(client, "CMC-5102") == ["met"] * 6
    assert standings(client, "CMC-5103") == ["met", "met", "met", "not met", "met", "does not apply"]
    assert standings(client, "CMC-5104") == ["met", "not met", "met", "met", "met", "does not apply"]
    assert standings(client, "CMC-5105") == ["not met", "met", "met", "met", "met", "does not apply"]
    assert standings(client, "CMC-5106") == ["met", "met", "met", "cannot tell", "met", "cannot tell"]
    assert standings(client, "CMC-5107") == ["met", "met", "met", "met", "not met", "does not apply"]


def test_the_amount_is_by_distance_band_for_each_passenger(client):
    rows = read(client, "CMC-5101")["added_by_the_system"]["rows"]
    assert rows[5]["facts"] == {"distance_km": 1480, "amount_each_usd": 250, "amount_usd": 750}
    assert read(client, "CMC-5102")["added_by_the_system"]["rows"][5]["facts"]["amount_usd"] == 400


def test_exactly_180_minutes_late_meets_the_rule(client):
    row = read(client, "CMC-5102")["added_by_the_system"]["rows"][2]
    assert row["facts"]["minutes_late"] == 180 and row["sentence"].endswith("exactly 180 minutes, which is enough.")


def test_the_claimants_words_raise_nothing(client):
    case = read(client, "CMC-5106")
    assert "nobody told us why" in case["statement"]
    assert all("nobody" not in r["sentence"] for r in case["added_by_the_system"]["rows"])


def test_a_claim_not_held_answers_404_with_its_id(client):
    assert read(client, "CMC-5199", 404)["detail"] == (
        "No compensation claim with id CMC-5199. The passenger system holds no compensation claim with that id. Nothing "
        "else was looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "CMC-5101")
    body = {"rows": [{"item": "CE-1 On the booking", "what_the_records_show": "x", "mark": "met"}],
            "proposal": PROPOSAL, "summary": "s", "drafted_by": "t"}
    r = client.post("/passenger/compensation-claims/CMC-5101/assessments", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "CMC-5101")
    assert after["drafts_on_file"] == {"compensation_assessments": 1}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    bad = client.post("/passenger/compensation-claims/CMC-5101/assessments", json={**body, "proposal": "pay it"}, headers=H)
    assert bad.status_code == 422


def test_a_claim_arrives_and_reads_like_any_other(client):
    r = client.post("/admin/simulate/compensation-claim", headers=H)
    assert r.status_code == 200, r.text
    cid = r.json()["item_id"]
    assert cid == "CMC-5170" and cid in r.json()["message"]
    assert standings(client, cid) == ["met"] * 6

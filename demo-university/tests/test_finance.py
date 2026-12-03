"""The finance system: fee accounts, held to SCENARIOS.md."""
from conftest import H


def review(client, ident):
    return client.get(f"/finance/fees/accounts/{ident}/review", headers=H).json()["added_by_the_university"]


def test_the_fee_rules_and_the_schedule(client):
    body = client.get("/finance/fees/rules", headers=H).json()
    assert body["count"] == 6 and {s["fee"] for s in body["schedule"]} == {9250.0, 18500.0}


def test_fee_5701_agrees(client):
    assert set(review(client, "FEE-5701")["standing_by_item"].values()) == {"agrees", "does not apply"}


def test_fee_5702_to_5705_one_exception_each(client):
    assert review(client, "FEE-5702")["standing_by_item"]["FE-3"] == "differs"
    w = review(client, "FEE-5703")
    assert w["standing_by_item"]["FE-4"] == "differs" and w["measures"][3]["source"] == "BNK-90032"
    assert review(client, "FEE-5704")["standing_by_item"]["FE-2"] == "records disagree"
    assert review(client, "FEE-5705")["standing_by_item"]["FE-6"] == "rules silent"


def test_a_balance_off_by_a_cent_differs(client, store):
    store.data["fn_fee_accounts"]["FEE-5701"]["balance_shown"] = 4625.01
    w = review(client, "FEE-5701")
    assert w["standing_by_item"]["FE-5"] == "differs" and "USD 4,625.00" in w["measures"][4]["sentence"]


def test_a_fee_account_not_held_is_a_404(client):
    r = client.get("/finance/fees/accounts/FEE-5799/review", headers=H)
    assert r.status_code == 404 and "No fee account with id FEE-5799." in r.json()["detail"]


def grant(client, ident):
    return client.get(f"/finance/grants/{ident}/review", headers=H).json()["added_by_the_university"]


def test_grt_5901_within_budget(client):
    assert set(grant(client, "GRT-5901")["standing_by_item"].values()) == {"within budget", "allowed"}


def test_grt_5902_to_5906_one_exception_each(client):
    w = grant(client, "GRT-5902")["standing_by_item"]
    assert w["GB-2"] == w["GB-3"] == "within tolerance"
    assert grant(client, "GRT-5903")["standing_by_item"]["GB-1"] == "over budget"
    assert grant(client, "GRT-5904")["standing_by_item"]["GB-5"] == "not allowed"
    assert grant(client, "GRT-5905")["standing_by_item"]["GB-5"] == "rules silent"
    assert grant(client, "GRT-5906")["standing_by_item"]["GB-5"] == "cannot tell"


def test_a_cent_past_the_tolerance_is_over_budget_and_a_day_outside_the_period_is_not_allowed(client, store):
    g = store.data["fn_grants"]["GRT-5902"]
    g["transactions"][2]["amount"] = 3300.01
    g["transactions"][0]["dated"] = g["ends_on"]
    g["transactions"][1]["dated"] = "2020-01-01"
    w = grant(client, "GRT-5902")
    assert w["standing_by_item"]["GB-3"] == "over budget" and w["standing_by_item"]["GB-6"] == "not allowed"
    assert w["measures"][5]["source"] == "TRN-59022"


def test_a_grant_not_held_is_a_404(client):
    r = client.get("/finance/grants/GRT-5999/review", headers=H)
    assert r.status_code == 404 and "No grant with id GRT-5999." in r.json()["detail"]

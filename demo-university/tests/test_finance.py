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

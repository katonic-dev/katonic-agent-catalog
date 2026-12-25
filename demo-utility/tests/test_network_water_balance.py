"""The network system, part 3: the monthly water balances and the loss rules. Every right answer of
scenarios/network-water-balance.md proved against the service, and every refusal."""
from pathlib import Path

import pytest

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "network-water-balance.md"
DISTRICTS = ["DMA-2101", "DMA-2102", "DMA-2103", "DMA-2104", "DMA-2105"]


def get(client, path, status=200):
    r = client.get(f"/network{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/network{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def body(districts=DISTRICTS, proposal="for the network loss manager, no district to follow up", mark="within allowance"):
    return {"rows": [{"district_id": x, "what_the_records_show": "Shows.", "rule": "LL-1", "source": "WBL-2608", "mark": mark}
                     for x in districts], "proposal": proposal}


def test_the_four_months_before_the_month_of_the_utility_date_are_held(client):
    every = get(client, "/water-balances")
    assert [b["period"] for b in every["items"]] == ["2026-07", "2026-08", "2026-09", "2026-10"]
    assert [b["id"] for b in every["items"]] == ["WBL-2607", "WBL-2608", "WBL-2609", "WBL-2610"]
    assert all(b["drafts_on_file"] == {"loss_reviews": 0} and "added_by_the_utility" not in b for b in every["items"])


@pytest.mark.parametrize("month", ["2026-10", "Oct 2026", "October 2026", "oct 2026"])
def test_a_month_is_read_in_each_of_its_forms(client, month):
    assert get(client, f"/water-balances/{month}")["period"] == "2026-10"


@pytest.mark.parametrize("month, standings", [
    ("2026-07", ["within allowance"] * 3 + ["cannot be told", "within allowance"]),
    ("2026-08", ["within allowance"] * 5),
    ("2026-09", ["within allowance", "unexplained loss"] + ["within allowance"] * 3),
    ("2026-10", ["meter to check"] + ["within allowance"] * 4)])
def test_each_month_is_measured_as_the_scenarios_say(client, month, standings):
    w = get(client, f"/water-balances/{month}")["added_by_the_utility"]
    assert [w["standing_by_district"][x] for x in DISTRICTS] == standings
    assert w["standings_sentence"].split(": ", 1)[1] in SCENARIOS.read_text(encoding="utf-8")


def test_the_figures_of_the_cases(client):
    sep = {m["district_id"]: m for m in get(client, "/water-balances/2026-09")["added_by_the_utility"]["district_measures"]}
    assert sep["DMA-2102"]["unexplained_loss_m3"] == 7824 and sep["DMA-2102"]["loss_share_of_inflow"] == "32.5%"
    aug = {m["district_id"]: m for m in get(client, "/water-balances/2026-08")["added_by_the_utility"]["district_measures"]}
    assert aug["DMA-2105"]["allowance_m3"] == 248 and aug["DMA-2105"]["loss_share_of_inflow"] == "15.0%" and aug["DMA-2105"]["rule"] == "LL-1"
    oct_ = {m["district_id"]: m for m in get(client, "/water-balances/2026-10")["added_by_the_utility"]["district_measures"]}
    assert oct_["DMA-2101"]["rule"] == "LL-3" and oct_["DMA-2101"]["unexplained_loss_m3"] == -2858
    jul = {m["district_id"]: m for m in get(client, "/water-balances/2026-07")["added_by_the_utility"]["district_measures"]}
    assert jul["DMA-2104"]["unexplained_loss_m3"] is None and jul["DMA-2104"]["rule"] == "LL-4"


def test_a_month_not_held(client):
    r = get(client, "/water-balances/2026-03", status=404)
    assert r["detail"].startswith("No water balance for Mar 2026.")
    post(client, "/water-balances/2026-03/loss-reviews", body(), status=404)


def test_a_review_is_a_draft_with_versions_and_the_balance_is_unchanged(client):
    before = get(client, "/water-balances/2026-08")
    first = post(client, "/water-balances/Aug 2026/loss-reviews", body(proposal="Proposal: for the network loss manager, no district to follow up."))
    second = post(client, "/water-balances/2026-08/loss-reviews", body())
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2 and first["period"] == "2026-08"
    assert first["draft"]["proposal"] == "for the network loss manager, no district to follow up"
    assert get(client, "/water-balances/2026-08/loss-reviews")["count"] == 2
    after = get(client, "/water-balances/2026-08")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bad", [body(DISTRICTS[:4]), body(DISTRICTS[:4] + ["DMA-2101"]), body(mark="leaking"),
                                 body(proposal="send the crew"), {"rows": [], "proposal": "for the network loss manager, no district to follow up"}])
def test_a_review_that_does_not_fit_the_balance_is_refused(client, bad):
    post(client, "/water-balances/2026-08/loss-reviews", bad, status=422)
    assert get(client, "/water-balances/2026-08/loss-reviews")["count"] == 0


def test_every_case_is_on_the_scenarios_page():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert all(c in text for c in ["WBL-2607", "WBL-2608", "WBL-2609", "WBL-2610", "Mar 2026"] + DISTRICTS)


def test_a_review_names_a_loss_rule_that_exists_and_keeps_the_ids_as_the_record_holds_them(client):
    sent = body([x.lower() for x in DISTRICTS])
    for r in sent["rows"]:
        r["rule"] = " ll-1 "
    saved = post(client, "/water-balances/2026-08/loss-reviews", sent)["draft"]["rows"]
    assert [r["district_id"] for r in saved] == DISTRICTS and {r["rule"] for r in saved} == {"LL-1"}
    sent["rows"][0]["rule"] = "LL-9"
    detail = post(client, "/water-balances/2026-08/loss-reviews", sent, status=422)["detail"]
    assert detail == "The loss review names LL-9, which is not a loss rule. Use LL-1 to LL-4. Nothing was saved."
    assert get(client, "/water-balances/2026-08/loss-reviews")["count"] == 1

"""The customer system: customers, accounts, bills, payments, tariff sections, arrangement requests, the policy and the hardship
register. Every right answer of scenarios/customer.md proved against the service, and every refusal."""
import copy
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from utility_demo.app import create_app
from utility_demo.seed import build_all
from conftest import H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)
CASES = ["BIL-5101", "BIL-5102", "BIL-5103", "BIL-5104", "BIL-5199", "PAR-7101", "PAR-7102", "PAR-7103", "PAR-7104", "PAR-7199"]
ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "scenarios" / "customer.md"
README = ROOT / "scenarios" / "customer-readme.md"


def get(client, path, status=200):
    r = client.get(f"/customer{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/customer{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def comparison(client, bid):
    return get(client, f"/bills/{bid}/comparison")["added_by_the_utility"]


def points(added):
    return {p["what_changed"]: p for p in added["points_worked_out"]}


def request(client, rid):
    return get(client, f"/arrangement-requests/{rid}")["added_by_the_utility"]


def rules(added):
    return {r["rule_id"]: r for r in added["policy_rules"]}


def explanation(mark="explained", proposal="for the care agent, the bill is explained", **extra):
    return {"rows": [{"what_changed": "days in the period", "what_the_records_show": "92 days against 61.", "source": "BIL-5101",
                      "mark": mark},
                     {"what_changed": "the reads", "what_the_records_show": "221 kWh catch-up.", "source": "BIL-5109",
                      "mark": "explained"}], "letter": "Dear customer.", "proposal": proposal, **extra}


def assessment(mark="met", proposal="for the care agent to offer", **extra):
    return {"rows": [{"rule_id": f"PA-{n}", "what_the_account_shows": "As the system gives it.", "mark": mark} for n in range(1, 7)],
            "options_to_offer": "Three options.", "proposal": proposal, **extra}


# ------------------------------------------------------------------ the fixed records

def test_the_accounts_are_on_the_usage_points_of_the_network_model(store):
    accs = store.data["cu_accounts"]
    fixed = {"ACC-3001": "UP-4103", "ACC-3004": "UP-4106", "ACC-3005": "UP-4105", "ACC-3010": "UP-4124", "ACC-3020": "UP-4125",
             "ACC-3007": "UP-4109", "ACC-3008": "UP-4102", "ACC-3009": "UP-4110"}
    for acc, up in fixed.items():
        assert accs[acc]["usage_point_ids"] == [up], acc
    ups = store.data["nw_usage_points"]
    for a in accs.values():
        for up in a["usage_point_ids"]:
            assert up in ups and ups[up]["service"] == a["service"] and ups[up]["premises"] == a["premises"], a["id"]
        assert a["customer_id"] in store.data["cu_customers"]


def test_every_bill_is_made_from_two_reads_the_meter_system_holds_and_its_lines_add_up(store):
    reads = store.data["md_reads"]
    rates = {sid: s["rates"] for sid, s in store.data["cu_tariff_sections"].items()}
    for b in store.data["cu_bills"].values():
        assert sum(Decimal(str(x["amount_usd"])) for x in b["lines"]) == Decimal(str(b["total_usd"])), b["id"]
        for side in ("opening", "closing"):
            br = b["reads"][side]
            mr = reads[br["read_id"]]
            assert (mr["meter_id"], mr["read_on"], mr["kind"]) == (b["meter_id"], br["read_on"], br["kind"]), b["id"]
            if (b["id"], side) != ("BIL-5104", "closing"):
                assert mr["value"] == br["value"], (b["id"], side)
        assert b["consumption"] == b["reads"]["closing"]["value"] - b["reads"]["opening"]["value"]
        use = [x for x in b["lines"] if x["charge"] != "supply charge"]
        assert sum(x["quantity"] for x in use) == b["consumption"]
        for x in b["lines"]:
            assert any(r["charge"] == x["charge"] and r["usd"] == x["rate_usd"] for r in rates[b["tariff_section_id"]]), b["id"]
    assert reads[store.data["cu_bills"]["BIL-5104"]["reads"]["closing"]["read_id"]]["value"] == 18240
    assert store.data["cu_bills"]["BIL-5104"]["reads"]["closing"]["value"] == 18402


def test_a_record_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path, start in (("/bills/BIL-5199", "No bill with id BIL-5199."), ("/bills/BIL-5199/comparison", "No bill with id BIL-5199."),
                        ("/bills/BIL-5199/explanations", "No bill with id BIL-5199."),
                        ("/arrangement-requests/PAR-7199", "No arrangement request with id PAR-7199."),
                        ("/arrangement-requests/PAR-7199/assessments", "No arrangement request with id PAR-7199."),
                        ("/accounts/ACC-3099", "No account with id ACC-3099."), ("/customers/CUS-2099", "No customer with id CUS-2099."),
                        ("/tariff-sections/TS-15", "No tariff section with id TS-15.")):
        body = get(client, path, 404)
        assert body["detail"].startswith(start) and body["applied"] is False, path
    assert "TS-1 to TS-14" in get(client, "/tariff-sections/TS-15", 404)["detail"]
    for path, body in (("/bills/BIL-5199/explanations", explanation()), ("/arrangement-requests/PAR-7199/assessments", assessment())):
        refused = post(client, path, body, 404)
        assert "nothing was saved" in refused["detail"]


def test_the_mcp_read_get_account_answers_with_the_account(client):
    body = get(client, "/accounts/ACC-3001")
    added = body["added_by_the_utility"]
    assert body["id"] == "ACC-3001" and body["usage_point_ids"] == ["UP-4103"] and body["tariff_section_id"] == "TS-1"
    assert [b["id"] for b in added["bills"]] == ["BIL-5105", "BIL-5106", "BIL-5107", "BIL-5108", "BIL-5109", "BIL-5101"]
    assert added["balance_usd"] == 412.30 and added["customer"]["name"] == "Mara Velloway"


def test_a_customer_lists_their_accounts_life_support_and_hardship(client):
    c = get(client, "/customers/CUS-2005")
    added = c["added_by_the_utility"]
    assert c["account_ids"] == ["ACC-3005", "ACC-3006"]
    assert [x["usage_point_id"] for x in added["life_support"]] == ["UP-4105", "UP-4121"]
    assert added["on_the_hardship_register"] is True and added["hardship_register_entry"]["id"] == "HR-01"
    assert [a["balance_usd"] for a in added["accounts"]] == [642.10, 139.65]


# ------------------------------------------------------------------ High Bill Explanation

def test_bil_5101_explained_by_the_catch_up_and_the_longer_period(client):
    added = comparison(client, "BIL-5101")
    this, prev, year = added["this_bill"], added["against_the_bill_before"], added["against_the_same_period_a_year_before"]
    assert (this["days"], this["consumption"], this["total_usd"], this["daily_average"]) == (92, 1078, 412.30, 11.72)
    assert (this["opening_read"]["kind"], this["closing_read"]["kind"]) == ("estimated", "actual")
    assert prev["bill"]["id"] == "BIL-5109" and (prev["bill"]["days"], prev["bill"]["total_usd"]) == (61, 198.40)
    assert (prev["total_change_usd"], prev["total_change_percent"], prev["days_change"]) == (213.90, 107.8, 31)
    assert (prev["consumption_change"], prev["consumption_times"], prev["daily_average_change_percent"]) == (620, 2.4, 56.1)
    lines = {x["charge"]: x for x in prev["lines"]}
    assert (lines["supply charge"]["change_usd"], lines["supply charge"]["change_percent"]) == (32.86, 50.8)
    assert (lines["electricity use"]["change_usd"], lines["electricity use"]["change_percent"]) == (181.04, 135.4)
    catch = added["estimated_reads"]
    assert catch["applies"] is True and catch["estimated_bills"] == ["BIL-5108", "BIL-5109"]
    assert (catch["billed_on_estimates"], catch["estimated_days"], catch["days_since_last_actual_read"]) == (1149, 153, 245)
    assert (catch["use_since_last_actual_read"], catch["daily_average_since_last_actual_read"]) == (2227, 9.09)
    assert (catch["use_of_this_period_at_that_average"], catch["catch_up"], catch["catch_up_usd_at_the_rate"]) == (836, 242, 70.66)
    assert catch["daily_average_without_the_catch_up"] == 9.09
    assert year["bill"]["id"] == "BIL-5105" and year["bill"]["daily_average"] == 9.3
    p = points(added)
    assert all(x["standing"] == "explained" for x in p.values()), p
    assert p["days in the period"]["sentence"].startswith("92 days against 61 on BIL-5109: 31 days more")
    assert "(-2.3%): about the same" in p["the same period a year before"]["sentence"]
    assert added["meter_flags"]["continuous_flow_days"] == 0 and added["meter_flags"]["reads_that_differ"] == []
    assert added["points_sentence"] == "Every point the system checks is explained. Overall: explained."
    assert added["overall_standing"] == "explained"
    assert p["the reads"]["sentence"].startswith("The 2 bills before BIL-5101 (BIL-5108 and BIL-5109) were made from estimated")


def test_bil_5102_continuous_flow_on_41_days_is_worth_a_look(client):
    added = comparison(client, "BIL-5102")
    prev, flags = added["against_the_bill_before"], added["meter_flags"]
    assert prev["bill"]["id"] == "BIL-5113" and (prev["bill"]["consumption"], added["this_bill"]["consumption"]) == (38, 118)
    assert prev["consumption_times"] == 3.1 and (prev["total_change_usd"], prev["total_change_percent"]) == (188.00, 144.3)
    assert (flags["continuous_flow_days"], flags["continuous_flow_first"], flags["continuous_flow_last"]) == (
        41, "2026-10-16", "2026-11-25")
    assert {e["id"] for e in flags["events_in_the_period"]} == {f"MEV-{n}" for n in range(5551, 5592)}
    p = points(added)
    assert p["the use"]["standing"] == "worth a look" and p["the meter"]["standing"] == "worth a look"
    assert "name no cause" in p["the use"]["sentence"] and "leak" not in str(added).lower()
    assert p["the reads"]["standing"] == "explained" and added["estimated_reads"]["applies"] is False


def test_bil_5103_explained_by_the_rate_change_with_the_split_of_the_period(client):
    added = comparison(client, "BIL-5103")
    rates = added["rates"]
    assert [r["from"] for r in rates["changes_inside_the_period"]] == ["2026-10-01"]
    split = [(x["days_at_this_rate"], x["quantity"], x["rate_usd"], x["amount_usd"]) for x in rates["split_of_the_period"]]
    assert split == [(15, 32, 1.05, 33.60), (46, 99, 1.24, 122.76)]
    assert rates["effect_of_the_change"]["added_by_the_change_usd"] == 18.81
    assert rates["effect_of_the_change"]["this_use_at_the_old_rate_usd"] == 137.55
    prev = added["against_the_bill_before"]
    assert prev["bill"]["id"] == "BIL-5119" and (prev["consumption_change"], prev["daily_average_change_percent"]) == (3, 2.4)
    assert (prev["total_change_usd"], prev["total_change_percent"]) == (21.96, 12.8)
    p = points(added)
    assert all(x["standing"] == "explained" for x in p.values()), p
    assert p["the reads"]["sentence"] == "Both reads of BIL-5103 are actual: no estimate was used."
    assert added["against_the_same_period_a_year_before"]["bill"]["id"] == "BIL-5114"


def test_bil_5104_the_bill_and_the_meter_system_disagree_on_the_closing_read(client):
    added = comparison(client, "BIL-5104")
    differ = added["meter_flags"]["reads_that_differ"]
    assert len(differ) == 1 and (differ[0]["read"], differ[0]["bill_says"], differ[0]["meter_system_holds"], differ[0]["difference"]) == (
        "closing", 18402, 18240, 162)
    p = points(added)
    assert p["the meter"]["standing"] == "disagree" and p["the use"]["standing"] == "disagree"
    assert "782 kWh, +30.8% on BIL-5125" in p["the use"]["sentence"] and "620 kWh, +3.7%" in p["the use"]["sentence"]
    assert p["the same period a year before"]["standing"] == "disagree"


def test_a_comparison_with_no_earlier_bill_cannot_be_told(client):
    added = comparison(client, "BIL-5169")
    assert added["against_the_bill_before"]["bill"] is None and "cannot be told" in added["against_the_bill_before"]["sentence"]
    assert points(added)["the use"]["standing"] == "cannot be told"


def test_an_estimated_closing_read_is_worth_a_look(client):
    added = comparison(client, "BIL-5162")
    p = points(added)
    assert p["the reads"]["standing"] == "worth a look" and "estimated closing read" in p["the reads"]["sentence"]
    assert p["days in the period"]["sentence"].startswith("60 days against 61 on BIL-5161: 1 day fewer;")
    assert added["overall_standing"] == "worth a look"
    assert added["points_sentence"].startswith("Points that are not explained: the reads. Overall: worth a look.")


def test_no_bill_a_year_before_alone_does_not_leave_a_bill_unexplained(client):
    for bid in ("BIL-5164", "BIL-5167"):
        added = comparison(client, bid)
        year = points(added)["the same period a year before"]
        assert year["standing"] == "cannot be told" and "that alone does not leave the bill unexplained" in year["sentence"]
        assert added["overall_standing"] == "explained", bid
        assert added["points_sentence"] == (
            "Every point the system checks is explained. Overall: explained. No bill of the same period a year before is held: "
            "that point cannot be told, and that alone does not leave the bill unexplained.")
    assert [comparison(client, b)["overall_standing"] for b in ("BIL-5101", "BIL-5102", "BIL-5103", "BIL-5104")] == [
        "explained", "worth a look", "explained", "disagree"]
    # with no bill before either, the use itself cannot be told, and that does count
    assert comparison(client, "BIL-5169")["overall_standing"] == "cannot be told"


def test_counts_in_sentences_read_as_singular_or_plural(client):
    assert request(client, "PAR-7101")["missed_sentence"] == (
        "1 bill with a due date in the last 12 months was not paid in full by that date: BIL-5130.")
    assert request(client, "PAR-7102")["missed_sentence"].startswith("3 bills with a due date in the last 12 months were not")
    assert rules(request(client, "PAR-7104"))["PA-3"]["sentence"].startswith("1 broken arrangement in the last 12 months")
    assert rules(request(client, "PAR-7101"))["PA-3"]["sentence"].startswith("0 broken arrangements in the last 12 months")
    assert "holds 1 account:" in get(client, "/customers/CUS-2001")["added_by_the_utility"]["sentence"]
    assert "holds 2 accounts:" in get(client, "/customers/CUS-2005")["added_by_the_utility"]["sentence"]
    assert "1 bill held" in get(client, "/accounts/ACC-3013")["added_by_the_utility"]["sentence"]
    post(client, "/bills/BIL-5101/explanations", explanation())
    assert get(client, "/bills/BIL-5101/explanations")["sentence"] == "1 saved explanation on BIL-5101."
    found = get(client, "/tariff-sections?q=battery kettle")
    assert "No section holds any of the words battery, kettle." in found["sentence"]


@pytest.mark.parametrize("day, bill_id", [("2027-02-13", "BIL-5119"), ("2027-02-15", "BIL-5118")])
def test_one_day_at_a_rate_reads_as_one_day(day, bill_id):
    with TestClient(create_app(make_env(UTILITY_TODAY=day))) as other:
        added = comparison(other, bill_id)
        text = str(get(other, f"/bills/{bill_id}")["lines"]) + str(added["rates"]["sentence"])
    assert "(1 day)" in text and "1 day, " in text and "(1 days" not in text and " 1 days" not in text


def test_no_bill_held_carries_a_late_payment_fee_and_the_page_says_so(client, store):
    late = {"BIL-5133", "BIL-5136", "BIL-5148"}
    assert all(line["charge"] == "supply charge" or line["charge"].endswith("use") for b in store.data["cu_bills"].values() for line in b["lines"])
    line = next(x for x in SCENARIOS.read_text(encoding="utf-8").splitlines() if x.startswith("- No bill held carries the late payment fee"))
    assert "TS-9" in line and "TS-13" in line and all(b in line for b in late)


# ------------------------------------------------------------------ Payment Arrangement Assessment

def test_par_7101_every_rule_met_hardship_referral_life_support_and_three_options(client):
    added = request(client, "PAR-7101")
    r = rules(added)
    assert all(x["standing"] == "met" for x in r.values()) and list(r) == [f"PA-{n}" for n in range(1, 7)]
    assert added["balance_usd"] == 642.10 and [o["bill_id"] for o in added["owed"]] == ["BIL-5130", "BIL-5131"]
    assert [(o["outstanding_usd"], o["days_past_due"]) for o in added["owed"]] == [(274.34, 51), (367.76, 0)]
    assert added["broken_arrangements_in_the_last_12_months"] == 0 and added["missed_payments_in_the_last_12_months"] == 1
    assert "refer the customer to the hardship programme" in r["PA-4"]["sentence"] and added["on_the_hardship_register"] is True
    assert r["PA-5"]["sentence"].startswith("UP-4105 (31 Kiln Street, Marlow Reach) is registered for life support")
    opts = [(o["instalments"], o["regular_instalment_usd"], o["last_instalment_usd"], o["first_instalment_usd"], o["fee_usd"],
             o["first_on"], o["last_on"]) for o in added["options"]]
    assert opts == [(6, 107.01, 107.05, 107.01, 0.0, "2026-12-10", "2027-02-18"),
                    (12, 53.50, 53.60, 53.50, 0.0, "2026-12-10", "2027-05-13"),
                    (26, 24.69, 24.85, 24.69, 0.0, "2026-12-10", "2027-11-25")]
    for o in added["options"]:
        assert Decimal(str(o["regular_instalment_usd"])) * (o["instalments"] - 1) + Decimal(str(o["last_instalment_usd"])) == Decimal("642.10")
    assert added["rules_sentence"] == "Every policy rule is met."


def test_par_7102_two_broken_arrangements_in_12_months_go_to_a_team_leader(client):
    added = request(client, "PAR-7102")
    r = rules(added)
    assert r["PA-3"]["standing"] == "not met" and r["PA-3"]["measure"]["broken_in_12_months"] == 2
    assert "ARR-3007-1" in r["PA-3"]["sentence"] and "not counted" in r["PA-3"]["sentence"]
    assert added["rules_outside_the_policy"] == ["PA-3"] and added["balance_usd"] == 525.56
    assert added["missed_payments_in_the_last_12_months"] == 3 and added["bills_missed"] == ["BIL-5133", "BIL-5135", "BIL-5136"]
    assert [(o["first_instalment_usd"], o["fee_usd"]) for o in added["options"]] == [(97.59, 10.0), (53.79, 10.0), (30.21, 10.0)]
    assert "disconnection warning" in r["PA-5"]["sentence"]


def test_par_7103_below_usd_50_needs_no_arrangement_and_has_no_options(client):
    added = request(client, "PAR-7103")
    r = rules(added)
    assert r["PA-1"]["standing"] == "not met" and added["balance_usd"] == 38.20 and added["options"] == []
    assert r["PA-1"]["sentence"] == "The balance is USD 38.20, below USD 50.00: no arrangement is needed."
    assert added["options_sentence"].startswith("No options")
    assert r["PA-6"]["standing"] == "met" and "(14 days exactly is within)" in r["PA-6"]["sentence"]


def test_par_7104_the_account_note_and_the_hardship_register_disagree(client):
    added = request(client, "PAR-7104")
    r = rules(added)
    assert r["PA-4"]["standing"] == "disagree" and "holds no entry for CUS-2009" in r["PA-4"]["sentence"]
    assert r["PA-3"]["standing"] == "met" and r["PA-3"]["measure"]["broken_in_12_months"] == 1
    assert added["rules_outside_the_policy"] == ["PA-4"] and added["balance_usd"] == 489.94
    assert [o["fee_usd"] for o in added["options"]] == [None, None, None]
    assert added["options"][0]["regular_instalment_usd"] == 81.65 and added["options"][0]["last_instalment_usd"] == 81.69


def test_a_balance_of_exactly_usd_50_may_be_paid_by_arrangement_and_a_monthly_ask_is_rules_silent(client, store):
    made = [client.post("/admin/simulate/arrangement-request", headers=H).json() for _ in range(3)]
    assert [m["item_id"] for m in made] == ["PAR-7151", "PAR-7152", "PAR-7153"]
    exact = request(client, "PAR-7151")
    assert exact["balance_usd"] == 50.00 and rules(exact)["PA-1"]["standing"] == "met" and len(exact["options"]) == 3
    assert "exactly USD 50.00" in rules(exact)["PA-1"]["sentence"]
    unstated = rules(request(client, "PAR-7152"))
    assert unstated["PA-6"]["standing"] == "not stated"
    monthly = rules(request(client, "PAR-7153"))
    assert monthly["PA-2"]["standing"] == "rules silent" and "silent on monthly" in monthly["PA-2"]["sentence"]
    client.post("/admin/reset/customer", headers=H)
    assert store.data == build_all(TODAY_D)


# ------------------------------------------------------------------ Tariff and Service Q&A

def test_the_peak_hours_are_answered_from_ts_2(client):
    found = get(client, "/tariff-sections?q=What are the peak hours of the time-of-use tariff?")
    assert found["items"][0]["id"] == "TS-2"
    text = get(client, "/tariff-sections/TS-2")["text"]
    assert "16:00 to 21:00 on working days" in text and "USD 0.4150" in text


def test_a_home_battery_is_not_in_the_documents(client):
    found = get(client, "/tariff-sections?q=payment for electricity a home battery sends to the network")
    assert found["items"][0]["id"] == "TS-3" and found["words_no_section_holds"] == ["battery"]
    assert "No section holds the word battery." in found["sentence"]
    none = get(client, "/tariff-sections?q=batteries")
    assert none["count"] == 0 and none["items"] == [] and none["sentence"].startswith("No section holds any of the words batteries")
    assert "solar panels" in get(client, "/tariff-sections/TS-3")["text"]


def test_the_late_payment_fee_is_where_the_documents_disagree(client):
    ids = [s["id"] for s in get(client, "/tariff-sections?q=late payment fee")["items"]]
    assert ids[:2] == ["TS-9", "TS-13"]
    assert "USD 12.00" in get(client, "/tariff-sections/TS-9")["text"] and "Late payment fee: USD 15.00" in get(
        client, "/tariff-sections/TS-13")["text"]


def test_gas_and_life_support_are_answered_from_ts_4_and_ts_10(client):
    gas = get(client, "/tariff-sections/TS-4")
    assert "1 Oct 2026" in gas["text"] and "no peak hours for gas" in gas["text"]
    assert [r["from"] for r in gas["rates"] if r["charge"] == "gas use"] == [None, "2026-10-01"]
    assert get(client, "/tariff-sections?q=gas")["items"][0]["id"] == "TS-4"
    life = get(client, "/tariff-sections/TS-10")
    assert "does not disconnect" in life["text"] and "4 working days" in life["text"]


def test_an_empty_search_lists_every_section(client):
    every = get(client, "/tariff-sections")
    assert [s["id"] for s in every["items"]] == [f"TS-{n}" for n in range(1, 15)] and every["sections_held"] == 14


# ------------------------------------------------------------------ drafts

def test_an_explanation_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client):
    before = copy.deepcopy(get(client, "/bills/BIL-5101/comparison"))
    assert before["drafts_on_file"] == {"bill_explanations": 0}
    first = post(client, "/bills/BIL-5101/explanations", explanation())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert [r["number"] for r in first["draft"]["rows"]] == [1, 2]
    after = get(client, "/bills/BIL-5101/comparison")
    assert after["drafts_on_file"] == {"bill_explanations": 1} and {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert "explanation_drafts" not in after and "Dear customer" not in str(get(client, "/bills/BIL-5101"))
    second = post(client, "/bills/BIL-5101/explanations", explanation(drafted_by="care agent two"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/bills/BIL-5101/explanations")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "care agent two"


def test_an_explanation_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/bills/BIL-5104/explanations", explanation("Disagree", "Proposal: for billing staff, the records disagree."))
    assert saved["draft"]["rows"][0]["mark"] == "disagree" and saved["draft"]["proposal"] == "for billing staff, the records disagree"
    assert post(client, "/bills/BIL-5102/explanations", explanation("Worth_a look", "for the care agent, a point to check first"))["applied"]
    assert post(client, "/bills/BIL-5103/explanations", explanation("fine"), 422)["applied"] is False
    assert post(client, "/bills/BIL-5103/explanations", explanation(proposal="credit the customer"), 422)["applied"] is False
    assert post(client, "/bills/BIL-5103/explanations", {"rows": [], "proposal": "for the care agent, the bill is explained"}, 422)
    assert get(client, "/bills/BIL-5103/explanations")["count"] == 0


def test_an_assessment_is_a_draft_that_agrees_nothing(client):
    before = copy.deepcopy(get(client, "/arrangement-requests/PAR-7101"))
    saved = post(client, "/arrangement-requests/PAR-7101/assessments", assessment(proposal="Proposal: for the care agent to offer."))
    assert saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == "for the care agent to offer"
    after = get(client, "/arrangement-requests/PAR-7101")
    assert after["status"] == "being considered" and after["drafts_on_file"] == {"arrangement_assessments": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert post(client, "/arrangement-requests/PAR-7104/assessments", assessment("disagree", "for the team leader, outside the policy"))
    assert post(client, "/arrangement-requests/PAR-7103/assessments", assessment("Not Met", "for the care agent, no arrangement needed"))
    assert post(client, "/arrangement-requests/PAR-7102/assessments", assessment("waived"), 422)["applied"] is False
    assert post(client, "/arrangement-requests/PAR-7102/assessments", assessment(proposal="disconnect"), 422)["applied"] is False
    assert get(client, "/arrangement-requests/PAR-7102/assessments")["count"] == 0


def test_an_assessment_names_policy_rules_that_exist(client):
    sent = assessment()
    sent["rows"][0]["rule_id"] = " pa-1 "
    assert post(client, "/arrangement-requests/PAR-7101/assessments", sent)["draft"]["rows"][0]["rule_id"] == "PA-1"
    for unknown in ("PA-9", "text"):
        sent["rows"][0]["rule_id"] = unknown
        detail = post(client, "/arrangement-requests/PAR-7101/assessments", sent, 422)["detail"]
        assert detail == f"The assessment names {unknown.upper()}, which is not a policy rule. Use PA-1 to PA-6. Nothing was saved."
    assert get(client, "/arrangement-requests/PAR-7101/assessments")["count"] == 1


def test_an_assessment_has_one_row_for_a_policy_rule(client):
    sent = assessment()
    sent["rows"] = [{**sent["rows"][0], "rule_id": rule} for rule in ("PA-1", "PA-2", " pa-1")]
    detail = post(client, "/arrangement-requests/PAR-7101/assessments", sent, 422)["detail"]
    assert detail == "The assessment has more than one row for PA-1. Each policy rule has one row. Nothing was saved."
    assert get(client, "/arrangement-requests/PAR-7101/assessments")["count"] == 0


def test_the_system_has_its_operations_and_says_which_are_drafts_and_which_are_changes(client):
    doc = client.get("/customer/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == {"get_customer", "get_account", "list_bills", "get_bill", "get_bill_comparison", "save_bill_explanation",
                        "list_bill_explanations", "list_arrangement_requests", "get_arrangement_request",
                        "save_arrangement_assessment", "list_arrangement_assessments", "get_arrangement_policy",
                        "search_tariff_sections", "get_tariff_section", "list_disconnection_proposals",
                        "get_disconnection_proposal", "list_disconnection_reviews", "save_disconnection_review",
                        "get_customer_decision_rules", "list_bill_corrections", "save_bill_correction", "approve_bill_correction",
                        "decide_arrangement_request", "record_account_payment", "decide_disconnection_proposal"}
    ending = {n: s.rsplit(" ", 1)[-1] for n, (m, s) in ops.items() if m == "post"}
    assert {n for n, e in ending.items() if e == "(draft)"} == {
        "save_arrangement_assessment", "save_bill_correction", "save_bill_explanation", "save_disconnection_review"}
    assert {n for n, e in ending.items() if e == "(change)"} == {
        "approve_bill_correction", "decide_arrangement_request", "decide_disconnection_proposal", "record_account_payment"}
    assert set(ending.values()) == {"(draft)", "(change)"}


# ------------------------------------------------------------------ reset, arrivals, another date, the scenarios file

def test_reset_puts_the_customer_system_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/bills/BIL-5101/explanations", explanation())
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"customer": ["cu_bills"]}
    put_back = client.post("/admin/reset/customer", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["cu_bills"] and store.data == fresh
    saved = client.post("/meter/read-exception-batches/RXB-611/reviews", headers=H, json={
        "rows": [{"exception_id": "RX-6101", "what_the_records_show": "Explained.", "proposed_action": "accept the read"}],
        "proposal": "for the meter data team, every exception has an action"})
    if saved.status_code != 200:
        pytest.skip("the meter system has no read exception review yet")
    post(client, "/arrangement-requests/PAR-7101/assessments", assessment())
    theirs = copy.deepcopy(store.data["md_exception_batches"])
    client.post("/admin/reset/customer", headers=H)
    assert store.data["md_exception_batches"] == theirs and store.data["cu_arrangement_requests"] == fresh["cu_arrangement_requests"]


def test_a_high_bill_enquiry_arrives_on_a_bill_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/high-bill-enquiry", headers=H).json()
        assert made["system"] == "customer" and made["item_id"] in made["message"]
        bill = get(client, f"/bills/{made['item_id']}")
        assert bill["enquiries"][-1]["kind"] == "high bill enquiry"
        assert get(client, f"/bills/{made['item_id']}/comparison")["added_by_the_utility"]["points_worked_out"]
        seen.append(made["item_id"])
    assert seen == ["BIL-5162", "BIL-5164", "BIL-5167", "BIL-5162"]
    assert len(get(client, "/bills/BIL-5162")["enquiries"]) == 2
    client.post("/admin/reset/customer", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_every_bill_and_request_reads_on_another_utility_date():
    other = TestClient(create_app(make_env(UTILITY_TODAY="2027-08-17")))
    for bid in ("BIL-5101", "BIL-5102", "BIL-5103", "BIL-5104"):
        r = other.get(f"/customer/bills/{bid}/comparison", headers=H)
        assert r.status_code == 200 and r.json()["total_usd"] > 0, bid
    gas = other.get("/customer/bills/BIL-5103/comparison", headers=H).json()["added_by_the_utility"]
    assert gas["rates"]["changes_inside_the_period"] == []  # the change of 1 Oct 2026 is before this period
    for rid in ("PAR-7101", "PAR-7102", "PAR-7103", "PAR-7104"):
        assert other.get(f"/customer/arrangement-requests/{rid}", headers=H).status_code == 200


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["customer accounts"] == 17 and counts["bills"] == 64 and counts["arrangement requests being considered"] == 4


def test_no_sentence_the_service_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("sentence", "points_sentence", "balance_sentence", "missed_sentence", "options_sentence",
                         "rules_sentence", "message", "detail"):
                    yield v
                else:
                    yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)

    answers = [get(client, "/tariff-sections"), get(client, "/tariff-sections?q=zebra"), get(client, "/arrangement-policy"),
               get(client, "/bills"), get(client, "/arrangement-requests"), get(client, "/bills/BIL-5199", 404)]
    for bid in store.data["cu_bills"]:
        answers += [get(client, f"/bills/{bid}"), get(client, f"/bills/{bid}/comparison")]
    for rid in store.data["cu_arrangement_requests"]:
        answers.append(get(client, f"/arrangement-requests/{rid}"))
    for acc in store.data["cu_accounts"]:
        answers.append(get(client, f"/accounts/{acc}"))
    for cid in store.data["cu_customers"]:
        answers.append(get(client, f"/customers/{cid}"))
    for answer in answers:
        for text in values(answer):
            assert "_" not in text and "None" not in text and "(s)" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Customer care and billing (system: customer)")
    for cid in CASES + ["TS-2", "TS-3", "TS-4", "TS-9", "TS-10", "TS-13", "PA-1", "PA-6", "ACC-3001", "ACC-3005"]:
        assert cid in text, cid
    assert "| customer |" in README.read_text(encoding="utf-8")

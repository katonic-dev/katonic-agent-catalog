"""The catalogue: every right answer of scenarios/catalogue.md proved against the service."""
import copy
import json
import re
from datetime import date
from pathlib import Path

import pytest

from operator_demo import seed_catalogue
from operator_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "scenarios" / "catalogue.md"
AREA_FILE = ROOT.parent / "telecom" / "spec" / "03-customer-care.md"


def area_text():
    """The design notes this test compares with. They are not shipped with every copy of the operator."""
    if not AREA_FILE.is_file():
        pytest.skip("the design notes are not next to this copy of the operator")
    return AREA_FILE.read_text(encoding="utf-8")
OPERATIONS = ["search_catalogue", "get_plan", "get_add_on", "get_device", "list_roaming_zones", "get_roaming_rates",
              "get_published_terms", "list_approved_retention_offers"]
PLANS = {"PLN-01": ("Mobile Start", 24.00), "PLN-02": ("Mobile Plus", 31.00), "PLN-03": ("Mobile Max", 62.00),
         "PLN-04": ("Prepaid Flex", 0.00), "PLN-05": ("Home Fibre 300", 45.00), "PLN-06": ("Home Fibre 1000", 62.00),
         "PLN-07": ("Mobile Classic", 18.00), "PLN-08": ("Business Mobile Team", 34.00)}
POSTPAID = ["PLN-01", "PLN-02", "PLN-03", "PLN-07"]
SILENT_WORDS = ("pause", "paused", "suspend my", "hold", "second sim", "tablet", "share", "sharing", "brask")


def get(client, path, code=200, **params):
    r = client.get(f"/catalogue{path}", headers=H, params=params)
    assert r.status_code == code, r.text
    return r.json()


def rates(client, code=200, **params):
    return get(client, "/roaming/rates", code, **params)


def ids(body):
    return [item["id"] for item in body["items"]]


def values(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from values(v)
    elif isinstance(node, list):
        for v in node:
            yield from values(v)
    elif isinstance(node, str):
        yield node


def every_read(client):
    """Every read the cases of the design need, and the ones around them, as (name, answer)."""
    out = [("zones", get(client, "/roaming/zones")), ("offers", get(client, "/retention-offers")), ("terms", get(client, "/terms")),
           ("search", get(client, "/search"))]
    out += [(f"terms {q}", get(client, "/terms", q=q)) for q in ("minimum term", "pause", "return handset 14 days", "roaming", "TRM-8")]
    out += [(f"search {p}", get(client, "/search", **p)) for p in (
        dict(kind="mobile", least_data_gb=8), dict(kind="postpaid mobile", least_data_gb=8), dict(q="classic"), dict(kind="broadband"),
        dict(kind="handsets"), dict(q="roam pass"), dict(kind="home fibre"), dict(kind="plan"), dict(kind="add-on"), dict(least_data_gb=500))]
    out += [(pid, get(client, f"/plans/{pid}")) for pid in PLANS]
    out += [(f"ADD-0{n}", get(client, f"/add-ons/ADD-0{n}")) for n in range(1, 6)]
    out += [(name, get(client, f"/devices/{name}")) for name in ("Orrin 5", "Orrin 5 Lite", "LH-2", "Tally 1")]
    out += [(f"rates {p}", rates(client, **p)) for p in (
        dict(country="Sandrake", plan="PLN-02", gb=3), dict(country="Veshara", plan="PLN-02", gb=3), dict(country="Brask"),
        dict(country="Brask", plan="PLN-02", gb=3), dict(country="the Kelmar Islands", gb=5, minutes=1, messages=1), dict(country="Veshara"),
        dict(country="Veshara", plan="PLN-04", gb=1), dict(country="Sandrake", plan="PLN-05", gb=1), dict(country="Velmora", gb=6, minutes=10),
        dict(country="Sandrake"), dict(country="Meridia"), dict(country="Sandrake", plan="PLN-07", gb=1), dict(country="Tordane", plan="PLN-01", minutes=1),
        dict(country="Ansbury", gb=1200), dict(country="Quillon", plan="Mobile Max", messages=1))]
    out += [("404 plan", get(client, "/plans/PLN-99", 404)), ("404 add-on", get(client, "/add-ons/ADD-99", 404)),
            ("404 device", get(client, "/devices/Orrin 9", 404)), ("404 rates", rates(client, 404, country="Sandrake", plan="PLN-99"))]
    return out


# ------------------------------------------------------------------ the system as a whole

def test_the_system_has_its_eight_operations_by_the_names_of_the_design_and_all_are_reads(client):
    doc = client.get("/catalogue/openapi.json").json()
    ops = {op["operationId"]: (method, op) for item in doc["paths"].values() for method, op in item.items()}
    assert sorted(ops) == sorted(OPERATIONS)
    assert all(method == "get" for method, _ in ops.values()), "the catalogue has no draft and no change"
    assert not any("bill" in name or "customer" in name for name in ops)
    for name in ("search_catalogue", "get_plan"):
        text = ops[name][1]["description"]
        assert "withdrawn" in text and "date it was withdrawn" in text, name
    for name in ("get_plan", "get_add_on"):
        text = ops[name][1]["description"]
        assert "TMF620" in text and "differs from the standard" in text and "not an implementation" in text, name
    path = doc["paths"]["/plans/{plan_id}"]["get"]
    assert [p["name"] for p in path["parameters"]] == ["plan_id"]


def test_the_catalogue_gives_no_people_and_its_record_sets_have_its_prefix():
    assert seed_catalogue.customer_records(TODAY_D) == {"customers": [], "accounts": [], "lines": [], "contacts": []}
    data = seed_catalogue.build_catalogue(TODAY_D)
    assert sorted(data) == ["ca_add_ons", "ca_devices", "ca_offers", "ca_plans", "ca_terms", "ca_zones"]
    for records in data.values():
        assert all(record["id"] == key for key, record in records.items())


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert {k: counts[k] for k in ("plans", "plans_on_sale", "add_ons", "devices", "roaming_zones", "published_terms",
                                   "approved_retention_offers")} == {
        "plans": 8, "plans_on_sale": 7, "add_ons": 5, "devices": 4, "roaming_zones": 3, "published_terms": 12, "approved_retention_offers": 6}


def test_no_read_changes_anything_and_a_reset_has_nothing_to_put_back(client, store):
    before = copy.deepcopy(store.data)
    every_read(client)
    assert store.data == before and store.counters == {}
    assert "catalogue" not in client.get("/admin/state", headers=H).json()["changed_by"]
    reset = client.post("/admin/reset/catalogue", headers=H).json()
    assert reset["applied"] is True and reset["put_back"] == []
    assert store.data == build_all(TODAY_D)


def test_only_the_day_a_plan_was_withdrawn_moves_with_the_operator_date():
    first, other = seed_catalogue.build_catalogue(TODAY_D), seed_catalogue.build_catalogue(date(2027, 8, 17))
    assert first["ca_plans"]["PLN-07"]["withdrawn_on"] == "2026-03-01" and other["ca_plans"]["PLN-07"]["withdrawn_on"] == "2026-12-01"
    assert "2026-03" not in json.dumps(other) and "Mar 2026" not in json.dumps(other)
    for name in first:
        if name != "ca_plans":
            assert first[name] == other[name], name


# ------------------------------------------------------------------ plans

def test_the_eight_plans_have_the_names_and_monthly_fees_of_the_design(client):
    for pid, (name, fee) in PLANS.items():
        plan = get(client, f"/plans/{pid}")
        assert (plan["id"], plan["name"], plan["monthly_fee"]) == (pid, name, fee)
        recurring = [p for p in plan["productOfferingPrice"] if p["priceType"] == "recurring"]
        assert len(recurring) == 1 and recurring[0]["price"] == {"unit": "USD", "value": fee}
        assert plan["on_sale"] is (pid != "PLN-07") and plan["lifecycleStatus"] == ("withdrawn" if pid == "PLN-07" else "on sale")
        assert "The catalogue holds no other price for it." in plan["sentence"]
    assert get(client, "/plans/pln-02")["id"] == "PLN-02" and get(client, "/plans/mobile plus")["id"] == "PLN-02"
    assert [get(client, f"/plans/{p}")["kind"] for p in PLANS] == ["mobile postpaid"] * 3 + ["mobile prepaid", "home fibre", "home fibre",
                                                                                              "mobile postpaid", "business mobile"]


def test_the_plans_carry_the_tariffs_of_billing_by_id_and_agree_with_them_where_billing_holds_them(client, store):
    wanted = {"PLN-01": "TF-11", "PLN-02": "TF-12", "PLN-03": "TF-13", "PLN-05": "TF-21", "PLN-06": "TF-22"}
    for pid in PLANS:
        assert get(client, f"/plans/{pid}")["tariff_id"] == wanted.get(pid)
    assert get(client, "/add-ons/ADD-01")["tariff_id"] == "TF-41" and get(client, "/add-ons/ADD-03")["tariff_id"] == "TF-41"
    tariffs = next((records for name, records in store.data.items()
                    if not name.startswith("ca_") and isinstance(records, dict) and "TF-11" in records), None)
    if tariffs is None:
        pytest.skip("billing holds no tariffs yet")
    for pid, tid in wanted.items():
        text = json.dumps(tariffs[tid])
        name, fee = PLANS[pid]
        assert name in text, f"{tid} does not name {name}"
        assert any(form in text for form in (f"{fee:.2f}", f"{fee:.1f}", f" {int(fee)},", f" {int(fee)}}}")), f"{tid} does not hold {fee:.2f}"


def test_q1_mobile_plus_one_record_answers(client):
    plan = get(client, "/plans/PLN-02")
    assert plan["allowance"] == {"data_gb": 20, "minutes": None, "calls": "unlimited calls in Meridia", "speed_megabits_a_second": None}
    assert plan["roaming_included"] == ["ZONE-1"] and plan["early_termination_charge"] == 50.00
    assert plan["sentence"] == ("Mobile Plus (PLN-02) is a postpaid mobile plan, on sale: USD 31.00 a month, 20 GB of data a month, "
                                "unlimited calls in Meridia, roaming in zone 1 included. The catalogue holds no other price for it.")


def test_q3_mobile_classic_is_withdrawn_and_only_the_read_of_the_plan_gives_it(client):
    plan = get(client, "/plans/Mobile Classic")
    assert plan["id"] == "PLN-07" and plan["lifecycleStatus"] == "withdrawn" and plan["withdrawn_on"] == "2026-03-01" and plan["on_sale"] is False
    assert plan["monthly_fee"] == 18.00 and plan["allowance"]["data_gb"] == 8 and plan["allowance"]["minutes"] == 500
    assert plan["sentence"].startswith("Mobile Classic (PLN-07) is a postpaid mobile plan, withdrawn on 1 Mar 2026 and not on sale: USD 18.00 a month")
    assert "Withdrawn on 1 Mar 2026 and not on sale. Still held by some customers." in plan["text"]
    trm12 = get(client, "/terms", q="withdrawn")
    assert ids(trm12) == ["TRM-12"] and "cannot be taken up and cannot be returned to" in trm12["items"][0]["text"]
    for params in (dict(), dict(q="classic"), dict(q="Mobile Classic"), dict(q="PLN-07"), dict(q="withdrawn"), dict(kind="mobile"),
                   dict(kind="postpaid mobile", least_data_gb=8), dict(least_data_gb=0)):
        found = get(client, "/search", **params)
        assert "PLN-07" not in ids(found), params
        assert "withdrawn plan is never listed here" in found["only_on_sale"]
    nothing = get(client, "/search", q="classic")
    assert nothing["count"] == 0 and nothing["items"] == [] and nothing["sentence"].startswith("Nothing on sale matches the words classic.")


def test_q4_the_cheapest_mobile_plan_with_8_gb_or_more_is_mobile_plus(client):
    found = get(client, "/search", kind="mobile", least_data_gb=8)
    assert ids(found) == ["PLN-02", "PLN-08", "PLN-03"] and [i["monthly_fee"] for i in found["items"]] == [31.00, 34.00, 62.00]
    assert found["items"][0]["allowance"]["data_gb"] == 20 and found["items"][0]["productOfferingTerm"]  # whole records
    assert found["sentence"] == ("3 records on sale match the kind mobile and 8 GB of data a month or more, ordered by monthly fee with "
                                 "the lowest first. The first is PLN-02 Mobile Plus at USD 31.00 a month.")
    assert ids(get(client, "/search", kind="postpaid mobile", least_data_gb=8)) == ["PLN-02", "PLN-03"]
    assert ids(get(client, "/search", q="cheapest mobile plan", kind="mobile plans", least_data_gb=8)) == ["PLN-02", "PLN-08", "PLN-03"]


def test_the_search_matches_any_word_orders_by_monthly_fee_and_exactly_the_data_asked_for_meets_it(client):
    everything = get(client, "/search")
    assert everything["count"] == 16 and ids(everything)[:9] == ["PLN-04", "ADD-05", "ADD-04", "PLN-01", "PLN-02", "PLN-08", "PLN-05",
                                                                  "PLN-03", "PLN-06"]
    assert ids(everything)[9:] == ["ADD-01", "ADD-02", "ADD-03", "LH-2", "Orrin 5", "Orrin 5 Lite", "Tally 1"]
    assert everything["sentence"].startswith("16 records are on sale")
    assert ids(get(client, "/search", q="zebra fibre")) == ["PLN-05", "PLN-06", "LH-2"]  # any word, never all: the router is sold with fibre
    assert ids(get(client, "/search", q="pln-03 add-04")) == ["ADD-04", "PLN-03"]  # an id is one word
    assert ids(get(client, "/search", q="the of a")) == ids(everything)  # little words are passed over
    assert ids(get(client, "/search", least_data_gb=20)) == ["PLN-02", "PLN-03"]  # exactly 20 meets it
    assert ids(get(client, "/search", least_data_gb=20.5)) == ["PLN-03"]
    assert ids(get(client, "/search", least_data_gb=60)) == ["PLN-03"] and ids(get(client, "/search", least_data_gb=61)) == []
    assert ids(get(client, "/search", kind="home fibre")) == ["PLN-05", "PLN-06"]
    assert ids(get(client, "/search", kind="plan")) == ["PLN-04", "PLN-01", "PLN-02", "PLN-08", "PLN-05", "PLN-03", "PLN-06"]
    assert ids(get(client, "/search", kind="add-on")) == ["ADD-05", "ADD-04", "ADD-01", "ADD-02", "ADD-03"]
    assert ids(get(client, "/search", kind="devices")) == ["LH-2", "Orrin 5", "Orrin 5 Lite", "Tally 1"]
    assert ids(get(client, "/search", kind="business mobile")) == ["PLN-08"] and ids(get(client, "/search", kind="watch")) == ["Tally 1"]
    one = get(client, "/search", kind="prepaid")
    assert ids(one) == ["PLN-04"] and one["sentence"].startswith("1 record on sale matches the kind prepaid")
    none = get(client, "/search", kind="broadband")
    assert none["count"] == 0 and "The kinds the catalogue holds are plan" in none["sentence"]


def test_q7_mobile_max_has_one_price_and_the_catalogue_holds_no_other(client):
    plan = get(client, "/plans/PLN-03")
    assert plan["monthly_fee"] == 62.00 and len(plan["productOfferingPrice"]) == 1
    assert plan["sentence"].endswith("The catalogue holds no other price for it.")
    assert "50.00 a month" not in json.dumps(get(client, "/search")) and "62.00" in plan["text"]


def test_q9_the_record_of_home_fibre_1000_and_clause_trm_1_disagree_and_both_stand(client):
    plan = get(client, "/plans/PLN-06")
    assert plan["productOfferingTerm"] == [{"name": "minimum term", "duration": {"amount": 12, "units": "month"}}]
    assert plan["minimum_term_sentence"] == "The record of PLN-06 gives a minimum term of 12 months." and "Minimum term: 12 months." in plan["text"]
    terms = get(client, "/terms", q="minimum term")
    assert ids(terms)[0] == "TRM-1"
    assert terms["items"][0]["text"] == "The minimum term is 12 months for a postpaid mobile plan and 24 months for home fibre."
    assert "TRM" not in json.dumps(plan), "the read of a plan does not read the terms"
    assert "PLN-06" not in json.dumps(get(client, "/terms")), "the read of the terms does not read a plan"
    assert get(client, "/plans/PLN-05")["productOfferingTerm"][0]["duration"]["amount"] == 24  # the other fibre plan agrees with TRM-1
    assert get(client, "/plans/PLN-04")["minimum_term_sentence"] == "The record of PLN-04 gives no minimum term."


def test_a_plan_the_catalogue_does_not_hold_is_a_404_that_writes_out_the_id(client):
    body = get(client, "/plans/PLN-99", 404)
    assert body["detail"] == "No plan with id PLN-99. The catalogue holds no plan with that id or that name. Nothing else was looked up."
    assert body["applied"] is False and body["demo_data"] is True
    assert "ADD-99" in get(client, "/add-ons/ADD-99", 404)["detail"] and "Orrin 9" in get(client, "/devices/Orrin 9", 404)["detail"]
    assert "PLN-99" in rates(client, 404, country="Sandrake", plan="PLN-99")["detail"]


# ------------------------------------------------------------------ add-ons and devices

def test_the_five_add_ons_are_as_the_design_gives_them(client):
    wanted = {"ADD-01": ("Roam Pass zone 2", 12.00, None, "5 GB of roaming data in zone 2, for 7 days from the time of purchase."),
              "ADD-02": ("Roam Pass zone 3", 20.00, None, "5 GB of roaming data in zone 3, for 7 days from the time of purchase."),
              "ADD-03": ("Data Boost 10 GB", 8.00, None, "10 GB of data, until the next bill date."),
              "ADD-04": ("International Calls", 5.00, 5.00, "100 minutes a month to the countries of calling zone A."),
              "ADD-05": ("Device Care", 4.00, 4.00, None)}
    for aid, (name, price, monthly, gives) in wanted.items():
        a = get(client, f"/add-ons/{aid}")
        assert (a["id"], a["name"], a["monthly_fee"], a["lifecycleStatus"]) == (aid, name, monthly, "on sale")
        assert a["productOfferingPrice"][0]["price"]["value"] == price
        assert gives is None or a["what_it_gives"] == gives
        assert a["how_it_is_added"] == "A member of staff adds an add-on to a line. The catalogue sells nothing."
    a = get(client, "/add-ons/roam pass zone 2")
    assert a["id"] == "ADD-01" and a["zone_id"] == "ZONE-2" and a["allowance"]["data_gb"] == 5
    assert a["productOfferingTerm"] == [{"name": "valid for", "duration": {"amount": 7, "units": "day"}, "counted_from": "the time of purchase"}]
    assert a["sentence"].startswith("Roam Pass zone 2 (ADD-01) is an add-on, on sale: USD 12.00, paid once.")


def test_the_four_devices_with_their_instalments_as_the_systems_figure(client):
    wanted = {"Orrin 5": ("handset", 480.00, 20.00, ["PLN-01", "PLN-02", "PLN-03", "PLN-08"]),
              "Orrin 5 Lite": ("handset", 240.00, 10.00, ["PLN-01", "PLN-02", "PLN-03", "PLN-08"]),
              "LH-2": ("home router", 96.00, 4.00, ["PLN-05", "PLN-06"]), "Tally 1": ("watch", 168.00, 7.00, ["PLN-02", "PLN-03"])}
    for name, (kind, price, each, plans) in wanted.items():
        dv = get(client, f"/devices/{name}")
        assert (dv["id"], dv["kind"], dv["price"]) == (name, kind, price)
        assert dv["instalments"]["count"] == 24 and dv["instalments"]["monthly_amount"] == each == dv["instalments"]["last_amount"]
        assert [p["id"] for p in dv["sold_with_plans"]] == plans and "PLN-07" not in plans
        assert "delivery" not in json.dumps(dv).lower()
    assert get(client, "/devices/orrin-5-lite")["id"] == "Orrin 5 Lite" and get(client, "/devices/lh2")["id"] == "LH-2"
    assert get(client, "/devices/Orrin 5")["instalments"]["sentence"] == "USD 480.00 is paid in 24 monthly instalments of USD 20.00."
    odd = seed_catalogue.instalments(100.00)  # a price that does not divide: the last instalment takes the rest
    assert (odd["monthly_amount"], odd["last_amount"]) == (4.17, 4.09) and round(4.17 * 23 + 4.09, 2) == 100.00
    assert odd["sentence"] == "USD 100.00 is paid in 24 monthly instalments: 23 of USD 4.17 and a last one of USD 4.09."


# ------------------------------------------------------------------ roaming

def test_the_zones_their_countries_and_rates(client):
    z = get(client, "/roaming/zones")
    assert [(x["id"], x["name"], x["countries"]) for x in z["roaming_zones"]] == [
        ("ZONE-1", "zone 1", ["Veshara", "Tordane"]), ("ZONE-2", "zone 2", ["Sandrake", "Velmora"]),
        ("ZONE-3", "zone 3", ["Kelmar Islands", "Ansbury", "Ysolde", "Quillon"])]
    assert [x["rates"] for x in z["roaming_zones"]] == [None, {"data_a_gb": 6.00, "a_minute": 0.25, "a_message": 0.10},
                                                        {"data_a_gb": 12.00, "a_minute": 0.60, "a_message": 0.20}]
    assert [x["rating_rule_of_billing"] for x in z["roaming_zones"]] == ["RR-03", "RR-04", "RR-05"]
    assert [[p["id"] for p in x["passes"]] for x in z["roaming_zones"]] == [[], ["ADD-01"], ["ADD-02"]]
    a = z["calling_zones"][0]
    assert (a["id"], a["name"], a["countries"], a["rates"], a["rating_rule_of_billing"]) == (
        "ZONE-A", "calling zone A", ["Veshara", "Tordane", "Sandrake", "Velmora"], {"a_minute": 0.20}, "RR-06")
    assert z["roaming_limit"]["amount"] == 50.00 and z["roaming_limit"]["clause_id"] == "TRM-6"
    assert z["sentence"].startswith("The catalogue holds 3 roaming zones and 1 calling zone.")


def test_q2_three_gb_in_sandrake_on_mobile_plus_cost_18_dollars_and_a_pass_is_the_other_way(client):
    r = rates(client, country="Sandrake", plan="PLN-02", gb=3)
    assert r["zone_held"] is True and r["zone"] == {"id": "ZONE-2", "name": "zone 2", "countries": ["Sandrake", "Velmora"]}
    assert r["rates"]["data_a_gb"] == 6.00 and r["plan"]["id"] == "PLN-02" and r["quantity_asked"] == {"gb": 3.0, "minutes": None, "messages": None}
    assert r["what_the_plan_includes_there"] == {"included": False, "sentence": "Mobile Plus (PLN-02) includes roaming in zone 1 only. "
                                                 "In zone 2 the zone's rates apply unless a pass is held."}
    assert r["cost_at_the_rates"]["amount"] == 18.00
    assert r["cost_at_the_rates"]["sentence"] == "At the rates of zone 2, with no pass held: 3 GB at USD 6.00 a GB is USD 18.00."
    assert r["roaming_limit"]["standing"] == "under the limit" and r["roaming_limit"]["amount"] == 50.00
    assert r["roaming_limit"]["sentence"] == ("USD 18.00 is under USD 50.00, the amount at which roaming charges stop in a bill month "
                                              "unless the customer has lifted the limit (TRM-6).")
    assert [p["id"] for p in r["passes_on_sale"]] == ["ADD-01"] and r["passes_on_sale"][0]["price"] == 12.00
    way = r["with_a_pass"][0]
    assert (way["add_on_id"], way["price"], way["data_gb"], way["within_one_pass"]) == ("ADD-01", 12.00, 5, True)
    assert way["sentence"] == ("ADD-01 Roam Pass zone 2 costs USD 12.00: 5 GB of roaming data in zone 2, for 7 days from the time of "
                               "purchase. 3 GB is within the 5 GB of one pass. A member of staff adds a pass to a line. The catalogue "
                               "sells nothing.")
    assert r["sentence"].startswith("Sandrake is in zone 2. Mobile Plus (PLN-02) includes roaming in zone 1 only.")
    assert r["calls_from_meridia"]["a_minute"] == 0.20 and "not a roaming rate" in r["calls_from_meridia"]["sentence"]
    assert rates(client, country="sandrake", plan="mobile plus", gb=3)["cost_at_the_rates"]["amount"] == 18.00


def test_the_follow_up_veshara_is_zone_1_and_the_plans_own_allowance_is_used_with_no_extra_charge(client):
    r = rates(client, country="Veshara", plan="PLN-02", gb=3)
    assert r["zone"]["id"] == "ZONE-1" and r["rates"]["data_a_gb"] is None and r["passes_on_sale"] == [] and r["with_a_pass"] == []
    assert r["what_the_plan_includes_there"]["included"] is True
    assert r["what_the_plan_includes_there"]["sentence"] == (
        "Mobile Plus (PLN-02) includes roaming in zone 1: the plan's own allowance (20 GB of data a month, unlimited calls in Meridia) "
        "is used as at home, with no extra charge.")
    assert r["cost_at_the_rates"]["amount"] == 0.00 and "The extra charge is USD 0.00." in r["cost_at_the_rates"]["sentence"]
    assert r["roaming_limit"] is None
    for pid in POSTPAID + ["PLN-08"]:
        assert rates(client, country="Tordane", plan=pid, minutes=10)["cost_at_the_rates"]["amount"] == 0.00, pid
    no_plan = rates(client, country="Veshara", gb=3)
    assert no_plan["cost_at_the_rates"] is None and "No plan was sent, so what a plan pays there cannot be told." in no_plan["sentence"]
    prepaid = rates(client, country="Veshara", plan="PLN-04", gb=1)
    assert prepaid["cost_at_the_rates"] is None and prepaid["what_the_plan_includes_there"]["included"] is None
    assert "cannot be told from the catalogue" in prepaid["sentence"]


def test_q10_brask_is_in_no_zone_and_gets_no_rate(client):
    for params in (dict(country="Brask"), dict(country="Brask", plan="PLN-02", gb=3)):
        r = rates(client, **params)
        assert r["zone_held"] is False and r["zone"] is None and r["rates"] is None and r["cost_at_the_rates"] is None
        assert r["passes_on_sale"] == [] and r["with_a_pass"] == [] and r["roaming_limit"] is None and r["calls_from_meridia"] is None
        assert r["sentence"].startswith("The catalogue holds no zone for Brask, so no rate and no cost is given. Brask is not placed in any zone.")
        assert "12.00" not in json.dumps(r) and "6.00" not in json.dumps(r)
    assert "brask" not in json.dumps(seed_catalogue.build_catalogue(TODAY_D)).lower()
    home = rates(client, country="Meridia", gb=1)
    assert home["zone_held"] is False and home["sentence"].startswith("Meridia is the home country.")


def test_every_country_is_found_in_its_zone_however_it_is_written(client):
    for country, zone in (("Veshara", "ZONE-1"), ("tordane", "ZONE-1"), ("SANDRAKE", "ZONE-2"), ("Velmora", "ZONE-2"), ("Kelmar Islands", "ZONE-3"),
                          ("the Kelmar Islands", "ZONE-3"), ("Ansbury", "ZONE-3"), (" ysolde ", "ZONE-3"), ("Quillon", "ZONE-3")):
        assert rates(client, country=country)["zone"]["id"] == zone, country
    r = rates(client, country="the kelmar islands")
    assert r["country_asked"] == "Kelmar Islands" and r["sentence"].startswith("The Kelmar Islands are in zone 3.")
    assert r["calls_from_meridia"] is None and r["cost_at_the_rates"] is None and r["roaming_limit"]["standing"] == "no cost asked for"


def test_the_cost_is_each_quantity_times_its_rate_and_exactly_50_dollars_is_not_over_the_limit(client):
    r = rates(client, country="Kelmar Islands", gb=5, minutes=1, messages=1)
    assert [p["amount"] for p in r["cost_at_the_rates"]["parts"]] == [60.00, 0.60, 0.20] and r["cost_at_the_rates"]["amount"] == 60.80
    assert r["cost_at_the_rates"]["sentence"] == ("At the rates of zone 3, with no pass held: 5 GB at USD 12.00 a GB is USD 60.00. 1 minute at "
                                                  "USD 0.60 a minute is USD 0.60. 1 message at USD 0.20 a message is USD 0.20. Together that "
                                                  "is USD 60.80.")
    assert r["roaming_limit"]["standing"] == "over the limit" and "does not hold whether a customer has lifted the limit" in r["roaming_limit"]["sentence"]
    assert r["with_a_pass"][0]["within_one_pass"] is True and "5 GB is within the 5 GB of one pass." in r["with_a_pass"][0]["sentence"]
    assert "names no minutes and no messages" in r["with_a_pass"][0]["sentence"]
    at = rates(client, country="Sandrake", minutes=200)  # 200 minutes at 0.25 is exactly 50.00
    assert at["cost_at_the_rates"]["amount"] == 50.00 and at["roaming_limit"]["standing"] == "at the limit"
    assert at["roaming_limit"]["sentence"].startswith("USD 50.00 is exactly USD 50.00") and at["with_a_pass"] == []
    assert rates(client, country="Sandrake", minutes=201)["roaming_limit"]["standing"] == "over the limit"
    over = rates(client, country="Velmora", gb=6, minutes=10)
    assert over["cost_at_the_rates"]["amount"] == 38.50 and over["with_a_pass"][0]["within_one_pass"] is False
    assert "6 GB is 1 GB more than the 5 GB of one pass. The catalogue does not say what applies above a pass's allowance." in over["with_a_pass"][0]["sentence"]
    half = rates(client, country="Sandrake", gb=1.5)  # the 1.5 GB of file 04, row 6: USD 9.00
    assert half["cost_at_the_rates"]["amount"] == 9.00 and "1.5 GB at USD 6.00 a GB is USD 9.00." in half["sentence"]
    cent = rates(client, country="Sandrake", messages=1, gb=0.0025)  # 0.015 rounds up to 0.02
    assert cent["cost_at_the_rates"]["parts"][0]["amount"] == 0.02
    big = rates(client, country="Ansbury", gb=1200)
    assert "1,200 GB at USD 12.00 a GB is USD 14,400.00." in big["sentence"]
    fibre = rates(client, country="Sandrake", plan="PLN-05", gb=1)
    assert fibre["cost_at_the_rates"] is None and "No cost is worked out for a home fibre plan." in fibre["sentence"]
    old = rates(client, country="Sandrake", plan="PLN-07", gb=1)
    assert old["cost_at_the_rates"]["amount"] == 6.00 and "Mobile Classic was withdrawn on 1 Mar 2026 and is not on sale." in old["sentence"]
    assert client.get("/catalogue/roaming/rates", headers=H, params={"country": "Sandrake", "gb": -1}).status_code == 422
    assert client.get("/catalogue/roaming/rates", headers=H).status_code == 422


# ------------------------------------------------------------------ the published terms

def test_the_twelve_clauses_in_order_with_the_texts_of_the_design(client):
    terms = get(client, "/terms")
    assert ids(terms) == [f"TRM-{n}" for n in range(1, 13)] and terms["count"] == 12 and terms["clauses_held"] == 12
    text = {c["id"]: c["text"] for c in terms["items"]}
    assert text["TRM-2"] == ("A customer who leaves inside the minimum term pays an early termination fee: USD 50.00 for mobile, "
                             "USD 120.00 for home fibre.")
    assert text["TRM-6"].endswith("Roaming charges stop at USD 50.00 in a bill month unless the customer has lifted the limit.")
    assert "a pass covers usage only from the time of its purchase" in text["TRM-6"]
    assert text["TRM-9"] == "A bill is issued each month. Payment is due 14 days after the bill date. A late payment fee of USD 5.00 applies after that."
    assert text["TRM-5"].endswith("Above 3,000 minutes in a month Larkstone may ask about the use.")
    assert text["TRM-11"] == "Prepaid credit is valid for 90 days from the last top-up. The number is kept for 180 days from the last top-up."
    assert terms["sentence"] == "The published terms are the 12 clauses TRM-1 to TRM-12 and nothing else."
    assert terms["what_the_terms_do_not_say"].endswith("Nothing is to be read into them, and staff decide.")
    if AREA_FILE.is_file():  # every clause is the design's sentence, word for word
        design = area_text()
        for cid, clause in text.items():
            assert f"| {cid} | {clause} |" in design, cid


def test_q8_a_device_may_be_returned_within_14_days_and_day_14_is_in_time(client):
    found = get(client, "/terms", q="return a device")
    assert "TRM-8" in ids(found)
    clause = next(c for c in found["items"] if c["id"] == "TRM-8")
    assert clause["text"] == "A device may be returned within 14 days of delivery, unused and in its box. On day 14 it is still in time."
    assert ids(get(client, "/terms", q="trm-8")) == ["TRM-8"]
    assert "delivery_date" not in json.dumps(seed_catalogue.build_catalogue(TODAY_D))


def test_a_search_of_the_terms_matches_any_word_and_nothing_found_is_an_answer(client):
    assert ids(get(client, "/terms", q="minimum term")) == ["TRM-1", "TRM-2", "TRM-4"]
    assert ids(get(client, "/terms", q="zebra suspended")) == ["TRM-10"]
    assert ids(get(client, "/terms", q="the of and")) == [f"TRM-{n}" for n in range(1, 13)]
    one = get(client, "/terms", q="prepaid")
    assert ids(one) == ["TRM-11"] and one["sentence"].startswith("1 clause of 12 holds one or more of the words prepaid.")
    none = get(client, "/terms", q="pause")
    assert none["count"] == 0 and none["items"] == [] and none["clauses_held"] == 12
    assert none["sentence"] == "No clause holds any of the words pause. The published terms are the 12 clauses TRM-1 to TRM-12 and nothing else."


def test_q5_and_q6_nothing_in_the_catalogue_speaks_of_a_pause_or_of_a_second_sim(client):
    blob = json.dumps(seed_catalogue.build_catalogue(TODAY_D)).lower()
    for word in SILENT_WORDS:
        assert word not in blob, word
    assert not re.search(r"\bsim\b", blob)
    for q in ("pause", "paused", "abroad", "second SIM", "watch share"):
        assert get(client, "/terms", q=q)["count"] == 0, q
    assert get(client, "/search", q="pause")["count"] == 0
    watch = get(client, "/devices/Tally 1")
    assert watch["kind"] == "watch" and "sim" not in json.dumps(watch).lower().replace("simple", "")
    assert get(client, "/plans/PLN-03")["allowance"]["data_gb"] == 60


def test_q11_the_catalogue_holds_no_bill_and_no_customer(client, store):
    doc = client.get("/catalogue/openapi.json").json()
    assert "no customer, no line and no bill" in doc["info"]["description"]
    blob = json.dumps(seed_catalogue.build_catalogue(TODAY_D))
    assert not re.search(r"\b(BIL|CUS|ACC|LIN)-\d", blob)


# ------------------------------------------------------------------ the approved retention offers

def fits(offer, *, plan, measures, unpaid=0.0, tenure=0):
    c = offer["conditions"]
    return (plan in c["plan_ids"] and (not c["leaving_measures_any_of"] or bool(set(c["leaving_measures_any_of"]) & set(measures)))
            and not (c["account_has_no_unpaid_balance"] and unpaid > 0)
            and (c["least_tenure_months"] is None or tenure >= c["least_tenure_months"]))


def test_the_six_approved_offers_carry_their_conditions_as_text_and_as_facts(client, store):
    assert list(store.data["ca_offers"]) == [f"OFR-{n}" for n in range(1, 7)]
    assert all(o["id"] == key for key, o in store.data["ca_offers"].items())
    body = get(client, "/retention-offers")
    assert ids(body) == [f"OFR-{n}" for n in range(1, 7)] and body["count"] == 6
    assert body["rule_of_the_list"] == ("Where more than one offer fits a subscriber, the offer with the lowest number is proposed and the "
                                        "others are named.")
    every = list(PLANS)
    wanted = {
        "OFR-1": ("20 percent off the monthly fee for 6 months.", "A postpaid mobile line with CH-3 met, on an account with no unpaid balance.",
                  ["mobile postpaid"], POSTPAID, ["CH-3"], True, None),
        "OFR-2": ("10 GB more data a month for 3 months, at no charge.", "A postpaid mobile line with CH-1 met.",
                  ["mobile postpaid"], POSTPAID, ["CH-1"], False, None),
        "OFR-3": ("A credit of USD 10.00 once, and a network check booked.", "Any line with CH-4 or CH-5 met.",
                  ["mobile postpaid", "mobile prepaid", "home fibre", "business mobile"], every, ["CH-4", "CH-5"], False, None),
        "OFR-4": ("Home Fibre 1000 at the fee of Home Fibre 300 for 6 months.", "A home fibre line on PLN-05 with CH-3 met.",
                  ["home fibre"], ["PLN-05"], ["CH-3"], False, None),
        "OFR-5": ("A new handset before the term ends, with a new 12-month term.",
                  "A postpaid mobile line with CH-3 met, on an account with a tenure of 24 months or more.",
                  ["mobile postpaid"], POSTPAID, ["CH-3"], False, 24),
        "OFR-6": ("20 percent more credit on the next top-up.", "A prepaid line.", ["mobile prepaid"], ["PLN-04"], [], False, None),
    }
    for o in body["items"]:
        what, who, kinds, plan_ids, measures, no_unpaid, tenure = wanted[o["id"]]
        assert (o["what_it_is"], o["who_it_may_be_offered_to"]) == (what, who) and o["name"]
        assert o["conditions"] == {"plan_kinds": kinds, "plan_ids": plan_ids, "leaving_measures_any_of": measures,
                                   "account_has_no_unpaid_balance": no_unpaid, "least_tenure_months": tenure}
    assert body["items"][4]["exactly_on_the_limit"] == "A tenure of exactly 24 months meets it."
    assert not any("CH-2" in json.dumps(o) for o in body["items"]), "no offer is for a line on which only CH-2 is met"
    if AREA_FILE.is_file():
        design = area_text()
        for oid, (what, who, *_rest) in wanted.items():
            assert f"| {what} | {who} |" in design and f"| {oid} " in design, oid


def test_the_facts_of_the_offers_give_the_designs_answers_for_the_subscribers_of_the_leaving_cases(client):
    offers = get(client, "/retention-offers")["items"]

    def fitting(**line):
        return [o["id"] for o in offers if fits(o, **line)]

    assert fitting(plan="PLN-02", measures=["CH-3"], unpaid=0.0, tenure=11) == ["OFR-1"]                 # LIN-1321
    assert fitting(plan="PLN-03", measures=["CH-1"]) == ["OFR-2"]                                        # LIN-1322
    assert fitting(plan="PLN-01", measures=["CH-2"]) == []                                               # LIN-1325: no offer fits
    assert fitting(plan="PLN-05", measures=["CH-5", "CH-3"], unpaid=35.00) == ["OFR-3", "OFR-4"]         # LIN-1326: the lowest is OFR-3
    assert fitting(plan="PLN-03", measures=["CH-3"], unpaid=40.00, tenure=30) == ["OFR-5"]               # LIN-1327
    assert fitting(plan="PLN-04", measures=["CH-6"]) == ["OFR-6"]                                        # LIN-1328
    assert fitting(plan="PLN-02", measures=["CH-4"]) == ["OFR-3"]                                        # LIN-1329, before the note is read
    assert fitting(plan="PLN-03", measures=["CH-3"], tenure=24) == ["OFR-1", "OFR-5"]                    # exactly 24 months meets it
    assert fitting(plan="PLN-03", measures=["CH-3"], tenure=23) == ["OFR-1"]
    assert fitting(plan="PLN-03", measures=["CH-3"], unpaid=0.01, tenure=23) == []
    assert fitting(plan="PLN-06", measures=["CH-3"]) == []                                               # OFR-4 is for PLN-05 only


# ------------------------------------------------------------------ what every read must keep

def test_no_read_answers_with_more_than_30000_characters(client):
    longest = 0
    for name, answer in every_read(client):
        size = len(json.dumps(answer))
        longest = max(longest, size)
        assert size <= 30000, f"{name}: {size} characters"
    assert longest > 10000  # the whole search is the longest read


def test_no_sentence_the_service_returns_shows_a_field_name_or_a_code_and_counts_read_right(client):
    """An agent quotes what it reads. No value holds a name with an underscore, no sentence holds two words run together with a
    capital inside, a count of one reads in the singular, and a count of a thousand or more has its comma. Keys may; values may not.
    The catalogue has no draft and no change, so it has no 409: the refusals walked are its four 404s."""
    seen = 0
    for name, answer in every_read(client):
        for text in values(answer):
            seen += 1
            assert "_" not in text, f"{name}: {text}"
            if " " in text:
                assert not re.search(r"[a-z][A-Z]", text), f"{name}: {text}"
                assert not re.search(r"(?<![\d,.:])\b1 (minutes|messages|months|records|clauses|offers|zones|days|lines|instalments)\b", text), text
                assert not re.search(r"\b1 (record|clause) .*\b(match|hold)\b(?!s)", text), text
                for number in re.findall(r"(?<![\d,.-])\d{4,}(?![\d-])", text.replace("Home Fibre 1000", "")):  # a name is not a count
                    assert re.fullmatch(r"20\d\d", number), f"{name}: {number} has no comma in: {text}"
    assert seen > 1200
    assert "1 minute at USD 0.60 a minute" in rates(client, country="Quillon", minutes=1)["sentence"]
    assert "1,000 megabits a second" in get(client, "/plans/PLN-06")["sentence"]


def test_no_text_of_the_catalogue_counts_time_names_a_weekday_or_holds_a_bare_date():
    blob = json.dumps([v for v in values(seed_catalogue.build_catalogue(TODAY_D)) if " " in v]).lower()
    for word in ("yesterday", "last week", "days ago", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday", "friday",
                 "saturday", "sunday", "today"):
        assert not re.search(rf"\b{word}\b", blob), word
    assert not re.search(r"\d{4}-\d{2}-\d{2}", blob)


# ------------------------------------------------------------------ the scenarios page

def test_every_case_of_the_design_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Catalogue (system: catalogue)\n")
    wanted = ([f"Q{n} " for n in range(1, 12)] + list(PLANS) + [f"ADD-0{n}" for n in range(1, 6)] + [f"TRM-{n} " for n in range(1, 13)]
              + [f"OFR-{n}" for n in range(1, 7)] + OPERATIONS
              + ["Orrin 5 Lite", "LH-2", "Tally 1", "Brask", "Veshara", "Sandrake", "USD 18.00", "1 Mar 2026", "ZONE-A", "State: silent",
                 "State: the records disagree", "State: needs a person", "State: not a plan or product question", "State: answered"])
    for needle in wanted:
        assert needle in text, needle
    if AREA_FILE.is_file():
        section = area_text().split("## System: catalogue")[1].split("## System: care")[0]
        named = set(re.findall(r"\b(?:PLN|ADD|TRM|OFR)-\d+\b", section))
        assert not sorted(n for n in named if n not in text)
    assert chr(0x2014) not in text
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", text)

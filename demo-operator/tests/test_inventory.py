"""Inventory: the network of scenarios/inventory.md, proved against the service."""
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from operator_demo.seed_inventory import cut_off_by, dependents
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "inventory.md"


def get(client, path, **params):
    r = client.get(f"/inventory{path}", headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def standing(resource: dict) -> dict:
    return {s["service_id"]: s["standing"] for s in resource["services_depending"]}


# ------------------------------------------------------------------ the frame

def test_the_network_is_the_size_the_design_gives(client):
    sites = get(client, "/sites")
    # twelve of the first group, the two the orders area adds (SIT-152 and SIT-153), the five of the business area (SIT-160 to SIT-164)
    # and the seven of the field area (SIT-170 to SIT-176)
    assert sites["count"] == 26
    assert sorted({s["region"] for s in sites["items"]}) == ["Marlow Reach", "Port Ilvane", "Tallowby"]
    kinds = [s["kind"] for s in sites["items"]]
    assert kinds.count("core site") == 2 and kinds.count("aggregation site") == 6
    assert sum(1 for k in kinds if k.startswith("access site")) == 18
    everything = get(client, "/resources")
    assert everything["count"] == 82 and sum(1 for r in everything["items"] if r["is_link"]) == 44   # 19 from the field area, 15 from the business area
    assert get(client, "/services")["count"] == 44
    old = [r for r in everything["items"] if r["id"] < "RES-2500"]
    assert len(old) == 34 and sum(1 for r in old if r["is_link"]) == 17   # the network of the first group, as it was
    assert sum(1 for s in get(client, "/services")["items"] if not s.get("single_line")) == 28


def test_the_four_pieces_of_equipment_other_areas_name_are_where_the_design_puts_them(client):
    for rid, role, region in (("RES-2001", "core router", "Port Ilvane"), ("RES-2002", "log collection server", "Port Ilvane"),
                              ("RES-2021", "aggregation router", "Marlow Reach"), ("RES-2061", "access switch", "Tallowby")):
        r = get(client, f"/resources/{rid}")
        assert (r["role"], r["region"]) == (role, region), rid
        assert r["operationalState"] == "enabled" and r["administrativeState"] == "unlocked" and r["usageState"] == "active"


def test_equipment_is_named_by_role_and_an_simulated_model(client):
    models = {r["model"] for r in get(client, "/resources")["items"]}
    assert models == {"core router LR-9", "aggregation router AR-4", "access switch AS-2", "radio unit RU-7",
                      "fibre line terminal FT-3", "log collection server LS-2", "optical link OL-10", "optical link OL-1",
                      # added by the service assurance and field area
                      "aggregation router AR-5", "access switch AS-3", "power unit PB-48", "fibre link FL-2"}


# ------------------------------------------------------------------ what depends on what, as figures

def test_the_link_to_lantern_wharf_carries_two_sites_and_four_services(client):
    r = get(client, "/resources/RES-2114")
    assert r["is_link"] and r["ends"] == ["RES-2011", "RES-2012"] and r["site_ids"] == ["SIT-103", "SIT-111"]
    assert standing(r) == {"SVC-3001": "no second path", "SVC-3002": "has a second path through RES-2116",
                           "SVC-3003": "no second path", "SVC-3004": "no second path"}
    assert r["services_with_no_second_path"] == ["SVC-3001", "SVC-3003", "SVC-3004"]
    assert r["services_with_a_second_path"] == ["SVC-3002"]
    c = r["customers_depending"]
    assert [(b["customer_id"], b["customer_name"], b["service_id"], b["contract_id"], b["standing"]) for b in c["business_customers"]] == [
        ("CUS-1127", "Garnock Marine Supplies", "SVC-3001", "CTR-4811", "no second path"),
        ("CUS-1128", "Ilvane Cold Stores", "SVC-3002", "CTR-4812", "has a second path through RES-2116")]
    assert (c["business_customer_count"], c["home_lines"], c["mobile_lines"]) == (2, 96, 1840)
    assert r["downstream_resources"] == ["RES-2012", "RES-2013", "RES-2014", "RES-2115"]
    assert r["downstream_sites"] == ["SIT-111", "SIT-112"]
    assert r["sentence"] == ("Services that rest on RES-2114: 4. With no second path: 3. With a second path: 1. Services of business "
                             "customers among them: 2. Home lines carried: 96. Mobile lines carried: 1,840. Other sites that lose every "
                             "way to the core if it fails: 2 (SIT-111, SIT-112).")


def test_a_cabinet_line_terminal_carries_212_home_lines_and_no_business_customer(client):
    r = get(client, "/resources/RES-2044")
    assert standing(r) == {"SVC-3007": "no second path"}
    c = r["customers_depending"]
    assert (c["business_customer_count"], c["business_customers"], c["home_lines"], c["mobile_lines"]) == (0, [], 212, 0)
    assert r["downstream_resources"] == [] and r["downstream_sites"] == []


def test_the_orchard_road_line_terminal_carries_two_business_customers_and_140_home_lines(client):
    r = get(client, "/resources/RES-2063")
    assert standing(r) == {"SVC-3011": "no second path", "SVC-3012": "no second path", "SVC-3013": "no second path"}
    c = r["customers_depending"]
    assert [b["customer_id"] for b in c["business_customers"]] == ["CUS-1133", "CUS-1134"]
    assert (c["home_lines"], c["mobile_lines"], c["home_lines_with_no_second_path"]) == (140, 0, 140)


def test_an_aggregation_router_is_the_only_way_for_what_sits_behind_it(client):
    r = get(client, "/resources/RES-2021")
    assert set(standing(r).values()) == {"no second path"} and sorted(standing(r)) == ["SVC-3005", "SVC-3006", "SVC-3008", "SVC-3018"]
    assert r["downstream_resources"] == ["RES-2041", "RES-2042", "RES-2104"] and r["downstream_sites"] == ["SIT-107"]
    assert r["customers_depending"]["home_lines"] == 64 and r["customers_depending"]["mobile_lines"] == 2260


def test_a_core_uplink_has_a_second_path_for_everything_on_it(client):
    r = get(client, "/resources/RES-2101")
    assert set(standing(r).values()) == {"has a second path through RES-2107"}
    assert r["services_with_no_second_path"] == [] and r["downstream_sites"] == []
    assert r["customers_depending"]["home_lines_with_no_second_path"] == 0
    assert set(standing(get(client, "/resources/RES-2102")).values()) == {"has a second path through RES-2106"}


def test_a_second_way_in_is_a_second_path_and_losing_it_cuts_nothing(client):
    r = get(client, "/resources/RES-2117")
    assert standing(r) == {"SVC-3015": "has a second path through RES-2105"}
    assert r["ends"] == ["RES-2051", "customer premises"]
    assert standing(get(client, "/resources/RES-2105")) == {"SVC-3014": "no second path", "SVC-3015": "has a second path through RES-2117"}


def test_equipment_that_carries_no_service_says_so(client):
    r = get(client, "/resources/RES-2002")
    assert r["services_depending"] == [] and r["sentence"] == "No service rests on RES-2002."
    assert r["customers_depending"]["business_customer_count"] == 0


def test_the_figures_are_the_same_wherever_they_are_read(client):
    data = build_all(TODAY_D)
    for rid in data["inv_resources"]:
        api = get(client, f"/resources/{rid}")
        assert api["services_depending"] == dependents(data, rid)["services_depending"]
        assert api["downstream_resources"] == cut_off_by(data, rid)
    at_site = get(client, "/sites/SIT-111/resources")
    assert [r["id"] for r in at_site["items"]] == ["RES-2012", "RES-2013", "RES-2114", "RES-2115"]
    assert at_site["items"][2]["sentence"] == get(client, "/resources/RES-2114")["sentence"]


# ------------------------------------------------------------------ services

def test_a_service_gives_its_path_its_customer_and_its_contract_in_one_read(client):
    s = get(client, "/services/SVC-3001")
    assert s["kind"] == "business site-to-site connection" and s["state"] == "active"
    assert s["path"] == ["RES-2012", "RES-2114", "RES-2011", "RES-2109", "RES-2001"]
    assert [(p["resource_id"], p["if_it_fails"]) for p in s["path_named"]] == [
        ("RES-2012", "no second path"), ("RES-2114", "no second path"), ("RES-2011", "no second path"),
        ("RES-2109", "has a second path through RES-2110"), ("RES-2001", "has a second path through RES-2110")]
    assert s["rests_with_no_second_path_on"] == ["RES-2012", "RES-2114", "RES-2011"]
    assert s["customer"] == {"customer_id": "CUS-1127", "customer_name": "Garnock Marine Supplies"} and s["contract_id"] == "CTR-4811"
    assert s["open_tickets"] == sorted(s["open_tickets"]) and isinstance(s["open_outages"], list)


def test_a_service_with_a_second_way_in_has_a_second_path_at_its_own_end(client):
    s = get(client, "/services/SVC-3002")
    assert s["second_way_in"] == {"joins": "RES-2011", "by_link": "RES-2116"}
    assert s["rests_with_no_second_path_on"] == ["RES-2011"]
    assert get(client, "/services/SVC-3015")["rests_with_no_second_path_on"] == ["RES-2051"]


def test_a_block_of_home_lines_gives_a_count_and_no_list_of_people(client):
    s = get(client, "/services/SVC-3007")
    assert s["customer"] is None and s["home_lines"] == 212 and s["contract_id"] is None
    assert "count of lines, not a list of people" in s["customer_sentence"]


def test_list_services_on_a_link_gives_whole_services_with_their_standing(client):
    out = get(client, "/resources/RES-2114/services")
    assert [(s["id"], s["if_this_fails"]) for s in out["items"]] == [
        ("SVC-3001", "no second path"), ("SVC-3002", "has a second path through RES-2116"),
        ("SVC-3003", "no second path"), ("SVC-3004", "no second path")]
    assert all(s["path_named"] for s in out["items"])
    assert get(client, "/resources/RES-2002/services") ["count"] == 0


# ------------------------------------------------------------------ searching, and nothing found

def test_a_search_matches_any_word_and_lists_everything_when_empty(client):
    assert [r["id"] for r in get(client, "/resources", text="RES-2021 nonsenseword")["items"]] == ["RES-2021"]
    both = [r["id"] for r in get(client, "/resources", text="RU-7 FT-3")["items"]]
    assert both == ["RES-2013", "RES-2014", "RES-2042", "RES-2044", "RES-2062", "RES-2063",
                    "RES-2511", "RES-2512", "RES-2530", "RES-2531", "RES-2532", "RES-2563", "RES-2703", "RES-2710", "RES-2711"]
    assert get(client, "/resources")["count"] == 82
    assert [s["id"] for s in get(client, "/services", text="CUS-1135")["items"]] == ["SVC-3015"]
    assert {s["id"] for s in get(client, "/services", text="RES-2114")["items"]} == {"SVC-3001", "SVC-3002", "SVC-3003", "SVC-3004"}
    assert [s["id"] for s in get(client, "/sites", region="tallowby")["items"]] == ["SIT-105", "SIT-109", "SIT-110", "SIT-153", "SIT-162", "SIT-163", "SIT-175"]


def test_a_search_that_finds_nothing_is_an_answer(client):
    for path, params in (("/resources", {"text": "zeppelin"}), ("/services", {"text": "zeppelin"}), ("/sites", {"region": "Northmoor"})):
        out = get(client, path, **params)
        assert out["count"] == 0 and out["items"] == [] and "no " in out["sentence"]


@pytest.mark.parametrize("path, ident", [("/sites/SIT-199", "SIT-199"), ("/resources/RES-2999", "RES-2999"),
                                          ("/services/SVC-3999", "SVC-3999"), ("/sites/SIT-199/resources", "SIT-199"),
                                          ("/resources/RES-2999/services", "RES-2999")])
def test_a_record_the_inventory_does_not_hold_answers_404_with_the_id(client, path, ident):
    r = client.get(f"/inventory{path}", headers=H)
    assert r.status_code == 404 and ident in r.json()["detail"] and r.json()["applied"] is False


def test_an_id_in_small_letters_is_read_as_the_same_id(client):
    assert get(client, "/resources/res-2114")["id"] == "RES-2114" and get(client, "/services/svc-3001")["id"] == "SVC-3001"


# ------------------------------------------------------------------ thirteen reads, one draft, one held change

def test_the_inventory_has_fifteen_operations_thirteen_read_one_saves_a_draft_and_one_is_a_held_change(client):
    doc = client.get("/inventory/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"]) for item in doc["paths"].values() for method, op in item.items()}
    first_group = ["get_resource", "get_service", "get_site", "list_resources_at_site", "list_services_on_resource",
                   "list_sites", "search_resources", "search_services"]
    orders_area = ["correct_inventory_record", "get_inventory_reconciliation", "get_reconciliation_notes", "list_inventory_drafts",
                   "list_ports_on_resource", "save_reconciliation_findings"]
    business_area = ["check_serviceability"]
    assert sorted(ops) == sorted(first_group + orders_area + business_area)
    assert all(ops[name][0] == "get" for name in first_group)   # the eight operations of the first group still only read
    posts = {name: summary for name, (method, summary) in ops.items() if method == "post"}
    assert sorted(posts) == ["correct_inventory_record", "save_reconciliation_findings"]
    assert posts["save_reconciliation_findings"].endswith("(draft)") and posts["correct_inventory_record"].endswith("(change)")


def test_reading_changes_nothing(client, store):
    for path in ("/sites", "/resources/RES-2114", "/services/SVC-3001", "/resources", "/sites/SIT-111/resources",
                 "/resources/RES-2511/ports", "/reconciliation/findings", "/services/SVC-3511"):
        get(client, path)
    for region in ("Marlow Reach", "Tallowby", "Port Ilvane"):
        get(client, "/reconciliation", region=region)
    assert store.data == build_all(TODAY_D)
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {}


def test_the_scenarios_page_holds_every_figure_the_other_systems_cases_rest_on():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Inventory (system: inventory)")
    for needle in ("RES-2001", "RES-2002", "RES-2021", "RES-2061", "RES-2114", "RES-2044", "RES-2063", "RES-2117", "SVC-3001",
                   "SVC-3002", "SVC-3007", "SVC-3015", "SIT-111", "SIT-112", "212", "140", "96", "1,840", "RES-2999",
                   "SIT-152", "SIT-153", "RES-2511", "RES-2512", "RES-2520", "RES-2530", "RES-2531", "RES-2532", "RES-2540", "RES-2547",
                   "SVC-3511", "SVC-3514", "SVC-3518", "SVC-3530", "SVC-3533", "SVC-3534"):
        assert needle in text, needle


def test_a_site_the_inventory_does_not_hold_is_answered_with_the_sites_it_holds(client, store):
    r = client.get("/inventory/sites/SIT-999", headers=H)
    assert r.status_code == 404 and "SIT-170 to SIT-176" in r.json()["detail"] and "SIT-101 to SIT-112" in r.json()["detail"]
    assert len(store.data["inv_sites"]) == 26
    assert "twenty-six sites" in client.get("/inventory/openapi.json", headers=H).json()["info"]["description"]

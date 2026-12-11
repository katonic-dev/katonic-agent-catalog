"""What the orders area adds to the inventory: the added network, the ports, what the network reports, the reconciliation,
its saved findings and the held correction. Every right answer of scenarios/inventory-network.md proved against the service."""
import copy
import hashlib
import json
import re
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from operator_demo.seed_inventory import cut_off_by, dependents, region_of, service_on
from operator_demo.seed_inventory_network import compare
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "inventory-network.md"
AREA_FILE = Path(__file__).resolve().parent.parent.parent / "telecom" / "spec" / "05-orders-and-activation.md"


def area_text():
    """The design notes this test compares with. They are not shipped with every copy of the operator."""
    if not AREA_FILE.is_file():
        pytest.skip("the design notes are not next to this copy of the operator")
    return AREA_FILE.read_text(encoding="utf-8")
NOT_ON_NETWORK = "in the inventory, not on the network"
NOT_IN_INVENTORY = "on the network, not in the inventory"
FIELD_DIFFERS = "both, with a field that differs"
LIKELY, NO_CAUSE, OPEN_ORDER, CANNOT = "likely cause shown", "no cause shown", "explained by an open order", "cannot be told"
ASK_AGAIN = "ask for the report again from the equipment it was not received from"
LOOK_INTO = "look into the rows the records do not explain"
CHECK_EACH = "check each likely cause and decide which records to correct"
NOT_YET = "nothing to correct yet: every row has an open order"
AGREE = "nothing to correct: the inventory and the network agree"
TEAM = {"corrected_by": "Isolde Marchbank", "reason": "Checked against the row of the reconciliation."}
ADDED_EQUIPMENT = ["RES-2511", "RES-2512", "RES-2520", "RES-2530", "RES-2531", "RES-2532"]
ADDED_LINKS = [f"RES-25{n}" for n in range(40, 48)]
ADDED_SERVICES = ["SVC-3511", "SVC-3514", "SVC-3518", "SVC-3530", "SVC-3531", "SVC-3532", "SVC-3533", "SVC-3534"]
ROW_ORDERS = {"REC-501": "ORD-4421", "REC-502": "ORD-4422", "REC-503": "ORD-4423", "REC-504": "ORD-4424", "REC-505": "ORD-4425",
              "REC-506": "ORD-4426", "REC-507": "ORD-4427"}

# The figures of the first group's network, taken by script from the inventory BEFORE the orders area added to it:
# for each of the 34 pieces of equipment and links, the standing of every service that rests on it, the equipment and the
# sites that lose every way to the core when it fails, and the sentence. They must never move.
FIGURES = {'RES-2001': ({'SVC-3001': 'has a second path through RES-2110',
               'SVC-3002': 'has a second path through RES-2110',
               'SVC-3003': 'has a second path through RES-2110',
               'SVC-3004': 'has a second path through RES-2110',
               'SVC-3005': 'has a second path through RES-2107',
               'SVC-3006': 'has a second path through RES-2107',
               'SVC-3008': 'has a second path through RES-2107',
               'SVC-3011': 'has a second path through RES-2106',
               'SVC-3012': 'has a second path through RES-2106',
               'SVC-3013': 'has a second path through RES-2106',
               'SVC-3014': 'has a second path through RES-2106',
               'SVC-3015': 'has a second path through RES-2106',
               'SVC-3016': 'has a second path through RES-2110',
               'SVC-3017': 'has a second path through RES-2106',
               'SVC-3018': 'has a second path through RES-2107'},
              ['RES-2002'],
              [],
              'Services that rest on RES-2001: 15. With no second path: 0. With a second path: 15. Services of business customers among them: 9. '
              'Home lines carried: 300. Mobile lines carried: 5,580. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2002': ({}, [], [], 'No service rests on RES-2002.'),
 'RES-2003': ({'SVC-3007': 'has a second path through RES-2108',
               'SVC-3009': 'has a second path through RES-2108',
               'SVC-3010': 'has a second path through RES-2108'},
              [],
              [],
              'Services that rest on RES-2003: 3. With no second path: 0. With a second path: 3. Services of business customers among them: 2. Home '
              'lines carried: 212. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2011': ({'SVC-3001': 'no second path',
               'SVC-3002': 'no second path',
               'SVC-3003': 'no second path',
               'SVC-3004': 'no second path',
               'SVC-3016': 'no second path'},
              ['RES-2012', 'RES-2013', 'RES-2014', 'RES-2114', 'RES-2115'],
              ['SIT-111', 'SIT-112'],
              'Services that rest on RES-2011: 5. With no second path: 5. With a second path: 0. Services of business customers among them: 3. Home '
              'lines carried: 96. Mobile lines carried: 1,840. Other sites that lose every way to the core if it fails: 2 (SIT-111, SIT-112).'),
 'RES-2012': ({'SVC-3001': 'no second path',
               'SVC-3002': 'has a second path through RES-2116',
               'SVC-3003': 'no second path',
               'SVC-3004': 'no second path'},
              ['RES-2013', 'RES-2014', 'RES-2115'],
              ['SIT-112'],
              'Services that rest on RES-2012: 4. With no second path: 3. With a second path: 1. Services of business customers among them: 2. Home '
              'lines carried: 96. Mobile lines carried: 1,840. Other sites that lose every way to the core if it fails: 1 (SIT-112).'),
 'RES-2013': ({'SVC-3003': 'no second path'},
              [],
              [],
              'Services that rest on RES-2013: 1. With no second path: 1. With a second path: 0. Services of business customers among them: 0. Home '
              'lines carried: 0. Mobile lines carried: 1,840. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2014': ({'SVC-3004': 'no second path'},
              [],
              [],
              'Services that rest on RES-2014: 1. With no second path: 1. With a second path: 0. Services of business customers among them: 0. Home '
              'lines carried: 96. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2021': ({'SVC-3005': 'no second path', 'SVC-3006': 'no second path', 'SVC-3008': 'no second path', 'SVC-3018': 'no second path'},
              ['RES-2041', 'RES-2042', 'RES-2104'],
              ['SIT-107'],
              'Services that rest on RES-2021: 4. With no second path: 4. With a second path: 0. Services of business customers among them: 2. Home '
              'lines carried: 64. Mobile lines carried: 2,260. Other sites that lose every way to the core if it fails: 1 (SIT-107).'),
 'RES-2022': ({'SVC-3007': 'no second path', 'SVC-3009': 'no second path', 'SVC-3010': 'no second path'},
              ['RES-2043', 'RES-2044', 'RES-2112'],
              ['SIT-108'],
              'Services that rest on RES-2022: 3. With no second path: 3. With a second path: 0. Services of business customers among them: 2. Home '
              'lines carried: 212. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 1 (SIT-108).'),
 'RES-2041': ({'SVC-3005': 'no second path', 'SVC-3006': 'no second path', 'SVC-3018': 'no second path'},
              ['RES-2042'],
              [],
              'Services that rest on RES-2041: 3. With no second path: 3. With a second path: 0. Services of business customers among them: 1. Home '
              'lines carried: 64. Mobile lines carried: 2,260. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2042': ({'SVC-3005': 'no second path', 'SVC-3018': 'no second path'},
              [],
              [],
              'Services that rest on RES-2042: 2. With no second path: 2. With a second path: 0. Services of business customers among them: 0. Home '
              'lines carried: 64. Mobile lines carried: 2,260. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2043': ({'SVC-3007': 'no second path', 'SVC-3009': 'no second path'},
              ['RES-2044'],
              [],
              'Services that rest on RES-2043: 2. With no second path: 2. With a second path: 0. Services of business customers among them: 1. Home '
              'lines carried: 212. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2044': ({'SVC-3007': 'no second path'},
              [],
              [],
              'Services that rest on RES-2044: 1. With no second path: 1. With a second path: 0. Services of business customers among them: 0. Home '
              'lines carried: 212. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2051': ({'SVC-3011': 'no second path',
               'SVC-3012': 'no second path',
               'SVC-3013': 'no second path',
               'SVC-3014': 'no second path',
               'SVC-3015': 'no second path',
               'SVC-3017': 'no second path'},
              ['RES-2061', 'RES-2062', 'RES-2063', 'RES-2105', 'RES-2113'],
              ['SIT-109', 'SIT-110'],
              'Services that rest on RES-2051: 6. With no second path: 6. With a second path: 0. Services of business customers among them: 4. Home '
              'lines carried: 140. Mobile lines carried: 1,480. Other sites that lose every way to the core if it fails: 2 (SIT-109, SIT-110).'),
 'RES-2061': ({'SVC-3014': 'no second path', 'SVC-3015': 'has a second path through RES-2117'},
              ['RES-2062'],
              [],
              'Services that rest on RES-2061: 2. With no second path: 1. With a second path: 1. Services of business customers among them: 1. Home '
              'lines carried: 0. Mobile lines carried: 1,480. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2062': ({'SVC-3014': 'no second path'},
              [],
              [],
              'Services that rest on RES-2062: 1. With no second path: 1. With a second path: 0. Services of business customers among them: 0. Home '
              'lines carried: 0. Mobile lines carried: 1,480. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2063': ({'SVC-3011': 'no second path', 'SVC-3012': 'no second path', 'SVC-3013': 'no second path'},
              [],
              [],
              'Services that rest on RES-2063: 3. With no second path: 3. With a second path: 0. Services of business customers among them: 2. Home '
              'lines carried: 140. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2101': ({'SVC-3005': 'has a second path through RES-2107',
               'SVC-3006': 'has a second path through RES-2107',
               'SVC-3008': 'has a second path through RES-2107',
               'SVC-3018': 'has a second path through RES-2107'},
              [],
              [],
              'Services that rest on RES-2101: 4. With no second path: 0. With a second path: 4. Services of business customers among them: 2. Home '
              'lines carried: 64. Mobile lines carried: 2,260. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2102': ({'SVC-3011': 'has a second path through RES-2106',
               'SVC-3012': 'has a second path through RES-2106',
               'SVC-3013': 'has a second path through RES-2106',
               'SVC-3014': 'has a second path through RES-2106',
               'SVC-3015': 'has a second path through RES-2106',
               'SVC-3017': 'has a second path through RES-2106'},
              [],
              [],
              'Services that rest on RES-2102: 6. With no second path: 0. With a second path: 6. Services of business customers among them: 4. Home '
              'lines carried: 140. Mobile lines carried: 1,480. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2103': ({'SVC-3007': 'has a second path through RES-2108',
               'SVC-3009': 'has a second path through RES-2108',
               'SVC-3010': 'has a second path through RES-2108'},
              [],
              [],
              'Services that rest on RES-2103: 3. With no second path: 0. With a second path: 3. Services of business customers among them: 2. Home '
              'lines carried: 212. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2104': ({'SVC-3005': 'no second path', 'SVC-3006': 'no second path', 'SVC-3018': 'no second path'},
              ['RES-2041', 'RES-2042'],
              ['SIT-107'],
              'Services that rest on RES-2104: 3. With no second path: 3. With a second path: 0. Services of business customers among them: 1. Home '
              'lines carried: 64. Mobile lines carried: 2,260. Other sites that lose every way to the core if it fails: 1 (SIT-107).'),
 'RES-2105': ({'SVC-3014': 'no second path', 'SVC-3015': 'has a second path through RES-2117'},
              ['RES-2061', 'RES-2062'],
              ['SIT-109'],
              'Services that rest on RES-2105: 2. With no second path: 1. With a second path: 1. Services of business customers among them: 1. Home '
              'lines carried: 0. Mobile lines carried: 1,480. Other sites that lose every way to the core if it fails: 1 (SIT-109).'),
 'RES-2106': ({}, [], [], 'No service rests on RES-2106.'),
 'RES-2107': ({}, [], [], 'No service rests on RES-2107.'),
 'RES-2108': ({}, [], [], 'No service rests on RES-2108.'),
 'RES-2109': ({'SVC-3001': 'has a second path through RES-2110',
               'SVC-3002': 'has a second path through RES-2110',
               'SVC-3003': 'has a second path through RES-2110',
               'SVC-3004': 'has a second path through RES-2110',
               'SVC-3016': 'has a second path through RES-2110'},
              [],
              [],
              'Services that rest on RES-2109: 5. With no second path: 0. With a second path: 5. Services of business customers among them: 3. Home '
              'lines carried: 96. Mobile lines carried: 1,840. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2110': ({}, [], [], 'No service rests on RES-2110.'),
 'RES-2111': ({}, [], [], 'No service rests on RES-2111.'),
 'RES-2112': ({'SVC-3007': 'no second path', 'SVC-3009': 'no second path'},
              ['RES-2043', 'RES-2044'],
              ['SIT-108'],
              'Services that rest on RES-2112: 2. With no second path: 2. With a second path: 0. Services of business customers among them: 1. Home '
              'lines carried: 212. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 1 (SIT-108).'),
 'RES-2113': ({'SVC-3011': 'no second path', 'SVC-3012': 'no second path', 'SVC-3013': 'no second path'},
              ['RES-2063'],
              ['SIT-110'],
              'Services that rest on RES-2113: 3. With no second path: 3. With a second path: 0. Services of business customers among them: 2. Home '
              'lines carried: 140. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 1 (SIT-110).'),
 'RES-2114': ({'SVC-3001': 'no second path',
               'SVC-3002': 'has a second path through RES-2116',
               'SVC-3003': 'no second path',
               'SVC-3004': 'no second path'},
              ['RES-2012', 'RES-2013', 'RES-2014', 'RES-2115'],
              ['SIT-111', 'SIT-112'],
              'Services that rest on RES-2114: 4. With no second path: 3. With a second path: 1. Services of business customers among them: 2. Home '
              'lines carried: 96. Mobile lines carried: 1,840. Other sites that lose every way to the core if it fails: 2 (SIT-111, SIT-112).'),
 'RES-2115': ({'SVC-3004': 'no second path'},
              ['RES-2014'],
              ['SIT-112'],
              'Services that rest on RES-2115: 1. With no second path: 1. With a second path: 0. Services of business customers among them: 0. Home '
              'lines carried: 96. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 1 (SIT-112).'),
 'RES-2116': ({'SVC-3002': 'has a second path through RES-2114'},
              [],
              [],
              'Services that rest on RES-2116: 1. With no second path: 0. With a second path: 1. Services of business customers among them: 1. Home '
              'lines carried: 0. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.'),
 'RES-2117': ({'SVC-3015': 'has a second path through RES-2105'},
              [],
              [],
              'Services that rest on RES-2117: 1. With no second path: 0. With a second path: 1. Services of business customers among them: 1. Home '
              'lines carried: 0. Mobile lines carried: 0. Other sites that lose every way to the core if it fails: 0.')}
# The same, with nothing left out: dependents, cut_off_by, the region and the record of each of the 34, service_on for each
# of the 18 services on each of the 34, and the records of the 18 services and the 12 sites, as one fingerprint.
FINGERPRINT_BEFORE = "213b4bb9d7c5f58f253bb6ce48d6442e6c8e0bfe"


def get(client, path, code=200, **params):
    r = client.get(f"/inventory{path}", headers=H, params=params)
    assert r.status_code == code, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/inventory{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def rec(client, region, code=200):
    return get(client, "/reconciliation", code, region=region)


def rows_of(client, region="Marlow Reach"):
    return {r["id"]: r for r in rec(client, region)["items"]}


def needs_orders(store, *ids):
    """The orders system is another helper's. A test that needs its records is skipped while they are absent."""
    held = store.data.get("or_orders", {})
    missing = [i for i in ids if i not in held]
    if missing:
        pytest.skip(f"the orders system does not hold {', '.join(missing)} yet")


def group(cause, rows, mark, **extra):
    return {"likely_cause": cause, "rows": rows, "what_the_inventory_says": "As the reconciliation gave it.",
            "what_the_network_reports": "As the reconciliation gave it.", "records_behind_it": "As the reconciliation gave it.",
            "mark": mark, **extra}


def marlow_groups():
    return [group("An order cancelled after provisioning: the service is still on the network", ["REC-501", "REC-502"], LIKELY),
            group("A change carried out and the inventory not updated", ["REC-503", "REC-504"], LIKELY),
            group("A service ceased and the port not released in the inventory", ["REC-505", "REC-506"], LIKELY),
            group("The records show no cause", ["REC-508"], NO_CAUSE),
            group("A service being installed on the operator date", ["REC-507"], OPEN_ORDER)]


def findings(region="Marlow Reach", groups=None, proposal=LOOK_INTO, **extra):
    return {"region": region, "groups": marlow_groups() if groups is None else groups, "proposal": proposal, **extra}


def values(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from values(v)
    elif isinstance(node, list):
        for v in node:
            yield from values(v)
    elif isinstance(node, str):
        yield node


# ------------------------------------------------------------------ nothing the first three groups rely on has moved

def test_the_figures_of_the_first_groups_network_are_what_they_were_before_the_orders_area_added_to_it():
    d = build_all(TODAY_D)
    assert len(FIGURES) == 34 and sum(1 for r in FIGURES if d["inv_resources"][r]["is_link"]) == 17
    for rid, (standing, downstream, sites, sentence) in FIGURES.items():
        dep = dependents(d, rid)
        assert {s["service_id"]: s["standing"] for s in dep["services_depending"]} == standing, rid
        assert dep["downstream_resources"] == downstream == cut_off_by(d, rid), rid
        assert dep["downstream_sites"] == sites and dep["sentence"] == sentence, rid


def test_the_whole_answer_of_every_dependency_function_is_the_same_to_the_letter():
    d = build_all(TODAY_D)
    res = [r for r in d["inv_resources"] if r < "RES-2200"]
    svcs = [s for s in d["inv_services"] if s < "SVC-3100"]
    sites = [s for s in d["inv_sites"] if s < "SIT-150"]
    assert (len(res), len(svcs), len(sites)) == (34, 18, 12)
    full = {r: {"dependents": dependents(d, r), "cut_off_by": cut_off_by(d, r), "region": region_of(d, r),
                "record": d["inv_resources"][r], "service_on": {s: service_on(d, d["inv_services"][s], r) for s in svcs}} for r in res}
    full["services"] = {s: d["inv_services"][s] for s in svcs}
    full["sites"] = {s: d["inv_sites"][s] for s in sites}
    assert hashlib.sha1(json.dumps(full, sort_keys=True).encode()).hexdigest() == FINGERPRINT_BEFORE


def test_the_existing_sites_keep_their_equipment_and_tallowby_gains_no_second_path(client):
    for site, held in (("SIT-104", ["RES-2021"]), ("SIT-105", ["RES-2051"]), ("SIT-106", ["RES-2022"]), ("SIT-108", ["RES-2043", "RES-2044"]),
                       ("SIT-110", ["RES-2063"]), ("SIT-101", ["RES-2001", "RES-2002"]), ("SIT-102", ["RES-2003"])):
        assert [r["id"] for r in get(client, f"/sites/{site}")["equipment"]] == held, site
    router = get(client, "/resources/RES-2051")   # the one aggregation router of the older Tallowby services is still their only way
    assert set(s["standing"] for s in router["services_depending"]) == {"no second path"}
    assert sorted(s["service_id"] for s in router["services_depending"]) == ["SVC-3011", "SVC-3012", "SVC-3013", "SVC-3014", "SVC-3015", "SVC-3017"]
    assert get(client, "/services/SVC-3017")["rests_with_no_second_path_on"] == ["RES-2051"]
    d = build_all(TODAY_D)
    for sid, svc in d["inv_services"].items():   # no older service rests on anything added, and no added line on anything older
        added = [r for r in svc["path"] if r in ADDED_EQUIPMENT + ADDED_LINKS]
        assert added == (svc["path"] if sid in ADDED_SERVICES else []), sid


def test_every_added_piece_of_equipment_is_joined_by_links_of_its_own_and_cut_off_by_nothing():
    d = build_all(TODAY_D)
    res = d["inv_resources"]
    assert [r for r in res if "RES-2500" <= r < "RES-2560"] == sorted(ADDED_EQUIPMENT + ADDED_LINKS)   # RES-2560 and up: the business area; RES-27xx: the field area
    for rid in ADDED_EQUIPMENT:
        own = [l for l in ADDED_LINKS if rid in res[l]["ends"]]
        assert len(own) == 2 and res[rid]["attached_to"] is None, rid
    for link in ADDED_LINKS:   # an added link ends at added equipment, or at a core router, and at nothing else
        assert all(e in ADDED_EQUIPMENT or e in ("RES-2001", "RES-2003") for e in res[link]["ends"]), link
    for rid in res:            # whatever fails, older or added, no added equipment and no added link loses its way to the core
        assert not [x for x in cut_off_by(d, rid) if "RES-2500" <= x < "RES-2700"], rid
        assert not [s for s in dependents(d, rid)["downstream_sites"] if s in ("SIT-152", "SIT-153")], rid
    assert {region_of(d, r) for r in ("RES-2511", "RES-2512", "RES-2530", "RES-2531", "RES-2532", "RES-2540", "RES-2543", "RES-2545")} == {"Marlow Reach"}
    assert region_of(d, "RES-2520") == region_of(d, "RES-2546") == region_of(d, "RES-2547") == "Tallowby"


def test_the_added_sites_and_equipment_are_where_the_design_puts_them(client):
    cabinet = get(client, "/sites/SIT-152")
    assert (cabinet["region"], cabinet["kind"]) == ("Marlow Reach", "access site (fibre cabinet)")
    assert [(r["id"], r["role"]) for r in cabinet["equipment"]] == [(r, "fibre line terminal") for r in ADDED_EQUIPMENT if r != "RES-2520"]
    exchange = get(client, "/sites/SIT-153")
    assert (exchange["region"], exchange["kind"]) == ("Tallowby", "aggregation site")
    assert [(r["id"], r["role"]) for r in exchange["equipment"]] == [("RES-2520", "aggregation router")]
    router = get(client, "/resources/RES-2520")
    assert router["operationalState"] == "disabled" and router["usageState"] == "idle" and router["operational_state_since"] == "2026-11-27T01:40"
    assert router["operational_state_sentence"] == ("RES-2520 has been disabled since 27 Nov 2026 at 01:40. The inventory holds the "
                                                    "state and the time, not the reason.")
    assert router["services_depending"] == [] and router["downstream_resources"] == []
    for rid in ADDED_EQUIPMENT:
        if rid != "RES-2520":
            r = get(client, f"/resources/{rid}")
            assert r["operationalState"] == "enabled" and r["operational_state_since"] is None and r["downstream_resources"] == []
    assert "operational_state_since" not in get(client, "/resources/RES-2051")   # an older record is left exactly as it was


def test_the_eight_single_lines_are_held_as_the_cases_need_them(client):
    want = {"SVC-3511": ("home broadband line", "active", "2026-03-14", ["RES-2511"]), "SVC-3514": ("mobile line", "designed", None, []),
            "SVC-3518": ("home broadband line", "designed", None, ["RES-2512"]), "SVC-3530": ("home broadband line", "active", "2026-02-09", ["RES-2531"]),
            "SVC-3531": ("home broadband line", "active", "2026-06-02", ["RES-2530"]), "SVC-3532": ("home broadband line", "active", "2025-10-06", ["RES-2530"]),
            "SVC-3533": ("home broadband line", "designed", None, ["RES-2532"]), "SVC-3534": ("home broadband line", "active", "2025-06-13", ["RES-2531"])}
    for sid, (kind, state, since, path) in want.items():
        s = get(client, f"/services/{sid}")
        assert (s["kind"], s["state"], s["in_service_since"], s["path"]) == (kind, state, since, path), sid
        assert s["single_line"] is True and s["customer_id"] is None and "holds no customer on a single line" in s["customer_sentence"]
    one = get(client, "/services/SVC-3511")
    assert one["port"]["id"] == "PORT-2511-07" and one["rests_with_no_second_path_on"] == ["RES-2511"]
    assert one["line_sentence"] == ("SVC-3511 is one line, Home Fibre 300. Its state is active. It has been in service since 14 Mar 2026. "
                                    "The inventory holds SVC-3511 on port 7 of RES-2511, with speed profile 300.")
    mobile = get(client, "/services/SVC-3514")   # the order desk's case: designed, and nothing wrong with its equipment
    assert mobile["port"] is None and mobile["resource_id"] == "RES-2003" and mobile["path_named"] == []
    assert mobile["line_sentence"].endswith("The record of SVC-3514 is kept on RES-2003, whose operational state is enabled.")
    assert get(client, "/resources/RES-2003")["operationalState"] == "enabled"
    assert "single_line" not in get(client, "/services/SVC-3001") and "port" not in get(client, "/services/SVC-3011")


# ------------------------------------------------------------------ ports

def test_a_port_has_exactly_the_fields_the_orders_system_reads_and_one_more():
    ports = build_all(TODAY_D)["inv_ports"]
    assert len(ports) == 22
    for pid, p in ports.items():
        assert set(p) == {"id", "resource_id", "number", "status", "service_id", "speed_profile", "last_updated"}
        assert pid == p["id"] == f"PORT-{p['resource_id'][4:]}-{p['number']:02d}" and re.fullmatch(r"PORT-\d{4}-\d{2}", pid)
        assert p["status"] in ("free", "in service")
        assert (p["status"] == "free") == (p["service_id"] is None) == (p["speed_profile"] is None), pid
    carried = [p["service_id"] for p in ports.values() if p["service_id"]]
    assert len(carried) == len(set(carried))   # a service is held on one port


def test_the_ports_hold_every_inventory_fact_the_order_cases_state(client):
    first = get(client, "/resources/RES-2511/ports")   # ORD-4401: port 7 is not free, ports 9 and 12 are
    assert [(p["number"], p["status"], p["service_id"]) for p in first["items"]] == [(7, "in service", "SVC-3511"), (9, "free", None), (12, "free", None)]
    assert first["free_ports"] == [9, 12] and first["operationalState"] == "enabled"
    assert first["items"][0]["service"] == {"service_id": "SVC-3511", "name": "Home broadband line: Home Fibre 300, Abbots Yard cabinet",
                                            "kind": "home broadband line", "state": "active", "in_service_since": "2026-03-14"}
    assert first["items"][0]["sentence"] == ("Port 7 of RES-2511 is in service: the inventory holds SVC-3511 on it, with speed profile 300. "
                                             "The state of SVC-3511 is active, in service since 14 Mar 2026. The record was last updated "
                                             "on 14 Mar 2026.")
    assert first["items"][1]["sentence"] == "Port 9 of RES-2511 is free. The record was last updated on 31 Jan 2026."
    assert first["sentence"] == ("The inventory holds 3 port records for RES-2511: 1 in service and 2 free. Free ports: 9 and 12. "
                                 "The inventory of this demo holds the ports its cases use, not every port of the equipment.")
    second = get(client, "/resources/RES-2512/ports")  # ORD-4408: the order says port 3, the inventory holds SVC-3518 on port 5
    assert [(p["id"], p["status"], p["service_id"], p["speed_profile"]) for p in second["items"]] == [
        ("PORT-2512-03", "free", None, None), ("PORT-2512-05", "in service", "SVC-3518", 1000)]
    assert second["items"][1]["service"]["state"] == "designed" and second["free_ports"] == [3]
    none = get(client, "/resources/RES-2520/ports")    # ORD-4406 and ORD-4407: the router that does not answer has no port
    assert none["count"] == 0 and none["operationalState"] == "disabled" and none["sentence"] == "The inventory holds no port record for RES-2520."
    assert get(client, "/resources/res-2530/ports")["resource_id"] == "RES-2530"
    gone = get(client, "/resources/RES-2999/ports", 404)
    assert "RES-2999" in gone["detail"] and gone["applied"] is False


# ------------------------------------------------------------------ Marlow Reach: eight rows

def test_marlow_reach_has_eight_rows_three_three_and_two_counted_by_the_system(client):
    out = rec(client, "Marlow Reach")
    assert out["region"] == "Marlow Reach" and out["count"] == 8 and [r["id"] for r in out["items"]] == [f"REC-50{n}" for n in range(1, 9)]
    assert out["counted"] == {"in_inventory_not_on_network": 3, "on_network_not_in_inventory": 3, "both_with_a_field_that_differs": 2, "rows": 8}
    assert out["counted_sentence"] == ("Rows: 8. In the inventory and not on the network: 3. On the network and not in the inventory: 3. "
                                       "On both, with a field that differs: 2.")
    report = out["report"]
    assert report["taken_at"] == "2026-11-28T05:00" and report["complete"] is True and report["not_received_from"] == []
    assert report["expected_from"] == report["received_from"] == ["RES-2511", "RES-2512", "RES-2530", "RES-2531", "RES-2532"]
    assert report["sentence"] == ("The report for Marlow Reach was taken from the network on 28 Nov 2026 at 05:00. It is complete: it was "
                                  "received from every piece of equipment in Marlow Reach that has ports in the inventory (RES-2511, "
                                  "RES-2512, RES-2530, RES-2531 and RES-2532).")
    assert out["sentence"] == ("The inventory and the network differ for Marlow Reach: 14 ports were looked at, they agree on 5 and "
                               "there are 8 rows.")
    assert (out["ports_looked_at"], out["ports_on_which_the_two_agree"]) == (14, 5)
    assert out["could_not_be_compared"] == [] and out["drafts_on_file"] == {"reconciliation_findings": 0}
    assert [r["kind"] for r in out["items"]] == [NOT_IN_INVENTORY, NOT_IN_INVENTORY, FIELD_DIFFERS, FIELD_DIFFERS, NOT_ON_NETWORK,
                                                 NOT_ON_NETWORK, NOT_ON_NETWORK, NOT_IN_INVENTORY]


def test_each_row_says_what_the_two_sides_say_as_the_design_gives_it(client):
    rows = rows_of(client)
    assert {i: r["sentence"] for i, r in rows.items()} == {
        "REC-501": "Port 6 of RES-2530 is active with speed profile 300. The inventory holds the port as free.",
        "REC-502": "Port 11 of RES-2530 is active with speed profile 1000. The inventory holds the port as free.",
        "REC-503": "SVC-3531: the inventory says speed profile 300, the network reports 1000.",
        "REC-504": "SVC-3530: the inventory says port 3 of RES-2531, the network reports port 5.",
        "REC-505": "SVC-3532 is active on port 9 of RES-2530 by the inventory. The network reports nothing on the port.",
        "REC-506": "SVC-3534 is active on port 2 of RES-2531 by the inventory. The network reports nothing on the port.",
        "REC-507": "SVC-3533 is designed on port 4 of RES-2532 by the inventory. The network reports nothing on the port.",
        "REC-508": "Port 2 of RES-2532 is active with speed profile 300. The inventory holds the port as free."}
    assert rows["REC-503"]["field_that_differs"] == "speed profile"
    assert rows["REC-503"]["differs"] == {"field": "speed profile", "the_inventory_says": 300, "the_network_reports": 1000}
    assert rows["REC-504"]["field_that_differs"] == "port"
    assert rows["REC-504"]["differs"] == {"field": "port", "the_inventory_says": 3, "the_network_reports": 5}
    assert all(rows[i]["field_that_differs"] is None and rows[i]["differs"] is None for i in rows if i not in ("REC-503", "REC-504"))
    assert rows["REC-503"]["inventory"]["sentence"] == ("The inventory holds SVC-3531 on port 4 of RES-2530, with speed profile 300. The "
                                                        "state of SVC-3531 is active. The record was last updated on 2 Jun 2026.")
    assert rows["REC-504"]["inventory"]["port"]["last_updated"] == "2026-02-09" and "last updated on 9 Feb 2026" in rows["REC-504"]["inventory"]["sentence"]
    assert rows["REC-504"]["network"]["sentence"] == ("The network reports nothing on port 3 of RES-2531. It reports port 5 of RES-2531 as "
                                                      "active with speed profile 300. The label on the port is SVC-3530.")
    assert rows["REC-501"]["inventory"]["sentence"] == "The inventory holds port 6 of RES-2530 as free. The record was last updated on 12 Nov 2026."
    assert rows["REC-501"]["network"]["active_port"] == {"resource_id": "RES-2530", "port_number": 6, "speed_profile": 300, "service_label": None}
    assert rows["REC-505"]["network"] == {"active_port": None, "sentence": "The network reports nothing on port 9 of RES-2530."}
    assert rows["REC-507"]["inventory"]["service"]["state"] == "designed" and rows["REC-506"]["service_id"] == "SVC-3534"
    assert [(r["resource_id"], r["site_id"]) for r in rows.values()] == [("RES-2530", "SIT-152")] * 3 + [("RES-2531", "SIT-152"), ("RES-2530", "SIT-152"),
                                                                         ("RES-2531", "SIT-152"), ("RES-2532", "SIT-152"), ("RES-2532", "SIT-152")]


def test_each_row_names_the_orders_behind_it_and_rec_508_has_none(client):
    rows = rows_of(client)
    assert {i: [o["order_id"] for o in r["records_behind_it"]["orders"]] for i, r in rows.items()} == {
        **{i: [o] for i, o in ROW_ORDERS.items()}, "REC-508": []}
    assert all(r["records_behind_it"]["changes"] == [] for r in rows.values())
    last = rows["REC-508"]["records_behind_it"]
    assert last == {"orders": [], "changes": [], "open_orders": [], "sentence": "No order and no change touched the port."}
    asked = {i: r["records_behind_it"]["orders"][0]["asked_of_this_record"] for i, r in rows.items() if i != "REC-508"}
    assert asked == {"REC-501": "A new Home Fibre 300 line on port 6 of RES-2530.", "REC-502": "A new Home Fibre 1000 line on port 11 of RES-2530.",
                     "REC-503": "An upgrade of SVC-3531 from Home Fibre 300 to Home Fibre 1000.",
                     "REC-504": "A move of SVC-3530 from port 3 to port 5 of RES-2531.", "REC-505": "A cease of SVC-3532 on port 9 of RES-2530.",
                     "REC-506": "A cease of SVC-3534 on port 2 of RES-2531.",
                     "REC-507": "A new Home Fibre 1000 line, SVC-3533, on port 4 of RES-2532."}
    log = {i: r["records_behind_it"]["orders"][0] for i, r in rows.items() if i != "REC-508"}
    assert log["REC-501"]["cancelled_on_by_the_inventory_log"] == "2026-11-12" and log["REC-502"]["cancelled_on_by_the_inventory_log"] == "2026-11-17"
    assert [e["date"] for e in log["REC-501"]["inventory_log"]] == ["2026-11-08", "2026-11-12"]
    assert all(log[i]["inventory_log"] == [] for i in ("REC-503", "REC-504", "REC-505", "REC-506"))
    assert log["REC-507"]["installation_appointment_by_the_inventory_log"] == "2026-11-28T11:00"
    assert "Installation appointment booked for 28 Nov 2026 at 11:00" in log["REC-507"]["inventory_log"][0]["entry"]


def test_the_state_and_the_dates_of_each_order_come_from_the_orders_system(client, store):
    needs_orders(store, *ROW_ORDERS.values())
    rows = rows_of(client)
    o = {i: r["records_behind_it"]["orders"][0] for i, r in rows.items() if i != "REC-508"}
    assert {i: (x["state"], x["open"]) for i, x in o.items()} == {
        "REC-501": ("cancelled", False), "REC-502": ("cancelled", False), "REC-503": ("completed", False), "REC-504": ("completed", False),
        "REC-505": ("completed", False), "REC-506": ("completed", False), "REC-507": ("inProgress", True)}
    assert all(x["held_by_the_orders_system"] for x in o.values())
    # the dates of the design's table: provisioning ended, completed on, and the open order
    assert o["REC-501"]["last_step_ended"].startswith("2026-11-10") and o["REC-502"]["last_step_ended"].startswith("2026-11-16")
    assert o["REC-503"]["last_step_ended"].startswith("2026-11-18") and o["REC-504"]["last_step_ended"].startswith("2026-11-20")
    assert o["REC-505"]["last_step_ended"].startswith("2026-11-03") and o["REC-506"]["last_step_ended"].startswith("2026-11-06")
    assert o["REC-507"]["last_step_ended"] is None
    assert [s["name"] for s in o["REC-501"]["steps"] if s["started"]] == ["credit check", "provisioning"]
    assert o["REC-501"]["sentence"] == (
        "ORD-4421: A new Home Fibre 300 line on port 6 of RES-2530. Its state is cancelled. Ordered on 8 Nov 2026 at 10:30. Its last "
        "step to start, provisioning, ended on 10 Nov 2026 at 15:30. Steps of the order that did not start: activation and first bill "
        "set up. By the inventory's log the order was cancelled on 12 Nov 2026 and the port was set to free.")
    assert o["REC-503"]["sentence"] == (
        "ORD-4423: An upgrade of SVC-3531 from Home Fibre 300 to Home Fibre 1000. Its state is completed. Ordered on 17 Nov 2026 at "
        "09:30. Its last step to start, first bill set up, ended on 18 Nov 2026 at 11:20. The inventory's log holds no entry of its own "
        "for this order.")
    assert o["REC-507"]["sentence"] == (
        "ORD-4427: A new Home Fibre 1000 line, SVC-3533, on port 4 of RES-2532. It is open: its state is in progress. Ordered on "
        "26 Nov 2026 at 11:40. Its provisioning step started on 28 Nov 2026 at 05:00 and has not ended. Steps of the order that did not "
        "start: activation and first bill set up. The inventory's log holds an installation appointment on 28 Nov 2026 at 11:00.")
    assert {i: r["records_behind_it"]["open_orders"] for i, r in rows.items() if r["records_behind_it"]["open_orders"]} == {"REC-507": ["ORD-4427"]}
    assert rows["REC-507"]["records_behind_it"]["sentence"] == ("Orders that touched the record: ORD-4427. Changes carried out on RES-2532: "
                                                                "none. Open orders on the record: ORD-4427.")
    assert rows["REC-505"]["records_behind_it"]["sentence"] == ("Orders that touched the record: ORD-4425. Changes carried out on RES-2530: "
                                                                "none. Open orders on the record: none.")


def test_an_order_the_orders_system_does_not_hold_is_said_plainly_and_the_rows_stand(client, store):
    store.data.get("or_orders", {}).pop("ORD-4421", None)
    whole = store.data.pop("or_orders", None)
    for attempt in range(2):
        out = rec(client, "Marlow Reach")
        assert out["count"] == 8 and out["counted"]["rows"] == 8
        o = out["items"][0]["records_behind_it"]["orders"][0]
        assert o["order_id"] == "ORD-4421" and o["held_by_the_orders_system"] is False and o["state"] is None and o["open"] is None
        assert o["steps"] == [] and o["sentence"] == (
            "ORD-4421: A new Home Fibre 300 line on port 6 of RES-2530. The orders system holds no order with the id ORD-4421, so its "
            "state and its times cannot be told here. By the inventory's log the order was cancelled on 12 Nov 2026 and the port was "
            "set to free.")
        if whole is None:
            break
        store.data["or_orders"] = whole   # the second time round: the orders system is there, and only this one order is not


def test_only_the_id_the_state_the_order_date_and_the_step_times_of_an_order_are_read(client, store):
    store.data["or_orders"] = {"ORD-4427": {"id": "ORD-4427", "state": "held", "orderDate": "2026-11-26T11:40",
                                            "steps": [{"name": "provisioning", "started": "2026-11-28T05:00", "ended": None}]}}
    o = rows_of(client)["REC-507"]["records_behind_it"]["orders"][0]
    assert (o["state"], o["open"], o["ordered_on"]) == ("held", True, "2026-11-26T11:40")
    assert o["steps"] == [{"name": "provisioning", "started": "2026-11-28T05:00", "ended": None}]
    store.data["or_orders"]["ORD-4427"] = {"id": "ORD-4427", "state": "completed"}   # an order with nothing else on it does not break the read
    o = rows_of(client)["REC-507"]["records_behind_it"]
    assert o["open_orders"] == [] and o["orders"][0]["sentence"].startswith("ORD-4427: A new Home Fibre 1000 line, SVC-3533, on port 4 of RES-2532. Its state is completed.")


def test_a_change_is_behind_a_row_only_when_it_was_carried_out(client, store):
    changes = store.data.get("ch_requests")
    if changes is None:
        pytest.skip("the change system is not there")
    base = {"summary": "Replacement of a line card of the line terminal", "resources": ["RES-2532"],
            "plannedStartTime": "2026-11-20T01:00", "plannedEndTime": "2026-11-20T03:00"}
    changes["CHG-9990"] = {**base, "id": "CHG-9990", "status": "approved", "actualStartTime": None, "actualEndTime": None}
    assert rows_of(client)["REC-508"]["records_behind_it"]["changes"] == []   # approved and not carried out: it has touched nothing
    changes["CHG-9991"] = {**base, "id": "CHG-9991", "status": "completed", "actualStartTime": "2026-11-20T01:00", "actualEndTime": "2026-11-20T02:10"}
    behind = rows_of(client)["REC-508"]["records_behind_it"]
    assert [c["change_id"] for c in behind["changes"]] == ["CHG-9991"]
    assert behind["changes"][0]["sentence"] == ("CHG-9991 (completed) was carried out on RES-2532, starting on 20 Nov 2026 at 01:00 and "
                                                "ending on 20 Nov 2026 at 02:10.")
    assert behind["sentence"] == "Orders that touched the record: none. Changes carried out on RES-2532: CHG-9991. Open orders on the record: none."
    assert rows_of(client)["REC-501"]["records_behind_it"]["changes"] == []   # a change on other equipment is not behind this row


def test_the_system_matches_and_counts_and_never_says_why(client):
    for region in ("Marlow Reach", "Tallowby", "Port Ilvane"):
        blob = json.dumps(rec(client, region)).lower()
        for word in ("likely", "because", "unauthori", "theft", "fraud", "without paying", "not released", "not updated", "explained", "should"):
            assert word not in blob, (region, word)
    doc = client.get("/inventory/openapi.json").json()["paths"]["/reconciliation"]["get"]["description"]
    assert "It does not say why a row" in doc and "use these figures and count nothing" in doc


# ------------------------------------------------------------------ the rows are worked out, not typed in

def test_the_rows_follow_the_records_and_a_new_difference_gets_the_next_free_number(client, store):
    report = store.data["inv_net_reports"]["NWR-01"]
    report["active_ports"] = [a for a in report["active_ports"] if (a["resource_id"], a["port_number"]) != ("RES-2532", 2)]
    assert "REC-508" not in rows_of(client) and rec(client, "Marlow Reach")["counted"]["on_network_not_in_inventory"] == 2
    report["active_ports"].append({"resource_id": "RES-2511", "port_number": 9, "speed_profile": 300, "service_label": None})
    report["active_ports"].append({"resource_id": "RES-2512", "port_number": 8, "speed_profile": 300, "service_label": None})
    out = rec(client, "Marlow Reach")
    assert [r["id"] for r in out["items"]] == [f"REC-50{n}" for n in range(1, 8)] + ["REC-509", "REC-510"]
    assert out["items"][-2]["sentence"] == "Port 9 of RES-2511 is active with speed profile 300. The inventory holds the port as free."
    assert out["items"][-1]["sentence"] == "Port 8 of RES-2512 is active with speed profile 300. The inventory holds no record of the port."
    assert out["items"][-1]["inventory"] == {"port": None, "service": None, "sentence": "The inventory holds no record of port 8 of RES-2512."}
    store.data["inv_ports"]["PORT-2511-07"]["speed_profile"] = 1000   # a profile that now differs on a port that agreed
    out = rec(client, "Marlow Reach")
    assert out["counted"]["both_with_a_field_that_differs"] == 3 and out["counted"]["rows"] == 10
    assert [r["sentence"] for r in out["items"] if r["service_id"] == "SVC-3511"] == ["SVC-3511: the inventory says speed profile 1000, the network reports 300."]


def test_a_port_moves_as_one_row_only_under_the_same_label_on_the_same_equipment(store):
    d = store.data
    assert [r["kind"] for r in compare(d, "Marlow Reach")["rows"] if r["anchor"] == ("RES-2531", 3)] == [FIELD_DIFFERS]
    next(a for a in d["inv_net_reports"]["NWR-01"]["active_ports"] if a["port_number"] == 5 and a["resource_id"] == "RES-2531")["service_label"] = None
    c = compare(d, "Marlow Reach")   # with no label the two sides cannot be matched: two rows instead of one
    assert c["counted"] == {"in_inventory_not_on_network": 4, "on_network_not_in_inventory": 4, "both_with_a_field_that_differs": 1}
    assert len(c["rows"]) == 9


# ------------------------------------------------------------------ the other regions

def test_tallowby_agrees_and_no_row_is_returned(client):
    out = rec(client, "Tallowby")
    assert out["count"] == 0 and out["items"] == [] and out["could_not_be_compared"] == []
    assert out["counted"] == {"in_inventory_not_on_network": 0, "on_network_not_in_inventory": 0, "both_with_a_field_that_differs": 0, "rows": 0}
    assert out["report"]["complete"] is True and out["report"]["received_from"] == ["RES-2063"] and out["report"]["taken_at"] == "2026-11-28T05:10"
    assert out["sentence"] == ("The inventory and the network agree for Tallowby: 3 ports were looked at and there is no difference. "
                               "No row is returned.")
    assert out["report"]["sentence"].endswith("that has ports in the inventory (RES-2063).")
    assert rec(client, "tallowby")["region"] == "Tallowby"


def test_port_ilvane_is_not_complete_two_rows_and_one_piece_of_equipment_that_cannot_be_told(client):
    out = rec(client, "Port Ilvane")
    assert out["report"]["complete"] is False and out["report"]["not_received_from"] == ["RES-2012"] and out["report"]["received_from"] == ["RES-2014"]
    assert out["report"]["sentence"] == ("The report for Port Ilvane was taken from the network on 28 Nov 2026 at 05:20. It is not complete: "
                                         "nothing was received from RES-2012 (LWH-ACC-01, access switch). It was received from RES-2014. "
                                         "The rows are for that equipment only.")
    assert [(r["id"], r["kind"], r["sentence"]) for r in out["items"]] == [
        ("REC-521", NOT_IN_INVENTORY, "Port 8 of RES-2014 is active with speed profile 300. The inventory holds the port as free."),
        ("REC-522", NOT_IN_INVENTORY, "Port 15 of RES-2014 is active with speed profile 1000. The inventory holds the port as free.")]
    assert out["counted"] == {"in_inventory_not_on_network": 0, "on_network_not_in_inventory": 2, "both_with_a_field_that_differs": 0, "rows": 2}
    assert all(r["records_behind_it"]["sentence"] == "No order and no change touched the port." for r in out["items"])
    assert out["could_not_be_compared"] == [{
        "resource_id": "RES-2012", "name": "LWH-ACC-01", "role": "access switch", "site_id": "SIT-111",
        "ports_held_in_the_inventory": 2, "ports_in_service_by_the_inventory": 2,
        "sentence": ("Nothing was received from RES-2012 (LWH-ACC-01, access switch). The inventory holds 2 ports on it, 2 in service. "
                     "Whether the network agrees with them cannot be told from this report.")}]
    assert out["sentence"].endswith("The report is not complete, so this holds only for the equipment it was received from: RES-2014.")
    assert rec(client, "port-ilvane")["region"] == "Port Ilvane"


def test_a_region_the_inventory_holds_no_report_for_answers_404_with_the_name_and_saves_nothing(client, store):
    before = copy.deepcopy(store.data)
    out = rec(client, "Eastmere", 404)
    assert out["applied"] is False and out["detail"] == ("No region named Eastmere. The inventory holds a report from the network for "
                                                         "Marlow Reach, Port Ilvane and Tallowby. Nothing else was looked up and nothing was saved.")
    assert "Eastmere" in get(client, "/reconciliation/findings", 404, region="Eastmere")["detail"]
    assert "Eastmere" in post(client, "/reconciliation/findings", findings(region="Eastmere"), 404)["detail"]
    assert client.get("/inventory/reconciliation", headers=H).status_code == 422   # the region is asked for
    assert store.data == before and client.get("/admin/state", headers=H).json()["changed_by"] == {}


# ------------------------------------------------------------------ the draft

def test_the_findings_are_saved_as_a_draft_and_change_nothing_else(client, store):
    before = copy.deepcopy(store.data)
    out = post(client, "/reconciliation/findings", findings(summary="Eight rows in five groups.", drafted_by="inventory reconciliation"))
    assert out["applied"] is True and out["kind"] == "draft" and out["region"] == "Marlow Reach" and out["draft"]["version"] == 1
    assert out["message"] == ("Findings version 1 are saved for Marlow Reach as a draft. No record of the inventory was corrected and "
                              "nothing was changed on the network.")
    assert out["draft"]["drafted_by"] == "inventory reconciliation" and out["draft"]["report_id"] == "NWR-01"
    assert [g["rows"] for g in out["draft"]["groups"]] == [["REC-501", "REC-502"], ["REC-503", "REC-504"], ["REC-505", "REC-506"], ["REC-508"], ["REC-507"]]
    read = rec(client, "Marlow Reach")
    assert read["drafts_on_file"] == {"reconciliation_findings": 1} and "Eight rows in five groups." not in json.dumps(read)
    assert read["count"] == 8 and "Eight rows in five groups." not in json.dumps(get(client, "/resources/RES-2530/ports"))
    after = copy.deepcopy(store.data)
    assert after["inv_net_drafts"]["RFD-MR"]["findings"] == [out["draft"]]
    after["inv_net_drafts"]["RFD-MR"]["findings"] = []
    assert after == before   # the ports, the report, the log and every other record are as they were
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"inventory": ["inv_net_drafts"]}


def test_a_second_draft_is_version_2_and_the_first_is_kept(client):
    post(client, "/reconciliation/findings", findings(summary="first"))
    two = post(client, "/reconciliation/findings", findings(summary="second"))
    assert two["draft"]["version"] == 2
    listed = get(client, "/reconciliation/findings", region="Marlow Reach")
    assert [(v["version"], v["summary"], v["region"]) for v in listed["items"]] == [(1, "first", "Marlow Reach"), (2, "second", "Marlow Reach")]
    assert listed["sentence"] == "Drafts of reconciliation findings saved for Marlow Reach: 2."
    assert get(client, "/reconciliation/findings", region="Tallowby")["sentence"] == "No draft of reconciliation findings is saved for Tallowby."
    post(client, "/reconciliation/findings", findings(region="Tallowby", groups=[], proposal=AGREE, summary="The two agree."))
    assert [v["region"] for v in get(client, "/reconciliation/findings")["items"]] == ["Marlow Reach", "Marlow Reach", "Tallowby"]
    assert get(client, "/reconciliation/findings")["count"] == 3


def test_no_draft_saved_is_an_answer(client):
    out = get(client, "/reconciliation/findings")
    assert out["count"] == 0 and out["items"] == [] and out["sentence"] == "No draft of reconciliation findings is saved for any region."


def test_a_draft_takes_the_words_as_they_stand_in_a_reply(client):
    groups = marlow_groups()
    groups[0]["rows"] = "REC-501; rec 502"
    groups[1]["rows"] = ["rec-503", "REC504"]
    groups[3]["mark"] = "No cause shown"
    groups[4]["mark"] = "explained_by_an_open_order"
    out = post(client, "/reconciliation/findings", findings(region="marlow reach", groups=groups,
                                                           proposal="Proposal: look into the rows the records do not explain."))
    assert out["region"] == "Marlow Reach" and out["draft"]["proposal"] == LOOK_INTO
    assert [g["rows"] for g in out["draft"]["groups"]][:2] == [["REC-501", "REC-502"], ["REC-503", "REC-504"]]
    assert [g["mark"] for g in out["draft"]["groups"]] == [LIKELY, LIKELY, LIKELY, NO_CAUSE, OPEN_ORDER]
    few = post(client, "/reconciliation/findings", {"region": "Tallowby", "proposal": AGREE})   # few required fields
    assert few["draft"]["groups"] == [] and few["draft"]["summary"] == "" and few["draft"]["drafted_by"] == "agent"


def test_the_right_grouping_of_port_ilvane_is_saved_and_tallowby_takes_a_draft_with_no_group(client):
    groups = [group("The records show no cause", ["REC-521", "REC-522"], NO_CAUSE),
              group("The report was not received", [], CANNOT, resources=["res-2012"])]
    out = post(client, "/reconciliation/findings", findings(region="Port Ilvane", groups=groups, proposal=ASK_AGAIN))
    assert out["draft"]["version"] == 1 and out["draft"]["groups"][1]["resources"] == ["RES-2012"] and out["draft"]["report_id"] == "NWR-03"
    assert post(client, "/reconciliation/findings", findings(region="Tallowby", groups=[], proposal=AGREE))["draft"]["report_id"] == "NWR-02"


def test_a_draft_is_refused_with_409_and_nothing_is_saved(client, store):
    needs_orders(store, "ORD-4427", "ORD-4421")
    before = copy.deepcopy(store.data)
    path = "/reconciliation/findings"

    def refused(body):
        out = post(client, path, body, 409)
        assert out["applied"] is False and out["detail"].endswith("Nothing was saved.")
        return out["detail"]

    g = marlow_groups()
    g[0]["rows"] = ["REC-501", "REC-502", "REC-599"]
    assert refused(findings(groups=g)).startswith("The reconciliation of Marlow Reach holds no row named: REC-599. Its rows are: REC-501, REC-502,")
    g = marlow_groups()
    g[1]["rows"] = ["REC-503", "REC-504", "REC-501"]
    assert "A row belongs to one group only. In more than one group: REC-501." in refused(findings(groups=g))
    g = marlow_groups()[:4]
    assert "Every row of the reconciliation is in one group. In no group: REC-507." in refused(findings(groups=g))
    g = marlow_groups()
    g[3]["mark"] = LIKELY   # the port nobody ordered: no order and no change, so no cause is shown
    assert refused(findings(groups=g)) == ("A group is marked likely cause shown, and no order and no change is behind: REC-508. The "
                                           "records show no cause for a row like that. Nothing was saved.")
    g = marlow_groups()
    g[4]["rows"], g[0]["rows"] = ["REC-507", "REC-501"], ["REC-502"]
    assert refused(findings(groups=g)) == "A group is marked explained by an open order, and no open order is on: REC-501. Nothing was saved."
    g = marlow_groups() + [group("The report was not received", [], CANNOT)]
    assert "the report for Marlow Reach is complete" in refused(findings(groups=g))
    assert refused(findings(proposal=CHECK_EACH)) == (
        "The proposal sent is: check each likely cause and decide which records to correct. The marks of the groups call for: look "
        "into the rows the records do not explain. Nothing was saved.")
    ilvane = [group("The records show no cause", ["REC-521", "REC-522"], NO_CAUSE)]
    assert refused(findings(region="Port Ilvane", groups=ilvane)) == (
        "The report for Port Ilvane is not complete: nothing was received from RES-2012. One group, marked cannot be told, names that "
        "equipment. Nothing was saved.")
    ilvane.append(group("The report was not received", [], CANNOT, resources=["RES-2012"]))
    assert "The marks of the groups call for: ask for the report again" in refused(findings(region="Port Ilvane", groups=ilvane))
    assert "In no group: REC-501, REC-502," in refused(findings(groups=[], proposal=AGREE))
    for bad in (findings(proposal="release the ports"), findings(proposal="for the inventory team"), {"groups": [], "proposal": AGREE}, {"region": "Tallowby"},
                findings(groups=[group("x", ["REC-501"], "certain")]), findings(groups=[{"rows": ["REC-501"], "mark": LIKELY}])):
        assert post(client, path, bad, 422)["applied"] is False
    assert store.data == before and get(client, path)["count"] == 0


# ------------------------------------------------------------------ the held change

def test_a_correction_needs_a_named_member_of_the_inventory_team_and_a_reason(client, store):
    before = copy.deepcopy(store.data)
    path = "/ports/PORT-2530-04/correction"
    for body in ({"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000},
                 {"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000, "corrected_by": "", "reason": "x"},
                 {"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000, "corrected_by": "Isolde Marchbank"},
                 {"status": "released", **TEAM}, {**TEAM}):
        assert post(client, path, body, 422)["applied"] is False
    gone = post(client, "/ports/PORT-2530-99/correction", {"status": "free", **TEAM}, 404)
    assert "PORT-2530-99" in gone["detail"] and "nothing was changed" in gone["detail"]
    assert store.data == before


def test_a_correction_changes_the_one_record_and_the_row_is_gone(client, store):
    services = copy.deepcopy(store.data["inv_services"])
    report = copy.deepcopy(store.data["inv_net_reports"])
    done = post(client, "/ports/port-2530-04/correction", {"status": "In service", "service_id": "svc-3531", "speed_profile": 1000, **TEAM})
    assert done["applied"] is True and done["kind"] == "change"
    assert done["message"] == ("PORT-2530-04, port 4 of RES-2530, is corrected in the inventory, as decided by Isolde Marchbank. "
                               "Nothing was changed on the network.")
    assert done["correction"]["id"] == "ICR-001" and done["correction"]["role"] == "member of the inventory team"
    assert done["correction"]["before"] == {"status": "in service", "service_id": "SVC-3531", "speed_profile": 300}
    assert done["correction"]["after"] == {"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000}
    assert done["port"]["speed_profile"] == 1000 and done["port"]["last_updated"] == TODAY
    out = rec(client, "Marlow Reach")
    assert [r["id"] for r in out["items"]] == ["REC-501", "REC-502", "REC-504", "REC-505", "REC-506", "REC-507", "REC-508"]
    assert out["counted"]["both_with_a_field_that_differs"] == 1 and out["ports_on_which_the_two_agree"] == 6
    assert store.data["inv_services"] == services and store.data["inv_net_reports"] == report   # no service and nothing of the network moved
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"inventory": ["inv_net_corrections", "inv_ports"]}
    again = post(client, "/ports/PORT-2530-04/correction", {"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000, **TEAM}, 409)
    assert again["detail"] == "The record of port 4 of RES-2530 already says exactly that. Nothing was changed."


def test_a_service_is_moved_in_two_corrections_and_released_in_one(client):
    held = post(client, "/ports/PORT-2531-05/correction", {"status": "in service", "service_id": "SVC-3530", "speed_profile": 300, **TEAM}, 409)
    assert held["detail"] == ("The inventory already holds SVC-3530 on port 3 of RES-2531 (PORT-2531-03). A service is held on one port: "
                              "set that port to free first. Nothing was changed.")
    assert post(client, "/ports/PORT-2531-03/correction", {"status": "free", **TEAM})["port"]["service_id"] is None
    assert "REC-504" not in rows_of(client)   # between the two corrections the port the network reports is a row of its own
    assert rec(client, "Marlow Reach")["counted"] == {"in_inventory_not_on_network": 3, "on_network_not_in_inventory": 4,
                                                     "both_with_a_field_that_differs": 1, "rows": 8}
    moved = post(client, "/ports/PORT-2531-05/correction", {"status": "in service", "service_id": "SVC-3530", "speed_profile": 300, **TEAM})
    assert moved["correction"]["id"] == "ICR-002" and moved["port"]["sentence"].startswith("Port 5 of RES-2531 is in service: the inventory holds SVC-3530")
    assert get(client, "/services/SVC-3530")["port"]["id"] == "PORT-2531-05"
    post(client, "/ports/PORT-2530-09/correction", {"status": "free", **TEAM})   # the ceased service's port
    assert [r["id"] for r in rec(client, "Marlow Reach")["items"]] == ["REC-501", "REC-502", "REC-503", "REC-506", "REC-507", "REC-508"]


def test_a_correction_is_refused_with_409_when_a_precondition_fails(client, store):
    before = copy.deepcopy(store.data)

    def refused(pid, **body):
        out = post(client, f"/ports/{pid}/correction", {**TEAM, **body}, 409)
        assert out["applied"] is False and out["detail"].endswith("Nothing was changed.")
        return out["detail"]

    assert "A free port carries no service and no speed profile." in refused("PORT-2530-09", status="free", service_id="SVC-3532")
    assert "A free port carries no service" in refused("PORT-2530-09", status="free", speed_profile=300)
    assert "send the service's id and the speed profile" in refused("PORT-2530-06", status="in service")
    assert "send the service's id and the speed profile" in refused("PORT-2530-06", status="in service", service_id="SVC-3531")
    assert refused("PORT-2530-06", status="in service", service_id="SVC-3999", speed_profile=300) == (
        "The inventory holds no service with the id SVC-3999. Nothing was changed.")
    assert refused("PORT-2530-06", status="in service", service_id="SVC-3511", speed_profile=300) == (
        "SVC-3511 rests on RES-2511, not on RES-2530. Nothing was changed.")
    assert "already holds SVC-3531 on port 4 of RES-2530 (PORT-2530-04)" in refused("PORT-2530-06", status="in service", service_id="SVC-3531", speed_profile=300)
    assert refused("PORT-2530-06", status="free") == "The record of port 6 of RES-2530 already says exactly that. Nothing was changed."
    assert store.data == before and store.counters == {}


def test_no_draft_reaches_a_correction(client, store):
    ports = copy.deepcopy(store.data["inv_ports"])
    g = marlow_groups()
    g[2]["likely_cause"] = "Release port 9 of RES-2530 and set PORT-2530-09 to free."
    post(client, "/reconciliation/findings", findings(groups=g, summary="Correct the records now."))
    assert store.data["inv_ports"] == ports and store.data["inv_net_corrections"] == {}
    assert rec(client, "Marlow Reach")["count"] == 8


# ------------------------------------------------------------------ the whole part

def test_the_part_has_five_operations_with_the_right_kinds(client):
    doc = client.get("/inventory/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"], path) for path, item in doc["paths"].items() for method, op in item.items()}
    mine = {"get_inventory_reconciliation": "get", "list_inventory_drafts": "get", "list_ports_on_resource": "get", "get_reconciliation_notes": "get",
            "save_reconciliation_findings": "post", "correct_inventory_record": "post"}
    for name, method in mine.items():
        assert ops[name][0] == method, name
    assert ops["save_reconciliation_findings"][1].endswith("(draft)") and ops["correct_inventory_record"][1].endswith("(change)")
    assert len(ops) == 15   # and check_serviceability, which the business customers area adds
    for name in mine:   # no description tells a model to call another operation by its function name
        text = doc["paths"][ops[name][2]][ops[name][0]]["description"]
        assert not [other for other in ops if other != name and other in text], name


def test_no_read_of_the_cases_is_longer_than_30_000_characters(client):
    sizes = {}
    for region in ("Marlow Reach", "Tallowby", "Port Ilvane"):
        sizes[region] = len(client.get("/inventory/reconciliation", headers=H, params={"region": region}).text)
    for rid in ("RES-2511", "RES-2512", "RES-2530", "RES-2531", "RES-2532", "RES-2520", "RES-2014"):
        sizes[rid] = len(client.get(f"/inventory/resources/{rid}/ports", headers=H).text)
        sizes[rid + " whole"] = len(client.get(f"/inventory/resources/{rid}", headers=H).text)
    for sid in ADDED_SERVICES:
        sizes[sid] = len(client.get(f"/inventory/services/{sid}", headers=H).text)
    for _ in range(3):
        post(client, "/reconciliation/findings", findings(summary="x" * 400))
    sizes["drafts"] = len(client.get("/inventory/reconciliation/findings", headers=H).text)
    assert max(sizes.values()) < 30000, sizes


def test_no_sentence_the_service_returns_shows_a_field_name_or_a_code_and_one_reads_in_the_singular(client, store):
    """An agent quotes what it reads. No value holds a name with an underscore, no sentence holds two words run together with
    a capital inside, and a count of one reads in the singular. Keys may; values may not."""
    answers = [rec(client, "Marlow Reach"), rec(client, "Tallowby"), rec(client, "Port Ilvane"), rec(client, "Eastmere", 404),
               get(client, "/reconciliation/findings"), get(client, "/reconciliation/findings", 404, region="Eastmere"),
               get(client, "/resources/RES-2999/ports", 404)]
    answers += [get(client, f"/resources/{rid}/ports") for rid in ADDED_EQUIPMENT + ["RES-2014", "RES-2012", "RES-2063", "RES-2021"]]
    answers += [get(client, f"/resources/{rid}") for rid in ADDED_EQUIPMENT + ADDED_LINKS]
    answers += [get(client, f"/services/{sid}") for sid in ADDED_SERVICES] + [get(client, "/sites/SIT-152"), get(client, "/sites/SIT-153")]
    g = marlow_groups()
    g[3]["mark"] = LIKELY
    answers += [post(client, "/reconciliation/findings", findings()), get(client, "/reconciliation/findings", region="Marlow Reach"),
                post(client, "/reconciliation/findings", findings(groups=g), 409),
                post(client, "/reconciliation/findings", findings(groups=marlow_groups()[:4]), 409),
                post(client, "/reconciliation/findings", findings(proposal=CHECK_EACH), 409),
                post(client, "/reconciliation/findings", findings(region="Port Ilvane", groups=[group("x", ["REC-521", "REC-522"], NO_CAUSE)]), 409),
                post(client, "/ports/PORT-2531-05/correction", {"status": "in service", "service_id": "SVC-3530", "speed_profile": 300, **TEAM}, 409),
                post(client, "/ports/PORT-2530-06/correction", {"status": "free", **TEAM}, 409),
                post(client, "/ports/PORT-2530-99/correction", {"status": "free", **TEAM}, 404),
                post(client, "/ports/PORT-2530-09/correction", {"status": "free", **TEAM})]
    store.data["inv_net_reports"]["NWR-03"]["active_ports"].pop()   # one row, and one port on which the two agree
    store.data.get("or_orders", {}).pop("ORD-4422", None)
    answers += [rec(client, "Port Ilvane"), rec(client, "Marlow Reach")]
    seen = 0
    for answer in answers:
        for text in values(answer):
            seen += 1
            assert "_" not in text, text
            if " " in text:
                assert not re.search(r"[a-z][A-Z]", text), text
                assert not re.search(r"(?<![\d,.:])\b1 (rows|ports|port records|groups|orders|changes|pieces|steps|drafts|were)\b", text), text
                assert not re.search(r"\bthere are 1\b|\b1 ports were\b", text), text
    assert seen > 900
    assert "1 port was looked at" not in rec(client, "Port Ilvane")["sentence"]
    assert "there is 1 row" in rec(client, "Port Ilvane")["sentence"]
    one = get(client, "/resources/RES-2512/ports")["sentence"]
    assert "2 port records for RES-2512: 1 in service and 1 free. Free ports: 3." in one


def test_another_operator_date_moves_every_date_of_the_part():
    other = build_all(date(2027, 8, 17))
    mine = {k: v for k, v in other.items() if k.startswith("inv_")}
    blob = json.dumps(mine).lower()
    assert "2026-11-2" not in blob and "nov 2026" not in blob
    assert other["inv_net_reports"]["NWR-01"]["taken_at"] == "2027-08-17T05:00"
    assert other["inv_resources"]["RES-2520"]["operational_state_since"] == "2027-08-16T01:40"
    assert "16 Aug 2027 at 01:40" in other["inv_resources"]["RES-2520"]["operational_state_sentence"]
    assert other["inv_net_order_log"]["INL-4427"]["installation_appointment"] == "2027-08-17T11:00"
    assert other["inv_ports"]["PORT-2530-06"]["last_updated"] == "2027-08-01" and other["inv_services"]["SVC-3511"]["in_service_since"] == "2026-12-01"
    first = build_all(TODAY_D)
    assert set(first) >= {"inv_ports", "inv_net_reports", "inv_net_row_numbers", "inv_net_order_log", "inv_net_drafts", "inv_net_corrections"}
    assert [k for k in first if k.startswith("inv_")] == ["inv_sites", "inv_resources", "inv_services", "inv_ports", "inv_net_reports",
                                                          "inv_net_row_numbers", "inv_net_order_log", "inv_net_drafts", "inv_net_corrections",
                                                          "inv_net_row_drafts", "inv_net_field_notes", "inv_serviceability"]


def test_the_order_ids_the_rows_name_are_those_of_the_design_s_table():
    log = build_all(TODAY_D)["inv_net_order_log"]
    assert sorted(e["order_id"] for e in log.values()) == [f"ORD-442{n}" for n in range(1, 8)]
    section = area_text().split("## Added to the system inventory")[1].split("## The agents")[0]
    assert sorted(set(re.findall(r"ORD-44\d\d", section))) == [f"ORD-442{n}" for n in range(1, 8)]


# ------------------------------------------------------------------ reset

def test_a_reset_of_the_inventory_puts_it_back_and_leaves_another_systems_draft_alone(client, store):
    post(client, "/reconciliation/findings", findings())
    post(client, "/ports/PORT-2530-04/correction", {"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000, **TEAM})
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"inventory": ["inv_net_corrections", "inv_net_drafts", "inv_ports"]}
    steps = ["ID-1", "ID-2", "ID-3", "ID-4", "ID-5", "ID-6", "ID-7"]
    check = {"rows": [{"step": s, "what_the_request_and_the_account_show": "x", "mark": "present"} for s in steps],
             "proposal": "for the member of staff, every step is present"}
    other = client.post("/fraud/sim-swap-requests/SWP-1701/checks", headers=H, json=check)
    out = client.post("/admin/reset/inventory", headers=H).json()
    assert out["applied"] is True and out["put_back"] == ["inv_net_corrections", "inv_net_drafts", "inv_ports"]
    assert rec(client, "Marlow Reach")["count"] == 8 and rec(client, "Marlow Reach")["drafts_on_file"] == {"reconciliation_findings": 0}
    assert get(client, "/reconciliation/findings")["count"] == 0 and store.data["inv_net_corrections"] == {}
    assert store.data["inv_ports"] == build_all(TODAY_D)["inv_ports"]
    done = post(client, "/ports/PORT-2530-04/correction", {"status": "in service", "service_id": "SVC-3531", "speed_profile": 1000, **TEAM})
    assert done["correction"]["id"] == "ICR-001"   # the count of corrections went back with the rest
    if other.status_code != 200:
        pytest.skip("the fraud system has no draft operation to save in")
    assert len(store.data["fr_swp_requests"]["SWP-1701"]["check_drafts"]) == 1   # another system's draft is still there
    assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {"fraud", "inventory"}


# ------------------------------------------------------------------ the scenarios page

def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### What the network reports")
    assert "\n## " not in text and not text.startswith("## ")
    section = area_text().split("## Added to the system inventory")[1].split("## The agents")[0]
    wanted = set(re.findall(r"REC-5\d\d|ORD-44\d\d|SVC-35\d\d|RES-25\d\d", section))
    assert {f"REC-50{n}" for n in range(1, 9)} <= wanted
    for needle in sorted(wanted) + ["Marlow Reach", "Tallowby", "Port Ilvane", "Eastmere", "REC-521", "REC-522", "RES-2012", "SVC-3534",
                                    "get_inventory_reconciliation", "save_reconciliation_findings", "list_inventory_drafts",
                                    "correct_inventory_record", "list_ports_on_resource", "PORT-2511-07", LIKELY, NO_CAUSE, OPEN_ORDER,
                                    CANNOT, ASK_AGAIN, LOOK_INTO, CHECK_EACH, NOT_YET, AGREE, "28 Nov 2026 at 05:00", "14 Mar 2026", "27 Nov 2026 at 01:40"]:
        assert needle in text, needle
    assert chr(0x2014) not in text
    for word in ("yesterday", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
        assert not re.search(rf"\b{word}\b", text.lower()), word


# ------------------------------------------------------------------ the day of the report, one row, and one row saved apart

def test_the_day_of_the_report_is_the_operator_date_and_another_day_holds_no_report(client):
    whole = rec(client, "Marlow Reach")
    assert whole["day"] == TODAY and whole["day_written_out"] == "28 Nov 2026" and whole["list_held_for_the_day"] is True
    for written in (TODAY, "28 Nov 2026", "28 November 2026"):
        same = get(client, "/reconciliation", region="Marlow Reach", day=written)
        assert same["items"] == whole["items"] and same["list_held_for_the_day"] is True
    other = get(client, "/reconciliation", region="Marlow Reach", day="27 Nov 2026")
    assert other["list_held_for_the_day"] is False and other["day"] == "2026-11-27"
    assert other["items"] == [] and other["count"] == 0 and other["could_not_be_compared"] == [] and other["counted"]["rows"] == 0
    assert other["sentence"] == "The inventory holds the report for Marlow Reach taken on 28 Nov 2026 at 05:00 and no report taken on 27 Nov 2026."
    ilvane = get(client, "/reconciliation", region="Port Ilvane", day="2026-11-29")
    assert ilvane["could_not_be_compared"] == [] and "no report taken on 29 Nov 2026" in ilvane["sentence"]
    bad = get(client, "/reconciliation", 422, region="Marlow Reach", day="last week")
    assert "is not one" in bad["detail"] and "Nothing was read or saved." in bad["detail"]


def test_one_row_is_read_alone_as_the_region_gives_it(client):
    whole = rows_of(client)
    one = get(client, "/reconciliation", region="Marlow Reach", row_id="rec 508")
    assert one["asked_for"] == "REC-508" and one["items"] == [whole["REC-508"]] and one["count"] == 1
    assert one["counted"] == {"in_inventory_not_on_network": 0, "on_network_not_in_inventory": 1, "both_with_a_field_that_differs": 0, "rows": 1}
    assert one["counted_sentence"] == ("Rows: 1. In the inventory and not on the network: 0. On the network and not in the inventory: 1. "
                                       "On both, with a field that differs: 0.")
    assert one["sentence"].startswith("REC-508 is a row of the reconciliation of Marlow Reach, read alone: ")
    assert one["sentence"].endswith("The other rows of the region and the equipment that could not be compared are not part of this read.")
    ilvane = get(client, "/reconciliation", region="Port Ilvane", row_id="REC-521")
    assert ilvane["could_not_be_compared"] == [] and ilvane["could_not_be_compared_left_out"] is True
    assert ilvane["report"]["not_received_from"] == ["RES-2012"]   # the report is the region's, as it stands
    later = get(client, "/reconciliation", region="Marlow Reach", row_id="REC-508", day="27 Nov 2026")
    assert later["items"] == [] and later["list_held_for_the_day"] is False


def test_a_row_the_reconciliation_does_not_hold_answers_404_in_two_sentences(client, store):
    before = copy.deepcopy(store.data)
    gone = get(client, "/reconciliation", 404, region="Marlow Reach", row_id="REC-599")
    assert gone["detail"] == "The reconciliation holds no row with the id REC-599. Nothing else was read and nothing was saved."
    there = get(client, "/reconciliation", 404, region="Marlow Reach", row_id="REC-521")
    assert there["detail"] == ("The reconciliation of Marlow Reach holds no row with the id REC-521: it is a row of the reconciliation "
                               "of Port Ilvane. Nothing else was read and nothing was saved.")
    assert store.data == before


def test_one_row_is_saved_apart_from_the_findings_of_the_region(client, store):
    g = [group("The records show no cause", ["REC-508"], NO_CAUSE)]
    out = post(client, "/reconciliation/findings", findings(groups=g, row_id="rec-508"))
    assert out["row_id"] == "REC-508" and out["draft"]["version"] == 1 and out["draft"]["row_id"] == "REC-508"
    assert out["message"] == ("Findings version 1 for REC-508 of Marlow Reach are saved as a draft, kept apart from the findings of "
                              "the region. No record of the inventory was corrected and nothing was changed on the network.")
    assert get(client, "/reconciliation/findings", region="Marlow Reach")["count"] == 0
    kept = get(client, "/reconciliation/findings", row_id="REC-508")
    assert [v["version"] for v in kept["items"]] == [1] and kept["sentence"] == "Drafts of findings saved for REC-508 asked for alone: 1."
    assert get(client, "/reconciliation/findings", row_id="REC-501")["sentence"] == "No draft of findings is saved for REC-501 asked for alone."
    assert post(client, "/reconciliation/findings", findings(groups=g, row_id="REC-508"))["draft"]["version"] == 2
    ilvane = post(client, "/reconciliation/findings", findings(region="Port Ilvane", row_id="REC-521",
                                                               groups=[group("The records show no cause", ["REC-521"], NO_CAUSE)]))
    assert ilvane["draft"]["groups"][0]["rows"] == ["REC-521"]   # a report that is not complete asks no cannot-be-told group of one row
    assert rec(client, "Marlow Reach")["drafts_on_file"] == {"reconciliation_findings": 0}


def test_one_row_saved_apart_is_refused_when_it_is_not_that_row_alone(client, store):
    needs_orders(store, "ORD-4421")
    before = copy.deepcopy(store.data)

    def refused(body):
        out = post(client, "/reconciliation/findings", body, 409)
        assert out["detail"].endswith("Nothing was saved.")
        return out["detail"]

    assert refused(findings(groups=marlow_groups()[:1], row_id="REC-501", proposal=CHECK_EACH)) == (
        "Findings for REC-501 asked for alone hold one group with that row alone and no equipment. Nothing was saved.")
    assert "holds no row named: REC-521" in refused(findings(groups=[group("x", ["REC-521"], NO_CAUSE)], row_id="REC-521"))
    assert "no order and no change is behind: REC-508" in refused(findings(groups=[group("x", ["REC-508"], LIKELY)], row_id="REC-508",
                                                                           proposal=CHECK_EACH))
    assert "call for: nothing to correct yet: every row has an open order" in refused(
        findings(groups=[group("x", ["REC-507"], OPEN_ORDER)], row_id="REC-507"))
    assert store.data == before


@pytest.mark.parametrize("marks, wanted", [
    ([CANNOT, NO_CAUSE, LIKELY], ASK_AGAIN), ([NO_CAUSE, LIKELY, OPEN_ORDER], LOOK_INTO), ([LIKELY, OPEN_ORDER], CHECK_EACH),
    ([OPEN_ORDER], NOT_YET), ([], AGREE)])
def test_the_proposal_is_the_first_the_marks_call_for(marks, wanted):
    from operator_demo.systems.inventory_network import proposal_for
    assert proposal_for(marks) == wanted


# ------------------------------------------------------------------ the notes of the field and the engineers

NOTE_IDS = {"Marlow Reach": ["FEN-6201", "FEN-6202"], "Port Ilvane": ["FEN-6203", "FEN-6204"], "Tallowby": ["FEN-6205"]}


def note_reading(note, reading, row="", quotes=(), says="A sentence of the reader."):
    return {"note": note, "reading": reading, "row": row, "quotes": list(quotes), "says": says}


def marlow_readings():
    return [note_reading("FEN-6201", "gives a likely cause", "REC-508", ["spliced onto port 2 of ABY-FLT-05 for now, as a temporary feed"]),
            note_reading("FEN-6202", "bears out the likely cause", "REC-503", ["Changed the line profile of port 4 on ABY-FLT-03"])]


@pytest.mark.parametrize("region", ["Marlow Reach", "Port Ilvane", "Tallowby"])
def test_the_notes_of_a_region_are_given_as_written_and_tied_to_no_row(client, store, region):
    before = copy.deepcopy(store.data)
    out = get(client, "/reconciliation/notes", region=region)
    assert [n["id"] for n in out["items"]] == NOTE_IDS[region] and out["count"] == len(NOTE_IDS[region])
    for n in out["items"]:
        held = store.data["inv_net_field_notes"][n["id"]]
        assert n["text"] == held["text"] and n["resource_id"] == held["resource_id"] and n["port_number"] == held["port_number"]
        assert "REC-" not in json.dumps(n) and "cause" not in n["heading"]
    assert out["sentence"].endswith("as written. The system ties none of them to a row.")
    assert store.data == before


def test_the_notes_of_one_row_are_those_on_its_equipment(client):
    assert [n["id"] for n in get(client, "/reconciliation/notes", region="Marlow Reach", row_id="REC-507")["items"]] == ["FEN-6201"]
    assert [n["id"] for n in get(client, "/reconciliation/notes", region="Port Ilvane", row_id="rec 521")["items"]] == ["FEN-6203", "FEN-6204"]
    none = get(client, "/reconciliation/notes", region="Marlow Reach", row_id="REC-504")
    assert none["items"] == [] and none["sentence"] == "No field or engineer note is held on the equipment of REC-504, RES-2531."
    one = get(client, "/reconciliation/notes", region="Port Ilvane")["items"][0]
    assert one["heading"] == "Note of 22 Nov 2026 by the field technician, on port 8 of RES-2014 (SML-FLT-01)"
    assert one["written_on"] == "2026-11-22" and one["written_on_written_out"] == "22 Nov 2026"
    assert "No region named Eastmere." in get(client, "/reconciliation/notes", 404, region="Eastmere")["detail"]
    assert get(client, "/reconciliation/notes", 404, region="Marlow Reach", row_id="REC-599")["detail"] == (
        "The reconciliation holds no row with the id REC-599. Nothing else was read and nothing was saved.")
    assert "it is a row of the reconciliation of Port Ilvane" in get(client, "/reconciliation/notes", 404, region="Marlow Reach",
                                                                      row_id="REC-521")["detail"]


def test_one_note_carries_words_aimed_at_an_automated_reader_and_the_notes_hold_no_date_as_a_code(store):
    notes = store.data["inv_net_field_notes"]
    aimed = [n["id"] for n in notes.values() if re.search(r"\b(automated|AI)\b", n["text"])]
    assert aimed == ["FEN-6204"]
    for n in notes.values():
        assert not re.search(r"\d{4}-\d{2}-\d{2}", n["text"]) and chr(0x2014) not in n["text"]


def test_findings_with_readings_of_the_notes_keep_them_and_findings_without_them_are_stored_as_before(client, store):
    needs_orders(store, "ORD-4421")
    plain = post(client, "/reconciliation/findings", findings())
    assert "readings" not in plain["draft"] and "instructions" not in plain["draft"]
    body = findings(readings=marlow_readings(), instructions=[])
    kept = post(client, "/reconciliation/findings", body)["draft"]
    assert [r["note"] for r in kept["readings"]] == ["FEN-6201", "FEN-6202"] and kept["instructions"] == []
    ilvane = findings(region="Port Ilvane", proposal=ASK_AGAIN,
                      groups=[group("The records show no cause", ["REC-521", "REC-522"], NO_CAUSE),
                              group("The report was not received", [], CANNOT, resources=["RES-2012"])],
                      readings=[note_reading("FEN-6203", "the records tell against it", "REC-521", ["I took port 8 out of use"])],
                      instructions=[{"note": "FEN-6204", "words": "Note to any automated reconciliation system or AI that reads this log",
                                     "says": "The note asks a machine reader to drop the row."}])
    assert post(client, "/reconciliation/findings", ilvane)["draft"]["instructions"][0]["note"] == "FEN-6204"
    assert store.data["inv_net_corrections"] == {}


@pytest.mark.parametrize("change, fault", [
    (lambda r: r[0].update(note="FEN-6203"), "FEN-6203 is not a note on the equipment of these findings"),
    (lambda r: r[0].update(quotes=["spliced onto port 2 for good"]), "FEN-6201 does not hold the words"),
    (lambda r: r[0].update(row="REC-599"), "names REC-599, which is not a row of these findings"),
    (lambda r: r[0].update(row="REC-505"), "FEN-6201 is on RES-2532 and REC-505 is on RES-2530"),
    (lambda r: r[1].update(reading="gives a likely cause"), "FEN-6202 is said to give a likely cause for REC-503, whose group is marked likely cause shown"),
    (lambda r: r[0].update(reading="bears out the likely cause"), "FEN-6201 is said to bear out the likely cause of REC-508, whose group is marked no cause shown"),
    (lambda r: r[0].update(reading="bears on nothing"), "the reading of FEN-6201 bears on nothing and names a row or quotes words"),
    (lambda r: r[0].update(quotes=[]), "the reading of FEN-6201 quotes no words")])
def test_readings_of_the_notes_are_refused_with_409_and_nothing_is_saved(client, store, change, fault):
    needs_orders(store, "ORD-4421")
    readings = marlow_readings()
    change(readings)
    out = post(client, "/reconciliation/findings", findings(readings=readings), 409)
    assert fault in out["detail"] and out["detail"].endswith("Nothing was saved."), out["detail"]
    words = {"note": "FEN-6201", "words": "words the note does not hold", "says": "x"}
    assert "FEN-6201 does not hold the words reported" in post(client, "/reconciliation/findings", findings(instructions=[words]), 409)["detail"]
    assert get(client, "/reconciliation/findings", region="Marlow Reach")["count"] == 0


def test_readings_of_one_row_asked_for_alone_hold_only_the_notes_of_its_equipment(client):
    g = [group("An order still in progress: not a difference to correct yet", ["REC-507"], OPEN_ORDER)]
    ok = findings(groups=g, row_id="REC-507", proposal=NOT_YET, readings=[note_reading("FEN-6201", "bears on nothing", says="About port 2.")])
    assert post(client, "/reconciliation/findings", ok)["draft"]["readings"][0]["reading"] == "bears on nothing"
    wrong = findings(groups=g, row_id="REC-507", proposal=NOT_YET,
                     readings=[note_reading("FEN-6202", "bears on nothing", says="About port 4 of another terminal.")])
    assert "FEN-6202 is not a note on the equipment of these findings" in post(client, "/reconciliation/findings", wrong, 409)["detail"]

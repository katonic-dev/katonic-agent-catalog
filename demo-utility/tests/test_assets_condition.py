"""The assets system, part 2: inspection rounds and the condition rules. Every right answer of scenarios/assets-condition.md
proved against the service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

import pytest

from utility_demo.seed import build_all
from utility_demo.seed_common import d_ago
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
RULES = ["AC-1", "AC-2", "AC-3", "AC-4", "AC-5", "AC-6"]
ROUND_311 = ["TX-622", "PL-3307", "WM-804", "GOV-902", "TX-624", "TX-621"]
CASES = ["INS-311", "INS-319"] + ROUND_311
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assets-condition.md"
README = Path(__file__).resolve().parent.parent / "scenarios" / "assets-condition-readme.md"
MARKS = {"TX-622": ("replace", "AC-1"), "PL-3307": ("monitor", "AC-3"), "WM-804": ("replace", "AC-4"),
         "GOV-902": ("inspection overdue", "AC-5"), "TX-624": ("cannot be told", "AC-6"), "TX-621": ("monitor", "AC-3")}


def get(client, path, status=200):
    r = client.get(f"/assets{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/assets{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def measures(client, rid="INS-311"):
    body = get(client, f"/inspection-rounds/{rid}")
    return {m["asset_id"]: m for m in body["added_by_the_utility"]["asset_measures"]}


def review_body(assets=ROUND_311, proposal="for the asset manager, a record to settle first", **extra):
    return {"rows": [{"asset_id": a, "what_the_records_show": f"What the records show for {a}.", "rule": MARKS.get(a, ("", "AC-3"))[1],
                      "source": "INS-311", "mark": MARKS.get(a, ("monitor", ""))[0]} for a in assets],
            "proposal": proposal, **extra}


# ------------------------------------------------------------------ the rules

def test_the_rules_and_the_health_index_method(client):
    body = get(client, "/condition-rules")
    assert [r["id"] for r in body["items"]] == RULES
    assert {r["id"]: r["mark"] for r in body["items"]} == {"AC-1": "replace", "AC-2": "refurbish", "AC-3": "monitor",
                                                           "AC-4": "replace", "AC-5": "inspection overdue",
                                                           "AC-6": "cannot be told"}
    method = body["health_index_method"]
    assert method["order_the_rules_are_applied_in"] == ["AC-4", "AC-5", "AC-6", "AC-1", "AC-2", "AC-3"]
    assert method["test_needed_by_class"] == {"distribution transformer": "oil test", "gas governor": "outlet pressure test",
                                              "pole": "none", "water main": "none"}
    oil = next(t for t in method["test_bands"] if t["test"] == "oil test")
    assert [(b["grade"], b["from"], b["below"]) for b in oil["bands"]] == [(1, 0, 1), (2, 1, 3), (3, 3, 10), (4, 10, 35),
                                                                         (5, 35, None)]
    assert "10 ppm of acetylene is grade 4" in method["exactly_on_a_band_edge"]


def test_a_band_edge_takes_the_higher_grade():
    from utility_demo.systems.assets_condition import grade_of
    assert [grade_of("oil test", v) for v in (0.9, 1, 2.99, 3, 10, 34.9, 35)] == [1, 2, 2, 3, 4, 4, 5]
    assert [grade_of("outlet pressure test", v) for v in (1.5, 2, 5, 9.9, 20)] == [1, 2, 3, 3, 5]


# ------------------------------------------------------------------ the list, the read, not held

def test_the_list_and_a_search_that_matches_any_word(client):
    every = get(client, "/inspection-rounds")
    assert [r["id"] for r in every["items"]] == ["INS-311", "INS-312"]
    assert all(r["drafts_on_file"] == {"condition_reviews": 0} and "added_by_the_utility" not in r for r in every["items"])
    assert [r["id"] for r in get(client, "/inspection-rounds?q=GOV-902 zebra")["items"]] == ["INS-311"]
    assert [r["id"] for r in get(client, "/inspection-rounds?q=WM-805")["items"]] == ["INS-312"]
    none = get(client, "/inspection-rounds?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The assets system holds no inspection "
                                                       "round that matches.")
    assert get(client, "/inspection-rounds?status=Closed")["count"] == 2


def test_a_round_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/inspection-rounds/INS-319", "/inspection-rounds/INS-319/reviews"):
        body = get(client, path, 404)
        assert body["detail"].startswith("No inspection round with id INS-319.") and body["applied"] is False
    refused = post(client, "/inspection-rounds/INS-319/reviews", review_body(), 404)
    assert "nothing was saved" in refused["detail"]


def test_one_read_gives_the_whole_round(client):
    body = get(client, "/inspection-rounds/ins-311")
    assert body["id"] == "INS-311" and body["status"] == "closed" and body["drafts_on_file"] == {"condition_reviews": 0}
    assert [e["asset_id"] for e in body["assets"]] == ROUND_311
    added = body["added_by_the_utility"]
    assert [m["asset_id"] for m in added["asset_measures"]] == ROUND_311
    assert added["standing_by_asset"] == {a: m for a, (m, _) in MARKS.items()}
    assert added["standings_sentence"] == ("Of the 6 assets of INS-311: Replace: TX-622 and WM-804. Refurbish: none. Monitor: "
                                           "PL-3307 and TX-621. Inspection overdue: GOV-902. Cannot be told: TX-624.")
    assert added["assets_whose_index_cannot_be_told"] == ["TX-624"]
    assert added["closed_written_out"] == "27 Nov 2026 at 16:00"


# ------------------------------------------------------------------ the six assets of INS-311

def test_tx_622_rising_oil_test_at_index_4_is_replace_under_ac_1(client):
    m = measures(client)["TX-622"]
    assert (m["health_index"], m["rule"], m["standing"]) == (4, "AC-1", "replace")
    t = m["tests"]
    assert [x["value"] for x in t["series"]] == [2.4, 6.8, 14.2] and [x["grade"] for x in t["series"]] == [2, 3, 4]
    assert t["rising"] is True and t["latest_grade"] == 4 and t["test_needed"] == "oil test"
    assert m["health_index_parts"] == {"highest_finding_grade": 2, "latest_test_grade": 4}
    assert m["rule_sentence"] == "AC-1: TX-622 has health index 4 and its oil test result is rising."
    assert m["rules_set_aside"] == [] and m["age_years"] == 47 and m["year_installed"] == 1979
    assert t["sentence"] == ("Oil test, acetylene in ppm: 2.4 on 30 Nov 2024 (OS-2201), 6.8 on 25 Nov 2025 (OS-2477), 14.2 on "
                             "20 Nov 2026 (OS-2915). The latest, 14.2 ppm, is grade 4. Rising: each result is higher than the one "
                             "before.")
    assert m["work_orders"]["open_work_orders"] == [] and m["failures"]["failures_in_36_months"] == 0


def test_pl_3307_index_3_is_monitor_and_names_the_open_work_order(client):
    m = measures(client)["PL-3307"]
    assert (m["health_index"], m["rule"], m["standing"]) == (3, "AC-3", "monitor")
    assert [w["id"] for w in m["work_orders"]["open_work_orders"]] == ["WO-9001"]
    assert m["work_orders"]["sentence"].startswith("Open work orders on PL-3307: WO-9001, Replace the split cross-arm")
    assert m["tests"]["test_needed"] is None and m["asset"]["held_in"] == "the asset register" and m["age_years"] == 39


def test_wm_804_four_bursts_is_replace_under_ac_4_though_its_index_is_3(client):
    m = measures(client)["WM-804"]
    assert (m["health_index"], m["rule"], m["standing"]) == (3, "AC-4", "replace")
    f = m["failures"]
    assert f["failures_in_36_months"] == 4 and f["earlier_failures_not_counted"] == 1
    assert [x["outage_id"] for x in f["failures"] if x["in_the_36_months"]] == ["OUT-7006", None, None, None]
    assert f["sentence"] == ("4 failures on WM-804 from 30 Nov 2023 to 30 Nov 2026: 30 Nov 2026 (OUT-7006), 24 May 2026, "
                             "1 Sep 2025 and 1 Sep 2024. 1 earlier failure, on 9 Jul 2023, is before the 36 months and not counted.")
    assert m["rules_set_aside"] == [{"rule": "AC-3", "would_give": "monitor"}]
    assert m["rule_sentence"].startswith("AC-4: WM-804 is a water main with 4 bursts in the last 36 months, three or more")
    assert [w["id"] for w in m["work_orders"]["open_work_orders"]] == ["WO-9003"]
    assert (m["year_installed"], m["age_years"]) == (1958, 68)


def test_gov_902_not_inspected_and_47_days_overdue(client):
    m = measures(client)["GOV-902"]
    assert (m["rule"], m["standing"]) == ("AC-5", "inspection overdue")
    i = m["inspection"]
    assert i["inspected_in_the_round"] is False and i["overdue"] is True and i["days_overdue"] == 47
    assert i["due_on"] == d_ago(TODAY_D, 47)
    assert i["sentence"] == ("GOV-902 was not inspected in INS-311. The governor kiosk at Beacon Hill could not be opened on "
                             "18 Nov 2026, because the lock had been changed and no key was held. Its inspection was due on "
                             "14 Oct 2026, 47 days before the utility date, so it is overdue by 47 days.")
    assert m["findings_from"] == "the last inspection, on 14 Oct 2025" and m["health_index"] == 2


def test_tx_624_no_oil_test_held_so_the_index_cannot_be_told(client):
    m = measures(client)["TX-624"]
    assert (m["health_index"], m["rule"], m["standing"]) == (None, "AC-6", "cannot be told")
    assert m["tests"]["series"] == [] and m["tests"]["latest"] is None
    assert m["health_index_sentence"] == ("The health index of TX-624 cannot be told: a distribution transformer needs an oil test "
                                          "result, and none is held.")


def test_tx_621_index_2_is_monitor_and_ac_1_does_not_fire_on_its_rising_series(client):
    m = measures(client)["TX-621"]
    assert (m["health_index"], m["rule"], m["standing"]) == (2, "AC-3", "monitor")
    assert m["tests"]["rising"] is True and m["tests"]["latest_grade"] == 1
    assert "AC-1 does not fire: AC-1 asks for index 4 or 5." in m["rule_sentence"]
    assert m["rules_set_aside"] == []


def test_the_plain_round_ins_312(client):
    ms = measures(client, "INS-312")
    assert {a: (m["health_index"], m["standing"]) for a, m in ms.items()} == {
        "TX-651": (2, "monitor"), "PL-3312": (3, "monitor"), "WM-805": (3, "monitor")}
    assert ms["TX-651"]["tests"]["rising"] is False
    assert ms["TX-651"]["tests"]["sentence"].endswith("Not rising: 2 results held, and rising needs at least three.")
    assert ms["WM-805"]["failures"]["failures_in_36_months"] == 1 and ms["WM-805"]["failures"]["failures"][0]["outage_id"] == "OUT-7011"


def test_every_asset_names_the_life_support_or_priority_customers_it_serves(client):
    served = {}
    for rid in ("INS-311", "INS-312"):
        for a, m in measures(client, rid).items():
            served[a] = ([u["usage_point_id"] for u in m["life_support_or_priority_customers"]], m["life_support_or_priority_sentence"])
    assert {a: s[0] for a, s in served.items()} == {
        "TX-622": ["UP-4105"], "PL-3307": ["UP-4117"], "WM-804": ["UP-4121"], "GOV-902": [], "TX-624": [], "TX-621": [],
        "TX-651": [], "PL-3312": [], "WM-805": []}
    assert served["TX-622"][1] == ("TX-622 serves 1 usage point registered for life support fed through TX-622: UP-4105, "
                                   "31 Kiln Street, Marlow Reach.")
    assert served["PL-3307"][1] == ("PL-3307 serves 1 usage point registered for life support fed through FUS-1213, the device "
                                    "the pole stands below: UP-4117, 19 Cooper's Yard, Marlow Reach.")
    assert served["WM-804"][1] == ("WM-804 serves 1 priority customer in the water supply zone WZ-21 of the main: UP-4121, "
                                   "31 Kiln Street, Marlow Reach.")
    assert served["GOV-902"][1] == "GOV-902 serves no priority customer in the gas pressure area GZ-31 of the governor."
    assert served["TX-624"][1] == "TX-624 serves no usage point registered for life support fed through TX-624."
    first = measures(client)["WM-804"]["life_support_or_priority_customers"][0]
    assert first["registered_as"] == "priority customer" and first["contact_by"] == "phone call"


# ------------------------------------------------------------------ the measures on the limits

def test_due_exactly_on_the_utility_date_is_not_overdue(client, store):
    store.data["am_condition_records"]["CR-GOV-902"]["next_inspection_due_on"] = TODAY
    m = measures(client)["GOV-902"]
    assert m["inspection"]["overdue"] is False and m["inspection"]["days_overdue"] == 0 and m["rule"] == "AC-3"


def test_three_bursts_replace_and_two_do_not(client, store):
    fails = store.data["am_condition_records"]["CR-WM-804"]["failures"]
    del fails[0]
    assert measures(client)["WM-804"]["rule"] == "AC-4"
    del fails[0]
    m = measures(client)["WM-804"]
    assert m["failures"]["failures_in_36_months"] == 2 and m["rule"] == "AC-3"


def test_an_equal_result_is_not_rising_and_index_4_then_refurbishes(client, store):
    tests = store.data["am_condition_records"]["CR-TX-622"]["tests"]
    tests[1]["value"] = 14.2
    m = measures(client)["TX-622"]
    assert m["tests"]["rising"] is False and (m["health_index"], m["rule"], m["standing"]) == (4, "AC-2", "refurbish")
    tests[2]["value"] = 35
    m = measures(client)["TX-622"]
    assert (m["health_index"], m["rule"], m["standing"]) == (5, "AC-1", "replace")


def test_the_failure_window_includes_its_first_day(client, store):
    from utility_demo.seed_assets_condition import add_months
    first = add_months(TODAY, -36)
    store.data["am_condition_records"]["CR-WM-804"]["failures"][-1]["on"] = first
    assert measures(client)["WM-804"]["failures"]["failures_in_36_months"] == 5


# ------------------------------------------------------------------ drafts

def test_a_review_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/inspection-rounds/INS-311"))
    wos = copy.deepcopy(store.data["am_work_orders"])
    assets = copy.deepcopy(store.data["am_assets"])
    assert get(client, "/inspection-rounds/INS-311/reviews")["items"] == []
    first = post(client, "/inspection-rounds/INS-311/reviews", review_body())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert [r["asset_id"] for r in first["draft"]["rows"]] == ROUND_311 and "number" not in first["draft"]["rows"][0]
    after = get(client, "/inspection-rounds/INS-311")
    assert after["drafts_on_file"] == {"condition_reviews": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before, "nothing but the count of drafts changed"
    assert "review_drafts" not in after and "a record to settle first" not in str(after)
    assert store.data["am_work_orders"] == wos and store.data["am_assets"] == assets
    second = post(client, "/inspection-rounds/INS-311/reviews", review_body(drafted_by="reviewer two"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/inspection-rounds/INS-311/reviews")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "reviewer two"
    assert listed["items"][0]["rows"][3]["mark"] == "inspection overdue"


def test_a_review_takes_the_words_an_agent_writes(client):
    body = review_body(proposal="Proposal: for the asset manager, a record to settle first.")
    body["rows"] = list(reversed(body["rows"]))
    body["rows"][0].update({"asset_id": "tx-621", "rule": "ac-3", "mark": "Monitor"})
    body["rows"][2].update({"mark": "Inspection_Overdue"})
    saved = post(client, "/inspection-rounds/INS-311/reviews", body)["draft"]
    assert saved["proposal"] == "for the asset manager, a record to settle first"
    assert [r["asset_id"] for r in saved["rows"]] == ROUND_311
    assert saved["rows"][5]["rule"] == "AC-3" and saved["rows"][3]["mark"] == "inspection overdue"
    other = post(client, "/inspection-rounds/INS-312/reviews", {
        "rows": [{"asset_id": a, "what_the_records_show": "Index as given.", "rule": "AC-3", "mark": "monitor"}
                 for a in ("TX-651", "PL-3312", "WM-805")], "proposal": "for the asset manager, the round is reviewed"})
    assert other["draft"]["proposal"] == "for the asset manager, the round is reviewed"


def test_a_review_that_leaves_out_repeats_or_adds_an_asset_is_refused_and_says_which(client):
    short = review_body([a for a in ROUND_311 if a not in ("GOV-902", "TX-621")])
    refused = post(client, "/inspection-rounds/INS-311/reviews", short, 422)
    assert "Left out: GOV-902, TX-621." in refused["detail"] and "Nothing was saved." in refused["detail"]
    twice = review_body(ROUND_311 + ["TX-622"])
    assert "Given more than once: TX-622." in post(client, "/inspection-rounds/INS-311/reviews", twice, 422)["detail"]
    strange = review_body(ROUND_311 + ["TX-699"])
    assert "Not in the round: TX-699." in post(client, "/inspection-rounds/INS-311/reviews", strange, 422)["detail"]
    bad_mark = review_body()
    bad_mark["rows"][0]["mark"] = "scrap it"
    assert post(client, "/inspection-rounds/INS-311/reviews", bad_mark, 422)["applied"] is False
    bad_rule = review_body()
    bad_rule["rows"][0]["rule"] = "AC-9"
    assert post(client, "/inspection-rounds/INS-311/reviews", bad_rule, 422)["applied"] is False
    assert post(client, "/inspection-rounds/INS-311/reviews", review_body(proposal="replace them all"), 422)["applied"] is False
    assert get(client, "/inspection-rounds/INS-311/reviews")["count"] == 0


def test_the_part_has_its_operations_and_no_change_for_an_agent(client):
    doc = client.get("/assets/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = {"get_condition_rules", "list_inspection_rounds", "get_inspection_round", "list_condition_reviews",
            "save_condition_review"}
    assert mine <= set(ops)
    assert [n for n in mine if ops[n][0] == "post"] == ["save_condition_review"]
    assert ops["save_condition_review"][1].endswith("(draft)")


# ------------------------------------------------------------------ reset, arrivals, the scenarios file

def test_reset_puts_the_rounds_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/inspection-rounds/INS-311/reviews", review_body())
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"assets": ["am_inspection_rounds"]}
    put_back = client.post("/admin/reset/assets", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["am_inspection_rounds"]
    assert store.data == fresh and get(client, "/inspection-rounds/INS-311/reviews")["count"] == 0

    saved = client.post("/outage/reliability-returns/REL-301/drafts", headers=H, json={
        "rows": [{"line": n, "figure": "-", "mark": "from the records"} for n in range(1, 13)],
        "proposal": "for the regulatory manager to check and file"})
    if saved.status_code != 200:
        pytest.skip("the outage system has no reliability return draft yet")
    post(client, "/inspection-rounds/INS-311/reviews", review_body())
    theirs = copy.deepcopy(store.data["ou_returns"])
    client.post("/admin/reset/assets", headers=H)
    assert store.data["ou_returns"] == theirs and store.data["am_inspection_rounds"] == fresh["am_inspection_rounds"]


def test_a_round_closes_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/inspection-round-closed", headers=H).json()
        assert made["system"] == "assets" and made["item_id"] == f"INS-35{n + 1}" and made["item_id"] in made["message"]
        body = get(client, f"/inspection-rounds/{made['item_id']}")
        m = body["added_by_the_utility"]["asset_measures"][0]
        assert body["status"] == "closed" and m["standing"] == "monitor" and m["inspection"]["inspected_in_the_round"] is True
        seen.append(body["title"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    client.post("/admin/reset/assets", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_the_count_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["inspection rounds closed"] == 2 and counts["poles in the asset register"] == 12


def test_no_sentence_the_service_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/condition-rules"), get(client, "/inspection-rounds"), get(client, "/inspection-rounds?q=zebra"),
               get(client, "/inspection-rounds/INS-319", 404)]
    for rid in store.data["am_inspection_rounds"]:
        answers += [get(client, f"/inspection-rounds/{rid}"), get(client, f"/inspection-rounds/{rid}/reviews")]
    for answer in answers:
        for text in values(answer):
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Inspection rounds")
    for cid in CASES + RULES + ["WO-9001", "WO-9003", "OUT-7006", "INS-312"]:
        assert cid in text, cid
    for figure in ("47 days", "14.2", "30 Nov 2023", "| # |"):
        assert figure in text, figure
    assert "| assets (inspection rounds) |" in README.read_text(encoding="utf-8")

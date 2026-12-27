"""The terminal, part 2: the berth and yard plans and Berth and Yard Plan Review (PL-1 to PL-5). Every right answer of
scenarios/terminal-plan.md proved against the service, the limits that must not fire, the refusals and the draft."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/terminal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/terminal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def plan(client, day):
    return get(client, f"/plans/{day}")["added_by_the_operator"]


def rows(client, day):
    return [(m["item"], m["standing"]) for m in plan(client, day)["rule_measures"]]


def row(client, day, item, n=0):
    return [m for m in plan(client, day)["rule_measures"] if m["item"] == item][n]


def test_the_plan_rules_and_the_list(client):
    r = get(client, "/plan-rules")
    assert [x["id"] for x in r["items"]] == ["PL-1", "PL-2", "PL-3", "PL-4", "PL-5"] and r["threshold_percent"] == 85.0
    assert [p["id"] for p in get(client, "/plans")["items"]] == [f"PLAN-2026-11-{n}" for n in (30, 29, 28, 27, 26)]


def test_30_nov_every_row_and_the_proposal(client):
    a = plan(client, "2026-11-30")
    assert a["proposal_the_rules_give"] == "for the terminal planning manager, a record to settle first"
    assert rows(client, "30 Nov 2026") == [
        ("BER-31", "clear"), ("BER-32", "conflict"), ("BER-33", "clear"), ("BER-34", "clear"), ("BER-35", "clear"),
        ("BER-36", "clear"), ("crane split", "conflict"), ("BLK-A1", "at or above threshold"),
        ("BLK-A2", "at or above threshold"), ("reefer plugs", "disagree"), ("BLK-D1", "clear"), ("BLK-D2", "safety point"),
        ("BLK-D2", "rules silent")]
    assert get(client, "/plans/PLAN-2026-11-30")["id"] == "PLAN-2026-11-30"


def test_30_nov_berths_and_a_call_that_starts_the_hour_another_ends(client):
    assert "VC-5121 starts at 18:00 on 30 Nov 2026, the hour VC-5120 ends: no overlap" in row(client, "2026-11-30", "BER-31")["sentence"]
    ber32 = row(client, "2026-11-30", "BER-32")
    assert ber32["facts"]["overlaps"][0]["hours"] == 5 and "1 Dec 2026 01:00 to 06:00" in ber32["sentence"]
    quiet = row(client, "2026-11-30", "BER-36")
    assert quiet["rule"] == "-" and quiet["facts"]["second_cell"] == "no call in the 48 hours"


def test_30_nov_cranes_11_over_and_10_exactly_on_the_limit(client):
    a = plan(client, "2026-11-30")
    over = a["crane_periods_above_the_limit"]
    assert [(x["window_written_out"], x["cranes"]) for x in over] == [("30 Nov 2026 18:00 to 20:00", 11)]
    assert [x["window_written_out"] for x in a["crane_periods_exactly_on_the_limit"]] == [
        "30 Nov 2026 12:00 to 18:00", "30 Nov 2026 20:00 to 23:00", "1 Dec 2026 01:00 to 06:00", "1 Dec 2026 09:00 to 16:00"]
    assert "1 over the terminal's 10" in row(client, "2026-11-30", "crane split")["sentence"]


def test_30_nov_blocks_and_a_near_miss(client):
    a = plan(client, "2026-11-30")
    pc = {b["block_id"]: (b["occupancy_percent"], b["at_or_above_threshold"]) for b in a["blocks"]}
    assert pc["BLK-A1"] == (88.0, True) and pc["BLK-A2"] == (85.0, True) and pc["BLK-B1"] == (84.5, False)
    assert a["blocks_sentence"].startswith("2 of 10 blocks at or above 85.0%")
    assert "Exactly on the threshold" in row(client, "2026-11-30", "BLK-A2")["sentence"]


def test_30_nov_reefer_plugs_two_records_disagree(client):
    a = plan(client, "2026-11-30")
    assert a["reefer_plugs_needed"] == 172
    assert [(r["plugs_in_service"], r["spare"], r["standing"]) for r in a["reefer_plugs_by_record"]] == [
        (180, 8, "clear"), (168, -4, "short")]
    assert "short by 4" in row(client, "2026-11-30", "reefer plugs")["sentence"]


def test_30_nov_dangerous_goods_exactly_short_and_silent(client):
    d1 = row(client, "2026-11-30", "BLK-D1")
    assert d1["standing"] == "clear" and d1["facts"]["pair"]["distance_m"] == 12.0 and "exactly the table's 12 m" in d1["sentence"]
    d2 = row(client, "2026-11-30", "BLK-D2")
    assert d2["facts"]["pair"]["distance_m"] == 8.0 and "short of the table's 12 m by 4.0 m" in d2["sentence"]
    k8 = row(client, "2026-11-30", "BLK-D2", 1)
    assert "ILVU 400355 4" in k8["sentence"] and "no class K8" in k8["sentence"]
    pairs = plan(client, "2026-11-30")["dangerous_goods_pairs"]
    assert len(pairs) == 6 and sum(1 for p in pairs if not p["takes_a_row"] and p["standing"] == "met") == 4


def test_29_nov_a_dangerous_goods_point_first(client):
    a = plan(client, "2026-11-29")
    assert a["proposal_the_rules_give"] == "for the terminal planning manager, a dangerous goods point first"
    assert a["crane_peak"] == 9 and {b["block_id"]: b["occupancy_percent"] for b in a["blocks"]}["BLK-E1"] == 91.5
    assert row(client, "2026-11-29", "BLK-E1")["standing"] == "at or above threshold"
    short = row(client, "2026-11-29", "BLK-D1", 1)
    assert short["standing"] == "safety point" and "ILVU 400377 0" in short["sentence"] and "by 1.5 m" in short["sentence"]
    assert a["reefer_plugs_needed"] == 175 and row(client, "2026-11-29", "reefer plugs")["standing"] == "clear"


def test_28_nov_a_berth_conflict_and_cranes_exactly_10(client):
    a = plan(client, "2026-11-28")
    assert a["proposal_the_rules_give"] == "for the terminal planning manager, a berth or crane conflict"
    b33 = row(client, "2026-11-28", "BER-33")
    assert b33["standing"] == "conflict" and "3 hours of overlap" in b33["sentence"]
    assert "28 Nov 2026 22:00 to 29 Nov 2026 01:00" in b33["sentence"]
    assert a["crane_peak"] == 10 and row(client, "2026-11-28", "crane split")["standing"] == "clear"
    assert {b["block_id"]: b["occupancy_percent"] for b in a["blocks"]}["BLK-E1"] == 84.0
    assert not [m for m in a["rule_measures"] if m["rule"] == "PL-3"] and a["reefer_plugs_needed"] == 164


def test_27_and_26_nov(client):
    a = plan(client, "2026-11-27")
    assert a["proposal_the_rules_give"] == "for the terminal planning manager, yard findings to act on"
    assert a["crane_peak"] == 8 and row(client, "2026-11-27", "BLK-E1")["facts"]["occupancy_percent"] == 90.0
    assert a["reefer_plugs_needed"] == 165
    b = plan(client, "2026-11-26")
    assert b["proposal_the_rules_give"] == "for the terminal planning manager, nothing to act on"
    assert b["crane_peak"] == 9 and {x["block_id"]: x["occupancy_percent"] for x in b["blocks"]}["BLK-A2"] == 84.0
    assert b["reefer_plugs_needed"] == 158


def test_a_date_with_no_plan_is_not_held(client):
    assert "PLAN-2026-12-01" in get(client, "/plans/2026-12-01", 404)["detail"]
    assert "PLAN-2026-12-01" in get(client, "/plans/1 Dec 2026", 404)["detail"]


def test_a_review_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["tm_plans"]["PLAN-2026-11-30"])
    body = {"rows": [{"item": "BER-36", "what_the_plan_shows": "no call in the 48 hours", "rule": "-", "mark": "Clear"}],
            "proposal": "for the terminal planning manager, a record to settle first."}
    saved = post(client, "/plans/2026-11-30/reviews", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert {k: v for k, v in store.data["tm_plans"]["PLAN-2026-11-30"].items() if k != "review_drafts"} == before
    assert get(client, "/plans/2026-11-30")["drafts_on_file"] == {"berth_and_yard_plan_reviews": 1}
    assert get(client, "/plans/2026-11-30/reviews")["count"] == 1
    post(client, "/plans/2026-11-30/reviews", {**body, "rows": [{**body["rows"][0], "item": ""}]}, 422)
    post(client, "/plans/2026-11-30/reviews", {**body, "proposal": "move VC-5102 to BER-36"}, 422)
    post(client, "/plans/2026-12-01/reviews", body, 404)


def test_today_or_an_empty_date_reads_the_operators_date(client):
    for word in ("today", "Today", "-"):  # a lone "." is a dot segment of the path and never reaches the route
        read = get(client, f"/plans/{word}")
        assert read["id"] == "PLAN-2026-11-30"
        assert read["added_by_the_operator"]["plan_read_sentence"] == "The plan read is PLAN-2026-11-30, the plan of 30 Nov 2026."
    assert get(client, "/plans/30 Nov 2026")["added_by_the_operator"]["plan_read_sentence"].startswith("The plan read is PLAN-2026-11-30")
    assert get(client, "/plans/today/reviews")["plan_id"] == "PLAN-2026-11-30"
    assert "TOMORROW" in get(client, "/plans/tomorrow", 404)["detail"]


def test_a_date_with_other_text_after_it_is_not_read_as_that_date(client):
    for word in ("2026-11-30garbage", "20261130", "2026-W49-1", "2026-99-99", "PLAN-2026-11-30x", "2026-11-30Tx",
                 "30 Novgarbage 2026"):
        assert "2026-11-30." not in get(client, f"/plans/{word}", 404)["detail"], word
    for word in ("2026-11-30T05:30", "2026-11-30T05:30:00Z", "2026-11-30T05:30:00+00:00", "30 Nov 2026", "30 November 2026"):
        assert get(client, f"/plans/{word}")["id"] == "PLAN-2026-11-30", word

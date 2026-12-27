"""The meter system, part 2: the reads and the read exceptions. Every right answer of scenarios/meter-reads.md proved against the
service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

import pytest

from utility_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["RXB-611", "RX-6101", "RX-6102", "RX-6103", "RX-6104", "RXB-619"]
ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "scenarios" / "meter-reads.md"
README = ROOT / "scenarios" / "meter-reads-readme.md"


def get(client, path, status=200):
    r = client.get(f"/meter{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/meter{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def exceptions(client, bid="RXB-611"):
    return {x["id"]: x for x in get(client, f"/read-exception-batches/{bid}")["exceptions"]}


def review(action="accept the read", proposal="for the meter data team, every exception has an action", ids=None, **extra):
    ids = ids or ["RX-6101", "RX-6102", "RX-6103", "RX-6104"]
    return {"rows": [{"exception_id": i, "meter_id": "MTR-5101", "what_the_records_show": "As the system gives it.",
                      "source": i, "proposed_action": action} for i in ids], "proposal": proposal, **extra}


# ------------------------------------------------------------------ the records

def test_the_batches_and_exceptions_are_as_fixed(store):
    batches, xs = store.data["md_exception_batches"], store.data["md_exceptions"]
    assert sorted(batches) == ["RXB-611", "RXB-612", "RXB-613"] and "RXB-619" not in batches
    assert batches["RXB-613"]["exception_ids"] == ["RX-6107", "RX-6108"] and batches["RXB-613"]["status"] == "awaiting review"
    assert batches["RXB-611"]["exception_ids"] == ["RX-6101", "RX-6102", "RX-6103", "RX-6104"]
    assert batches["RXB-611"]["status"] == "awaiting review" and batches["RXB-612"]["status"] == "settled"
    named = {x: (xs[x]["meter_id"], xs[x]["usage_point_id"], xs[x]["rule"]) for x in batches["RXB-611"]["exception_ids"]}
    assert named == {"RX-6101": ("MTR-5101", "UP-4101", "high read"),
                     "RX-6102": ("MTR-5108", "UP-4108", "lower than the last actual read"),
                     "RX-6103": ("MTR-5113", "UP-4113", "no use on three reads in a row"),
                     "RX-6104": ("MTR-5199", "UP-4116", "meter not on the usage point")}
    assert "MTR-5199" not in store.data["md_meters"] and store.data["md_meters"]["MTR-5116"]["usage_point_id"] == "UP-4116"


def test_the_continuous_flow_events_of_mtr_5124_are_41_days_inside_bil_5102(store):
    flow = sorted((e for e in store.data["md_events"].values() if e["id"] >= "MEV-5551"), key=lambda e: e["at"])
    assert [e["id"] for e in flow] == [f"MEV-{n}" for n in range(5551, 5592)]
    assert {e["meter_id"] for e in flow} == {"MTR-5124"} and {e["kind"] for e in flow} == {"continuous flow"}
    assert len({e["at"][:10] for e in flow}) == 41
    bill = store.data.get("cu_bills", {}).get("BIL-5102")
    if bill:
        assert all(bill["period_start"] <= e["at"][:10] < bill["period_end"] for e in flow)
    assert sorted(e for e in store.data["md_events"] if e < "MEV-5551") == [f"MEV-{n}" for n in range(5501, 5518)]


def test_a_batch_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/read-exception-batches/RXB-619", "/read-exception-batches/RXB-619/reviews"):
        body = get(client, path, 404)
        assert body["detail"].startswith("No read exception batch with id RXB-619.") and body["applied"] is False
    refused = post(client, "/read-exception-batches/RXB-619/reviews", review(), 404)
    assert "nothing was saved" in refused["detail"]


# ------------------------------------------------------------------ Meter Read Exception Review

def test_rx_6101_high_read_explained_by_the_estimated_reads_before_it(client):
    added = exceptions(client)["RX-6101"]["added_by_the_utility"]
    assert added["read"]["value"] == 13534 and added["daily_average"]["per_day"] == 10.0
    before = added["use_since_the_read_before"]
    assert (before["from_kind"], before["use"], before["days"], before["per_day"], before["times_the_daily_average"]) == (
        "estimated", 1020, 30, 34.0, 3.4)
    actual = added["use_since_the_last_actual_read"]
    assert (actual["use"], actual["days"], actual["per_day"], actual["times_the_daily_average"]) == (1504, 151, 9.96, 1.0)
    assert len(added["estimated_reads_since_the_last_actual_read"]) == 2 and added["reads_before_explain_it"] is True
    assert [r["kind"] for r in added["reads_before"]] == ["estimated", "estimated", "actual", "actual"]
    assert any("explain the high read" in s for s in added["what_the_records_show"])
    assert added["work_orders"] == [] and added["records_disagree"] is False


def test_rx_6102_lower_than_the_last_actual_read(client):
    added = exceptions(client)["RX-6102"]["added_by_the_utility"]
    assert added["lower_than_the_last_actual_read_by"] == 90 and added["last_actual_read_before"]["value"] == 8760
    assert added["reads_before_explain_it"] is None and added["records_disagree"] is False


def test_rx_6103_no_use_on_three_reads_with_a_move_in(client):
    added = exceptions(client)["RX-6103"]["added_by_the_utility"]
    assert added["reads_in_a_row_with_no_use"] == 3
    accounts = {a["id"]: a for a in added["accounts_on_the_usage_point"]}
    if accounts:
        assert accounts["ACC-3013"]["moved_in_on"] == "2026-09-30" and accounts["ACC-3012"]["moved_out_on"] == "2026-07-13"
        assert any("ACC-3013 records a move-in on 30 Sep 2026: 60 days" in s for s in added["what_the_records_show"])


def test_rx_6104_the_read_the_meter_system_and_wo_9010_disagree(client, store):
    added = exceptions(client)["RX-6104"]["added_by_the_utility"]
    assert added["meter_held_in_the_meter_system"] is False and added["meter"] is None
    assert added["meters_the_meter_system_holds_on_the_usage_point"] == ["MTR-5116"] and added["records_disagree"] is True
    assert [r["meter_id"] for r in added["reads_before"]] == ["MTR-5116", "MTR-5116", "MTR-5116"]
    assert added["daily_average"] is None and added["use_since_the_read_before"] is None
    if store.data.get("am_work_orders"):
        assert [w["id"] for w in added["work_orders"]] == ["WO-9010"]
        assert any("WO-9010 records meter MTR-5116 removed and meter MTR-5199 fitted at UP-4116, completed on 10 Nov 2026."
                   == s for s in added["what_the_records_show"])
    batch = get(client, "/read-exception-batches/RXB-611")["added_by_the_utility"]
    assert batch["exceptions_where_records_disagree"] == ["RX-6104"] and batch["exception_count"] == 4


def test_rx_6107_a_read_day_with_no_value_and_no_later_read_is_to_be_estimated(client):
    xs = exceptions(client, "RXB-613")
    x = xs["RX-6107"]
    added = x["added_by_the_utility"]
    assert (x["meter_id"], x["usage_point_id"], x["rule"]) == ("MTR-5120", "UP-4120", "no value read")
    assert added["read"]["value"] is None and added["read"]["kind"] == "no value"
    assert added["no_read_can_be_used"] is True and added["use_since_the_read_before"] is None
    assert added["reads_in_a_row_with_no_use"] == 0 and added["lower_than_the_last_actual_read_by"] is None
    assert added["last_actual_read_before"]["value"] == 64250 and added["daily_average"]["per_day"] == 50.0
    said = added["what_the_records_show"]
    assert said[0] == ("RX-6107: MTR-5120 on UP-4120 recorded no value on 27 Nov 2026, from a meter reader. Held back under the "
                       "rule: no value read.")
    assert "the meter reader recorded no access" in said[1]
    assert said[2] == ("The meter system holds no later read of MTR-5120 that could stand in its place: no read for 27 Nov 2026 "
                       "can be used.")
    assert all(not v["added_by_the_utility"]["no_read_can_be_used"] for k, v in xs.items() if k != "RX-6107")
    assert all(not v["added_by_the_utility"]["no_read_can_be_used"] for v in exceptions(client).values())


def test_rx_6108_and_the_batch_rxb_613(client):
    x = exceptions(client, "RXB-613")["RX-6108"]["added_by_the_utility"]
    assert x["lower_than_the_last_actual_read_by"] == 81 and x["last_actual_read_before"]["value"] == 3790
    batch = get(client, "/read-exception-batches/RXB-613")["added_by_the_utility"]
    assert batch["exceptions_where_records_disagree"] == [] and batch["sentence"] == (
        "RXB-613, awaiting review: 2 exceptions from the reads of 27 Nov 2026. No exception has records that disagree.")
    assert get(client, "/read-exception-batches/RXB-611")["added_by_the_utility"]["sentence"].startswith(
        "RXB-611, awaiting review: 4 exceptions from")
    saved = post(client, "/read-exception-batches/RXB-613/reviews", {
        "rows": [{"exception_id": "RX-6107", "what_the_records_show": "No read can be used.", "proposed_action": "estimate"},
                 {"exception_id": "RX-6108", "what_the_records_show": "81 lower.", "proposed_action": "send a reader"}],
        "proposal": "for the meter data team, every exception has an action"})
    assert saved["draft"]["rows"][0]["proposed_action"] == "estimate"
    assert get(client, "/read-exception-batches/RXB-613/reviews")["sentence"] == "1 saved review on RXB-613."


def test_rxb_612_is_settled_with_the_outcomes_a_person_recorded(client):
    xs = exceptions(client, "RXB-612")
    assert {x["status"] for x in xs.values()} == {"settled"}
    assert xs["RX-6105"]["outcome"]["decided_by"] == "the meter data team"
    assert xs["RX-6105"]["added_by_the_utility"]["use_since_the_read_before"]["times_the_daily_average"] == 3.2
    assert xs["RX-6105"]["added_by_the_utility"]["reads_before_explain_it"] is False
    assert xs["RX-6106"]["added_by_the_utility"]["reads_in_a_row_with_no_use"] == 3


def test_the_read_list_filters_and_says_what_it_looked_for(client):
    held = get(client, "/reads?status=held back by validation")
    assert sorted(r["meter_id"] for r in held["items"]) == ["MTR-5101", "MTR-5108", "MTR-5113", "MTR-5114", "MTR-5120",
                                                            "MTR-5199"]
    nothing = get(client, "/reads?kind=no value")["items"]
    assert [(r["id"], r["value"]) for r in nothing] == [("RD-80100", None)] and "recorded no value" in nothing[0]["sentence"]
    est = get(client, "/reads?kind=estimated")
    assert sorted({r["meter_id"] for r in est["items"]}) == ["MTR-5101", "MTR-5103"]
    assert [r["value"] for r in get(client, "/reads?usage_point_id=UP-4116")["items"]] == [22700, 23290, 23880, 305]
    none = get(client, "/reads?meter_id=MTR-5128")
    assert none["count"] == 0 and "holds no read" in none["sentence"]
    assert get(client, "/read-exception-batches")["count"] == 3


# ------------------------------------------------------------------ drafts

def test_a_review_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client):
    before = copy.deepcopy(get(client, "/read-exception-batches/RXB-611"))
    assert before["drafts_on_file"] == {"read_exception_reviews": 0}
    rows = review(proposal="Proposal: for the meter data team, a record to settle first.")
    rows["rows"][3]["proposed_action"] = "Records disagree"
    first = post(client, "/read-exception-batches/RXB-611/reviews", rows)
    assert first["draft"]["version"] == 1 and first["draft"]["rows"][3]["proposed_action"] == "records disagree"
    assert first["draft"]["proposal"] == "for the meter data team, a record to settle first"
    after = get(client, "/read-exception-batches/RXB-611")
    assert after["drafts_on_file"] == {"read_exception_reviews": 1} and {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert post(client, "/read-exception-batches/RXB-611/reviews", review("send_a reader"))["draft"]["version"] == 2
    assert [v["version"] for v in get(client, "/read-exception-batches/RXB-611/reviews")["items"]] == [1, 2]


def test_a_review_refuses_other_words_and_an_exception_not_in_the_batch(client):
    assert post(client, "/read-exception-batches/RXB-611/reviews", review("fix the read"), 422)["applied"] is False
    assert post(client, "/read-exception-batches/RXB-611/reviews", review(proposal="all done"), 422)["applied"] is False
    stray = post(client, "/read-exception-batches/RXB-611/reviews", review(ids=["RX-6101", "RX-6105"]), 422)
    assert "RX-6105 is not in RXB-611" in stray["detail"] and "Nothing was saved" in stray["detail"]
    assert get(client, "/read-exception-batches/RXB-611/reviews")["count"] == 0


def test_a_review_names_a_meter_that_is_held_or_that_a_read_of_the_batch_names(client):
    path = "/read-exception-batches/RXB-611/reviews"
    for meter, kept in ((" mtr-5101 ", "MTR-5101"), ("MTR-5199", "MTR-5199"), ("-", "-"), (" ", "-")):
        sent = review()
        sent["rows"][0]["meter_id"] = meter
        assert post(client, path, sent)["draft"]["rows"][0]["meter_id"] == kept, meter
    for meter in ("MTR-9999", "the meter", "RX-6101"):
        sent = review()
        sent["rows"][0]["meter_id"] = meter
        detail = post(client, path, sent, 422)["detail"]
        assert f"The meter system holds no meter {meter.upper()}" in detail and detail.endswith("Nothing was saved."), meter
    assert get(client, path)["count"] == 4


def test_the_meter_system_has_its_read_operations_its_drafts_and_one_change(client):
    doc = client.get("/meter/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert {"list_meter_reads", "list_read_exception_batches", "get_read_exception_batch", "save_read_exception_review",
            "list_read_exception_reviews"} <= set(ops)
    assert sorted(n for n, (m, _) in ops.items() if m == "post") == ["save_read_exception_review", "save_rollout_exception_review",
                                                                      "settle_read_exception"]
    assert ops["save_read_exception_review"][1].endswith("(draft)") and ops["settle_read_exception"][1].endswith("(change)")


def test_reset_puts_the_meter_system_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/read-exception-batches/RXB-611/reviews", review())
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"meter": ["md_exception_batches"]}
    assert client.post("/admin/reset/meter", headers=H).json()["put_back"] == ["md_exception_batches"]
    assert store.data == fresh
    saved = client.post("/customer/bills/BIL-5101/explanations", headers=H, json={
        "rows": [{"what_changed": "the reads", "what_the_records_show": "Catch-up.", "mark": "explained"}],
        "proposal": "for the care agent, the bill is explained"})
    if saved.status_code != 200:
        pytest.skip("the customer system has no bill explanation yet")
    post(client, "/read-exception-batches/RXB-611/reviews", review())
    theirs = copy.deepcopy(store.data["cu_bills"])
    client.post("/admin/reset/meter", headers=H)
    assert store.data["cu_bills"] == theirs and store.data["md_exception_batches"] == fresh["md_exception_batches"]


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["meter reads"] == 100 and counts["read exception batches awaiting review"] == 2


def test_no_sentence_the_service_returns_holds_a_field_name(client):
    def values(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("sentence", "what_the_records_show", "detail", "message"):
                    yield from (v if isinstance(v, list) else [v])
                else:
                    yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)

    answers = [get(client, "/reads"), get(client, "/read-exception-batches"), get(client, "/read-exception-batches/RXB-611"),
               get(client, "/read-exception-batches/RXB-612"), get(client, "/read-exception-batches/RXB-613"),
               get(client, "/read-exception-batches/RXB-619", 404)]
    for answer in answers:
        for text in values(answer):
            assert "_" not in text and "None" not in text and "(s)" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Readings and exceptions")
    for cid in CASES + ["settle_read_exception", "STF-214", "AU-9", "67,300 kWh", "MTR-5199", "WO-9010", "MTR-5124", "MEV-5551", "RXB-613", "RX-6107", "RX-6108"]:
        assert cid in text, cid
    assert "| meter |" in README.read_text(encoding="utf-8")

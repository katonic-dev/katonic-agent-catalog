"""The meter system: every right answer of scenarios/meter.md proved against the service."""
from pathlib import Path

from utility_demo.seed import build_all
from utility_demo.seed_common import at
from utility_demo.seed_network import USAGE_POINTS
from conftest import H, TODAY
from datetime import date

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "meter.md"


def get(client, path, status=200):
    r = client.get(f"/meter{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_one_meter_for_each_usage_point_of_the_network(client):
    meters = get(client, "/meters")
    assert meters["count"] == 28
    assert {m["id"]: m["usage_point_id"] for m in meters["items"]} == {row[5]: row[0] for row in USAGE_POINTS}
    assert [m["id"] for m in get(client, "/meters?service=water")["items"]] == ["MTR-5121", "MTR-5122", "MTR-5123", "MTR-5124", "MTR-5127"]
    assert [m["id"] for m in get(client, "/meters?usage_point_id=UP-4116")["items"]] == ["MTR-5116"]
    none = get(client, "/meters?usage_point_id=UP-4199")
    assert none["count"] == 0 and "holds no meter" in none["sentence"]


def test_a_meter_read_gives_its_usage_point_and_every_event(client):
    m = get(client, "/meters/MTR-5101")
    assert m["id"] == "MTR-5101" and m["usage_point_id"] == "UP-4101" and m["service"] == "electricity"
    assert [(e["kind"], e["at"]) for e in m["events"]] == [
        ("last gasp", at(TODAY_D, 3, "16:20")), ("power restored", at(TODAY_D, 3, "18:05")), ("last gasp", at(TODAY_D, 0, "06:52"))]
    assert m["added_by_the_utility"]["usage_point"]["premises"] == "4 Mill Cross Road, Marlow Reach"
    assert m["added_by_the_utility"]["last_event"]["id"] == "MEV-5501"


def test_a_meter_that_sent_nothing_is_not_read_as_no_supply(client):
    m = get(client, "/meters/MTR-5105")
    assert m["events"] == [] and m["added_by_the_utility"]["event_count"] == 0
    assert "says nothing either way" in m["added_by_the_utility"]["sentence"]


def test_mtr_5116_stays_on_up_4116_and_mtr_5199_is_not_held(client):
    assert get(client, "/meters/MTR-5116")["usage_point_id"] == "UP-4116"
    body = get(client, "/meters/MTR-5199", 404)
    assert "MTR-5199" in body["detail"]


def test_the_events_of_the_cases(client):
    want = {"MEV-5501": ("MTR-5101", "last gasp", "06:52"), "MEV-5502": ("MTR-5103", "last gasp", "06:52"),
            "MEV-5503": ("MTR-5106", "last gasp", "06:52"), "MEV-5504": ("MTR-5109", "last gasp", "05:38"),
            "MEV-5505": ("MTR-5111", "power present", "05:50"), "MEV-5506": ("MTR-5115", "power present", "08:15")}
    events = {e["id"]: e for e in get(client, "/events")["items"]}
    for eid, (meter, kind, hm) in want.items():
        assert (events[eid]["meter_id"], events[eid]["kind"], events[eid]["at"]) == (meter, kind, at(TODAY_D, 0, hm))
    flow = get(client, "/events?kind=continuous flow")["items"]
    assert [e["meter_id"] for e in flow if e["id"] < "MEV-5551"] == ["MTR-5123"] and all(e["meter_id"] in ("MTR-5121", "MTR-5122", "MTR-5123",
                                                                                  "MTR-5124", "MTR-5127") for e in flow)


def test_the_event_list_filters_and_says_what_it_looked_for(client):
    since = get(client, f"/events?since={TODAY}T05:55")
    assert [e["id"] for e in since["items"]] == ["MEV-5501", "MEV-5502", "MEV-5503", "MEV-5506"]
    assert [e["id"] for e in get(client, "/events?usage_point_id=UP-4111")["items"]] == ["MEV-5505"]
    assert get(client, "/events?meter_id=MTR-5115&kind=power_restored")["count"] == 1
    none = get(client, "/events?meter_id=MTR-5128")
    assert none["count"] == 0 and "holds no event" in none["sentence"]
    assert "not of the form" in get(client, "/events?since=soon", 422)["detail"]


def test_the_first_time_is_read_in_its_one_form_or_refused(client):
    for bad in ("20261130", "2026-W49-1", "2026-11-30 06:00", "2026-11-30T06:52%2B10:00", "2026-11-30T06:52Z", "2026-11-30T06", "2026-02-30T06:00"):
        detail = get(client, f"/events?since={bad}", 422)["detail"]
        assert "is not of the form YYYY-MM-DDTHH:MM" in detail and detail.endswith("Nothing was listed."), bad
    assert get(client, f"/events?since={TODAY}T06:00")["count"] == 4
    whole_day = get(client, f"/events?since={TODAY}")
    assert whole_day["count"] == 6 and "from 30 Nov 2026 at 00:00" in whole_day["sentence"]


def test_the_system_and_its_pages_name_both_of_its_drafts_and_its_change(client):
    doc = client.get("/meter/openapi.json").json()
    posts = [op["operationId"] for item in doc["paths"].values() for m, op in item.items() if m == "post"]
    assert sorted(posts) == ["save_read_exception_review", "save_rollout_exception_review", "settle_read_exception"]
    for text in (doc["info"]["description"], SCENARIOS.read_text(encoding="utf-8"),
                 (SCENARIOS.parent / "meter-readme.md").read_text(encoding="utf-8")):
        assert all(p in text for p in posts)
    for page in SCENARIOS.parent.glob("meter*.md"):
        assert "only POST" not in page.read_text(encoding="utf-8"), page.name


def test_the_meters_and_events_part_only_reads(client, store):
    fresh = build_all(TODAY_D)
    doc = client.get("/meter/openapi.json").json()
    ops = {op["operationId"]: m for item in doc["paths"].values() for m, op in item.items()}
    assert {"get_meter", "list_meters", "list_meter_events"} <= set(ops)
    posts = ("save_read_exception_review", "save_rollout_exception_review", "settle_read_exception")
    assert all(m == "get" for op, m in ops.items() if op not in posts)
    assert all(ops[op] == "post" for op in posts) and len(ops) == 14
    get(client, "/meters/MTR-5101")
    assert store.data["md_meters"] == fresh["md_meters"]


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["meters"] == 28 and counts["meter events"] == 58


def test_the_scenarios_file_holds_every_meter_case():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Meter data (system: meter)")
    for ident in ("MTR-5101", "MTR-5105", "MTR-5111", "MTR-5115", "MTR-5116", "MTR-5199", "MEV-5501", "MEV-5506"):
        assert ident in text, ident

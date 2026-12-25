"""The assets system, part 3: vegetation patrols and the vegetation rules. Every right answer of
scenarios/assets-vegetation.md proved against the service, and every refusal."""
from pathlib import Path

import pytest

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assets-vegetation.md"
CASES = ["VGP-2101", "VGP-2102", "VGP-2103", "VGP-2104", "VGP-2199"]


def get(client, path, status=200):
    r = client.get(f"/assets{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/assets{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, pid):
    return get(client, f"/vegetation-patrols/{pid}")["added_by_the_utility"]


def body(spans, proposal="for the vegetation manager, the cutting list is ready", mark="priority 3"):
    return {"rows": [{"rank": "-", "span_id": s, "what_the_records_show": "Shows.", "rule": "VG-4", "source": "VGP-2101", "mark": mark}
                     for s in spans], "proposal": proposal}


def test_the_list_and_a_filter_by_feeder(client):
    every = get(client, "/vegetation-patrols")
    assert [p["id"] for p in every["items"]] == CASES[:4]
    assert all(p["drafts_on_file"] == {"cutting_lists": 0} and "added_by_the_utility" not in p for p in every["items"])
    assert [p["id"] for p in get(client, "/vegetation-patrols?feeder_id=FDR-121")["items"]] == ["VGP-2103"]
    assert get(client, "/vegetation-patrols?feeder_id=FDR-999")["count"] == 0


@pytest.mark.parametrize("pid, standings, order", [
    ("VGP-2101", {"SPN-1311": "no cut needed", "SPN-1312": "priority 3", "SPN-1313": "priority 3", "SPN-1314": "no cut needed"},
     "The cutting order: 1 SPN-1312; 2 SPN-1313."),
    ("VGP-2102", {"SPN-1111": "priority 1", "SPN-1112": "priority 1", "SPN-1113": "priority 2", "SPN-1114": "no cut needed"},
     "The cutting order: 1 SPN-1111; 2 SPN-1112; 3 SPN-1113."),
    ("VGP-2103", {"SPN-1211": "priority 1", "SPN-1212": "priority 2", "SPN-1213": "priority 2", "SPN-1214": "priority 3"},
     "The cutting order: 1 SPN-1211; 2 SPN-1212; 3 SPN-1213; 4 SPN-1214."),
    ("VGP-2104", {"SPN-1221": "priority 2", "SPN-1222": "cannot be told", "SPN-1223": "no cut needed"},
     "The cutting order: 1 SPN-1221.")])
def test_each_patrol_is_measured_and_ranked_as_the_scenarios_say(client, pid, standings, order):
    w = worked(client, pid)
    assert w["standing_by_span"] == standings and w["cutting_order_sentence"] == order
    assert w["cutting_order_sentence"] in SCENARIOS.read_text(encoding="utf-8")


def test_the_boundaries_of_the_bands(client):
    rules = {m["span_id"]: m["rule"] for p in ("VGP-2101", "VGP-2102") for m in worked(client, p)["span_measures"]}
    assert rules["SPN-1112"] == "VG-1" and rules["SPN-1312"] == "VG-4" and rules["SPN-1114"] == "VG-5"


def test_the_faults_are_counted_over_24_months(client):
    w = worked(client, "VGP-2103")
    assert w["faults_counted_from"] == "30 Nov 2024"
    by = {m["span_id"]: m["faults"] for m in w["span_measures"]}
    assert by["SPN-1211"]["counted"] == ["VFT-3101", "VFT-3102"] and by["SPN-1213"]["not_counted"] == ["VFT-3103"]
    assert by["SPN-1214"]["faults_in_24_months"] == 1


def test_a_span_not_measured_has_no_rank(client):
    w = worked(client, "VGP-2104")
    last = w["span_measures"][-1]
    assert last["span_id"] == "SPN-1222" and last["rank"] is None and last["rule"] == "VG-6"
    assert w["spans_not_measured"] == ["SPN-1222"]


def test_a_patrol_not_held(client):
    r = get(client, "/vegetation-patrols/VGP-2199", status=404)
    assert "No vegetation patrol with id VGP-2199" in r["detail"]
    post(client, "/vegetation-patrols/VGP-2199/cutting-lists", body(["SPN-1311"]), status=404)


def test_a_cutting_list_is_a_draft_with_versions_and_the_patrol_is_unchanged(client):
    spans = ["SPN-1311", "SPN-1312", "SPN-1313", "SPN-1314"]
    before = get(client, "/vegetation-patrols/VGP-2101")
    first = post(client, "/vegetation-patrols/VGP-2101/cutting-lists", body(spans, proposal="Proposal: for the vegetation manager, the cutting list is ready."))
    second = post(client, "/vegetation-patrols/VGP-2101/cutting-lists", body(spans))
    assert first["applied"] is True and first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert first["draft"]["proposal"] == "for the vegetation manager, the cutting list is ready"
    assert get(client, "/vegetation-patrols/VGP-2101/cutting-lists")["count"] == 2
    after = get(client, "/vegetation-patrols/VGP-2101")
    assert after["drafts_on_file"] == {"cutting_lists": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bad", [
    body(["SPN-1311", "SPN-1312", "SPN-1313"]),
    body(["SPN-1311", "SPN-1312", "SPN-1313", "SPN-1313"]),
    body(["SPN-1311", "SPN-1312", "SPN-1313", "SPN-1314"], mark="urgent"),
    body(["SPN-1311", "SPN-1312", "SPN-1313", "SPN-1314"], proposal="cut everything"),
    {"rows": [], "proposal": "for the vegetation manager, the cutting list is ready"}])
def test_a_cutting_list_that_does_not_fit_the_patrol_is_refused(client, bad):
    post(client, "/vegetation-patrols/VGP-2101/cutting-lists", bad, status=422)
    assert get(client, "/vegetation-patrols/VGP-2101/cutting-lists")["count"] == 0


def test_every_case_is_on_the_scenarios_page():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert all(c in text for c in CASES)


def test_a_cutting_list_names_a_rule_that_exists_and_keeps_the_ids_as_the_record_holds_them(client):
    spans = ["SPN-1311", "SPN-1312", "SPN-1313", "SPN-1314"]
    sent = body([x.lower() for x in spans])
    for r in sent["rows"]:
        r["rule"] = " vg-5 "
    saved = post(client, "/vegetation-patrols/VGP-2101/cutting-lists", sent)["draft"]["rows"]
    assert [r["span_id"] for r in saved] == spans and {r["rule"] for r in saved} == {"VG-5"}
    sent["rows"][0]["rule"] = "VG-9"
    detail = post(client, "/vegetation-patrols/VGP-2101/cutting-lists", sent, status=422)["detail"]
    assert detail == "The cutting list names VG-9, which is not a vegetation rule. Use VG-1 to VG-6. Nothing was saved."
    assert get(client, "/vegetation-patrols/VGP-2101/cutting-lists")["count"] == 1

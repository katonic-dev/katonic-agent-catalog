"""The QMS gauge calibrations: every read of the calibration sections of scenarios/qms-5-gauges.md, proved against the
service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Gauge Calibration Failure Impact

def impact(client, cid):
    return get(client, f"/calibrations/{cid}/check")["added_by_the_company"]


def marks(client, cid):
    return {r["item"]: r["standing"] for r in impact(client, cid)["check_rows"]}


def test_a_failure_traces_every_inspection_since_the_last_good_calibration(client):
    m = marks(client, "GCR-7401")
    assert m == {"calibration": "failed", "last good calibration": "recorded", "inspection INS-7411": "passed",
                 "inspection INS-7412": "passed", "inspection INS-7413": "rejected", "lot LOT-7411": "shipped",
                 "lot LOT-7412": "in stock"}, "INS-7410 is before the last good calibration and LOT-7413 was rejected"
    lot = {r["item"]: r for r in impact(client, "GCR-7401")["check_rows"]}["lot LOT-7411"]
    assert lot["facts"] == {"quantity": 40, "shipped": 40} and "CUS-5101" in lot["sentence"] and "CUS-5102" in lot["sentence"]
    assert impact(client, "GCR-7401")["proposal_the_rules_give"] == "for the quality engineer, shipped units to assess"


def test_lots_only_in_stock_and_nothing_to_trace(client):
    assert impact(client, "GCR-7402")["proposal_the_rules_give"] == "for the quality engineer, lots in stock to assess"
    assert marks(client, "GCR-7403") == {"calibration": "failed", "last good calibration": "recorded", "inspections": "none"}
    assert impact(client, "GCR-7403")["proposal_the_rules_give"] == "for the quality engineer, nothing to trace"


def test_no_good_calibration_held_cannot_be_told(client):
    assert marks(client, "GCR-7404") == {"calibration": "failed", "last good calibration": "cannot tell"}
    assert impact(client, "GCR-7404")["proposal_the_rules_give"] == "for the quality engineer, cannot tell: records missing"


def test_an_inspection_on_the_day_of_the_last_good_calibration_counts(client):
    rows = {r["item"]: r for r in impact(client, "GCR-7405")["check_rows"]}
    assert rows["inspection INS-7451"]["facts"]["on"] == rows["last good calibration"]["facts"]["since"]
    assert rows["lot LOT-7451"]["standing"] == "partly shipped" and rows["lot LOT-7451"]["facts"]["shipped"] == 8


def test_a_lot_not_held_cannot_be_told(client):
    assert marks(client, "GCR-7406")["lot LOT-7469"] == "cannot tell"
    assert marks(client, "GCR-7391") == {"calibration": "passed"}


def test_the_rules_the_records_and_a_calibration_not_held(client):
    assert [r["id"] for r in get(client, "/gi-rules")["items"]] == ["GI-1", "GI-2", "GI-3", "GI-4", "GI-5"]
    assert get(client, "/inspections?gauge_id=GAU-311")["count"] == 4
    assert get(client, "/lots")["count"] == 8
    assert get(client, "/calibrations/GCR-7401")["gauge_id"] == "GAU-311"
    missing = get(client, "/calibrations/GCR-7499/check", 404)
    assert missing["detail"].startswith("No calibration with id GCR-7499.") and "nothing was saved" in missing["detail"]


def test_a_failed_calibration_arrives_from_gcr_7470(client):
    r = client.post("/admin/simulate/gauge-calibration-failed", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "GCR-7470"
    assert marks(client, "GCR-7470")["lot LOT-7421"] == "in stock"


def test_a_saved_review_is_a_draft_and_changes_nothing(client):
    before = get(client, "/calibrations/GCR-7401/check")
    body = {"rows": [{"point": "lot LOT-7411", "what_the_records_show": "40 shipped", "mark": "shipped"}],
            "proposal": "Proposal: for the quality engineer, shipped units to assess."}
    saved = client.post("/qms/calibrations/GCR-7401/gauge-impacts", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/calibrations/GCR-7401/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"gauge_impacts": 1}
    refused = client.post("/qms/calibrations/GCR-7401/gauge-impacts", json={**body, "proposal": "recall it"}, headers=H)
    assert refused.status_code == 422


def test_the_inspections_of_a_gauge_are_found_however_its_id_is_written(client):
    held = get(client, "/inspections?gauge_id=GAU-312")
    assert held["count"] == 1
    assert get(client, "/inspections?gauge_id=gau-312") == get(client, "/inspections?gauge_id=%20GAU-312%20") == held
    assert get(client, "/inspections?gauge_id=")["count"] == get(client, "/inspections")["count"]

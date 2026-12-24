"""The QMS's reports caused by supplier material: every read of the supplier notice sections of scenarios/qms-9-notices.md,
proved against the service, the arrival, and the 404 of an id not held or of a report with no supplier."""
import json

from conftest import H

from manufacturer_demo.events import simulate


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Supplier Non-Conformance Notice Draft

def notice(client, nid):
    return get(client, f"/supplier-non-conformances/{nid}/check")["added_by_the_company"]


def marks(client, nid):
    return {r["item"]: r["standing"] for r in notice(client, nid)["check_rows"]}


def test_a_report_with_every_piece_of_evidence_is_ready(client):
    n = notice(client, "NCR-7821")
    assert set(marks(client, "NCR-7821").values()) == {"listed"}
    rows = {r["item"]: r for r in n["check_rows"]}
    assert rows["cost"]["facts"]["total"] == "359.00" and rows["request"]["facts"]["answer_by"] == "2026-12-14"
    assert n["proposal_the_rules_give"] == "for the supplier quality engineer, notice ready to send"


def test_no_cost_and_no_supplier_lot_are_missing(client):
    assert marks(client, "NCR-7822")["cost"] == "missing"
    assert marks(client, "NCR-7823")["lot"] == "missing"
    assert notice(client, "NCR-7823")["proposal_the_rules_give"] == (
        "for the supplier quality engineer, evidence missing before the notice")


def test_another_supplier_with_two_costs(client):
    n = notice(client, "NCR-7824")
    assert n["headline"].startswith("Notice of non-conformance NCR-7824 to SUP-3102 Pellbrook Bearings")
    assert {r["item"]: r for r in n["check_rows"]}["measurements"]["facts"]["outside"] == ["INS-7824-1"]


def test_the_rules_the_costs_and_reports_not_answered_here(client):
    assert [r["id"] for r in get(client, "/sn-rules")["items"]] == ["SN-1", "SN-2", "SN-3", "SN-4", "SN-5"]
    assert get(client, "/non-conformance-costs")["count"] == 5
    assert get(client, "/supplier-non-conformances/NCR-7821")["supplier_id"] == "SUP-3105"
    get(client, "/supplier-non-conformances/NCR-8101/check", 404)
    missing = get(client, "/supplier-non-conformances/NCR-7899/check", 404)
    assert missing["detail"].startswith("No non-conformance report caused by supplier material with id NCR-7899.")


def test_a_report_caused_by_supplier_material_arrives_from_ncr_7870(client):
    r = client.post("/admin/simulate/supplier-non-conformance-raised", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "NCR-7870"
    assert set(marks(client, "NCR-7870").values()) == {"listed"}


def test_a_saved_notice_is_a_draft_and_hidden_from_the_review(client):
    before = get(client, "/supplier-non-conformances/NCR-7821/check")
    body = {"rows": [{"point": "cost", "what_the_records_show": "total GBP 359.00", "mark": "listed"}],
            "proposal": "Proposal: for the supplier quality engineer, notice ready to send."}
    saved = client.post("/qms/supplier-non-conformances/NCR-7821/supplier-notices", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/supplier-non-conformances/NCR-7821/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"supplier_notices": 1}
    review = get(client, "/non-conformances/NCR-7821/check")
    listed = next(x for x in get(client, "/non-conformances?status=open")["items"] if x["id"] == "NCR-7821")
    assert "notice_drafts" not in review and "notice_drafts" not in listed
    assert get(client, "/non-conformances/NCR-7821")["status"] == "open"
    refused = client.post("/qms/supplier-non-conformances/NCR-7821/supplier-notices", json={**body, "proposal": "send it"},
                          headers=H)
    assert refused.status_code == 422


def test_the_review_and_the_notice_agree_on_the_measurement(client):
    client.post("/admin/simulate/supplier-non-conformance-raised", headers=H)
    for nid in ("NCR-7821", "NCR-7870"):
        row = get(client, f"/non-conformances/{nid}/check")["added_by_the_company"]["check_rows"][0]
        assert row["standing"] == "outside" and row["facts"]["gauge_in_calibration"] is True, nid
        listed = {r["item"]: r for r in get(client, f"/supplier-non-conformances/{nid}/check")["added_by_the_company"]["check_rows"]}
        assert listed["measurements"]["facts"]["outside"] == [row["source"]], nid


def test_an_arriving_report_never_replaces_a_held_one(store):
    held = json.loads(json.dumps(store.data["qms_ncrs"]))
    made = [simulate(store, "supplier-non-conformance-raised")["item_id"] for _ in range(310)]
    made += [simulate(store, "non-conformance-raised")["item_id"] for _ in range(3)]
    assert len(set(made)) == 313 and not set(made) & (set(held) | {"NCR-7899", "NCR-8199"})
    assert {k: store.data["qms_ncrs"][k] for k in held} == held

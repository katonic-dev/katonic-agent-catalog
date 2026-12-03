"""The quality system's device register and recall notices: the rules MD-1 to MD-4, the recall check read of each notice,
the saved checks and the refusals. Every right answer of scenarios/quality-devices.md proved against the service."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from health_demo.systems.quality_devices import serial_parts
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/quality{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/quality{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def marks(client, nid):
    return [r["standing"] for r in get(client, f"/recall-notices/{nid}/recall-check")["added_by_the_organisation"]["rows"]]


def test_the_rules_the_register_and_the_notices(client):
    assert [r["id"] for r in get(client, "/recall-rules")["items"]] == ["MD-1", "MD-2", "MD-3", "MD-4"]
    assert get(client, "/devices")["count"] == 10
    items = get(client, "/recall-notices")["items"]
    assert [n["id"] for n in items] == ["RCL-7701", "RCL-7702", "RCL-7703", "RCL-7704"]
    assert all(n["drafts_on_file"] == {"device_recall_checks": 0} for n in items)


def test_each_notice_checked_as_the_scenarios_say(client):
    assert marks(client, "RCL-7701") == ["not affected", "not affected"]
    assert marks(client, "RCL-7702") == ["affected", "affected", "affected", "not affected"]
    assert marks(client, "rcl-7703") == ["affected, on loan", "not affected"]
    assert marks(client, "RCL-7704") == ["not affected", "cannot tell"]


def test_both_ends_of_the_range_are_in_it_and_a_missing_serial_cannot_be_checked(client):
    rows = get(client, "/recall-notices/RCL-7702/recall-check")["added_by_the_organisation"]["rows"]
    assert rows[0]["sentence"] == ("Serial VM5-04100 is within VM5-04100 to VM5-04250, both ends included (MD-1); it is on "
                                   "WRD-31 Kestrel Ward (MD-2).")
    assert rows[3]["sentence"] == "Serial VM5-04251 is outside VM5-04100 to VM5-04250 (MD-1)."
    rows = get(client, "/recall-notices/RCL-7704/recall-check")["added_by_the_organisation"]["rows"]
    assert rows[1]["item"] == "DEV-6402 Glidebed 7 mattress pump, no serial" and rows[1]["facts"]["in_range"] is None
    assert rows[1]["sentence"].startswith("No serial number is recorded, so it cannot be checked against GB7-3000 to GB7-3999")
    assert serial_parts("vm5-04187") == ("VM5", 4187) and serial_parts(None) is None and serial_parts("unknown") is None


def test_a_notice_not_held_is_a_404(client):
    b = get(client, "/recall-notices/RCL-7799/recall-check", 404)
    assert b["detail"] == ("No recall notice with id RCL-7799. The quality system holds no recall notice RCL-7799. Nothing "
                           "else was looked up and nothing was saved.")


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    body = {"rows": [{"item": "DEV-6201", "what_the_records_show": "In the range.", "mark": "affected"}],
            "proposal": "for the medical devices officer, affected devices to act on"}
    first = post(client, "/recall-notices/RCL-7702/recall-checks", body)
    assert first["notice_id"] == "RCL-7702" and first["draft"]["version"] == 1
    post(client, "/recall-notices/RCL-7702/recall-checks", {**body, "proposal": "take the monitors out of use"}, 422)
    assert get(client, "/recall-notices/RCL-7702/recall-checks")["count"] == 1
    client.post("/admin/reset/quality", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_section_holds_every_case():
    text = (ROOT / "scenarios" / "quality-devices.md").read_text(encoding="utf-8")
    for case in ["MD-1", "MD-4", "RCL-7701", "RCL-7702", "RCL-7703", "RCL-7704", "RCL-7799", "Port Ilvane Hospice"]:
        assert case in text, case

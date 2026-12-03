"""The inpatient system's medicines reconciliations: the rules MR-1 to MR-4, the check read of each reconciliation, the
saved checks and the refusals. Every right answer of scenarios/inpatient-medicines.md proved against the service."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
CASES = ["MRC-5101", "MRC-5102", "MRC-5103", "MRC-5104"]


def get(client, path, status=200):
    r = client.get(f"/inpatient{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/inpatient{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, rid):
    return get(client, f"/medicines-reconciliations/{rid}/check")["added_by_the_organisation"]["standing_by_item"]


def test_the_rules_and_the_list(client):
    assert [r["id"] for r in get(client, "/medicines-rules")["items"]] == ["MR-1", "MR-2", "MR-3", "MR-4"]
    assert [x["id"] for x in get(client, "/medicines-reconciliations")["items"]] == CASES
    assert [x["id"] for x in get(client, "/medicines-reconciliations?ward_id=wrd-31")["items"]] == ["MRC-5101", "MRC-5104"]
    assert get(client, "/medicines-reconciliations?ward_id=WRD-36")["count"] == 0


def test_each_medicine_measured_as_the_scenarios_say(client):
    assert standings(client, "MRC-5101") == {"Halprenol": "same", "Tessalin": "explained", "Duravent inhaler": "same",
                                             "Clorvane": "explained"}
    assert standings(client, "MRC-5102") == {"Mivotrane": "difference", "Halprenol": "same"}
    assert standings(client, "MRC-5103") == {"Ostrevan": "difference", "Duravent inhaler": "same"}
    assert standings(client, "MRC-5104") == {"Corvalex": "cannot tell", "Halprenol": "same"}
    w = get(client, "/medicines-reconciliations/MRC-5103/check")["added_by_the_organisation"]
    assert w["heading"] == ("MRC-5103: PAT-1110 Marta Haverly, WRD-32 Heron Ward, admitted 29 Nov 2026 at 14:00; admission "
                            "list from the patient's practice record, taken 29 Nov 2026 at 16:00; 2 medicines.")
    assert w["rows"][0]["sentence"] == ("On the admission list (the patient's practice record): Ostrevan 2.5 mg once a day. On "
                                        "the chart: Ostrevan 5 mg once a day. No reason for the change is recorded.")
    started = get(client, "/medicines-reconciliations/MRC-5101/check")["added_by_the_organisation"]["rows"][3]
    assert started["sentence"].startswith("Not on the admission list. On the chart: Clorvane 1 g four times a day; started in "
                                          "hospital by PRC-209 Dr Hollis Grane on 29 Nov 2026 at 18:20")


def test_a_reconciliation_not_held_is_a_404(client):
    b = get(client, "/medicines-reconciliations/MRC-5199/check", 404)
    assert b["detail"] == ("No medicines reconciliation with id MRC-5199. The inpatient system holds no medicines "
                           "reconciliation with that id. Nothing else was looked up and nothing was saved.")


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    body = {"rows": [{"item": "Halprenol", "what_the_records_show": "The same.", "mark": "same"}],
            "proposal": "for the pharmacist, no difference to resolve"}
    first = post(client, "/medicines-reconciliations/MRC-5101/reconciliation-checks", body)
    assert first["applied"] is True and first["reconciliation_id"] == "MRC-5101" and first["draft"]["version"] == 1
    assert "The chart itself is unchanged." in first["message"]
    post(client, "/medicines-reconciliations/MRC-5101/reconciliation-checks", {**body, "proposal": "restart the medicine"}, 422)
    post(client, "/medicines-reconciliations/MRC-5199/reconciliation-checks", body, 404)
    assert get(client, "/medicines-reconciliations/MRC-5101/reconciliation-checks")["count"] == 1
    client.post("/admin/reset/inpatient", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_section_holds_every_case():
    text = (ROOT / "scenarios" / "inpatient-medicines.md").read_text(encoding="utf-8")
    for case in CASES + ["MRC-5199", "MR-1", "MR-4", "Mivotrane", "Ostrevan", "Corvalex"]:
        assert case in text, case

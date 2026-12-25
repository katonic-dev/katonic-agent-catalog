"""The quality system's complaints: the procedure CH-1 to CH-5, the acknowledgement read of each complaint with its dates
and consent measured and its text cut into sentences, the saved acknowledgements and the refusals. Every right answer of
scenarios/quality-complaints.md that the system gives, proved against the service."""
import re
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from health_demo.app import create_app
from health_demo.seed import build_all
from health_demo.systems.quality_complaints import sentences_of
from conftest import H, TODAY, make_env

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


def standings(client, cid):
    return get(client, f"/complaints/{cid}/acknowledgement-check")["added_by_the_organisation"]["standing_by_item"]


def test_the_procedure_and_the_complaints(client):
    assert [r["id"] for r in get(client, "/complaints-procedure")["items"]] == ["CH-1", "CH-2", "CH-3", "CH-4", "CH-5"]
    items = get(client, "/complaints")["items"]
    assert [c["id"] for c in items] == ["CMP-9401", "CMP-9402", "CMP-9403", "CMP-9404", "CMP-9405"]
    assert all(c["drafts_on_file"] == {"complaint_acknowledgements": 0} and c["acknowledged_on"] is None for c in items)


def test_each_complaint_measured_as_the_scenarios_say(client):
    assert standings(client, "CMP-9401") == {"CH-1 Acknowledgement": "due", "CH-2 Consent": "not needed",
                                             "CH-5 Full response": "due"}
    assert standings(client, "CMP-9402")["CH-2 Consent"] == "missing"
    assert standings(client, "cmp-9404")["CH-1 Acknowledgement"] == "late"
    assert standings(client, "CMP-9405") == {"CH-1 Acknowledgement": "cannot tell", "CH-2 Consent": "not needed",
                                             "CH-5 Full response": "cannot tell"}


def test_the_days_pass_over_weekends_and_the_holidays_of_meridia(client):
    w = get(client, "/complaints/CMP-9401/acknowledgement-check")["added_by_the_organisation"]
    assert w["rows"][0]["sentence"] == ("Received on 26 Nov 2026; the acknowledgement is due by 1 Dec 2026, 3 working days "
                                        "later, and none is recorded as sent (CH-1).")
    assert w["full_response_due"] == "31 Dec 2026"
    late = get(client, "/complaints/CMP-9404/acknowledgement-check")["added_by_the_organisation"]["rows"][0]
    assert late["facts"]["due_on"] == "2026-11-24" and late["facts"]["working_days_late"] == 4
    assert "4 working days late on 30 Nov 2026 (CH-1)" in late["sentence"]


def on_day(day):
    """A client of the organisation on another date."""
    return TestClient(create_app(make_env(HEALTH_TODAY=day)))


def test_an_acknowledgement_is_late_from_the_day_after_its_due_date_also_at_a_weekend():
    with on_day("2026-12-26") as client:  # a Saturday; the due date is the Friday before
        row = get(client, "/complaints/CMP-9401/acknowledgement-check")["added_by_the_organisation"]["rows"][0]
    assert row["standing"] == "late" and row["facts"]["late"] is True and row["facts"]["working_days_late"] == 0
    assert row["sentence"] == ("Received on 22 Dec 2026; the acknowledgement was due by 25 Dec 2026 and none is recorded as "
                               "sent: late on 26 Dec 2026 (CH-1).")


def test_the_stay_a_daughter_complains_about_ended_before_the_patient_was_admitted_again(client):
    text = get(client, "/complaints/CMP-9402/acknowledgement-check")["text"]
    assert "was on Heron Ward from 21 Oct 2026 to 29 Oct 2026." in text
    stay = client.get("/inpatient/encounters?patient_id=PAT-1122", headers=H).json()["items"][0]
    assert stay["id"] == "ENC-7102" and stay["admitted_at"] > "2026-10-29" and not stay["discharged_at"]


@pytest.mark.parametrize("day", [TODAY, "2026-12-26", "2027-03-01", "2028-02-29"])
def test_the_ward_the_days_and_the_names_of_a_complaint_agree_with_the_encounters(day):
    """A day a complaint puts the patient on a ward lies in the stay held on that ward, or outside every stay held."""
    data = build_all(date.fromisoformat(day))
    wards = {r["name"]: r["id"] for r in data["rg_locations"].values() if r["id"].startswith("WRD-")}
    checked = []
    for c in data["ql_complaints"].values():
        patient = data["rg_patients"].get(c["patient_id"])
        if c["relationship_to_patient"] == "the patient":
            assert c["complainant"] == patient["name"], c["id"]
        elif patient:
            assert patient["name"] in c["text"], c["id"]
        named = [wid for name, wid in wards.items() if name in c["text"]]
        if not named:
            continue
        days = [datetime.strptime(x, "%d %b %Y").date().isoformat() for x in re.findall(r"\d+ [A-Z][a-z]{2} \d{4}", c["text"])]
        stays = [e for e in data["ip_encounters"].values() if e["patient_id"] == c["patient_id"]]
        assert days and stays and max(days) <= c["received_on"], c["id"]
        for e in stays:
            first, last = e["admitted_at"][:10], (e.get("discharged_at") or day)[:10]
            inside = [first <= x <= last for x in days]
            assert (all(inside) and named == [e["ward_id"]]) or (not any(inside) and not min(days) < first < max(days)), c["id"]
        checked.append(c["id"])
    assert checked == ["CMP-9402", "CMP-9403"]


def test_the_read_gives_the_words_and_reads_no_meaning_into_them(client):
    b = get(client, "/complaints/CMP-9403/acknowledgement-check")
    w = b["added_by_the_organisation"]
    assert len(w["sentences"]) == 4 and " ".join(w["sentences"]) == b["text"]
    assert w["topics"][0] == "care and treatment" and len(w["topics"]) == 6
    assert {r["item"] for r in w["rows"]} == {"CH-1 Acknowledgement", "CH-2 Consent", "CH-5 Full response"}
    assert "harm" not in str(w["rows"]) and "points" not in w
    assert sentences_of("It was 3 p.m. on Monday. Why? Nobody said!") == ["It was 3 p.m. on Monday.", "Why?", "Nobody said!"]


def test_a_complaint_not_held_is_a_404(client):
    b = get(client, "/complaints/CMP-9499/acknowledgement-check", 404)
    assert b["detail"] == ("No complaint with id CMP-9499. The quality system holds no complaint CMP-9499. Nothing else was "
                           "looked up and nothing was saved.")


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    body = {"rows": [{"item": "CH-4 Safety", "what_the_records_show": "Harm told of.", "mark": "safety concern"}],
            "proposal": "for the complaints manager, a safety concern to pass to the patient safety manager",
            "acknowledgement": "Dear Ambrose Kettle, thank you."}
    first = post(client, "/complaints/CMP-9403/acknowledgements", body)
    assert first["complaint_id"] == "CMP-9403" and first["draft"]["version"] == 1
    assert first["draft"]["acknowledgement"] == "Dear Ambrose Kettle, thank you." and "nothing was sent" in first["message"]
    post(client, "/complaints/CMP-9403/acknowledgements", {**body, "proposal": "send the letter"}, 422)
    post(client, "/complaints/CMP-9403/acknowledgements", {**body, "rows": [{**body["rows"][0], "mark": "red"}]}, 422)
    assert get(client, "/complaints/CMP-9403/acknowledgements")["count"] == 1
    client.post("/admin/reset/quality", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_section_holds_every_case():
    text = (ROOT / "scenarios" / "quality-complaints.md").read_text(encoding="utf-8")
    for case in ["CH-1", "CH-5", "CMP-9401", "CMP-9402", "CMP-9403", "CMP-9404", "CMP-9405", "CMP-9499"]:
        assert case in text, case

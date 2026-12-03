"""The inpatient system's rota weeks: the rules RS-1 to RS-4, the establishment, the gap review read of each week, the
saved reviews and the refusals. Every right answer of scenarios/inpatient-rota.md proved against the service."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/inpatient{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/inpatient{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def open_rows(client, day):
    rows = get(client, f"/rota-weeks/{day}/gap-review")["added_by_the_organisation"]["rows"]
    assert len(rows) == 12
    return {r["item"]: r["standing"] for r in rows if r["standing"] != "filled"}


def test_the_rules_the_establishment_and_the_weeks(client):
    assert [r["id"] for r in get(client, "/rota-rules")["items"]] == ["RS-1", "RS-2", "RS-3", "RS-4"]
    est = get(client, "/staffing-establishment")["items"]
    assert len(est) == 6 and est[0]["registered nurse"] == {"early": 5, "late": 5, "night": 4}
    assert [w["id"] for w in get(client, "/rota-weeks")["items"]] == ["2026-12-07", "2026-12-14", "2026-12-21", "2026-12-28"]


def test_each_week_measured_as_the_scenarios_say(client):
    assert open_rows(client, "2026-12-07") == {}
    assert open_rows(client, "2026-12-14") == {"WRD-31 Kestrel Ward, registered nurses": "unfilled",
                                               "WRD-32 Heron Ward, healthcare assistants": "unfilled"}
    assert open_rows(client, "2026-12-21") == {"WRD-33 Osprey Ward, registered nurses": "unfilled"}
    assert open_rows(client, "28 Dec 2026") == {"WRD-36 Curlew Ward, registered nurses": "cannot tell",
                                                "WRD-36 Curlew Ward, healthcare assistants": "cannot tell"}


def test_the_agency_nurse_counts_and_the_healthcare_assistant_does_not(client):
    rows = get(client, "/rota-weeks/2026-12-07/gap-review")["added_by_the_organisation"]["rows"]
    plover = [r for r in rows if r["item"] == "WRD-34 Plover Ward, registered nurses"][0]
    assert plover["standing"] == "filled" and "who counts at their own grade (RS-2)" in plover["sentence"]
    rows = get(client, "/rota-weeks/2026-12-21/gap-review")["added_by_the_organisation"]["rows"]
    osprey = [r for r in rows if r["standing"] == "unfilled"][0]
    assert osprey["facts"]["gaps"] == [{"date": "2026-12-22", "shift": "night", "required": 3, "counted": 2, "short": 1}]
    assert "who does not count toward the registered nurse establishment (RS-3); 1 short" in osprey["sentence"]


def test_a_week_with_no_rota_is_a_404(client):
    b = get(client, "/rota-weeks/2027-01-04/gap-review", 404)
    assert b["detail"] == ("No rota week with id 2027-01-04. The inpatient system holds no rota for the week of 4 Jan 2027 to "
                           "10 Jan 2027. Nothing else was looked up and nothing was saved.")


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    body = {"rows": [{"item": "WRD-31 Kestrel Ward, registered nurses", "what_the_records_show": "Short.", "mark": "unfilled"}],
            "proposal": "for the staffing manager, unfilled shifts to cover"}
    first = post(client, "/rota-weeks/2026-12-16/gap-reviews", body)
    assert first["week"] == "2026-12-14" and first["draft"]["version"] == 1
    post(client, "/rota-weeks/2026-12-14/gap-reviews", {**body, "proposal": "book agency staff"}, 422)
    assert get(client, "/rota-weeks/2026-12-14/gap-reviews")["count"] == 1
    client.post("/admin/reset/inpatient", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_section_holds_every_case():
    text = (ROOT / "scenarios" / "inpatient-rota.md").read_text(encoding="utf-8")
    for case in ["RS-1", "RS-4", "7 Dec 2026", "14 Dec 2026", "21 Dec 2026", "28 Dec 2026", "4 Jan 2027", "Curlew Ward"]:
        assert case in text, case

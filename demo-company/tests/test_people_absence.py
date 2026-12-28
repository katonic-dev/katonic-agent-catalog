"""People, absence records: every right answer of Absence Pattern Review on scenarios/people-absence.md proved against
the service, the triggers that must not fire, the reads by date and by employee, the stops and the drafts."""
from datetime import date

from conftest import H


def get(client, path, params=None, status=200):
    r = client.get(f"/people{path}", headers=H, params=params or {})
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def rows(added):
    return [(r["item"], r["rule"], r["standing"]) for r in added["rows"]]


def test_an_empty_date_reads_the_company_date_and_the_26_weeks(client):
    out = get(client, "/absence/pattern-review")
    assert out["as_at"] == "2026-11-30" and out["first_day_of_the_26_weeks"] == "2026-06-02" and out["count"] == 5
    assert get(client, "/absence/pattern-review", {"as_at": "30 Nov 2026"})["added_by_the_company"] == out["added_by_the_company"]


def test_30_nov_2026_every_trigger(client):
    a = get(client, "/absence/pattern-review")["added_by_the_company"]
    assert rows(a) == [("Ewan Stallard (EMP-3031)", "AB-1", "trigger reached"),
                       ("Ewan Stallard (EMP-3031)", "personal data", "personal data point"),
                       ("Osric Penfold (EMP-3052)", "AB-2", "trigger reached"),
                       ("Jago Menhenick (EMP-3204)", "AB-3", "trigger reached"),
                       ("Locryn Bray (EMP-3210)", "AB-5", "cannot tell")]
    assert a["summary"] == ("3 triggers reached by 3 employees, 1 that cannot be told and 1 note withheld, across 5 "
                            "employees; under every trigger: Tegen Rowse (EMP-3203).")
    assert a["employees_taking_no_row"] == ["EMP-3203"]
    assert a["proposal_the_rules_give"] == "for the line managers and the HR officer, triggers reached to review"
    facts = {r["rule"]: r["facts"] for r in a["rows"]}
    # exactly on a trigger reaches it
    assert facts["AB-1"]["spells"] == 3 and facts["AB-2"]["working_days"] == 8 and facts["AB-2"]["spells"] == 2
    assert "Lantern Day, 12 Oct 2026 not counted" in a["rows"][2]["sentence"]


def test_one_employee_at_a_time(client):
    for emp, want, proposal in (
            ("EMP-3203", [("AB-1, AB-2, AB-3", "none reached")], "for the line managers, no trigger reached"),
            ("EMP-3019", [("AB-1, AB-2, AB-3", "none reached")], "for the line managers, no trigger reached"),
            ("EMP-3031", [("AB-1", "trigger reached"), ("personal data", "personal data point")],
             "for the line managers and the HR officer, triggers reached to review"),
            ("EMP-3210", [("AB-5", "cannot tell")], "for the HR officer, absence records to complete")):
        a = get(client, "/absence/pattern-review", {"employee_id": emp})["added_by_the_company"]
        assert [(r["rule"], r["standing"]) for r in a["rows"]] == want and a["proposal_the_rules_give"] == proposal, emp
    a = get(client, "/absence/pattern-review", {"employee_id": "EMP-3203"})["added_by_the_company"]
    assert a["rows"][0]["facts"] == {"spells": 2, "working_days": 7}
    assert "ABR-5907 (20 Apr 2026 to 24 Apr 2026) falls before the 26 weeks and is not counted" in a["rows"][0]["sentence"]


def test_an_earlier_date_moves_the_26_weeks(client):
    a = get(client, "/absence/pattern-review", {"as_at": "1 Nov 2026", "employee_id": "EMP-3031"})["added_by_the_company"]
    assert [(r["rule"], r["standing"]) for r in a["rows"]] == [("AB-1, AB-2, AB-3", "none reached"),
                                                               ("personal data", "personal data point")]


def test_no_reason_and_no_note_leaves_the_system(client):
    out = get(client, "/absence/pattern-review")
    records = [a for e in out["employees"] for a in e["absence_records"]]
    assert records and all(set(a) == {"id", "employee_id", "kind", "first_day", "last_day"} for a in records)


def test_the_stops(client):
    after = get(client, "/absence/pattern-review", {"as_at": "15 Dec 2026"})
    assert after["employees"] == [] and after["sentence"] == ("The review reads absence up to the company date, 30 Nov "
                                                              "2026; 15 Dec 2026 is after it. Nothing was reviewed or saved.")
    assert "EMP-4299" in get(client, "/absence/pattern-review", {"employee_id": "EMP-4299"}, status=404)["detail"]


def test_a_draft_is_saved_with_a_version_and_listed_for_its_date_and_scope(client):
    body = {"employee_id": "EMP-3210", "rows": [{"employee": "Locryn Bray (EMP-3210)", "what_the_records_show": "Open.",
                                                 "rule": "AB-5", "mark": "cannot tell"}],
            "proposal": "Proposal: for the HR officer, absence records to complete.", "drafted_by": "a test"}
    first = post(client, "/absence/pattern-reviews", body)
    assert first["applied"] is True and first["draft"]["version"] == 1 and first["as_at"] == "2026-11-30"
    assert post(client, "/absence/pattern-reviews", body)["draft"]["version"] == 2
    assert get(client, "/absence/pattern-reviews", {"employee_id": "EMP-3210"})["count"] == 2
    assert get(client, "/absence/pattern-reviews")["count"] == 0
    post(client, "/absence/pattern-reviews", {**body, "as_at": "15 Dec 2026"}, 409)
    post(client, "/absence/pattern-reviews", {**body, "rows": []}, 422)
    post(client, "/absence/pattern-reviews", {**body, "employee_id": "EMP-4299"}, 404)


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_the_day_of_unauthorised_absence_is_a_working_day_with_no_time_sheet_on_every_date(client):
    for day in ("2026-11-30", "2026-12-04", "2026-12-25", "2027-02-14", "2027-06-30", "2028-01-01", "2028-12-31"):
        c = on(client, day)
        out = get(c, "/absence/pattern-review", {"employee_id": "EMP-3204"})
        row, = out["added_by_the_company"]["rows"]
        assert row["rule"] == "AB-3" and row["facts"]["unauthorised_days"] == 1, day
        away = out["employees"][0]["absence_records"][0]["first_day"]
        sheets = c.app.state.ctx.store.data["pp_time_sheets"].values()
        assert not [t["id"] for t in sheets if t["employee_id"] == "EMP-3204" and any(x["date"] == away for x in t["days"])], day


def test_an_unauthorised_absence_on_no_working_day_reaches_no_trigger(client, store):
    a = next(x for x in store.data["pp_absence_records"].values() if x["id"] == "ABR-5906")
    a.update(first_day="2026-10-24", last_day="2026-10-25")
    row, = get(client, "/absence/pattern-review", {"employee_id": "EMP-3204"})["added_by_the_company"]["rows"]
    assert row["standing"] == "none reached"
    assert "no working day of unauthorised absence (ABR-5906" in row["sentence"]

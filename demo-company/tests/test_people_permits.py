"""People, work permits and visas: every right answer of Visa and Work Permit Expiry Watch on
scenarios/people-permits.md proved against the service, the rules that must not fire, the reads by date and by employee,
the stops and the drafts."""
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
    return [(r["item"].split()[0], r["rule"], r["standing"]) for r in added["rows"]]


def test_an_empty_date_reads_the_company_date_and_the_90_days(client):
    out = get(client, "/work-permits/expiry-watch")
    assert out["as_at"] == "2026-11-30" and out["last_day_of_the_90_days"] == "2027-02-28" and out["count"] == 9
    assert "the company date" in out["as_at_read"]
    assert get(client, "/work-permits/expiry-watch", {"as_at": "30 Nov 2026"})["added_by_the_company"] == out["added_by_the_company"]


def test_30_nov_2026_every_kind_of_row(client):
    a = get(client, "/work-permits/expiry-watch")["added_by_the_company"]
    assert rows(a) == [("WPM-5805", "WP-4", "expired"), ("WPM-5807", "WP-5", "cannot tell"),
                       ("WPM-5806", "WP-2", "renewal applied"), ("WPM-5801", "WP-3", "renewal late"),
                       ("WPM-5802", "WP-2", "renewal due"), ("WPM-5802", "personal data", "personal data point"),
                       ("WPM-5803", "WP-2", "renewal due"), ("WPM-5808", "WP-5", "cannot tell")]
    assert a["summary"] == ("1 expired, 1 late, 2 due, 1 in hand, 2 that cannot be told and 1 note withheld, across 9 permits "
                            "of 9 employees; not expiring in the 90 days: WPM-5804 and WPM-5809.")
    assert a["proposal_the_rules_give"] == "for the HR officer, an expired permit: right to work to settle now"
    by = {r["item"].split()[0] + r["standing"]: r["facts"] for r in a["rows"]}
    assert by["WPM-5801renewal late"]["apply_by"] == "2026-11-21" and by["WPM-5801renewal late"]["days_to_expiry"] == 51
    assert by["WPM-5802renewal due"]["apply_by"] == "2026-12-27"
    # must not fire: the 90th day is listed, the 91st is not
    assert by["WPM-5803renewal due"]["days_to_expiry"] == 90
    assert a["permits_taking_no_row"] == ["WPM-5804", "WPM-5809"]


def test_one_employee_at_a_time(client):
    for emp, want, proposal in (
            ("EMP-3027", [("WPM-5809", "WP-1", "none expiring")], "for the HR officer, nothing expires in the next 90 days"),
            ("EMP-3029", [("WPM-5802", "WP-2", "renewal due"), ("WPM-5802", "personal data", "personal data point")],
             "for the HR officer, renewals to start by the dates shown"),
            ("EMP-3022", [("WPM-5806", "WP-2", "renewal applied")], "for the HR officer, renewals in hand"),
            ("EMP-3044", [("WPM-5801", "WP-3", "renewal late")], "for the HR officer, late renewals to start now"),
            ("EMP-3053", [("WPM-5805", "WP-4", "expired")], "for the HR officer, an expired permit: right to work to settle now"),
            ("EMP-3209", [("WPM-5807", "WP-5", "cannot tell")], "for the HR officer, permit records to complete")):
        a = get(client, "/work-permits/expiry-watch", {"employee_id": emp})["added_by_the_company"]
        assert rows(a) == want and a["proposal_the_rules_give"] == proposal, emp


def test_a_later_date_moves_the_90_days(client):
    a = get(client, "/work-permits/expiry-watch", {"as_at": "15 Dec 2026", "employee_id": "EMP-3042"})["added_by_the_company"]
    assert rows(a) == [("WPM-5804", "WP-2", "renewal due")] and a["rows"][0]["facts"]["days_to_expiry"] == 76


def test_no_number_and_no_nationality_and_no_note_leaves_the_system(client):
    out = get(client, "/work-permits/expiry-watch")
    text = str(out).lower()
    assert "nationality" not in text.replace("the holder's nationality", "") and "number" not in str(out["permits"]).lower()
    assert all("notes" not in p for p in out["permits"])
    assert [p["notes_withheld"] for p in out["permits"] if p["id"] == "WPM-5802"] == [1]


def test_the_stops(client):
    before = get(client, "/work-permits/expiry-watch", {"as_at": "1 Oct 2026"})
    assert before["permits"] == [] and before["sentence"] == ("The watch looks forward from the company date, 30 Nov 2026; "
                                                              "1 Oct 2026 is before it. Nothing was checked or saved.")
    none = get(client, "/work-permits/expiry-watch", {"employee_id": "EMP-3060"})
    assert none["permits"] == [] and "no work permit or visa for Aurelio Banfield (EMP-3060)" in none["sentence"]
    gone = get(client, "/work-permits/expiry-watch", {"employee_id": "EMP-4299"}, status=404)
    assert "EMP-4299" in gone["detail"]


def test_a_draft_is_saved_with_a_version_and_listed_for_its_date_and_scope(client):
    body = {"employee_id": "EMP-3044", "rows": [{"permit": "WPM-5801 Kasimir Dunlevy (EMP-3044)", "what_the_records_show": "Late.",
                                                 "rule": "WP-3", "mark": "renewal late"}],
            "proposal": "Proposal: for the HR officer, late renewals to start now.", "drafted_by": "a test"}
    first = post(client, "/work-permits/expiry-watches", body)
    assert first["applied"] is True and first["draft"]["version"] == 1 and first["as_at"] == "2026-11-30"
    assert post(client, "/work-permits/expiry-watches", body)["draft"]["version"] == 2
    assert get(client, "/work-permits/expiry-watches", {"employee_id": "EMP-3044"})["count"] == 2
    assert get(client, "/work-permits/expiry-watches")["count"] == 0
    post(client, "/work-permits/expiry-watches", {**body, "as_at": "1 Oct 2026"}, 409)
    post(client, "/work-permits/expiry-watches", {**body, "rows": []}, 422)
    post(client, "/work-permits/expiry-watches", {**body, "employee_id": "EMP-4299"}, 404)

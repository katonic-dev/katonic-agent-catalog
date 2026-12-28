"""People, promotion nominations: every right answer of Promotion Case Preparation on scenarios/people-promotion.md
proved against the service, the rules that must not fire, the withheld detail and the drafts."""
from datetime import date

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_each_nomination_gives_its_marks_and_proposal(client):
    want = {
        "PRN-5601": (["met"] * 6, "for the promotion panel, every criterion met"),
        "PRN-5602": (["not met", "met", "met", "met", "met", "not met"], "for the promotion panel, a criterion not met"),
        "PRN-5603": (["met", "disagree", "met", "met", "met", "met"], "for the line manager, the records disagree"),
        "PRN-5604": (["met", "met", "cannot tell", "cannot tell", "met", "met", "personal data point"],
                     "for the HR business partner, records to complete before the panel"),
        "PRN-5605": (["met", "met", "met", "not met", "not met", "met"], "for the promotion panel, a criterion not met"),
    }
    for nid, (standings, proposal) in want.items():
        a = get(client, f"/promotion-nominations/{nid}/case")["added_by_the_company"]
        assert [m["standing"] for m in a["rule_measures"]] == standings, nid
        assert a["proposal_the_rules_give"] == proposal, nid


def test_exactly_18_months_meets_and_a_stated_time_that_differs_disagrees(client):
    a = get(client, "/promotion-nominations/PRN-5601/case")["added_by_the_company"]["rule_measures"]
    assert a[1]["facts"]["months_in_grade"] == 18 and "exactly the 18 the rule asks" in a[1]["sentence"]
    b = get(client, "/promotion-nominations/PRN-5603/case")["added_by_the_company"]["rule_measures"]
    assert b[1]["facts"] == {"months_by_the_history": 14, "months_by_the_nomination": 30}


def test_training_is_read_as_at_the_day_of_the_nomination(client):
    # TRR-5706 was completed again on 25 Nov 2026, the day before PRN-5603's nomination: it counts
    b = get(client, "/promotion-nominations/PRN-5603/case")["added_by_the_company"]["rule_measures"][3]
    assert b["standing"] == "met" and "TRR-5706 due 25 Nov 2027" in b["sentence"]
    e = get(client, "/promotion-nominations/PRN-5605/case")["added_by_the_company"]["rule_measures"][3]
    assert e["standing"] == "not met" and "overdue TRR-5701 health and safety refresher, due 15 Nov 2026" in e["sentence"]


def test_a_warnings_detail_and_a_note_never_leave_the_system(client):
    out = get(client, "/promotion-nominations/PRN-5605/case")
    assert out["formal_warnings_held"] == 1 and "warnings" not in out
    assert "the detail is withheld by the system" in out["added_by_the_company"]["rule_measures"][4]["sentence"]
    four = get(client, "/promotion-nominations/PRN-5604/case")
    assert "notes" not in four and four["notes_withheld"] == 1


def test_a_nomination_not_held(client):
    assert "PRN-5699" in get(client, "/promotion-nominations/PRN-5699/case", 404)["detail"]


def test_a_draft_is_saved_with_a_version(client):
    body = {"rows": [{"criterion": "PM-1 grade step", "what_the_records_show": "x", "source": "the register", "mark": "met"}],
            "proposal": "Proposal: for the promotion panel, every criterion met.", "drafted_by": "a test"}
    first = post(client, "/promotion-nominations/PRN-5601/cases", body)
    assert first["applied"] is True and first["draft"]["version"] == 1
    assert post(client, "/promotion-nominations/PRN-5601/cases", body)["draft"]["version"] == 2
    assert get(client, "/promotion-nominations/PRN-5601/cases")["count"] == 2
    assert get(client, "/promotion-nominations/PRN-5601/case")["drafts_on_file"] == {"promotion_cases": 2}
    post(client, "/promotion-nominations/PRN-5601/cases", {**body, "proposal": "promote"}, 422)
    post(client, "/promotion-nominations/PRN-5699/cases", body, 404)


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_the_ratings_are_of_the_two_years_before_the_nomination(client):
    for day, years in [("2026-11-30", ["2024", "2025"]), ("2027-01-02", ["2024", "2025"]), ("2027-01-31", ["2025", "2026"]),
                       ("2028-01-01", ["2025", "2026"])]:
        c = on(client, day)
        held = get(c, "/promotion-nominations/PRN-5601/case")
        year = int(held["nominated_on"][:4])
        assert years == [str(year - 2), str(year - 1)], day
        sentence = held["added_by_the_company"]["rule_measures"][2]["sentence"]
        assert f"{years[0]} strong" in sentence and f"{years[1]} exceptional" in sentence, (day, sentence)

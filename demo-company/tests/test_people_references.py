"""People, reference checks: every right answer of Reference Check Summary on scenarios/people-references.md proved
against the service, the rules that must not fire, what never leaves the system and the drafts."""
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


def test_each_check_gives_its_marks_and_proposal(client):
    want = {
        "RFC-5401": (["met"] * 5, "for the HR business partner, the reference conditions are met"),
        "RFC-5402": (["gap", "gap", "gap", "met"], "for the recruiter, references to chase"),
        "RFC-5403": (["met", "met", "met", "contradiction", "met"],
                     "for the HR business partner, contradictions to resolve before the offer is confirmed"),
        "RFC-5404": (["met", "met", "cannot tell", "cannot tell", "met", "personal data point"],
                     "for the recruiter, references to complete"),
    }
    for cid, (standings, proposal) in want.items():
        a = get(client, f"/reference-checks/{cid}/summary")["added_by_the_company"]
        assert [m["standing"] for m in a["rule_measures"]] == standings, cid
        assert [m["rule"] for m in a["rule_measures"]][:3] == ["RK-1", "RK-2", "RK-3"]
        assert a["proposal_the_rules_give"] == proposal, cid


def test_one_month_apart_agrees_and_six_months_apart_contradicts(client):
    a = get(client, "/reference-checks/RFC-5401/summary")["added_by_the_company"]["rule_measures"]
    assert "the start 1 Jun 2019 by the application, one month apart, which agrees" in a[4]["sentence"]
    b = get(client, "/reference-checks/RFC-5403/summary")["added_by_the_company"]["rule_measures"]
    assert "1 Sep 2023, 6 months apart" in b[3]["sentence"] and "by RFC-5403-1, warehouse operative" in b[3]["sentence"]


def test_the_36_months_and_the_longest_stretch(client):
    a = get(client, "/reference-checks/RFC-5402/summary")["added_by_the_company"]["rule_measures"][2]
    assert a["facts"]["unconfirmed"] == [{"from": "2024-04-01", "to": "2026-11-15"}]
    assert "From 18 Nov 2023, 36 months before the offer, to 15 Nov 2026" in a["sentence"]


def test_no_opinion_no_name_and_no_note_leave_the_system(client):
    out = get(client, "/reference-checks/RFC-5404/summary")
    assert "notes" not in out and out["notes_withheld"] == 1
    for ref in out["references"]:
        assert set(ref) == {"id", "employer", "referee_role", "title", "from", "to", "received_on", "in_writing"}
    assert "candidate_name" not in out and "name" not in out


def test_a_check_not_held(client):
    assert "RFC-5499" in get(client, "/reference-checks/RFC-5499/summary", 404)["detail"]


def test_a_draft_is_saved_with_a_version(client):
    body = {"rows": [{"condition": "RK-1 two written references", "what_the_records_show": "x", "source": "the references",
                      "mark": "met"}],
            "proposal": "Proposal: for the HR business partner, the reference conditions are met.", "drafted_by": "a test"}
    first = post(client, "/reference-checks/RFC-5401/summaries", body)
    assert first["applied"] is True and first["draft"]["version"] == 1
    assert post(client, "/reference-checks/RFC-5401/summaries", body)["draft"]["version"] == 2
    assert get(client, "/reference-checks/RFC-5401/summaries")["count"] == 2
    post(client, "/reference-checks/RFC-5401/summaries", {**body, "proposal": "hire"}, 422)
    post(client, "/reference-checks/RFC-5499/summaries", body, 404)


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_an_offer_made_on_29_feb_reads_36_months_from_28_feb(client):
    for day, cid in [("2028-03-06", "RFC-5404"), ("2028-03-10", "RFC-5401"), ("2028-03-12", "RFC-5402"), ("2028-03-14", "RFC-5403")]:
        out = get(on(client, day), f"/reference-checks/{cid}/summary")
        assert "28 Feb 2025" in out["added_by_the_company"]["rule_measures"][2]["sentence"], cid

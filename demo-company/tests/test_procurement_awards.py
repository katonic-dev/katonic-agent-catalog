"""Procurement group 4, Contract Award Recommendation: every right answer of scenarios/procurement-checks.md proved
against the service, the tie that must not fire, the approver by value, a save that is a draft and awards nothing, and
the records the cases sit on."""
from datetime import date

from company_demo.seed import build_all
from conftest import H, TODAY

P = "/procurement/award-recommendations/"


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(read):
    return [(m["item"], m["standing"]) for m in read["added_by_the_company"]["rule_measures"]]


def test_the_rules_aw_are_listed_with_the_other_procurement_rules(client):
    assert [r["id"] for r in get(client, "/procurement/rules?prefix=AW")["items"]] == ["AW-%d" % n for n in range(1, 8)]


def test_every_bidder_and_evaluator_is_in_the_register():
    d = build_all(date.fromisoformat(TODAY))
    for ev in d["pc_tender_evaluations"].values():
        assert all(b["vendor_id"] in d["rg_vendors"] for b in ev["bidders"])
        assert all(e in d["rg_employees"] for e in ev["evaluators"])


def test_the_highest_ranked_is_recommended_and_a_tie_goes_to_the_lower_bid(client):
    r = get(client, P + "TEV-9201")
    assert marks(r) == [("Rushmere Packaging (VEN-507)", "recommended"), ("Penhallow Box Company (VEN-565)", "ranked"),
                        ("Ashby Corrugated (VEN-564)", "ranked")]
    worked = r["added_by_the_company"]
    assert [b["weighted_score"] for b in worked["ranked"]] == [86.0, 83.5, 83.5]
    assert "Tied to two decimals; the lower bid total ranks first (AW-2)." in worked["rule_measures"][1]["sentence"]
    assert worked["approver"]["id"] == "AL-5" and worked["proposal_the_rules_give"] == "for the approver, award to the highest-ranked bidder"
    assert r["contract_value_written_out"] == "USD 120,000.00" and r["evaluated_on_written_out"] == "26 Nov 2026"


def test_a_failed_check_a_control_point_and_a_pending_check(client):
    failed = get(client, P + "TEV-9202")
    assert [s for _, s in marks(failed)] == ["failed check", "recommended", "ranked"]
    assert failed["added_by_the_company"]["recommended_vendor_id"] == "VEN-510" and failed["added_by_the_company"]["approver"]["id"] == "AL-4"
    interest = get(client, P + "TEV-9203")
    assert marks(interest)[-1] == ("Interest declared, evaluator EMP-3302", "control point")
    assert "The row names the records and no motive." in interest["added_by_the_company"]["rule_measures"][-1]["sentence"]
    pending = get(client, P + "TEV-9204")
    assert [s for _, s in marks(pending)] == ["cannot tell", "ranked"] and pending["added_by_the_company"]["recommended_vendor_id"] is None
    assert [x["added_by_the_company"]["proposal_the_rules_give"] for x in (failed, interest, pending)] == [
        "for the approver, award to the next-ranked bidder that passed", "for the approver, a control point first",
        "for the approver, the records cannot tell"]


def test_an_evaluation_not_held_answers_404(client):
    assert get(client, P + "TEV-9299", 404)["detail"].startswith("No tender evaluation with id TEV-9299.")


def test_a_save_is_a_draft_kept_in_versions_and_awards_nothing(client):
    before = get(client, P + "TEV-9201")
    body = {"rows": [{"bidder": "Rushmere Packaging (VEN-507)", "score_and_due_diligence": "x", "rule": "AW-3", "mark": "recommended"}],
            "proposal": "for the approver, award to the highest-ranked bidder", "summary": "s", "drafted_by": "t"}
    for n in (1, 2):
        saved = client.post(P + "TEV-9201/papers", headers=H, json=body).json()
        assert saved["applied"] is True and saved["draft"]["version"] == n and "Nothing was awarded" in saved["message"]
    assert [x["version"] for x in get(client, P + "TEV-9201/papers")["items"]] == [1, 2]
    after = get(client, P + "TEV-9201")
    assert after["bidders"] == before["bidders"] and after["drafts_on_file"] == {"award_papers": 2}
    assert client.post(P + "TEV-9201/papers", headers=H, json=dict(body, proposal="award it")).status_code == 422

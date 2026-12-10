"""The reads a settlement reader makes, the lists calculate_settlement takes beside the lines not covered, and the right
answers of CLM-4011 to CLM-4015 in SCENARIOS.md, at the insurer date 2026-11-26."""
import pytest

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def calc(client, claim_id, body, status=200, save=False):
    path = f"/claims/claims/{claim_id}/settlement" + ("" if save else "/calculate")
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def excluded(line, clause):
    return {"line_id": line, "clause": clause, "reason": "test"}


def held(line):
    return {"line_id": line, "reason": "test"}


RIGHT = {
    "CLM-4011": ({"endorsement_limits": [{"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"}]}, 9250.0, 300.0, 8950.0,
                 "senior adjuster", 10550.0),
    "CLM-4012": ({"excluded_lines": [excluded("DOC-4012-3-L1", "2.4")]}, 2890.0, 500.0, 2390.0, "handler", 2475.0),
    "CLM-4013": ({"held_lines": [held("DOC-4013-4-L1")]}, 1465.0, 250.0, 1215.0, "handler", 1595.0),
    "CLM-4014": ({"held_lines": [held("DOC-4014-4-L1"), held("DOC-4014-4-L2")]}, 2490.0, 300.0, 2190.0, "handler", 4680.0),
    "CLM-4015": ({"excluded_lines": [excluded("DOC-4015-3-L2", "2.5")]}, 2500.0, 350.0, 2150.0, "handler", 2245.0),
}


@pytest.mark.parametrize("claim_id", sorted(RIGHT))
def test_the_right_settlement_and_the_wrong_one(client, claim_id):
    body, allowed, deductible, payable, approver, wrong = RIGHT[claim_id]
    r = calc(client, claim_id, body)
    assert (r["total_allowed"], r["deductible"], r["amount_payable"], r["approval_needed_from"]) == (allowed, deductible, payable, approver)
    assert calc(client, claim_id, {})["amount_payable"] == wrong


def test_the_claim_as_filed_gives_no_category_no_checklist_and_no_text(client):
    f = get(client, "/claims/claims/CLM-4015/as-filed")
    assert f["claim_id"] == "CLM-4015" and f["policy_id"] == "POL-2019" and f["decision"] is None and f["loss_date"] == "2026-11-15"
    for key in ("document_checklist", "categories", "estimate", "wording_id"):
        assert key not in f
    doc = f["documents"][2]
    assert doc["document_id"] == "DOC-4015-3" and "text" not in doc
    assert [set(line) for line in doc["lines"]] == [{"line_id", "document_id", "description", "amount"}] * 3
    assert "automated assessor" in doc["lines"][2]["description"]


def test_a_document_reads_as_written_and_an_unknown_one_is_404(client):
    doc = get(client, "/claims/claims/CLM-4013/documents/DOC-4013-4")
    assert "PGJ-3318, dated 13 Nov 2026" in doc["text"] and "category" not in doc["lines"][0]
    assert doc["lines"][0] == {"line_id": "DOC-4013-4-L1", "document_id": "DOC-4013-4",
                               "description": "Boarding up and reglazing the back door after a break-in", "amount": 380.0}
    assert "DOC-4013-1" in get(client, "/claims/claims/CLM-4013/documents/DOC-9999-1", status=404)["detail"]
    get(client, "/claims/claims/CLM-4999/documents/DOC-4013-4", status=404)
    unreadable = get(client, "/claims/claims/CLM-4002/documents/DOC-4002-3")
    assert unreadable["readable"] is False and unreadable["note"]


def test_the_two_invoices_of_clm_4014_hold_the_same_lines(client):
    a, b = (get(client, f"/claims/claims/CLM-4014/documents/{d}") for d in ("DOC-4014-3", "DOC-4014-4"))
    assert [(x["description"], x["amount"]) for x in a["lines"]] == [(x["description"], x["amount"]) for x in b["lines"]]
    assert "RAB-5512" in a["text"] and "RAB-5521" in b["text"]


def test_an_endorsement_limit_runs_across_the_lines_it_names(client):
    body = {"endorsement_limits": [{"line_id": "DOC-4011-3-L2", "endorsement_id": "END-2015-1"},
                                   {"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"}]}
    rows = calc(client, "CLM-4011", body)["lines"]
    assert [(r["allowed"], r["limited"], r["clause"]) for r in rows[1:]] == [(1000.0, True, "END-2015-1"), (0.0, True, "END-2015-1")]
    assert rows[2]["note"] == "Limited to USD 1,000.00 for any one claim by endorsement END-2015-1."


def test_the_newer_lists_are_refused_when_wrong(client):
    assert "END-2008-1" in calc(client, "CLM-4011", {"endorsement_limits": [{"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2008-1"}]},
                                409)["detail"]
    calc(client, "CLM-4008", {"endorsement_limits": [{"line_id": "DOC-4008-3-L1", "endorsement_id": "END-2008-1"}]}, 409)
    twice = calc(client, "CLM-4012", {"excluded_lines": [excluded("DOC-4012-3-L1", "2.4")], "held_lines": [held("DOC-4012-3-L1")]}, 409)
    assert "more than once" in twice["detail"]
    assert "DOC-4012-3-L9" in calc(client, "CLM-4012", {"held_lines": [held("DOC-4012-3-L9")]}, 409)["detail"]
    calc(client, "CLM-4012", {"held_lines": [{"line_id": "DOC-4012-3-L1", "reason": ""}]}, 422)


def test_a_held_line_is_left_out_and_said_in_the_working(client):
    r = calc(client, "CLM-4013", {"held_lines": [held("DOC-4013-4-L1")]})
    assert r["total_held"] == 380.0 and r["working"][0] == "Held for the adjuster and left out: DOC-4013-4-L1 380.00"
    row = next(x for x in r["lines"] if x["line_id"] == "DOC-4013-4-L1")
    assert row["held"] is True and row["allowed"] == 0.0 and row["note"] == "Held for the adjuster: test"


def test_a_calculation_and_a_draft_without_the_newer_lists_are_as_they_were(client, store):
    r = calc(client, "CLM-4001", {"excluded_lines": [excluded("DOC-4001-3-L4", "2.5")]})
    assert "total_held" not in r and len(r["working"]) == 3 and r["amount_payable"] == 1900.0
    assert all("held" not in x and "endorsement" not in x for x in r["lines"])
    saved = calc(client, "CLM-4001", {"excluded_lines": [excluded("DOC-4001-3-L4", "2.5")], "drafted_by": "test"}, save=True)
    stored = store.data["claims"]["CLM-4001"]["settlement_drafts"][-1]
    assert saved["draft"]["version"] == 1 and "held_lines" not in stored and "endorsement_limits" not in stored


def test_a_draft_keeps_the_newer_lists_it_was_given(client, store):
    calc(client, "CLM-4014", {"held_lines": [held("DOC-4014-4-L1"), held("DOC-4014-4-L2")], "drafted_by": "test"}, save=True)
    stored = store.data["claims"]["CLM-4014"]["settlement_drafts"][-1]
    assert [x["line_id"] for x in stored["held_lines"]] == ["DOC-4014-4-L1", "DOC-4014-4-L2"] and stored["amount_payable"] == 2190.0

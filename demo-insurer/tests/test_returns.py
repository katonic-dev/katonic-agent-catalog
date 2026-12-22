"""Regulatory returns: due dates, each planted line, and a return that differs from the records cannot be filed."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/returns" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_calendar(client):
    rows = {r["return_id"]: r for r in get(client, "/returns")["items"]}
    assert (rows["RET-8800"]["status"], rows["RET-8800"]["filed_late"], rows["RET-8800"]["days_to_the_due_date"]) == ("filed", False, None)
    assert (rows["RET-8801"]["days_to_the_due_date"], rows["RET-8801"]["overdue"]) == (6, False)
    assert (rows["RET-8802"]["days_to_the_due_date"], rows["RET-8802"]["overdue"]) == (-1, True)
    get(client, "/returns/RET-0", 404)


def test_the_check_finds_each_planted_line(client):
    assert get(client, "/returns/RET-8800/check")["agrees_with_the_records"] is True
    premium = get(client, "/returns/RET-8801/check")
    assert premium["lines_that_differ"] == ["P2", "P4", "P5"]
    lines = {l["line"]: l for l in premium["lines"]}
    assert (lines["P2"]["prepared"], lines["P2"]["by_the_records"], lines["P2"]["records"]) == (0.0, -281.56, ["PTX-5015"])
    assert (lines["P1"]["prepared"], lines["P3"]["prepared"], lines["P3"]["records"]) == (27804.0, 90.41, ["PTX-5083"])
    assert (lines["P4"]["prepared"], lines["P4"]["by_the_records"], lines["P4"]["difference"]) == (27894.41, 27612.85, 281.56)
    assert (lines["P5"]["prepared"], lines["P5"]["by_the_records"], lines["P6"]["prepared"]) == (45, 44, 34)
    claims = get(client, "/returns/RET-8802/check")
    lines = {l["line"]: l for l in claims["lines"]}
    assert claims["lines_that_differ"] == ["C5", "C6"] and lines["C5"]["records"] == ["CP-4014-1"]
    assert (lines["C6"]["prepared"], lines["C6"]["by_the_records"], lines["C7"]["by_the_records"]) == (6350.0, 5150.0, 260865.0)


def test_a_return_is_filed_only_when_it_agrees(client):
    who = {"filed_by": "Tiberius Ockenden"}
    assert "C5, C6" in post(client, "/returns/returns/RET-8802/filing", who, 409)["detail"]
    fix = {"reason": "CP-4014-1 was voided in the period.", "corrected_by": "Greta Lindqvist"}
    post(client, "/returns/returns/RET-8802/lines", {**fix, "line": "C9", "value": 1}, 409)
    post(client, "/returns/returns/RET-8802/lines", {**fix, "line": "C5", "value": 1200})
    assert "C6" in post(client, "/returns/returns/RET-8802/filing", who, 409)["detail"]
    post(client, "/returns/returns/RET-8802/lines", {**fix, "line": "C6", "value": 5150})
    done = post(client, "/returns/returns/RET-8802/filing", who)
    assert (done["status"], done["filed_late"], done["overdue"]) == ("filed", True, False)
    assert len(get(client, "/returns/RET-8802")["corrections"]) == 2
    post(client, "/returns/returns/RET-8802/filing", who, 409)
    post(client, "/returns/returns/RET-8802/lines", {**fix, "line": "C5", "value": 0}, 409)


def test_the_check_follows_the_claims_system(client):
    """A payment stopped today is outside the period, so the claims return does not move; the records behind it are live."""
    post(client, "/claims/claims/CLM-4009/money/payments/CP-4009-2/status", {"status": "stopped", "reason": "Fee note withdrawn.", "recorded_by": "Ottilie Marsh"})
    lines = {l["line"]: l for l in get(client, "/returns/RET-8802/check")["lines"]}
    assert lines["C5"]["by_the_records"] == 1200.0 and lines["C4"]["by_the_records"] == 350.0


def test_a_review_is_a_draft(client, store):
    saved = post(client, "/returns/returns/RET-8801/reviews", {"finding": "P2 leaves out PTX-5015, -281.56.", "recommendation": "Correct P2 and P4."})
    assert saved["kind"] == "draft" and get(client, "/returns/RET-8801/reviews")["count"] == 1
    assert store.data["rt_returns"]["RET-8801"]["corrections"] == []

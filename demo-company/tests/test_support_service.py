"""Support, group 4: the records and reads of the service desk's later agents, every right answer of
scenarios/support-service.md proved against the service, and each draft save."""
from conftest import H

BREACH = "/support/service-levels/breach-review"


def get(client, path, params=None, status=200):
    r = client.get(path, headers=H, params=params or {})
    assert r.status_code == status, r.text
    return r.json()


def marks_of(answer):
    return {m["item"]: m["standing"] for m in answer["added_by_the_company"]["rule_measures"]}


# ---------------------------------------------------------------- Service Level Breach Review
def test_breach_review_23_nov_every_ticket_within_and_two_days_later_does_not_fire(client):
    a = get(client, BREACH, {"day": "2026-11-23"})
    assert marks_of(a) == {"QTK-4701": "within", "QTK-4702": "within", "QTK-4703": "within"}
    s = a["added_by_the_company"]["rule_measures"][2]["sentence"]
    assert "resolution due 25 Nov 2026 at 10:00, not yet resolved, not yet due" in s
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, every ticket within its targets"


def test_breach_review_24_nov_a_response_never_given_and_one_given_late(client):
    a = get(client, BREACH, {"day": "24 Nov 2026"})
    assert marks_of(a) == {"QTK-4711": "breached", "QTK-4712": "within", "QTK-4713": "breached"}
    rows = a["added_by_the_company"]["rule_measures"]
    assert "none recorded by the close of the day" in rows[0]["sentence"]
    assert "given 23 Nov 2026 at 18:00, after the time due" in rows[2]["sentence"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the breached tickets first"


def test_breach_review_25_and_26_nov_about_to_breach_on_the_day_and_the_next(client):
    a = get(client, BREACH, {"day": "2026-11-25"})
    assert marks_of(a) == {"QTK-4721": "breached", "QTK-4722": "about to breach", "QTK-4723": "within"}
    b = get(client, BREACH, {"day": "2026-11-26"})
    assert marks_of(b) == {"QTK-4731": "about to breach", "QTK-4732": "within"}
    assert "due on the day reviewed" in b["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert b["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the tickets about to breach first"


def test_breach_review_27_nov_no_priority_cannot_be_told(client):
    a = get(client, BREACH, {"day": "27 November 2026"})
    assert marks_of(a) == {"QTK-4741": "cannot tell", "QTK-4742": "within"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the tickets with no priority first"


def test_breach_review_a_day_not_held_and_a_word_that_is_not_a_day(client):
    assert "no end-of-day queue for 20 Nov 2026" in get(client, BREACH, {"day": "2026-11-20"}, 404)["detail"]
    assert "is not a day" in get(client, BREACH, {"day": "soon"}, 422)["detail"]
    assert "Name the day" in get(client, BREACH, {}, 422)["detail"]


def test_breach_review_is_saved_as_a_draft_and_changes_nothing(client):
    before = get(client, BREACH, {"day": "2026-11-24"})
    body = {"day": "24 Nov 2026", "rows": [{"ticket": "QTK-4711", "what_the_records_show": "x", "rule": "SLB-2",
                                            "mark": "Breached"}],
            "proposal": "Proposal: for the team leader, the breached tickets first.", "drafted_by": "t"}
    saved = client.post(BREACH + "/drafts", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "breached"
    assert get(client, BREACH + "/drafts", {"day": "2026-11-24"})["count"] == 1
    after = get(client, BREACH, {"day": "2026-11-24"})
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"drafts": 1}
    assert client.post(BREACH + "/drafts", headers=H, json=dict(body, proposal="escalate")).status_code == 422
    assert client.post(BREACH + "/drafts", headers=H, json=dict(body, day="2026-11-20")).status_code == 404


def test_the_rules_of_group_4_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "SLB"})["items"]]
    assert ids == ["SLB-1", "SLB-2", "SLB-3", "SLB-4", "SLB-5", "SLB-6"]


def test_group_4_adds_no_ticket_to_the_other_parts(client):
    assert not [t for t in get(client, "/support/tickets")["items"] if t["id"].startswith("QTK")]

"""The finance system: budget bids, the bid rules BB-1 to BB-6 and the pay scale. Every right answer of
scenarios/finance.md proved against the service, and every refusal."""
from conftest import H

BIDS = ["BBD-4501", "BBD-4502", "BBD-4503", "BBD-4504"]


def get(client, path, status=200):
    r = client.get(f"/finance{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/finance{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, bid):
    return get(client, f"/bids/{bid}/review")["added_by_the_authority"]


def body(mark="met", proposal="for the budget panel, the bid is complete"):
    return {"rows": [{"item": "BB-1 The lines add up", "what_the_bid_shows": "They add up.", "source": "BBD-4501", "mark": mark}],
            "proposal": proposal}


def test_the_rules_the_list_and_not_held(client):
    b = get(client, "/bid-rules")
    assert [r["id"] for r in b["items"]] == [f"BB-{n}" for n in range(1, 7)] and b["pay_scale_usd"]["22"] == 36400.0
    assert [x["id"] for x in get(client, "/bids")["items"]] == BIDS + ["BBD-%d" % n for n in range(4511, 4519)]
    x = get(client, "/bids/bbd-4501")
    assert x["amount_asked_usd"] == 86000.0 and "added_by_the_authority" not in x
    assert x["drafts_on_file"] == {"budget_bid_reviews": 0}
    for path in ("/bids/BBD-4599", "/bids/BBD-4599/review", "/bids/BBD-4599/reviews"):
        b = get(client, path, 404)
        assert "BBD-4599" in b["detail"] and b["applied"] is False
    assert post(client, "/bids/BBD-4599/reviews", body(), 404)["applied"] is False


def test_bbd_4501_complete(client):
    a = added(client, "BBD-4501")
    assert [m["standing"] for m in a["line_measures"]] == ["supported", "supported", "under the limit"]
    assert [m["standing"] for m in a["rule_measures"]] == ["met", "does not apply", "does not apply", "met"]
    assert a["lines_total"] == "USD 86,000.00" and a["evidence_needed"] == []


def test_bbd_4502_unsupported_lines(client):
    a = added(client, "BBD-4502")
    assert [m["standing"] for m in a["line_measures"]] == ["unsupported", "unsupported", "supported"]
    assert a["unsupported_lines"] == [1, 2] and len(a["evidence_needed"]) == 2


def test_bbd_4503_the_lines_do_not_add_up(client):
    m = added(client, "BBD-4503")["rule_measures"][0]
    assert m["standing"] == "not met"
    assert m["sentence"] == "The lines add up to USD 154,400.00; the bid asks for USD 164,400.00, USD 10,000.00 more than the lines."


def test_bbd_4504_a_point_the_pay_scale_does_not_hold(client):
    a = added(client, "BBD-4504")
    assert [m["standing"] for m in a["line_measures"]] == ["supported", "cannot tell"]


def test_a_save_is_a_draft_with_versions_and_refuses_a_wrong_word(client):
    first = post(client, "/bids/BBD-4501/reviews", body())
    second = post(client, "/bids/BBD-4501/reviews", body(proposal="Proposal: back to the department for evidence."))
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "back to the department for evidence"
    assert get(client, "/bids/BBD-4501")["status"] == "submitted"
    assert post(client, "/bids/BBD-4501/reviews", body(mark="approved"), 422)["applied"] is False
    assert post(client, "/bids/BBD-4501/reviews", body(proposal="approve it"), 422)["applied"] is False

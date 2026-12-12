"""The research system's rate decisions: the decision as published, the comparison of its statement with the one before,
the treasury file of the meeting, the figures worked out from the records, and the draft brief for the treasury
committee. The reads only read; the figures are the system's, so no brief works one out by hand."""

import re

from conftest import H

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def test_a_decision_reads_as_published_and_names_the_one_before(client):
    d = get(client, "/research/rate-decisions/CBD-4803")
    assert d["decided_on"] == "2026-04-10" and d["policy_rate_pct"] == 4.5 and d["previous_decision_id"] == "CBD-4802"
    assert d["next_meeting_on"] == "2026-05-22" and d["treasury_file_id"] == "TRV-4803"
    assert d["statement"][0] == {"paragraph": 1, "text": "The Rate Council of the Central Bank of Meridia decided today to "
                                                      "raise the policy rate by 25 basis points to 4.50 percent."}
    assert d["press_conference"]["held"] is True and len(d["press_conference"]["transcript"]) == 5
    assert d["briefs_saved"] == 0 and d["briefs"] == []
    assert "change_bp" not in d and "difference_bp" not in d
    assert get(client, "/research/rate-decisions/CBD-4801")["previous_decision_id"] is None
    assert "No rate decision with id CBD-4899" in get(client, "/research/rate-decisions/CBD-4899", 404)["detail"]


def test_the_decisions_fall_on_weekdays_six_weeks_apart_and_the_newest_is_the_one_the_press_reports(client, store):
    from datetime import date
    days = [date.fromisoformat(get(client, "/research/rate-decisions/CBD-48%02d" % n)["decided_on"]) for n in range(1, 9)]
    assert all(d.weekday() < 5 for d in days) and days == sorted(days)
    assert [(b - a).days for a, b in zip(days, days[1:])] == [42] * 7
    assert days[-1].isoformat() == "2026-11-06"
    assert "Central Bank of Meridia holds its policy rate" in store.data["news_articles"]["ART-6019"]["title"]


def test_the_comparison_lines_up_the_sentences_and_marks_each(client):
    c = get(client, "/research/rate-decisions/CBD-4807/comparison")
    assert c["previous_decision_id"] == "CBD-4806"
    assert c["counts"] == {"unchanged": 1, "changed": 3, "added": 1, "removed": 2}
    kinds = [(i["kind"], i["new"], i["previous"]) for i in c["items"]]
    assert ("removed", "", "P5") in kinds and ("added", "N3", "") in kinds and ("changed", "N5", "P6") in kinds
    first = c["items"][0]
    assert first["words_removed"] == ["keep", "at 4.50"] and first["words_added"] == ["lower", "by 25 basis points to 4.25"]
    assert c["sentence"] == "Against CBD-4806: 3 sentences changed, 1 added, 2 removed and 1 unchanged."
    one = get(client, "/research/rate-decisions/CBD-4803/comparison")
    assert one["counts"] == {"unchanged": 4, "changed": 1, "added": 0, "removed": 0}
    assert "no decision before CBD-4801" in get(client, "/research/rate-decisions/CBD-4801/comparison", 409)["detail"]


def test_the_treasury_file_gives_the_rate_view_and_the_positions(client):
    f = get(client, "/research/rate-decisions/CBD-4806/treasury-file")
    assert f["file_id"] == "TRV-4806" and f["prepared_on"] == "2026-08-13" and f["expected_rate_pct"] == 4.5
    assert f["rate_view"][1]["text"].startswith("We expect the Council to make its first cut at this meeting")
    assert [p["position_id"] for p in f["positions"]] == ["TRP-4811", "TRP-4812", "TRP-4813"]
    assert f["positions"][0] == {"position_id": "TRP-4811", "name": "Government bond portfolio held for liquidity",
                                 "pv01_usd": -41250, "pv01_limit_usd": 60000}


def test_the_figures_give_the_change_the_days_the_odds_and_the_positions(client):
    f = get(client, "/research/rate-decisions/CBD-4807/figures")
    assert (f["policy_rate_pct"], f["previous_rate_pct"], f["change_bp"]) == (4.25, 4.5, -25)
    assert (f["days_to_next_meeting"], f["days_from_bank_date_to_next_meeting"]) == (42, -18)
    assert f["view"] == {"file_id": "TRV-4807", "expected_rate_pct": 4.5, "difference_bp": -25}
    before, after = f["futures"]
    assert before["date"] == "2026-09-24" and before["working"] == "(4.38 - 4.45) / 0.25 = -0.28"
    assert before["odds"] == [{"move": "a cut of 25 basis points", "odds": 0.28}, {"move": "no change", "odds": 0.72}]
    assert after["front_implied_rate_pct"] == 4.25 and after["moves_expected"] == -0.4
    assert f["positions"][0]["value_change_at_the_move_usd"] == 1037500 and f["positions"][0]["limit_used_pct"] == 69.2
    assert f["missing"] == []
    assert "The rate view on file in TRV-4807 expects 4.25 percent" not in " ".join(f["sentences"])
    assert "The rate view on file in TRV-4807 expects 4.50 percent: the decision is 25 basis points below it." in f["sentences"]


def test_two_moves_or_more_give_the_two_outcomes_around_them():
    from bank.systems.research_rates import implied_odds
    o = implied_odds(95.50, 95.84)
    assert o["moves_expected"] == -1.36
    assert o["odds"] == [{"move": "a cut of 50 basis points", "odds": 0.36}, {"move": "a cut of 25 basis points", "odds": 0.64}]


def test_what_is_not_on_file_is_named_and_not_worked_out(client):
    f = get(client, "/research/rate-decisions/CBD-4808/figures")
    assert f["futures"][1] == {"when": "after the decision", "date": None, "odds": None,
                               "reason": "The treasury holds no futures prices for the day after the decision."}
    assert f["missing"] == ["The odds after the decision are not worked out: the treasury holds no futures prices for that day.",
                            "The press conference of CBD-4808 was held and its transcript is not on file."]
    assert get(client, "/research/rate-decisions/CBD-4808")["press_conference"]["transcript"] is None
    first = get(client, "/research/rate-decisions/CBD-4801/figures")
    assert first["change_bp"] is None and "no decision before CBD-4801" in first["missing"][0]


def test_a_brief_is_saved_as_a_draft_and_an_unknown_proposal_is_refused(client, store):
    body = {"rows": [{"part": "rate view", "mark": "agrees", "now": "keep the policy rate at 4.25 percent",
                      "before": "We expect the Council to keep the policy rate at 4.25 percent", "where": "TRV-4808 paragraph 2",
                      "reading": "The decision bears out the view."}],
            "proposal": "records missing", "brief_text": "Summary", "drafted_by": "a test"}
    r = client.post("/research/rate-decisions/CBD-4808/brief", headers=H, json=body)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["draft"]["version"] == 1
    assert get(client, "/research/rate-decisions/CBD-4808")["briefs_saved"] == 1
    assert store.data["rate_decisions"]["CBD-4808"]["policy_rate_pct"] == 4.25
    refused = client.post("/research/rate-decisions/CBD-4808/brief", headers=H, json=dict(body, proposal="sell the bonds"))
    assert refused.status_code == 422 and "Nothing was saved" in refused.json()["detail"]
    assert client.post("/research/rate-decisions/CBD-4899/brief", headers=H, json=body).status_code == 404
    assert get(client, "/research/rate-decisions/CBD-4808")["briefs_saved"] == 1


def test_the_texts_name_no_weekday_no_real_central_bank_and_no_dash(store):
    texts = [p["text"] for d in store.data["rate_decisions"].values() for p in d["statement"] + (d["press_conference"]["transcript"] or [])]
    texts += [p["text"] for f in store.data["treasury_files"].values() for p in f["rate_view"]]
    for t in texts:
        assert "\u2014" not in t and "yesterday" not in t.lower() and not any(w in t for w in WEEKDAYS)
        assert not re.search(r"Federal|Reserve|FOMC|Bank of England|European Central|dollar|euro\b", t)


def test_the_research_system_lists_twelve_operations(client):
    doc = client.get("/research/openapi.json").json()
    ops = sorted(op["operationId"] for item in doc["paths"].values() for op in item.values())
    assert len(ops) == 12
    for name in ("get_rate_decision", "get_statement_comparison", "get_treasury_rate_file", "work_out_decision_figures",
                 "save_decision_brief"):
        assert name in ops
    effects = {op["operationId"]: op["x-effect"] for item in doc["paths"].values() for op in item.values()}
    assert effects["save_decision_brief"] == "draft" and effects["work_out_decision_figures"] == "read"

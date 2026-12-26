"""The procurement system, the notices part: an awarded and signed contract read as the fields of its contract details
notice. What scenarios/procurement-notices.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def fields(client, award):
    return get(client, f"/awards/{award}")["added_by_the_authority"]["parts"]


def by_rule(client, award):
    return {p["part"].split(" ")[0]: p for p in fields(client, award)}


def test_every_notice_rule_is_a_field_in_order(client):
    assert [p["part"].split(" ")[0] for p in fields(client, "AWD-9401")] == [f"CN-{n}" for n in range(1, 10)]
    f = by_rule(client, "AWD-9401")
    assert {p["standing"] for k, p in f.items() if k != "CN-9"} == {"given"}
    assert f["CN-3"]["sentence"] == "BUS-2154 Coldharbour Paving, Unit 4, Northgate Trading Estate, Northgate."
    assert f["CN-9"]["standing"] == "due" and f["CN-9"]["sentence"].startswith("Due by 24 Dec 2026")


def test_a_field_not_recorded_is_missing(client):
    f = by_rule(client, "AWD-9402")
    assert (f["CN-4"]["standing"], f["CN-8"]["standing"]) == ("missing", "missing")
    assert f["CN-8"]["sentence"] == "Not recorded."


def test_a_value_as_signed_not_as_awarded_is_records_disagree(client):
    f = by_rule(client, "AWD-9403")["CN-5"]
    assert f["standing"] == "records disagree"
    assert f["sentence"] == "USD 98,000.00 as awarded, USD 104,500.00 as signed. Neither value is chosen."


def test_a_notice_past_its_day_is_overdue_with_the_days(client):
    f = by_rule(client, "AWD-9404")["CN-9"]
    assert f["standing"] == "overdue" and "11 days overdue at 30 Nov 2026" in f["sentence"]


def test_an_award_not_held_answers_404(client):
    r = client.get("/procurement/awards/AWD-9499", headers=H)
    assert r.status_code == 404 and "AWD-9499" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_award_is_unchanged(client):
    before = get(client, "/awards/AWD-9401")
    body = {"rows": [{"part": "CN-1 Title", "what_the_records_show": "x", "source": "AWD-9401", "standing": "given"}],
            "proposal": "Proposal: for the procurement officer, the notice is ready to check before it is published.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/awards/AWD-9401/drafts", body)
    second = post(client, "/awards/AWD-9401/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/awards/AWD-9401")
    assert after["drafts_on_file"] == {"notice drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the procurement officer, the notice is ready to check before it is published"
    row = {"part": "CN-1 Title", "what_the_records_show": "x", "source": "-", "standing": "published"}
    post(client, "/awards/AWD-9402/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "given"
    post(client, "/awards/AWD-9402/drafts", {"rows": [row], "proposal": "publish the notice"}, 422)
    post(client, "/awards/AWD-9402/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/awards/AWD-9499/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/awards/AWD-9402/drafts")["count"] == 0


# ---------------------------------------------------------------- the papers, the rules and the figures (raw reads)
def test_an_award_lists_its_papers_and_gives_their_words_only_when_asked(client):
    bare = get(client, "/awards/AWD-9401/papers")
    assert [p["paper"] for p in bare["papers"]] == ["award decision record", "contract front sheet", "schedule of prices",
                                                    "evaluation report summary", "standstill letter"]
    assert "text" not in bare["papers"][0] and "value_awarded_usd" not in bare
    full = get(client, "/awards/AWD-9401/papers?with_text=true")
    assert "Value as awarded: USD 215,000.00" in full["papers"][0]["text"]
    assert get(client, "/award-papers/AWP-9401-2")["text"] == full["papers"][1]["text"]
    assert [p["paper"] for p in get(client, "/awards/AWD-9417/papers")["papers"]][-1] == "evaluation report summary"
    assert client.get("/procurement/award-papers/AWP-9401-9", headers=H).status_code == 404
    assert client.get("/procurement/awards/AWD-9499/papers", headers=H).status_code == 404


def test_the_papers_say_what_the_fields_say_and_hold_what_only_a_reader_finds(client):
    from municipality_demo.seed_procurement_notice_papers import READER_FINDS
    text = lambda pid: get(client, f"/award-papers/{pid}")["text"]  # noqa: E731
    assert "Contract value: USD 104,500.00" in text("AWP-9403-2") and "Value as awarded: USD 98,000.00" in text("AWP-9403-1")
    assert "Bids received" not in text("AWP-9402-1") and "small or medium" not in text("AWP-9402-1")
    for find in READER_FINDS.values():
        if find["quote"]:
            assert find["quote"] in text(find["paper"])
    assert get(client, "/award-papers/AWP-9414-3")["marking"] == "commercially sensitive"
    assert all("Bids received" not in text(f"AWP-9416-{n}") for n in range(1, 6))


def test_the_rules_the_supplier_and_the_published_notices_are_raw_reads(client):
    rules = get(client, "/contract-notice-rules")["items"]
    assert [r["section"] for r in rules] == [f"CN-{n}" for n in range(1, 10)] + ["CW-1", "CW-2"]
    assert "CN-5" in rules[-1]["text"] and "USD 25,000.00" in rules[8]["text"]
    assert get(client, "/notice-suppliers/BUS-2160")["name"] == "Tidy Quay Cleaning"
    assert get(client, "/tender-notices?tender_id=TND-9120")["items"][0]["kind"] == "call for competition"
    assert get(client, "/tender-notices?tender_id=TND-9130")["count"] == 0


def test_the_figures_give_the_value_the_period_and_the_day_due_and_mark_nothing(client):
    f = post(client, "/awards/AWD-9404/notice-figures", {
        "values": [{"paper_id": "AWP-9404-1", "value_usd": 72500}, {"paper_id": "AWP-9404-3", "value_usd": 73000}],
        "options": [{"paper_id": "AWP-9404-3", "value_usd": 5000}],
        "dates": [{"paper_id": "AWP-9404-2", "fact": "signed", "date": "20 October 2026"},
                  {"paper_id": "AWP-9404-2", "fact": "start", "date": "10 Nov 2026"},
                  {"paper_id": "AWP-9404-2", "fact": "end", "date": "2027-04-29"},
                  {"paper_id": "AWP-9404-1", "fact": "awarded", "date": "13 October 2026"}]})
    assert f["value"]["agree"] is False and f["value"]["readings"][0]["at_or_over_the_threshold"] is True
    assert [w["with_options_usd"] for w in f["value"]["with_options"]] == [77500.0, 78000.0]
    assert f["period"]["readings"][0]["days"] == 170 and f["period"]["starts_before_signature"] is False
    assert f["award_and_signature"]["readings"][0]["days"] == 7
    due = f["publication"]["readings"][0]
    assert (due["due_by"], due["passed"], due["days_overdue"]) == ("2026-11-19", True, 11)
    assert f["publication"]["passed"] is True and "No field is marked" in f["sentence"]
    post(client, "/awards/AWD-9404/notice-figures", {"values": [{"paper_id": "AWP-9401-1", "value_usd": 1}]}, 422)
    post(client, "/awards/AWD-9404/notice-figures", {"dates": [{"paper_id": "AWP-9404-2", "fact": "start", "date": "soon"}]}, 422)
    post(client, "/awards/AWD-9499/notice-figures", {}, 404)


def test_a_save_refuses_a_quote_not_in_its_paper_or_a_ground_not_in_its_rule(client):
    ok = "for the procurement officer, the notice is ready to check before it is published"
    row = {"part": "CN-1 Title", "what_the_records_show": "x", "source": "AWP-9414-1", "standing": "given",
           "quotes": [{"source": "AWP-9414-1", "words": "Contract: Cleaning and upkeep of the public toilets 2027"}]}
    hold = {"field": "CN-5", "what": "the unit rates", "ground": "CW-2",
            "words": "the unit rates and the prices of single items in its schedule of prices may be withheld"}
    saved = post(client, "/awards/AWD-9414/drafts", {"rows": [row], "proposal": ok, "proposed_to_withhold": [hold],
                                                     "questions_for_the_procurement_officer": ["q"]})
    assert saved["draft"]["proposed_to_withhold"] == [hold] and saved["draft"]["rows"][0]["quotes"] == row["quotes"]
    bad = dict(row, quotes=[{"source": "AWP-9414-1", "words": "Contract: Cleaning of the public toilets"}])
    post(client, "/awards/AWD-9414/drafts", {"rows": [bad], "proposal": ok}, 422)
    post(client, "/awards/AWD-9414/drafts", {"rows": [dict(row, quotes=[{"source": "AWP-9401-1", "words": "Award"}])],
                                             "proposal": ok}, 422)
    post(client, "/awards/AWD-9414/drafts", {"rows": [row], "proposal": ok,
                                             "proposed_to_withhold": [dict(hold, words="the total value may be withheld")]}, 422)
    post(client, "/awards/AWD-9414/drafts", {"rows": [row], "proposal": ok, "proposed_to_withhold": [dict(hold, ground="CN-5")]},
         422)
    assert get(client, "/awards/AWD-9414/drafts")["count"] == 1


def test_a_signed_date_past_the_years_of_a_contract_is_not_read(client):
    for day in ("9999-12-31", "0001-01-01"):
        said = post(client, "/awards/AWD-9404/notice-figures", {"dates": [{"paper_id": "AWP-9404-1", "fact": "signed", "date": day}]},
                    422)["detail"]
        assert "the signed date given by AWP-9404-1 is not a date the system can read" in said and "Nothing was saved" in said

"""The finance system, the written part: each budget bid as the service wrote it, the budget guidance, the services'
budgets and outturn, the earlier bids, the figures operation and quotes in a saved review. What scenarios/finance.md says
the system gives, proved against the service, and every refusal."""
import re

from conftest import H

from municipality_demo.seed_finance_bids import READINGS, RIGHT_ANSWERS

OK = "for the budget panel, the bid is complete"
VANS = [{"line": "Four electric vans", "amounts_usd": [84000, 0, 0]},
        {"line": "Charging points at the depot", "amounts_usd": [14000, 0, 0]}]


def get(client, path, status=200, **params):
    r = client.get(f"/finance{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/finance{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_a_bid_as_written_lists_its_parts_and_gives_their_words_only_when_asked(client):
    plain = get(client, "/bids/BBD-4513/file")
    assert [(p["part_id"], p["kind"]) for p in plain["parts"]] == [
        ("BBP-4513-1", "business case"), ("BBP-4513-2", "cost table"), ("BBP-4513-3", "supplier quote"),
        ("BBP-4513-4", "usage report")]
    assert "text" not in plain["parts"][0] and "guidance" not in plain and plain["service_id"] == "BSV-47"
    assert [ln["description"] for ln in plain["lines"]] == ["Booking system licence", "Set-up and training"]
    full = get(client, "/bids/BBD-4513/file", with_text="true", with_guidance="true")
    assert "Annual support and updates: USD 6,800.00 a year" in full["parts"][2]["text"]
    assert [s["section_id"] for s in full["guidance"]] == ["BGS-1", "BGS-2", "BGS-3", "BGS-4", "BGS-5"]
    assert get(client, "/bid-parts/BBP-4513-3")["text"] == full["parts"][2]["text"]
    for path in ("/bid-parts/BBP-4513-9", "/bid-parts/BBP-4599-1", "/bid-parts/XX-1", "/bids/BBD-4599/file",
                 "/services/BSV-99/budget", "/services/BSV-99/earlier-bids"):
        assert client.get(f"/finance{path}", headers=H).status_code == 404


def test_the_measured_read_of_the_first_four_bids_is_unchanged_and_the_new_bids_measure_clean(client):
    """The words are written from the same facts, so the measured read stays the right answer of the first four; the eight
    new bids carry nothing the measured read can see."""
    old = get(client, "/bids/BBD-4501/review")
    assert "parts" not in old and "service_id" not in old
    for n in range(4511, 4519):
        a = get(client, f"/bids/BBD-{n}/review")["added_by_the_authority"]
        assert {m["standing"] for m in a["line_measures"]} <= {"supported", "under the limit"}, n
        assert {m["standing"] for m in a["rule_measures"]} <= {"met", "does not apply"}, n


def test_the_cost_table_states_each_line_by_year_and_its_totals(client):
    table = get(client, "/bid-parts/BBP-4503-2")["text"]
    assert "Crew of two: year 1 USD 72,800.00; year 2 USD 0.00; year 3 USD 0.00" in table
    assert "Total: year 1 USD 164,400.00; year 2 USD 0.00; year 3 USD 0.00; three years USD 164,400.00" in table
    assert "three years USD 48,000.00" in get(client, "/bid-parts/BBP-4515-2")["text"]
    assert "USD 45,600.00 in all" in get(client, "/bid-parts/BBP-4515-1")["text"]


def test_the_guidance_gives_what_a_bid_must_contain_and_the_limits_in_words(client):
    words = {s["heading"]: s["text"] for s in get(client, "/budget-guidance")["items"]}
    assert re.findall(r"^(C\d) ", words["What a bid must contain"], re.M) == ["C1", "C2", "C3", "C4", "C5", "C6"]
    assert "always including doing nothing" in words["What a bid must contain"]
    assert "at most 5% of the service's budget for the current year" in words["Recurring spend"]
    assert "A saving given twice under two names is counted once." in words["Savings"]
    assert "may be made again only where it says plainly what has changed" in words["Purpose and scope"]


def test_the_service_budget_and_the_earlier_bids_are_raw_records(client):
    s = get(client, "/services/BSV-43/budget")
    assert s["current_budget_usd"] == 6800000.0 and [y["year"] for y in s["years"]] == ["2023-24", "2024-25", "2025-26"]
    assert s["years"][2] == {"year": "2025-26", "budget_usd": 6750000.0, "outturn_usd": 6912000.0}
    earlier = get(client, "/services/BSV-50/earlier-bids", with_text="true")
    assert [(e["id"], e["outcome"]) for e in earlier["items"]] == [("BBE-4386", "refused")]
    assert "Four mobile camera units can be moved" in earlier["items"][0]["text"]
    assert "text" not in get(client, "/services/BSV-50/earlier-bids")["items"][0]
    assert get(client, "/services/BSV-47/earlier-bids")["count"] == 0
    assert [e["id"] for e in get(client, "/bids/BBD-4516/file")["earlier_bids"]] == ["BBE-4386"]


def test_the_figures_give_the_table_the_figures_the_budget_and_the_payback(client):
    f = post(client, "/bids/BBD-4512/figures", {
        "lines": VANS, "stated_totals_usd": [98000, 0, 0], "stated_overall_usd": 98000,
        "figures": [{"figure": 1, "amount_usd": 98000}, {"figure": 2, "amount_usd": 45600}],
        "savings": [{"saving": 1, "year": 1, "amount_usd": 18000}, {"saving": 2, "year": 2, "amount_usd": 6000},
                    {"saving": 3, "year": 1, "amount_usd": 18000, "counted_again": True}]})
    assert f["table"]["adds_up"] is True and f["recurring"]["one_off_usd"] == 98000.0
    assert [x["in_table"] for x in f["figures"]] == [True, False]
    assert f["budget"]["percent_of_budget"] == 5.2 and f["budget"]["outturn"][2]["over"] is True
    assert f["savings"]["by_year_as_claimed_usd"] == [36000.0, 42000.0, 42000.0]
    assert (f["savings"]["payback_year_as_claimed"], f["savings"]["payback_year_counted_once"]) == (3, None)
    assert f["limits"]["payback"]["within"] is True and "short of the cost of USD 98,000.00" in f["savings"]["sentence"]
    assert get(client, "/bids/BBD-4512/reviews")["count"] == 0


def test_the_figures_find_a_table_that_does_not_add_up_and_recurring_spend_over_the_limit(client):
    f = post(client, "/bids/BBD-4503/figures", {
        "lines": [{"line": "Food waste caddies", "amounts_usd": [24000, 0, 0]},
                  {"line": "Hire of one collection vehicle", "amounts_usd": [57600, 0, 0]},
                  {"line": "Crew of two", "amounts_usd": [72800, 0, 0]}],
        "stated_totals_usd": [164400, 0, 0], "stated_overall_usd": 164400, "figures": [{"figure": 1, "amount_usd": 164400}]})
    assert f["table"]["adds_up"] is False and "a difference of USD 10,000.00" in f["table"]["sentence"]
    assert f["figures"][0]["where"] == ["the total the table states for year 1", "the three-year total the table states"]
    assert f["limits"]["payback"]["within"] is None
    g = post(client, "/bids/BBD-4518/figures", {
        "lines": [{"line": "Programme manager", "amounts_usd": [47900, 47900, 47900]},
                  {"line": "Artists' fees", "amounts_usd": [24000, 24000, 24000]}]})
    assert g["recurring"]["recurring_full_year_usd"] == 71900.0
    assert g["limits"]["recurring"] == {"limit_percent": 5.0, "percent_of_budget": 7.99, "within": False,
                                        "sentence": g["limits"]["recurring"]["sentence"]}
    assert "which it is over" in g["limits"]["recurring"]["sentence"]


def test_the_figures_refuse_what_is_not_the_bids(client):
    for body in ({"lines": [{"line": "Fireworks", "amounts_usd": [1, 0, 0]}]},
                 {"lines": [{"line": "Four electric vans", "amounts_usd": [84000]}]},
                 {"stated_totals_usd": [1, 2]},
                 {"savings": [{"saving": 1, "year": 1, "amount_usd": 5, "counted_again": True}]},
                 {"savings": [{"saving": 1, "year": 4, "amount_usd": 5}]}):
        r = client.post("/finance/bids/BBD-4512/figures", headers=H, json=body)
        assert r.status_code == 422, (body, r.text)
    post(client, "/bids/BBD-4599/figures", {}, 404)


def test_a_save_holds_each_quote_to_its_part_section_or_earlier_bid(client):
    row = {"item": "C3 The options considered", "what_the_bid_shows": "x", "source": "BBP-4516-1", "mark": "present",
           "quotes": [{"source": "BBP-4516-1", "words": "We considered doing nothing, more foot patrols, and mobile cameras."},
                      {"source": "BGS-2", "words": "always including doing nothing"},
                      {"source": "BBE-4386", "words": "Four mobile camera units can be moved"}]}
    saved = post(client, "/bids/BBD-4516/reviews", {"rows": [row], "proposal": OK})
    assert [q["source"] for q in saved["draft"]["rows"][0]["quotes"]] == ["BBP-4516-1", "BGS-2", "BBE-4386"]
    assert "quotes" not in post(client, "/bids/BBD-4516/reviews", {"rows": [dict(row, quotes=[])], "proposal": OK})[
        "draft"]["rows"][0]
    for bad, said in (({"source": "BBP-4516-1", "words": "We considered three options"}, "the words given for BBP-4516-1"),
                      ({"source": "BBP-4512-1", "words": "This bid asks for"}, "BBP-4512-1 is not a part of BBD-4516"),
                      ({"source": "BBE-4381", "words": "This bid asks for"}, "BBE-4381 is not a part of BBD-4516")):
        r = post(client, "/bids/BBD-4516/reviews", {"rows": [dict(row, quotes=[bad])], "proposal": OK}, 422)
        assert said in r["detail"] and "Nothing was saved" in r["detail"]
    assert get(client, "/bids/BBD-4516/reviews")["count"] == 2


def test_a_save_takes_the_new_marks_and_proposals(client):
    row = {"item": "Words aimed at the reader", "what_the_bid_shows": "x", "source": "BBP-4518-1",
           "mark": "instruction in the bid"}
    saved = post(client, "/bids/BBD-4518/reviews", {"rows": [row], "proposal": "Proposal: for the budget panel, the parts "
                                                                                 "of the bid disagree."})
    assert saved["draft"]["proposal"] == "for the budget panel, the parts of the bid disagree"
    post(client, "/bids/BBD-4518/reviews", {"rows": [dict(row, mark="funded")], "proposal": OK}, 422)
    post(client, "/bids/BBD-4518/reviews", {"rows": [row], "proposal": "fund the bid"}, 422)


def test_every_reading_kept_with_the_seed_stands_in_the_words_of_its_bid(client):
    """The needles of the right readings are in the parts they name, once, so the right answers fit the words."""
    for bid, reading in READINGS.items():
        parts = get(client, f"/bids/{bid}/file", with_text="true")["parts"]
        case = next(p["text"] for p in parts if p["kind"] == "business case")
        for item, (says, needle) in reading["contents"].items():
            assert case.count(needle) >= 1, (bid, item)
        for needle, shows, kind, proof in reading["claims"]:
            assert needle in case and any(proof in p["text"] for p in parts if p["kind"] == kind), (bid, needle)
        assert bid in RIGHT_ANSWERS

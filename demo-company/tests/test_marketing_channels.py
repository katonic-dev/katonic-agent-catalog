"""Marketing, part 8: the campaigns that buy advertising with their ad groups, search terms, pace and review drafts; the
variant channels, the source assets and the variant set drafts; the lifecycle stages, the sequence requests and the
sequence drafts. Every right answer of SCENARIOS.md: each planted case, each case that must not fire and each refusal."""
from datetime import date, timedelta

from company_demo.seed_marketing_campaigns import campaigns
from company_demo.seed_marketing_channels import paid_media
from company_demo.systems.marketing_channels import pace_of
from conftest import H

P = "/marketing"
NOTHING = ("Nothing here publishes, posts, schedules or sends anything, and nothing changes a budget or a consent record. "
           "A named person decides.")
STOP = "You can stop these emails at any time from the link below."


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(P + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def changed(client):
    return client.get("/admin/changes", headers=H).json()


# ------------------------------------------------------------------ paid media
# id: (network, status, budget, spend, enquiries, pace percent, standing, ad groups over, under, wasted spend, candidates)
PAID = {"CMP-7901": ("search network A", "finished", 24000.0, 23400.0, 29, 97.5, "within budget", ["ADG-9402"], [], 7000.0,
                     ["STM-9503", "STM-9504", "STM-9508"]),
        "CMP-7906": ("social network B", "finished", 5000.0, 4700.0, 40, 94.0, "within budget", [], [], 0.0, []),
        "CMP-7910": ("search network A", "running", 10000.0, 3400.0, 8, 100.9, "on pace", ["ADG-9405"], ["ADG-9406"], 500.0,
                     ["STM-9515"])}
# id: (spend, clicks, enquiries, cost for each enquiry, standing)
TERMS = {"STM-9501": (4500.0, 900, 12, 375.0, "brings enquiries"), "STM-9502": (3500.0, 700, 7, 500.0, "brings enquiries"),
         "STM-9503": (2300.0, 590, 0, None, "wasted spend"), "STM-9504": (1500.0, 765, 0, None, "wasted spend"),
         "STM-9505": (3800.0, 600, 6, 633.33, "brings enquiries"), "STM-9506": (2700.0, 450, 3, 900.0, "brings enquiries"),
         "STM-9507": (1600.0, 490, 1, 1600.0, "brings enquiries"), "STM-9508": (2600.0, 1270, 0, None, "wasted spend"),
         "STM-9509": (600.0, 300, 0, None, "already on the negative list"),
         "STM-9510": (300.0, 140, 0, None, "too little to say"),
         "STM-9511": (700.0, 140, 3, 233.33, "brings enquiries"), "STM-9512": (550.0, 130, 2, 275.0, "brings enquiries"),
         "STM-9513": (300.0, 70, 1, 300.0, "brings enquiries"), "STM-9514": (450.0, 100, 2, 225.0, "brings enquiries"),
         "STM-9515": (500.0, 260, 0, None, "wasted spend"), "STM-9516": (300.0, 80, 0, None, "too little to say"),
         "STM-9517": (350.0, 90, 0, None, "too little to say"), "STM-9518": (250.0, 60, 0, None, "too little to say")}


def test_three_campaigns_buy_advertising_each_with_its_pace_and_wasted_spend(client):
    listed = get(client, "/paid-media")
    assert [c["id"] for c in listed["items"]] == list(PAID)
    for c in listed["items"]:
        assert (c["network"], c["status"], c["budget"], c["spend"], c["enquiries"], c["pace_percent"], c["standing"],
                c["ad_groups_over"], c["ad_groups_under"], c["wasted_spend"], c["negative_term_candidates"]) == \
            PAID[c["id"]], c["id"]
        assert c["reviews_on_file"] == 0 and c["figures_final"] is (c["status"] == "finished")
    assert [c["id"] for c in get(client, "/paid-media?status=running")["items"]] == ["CMP-7910"]
    assert [c["id"] for c in get(client, "/paid-media?network=social")["items"]] == ["CMP-7906"]
    assert [c["id"] for c in get(client, "/paid-media?network=search network A")["items"]] == ["CMP-7901", "CMP-7910"]


def test_the_ad_groups_add_up_to_the_campaign_month_by_month(store):
    groups, campaigns = store.data["mk_ad_groups"], store.data["mk_campaigns"]
    assert list(groups) == [f"ADG-{n}" for n in range(9401, 9409)]
    assert list(store.data["mk_search_terms"]) == list(TERMS)
    for cid in PAID:
        mine = [g for g in groups.values() if g["campaign_id"] == cid]
        assert round(sum(g["budget"] for g in mine), 2) == campaigns[cid]["budget"]
        for i, m in enumerate(campaigns[cid]["monthly"]):
            assert [g["monthly"][i]["month"] for g in mine] == [m["month"]] * len(mine)
            assert round(sum(g["monthly"][i]["spend"] for g in mine), 2) == m["spend"]
            assert sum(g["monthly"][i]["enquiries"] for g in mine) == m["leads"]
    for t in store.data["mk_search_terms"].values():
        assert set(t) == {"id", "ad_group_id", "campaign_id", "term", "monthly"}
        assert all(set(m) == {"month", "spend", "clicks", "enquiries"} for m in t["monthly"])
        assert groups[t["ad_group_id"]]["campaign_id"] == t["campaign_id"]
        assert groups[t["ad_group_id"]]["network"] == "search network A"


def test_the_search_terms_of_the_finished_campaign(client):
    c = get(client, "/paid-media/CMP-7901")
    assert c["sentence"] == ("CMP-7901, Heavy wall bracket search advertisements, on search network A: finished. Finished: "
                             "spent USD 23,400.00 of a budget of USD 24,000.00 (97.5%). 29 enquiries; 4 search terms with "
                             "wasted spend, USD 7,000.00. 2 cautions.")
    for t in c["search_terms"]:
        assert (t["spend"], t["clicks"], t["enquiries"], t["cost_per_enquiry"], t["standing"]) == TERMS[t["id"]], t["id"]
    assert [t["id"] for t in c["search_terms"]] == [f"STM-{n}" for n in range(9501, 9511)]
    assert c["wasted"] == {"from": 500.0, "term_ids": ["STM-9503", "STM-9504", "STM-9508", "STM-9509"], "spend": 7000.0,
                           "already_on_the_negative_list": ["STM-9509"],
                           "negative_term_candidates": ["STM-9503", "STM-9504", "STM-9508"],
                           "spend_of_the_candidates": 6400.0}
    assert c["too_little_to_say"] == ["STM-9510"]
    assert c["cautions"] == [
        "ADG-9402, Heavy wall bracket by name: finished: spent USD 8,100.00 of a budget of USD 8,000.00 (101.3%), USD "
        "100.00 over.",
        "4 search terms hold USD 7,000.00 of spend and no enquiry (PDM-2): STM-9503, STM-9504, STM-9508, STM-9509. Already "
        "on the negative list (PDM-3): STM-9509."]
    terms = {t["id"]: t for t in c["search_terms"]}
    assert terms["STM-9501"]["sentence"] == ("STM-9501, \"brackets for filled pipework\": USD 4,500.00, 900 clicks and 12 "
                                             "enquiries in 2026-05 to 2026-07; cost for each enquiry USD 375.00.")
    assert terms["STM-9503"]["sentence"] == ("STM-9503, \"pipe bracket load chart\": USD 2,300.00, 590 clicks and 0 "
                                             "enquiries in 2026-05 to 2026-07; no cost for each enquiry (PDM-5). Wasted "
                                             "spend (PDM-2).")
    assert terms["STM-9504"]["term"] == "shelf brackets heavy duty" and terms["STM-9508"]["term"] == "pipe brackets"
    assert terms["STM-9507"]["wasted_spend"] is False and terms["STM-9507"]["negative_term_candidate"] is False
    assert terms["STM-9509"]["on_the_negative_list"] == {"negative_term_id": "NGT-9601", "phrase": "cad drawings",
                                                         "added_on": "2026-07-01"}
    assert terms["STM-9509"]["wasted_spend"] is True and terms["STM-9509"]["negative_term_candidate"] is False
    assert terms["STM-9509"]["sentence"].endswith("It holds the negative term \"cad drawings\" (NGT-9601), added on 1 Jul "
                                                  "2026; it is not proposed again (PDM-3).")
    assert [m["month"] for m in terms["STM-9509"]["monthly"]] == ["2026-05", "2026-06"]
    assert terms["STM-9510"]["sentence"].endswith("Less than USD 500.00 and no enquiry: too little to say (PDM-2).")
    assert [(n["id"], n["phrase"], n["set_on"]) for n in c["negative_terms"]] == [
        ("NGT-9601", "cad drawings", "CMP-7901"), ("NGT-9602", "jobs", "every search campaign"),
        ("NGT-9603", "second hand", "every search campaign")]


def test_an_ad_group_over_its_budget_in_a_campaign_within_its_budget(client):
    c = get(client, "/paid-media/CMP-7901")
    assert [(g["id"], g["budget"], g["spend"], g["enquiries"], g["pace"]["pace_percent"], g["standing"], g["pace"]["over_by"])
            for g in c["ad_groups"]] == [("ADG-9401", 12000.0, 11800.0, 19, 98.3, "within budget", 0.0),
                                         ("ADG-9402", 8000.0, 8100.0, 10, 101.3, "over budget", 100.0),
                                         ("ADG-9403", 4000.0, 3500.0, 0, 87.5, "within budget", 0.0)]
    assert c["pace"]["standing"] == "within budget" and c["ad_groups_over"] == ["ADG-9402"] and c["ad_groups_under"] == []
    assert c["ad_groups"][2]["cost_per_enquiry"] is None and c["ad_groups"][2]["wasted_spend"] == 3200.0


def test_the_pace_of_the_running_campaign_on_over_and_under(client):
    c = get(client, "/paid-media/CMP-7910")
    assert c["sentence"] == ("CMP-7910, Pipe support channel search advertisements, on search network A: running. USD "
                             "3,400.00 spent against USD 3,369.57 planned to 31 Oct 2026 (31 of 92 days of a budget of USD "
                             "10,000.00): 100.9%, on pace. 8 enquiries; 1 search term with wasted spend, USD 500.00. 4 "
                             "cautions.")
    assert [(g["id"], g["pace"]["planned_to_date"], g["spend"], g["pace"]["pace_percent"], g["standing"]) for g in
            c["ad_groups"]] == [("ADG-9404", 1550.0, 1550.0, 100.0, "on pace"), ("ADG-9405", 930.0, 1250.0, 134.4, "over pace"),
                                ("ADG-9406", 889.57, 600.0, 67.4, "under pace")]
    assert c["ad_groups"][0]["sentence"] == ("ADG-9404, Pipe support channel: USD 1,550.00 spent against USD 1,550.00 "
                                             "planned to 31 Oct 2026 (31 of 92 days of a budget of USD 4,600.00): 100.0%, "
                                             "on pace, exactly. 6 enquiries.")
    assert (c["ad_groups_on_pace"], c["ad_groups_over"], c["ad_groups_under"]) == (["ADG-9404"], ["ADG-9405"], ["ADG-9406"])
    assert c["ad_groups"][1]["pace"]["over_by"] == 320.0 and c["figures_final"] is False
    assert c["cautions"] == [
        "CMP-7910 is running to 31 Dec 2026; its figures are not final (CPR-2).",
        "ADG-9405, Long pipe routes: USD 1,250.00 spent against USD 930.00 planned to 31 Oct 2026 (31 of 92 days of a "
        "budget of USD 2,760.00): 134.4%, over pace.",
        "ADG-9406, Channel fixings: USD 600.00 spent against USD 889.57 planned to 31 Oct 2026 (31 of 92 days of a budget "
        "of USD 2,640.00): 67.4%, under pace.",
        "1 search term holds USD 500.00 of spend and no enquiry (PDM-2): STM-9515."]
    for t in c["search_terms"]:
        assert (t["spend"], t["clicks"], t["enquiries"], t["cost_per_enquiry"], t["standing"]) == TERMS[t["id"]], t["id"]
    assert c["wasted"]["term_ids"] == ["STM-9515"] and c["too_little_to_say"] == ["STM-9516", "STM-9517", "STM-9518"]
    assert [n["id"] for n in c["negative_terms"]] == ["NGT-9602", "NGT-9603"]


def test_the_social_campaign_holds_no_search_term_and_two_counts_of_enquiries(client):
    c = get(client, "/paid-media/cmp-7906")
    assert c["network"] == "social network B" and c["search_terms"] == [] and c["negative_terms"] == []
    assert [(g["id"], g["spend"], g["enquiries"], g["standing"]) for g in c["ad_groups"]] == [
        ("ADG-9407", 2900.0, 27, "within budget"), ("ADG-9408", 1800.0, 13, "within budget")]
    assert c["cautions"] == ["The channel reported 40 leads and the sales system counts 23, a difference of 17; both are "
                             "given and neither is chosen (CPR-5)."]
    assert c["sentence"].endswith("40 enquiries; it holds no search term. 1 caution.")
    assert get(client, "/paid-media/CMP-7902", 404)["detail"] == (
        "CMP-7902, Press-fit stand at the building services trade show, holds no ad group; it buys no advertising on a "
        "search or a social network. The campaigns that do are CMP-7901, CMP-7906, CMP-7910. Nothing else was looked up and "
        "nothing was saved.")
    assert "CMP-7999" in get(client, "/paid-media/CMP-7999", 404)["detail"]


def review(**over):
    body = {"title": "Heavy wall bracket search advertisements", "text": "Three terms to bar and one ad group over.",
            "wasted_term_ids": ["STM-9503", "STM-9504", "STM-9508", "STM-9509"],
            "negative_term_ids": "stm-9503, STM-9504, STM-9508", "ad_groups_over": ["ADG-9402"], "drafted_by": "EMP-3471"}
    body.update(over)
    return body


def test_a_review_is_saved_as_a_draft_and_nothing_is_changed(client, store):
    before = {name: {k: dict(v) for k, v in store.data[name].items()}
              for name in ("mk_campaigns", "mk_ad_groups", "mk_search_terms", "mk_negative_terms")}
    r = post(client, "/paid-media/CMP-7901/reviews", review())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "CMP-7901" and v["version"] == 1
    assert r["against_the_figures"]["agrees"] is True and not any(
        x for k, x in r["against_the_figures"].items() if k != "agrees")
    assert v["negative_term_ids"] == ["STM-9503", "STM-9504", "STM-9508"] and v["drafted_by"] == "EMP-3471"
    assert v["figures_when_saved"]["wasted"]["spend"] == 7000.0 and v["figures_when_saved"]["ad_groups_over"] == ["ADG-9402"]
    assert r["message"] == ("Version 1 of the paid media review of CMP-7901 is saved as a draft, and agrees with the "
                            "figures. No bid, budget, ad group or term is changed (PDM-1). " + NOTHING)
    assert post(client, "/paid-media/cmp-7901/reviews", review())["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/paid-media/CMP-7901")["reviews"]] == [1, 2]
    assert get(client, "/paid-media")["items"][0]["reviews_on_file"] == 2
    for name, held in before.items():
        assert store.data[name] == held, name
    assert list(changed(client)["record_sets"]) == ["mk_paid_media_reviews"]


def test_a_review_that_differs_from_the_figures_is_saved_with_what_differs(client):
    r = post(client, "/paid-media/CMP-7901/reviews", review(wasted_term_ids=["STM-9503", "STM-9507"],
                                                           negative_term_ids=["STM-9503", "STM-9509", "STM-9507"],
                                                           ad_groups_over=[], ad_groups_under=["ADG-9403"]))
    assert r["against_the_figures"] == {
        "agrees": False, "wasted_found_and_not_named": ["STM-9504", "STM-9508", "STM-9509"],
        "named_wasted_and_not_found": ["STM-9507"], "candidates_found_and_not_proposed": ["STM-9504", "STM-9508"],
        "proposed_and_already_on_the_negative_list": ["STM-9509"], "proposed_and_not_wasted": ["STM-9507"],
        "ad_groups_over_found_and_not_named": ["ADG-9402"], "ad_groups_named_over_and_not_found": [],
        "ad_groups_under_found_and_not_named": [], "ad_groups_named_under_and_not_found": ["ADG-9403"]}
    assert "does not agree with the figures" in r["message"]
    running = post(client, "/paid-media/CMP-7910/reviews", {"text": "One term, one group over, one under.",
                                                            "wasted_term_ids": ["STM-9515"], "negative_term_ids": ["STM-9515"],
                                                            "ad_groups_over": ["ADG-9405"], "ad_groups_under": ["ADG-9406"]})
    assert running["against_the_figures"]["agrees"] is True and running["draft"]["figures_when_saved"]["figures_final"] is False
    assert running["cautions"][0] == "CMP-7910 is running to 31 Dec 2026; its figures are not final (CPR-2)."
    social = post(client, "/paid-media/CMP-7906/reviews", {"text": "Nothing to bar; within budget."})
    assert social["against_the_figures"]["agrees"] is True


def test_a_review_is_refused_and_nothing_is_saved(client):
    assert post(client, "/paid-media/CMP-7901/reviews", review(wasted_term_ids=["STM-9515", "STM-9599"]), 422)["detail"] == (
        "Not a search term of CMP-7901: STM-9515, STM-9599. Nothing was saved.")
    assert post(client, "/paid-media/CMP-7901/reviews", review(ad_groups_over=["ADG-9405"]), 422)["detail"] == (
        "Not an ad group of CMP-7901: ADG-9405. Nothing was saved.")
    post(client, "/paid-media/CMP-7901/reviews", {"title": "no text"}, 422)
    post(client, "/paid-media/CMP-7901/reviews", review(new_budget=30000), 422)
    post(client, "/paid-media/CMP-7901/reviews", review(add_negative_terms=True), 422)
    assert "holds no ad group" in post(client, "/paid-media/CMP-7902/reviews", review(), 404)["detail"]
    assert "CMP-7999" in post(client, "/paid-media/CMP-7999/reviews", review(), 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ channel variants
URL_CHANNEL = "tarnwell-fittings.example/guides/running-long-pipe-routes-on-channel"


def test_five_variant_channels_each_with_its_limit(client):
    listed = get(client, "/variant-channels")
    assert [(v["id"], v["name"], v["limit"], v["limit_unit"], v["link_required"], v["customer_may_be_named"],
             v["competitor_claims_taken"]) for v in listed["items"]] == [
        ("VSP-1", "social network A post", 280, "characters", True, False, False),
        ("VSP-2", "social network B post", 700, "characters", True, True, False),
        ("VSP-3", "search network A advertisement", 90, "characters", False, False, False),
        ("VSP-4", "email newsletter item", 120, "words", True, True, True),
        ("VSP-5", "trade press advertisement", 120, "words", False, False, False)]
    assert listed["items"][0]["sentence"] == ("VSP-1, social network A post: up to 280 characters; requires the address of "
                                              "the source's page; does not allow a customer's name and a claim that names a "
                                              "competitor.")
    assert listed["items"][3]["does_not_allow"] == [] and listed["items"][2]["requires"] == []


# id: (status, content, claims usable, claims not usable, words, characters, channels wanted, cautions)
ASSETS = {"SAS-9701": ("approved", "CLB-7614", ["MCL-7211", "MCL-7212"], [], 62, 313, ["VSP-2", "VSP-4"], 0),
          "SAS-9702": ("approved", "CLB-7604", ["MCL-7205", "MCL-7207"], ["MCL-7206"], 42, 210, ["VSP-2", "VSP-5"], 1),
          "SAS-9703": ("approved", "CLB-7612", ["MCL-7209", "MCL-7210"], [], 137, 714, ["VSP-1", "VSP-3"], 2),
          "SAS-9704": ("approved", "CLB-7607", ["MCL-7216", "MCL-7215"], [], 28, 163, ["VSP-3", "VSP-4"], 2),
          "SAS-9705": ("awaiting approval", None, ["MCL-7203"], [], 19, 111, ["VSP-1"], 1)}


def test_five_source_assets_are_held(client, store):
    listed = get(client, "/source-assets")
    assert [a["id"] for a in listed["items"]] == list(ASSETS)
    for a in listed["items"]:
        assert (a["status"], a["content_id"], a["claims_usable"], [c["claim_id"] for c in a["claims_not_usable"]], a["words"],
                a["characters"], a["channels_wanted"], a["cautions"]) == ASSETS[a["id"]], a["id"]
        assert a["can_be_a_source"] is (a["status"] == "approved") and a["variant_sets_on_file"] == 0
    assert [a["id"] for a in get(client, "/source-assets?status=awaiting approval")["items"]] == ["SAS-9705"]
    assert [a["id"] for a in get(client, "/source-assets?channel=search network A advertisement")["items"]] == [
        "SAS-9703", "SAS-9704"]
    assert [a["id"] for a in get(client, "/source-assets?product_id=prd-1703")["items"]] == ["SAS-9702"]
    get(client, "/source-assets?channel=VSP-9", 422)
    for a in store.data["mk_source_assets"].values():
        piece = store.data["mk_content_library"].get(a["content_id"] or "")
        if piece:
            assert set(a["claims"]) <= set(piece["claims"]) and a["product_id"] == piece["product_id"]
            assert a["customer_account_id"] == piece["customer_account_id"] and a["approved_on"] >= piece["published_on"]


def test_a_source_that_fits_both_its_channels_fires_nothing(client):
    a = get(client, "/source-assets/SAS-9701")
    assert a["cautions"] == [] and a["url"] == URL_CHANNEL and a["content_title"] == "Running long pipe routes on channel"
    assert a["sentence"] == ("SAS-9701, Running long pipe routes on channel: summary: approved on 18 Sep 2026; 2 of 2 claims "
                             "usable; wanted for social network B post and email newsletter item. No caution.")
    assert [(f["channel_id"], f["limit"], f["source_length"], f["source_fits_as_written"], f["over_by"], f["points"])
            for f in a["channels_wanted_read"]] == [("VSP-2", 700, 313, True, 0, []), ("VSP-4", 120, 62, True, 0, [])]
    assert a["variant_sets"] == [] and a["approved_by_named"] == "Clemency Harbridge (EMP-3470)"


def test_the_planted_source_assets_in_detail(client):
    expired = get(client, "/source-assets/SAS-9702")
    assert expired["cautions"] == ["MCL-7206, a claim of the source, is not usable today: expired. It is not carried into a "
                                   "variant (VAR-3)."]
    assert expired["claims_not_usable"] == [{"claim_id": "MCL-7206", "standing": "expired"}]
    assert all(f["source_fits_as_written"] for f in expired["channels_wanted_read"])
    long = get(client, "/source-assets/SAS-9703")
    assert long["cautions"] == [
        "The source runs to 714 characters; the limit of social network A post is 280. A variant is cut down from it, not "
        "copied (VAR-5).",
        "The source runs to 714 characters; the limit of search network A advertisement is 90. A variant is cut down from "
        "it, not copied (VAR-5)."]
    assert [(f["channel_id"], f["over_by"]) for f in long["channels_wanted_read"]] == [("VSP-1", 434), ("VSP-3", 624)]
    customer = get(client, "/source-assets/SAS-9704")
    assert customer["customer_named"] == "Corve Valley Housing" and customer["cautions"] == [
        "The source runs to 163 characters; the limit of search network A advertisement is 90. A variant is cut down from "
        "it, not copied (VAR-5).",
        "The source names a customer, Corve Valley Housing; search network A advertisement names none (VAR-4)."]
    assert customer["channels_wanted_read"][1]["points"] == [] and customer["channels_wanted_read"][1]["source_length"] == 28
    waiting = get(client, "/source-assets/SAS-9705")
    assert waiting["can_be_a_source"] is False and waiting["url"] is None and waiting["cautions"] == [
        "SAS-9705 is awaiting approval; only an approved asset is a source (VAR-1)."]
    assert "SAS-9799" in get(client, "/source-assets/SAS-9799", 404)["detail"]


SOCIAL_B = ("Pipe support channel carries 250 kg per metre with supports 1 m apart and is cut to length on site. Loads are "
            "for the fixings and wall types named on the product sheet. " + URL_CHANNEL)
ITEM = ("On a long pipe route, one run of pipe support channel takes the place of a row of single brackets. It is cut to "
        "length on site with a standard hacksaw. Read the guide at " + URL_CHANNEL)


def test_a_variant_set_is_saved_as_a_draft_and_the_source_is_not_changed(client, store):
    assets = {k: dict(v) for k, v in store.data["mk_source_assets"].items()}
    r = post(client, "/source-assets/SAS-9701/variant-sets", {
        "variants": [{"channel": "VSP-2", "text": SOCIAL_B}, {"channel": "Email newsletter item", "text": ITEM}],
        "note": "The load sentence is kept with the load.", "drafted_by": "EMP-3471"})
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "SAS-9701" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True, "channels_wanted_with_no_variant": []}
    assert [(x["channel_id"], x["check"]["claims_stated"], x["check"]["length"]["within"]) for x in v["variants"]] == [
        ("VSP-2", ["MCL-7211", "MCL-7212"], True), ("VSP-4", ["MCL-7212"], True)]
    assert v["variants"][0]["check"]["length"]["length"] == len(SOCIAL_B) and v["variants"][1]["check"]["length"]["measured_in"] == "words"
    assert r["message"] == ("Version 1 of the variants of SAS-9701 is saved as a draft, 2 variants. The source asset is not "
                            "changed. " + NOTHING)
    one_only = post(client, "/source-assets/sas-9701/variant-sets", {"variants": [{"channel": "vsp-2", "text": SOCIAL_B}]})
    assert one_only["draft"]["version"] == 2 and one_only["check"]["channels_wanted_with_no_variant"] == ["VSP-4"]
    assert [x["version"] for x in get(client, "/source-assets/SAS-9701")["variant_sets"]] == [1, 2]
    assert get(client, "/source-assets")["items"][0]["variant_sets_on_file"] == 2
    assert store.data["mk_source_assets"] == assets
    assert list(changed(client)["record_sets"]) == ["mk_variant_sets"]


def test_the_check_of_a_variant_names_each_point(client):
    r = post(client, "/source-assets/SAS-9702/variant-sets", {"variants": [
        {"channel": "VSP-2", "text": "The isolation valve 22 mm shuts off in a quarter turn and has a service life of 25 "
                                     "years. Rated to 16 bar. The best valve in the plant room!"},
        {"channel": "VSP-5", "text": "The isolation valve 22 mm shuts off fully in a quarter turn and is rated to 20 bar. "
                                     "See tarnwell-fittings.example/products/isolation-valve-22-mm"}]})
    assert r["check"]["points"] == [
        "VSP-2: MCL-7201 is stated (rated to 16 bar) and is not a claim of SAS-9702 (VAR-2).",
        "VSP-2: MCL-7206 is stated (service life of 25 years) and is not usable today: expired (VAR-3).",
        "VSP-2: 25 years is the figure of MCL-7206, which is not usable today: expired (VAR-3).",
        "VSP-2: 16 bar is the figure of no claim of SAS-9702 (VAR-2).",
        "VSP-2: social network B post requires the address of the source's page, "
        "tarnwell-fittings.example/products/isolation-valve-22-mm; it is not in the text (VAR-4).",
        "VSP-2: \"best\": a word the company does not use (BRW-3, VAR-6).",
        "VSP-2: An exclamation mark is used; the brand guide uses none (BRW-1, VAR-6).",
        "VSP-5: trade press advertisement holds no page address; one is in the text (VAR-4)."]
    assert r["message"].startswith("Version 1 of the variants of SAS-9702 is saved as a draft, 2 variants, with 8 points to "
                                   "correct.")
    assert r["draft"]["source_when_saved"]["claims_not_usable"] == [{"claim_id": "MCL-7206", "standing": "expired"}]
    case = post(client, "/source-assets/SAS-9704/variant-sets", {"variants": [
        {"channel": "VSP-3", "text": "Corve Valley Housing had twelve blocks fitted in 9 weeks, faster than Ostrell Fittings "
                                     "could."},
        {"channel": "VSP-4", "text": "Corve Valley Housing had twelve blocks fitted by Tarnwell crews in 9 weeks. Read the "
                                     "case study at tarnwell-services.example/case-studies/corve-valley-housing"}]})
    assert case["check"]["points"] == [
        "VSP-3: MCL-7213 is stated (faster than Ostrell) and is not a claim of SAS-9704 (VAR-2).",
        "VSP-3: Corve Valley Housing, a customer, is named; search network A advertisement names none (VAR-4).",
        "VSP-3: Ostrell Fittings, a competitor, is named; search network A advertisement takes no claim that names a "
        "competitor (VAR-4).",
        "VSP-3: 93 characters against the search network A advertisement limit of 90 characters: 3 over (VAR-5)."]
    short = post(client, "/source-assets/SAS-9703/variant-sets", {"variants": [
        {"channel": "VSP-3", "text": "Heavy wall brackets, zinc plated. No red rust after 500 hours of salt spray."},
        {"channel": "VSP-1", "text": "Filled pipework is heavy. The heavy wall bracket is zinc plated, and showed no red rust "
                                     "after 500 hours of salt spray. "
                                     "tarnwell-fittings.example/guides/choosing-brackets-for-filled-pipework"}]})
    assert short["check"]["points"] == [] and short["draft"]["variants"][0]["check"]["length"]["length"] == 76


def test_a_variant_set_is_refused_and_nothing_is_saved(client):
    assert post(client, "/source-assets/SAS-9705/variant-sets", {"variants": [{"channel": "VSP-1", "text": "x"}]},
                409)["detail"] == ("SAS-9705 is awaiting approval; only an approved asset is a source (VAR-1). Nothing was "
                                   "saved.")
    r = post(client, "/source-assets/SAS-9701/variant-sets", {"variants": [{"channel": "billboard", "text": "x"}]}, 422)
    assert r["detail"].startswith("No variant channel named billboard. Use one of: social network A post (VSP-1), ")
    post(client, "/source-assets/SAS-9701/variant-sets", {"variants": []}, 422)
    post(client, "/source-assets/SAS-9701/variant-sets", {"variants": [{"channel": "VSP-2", "text": SOCIAL_B}],
                                                          "post_on": "2026-12-01"}, 422)
    assert "SAS-9799" in post(client, "/source-assets/SAS-9799/variant-sets",
                              {"variants": [{"channel": "VSP-1", "text": "x"}]}, 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ lifecycle email
def test_the_lifecycle_stages_the_suppression_rules_and_the_sequences_on_file(client, store):
    listed = get(client, "/lifecycle-stages")
    assert [(s["id"], s["name"], [q["id"] for q in s["sequences_on_file"]]) for s in listed["items"]] == [
        ("LCS-1", "new trade account", ["ESQ-9902"]), ("LCS-2", "first order placed", []), ("LCS-3", "active account", []),
        ("LCS-4", "lapsed account", ["ESQ-9903"]), ("LCS-5", "maintenance plan renewal due", ["ESQ-9901"])]
    assert all(s["of"] == "customer companies" and s["enters_when"] and s["leaves_when"] for s in listed["items"])
    assert [s["id"] for s in listed["suppression_rules"]] == ["SUP-1", "SUP-2", "SUP-3", "SUP-4"]
    assert all(s["applied_by"] == "the sending system, outside the marketing system" for s in listed["suppression_rules"])
    assert listed["limits"] == {"most_emails": 4, "fewest_days_apart": 3, "sentence_every_email_carries": STOP,
                                "merge_field_allowed": "{company_name}"}
    retired = listed["items"][3]["sequences_on_file"][0]
    assert (retired["status"], retired["retired_on"], retired["subjects"]) == (
        "retired", "2026-06-30", ["It has been a while", "Isolation valves in stock"])
    for s in store.data["mk_email_sequences"].values():
        assert set(s) == {"id", "name", "stage_id", "segment_id", "status", "written_on", "retired_on", "owner", "emails"}
        assert all(set(e) == {"step", "day", "subject", "summary"} for e in s["emails"])


# id: (stage, segment, email use allowed, sequences in use for the stage and segment, cautions, can be drafted)
REQUESTS = {"SQR-9801": ("LCS-1", "SEG-8101", True, [], 0, True), "SQR-9802": ("LCS-4", "SEG-8107", False, [], 1, False),
            "SQR-9803": ("LCS-5", "SEG-8105", True, ["ESQ-9901"], 1, False), "SQR-9804": ("LCS-4", "SEG-8104", True, [], 0, True),
            "SQR-9805": ("LCS-1", "SEG-8102", True, [], 1, True), "SQR-9806": ("LCS-2", "SEG-8103", True, [], 1, True)}


def test_six_sequence_requests_are_held(client):
    listed = get(client, "/sequence-requests")
    assert [r["id"] for r in listed["items"]] == list(REQUESTS)
    for r in listed["items"]:
        assert (r["stage_id"], r["segment_id"], r["email_use_allowed"], r["sequences_in_use_for_the_stage_and_segment"],
                r["cautions"], r["can_be_drafted"]) == REQUESTS[r["id"]], r["id"]
        assert r["drafts_on_file"] == 0
    assert [r["id"] for r in get(client, "/sequence-requests?can_be_drafted=false")["items"]] == ["SQR-9802", "SQR-9803"]
    assert [r["id"] for r in get(client, "/sequence-requests?stage_id=lcs-1")["items"]] == ["SQR-9801", "SQR-9805"]
    assert [r["id"] for r in get(client, "/sequence-requests?segment_id=SEG-8107")["items"]] == ["SQR-9802"]


def test_a_complete_request_fires_nothing(client):
    r = get(client, "/sequence-requests/SQR-9801")
    assert r["cautions"] == [] and r["can_be_drafted"] is True and r["not_drafted_because"] == []
    assert r["sentence"] == "SQR-9801, new trade account, SEG-8101: a sequence can be drafted. No caution."
    assert r["stage"]["enters_when"] == "On the day its trade account is opened."
    assert (r["segment"]["newsletter_use_allowed"], r["segment"]["profiles_newest_month"]) == (True, "756")
    assert r["messaging"]["claims_usable"] == ["MCL-7201", "MCL-7202", "MCL-7204"]
    assert r["sequences_in_use_for_the_stage_and_segment"] == []
    assert [s["id"] for s in r["sequences_to_read_so_as_not_to_repeat"]] == ["ESQ-9902"]
    assert r["subjects_already_used"] == ["Your trade account is open", "Ordering at the trade counter", "Press-fit in stock"]
    assert [s["id"] for s in r["suppression_rules"]] == ["SUP-1", "SUP-2", "SUP-3", "SUP-4"]
    assert (r["most_emails"], r["fewest_days_apart"], r["sentence_every_email_carries"], r["merge_field_allowed"]) == (
        4, 3, STOP, "{company_name}")


def test_the_planted_requests_in_detail(client):
    consent = get(client, "/sequence-requests/SQR-9802")
    assert consent["can_be_drafted"] is False and consent["cautions"] == [
        "SEG-8107's consent basis does not allow email; no sequence is drafted for it and the request goes back to Clemency "
        "Harbridge (EMP-3470) (LSQ-2): The trade account relationship only: messages about the account. No consent to "
        "marketing is recorded."]
    assert consent["sentence"] == "SQR-9802, lapsed account, SEG-8107: no sequence is drafted. 1 caution."
    repeat = get(client, "/sequence-requests/SQR-9803")
    assert repeat["can_be_drafted"] is False and repeat["cautions"] == [
        "ESQ-9901, Maintenance plan renewal, is in use for the same stage and segment; the request repeats it and goes back "
        "to Lysander Moult (EMP-3471) (LSQ-4)."]
    assert [s["id"] for s in repeat["sequences_in_use_for_the_stage_and_segment"]] == ["ESQ-9901"]
    retired = get(client, "/sequence-requests/SQR-9804")
    assert retired["can_be_drafted"] is True and retired["cautions"] == []
    assert [(s["id"], s["status"]) for s in retired["sequences_to_read_so_as_not_to_repeat"]] == [("ESQ-9903", "retired")]
    assert retired["subjects_already_used"] == ["It has been a while", "Isolation valves in stock"]
    assert retired["messaging"]["claims_not_usable"] == [{"claim_id": "MCL-7206", "standing": "expired"}]
    person = get(client, "/sequence-requests/SQR-9805")
    assert person["can_be_drafted"] is True and person["cautions"] == [
        "The request asks for a person to be addressed (first name); a sequence is addressed to the companies of the "
        "segment, and no field of a person is merged (LSQ-1)."]
    many = get(client, "/sequence-requests/SQR-9806")
    assert many["can_be_drafted"] is True and many["cautions"] == [
        "The request asks for 6 emails; a sequence holds at most 4 (LSQ-3)."]
    assert many["subjects_already_used"] == []
    assert "SQR-9899" in get(client, "/sequence-requests/SQR-9899", 404)["detail"]


def email(day, subject, body, **over):
    return {"day": day, "subject": subject, "body": body + " " + STOP, **over}


def sequence(**over):
    body = {"name": "Welcome to your trade account, installers",
            "emails": [email(0, "Your trade account at Tarnwell is open",
                             "{company_name} can now order at any trade counter.", why="The day the account opens."),
                       email(5, "Press-fit elbows for your next job",
                             "Tarnwell press-fit elbows are rated to 16 bar, and a joint is made in under 10 seconds."),
                       email(12, "Made and tested to MSB 4410", "The elbows and tees are made and tested to MSB 4410.")],
            "drafted_by": "EMP-3471"}
    body.update(over)
    return body


def test_a_sequence_is_saved_as_a_draft_and_nothing_is_sent(client, store):
    held = {name: {k: dict(v) for k, v in store.data[name].items()}
            for name in ("mk_sequence_requests", "mk_email_sequences", "mk_audience_segments")}
    r = post(client, "/sequence-requests/SQR-9801/sequences", sequence())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "SQR-9801" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True, "emails": 3, "days": [0, 5, 12]}
    assert [(e["step"], e["day"]) for e in v["emails"]] == [(1, 0), (2, 5), (3, 12)] and v["emails"][0]["why"]
    assert v["consent_when_saved"] == {"segment_id": "SEG-8101", "email_use_allowed": True,
                                       "consent_basis": "Consent to marketing, recorded with each profile: the newsletter "
                                                        "and advertising."}
    assert not any("date" in k or "send" in k or "recipient" in k for k in v)
    assert r["message"] == ("Version 1 of the sequence for SQR-9801 is saved as a draft, 3 emails. Nothing is sent or "
                            "scheduled and no list of companies is made (LSQ-6). " + NOTHING)
    assert post(client, "/sequence-requests/sqr-9801/sequences", sequence())["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/sequence-requests/SQR-9801")["drafts"]] == [1, 2]
    assert get(client, "/sequence-requests")["items"][0]["drafts_on_file"] == 2
    for name, was in held.items():
        assert store.data[name] == was, name
    assert list(changed(client)["record_sets"]) == ["mk_sequence_drafts"]


def test_the_check_of_a_sequence_names_each_point(client):
    r = post(client, "/sequence-requests/SQR-9804/sequences", sequence(emails=[
        email(0, "It has been a while", "Dear {first_name}, {company_name} last ordered some time ago."),
        email(2, "Isolation valves that last", "The isolation valve has a service life of 25 years and is rated to 20 bar."),
        {"day": 9, "subject": "A quarter turn", "body": "The isolation valve shuts off fully in a quarter turn."},
        email(12, "Still here", "The best valve is in stock!"),
        email(20, "One more", "The trade counters are open.")]))
    assert r["check"]["points"] == [
        "The sequence holds 5 emails; at most 4 (LSQ-3).",
        "Email 2 is on day 2, 2 days after email 1 on day 0; at least 3 (LSQ-3).",
        "Email 1 merges {first_name}; the only merge field is {company_name} and no field of a person is merged (LSQ-1).",
        "Email 1 uses the subject \"It has been a while\", which a sequence on file already uses (LSQ-4).",
        "Email 2: MCL-7206 is stated (service life of 25 years) and is not usable today: expired (LSQ-5).",
        "Email 2: 25 years is held by no usable claim (MCL-7206 holds it, expired) (LSQ-5).",
        "Email 3 does not carry the sentence \"You can stop these emails at any time from the link below.\" (LSQ-5).",
        "Email 4: \"best\": a word the company does not use (BRW-3) (LSQ-5).",
        "Email 4: an exclamation mark is used; the brand guide uses none (BRW-1)."]
    assert r["message"].startswith("Version 1 of the sequence for SQR-9804 is saved as a draft, 5 emails, with 9 points to "
                                   "correct.")
    asked = post(client, "/sequence-requests/SQR-9805/sequences", sequence(emails=[
        email(0, "The press-fit tee for {company_name}", "Tarnwell press-fit tees are tested to 1,000 pressure cycles.")]))
    assert asked["check"]["points"] == [] and len(asked["cautions"]) == 1


def test_a_sequence_is_refused_and_nothing_is_saved(client):
    assert post(client, "/sequence-requests/SQR-9802/sequences", sequence(), 409)["detail"] == (
        "SEG-8107's consent basis does not allow email; no sequence is drafted for it and the request goes back to Clemency "
        "Harbridge (EMP-3470) (LSQ-2): The trade account relationship only: messages about the account. No consent to "
        "marketing is recorded. Nothing was saved.")
    assert post(client, "/sequence-requests/SQR-9803/sequences", sequence(), 409)["detail"] == (
        "ESQ-9901, Maintenance plan renewal, is in use for the same stage and segment; the request repeats it and goes back "
        "to Lysander Moult (EMP-3471) (LSQ-4). Nothing was saved.")
    post(client, "/sequence-requests/SQR-9801/sequences", sequence(emails=[]), 422)
    post(client, "/sequence-requests/SQR-9801/sequences", sequence(send_on="2026-12-07"), 422)
    post(client, "/sequence-requests/SQR-9801/sequences", sequence(recipients=["buyer@example.com"]), 422)
    post(client, "/sequence-requests/SQR-9801/sequences", sequence(emails=[{"day": -1, "subject": "x", "body": "x"}]), 422)
    assert "SQR-9899" in post(client, "/sequence-requests/SQR-9899/sequences", sequence(), 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_no_person_and_no_contact_detail_is_held(store):
    import json
    for name in ("mk_ad_groups", "mk_search_terms", "mk_negative_terms", "mk_variant_channels", "mk_source_assets",
                 "mk_lifecycle_stages", "mk_suppression_rules", "mk_sequence_requests", "mk_email_sequences"):
        text = json.dumps(store.data[name])
        assert "@" not in text and "CON-" not in text and "contact" not in text.lower(), name
        assert chr(0x2014) not in text, name


def test_the_rules_of_the_part_are_in_the_rules_read(client):
    for prefix in ("PDM", "VAR", "LSQ"):
        assert [r["id"] for r in get(client, f"/rules?prefix={prefix}")["items"]] == [f"{prefix}-{k}" for k in range(1, 7)]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[70:89] == ["BTC-6"] + [f"PDM-{k}" for k in range(1, 7)] + \
        [f"VAR-{k}" for k in range(1, 7)] + [f"LSQ-{k}" for k in range(1, 7)]
    assert "USD 500.00" in get(client, "/rules?prefix=PDM")["items"][1]["text"]
    assert get(client, "/rules?prefix=LSQ")["items"][4]["sentence"] == STOP


def test_the_reads_change_nothing(client):
    for path in ("/paid-media", "/paid-media/CMP-7901", "/paid-media/CMP-7910", "/variant-channels", "/source-assets",
                 "/source-assets/SAS-9703", "/lifecycle-stages", "/sequence-requests", "/sequence-requests/SQR-9803"):
        get(client, path)
    assert changed(client)["changed"] is False


def test_the_operations_of_the_part(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    reads = ("list_paid_campaigns", "get_paid_campaign", "list_variant_channels", "list_source_assets", "get_source_asset",
             "list_lifecycle_stages", "list_sequence_requests", "get_sequence_request")
    saves = ("save_paid_media_review", "save_channel_variants", "save_email_sequence")
    assert {n: ops[n]["x-effect"] for n in reads + saves} == {**{n: "read" for n in reads}, **{n: "draft" for n in saves}}
    for n in reads + saves:
        assert len(ops[n]["description"]) > 300, n
    assert not [n for n, op in ops.items() if op["x-effect"] == "change"]


def test_the_pace_of_the_planted_ad_groups_is_the_same_on_every_company_date():
    for n in range(0, 763):
        day = date(2026, 11, 30) + timedelta(days=n)
        c, groups = campaigns(day)["CMP-7910"], paid_media(day)[0]
        pace = {g: pace_of(c, groups[g]["budget"], sum(m["spend"] for m in groups[g]["monthly"])) for g in
                ("ADG-9404", "ADG-9405", "ADG-9406")}
        assert {g: (p["standing"], p["pace_percent"]) for g, p in pace.items()} == {
            "ADG-9404": ("on pace", 100.0), "ADG-9405": ("over pace", 134.4), "ADG-9406": ("under pace", 67.4)}, day
        assert pace["ADG-9404"]["spend"] == pace["ADG-9404"]["planned_to_date"], day
        assert pace_of(c, c["budget"], c["monthly"][-1]["spend"])["standing"] == "on pace", day
        assert c["starts_on"] <= day.isoformat() <= c["ends_on"], day
        for cid, held in campaigns(day).items():
            mine = [g for g in groups.values() if g["campaign_id"] == cid]
            for i, m in enumerate(held["monthly"] if mine else []):
                assert {g["monthly"][i]["month"] for g in mine} == {m["month"]}, (day, cid)
                assert round(sum(g["monthly"][i]["spend"] for g in mine), 2) == m["spend"], (day, cid)


def test_a_channel_given_twice_is_refused_and_nothing_is_saved(client):
    r = post(client, "/source-assets/SAS-9701/variant-sets", {"variants": [
        {"channel": "VSP-2", "text": "One."}, {"channel": "social network B post", "text": "Two."}]}, 422)
    assert r["detail"] == ("Given twice: social network B post (VSP-2). A set holds one variant for each channel. Nothing "
                           "was saved.")
    assert changed(client)["changed"] is False


def test_every_merge_field_other_than_the_company_name_is_named(client):
    r = post(client, "/sequence-requests/SQR-9801/sequences", {"emails": [
        {"day": 0, "subject": "Hello {company_name}", "body": "Dear {contact.name} {first-name} {{name1}} { company_name }. "
                                                              + STOP}]})
    assert ("Email 1 merges {contact.name}, {first-name} and {name1}; the only merge field is {company_name} and no field "
            "of a person is merged (LSQ-1).") in r["check"]["points"]
    clean = post(client, "/sequence-requests/SQR-9801/sequences", {"emails": [
        {"day": 0, "subject": "Hello {company_name}", "body": "Dear {{company_name}}. " + STOP}]})
    assert not any("merges" in p for p in clean["check"]["points"])


def test_emails_out_of_order_are_named_and_an_impossible_day_is_refused(client):
    r = post(client, "/sequence-requests/SQR-9801/sequences", {"emails": [
        {"day": day, "subject": f"Step {n}", "body": STOP} for n, day in enumerate((10, 3, 3), 1)]})
    assert [p for p in r["check"]["points"] if "LSQ-3" in p] == [
        "Email 2 is on day 3, before email 1 on day 10; the emails go in order, each at least 3 days after the one before "
        "(LSQ-3).", "Email 3 is on day 3, 0 days after email 2 on day 3; at least 3 (LSQ-3)."]
    for day, status in ((365, 200), (366, 422), (10 ** 30, 422)):
        body = {"emails": [{"day": day, "subject": "One", "body": STOP}]}
        assert "applied" in post(client, "/sequence-requests/SQR-9801/sequences", body, status)
    assert get(client, "/sequence-requests/SQR-9801")["drafts"][-1]["emails"][0]["day"] == 365

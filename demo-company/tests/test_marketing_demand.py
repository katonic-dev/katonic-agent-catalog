"""Marketing, part 9: the search queries with the pages shown for each, the search content review and the plan drafts;
the target accounts with their weekly signals and the digest drafts. Every right answer of SCENARIOS.md: each planted
case, each case that must not fire and each refusal."""
import json

from conftest import H

P = "/marketing"
NOTHING = ("Nothing here publishes, posts, schedules or sends anything, and nothing changes a budget or a consent record. "
           "A named person decides.")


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


# ------------------------------------------------------------------ search
# id: (product, pieces shown, impressions and clicks in 2026-10, standing, competing, brief proposed)
QUERIES = {"SQY-6101": ("PRD-1703", ["CLB-7604"], 2300, 104, "decaying", False, False),
           "SQY-6102": ("PRD-1701", ["CLB-7602"], 3000, 240, "dip in demand", False, False),
           "SQY-6103": ("PRD-1704", ["CLB-7612", "CLB-7605"], 2050, 183, "rising", False, False),
           "SQY-6104": ("PRD-1705", ["CLB-7606", "CLB-7614"], 1700, 89, "competing", True, False),
           "SQY-6105": ("PRD-1702", ["CLB-7621"], 830, 67, "steady", False, False),
           "SQY-6106": ("PRD-1705", [], 0, 0, "no page", False, True),
           "SQY-6107": ("PRD-1709", [], 0, 0, "no page", False, False),
           "SQY-6108": ("PRD-1707", ["CLB-7627"], 880, 70, "too little to say", False, False)}


def test_eight_search_queries_are_held_each_with_its_standing(client):
    listed = get(client, "/search-queries")
    assert [q["id"] for q in listed["items"]] == list(QUERIES) and listed["month"] == "2026-10"
    assert listed["months_held"] == ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
    for q in listed["items"]:
        assert (q["product_id"], q["content_ids"], q["impressions_newest_month"], q["clicks_newest_month"], q["standing"],
                q["competing"], q["brief_proposed"]) == QUERIES[q["id"]], q["id"]
    assert [q["id"] for q in get(client, "/search-queries?standing=no page")["items"]] == ["SQY-6106", "SQY-6107"]
    assert [q["id"] for q in get(client, "/search-queries?standing=Decaying")["items"]] == ["SQY-6101"]
    assert [q["id"] for q in get(client, "/search-queries?product_id=prd-1705")["items"]] == ["SQY-6104", "SQY-6106"]


def test_a_page_holds_no_figures_for_a_month_before_it_was_published(store):
    library, domains = store.data["mk_content_library"], store.data["mk_brand_register"]
    for q in store.data["mk_search_queries"].values():
        assert set(q) == {"id", "query", "product_id", "network", "searches_in_a_month", "searches_from", "pages", "owner"}
        assert q["network"] == "search network A"
        for p in q["pages"]:
            piece = library[p["page"]["content_id"]]
            assert p["page"]["domain_id"] in domains and piece["product_id"] == q["product_id"]
            assert all(m["month"] >= piece["published_on"][:7] for m in p["monthly"])
            assert all(set(m) == {"month", "impressions", "clicks", "average_position"} for m in p["monthly"])
            assert p["monthly"][-1]["month"] == "2026-10"


def test_a_decaying_page_and_a_dip_in_demand_that_is_not_decay(client):
    decay = get(client, "/search-queries/SQY-6101")
    page = decay["pages"][0]
    assert (page["label"], page["clicks_lost"], page["position_worse_by"], page["months_held"]) == ("decaying", 84, 3.6, 6)
    assert decay["sentence"] == (
        "SQY-6101, \"isolation valve quarter turn\": tarnwell-fittings.example/products/isolation-valve-22-mm (CLB-7604): "
        "decaying. Clicks fell in each of the newest three months, from 188 in 2026-07 to 104 in 2026-10, and its average "
        "position went from 3.2 to 6.8, worse by 3.6 (SCP-2).")
    assert [(m["month"], m["clicks"], m["average_position"]) for m in page["monthly"][-4:]] == [
        ("2026-07", 188, 3.2), ("2026-08", 160, 4.4), ("2026-09", 131, 5.6), ("2026-10", 104, 6.8)]
    assert (page["published_on"], page["word_count"], page["share_of_impressions_percent"]) == ("2026-02-04", 340, 100.0)
    dip = get(client, "/search-queries/SQY-6102")
    page = dip["pages"][0]
    assert (page["label"], page["clicks_lost"], page["position_worse_by"]) == ("dip in demand", 160, 0.0)
    assert dip["sentence"] == (
        "SQY-6102, \"press-fit elbow 22 mm\": tarnwell-fittings.example/products/press-fit-elbow-22-mm (CLB-7602): dip in "
        "demand. Clicks fell in each of the newest three months, from 400 in 2026-07 to 240 in 2026-10, and so did the "
        "impressions, from 5,000 to 3,000; its average position went from 2.1 to 2.1, not worse by 1.0. A dip in demand, "
        "not decay (SCP-3).")


def test_two_pages_that_compete_and_a_second_page_that_does_not(client):
    both = get(client, "/search-queries/SQY-6104")
    assert both["standing"] == "competing" and both["competing_content_ids"] == ["CLB-7606", "CLB-7614"]
    assert [(p["content_id"], p["newest"]["impressions"], p["share_of_impressions_percent"], p["label"], p["months_held"])
            for p in both["pages"]] == [("CLB-7606", 900, 52.9, "too little to say", 4),
                                        ("CLB-7614", 800, 47.1, "too little to say", 2)]
    assert both["sentence"].endswith("2 pages of ours each hold at least 10% of its impressions in 2026-10 and compete "
                                     "(SCP-4): CLB-7606 (52.9%) and CLB-7614 (47.1%).")
    one = get(client, "/search-queries/SQY-6103")
    assert one["standing"] == "rising" and one["competing"] is False and one["competing_content_ids"] == []
    assert [(p["content_id"], p["newest"]["impressions"], p["share_of_impressions_percent"], p["holds_a_tenth_or_more"])
            for p in one["pages"]] == [("CLB-7612", 1950, 95.1, True), ("CLB-7605", 100, 4.9, False)]
    assert one["sentence"].endswith("Clicks rose in each of the newest three months, from 120 in 2026-07 to 180 in 2026-10. "
                                    "A second page, CLB-7605, holds 4.9%, under 10%; it is not named as competing (SCP-4).")
    assert one["pages"][0]["months_held"] == 5


def test_the_queries_with_no_page_the_steady_one_and_the_one_too_new_to_say(client):
    brief = get(client, "/search-queries/SQY-6106")
    assert brief["pages"] == [] and brief["brief_proposed"] is True and brief["searches_in_a_month"] == 720
    assert brief["sentence"] == ("SQY-6106, \"pipe support channel load table\": No page of ours is shown for it. A brief is "
                                 "proposed (SCP-5).")
    none = get(client, "/search-queries/SQY-6107")
    assert none["brief_proposed"] is False and none["product_promoted"] is False
    assert none["sentence"] == ("SQY-6107, \"legacy valve 15 mm replacement\": No page of ours is shown for it. PRD-1709 is "
                                "not promoted; no brief is proposed (SCP-5, CNR-3).")
    steady = get(client, "/search-queries/SQY-6105")
    assert steady["pages"][0]["label"] == "steady" and steady["pages"][0]["clicks_lost"] is None
    new = get(client, "/search-queries/SQY-6108")
    assert new["pages"][0]["label"] == "too little to say" and new["pages"][0]["why"] == (
        "2 months of figures held; fewer than four are too little to say (SCP-3).")
    assert [m["clicks"] for m in new["pages"][0]["monthly"]] == [90, 70]
    assert "SQY-6199" in get(client, "/search-queries/SQY-6199", 404)["detail"]


def test_the_review_across_the_queries(client):
    r = get(client, "/search-content-review")
    assert r["sentence"] == ("2026-10: 8 search queries. 1 page to refresh (SCP-2): CLB-7604; 1 dip in demand that is not "
                             "decay (SCP-3): CLB-7602; 1 query with pages that compete (SCP-4): SQY-6104; 1 brief to write "
                             "(SCP-5): SQY-6106. No position and no number of visits is promised (SCP-6).")
    assert [(x["content_id"], x["query_id"], x["clicks_three_months_before"], x["clicks_newest"], x["clicks_lost"],
             x["position_three_months_before"], x["position_newest"]) for x in r["pages_to_refresh"]] == [
        ("CLB-7604", "SQY-6101", 188, 104, 84, 3.2, 6.8)]
    assert [(x["content_id"], x["query_id"], x["clicks_lost"]) for x in r["dips_in_demand"]] == [("CLB-7602", "SQY-6102", 160)]
    assert r["competing"] == [{"query_id": "SQY-6104", "query": "pipe support channel", "pages": [
        {"content_id": "CLB-7606", "url": "tarnwell-fittings.example/products/pipe-support-channel-3-m", "impressions": 900,
         "share_of_impressions_percent": 52.9, "average_position": 6.2},
        {"content_id": "CLB-7614", "url": "tarnwell-fittings.example/guides/running-long-pipe-routes-on-channel",
         "impressions": 800, "share_of_impressions_percent": 47.1, "average_position": 6.5}]}]
    assert r["briefs_to_write"] == [{"query_id": "SQY-6106", "query": "pipe support channel load table",
                                     "product_id": "PRD-1705", "product": "pipe support channel 3 m (PRD-1705)",
                                     "searches_in_a_month": 720}]
    assert r["no_brief"] == [{"query_id": "SQY-6107", "query": "legacy valve 15 mm replacement", "product_id": "PRD-1709",
                              "why": "PRD-1709 is not promoted; no brief is proposed (SCP-5, CNR-3)."}]
    assert [(x["content_id"], x["query_id"]) for x in r["too_little_to_say"]] == [
        ("CLB-7606", "SQY-6104"), ("CLB-7614", "SQY-6104"), ("CLB-7627", "SQY-6108")]
    assert (r["rising"], r["steady"], r["plans"]) == (["SQY-6103"], ["SQY-6105"], [])


def plan(**over):
    body = {"title": "Search content plan", "text": "Refresh the valve sheet; one brief; keep one page for the channel.",
            "refresh_content_ids": ["clb-7604"], "brief_query_ids": "SQY-6106", "competing_query_ids": ["SQY-6104"],
            "drafted_by": "EMP-3472"}
    body.update(over)
    return body


def test_a_plan_is_saved_as_a_draft_and_no_page_is_changed(client, store):
    held = {name: {k: dict(v) for k, v in store.data[name].items()}
            for name in ("mk_search_queries", "mk_content_library", "mk_content_briefs", "mk_editorial_calendar")}
    r = post(client, "/search-content-plans", plan())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "2026-10" and v["version"] == 1
    assert r["against_the_figures"] == {
        "agrees": True, "pages_to_refresh_found_and_not_named": [], "pieces_named_that_are_not_decaying": [],
        "briefs_found_and_not_named": [], "queries_named_for_a_brief_and_not_proposed": [],
        "competing_found_and_not_named": [], "queries_named_competing_and_not_found": []}
    assert r["points"] == [] and v["found_when_saved"] == {
        "pages_to_refresh": ["CLB-7604"], "dips_in_demand": ["CLB-7602"], "briefs_to_write": ["SQY-6106"],
        "competing": ["SQY-6104"], "no_brief": ["SQY-6107"]}
    assert r["message"] == ("Version 1 of the search content plan for 2026-10 is saved as a draft, and agrees with the "
                            "figures. No page is changed and no position is promised (SCP-6). " + NOTHING)
    assert post(client, "/search-content-plans", plan())["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/search-content-review")["plans"]] == [1, 2]
    for name, was in held.items():
        assert store.data[name] == was, name
    assert list(changed(client)["record_sets"]) == ["mk_search_content_plans"]


def test_a_plan_that_differs_from_the_figures_or_promises_a_position(client):
    r = post(client, "/search-content-plans", plan(
        text="Refresh the elbow sheet and it will rank on the first page again.",
        refresh_content_ids=["CLB-7602", "CLB-7606", "CLB-7630"], brief_query_ids=["SQY-6107", "SQY-6101"],
        competing_query_ids=["SQY-6103"]))
    assert r["against_the_figures"] == {
        "agrees": False, "pages_to_refresh_found_and_not_named": ["CLB-7604"],
        "pieces_named_that_are_not_decaying": [
            {"content_id": "CLB-7602", "the_figures_say": "dip in demand for SQY-6102"},
            {"content_id": "CLB-7606", "the_figures_say": "too little to say for SQY-6104"},
            {"content_id": "CLB-7630", "the_figures_say": "no search query shows it"}],
        "briefs_found_and_not_named": ["SQY-6106"],
        "queries_named_for_a_brief_and_not_proposed": ["SQY-6107", "SQY-6101"],
        "competing_found_and_not_named": ["SQY-6104"], "queries_named_competing_and_not_found": ["SQY-6103"]}
    assert r["points"] == [
        "\"will rank\": a plan promises no position, no ranking and no number of visits (SCP-6).",
        "\"first page\": a plan promises no position, no ranking and no number of visits (SCP-6)."]
    assert r["message"].startswith("Version 1 of the search content plan for 2026-10 is saved as a draft, and does not "
                                   "agree with the figures, with 2 points to correct.")


def test_a_plan_is_refused_and_nothing_is_saved(client):
    assert post(client, "/search-content-plans", plan(refresh_content_ids=["CLB-7699"]), 422)["detail"] == (
        "Not a piece the content library holds: CLB-7699. Nothing was saved.")
    assert post(client, "/search-content-plans", plan(brief_query_ids=["SQY-6199"]), 422)["detail"] == (
        "Not a search query the marketing system holds: SQY-6199. Nothing was saved.")
    post(client, "/search-content-plans", {"title": "no text"}, 422)
    post(client, "/search-content-plans", plan(publish=True), 422)
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ account signals
# account: (target id, signals before, signals newest, web before, web newest, web percent, web label, standing)
ACCOUNTS = {"ACC-1266": ("TAC-6201", 6, 34, 6, 31, 416.7, "rose", "change"),
            "ACC-1261": ("TAC-6202", 11, 15, 11, 12, 9.1, "steady", "change"),
            "ACC-1241": ("TAC-6203", 15, 4, 13, 4, -69.2, "fell", "change"),
            "ACC-1231": ("TAC-6204", 18, 15, 16, 15, -6.3, "steady", "no change"),
            "ACC-1252": ("TAC-6205", 19, 22, 18, 20, 11.1, "steady", "change"),
            "ACC-1204": ("TAC-6206", 11, 15, 10, 15, 50.0, "rose", "change"),
            "ACC-1239": ("TAC-6207", 2, 3, 1, 3, None, "too few to say", "too few signals to say"),
            "ACC-1238": ("TAC-6208", 0, 0, 0, 0, None, None, "no signal held")}


def test_eight_target_accounts_are_held_each_with_its_standing(client):
    listed = get(client, "/target-accounts")
    assert [a["account_id"] for a in listed["items"]] == list(ACCOUNTS)
    for a in listed["items"]:
        w = a["web_visits"]
        assert (a["id"], a["period_before"]["signals"], a["period_newest"]["signals"], w["before"], w["newest"],
                w["change_percent"], w["label"], a["standing"]) == ACCOUNTS[a["account_id"]], a["account_id"]
        assert a["signals_in_the_two_periods"] == a["period_before"]["signals"] + a["period_newest"]["signals"]
    assert listed["period_newest"] == {"from": "2026-11-02", "to": "2026-11-29"}
    assert listed["period_before"] == {"from": "2026-10-05", "to": "2026-11-01"}
    assert listed["accounts_by_standing"] == {
        "change": ["ACC-1266", "ACC-1261", "ACC-1241", "ACC-1252", "ACC-1204"], "no change": ["ACC-1231"],
        "too few signals to say": ["ACC-1239"], "no signal held": ["ACC-1238"]}
    assert listed["digests_on_file"] == 0
    assert [a["account_id"] for a in get(client, "/target-accounts?standing=no change")["items"]] == ["ACC-1231"]
    assert [a["account_id"] for a in get(client, "/target-accounts?list_name=house builders")["items"]] == [
        "ACC-1231", "ACC-1239"]


def test_the_signal_rows_hold_companies_and_no_person(store):
    rows = store.data["mk_company_signals"]
    assert list(rows) == [f"SGW-{n}" for n in range(6301, 6357)]
    targets = {t["account_id"] for t in store.data["mk_target_list"].values()}
    assert list(store.data["mk_target_list"]) == [f"TAC-{n}" for n in range(6201, 6209)]
    assert targets <= set(store.data["sl_accounts"])
    for s in rows.values():
        assert set(s) == {"id", "account_id", "week_starting", "week_ending", "web_visits", "web_visits_by_section",
                          "enquiry_forms", "downloads"}
        assert s["account_id"] in targets and sum(x["visits"] for x in s["web_visits_by_section"]) == s["web_visits"]
        assert all(piece in store.data["mk_content_library"] for piece in s["downloads"])
    assert sorted({s["week_ending"] for s in rows.values()})[-1] == "2026-11-29"
    assert len({s["week_starting"] for s in rows.values()}) == 8
    text = json.dumps([rows, store.data["mk_target_list"]])
    assert "@" not in text and "CON-" not in text and "contact" not in text and "score" not in text
    # The four older weeks do not hold more visits than web analytics holds sessions for the company in 2026-10.
    for f in store.data["mk_audience_accounts"].values():
        mine = sorted((s for s in rows.values() if s["account_id"] == f["account_id"]), key=lambda s: s["week_starting"])
        if mine and f["web_sessions"]:
            assert sum(s["web_visits"] for s in mine[:4]) <= f["web_sessions"][-1]["sessions"], f["account_id"]


def test_an_account_with_a_real_change(client):
    a = get(client, "/target-accounts/ACC-1266")
    assert a["sentence"] == (
        "Wrenfield Housing Association (ACC-1266), 2 Nov 2026 to 29 Nov 2026 against 5 Oct 2026 to 1 Nov 2026: change. Web "
        "visits rose from 6 to 31 (+416.7%). The section most visited moved from guides to maintenance and commissioning. "
        "1 enquiry form sent in the newest period, 0 in the one before. 2 downloads in the newest period: CLB-7627, "
        "CLB-7608. No cause is given (ACS-4) and no score (ACS-5).")
    assert a["changes"] == [
        "Web visits rose from 6 to 31 (+416.7%).",
        "The section most visited moved from guides to maintenance and commissioning.",
        "1 enquiry form sent in the newest period, 0 in the one before.",
        "2 downloads in the newest period: CLB-7627, CLB-7608."]
    assert [w["web_visits"] for w in a["weeks"]] == [1, 2, 1, 2, 5, 7, 9, 10]
    assert [w["signal_row_id"] for w in a["weeks"]] == [f"SGW-{n}" for n in range(6301, 6309)]
    assert a["period_newest"]["web_visits_by_section"] == [{"section": "maintenance and commissioning", "visits": 22},
                                                           {"section": "guides", "visits": 9}]
    assert (a["id"], a["name"], a["list"], a["account_owner"]) == (
        "TAC-6201", "Wrenfield Housing Association", "housing providers", "Rollo Fenwick (EMP-3353)")
    assert get(client, "/target-accounts/tac-6201")["account_id"] == "ACC-1266"


def test_an_account_with_no_change_and_one_with_too_few_signals_fire_nothing(client):
    same = get(client, "/target-accounts/ACC-1231")
    assert same["standing"] == "no change" and same["changes"] == [] and same["sentence"].endswith(
        "no change. Web visits 16 then 15 (-6.3%), steady; nothing new in the newest period. No cause is given (ACS-4) and "
        "no score (ACS-5).")
    assert same["period_before"]["opportunities_opened"] == ["OPP-1501"] and same["period_before"]["downloads"] == ["CLB-7601"]
    few = get(client, "/target-accounts/ACC-1239")
    assert few["standing"] == "too few signals to say" and few["changes"] == [] and few["signals_in_the_two_periods"] == 5
    assert few["web_visits"] == {"before": 1, "newest": 3, "change": 2, "change_percent": None, "label": "too few to say"}
    assert few["sentence"].endswith("too few signals to say. 5 signals in the two periods together, fewer than 10; what is "
                                    "held is listed and no change is stated (ACS-3). No cause is given (ACS-4) and no "
                                    "score (ACS-5).")
    none = get(client, "/target-accounts/ACC-1238")
    assert none["standing"] == "no signal held" and all(w["signal_row_id"] is None for w in none["weeks"])
    assert none["sentence"].endswith("No source holds a signal for Fellside Logistics Parks (ACC-1238) in the eight weeks "
                                     "to 29 Nov 2026. No cause is given (ACS-4) and no score (ACS-5).")


def test_the_signals_read_from_the_sales_and_support_systems(client, store):
    care = get(client, "/target-accounts/ACC-1261")
    assert care["changes"] == ["3 support cases or tickets opened in the newest period: CASE-4510, TKT-4141, TKT-4142."]
    assert care["web_visits"]["label"] == "steady" and care["standing"] == "change"
    assert care["weeks"][6]["support_cases_opened"] == [
        {"id": "CASE-4510", "opened_on": "2026-11-20", "about": "a missed planned visit", "state": "open",
         "source": "the sales system"}]
    assert [(c["id"], c["source"]) for c in care["weeks"][7]["support_cases_opened"]] == [
        ("TKT-4141", "the support system"), ("TKT-4142", "the support system")]
    assert all(set(c) == {"id", "opened_on", "about", "state", "source"} for w in care["weeks"] for c in w["support_cases_opened"])
    fell = get(client, "/target-accounts/ACC-1241")
    assert fell["changes"] == ["Web visits fell from 13 to 4 (-69.2%)."]
    assert fell["weeks"][2]["opportunities_opened"] == [{"id": "OPP-1511", "opened_on": "2026-10-21", "stage": "negotiate",
                                                         "source": "the sales system"}]
    edge = get(client, "/target-accounts/ACC-1204")
    assert edge["changes"] == ["Web visits rose from 10 to 15 (+50.0%)."]
    steady = get(client, "/target-accounts/ACC-1252")
    assert steady["web_visits"]["label"] == "steady" and steady["changes"] == [
        "2 support cases or tickets opened in the newest period: TKT-4151, TKT-4192."]
    assert "TKT-4119" not in json.dumps(steady)  # opened on the company date, after the newest week
    before = json.dumps([store.data["sl_accounts"], store.data["sl_opportunities"], store.data["su_tickets"]], default=str)
    get(client, "/target-accounts")
    assert json.dumps([store.data["sl_accounts"], store.data["sl_opportunities"], store.data["su_tickets"]], default=str) == before
    assert get(client, "/target-accounts/ACC-1253", 404)["detail"] == (
        "ACC-1253 is not on the target account list. The list holds ACC-1204, ACC-1231, ACC-1238, ACC-1239, ACC-1241, "
        "ACC-1252, ACC-1261, ACC-1266. Nothing else was looked up and nothing was saved.")
    assert "TAC-6299" in get(client, "/target-accounts/TAC-6299", 404)["detail"]


def digest(**over):
    body = {"title": "Target accounts, four weeks to 29 Nov 2026", "text": "Five companies changed; one holds too few.",
            "accounts_with_a_change": ["ACC-1266", "ACC-1261", "ACC-1241", "acc-1252", "TAC-6206"],
            "accounts_too_few_to_say": "ACC-1239", "drafted_by": "EMP-3472"}
    body.update(over)
    return body


def test_a_digest_is_saved_as_a_draft_and_no_account_is_changed(client, store):
    held = {name: json.dumps(store.data[name], default=str)
            for name in ("mk_target_list", "mk_company_signals", "sl_accounts", "sl_opportunities", "sl_activities")}
    r = post(client, "/account-signal-digests", digest())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "2026-11-29" and v["version"] == 1
    assert r["against_the_signals"] == {"agrees": True, "changes_found_and_not_named": [],
                                        "named_with_a_change_and_not_found": [], "too_few_found_and_not_named": [],
                                        "named_too_few_and_not_found": []}
    assert r["points"] == [] and v["accounts_with_a_change"] == ["ACC-1266", "ACC-1261", "ACC-1241", "ACC-1252", "ACC-1204"]
    assert v["standing_when_saved"] == {a: x[7] for a, x in ACCOUNTS.items()}
    assert r["message"] == ("Version 1 of the account signal digest for the four weeks to 29 Nov 2026 is saved as a draft, "
                            "and agrees with the signals. Nothing is sent and no account is changed (ACS-6). " + NOTHING)
    assert post(client, "/account-signal-digests", digest())["draft"]["version"] == 2
    assert get(client, "/target-accounts")["digests_on_file"] == 2
    for name, was in held.items():
        assert json.dumps(store.data[name], default=str) == was, name
    assert list(changed(client)["record_sets"]) == ["mk_company_signal_digests"]


def test_a_digest_that_differs_from_the_signals_or_scores_a_company(client):
    r = post(client, "/account-signal-digests", digest(
        text="Wrenfield is a hot account, score 9 of 10. Write to buyer@wrenfield.example.",
        accounts_with_a_change=["ACC-1266", "ACC-1239", "ACC-1231"], accounts_too_few_to_say=["ACC-1238"]))
    assert r["against_the_signals"] == {
        "agrees": False, "changes_found_and_not_named": ["ACC-1261", "ACC-1241", "ACC-1252", "ACC-1204"],
        "named_with_a_change_and_not_found": [{"account_id": "ACC-1239", "standing": "too few signals to say"},
                                              {"account_id": "ACC-1231", "standing": "no change"}],
        "too_few_found_and_not_named": ["ACC-1239"],
        "named_too_few_and_not_found": [{"account_id": "ACC-1238", "standing": "no signal held"}]}
    assert r["points"] == [
        "\"score\": no company and no salesperson is given a score, a grade or a rank (ACS-5).",
        "\"hot account\": no company and no salesperson is given a score, a grade or a rank (ACS-5).",
        "The text holds a contact detail; a digest is of companies and holds none (ACS-5)."]
    assert r["message"].startswith("Version 1 of the account signal digest for the four weeks to 29 Nov 2026 is saved as a "
                                   "draft, and does not agree with the signals, with 3 points to correct.")


def test_a_digest_is_refused_and_nothing_is_saved(client):
    assert post(client, "/account-signal-digests", digest(accounts_with_a_change=["ACC-1253"]), 422)["detail"] == (
        "Not on the target account list: ACC-1253. The list holds ACC-1266, ACC-1261, ACC-1241, ACC-1231, ACC-1252, "
        "ACC-1204, ACC-1239, ACC-1238. Nothing was saved.")
    post(client, "/account-signal-digests", {"title": "no text"}, 422)
    post(client, "/account-signal-digests", digest(send_to="EMP-3351"), 422)
    post(client, "/account-signal-digests", digest(scores={"ACC-1266": 9}), 422)
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_the_rules_of_the_part_are_in_the_rules_read(client):
    for prefix in ("SCP", "ACS"):
        assert [r["id"] for r in get(client, f"/rules?prefix={prefix}")["items"]] == [f"{prefix}-{k}" for k in range(1, 7)]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[88:101] == ["LSQ-6"] + [f"SCP-{k}" for k in range(1, 7)] + \
        [f"ACS-{k}" for k in range(1, 7)]
    assert get(client, "/rules?prefix=SCP")["items"][5]["words"] == ["will rank", "rank first", "first page",
                                                                     "top of the results", "top spot", "position one"]
    assert "fewer than 10 signals" in get(client, "/rules?prefix=ACS")["items"][2]["text"]


def test_the_reads_change_nothing(client):
    for path in ("/search-queries", "/search-queries/SQY-6104", "/search-content-review", "/target-accounts",
                 "/target-accounts/ACC-1266", "/target-accounts/TAC-6207"):
        get(client, path)
    assert changed(client)["changed"] is False


def test_the_marketing_system_holds_ninety_four_operations(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    reads = ("list_search_queries", "get_search_query", "get_search_content_review", "list_target_accounts",
             "get_account_signals")
    saves = ("save_search_content_plan", "save_account_signal_digest")
    assert {n: ops[n]["x-effect"] for n in reads + saves} == {**{n: "read" for n in reads}, **{n: "draft" for n in saves}}
    for n in reads + saves:
        assert len(ops[n]["description"]) > 300, n
    assert sorted(n for n, op in ops.items() if op["x-effect"] == "draft") == [
        "save_account_signal_digest", "save_asset_check", "save_audience_cohort", "save_battlecard_update",
        "save_campaign_brief", "save_campaign_summary", "save_case_study_draft", "save_channel_variants",
        "save_content_draft", "save_email_sequence", "save_event_pack", "save_faq_draft", "save_localised_draft",
        "save_messaging_pack", "save_paid_media_review", "save_proposal_draft", "save_research_report",
        "save_search_content_plan", "save_visibility_report"]
    assert not [n for n, op in ops.items() if op["x-effect"] == "change"]


def test_a_target_account_with_no_owner_has_none(client, store):
    store.data["sl_accounts"]["ACC-1266"]["owner_id"] = None
    rows = {a["account_id"]: a["account_owner"] for a in get(client, "/target-accounts")["items"]}
    assert rows.pop("ACC-1266") is None and all("(EMP-" in owner for owner in rows.values())

"""Marketing, part 2: the competitors, the market notes, the wins and losses from sales, the survey themes from support, the
research requests, the report check and the report drafts. Every right answer of SCENARIOS.md."""
import pytest

from conftest import H

P = "/marketing"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def check(client, findings, request_id=None, status=200):
    body = {"findings": findings}
    if request_id:
        body["request_id"] = request_id
    r = client.post(P + "/research-report-checks", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_competitors_hold_ostrell_fittings_as_sales_names_it(client):
    items = {c["id"]: c for c in get(client, "/competitors")["items"]}
    assert len(items) == 7 and items["CPT-7301"]["name"] == "Ostrell Fittings"
    assert items["CPT-7301"]["web_domain"] == "ostrell-fittings.example"
    assert [x["opportunity_id"] for x in items["CPT-7301"]["closed_deals_naming_it"]] == ["OPP-1637"]
    assert [x["opportunity_id"] for x in items["CPT-7302"]["closed_deals_naming_it"]] == ["OPP-1633"]
    sel = get(client, "/competitors/CPT-7303")
    assert [(p["product_line"], p["price"], p["read_on"]) for p in sel["price_notes"]][0] == \
        ("heavy wall bracket, box of 20", 44.0, "2026-11-09")
    assert sel["observations"][0]["by_named"] == "Marisa Thornalley (EMP-3472)"
    assert sel["market_notes"] == ["MNT-7410", "MNT-7416", "MNT-7425"]
    assert [c["id"] for c in get(client, "/competitors?product_id=PRD-1703")["items"]] == ["CPT-7302", "CPT-7304"]
    assert "CPT-7399" in get(client, "/competitors/CPT-7399", 404)["detail"]


def test_the_market_notes_carry_their_cautions(client):
    items = {n["id"]: n for n in get(client, "/market-notes")["items"]}
    assert len(items) == 30
    flagged = {k: v["cautions"] for k, v in items.items() if v["cautions"]}
    assert sorted(flagged) == ["MNT-7420", "MNT-7425", "MNT-7428"]
    assert items["MNT-7420"]["age_days"] == 400 and flagged["MNT-7420"][0].startswith("Old: published 26 Oct 2025, 400 days")
    assert items["MNT-7425"]["source_kind"] == "forum post" and items["MNT-7425"]["verified"] is False
    assert items["MNT-7428"]["source_kind"] == "competitor press release" and items["MNT-7428"]["independent"] is False
    assert [f["value"] for f in (items["MNT-7402"]["figures"] + items["MNT-7409"]["figures"])] == [41, 52]
    for n in items.values():
        assert 3 <= n["text"].count(". ") + 1 <= 6, n["id"]
    assert [n["id"] for n in get(client, "/market-notes?source_kind=forum post")["items"]] == ["MNT-7425"]
    assert [n["id"] for n in get(client, "/market-notes?tag=28 mm")["items"]] == ["MNT-7420", "MNT-7428", "MNT-7429"]


def test_the_wins_and_losses_are_read_from_the_closed_deals(client):
    w = get(client, "/wins-and-losses")
    assert w["total"] == {"deals": 21, "won": 16, "lost": 5, "won_amount": 435576.0, "lost_amount": 47400.0,
                          "win_rate_percent": 76.2}
    rows = {x["product_id"]: x for x in w["by_product"]}
    assert (rows["PRD-1701"]["won"], rows["PRD-1701"]["lost"], rows["PRD-1701"]["win_rate_percent"]) == (4, 2, 66.7)
    assert (rows["PRD-1704"]["won_amount"], rows["PRD-1704"]["win_rate_percent"]) == (159876.0, 85.7)
    assert "PRD-1709" not in rows
    comps = {x["competitor"]: x for x in w["by_competitor"]}
    assert comps["Ostrell Fittings"]["deal_ids"] == ["OPP-1637"] and comps["Ostrell Fittings"]["lost_amount"] == 8800.0
    assert comps["Brackley Valves"]["reasons"] == ["price"]
    assert [x["opportunity_id"] for x in w["lost_with_no_competitor_named"]] == ["OPP-1635", "OPP-1636", "OPP-1639"]
    only = get(client, "/wins-and-losses?competitor=CPT-7301")
    assert only["total"]["deals"] == 1 and only["deals"][0]["opportunity_id"] == "OPP-1637"


def test_the_survey_themes_are_read_from_support_without_names(client):
    s = get(client, "/survey-themes")
    assert (s["comments_read"], s["comments_in_english"], s["comments_in_another_language"]) == (36, 35, ["FBK-4835"])
    rows = {t["theme_id"]: t for t in s["themes"]}
    assert (rows["FT-1"]["comments"], rows["FT-1"]["share_percent"], rows["FT-1"]["average_score"]) == (12, 34.3, 2.17)
    assert rows["FT-4"]["average_score"] == 4.0
    texts = " ".join(x["text"] for t in s["themes"] for x in t["texts_without_names"])
    assert "@" not in texts
    assert "is not written YYYY-MM" in get(client, "/survey-themes?month=Nov", 422)["detail"]


STANDINGS = {"RRS-7501": "answerable", "RRS-7502": "records disagree", "RRS-7503": "not held", "RRS-7504": "barred",
             "RRS-7505": "answerable with cautions", "RRS-7506": "answerable with cautions"}


def test_each_research_request_has_its_standing(client):
    items = {r["id"]: r for r in get(client, "/research-requests")["items"]}
    assert {k: v["answer_standing"] for k, v in items.items()} == STANDINGS
    assert items["RRS-7501"]["records_bearing"] == ["MNT-7403", "MNT-7411", "MNT-7412", "MNT-7413", "MNT-7421"]


@pytest.mark.parametrize("rid,words", [
    ("RRS-7502", ["MNT-7402 gives 41%; MNT-7409 gives 52%", "RSR-8"]),
    ("RRS-7503", ["not held (RSR-1)"]),
    ("RRS-7504", ["RSR-7 bars it", "No record is given"]),
    ("RRS-7505", ["2 cautions to name"]),
])
def test_each_request_says_why(client, rid, words):
    r = get(client, f"/research-requests/{rid}")
    for w in words:
        assert w in r["sentence"], w


def test_a_request_gives_every_record_bearing_on_it_with_full_texts(client):
    r = get(client, "/research-requests/RRS-7505")
    assert [n["id"] for n in r["records"]["market_notes"]] == ["MNT-7420", "MNT-7428", "MNT-7429"]
    assert r["records"]["market_notes"][1]["text"].startswith("Ostrell Fittings announces press-fit elbows and tees")
    assert [c["id"] for c in r["records"]["competitors"]] == ["CPT-7301", "CPT-7302"]
    assert [x["id"] for x in r["rules"]] == [f"RSR-{n}" for n in range(1, 9)]
    barred = get(client, "/research-requests/RRS-7504")
    assert barred["records"] == {"market_notes": [], "competitors": []}
    assert "RRS-7599" in get(client, "/research-requests/RRS-7599", 404)["detail"]


def test_a_report_that_keeps_to_the_records_passes(client):
    r = check(client, [
        {"text": "Of the public heating tenders this year, 61% asked for press-fit joints or allowed them, and the average "
                 "response window was 28 days.", "sources": ["MNT-7403", "MNT-7411"]},
        {"text": "Housing frameworks run for 4 years and school maintenance frameworks for 3 years.",
         "sources": ["MNT-7412", "MNT-7413"]},
        {"text": "The Review found that \"Press-fit joints made up 41% of copper joints in Meridia\"; the Installer's "
                 "readers gave 52%.", "sources": ["MNT-7402", "MNT-7409"]},
        {"text": "Ostrell Fittings says its 28 mm fittings are rated to 16 bar, in its own press release.",
         "sources": ["MNT-7428"]},
    ], "RRS-7501")
    assert r["passes"] is True and r["points"] == []


def test_the_report_check_finds_every_point(client):
    r = check(client, [
        {"text": "Press-fit is 47% of joints, says Tamsin Rowe, and \"press-fit is the norm\".",
         "sources": ["MNT-7402", "MNT-7409"]},
        {"text": "Selsmere brackets fail at 80 kg.", "sources": ["MNT-7425"]},
        {"text": "Ostrell 28 mm fittings are rated to 16 bar.", "sources": ["MNT-7428", "MNT-9999"]},
        {"text": "Brackley Valves had no 28 mm press-fit fittings.", "sources": ["MNT-7420"]},
        {"text": "Something.", "sources": []},
    ])
    assert r["points"] == [
        "Finding 1: The quotation \"press-fit is the norm\" is not word for word in any record it names (RSR-3).",
        "Finding 1: 47% is in no record it names (RSR-4).",
        "Finding 1: \"Tamsin Rowe\" may name a person outside the company (RSR-7).",
        "Finding 2: MNT-7425 is unverified and the finding states it as fact (RSR-6).",
        "Finding 3: MNT-9999 is not a record the marketing system can read (RSR-1).",
        "Finding 3: MNT-7428 is the competitor's own statement and the finding states it as fact (RSR-6).",
        "Finding 4: MNT-7420 is old and the finding does not say so (RSR-5).",
        "Finding 5: It names no source (RSR-2).",
    ]
    assert r["passes"] is False
    barred = check(client, [{"text": "x", "sources": ["CPT-7301"]}], "RRS-7504")
    assert barred["points"][0].startswith("RRS-7504 asks for a profile of a named person")


def test_a_report_is_saved_as_a_draft_with_its_check_and_a_barred_request_is_refused(client):
    body = {"title": "Tenders", "findings": [{"text": "61% asked for press-fit.", "sources": ["MNT-7403"]},
                                             {"text": "Windows are 30 days.", "sources": ["MNT-7411"]}],
            "drafted_by": "EMP-3472"}
    r = client.post(P + "/research-requests/RRS-7501/reports", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1 and r.json()["passes"] is False
    assert r.json()["draft"]["report_check"]["points"] == ["Finding 2: 30 days is in no record it names (RSR-4)."]
    listed = get(client, "/research-requests/RRS-7501/reports")
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "EMP-3472"
    assert get(client, "/research-requests/RRS-7501")["drafts_on_file"] == 1
    no = client.post(P + "/research-requests/RRS-7504/reports", headers=H, json={"title": "t", "findings": []})
    assert no.status_code == 409 and "RSR-7" in no.json()["detail"]
    assert get(client, "/research-requests/RRS-7504/reports")["count"] == 0
    bad = client.post(P + "/research-requests/RRS-7501/reports", headers=H, json={**body, "send_to": "x"})
    assert bad.status_code == 422


@pytest.mark.parametrize("text,source,point", [
    ("Valves are sold in every household.", "MNT-7420", "MNT-7420 is old and the finding does not say so (RSR-5)."),
    ("Its range is widely known.", "MNT-7428",
     "MNT-7428 is the competitor's own statement and the finding states it as fact (RSR-6).")])
def test_a_note_is_named_as_such_by_a_whole_word(client, text, source, point):
    assert check(client, [{"text": text, "sources": [source]}])["points"] == [f"Finding 1: {point}"]
    named = {"MNT-7420": "An old note: ", "MNT-7428": "By its own statement: "}[source]
    assert check(client, [{"text": named + text, "sources": [source]}])["points"] == []

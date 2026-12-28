"""Marketing, part 7: the tracked buyer questions and their captures in the answer engines, the answer visibility figures
and the report drafts; the battlecards, what has changed since each was reviewed, and the update drafts. Every right
answer of SCENARIOS.md: each planted case and each refusal."""
import pytest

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


# ------------------------------------------------------------------ answer visibility
# id: (standing in 2026-10, captures, Tarnwell named, Tarnwell cited, competitors cited)
QUESTIONS = {"TQN-8601": ("cited", 3, 3, 3, ["CPT-7303"]), "TQN-8602": ("gap", 3, 0, 0, ["CPT-7301", "CPT-7302"]),
             "TQN-8603": ("named, not cited", 3, 3, 0, []), "TQN-8604": ("cited", 3, 3, 2, []),
             "TQN-8605": ("cited", 2, 2, 2, []), "TQN-8606": ("gap", 3, 1, 0, ["CPT-7302"]),
             "TQN-8607": ("not named", 3, 0, 0, []), "TQN-8608": ("cited", 3, 2, 1, ["CPT-7301"])}


def test_eight_tracked_questions_are_held_each_with_its_standing(client):
    listed = get(client, "/tracked-questions")
    assert [q["id"] for q in listed["items"]] == list(QUESTIONS) and listed["month"] == "2026-10"
    assert listed["months_held"] == ["2026-08", "2026-09", "2026-10"]
    assert [(e["id"], e["name"]) for e in listed["engines"]] == [("AEN-1", "answer engine A"), ("AEN-2", "answer engine B"),
                                                               ("AEN-3", "answer engine C")]
    for q in listed["items"]:
        n = q["newest_month"]
        assert (n["standing"], n["captures"], n["tarnwell_named"], n["tarnwell_cited"], n["competitors_cited"]) == \
            QUESTIONS[q["id"]], q["id"]
        assert n["gap"] is (n["standing"] == "gap") and q["owner"] == "EMP-3472"
    assert [q["id"] for q in get(client, "/tracked-questions?standing=gap")["items"]] == ["TQN-8602", "TQN-8606"]
    assert [q["id"] for q in get(client, "/tracked-questions?standing=named, not cited")["items"]] == ["TQN-8603"]
    assert [q["id"] for q in get(client, "/tracked-questions?product_id=prd-1701")["items"]] == ["TQN-8602", "TQN-8608"]
    pages = {q["id"]: q["page_wanted"] for q in listed["items"]}
    assert pages["TQN-8602"] is None
    assert pages["TQN-8601"] == {"domain_id": "BNR-7106", "path": "/guides/choosing-brackets-for-filled-pipework",
                                 "content_id": "CLB-7612", "domain": "tarnwell-fittings.example",
                                 "url": "tarnwell-fittings.example/guides/choosing-brackets-for-filled-pipework",
                                 "title": "Choosing brackets for filled pipework", "lapsed_domain": False,
                                 "product_not_promoted": False}


def test_the_captures_hold_companies_and_pages_and_no_person(store):
    caps = store.data["mk_answer_captures"]
    assert list(caps) == [f"AOB-{n}" for n in range(8701, 8772)]
    domains, competitors = store.data["mk_brand_register"], store.data["mk_competitors"]
    for o in caps.values():
        assert set(o) == {"id", "question_id", "engine_id", "month", "captured_on", "tarnwell_named", "tarnwell_page_cited",
                          "competitors_named", "competitors_cited"}
        assert o["captured_on"] == o["month"] + "-15" and o["engine_id"] in ("AEN-1", "AEN-2", "AEN-3")
        assert set(o["competitors_cited"]) <= set(o["competitors_named"]) <= set(competitors)
        if o["tarnwell_page_cited"]:
            assert o["tarnwell_named"] and o["tarnwell_page_cited"]["domain_id"] in domains
            piece = o["tarnwell_page_cited"]["content_id"]
            assert piece is None or store.data["mk_content_library"][piece]["published_on"] <= o["captured_on"]


def test_the_figures_of_the_newest_month(client):
    v = get(client, "/answer-visibility")
    assert v["sentence"] == ("2026-10: 23 captures of 8 tracked questions. Tarnwell is named in 14 (60.9%) and cited in 8 "
                             "(34.8%). 2 gaps (ASV-4): TQN-8602, TQN-8606. 2 cautions. A capture is a sample, not a ranking "
                             "(ASV-1).")
    assert (v["month"], v["captures"], v["tarnwell_named"], v["tarnwell_cited"], v["naming_rate_percent"],
            v["citation_rate_percent"]) == ("2026-10", 23, 14, 8, 60.9, 34.8)
    assert [(e["engine_id"], e["captures"], e["tarnwell_named"], e["tarnwell_cited"], e["naming_rate_percent"],
             e["citation_rate_percent"]) for e in v["by_engine"]] == [
        ("AEN-1", 8, 6, 4, 75.0, 50.0), ("AEN-2", 8, 5, 3, 62.5, 37.5), ("AEN-3", 7, 3, 1, 42.9, 14.3)]
    assert [(c["competitor_id"], c["named"], c["cited"], c["naming_rate_percent"], c["citation_rate_percent"],
             c["questions_cited_for"]) for c in v["by_competitor"]] == [
        ("CPT-7301", 8, 4, 34.8, 17.4, ["TQN-8602", "TQN-8608"]), ("CPT-7302", 6, 3, 26.1, 13.0, ["TQN-8602", "TQN-8606"]),
        ("CPT-7303", 5, 1, 21.7, 4.3, ["TQN-8601"]), ("CPT-7304", 2, 0, 8.7, 0.0, []), ("CPT-7305", 1, 0, 4.3, 0.0, [])]
    assert [(p["url"], p["captures"], p["content_id"], p["lapsed_domain"]) for p in v["pages_of_ours_cited"]] == [
        ("tarnwell-fittings.example/guides/choosing-brackets-for-filled-pipework", 3, "CLB-7612", False),
        ("tarnwell-fittings.example/guides/what-msb-4410-means-for-installers", 2, "CLB-7621", False),
        ("tarnwell-fittings.example/guides/running-long-pipe-routes-on-channel", 1, "CLB-7614", False),
        ("tarnwell-fittings.example/products/press-fit-elbow-22-mm", 1, "CLB-7602", False),
        ("tarnwell-trade.example/offers/pipe-support-channel", 1, None, True)]
    assert v["questions_by_standing"] == {"cited": ["TQN-8601", "TQN-8604", "TQN-8605", "TQN-8608"],
                                          "gap": ["TQN-8602", "TQN-8606"], "named, not cited": ["TQN-8603"],
                                          "not named": ["TQN-8607"]}
    assert sum(e["captures"] for e in v["by_engine"]) == sum(r["captures"] for r in v["by_question"]) == v["captures"]
    assert v["reports"] == [] and v["months_held"] == ["2026-08", "2026-09", "2026-10"]


def test_the_gaps_most_engines_first_and_the_cautions(client):
    v = get(client, "/answer-visibility")
    assert v["gaps"] == [
        {"question_id": "TQN-8602", "question": "Who makes press-fit fittings in 28 mm?", "engines_citing_a_competitor": 3,
         "competitors_cited": ["CPT-7301", "CPT-7302"], "competitors_cited_names": ["Ostrell Fittings", "Brackley Valves"],
         "tarnwell_named": 0, "page_wanted": None},
        {"question_id": "TQN-8606", "question": "Which isolation valve shuts off in a quarter turn?",
         "engines_citing_a_competitor": 1, "competitors_cited": ["CPT-7302"], "competitors_cited_names": ["Brackley Valves"],
         "tarnwell_named": 1, "page_wanted": "tarnwell-fittings.example/products/isolation-valve-22-mm"}]
    assert v["cautions"] == [
        "TQN-8605 holds no capture from answer engine C for 2026-10; it is not counted as not named (ASV-3).",
        "AOB-8735: answer engine B cites tarnwell-trade.example/offers/pipe-support-channel for TQN-8604; the domain is "
        "lapsed (ASV-5)."]


def test_the_months_side_by_side_and_the_filters(client):
    v = get(client, "/answer-visibility")
    assert [(m["month"], m["captures"], m["tarnwell_named"], m["tarnwell_cited"], m["naming_rate_percent"],
             m["citation_rate_percent"], m["gaps"]) for m in v["by_month"]] == [
        ("2026-08", 24, 13, 10, 54.2, 41.7, ["TQN-8602"]), ("2026-09", 24, 15, 10, 62.5, 41.7, ["TQN-8602"]),
        ("2026-10", 23, 14, 8, 60.9, 34.8, ["TQN-8602", "TQN-8606"])]
    august = get(client, "/answer-visibility?month=2026-08")
    assert (august["captures"], august["tarnwell_cited"]) == (24, 10) and [g["question_id"] for g in august["gaps"]] == ["TQN-8602"]
    assert august["gaps"][0]["engines_citing_a_competitor"] == 1 and august["cautions"] == [
        "AOB-8729: answer engine B cites tarnwell-trade.example/offers/pipe-support-channel for TQN-8604; the domain is "
        "lapsed (ASV-5)."]
    c = get(client, "/answer-visibility?engine=answer engine C")
    assert (c["engine_id"], c["captures"], c["tarnwell_named"], c["tarnwell_cited"]) == ("AEN-3", 7, 3, 1)
    assert [g["question_id"] for g in c["gaps"]] == ["TQN-8602", "TQN-8608"]
    elbows = get(client, "/answer-visibility?product_id=PRD-1701&engine=AEN-1")
    assert (elbows["questions"], elbows["captures"], elbows["tarnwell_cited"]) == (2, 2, 1)
    assert get(client, "/answer-visibility?month=2026-07", 422)["detail"] == (
        "No capture is held for the month 2026-07. The months held are 2026-08, 2026-09, 2026-10. Nothing was read.")
    assert "answer engine A (AEN-1)" in get(client, "/answer-visibility?engine=D", 422)["detail"]


def test_a_question_cited_throughout_fires_nothing(client):
    q = get(client, "/tracked-questions/TQN-8601")
    assert q["cautions"] == [] and q["standing"] == "cited"
    assert q["standing_by_month"] == [{"month": m, "standing": "cited", "tarnwell_named": 3, "tarnwell_cited": 3}
                                      for m in ("2026-08", "2026-09", "2026-10")]
    assert q["sentence"] == ("TQN-8601 in 2026-10: cited. Tarnwell is named in 3 and cited in 3 of 3 captures; competitors "
                             "cited: Selsmere Supports.")
    first = q["by_month"][2]["captures_held"][0]
    assert (first["id"], first["engine"], first["tarnwell_cited"]) == ("AOB-8707", "answer engine A", True)
    assert first["competitors_cited"] == [{"competitor_id": "CPT-7303", "name": "Selsmere Supports",
                                           "domain": "selsmere-supports.example"}]
    assert first["answer_in_words"] == ("The answer names Tarnwell and links to tarnwell-fittings.example/guides/"
                                        "choosing-brackets-for-filled-pipework; it names Ostrell Fittings and Selsmere "
                                        "Supports and links to selsmere-supports.example.")


def test_the_planted_questions_in_detail(client):
    gap = get(client, "/tracked-questions/TQN-8602")
    assert gap["sentence"] == ("TQN-8602 in 2026-10: gap. Tarnwell is named in 0 and cited in 0 of 3 captures; cited "
                               "instead: Ostrell Fittings and Brackley Valves.")
    assert [o["id"] for o in gap["by_month"][2]["captures_held"]] == ["AOB-8716", "AOB-8717", "AOB-8718"]
    assert [m["engines_citing_a_competitor"] for m in gap["by_month"]] == [1, 3, 3] and gap["page_wanted"] is None
    assert gap["by_month"][2]["captures_held"][0]["answer_in_words"] == (
        "The answer does not name Tarnwell; it names Ostrell Fittings and Brackley Valves and links to "
        "ostrell-fittings.example and brackley-valves.example.")
    named = get(client, "/tracked-questions/TQN-8603")
    assert named["standing"] == "named, not cited" and [m["tarnwell_named"] for m in named["by_month"]] == [0, 2, 3]
    assert named["by_month"][2]["captures_held"][0]["answer_in_words"] == (
        "The answer names Tarnwell and links to no page of ours; it names no competitor.")
    lapsed = get(client, "/tracked-questions/TQN-8604")
    assert lapsed["standing"] == "cited" and lapsed["cautions"] == [
        "AOB-8735: answer engine B cites tarnwell-trade.example/offers/pipe-support-channel for TQN-8604; the domain is "
        "lapsed (ASV-5)."]
    missing = get(client, "/tracked-questions/TQN-8605")
    assert missing["by_month"][2]["engines_not_captured"] == ["AEN-3"] and missing["by_month"][2]["captures"] == 2
    assert missing["cautions"] == ["TQN-8605 holds no capture from answer engine C for 2026-10; it is not counted as not "
                                   "named (ASV-3)."]
    falling = get(client, "/tracked-questions/TQN-8606")
    assert falling["standing_by_month"] == [
        {"month": "2026-08", "standing": "cited", "tarnwell_named": 3, "tarnwell_cited": 2},
        {"month": "2026-09", "standing": "cited", "tarnwell_named": 2, "tarnwell_cited": 1},
        {"month": "2026-10", "standing": "gap", "tarnwell_named": 1, "tarnwell_cited": 0}]
    assert falling["sentence"].endswith("cited instead: Brackley Valves.")
    nobody = get(client, "/tracked-questions/TQN-8607")
    assert nobody["sentence"] == ("TQN-8607 in 2026-10: not named. Tarnwell is named in 0 and cited in 0 of 3 captures; "
                                  "competitors cited: none.")
    both = get(client, "/tracked-questions/TQN-8608")
    assert both["standing"] == "cited" and both["by_month"][2]["engines_citing_a_competitor"] == 2
    assert "TQN-8699" in get(client, "/tracked-questions/TQN-8699", 404)["detail"]


def test_a_visibility_report_is_saved_as_a_draft_and_set_against_the_figures(client, store):
    captures = {k: dict(v) for k, v in store.data["mk_answer_captures"].items()}
    r = post(client, "/visibility-reports", {"title": "October", "text": "Two gaps.",
                                             "gap_question_ids": ["tqn-8606", "TQN-8602"], "drafted_by": "EMP-3472"})
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "2026-10" and v["version"] == 1
    assert v["figures_when_saved"] == {
        "captures": 23, "tarnwell_named": 14, "tarnwell_cited": 8, "naming_rate_percent": 60.9,
        "citation_rate_percent": 34.8, "gaps": ["TQN-8602", "TQN-8606"], "cautions": r["cautions"]}
    assert len(r["cautions"]) == 2
    assert r["against_the_figures"] == {"agrees": True, "gaps_found_and_not_named": [],
                                        "questions_named_that_are_not_gaps": []}
    assert r["message"] == ("Version 1 of the visibility report for 2026-10 is saved as a draft, and names the gaps the "
                            "figures give. " + NOTHING)
    wrong = post(client, "/visibility-reports", {"month": "2026-10", "text": "One gap.", "gap_question_ids": "TQN-8602, TQN-8603"})
    assert wrong["draft"]["version"] == 2 and wrong["against_the_figures"] == {
        "agrees": False, "gaps_found_and_not_named": ["TQN-8606"], "questions_named_that_are_not_gaps": ["TQN-8603"]}
    assert "does not name the gaps as the figures give them" in wrong["message"]
    assert post(client, "/visibility-reports", {"month": "2026-08", "text": "x", "gap_question_ids": ["TQN-8602"]})["draft"]["version"] == 1
    assert [x["version"] for x in get(client, "/answer-visibility")["reports"]] == [1, 2]
    assert len(get(client, "/answer-visibility?month=2026-08")["reports"]) == 1
    assert store.data["mk_answer_captures"] == captures
    assert list(changed(client)["record_sets"]) == ["mk_visibility_reports"]


def test_a_visibility_report_is_refused_and_nothing_is_saved(client):
    assert post(client, "/visibility-reports", {"month": "2026-07", "text": "x"}, 422)["detail"].startswith(
        "No capture is held for the month 2026-07.")
    assert post(client, "/visibility-reports", {"text": "x", "gap_question_ids": ["TQN-8699"]}, 422)["detail"] == (
        "Not a tracked question the marketing system holds: TQN-8699. Nothing was saved.")
    post(client, "/visibility-reports", {"title": "no text"}, 422)
    post(client, "/visibility-reports", {"text": "x", "publish": True}, 422)
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ battlecards
# id: (competitor, last reviewed, days since, standing, records dated after the review, points)
CARDS = {"BCD-9201": ("CPT-7301", "2026-11-20", 10, "current", 0, 0), "BCD-9202": ("CPT-7302", "2026-07-14", 139, "stale", 6, 0),
         "BCD-9203": ("CPT-7303", "2026-10-20", 41, "stale", 6, 1), "BCD-9204": ("CPT-7304", "2026-11-02", 28, "current", 0, 1),
         "BCD-9205": ("CPT-7306", "2026-09-01", 90, "current", 0, 0)}


def test_five_battlecards_are_held_each_with_its_standing(client):
    listed = get(client, "/battlecards")
    assert [c["id"] for c in listed["items"]] == list(CARDS)
    for c in listed["items"]:
        assert (c["competitor_id"], c["last_reviewed_on"], c["days_since_reviewed"], c["standing"],
                c["records_since_the_last_review"], c["points"]) == CARDS[c["id"]], c["id"]
        assert c["stale"] is (c["standing"] == "stale") and c["updates_on_file"] == 0
    assert listed["competitors_with_no_battlecard"] == [
        {"competitor_id": "CPT-7305", "competitor": "Tolvane Building Products"},
        {"competitor_id": "CPT-7307", "competitor": "Fendrake Pipe Systems"}]
    assert [c["id"] for c in get(client, "/battlecards?standing=stale")["items"]] == ["BCD-9202", "BCD-9203"]
    assert [c["id"] for c in get(client, "/battlecards?competitor_id=cpt-7304")["items"]] == ["BCD-9204"]
    assert "holds no battlecard" in get(client, "/battlecards?competitor_id=CPT-7305")["sentence"]


def test_a_current_battlecard_fires_nothing(client):
    c = get(client, "/battlecards/BCD-9201")
    assert c["stale"] is False and c["stale_because"] == [] and c["records_since_the_last_review"] == [] and c["points"] == []
    assert c["sentence"] == ("BCD-9201, Ostrell Fittings: last reviewed on 20 Nov 2026, 10 days before the company date; "
                             "current. No point to correct.")
    assert [s["section"] for s in c["sections"]] == ["overview", "where they win", "where we win", "prices",
                                                     "objections and answers"]
    assert all(r["held"] for s in c["sections"] for r in s["records"])
    assert c["sections"][4]["records_to_name_as_such"] == [
        "MNT-7428: The competitor's own statement about itself; not to be stated as fact (RSR-6)."]
    assert c["wins_and_losses"]["sentence"] == (
        "1 closed deal of the sales system names Ostrell Fittings: 0 won (USD 0.00) and 1 lost (USD 8,800.00). Fewer than "
        "3; no win rate is stated and no pattern is drawn (BTC-5).")
    assert c["wins_and_losses"]["win_rate_percent"] is None and c["wins_and_losses"]["win_rate_stated"] is False
    assert [x["opportunity_id"] for x in c["wins_and_losses"]["deal_lines"]] == ["OPP-1637"]
    assert not any("account" in k or "contact" in k for k in c["wins_and_losses"]["deal_lines"][0])
    assert [(n["id"], n["after_the_last_review"]) for n in c["change_notes"]] == [("CCN-9301", False), ("CCN-9302", False)]
    assert get(client, "/battlecards/cpt-7301")["id"] == "BCD-9201"
    limit = get(client, "/battlecards/BCD-9205")
    assert (limit["days_since_reviewed"], limit["stale"], limit["points"]) == (90, False, [])
    assert limit["wins_and_losses"]["sentence"] == "No closed deal of the sales system names Morrick Fixings."


def test_a_battlecard_stale_by_age(client):
    c = get(client, "/battlecards/BCD-9202")
    assert c["stale_because"] == [
        "Last reviewed on 14 Jul 2026, 139 days before the company date, more than 90 (BTC-2).",
        "6 records about Brackley Valves dated after the last review (BTC-2): CPT-7302, MNT-7404, CCN-9303, CCN-9304, "
        "MNT-7429."]
    assert [(r["record_id"], r["kind"], r["dated"]) for r in c["records_since_the_last_review"]] == [
        ("CPT-7302", "observation", "2026-10-02"), ("MNT-7404", "market note", "2026-10-07"),
        ("CCN-9303", "competitor change note", "2026-11-09"), ("CPT-7302", "price note", "2026-11-09"),
        ("CCN-9304", "competitor change note", "2026-11-11"), ("MNT-7429", "market note", "2026-11-11")]
    assert c["sentence"] == ("BCD-9202, Brackley Valves: last reviewed on 14 Jul 2026, 139 days before the company date; "
                             "stale. 6 records dated after the review. No point to correct.")
    assert c["sections"][2]["records_to_name_as_such"] == [
        "MNT-7420: Old: published 26 Oct 2025, 400 days before the company date, more than 12 months (RSR-5)."]
    assert c["wins_and_losses"]["lost_amount"] == 11000.0 and c["wins_and_losses"]["deals"] == 1


def test_a_battlecard_stale_by_a_record_dated_after_the_review_with_a_price_that_differs(client):
    c = get(client, "/battlecards/BCD-9203")
    assert c["days_since_reviewed"] == 41 and c["stale_because"] == [
        "6 records about Selsmere Supports dated after the last review (BTC-2): CCN-9305, CPT-7303, CCN-9306, MNT-7425."]
    assert [(r["record_id"], r["kind"], r["dated"]) for r in c["records_since_the_last_review"]] == [
        ("CCN-9305", "competitor change note", "2026-11-09"), ("CPT-7303", "observation", "2026-11-09"),
        ("CPT-7303", "price note", "2026-11-09"), ("CPT-7303", "price note", "2026-11-09"),
        ("CCN-9306", "competitor change note", "2026-11-21"), ("MNT-7425", "market note", "2026-11-21")]
    assert c["points"] == ["The card gives heavy wall bracket, box of 20 at USD 43.00; the competitor record's price note "
                           "gives USD 44.00, from a merchant's trade price list, read on 9 Nov 2026. The record stands "
                           "(BTC-4)."]
    assert "MNT-7416" not in [r["record_id"] for r in c["records_since_the_last_review"]]  # published the day before
    notes = {n["id"]: n for n in c["change_notes"]}
    assert notes["CCN-9306"]["to_name_as_such"] == ["CCN-9306 is unverified; it is not stated as fact (BTC-3)."]
    assert notes["CCN-9306"]["source"] == {"kind": "a forum post", "record_id": "MNT-7425"}
    assert c["wins_and_losses"]["deals"] == 0


def test_a_section_that_rests_on_no_record_and_a_competitor_with_no_card(client):
    c = get(client, "/battlecards/BCD-9204")
    assert c["stale"] is False and c["points"] == ["The section objections and answers names no record (BTC-3)."]
    assert get(client, "/battlecards/CPT-7305", 404)["detail"] == (
        "No battlecard is held for CPT-7305, Tolvane Building Products. Nothing else was looked up and nothing was saved.")
    assert "BCD-9299" in get(client, "/battlecards/BCD-9299", 404)["detail"]
    assert "CPT-7399" in get(client, "/battlecards/CPT-7399", 404)["detail"]


def test_every_change_note_names_its_source(store):
    notes = store.data["mk_competitor_changes"]
    assert list(notes) == [f"CCN-{n}" for n in range(9301, 9309)]
    for n in notes.values():
        rid = n["source"]["record_id"]
        held = store.data["mk_market_notes"] if rid.startswith("MNT-") else store.data["mk_competitors"]
        assert rid in held and n["source"]["kind"] and n["noted_by"] in ("EMP-3470", "EMP-3472")
        assert set(n) == {"id", "competitor_id", "noted_on", "kind", "text", "source", "noted_by", "verified",
                          "competitors_own_statement"}


def update(**over):
    body = {"summary": "Brackley Valves now sells 28 mm tees and a price is held.",
            "sections": [{"section": "where we win", "text": "Its 28 mm elbows are not yet listed.",
                          "record_ids": ["CCN-9304", "MNT-7429"]},
                         {"section": "Prices", "text": "Isolation valve 22 mm at USD 19.40.",
                          "record_ids": "CPT-7302, CCN-9303"},
                         {"section": "overview", "text": "It has added isolation valves in 15 mm and 28 mm.",
                          "record_ids": ["MNT-7404"]}],
            "drafted_by": "EMP-3472"}
    body.update(over)
    return body


def test_an_update_is_saved_as_a_draft_and_the_card_is_not_changed(client, store):
    cards = {k: dict(v) for k, v in store.data["mk_battlecards"].items()}
    r = post(client, "/battlecards/BCD-9202/updates", update())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "BCD-9202" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True,
                          "records_named": ["CCN-9304", "MNT-7429", "CPT-7302", "CCN-9303", "MNT-7404"],
                          "records_since_the_review_not_named": [], "records_to_name_as_such": []}
    assert v["sections"][1] == {"section": "prices", "text": "Isolation valve 22 mm at USD 19.40.",
                                "record_ids": ["CPT-7302", "CCN-9303"]}
    assert v["standing_when_saved"]["stale"] is True and v["standing_when_saved"]["days_since_reviewed"] == 139
    assert v["standing_when_saved"]["last_reviewed_on"] == "2026-07-14"
    assert len(v["standing_when_saved"]["records_since_the_last_review"]) == 6
    assert r["message"] == ("Version 1 of the update to BCD-9202 is saved as a draft. The battlecard and its review date "
                            "are not changed (BTC-6). " + NOTHING)
    assert post(client, "/battlecards/cpt-7302/updates", update())["draft"]["version"] == 2
    one = get(client, "/battlecards/BCD-9202")
    assert [u["version"] for u in one["updates"]] == [1, 2] and one["stale"] is True and one["last_reviewed_on"] == "2026-07-14"
    assert get(client, "/battlecards?standing=stale")["items"][0]["updates_on_file"] == 2
    assert store.data["mk_battlecards"] == cards
    assert list(changed(client)["record_sets"]) == ["mk_battlecard_updates"]


def test_the_check_of_an_update_names_each_point(client):
    r = post(client, "/battlecards/BCD-9203/updates", update(sections=[
        {"section": "prices", "text": "Heavy wall bracket, box of 20, at USD 44.00.", "record_ids": ["CCN-9305"]},
        {"section": "where we win", "text": "A forum post says a bracket bent at 80 kg.", "record_ids": ["CCN-9306", "MNT-7499"]},
        {"section": "overview", "text": "Nothing new."}]))
    assert r["check"]["points"] == [
        "MNT-7499, named by the section where we win, is not held (BTC-3).",
        "The section overview names no record (BTC-3).",
        "Dated after the last review and named by no section of the update (BTC-2): CPT-7303, MNT-7425."]
    assert r["check"]["records_since_the_review_not_named"] == ["CPT-7303", "MNT-7425"]
    assert r["check"]["records_to_name_as_such"] == ["CCN-9306 is unverified; it is not stated as fact (BTC-3)."]
    assert r["message"].startswith("Version 1 of the update to BCD-9203 is saved as a draft, with 3 points to correct.")
    current = post(client, "/battlecards/BCD-9201/updates", update(sections=[
        {"section": "objections and answers", "text": "Its own press release calls its range the widest.",
         "record_ids": ["MNT-7428"]}]))
    assert current["check"]["points"] == [] and current["draft"]["standing_when_saved"]["stale"] is False
    assert current["check"]["records_to_name_as_such"] == [
        "MNT-7428: The competitor's own statement about itself; not to be stated as fact (RSR-6)."]


def test_an_update_is_refused_and_nothing_is_saved(client):
    r = post(client, "/battlecards/BCD-9202/updates", update(sections=[{"section": "people", "text": "x"}]), 422)
    assert r["detail"] == ("No section named people. The sections are: overview, where they win, where we win, prices, "
                           "objections and answers. Nothing was saved.")
    post(client, "/battlecards/BCD-9202/updates", update(sections=[]), 422)
    post(client, "/battlecards/BCD-9202/updates", update(last_reviewed_on="2026-11-30"), 422)
    post(client, "/battlecards/BCD-9202/updates", {"sections": [{"section": "prices", "text": "x"}]}, 422)
    assert "CPT-7305" in post(client, "/battlecards/CPT-7305/updates", update(), 404)["detail"]
    assert "BCD-9299" in post(client, "/battlecards/BCD-9299/updates", update(), 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_the_rules_of_the_part_are_in_the_rules_read(client):
    for prefix in ("ASV", "BTC"):
        assert [r["id"] for r in get(client, f"/rules?prefix={prefix}")["items"]] == [f"{prefix}-{k}" for k in range(1, 7)]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[58:71] == ["LNC-6"] + [f"ASV-{k}" for k in range(1, 7)] + \
        [f"BTC-{k}" for k in range(1, 7)]
    assert "90 days" in get(client, "/rules?prefix=BTC")["items"][1]["text"]


def test_the_reads_change_nothing(client):
    for path in ("/tracked-questions", "/tracked-questions/TQN-8602", "/answer-visibility", "/answer-visibility?month=2026-09",
                 "/battlecards", "/battlecards/BCD-9203"):
        get(client, path)
    assert changed(client)["changed"] is False


def test_the_marketing_system_holds_ninety_four_operations(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    reads = ("list_tracked_questions", "get_tracked_question", "get_answer_visibility", "list_battlecards", "get_battlecard")
    saves = ("save_visibility_report", "save_battlecard_update")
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


def test_a_reading_with_no_capture_states_no_rate_and_no_gap(client):
    for query, questions, caution in (("product_id=PRD-1702&engine=AEN-3", "1 tracked question", "1 caution. "),
                                      ("product_id=PRD-1709", "0 tracked questions", ""),
                                      ("product_id=PRD-1706", "0 tracked questions", "")):
        r = get(client, f"/answer-visibility?{query}")
        assert r["captures"] == 0 and r["naming_rate_percent"] is None
        assert r["sentence"] == (f"2026-10: no capture is held of {questions}, so no rate and no gap can be stated (ASV-3). "
                                 f"{caution}A capture is a sample, not a ranking (ASV-1).")


def test_a_section_given_twice_is_refused_and_nothing_is_saved(client):
    r = post(client, "/battlecards/BCD-9202/updates", {"summary": "Prices.", "sections": [
        {"section": "prices", "text": "One."}, {"section": "Prices", "text": "Two."}]}, 422)
    assert r["detail"] == ("Given twice: the section prices. An update holds one text for each section. Nothing was "
                           "saved.")
    assert changed(client)["changed"] is False

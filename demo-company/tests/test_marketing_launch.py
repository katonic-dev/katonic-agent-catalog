"""Marketing, part 6: the draft assets and their pre-launch check, the campaign requests and their briefs, the launches
with their product facts and their messaging packs. Every right answer of SCENARIOS.md: each planted case and each refusal."""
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


# ------------------------------------------------------------------ draft assets
# id: (rules broken, points, days waiting)
ASSETS = {"DAS-8801": ([], 0, 4), "DAS-8802": (["BRW-1", "BRW-3"], 3, 4), "DAS-8803": (["PLC-2"], 1, 6),
          "DAS-8804": ([], 0, 5), "DAS-8805": (["PLC-3", "PLC-4"], 2, 7), "DAS-8806": (["BRW-6", "BRW-7"], 2, 10),
          "DAS-8807": (["PLC-5", "PLC-6"], 2, 3), "DAS-8808": (["BRW-5"], 1, 3)}


def test_eight_draft_assets_are_held_each_with_its_check(client):
    listed = get(client, "/draft-assets")
    assert [a["id"] for a in listed["items"]] == list(ASSETS)
    for a in listed["items"]:
        rules, points, days = ASSETS[a["id"]]
        assert (a["rules_broken"], a["points"], a["days_waiting"], a["nothing_to_correct"]) == \
            (rules, points, days, not points), a["id"]
        assert a["status"] == "awaiting check" and "text" not in a and a["checks_on_file"] == 0
        one = get(client, f"/draft-assets/{a['id']}")
        assert one["check"]["rules_broken"] == rules and one["check"]["points"] == points == len(one["check"]["findings"])
        assert one["text"] and one["checks"] == []
    assert [a["id"] for a in get(client, "/draft-assets?rule=plc-2")["items"]] == ["DAS-8803"]
    assert [a["id"] for a in get(client, "/draft-assets?market=Ostrenia")["items"]] == ["DAS-8805"]
    assert [a["id"] for a in get(client, "/draft-assets?product_id=PRD-1705")["items"]] == ["DAS-8803", "DAS-8804"]
    assert [a["id"] for a in get(client, "/draft-assets?channel=social post")["items"]] == ["DAS-8801", "DAS-8802"]
    assert "holds no draft asset" in get(client, "/draft-assets?market=Calvaro")["sentence"]


def test_the_clean_assets_fire_nothing(client):
    for aid in ("DAS-8801", "DAS-8804"):
        a = get(client, f"/draft-assets/{aid}")
        assert a["check"]["findings"] == [] and a["check"]["nothing_to_correct"] is True
        assert a["sentence"] == (f"{aid}: nothing to correct against the brand guide and the pre-launch rules. The check "
                                 "approves nothing (PLC-1).")
    with_sentence = get(client, "/draft-assets/DAS-8804")
    assert "Loads are for the fixings and wall types named on the product sheet." in with_sentence["text"]
    assert [c["claim_id"] for c in with_sentence["check"]["brand_guide"]["claims_stated"]] == ["MCL-7211"]


@pytest.mark.parametrize("aid,findings", [
    ("DAS-8802", [("BRW-3", "\"guaranteed\": a word the company does not use (BRW-3)."),
                  ("BRW-3", "\"best\": a word the company does not use (BRW-3)."),
                  ("BRW-1", "An exclamation mark is used; the brand guide uses none (BRW-1).")]),
    ("DAS-8803", [("PLC-2", "A load in kg is stated and the load sentence is not in the text (PLC-2): \"Loads are for the "
                            "fixings and wall types named on the product sheet.\"")]),
    ("DAS-8805", [("PLC-3", "The asset is for Ostrenia, a pressure in bar is stated and the pressure sentence is not in "
                            "the text (PLC-3): \"Pressure ratings are from tests in Meridia. Check the standard that "
                            "applies on your site.\""),
                  ("PLC-4", "\"drinking water\": no certificate for drinking water is held (PLC-4).")]),
    ("DAS-8806", [("BRW-7", "MCL-7206 is stated (service life of 25 years) and is not usable today: expired."),
                  ("BRW-6", "25 years is held by no usable claim (MCL-7206 holds it, expired).")]),
    ("DAS-8807", [("PLC-5", "\"fire rated\": no fire test is on file (PLC-5)."),
                  ("PLC-6", "\"eco-friendly\": a word the pre-launch rules bar of a product (PLC-6).")]),
    ("DAS-8808", [("BRW-5", "PRD-1709 is not promoted (BRW-5); found: legacy valve 15 mm.")]),
])
def test_each_planted_asset_has_its_findings(client, aid, findings):
    check = get(client, f"/draft-assets/{aid}")["check"]
    assert [(f["rule"], f["sentence"]) for f in check["findings"]] == findings
    assert check["sentence"].startswith(f"{aid}: {len(findings)} point{'s' if len(findings) > 1 else ''} to correct; "
                                        f"rules broken: {', '.join(ASSETS[aid][0])}.")


def test_the_same_pressure_in_meridia_needs_no_pressure_sentence_and_capitals_are_found(client, store):
    asset = store.data["mk_draft_assets"]["DAS-8805"]
    asset["market"] = "Meridia"
    assert get(client, "/draft-assets/DAS-8805")["check"]["rules_broken"] == ["PLC-4"]
    asset["market"] = "Ostrenia"
    asset["text"] += " Pressure ratings are from tests in Meridia. Check the standard that applies on your site."
    assert get(client, "/draft-assets/DAS-8805")["check"]["rules_broken"] == ["PLC-4"]
    store.data["mk_draft_assets"]["DAS-8801"]["text"] = "TARNWELL press-fit elbows are rated to 16 bar working pressure."
    assert get(client, "/draft-assets/DAS-8801")["check"]["findings"] == [
        {"rule": "BRW-2", "sentence": "TARNWELL is written in capitals in running text (BRW-2)."}]


def test_a_check_is_saved_as_a_draft_and_set_against_the_check_in_code(client, store):
    before = {k: dict(v) for k, v in store.data["mk_draft_assets"].items()}
    r = post(client, "/draft-assets/DAS-8805/checks", {"verdict": "points to correct", "rules_broken": ["plc-4", "PLC-3"],
                                                        "text": "Two points.", "drafted_by": "EMP-3470"})
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "DAS-8805"
    assert v["version"] == 1 and v["drafted_by"] == "EMP-3470" and v["rules_broken"] == ["PLC-3", "PLC-4"]
    assert v["check_when_saved"]["rules_broken"] == ["PLC-3", "PLC-4"] and len(v["check_when_saved"]["findings"]) == 2
    assert r["against_the_check"] == {"agrees": True, "rules_found_and_not_named": [], "rules_named_and_not_found": [],
                                      "verdict_agrees": True}
    assert r["message"] == ("Version 1 of the check of DAS-8805 is saved as a draft, and agrees with the check worked out "
                            "in code. It approves nothing and the asset is not changed. " + NOTHING)
    wrong = post(client, "/draft-assets/DAS-8805/checks", {"verdict": "Nothing to correct", "rules_broken": "BRW-3",
                                                            "text": "Clean."})
    assert wrong["draft"]["version"] == 2 and wrong["draft"]["verdict"] == "nothing to correct"
    assert wrong["against_the_check"] == {"agrees": False, "rules_found_and_not_named": ["PLC-3", "PLC-4"],
                                          "rules_named_and_not_found": ["BRW-3"], "verdict_agrees": False}
    assert "differs from the check worked out in code" in wrong["message"]
    one = get(client, "/draft-assets/DAS-8805")
    assert [c["version"] for c in one["checks"]] == [1, 2] and one["status"] == "awaiting check"
    assert get(client, "/draft-assets?market=Ostrenia")["items"][0]["checks_on_file"] == 2
    assert store.data["mk_draft_assets"] == before
    assert list(changed(client)["record_sets"]) == ["mk_asset_checks"]
    clean = post(client, "/draft-assets/DAS-8801/checks", {"verdict": "nothing to correct", "text": "Nothing to correct."})
    assert clean["against_the_check"]["agrees"] is True


def test_a_check_is_refused_and_nothing_is_saved(client):
    r = post(client, "/draft-assets/DAS-8802/checks", {"verdict": "points to correct", "rules_broken": ["BRW-3", "XYZ-9"],
                                                        "text": "x"}, 422)
    assert r["detail"] == ("Not a rule the marketing system holds: XYZ-9. The rules are listed by list_marketing_rules. "
                           "Nothing was saved.")
    post(client, "/draft-assets/DAS-8802/checks", {"verdict": "approved", "text": "x"}, 422)
    post(client, "/draft-assets/DAS-8802/checks", {"verdict": "points to correct", "text": "x", "approve": True}, 422)
    post(client, "/draft-assets/DAS-8802/checks", {"verdict": "points to correct"}, 422)
    assert "DAS-8899" in post(client, "/draft-assets/DAS-8899/checks", {"verdict": "points to correct", "text": "x"}, 404)["detail"]
    assert "DAS-8899" in get(client, "/draft-assets/DAS-8899", 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ campaign requests
def test_six_campaign_requests_are_held_and_the_filters_work(client):
    listed = get(client, "/campaign-requests")
    assert [r["id"] for r in listed["items"]] == [f"CRQ-{n}" for n in range(8901, 8907)]
    assert {r["id"]: (r["can_be_briefed"], len(r["cautions"]), r["inputs_missing"]) for r in listed["items"]} == {
        "CRQ-8901": (True, 0, []), "CRQ-8902": (True, 1, []), "CRQ-8903": (False, 1, ["budget"]),
        "CRQ-8904": (False, 1, []), "CRQ-8905": (True, 1, []), "CRQ-8906": (True, 0, [])}
    assert [r["id"] for r in get(client, "/campaign-requests?can_be_briefed=no")["items"]] == ["CRQ-8903", "CRQ-8904"]
    assert [r["id"] for r in get(client, "/campaign-requests?channel=webinar")["items"]] == ["CRQ-8903", "CRQ-8906"]
    assert [r["id"] for r in get(client, "/campaign-requests?product_id=prd-1704")["items"]] == ["CRQ-8905"]
    assert "trade show" in listed["channels_held"] and "blog post" in listed["channels_held"]
    for r in listed["items"]:
        assert r["requested_by"] in ("EMP-3470", "EMP-3471") and r["currency"] == "USD" and r["template_id"] == "BTP-1"
        assert not any("contact" in k or "email" in k for k in r)


def test_a_complete_request_gives_everything_a_brief_is_written_from(client):
    r = get(client, "/campaign-requests/CRQ-8901")
    assert r["cautions"] == [] and r["can_be_briefed"] is True and r["inputs_missing"] == []
    assert r["sentence"] == ("CRQ-8901, pipe support channel 3 m (PRD-1705), trade press advertisement, budget USD "
                             "9,000.00: a brief can be written. No caution.")
    assert [f["field"] for f in r["template"]["inputs_from_the_request"]] == [
        "objective", "product_id", "segment_id", "channel", "budget", "starts_on", "ends_on"]
    assert [f["field"] for f in r["template"]["written_in_the_brief"]] == [
        "key_messages", "claim_ids", "what_will_be_counted", "past_campaign_ids", "text"]
    assert (r["segment"]["id"], r["segment"]["profiles_newest_month"], r["segment"]["month"]) == ("SEG-8108", "207", "2026-10")
    assert r["segment"]["advertising_use_allowed"] is True and r["use_the_channel_needs"] == "advertising"
    assert r["messaging"]["claims_usable"] == ["MCL-7211", "MCL-7212", "MCL-7222"] and r["messaging"]["claims_not_usable"] == []
    past = {p["campaign_id"]: p for p in r["past_campaigns"]["same_product"]}
    assert list(past) == ["CMP-7903", "CMP-7910"]
    assert (past["CMP-7903"]["spend_total"], past["CMP-7903"]["leads_total"], past["CMP-7903"]["cost_per_lead"]) == \
        (8500.0, 0, None)
    assert past["CMP-7903"]["cautions"] == ["USD 8,500.00 was spent and no lead was counted; no cost for each lead is "
                                            "given (CPR-4)."]
    assert past["CMP-7910"]["figures_final"] is False and r["past_campaigns"]["same_channel_other_products"] == []
    assert (r["starts_on"], r["ends_on"], r["wanted_by"], r["days_to_wanted_by"]) == \
        ("2027-02-01", "2027-03-31", "2026-12-08", 8)
    other = get(client, "/campaign-requests/CRQ-8906")
    assert other["cautions"] == [] and [p["campaign_id"] for p in other["past_campaigns"]["same_product"]] == ["CMP-7904"]
    assert other["past_campaigns"]["same_product"][0]["cautions"] == [
        "CMP-7904 is running to 31 Dec 2026; its figures are not final (CPR-2)."]


@pytest.mark.parametrize("rid,caution", [
    ("CRQ-8902", "SEG-8107's consent basis does not allow newsletter use, which the channel email newsletter needs "
                 "(CBR-6): The trade account relationship only: messages about the account. No consent to marketing is "
                 "recorded."),
    ("CRQ-8903", "CRQ-8903 holds no budget; no brief is written until the requester, Lysander Moult (EMP-3471), gives it "
                 "(CBR-2)."),
    ("CRQ-8904", "PRD-1709 is not promoted; no brief is written for it (CBR-4)."),
    ("CRQ-8905", "The request asks for a target (200 leads in the first month); a brief holds no target and no promised "
                 "result (CBR-3)."),
])
def test_each_planted_request_has_its_one_caution(client, rid, caution):
    assert get(client, f"/campaign-requests/{rid}")["cautions"] == [caution]


def test_the_planted_requests_in_detail(client):
    no_budget = get(client, "/campaign-requests/CRQ-8903")
    assert no_budget["budget"] is None and no_budget["sentence"] == (
        "CRQ-8903, commissioning visit (PRD-1708), webinar, no budget: no brief is written. 1 caution.")
    assert no_budget["not_briefed_because"] == no_budget["cautions"]
    consent = get(client, "/campaign-requests/CRQ-8902")
    assert consent["segment"]["uses_allowed"] == [] and consent["can_be_briefed"] is True
    assert consent["messaging"]["claims_not_usable"] == [{"claim_id": "MCL-7206", "standing": "expired"}]
    target = get(client, "/campaign-requests/CRQ-8905")
    assert target["messaging"]["claims_not_usable"] == [{"claim_id": "MCL-7208",
                                                         "standing": "its figure differs from its source"}]
    assert [p["campaign_id"] for p in target["past_campaigns"]["same_product"]] == ["CMP-7901"]
    assert [p["campaign_id"] for p in target["past_campaigns"]["same_channel_other_products"]] == ["CMP-7910"]


def brief(**over):
    body = {"title": "Pipe support channel in the trade press",
            "key_messages": ["Carries 250 kg per metre with supports 1 m apart.", "Cut to length on site."],
            "claim_ids": ["MCL-7211", "MCL-7212"],
            "what_will_be_counted": "The spend and the leads, a lead being a company that enquired.",
            "past_campaign_ids": ["CMP-7903"], "text": "The whole brief.", "drafted_by": "EMP-3471"}
    body.update(over)
    return body


def test_a_brief_is_saved_as_a_draft_with_the_request_and_the_check_beside_it(client, store):
    requests = {k: dict(v) for k, v in store.data["mk_campaign_requests"].items()}
    campaigns = sorted(store.data["mk_campaigns"])
    r = post(client, "/campaign-requests/CRQ-8901/briefs", brief())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "CRQ-8901" and v["version"] == 1
    assert v["from_the_request"] == {"objective": requests["CRQ-8901"]["objective"], "product_id": "PRD-1705",
                                     "segment_id": "SEG-8108", "channel": "trade press advertisement", "budget": 9000.0,
                                     "starts_on": "2027-02-01", "ends_on": "2027-03-31"}
    assert r["check"]["points"] == [] and r["check"]["nothing_to_correct"] is True and r["cautions"] == []
    assert [p["campaign_id"] for p in r["check"]["past_campaigns"]] == ["CMP-7903"]
    assert r["message"] == ("Version 1 of the brief for CRQ-8901 is saved as a draft. No campaign is made and no budget is "
                            "set. " + NOTHING)
    assert post(client, "/campaign-requests/CRQ-8901/briefs", brief(claim_ids="MCL-7211, MCL-7212"))["draft"]["version"] == 2
    one = get(client, "/campaign-requests/CRQ-8901")
    assert [b["version"] for b in one["briefs"]] == [1, 2] and one["briefs"][1]["claim_ids"] == ["MCL-7211", "MCL-7212"]
    assert get(client, "/campaign-requests?product_id=PRD-1705")["items"][0]["briefs_on_file"] == 2
    assert store.data["mk_campaign_requests"] == requests and sorted(store.data["mk_campaigns"]) == campaigns
    assert list(changed(client)["record_sets"]) == ["mk_campaign_briefs"]


def test_the_check_of_a_brief_names_each_point(client):
    r = post(client, "/campaign-requests/CRQ-8905/briefs", brief(
        key_messages=["Holds 120 kg per fixing.", "Zinc plated.", "Rated to 16 bar.", "A fourth."],
        claim_ids=["MCL-7208", "MCL-7209", "MCL-7201", "MCL-7299"], past_campaign_ids=["CMP-7901", "CMP-7999"],
        text="We aim for 200 leads in the first month."))
    assert r["check"]["points"] == [
        "MCL-7208 is not usable today: its figure differs from its source (CBR-6).",
        "MCL-7201 is a claim for another product, not PRD-1704.",
        "MCL-7299 is not in the claims register.",
        "CMP-7999 is not a campaign the marketing system holds (CBR-5).",
        "The brief carries the target asked for (200 leads in the first month); a brief holds no target and no promised "
        "result (CBR-3).",
        "4 key messages are given; the template asks for one to three."]
    assert r["message"].startswith("Version 1 of the brief for CRQ-8905 is saved as a draft, with 6 points to correct and "
                                   "1 caution on the request.")
    none = post(client, "/campaign-requests/CRQ-8906/briefs", brief(claim_ids=[], past_campaign_ids=[]))
    assert none["check"]["points"] == ["No claim is named; a key message rests on a claim of the register (CBR-6)."]
    consent = post(client, "/campaign-requests/CRQ-8902/briefs", brief(claim_ids=["MCL-7205"], past_campaign_ids=[]))
    assert consent["check"]["points"] == [] and len(consent["cautions"]) == 1 and "CBR-6" in consent["cautions"][0]
    assert consent["draft"]["cautions_when_saved"] == consent["cautions"]


def test_a_brief_is_refused_and_nothing_is_saved(client):
    r = post(client, "/campaign-requests/CRQ-8903/briefs", brief(), 409)
    assert r["detail"] == ("CRQ-8903 holds no budget; no brief is written until the requester, Lysander Moult (EMP-3471), "
                           "gives it (CBR-2). Nothing was saved.")
    r = post(client, "/campaign-requests/CRQ-8904/briefs", brief(), 409)
    assert r["detail"] == "PRD-1709 is not promoted; no brief is written for it (CBR-4). Nothing was saved."
    post(client, "/campaign-requests/CRQ-8901/briefs", brief(key_messages=[]), 422)
    post(client, "/campaign-requests/CRQ-8901/briefs", brief(budget=12000), 422)
    assert "CRQ-8999" in post(client, "/campaign-requests/CRQ-8999/briefs", brief(), 404)["detail"]
    assert "CRQ-8999" in get(client, "/campaign-requests/CRQ-8999", 404)["detail"]
    assert get(client, "/campaign-requests/CRQ-8903")["briefs"] == [] and changed(client)["changed"] is False


# ------------------------------------------------------------------ launches
# id: (tier, launch date, days to launch, pack due, days to pack due, facts usable, facts held, cautions)
LAUNCHES = {"LCH-9001": (1, "2027-02-02", 64, "2026-12-22", 22, 4, 5, 1),
            "LCH-9002": (2, "2027-01-12", 43, "2026-12-15", 15, 3, 3, 0),
            "LCH-9003": (2, "2027-01-19", 50, "2026-12-22", 22, 1, 3, 2),
            "LCH-9004": (3, "2026-12-10", 10, "2026-11-26", -4, 2, 2, 2),
            "LCH-9005": (3, "2027-02-23", 85, "2027-02-09", 71, 0, 0, 1)}


def test_five_launches_are_held_each_with_its_dates_and_facts(client):
    listed = get(client, "/launches")
    assert [x["id"] for x in listed["items"]] == list(LAUNCHES)
    for x in listed["items"]:
        assert (x["tier"], x["launch_on"], x["days_to_launch"], x["pack_due_on"], x["days_to_pack_due"], x["facts_usable"],
                x["facts_held"], len(x["cautions"])) == LAUNCHES[x["id"]], x["id"]
        assert x["pack_late"] is (x["id"] == "LCH-9004") and x["can_be_packed"] is (x["id"] != "LCH-9005")
        assert x["status"] == "planned" and x["packs_on_file"] == 0
    assert [x["id"] for x in get(client, "/launches?tier=2")["items"]] == ["LCH-9002", "LCH-9003"]
    assert [x["id"] for x in get(client, "/launches?product_id=PRD-1702")["items"]] == ["LCH-9001"]
    assert "holds no launch" in get(client, "/launches?product_id=PRD-1709")["sentence"]


def test_a_launch_ready_for_its_pack_fires_no_caution(client):
    x = get(client, "/launches/LCH-9002")
    assert x["cautions"] == [] and x["facts_usable"] == ["PFT-9106", "PFT-9107", "PFT-9108"] and x["facts_not_usable"] == []
    assert x["sentence"] == ("LCH-9002, Planned maintenance for a single site: tier 2, launch on 12 Jan 2027, 43 days "
                             "ahead; pack due 15 Dec 2026; 3 of 3 facts usable. No caution.")
    facts = {f["id"]: f for f in x["facts"]}
    assert facts["PFT-9106"]["source"] == {"kind": "service standard", "title": "Tarnwell Services service standard",
                                           "issued_by": "Tarnwell Services (ENT-3)", "issued_on": "2026-04-01",
                                           "source_id": "SRC-7262", "through_claim": "MCL-7217"}
    assert facts["PFT-9106"]["figures"] == [{"as_written": "14 days", "value": 14.0, "unit": "days"}]
    assert facts["PFT-9108"]["source"]["title"] == "Planned maintenance for a single site"
    assert facts["PFT-9108"]["approved_by_named"] == "Severin Hallam (EMP-3054)" and facts["PFT-9108"]["why"] == \
        "Approved, with its source."
    assert x["segments_a_pack_may_address"] == ["SEG-8105", "SEG-8110"] and x["owner_named"] == "Clemency Harbridge (EMP-3470)"
    assert x["products"] == ["planned maintenance, one site a year (PRD-1707)"] and x["messaging"][0]["messaging_id"] == "PMS-1707"


@pytest.mark.parametrize("lid,cautions", [
    ("LCH-9001", ["PFT-9104 names no source (LNC-2)."]),
    ("LCH-9003", ["PFT-9109 rests on MCL-7208, which is not usable today: its figure differs from its source (LNC-3).",
                  "PFT-9110 is waiting for approval; no approver is recorded (LNC-2)."]),
    ("LCH-9004", ["The pack for LCH-9004 was due on 26 Nov 2026, 14 days before the launch on 10 Dec 2026 (tier 3); that "
                  "is 4 days before the company date. It is late (LNC-5).",
                  "SEG-8107's consent basis allows no marketing use; a pack does not address it (LNC-6)."]),
    ("LCH-9005", ["LCH-9005 holds no fact; there is nothing to write a pack from (LNC-1)."]),
])
def test_each_planted_launch_has_its_cautions(client, lid, cautions):
    assert get(client, f"/launches/{lid}")["cautions"] == cautions


def test_the_planted_facts_in_detail(client):
    x = get(client, "/launches/LCH-9001")
    facts = {f["id"]: f for f in x["facts"]}
    assert list(facts) == [f"PFT-{n}" for n in range(9101, 9106)]
    assert x["facts_not_usable"] == [{"fact_id": "PFT-9104", "standing": "no source"}]
    assert facts["PFT-9104"]["source"] is None and facts["PFT-9104"]["status"] == "approved"
    assert facts["PFT-9104"]["usable"] is False and facts["PFT-9104"]["rule"] == "LNC-2"
    assert facts["PFT-9104"]["figures"] == [{"as_written": "25%", "value": 25.0, "unit": "%"}]
    assert facts["PFT-9105"]["source"]["source_id"] == "SRC-7254" and facts["PFT-9105"]["claim_standing"] == "approved"
    assert x["new_to_the_price_book"] is True and x["tier_means"] == "a new product or range"
    bracket = get(client, "/launches/LCH-9003")
    assert bracket["facts_usable"] == ["PFT-9111"]
    assert bracket["facts_not_usable"] == [{"fact_id": "PFT-9109", "standing": "its claim is not usable today"},
                                           {"fact_id": "PFT-9110", "standing": "waiting for approval"}]
    late = get(client, "/launches/LCH-9004")
    assert late["segments_a_pack_may_address"] == ["SEG-8104"] and late["pack_due_days_before_launch"] == 14


def pack(**over):
    body = {"title": "Planned maintenance for a single site",
            "positioning": "For owners of one site who want visits planned in advance.",
            "messages": [{"text": "Visits are booked at least 14 days ahead.", "fact_ids": ["PFT-9106"]},
                         {"text": "Crews work to a written method statement.", "fact_ids": "PFT-9107"}],
            "segment_ids": ["SEG-8105"], "text": "The whole pack.", "drafted_by": "EMP-3471"}
    body.update(over)
    return body


def test_a_pack_is_saved_as_a_draft_with_the_check_beside_it(client, store):
    launches = {k: dict(v) for k, v in store.data["mk_launches"].items()}
    facts = {k: dict(v) for k, v in store.data["mk_product_facts"].items()}
    r = post(client, "/launches/LCH-9002/messaging-packs", pack())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "LCH-9002" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True, "facts_named_and_usable": ["PFT-9106", "PFT-9107"]}
    assert v["messages"][1] == {"text": "Crews work to a written method statement.", "fact_ids": ["PFT-9107"]}
    assert v["facts_when_saved"] == {"usable": ["PFT-9106", "PFT-9107", "PFT-9108"], "not_usable": []}
    assert r["message"] == ("Version 1 of the messaging pack for LCH-9002 is saved as a draft. Nothing is announced and no "
                            "launch record is changed. " + NOTHING)
    assert post(client, "/launches/LCH-9002/messaging-packs", pack())["draft"]["version"] == 2
    one = get(client, "/launches/LCH-9002")
    assert [p["version"] for p in one["packs"]] == [1, 2] and one["status"] == "planned"
    assert store.data["mk_launches"] == launches and store.data["mk_product_facts"] == facts
    assert list(changed(client)["record_sets"]) == ["mk_messaging_packs"]


def test_the_check_of_a_pack_names_each_point(client):
    r = post(client, "/launches/LCH-9001/messaging-packs", pack(
        positioning="For installers piping plant rooms and risers in 28 mm.",
        messages=[{"text": "Rated to 16 bar working pressure.", "fact_ids": ["PFT-9101"]},
                  {"text": "Cuts the time to pipe a riser by 25%.", "fact_ids": ["PFT-9104"]},
                  {"text": "A joint in under 10 seconds.", "fact_ids": ["PFT-9102"]},
                  {"text": "Booked 14 days ahead.", "fact_ids": ["PFT-9106"]},
                  {"text": "Made in Meridia."}],
        segment_ids=["SEG-8102", "SEG-8107"]))
    assert r["check"]["points"] == [
        "Message 2 rests on PFT-9104, which is not usable: no source (LNC-2).",
        "Message 4 names PFT-9106, which is not a fact of LCH-9001 (LNC-1).",
        "Message 5 names no fact (LNC-1).",
        "25% is the figure of no usable fact the pack names (LNC-4).",
        "10 seconds is the figure of no usable fact the pack names (LNC-4).",
        "14 days is the figure of no usable fact the pack names (LNC-4).",
        "SEG-8107 is not a segment of LCH-9001."]
    assert r["check"]["facts_named_and_usable"] == ["PFT-9101", "PFT-9102"]
    assert r["message"].startswith("Version 1 of the messaging pack for LCH-9001 is saved as a draft, with 7 points to "
                                   "correct and 1 caution on the launch.")
    claim = post(client, "/launches/LCH-9003/messaging-packs", pack(
        messages=[{"text": "Holds 120 kg per fixing.", "fact_ids": ["PFT-9109"]}], segment_ids=[]))
    assert claim["check"]["points"] == [
        "Message 1 rests on PFT-9109, which is not usable: its claim is not usable today (LNC-3).",
        "120 kg is the figure of no usable fact the pack names (LNC-4)."]
    consent = post(client, "/launches/LCH-9004/messaging-packs", pack(
        messages=[{"text": "Shuts off fully in a quarter turn.", "fact_ids": ["PFT-9112"]}], segment_ids="SEG-8104, SEG-8107"))
    assert consent["check"]["points"] == ["SEG-8107's consent basis allows no marketing use; a pack does not address it "
                                          "(LNC-6)."]
    assert len(consent["draft"]["cautions_when_saved"]) == 2


def test_a_pack_is_refused_and_nothing_is_saved(client):
    r = post(client, "/launches/LCH-9005/messaging-packs", pack(), 409)
    assert r["detail"] == ("LCH-9005 holds no usable fact; there is nothing to write a pack from (LNC-1). Nothing was "
                           "saved.")
    post(client, "/launches/LCH-9002/messaging-packs", pack(messages=[]), 422)
    post(client, "/launches/LCH-9002/messaging-packs", pack(publish=True), 422)
    post(client, "/launches/LCH-9002/messaging-packs", {"messages": [{"text": "x"}]}, 422)
    assert "LCH-9099" in post(client, "/launches/LCH-9099/messaging-packs", pack(), 404)["detail"]
    assert "LCH-9099" in get(client, "/launches/LCH-9099", 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_the_rules_of_the_part_are_in_the_rules_read(client):
    for prefix, n in (("PLC", 6), ("CBR", 6), ("LNC", 6)):
        assert [r["id"] for r in get(client, f"/rules?prefix={prefix}")["items"]] == [f"{prefix}-{k}" for k in range(1, n + 1)]
    plc = {r["id"]: r for r in get(client, "/rules?prefix=PLC")["items"]}
    assert plc["PLC-2"]["sentence"] == "Loads are for the fixings and wall types named on the product sheet."
    assert plc["PLC-3"]["market"] == "Ostrenia" and "potable" in plc["PLC-4"]["words"]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[40:60] == ["AUD-7"] + [f"PLC-{k}" for k in range(1, 7)] + \
        [f"CBR-{k}" for k in range(1, 7)] + [f"LNC-{k}" for k in range(1, 7)] + ["ASV-1"]


def test_the_reads_change_nothing(client):
    for path in ("/draft-assets", "/draft-assets/DAS-8802", "/campaign-requests", "/campaign-requests/CRQ-8905",
                 "/launches", "/launches/LCH-9003"):
        get(client, path)
    assert changed(client)["changed"] is False


def test_no_person_outside_the_company_and_no_contact_is_held(store):
    for name in ("mk_draft_assets", "mk_campaign_requests", "mk_launches", "mk_product_facts"):
        for rec in store.data[name].values():
            assert not any(k in ("contact", "email", "phone", "person") for k in rec), (name, rec["id"])
    assert all(set(r) == {"id", "objective", "product_id", "segment_id", "channel", "budget", "currency", "starts_on",
                          "ends_on", "requested_by", "asked_on", "wanted_by", "target_asked_for", "template_id"}
               for r in store.data["mk_campaign_requests"].values())


def test_the_operations_of_the_part_and_their_effects(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    reads = ("list_draft_assets", "get_draft_asset", "list_campaign_requests", "get_campaign_request", "list_launches",
             "get_launch")
    saves = ("save_asset_check", "save_campaign_brief", "save_messaging_pack")
    assert {n: ops[n]["x-effect"] for n in reads + saves} == {**{n: "read" for n in reads}, **{n: "draft" for n in saves}}
    for n in reads + saves:
        assert len(ops[n]["description"]) > 300, n


def test_can_be_briefed_is_yes_or_no(client):
    assert get(client, "/campaign-requests?can_be_briefed=maybe", 422)["detail"] == \
        "can_be_briefed is yes or no, not maybe. Nothing was read."
    assert get(client, "/campaign-requests?can_be_briefed=")["count"] == 6
    assert get(client, "/campaign-requests?can_be_briefed=Yes")["count"] == 4

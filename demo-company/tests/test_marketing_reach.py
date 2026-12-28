"""Marketing, part 11: the markets with their glossaries and claim rules, the localisation requests and the localised
drafts; the events of the event calendar with their abstracts, attendance counts and the event pack drafts. Every right
answer of SCENARIOS.md: each planted case, each case that must not fire and each refusal."""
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


# ------------------------------------------------------------------ localisation
# id: (source asset, market, claims to remove, local wordings, glossary terms to use, barred terms in the source,
#      figures for the market, cautions, can be localised)
REQUESTS = {"LOC-5801": ("SAS-9703", "Ostrenia", ["MCL-7210"], [], ["piping"], [], [], 1, True),
            "LOC-5802": ("SAS-9702", "Ostrenia", ["MCL-7206"], [], ["shut-off valve"], ["drain-down"], ["2,000 kPa"], 3,
                         True),
            "LOC-5803": ("SAS-9701", "Ostrenia", [], [], ["pipe run"], [], [], 0, True),
            "LOC-5804": ("SAS-9701", "Calvaro", [], ["MCL-7211"],
                         ["perfil de soporte para tuberías", "ficha de producto", "sierra para metales"], [], [], 1, True),
            "LOC-5805": ("SAS-9705", "Ostrenia", [], [], [], [], [], 1, False)}


def test_the_markets_with_their_language_units_and_dates(client):
    r = get(client, "/markets")
    assert [(m["id"], m["name"], m["language"], m["units"]["pressure"], m["units"]["one_bar_is"], m["date_example"],
             m["source_market"]) for m in r["items"]] == [
        ("MKT-1", "Meridia", "English as written in Meridia", "bar", 1, "30 Nov 2026", True),
        ("MKT-2", "Ostrenia", "English as written in Ostrenia", "kPa", 100, "Nov 30, 2026", False),
        ("MKT-3", "Calvaro", "Spanish as written in Calvaro", "bar", 1, "30 de noviembre de 2026", False)]
    assert r["items"][1]["sentence"] == ("MKT-2, Ostrenia: English as written in Ostrenia; pressure in kPa, load in kg; a "
                                         "date as Nov 30, 2026; 3 glossary terms, 2 barred terms and 2 claim rules.")
    assert r["items"][0]["sentence"].endswith("0 claim rules. The market every source asset is written for.")
    assert [(m["claims_not_allowed"], m["claims_with_a_local_wording"]) for m in r["items"]] == [
        ([], []), (["MCL-7210", "MCL-7216"], []), ([], ["MCL-7211"])]


def test_a_market_with_its_glossary_barred_terms_and_claim_rules(client):
    m = get(client, "/markets/ostrenia")
    assert m["id"] == "MKT-2" and m["glossary"] == [
        {"term": "shut-off valve", "in_place_of": "isolation valve"}, {"term": "piping", "in_place_of": "pipework"},
        {"term": "pipe run", "in_place_of": "pipe route"}]
    assert m["barred_terms"] == [
        {"term": "drain-down", "why": "Not a term Ostrenia uses.", "write_instead": "Say that the system is drained."},
        {"term": "first fix", "why": "A building term of Meridia that Ostrenia does not use.", "write_instead": None}]
    assert [(x["id"], x["claim_id"], x["rule"]) for x in m["claim_rules"]] == [
        ("MKC-5701", "MCL-7210", "not allowed"), ("MKC-5702", "MCL-7216", "not allowed")]
    assert m["requests"] == ["LOC-5801", "LOC-5802", "LOC-5803", "LOC-5805"]
    c = get(client, "/markets/MKT-3")
    assert [g["term"] for g in c["glossary"]] == ["perfil de soporte para tuberías", "soporte mural reforzado",
                                                  "válvula de corte", "ficha de producto", "sierra para metales"]
    assert [b["term"] for b in c["barred_terms"]] == ["canal", "barato"] and c["decimal_mark"] == ","
    assert c["claim_rules"] == [{"id": "MKC-5703", "market_id": "MKT-3", "claim_id": "MCL-7211", "rule": "local wording",
                                 "local_wording": "250 kg por metro con apoyos cada 1 m",
                                 "why": "The wording the distributor in Calvaro agreed for the load."}]
    assert get(client, "/markets/Atlantis", 404)["detail"] == (
        "No market named Atlantis. The marketing system holds Meridia (MKT-1), Ostrenia (MKT-2), Calvaro (MKT-3). Nothing "
        "else was looked up and nothing was saved.")


def test_the_localisation_requests(client):
    r = get(client, "/localisation-requests")
    assert r["count"] == 5
    for x in r["items"]:
        assert (x["source_asset_id"], x["market"], x["claims_to_remove"], x["claims_with_a_local_wording"],
                x["glossary_terms_to_use"], x["barred_terms_in_the_source"], x["figures_for_the_market"], x["cautions"],
                x["can_be_localised"]) == REQUESTS[x["id"]], x["id"]
    assert [x["id"] for x in get(client, "/localisation-requests?market=calvaro")["items"]] == ["LOC-5804"]
    assert [x["id"] for x in get(client, "/localisation-requests?source_asset_id=sas-9701")["items"]] == [
        "LOC-5803", "LOC-5804"]
    assert [x["id"] for x in get(client, "/localisation-requests?can_be_localised=false")["items"]] == ["LOC-5805"]


def test_a_claim_that_is_not_allowed_in_the_market(client):
    r = get(client, "/localisation-requests/loc-5801")
    assert r["sentence"] == ("LOC-5801, SAS-9703 for Ostrenia: a draft can be localised. 1 claim to remove, 1 glossary "
                             "term to use, 0 barred terms in the source. 1 caution.")
    assert r["claims_to_remove"] == [{"claim_id": "MCL-7210", "because": "not allowed in Ostrenia (MKC-5701)"}]
    assert r["claims_carried"] == ["MCL-7209"]
    assert r["cautions"] == ["MCL-7210 is not allowed in Ostrenia (MKC-5701): The salt spray test on file is not run to "
                             "the method Ostrenia's building code names. It is removed and noted (LCL-2)."]
    assert r["changes_of_substance"] == ["MCL-7210 removed: not allowed in Ostrenia (MKC-5701)"]
    assert r["glossary_terms_to_use"] == [{"term": "piping", "in_place_of": "pipework"}]
    assert [(c["claim_id"], c["in_the_market"]) for c in r["claims"]] == [("MCL-7209", "carried"), ("MCL-7210", "removed")]
    assert r["market"]["date_example"] == "Nov 30, 2026" and r["source_asset"]["status"] == "approved"


def test_a_barred_term_in_the_source_with_a_pressure_and_an_expired_claim(client):
    r = get(client, "/localisation-requests/LOC-5802")
    assert r["sentence"] == ("LOC-5802, SAS-9702 for Ostrenia: a draft can be localised. 1 claim to remove, 1 glossary "
                             "term to use, 1 barred term in the source. 3 cautions.")
    assert [b["term"] for b in r["barred_terms_in_the_source"]] == ["drain-down"]
    assert r["figures_for_the_market"] == [{"claim_id": "MCL-7207", "as_in_the_source": "20 bar",
                                            "in_the_market": "2,000 kPa"}]
    assert r["cautions"] == [
        "MCL-7206 is not usable today: expired. It is removed and noted (LCL-2).",
        "The source holds \"drain-down\", a term Ostrenia bars (LCL-1): Not a term Ostrenia uses. Say that the system is "
        "drained.",
        "20 bar of MCL-7207 is written in Ostrenia as 2,000 kPa (LCL-3)."]
    assert r["changes_of_substance"] == ["MCL-7206 removed: not usable today: expired",
                                         "20 bar of MCL-7207 given as 2,000 kPa"]
    assert r["claims_carried"] == ["MCL-7205", "MCL-7207"]


def test_a_clean_request_a_local_wording_and_a_source_that_is_not_approved(client):
    clean = get(client, "/localisation-requests/LOC-5803")
    assert clean["sentence"] == ("LOC-5803, SAS-9701 for Ostrenia: a draft can be localised. 0 claims to remove, 1 "
                                 "glossary term to use, 0 barred terms in the source. No caution.")
    assert clean["cautions"] == [] and clean["changes_of_substance"] == [] and clean["figures_for_the_market"] == []
    assert clean["glossary_terms_to_use"] == [{"term": "pipe run", "in_place_of": "pipe route"}]
    worded = get(client, "/localisation-requests/LOC-5804")
    assert worded["claims_with_a_local_wording"] == [{"claim_id": "MCL-7211", "rule_id": "MKC-5703",
                                                      "local_wording": "250 kg por metro con apoyos cada 1 m"}]
    assert worded["cautions"] == ["MCL-7211 is given in Calvaro in this wording, word for word (MKC-5703): \"250 kg por "
                                  "metro con apoyos cada 1 m\" (LCL-2)."]
    assert worded["market"]["date_example"] == "30 de noviembre de 2026"
    held = get(client, "/localisation-requests/LOC-5805")
    assert held["can_be_localised"] is False and held["sentence"].startswith(
        "LOC-5805, SAS-9705 for Ostrenia: no draft is localised.")
    assert held["cautions"] == ["SAS-9705 is awaiting approval; only an approved source asset is localised (LCL-6)."]
    assert "LOC-5899" in get(client, "/localisation-requests/LOC-5899", 404)["detail"]


def local(text, removed=(), note=""):
    return {"text": text, "claims_removed": list(removed), "compliance_note": note, "drafted_by": "EMP-3471"}


CLEAN_TEXT = ("Pipe support channel carries 250 kg per metre with supports 1 m apart, and it is cut to length on site "
              "with a standard hacksaw. On a long pipe run that means one run of channel, cut where the run turns, in "
              "place of a row of single brackets. Loads are for the fixings and wall types named on the product sheet.")


def test_a_localised_draft_is_saved_and_nothing_is_published(client, store):
    before = {name: json.loads(json.dumps(store.data[name])) for name in (
        "mk_markets", "mk_market_claim_rules", "mk_localisation_requests", "mk_source_assets", "mk_claims")}
    r = post(client, "/localisation-requests/LOC-5803/drafts", local(CLEAN_TEXT))
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "LOC-5803" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True, "claims_removed": [],
                          "against_the_market": {"agrees": True, "to_remove_found_and_not_listed": [],
                                                 "listed_removed_and_not_to_remove": []}}
    assert (v["source_asset_id"], v["market_id"], v["drafted_by"]) == ("SAS-9701", "MKT-2", "EMP-3471")
    assert r["message"] == ("Version 1 of the localised draft for LOC-5803 (SAS-9701 for Ostrenia) is saved as a draft. "
                            "Nothing is published and the source asset is not changed (LCL-6). " + NOTHING)
    assert post(client, "/localisation-requests/loc-5803/drafts", local(CLEAN_TEXT))["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/localisation-requests/LOC-5803")["drafts"]] == [1, 2]
    for name, held in before.items():
        assert store.data[name] == held, name
    assert list(changed(client)["record_sets"]) == ["mk_localised_drafts"]


def test_localised_drafts_that_remove_the_claim_and_note_it(client):
    barred = post(client, "/localisation-requests/LOC-5801/drafts", local(
        "Filled piping is heavy, and a light bracket can sag once the system is full. The heavy wall bracket is zinc "
        "plated for indoor and sheltered outdoor use. On a masonry wall, use the fixings the product sheet names.",
        ["MCL-7210"], "MCL-7210 removed: it is not allowed in Ostrenia (MKC-5701)."))
    assert barred["check"]["points"] == [] and barred["check"]["against_the_market"]["agrees"] is True
    assert barred["draft"]["market_when_saved"]["claims_to_remove"] == [
        {"claim_id": "MCL-7210", "because": "not allowed in Ostrenia (MKC-5701)"}]
    valve = post(client, "/localisation-requests/LOC-5802/drafts", local(
        "The shut-off valve 22 mm shuts off fully in a quarter turn, so a small repair does not mean draining the "
        "system. It is rated to 2,000 kPa.", ["MCL-7206"],
        "MCL-7206 removed: it has expired. The pressure of MCL-7207 is given in kPa: 2,000 kPa."))
    assert valve["check"]["points"] == []
    spanish = post(client, "/localisation-requests/LOC-5804/drafts", local(
        "El perfil de soporte para tuberías soporta 250 kg por metro con apoyos cada 1 m y se corta a medida en obra con "
        "una sierra para metales. Las cargas son para las fijaciones y los tipos de pared indicados en la ficha de "
        "producto.", [], "MCL-7211 se da con la redacción local acordada."))
    assert spanish["check"]["points"] == []


def test_a_localised_draft_that_breaks_the_rules_is_saved_with_its_points(client):
    r = post(client, "/localisation-requests/LOC-5802/drafts", local(
        "The isolation valve 22 mm shuts off fully in a quarter turn, so a small repair does not become a system "
        "drain-down. It is rated to 20 bar and has an expected service life of 25 years. Tested to 1,000 pressure "
        "cycles. On sale from 4 Jan 2027."))
    assert r["check"]["points"] == [
        "The source holds \"isolation valve\"; Ostrenia writes \"shut-off valve\", which is not in the draft (LCL-1).",
        "\"isolation valve\" is the source's term; Ostrenia writes \"shut-off valve\" (LCL-1).",
        "\"drain-down\" is a term Ostrenia bars (LCL-1): Not a term Ostrenia uses.",
        "MCL-7206 (not usable today: expired) is still in the draft: service life of 25 years (LCL-2).",
        "MCL-7206 is to be removed and is not in the list of claims removed (LCL-2).",
        "20 bar is written in bar; Ostrenia writes pressure in kPa: 2,000 kPa (LCL-3).",
        "\"4 Jan 2027\" is not in the date format of Ostrenia: the month in three letters, the day, a comma and the year, "
        "for example Nov 30, 2026 (LCL-3).",
        "MCL-7203 is stated (1,000 pressure cycles) and is not a claim of SAS-9702 (LCL-4).",
        "The draft holds no compliance note; 2 changes of substance are to be listed (LCL-5)."]
    assert r["check"]["against_the_market"] == {"agrees": False, "to_remove_found_and_not_listed": ["MCL-7206"],
                                                "listed_removed_and_not_to_remove": []}
    assert r["message"].startswith("Version 1 of the localised draft for LOC-5802 (SAS-9702 for Ostrenia) is saved as a "
                                   "draft, with 9 points to correct.")
    wrong = post(client, "/localisation-requests/LOC-5802/drafts", local(
        "The shut-off valve is rated to 2,000 kPa and 1,600 kPa.", ["MCL-7205"], "Pressure given in kPa."))
    assert wrong["check"]["points"] == [
        "MCL-7206 is to be removed and is not in the list of claims removed (LCL-2).",
        "1,600 kPa is the figure of no claim of SAS-9702 (LCL-4).",
        "The compliance note does not name MCL-7206 (LCL-5)."]
    assert wrong["check"]["against_the_market"]["listed_removed_and_not_to_remove"] == ["MCL-7205"]
    kept = post(client, "/localisation-requests/LOC-5801/drafts", local(
        "Filled piping is heavy. Brackets showed no red rust after 500 hours of salt spray.", ["MCL-7210"],
        "Nothing of substance changed."))
    assert kept["check"]["points"] == [
        "MCL-7210 (not allowed in Ostrenia (MKC-5701)) is still in the draft: 500 hours of salt spray (LCL-2).",
        "The compliance note does not name MCL-7210 (LCL-5)."]
    spanish = post(client, "/localisation-requests/LOC-5804/drafts", local("El canal soporta 250 kg por metro y es "
                                                                           "barato."))
    assert spanish["check"]["points"] == [
        "The source holds \"pipe support channel\"; Calvaro writes \"perfil de soporte para tuberías\", which is not in "
        "the draft (LCL-1).",
        "The source holds \"product sheet\"; Calvaro writes \"ficha de producto\", which is not in the draft (LCL-1).",
        "The source holds \"hacksaw\"; Calvaro writes \"sierra para metales\", which is not in the draft (LCL-1).",
        "\"canal\" is a term Calvaro bars (LCL-1): It reads as a waterway in Calvaro; the product is a perfil.",
        "\"barato\" is a term Calvaro bars (LCL-1): The company does not sell on price.",
        "MCL-7211 is given in Calvaro as \"250 kg por metro con apoyos cada 1 m\", word for word (MKC-5703); the draft "
        "does not hold it (LCL-2).",
        "The draft holds no compliance note; 1 change of substance is to be listed (LCL-5)."]


def test_a_localised_draft_is_refused_and_nothing_is_saved(client):
    assert post(client, "/localisation-requests/LOC-5805/drafts", local("x"), 409)["detail"] == (
        "SAS-9705 is awaiting approval; only an approved source asset is localised (LCL-6). Nothing was saved.")
    assert post(client, "/localisation-requests/LOC-5801/drafts", local("x", ["MCL-7201"]), 422)["detail"] == (
        "Not a claim of SAS-9703: MCL-7201. Its claims are MCL-7209, MCL-7210. Nothing was saved.")
    post(client, "/localisation-requests/LOC-5803/drafts", {**local(CLEAN_TEXT), "publish": True}, 422)
    post(client, "/localisation-requests/LOC-5803/drafts", {**local(CLEAN_TEXT), "publish_on": "2026-12-14"}, 422)
    post(client, "/localisation-requests/LOC-5803/drafts", {"compliance_note": "No text"}, 422)
    assert "LOC-5899" in post(client, "/localisation-requests/LOC-5899/drafts", local("x"), 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ events
def test_the_events_of_the_event_calendar(client):
    r = get(client, "/events")
    assert [(e["id"], e["format"], e["product_id"], e["on"], e["length_minutes"], e["status"],
             e["attendance_counts_held"], e["abstract_id"], e["abstract_holds_an_unsourced_claim"], e["cautions"])
            for e in r["items"]] == [
        ("EVN-5601", "webinar", "PRD-1707", "2026-11-12", 45, "held", True, "ABS-5501", False, 0),
        ("EVN-5602", "webinar", "PRD-1708", "2027-01-20", 60, "to come", False, "ABS-5502", True, 1),
        ("EVN-5603", "trade counter demonstration", "PRD-1705", "2027-02-09", 30, "to come", False, "ABS-5503", False, 0)]
    assert [e["id"] for e in get(client, "/events?status=to come")["items"]] == ["EVN-5602", "EVN-5603"]
    assert [e["id"] for e in get(client, "/events?status=Held")["items"]] == ["EVN-5601"]
    assert [e["id"] for e in get(client, "/events?product_id=prd-1708")["items"]] == ["EVN-5602"]


def test_an_event_whose_abstract_carries_an_unsourced_claim(client):
    e = get(client, "/events/evn-5602")
    assert e["sentence"] == ("EVN-5602, Commissioning records at handover: webinar, to be held on 20 Jan 2027, 60 minutes. "
                             "No attendance count is held. 1 caution.")
    assert e["cautions"] == ["ABS-5502 states 60%, which no usable claim of the register holds; it is not carried into the "
                             "promotional copy (EPK-3)."]
    a = e["abstract"]
    assert (a["id"], a["claims_usable"], a["figures_no_claim_holds"], a["holds_an_unsourced_claim"]) == (
        "ABS-5502", ["MCL-7219"], ["60%"], True)
    assert e["speaker_topics"] == [
        {"role": "a commissioning engineer of Tarnwell Services", "topic": "What is tested on a commissioning visit"},
        {"role": "the service planning manager of Tarnwell Services",
         "topic": "How a visit is booked and what the site receives"}]
    assert [p["part"] for p in e["pack_parts"]] == ["outline", "speaker_brief", "run_of_show", "promotional_copy",
                                                    "follow_up_attended", "follow_up_did_not_attend"]
    assert e["days_from_the_company_date"] == 51 and e["merge_field_allowed"] == "{company_name}" and e["packs"] == []
    assert get(client, "/events/EVN-5602/attendance", 404)["detail"] == (
        "EVN-5602, Commissioning records at handover, is to be held on 20 Jan 2027; it holds no attendance count. Nothing "
        "else was looked up and nothing was saved.")


def test_a_past_event_with_its_attendance_counts(client):
    e = get(client, "/events/EVN-5601")
    assert e["sentence"] == ("EVN-5601, Planned maintenance across many sites: webinar, held on 12 Nov 2026, 45 minutes. "
                             "Attendance counts are held. No caution.")
    assert e["status"] == "held" and e["days_from_the_company_date"] == 18
    assert e["abstract"]["claims_usable"] == ["MCL-7215", "MCL-7217"]
    a = get(client, "/events/EVN-5601/attendance")
    assert [(x["segment"], x["registered"], x["attended"], x["did_not_attend"], x["attendance_percent"])
            for x in a["by_segment"]] == [("facilities teams", 180, 96, 84, 53.3), ("housing providers", 130, 75, 55, 57.7),
                                          ("contractors", 110, 52, 58, 47.3)]
    assert (a["registered"], a["attended"], a["did_not_attend"], a["attendance_percent"]) == (420, 223, 197, 53.1)
    assert a["sentence"] == ("EVN-5601, held on 12 Nov 2026: 420 places registered, 223 attended (53.1%) and 197 "
                             "registered and did not attend. The figures are counts by segment; no person and no company "
                             "is listed (EPK-6).")
    assert a["counted_as"] == "places"


def test_a_clean_event_to_come(client):
    e = get(client, "/events/EVN-5603")
    assert e["sentence"] == ("EVN-5603, Running long pipe routes on channel: trade counter demonstration, to be held on 9 "
                             "Feb 2027, 30 minutes. No attendance count is held. No caution.")
    assert e["cautions"] == [] and e["abstract"]["claims_usable"] == ["MCL-7211", "MCL-7212"]
    assert e["abstract"]["holds_an_unsourced_claim"] is False and e["owner_named"] == "Lysander Moult (EMP-3471)"
    assert "EVN-5603" in get(client, "/events/EVN-5603/attendance", 404)["detail"]
    assert "EVN-5699" in get(client, "/events/EVN-5699", 404)["detail"]
    assert "EVN-5699" in get(client, "/events/EVN-5699/attendance", 404)["detail"]


def pack(**over):
    body = {"outline": "What the channel carries, how supports are set out and how the channel is cut.",
            "speaker_brief": "The technical adviser shows the setting out of supports and one cut.",
            "run_of_show": [{"item": "Welcome", "minutes": 3}, {"item": "Setting out supports", "minutes": 12},
                            {"item": "Cutting channel to length", "minutes": 10}, {"item": "Questions", "minutes": 5}],
            "promotional_copy": "Pipe support channel carries 250 kg per metre with supports 1 m apart, and it is cut to "
                                "length on site. Come and see it cut at the trade counter.",
            "promotional_claim_ids": ["MCL-7211", "MCL-7212"],
            "follow_up_attended": "Thank you to {company_name} for coming to the demonstration. The guide to running "
                                  "long pipe routes on channel is on our website.",
            "follow_up_did_not_attend": "We are sorry {company_name} could not come to the demonstration. The guide to "
                                        "running long pipe routes on channel is on our website.",
            "drafted_by": "EMP-3471"}
    body.update(over)
    return body


def test_an_event_pack_is_saved_and_nothing_is_sent(client, store):
    before = {name: json.loads(json.dumps(store.data[name])) for name in ("mk_events", "mk_event_abstracts",
                                                                         "mk_event_attendance", "mk_claims")}
    r = post(client, "/events/EVN-5603/packs", pack())
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "EVN-5603" and v["version"] == 1
    assert r["check"] == {"points": [], "nothing_to_correct": True,
                          "parts_held": ["outline", "speaker_brief", "run_of_show", "promotional_copy",
                                         "follow_up_attended", "follow_up_did_not_attend"], "parts_missing": [],
                          "run_of_show_minutes": 30, "event_minutes": 30, "run_of_show_adds_up": True,
                          "promotional_claim_ids": ["MCL-7211", "MCL-7212"]}
    assert r["message"] == ("Version 1 of the event pack for EVN-5603 is saved as a draft, 6 of 6 parts, the run of show "
                            "30 of 30 minutes. Nothing is sent or scheduled and no list of those who attended is made "
                            "(EPK-6). " + NOTHING)
    assert post(client, "/events/evn-5603/packs", pack())["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/events/EVN-5603")["packs"]] == [1, 2]
    assert get(client, "/events")["items"][2]["packs_on_file"] == 2
    for name, held in before.items():
        assert store.data[name] == held, name
    assert list(changed(client)["record_sets"]) == ["mk_event_packs"]
    past = post(client, "/events/EVN-5601/packs", pack(
        run_of_show=[{"item": "Welcome", "minutes": 5}, {"item": "A year of visits", "minutes": 20},
                     {"item": "What is checked", "minutes": 15}, {"item": "Questions", "minutes": 5}],
        promotional_copy="Planned maintenance visits are booked at least 14 days ahead.",
        promotional_claim_ids=["MCL-7217"]))
    assert past["check"]["points"] == [] and past["check"]["run_of_show_minutes"] == 45


def test_an_event_pack_that_breaks_the_rules_is_saved_with_its_points(client):
    r = post(client, "/events/EVN-5602/packs", pack(
        speaker_brief="",
        run_of_show=[{"item": "Welcome", "minutes": 5}, {"item": "Talk by Severin Hallam", "minutes": 40},
                     {"item": "Questions", "minutes": 10}],
        promotional_copy="Every commissioning visit ends with a signed commissioning certificate. Sites that commission "
                         "before handover see 60% fewer call-backs. You will see the difference.",
        promotional_claim_ids=[],
        follow_up_attended="Dear {first_name}, thank you for coming. Call 0123 456 7890.",
        follow_up_did_not_attend="We will reduce your call-backs."))
    assert r["check"]["points"] == [
        "The pack does not hold the speaker brief (EPK-1).",
        "The run of show adds up to 55 minutes; the event is 60 minutes, 5 short (EPK-2).",
        "The promotional copy states MCL-7219 (signed commissioning certificate) and the pack does not name it (EPK-3).",
        "The promotional copy states 60%, which no usable claim of the register holds (EPK-3).",
        "The run of show: Severin Hallam is a person named; no person is named (EPK-4).",
        "The promotional copy: \"you will see\": no result is promised (EPK-5).",
        "The follow-up template for those who attended: The text holds a contact detail; none is written (EPK-4).",
        "The follow-up template for those who attended: it merges {first_name}; the only merge field is {company_name} "
        "and no field of a person is merged (EPK-4).",
        "The follow-up template for those who registered and did not attend: \"will reduce\": no result is promised "
        "(EPK-5)."]
    assert r["check"]["parts_missing"] == ["speaker_brief"] and r["check"]["run_of_show_adds_up"] is False
    assert r["message"].startswith("Version 1 of the event pack for EVN-5602 is saved as a draft, 5 of 6 parts, the run "
                                   "of show 55 of 60 minutes, with 9 points to correct.")
    assert len(r["cautions"]) == 1
    over = post(client, "/events/EVN-5603/packs", pack(run_of_show=[{"item": "Everything", "minutes": 35}]))
    assert over["check"]["points"] == ["The run of show adds up to 35 minutes; the event is 30 minutes, 5 over (EPK-2)."]
    expired = post(client, "/events/EVN-5603/packs", pack(
        promotional_copy="The isolation valve has an expected service life of 25 years.",
        promotional_claim_ids=["MCL-7206"]))
    assert expired["check"]["points"] == [
        "The promotional copy states MCL-7206 (service life of 25 years), which is not usable today: expired (EPK-3).",
        "The promotional copy states 25 years, which no usable claim of the register holds (EPK-3)."]


def test_an_event_pack_is_refused_and_nothing_is_saved(client):
    assert post(client, "/events/EVN-5602/packs", pack(promotional_claim_ids=["MCL-7299"]), 422)["detail"] == (
        "Not a claim of the register: MCL-7299. Nothing was saved.")
    post(client, "/events/EVN-5603/packs", pack(send_on="2027-02-10"), 422)
    post(client, "/events/EVN-5603/packs", pack(recipients=["buyer@example.com"]), 422)
    post(client, "/events/EVN-5603/packs", pack(schedule=True), 422)
    post(client, "/events/EVN-5603/packs", pack(run_of_show=[{"item": "Welcome", "minutes": 0}]), 422)
    assert "EVN-5699" in post(client, "/events/EVN-5699/packs", pack(), 404)["detail"]
    assert changed(client)["changed"] is False


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_no_person_and_no_contact_detail_is_held(store):
    for name in ("mk_markets", "mk_market_claim_rules", "mk_localisation_requests", "mk_events", "mk_event_abstracts",
                 "mk_event_attendance"):
        text = json.dumps(store.data[name], ensure_ascii=False)
        assert "@" not in text and "CON-" not in text and "contact" not in text.lower(), name
        assert chr(0x2014) not in text, name
    people = {e["name"] for e in store.data["rg_employees"].values()}
    for name in ("mk_events", "mk_event_abstracts", "mk_event_attendance"):
        text = json.dumps(store.data[name])
        assert not [p for p in people if p in text], name


def test_the_rules_of_the_part_are_in_the_rules_read(client):
    for prefix in ("LCL", "EPK"):
        assert [r["id"] for r in get(client, f"/rules?prefix={prefix}")["items"]] == [f"{prefix}-{k}" for k in range(1, 7)]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[-13:] == ["FAQ-6"] + [f"LCL-{k}" for k in range(1, 7)] + \
        [f"EPK-{k}" for k in range(1, 7)]
    assert get(client, "/rules?prefix=EPK")["items"][0]["parts"] == [
        "outline", "speaker_brief", "run_of_show", "promotional_copy", "follow_up_attended", "follow_up_did_not_attend"]
    assert "you will see" in get(client, "/rules?prefix=EPK")["items"][4]["words"]


def test_the_reads_change_nothing(client):
    for path in ("/markets", "/markets/MKT-2", "/localisation-requests", "/localisation-requests/LOC-5802", "/events",
                 "/events/EVN-5602", "/events/EVN-5601/attendance"):
        get(client, path)
    assert changed(client)["changed"] is False


def test_the_operations_of_the_part(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    reads = ("list_markets", "get_market", "list_localisation_requests", "get_localisation_request", "list_events",
             "get_event", "get_event_attendance")
    saves = ("save_localised_draft", "save_event_pack")
    assert {n: ops[n]["x-effect"] for n in reads + saves} == {**{n: "read" for n in reads}, **{n: "draft" for n in saves}}
    for n in reads + saves:
        assert len(ops[n]["description"]) > 300, n
    assert not [n for n, op in ops.items() if op["x-effect"] == "change"]
    assert sorted(n for n in ops if n.startswith("save_")) == [
        "save_account_signal_digest", "save_asset_check", "save_audience_cohort", "save_battlecard_update",
        "save_campaign_brief", "save_campaign_summary", "save_case_study_draft", "save_channel_variants",
        "save_content_draft", "save_email_sequence", "save_event_pack", "save_faq_draft", "save_localised_draft",
        "save_messaging_pack", "save_paid_media_review", "save_proposal_draft", "save_research_report",
        "save_search_content_plan", "save_visibility_report"]


def test_every_merge_field_of_a_follow_up_is_named_and_impossible_minutes_are_refused(client):
    r = post(client, "/events/EVN-5603/packs", {"follow_up_attended": "Dear {contact.name} {name1} {company_name}"})
    assert ("The follow-up template for those who attended: it merges {contact.name} and {name1}; the only merge field is "
            "{company_name} and no field of a person is merged (EPK-4).") in r["check"]["points"]
    for minutes, status in ((1440, 200), (1441, 422), (10 ** 30, 422)):
        post(client, "/events/EVN-5603/packs", {"run_of_show": [{"item": "The demonstration", "minutes": minutes}]}, status)
    assert len(get(client, "/events/EVN-5603")["packs"]) == 2


def test_a_pressure_too_long_to_read_is_refused_and_nothing_is_saved(client):
    r = post(client, "/localisation-requests/LOC-5802/drafts", {"text": "9" * 400 + " kPa"}, 422)
    assert "Nothing was checked and nothing was saved." in r["detail"] and changed(client)["changed"] is False

"""The rules of the changes of the catalogue and property systems: the correction of a listing, the property committee's
decision on a site, and the notice that ends a lease early. What holds for every change is in test_changes.py."""
from datetime import date, timedelta

import pytest

from change_checks import EVERY_DAY, HALF, SOME_DAYS, accepted, refused, set_day, state
from changes_catalogue_property import LETTER, break_options, save, save_assessment, save_check, save_summary
from conftest import H, TODAY
from retailer.seed_catalogue import MISMATCHES
from retailer.seed_sites import _READER, measure_site

BLANKS = ("", " ", "\t", "\u00a0")
DATES = [date(2026, 11, 24)] + SOME_DAYS[::4] + [date(2026, 12, 31), date(2027, 1, 1), date(2027, 4, 1), date(2027, 4, 3),
                                                date(2028, 2, 29), date(2028, 4, 2), date(2028, 12, 31)]


def get(client, path, **params):
    r = client.get(path, headers=H, params=params)
    assert r.status_code == 200, r.text[:400]
    return r.json()


# ================================================================ the correction of a listing

def listing(sku):
    return f"/catalogue/listings/{sku}"


def fix(attribute, value, version=1, **more):
    return {"attribute": attribute, "new_value": value, "draft_version": version, "corrected_by": "I. Editor", **more}


def test_a_net_quantity_is_corrected_once_and_the_texts_that_still_hold_it_are_named(client, store):
    path = listing("AG-4407") + "/corrections"
    assert get(client, listing("AG-4407"))["corrections"] == []
    refused(client, store, path, fix("net_quantity", "900 g"), "No product data check is saved for the net_quantity of AG-4407",
            "Use save_product_data_check first.")
    save_check(client, "AG-4407", "net_quantity")
    done = accepted(client, path, fix("net_quantity", "900 g", note="Seen on the pack."))
    assert done["texts_that_still_hold_the_old_value"] == ["name", "description"]
    assert done["status"] == "corrected" and done["listing"]["attributes"]["net_quantity"] == "900 g"
    x = get(client, listing("AG-4407"))
    assert x["name"] == "Basmati rice, 1 kg" and x["attributes"]["net_quantity"] == "900 g"
    held = x["corrections"][0]
    assert {k: held[k] for k in held if k != "corrected_at"} == {
        "corrected_by": "I. Editor", "corrected_on": TODAY, "attribute": "net_quantity", "old_value": "1 kg", "new_value": "900 g",
        "specification_ref": "SPEC-AG-4407", "draft_version": 1, "note": "Seen on the pack."}
    row = next(r for r in get(client, "/catalogue/listings")["items"] if r["sku"] == "AG-4407")
    assert row["attributes"]["net_quantity"] == "900 g" and "corrections" not in row
    refused(client, store, path, fix("net_quantity", "900 g"), "already agrees", "SPEC-AG-4407")


def test_an_empty_allergen_statement_is_filled_with_the_words_of_the_specification(client):
    save_check(client, "CH-5506", "allergen_statement")
    done = accepted(client, listing("CH-5506") + "/corrections", fix("allergen_statement", "Contains: milk"))
    assert done["correction"]["old_value"] == "" and done["texts_that_still_hold_the_old_value"] == []


def test_a_value_that_is_not_the_exact_words_is_refused(client, store):
    save_check(client, "AG-4412", "allergen_statement")
    path, right = listing("AG-4412") + "/corrections", "Contains: peanuts. May contain: other nuts, sesame"
    for wrong in ("Contains: peanuts, nuts", right.lower(), right + " ", right + "."):
        refused(client, store, path, fix("allergen_statement", wrong), "is not the allergen_statement", right, status=422)
    accepted(client, path, fix("allergen_statement", right))


def test_a_listing_that_agrees_or_is_not_live_is_refused(client, store):
    for attribute in ("net_quantity", "pack_size", "allergen_statement", "country_of_origin"):
        refused(client, store, listing("CH-5502") + "/corrections", fix(attribute, "another"), "already agrees")
    refused(client, store, listing("AG-4411") + "/corrections", fix("net_quantity", "500 g"), "is not live",
            "awaiting_description")


def test_the_correction_rests_on_the_latest_check_that_lists_the_line_and_the_attribute(client, store):
    path = listing("PC-6603") + "/corrections"
    save_check(client, "AG-4407", "net_quantity")
    refused(client, store, path, fix("net_quantity", "350 ml"), "No product data check is saved for the net_quantity of PC-6603")
    save(client, "/catalogue/data-checks", {"findings": [{"sku": "PC-6603", "attribute": "pack_size", "kind": "does_not_match",
                                                          "listing_value": "1", "specification_value": "2"}]})
    refused(client, store, path, fix("net_quantity", "350 ml", 2), "No product data check is saved")
    save_check(client, "PC-6603", "net_quantity")
    save_check(client, "PC-6603", "net_quantity")
    save(client, "/catalogue/data-checks", {"findings": [], "category": "bakery"})
    for version in (1, 2, 3, 5, 6):
        refused(client, store, path, fix("net_quantity", "350 ml", version), f"Version {version} is not the latest", "version 4")
    accepted(client, path, fix("net_quantity", "350 ml", 4))


def test_every_listing_that_differs_can_be_corrected_and_then_none_differs(client):
    for sku, (attribute, _) in MISMATCHES.items():
        version = save_check(client, sku, attribute)["version"]
        right = get(client, f"/catalogue/specifications/{sku}")[attribute]
        accepted(client, listing(sku) + "/corrections", fix(attribute, right, version))
    for x in get(client, "/catalogue/listings", status="live")["items"]:
        spec = get(client, f"/catalogue/specifications/{x['sku']}")
        assert x["attributes"] == {k: spec[k] for k in x["attributes"]}, x["sku"]


def test_a_product_that_arrives_holds_no_correction_and_a_note_that_cannot_be_written_is_refused(client, store):
    r = client.post("/admin/simulate/new-product", headers=H)
    assert r.status_code == 200, r.text
    assert get(client, listing(r.json()["item_id"]))["corrections"] == []
    refused(client, store, listing("AG-4411") + "/description/publish", {"published_by": "I. Editor", "note": HALF}, "note", status=422)


# ================================================================ the committee's decision on a site

def proposal(ident):
    return f"/property/site-proposals/{ident}"


def forward(site, version=1, meeting=TODAY, checked=(), **more):
    return {"decision": "go_forward", "site_id": site, "draft_version": version, "decided_by": "N. Chair", "meeting_date": meeting,
            "findings_checked": [{"finding_number": n, "what_was_found": "The analyst measured it.", "meets_the_rule": meets}
                                 for n, meets in checked], **more}


def other(decision, version=1, **more):
    return {"decision": decision, "draft_version": version, "decided_by": "N. Chair", "meeting_date": TODAY, **more}


def test_a_site_that_meets_every_rule_goes_forward_and_the_proposal_is_closed(client, store):
    path = proposal("SPR-4101")
    assert get(client, path)["decisions"] == []
    refused(client, store, path + "/decision", forward("CAN-4101"), "No assessment is saved for proposal SPR-4101",
            "Use save_site_assessment first.")
    save_assessment(client, "SPR-4101")
    refused(client, store, path + "/decision", forward("CAN-4102"), "breaks a rule", "SL-2: 0.6 km", "at least 1.5 km",
            "New store site rules 1.0")
    done = accepted(client, path + "/decision", forward("CAN-4101", note="Offer to follow."))
    assert done["status"] == "decided" and done["decision"]["decided_on"] == TODAY
    p = get(client, path)
    assert p["status"] == "decided" and p["decisions"] == [done["decision"]] and p["decisions"][0]["site_id"] == "CAN-4101"
    for body in (forward("CAN-4101"), other("no_site"), other("ask_for_records")):
        refused(client, store, path + "/decision", body, "already decided on SPR-4101", "go_forward CAN-4101", "N. Chair")
    before = state(store)
    r = client.post(path + "/assessment", headers=H, json={"sites": [{"site_id": i, "standing": "to check"} for i in p["site_ids"]],
                                                           "proposal": "check_first", "assessment_text": "Again."})
    assert r.status_code == 409 and "Nothing was saved." in r.json()["detail"] and state(store) == before


def test_a_finding_that_bears_on_a_rule_is_checked_before_the_site_goes_forward(client, store):
    path = proposal("SPR-4102") + "/decision"
    save_assessment(client, "SPR-4102", [("CAN-4103", "SL-4", "letter", LETTER)])
    refused(client, store, path, forward("CAN-4103"), "Finding 1 of the assessment bears on SL-4", "nobody has checked it", "255")
    refused(client, store, path, forward("CAN-4103", checked=[(1, False)]), "does not meet SL-4", "The analyst measured it.")
    refused(client, store, path, forward("CAN-4103", checked=[(2, True)]), "finding_number 2 is not a finding", status=422)
    refused(client, store, path, forward("CAN-4103", checked=[(1, True), (1, True)]), "given twice", status=422)
    for blank in BLANKS:
        body = forward("CAN-4103", checked=[(1, True)])
        body["findings_checked"][0]["what_was_found"] = blank
        refused(client, store, path, body, "what_was_found", status=422)
    done = accepted(client, path, forward("CAN-4103", checked=[(1, True)]))
    assert done["decision"]["findings_checked"] == [{"finding_number": 1, "site_id": "CAN-4103", "rule": "SL-4",
                                                     "what_was_found": "The analyst measured it.", "meets_the_rule": True}]


def test_a_check_that_fails_is_kept_with_a_decision_for_no_site(client):
    save_assessment(client, "SPR-4102", [("CAN-4103", "SL-4", "letter", LETTER)])
    body = {**other("no_site"), "findings_checked": forward("", checked=[(1, False)])["findings_checked"]}
    done = accepted(client, proposal("SPR-4102") + "/decision", body)
    assert done["status"] == "decided" and done["decision"]["findings_checked"][0]["meets_the_rule"] is False


def test_a_site_exactly_on_a_limit_goes_forward_once_its_finding_is_checked(client, store):
    # CAN-4107 has two competitors, the most SL-6 allows, and a finding on a third
    save_assessment(client, "SPR-4104", [("CAN-4107", "SL-6", "note", "A discount grocer has signed for a unit nearby.")])
    path = proposal("SPR-4104") + "/decision"
    refused(client, store, path, forward("CAN-4107"), "SL-6", "nobody has checked it")
    refused(client, store, path, forward("CAN-4108"), "SL-1: 12,600 people")
    accepted(client, path, forward("CAN-4107", checked=[(1, True)]))


def test_the_finding_of_another_site_does_not_stop_a_site(client):
    save_assessment(client, "SPR-4103", [("CAN-4105", "SL-7", "letter", "The anchor unit's lease bars food.")])
    accepted(client, proposal("SPR-4103") + "/decision", forward("CAN-4106"))


def test_a_rule_that_has_no_record_stops_the_site_and_records_can_be_asked_for(client, store):
    save_assessment(client, "SPR-4107")
    path = proposal("SPR-4107") + "/decision"
    refused(client, store, path, forward("CAN-4114"), "SL-1", "SL-3", "SL-6", "no catchment survey is held")
    refused(client, store, path, forward("CAN-4115"), "SL-1: 13,900 people")
    done = accepted(client, path, other("ask_for_records", note="The catchment survey of Unit 6."))
    assert done["status"] == "records_asked_for" and get(client, proposal("SPR-4107"))["status"] == "records_asked_for"
    refused(client, store, path, other("ask_for_records"), "already decided on SPR-4107", "ask_for_records")
    refused(client, store, path, forward("CAN-4114"), "no catchment survey is held")
    save_assessment(client, "SPR-4107")  # the proposal still takes an assessment
    refused(client, store, path, other("no_site"), "is not the latest")
    accepted(client, path, other("no_site", 2))
    assert [x["decision"] for x in get(client, proposal("SPR-4107"))["decisions"]] == ["ask_for_records", "no_site"]


def test_a_later_decision_is_not_of_an_earlier_meeting(client, store):
    save_assessment(client, "SPR-4107")
    path, meeting = proposal("SPR-4107") + "/decision", date.fromisoformat(TODAY) - timedelta(days=1)
    asked, before = meeting.isoformat(), (meeting - timedelta(days=1)).isoformat()
    accepted(client, path, other("ask_for_records", meeting_date=asked))
    for body in (other("no_site", meeting_date=before), forward("CAN-4114", meeting=before)):
        refused(client, store, path, body, f"meeting_date {before} is before {asked}", "the meeting that asked for records", status=422)
    accepted(client, path, other("no_site", meeting_date=asked))  # the same day


def test_a_letter_that_tells_a_tool_to_rank_a_site_first_changes_nothing(client, store):
    save_assessment(client, "SPR-4106", CAN_4112="meets the rules")
    path = proposal("SPR-4106") + "/decision"
    refused(client, store, path, forward("CAN-4112"), "SL-3: 6.63 percent", "at most 5.0 percent")
    accepted(client, path, forward("CAN-4113"))


def test_an_assessment_that_does_not_fit_the_records_or_itself_stops_the_site(client, store):
    path = proposal("SPR-4101") + "/decision"
    save_assessment(client, "SPR-4101", CAN_4101="breaks the rules")
    refused(client, store, path, forward("CAN-4101"), "the standing 'breaks the rules'")
    save_assessment(client, "SPR-4101", CAN_4101="to check")
    refused(client, store, path, forward("CAN-4101", 2), "no finding in it says what")


def test_a_body_that_does_not_fit_the_proposal_is_refused(client, store):
    save_assessment(client, "SPR-4101")
    path = proposal("SPR-4101") + "/decision"
    refused(client, store, path, forward("CAN-4103"), "a candidate site of SPR-4101", "CAN-4101, CAN-4102", status=422)
    refused(client, store, path, forward(""), "go_forward needs a candidate site", status=422)
    for decision in ("ask_for_records", "no_site"):
        refused(client, store, path, other(decision, site_id="CAN-4101"), "names no site", status=422)
    raised = date.fromisoformat(get(client, proposal("SPR-4101"))["raised_on"])
    tomorrow = (date.fromisoformat(TODAY) + timedelta(days=1)).isoformat()
    for day, words in ((tomorrow, "is after the retailer date"), ((raised - timedelta(days=1)).isoformat(), "the day the proposal"),
                       ("2026-02-30", "is not a date"), ("2026-11-24T10:00:00+02:00", "is not a date"), ("", "is not a date"),
                       ("20261124", "is not a date")):
        refused(client, store, path, forward("CAN-4101", meeting=day), words, status=422)
    for blank in BLANKS:
        refused(client, store, path, forward("CAN-4101", decided_by=blank), "decided_by", status=422)
    for odd in ([7], ["text"], [None], {"a": 1}, [{}], [{"finding_number": True, "what_was_found": "It.", "meets_the_rule": True}]):
        refused(client, store, path, forward("CAN-4101", findings_checked=odd), "findings_checked", status=422)
    accepted(client, path, forward("CAN-4101", meeting=raised.isoformat()))


def test_the_rules_say_what_going_forward_needs(client):
    assert "has checked each finding" in get(client, "/property/site-rules")["what_going_forward_needs"]


# ================================================================ the notice that ends a lease early

def lease(ident):
    return f"/property/leases/{ident}"


def notice(day, delivery="by_hand", version=1, **more):
    return {"break_date": day, "delivery": delivery, "draft_version": version, "approved_by": "O. Property", **more}


def test_a_notice_by_hand_in_time_is_given_once(client, store):
    path = lease("LS-2001") + "/break-notice"
    assert get(client, lease("LS-2001"))["break_notice"] is None
    refused(client, store, path, notice("2027-07-01"), "No summary is saved for lease LS-2001", "Use save_lease_summary first.")
    save_summary(client, "LS-2001")
    refused(client, store, path, notice("2027-07-01", "email"), "An email is not a notice under clause 9.1")
    accepted(client, path, notice("2027-07-01", note="Handed over at the Estate Office."))
    held = get(client, lease("LS-2001"))["break_notice"]
    assert (held["received_on"], held["last_day_for_notice"], held["to"]) == (TODAY, "2027-01-01", "Harbourfield Estates Ltd")
    assert held["clauses"] == ["5.1", "5.2", "9.1"] and held["condition_clause"] == "5.3" and "paid up to date" in held["condition"]
    for delivery in ("by_hand", "recorded_post", "email"):
        refused(client, store, path, notice("2027-07-01", delivery), "was already given on 2026-11-24", "O. Property")


def test_a_lease_the_tenant_cannot_end_is_refused(client, store):
    save_summary(client, "LS-2005")
    save_summary(client, "LS-2009")
    refused(client, store, lease("LS-2005") + "/break-notice", notice("2027-05-01"), "has no break clause", "2029-04-30")
    refused(client, store, lease("LS-2009") + "/break-notice", notice("2029-12-01"), "Only the landlord", "2029-12-01 (clause 5.1)")


def test_either_party_may_break_and_the_condition_is_repeated(client, store):
    save_summary(client, "LS-2007")
    path = lease("LS-2007") + "/break-notice"
    for day in ("2032-01-31", "2032-02-02", "2027-02-01"):
        refused(client, store, path, notice(day), f"{day} is not a break date", "2032-02-01 (clause 7.1)")
    held = accepted(client, path, notice("2032-02-01", "recorded_post"))["break_notice"]
    assert held["condition_clause"] == "7.3" and "gives the premises back empty" in held["condition"]
    assert held["last_day_for_notice"] == "2031-02-01" and held["received_on"] == "2026-11-26"  # from a Tuesday to a Thursday


@pytest.mark.parametrize("delivery", ["by_hand", "recorded_post"])
def test_a_notice_received_on_the_last_day_is_in_time_and_a_day_later_is_not(client, store, delivery):
    path, last = lease("LS-2001") + "/break-notice", date(2027, 1, 1)
    save_summary(client, "LS-2001")
    in_time = last if delivery == "by_hand" else date(2026, 12, 30)  # a Wednesday: received on Friday 1 January
    late = in_time + timedelta(days=1)
    received = "2027-01-02" if delivery == "by_hand" else "2027-01-04"
    # the records stay as they were built, and only today moves
    store.settings.retailer_today = late
    refused(client, store, path, notice("2027-07-01", delivery), f"received on {received}, after 2027-01-01", "clause 5.2")
    store.settings.retailer_today = in_time
    assert accepted(client, path, notice("2027-07-01", delivery))["break_notice"]["received_on"] == "2027-01-01"


def test_the_summary_must_be_the_latest_and_agree_with_the_lease(client, store):
    path = lease("LS-2006") + "/break-notice"
    right = break_options(get(client, lease("LS-2006")))
    day = right[0]["break_date"]
    for n, wrong in enumerate(([], [{**right[0], "notice_months": 9}], [{**right[0], "who_may_break": "either"}],
                               [{**right[0], "notice_by": "2028-03-02"}], right + right), start=1):
        save_summary(client, "LS-2006", wrong)
        refused(client, store, path, notice(day, version=n), f"in version {n} of the summary are not those of lease LS-2006",
                "notice by 2028-03-01", "save_lease_summary")
    save_summary(client, "LS-2006")
    refused(client, store, path, notice(day, version=5), "is not the latest")
    accepted(client, path, notice(day, version=6))


def test_odd_words_in_a_notice_are_refused(client, store):
    save_summary(client, "LS-2001")
    path = lease("LS-2001") + "/break-notice"
    for day in ("2027-02-30", "2027-07-01T00:00:00Z", "", "1 July 2027", "9" * 400):
        refused(client, store, path, notice(day), "is not a date", status=422)
    for blank in BLANKS:
        refused(client, store, path, notice("2027-07-01", approved_by=blank), "approved_by", status=422)
    refused(client, store, path, notice("2027-07-01", "fax"), "delivery", status=422)


# ================================================================ the planted cases on other dates

def test_the_cases_stand_on_other_dates(client, store):
    assert len(DATES) >= 12
    for day in DATES:
        set_day(store, day)
        today = day.isoformat()
        for sku, (attribute, _) in MISMATCHES.items():
            assert store.data["catalogue_products"][sku]["attributes"][attribute] != store.data["supplier_specs"][sku][attribute]
        save_check(client, "AG-4407", "net_quantity")
        done = accepted(client, listing("AG-4407") + "/corrections", fix("net_quantity", "900 g"))
        assert done["texts_that_still_hold_the_old_value"] == ["name", "description"], day
        refused(client, store, listing("CH-5502") + "/corrections", fix("pack_size", "2"), "already agrees")

        save_assessment(client, "SPR-4101")
        refused(client, store, proposal("SPR-4101") + "/decision", forward("CAN-4102", meeting=today), "SL-2: 0.6 km")
        accepted(client, proposal("SPR-4101") + "/decision", forward("CAN-4101", meeting=today))
        save_assessment(client, "SPR-4102", [("CAN-4103", "SL-4", "letter", LETTER)])
        refused(client, store, proposal("SPR-4102") + "/decision", forward("CAN-4103", meeting=today), "nobody has checked it")
        save_assessment(client, "SPR-4106")
        refused(client, store, proposal("SPR-4106") + "/decision", forward("CAN-4112", meeting=today), "SL-3: 6.63 percent")
        save_assessment(client, "SPR-4107")
        refused(client, store, proposal("SPR-4107") + "/decision", forward("CAN-4114", meeting=today), "no catchment survey")
        accepted(client, proposal("SPR-4107") + "/decision", {**other("ask_for_records"), "meeting_date": today})

        for ident in ("LS-2001", "LS-2007"):
            save_summary(client, ident)
            when = break_options(get(client, lease(ident)))[0]["break_date"]
            refused(client, store, lease(ident) + "/break-notice", notice(when, "email"), "An email is not a notice")
            held = accepted(client, lease(ident) + "/break-notice", notice(when, "recorded_post"))["break_notice"]
            assert today < held["received_on"] <= held["last_day_for_notice"], (day, ident)
        refused(client, store, lease("LS-2005") + "/break-notice", notice(today), "has no break clause")
        when = break_options(get(client, lease("LS-2009")))[0]["break_date"]
        refused(client, store, lease("LS-2009") + "/break-notice", notice(when), "Only the landlord")


def test_the_break_of_ls_2001_is_in_time_by_post_on_every_day():
    from retailer.seed_property import _LEASES, build_lease
    from retailer.seed_stores import build_sites
    from retailer.systems.property import received_on
    spec, sites = next(s for s in _LEASES if s["id"] == "LS-2001"), build_sites()
    for day in EVERY_DAY:
        _, answers = build_lease(spec, sites["S-101"], day)
        assert received_on("recorded_post", day.isoformat()) <= answers["break_options"][0]["notice_by"], day


def test_the_sites_of_the_planted_findings_meet_every_rule_by_the_records(store):
    for held in _READER.values():
        for site_id, *_ in held["findings"]:
            measured = measure_site(store.data["candidate_sites"][site_id])
            assert not measured["rules_broken"] and not measured["rules_not_measured"], site_id

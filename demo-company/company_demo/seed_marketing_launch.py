"""Seed of the marketing system, part 6: what is checked, briefed and packed before a launch.

The pre-launch rules PLC-1 to PLC-6 and the draft assets DAS-8801 to DAS-8808 waiting for a check (title, channel, product,
market, text, writer and the date submitted); the campaign brief rules CBR-1 to CBR-6, the campaign brief template BTP-1
and the campaign requests CRQ-8901 to CRQ-8906 (objective, product, audience segment, channel, budget, dates and who asked);
the launch rules LNC-1 to LNC-6, the launches LCH-9001 to LCH-9005 (name, products, tier, launch date, owner, segments and
channels) and the product facts PFT-9101 to PFT-9113, each with its source or the claim of the register it rests on.

A request names a product of the sales system's price book, a segment of the audience part and a channel; a launch names
products and segments the same way; a fact that rests on a claim names the claim and holds no copy of its source. Nothing
here names a person outside the company.

Planted: DAS-8801 and DAS-8804 are clean; DAS-8802 uses two barred words and an exclamation mark; DAS-8803 states a load
with no load sentence; DAS-8805 is for Ostrenia, states a pressure with no pressure sentence and says the valve is
approved for drinking water; DAS-8806 states an expired claim; DAS-8807 says fire rated and eco-friendly; DAS-8808 names
the product that is not promoted. CRQ-8901 and CRQ-8906 are complete; CRQ-8902 names a segment whose consent basis does
not allow the newsletter; CRQ-8903 holds no budget; CRQ-8904 is for the product that is not promoted; CRQ-8905 asks for a
target. LCH-9002 is ready; PFT-9104 of LCH-9001 has no source; LCH-9003 holds a fact resting on a claim that is not usable
and a fact waiting for approval; LCH-9004 is late for its tier and names a segment with no consent to marketing; LCH-9005
holds no fact.

Every date is written as it falls with the company date 30 Nov 2026 and moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

# ------------------------------------------------------------------ the pre-launch check
LOAD_SENTENCE = "Loads are for the fixings and wall types named on the product sheet."
PRESSURE_SENTENCE = "Pressure ratings are from tests in Meridia. Check the standard that applies on your site."
DRINKING_WATER_WORDS = ["drinking water", "potable"]
FIRE_WORDS = ["fire rated", "fire-rated", "fireproof", "fire resistant", "fire-resistant"]
ENVIRONMENT_WORDS = ["eco-friendly", "carbon neutral", "environmentally friendly", "sustainable"]
MARKETS = ("Meridia", "Ostrenia", "Calvaro")

PRE_LAUNCH_RULES = [
    ("PLC-1", "the check", "Every draft asset is checked against the brand guide (BRW-1 to BRW-11) and the rules PLC-2 to "
                           "PLC-6 before a named person approves it. A check is a draft: it approves nothing and changes "
                           "no asset.", {}),
    ("PLC-2", "required sentence, loads", "An asset that states a load in kg carries this sentence, word for word: "
                                          f"{LOAD_SENTENCE}", {"sentence": LOAD_SENTENCE, "when_unit": "kg"}),
    ("PLC-3", "required sentence, pressure in Ostrenia", "An asset for Ostrenia that states a pressure in bar carries this "
                                                         f"sentence, word for word: {PRESSURE_SENTENCE}",
     {"sentence": PRESSURE_SENTENCE, "when_unit": "bar", "market": "Ostrenia"}),
    ("PLC-4", "drinking water", "No asset says a product is approved, certified or suitable for drinking water. No "
                                "certificate for drinking water is held. The words drinking water and potable are not "
                                "used of a product.", {"words": DRINKING_WATER_WORDS}),
    ("PLC-5", "fire", "No asset says a product is fire rated, fireproof or fire resistant. No fire test is on file.",
     {"words": FIRE_WORDS}),
    ("PLC-6", "the environment", "No asset calls a product eco-friendly, carbon neutral, environmentally friendly or "
                                 "sustainable. A figure for recycled content is a claim of the register like any other "
                                 "figure (BRW-6).", {"words": ENVIRONMENT_WORDS}),
]

# id, title, channel, product, market, writer, submitted, text
ASSETS = [
    ("DAS-8801", "Elbows rated to 16 bar, social post", "social post", "PRD-1701", "Meridia", "EMP-3471", "26 Nov 2026",
     "Tarnwell press-fit elbows are rated to 16 bar working pressure. Each joint is made in under 10 seconds with a "
     "standard press tool."),
    ("DAS-8802", "Press-fit tee, social post", "social post", "PRD-1702", "Meridia", "EMP-3471", "26 Nov 2026",
     "The best press-fit tee on site! Tested to 1,000 pressure cycles, guaranteed."),
    ("DAS-8803", "Pipe support channel, product sheet panel", "product sheet", "PRD-1705", "Meridia", "EMP-3471",
     "24 Nov 2026",
     "Pipe support channel carries 250 kg per metre with supports 1 m apart. Cut it on site with a standard hacksaw."),
    ("DAS-8804", "Pipe support channel, newsletter item", "newsletter", "PRD-1705", "Meridia", "EMP-3471", "25 Nov 2026",
     "Pipe support channel carries 250 kg per metre with supports 1 m apart. Loads are for the fixings and wall types "
     "named on the product sheet."),
    ("DAS-8805", "Isolation valve, product sheet for Ostrenia", "product sheet", "PRD-1703", "Ostrenia", "EMP-3471",
     "23 Nov 2026",
     "The isolation valve is rated to 20 bar and shuts off fully in a quarter turn. It is approved for drinking water."),
    ("DAS-8806", "Isolation valve, blog post opening", "blog post", "PRD-1703", "Meridia", "EMP-3472", "20 Nov 2026",
     "Fit the isolation valve once and leave it. It has an expected service life of 25 years in a sealed heating system."),
    ("DAS-8807", "Heavy wall bracket, trade press advertisement", "trade press advertisement", "PRD-1704", "Meridia",
     "EMP-3471", "27 Nov 2026",
     "The heavy wall bracket is zinc plated for indoor and sheltered outdoor use. It is fire rated and eco-friendly."),
    ("DAS-8808", "Repairs, newsletter item", "newsletter", None, "Meridia", "EMP-3470", "27 Nov 2026",
     "Repairing an older installation? The legacy valve 15 mm fits without an adaptor."),
]


def assets(today: date) -> dict:
    return {aid: {"id": aid, "title": title, "channel": channel, "product_id": pid, "market": market, "text": text,
                  "written_by": writer, "submitted_on": written_to_date(today, submitted), "status": "awaiting check"}
            for aid, title, channel, pid, market, writer, submitted, text in ASSETS}


# ------------------------------------------------------------------ the campaign requests and the brief template
BRIEF_RULES = [
    ("CBR-1", "A campaign brief is written from a campaign request and holds every field of the template BTP-1. A field "
              "that cannot be filled from the records is named as not held; nothing is made up to fill it."),
    ("CBR-2", "No brief is written for a request that lacks a required input: the objective, the product, the audience "
              "segment, the channel, the budget, the start date or the end date. The requester is asked for it."),
    ("CBR-3", "A brief says what will be counted (the spend and the leads, a lead being a company that enquired) and "
              "holds no target and no promised result. A target asked for in a request is named and is not carried into "
              "the brief."),
    ("CBR-4", "No brief is written for a product that is not promoted."),
    ("CBR-5", "A past campaign is referred to by its id, with its figures as the campaigns part works them out and its "
              "cautions beside them. A result is what was counted, not what caused it (CPR-1)."),
    ("CBR-6", "The segment a brief names must allow the use its channel needs: advertising use for paid search, a social "
              "post and a trade press advertisement, newsletter use for a newsletter and an email newsletter. A key "
              "message rests on a claim of the register that is usable that day."),
]
REQUIRED_INPUTS = ("objective", "product_id", "segment_id", "channel", "budget", "starts_on", "ends_on")
INPUT_WORDS = {"objective": "the objective", "product_id": "the product", "segment_id": "the audience segment",
               "channel": "the channel", "budget": "the budget", "starts_on": "the start date", "ends_on": "the end date"}
USE_NEEDED = {"paid search": "advertising", "social post": "advertising", "trade press advertisement": "advertising",
              "newsletter": "newsletter", "email newsletter": "newsletter"}
TEMPLATE = {
    "id": "BTP-1", "name": "Campaign brief template",
    "inputs_from_the_request": [
        {"field": "objective", "what": "What the campaign is for, in one or two sentences."},
        {"field": "product_id", "what": "The product of the price book the campaign is for."},
        {"field": "segment_id", "what": "The audience segment the campaign addresses."},
        {"field": "channel", "what": "The channel the campaign runs in."},
        {"field": "budget", "what": "The budget in USD."},
        {"field": "starts_on", "what": "The date the campaign starts."},
        {"field": "ends_on", "what": "The date the campaign ends."}],
    "written_in_the_brief": [
        {"field": "key_messages", "what": "One to three messages, each resting on a claim of the register usable that day."},
        {"field": "claim_ids", "what": "The claims the key messages rest on, by id."},
        {"field": "what_will_be_counted", "what": "The spend and the leads that will be counted, with no target."},
        {"field": "past_campaign_ids", "what": "The past campaigns the brief refers to, by id; may be empty."},
        {"field": "text", "what": "The whole brief as written."}],
}

# id, objective, product, segment, channel, budget, start, end, asked by, asked on, wanted by, target asked for
REQUESTS = [
    ("CRQ-8901", "Put the pipe support channel in front of contractors planning long pipe routes in Calder Bridge.",
     "PRD-1705", "SEG-8108", "trade press advertisement", 9000.00, "1 Feb 2027", "31 Mar 2027", "EMP-3470", "24 Nov 2026",
     "8 Dec 2026", None),
    ("CRQ-8902", "Tell trade account holders who do not take the newsletter about the isolation valve.",
     "PRD-1703", "SEG-8107", "email newsletter", 5000.00, "11 Jan 2027", "26 Feb 2027", "EMP-3470", "25 Nov 2026",
     "9 Dec 2026", None),
    ("CRQ-8903", "Explain commissioning records to facilities teams taking over a refitted building, one webinar a month.",
     "PRD-1708", "SEG-8105", "webinar", None, "1 Mar 2027", "31 May 2027", "EMP-3471", "26 Nov 2026", "10 Dec 2026", None),
    ("CRQ-8904", "Remind newsletter readers interested in valves that the legacy valve is in stock.",
     "PRD-1709", "SEG-8104", "email newsletter", 1500.00, "18 Jan 2027", "29 Jan 2027", "EMP-3471", "26 Nov 2026",
     "10 Dec 2026", None),
    ("CRQ-8905", "Bring the heavy wall bracket to plumbers and installers in Calder Bridge who search for brackets.",
     "PRD-1704", "SEG-8108", "paid search", 20000.00, "1 Feb 2027", "30 Apr 2027", "EMP-3470", "27 Nov 2026", "11 Dec 2026",
     "200 leads in the first month"),
    ("CRQ-8906", "Explain planned maintenance to facilities teams in Port Ilvane that hold no trade account.",
     "PRD-1707", "SEG-8110", "webinar", 6000.00, "1 Feb 2027", "30 Apr 2027", "EMP-3470", "27 Nov 2026", "11 Dec 2026",
     None),
]


def requests(today: date) -> dict:
    w = lambda written: written_to_date(today, written) if written else None  # noqa: E731
    return {rid: {"id": rid, "objective": objective, "product_id": pid, "segment_id": sid, "channel": channel,
                  "budget": budget, "currency": "USD", "starts_on": w(start), "ends_on": w(end), "requested_by": by,
                  "asked_on": w(asked), "wanted_by": w(wanted), "target_asked_for": target, "template_id": TEMPLATE["id"]}
            for rid, objective, pid, sid, channel, budget, start, end, by, asked, wanted, target in REQUESTS}


# ------------------------------------------------------------------ the launches and the product facts
LAUNCH_RULES = [
    ("LNC-1", "A messaging pack is written from the launch's own facts only. Every message names the facts it rests on, "
              "by id."),
    ("LNC-2", "A fact is usable when it is approved and names its source. A fact with no source, or waiting for "
              "approval, is not used and is named."),
    ("LNC-3", "A fact that rests on a claim of the register takes the claim's standing: it is not usable while the claim "
              "is not usable that day."),
    ("LNC-4", "Every figure in a pack is the figure of a usable fact the pack names."),
    ("LNC-5", "A pack is due before the launch date by the launch's tier: 42 days for tier 1, 28 days for tier 2 and 14 "
              "days for tier 3. A pack past its due date is named as late; no date is moved."),
    ("LNC-6", "A pack addresses only segments whose consent basis allows a marketing use. A pack is a draft: nothing is "
              "announced, published or sent, and no launch record is changed."),
]
PACK_DUE_DAYS = {1: 42, 2: 28, 3: 14}
TIER_WORDS = {1: "a new product or range", 2: "an addition to a product on sale", 3: "a change to a product on sale"}

# id, name, products, new to the price book, tier, launch date, owner, segments, channels, summary
LAUNCHES = [
    ("LCH-9001", "Press-fit elbows and tees 28 mm", ["PRD-1701", "PRD-1702"], True, 1, "2 Feb 2027", "EMP-3470",
     ["SEG-8102", "SEG-8103"], ["blog post", "product sheet", "trade press advertisement"],
     "The press-fit range gains elbows and tees in 28 mm, for plant rooms and risers."),
    ("LCH-9002", "Planned maintenance for a single site", ["PRD-1707"], False, 2, "12 Jan 2027", "EMP-3470",
     ["SEG-8105", "SEG-8110"], ["blog post", "newsletter"],
     "Planned maintenance is offered to owners of one site as well as to estates."),
    ("LCH-9003", "Heavy wall bracket with a fixing kit", ["PRD-1704"], False, 2, "19 Jan 2027", "EMP-3471", ["SEG-8108"],
     ["product sheet", "social post"], "The heavy wall bracket is sold with a kit of anchors for masonry walls."),
    ("LCH-9004", "Isolation valve 22 mm with a lever handle", ["PRD-1703"], False, 3, "10 Dec 2026", "EMP-3471",
     ["SEG-8104", "SEG-8107"], ["product sheet", "newsletter"],
     "The isolation valve gains a lever handle in place of the slotted head."),
    ("LCH-9005", "Commissioning visit with a certificate sent the same day", ["PRD-1708"], False, 3, "23 Feb 2027",
     "EMP-3470", ["SEG-8105"], ["newsletter"], "The commissioning certificate is sent on the day of the visit."),
]

LAB = "the Tarnwell test laboratory (CC-112)"
# id, launch, text, the claim it rests on, its own source (kind, title, issued by, issued), approver, approved, status
FACTS = [
    ("PFT-9101", "LCH-9001", "The 28 mm elbows and tees are rated to 16 bar working pressure.", None,
     ("test report", "Pressure test of press-fit elbows and tees 28 mm", LAB, "12 Oct 2026"), "EMP-3028", "20 Oct 2026",
     "approved"),
    ("PFT-9102", "LCH-9001", "A 28 mm joint is made in under 12 seconds with a standard press tool.", None,
     ("test report", "Joint make-up time, press-fit range 28 mm", LAB, "14 Oct 2026"), "EMP-3028", "20 Oct 2026",
     "approved"),
    ("PFT-9103", "LCH-9001", "The 28 mm elbows are sold in boxes of 25 and the tees in boxes of 20.", None,
     ("product specification", "Specification of the press-fit range 28 mm", "the quality team (DEP-16)", "2 Nov 2026"),
     "EMP-3028", "5 Nov 2026", "approved"),
    ("PFT-9104", "LCH-9001", "The 28 mm fittings cut the time to pipe a riser by 25%.", None, None, "EMP-3470",
     "9 Nov 2026", "approved"),
    ("PFT-9105", "LCH-9001", "Tarnwell press-fit elbows and tees are made and tested to MSB 4410.", "MCL-7204", None,
     "EMP-3028", "5 Nov 2026", "approved"),
    ("PFT-9106", "LCH-9002", "Planned visits are booked at least 14 days ahead.", "MCL-7217", None, "EMP-3054",
     "3 Nov 2026", "approved"),
    ("PFT-9107", "LCH-9002", "Crews work to a written method statement on every site.", "MCL-7215", None, "EMP-3046",
     "3 Nov 2026", "approved"),
    ("PFT-9108", "LCH-9002", "The plan for a single site covers two planned visits a year.", None,
     ("service description", "Planned maintenance for a single site", "Tarnwell Services (ENT-3)", "2 Nov 2026"),
     "EMP-3054", "3 Nov 2026", "approved"),
    ("PFT-9109", "LCH-9003", "The heavy wall bracket holds 120 kg per fixing.", "MCL-7208", None, "EMP-3470",
     "10 Nov 2026", "approved"),
    ("PFT-9110", "LCH-9003", "The fixing kit holds eight anchors for masonry walls.", None,
     ("product specification", "Specification of the heavy wall bracket fixing kit", "the quality team (DEP-16)",
      "16 Nov 2026"), None, None, "waiting for approval"),
    ("PFT-9111", "LCH-9003", "Heavy wall brackets are zinc plated for indoor and sheltered outdoor use.", "MCL-7209", None,
     "EMP-3028", "10 Nov 2026", "approved"),
    ("PFT-9112", "LCH-9004", "The isolation valve shuts off fully in a quarter turn.", "MCL-7205", None, "EMP-3028",
     "12 Nov 2026", "approved"),
    ("PFT-9113", "LCH-9004", "The lever handle can be turned with a gloved hand.", None,
     ("product specification", "Specification of the isolation valve lever handle", "the quality team (DEP-16)",
      "9 Nov 2026"), "EMP-3028", "12 Nov 2026", "approved"),
]


def launches(today: date) -> dict:
    return {lid: {"id": lid, "name": name, "product_ids": list(pids), "new_to_the_price_book": new, "tier": tier,
                  "tier_means": TIER_WORDS[tier], "launch_on": written_to_date(today, launch), "owner": owner,
                  "segment_ids": list(segs), "channels": list(channels), "summary": summary, "status": "planned"}
            for lid, name, pids, new, tier, launch, owner, segs, channels, summary in LAUNCHES}


def facts(today: date) -> dict:
    w = lambda written: written_to_date(today, written) if written else None  # noqa: E731
    out = {}
    for fid, lid, text, claim, source, approver, approved, status in FACTS:
        src = None
        if source:
            kind, title, issued_by, issued = source
            src = {"kind": kind, "title": title, "issued_by": issued_by, "issued_on": w(issued)}
        out[fid] = {"id": fid, "launch_id": lid, "text": text, "claim_id": claim, "source": src, "approved_by": approver,
                    "approved_on": w(approved), "status": status}
    return out


def build_launch(today: date) -> dict:
    rules = {rid: {"id": rid, "kind": "pre-launch check", "topic": topic, "text": text, **extra}
             for rid, topic, text, extra in PRE_LAUNCH_RULES}
    rules.update({rid: {"id": rid, "kind": "campaign brief", "text": text} for rid, text in BRIEF_RULES})
    rules.update({rid: {"id": rid, "kind": "launch", "text": text} for rid, text in LAUNCH_RULES})
    return {"mk_rules": rules, "mk_draft_assets": assets(today), "mk_asset_checks": {},
            "mk_brief_templates": {TEMPLATE["id"]: dict(TEMPLATE)}, "mk_campaign_requests": requests(today),
            "mk_campaign_briefs": {}, "mk_launches": launches(today), "mk_product_facts": facts(today),
            "mk_messaging_packs": {}}


def counts(d: dict) -> dict:
    return {"marketing draft assets awaiting check": sum(1 for a in d.get("mk_draft_assets", {}).values()
                                                         if a["status"] == "awaiting check")}

"""Seed of the marketing system, part 11: what is carried to another market and to an event.

Localisation: the markets MKT-1 to MKT-3 (Meridia, the market every source asset is written for; Ostrenia, which
writes English its own way; Calvaro, which writes Spanish), each with its language variant, the units it writes, its
date format, a glossary of the terms to use and the terms it bars; the market claim rules MKC-5701 to MKC-5703 (a claim
of the register that is not allowed in a market, or that is given in a local wording there); the localisation requests
LOC-5801 to LOC-5805 (an approved source asset of the channels part and the market it is wanted for); and the
localisation rules LCL-1 to LCL-6. The source assets and the claims are read from the other parts and not copied.

Events: the events EVN-5601 to EVN-5603 of the event calendar (a date, a format, a topic, a product, a length in
minutes and the topics of its speakers, each shown by role), the session abstracts ABS-5501 to ABS-5503, the attendance
counts of an event that has been held, by segment (registered and attended, counted as places), the parts an event
pack holds, and the event pack rules EPK-1 to EPK-6.

A speaker is a role. An attendance figure is a count. No person, no name, no email address and no contact detail is
held anywhere.

Planted: LOC-5801 asks for SAS-9703 in Ostrenia, where its claim MCL-7210 is not allowed; LOC-5802 asks for SAS-9702 in
Ostrenia, whose text holds the barred term drain-down, a pressure in bar and the expired claim MCL-7206; LOC-5803 asks
for SAS-9701 in Ostrenia and is clean; LOC-5804 asks for SAS-9701 in Calvaro, where MCL-7211 is given in a local
wording; LOC-5805 asks for SAS-9705, which is not approved. EVN-5601 has been held and holds attendance counts;
the abstract of EVN-5602 states a figure no claim of the register holds; EVN-5603 is to come and is clean.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_marketing_enablement import PROMISE_WORDS
from .seed_registry import written_to_date

SOURCE_MARKET = "MKT-1"

# ------------------------------------------------------------------ localisation
LOCALISATION_RULES = [
    ("LCL-1", "A localised draft uses the market's glossary: where the source holds a term the glossary replaces, the "
              "draft holds the market's term and not the source's. A term the market bars is not used."),
    ("LCL-2", "A claim of the source that is not allowed in the market, or that is not usable that day, is removed and "
              "is named in the list of claims removed. A claim the market gives in a local wording is given in that "
              "wording, word for word."),
    ("LCL-3", "Figures and dates follow the market: a pressure is written in the market's unit, worked out by the "
              "system and not by the writer, and a date is written in the market's date format."),
    ("LCL-4", "A localised draft adds nothing: every claim and every figure in it is a claim of the source asset."),
    ("LCL-5", "A compliance note lists every change of substance: each claim removed and each claim given in a local "
              "wording, by id, and each figure given in the market's unit, with the unit. A change of term from the "
              "glossary is not a change of substance."),
    ("LCL-6", "Only an approved source asset is localised, and only for a market other than the one it was written "
              "for. A localised draft is a draft: nothing is published, and the source asset is not changed."),
]
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
# id, name, language variant, the unit pressure is written in and what one bar is in it, date format in words,
# date pattern (d, b for the month in three letters, B for the month in full, Y), months, decimal mark,
# glossary: (the market's term, the source's term it replaces), barred: (term, why, what to write instead or None)
MARKETS = [
    ("MKT-1", "Meridia", "English as written in Meridia", "bar", 1, "the day, the month in three letters and the year",
     "{d} {b} {Y}", MONTHS_EN, ".", [], []),
    ("MKT-2", "Ostrenia", "English as written in Ostrenia", "kPa", 100,
     "the month in three letters, the day, a comma and the year", "{b} {d}, {Y}", MONTHS_EN, ".",
     [("shut-off valve", "isolation valve"), ("piping", "pipework"), ("pipe run", "pipe route")],
     [("drain-down", "Not a term Ostrenia uses.", "Say that the system is drained."),
      ("first fix", "A building term of Meridia that Ostrenia does not use.", None)]),
    ("MKT-3", "Calvaro", "Spanish as written in Calvaro", "bar", 1,
     "the day, de, the month in full, de and the year", "{d} de {B} de {Y}", MONTHS_ES, ",",
     [("perfil de soporte para tuberías", "pipe support channel"), ("soporte mural reforzado", "heavy wall bracket"),
      ("válvula de corte", "isolation valve"), ("ficha de producto", "product sheet"),
      ("sierra para metales", "hacksaw")],
     [("canal", "It reads as a waterway in Calvaro; the product is a perfil.", "perfil"),
      ("barato", "The company does not sell on price.", None)]),
]
# id, market, claim, the rule (not allowed, or local wording), the local wording, why
MARKET_CLAIM_RULES = [
    ("MKC-5701", "MKT-2", "MCL-7210", "not allowed", None,
     "The salt spray test on file is not run to the method Ostrenia's building code names."),
    ("MKC-5702", "MKT-2", "MCL-7216", "not allowed", None,
     "The customer's consent to be named covers Meridia only."),
    ("MKC-5703", "MKT-3", "MCL-7211", "local wording", "250 kg por metro con apoyos cada 1 m",
     "The wording the distributor in Calvaro agreed for the load."),
]
# id, source asset, market, asked by, asked on, wanted by
LOCALISATION_REQUESTS = [
    ("LOC-5801", "SAS-9703", "MKT-2", "EMP-3470", "24 Nov 2026", "11 Dec 2026"),
    ("LOC-5802", "SAS-9702", "MKT-2", "EMP-3470", "24 Nov 2026", "11 Dec 2026"),
    ("LOC-5803", "SAS-9701", "MKT-2", "EMP-3471", "25 Nov 2026", "14 Dec 2026"),
    ("LOC-5804", "SAS-9701", "MKT-3", "EMP-3471", "25 Nov 2026", "14 Dec 2026"),
    ("LOC-5805", "SAS-9705", "MKT-2", "EMP-3471", "26 Nov 2026", "15 Dec 2026"),
]


def markets() -> dict:
    return {mid: {"id": mid, "name": name, "language": language, "source_market": mid == SOURCE_MARKET,
                  "units": {"pressure": unit, "one_bar_is": times, "load": "kg", "length": "mm and m"},
                  "date_format": date_words, "date_pattern": pattern, "months": list(months), "decimal_mark": mark,
                  "glossary": [{"term": term, "in_place_of": source} for term, source in glossary],
                  "barred_terms": [{"term": term, "why": why, "write_instead": instead} for term, why, instead in barred]}
            for mid, name, language, unit, times, date_words, pattern, months, mark, glossary, barred in MARKETS}


# ------------------------------------------------------------------ events
PACK_PARTS = [("outline", "the outline"), ("speaker_brief", "the speaker brief"), ("run_of_show", "the run of show"),
              ("promotional_copy", "the promotional copy"),
              ("follow_up_attended", "the follow-up template for those who attended"),
              ("follow_up_did_not_attend", "the follow-up template for those who registered and did not attend")]
EVENT_RULES = [
    ("EPK-1", "An event pack holds six parts: " + ", ".join(words for _, words in PACK_PARTS[:-1]) + " and "
              + PACK_PARTS[-1][1] + ". A part left out is named.", {"parts": [key for key, _ in PACK_PARTS]}),
    ("EPK-2", "The run of show is a list of items, each with its minutes, and the minutes add up to the length of the "
              "event exactly.", {}),
    ("EPK-3", "Every claim in the promotional copy is a claim of the register usable that day, and the pack names it "
              "by id. Every figure in the promotional copy is the figure of such a claim. A statement of the session "
              "abstract that no claim holds is not carried into the copy.", {}),
    ("EPK-4", "No person is named in any part of a pack, and no contact detail is written. A speaker is shown by role. "
              "A follow-up template is addressed to a company; the only merge field is {company_name}.", {}),
    ("EPK-5", "No result is promised in any part of a pack. The words " + ", ".join(PROMISE_WORDS) + " are not used.",
     {"words": list(PROMISE_WORDS)}),
    ("EPK-6", "An event pack is a draft. Nothing is sent or scheduled, no invitation and no follow-up goes out, no "
              "list of those who attended is made, and no event record is changed.", {}),
]
# id, name, format, topic, product, held or to be held on, length in minutes, owner,
# speakers: (role, topic)
EVENTS = [
    ("EVN-5601", "Planned maintenance across many sites", "webinar",
     "What a planned maintenance plan covers over a year, for an estate of several sites.", "PRD-1707", "12 Nov 2026", 45,
     "EMP-3470", [("a service planner of Tarnwell Services", "How a year of visits is planned and booked"),
                  ("a service engineer of Tarnwell Services", "What is checked on a planned visit")]),
    ("EVN-5602", "Commissioning records at handover", "webinar",
     "What a commissioning visit records and how the certificate is used at handover.", "PRD-1708", "20 Jan 2027", 60,
     "EMP-3470", [("a commissioning engineer of Tarnwell Services", "What is tested on a commissioning visit"),
                  ("the service planning manager of Tarnwell Services", "How a visit is booked and what the site "
                                                                        "receives")]),
    ("EVN-5603", "Running long pipe routes on channel", "trade counter demonstration",
     "Cutting and fixing pipe support channel on a long pipe route.", "PRD-1705", "9 Feb 2027", 30, "EMP-3471",
     [("a technical adviser of Tarnwell Distribution", "Setting out supports and cutting channel to length")]),
]
# id, event, title, text
ABSTRACTS = [
    ("ABS-5501", "EVN-5601", "A year of planned visits",
     "Planned maintenance visits are booked at least 14 days ahead, and crews work to a written method statement on "
     "every site. The session follows one estate through a year of visits."),
    ("ABS-5502", "EVN-5602", "From commissioning visit to handover",
     "Every commissioning visit ends with a signed commissioning certificate. Sites that commission before handover "
     "see 60% fewer call-backs in the first year."),
    ("ABS-5503", "EVN-5603", "One run of channel in place of a row of brackets",
     "Pipe support channel carries 250 kg per metre with supports 1 m apart, and it is cut to length on site with a "
     "standard hacksaw."),
]
# event: (segment, places registered, places attended)
ATTENDANCE = {"EVN-5601": [("facilities teams", 180, 96), ("housing providers", 130, 75), ("contractors", 110, 52)]}


def events(today: date) -> dict:
    return {eid: {"id": eid, "name": name, "format": kind, "topic": topic, "product_id": pid,
                  "on": written_to_date(today, on), "length_minutes": minutes, "owner": owner,
                  "speaker_topics": [{"role": role, "topic": subject} for role, subject in speakers]}
            for eid, name, kind, topic, pid, on, minutes, owner, speakers in EVENTS}


def build_reach(today: date) -> dict:
    rules = {rid: {"id": rid, "kind": "localisation", "text": text} for rid, text in LOCALISATION_RULES}
    rules.update({rid: {"id": rid, "kind": "event pack", "text": text, **extra} for rid, text, extra in EVENT_RULES})
    return {"mk_rules": rules, "mk_markets": markets(),
            "mk_market_claim_rules": {rid: {"id": rid, "market_id": mid, "claim_id": cid, "rule": rule,
                                            "local_wording": wording, "why": why}
                                      for rid, mid, cid, rule, wording, why in MARKET_CLAIM_RULES},
            "mk_localisation_requests": {rid: {"id": rid, "source_asset_id": sid, "market_id": mid, "requested_by": by,
                                               "requested_on": written_to_date(today, asked),
                                               "wanted_by": written_to_date(today, due)}
                                         for rid, sid, mid, by, asked, due in LOCALISATION_REQUESTS},
            "mk_localised_drafts": {}, "mk_events": events(today),
            "mk_event_abstracts": {aid: {"id": aid, "event_id": eid, "title": title, "text": text}
                                   for aid, eid, title, text in ABSTRACTS},
            "mk_event_attendance": {f"EVA-{5401 + k}": {"id": f"EVA-{5401 + k}", "event_id": eid, "counted_as": "places",
                                                        "by_segment": [{"segment": seg, "registered": reg,
                                                                        "attended": att} for seg, reg, att in rows]}
                                    for k, (eid, rows) in enumerate(ATTENDANCE.items())},
            "mk_event_packs": {}}


def counts(d: dict) -> dict:
    return {"marketing events": len(d.get("mk_events", {}))}

"""Marketing, part 11: what is carried to another market and to an event, registered on the marketing app.

Localisation: the markets with their language variant, units, date format, glossary and barred terms and the claim
rules of each (`list_markets`, `get_market`), the localisation requests (`list_localisation_requests`), one request
with its source asset, the standing of each claim in the market, the glossary terms the source calls for, the barred
terms it holds, the figures in the market's units and the cautions (`get_localisation_request`) and the localised
drafts (`save_localised_draft`). Events: the events of the event calendar (`list_events`), one event with its session
abstract, the topics of its speakers by role, the parts a pack holds and the cautions (`get_event`), the attendance
counts of an event that has been held (`get_event_attendance`) and the event pack drafts (`save_event_pack`).

The source assets, the claims and the products are read from the other parts and not copied. Every conversion, count,
rate and match is done here, in code. Nothing here is published, sent or scheduled; no source asset, claim, market or
event record is changed.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_channels import MERGE_FIELD_ALLOWED
from ..seed_marketing_reach import PACK_PARTS
from .marketing_enablement import person_points, promise_points
from .marketing_launch import ids_of, words_found
from .marketing_shared import (NOTHING_SENT, Author, NeededText, claim_line, days_between, figure_words, figures_in,
                               flat, found, join, long_date, looked_for, named, normal, number_of, one,
                               other_merge_fields, pct1, plural, product_label, same_figure, shows_something,
                               text_check, upper, why_not)

KPA = re.compile(r"(?<![\w.-])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*kPa\b")
MERIDIA_DATE = re.compile(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
PART_WORDS = dict(PACK_PARTS)


# ------------------------------------------------------------------ localisation
def date_for(m: dict, iso: str) -> str:
    """A date in the market's date format."""
    day = date.fromisoformat(iso)
    month = m["months"][day.month - 1]
    return m["date_pattern"].format(d=day.day, b=month, B=month, Y=day.year)


def in_market_unit(m: dict, figure: dict) -> str | None:
    """A pressure in bar as the market writes it, or None where the market writes the figure as the source does."""
    if figure["unit"] != "bar" or m["units"]["pressure"] == "bar":
        return None
    return f"{figure['value'] * m['units']['one_bar_is']:,.0f} {m['units']['pressure']}"


def claim_rules_of(d: dict, mid: str) -> list[dict]:
    return sorted((x for x in d.get("mk_market_claim_rules", {}).values() if x["market_id"] == mid),
                  key=lambda x: x["id"])


def market_shown(d: dict, m: dict, today: str) -> dict:
    rules = claim_rules_of(d, m["id"])
    return {**m, "date_example": date_for(m, today), "claim_rules": rules,
            "claims_not_allowed": [x["claim_id"] for x in rules if x["rule"] == "not allowed"],
            "claims_with_a_local_wording": [x["claim_id"] for x in rules if x["rule"] == "local wording"],
            "sentence": f"{m['id']}, {m['name']}: {m['language']}; pressure in {m['units']['pressure']}, load in kg; a "
                        f"date as {date_for(m, today)}; {plural(len(m['glossary']), 'glossary term')}, "
                        f"{plural(len(m['barred_terms']), 'barred term')} and {plural(len(rules), 'claim rule')}."
                        + (" The market every source asset is written for." if m["source_market"] else "")}


def localisation_read(d: dict, r: dict, today: str) -> dict:
    """One localisation request: the source asset, the market, what happens to each claim of the source there, the
    glossary terms the source calls for, the barred terms it holds and the figures in the market's units."""
    a = d["mk_source_assets"][r["source_asset_id"]]
    m = d["mk_markets"][r["market_id"]]
    low = normal(a["text"])
    rules = {x["claim_id"]: x for x in claim_rules_of(d, m["id"])}
    claims, remove, wordings, figures = [], [], [], []
    for cid in a["claims"]:
        line, rule = claim_line(d, cid, today), rules.get(cid)
        figure = (d.get("mk_claims", {}).get(cid) or {}).get("figure")
        if not line["usable_today"]:
            what, why = "removed", f"{cid} is not usable today: {why_not(line)}. It is removed and noted (LCL-2)."
            remove.append({"claim_id": cid, "because": f"not usable today: {why_not(line)}"})
        elif rule and rule["rule"] == "not allowed":
            what = "removed"
            why = f"{cid} is not allowed in {m['name']} ({rule['id']}): {rule['why']} It is removed and noted (LCL-2)."
            remove.append({"claim_id": cid, "because": f"not allowed in {m['name']} ({rule['id']})"})
        elif rule and rule["rule"] == "local wording":
            what = "given in the local wording"
            why = (f"{cid} is given in {m['name']} in this wording, word for word ({rule['id']}): "
                   f"\"{rule['local_wording']}\" (LCL-2).")
            wordings.append({"claim_id": cid, "rule_id": rule["id"], "local_wording": rule["local_wording"]})
        else:
            what, why = "carried", None
        if what != "removed" and figure and in_market_unit(m, figure):
            figures.append({"claim_id": cid, "as_in_the_source": figure_words(figure["value"], figure["unit"]),
                            "in_the_market": in_market_unit(m, figure)})
        claims.append({"claim_id": cid, "text": line.get("text"), "standing": line["standing"],
                       "usable_today": line["usable_today"], "in_the_market": what, "why": why})
    terms = [g for g in m["glossary"] if words_found(low, [g["in_place_of"]])]
    barred = [b for b in m["barred_terms"] if words_found(low, [b["term"]])]
    approved = a["status"] == "approved"
    refused = []
    if not approved:
        refused.append(f"{a['id']} is {a['status']}; only an approved source asset is localised (LCL-6).")
    if m["source_market"]:
        refused.append(f"{a['id']} is written for {m['name']}; a draft is localised for another market (LCL-6).")
    cautions = list(refused) + [c["why"] for c in claims if c["why"]]
    cautions += [f"The source holds \"{b['term']}\", a term {m['name']} bars (LCL-1): {b['why']}"
                 + (f" {b['write_instead']}" if b["write_instead"] and b["write_instead"].endswith(".") else
                    f" Write \"{b['write_instead']}\"." if b["write_instead"] else "") for b in barred]
    cautions += [f"{f['as_in_the_source']} of {f['claim_id']} is written in {m['name']} as {f['in_the_market']} (LCL-3)."
                 for f in figures]
    substance = ([f"{x['claim_id']} removed: {x['because']}" for x in remove]
                 + [f"{x['claim_id']} given in the local wording \"{x['local_wording']}\"" for x in wordings]
                 + [f"{f['as_in_the_source']} of {f['claim_id']} given as {f['in_the_market']}" for f in figures])
    return {**r, "requested_by_named": named(d, r["requested_by"]),
            "source_asset": {k: a[k] for k in ("id", "title", "status", "product_id", "claims", "text")}
            | {"product": product_label(d, a["product_id"])},
            "market": {k: m[k] for k in ("id", "name", "language", "units", "date_format", "decimal_mark")}
            | {"date_example": date_for(m, today)},
            "claims": claims, "claims_to_remove": remove, "claims_with_a_local_wording": wordings,
            "claims_carried": [c["claim_id"] for c in claims if c["in_the_market"] != "removed"],
            "glossary_terms_to_use": terms, "barred_terms_in_the_source": barred,
            "barred_terms_of_the_market": m["barred_terms"], "figures_for_the_market": figures,
            "changes_of_substance": substance, "cautions": cautions, "can_be_localised": not refused,
            "not_localised_because": refused,
            "sentence": f"{r['id']}, {a['id']} for {m['name']}: "
                        + ("a draft can be localised. " if not refused else "no draft is localised. ")
                        + f"{plural(len(remove), 'claim')} to remove, {plural(len(terms), 'glossary term')} to use, "
                          f"{plural(len(barred), 'barred term')} in the source. "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class LocalisedBody(ForgivingModel):
    text: NeededText = Field(..., min_length=1, description="The localised text as written, in the market's language variant.")
    claims_removed: list[str] | str = Field(default_factory=list, description="The claims of the source asset removed "
                                            "for the market, by id, for example MCL-7210, as a list or separated by "
                                            "commas.")
    compliance_note: str = Field("", description="The compliance note: every change of substance, each claim removed "
                                                 "or given in a local wording by id, and each figure given in the "
                                                 "market's unit with the unit.")
    drafted_by: Author = Field("agent", description="Who or what wrote the draft.")


def localised_check(d: dict, read: dict, body: LocalisedBody, today: str) -> dict:
    """A localised draft against the market and the source asset (LCL-1 to LCL-5)."""
    a, m = read["source_asset"], d["mk_markets"][read["market_id"]]
    low, note = normal(body.text), normal(body.compliance_note)
    listed = ids_of(body.claims_removed)
    source_claims = [d["mk_claims"][cid] for cid in a["claims"] if cid in d.get("mk_claims", {})]
    to_remove = [x["claim_id"] for x in read["claims_to_remove"]]
    points = []
    for g in read["glossary_terms_to_use"]:
        if normal(g["term"]) not in low:
            points.append(f"The source holds \"{g['in_place_of']}\"; {m['name']} writes \"{g['term']}\", which is not in "
                          "the draft (LCL-1).")
        if words_found(low, [g["in_place_of"]]):
            points.append(f"\"{g['in_place_of']}\" is the source's term; {m['name']} writes \"{g['term']}\" (LCL-1).")
    for b in m["barred_terms"]:
        if words_found(low, [b["term"]]):
            points.append(f"\"{b['term']}\" is a term {m['name']} bars (LCL-1): {b['why']}")
    written = figures_in(body.text)
    for k in KPA.finditer(body.text):
        value = number_of(k.group(1), k.group(2))
        if m["units"]["pressure"] == "kPa":
            written.append({"as_written": k.group(0).strip(), "value": value / m["units"]["one_bar_is"], "unit": "bar"})
    brand = text_check(d, body.text, "blog post", a["product_id"], today)
    for c in source_claims:
        if c["id"] in to_remove:
            hit = next((p for p in c.get("phrases", []) if normal(p) in low), None) or \
                next((f["as_written"] for f in written if same_figure(c.get("figure"), f)), None)
            because = next(x["because"] for x in read["claims_to_remove"] if x["claim_id"] == c["id"])
            if hit:
                points.append(f"{c['id']} ({because}) is still in the draft: {hit} (LCL-2).")
            if c["id"] not in listed:
                points.append(f"{c['id']} is to be removed and is not in the list of claims removed (LCL-2).")
    for x in read["claims_with_a_local_wording"]:
        if normal(x["local_wording"]) not in low:
            points.append(f"{x['claim_id']} is given in {m['name']} as \"{x['local_wording']}\", word for word "
                          f"({x['rule_id']}); the draft does not hold it (LCL-2).")
    for f in figures_in(body.text):
        there = in_market_unit(m, f)
        if there:
            points.append(f"{f['as_written']} is written in bar; {m['name']} writes pressure in "
                          f"{m['units']['pressure']}: {there} (LCL-3).")
    if m["date_pattern"] != "{d} {b} {Y}":
        for found_date in dict.fromkeys(MERIDIA_DATE.findall(body.text) + ISO_DATE.findall(body.text)):
            points.append(f"\"{found_date}\" is not in the date format of {m['name']}: {m['date_format']}, for example "
                          f"{date_for(m, today)} (LCL-3).")
    for f in written:
        if not any(same_figure(c.get("figure"), f) for c in source_claims):
            points.append(f"{f['as_written']} is the figure of no claim of {a['id']} (LCL-4).")
    for s in brand["claims_stated"]:
        if s["claim_id"] not in a["claims"]:
            points.append(f"{s['claim_id']} is stated ({s['phrase_found']}) and is not a claim of {a['id']} (LCL-4).")
    if read["changes_of_substance"] and not note:
        points.append(f"The draft holds no compliance note; {plural(len(read['changes_of_substance']), 'change')} of "
                      "substance " + ("is" if len(read["changes_of_substance"]) == 1 else "are") + " to be listed (LCL-5).")
    elif read["changes_of_substance"]:
        for cid in to_remove + [x["claim_id"] for x in read["claims_with_a_local_wording"]]:
            if cid.lower() not in note:
                points.append(f"The compliance note does not name {cid} (LCL-5).")
        if read["figures_for_the_market"] and m["units"]["pressure"].lower() not in note:
            points.append(f"The compliance note does not say that a pressure is given in {m['units']['pressure']} "
                          "(LCL-5).")
    against = {"to_remove_found_and_not_listed": [c for c in to_remove if c not in listed],
               "listed_removed_and_not_to_remove": [c for c in listed if c not in to_remove]}
    return {"points": points, "nothing_to_correct": not points, "claims_removed": listed,
            "against_the_market": {"agrees": not any(against.values()), **against}}


# ------------------------------------------------------------------ events
def abstract_read(d: dict, e: dict, today: str) -> dict | None:
    """The session abstract of an event with the claims it states and the figures no usable claim holds."""
    a = next((x for x in sorted(d.get("mk_event_abstracts", {}).values(), key=lambda x: x["id"])
              if x["event_id"] == e["id"]), None)
    if a is None:
        return None
    brand = text_check(d, a["text"], "blog post", e["product_id"], today)
    stated = [{"claim_id": s["claim_id"], "phrase_found": s["phrase_found"], "standing": s["standing"],
               "usable_today": s["usable_today"]} for s in brand["claims_stated"]]
    return {**a, "claims_stated": stated, "claims_usable": [s["claim_id"] for s in stated if s["usable_today"]],
            "figures_no_claim_holds": brand["figures_not_held"], "holds_an_unsourced_claim": bool(brand["figures_not_held"])}


def attendance_of(d: dict, event_id: str):
    """The attendance counts held for an event, or None."""
    return next((x for x in d.get("mk_event_attendance", {}).values() if x["event_id"] == event_id), None)


def event_read(d: dict, e: dict, today: str) -> dict:
    held = e["on"] < today
    a = abstract_read(d, e, today)
    counted = attendance_of(d, e["id"]) is not None
    cautions = []
    if a:
        cautions += [f"{a['id']} states {f}, which no usable claim of the register holds; it is not carried into the "
                     "promotional copy (EPK-3)." for f in a["figures_no_claim_holds"]]
        cautions += [f"{a['id']} states {s['claim_id']} ({s['phrase_found']}), which is not usable today: {why_not(s)} "
                     "(EPK-3)." for s in a["claims_stated"] if not s["usable_today"]]
    return {**e, "product": product_label(d, e["product_id"]), "owner_named": named(d, e["owner"]),
            "status": "held" if held else "to come", "days_from_the_company_date": abs(days_between(today, e["on"])),
            "abstract": a, "attendance_counts_held": counted,
            "pack_parts": [{"part": key, "what": words} for key, words in PACK_PARTS],
            "merge_field_allowed": "{" + MERGE_FIELD_ALLOWED + "}", "cautions": cautions,
            "sentence": f"{e['id']}, {e['name']}: {e['format']}, "
                        + (f"held on {long_date(e['on'])}" if held else f"to be held on {long_date(e['on'])}")
                        + f", {e['length_minutes']} minutes. "
                        + ("Attendance counts are held. " if counted else "No attendance count is held. ")
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


def attendance_read(d: dict, e: dict) -> dict:
    rows = []
    for x in attendance_of(d, e["id"])["by_segment"]:
        rows.append({**x, "did_not_attend": x["registered"] - x["attended"],
                     "attendance_percent": pct1(x["attended"], x["registered"])})
    registered, attended = sum(x["registered"] for x in rows), sum(x["attended"] for x in rows)
    return {"event_id": e["id"], "event": e["name"], "held_on": e["on"], "counted_as": "places", "by_segment": rows,
            "registered": registered, "attended": attended, "did_not_attend": registered - attended,
            "attendance_percent": pct1(attended, registered),
            "sentence": f"{e['id']}, held on {long_date(e['on'])}: {registered:,} places registered, {attended:,} attended "
                        f"({pct1(attended, registered)}%) and {registered - attended:,} registered and did not attend. "
                        "The figures are counts by segment; no person and no company is listed (EPK-6)."}


class ShowItem(BaseModel):
    item: NeededText = Field(..., min_length=1, description="What happens in this part of the event.")
    minutes: int = Field(..., ge=1, le=1440, description="How many minutes it takes, 1 to 1440.")


class PackBody(ForgivingModel):
    outline: str = Field("", description="The outline of the session.")
    speaker_brief: str = Field("", description="The brief for the speakers, each shown by role.")
    run_of_show: list[ShowItem] = Field(default_factory=list, description="The run of show: the items in order, each "
                                        "with its minutes. The minutes add up to the length of the event.")
    promotional_copy: str = Field("", description="The promotional copy.")
    promotional_claim_ids: list[str] | str = Field(default_factory=list, description="The claims of the register the "
                                                   "promotional copy states, by id, for example MCL-7219.")
    follow_up_attended: str = Field("", description="The follow-up template for those who attended. A template, "
                                                    "addressed to a company; the only merge field is {company_name}.")
    follow_up_did_not_attend: str = Field("", description="The follow-up template for those who registered and did not "
                                                          "attend.")
    drafted_by: Author = Field("agent", description="Who or what wrote the pack.")


def pack_check(d: dict, e: dict, body: PackBody, today: str) -> dict:
    """An event pack against the event and the claims register (EPK-1 to EPK-5)."""
    show = " ".join(x.item for x in body.run_of_show)
    texts = {"outline": body.outline, "speaker_brief": body.speaker_brief, "run_of_show": show,
             "promotional_copy": body.promotional_copy, "follow_up_attended": body.follow_up_attended,
             "follow_up_did_not_attend": body.follow_up_did_not_attend}
    missing = [key for key, _ in PACK_PARTS if not shows_something(texts[key])]
    points = [f"The pack does not hold {PART_WORDS[key]} (EPK-1)." for key in missing]
    minutes = sum(x.minutes for x in body.run_of_show)
    if body.run_of_show and minutes != e["length_minutes"]:
        points.append(f"The run of show adds up to {plural(minutes, 'minute')}; the event is {e['length_minutes']} "
                      f"minutes, {abs(minutes - e['length_minutes'])} "
                      + ("over" if minutes > e["length_minutes"] else "short") + " (EPK-2).")
    named_claims = ids_of(body.promotional_claim_ids)
    if body.promotional_copy.strip():
        brand = text_check(d, body.promotional_copy, "blog post", e["product_id"], today)
        for s in brand["claims_stated"]:
            if not s["usable_today"]:
                points.append(f"The promotional copy states {s['claim_id']} ({s['phrase_found']}), which is not usable "
                              f"today: {why_not(s)} (EPK-3).")
            elif s["claim_id"] not in named_claims:
                points.append(f"The promotional copy states {s['claim_id']} ({s['phrase_found']}) and the pack does not "
                              "name it (EPK-3).")
        for f in brand["figures"]:
            if not f["held"]:
                points.append(f"The promotional copy states {f['as_written']}, which no usable claim of the register "
                              "holds (EPK-3).")
    for key, _ in PACK_PARTS:
        where = PART_WORDS[key][0].upper() + PART_WORDS[key][1:] + ": "
        points += person_points(d, texts[key], "EPK-4", where)
        fields = other_merge_fields(texts[key])
        if fields:
            points.append(f"{where}it merges {join(['{' + f + '}' for f in fields])}; the only merge field "
                          f"is {{{MERGE_FIELD_ALLOWED}}} and no field of a person is merged (EPK-4).")
        points += promise_points(d, texts[key], "EPK-5", where)
    return {"points": points, "nothing_to_correct": not points, "parts_held": [k for k, _ in PACK_PARTS if k not in missing],
            "parts_missing": missing, "run_of_show_minutes": minutes, "event_minutes": e["length_minutes"],
            "run_of_show_adds_up": minutes == e["length_minutes"], "promotional_claim_ids": named_claims}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def drafts(set_name: str, key: str) -> list:
        return d().get(set_name, {}).get(key, {}).get("drafts", [])

    def market_asked(ident: str) -> dict:
        for m in d().get("mk_markets", {}).values():
            if m["id"] == upper(ident) or flat(m["name"]) == flat(ident):
                return m
        names = ", ".join(f"{m['name']} ({m['id']})" for m in sorted(d().get("mk_markets", {}).values(),
                                                                     key=lambda m: m["id"]))
        raise HTTPException(404, f"No market named {ident}. The marketing system holds {names}. Nothing else was looked "
                                 "up and nothing was saved.")

    # -------------------------------------------------------------- localisation
    @reg(app, "get", "/markets", "list_markets", "List the markets with their language, units and glossary",
         "List the markets a source asset can be localised for, MKT-1 to MKT-3: Meridia, the market every source asset "
         "is written for; Ostrenia, which writes English its own way and pressure in kPa; and Calvaro, which writes "
         "Spanish. Each holds its language variant, the units it writes (pressure, load and length, with what one bar "
         "is in the market's unit), its date format in words with the company date written that way, its decimal "
         "mark, its glossary (each term to use with the source's term it replaces), the terms it bars with why and "
         "what to write instead, and its claim rules MKC-5701 to MKC-5703: a claim of the register that is not allowed "
         "in the market, or that is given there in a local wording. The glossary terms of every market are supplied "
         "here, word for word; none is to be made up (LCL-1). It reads only.")
    def list_markets():
        items = [market_shown(d(), m, today()) for m in sorted(d().get("mk_markets", {}).values(), key=lambda m: m["id"])]
        return found(items, "everything", "market")

    @reg(app, "get", "/markets/{market_id}", "get_market", "Get one market with its glossary and claim rules",
         "Read one market whole, by its id or its name: its language variant, whether it is the market the source "
         "assets are written for, the units it writes (pressure in bar or in kPa, with what one bar is; load in kg), "
         "its date format in words, the pattern and the company date written that way, the names of its months, its "
         "decimal mark, its glossary (the term to use and the source's term it replaces), its barred terms each with "
         "why and what to write instead, and its claim rules: for each, the claim of the register, whether it is not "
         "allowed or given in a local wording, the wording word for word and why. requests names the localisation "
         "requests for the market. A term is used as the glossary gives it and a barred term is not used (LCL-1); a "
         "claim not allowed is removed and noted (LCL-2). A market not held answers 404 with the markets named. It "
         "reads only.")
    def get_market(market_id: str = Path(..., description="The market's id or name, for example MKT-2 or Ostrenia.")):
        m = market_asked(market_id)
        return {**market_shown(d(), m, today()),
                "requests": [r["id"] for r in sorted(d().get("mk_localisation_requests", {}).values(),
                                                     key=lambda r: r["id"]) if r["market_id"] == m["id"]]}

    @reg(app, "get", "/localisation-requests", "list_localisation_requests", "List the localisation requests",
         "List the requests to localise a source asset for a market, LOC-5801 to LOC-5805: each with the source asset "
         "of the channels part (SAS-9701 to SAS-9705), the market, who asked and when, the date it is wanted by and, "
         "worked out in code: the claims of the source to remove (not allowed in the market, or not usable today, "
         "LCL-2), the claims given in a local wording, the glossary terms the source calls for, the barred terms the "
         "source holds, the figures to give in the market's unit, the number of cautions, whether a draft can be "
         "localised (only an approved source asset is, LCL-6) and how many drafts are saved. Filters, all optional: a "
         "market by id or name, a source asset, and whether a draft can be localised. It reads only.")
    def list_localisation_requests(market: str | None = Query(None, description="Only requests for this market, by id "
                                                                                "or name, for example Ostrenia."),
                                   source_asset_id: str | None = Query(None, description="Only requests for this source "
                                                                                         "asset, for example SAS-9701."),
                                   can_be_localised: bool | None = Query(None, description="true for the requests a "
                                                                         "draft can be localised for, false for the "
                                                                         "others.")):
        mid = market_asked(market)["id"] if market else None
        items = []
        for r in sorted(d().get("mk_localisation_requests", {}).values(), key=lambda r: r["id"]):
            if (mid and mid != r["market_id"]) or (source_asset_id and upper(source_asset_id) != r["source_asset_id"]):
                continue
            x = localisation_read(d(), r, today())
            if can_be_localised is not None and x["can_be_localised"] is not can_be_localised:
                continue
            items.append({**r, "market": x["market"]["name"], "source_asset_title": x["source_asset"]["title"],
                          "source_asset_status": x["source_asset"]["status"],
                          "claims_to_remove": [c["claim_id"] for c in x["claims_to_remove"]],
                          "claims_with_a_local_wording": [c["claim_id"] for c in x["claims_with_a_local_wording"]],
                          "glossary_terms_to_use": [g["term"] for g in x["glossary_terms_to_use"]],
                          "barred_terms_in_the_source": [b["term"] for b in x["barred_terms_in_the_source"]],
                          "figures_for_the_market": [f["in_the_market"] for f in x["figures_for_the_market"]],
                          "cautions": len(x["cautions"]), "can_be_localised": x["can_be_localised"],
                          "drafts_on_file": len(drafts("mk_localised_drafts", r["id"]))})
        return found(items, looked_for(market=market, source_asset=source_asset_id,
                                       can_be_localised=None if can_be_localised is None
                                       else str(can_be_localised).lower()), "localisation request")

    @reg(app, "get", "/localisation-requests/{request_id}", "get_localisation_request",
         "Get a localisation request with what the market asks of the source",
         "Read one localisation request whole: the source asset with its text as approved, its status, its product and "
         "its claims; the market with its language variant, units, date format and the company date written that way. "
         "claims gives each claim of the source with its standing today and what happens to it in the market: removed "
         "(not allowed there, or not usable today), given in the local wording, or carried, with a sentence. "
         "claims_to_remove, claims_with_a_local_wording and claims_carried list them. glossary_terms_to_use gives the "
         "glossary terms the source's own words call for (the term to use and the source's term), "
         "barred_terms_in_the_source the barred terms the source holds, and barred_terms_of_the_market every term the "
         "market bars. figures_for_the_market gives each pressure of a carried claim as the source writes it and as the "
         "market writes it, worked out in code (LCL-3). changes_of_substance lists what the compliance note must list "
         "(LCL-5). cautions are sentences; can_be_localised is false for a source asset that is not approved (LCL-6). "
         "Under drafts: every localised draft saved, oldest first. A request not held answers 404. It reads only.")
    def get_localisation_request(request_id: str = Path(..., description="The request's id, for example LOC-5801.")):
        r = one(d(), "mk_localisation_requests", "localisation request", request_id)
        return {**localisation_read(d(), r, today()), "drafts": drafts("mk_localised_drafts", r["id"])}

    @reg(app, "post", "/localisation-requests/{request_id}/drafts", "save_localised_draft",
         "Save a localised version of a source asset (draft)",
         "Save a localised text for one localisation request as a draft: the text in the market's language variant, the "
         "claims of the source removed for the market, by id, and the compliance note. A check worked out in code is "
         "kept beside it: a glossary term the source calls for that is not in the draft, the source's own term left "
         "in, and a term the market bars (LCL-1); a claim to remove that is still in the draft or is not listed as "
         "removed, and a local wording that is not in the draft word for word (LCL-2); a pressure written in bar where "
         "the market writes kPa, with the figure worked out, and a date not in the market's format (LCL-3); a claim or "
         "a figure that is not a claim of the source asset (LCL-4); and a compliance note that is missing or does not "
         "name a claim removed, a claim given in a local wording or the market's unit (LCL-5). against_the_market says "
         "whether the claims listed as removed are the ones to remove. This is a draft, kept with who wrote it, a time "
         "and a version number; nothing is published and the source asset is not changed (LCL-6). Refused with 409, and "
         "nothing saved, for a source asset that is not approved; 422 for a claim that is not the source asset's; 404 "
         "for a request not held.")
    def save_localised_draft(body: LocalisedBody, request_id: str = Path(..., description="The request's id, for "
                                                                         "example LOC-5801.")):
        r = one(d(), "mk_localisation_requests", "localisation request", request_id)
        read = localisation_read(d(), r, today())
        if not read["can_be_localised"]:
            raise HTTPException(409, " ".join(read["not_localised_because"]) + " Nothing was saved.")
        unknown = [c for c in ids_of(body.claims_removed) if c not in read["source_asset"]["claims"]]
        if unknown:
            raise HTTPException(422, f"Not a claim of {read['source_asset']['id']}: {', '.join(unknown)}. Its claims are "
                                     f"{', '.join(read['source_asset']['claims'])}. Nothing was saved.")
        check = localised_check(d(), read, body, today())
        holder = d().setdefault("mk_localised_drafts", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {
            "request_id": r["id"], "source_asset_id": r["source_asset_id"], "market_id": r["market_id"],
            "text": body.text, "claims_removed": check["claims_removed"], "compliance_note": body.compliance_note,
            "check": check,
            "market_when_saved": {"claims_to_remove": read["claims_to_remove"],
                                  "claims_with_a_local_wording": read["claims_with_a_local_wording"],
                                  "figures_for_the_market": read["figures_for_the_market"],
                                  "changes_of_substance": read["changes_of_substance"]}}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the localised draft for {r['id']} ({r['source_asset_id']} for "
                           f"{read['market']['name']}) is saved as a draft"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". Nothing is published and the source asset is not changed (LCL-6). " + NOTHING_SENT}

    # -------------------------------------------------------------- events
    @reg(app, "get", "/events", "list_events", "List the events of the event calendar",
         "List the events of the event calendar, EVN-5601 to EVN-5603: each with its name, its format (webinar or trade "
         "counter demonstration), its topic, its product, the date it was or is to be held, its length in minutes, its "
         "owner and, worked out in code for the company date: its status (held or to come), the days since or to it, "
         "whether attendance counts are held, the session abstract by id, whether the abstract holds a statement no "
         "claim of the register holds, the number of cautions and how many event packs are saved. A speaker is shown "
         "by role and no person is named (EPK-4). Filters, both optional: a status and a product. It reads only.")
    def list_events(status: str | None = Query(None, description="held or to come."),
                    product_id: str | None = Query(None, description="Only events about this product, for example "
                                                                     "PRD-1708.")):
        items = []
        for e in sorted(d().get("mk_events", {}).values(), key=lambda e: e["id"]):
            x = event_read(d(), e, today())
            if (status and flat(status) != x["status"]) or (product_id and upper(product_id) != e["product_id"]):
                continue
            items.append({k: x[k] for k in ("id", "name", "format", "topic", "product_id", "product", "on",
                                            "length_minutes", "owner", "status", "attendance_counts_held")}
                         | {"abstract_id": x["abstract"]["id"] if x["abstract"] else None,
                            "abstract_holds_an_unsourced_claim": bool(x["abstract"]
                                                                      and x["abstract"]["holds_an_unsourced_claim"]),
                            "cautions": len(x["cautions"]), "packs_on_file": len(drafts("mk_event_packs", e["id"]))})
        return found(items, looked_for(status=status, product=product_id), "event")

    @reg(app, "get", "/events/{event_id}", "get_event", "Get an event with its abstract, speaker topics and pack parts",
         "Read one event whole: its name, format, topic, product, the date it was or is to be held, its length in "
         "minutes, its owner and its status (held or to come). speaker_topics gives each speaker by role with the "
         "topic of the talk; no person is named. abstract gives the session abstract (ABS-5501 to ABS-5503) with its "
         "title and text, the claims of the register it states with the standing of each, and figures_no_claim_holds: "
         "a figure in the abstract that no usable claim holds, which is not carried into promotional copy (EPK-3). "
         "pack_parts names the six parts an event pack holds (EPK-1): the outline, the speaker brief, the run of show, "
         "the promotional copy and the two follow-up templates. merge_field_allowed is the only merge field of a "
         "follow-up template. cautions are sentences. Under packs: every event pack saved, oldest first. The run of "
         "show of a pack adds up to length_minutes (EPK-2). An event not held on the calendar answers 404 with the id "
         "written out. It reads only.")
    def get_event(event_id: str = Path(..., description="The event's id, for example EVN-5601.")):
        e = one(d(), "mk_events", "event", event_id)
        return {**event_read(d(), e, today()), "packs": drafts("mk_event_packs", e["id"])}

    @reg(app, "get", "/events/{event_id}/attendance", "get_event_attendance",
         "Get the attendance counts of an event that has been held",
         "Read the attendance counts of one event that has been held, counted as places: for each segment (facilities "
         "teams, housing providers, contractors) the places registered, the places attended, the places registered "
         "that did not attend and the attendance as a percentage to one decimal, with the totals and a sentence. The "
         "figures are counts by segment and nothing else: no person, no company and no contact detail is listed, and "
         "no list of those who attended can be read here (EPK-6). The counts are what a follow-up template for those "
         "who attended, and one for those who registered and did not attend, is written beside; a template is a "
         "draft and is sent by no one here. An event that is still to come, or holds no count, answers 404 with the "
         "reason. It reads only.")
    def get_event_attendance(event_id: str = Path(..., description="The event's id, for example EVN-5601.")):
        e = one(d(), "mk_events", "event", event_id)
        if attendance_of(d(), e["id"]) is None:
            x = event_read(d(), e, today())
            raise HTTPException(404, f"{e['id']}, {e['name']}, "
                                     + (f"is to be held on {long_date(e['on'])}; it" if x["status"] == "to come" else
                                        "has been held and")
                                     + " holds no attendance count. Nothing else was looked up and nothing was saved.")
        return attendance_read(d(), e)

    @reg(app, "post", "/events/{event_id}/packs", "save_event_pack", "Save an event pack (draft)",
         "Save an event pack for one event as a draft: the outline, the speaker brief, the run of show (items in order, "
         "each with its minutes), the promotional copy with the claims of the register it states, by id, and the two "
         "follow-up templates, for those who attended and for those who registered and did not attend. A check worked "
         "out in code is kept beside it: a part left out (EPK-1); a run of show whose minutes do not add up to the "
         "length of the event (EPK-2); a claim in the promotional copy that the pack does not name or that is not "
         "usable today, and a figure no usable claim holds (EPK-3); a person named, a contact detail or a merge field "
         "other than {company_name} in any part (EPK-4); and a word that promises a result (EPK-5). This is a draft, "
         "kept with who wrote it, a time and a version number; it holds minutes and no clock time or send date, "
         "nothing is sent or scheduled, no invitation or follow-up goes out and no event record is changed (EPK-6). "
         "Refused with 422, and nothing saved, for a claim the register does not hold or an item of more than 1440 "
         "minutes; 404 for an event not held on "
         "the calendar.")
    def save_event_pack(body: PackBody, event_id: str = Path(..., description="The event's id, for example EVN-5603.")):
        e = one(d(), "mk_events", "event", event_id)
        unknown = [c for c in ids_of(body.promotional_claim_ids) if c not in d().get("mk_claims", {})]
        if unknown:
            raise HTTPException(422, f"Not a claim of the register: {', '.join(unknown)}. Nothing was saved.")
        read = event_read(d(), e, today())
        check = pack_check(d(), e, body, today())
        holder = d().setdefault("mk_event_packs", {}).setdefault(e["id"], {"id": e["id"]})
        v = st.add_draft(holder, "drafts", {
            "event_id": e["id"], "outline": body.outline, "speaker_brief": body.speaker_brief,
            "run_of_show": [{"item": x.item, "minutes": x.minutes} for x in body.run_of_show],
            "promotional_copy": body.promotional_copy, "promotional_claim_ids": check["promotional_claim_ids"],
            "follow_up_attended": body.follow_up_attended, "follow_up_did_not_attend": body.follow_up_did_not_attend,
            "check": check, "cautions_when_saved": read["cautions"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": e["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the event pack for {e['id']} is saved as a draft, "
                           f"{len(check['parts_held'])} of {len(PACK_PARTS)} parts, the run of show "
                           f"{check['run_of_show_minutes']} of {e['length_minutes']} minutes"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". Nothing is sent or scheduled and no list of those who attended is made (EPK-6). "
                           + NOTHING_SENT}


__all__ = ["register", "market_shown", "localisation_read", "localised_check", "event_read", "attendance_read",
           "pack_check", "date_for", "in_market_unit"]

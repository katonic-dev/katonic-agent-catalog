"""Marketing, part 8: what goes out by channel, registered on the marketing app.

Paid media: the campaigns that buy advertising with their ad groups, pace and wasted spend (`list_paid_campaigns`), one
of them whole with every ad group, every search term, the negative terms and the cautions (`get_paid_campaign`) and the
review drafts (`save_paid_media_review`). Channel variants: the variant channels with their limits
(`list_variant_channels`), the source assets (`list_source_assets`), one source asset with the standing of its claims
and how it fits each channel it is wanted for (`get_source_asset`) and the variant set drafts
(`save_channel_variants`). Lifecycle email: the lifecycle stages with the suppression rules and the sequences on file
(`list_lifecycle_stages`), the sequence requests (`list_sequence_requests`), one request with its stage, its segment
and the consent it rests on, the sequences already written and the cautions (`get_sequence_request`) and the sequence
drafts (`save_email_sequence`).

The campaigns, the claims, the brand register and the segments are read from the other parts and not copied. Every sum,
rate, pace and count is done here, in code. Nothing here publishes, posts, schedules or sends anything; no bid, budget,
ad group, term, asset, sequence or consent record is changed.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_channels import (FEWEST_DAYS_APART, MERGE_FIELD_ALLOWED, MOST_EMAILS, PACE_BAND_PERCENT,
                                       PERSON_WORDS, UNSUBSCRIBE_SENTENCE, WASTED_FROM)
from .marketing_campaigns import each, lead_counts, usd
from .marketing_launch import ids_of, messaging_of, segment_line, words_found
from .marketing_shared import (NOTHING_SENT, Author, NeededText, claim_line, flat, found, join, length_of, long_date,
                               looked_for, named, normal, one, other_merge_fields, pct1, plural, product_label,
                               same_figure, text_check, upper, why_not)

NOTHING_CHANGED = "No bid, budget, ad group or term is changed (PDM-1). "


# ------------------------------------------------------------------ paid media
def paid_ids(d: dict) -> list[str]:
    return sorted({g["campaign_id"] for g in d.get("mk_ad_groups", {}).values()})


def paid_asked(d: dict, ident: str) -> dict:
    c = one(d, "mk_campaigns", "campaign", ident)
    if c["id"] not in paid_ids(d):
        raise HTTPException(404, f"{c['id']}, {c['name']}, holds no ad group; it buys no advertising on a search or a "
                                 f"social network. The campaigns that do are {', '.join(paid_ids(d))}. Nothing else was "
                                 "looked up and nothing was saved.")
    return c


def groups_of(d: dict, cid: str) -> list[dict]:
    return sorted((g for g in d.get("mk_ad_groups", {}).values() if g["campaign_id"] == cid), key=lambda g: g["id"])


def terms_of(d: dict, cid: str) -> list[dict]:
    return sorted((t for t in d.get("mk_search_terms", {}).values() if t["campaign_id"] == cid), key=lambda t: t["id"])


def negatives_of(d: dict, cid: str) -> list[dict]:
    return sorted((n for n in d.get("mk_negative_terms", {}).values() if n["campaign_id"] in (None, cid)),
                  key=lambda n: n["id"])


def negative_holding(d: dict, t: dict) -> dict | None:
    """The negative term whose phrase the search term holds, as whole words."""
    for n in negatives_of(d, t["campaign_id"]):
        if re.search(rf"(?<![\w-]){re.escape(n['phrase'].lower())}(?![\w-])", t["term"].lower()):
            return n
    return None


def term_read(d: dict, t: dict) -> dict:
    spend = round(sum(m["spend"] for m in t["monthly"]), 2)
    clicks = sum(m["clicks"] for m in t["monthly"])
    enquiries = sum(m["enquiries"] for m in t["monthly"])
    neg = negative_holding(d, t)
    wasted = not enquiries and spend >= WASTED_FROM
    standing = ("already on the negative list" if neg else "wasted spend" if wasted else
                "too little to say" if not enquiries else "brings enquiries")
    cost = each(spend, enquiries)
    months = f"{t['monthly'][0]['month']} to {t['monthly'][-1]['month']}" if len(t["monthly"]) > 1 else t["monthly"][0]["month"]
    sentence = (f"{t['id']}, \"{t['term']}\": {usd(spend)}, {plural(clicks, 'click')} and "
                f"{plural(enquiries, 'enquiry', 'enquiries')} in {months}"
                + (f"; cost for each enquiry {usd(cost)}." if cost is not None else "; no cost for each enquiry (PDM-5).")
                + (f" Wasted spend (PDM-2)." if wasted else "")
                + (f" Less than {usd(WASTED_FROM)} and no enquiry: too little to say (PDM-2)."
                   if not enquiries and not wasted else "")
                + (f" It holds the negative term \"{neg['phrase']}\" ({neg['id']}), added on {long_date(neg['added_on'])}; "
                   "it is not proposed again (PDM-3)." if neg else ""))
    return {**t, "spend": spend, "clicks": clicks, "enquiries": enquiries, "cost_per_enquiry": cost,
            "months_held": len(t["monthly"]), "wasted_spend": wasted,
            "on_the_negative_list": {"negative_term_id": neg["id"], "phrase": neg["phrase"], "added_on": neg["added_on"]}
            if neg else None, "negative_term_candidate": wasted and not neg, "standing": standing, "sentence": sentence}


def month_end(month: str) -> date:
    first = date(int(month[:4]), int(month[5:7]), 1)
    return (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def pace_of(c: dict, budget: float, spend: float) -> dict:
    """The spend against the budget planned to the end of the newest month the campaign holds figures for (PDM-4)."""
    starts, ends = date.fromisoformat(c["starts_on"]), date.fromisoformat(c["ends_on"])
    days = (ends - starts).days + 1
    newest = c["monthly"][-1]["month"]
    to = ends if c["status"] == "finished" else min(ends, month_end(newest))
    elapsed = (to - starts).days + 1
    planned = float((Decimal(str(budget)) * elapsed / days).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    percent = pct1(Decimal(str(spend)), Decimal(str(planned)))
    low, high = 100 - PACE_BAND_PERCENT, 100 + PACE_BAND_PERCENT
    if c["status"] == "finished":
        standing = "over budget" if spend > budget else "within budget"
        sentence = (f"finished: spent {usd(spend)} of a budget of {usd(budget)} ({percent}%)"
                    + (f", {usd(round(spend - budget, 2))} over." if spend > budget else "."))
    else:
        standing = "over pace" if percent > high else "under pace" if percent < low else "on pace"
        sentence = (f"{usd(spend)} spent against {usd(planned)} planned to {long_date(to.isoformat())} ({elapsed} of "
                    f"{days} days of a budget of {usd(budget)}): {percent}%, {standing}"
                    + (", exactly" if spend == planned else "") + ".")
    return {"budget": budget, "spend": spend, "planned_to_date": planned, "planned_to": to.isoformat(),
            "days_elapsed": elapsed, "days_in_the_campaign": days, "pace_percent": percent, "standing": standing,
            "over_by": round(spend - (budget if c["status"] == "finished" else planned), 2)
            if standing in ("over pace", "over budget") else 0.0,
            "sentence": sentence}


def paid_read(d: dict, c: dict) -> dict:
    """One campaign that buys advertising: its ad groups with their pace, its search terms with their standing, the
    wasted spend, the negative terms and the cautions."""
    terms = [term_read(d, t) for t in terms_of(d, c["id"])]
    groups = []
    for g in groups_of(d, c["id"]):
        spend = round(sum(m["spend"] for m in g["monthly"]), 2)
        enquiries = sum(m["enquiries"] for m in g["monthly"])
        mine = [t for t in terms if t["ad_group_id"] == g["id"]]
        pace = pace_of(c, g["budget"], spend)
        groups.append({**g, "spend": spend, "clicks": sum(m["clicks"] for m in g["monthly"]), "enquiries": enquiries,
                       "cost_per_enquiry": each(spend, enquiries), "pace": pace, "standing": pace["standing"],
                       "search_term_ids": [t["id"] for t in mine],
                       "wasted_spend": round(float(sum(t["spend"] for t in mine if t["wasted_spend"])), 2),
                       "sentence": f"{g['id']}, {g['name']}: {pace['sentence']} "
                                   f"{plural(enquiries, 'enquiry', 'enquiries')}."})
    spend = round(sum(g["spend"] for g in groups), 2)
    enquiries = sum(g["enquiries"] for g in groups)
    pace = pace_of(c, c["budget"], spend)
    wasted = [t for t in terms if t["wasted_spend"]]
    listed = [t["id"] for t in wasted if t["on_the_negative_list"]]
    candidates = [t["id"] for t in wasted if not t["on_the_negative_list"]]
    over = [g["id"] for g in groups if g["standing"] in ("over pace", "over budget")]
    under = [g["id"] for g in groups if g["standing"] == "under pace"]
    running = c["status"] == "running"
    cautions = []
    if running:
        cautions.append(f"{c['id']} is running to {long_date(c['ends_on'])}; its figures are not final (CPR-2).")
    for g in groups:
        if g["standing"] in ("over pace", "under pace", "over budget"):
            cautions.append(f"{g['id']}, {g['name']}: {g['pace']['sentence']}")
    if wasted:
        cautions.append(f"{plural(len(wasted), 'search term')} {'holds' if len(wasted) == 1 else 'hold'} "
                        f"{usd(sum(t['spend'] for t in wasted))} of spend and "
                        f"no enquiry (PDM-2): {', '.join(t['id'] for t in wasted)}."
                        + (f" Already on the negative list (PDM-3): {', '.join(listed)}." if listed else ""))
    counts = lead_counts(c)
    if counts["disagree"]:
        cautions.append(counts["sentence"][:-1] + "; both are given and neither is chosen (CPR-5).")
    network = groups[0]["network"]
    return {"id": c["id"], "name": c["name"], "channel": c["channel"], "network": network, "status": c["status"],
            "product_id": c["product_id"], "product": product_label(d, c["product_id"]), "owner": c["owner"],
            "owner_named": named(d, c["owner"]), "starts_on": c["starts_on"], "ends_on": c["ends_on"],
            "budget": c["budget"], "currency": "USD", "months_held": [m["month"] for m in c["monthly"]],
            "figures_final": not running, "spend": spend, "enquiries": enquiries,
            "cost_per_enquiry": each(spend, enquiries), "enquiry_counts": counts, "pace": pace, "ad_groups": groups,
            "ad_groups_over": over, "ad_groups_under": under,
            "ad_groups_on_pace": [g["id"] for g in groups if g["standing"] == "on pace"],
            "search_terms": terms,
            "wasted": {"from": WASTED_FROM, "term_ids": [t["id"] for t in wasted],
                       "spend": round(float(sum(t["spend"] for t in wasted)), 2), "already_on_the_negative_list": listed,
                       "negative_term_candidates": candidates,
                       "spend_of_the_candidates": round(float(sum(t["spend"] for t in wasted if not t["on_the_negative_list"])), 2)},
            "too_little_to_say": [t["id"] for t in terms if t["standing"] == "too little to say"],
            "negative_terms": [{**n, "added_by_named": named(d, n["added_by"]),
                                "set_on": n["campaign_id"] or "every search campaign"} for n in negatives_of(d, c["id"])]
            if terms else [],
            "cautions": cautions,
            "sentence": f"{c['id']}, {c['name']}, on {network}: {c['status']}. {pace['sentence'][0].upper()}"
                        f"{pace['sentence'][1:]} {plural(enquiries, 'enquiry', 'enquiries')}; "
                        + (f"{plural(len(wasted), 'search term')} with wasted spend, {usd(sum(t['spend'] for t in wasted))}"
                           if wasted else "no search term with wasted spend" if terms else "it holds no search term")
                        + ". " + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class ReviewBody(ForgivingModel):
    title: str = Field("", description="The review's title. May be empty.")
    text: NeededText = Field(..., min_length=1, description="The whole text of the review as written, each recommendation with "
                                                     "the figures it rests on.")
    wasted_term_ids: list[str] | str = Field(default_factory=list, description="The search terms the review names as "
                                             "wasted spend, by id, for example STM-9503, as a list or separated by commas.")
    negative_term_ids: list[str] | str = Field(default_factory=list, description="The search terms the review proposes "
                                               "as negative terms, by id, as a list or separated by commas.")
    ad_groups_over: list[str] | str = Field(default_factory=list, description="The ad groups the review names as over "
                                            "pace or over budget, by id, for example ADG-9405.")
    ad_groups_under: list[str] | str = Field(default_factory=list, description="The ad groups the review names as under "
                                             "pace, by id, for example ADG-9406.")
    drafted_by: Author = Field("agent", description="Who or what wrote the review.")


def review_against(read: dict, body: ReviewBody) -> dict:
    wasted, proposed = ids_of(body.wasted_term_ids), ids_of(body.negative_term_ids)
    over, under = ids_of(body.ad_groups_over), ids_of(body.ad_groups_under)
    w = read["wasted"]
    out = {"wasted_found_and_not_named": [t for t in w["term_ids"] if t not in wasted],
           "named_wasted_and_not_found": [t for t in wasted if t not in w["term_ids"]],
           "candidates_found_and_not_proposed": [t for t in w["negative_term_candidates"] if t not in proposed],
           "proposed_and_already_on_the_negative_list": [t for t in proposed if t in w["already_on_the_negative_list"]],
           "proposed_and_not_wasted": [t for t in proposed if t not in w["term_ids"]],
           "ad_groups_over_found_and_not_named": [g for g in read["ad_groups_over"] if g not in over],
           "ad_groups_named_over_and_not_found": [g for g in over if g not in read["ad_groups_over"]],
           "ad_groups_under_found_and_not_named": [g for g in read["ad_groups_under"] if g not in under],
           "ad_groups_named_under_and_not_found": [g for g in under if g not in read["ad_groups_under"]]}
    return {"agrees": not any(out.values()), **out}


# ------------------------------------------------------------------ channel variants
def variant_channel(d: dict, ident: str) -> dict:
    for v in d.get("mk_variant_channels", {}).values():
        if v["id"] == upper(ident) or flat(v["name"]) == flat(ident):
            return v
    names = ", ".join(f"{v['name']} ({v['id']})" for v in sorted(d.get("mk_variant_channels", {}).values(),
                                                                 key=lambda v: v["id"]))
    raise HTTPException(422, f"No variant channel named {ident}. Use one of: {names}. Nothing was saved.")


def channel_shown(v: dict) -> dict:
    requires = ["the address of the source's page"] if v["link_required"] else []
    bars = ([] if v["customer_may_be_named"] else ["a customer's name"]) + \
           ([] if v["competitor_claims_taken"] else ["a claim that names a competitor"]) + \
           ([] if v["link_required"] else ["a page address"])
    return {**v, "requires": requires, "does_not_allow": bars,
            "sentence": f"{v['id']}, {v['name']}: up to {v['limit']:,} {v['limit_unit']}; requires "
                        f"{join(requires) if requires else 'nothing more'}; "
                        + (f"does not allow {join(bars)}." if bars else "bars nothing more.")}


def page_url(d: dict, page: dict | None) -> str | None:
    if not page:
        return None
    domain = d.get("mk_brand_register", {}).get(page["domain_id"]) or {}
    return f"{domain.get('name')}{page['path']}"


def customer_name(d: dict, a: dict) -> str | None:
    return (d.get("sl_accounts", {}).get(a.get("customer_account_id") or "") or {}).get("name")


def fit_of(d: dict, a: dict, v: dict) -> dict:
    """How the source asset as written stands against one channel: its length against the limit and what the channel
    does not allow."""
    length = length_of(a["text"], v)
    points = []
    if not length["within"]:
        points.append(f"The source runs to {length['length']:,} {v['limit_unit']}; the limit of {v['name']} is "
                      f"{v['limit']:,}. A variant is cut down from it, not copied (VAR-5).")
    customer = customer_name(d, a)
    if customer and not v["customer_may_be_named"]:
        points.append(f"The source names a customer, {customer}; {v['name']} names none (VAR-4).")
    return {"channel_id": v["id"], "channel": v["name"], "limit": v["limit"], "limit_unit": v["limit_unit"],
            "source_length": length["length"], "source_fits_as_written": length["within"],
            "over_by": length["over_by"], "points": points}


def asset_read(d: dict, a: dict, today: str) -> dict:
    claims = [claim_line(d, cid, today) for cid in a["claims"]]
    piece = d.get("mk_content_library", {}).get(a.get("content_id") or "") or {}
    approved = a["status"] == "approved"
    wanted = [fit_of(d, a, d["mk_variant_channels"][vid]) for vid in a["channels_wanted"]]
    cautions = []
    if not approved:
        cautions.append(f"{a['id']} is {a['status']}; only an approved asset is a source (VAR-1).")
    for c in claims:
        if not c["usable_today"]:
            cautions.append(f"{c['claim_id']}, a claim of the source, is not usable today: {why_not(c)}. It is not "
                            "carried into a variant (VAR-3).")
    cautions += [p for f in wanted for p in f["points"]]
    return {**a, "url": page_url(d, a["page"]), "content_title": piece.get("title"),
            "content_published_on": piece.get("published_on"), "product": product_label(d, a["product_id"]),
            "customer_named": customer_name(d, a), "approved_by_named": named(d, a["approved_by"]) if a["approved_by"] else None,
            "words": len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.,-]*", a["text"])), "characters": len(a["text"]),
            "claims_read": claims, "claims_usable": [c["claim_id"] for c in claims if c["usable_today"]],
            "claims_not_usable": [{"claim_id": c["claim_id"], "standing": why_not(c)} for c in claims
                                  if not c["usable_today"]],
            "channels_wanted_read": wanted, "can_be_a_source": approved, "cautions": cautions,
            "sentence": f"{a['id']}, {a['title']}: {a['status']}"
                        + (f" on {long_date(a['approved_on'])}" if a["approved_on"] else "")
                        + f"; {len(a['claims']) - len([c for c in claims if not c['usable_today']])} of "
                          f"{plural(len(claims), 'claim')} usable; wanted for "
                        + join([f["channel"] for f in wanted]) + ". "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class VariantItem(BaseModel):
    channel: str = Field(..., min_length=1, description="The variant channel, by id or name, for example VSP-1 or "
                                                        "social network A post.")
    text: NeededText = Field(..., min_length=1, description="The variant as written.")


class VariantsBody(ForgivingModel):
    variants: list[VariantItem] = Field(..., min_length=1, description="The variants, one or more, each with its channel "
                                                                       "and its text.")
    note: str = Field("", description="A note for the reader on what was cut or left out and why. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the variants.")


def variant_check(d: dict, a: dict, v: dict, text: str, today: str) -> dict:
    """One variant against the source asset and its channel (VAR-2 to VAR-6)."""
    brand = text_check(d, text, "blog post", a["product_id"], today)
    low = normal(text)
    source_claims = [d["mk_claims"][cid] for cid in a["claims"] if cid in d.get("mk_claims", {})]
    points = []
    for s in brand["claims_stated"]:
        if s["claim_id"] not in a["claims"]:
            points.append(f"{s['claim_id']} is stated ({s['phrase_found']}) and is not a claim of {a['id']} (VAR-2).")
        elif not s["usable_today"]:
            points.append(f"{s['claim_id']} is stated ({s['phrase_found']}) and is not usable today: {why_not(s)} (VAR-3).")
    for f in brand["figures"]:
        holders = [c for c in source_claims if same_figure(c.get("figure"), f)]
        if not holders:
            points.append(f"{f['as_written']} is the figure of no claim of {a['id']} (VAR-2).")
        elif not any(claim_line(d, c["id"], today)["usable_today"] for c in holders):
            points.append(f"{f['as_written']} is the figure of {holders[0]['id']}, which is not usable today: "
                          f"{why_not(claim_line(d, holders[0]['id'], today))} (VAR-3).")
    url = page_url(d, a["page"])
    if v["link_required"] and (not url or url.lower() not in low):
        points.append(f"{v['name']} requires the address of the source's page"
                      + (f", {url}" if url else "") + "; it is not in the text (VAR-4).")
    if not v["link_required"] and re.search(r"\.example\b|https?://|www\.", low):
        points.append(f"{v['name']} holds no page address; one is in the text (VAR-4).")
    customer = customer_name(d, a)
    if customer and not v["customer_may_be_named"] and normal(customer) in low:
        points.append(f"{customer}, a customer, is named; {v['name']} names none (VAR-4).")
    if not v["competitor_claims_taken"]:
        rivals = [c["name"] for c in sorted(d.get("mk_competitors", {}).values(), key=lambda c: c["id"])
                  if normal(c["name"]) in low]
        if rivals:
            points.append(f"{join(rivals)}, a competitor, is named; {v['name']} takes no claim that names a competitor "
                          "(VAR-4).")
    length = length_of(text, v)
    if not length["within"]:
        points.append(length["sentence"][:-1] + " (VAR-5).")
    for b in brand["barred_words"]:
        points.append(f"\"{b['word']}\": {b['why']} ({b['rule']}, VAR-6).")
    if "!" in text:
        points.append("An exclamation mark is used; the brand guide uses none (BRW-1, VAR-6).")
    for x in brand["products_not_promoted_named"]:
        points.append(f"{x['product_id']} is not promoted ({x['rule']}, VAR-6); found: {x['name_found']}.")
    return {"channel_id": v["id"], "channel": v["name"], "length": length,
            "claims_stated": [s["claim_id"] for s in brand["claims_stated"]], "points": points,
            "nothing_to_correct": not points}


# ------------------------------------------------------------------ lifecycle email
def sequence_shown(d: dict, s: dict) -> dict:
    stage = d.get("mk_lifecycle_stages", {}).get(s["stage_id"]) or {}
    return {**s, "stage": stage.get("name"), "emails_held": len(s["emails"]), "subjects": [e["subject"] for e in s["emails"]]}


def request_read(d: dict, r: dict, today: str) -> dict:
    """One sequence request with its stage, its segment and the consent it rests on, the product's messaging, the
    sequences already written, the cautions and whether a sequence can be drafted."""
    stage = d.get("mk_lifecycle_stages", {}).get(r["stage_id"])
    seg = segment_line(d, r["segment_id"], today)
    sequences = sorted(d.get("mk_email_sequences", {}).values(), key=lambda s: s["id"])
    same = [s for s in sequences if s["stage_id"] == r["stage_id"] and s["segment_id"] == r["segment_id"]]
    in_use = [s for s in same if s["status"] == "in use"]
    to_read = [s for s in sequences if s["stage_id"] == r["stage_id"] and s not in in_use]
    who = named(d, r["requested_by"])
    cautions, refused = [], []
    if seg and seg["held"] and not seg["newsletter_use_allowed"]:
        refused.append(f"{r['segment_id']}'s consent basis does not allow email; no sequence is drafted for it and the "
                       f"request goes back to {who} (LSQ-2): {seg['consent_basis']}")
    for s in in_use:
        refused.append(f"{s['id']}, {s['name']}, is in use for the same stage and segment; the request repeats it and "
                       f"goes back to {who} (LSQ-4).")
    cautions += refused
    asked = [w for w in PERSON_WORDS if w in normal(r.get("note") or "")]
    if asked:
        cautions.append(f"The request asks for a person to be addressed ({join(asked)}); a sequence is addressed to the "
                        "companies of the segment, and no field of a person is merged (LSQ-1).")
    if r["emails_wanted"] > MOST_EMAILS:
        cautions.append(f"The request asks for {r['emails_wanted']} emails; a sequence holds at most {MOST_EMAILS} "
                        "(LSQ-3).")
    mess = messaging_of(d, r["product_id"], today)
    if mess and not mess["promoted"]:
        cautions.append(f"{r['product_id']} is not promoted (BRW-5).")
    can = not refused
    return {**r, "stage": stage, "segment": seg, "product": product_label(d, r["product_id"]), "messaging": mess,
            "requested_by_named": who, "most_emails": MOST_EMAILS, "fewest_days_apart": FEWEST_DAYS_APART,
            "sentence_every_email_carries": UNSUBSCRIBE_SENTENCE, "merge_field_allowed": "{" + MERGE_FIELD_ALLOWED + "}",
            "sequences_in_use_for_the_stage_and_segment": [sequence_shown(d, s) for s in in_use],
            "sequences_to_read_so_as_not_to_repeat": [sequence_shown(d, s) for s in to_read],
            "subjects_already_used": [e["subject"] for s in in_use + to_read for e in s["emails"]],
            "suppression_rules": sorted(d.get("mk_suppression_rules", {}).values(), key=lambda s: s["id"]),
            "cautions": cautions, "can_be_drafted": can, "not_drafted_because": refused,
            "sentence": f"{r['id']}, {stage['name'] if stage else r['stage_id']}, {r['segment_id']}: "
                        + ("a sequence can be drafted. " if can else "no sequence is drafted. ")
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class EmailItem(BaseModel):
    day: int = Field(..., ge=0, le=365, description="The days after a company enters the stage on which the email goes, "
                                                    "0 to 365; 0 is the day it enters. Not a date.")
    subject: NeededText = Field(..., min_length=1, description="The subject line.")
    body: NeededText = Field(..., min_length=1, description="The email as written. It is addressed to a company; the only merge "
                                                     "field is {company_name}.")
    why: str = Field("", description="Why this email is at this step. May be empty.")


class SequenceBody(ForgivingModel):
    name: str = Field("", description="The sequence's name. May be empty.")
    emails: list[EmailItem] = Field(..., min_length=1, description="The emails in order, each with its day, its subject "
                                                                   "and its body.")
    drafted_by: Author = Field("agent", description="Who or what wrote the sequence.")


def sequence_check(d: dict, read: dict, body: SequenceBody, today: str) -> dict:
    points = []
    emails = body.emails
    if len(emails) > MOST_EMAILS:
        points.append(f"The sequence holds {len(emails)} emails; at most {MOST_EMAILS} (LSQ-3).")
    for i, (a, b) in enumerate(zip(emails, emails[1:]), 2):
        if b.day < a.day:
            points.append(f"Email {i} is on day {b.day}, before email {i - 1} on day {a.day}; the emails go in order, each "
                          f"at least {FEWEST_DAYS_APART} days after the one before (LSQ-3).")
        elif b.day - a.day < FEWEST_DAYS_APART:
            points.append(f"Email {i} is on day {b.day}, {plural(b.day - a.day, 'day')} after email {i - 1} on day "
                          f"{a.day}; at least {FEWEST_DAYS_APART} (LSQ-3).")
    used = {flat(s): s for s in read["subjects_already_used"]}
    for i, e in enumerate(emails, 1):
        whole = f"{e.subject}\n{e.body}"
        if normal(UNSUBSCRIBE_SENTENCE) not in normal(e.body):
            points.append(f"Email {i} does not carry the sentence \"{UNSUBSCRIBE_SENTENCE}\" (LSQ-5).")
        fields = other_merge_fields(whole)
        if fields:
            points.append(f"Email {i} merges {join(['{' + f + '}' for f in fields])}; the only merge field is "
                          f"{{{MERGE_FIELD_ALLOWED}}} and no field of a person is merged (LSQ-1).")
        if flat(e.subject) in used:
            points.append(f"Email {i} uses the subject \"{used[flat(e.subject)]}\", which a sequence on file already uses "
                          "(LSQ-4).")
        brand = text_check(d, whole, "newsletter", read["product_id"], today)
        points += [f"Email {i}: {f.rstrip('.')} (LSQ-5)." for f in brand["findings"]]
        if "!" in whole:
            points.append(f"Email {i}: an exclamation mark is used; the brand guide uses none (BRW-1).")
    return {"points": points, "nothing_to_correct": not points, "emails": len(emails), "days": [e.day for e in emails]}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def drafts(set_name: str, key: str) -> list:
        return d().get(set_name, {}).get(key, {}).get("drafts", [])

    # -------------------------------------------------------------- paid media
    @reg(app, "get", "/paid-media", "list_paid_campaigns", "List the campaigns that buy advertising",
         "List the campaigns of the campaigns part that buy advertising on a search or a social network, CMP-7901, "
         "CMP-7906 and CMP-7910, each with its network (search network A or social network B, simulated and named by "
         "letter), status, budget and, worked out in code: its spend, its enquiries, the cost for each enquiry, its pace "
         "(the spend against the budget planned to the end of the newest month held, PDM-4) and standing (on pace, over "
         "pace, under pace; within budget or over budget once finished), the ad groups over and under, the number of "
         "search terms, the wasted spend (the spend of terms with USD 500.00 or more and no enquiry, PDM-2), the "
         "candidates for a negative term and how many review drafts are saved. Filters, all optional: a status and a "
         "network. An enquiry is a company that enquired, counted. It reads only.")
    def list_paid_campaigns(status: str | None = Query(None, description="finished or running."),
                            network: str | None = Query(None, description="search or social, or the network's name.")):
        items = []
        for cid in paid_ids(d()):
            x = paid_read(d(), d()["mk_campaigns"][cid])
            if status and flat(status) != x["status"]:
                continue
            if network and flat(network) not in (flat(x["network"]), flat(x["network"]).split()[0]):
                continue
            items.append({k: x[k] for k in ("id", "name", "network", "status", "product_id", "product", "budget", "spend",
                                            "enquiries", "cost_per_enquiry", "figures_final", "ad_groups_over",
                                            "ad_groups_under", "ad_groups_on_pace")}
                         | {"pace_percent": x["pace"]["pace_percent"], "standing": x["pace"]["standing"],
                            "ad_groups": len(x["ad_groups"]), "search_terms": len(x["search_terms"]),
                            "wasted_spend": x["wasted"]["spend"],
                            "negative_term_candidates": x["wasted"]["negative_term_candidates"],
                            "cautions": len(x["cautions"]), "reviews_on_file": len(drafts("mk_paid_media_reviews", cid))})
        return found(items, looked_for(status=status, network=network), "campaign that buys advertising")

    @reg(app, "get", "/paid-media/{campaign_id}", "get_paid_campaign",
         "Get a paid campaign with its ad groups, search terms and pace",
         "Read one campaign that buys advertising whole: its network, status, budget, the months it holds figures for, "
         "its spend, enquiries and cost for each enquiry, and its pace. Under ad_groups: each ad group (ADG-9401 to "
         "ADG-9408) with its budget, its figures by month, its spend, clicks and enquiries, and its pace with a sentence: "
         "for a running campaign the spend against the budget planned to the end of the newest month held, over pace "
         "above 110%, under pace below 90%, on pace between; for a finished one the spend against the budget, over "
         "budget or within (PDM-4). Under search_terms: each search term (STM-9501 to STM-9518) with its figures by "
         "month, its spend, clicks, enquiries and cost for each enquiry, and its standing: brings enquiries, wasted "
         "spend (USD 500.00 or more and no enquiry), too little to say (less, and no enquiry, PDM-2), or already on the "
         "negative list (PDM-3). wasted gives the terms with wasted spend, their spend, which are already on the "
         "negative list and which are candidates for a negative term. negative_terms gives the negative list that "
         "applies (NGT-9601 to NGT-9603). cautions are sentences: a running campaign whose figures are not final "
         "(CPR-2), an ad group off pace or over budget, and the wasted spend. Whether a term is about the product is a "
         "judgement and is not worked out here (PDM-6). Under reviews: every review draft saved, oldest first. A "
         "campaign with no ad group, or one not held, answers 404. It reads only.")
    def get_paid_campaign(campaign_id: str = Path(..., description="The campaign's id, for example CMP-7901.")):
        c = paid_asked(d(), campaign_id)
        return {**paid_read(d(), c), "reviews": drafts("mk_paid_media_reviews", c["id"])}

    @reg(app, "post", "/paid-media/{campaign_id}/reviews", "save_paid_media_review",
         "Save a paid media review of a campaign (draft)",
         "Save a review of one campaign that buys advertising as a draft: its text, the search terms it names as wasted "
         "spend, the search terms it proposes as negative terms, and the ad groups it names as over (over pace or over "
         "budget) and under pace. The figures as they stand when the review is saved are kept beside it, and "
         "against_the_figures says whether the review agrees with what the code found: wasted terms found and not "
         "named, terms named and not wasted, candidates not proposed, terms proposed that are already on the negative "
         "list (PDM-3) or are not wasted, and ad groups found over or under and not named, or named and not found. "
         "This is a draft, kept with who wrote it, a time and a version number. It is a recommendation: no bid, budget, "
         "ad group or term is changed, no negative term is added (PDM-1), and nothing is published, posted, scheduled "
         "or sent. Refused with 422, and nothing saved, for a search term or an ad group that is not the campaign's; "
         "404 for a campaign not held or with no ad group.")
    def save_paid_media_review(body: ReviewBody, campaign_id: str = Path(..., description="The campaign's id, for "
                                                                         "example CMP-7901.")):
        c = paid_asked(d(), campaign_id)
        read = paid_read(d(), c)
        terms = {t["id"] for t in read["search_terms"]}
        groups = {g["id"] for g in read["ad_groups"]}
        unknown = [t for t in ids_of(body.wasted_term_ids) + ids_of(body.negative_term_ids) if t not in terms]
        if unknown:
            raise HTTPException(422, f"Not a search term of {c['id']}: {', '.join(dict.fromkeys(unknown))}. Nothing was "
                                     "saved.")
        unknown = [g for g in ids_of(body.ad_groups_over) + ids_of(body.ad_groups_under) if g not in groups]
        if unknown:
            raise HTTPException(422, f"Not an ad group of {c['id']}: {', '.join(dict.fromkeys(unknown))}. Nothing was "
                                     "saved.")
        against = review_against(read, body)
        holder = d().setdefault("mk_paid_media_reviews", {}).setdefault(c["id"], {"id": c["id"]})
        v = st.add_draft(holder, "drafts", {
            "campaign_id": c["id"], "title": body.title, "text": body.text,
            "wasted_term_ids": ids_of(body.wasted_term_ids), "negative_term_ids": ids_of(body.negative_term_ids),
            "ad_groups_over": ids_of(body.ad_groups_over), "ad_groups_under": ids_of(body.ad_groups_under),
            "figures_when_saved": {"spend": read["spend"], "enquiries": read["enquiries"], "pace": read["pace"],
                                   "wasted": read["wasted"], "ad_groups_over": read["ad_groups_over"],
                                   "ad_groups_under": read["ad_groups_under"], "figures_final": read["figures_final"]},
            "against_the_figures": against, "cautions_when_saved": read["cautions"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": c["id"], "draft": v, "against_the_figures": against,
                "cautions": read["cautions"],
                "message": f"Version {v['version']} of the paid media review of {c['id']} is saved as a draft"
                           + (", and agrees with the figures" if against["agrees"] else
                              ", and does not agree with the figures") + ". " + NOTHING_CHANGED + NOTHING_SENT}

    # -------------------------------------------------------------- channel variants
    @reg(app, "get", "/variant-channels", "list_variant_channels", "List the variant channels with their limits",
         "List the channels a variant can be written for, VSP-1 to VSP-5: social network A post (280 characters), "
         "social network B post (700 characters), search network A advertisement (90 characters), email newsletter item "
         "(120 words) and trade press advertisement (120 words). Each holds its limit and the unit it is counted in, "
         "whether the address of the source's page is required, whether a customer may be named and whether a claim "
         "that names a competitor is taken, with requires and does_not_allow in words and a note. The networks are "
         "simulated and named by letter. A variant is counted in its channel's own unit (VAR-5). It reads only.")
    def list_variant_channels():
        items = [channel_shown(v) for v in sorted(d().get("mk_variant_channels", {}).values(), key=lambda v: v["id"])]
        return found(items, "everything", "variant channel")

    @reg(app, "get", "/source-assets", "list_source_assets", "List the source assets",
         "List the source assets a variant can be drafted from, SAS-9701 to SAS-9705: each with its title, the page it "
         "is published on, the piece of the content library it is, its product, its status (approved or awaiting "
         "approval), who approved it and when, the claims of the register it names with how many are usable today, "
         "the customer it names, the channels a variant is wanted for, its length in words and characters, the number "
         "of cautions and how many variant sets are saved for it. Only an approved asset is a source (VAR-1). Filters, "
         "all optional: a status, a product and a variant channel wanted. It reads only.")
    def list_source_assets(status: str | None = Query(None, description="approved or awaiting approval."),
                           product_id: str | None = Query(None, description="Only assets about this product, for example "
                                                                            "PRD-1705."),
                           channel: str | None = Query(None, description="Only assets wanted for this variant channel, "
                                                                         "by id or name, for example VSP-1.")):
        vid = variant_channel(d(), channel)["id"] if channel else None
        items = []
        for a in sorted(d().get("mk_source_assets", {}).values(), key=lambda a: a["id"]):
            if (status and flat(status) != a["status"]) or (product_id and upper(product_id) != a["product_id"]) or \
                    (vid and vid not in a["channels_wanted"]):
                continue
            x = asset_read(d(), a, today())
            items.append({k: x[k] for k in ("id", "title", "url", "content_id", "product_id", "product", "status",
                                            "approved_by", "approved_on", "claims", "claims_usable", "claims_not_usable",
                                            "customer_named", "channels_wanted", "words", "characters", "can_be_a_source")}
                         | {"cautions": len(x["cautions"]), "variant_sets_on_file": len(drafts("mk_variant_sets", a["id"]))})
        return found(items, looked_for(status=status, product=product_id, channel=channel), "source asset")

    @reg(app, "get", "/source-assets/{asset_id}", "get_source_asset",
         "Get a source asset with its claims and how it fits each channel",
         "Read one source asset whole: its title, its text as approved, the address of the page it is published on (a "
         "web domain of the brand register and a path), the piece of the content library it is, its product, its "
         "status, who approved it and when, and the customer it names. claims_read gives each claim it names with its "
         "standing on the company date; claims_usable and claims_not_usable say which may be carried into a variant "
         "(VAR-3). channels_wanted_read gives, for each channel a variant is wanted for, the limit, the length of the "
         "source in the channel's unit, whether the source fits as written and by how much it is over, and the points: "
         "a source longer than the limit, from which a variant is cut down and not copied (VAR-5), and a customer named "
         "where the channel names none (VAR-4). cautions are sentences: an asset that is not approved (VAR-1), a claim "
         "of the source that is not usable today, and the points of each channel. Under variant_sets: every variant "
         "set saved for the asset, oldest first. An asset not held answers 404 with the id written out. It reads only.")
    def get_source_asset(asset_id: str = Path(..., description="The source asset's id, for example SAS-9701.")):
        a = one(d(), "mk_source_assets", "source asset", asset_id)
        return {**asset_read(d(), a, today()), "variant_sets": drafts("mk_variant_sets", a["id"])}

    @reg(app, "post", "/source-assets/{asset_id}/variant-sets", "save_channel_variants",
         "Save a set of channel variants of a source asset (draft)",
         "Save a set of variants of one approved source asset as a draft: one or more variants, each with its variant "
         "channel (VSP-1 to VSP-5, by id or name) and its text, and a note. A check of each variant, worked out in "
         "code, is kept beside it: a claim or a figure that is not a claim of the source asset (VAR-2), a claim of the "
         "source that is not usable today (VAR-3), the address of the source's page missing where the channel requires "
         "it, a page address where the channel holds none, a customer or a competitor named where the channel takes "
         "none (VAR-4), a length over the channel's limit in its own unit (VAR-5), and a barred word, an exclamation "
         "mark or a product that is not promoted (VAR-6). channels_wanted_with_no_variant names the channels the asset "
         "is wanted for that the set leaves out. This is a draft, kept with who wrote it, a time and a version number; "
         "nothing is published, posted, queued, scheduled or sent, and the source asset is not changed. Refused with "
         "409, and nothing saved, for an asset that is not approved (VAR-1); 422 for a channel that is not a variant "
         "channel or is given twice; 404 for an asset not held.")
    def save_channel_variants(body: VariantsBody, asset_id: str = Path(..., description="The source asset's id, for "
                                                                       "example SAS-9701.")):
        a = one(d(), "mk_source_assets", "source asset", asset_id)
        if a["status"] != "approved":
            raise HTTPException(409, f"{a['id']} is {a['status']}; only an approved asset is a source (VAR-1). Nothing "
                                     "was saved.")
        checked = []
        for item in body.variants:
            v = variant_channel(d(), item.channel)
            if v["id"] in [x["channel_id"] for x in checked]:
                raise HTTPException(422, f"Given twice: {v['name']} ({v['id']}). A set holds one variant for each channel. "
                                         "Nothing was saved.")
            checked.append({"channel_id": v["id"], "channel": v["name"], "text": item.text,
                            "check": variant_check(d(), a, v, item.text, today())})
        points = [f"{x['channel_id']}: {p}" for x in checked for p in x["check"]["points"]]
        left = [vid for vid in a["channels_wanted"] if vid not in [x["channel_id"] for x in checked]]
        check = {"points": points, "nothing_to_correct": not points, "channels_wanted_with_no_variant": left}
        read = asset_read(d(), a, today())
        holder = d().setdefault("mk_variant_sets", {}).setdefault(a["id"], {"id": a["id"]})
        v = st.add_draft(holder, "drafts", {"source_asset_id": a["id"], "variants": checked, "note": body.note,
                                            "check": check,
                                            "source_when_saved": {"claims_usable": read["claims_usable"],
                                                                  "claims_not_usable": read["claims_not_usable"]}},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "id": a["id"], "draft": v, "check": check,
                "message": f"Version {v['version']} of the variants of {a['id']} is saved as a draft, "
                           f"{plural(len(checked), 'variant')}"
                           + (f", with {plural(len(points), 'point')} to correct" if points else "")
                           + ". The source asset is not changed. " + NOTHING_SENT}

    # -------------------------------------------------------------- lifecycle email
    @reg(app, "get", "/lifecycle-stages", "list_lifecycle_stages",
         "List the lifecycle stages with the suppression rules and the sequences on file",
         "List the lifecycle stages of customer companies, LCS-1 to LCS-5 (new trade account, first order placed, "
         "active account, lapsed account, maintenance plan renewal due), each with the rule by which a company enters "
         "it and the rule by which it leaves, and the email sequences on file for it (ESQ-9901 to ESQ-9903) with their "
         "segment, status (in use or retired) and the day and subject of each email. suppression_rules gives SUP-1 to "
         "SUP-4, which the sending system applies outside the marketing system: no consent, emails stopped, an open "
         "complaint or support case, and one sequence at a time. limits gives the most emails in a sequence (4), the "
         "fewest days between two emails (3), the sentence every email carries and the only merge field, "
         "{company_name} (LSQ-1, LSQ-3, LSQ-5). A stage is of companies; no person is held. It reads only.")
    def list_lifecycle_stages():
        sequences = sorted(d().get("mk_email_sequences", {}).values(), key=lambda s: s["id"])
        items = [{**s, "sequences_on_file": [sequence_shown(d(), q) for q in sequences if q["stage_id"] == s["id"]]}
                 for s in sorted(d().get("mk_lifecycle_stages", {}).values(), key=lambda s: s["id"])]
        return found(items, "everything", "lifecycle stage",
                     suppression_rules=sorted(d().get("mk_suppression_rules", {}).values(), key=lambda s: s["id"]),
                     limits={"most_emails": MOST_EMAILS, "fewest_days_apart": FEWEST_DAYS_APART,
                             "sentence_every_email_carries": UNSUBSCRIBE_SENTENCE,
                             "merge_field_allowed": "{" + MERGE_FIELD_ALLOWED + "}"})

    @reg(app, "get", "/sequence-requests", "list_sequence_requests", "List the email sequence requests",
         "List the requests for a lifecycle email sequence, SQR-9801 to SQR-9806: each with its lifecycle stage, its "
         "segment of the audience part, its goal, its product, the number of emails asked for, who asked and when, the "
         "date it is wanted by and, worked out in code: whether the segment's consent basis allows email, the "
         "sequences in use for the same stage and segment, the number of cautions, whether a sequence can be drafted "
         "and how many sequence drafts are saved. A request for a segment with no consent to email (LSQ-2), or one that "
         "repeats a sequence in use (LSQ-4), cannot be drafted. Filters, all optional: a stage, a segment and whether "
         "it can be drafted. It reads only.")
    def list_sequence_requests(stage_id: str | None = Query(None, description="Only requests for this stage, for example "
                                                                              "LCS-1."),
                               segment_id: str | None = Query(None, description="Only requests for this segment, for "
                                                                                "example SEG-8101."),
                               can_be_drafted: bool | None = Query(None, description="true for the requests a sequence "
                                                                                    "can be drafted for, false for the "
                                                                                    "others.")):
        items = []
        for r in sorted(d().get("mk_sequence_requests", {}).values(), key=lambda r: r["id"]):
            if (stage_id and upper(stage_id) != r["stage_id"]) or (segment_id and upper(segment_id) != r["segment_id"]):
                continue
            x = request_read(d(), r, today())
            if can_be_drafted is not None and x["can_be_drafted"] is not can_be_drafted:
                continue
            items.append({**r, "stage": x["stage"]["name"], "segment": x["segment"]["name"], "product": x["product"],
                          "email_use_allowed": x["segment"]["newsletter_use_allowed"],
                          "sequences_in_use_for_the_stage_and_segment":
                              [s["id"] for s in x["sequences_in_use_for_the_stage_and_segment"]],
                          "cautions": len(x["cautions"]), "can_be_drafted": x["can_be_drafted"],
                          "drafts_on_file": len(drafts("mk_sequence_drafts", r["id"]))})
        return found(items, looked_for(stage=stage_id, segment=segment_id,
                                       can_be_drafted=None if can_be_drafted is None else str(can_be_drafted).lower()),
                     "sequence request")

    @reg(app, "get", "/sequence-requests/{request_id}", "get_sequence_request",
         "Get an email sequence request with its stage, segment and consent",
         "Read one request for a lifecycle email sequence whole: its goal, product, the emails asked for and any note; "
         "the lifecycle stage with the rules by which a company enters and leaves it; the segment as the audience part "
         "holds it, with its size in the newest month, its consent basis and whether that allows email; the product's "
         "messaging with the claims usable today and those that are not; the sequences in use for the same stage and "
         "segment; the sequences to read so as not to repeat them (a retired sequence, and a sequence for the same "
         "stage and another segment) with subjects_already_used; the suppression rules SUP-1 to SUP-4; and the limits: "
         "at most 4 emails, at least 3 days apart, the sentence every email carries and the only merge field. cautions "
         "are sentences: a segment whose consent basis does not allow email (LSQ-2), a sequence in use that the request "
         "repeats (LSQ-4), a request that asks for a person to be addressed (LSQ-1) and one that asks for more than 4 "
         "emails (LSQ-3). can_be_drafted is false for the first two. Under drafts: every sequence draft saved for the "
         "request, oldest first. A request not held answers 404 with the id written out. It reads only.")
    def get_sequence_request(request_id: str = Path(..., description="The request's id, for example SQR-9801.")):
        r = one(d(), "mk_sequence_requests", "sequence request", request_id)
        return {**request_read(d(), r, today()), "drafts": drafts("mk_sequence_drafts", r["id"])}

    @reg(app, "post", "/sequence-requests/{request_id}/sequences", "save_email_sequence",
         "Save a lifecycle email sequence for a request (draft)",
         "Save an email sequence for one sequence request as a draft: its emails in order, each with the days after a "
         "company enters the stage, a subject, a body and why it is at that step. A check worked out in code is kept "
         "beside it: more than 4 emails, emails out of order or fewer than 3 days apart (LSQ-3), an email without the "
         "sentence every email carries (LSQ-5), a merge field other than {company_name} (LSQ-1), a subject a sequence on file "
         "already uses (LSQ-4), and the points of the brand part's text check on each email: a claim that is not "
         "usable today, a figure no usable claim holds, a barred word and a product that is not promoted (LSQ-5). The "
         "consent basis of the segment as it stands when the sequence is saved is kept too. This is a draft, kept with "
         "who wrote it, a time and a version number; it holds days and no date, nothing is sent or scheduled, no list "
         "of companies is made and no consent record is changed (LSQ-6). Refused with 409, and nothing saved, for a "
         "segment whose consent basis does not allow email (LSQ-2) and for a request that repeats a sequence in use "
         "(LSQ-4); 422 for a day after day 365; 404 for a request not held.")
    def save_email_sequence(body: SequenceBody, request_id: str = Path(..., description="The request's id, for example "
                                                                       "SQR-9801.")):
        r = one(d(), "mk_sequence_requests", "sequence request", request_id)
        read = request_read(d(), r, today())
        if not read["can_be_drafted"]:
            raise HTTPException(409, " ".join(read["not_drafted_because"]) + " Nothing was saved.")
        check = sequence_check(d(), read, body, today())
        holder = d().setdefault("mk_sequence_drafts", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {
            "request_id": r["id"], "stage_id": r["stage_id"], "segment_id": r["segment_id"], "name": body.name,
            "emails": [{"step": i, "day": e.day, "subject": e.subject, "body": e.body, "why": e.why}
                       for i, e in enumerate(body.emails, 1)],
            "check": check,
            "consent_when_saved": {"segment_id": r["segment_id"], "consent_basis": read["segment"]["consent_basis"],
                                   "email_use_allowed": read["segment"]["newsletter_use_allowed"]},
            "cautions_when_saved": read["cautions"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the sequence for {r['id']} is saved as a draft, "
                           f"{plural(len(body.emails), 'email')}"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". Nothing is sent or scheduled and no list of companies is made (LSQ-6). " + NOTHING_SENT}


__all__ = ["register", "paid_read", "term_read", "pace_of", "review_against", "asset_read", "variant_check", "request_read",
           "sequence_check"]

"""Marketing, part 6: what is checked, briefed and packed before a launch, registered on the marketing app.

The draft assets waiting for a check, each with the check worked out against the brand guide and the pre-launch rules
(`list_draft_assets`, `get_draft_asset`) and the check drafts written for one (`save_asset_check`); the campaign
requests, each with the brief template, its inputs, the segment, the product messaging, the past campaigns and the
cautions (`list_campaign_requests`, `get_campaign_request`) and the brief drafts written from one
(`save_campaign_brief`); the launches, each with its facts and their standing, its segments, the date its messaging
pack is due and the cautions (`list_launches`, `get_launch`) and the messaging pack drafts (`save_messaging_pack`).
The claims, the segments and the campaigns are read from the other parts and not copied. Every match and every count
of days is done here, in code. Nothing here approves, publishes, posts, schedules or sends anything, and no asset,
request, launch or fact is changed.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_campaigns import EXTRA_CHANNELS
from ..seed_marketing_launch import INPUT_WORDS, MARKETS, PACK_DUE_DAYS, REQUIRED_INPUTS, USE_NEEDED
from .marketing_audience import segment_read
from .marketing_campaigns import campaign_read, usd
from .marketing_shared import (NOTHING_SENT, Author, NeededText, claim_line, days_between, figures_in, flat, found,
                               long_date, looked_for, named, normal, one, plural, product_label, same_figure, source_of,
                               text_check, upper, why_not, yes_or_no)

RULE_PREFIXES = ("BRW", "PLC", "CBR", "LNC")


def rule_key(rid: str):
    prefix, _, number = rid.partition("-")
    return (RULE_PREFIXES.index(prefix) if prefix in RULE_PREFIXES else 99, int(number or 0))


def ids_of(value) -> list[str]:
    """Ids sent as a list or as one string separated by commas, upper case, in the order sent, each once."""
    parts = value.split(",") if isinstance(value, str) else list(value or [])
    out = []
    for p in parts:
        p = upper(p)
        if p and p not in out:
            out.append(p)
    return out


def words_found(low: str, words: list) -> list[str]:
    return [w for w in words if re.search(rf"(?<![\w-]){re.escape(w.lower())}(?![\w-])", low)]


# ------------------------------------------------------------------ the pre-launch check
def asset_check(d: dict, a: dict, today: str) -> dict:
    """The check of one draft asset: the brand guide's text check, each point with the rule it falls under, the voice
    rules the text check does not read (an exclamation mark, the company's name in capitals) and the rules PLC-2 to
    PLC-6."""
    brand = text_check(d, a["text"], a["channel"], a["product_id"], today)
    under = (["BRW-7" for s in brand["claims_stated"] if not s["usable_today"]]
             + ["BRW-6" for f in brand["figures"] if not f["held"]]
             + [b["rule"] for b in brand["barred_words"]]
             + ["BRW-5" for _ in brand["products_not_promoted_named"]]
             + [None for _ in brand["claims_of_another_product"]]
             + ([] if brand["length"]["within"] else ["BRW-10"]))
    findings = [{"rule": r, "sentence": s} for r, s in zip(under, brand["findings"])]
    text, low = a["text"], normal(a["text"])
    if "!" in text:
        findings.append({"rule": "BRW-1", "sentence": "An exclamation mark is used; the brand guide uses none (BRW-1)."})
    if re.search(r"\bTARNWELL\b", text):
        findings.append({"rule": "BRW-2", "sentence": "TARNWELL is written in capitals in running text (BRW-2)."})
    rules = d.get("mk_rules", {})
    units = {f["unit"] for f in brand["figures"]}
    load, pressure = rules.get("PLC-2", {}), rules.get("PLC-3", {})
    if load and load["when_unit"] in units and normal(load["sentence"]) not in low:
        findings.append({"rule": "PLC-2", "sentence": "A load in kg is stated and the load sentence is not in the text "
                                                      f"(PLC-2): \"{load['sentence']}\""})
    if (pressure and flat(a["market"]) == flat(pressure["market"]) and pressure["when_unit"] in units
            and normal(pressure["sentence"]) not in low):
        findings.append({"rule": "PLC-3", "sentence": f"The asset is for {a['market']}, a pressure in bar is stated and "
                                                      f"the pressure sentence is not in the text (PLC-3): "
                                                      f"\"{pressure['sentence']}\""})
    for rid, why in (("PLC-4", "no certificate for drinking water is held"), ("PLC-5", "no fire test is on file"),
                     ("PLC-6", "a word the pre-launch rules bar of a product")):
        for w in words_found(low, rules.get(rid, {}).get("words", [])):
            findings.append({"rule": rid, "sentence": f"\"{w}\": {why} ({rid})."})
    broken = sorted({f["rule"] for f in findings if f["rule"]}, key=rule_key)
    return {"brand_guide": brand, "findings": findings, "rules_broken": broken, "points": len(findings),
            "nothing_to_correct": not findings,
            "sentence": (f"{a['id']}: nothing to correct against the brand guide and the pre-launch rules." if not findings
                         else f"{a['id']}: {plural(len(findings), 'point')} to correct; rules broken: "
                              f"{', '.join(broken) or 'none named'}.")
            + " The check approves nothing (PLC-1)."}


class AssetCheckBody(ForgivingModel):
    verdict: Literal["nothing to correct", "points to correct"] = Field(
        ..., description="The verdict of the check as written: nothing to correct, or points to correct.")
    rules_broken: list[str] | str = Field(default_factory=list, description="The ids of the rules the check as written "
                                          "says the asset breaks, for example BRW-3 and PLC-2, as a list or separated "
                                          "by commas. Empty when the verdict is nothing to correct.")
    text: NeededText = Field(..., min_length=1, description="The whole text of the check as written, each point with its rule.")
    drafted_by: Author = Field("agent", description="Who or what wrote the check.")


# ------------------------------------------------------------------ the campaign requests
def segment_line(d: dict, sid: str | None, today: str) -> dict | None:
    if not sid:
        return None
    s = d.get("mk_audience_segments", {}).get(sid)
    if s is None:
        return {"id": sid, "held": False, "uses_allowed": [], "sentence": f"{sid} is not a segment the audience part holds."}
    r = segment_read(d, s, today)
    return {"id": sid, "held": True, "name": s["name"], "definition": s["definition"],
            "profiles_newest_month": r["size_newest"]["shown"], "month": s["size_by_month"][-1]["month"],
            "consent_basis": s["consent_basis"], "uses_allowed": list(s["uses_allowed"]),
            "advertising_use_allowed": r["advertising_use_allowed"], "newsletter_use_allowed": r["newsletter_use_allowed"],
            "marketing_use_allowed": bool(s["uses_allowed"]), "cautions": r["cautions"]}


def messaging_of(d: dict, pid: str | None, today: str) -> dict | None:
    mess = next((m for m in d.get("mk_product_messaging", {}).values() if m["product_id"] == pid), None)
    if mess is None:
        return None
    points = [{**p, **{k: v for k, v in claim_line(d, p["claim_id"], today).items() if k in ("standing", "usable_today")}}
              for p in mess["proof_points"]]
    return {"messaging_id": mess["id"], "promoted": mess["promoted"], "audience": mess["audience"],
            "problem": mess["problem"], "proof_points": points,
            "claims_usable": [p["claim_id"] for p in points if p["usable_today"]],
            "claims_not_usable": [{"claim_id": p["claim_id"], "standing": why_not(p)} for p in points
                                  if not p["usable_today"]]}


def past_campaign(d: dict, c: dict, today: str) -> dict:
    x = campaign_read(d, c, today)
    w = x["worked_out"]
    return {"campaign_id": c["id"], "name": c["name"], "channel": c["channel"], "product_id": c["product_id"],
            "status": c["status"], "budget": c["budget"], "spend_total": w["spend_total"], "leads_total": w["leads_total"],
            "cost_per_lead": w["cost_per_lead"], "figures_final": w["figures_final"], "cautions": x["cautions"]}


def channels_held(d: dict) -> list[str]:
    return [c["name"] for c in sorted(d.get("mk_channels", {}).values(), key=lambda c: c["id"])] + list(EXTRA_CHANNELS)


def request_read(d: dict, r: dict, today: str) -> dict:
    """One campaign request with everything a brief is written from, and whether a brief can be written."""
    missing = [k for k in REQUIRED_INPUTS if r.get(k) in (None, "")]
    asker = named(d, r["requested_by"])
    seg = segment_line(d, r.get("segment_id"), today)
    mess = messaging_of(d, r.get("product_id"), today)
    with_figures = [c for c in sorted(d.get("mk_campaigns", {}).values(), key=lambda c: c["id"]) if c["monthly"]]
    same_product = [past_campaign(d, c, today) for c in with_figures if c["product_id"] == r.get("product_id")]
    same_channel = [past_campaign(d, c, today) for c in with_figures
                    if r.get("channel") and flat(c["channel"]) == flat(r["channel"]) and c["product_id"] != r.get("product_id")]
    cautions, refused = [], []
    for k in missing:
        line = f"{r['id']} holds no {INPUT_WORDS[k][4:]}; no brief is written until the requester, {asker}, gives it (CBR-2)."
        cautions.append(line)
        refused.append(line)
    if mess is not None and not mess["promoted"]:
        line = f"{r['product_id']} is not promoted; no brief is written for it (CBR-4)."
        cautions.append(line)
        refused.append(line)
    need = USE_NEEDED.get(flat(r.get("channel") or ""))
    if seg and seg["held"] and need and need not in seg["uses_allowed"]:
        cautions.append(f"{seg['id']}'s consent basis does not allow {need} use, which the channel {r['channel']} needs "
                        f"(CBR-6): {seg['consent_basis']}")
    if seg and not seg["held"]:
        cautions.append(seg["sentence"])
    if r.get("target_asked_for"):
        cautions.append(f"The request asks for a target ({r['target_asked_for']}); a brief holds no target and no promised "
                        "result (CBR-3).")
    can = not refused
    return {**r, "product": product_label(d, r.get("product_id")), "requested_by_named": asker,
            "days_to_wanted_by": days_between(today, r["wanted_by"]),
            "template": d.get("mk_brief_templates", {}).get(r["template_id"]), "inputs_missing": missing,
            "segment": seg, "use_the_channel_needs": need, "messaging": mess,
            "past_campaigns": {"same_product": same_product, "same_channel_other_products": same_channel},
            "cautions": cautions, "can_be_briefed": can, "not_briefed_because": refused,
            "sentence": f"{r['id']}, {product_label(d, r.get('product_id'))}, {r.get('channel') or 'no channel'}, "
                        + (f"budget {usd(r['budget'])}" if r.get("budget") is not None else "no budget")
                        + ": " + ("a brief can be written" if can else "no brief is written") + ". "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class BriefBody(ForgivingModel):
    title: str = Field("", description="The brief's title. May be empty.")
    key_messages: list[NeededText] = Field(..., min_length=1, description="One to three key messages, each resting on a claim "
                                                                   "of the register that is usable today.")
    claim_ids: list[str] | str = Field(default_factory=list, description="The claims the key messages rest on, by id, "
                                       "for example MCL-7211, as a list or separated by commas.")
    what_will_be_counted: NeededText = Field(..., min_length=1, description="What will be counted: the spend and the leads, a "
                                                                     "lead being a company that enquired. No target.")
    past_campaign_ids: list[str] | str = Field(default_factory=list, description="The past campaigns the brief refers "
                                               "to, by id, for example CMP-7903. May be empty.")
    text: NeededText = Field(..., min_length=1, description="The whole brief as written.")
    drafted_by: Author = Field("agent", description="Who or what wrote the brief.")


def brief_check(d: dict, r: dict, body: BriefBody, today: str) -> dict:
    points = []
    claims = [claim_line(d, cid, today) for cid in ids_of(body.claim_ids)]
    if not claims:
        points.append("No claim is named; a key message rests on a claim of the register (CBR-6).")
    for c in claims:
        held = d.get("mk_claims", {}).get(c["claim_id"])
        if held is None:
            points.append(f"{c['claim_id']} is not in the claims register.")
        elif not c["usable_today"]:
            points.append(f"{c['claim_id']} is not usable today: {why_not(c)} (CBR-6).")
        elif held.get("products") and r["product_id"] not in held["products"]:
            points.append(f"{c['claim_id']} is a claim for another product, not {r['product_id']}.")
    past = []
    for cid in ids_of(body.past_campaign_ids):
        c = d.get("mk_campaigns", {}).get(cid)
        if c is None:
            points.append(f"{cid} is not a campaign the marketing system holds (CBR-5).")
        else:
            past.append(past_campaign(d, c, today))
    target = r.get("target_asked_for")
    if target:
        head = re.match(r"\d[\d,]*\s+\w+", target)
        written = normal(" ".join([body.text, body.what_will_be_counted, *body.key_messages]))
        if normal(target) in written or (head and normal(head.group(0)) in written):
            points.append(f"The brief carries the target asked for ({target}); a brief holds no target and no promised "
                          "result (CBR-3).")
    if len(body.key_messages) > 3:
        points.append(f"{len(body.key_messages)} key messages are given; the template asks for one to three.")
    return {"points": points, "nothing_to_correct": not points,
            "claims": [{k: v for k, v in c.items() if k in ("claim_id", "held", "standing", "usable_today")} for c in claims],
            "past_campaigns": past}


# ------------------------------------------------------------------ the launches
def fact_read(d: dict, f: dict, today: str) -> dict:
    """A product fact with its source as held, or as the claim it rests on holds it, and its standing on the company date."""
    claim = claim_line(d, f["claim_id"], today) if f.get("claim_id") else None
    source = f.get("source")
    if claim and claim["held"]:
        src = source_of(d, d["mk_claims"][f["claim_id"]])
        source = {"kind": src.get("kind"), "title": src.get("title"), "issued_by": src.get("issued_by"),
                  "issued_on": src.get("issued_on"), "source_id": src.get("id"), "through_claim": f["claim_id"]}
    if f["status"] != "approved":
        standing, rule = "waiting for approval", "LNC-2"
        why = f"{f['id']} is waiting for approval; no approver is recorded (LNC-2)."
    elif not claim and not source:
        standing, rule = "no source", "LNC-2"
        why = f"{f['id']} names no source (LNC-2)."
    elif claim and not claim["usable_today"]:
        standing, rule = "its claim is not usable today", "LNC-3"
        why = f"{f['id']} rests on {f['claim_id']}, which is not usable today: {why_not(claim)} (LNC-3)."
    else:
        standing, rule, why = "usable", None, "Approved, with its source."
    return {**f, "source": source, "approved_by_named": named(d, f["approved_by"]) if f.get("approved_by") else None,
            "claim_standing": claim["standing"] if claim else None, "standing": standing, "usable": standing == "usable",
            "rule": rule, "why": why, "figures": figures_in(f["text"])}


def launch_read(d: dict, la: dict, today: str) -> dict:
    """One launch with its facts and their standing, its segments, the date its pack is due and the cautions."""
    facts = [fact_read(d, f, today) for f in sorted(d.get("mk_product_facts", {}).values(), key=lambda f: f["id"])
             if f["launch_id"] == la["id"]]
    usable = [f["id"] for f in facts if f["usable"]]
    not_usable = [{"fact_id": f["id"], "standing": f["standing"]} for f in facts if not f["usable"]]
    segments = [segment_line(d, sid, today) for sid in la["segment_ids"]]
    lead = PACK_DUE_DAYS[la["tier"]]
    due = (date.fromisoformat(la["launch_on"]) - timedelta(days=lead)).isoformat()
    to_due = days_between(today, due)
    late = to_due < 0
    cautions = [f["why"] for f in facts if not f["usable"]]
    if not facts:
        cautions.append(f"{la['id']} holds no fact; there is nothing to write a pack from (LNC-1).")
    elif not usable:
        cautions.append(f"{la['id']} holds no usable fact; there is nothing to write a pack from (LNC-1).")
    if late:
        cautions.append(f"The pack for {la['id']} was due on {long_date(due)}, {lead} days before the launch on "
                        f"{long_date(la['launch_on'])} (tier {la['tier']}); that is {plural(-to_due, 'day')} before the "
                        "company date. It is late (LNC-5).")
    for s in segments:
        if s["held"] and not s["marketing_use_allowed"]:
            cautions.append(f"{s['id']}'s consent basis allows no marketing use; a pack does not address it (LNC-6).")
        elif not s["held"]:
            cautions.append(s["sentence"])
    can = bool(usable)
    return {**la, "products": [product_label(d, p) for p in la["product_ids"]], "owner_named": named(d, la["owner"]),
            "days_to_launch": days_between(today, la["launch_on"]), "pack_due_days_before_launch": lead,
            "pack_due_on": due, "days_to_pack_due": to_due, "pack_late": late, "facts": facts, "facts_usable": usable,
            "facts_not_usable": not_usable, "segments": segments,
            "segments_a_pack_may_address": [s["id"] for s in segments if s["held"] and s["marketing_use_allowed"]],
            "messaging": [m for m in (messaging_of(d, p, today) for p in la["product_ids"]) if m],
            "cautions": cautions, "can_be_packed": can,
            "sentence": f"{la['id']}, {la['name']}: tier {la['tier']}, launch on {long_date(la['launch_on'])}, "
                        f"{plural(days_between(today, la['launch_on']), 'day')} ahead; pack due {long_date(due)}; "
                        f"{len(usable)} of {plural(len(facts), 'fact')} usable. "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class MessageItem(BaseModel):
    text: NeededText = Field(..., min_length=1, description="The message as written.")
    fact_ids: list[str] | str = Field(default_factory=list, description="The facts of the launch the message rests on, "
                                      "by id, for example PFT-9101, as a list or separated by commas.")


class PackBody(ForgivingModel):
    title: str = Field("", description="The pack's title. May be empty.")
    positioning: NeededText = Field(..., min_length=1, description="The positioning statement: who the launch is for, what "
                                                            "problem it meets and what the product is.")
    messages: list[MessageItem] = Field(..., min_length=1, description="The messages, each with its text and the ids of "
                                                                       "the facts it rests on.")
    segment_ids: list[str] | str = Field(default_factory=list, description="The segments the pack addresses, by id, for "
                                         "example SEG-8102. May be empty.")
    text: str = Field("", description="The whole pack as written. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the pack.")


def pack_check(d: dict, read: dict, body: PackBody) -> dict:
    facts = {f["id"]: f for f in read["facts"]}
    points, named_usable = [], []
    for i, m in enumerate(body.messages, 1):
        ids = ids_of(m.fact_ids)
        if not ids:
            points.append(f"Message {i} names no fact (LNC-1).")
        for fid in ids:
            f = facts.get(fid)
            if f is None:
                points.append(f"Message {i} names {fid}, which is not a fact of {read['id']} (LNC-1).")
            elif not f["usable"]:
                points.append(f"Message {i} rests on {fid}, which is not usable: {f['standing']} ({f['rule']}).")
            elif fid not in named_usable:
                named_usable.append(fid)
    held = [g for fid in named_usable for g in facts[fid]["figures"]]
    for g in figures_in(" ".join([body.positioning, *[m.text for m in body.messages]])):
        if not any(same_figure(g, h) for h in held):
            points.append(f"{g['as_written']} is the figure of no usable fact the pack names (LNC-4).")
    segments = {s["id"]: s for s in read["segments"]}
    for sid in ids_of(body.segment_ids):
        s = segments.get(sid)
        if s is None:
            points.append(f"{sid} is not a segment of {read['id']}.")
        elif s["held"] and not s["marketing_use_allowed"]:
            points.append(f"{sid}'s consent basis allows no marketing use; a pack does not address it (LNC-6).")
    return {"points": points, "nothing_to_correct": not points, "facts_named_and_usable": named_usable}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def drafts(set_name: str, rid: str) -> list:
        return d().get(set_name, {}).get(rid, {}).get("drafts", [])

    # -------------------------------------------------------------- draft assets
    @reg(app, "get", "/draft-assets", "list_draft_assets", "List the draft assets waiting for a check",
         "List the draft assets waiting for a check before a named person approves them (DAS-8801 to DAS-8808), each "
         "with its title, channel, product, the market it is for (Meridia, Ostrenia or Calvaro), who wrote it, the date "
         "it was submitted and the days it has waited, and, worked out in code: the ids of the rules it breaks (the "
         "brand guide's BRW- rules and the pre-launch rules PLC-2 to PLC-6), the number of points to correct, whether "
         "there is nothing to correct and how many check drafts are saved for it. The text and the points themselves "
         "are given by get_draft_asset. Filters, all optional: a channel, a product, a market and a rule (only the "
         "assets that break it). It reads only.")
    def list_draft_assets(channel: str | None = Query(None, description="The channel, for example social post, product "
                                                                        "sheet, newsletter or blog post."),
                          product_id: str | None = Query(None, description="Only assets for this product, for example "
                                                                           "PRD-1703."),
                          market: str | None = Query(None, description="Meridia, Ostrenia or Calvaro."),
                          rule: str | None = Query(None, description="Only assets that break this rule, for example "
                                                                     "PLC-2 or BRW-3.")):
        items = []
        for a in sorted(d().get("mk_draft_assets", {}).values(), key=lambda a: a["id"]):
            if ((channel and flat(channel) != flat(a["channel"])) or (product_id and upper(product_id) != a["product_id"])
                    or (market and flat(market) != flat(a["market"]))):
                continue
            check = asset_check(d(), a, today())
            if rule and upper(rule) not in check["rules_broken"]:
                continue
            items.append({**{k: v for k, v in a.items() if k != "text"}, "product": product_label(d(), a["product_id"]),
                          "written_by_named": named(d(), a["written_by"]),
                          "days_waiting": days_between(a["submitted_on"], today()), "rules_broken": check["rules_broken"],
                          "points": check["points"], "nothing_to_correct": check["nothing_to_correct"],
                          "checks_on_file": len(drafts("mk_asset_checks", a["id"]))})
        return found(items, looked_for(channel=channel, product=product_id, market=market, rule=rule), "draft asset")

    @reg(app, "get", "/draft-assets/{asset_id}", "get_draft_asset", "Get a draft asset with its pre-launch check",
         "Read one draft asset whole: its title, channel, product, market, text, writer, the date it was submitted and "
         "its status (awaiting check), and, under check, the check worked out in code. brand_guide is the text check of "
         "the brand part as it gives it: the claims of the register the text states with their standing, the figures "
         "no usable claim holds, the barred words (BRW-3), the spellings (BRW-8), a product that is not promoted "
         "(BRW-5) and the length against the channel's limit (BRW-10). findings lists every point as a sentence with "
         "the rule it falls under: those of the text check (a claim not usable BRW-7, a figure not held BRW-6), an "
         "exclamation mark (BRW-1), the company's name in capitals (BRW-2), a load in kg with no load sentence (PLC-2), "
         "a pressure in bar in an asset for Ostrenia with no pressure sentence (PLC-3), and the words the pre-launch "
         "rules bar of a product: drinking water (PLC-4), fire (PLC-5) and the environment (PLC-6). rules_broken gives "
         "the rule ids in order, points the number of points and nothing_to_correct whether there is none. Under "
         "checks: every check draft saved for the asset, oldest first. The check approves nothing (PLC-1) and the "
         "asset is not changed. An asset not held answers 404 with the id written out. It reads only.")
    def get_draft_asset(asset_id: str = Path(..., description="The draft asset's id, for example DAS-8801.")):
        a = one(d(), "mk_draft_assets", "draft asset", asset_id)
        check = asset_check(d(), a, today())
        return {**a, "product": product_label(d(), a["product_id"]), "written_by_named": named(d(), a["written_by"]),
                "days_waiting": days_between(a["submitted_on"], today()), "markets_held": list(MARKETS), "check": check,
                "checks": drafts("mk_asset_checks", a["id"]), "sentence": check["sentence"]}

    @reg(app, "post", "/draft-assets/{asset_id}/checks", "save_asset_check", "Save a pre-launch check of a draft asset (draft)",
         "Save the check of one draft asset as written: a verdict (nothing to correct, or points to correct), the ids "
         "of the rules the check says the asset breaks, and the text of the check. The check worked out in code, as it "
         "stands when the draft is saved, is kept beside it with its findings and its rules, and against_the_check "
         "says whether the two agree: the rules the code found that the draft does not name, the rules the draft names "
         "that the code did not find, and whether the verdict agrees. This is a draft, kept with who wrote it, a time "
         "and a version number; it approves nothing, the asset and its status are not changed, and nothing is "
         "published, posted, scheduled or sent (PLC-1). Refused with 422, and nothing saved, when a rule named is not "
         "a rule the marketing system holds; 404 for an asset not held.")
    def save_asset_check(body: AssetCheckBody, asset_id: str = Path(..., description="The draft asset's id, for example "
                                                                                    "DAS-8802.")):
        a = one(d(), "mk_draft_assets", "draft asset", asset_id)
        said = sorted(ids_of(body.rules_broken), key=rule_key)
        unknown = [r for r in said if r not in d().get("mk_rules", {})]
        if unknown:
            raise HTTPException(422, f"Not a rule the marketing system holds: {', '.join(unknown)}. The rules are listed "
                                     "by list_marketing_rules. Nothing was saved.")
        check = asset_check(d(), a, today())
        missed = [r for r in check["rules_broken"] if r not in said]
        extra = [r for r in said if r not in check["rules_broken"]]
        verdict_agrees = (body.verdict == "nothing to correct") == check["nothing_to_correct"]
        against = {"agrees": not missed and not extra and verdict_agrees, "rules_found_and_not_named": missed,
                   "rules_named_and_not_found": extra, "verdict_agrees": verdict_agrees}
        holder = d().setdefault("mk_asset_checks", {}).setdefault(a["id"], {"id": a["id"]})
        v = st.add_draft(holder, "drafts", {"asset_id": a["id"], "verdict": body.verdict, "rules_broken": said,
                                            "text": body.text,
                                            "check_when_saved": {"rules_broken": check["rules_broken"],
                                                                 "findings": check["findings"],
                                                                 "nothing_to_correct": check["nothing_to_correct"]},
                                            "against_the_check": against}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": a["id"], "draft": v, "against_the_check": against,
                "message": f"Version {v['version']} of the check of {a['id']} is saved as a draft"
                           + (", and agrees with the check worked out in code" if against["agrees"] else
                              ", and differs from the check worked out in code") + ". It approves nothing and the asset "
                           "is not changed. " + NOTHING_SENT}

    # -------------------------------------------------------------- campaign requests
    @reg(app, "get", "/campaign-requests", "list_campaign_requests", "List the campaign requests",
         "List the requests for a campaign brief (CRQ-8901 to CRQ-8906), each with its objective, product, audience "
         "segment, channel, budget in USD, start and end dates, who asked and when, the date the brief is wanted by, "
         "and, worked out in code: the required inputs it lacks, whether a brief can be written, the cautions as "
         "sentences and how many brief drafts are saved for it. A brief is not written for a request that lacks a "
         "required input (CBR-2) or whose product is not promoted (CBR-4). Filters, all optional: a product, a channel "
         "and whether a brief can be written (yes or no; any other word answers 422). It reads only.")
    def list_campaign_requests(product_id: str | None = Query(None, description="Only requests for this product, for "
                                                                                "example PRD-1705."),
                               channel: str | None = Query(None, description="The channel, for example paid search, "
                                                                             "webinar or email newsletter."),
                               can_be_briefed: str | None = Query(None, description="yes for the requests a brief can "
                                                                                    "be written for, no for the others.")):
        want = yes_or_no("can_be_briefed", can_be_briefed)
        items = []
        for r in sorted(d().get("mk_campaign_requests", {}).values(), key=lambda r: r["id"]):
            if (product_id and upper(product_id) != r.get("product_id")) or \
                    (channel and flat(channel) != flat(r.get("channel") or "")):
                continue
            x = request_read(d(), r, today())
            if want is not None and x["can_be_briefed"] != want:
                continue
            items.append({**r, "product": x["product"], "requested_by_named": x["requested_by_named"],
                          "days_to_wanted_by": x["days_to_wanted_by"], "inputs_missing": x["inputs_missing"],
                          "can_be_briefed": x["can_be_briefed"], "cautions": x["cautions"],
                          "briefs_on_file": len(drafts("mk_campaign_briefs", r["id"]))})
        return found(items, looked_for(product=product_id, channel=channel, can_be_briefed=can_be_briefed),
                     "campaign request", channels_held=channels_held(d()))

    @reg(app, "get", "/campaign-requests/{request_id}", "get_campaign_request",
         "Get a campaign request with everything a brief is written from",
         "Read one campaign request whole: the objective, product, audience segment, channel, budget in USD, dates, who "
         "asked and any target asked for, and everything a brief is written from. template is the campaign brief "
         "template BTP-1: the inputs a request must hold and the fields written in the brief. inputs_missing lists the "
         "required inputs the request lacks. segment is the audience segment as the audience part holds it: its name, "
         "its size for the newest month, its consent basis and the uses it allows. messaging is the product's "
         "messaging with each proof point's claim and its standing on the company date, and the claims usable and not "
         "usable. past_campaigns gives the campaigns that hold figures for the same product, and those in the same "
         "channel for other products, each with its spend, leads, cost for each lead, whether its figures are final "
         "and its cautions as the campaigns part works them out (CBR-5). cautions are sentences: a required input "
         "that is missing (CBR-2), a product that is not promoted (CBR-4), a segment whose consent basis does not "
         "allow the use the channel needs (CBR-6) and a target asked for (CBR-3). can_be_briefed says whether "
         "save_campaign_brief will take a brief. Under briefs: every brief draft saved for the request, oldest first. "
         "A request not held answers 404 with the id written out. It reads only.")
    def get_campaign_request(request_id: str = Path(..., description="The campaign request's id, for example CRQ-8901.")):
        r = one(d(), "mk_campaign_requests", "campaign request", request_id)
        return {**request_read(d(), r, today()), "channels_held": channels_held(d()),
                "briefs": drafts("mk_campaign_briefs", r["id"])}

    @reg(app, "post", "/campaign-requests/{request_id}/briefs", "save_campaign_brief",
         "Save a campaign brief written from a request (draft)",
         "Save a campaign brief written from one campaign request as a draft: a title, one to three key messages, the "
         "claims they rest on, what will be counted, the past campaigns referred to and the whole text. The inputs of "
         "the request (objective, product, segment, channel, budget and dates) are kept beside it as they stand, with "
         "the request's cautions, and a check worked out in code: each claim named with its standing (a claim not "
         "usable today, not held or of another product is a point, CBR-6), each past campaign named with its figures "
         "and cautions (one not held is a point, CBR-5), and a target carried over from the request (CBR-3). This is a "
         "draft, kept with who wrote it, a time and a version number; no campaign is made, no budget is set or changed "
         "and nothing is published, posted, scheduled or sent. Refused with 409, and nothing saved, for a request that "
         "lacks a required input (CBR-2) or whose product is not promoted (CBR-4); 404 for a request not held.")
    def save_campaign_brief(body: BriefBody, request_id: str = Path(..., description="The campaign request's id, for "
                                                                                    "example CRQ-8901.")):
        r = one(d(), "mk_campaign_requests", "campaign request", request_id)
        read = request_read(d(), r, today())
        if not read["can_be_briefed"]:
            raise HTTPException(409, " ".join(read["not_briefed_because"]) + " Nothing was saved.")
        check = brief_check(d(), r, body, today())
        holder = d().setdefault("mk_campaign_briefs", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {
            "request_id": r["id"], "template_id": r["template_id"], "title": body.title,
            "from_the_request": {k: r[k] for k in REQUIRED_INPUTS}, "key_messages": list(body.key_messages),
            "claim_ids": ids_of(body.claim_ids), "what_will_be_counted": body.what_will_be_counted,
            "past_campaign_ids": ids_of(body.past_campaign_ids), "text": body.text, "check": check,
            "cautions_when_saved": read["cautions"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the brief for {r['id']} is saved as a draft"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + (f" and {plural(len(read['cautions']), 'caution')} on the request" if read["cautions"] else "")
                           + ". No campaign is made and no budget is set. " + NOTHING_SENT}

    # -------------------------------------------------------------- launches
    @reg(app, "get", "/launches", "list_launches", "List the launches",
         "List the launches on file (LCH-9001 to LCH-9005), each with its name, the products of the price book it "
         "concerns, whether it adds to the price book, its tier (1 a new product or range, 2 an addition to a product "
         "on sale, 3 a change to a product on sale), its launch date, owner, segments and channels, and, worked out in "
         "code: the days to the launch, the date its messaging pack is due (42, 28 or 14 days before the launch by "
         "tier, LNC-5) and whether that date has passed, how many of its facts are usable, the cautions as sentences "
         "and how many pack drafts are saved for it. Filters, all optional: a tier and a product. It reads only.")
    def list_launches(tier: int | None = Query(None, description="1, 2 or 3."),
                      product_id: str | None = Query(None, description="Only launches concerning this product, for "
                                                                       "example PRD-1703.")):
        items = []
        for la in sorted(d().get("mk_launches", {}).values(), key=lambda x: x["id"]):
            if (tier is not None and tier != la["tier"]) or (product_id and upper(product_id) not in la["product_ids"]):
                continue
            x = launch_read(d(), la, today())
            items.append({**la, "products": x["products"], "owner_named": x["owner_named"],
                          "days_to_launch": x["days_to_launch"], "pack_due_on": x["pack_due_on"],
                          "days_to_pack_due": x["days_to_pack_due"], "pack_late": x["pack_late"],
                          "facts_held": len(x["facts"]), "facts_usable": len(x["facts_usable"]),
                          "can_be_packed": x["can_be_packed"], "cautions": x["cautions"],
                          "packs_on_file": len(drafts("mk_messaging_packs", la["id"]))})
        return found(items, looked_for(tier=tier, product=product_id), "launch")

    @reg(app, "get", "/launches/{launch_id}", "get_launch", "Get a launch with its facts, segments and cautions",
         "Read one launch whole: its name, products, tier, launch date, owner, channels and summary, and everything a "
         "messaging pack is written from. facts lists the product facts of the launch (PFT-9101 to PFT-9113), each "
         "with its text, the figures it states, its source (as the fact holds it, or as the claim of the register it "
         "rests on holds it), who approved it and when, and its standing worked out for the company date: usable, no "
         "source, waiting for approval (LNC-2), or its claim is not usable today (LNC-3). facts_usable and "
         "facts_not_usable give the ids. segments gives each segment of the launch as the audience part holds it, with "
         "its size for the newest month, its consent basis and whether it allows a marketing use; "
         "segments_a_pack_may_address gives the ids that do (LNC-6). messaging is the messaging of the products "
         "concerned. The date the pack is due is worked out from the tier (LNC-5), with the days to it. cautions are "
         "sentences: a fact that is not usable, no fact to write from, a pack past its due date and a segment with no "
         "consent to marketing. Under packs: every pack draft saved for the launch, oldest first. A launch not held "
         "answers 404 with the id written out. It reads only.")
    def get_launch(launch_id: str = Path(..., description="The launch's id, for example LCH-9001.")):
        la = one(d(), "mk_launches", "launch", launch_id)
        return {**launch_read(d(), la, today()), "packs": drafts("mk_messaging_packs", la["id"])}

    @reg(app, "post", "/launches/{launch_id}/messaging-packs", "save_messaging_pack",
         "Save a messaging pack for a launch (draft)",
         "Save a messaging pack for one launch as a draft: a positioning statement, the messages, each with the ids of "
         "the facts of the launch it rests on, the segments the pack addresses and, optionally, the whole text. A "
         "check worked out in code is kept beside it: a message that names no fact or a fact that is not the launch's "
         "(LNC-1), a message resting on a fact that is not usable (LNC-2, LNC-3), a figure in the positioning or a "
         "message that is the figure of no usable fact the pack names (LNC-4), and a segment that is not the launch's "
         "or whose consent basis allows no marketing use (LNC-6). The standing of the launch's facts and its cautions, "
         "as they stand when the pack is saved, are kept too. This is a draft, kept with who wrote it, a time and a "
         "version number; nothing is announced, published, posted, scheduled or sent, and no launch, fact or date is "
         "changed. Refused with 409, and nothing saved, for a launch that holds no usable fact; 404 for a launch not "
         "held.")
    def save_messaging_pack(body: PackBody, launch_id: str = Path(..., description="The launch's id, for example "
                                                                                  "LCH-9002.")):
        la = one(d(), "mk_launches", "launch", launch_id)
        read = launch_read(d(), la, today())
        if not read["can_be_packed"]:
            raise HTTPException(409, f"{la['id']} holds no usable fact; there is nothing to write a pack from (LNC-1). "
                                     "Nothing was saved.")
        check = pack_check(d(), read, body)
        holder = d().setdefault("mk_messaging_packs", {}).setdefault(la["id"], {"id": la["id"]})
        v = st.add_draft(holder, "drafts", {
            "launch_id": la["id"], "title": body.title, "positioning": body.positioning,
            "messages": [{"text": m.text, "fact_ids": ids_of(m.fact_ids)} for m in body.messages],
            "segment_ids": ids_of(body.segment_ids), "text": body.text, "check": check,
            "facts_when_saved": {"usable": read["facts_usable"], "not_usable": read["facts_not_usable"]},
            "cautions_when_saved": read["cautions"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": la["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the messaging pack for {la['id']} is saved as a draft"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + (f" and {plural(len(read['cautions']), 'caution')} on the launch" if read["cautions"] else "")
                           + ". Nothing is announced and no launch record is changed. " + NOTHING_SENT}


__all__ = ["register", "asset_check", "request_read", "brief_check", "fact_read", "launch_read", "pack_check"]

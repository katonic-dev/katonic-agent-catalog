"""Marketing, part 3: what the content writer works from, registered on the marketing app.

The content library with six months of views and enquiries (`list_content_library`), the editorial calendar
(`list_editorial_calendar`), the briefs (`list_content_briefs`, `get_content_brief`, which gives a brief with everything it
bears on), the figures a writer needs (`get_brief_figures`: the allowed length, the days to the due date and the usable
claims) and the content drafts (`save_content_draft`, which keeps the text with the result of the marketing text check
beside it, and `list_content_drafts`). Nothing here publishes, posts, schedules or sends anything.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_content import WORD_RANGES
from .marketing_shared import (NOTHING_SENT, Author, NeededText, claim_line, claim_standing, days_between, flat, found,
                               long_date, looked_for, named, normal, one, plural, product_label, text_check, upper)

REPEAT_DAYS = 30


def range_of(kind: str) -> dict:
    lo, hi, unit = WORD_RANGES[kind]
    words = (f"up to {hi:,} {unit}" if not lo else f"{lo:,} to {hi:,} {unit}")
    return {"kind": kind, "from": lo, "to": hi, "unit": unit, "rule": "CNR-2", "sentence": f"A {kind}: {words}."}


def piece_shown(d: dict, p: dict, today: str) -> dict:
    views = sum(m["views"] for m in p["monthly"])
    enq = sum(m["enquiries"] for m in p["monthly"])
    not_usable = [x for x in (claim_line(d, c, today) for c in p["claims"]) if not x["usable_today"]]
    return {**p, "product": product_label(d, p["product_id"]) if p["product_id"] else None,
            "author_named": named(d, p["author"]), "days_since_published": days_between(p["published_on"], today),
            "months_held": len(p["monthly"]), "views_total": views, "enquiries_total": enq,
            "enquiries_per_1000_views": (round(enq * 1000 / views, 1) if views else None),
            "claims_not_usable_today": [{"claim_id": x["claim_id"], "standing": x["standing"]} for x in not_usable]}


def reference_for(d: dict, account_id: str | None, today: str) -> dict | None:
    if not account_id:
        return None
    acc = d.get("sl_accounts", {}).get(account_id) or {}
    ref = next((r for r in sorted(d.get("sl_references", {}).values(), key=lambda r: r["id"])
                if r["account_id"] == account_id), None)
    base = {"account_id": account_id, "customer": acc.get("name")}
    if ref is None:
        return {**base, "reference_id": None, "may_be_named": False,
                "sentence": f"The sales system holds no reference for {acc.get('name') or account_id} ({account_id}); "
                            "it may not be named (CNR-6)."}
    kinds = ref["consent"].get("kinds", [])
    ends = ref["consent"].get("ends_on")
    in_date = bool(ends) and ends >= today
    ok = "case study" in kinds and in_date
    why = ("its consent includes a case study and is in date to " + long_date(ends) if ok else
           ("its consent does not include a case study" if "case study" not in kinds else
            f"its consent ended on {long_date(ends)}"))
    return {**base, "reference_id": ref["id"], "consent_kinds": list(kinds), "consent_ends_on": ends, "may_be_named": ok,
            "sentence": f"{ref['id']} for {acc.get('name')}: {why}" + ("." if ok else "; it may not be named (CNR-6).")}


def customers_named(d: dict, text: str, today: str) -> list[dict]:
    low = normal(text)
    out = []
    for acc in sorted(d.get("sl_accounts", {}).values(), key=lambda a: a["id"]):
        if acc.get("name") and normal(acc["name"]) in low:
            out.append(reference_for(d, acc["id"], today))
    return out


def brief_read(d: dict, b: dict, today: str) -> dict:
    mess = next((m for m in d.get("mk_product_messaging", {}).values() if m["product_id"] == b["product_id"]), None)
    claims = [claim_line(d, c, today) for c in b["claims_wanted"]]
    recent = [piece_shown(d, p, today) for p in sorted(d.get("mk_content_library", {}).values(), key=lambda p: p["id"])
              if p["product_id"] == b["product_id"] and days_between(p["published_on"], today) <= REPEAT_DAYS
              and p["published_on"] <= today]
    repeats = [p for p in recent if p["kind"] == b["kind"]]
    same_product = [piece_shown(d, p, today) for p in sorted(d.get("mk_content_library", {}).values(),
                                                              key=lambda p: p["id"]) if p["product_id"] == b["product_id"]]
    slot = d.get("mk_editorial_calendar", {}).get(b["calendar_slot_id"])
    ref = reference_for(d, b.get("customer_account_id"), today)
    points = []
    if mess is not None and not mess.get("promoted"):
        points.append({"rule": "CNR-3", "point": f"{b['product_id']} is not promoted; no piece is written for it."})
    for c in claims:
        if not c["usable_today"]:
            points.append({"rule": "CNR-4", "point": f"{c['claim_id']} is asked for and is not usable today: {c['standing']}. "
                                                     + " ".join(c["reasons"]) + " The piece is written without it."})
    for p in repeats:
        points.append({"rule": "CNR-5", "point": f"{p['id']}, {p['title']}, is a {p['kind']} on the same product published "
                                                 f"{long_date(p['published_on'])}, {plural(p['days_since_published'], 'day')} "
                                                 "before the company date."})
    if not (b.get("audience") or "").strip():
        points.append({"rule": "CNR-7", "point": "The brief names no audience."})
    if ref and not ref["may_be_named"]:
        points.append({"rule": "CNR-6", "point": ref["sentence"]})
    back = [p for p in points if p["rule"] in ("CNR-3", "CNR-5", "CNR-6", "CNR-7")]
    standing = ("not to be written" if any(p["rule"] == "CNR-3" for p in points) else
                "back to its owner" if back else "ready, with points" if points else "ready")
    return {**b, "product": product_label(d, b["product_id"]), "requested_by_named": named(d, b["requested_by"]),
            "writer_named": named(d, b["writer"]), "days_to_due": days_between(today, b["due_on"]),
            "length_range": range_of(b["kind"]), "product_messaging": mess, "claims_asked": claims,
            "pieces_on_the_product": same_product, "pieces_in_the_last_30_days": [p["id"] for p in recent],
            "calendar_slot": slot, "customer_reference": ref,
            "added_by_the_company": {"points": points, "brief_standing": standing,
                                     "sentence": (f"{b['id']}: {standing}." + (" " + " ".join(p["point"] for p in points)
                                                                               if points else ""))}}


class DraftBody(ForgivingModel):
    text: NeededText = Field(..., min_length=1, description="The whole text of the piece as written.")
    title: str = Field("", description="The piece's title. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the draft.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    @reg(app, "get", "/content-library", "list_content_library", "List the content library",
         "List the pieces published (CLB-7601 to CLB-7630), each with its title, kind, product, date published, author, "
         "word count, the claims it names and a customer it names; its views and enquiries for each of the six months "
         "ended before the company date's month (a piece published inside those months has none for the months before "
         "it); and, worked out in code, the totals, the enquiries per 1,000 views to one decimal, the days since it was "
         "published and the claims it names that are not usable today. Filters, all optional: a kind, a product, an "
         "author and published within a number of days. It reads only.")
    def list_content_library(kind: str | None = Query(None, description="blog post, case study, product sheet, newsletter "
                                                                         "or social post."),
                             product_id: str | None = Query(None, description="Only pieces on this product, for example "
                                                                               "PRD-1703."),
                             author: str | None = Query(None, description="Only pieces by this employee, for example "
                                                                           "EMP-3471."),
                             within_days: int | None = Query(None, ge=0, description="Only pieces published this many "
                                                                                      "days before the company date or "
                                                                                      "fewer.")):
        items = [piece_shown(d(), p, today()) for p in sorted(d().get("mk_content_library", {}).values(),
                                                               key=lambda p: p["id"])
                 if (not kind or flat(kind) == flat(p["kind"])) and (not product_id or upper(product_id) == p["product_id"])
                 and (not author or upper(author) == p["author"])
                 and (within_days is None or days_between(p["published_on"], today()) <= within_days)]
        out = found(items, looked_for(kind=kind, product=product_id, author=author,
                                      within_days=None if within_days is None else str(within_days)), "piece")
        views = sum(x["views_total"] for x in items)
        out["totals"] = {"views": views, "enquiries": sum(x["enquiries_total"] for x in items),
                         "enquiries_per_1000_views": (round(sum(x["enquiries_total"] for x in items) * 1000 / views, 1)
                                                      if views else None)}
        return out

    @reg(app, "get", "/editorial-calendar", "list_editorial_calendar", "List the editorial calendar",
         "List the editorial calendar for the 8 weeks from the company date (ECS-7701 to ECS-7716, two slots a week), "
         "each with its week, date, channel, status (open, planned, brief written), a planned title, the brief written "
         "for it and the days from the company date. Filters, all optional: a status and a channel. Nothing here "
         "schedules or publishes anything. It reads only.")
    def list_editorial_calendar(status: str | None = Query(None, description="open, planned or brief written."),
                                channel: str | None = Query(None, description="The channel, for example blog post.")):
        items = [{**s, "days_from_today": days_between(today(), s["date"]),
                  "brief_title": (d().get("mk_content_briefs", {}).get(s["brief_id"] or "", {}).get("title"))}
                 for s in sorted(d().get("mk_editorial_calendar", {}).values(), key=lambda s: s["id"])
                 if (not status or flat(status) == flat(s["status"])) and (not channel or flat(channel) == flat(s["channel"]))]
        return found(items, looked_for(status=status, channel=channel), "calendar slot")

    @reg(app, "get", "/content-briefs", "list_content_briefs", "List the content briefs",
         "List the content briefs (CBF-7801 to CBF-7806), each with its title, kind, product, audience, purpose, the "
         "claims it asks for, a customer it names, its calendar slot, who asked, the writer, the date due, and its "
         "standing worked out under the content rules: ready, ready with points, back to its owner (a repeat, no "
         "audience, a customer with no reference) or not to be written (a product that is not promoted). Filter, "
         "optional: a standing. It reads only.")
    def list_content_briefs(standing: str | None = Query(None, description="ready, ready with points, back to its owner "
                                                                            "or not to be written.")):
        items = []
        for b in sorted(d().get("mk_content_briefs", {}).values(), key=lambda b: b["id"]):
            x = brief_read(d(), b, today())
            a = x["added_by_the_company"]
            if standing and flat(a["brief_standing"]) != flat(standing):
                continue
            items.append({**b, "days_to_due": x["days_to_due"], "brief_standing": a["brief_standing"],
                          "points": a["points"], "drafts_on_file":
                          len(d().get("mk_content_drafts", {}).get(b["id"], {}).get("drafts", []))})
        return found(items, looked_for(standing=standing), "content brief")

    @reg(app, "get", "/content-briefs/{brief_id}", "get_content_brief", "Get a content brief with everything it bears on",
         "Read one content brief with everything it bears on: the product's messaging, each claim asked for with its "
         "standing today, every piece of the library on the same product and those published in the 30 days before the "
         "company date, the calendar slot, the allowed length (CNR-2), the days to the date due, and a customer it names "
         "with the sales system's reference read through the store. Under added_by_the_company: the points under the "
         "content rules (a product not promoted, a claim not usable, a repeat, no audience, a customer with no reference) "
         "and the brief's standing. A brief not held answers 404 with the id written out. It reads only.")
    def get_content_brief(brief_id: str = Path(..., description="The brief's id, for example CBF-7801.")):
        b = one(d(), "mk_content_briefs", "content brief", brief_id)
        out = brief_read(d(), b, today())
        out["drafts_on_file"] = len(d().get("mk_content_drafts", {}).get(b["id"], {}).get("drafts", []))
        return out

    @reg(app, "get", "/content-briefs/{brief_id}/figures", "get_brief_figures", "Get the figures a writer needs for a brief",
         "Work out the figures a writer needs for one brief: the allowed length for its kind (CNR-2), the days from the "
         "company date to the date due and to the calendar slot, and the claims usable today for the product (those the "
         "brief asks for and any other usable claim of the product or of the company), with the claims it asks for "
         "that are not usable listed apart. The sums are done in code. It reads only.")
    def get_brief_figures(brief_id: str = Path(..., description="The brief's id, for example CBF-7801.")):
        b = one(d(), "mk_content_briefs", "content brief", brief_id)
        slot = d().get("mk_editorial_calendar", {}).get(b["calendar_slot_id"]) or {}
        asked = [claim_line(d(), c, today()) for c in b["claims_wanted"]]
        others = [c for c in sorted(d().get("mk_claims", {}).values(), key=lambda c: c["id"])
                  if c["id"] not in b["claims_wanted"] and (b["product_id"] in c["products"] or not c["products"])
                  and claim_standing(d(), c, today())["usable_today"]]
        usable = [{"claim_id": x["claim_id"], "text": x["text"], "asked_for": True} for x in asked if x["usable_today"]]
        usable += [{"claim_id": c["id"], "text": c["text"], "asked_for": False} for c in others]
        days = days_between(today(), b["due_on"])
        return {"brief_id": b["id"], "kind": b["kind"], "length_range": range_of(b["kind"]), "due_on": b["due_on"],
                "days_to_due": days, "slot_date": slot.get("date"),
                "days_to_slot": days_between(today(), slot["date"]) if slot else None,
                "usable_claims": usable,
                "asked_for_and_not_usable": [{"claim_id": x["claim_id"], "standing": x["standing"], "reasons": x["reasons"]}
                                             for x in asked if not x["usable_today"]],
                "sentence": f"{b['id']}: {range_of(b['kind'])['sentence']} Due {long_date(b['due_on'])}, "
                            f"{plural(days, 'day')} from the company date; {plural(len(usable), 'claim')} usable."}

    @reg(app, "get", "/content-briefs/{brief_id}/drafts", "list_content_drafts", "List the drafts written for a brief",
         "Read every draft written for one brief, oldest first, each with its version, who wrote it and when, its title "
         "and text, and the marketing text check, the length against the range and the customers named as they stood "
         "when it was saved. With none saved the list is empty and a sentence says so. It reads only.")
    def list_content_drafts(brief_id: str = Path(..., description="The brief's id, for example CBF-7801.")):
        b = one(d(), "mk_content_briefs", "content brief", brief_id)
        items = d().get("mk_content_drafts", {}).get(b["id"], {}).get("drafts", [])
        return {"count": len(items), "items": items, "brief_id": b["id"],
                "sentence": f"{plural(len(items), 'draft')} saved for {b['id']}." if items else
                f"No draft is saved for {b['id']}."}

    @reg(app, "post", "/content-briefs/{brief_id}/drafts", "save_content_draft", "Save a piece written for a brief (draft)",
         "Save the text of a piece written for one brief as a draft. The marketing text check is run on it for the "
         "brief's channel and product (claims stated with their standing, figures no usable claim holds, barred words, "
         "products not promoted, the length against the channel's limit) and kept beside the text, with the length "
         "against the brief's range (CNR-2) and each customer the text names with its reference (CNR-6). A draft with "
         "points to correct is saved with them. This is a draft, kept with who wrote it, a time and a version number; "
         "nothing is published, posted, scheduled or sent. Refused with 409, and nothing saved, for a brief on a product "
         "that is not promoted (CNR-3); 422 for a figure of more than 15 digits before the decimal point; 404 for a brief "
         "not held.")
    def save_content_draft(body: DraftBody, brief_id: str = Path(..., description="The brief's id, for example "
                                                                                   "CBF-7801.")):
        b = one(d(), "mk_content_briefs", "content brief", brief_id)
        mess = next((m for m in d().get("mk_product_messaging", {}).values() if m["product_id"] == b["product_id"]), None)
        if mess is not None and not mess.get("promoted"):
            raise HTTPException(409, f"{b['id']} is for {b['product_id']}, which is not promoted (CNR-3). Nothing was saved.")
        payload = body.model_dump()
        drafted_by = payload.pop("drafted_by")
        check = text_check(d(), payload["text"], b["kind"], b["product_id"], today())
        rng = range_of(b["kind"])
        n = check["length"]["length"]
        within = rng["from"] <= n <= rng["to"]
        length = {**rng, "length": n, "within_range": within,
                  "sentence": f"{n:,} {rng['unit']} against {rng['sentence'][:-1].split(': ', 1)[1]}: "
                              + ("within." if within else ("short." if n < rng["from"] else "over."))}
        names = customers_named(d(), payload["text"], today())
        points = list(check["findings"]) + ([] if within else [length["sentence"]]) + \
            [x["sentence"] for x in names if not x["may_be_named"]]
        holder = d().setdefault("mk_content_drafts", {}).setdefault(b["id"], {"id": b["id"]})
        v = st.add_draft(holder, "drafts", {"brief_id": b["id"], **payload, "text_check": check, "length_against_range":
                                            length, "customers_named": names, "points": points}, drafted_by)
        return {"applied": True, "kind": "draft", "id": b["id"], "draft": v, "points": points,
                "message": f"Version {v['version']} of the piece for {b['id']} is saved as a draft"
                           + (f", with {plural(len(points), 'point')} to correct" if points else "") + ". " + NOTHING_SENT}


__all__ = ["register", "brief_read", "piece_shown", "range_of", "reference_for", "customers_named"]

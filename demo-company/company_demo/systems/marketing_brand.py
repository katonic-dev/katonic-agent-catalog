"""Marketing, part 1: what every marketing agent must respect, registered on the marketing app.

The brand guide (`get_brand_guide`: the wording and voice rules BRW-1 to BRW-12, the colours, the logo files and the
channels with their limits), the register of brand names and web domains (`list_brand_register`, which reads the legal
system's IP register through the store for the entries it holds), the product messaging (`list_product_messaging`,
`get_product_messaging`), the claims register (`list_claims`, `get_claim`) and the one look-up that checks a piece of text
(`check_marketing_text`, a POST that reads only). Nothing here publishes, posts, schedules or sends anything.
"""

from __future__ import annotations

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from .marketing_shared import (NOTHING_SENT, NeededText, any_word, claim_line, claim_standing, days_between,
                               figure_against_source, flat, found, join, long_date, looked_for, named, one, plural,
                               product_label, product_name, source_of, text_check, upper)

RENEWAL_DAYS = 30


def renewal_of(d: dict, row: dict, today: str) -> dict:
    """A brand name or domain with its dates and holder: the legal system's IP register entry where the row names one,
    read through the store, else the marketing system's own row; then the days to renewal and the standing."""
    ip = d.get("lg_ip_rights", {}).get(row.get("legal_ip_id") or "")
    if ip:
        held = {"registered_on": ip.get("filing_date"), "renewal_date": ip.get("registry_renewal_date"),
                "holder_entity_id": ip.get("owner_entity_id"), "holder_person_id": ip.get("owner_person_id"),
                "territory": ip.get("territory"), "number": ip.get("number"), "register": ip.get("register"),
                "dates_from": f"the legal system's IP register, {ip['id']}"}
    else:
        held = {"registered_on": row.get("registered_on"), "renewal_date": row.get("renewal_date"),
                "holder_entity_id": row.get("holder_entity_id"), "holder_person_id": None,
                "dates_from": "the marketing system's own register" + (", no entry in the legal system's IP register"
                                                                       if not row.get("legal_ip_id") else
                                                                       f"; {row['legal_ip_id']} is not held by legal")}
    due = held["renewal_date"]
    holder = (named(d, held["holder_entity_id"]) if held["holder_entity_id"] else
              (f"{named(d, held['holder_person_id'])}, a person and not an entity of the group"
               if held.get("holder_person_id") else "not recorded"))
    if not due:
        standing, days, sentence = "no renewal date", None, "No renewal date is held."
    else:
        days = days_between(today, due)
        if days < 0 or row.get("status") == "lapsed":
            standing = "lapsed"
            sentence = f"The renewal date {long_date(due)} passed {plural(-days, 'day')} before the company date; lapsed."
        elif days <= RENEWAL_DAYS:
            standing = "renewal within 30 days"
            sentence = (f"Renewal due {long_date(due)}, {plural(days, 'day')} ahead, within {RENEWAL_DAYS} days"
                        + (", exactly 30" if days == RENEWAL_DAYS else "") + ".")
        else:
            standing = "registered"
            sentence = f"Renewal due {long_date(due)}, {days:,} days ahead."
    kept = {k: v for k, v in row.items() if k not in ("registered_on", "renewal_date", "holder_entity_id")
            and not (k == "status" and v is None)}
    return {**kept, **held,
            "holder": holder, "days_to_renewal": days, "renewal_standing": standing, "sentence": sentence}


def messaging_shown(d: dict, m: dict, today: str) -> dict:
    proofs = []
    for p in m["proof_points"]:
        line = claim_line(d, p["claim_id"], today)
        proofs.append({**p, "claim_standing": line["standing"], "claim_usable_today": line["usable_today"],
                       "claim_reasons": line["reasons"]})
    problems = [f"Proof point {i}, {p['claim_id']}: {p['claim_standing']}. " + " ".join(p["claim_reasons"])
                for i, p in enumerate(proofs, 1) if not p["claim_usable_today"]]
    if not m.get("promoted"):
        problems.insert(0, f"{m['product_id']} is not promoted. {m.get('not_promoted_because')}")
    return {**m, "product": product_name(d, m["product_id"]), "proof_points": proofs,
            "added_by_the_company": {"points_to_look_at": problems,
                                     "sentence": ("Every proof point names a claim usable today." if not problems else
                                                  f"{plural(len(problems), 'point')} to look at.")}}


class TextCheckBody(ForgivingModel):
    text: NeededText = Field(..., min_length=1, description="The text to check, whole, as it would be published.")
    channel: str = Field(..., description="The channel the text is for: blog post, case study, product sheet, newsletter, "
                                          "social post or trade press advertisement.")
    product_id: str | None = Field(None, description="The product the text is about, for example PRD-1704. Optional.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    @reg(app, "get", "/brand-guide", "get_brand_guide", "Get the brand guide",
         "Read the brand guide as held: the wording and voice rules BRW-1 to BRW-12, each with its topic and text (BRW-3 "
         "with the words the company does not use, BRW-6 with the units read as figures, BRW-8 with the spellings the "
         "company writes the UK way), the colours VIC-1 to VIC-5 with their names, values and use, the logo files LGF-1 to "
         "LGF-4 with their use, smallest size and clear space (held as file names and rules only; no image is made), and "
         "the channels CHN-1 to CHN-6 with their length limits. It reads only.")
    def get_brand_guide():
        rules = sorted((r for r in d().get("mk_rules", {}).values() if r["id"].startswith("BRW-")),
                       key=lambda r: int(r["id"].split("-")[1]))
        return {"rules": rules,
                "colours": sorted(d().get("mk_visual_identity", {}).values(), key=lambda x: x["id"]),
                "logo_files": sorted(d().get("mk_logo_files", {}).values(), key=lambda x: x["id"]),
                "channels": sorted(d().get("mk_channels", {}).values(), key=lambda x: x["id"]),
                "sentence": "The brand guide as held. " + NOTHING_SENT}

    @reg(app, "get", "/brand-register", "list_brand_register", "List the brand names and web domains",
         "List the company's brand names and web domains (BNR-7101 to BNR-7108), each with its kind, the dates it was "
         "registered and is due for renewal, the entity that holds it, the days from the company date to the renewal, "
         "and its standing: registered, renewal within 30 days (exactly 30 included), lapsed, or no renewal date. Where "
         "the legal system's IP register holds the entry (legal_ip_id), the dates and the holder are read from it and "
         "not copied; a holder that is a person and not an entity of the group is said so. Filters, all optional: a kind "
         "(word mark, device mark, trade name, web domain) and a standing. It reads only and renews nothing.")
    def list_brand_register(kind: str | None = Query(None, description="word mark, device mark, trade name or web domain."),
                            standing: str | None = Query(None, description="registered, renewal within 30 days, lapsed or "
                                                                            "no renewal date.")):
        items = [renewal_of(d(), r, today()) for r in sorted(d().get("mk_brand_register", {}).values(), key=lambda r: r["id"])]
        items = [x for x in items if (not kind or flat(x["kind"]) == flat(kind))
                 and (not standing or flat(x["renewal_standing"]) == flat(standing))]
        return found(items, looked_for(kind=kind, standing=standing), "brand name or domain")

    @reg(app, "get", "/product-messaging", "list_product_messaging", "List the product messaging",
         "List the messaging of each product of the price book (PMS-1701 to PMS-1709): the product as the sales system "
         "names it, whether it is promoted, who it is for, the problem it solves and three proof points, each naming a "
         "claim of the register with that claim's standing today and whether it is usable. A proof point whose claim is "
         "not usable is named under points_to_look_at. Filter, optional: promoted (true or false). It reads only.")
    def list_product_messaging(promoted: bool | None = Query(None, description="true for the promoted products only, false "
                                                                                 "for those not promoted.")):
        items = [messaging_shown(d(), m, today()) for m in sorted(d().get("mk_product_messaging", {}).values(),
                                                                   key=lambda m: m["id"])
                 if promoted is None or bool(m.get("promoted")) == promoted]
        return found(items, looked_for(promoted=None if promoted is None else str(promoted).lower()), "product messaging")

    @reg(app, "get", "/product-messaging/{product_id}", "get_product_messaging", "Get one product's messaging",
         "Read the messaging of one product, by the product's id (PRD-1701 to PRD-1709) or the messaging's id (PMS-1701 to "
         "PMS-1709): who it is for, the problem it solves, the three proof points with each claim's standing today, and "
         "under added_by_the_company the points to look at (a claim that is expired, withdrawn, waiting, needs legal "
         "sign-off or differs from its source; a product that is not promoted). A product not held answers 404 with the "
         "id written out. It reads only.")
    def get_product_messaging(product_id: str = Path(..., description="The product's id, for example PRD-1703, or the "
                                                                       "messaging's id, PMS-1703.")):
        pid = upper(product_id).replace("PMS-", "PRD-")
        m = next((x for x in d().get("mk_product_messaging", {}).values() if x["product_id"] == pid), None)
        if m is None:
            one(d(), "mk_product_messaging", "product messaging", upper(product_id))
        return messaging_shown(d(), m, today())

    @reg(app, "get", "/claims", "list_claims", "List or find the claims of the register",
         "List the claims register (MCL-7201 to MCL-7224), each with its text, the figure it states, its products, its "
         "kind (product, standard, service, customer, comparative, company), the source on file, who approved it and "
         "when, its expiry date and its status as held; and, worked out for the company date, its standing (approved, "
         "expired, withdrawn, waiting for approval, needs legal sign-off), whether its figure agrees with its source and "
         "whether it is usable today. Filters, all optional: a standing, a product and words (any word of the text). It "
         "reads only.")
    def list_claims(standing: str | None = Query(None, description="approved, expired, withdrawn, waiting for approval or "
                                                                    "needs legal sign-off."),
                    product_id: str | None = Query(None, description="Only the claims of this product, for example PRD-1701."),
                    words: str | None = Query(None, description="Words to look for; a claim matches when any word is in its "
                                                                "text.")):
        items = []
        for c in sorted(d().get("mk_claims", {}).values(), key=lambda c: c["id"]):
            s = claim_standing(d(), c, today())
            if standing and flat(s["standing"]) != flat(standing):
                continue
            if product_id and upper(product_id) not in c.get("products", []):
                continue
            if not any_word(words, c["text"]):
                continue
            items.append({**c, **s})
        return found(items, looked_for(words, standing=standing, product=product_id), "claim")

    @reg(app, "get", "/claims/{claim_id}", "get_claim", "Get one claim with its source",
         "Read one claim of the register whole: its text, figure, products and phrases (the words that show the claim is "
         "stated), its approver by name and the date, its expiry and status; the source on file as held (its kind, title, "
         "who issued it and when, and the figures it records), and where the source is the case note of a customer "
         "reference, the sales system's reference read through the store (the customer, the kinds of use agreed and when "
         "the consent ends, never the contact). Under added_by_the_company: the standing today, whether it is usable, the "
         "figure against the source's (agrees, differs, not in the source, no figure) and the reasons. A claim not held "
         "answers 404 with the id written out. It reads only.")
    def get_claim(claim_id: str = Path(..., description="The claim's id, for example MCL-7208.")):
        c = one(d(), "mk_claims", "claim", claim_id)
        s = claim_standing(d(), c, today())
        fig = figure_against_source(d(), c)
        approver = named(d(), c["approved_by"]) if c.get("approved_by") else "no approver recorded"
        signed = (f"{named(d(), c['legal_sign_off']['by'])} on {long_date(c['legal_sign_off']['on'])}"
                  if c.get("legal_sign_off") else ("none recorded" if c.get("names_competitor") else "not needed"))
        return {**c, "products_named": [product_label(d(), p) for p in c.get("products", [])], "approver": approver,
                "legal_sign_off_written_out": signed, "source": source_of(d(), c),
                "added_by_the_company": {**s, "figure_sentence": fig["sentence"],
                                         "sentence": f"{c['id']}: {s['standing']}; " + ("usable today." if s["usable_today"]
                                                                                        else "not usable today.")}}

    @reg(app, "post", "/text-checks", "check_marketing_text", "Check a piece of text against the brand guide and the "
         "claims register (reads only)",
         "Check a piece of text, sent whole in the body with its channel and, optionally, its product. The answer gives: "
         "each claim of the register the text states (found by the claim's phrases, case and spacing aside) with its "
         "standing and whether it is usable today; claims of another product than the one named; every figure in the "
         "text (a number with one of the units of BRW-6, or an amount in USD) with the usable claims that hold it, and "
         "figures_not_held, those no usable claim holds; every word or spelling the brand guide bars (BRW-3, BRW-8); any "
         "product named that is not promoted; and the length in words or characters against the channel's limit (at the "
         "limit is within). findings lists each point to correct in one line, and nothing_to_correct is true when there "
         "is none. The sums and the matching are done in code. It reads only: nothing is saved, published or sent. A "
         "channel not held is refused with 422 and the channels listed, and so is a figure of more than 15 digits before "
         "the decimal point; a product not held answers 404.")
    def check_marketing_text(body: TextCheckBody):
        return text_check(d(), body.text, body.channel, body.product_id, today())


__all__ = ["register", "renewal_of", "messaging_shown", "RENEWAL_DAYS"]

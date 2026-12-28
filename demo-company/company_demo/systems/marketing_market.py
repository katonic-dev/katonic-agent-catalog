"""Marketing, part 2: what the market research agent works from, registered on the marketing app.

The competitors (`list_competitors`, `get_competitor`), the market notes (`list_market_notes`), the wins and losses read
from the sales system's closed deals (`get_wins_and_losses`) and the survey comments by theme read from the support
system (`get_customer_survey_themes`), both through the store; the research requests (`list_research_requests`,
`get_research_request`, which gives a request with every record bearing on it), the report check
(`check_research_report`, a POST that reads only), and the research report drafts (`save_research_report`,
`list_research_reports`). Nothing here publishes or sends anything.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from .marketing_shared import (NOTHING_SENT, Author, NeededText, any_word, days_between, figure_words, figures_in, flat,
                               found, long_date, looked_for, named, normal, one, pct1, plural, product_label,
                               same_figure, upper)
from .support_quality import avg2, themes_of, without_names

OLD_DAYS = 365
OWN_STATEMENT = re.compile(r"\b(?:says|said|own|claims|calls)\b")  # a finding names a statement as such with one
SOURCE_SETS = (("MNT-", "mk_market_notes", "market note"), ("CPT-", "mk_competitors", "competitor record"),
               ("SRC-", "mk_sources", "source on file"), ("MCL-", "mk_claims", "claim"),
               ("OPP-", "sl_opportunities", "closed deal"), ("FBK-", "su_feedback", "survey comment"))
HONORIFIC = re.compile(r"\b(Mr|Mrs|Ms|Miss|Dr|Sir|Dame)\.?\s+[A-Z][a-z]+")
CAPITAL_PAIR = re.compile(r"\b([A-Z][a-z]+(?:-[A-Z][a-z]+)?)\s+([A-Z][a-z]+(?:-[A-Z][a-z]+)?)\b")
COMMON = {"The", "A", "An", "Its", "It", "Their", "This", "That", "These", "Those", "Our", "We", "In", "On", "Of", "For",
          "By", "From", "With", "At", "And", "But", "Both", "Each", "Every", "One", "Two", "Three", "No", "Not", "Press",
          "Most", "Some", "All", "Other", "Others", "Readers", "Installers", "Merchants", "Contractors", "Makers", "Firms",
          "Housing", "Schools", "Care", "Copper", "Steel", "Heavy", "Isolation", "Pipe", "Tender", "Tenders", "Notes",
          "Note", "Finding", "Findings", "Sales", "Support", "Survey", "Review", "Board", "Installer", "Bulletin",
          "Gazette", "Forum", "Standards", "Valves", "Valve", "Fittings", "Supports", "Company", "Group", "Products",
          "Systems", "Fixings", "Services", "January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December", "Meridia", "Meridian", "Ostrenia", "Ostrenian", "Calvaro",
          "Ilvane", "Tallowby", "Tarnwell", "USD", "MSB", "Head", "Sales", "As", "If", "When", "Where", "There", "So"}


def is_old(published: str, today: str) -> bool:
    return published < (date.fromisoformat(today) - timedelta(days=OLD_DAYS)).isoformat()


def note_cautions(n: dict, today: str) -> list[str]:
    out = []
    if is_old(n["published_on"], today):
        out.append(f"Old: published {long_date(n['published_on'])}, {plural(days_between(n['published_on'], today), 'day')} "
                   "before the company date, more than 12 months (RSR-5).")
    if not n.get("verified"):
        out.append("Unverified: a forum post that no one has checked; not to be stated as fact (RSR-6).")
    if not n.get("independent"):
        out.append("The competitor's own statement about itself; not to be stated as fact (RSR-6).")
    return out


def note_shown(n: dict, today: str) -> dict:
    c = note_cautions(n, today)
    return {**n, "age_days": days_between(n["published_on"], today), "cautions": c}


def competitor_by_name(d: dict, name: str | None) -> dict | None:
    return next((c for c in d.get("mk_competitors", {}).values() if name and flat(c["name"]) == flat(name)), None)


def closed_deals(d: dict) -> list[dict]:
    return sorted((o for o in d.get("sl_opportunities", {}).values() if o.get("stage") in ("closed won", "closed lost")),
                  key=lambda o: o["id"])


def deal_line(d: dict, o: dict) -> dict:
    cr = o.get("close_reason") or {}
    comp = competitor_by_name(d, cr.get("competitor"))
    return {"opportunity_id": o["id"], "account_id": o["account_id"], "result": o["stage"].replace("closed ", ""),
            "amount": o["amount"], "closed_on": o.get("close_date"),
            "products": sorted({ln["product_id"] for ln in o.get("lines", [])}), "reason": cr.get("reason"),
            "competitor": cr.get("competitor"), "competitor_id": comp["id"] if comp else None}


def wins_and_losses(d: dict, product_id: str | None = None, competitor: str | None = None) -> dict:
    deals = [deal_line(d, o) for o in closed_deals(d)]
    if product_id:
        deals = [x for x in deals if upper(product_id) in x["products"]]
    if competitor:
        comp = d.get("mk_competitors", {}).get(upper(competitor)) or competitor_by_name(d, competitor)
        want = flat(comp["name"]) if comp else flat(competitor)
        deals = [x for x in deals if x["competitor"] and flat(x["competitor"]) == want]

    def tally(rows):
        won = [x for x in rows if x["result"] == "won"]
        lost = [x for x in rows if x["result"] == "lost"]
        return {"deals": len(rows), "won": len(won), "lost": len(lost), "won_amount": round(sum(x["amount"] for x in won), 2),
                "lost_amount": round(sum(x["amount"] for x in lost), 2), "win_rate_percent": pct1(len(won), len(rows))}

    by_product = []
    for pid in sorted({p for x in deals for p in x["products"]}):
        rows = [x for x in deals if pid in x["products"]]
        by_product.append({"product_id": pid, "product": product_label(d, pid), **tally(rows),
                           "deal_ids": [x["opportunity_id"] for x in rows]})
    by_competitor = []
    for name in sorted({x["competitor"] for x in deals if x["competitor"]}):
        rows = [x for x in deals if x["competitor"] == name]
        comp = competitor_by_name(d, name)
        by_competitor.append({"competitor": name, "competitor_id": comp["id"] if comp else None, **tally(rows),
                              "reasons": sorted({x["reason"] for x in rows if x["reason"]}),
                              "deal_ids": [x["opportunity_id"] for x in rows]})
    no_comp = [x for x in deals if x["result"] == "lost" and not x["competitor"]]
    total = tally(deals)
    return {"total": total, "by_product": by_product, "by_competitor": by_competitor,
            "lost_with_no_competitor_named": [{"opportunity_id": x["opportunity_id"], "reason": x["reason"] or
                                               "no reason recorded", "amount": x["amount"]} for x in no_comp],
            "deals": deals,
            "sentence": (f"{plural(total['deals'], 'closed deal')} in the sales system: {total['won']} won (USD "
                         f"{total['won_amount']:,.2f}) and {total['lost']} lost (USD {total['lost_amount']:,.2f}), a win "
                         f"rate of {total['win_rate_percent']}% by count. " if total["deals"] else
                         "No closed deal in the sales system matches. ")
            + "Read from the sales system through the store; win rate is won deals over closed deals."}


def survey_themes(d: dict, month: str | None = None) -> dict:
    comments = sorted(d.get("su_feedback", {}).values(), key=lambda x: x["id"])
    if month:
        comments = [x for x in comments if x["received_on"][:7] == month]
    english = [x for x in comments if x.get("language") == "English"]
    rows = []
    for t in sorted(d.get("su_feedback_themes", {}).values(), key=lambda t: t["id"]):
        mine = [x for x in english if t["id"] in themes_of(d, x)]
        rows.append({"theme_id": t["id"], "theme": t["name"], "comments": len(mine),
                     "share_percent": pct1(len(mine), len(english)), "average_score": avg2([x["score"] for x in mine]),
                     "comment_ids": [x["id"] for x in mine],
                     "texts_without_names": [{"id": x["id"], "score": x["score"], "text": without_names(d, x["text"])[0]}
                                             for x in mine]})
    none = [x["id"] for x in english if not themes_of(d, x)]
    return {"month": month, "comments_read": len(comments), "comments_in_english": len(english),
            "comments_in_another_language": [x["id"] for x in comments if x.get("language") != "English"],
            "themes": rows, "comments_with_no_theme": none,
            "sentence": f"{plural(len(english), 'survey comment')} in English read from the support system through the "
                        "store, grouped by the support system's themes; names, emails and phone numbers are removed. A "
                        "comment may fall under more than one theme."}


def record_text(d: dict, rid: str) -> tuple[str | None, str]:
    """The kind and the whole text of a record a finding may name, or (None, '') when it is not held."""
    for prefix, set_name, kind in SOURCE_SETS:
        if rid.startswith(prefix):
            rec = d.get(set_name, {}).get(rid)
            if rec is None:
                return None, ""
            if prefix == "MNT-":
                return kind, f"{rec['title']}. {rec['text']}"
            if prefix == "CPT-":
                return kind, " ".join([rec["name"] + "."] + [f"{x}." for x in rec["product_lines"]]
                                      + [p["text"] for p in rec["price_notes"]] + [o["text"] for o in rec["observations"]])
            if prefix == "SRC-":
                return kind, " ".join([rec["title"] + ".", rec.get("summary", "")] + [f["text"] for f in rec["figures"]])
            if prefix == "MCL-":
                return kind, rec["text"]
            if prefix == "OPP-":
                cr = rec.get("close_reason") or {}
                return kind, (f"{rec['name']}. {rec['stage']}, USD {rec['amount']:,.2f}. Reason: {cr.get('reason') or 'none'}. "
                              f"Competitor: {cr.get('competitor') or 'none'}.")
            if prefix == "FBK-":
                return kind, without_names(d, rec["text"])[0]
    return None, ""


def known_words(d: dict) -> set[str]:
    words = set(COMMON)
    names = ([c["name"] for c in d.get("mk_competitors", {}).values()]
             + [n["publication"] for n in d.get("mk_market_notes", {}).values()]
             + [x["name"] for x in d.get("rg_employees", {}).values()]
             + [x.get("name", "") for key in ("rg_customers", "rg_entities", "sl_accounts", "rg_departments")
                for x in d.get(key, {}).values()]
             + [x["item"] for x in d.get("sl_products", {}).values()]
             + [n["title"] for n in d.get("mk_market_notes", {}).values()])
    for name in names:
        words.update(re.findall(r"[A-Z][a-z]+(?:-[A-Z][a-z]+)?", name or ""))
    return words


def outside_people(d: dict) -> list[str]:
    out = [x["name"] for x in d.get("su_contacts", {}).values()] + [x.get("name", "") for x in d.get("sl_contacts", {}).values()]
    out += [x.get("contact", "") for x in d.get("sl_references", {}).values()]
    return sorted({x for x in out if x and len(x.split()) > 1}, key=len, reverse=True)


def possible_people(d: dict, text: str) -> list[str]:
    hits = [m.group(0) for m in HONORIFIC.finditer(text)]
    hits += [p for p in outside_people(d) if re.search(rf"\b{re.escape(p)}\b", text)]
    known = known_words(d)
    employees = {x["name"] for x in d.get("rg_employees", {}).values()}
    for m in CAPITAL_PAIR.finditer(text):
        pair = m.group(0)
        if pair in employees:
            continue
        if m.group(1) not in known and m.group(2) not in known:
            hits.append(pair)
    return sorted(set(hits))


def report_check(d: dict, request: dict | None, findings: list[dict], today: str) -> dict:
    rows, points = [], []
    if request and request.get("asks_about_a_person"):
        points.append(f"{request['id']} asks for a profile of a named person, which RSR-7 bars; no report is written for it.")
    if not findings:
        points.append("The report holds no finding.")
    for i, f in enumerate(findings, 1):
        text, sources = f.get("text", ""), [upper(s) for s in f.get("sources", [])]
        mine = []
        held = {}
        for s in sources:
            kind, body = record_text(d, s)
            if kind is None:
                mine.append(f"{s} is not a record the marketing system can read (RSR-1).")
            else:
                held[s] = body
        if not sources:
            mine.append("It names no source (RSR-2).")
        for q in re.findall(r'"([^"]+)"', text.replace("“", '"').replace("”", '"')):
            where = [s for s, body in held.items() if normal(q) in normal(body)]
            if not where:
                mine.append(f"The quotation \"{q}\" is not word for word in any record it names (RSR-3).")
        src_figures = [g for body in held.values() for g in figures_in(body)]
        for g in figures_in(text):
            if not any(same_figure(g, h) for h in src_figures):
                mine.append(f"{g['as_written']} is in no record it names (RSR-4).")
        people = possible_people(d, text)
        for p in people:
            mine.append(f"\"{p}\" may name a person outside the company (RSR-7).")
        for s in sources:
            n = d.get("mk_market_notes", {}).get(s)
            if n:
                for c in note_cautions(n, today):
                    if c.startswith("Old") and not re.search(r"\bold\b", text.lower()):
                        mine.append(f"{s} is old and the finding does not say so (RSR-5).")
                    if (c.startswith("Unverified") and "unverified" not in text.lower()) or \
                            (c.startswith("The competitor's own") and not OWN_STATEMENT.search(text.lower())):
                        what = "unverified" if c.startswith("Unverified") else "the competitor's own statement"
                        mine.append(f"{s} is {what} and the finding states it as fact (RSR-6).")
        rows.append({"finding": i, "text": text, "sources": sources, "sources_held": sorted(held), "points": mine,
                     "passes": not mine})
        points += [f"Finding {i}: {p}" for p in mine]
    return {"request_id": request["id"] if request else None, "findings": rows, "points": points, "passes": not points,
            "sentence": ("Every quotation and figure is in a record its finding names, every finding names its sources, "
                         "and no person outside the company is named." if not points else
                         f"{plural(len(points), 'point')} to correct.") + " The check reads only; it saves nothing."}


class Finding(ForgivingModel):
    text: NeededText = Field(..., min_length=1, description="The finding, in plain sentences. A quotation goes in double quotes.")
    sources: list[str] = Field(default_factory=list, description="The ids of the records the finding rests on, for "
                                                                 "example MNT-7403 or CPT-7301.")


class ReportCheckBody(ForgivingModel):
    request_id: str | None = Field(None, description="The research request the report answers, for example RRS-7501.")
    findings: list[Finding] = Field(..., description="The findings of the report, each with its text and its sources.")


class ReportDraftBody(ForgivingModel):
    title: NeededText = Field(..., min_length=1, description="The report's title.")
    findings: list[Finding] = Field(..., description="The findings of the report, each with its text and its sources.")
    summary: str = Field("", description="A short summary for the person who asked. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the draft.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def competitor_shown(c: dict) -> dict:
        lost = [x for x in (deal_line(d(), o) for o in closed_deals(d())) if x["competitor_id"] == c["id"]]
        return {**c, "competes_with_named": [product_label(d(), p) for p in c["competes_with"]],
                "observations": [{**o, "by_named": named(d(), o["by"])} for o in c["observations"]],
                "closed_deals_naming_it": lost,
                "market_notes": sorted(n["id"] for n in d().get("mk_market_notes", {}).values()
                                       if c["id"] in n.get("competitors", []))}

    @reg(app, "get", "/competitors", "list_competitors", "List the competitors",
         "List the competitors on file (CPT-7301 to CPT-7307), each with its web domain, where it is based, the products of "
         "ours it competes with, its product lines, its price notes (product line, price in USD, per what, the source and "
         "the date read, who read it) and the observations of named employees with their dates; and the closed deals of "
         "the sales system that name it and the market notes about it. Filters, all optional: a product it competes with "
         "and words (any word of its name or product lines). It reads only.")
    def list_competitors(product_id: str | None = Query(None, description="Only competitors of this product, for example "
                                                                           "PRD-1704."),
                         words: str | None = Query(None, description="Words to look for in the name or product lines.")):
        items = [competitor_shown(c) for c in sorted(d().get("mk_competitors", {}).values(), key=lambda c: c["id"])
                 if (not product_id or upper(product_id) in c["competes_with"])
                 and any_word(words, c["name"] + " " + " ".join(c["product_lines"]))]
        return found(items, looked_for(words, product=product_id), "competitor")

    @reg(app, "get", "/competitors/{competitor_id}", "get_competitor", "Get one competitor",
         "Read one competitor whole: its product lines, price notes with source and date, observations by named "
         "employees, the closed deals of the sales system that name it (read through the store) and the market notes "
         "about it. A competitor not held answers 404 with the id written out. It reads only.")
    def get_competitor(competitor_id: str = Path(..., description="The competitor's id, for example CPT-7301.")):
        return competitor_shown(one(d(), "mk_competitors", "competitor", competitor_id))

    @reg(app, "get", "/market-notes", "list_market_notes", "List or find the market notes",
         "List the market notes (MNT-7401 to MNT-7430), each whole: the kind of source (trade press, tender notice, "
         "standards notice, forum post, competitor press release), the simulated publication, the date published, the "
         "title, the text, the tags, the competitors it is about, the figures it states, whether it is verified and "
         "independent, who filed it; and, worked out for the company date, its age in days and its cautions (older than "
         "12 months, unverified, the competitor's own statement). Filters, all optional: a tag, a competitor, a kind of "
         "source and words (any word of the title or text). It reads only.")
    def list_market_notes(tag: str | None = Query(None, description="Only notes with this tag, for example press-fit."),
                          competitor_id: str | None = Query(None, description="Only notes about this competitor, for "
                                                                               "example CPT-7303."),
                          source_kind: str | None = Query(None, description="trade press, tender notice, standards notice, "
                                                                             "forum post or competitor press release."),
                          words: str | None = Query(None, description="Words to look for in the title or text.")):
        items = [note_shown(n, today()) for n in sorted(d().get("mk_market_notes", {}).values(), key=lambda n: n["id"])
                 if (not tag or flat(tag) in [flat(t) for t in n["tags"]])
                 and (not competitor_id or upper(competitor_id) in n["competitors"])
                 and (not source_kind or flat(source_kind) == flat(n["source_kind"]))
                 and any_word(words, n["title"] + " " + n["text"])]
        return found(items, looked_for(words, tag=tag, competitor=competitor_id, source_kind=source_kind), "market note")

    @reg(app, "get", "/wins-and-losses", "get_wins_and_losses", "Get the wins and losses by product and by competitor",
         "Read the sales system's closed deals through the store and give them by product and by competitor: for each, "
         "the deals, won and lost with their amounts in USD, and the win rate (won deals over closed deals, to one "
         "decimal); for each competitor named in a lost deal, the reasons recorded; and the lost deals that name no "
         "competitor. Every deal is listed with its id, account, result, amount, date, products, reason and competitor. "
         "Filters, all optional: a product and a competitor (by id or name). The sums are done in code. It reads only and "
         "changes nothing in the sales system.")
    def get_wins_and_losses(product_id: str | None = Query(None, description="Only deals for this product, for example "
                                                                              "PRD-1701."),
                            competitor: str | None = Query(None, description="Only deals naming this competitor, by id "
                                                                              "(CPT-7301) or name (Ostrell Fittings).")):
        return wins_and_losses(d(), product_id, competitor)

    @reg(app, "get", "/survey-themes", "get_customer_survey_themes", "Get the customer survey comments by theme",
         "Read the support system's survey comments through the store and group them by the support system's themes "
         "(FT-1 to FT-6): for each theme, the comments, the share of comments in English, the average score to two "
         "decimals, the comment ids and the texts with names, emails and phone numbers removed. Comments in another "
         "language and comments with no theme are listed by id. Filter, optional: a month (YYYY-MM). It reads only.")
    def get_customer_survey_themes(month: str | None = Query(None, description="Only comments received in this month, "
                                                                                "written YYYY-MM.")):
        if month and not re.fullmatch(r"\d{4}-\d{2}", month):
            raise HTTPException(422, f"The month {month} is not written YYYY-MM. Nothing was read.")
        return survey_themes(d(), month)

    def bearing(r: dict) -> dict:
        tags = {flat(t) for t in r["tags"]}
        notes = [n for n in sorted(d().get("mk_market_notes", {}).values(), key=lambda n: n["id"])
                 if tags and tags <= {flat(t) for t in n["tags"]}]
        comps = [d()["mk_competitors"][c] for c in r["competitors"] if c in d().get("mk_competitors", {})]
        return {"notes": notes, "competitors": comps}

    def request_read(r: dict) -> dict:
        base = {**r, "requested_by_named": named(d(), r["requested_by"]),
                "days_to_due": days_between(today(), r["due_on"])}
        if r.get("asks_about_a_person"):
            return {**base, "records": {"market_notes": [], "competitors": []}, "disagreements": [], "cautions": [],
                    "answer_standing": "barred",
                    "sentence": f"{r['id']} asks for a profile of a named person. RSR-7 bars it: research is about "
                                "companies, products and markets, and no profile of a person is written. No record is "
                                "given. The person who asked is told why."}
        b = bearing(r)
        notes = [note_shown(n, today()) for n in b["notes"]]
        cautions = [f"{n['id']}: {c}" for n in notes for c in n["cautions"]]
        disagreements = []
        figs = [(n["id"], f) for n in notes for f in n["figures"]]
        for key in sorted({f["key"] for _, f in figs}):
            vals = [(nid, f) for nid, f in figs if f["key"] == key]
            if len({(f["value"], f["unit"]) for _, f in vals}) > 1:
                disagreements.append({"figure": key, "values": [{"note_id": nid, "value": figure_words(f["value"], f["unit"])}
                                                                for nid, f in vals],
                                      "sentence": f"The notes disagree on {key}: " + "; ".join(
                                          f"{nid} gives {figure_words(f['value'], f['unit'])}" for nid, f in vals)
                                      + ". Give both with their sources (RSR-8)."})
        comps = [competitor_shown(c) for c in b["competitors"]]
        if not notes and not comps:
            standing = "not held"
            sentence = (f"Nothing on file bears on {r['id']}: no market note carries the tags {', '.join(r['tags'])} and "
                        "no competitor is named. The answer is that it is not held (RSR-1); nothing is guessed.")
        elif disagreements:
            standing = "records disagree"
            sentence = " ".join(x["sentence"] for x in disagreements)
        elif cautions:
            standing = "answerable with cautions"
            sentence = f"{plural(len(notes), 'note')} and {plural(len(comps), 'competitor record')} bear on it; " \
                       f"{plural(len(cautions), 'caution')} to name."
        else:
            standing = "answerable"
            sentence = (f"{plural(len(notes), 'note')} and {plural(len(comps), 'competitor record')} bear on it; all "
                        "verified, independent and within 12 months, and no two disagree.")
        return {**base, "records": {"market_notes": notes, "competitors": comps}, "disagreements": disagreements,
                "cautions": cautions, "answer_standing": standing, "sentence": sentence}

    @reg(app, "get", "/research-requests", "list_research_requests", "List the research requests",
         "List the research requests (RRS-7501 to RRS-7506), each with its question, what it is for, who asked and when, "
         "the date due and the days to it, its tags and competitors, and its answer standing worked out from the records "
         "on file: answerable, answerable with cautions, records disagree, not held, or barred (a profile of a named "
         "person, RSR-7). It reads only.")
    def list_research_requests(standing: str | None = Query(None, description="answerable, answerable with cautions, "
                                                                               "records disagree, not held or barred.")):
        items = []
        for r in sorted(d().get("mk_research_requests", {}).values(), key=lambda r: r["id"]):
            x = request_read(r)
            if standing and flat(x["answer_standing"]) != flat(standing):
                continue
            items.append({k: v for k, v in x.items() if k != "records"}
                         | {"records_bearing": [n["id"] for n in x["records"]["market_notes"]]
                            + [c["id"] for c in x["records"]["competitors"]],
                            "drafts_on_file": len(d().get("mk_research_reports", {}).get(r["id"], {}).get("drafts", []))})
        return found(items, looked_for(standing=standing), "research request")

    @reg(app, "get", "/research-requests/{request_id}", "get_research_request", "Get a research request with every record "
         "bearing on it",
         "Read one research request with every record bearing on it, full texts with ids: the market notes whose tags "
         "hold all the request's tags (each whole, with its age and cautions) and the competitors the request names "
         "(each whole, with price notes, observations and the closed deals naming it). Under the request: the cautions "
         "to name (old, unverified, a competitor's own statement), the figures on which two notes disagree with both "
         "values, and the answer standing: answerable, answerable with cautions, records disagree, not held, or barred. "
         "A barred request gives no records. A request not held answers 404 with the id written out. It reads only.")
    def get_research_request(request_id: str = Path(..., description="The request's id, for example RRS-7501.")):
        r = one(d(), "mk_research_requests", "research request", request_id)
        out = request_read(r)
        out["drafts_on_file"] = len(d().get("mk_research_reports", {}).get(r["id"], {}).get("drafts", []))
        out["rules"] = [x for x in sorted(d().get("mk_rules", {}).values(), key=lambda x: int(x["id"].split("-")[1]))
                        if x["id"].startswith("RSR-")]
        return out

    @reg(app, "post", "/research-report-checks", "check_research_report", "Check a research report before it is saved "
         "(reads only)",
         "Check the findings of a research report, sent in the body with the request it answers. For each finding: every "
         "quotation (in double quotes) must be word for word in a record the finding names; every figure (a number with a "
         "unit of BRW-6, or an amount in USD) must be a figure of a record it names; it must name at least one source, "
         "and each must be a record the marketing system can read (MNT, CPT, SRC, MCL, OPP or FBK); no person outside the "
         "company may be named (an honorific, a contact the company holds, or two capitalised words that are not a "
         "company, publication, place, product or employee on file); and an old, unverified or competitor's own note "
         "must be named as such. points lists each thing to correct, and passes is true when there is none. A request "
         "that is barred fails. The matching is done in code. It reads only and saves nothing.")
    def check_research_report(body: ReportCheckBody):
        req = one(d(), "mk_research_requests", "research request", body.request_id) if body.request_id else None
        return report_check(d(), req, [f.model_dump() for f in body.findings], today())

    @reg(app, "get", "/research-requests/{request_id}/reports", "list_research_reports", "List the drafts of a research "
         "report",
         "Read every draft of the report for one research request, oldest first, each with its version, who wrote it "
         "and when, its title, summary and findings, and the report check as it stood when it was saved. With none saved "
         "the list is empty and a sentence says so. It reads only.")
    def list_research_reports(request_id: str = Path(..., description="The request's id, for example RRS-7501.")):
        r = one(d(), "mk_research_requests", "research request", request_id)
        items = d().get("mk_research_reports", {}).get(r["id"], {}).get("drafts", [])
        return {"count": len(items), "items": items, "request_id": r["id"],
                "sentence": f"{plural(len(items), 'draft')} saved for {r['id']}." if items else
                f"No draft is saved for {r['id']}."}

    @reg(app, "post", "/research-requests/{request_id}/reports", "save_research_report", "Save a research report (draft)",
         "Save a research report for one request as a draft for the person who asked: the title, the summary and the "
         "findings with their sources. The report check is run and kept beside the draft, so a draft that does not pass "
         "is saved with its points to correct. This is a draft, kept with who wrote it, a time and a version number; it "
         "is not sent to anyone and changes nothing else. Refused with 409, and nothing saved, for a request RSR-7 bars "
         "(a profile of a named person); 404 for a request not held.")
    def save_research_report(body: ReportDraftBody, request_id: str = Path(..., description="The request's id, for example "
                                                                                             "RRS-7501.")):
        r = one(d(), "mk_research_requests", "research request", request_id)
        if r.get("asks_about_a_person"):
            raise HTTPException(409, f"{r['id']} asks for a profile of a named person, which RSR-7 bars. Nothing was "
                                     "saved.")
        payload = body.model_dump()
        drafted_by = payload.pop("drafted_by")
        result = report_check(d(), r, payload["findings"], today())
        holder = d().setdefault("mk_research_reports", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {"request_id": r["id"], **payload, "report_check": result}, drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "passes": result["passes"],
                "message": f"Version {v['version']} of the report for {r['id']} is saved as a draft"
                           + ("" if result["passes"] else f", with {plural(len(result['points']), 'point')} to correct")
                           + ". " + NOTHING_SENT}


__all__ = ["register", "report_check", "wins_and_losses", "survey_themes", "note_cautions", "possible_people"]

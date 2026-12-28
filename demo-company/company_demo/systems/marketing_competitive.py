"""Marketing, part 7: how the company stands beside its competitors, registered on the marketing app.

The tracked buyer questions with their standing in the newest month (`list_tracked_questions`), one question with every
capture of every month (`get_tracked_question`), the figures of a month across the questions, by engine, by competitor
and by page, with the gaps (`get_answer_visibility`) and the visibility report drafts (`save_visibility_report`); the
battlecards with whether each is stale (`list_battlecards`), one battlecard with its sections, the records dated after
its last review, the wins and losses and the competitor change notes (`get_battlecard`) and the battlecard update drafts
(`save_battlecard_update`). The competitors, the market notes, the brand register and the content library are read from
the other parts, and the closed deals from the sales system through the store. Every count, rate and count of days is
done here, in code. Nothing here publishes, posts, schedules or sends anything, and no battlecard is changed.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_competitive import FEWEST_DEALS_FOR_A_WIN_RATE, SECTIONS, STALE_AFTER_DAYS
from .marketing_launch import ids_of
from .marketing_market import note_cautions, wins_and_losses
from .marketing_shared import (NOTHING_SENT, Author, NeededText, days_between, flat, found, join, long_date, looked_for,
                               named, one, pct1, plural, product_label, upper)

STANDINGS = ("cited", "gap", "named, not cited", "not named")
RECORD_SETS = (("CPT-", "mk_competitors", "competitor record"), ("MNT-", "mk_market_notes", "market note"),
               ("CCN-", "mk_competitor_changes", "competitor change note"), ("OPP-", "sl_opportunities", "closed deal"),
               ("MCL-", "mk_claims", "claim"), ("SRC-", "mk_sources", "source on file"))


# ------------------------------------------------------------------ answer visibility
def months_held(d: dict) -> list[str]:
    return sorted({o["month"] for o in d.get("mk_answer_captures", {}).values()})


def engines(d: dict) -> list[dict]:
    return sorted(d.get("mk_answer_engines", {}).values(), key=lambda e: e["id"])


def competitor_name(d: dict, cid: str) -> str:
    return (d.get("mk_competitors", {}).get(cid) or {}).get("name") or cid


def page_shown(d: dict, page: dict | None) -> dict | None:
    """A page of ours as the brand register and the content library hold it."""
    if not page:
        return None
    domain = d.get("mk_brand_register", {}).get(page["domain_id"]) or {}
    piece = d.get("mk_content_library", {}).get(page.get("content_id") or "") or {}
    mess = next((m for m in d.get("mk_product_messaging", {}).values() if m["product_id"] == piece.get("product_id")), None)
    return {**page, "domain": domain.get("name"), "url": f"{domain.get('name')}{page['path']}",
            "title": piece.get("title"), "lapsed_domain": domain.get("status") == "lapsed",
            "product_not_promoted": bool(mess) and not mess.get("promoted")}


def capture_shown(d: dict, o: dict) -> dict:
    page = page_shown(d, o["tarnwell_page_cited"])
    names = [competitor_name(d, c) for c in o["competitors_named"]]
    cited = [{"competitor_id": c, "name": competitor_name(d, c),
              "domain": (d.get("mk_competitors", {}).get(c) or {}).get("web_domain")} for c in o["competitors_cited"]]
    ours = (f"The answer names Tarnwell and links to {page['url']}" if page else
            "The answer names Tarnwell and links to no page of ours" if o["tarnwell_named"] else
            "The answer does not name Tarnwell")
    theirs = ("it names no competitor" if not names else
              f"it names {join(names)} and links to " + (join([c["domain"] for c in cited]) if cited else "none of them"))
    return {**o, "engine": (d.get("mk_answer_engines", {}).get(o["engine_id"]) or {}).get("name"),
            "tarnwell_cited": bool(page), "tarnwell_page_cited": page, "competitors_named_names": names,
            "competitors_cited": cited, "answer_in_words": f"{ours}; {theirs}."}


def tally(caps: list) -> dict:
    n = len(caps)
    named_n = sum(1 for o in caps if o["tarnwell_named"])
    cited_n = sum(1 for o in caps if o["tarnwell_page_cited"])
    return {"captures": n, "tarnwell_named": named_n, "tarnwell_cited": cited_n,
            "naming_rate_percent": pct1(named_n, n), "citation_rate_percent": pct1(cited_n, n)}


def captures_of(d: dict, month: str | None = None, question_id: str | None = None, engine_id: str | None = None) -> list:
    return sorted((o for o in d.get("mk_answer_captures", {}).values()
                   if (not month or o["month"] == month) and (not question_id or o["question_id"] == question_id)
                   and (not engine_id or o["engine_id"] == engine_id)), key=lambda o: o["id"])


def question_month(d: dict, q: dict, month: str, engine_id: str | None = None) -> dict:
    """One tracked question in one month: the captures counted, the engines with no capture, and its standing."""
    caps = captures_of(d, month, q["id"], engine_id)
    wanted = [e for e in engines(d) if not engine_id or e["id"] == engine_id]
    missing = [e["id"] for e in wanted if not any(o["engine_id"] == e["id"] for o in caps)]
    t = tally(caps)
    citing = [o["engine_id"] for o in caps if o["competitors_cited"]]
    cited = sorted({c for o in caps for c in o["competitors_cited"]})
    gap = bool(citing) and not t["tarnwell_cited"]
    standing = ("cited" if t["tarnwell_cited"] else "gap" if gap else "named, not cited" if t["tarnwell_named"]
                else "not named")
    return {"question_id": q["id"], "question": q["question"], "month": month, **t, "engines_not_captured": missing,
            "engines_citing_a_competitor": len(citing), "competitors_cited": cited,
            "competitors_cited_names": [competitor_name(d, c) for c in cited],
            "competitors_named": sorted({c for o in caps for c in o["competitors_named"]}), "gap": gap,
            "standing": standing, "capture_ids": [o["id"] for o in caps]}


def month_cautions(d: dict, month: str, rows: list, caps: list) -> list[str]:
    out = []
    names = {e["id"]: e["name"] for e in engines(d)}
    for r in rows:
        for eid in r["engines_not_captured"]:
            out.append(f"{r['question_id']} holds no capture from {names[eid]} for {month}; it is not counted as not "
                       "named (ASV-3).")
    for o in caps:
        page = page_shown(d, o["tarnwell_page_cited"])
        if page and page["lapsed_domain"]:
            out.append(f"{o['id']}: {names[o['engine_id']]} cites {page['url']} for {o['question_id']}; the domain is "
                       "lapsed (ASV-5).")
        if page and page["product_not_promoted"]:
            out.append(f"{o['id']}: {names[o['engine_id']]} cites {page['url']} for {o['question_id']}; the page is about "
                       "a product that is not promoted (ASV-5).")
    return out


def visibility(d: dict, month: str, engine_id: str | None = None, product_id: str | None = None) -> dict:
    """The figures of one month: Tarnwell named and cited, by engine, by competitor, by page and by question, the gaps."""
    qs = [q for q in sorted(d.get("mk_tracked_questions", {}).values(), key=lambda q: q["id"])
          if not product_id or q["product_id"] == product_id]
    ids = {q["id"] for q in qs}
    caps = [o for o in captures_of(d, month, engine_id=engine_id) if o["question_id"] in ids]
    rows = [question_month(d, q, month, engine_id) for q in qs]
    by_engine = [{"engine_id": e["id"], "engine": e["name"], **tally([o for o in caps if o["engine_id"] == e["id"]])}
                 for e in engines(d) if not engine_id or e["id"] == engine_id]
    by_competitor = []
    for cid in sorted({c for o in caps for c in o["competitors_named"] + o["competitors_cited"]}):
        n_named = sum(1 for o in caps if cid in o["competitors_named"])
        n_cited = sum(1 for o in caps if cid in o["competitors_cited"])
        by_competitor.append({"competitor_id": cid, "name": competitor_name(d, cid), "named": n_named, "cited": n_cited,
                              "naming_rate_percent": pct1(n_named, len(caps)),
                              "citation_rate_percent": pct1(n_cited, len(caps)),
                              "questions_cited_for": sorted({o["question_id"] for o in caps if cid in o["competitors_cited"]})})
    by_competitor.sort(key=lambda x: (-x["cited"], -x["named"], x["competitor_id"]))
    pages = {}
    for o in caps:
        page = page_shown(d, o["tarnwell_page_cited"])
        if page:
            row = pages.setdefault(page["url"], {**page, "captures": 0, "question_ids": []})
            row["captures"] += 1
            if o["question_id"] not in row["question_ids"]:
                row["question_ids"].append(o["question_id"])
    wanted = {q["id"]: page_shown(d, q["page_wanted"]) for q in qs}
    gaps = [{"question_id": r["question_id"], "question": r["question"],
             "engines_citing_a_competitor": r["engines_citing_a_competitor"], "competitors_cited": r["competitors_cited"],
             "competitors_cited_names": r["competitors_cited_names"], "tarnwell_named": r["tarnwell_named"],
             "page_wanted": (wanted[r["question_id"]] or {}).get("url")}
            for r in sorted(rows, key=lambda r: (-r["engines_citing_a_competitor"], r["question_id"])) if r["gap"]]
    t = tally(caps)
    cautions = month_cautions(d, month, rows, caps)
    by_standing = {s: [r["question_id"] for r in rows if r["standing"] == s] for s in STANDINGS}
    return {"month": month, "questions": len(qs), **t, "by_engine": by_engine, "by_competitor": by_competitor,
            "pages_of_ours_cited": sorted(pages.values(), key=lambda p: (-p["captures"], p["url"])),
            "by_question": rows, "questions_by_standing": by_standing, "gaps": gaps, "cautions": cautions,
            "sentence": f"{month}: no capture is held of {plural(len(qs), 'tracked question')}, so no rate and no gap can be "
                        "stated (ASV-3). " + (f"{plural(len(cautions), 'caution')}. " if cautions else "")
                        + "A capture is a sample, not a ranking (ASV-1)." if not caps else
                        f"{month}: {plural(t['captures'], 'capture')} of {plural(len(qs), 'tracked question')}. Tarnwell "
                        f"is named in {t['tarnwell_named']} ({t['naming_rate_percent']}%) and cited in "
                        f"{t['tarnwell_cited']} ({t['citation_rate_percent']}%). "
                        + (f"{plural(len(gaps), 'gap')} (ASV-4): {', '.join(g['question_id'] for g in gaps)}. " if gaps
                           else "No gap (ASV-4). ")
                        + (f"{plural(len(cautions), 'caution')}. " if cautions else "")
                        + "A capture is a sample, not a ranking (ASV-1)."}


def month_asked(d: dict, month: str | None) -> str:
    held = months_held(d)
    if not month:
        return held[-1]
    if month.strip() not in held:
        raise HTTPException(422, f"No capture is held for the month {month}. The months held are {', '.join(held)}. "
                                 "Nothing was read.")
    return month.strip()


def engine_asked(d: dict, engine: str | None) -> str | None:
    if not engine:
        return None
    for e in engines(d):
        if upper(engine) == e["id"] or flat(engine) == flat(e["name"]) or flat(engine) == flat(e["name"].split()[-1]):
            return e["id"]
    raise HTTPException(422, f"No answer engine named {engine}. Use one of: "
                             f"{', '.join(e['name'] + ' (' + e['id'] + ')' for e in engines(d))}. Nothing was read.")


class ReportBody(ForgivingModel):
    month: str | None = Field(None, description="The month the report is for, as YYYY-MM. Leave out for the newest "
                                                "month held.")
    title: str = Field("", description="The report's title. May be empty.")
    text: NeededText = Field(..., min_length=1, description="The whole text of the report as written.")
    gap_question_ids: list[str] | str = Field(default_factory=list, description="The tracked questions the report names "
                                              "as gaps, by id, for example TQN-8602, as a list or separated by commas.")
    drafted_by: Author = Field("agent", description="Who or what wrote the report.")


# ------------------------------------------------------------------ battlecards
def record_of(d: dict, rid: str):
    for prefix, set_name, kind in RECORD_SETS:
        if rid.startswith(prefix):
            return d.get(set_name, {}).get(rid), kind
    return None, "record"


def change_shown(d: dict, n: dict, reviewed: str | None = None) -> dict:
    notes = []
    if not n["verified"]:
        notes.append(f"{n['id']} is unverified; it is not stated as fact (BTC-3).")
    if n["competitors_own_statement"]:
        notes.append(f"{n['id']} is the competitor's own statement about itself; it is not stated as fact (BTC-3).")
    out = {**n, "noted_by_named": named(d, n["noted_by"]), "to_name_as_such": notes}
    if reviewed is not None:
        out["after_the_last_review"] = n["noted_on"] > reviewed
    return out


def records_since(d: dict, comp: dict, reviewed: str) -> list[dict]:
    """Every record about a competitor dated after a day: the observations and price notes of its record, its change
    notes, the market notes and the closed deals that name it."""
    cid = comp["id"]
    out = [{"record_id": cid, "kind": "observation", "dated": o["on"], "text": o["text"]}
           for o in comp.get("observations", []) if o["on"] > reviewed]
    out += [{"record_id": cid, "kind": "price note", "dated": p["read_on"], "text": p["text"]}
            for p in comp.get("price_notes", []) if p["read_on"] > reviewed]
    out += [{"record_id": n["id"], "kind": "competitor change note", "dated": n["noted_on"], "text": n["text"]}
            for n in d.get("mk_competitor_changes", {}).values() if n["competitor_id"] == cid and n["noted_on"] > reviewed]
    out += [{"record_id": n["id"], "kind": "market note", "dated": n["published_on"], "text": n["title"]}
            for n in d.get("mk_market_notes", {}).values() if cid in n.get("competitors", []) and n["published_on"] > reviewed]
    out += [{"record_id": x["opportunity_id"], "kind": "closed deal", "dated": x["closed_on"],
             "text": f"{x['result']}, USD {x['amount']:,.2f}, reason: {x['reason'] or 'none recorded'}"}
            for x in wins_and_losses(d, competitor=cid)["deals"] if x["closed_on"] and x["closed_on"] > reviewed]
    return sorted(out, key=lambda x: (x["dated"], x["record_id"], x["kind"]))


def section_read(d: dict, comp: dict, s: dict, today: str) -> dict:
    name = s["section"]
    points, records, as_such = [], [], []
    if not s["record_ids"]:
        points.append(f"The section {name} names no record (BTC-3).")
    for rid in s["record_ids"]:
        rec, kind = record_of(d, rid)
        records.append({"id": rid, "kind": kind, "held": rec is not None})
        if rec is None:
            points.append(f"{rid}, named by the section {name}, is not held (BTC-3).")
        elif kind == "market note":
            as_such += [f"{rid}: {c}" for c in note_cautions(rec, today)]
        elif kind == "competitor change note":
            as_such += change_shown(d, rec)["to_name_as_such"]
    for p in s.get("prices", []):
        note = next((x for x in comp.get("price_notes", []) if flat(x["product_line"]) == flat(p["product_line"])), None)
        if note is None:
            points.append(f"The card gives {p['product_line']} at USD {p['price']:,.2f}; the competitor record holds no "
                          "price note for it (BTC-4).")
        elif float(note["price"]) != float(p["price"]):
            points.append(f"The card gives {p['product_line']} at USD {p['price']:,.2f}; the competitor record's price "
                          f"note gives USD {note['price']:,.2f}, from {note['source']}, read on "
                          f"{long_date(note['read_on'])}. The record stands (BTC-4).")
    return {**s, "records": records, "records_to_name_as_such": as_such, "points": points}


def wins_losses_of(d: dict, comp: dict) -> dict:
    w = wins_and_losses(d, competitor=comp["id"])
    t = w["total"]
    stated = t["deals"] >= FEWEST_DEALS_FOR_A_WIN_RATE
    if not t["deals"]:
        sentence = f"No closed deal of the sales system names {comp['name']}."
    else:
        sentence = (f"{plural(t['deals'], 'closed deal')} of the sales system "
                    f"{'names' if t['deals'] == 1 else 'name'} {comp['name']}: {t['won']} won (USD "
                    f"{t['won_amount']:,.2f}) and {t['lost']} lost (USD {t['lost_amount']:,.2f}). "
                    + (f"Win rate {t['win_rate_percent']}% by count." if stated else
                       f"Fewer than {FEWEST_DEALS_FOR_A_WIN_RATE}; no win rate is stated and no pattern is drawn (BTC-5)."))
    return {"deals": t["deals"], "won": t["won"], "lost": t["lost"], "won_amount": t["won_amount"],
            "lost_amount": t["lost_amount"], "win_rate_stated": stated,
            "win_rate_percent": t["win_rate_percent"] if stated else None,
            "deal_lines": [{k: v for k, v in x.items() if k != "account_id"} for x in w["deals"]],
            "read_from": "the sales system, through the store", "sentence": sentence}


def card_read(d: dict, card: dict, today: str) -> dict:
    """One battlecard with whether it is stale and why, its sections against the records, and what bears on it."""
    comp = d.get("mk_competitors", {}).get(card["competitor_id"]) or {"id": card["competitor_id"], "name": card["competitor_id"]}
    reviewed = card["last_reviewed_on"]
    age = days_between(reviewed, today)
    since = records_since(d, comp, reviewed)
    because = []
    if age > STALE_AFTER_DAYS:
        because.append(f"Last reviewed on {long_date(reviewed)}, {plural(age, 'day')} before the company date, more than "
                       f"{STALE_AFTER_DAYS} (BTC-2).")
    if since:
        ids = []
        for x in since:
            if x["record_id"] not in ids:
                ids.append(x["record_id"])
        because.append(f"{plural(len(since), 'record')} about {comp['name']} dated after the last review (BTC-2): "
                       f"{', '.join(ids)}.")
    stale = bool(because)
    sections = [section_read(d, comp, s, today) for s in card["sections"]]
    points = [p for s in sections for p in s["points"]]
    notes = [change_shown(d, n, reviewed) for n in sorted(d.get("mk_competitor_changes", {}).values(), key=lambda n: n["id"])
             if n["competitor_id"] == comp["id"]]
    return {**card, "competitor": comp["name"], "competes_with": [product_label(d, p) for p in comp.get("competes_with", [])],
            "owner_named": named(d, card["owner"]), "days_since_reviewed": age, "stale_after_days": STALE_AFTER_DAYS,
            "stale": stale, "standing": "stale" if stale else "current", "stale_because": because,
            "records_since_the_last_review": since, "sections": sections, "points": points,
            "price_notes_of_the_record": comp.get("price_notes", []), "wins_and_losses": wins_losses_of(d, comp),
            "change_notes": notes,
            "sentence": f"{card['id']}, {comp['name']}: last reviewed on {long_date(reviewed)}, {plural(age, 'day')} before "
                        f"the company date; {'stale' if stale else 'current'}. "
                        + (f"{plural(len(since), 'record')} dated after the review. " if since else "")
                        + (f"{plural(len(points), 'point')} to correct." if points else "No point to correct.")}


def card_asked(d: dict, ident: str) -> dict:
    """A battlecard by its own id or by its competitor's id."""
    rid = upper(ident)
    if rid.startswith("CPT-"):
        comp = one(d, "mk_competitors", "competitor", rid)
        card = next((c for c in d.get("mk_battlecards", {}).values() if c["competitor_id"] == comp["id"]), None)
        if card is None:
            raise HTTPException(404, f"No battlecard is held for {comp['id']}, {comp['name']}. Nothing else was looked up "
                                     "and nothing was saved.")
        return card
    return one(d, "mk_battlecards", "battlecard", rid)


class SectionItem(BaseModel):
    section: str = Field(..., min_length=1, description="The section: overview, where they win, where we win, prices, or "
                                                        "objections and answers.")
    text: NeededText = Field(..., min_length=1, description="The section's text as proposed.")
    record_ids: list[str] | str = Field(default_factory=list, description="The records the text rests on, by id, for "
                                        "example CPT-7302, CCN-9304, MNT-7429 or OPP-1633, as a list or separated by "
                                        "commas.")


class UpdateBody(ForgivingModel):
    summary: NeededText = Field(..., min_length=1, description="What the update changes and why, in a few sentences.")
    sections: list[SectionItem] = Field(..., min_length=1, description="The sections the update proposes to change, each "
                                                                       "with its text and the records it rests on.")
    drafted_by: Author = Field("agent", description="Who or what wrote the update.")


def update_check(d: dict, read: dict, sections: list[dict], today: str) -> dict:
    points, as_such, named_ids = [], [], []
    for s in sections:
        if not s["record_ids"]:
            points.append(f"The section {s['section']} names no record (BTC-3).")
        for rid in s["record_ids"]:
            rec, kind = record_of(d, rid)
            if rid not in named_ids:
                named_ids.append(rid)
            if rec is None:
                points.append(f"{rid}, named by the section {s['section']}, is not held (BTC-3).")
            elif kind == "market note":
                as_such += [f"{rid}: {c}" for c in note_cautions(rec, today)]
            elif kind == "competitor change note":
                as_such += change_shown(d, rec)["to_name_as_such"]
    since = []
    for x in read["records_since_the_last_review"]:
        if x["record_id"] not in since:
            since.append(x["record_id"])
    left = [rid for rid in since if rid not in named_ids]
    if left:
        points.append(f"Dated after the last review and named by no section of the update (BTC-2): {', '.join(left)}.")
    return {"points": points, "nothing_to_correct": not points, "records_named": named_ids,
            "records_since_the_review_not_named": left, "records_to_name_as_such": sorted(set(as_such))}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def reports_of(month: str) -> list:
        return d().get("mk_visibility_reports", {}).get(month, {}).get("drafts", [])

    def updates_of(bid: str) -> list:
        return d().get("mk_battlecard_updates", {}).get(bid, {}).get("drafts", [])

    # -------------------------------------------------------------- answer visibility
    @reg(app, "get", "/tracked-questions", "list_tracked_questions", "List the tracked buyer questions",
         "List the buyer questions the team tracks in the answer engines (TQN-8601 to TQN-8608), each with its text, "
         "the product it is about, the page of ours the team wants cited (a page on a web domain of the brand register, "
         "with the piece of the content library where it is one; none where no page of ours answers it), and, worked "
         "out in code for the newest month held: the captures held, the engines with no capture, in how many captures "
         "Tarnwell is named and in how many it is cited, the competitors cited, and its standing: cited (at least one "
         "engine cites a page of ours), gap (at least one engine cites a competitor and none cites Tarnwell, ASV-4), "
         "named, not cited, or not named. The engines are simulated and named by letter (AEN-1 to AEN-3). Filters, all "
         "optional: a product and a standing. It reads only.")
    def list_tracked_questions(product_id: str | None = Query(None, description="Only questions about this product, for "
                                                                                "example PRD-1701."),
                               standing: str | None = Query(None, description="cited, gap, named not cited, or not "
                                                                              "named.")):
        month = months_held(d())[-1]
        items = []
        for q in sorted(d().get("mk_tracked_questions", {}).values(), key=lambda q: q["id"]):
            if product_id and upper(product_id) != q["product_id"]:
                continue
            row = question_month(d(), q, month)
            if standing and flat(standing).replace(",", "") != flat(row["standing"]).replace(",", ""):
                continue
            items.append({**q, "product": product_label(d(), q["product_id"]), "owner_named": named(d(), q["owner"]),
                          "page_wanted": page_shown(d(), q["page_wanted"]),
                          "newest_month": {k: v for k, v in row.items() if k not in ("question_id", "question")}})
        return found(items, looked_for(product=product_id, standing=standing), "tracked question", month=month,
                     months_held=months_held(d()), engines=engines(d()))

    @reg(app, "get", "/tracked-questions/{question_id}", "get_tracked_question",
         "Get a tracked question with every capture",
         "Read one tracked buyer question whole: its text, product, owner and the page of ours the team wants cited, "
         "and under by_month, for each month held, oldest first: the captures of that month, one for each answer "
         "engine that holds one, each with whether the answer names Tarnwell, the page of ours it links to (the domain "
         "as the brand register holds it, the path and the piece of the content library), the competitors it names "
         "and the competitors it links to with their domains, and a sentence saying the same in words; then the "
         "counts, the engines with no capture and the standing of the month (cited, gap, named not cited, not named). "
         "Named and cited are counted apart (ASV-2). A month and engine with no capture is named as not captured and "
         "is not counted as not named (ASV-3). cautions gives, for the newest month, a missing capture and a citation "
         "of a page on a lapsed domain or about a product that is not promoted (ASV-5). A capture is a sample, not a "
         "ranking (ASV-1), and no cause is given for a change (ASV-6). A question not held answers 404 with the id "
         "written out. It reads only.")
    def get_tracked_question(question_id: str = Path(..., description="The tracked question's id, for example TQN-8602.")):
        q = one(d(), "mk_tracked_questions", "tracked question", question_id)
        months = months_held(d())
        by_month = []
        for m in months:
            row = question_month(d(), q, m)
            by_month.append({**{k: v for k, v in row.items() if k not in ("question_id", "question")},
                             "captures_held": [capture_shown(d(), o) for o in captures_of(d(), m, q["id"])]})
        newest = question_month(d(), q, months[-1])
        cautions = month_cautions(d(), months[-1], [newest], captures_of(d(), months[-1], q["id"]))
        return {**q, "product": product_label(d(), q["product_id"]), "owner_named": named(d(), q["owner"]),
                "page_wanted": page_shown(d(), q["page_wanted"]), "by_month": by_month, "standing": newest["standing"],
                "standing_by_month": [{"month": r["month"], "standing": r["standing"], "tarnwell_named": r["tarnwell_named"],
                                       "tarnwell_cited": r["tarnwell_cited"]} for r in by_month],
                "cautions": cautions,
                "sentence": f"{q['id']} in {months[-1]}: {newest['standing']}. Tarnwell is named in "
                            f"{newest['tarnwell_named']} and cited in {newest['tarnwell_cited']} of "
                            f"{plural(newest['captures'], 'capture')}; "
                            + (f"cited instead: {join(newest['competitors_cited_names'])}."
                               if newest["gap"] else
                               f"competitors cited: {join(newest['competitors_cited_names'])}.")}

    @reg(app, "get", "/answer-visibility", "get_answer_visibility", "Get the answer visibility figures of a month",
         "Give the figures of one month across the tracked questions: the captures held, in how many Tarnwell is named "
         "and in how many it is cited, each as a count and as a rate of the captures held to one decimal (ASV-3); the "
         "same by answer engine; by competitor, the captures that name it and the captures that cite it with the "
         "questions it is cited for, most cited first; the pages of ours cited, each with its domain, path, piece of "
         "the content library, the captures citing it and whether its domain is lapsed; each question with its "
         "standing; and the gaps, most engines citing a competitor first (ASV-4): the questions for which at least one "
         "engine cites a competitor and none cites Tarnwell, with the competitors cited and the page of ours the team "
         "wants cited. by_month gives the counts and rates of every month held, side by side, with no cause for a "
         "change (ASV-6). cautions are sentences: a month and engine with no capture (ASV-3) and a citation of a page "
         "on a lapsed domain (ASV-5). Under reports: the report drafts saved for the month. Parameters, all optional: "
         "a month as YYYY-MM (the newest held when left out), an answer engine and a product. A month or an engine not "
         "held answers 422 with what can be asked. It reads only.")
    def get_answer_visibility(month: str | None = Query(None, description="The month, as YYYY-MM. The newest month held "
                                                                          "when left out."),
                              engine: str | None = Query(None, description="Only this answer engine: AEN-1, AEN-2 or "
                                                                           "AEN-3, or its name."),
                              product_id: str | None = Query(None, description="Only the questions about this product, "
                                                                               "for example PRD-1701.")):
        m = month_asked(d(), month)
        eid = engine_asked(d(), engine)
        pid = upper(product_id) if product_id else None
        out = visibility(d(), m, eid, pid)
        by_month = []
        for x in months_held(d()):
            v = visibility(d(), x, eid, pid)
            by_month.append({"month": x, **{k: v[k] for k in ("captures", "tarnwell_named", "tarnwell_cited",
                                                              "naming_rate_percent", "citation_rate_percent")},
                             "gaps": [g["question_id"] for g in v["gaps"]]})
        return {**out, "engine_id": eid, "product_id": pid, "months_held": months_held(d()), "by_month": by_month,
                "reports": reports_of(m)}

    @reg(app, "post", "/visibility-reports", "save_visibility_report", "Save an answer visibility report (draft)",
         "Save the text of an answer visibility report for one month as a draft, with the tracked questions it names as "
         "gaps. The figures of the month as they stand when the report is saved are kept beside the text: the captures "
         "held, Tarnwell named and cited with the rates, the gaps worked out in code and the cautions; and "
         "against_the_figures says whether the gaps the report names are the gaps the code found: the gaps found and "
         "not named, and the questions named that are not gaps. This is a draft, kept with who wrote it, a time and a "
         "version number for that month; nothing is published, posted, scheduled or sent, and no page, question or "
         "capture is changed. Refused with 422, and nothing saved, for a month with no capture or a question id the "
         "marketing system does not hold.")
    def save_visibility_report(body: ReportBody):
        m = month_asked(d(), body.month)
        said = ids_of(body.gap_question_ids)
        unknown = [q for q in said if q not in d().get("mk_tracked_questions", {})]
        if unknown:
            raise HTTPException(422, f"Not a tracked question the marketing system holds: {', '.join(unknown)}. Nothing "
                                     "was saved.")
        v = visibility(d(), m)
        gaps = [g["question_id"] for g in v["gaps"]]
        missed = [q for q in gaps if q not in said]
        extra = [q for q in said if q not in gaps]
        against = {"agrees": not missed and not extra, "gaps_found_and_not_named": missed,
                   "questions_named_that_are_not_gaps": extra}
        holder = d().setdefault("mk_visibility_reports", {}).setdefault(m, {"id": m})
        keep = ("captures", "tarnwell_named", "tarnwell_cited", "naming_rate_percent", "citation_rate_percent")
        draft = st.add_draft(holder, "drafts", {"month": m, "title": body.title, "text": body.text,
                                                "gap_question_ids": said,
                                                "figures_when_saved": {**{k: v[k] for k in keep}, "gaps": gaps,
                                                                       "cautions": v["cautions"]},
                                                "against_the_figures": against}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": m, "draft": draft, "against_the_figures": against,
                "cautions": v["cautions"],
                "message": f"Version {draft['version']} of the visibility report for {m} is saved as a draft"
                           + (", and names the gaps the figures give" if against["agrees"] else
                              ", and does not name the gaps as the figures give them") + ". " + NOTHING_SENT}

    # -------------------------------------------------------------- battlecards
    @reg(app, "get", "/battlecards", "list_battlecards", "List the battlecards",
         "List the battlecards on file (BCD-9201 to BCD-9205), one for a competitor, each with its competitor, owner and "
         "the date it was last reviewed, and, worked out in code: the days since the review, whether it is stale and "
         "why (last reviewed more than 90 days before the company date, or a record about the competitor dated after "
         "the review, BTC-2), the number of records dated after the review, the number of points to correct in its "
         "sections and how many update drafts are saved for it. competitors_with_no_battlecard lists the competitors "
         "of the market part that hold none. Filters, all optional: a standing (stale or current) and a competitor. "
         "It reads only.")
    def list_battlecards(standing: str | None = Query(None, description="stale or current."),
                         competitor_id: str | None = Query(None, description="Only the battlecard of this competitor, "
                                                                             "for example CPT-7302.")):
        items = []
        for card in sorted(d().get("mk_battlecards", {}).values(), key=lambda c: c["id"]):
            if competitor_id and upper(competitor_id) != card["competitor_id"]:
                continue
            x = card_read(d(), card, today())
            if standing and flat(standing) != x["standing"]:
                continue
            items.append({"id": card["id"], "competitor_id": card["competitor_id"], "competitor": x["competitor"],
                          "owner": card["owner"], "owner_named": x["owner_named"],
                          "last_reviewed_on": card["last_reviewed_on"], "days_since_reviewed": x["days_since_reviewed"],
                          "stale": x["stale"], "standing": x["standing"], "stale_because": x["stale_because"],
                          "records_since_the_last_review": len(x["records_since_the_last_review"]),
                          "points": len(x["points"]), "updates_on_file": len(updates_of(card["id"]))})
        carded = {c["competitor_id"] for c in d().get("mk_battlecards", {}).values()}
        none = [{"competitor_id": c["id"], "competitor": c["name"]}
                for c in sorted(d().get("mk_competitors", {}).values(), key=lambda c: c["id"]) if c["id"] not in carded]
        return found(items, looked_for(standing=standing, competitor=competitor_id), "battlecard",
                     competitors_with_no_battlecard=none)

    @reg(app, "get", "/battlecards/{battlecard_id}", "get_battlecard",
         "Get a battlecard with what has changed since its last review",
         "Read one battlecard whole, by its own id or by its competitor's id: the competitor, the owner, the date last "
         "reviewed and the five sections (overview, where they win, where we win, prices, objections and answers), "
         "each with its text, the records it rests on and whether each is held, the records to name as unverified, "
         "old or the competitor's own statement (BTC-3, RSR-5, RSR-6), and its points: a section that names no record "
         "(BTC-3) and a price that differs from the price note of the competitor record, where the record stands "
         "(BTC-4). Worked out in code: the days since the review, whether the card is stale and why (BTC-2), and "
         "records_since_the_last_review, every record about the competitor dated after the review: observations and "
         "price notes of the competitor record, competitor change notes, market notes and closed deals that name it. "
         "wins_and_losses gives the sales system's closed deals that name the competitor, read through the store, with "
         "no win rate where there are fewer than 3 (BTC-5). change_notes gives every competitor change note of the "
         "competitor (CCN-9301 to CCN-9308) with its source and whether it is dated after the review. Under updates: "
         "every update draft saved for the card, oldest first. No person at a competitor is named (BTC-6). A "
         "battlecard not held, or a competitor that holds none, answers 404 with the id written out. It reads only.")
    def get_battlecard(battlecard_id: str = Path(..., description="The battlecard's id, for example BCD-9202, or its "
                                                                  "competitor's id, for example CPT-7302.")):
        card = card_asked(d(), battlecard_id)
        return {**card_read(d(), card, today()), "updates": updates_of(card["id"])}

    @reg(app, "post", "/battlecards/{battlecard_id}/updates", "save_battlecard_update",
         "Save an update to a battlecard (draft)",
         "Save a proposed update to one battlecard as a draft: a summary of what changes and why, and the sections "
         "proposed, each with its text and the records it rests on. A check worked out in code is kept beside it: a "
         "section that names no record or a record that is not held (BTC-3), the records dated after the last review "
         "that no section of the update names (BTC-2), and the records named that are unverified, old or the "
         "competitor's own statement, to be named as such. Whether the card was stale, why, and the records dated "
         "after its last review, as they stand when the update is saved, are kept too. This is a draft, kept with who "
         "wrote it, a time and a version number; the battlecard, its sections and its review date are not changed, a "
         "named person reviews a card outside this system (BTC-6), and nothing is published, posted, scheduled or "
         "sent. Refused with 422, and nothing saved, for a section that is not one of the five or is given twice; 404 for a battlecard "
         "not held.")
    def save_battlecard_update(body: UpdateBody, battlecard_id: str = Path(..., description="The battlecard's id, for "
                                                                           "example BCD-9202, or its competitor's id.")):
        card = card_asked(d(), battlecard_id)
        sections = []
        for s in body.sections:
            name = next((x for x in SECTIONS if flat(x) == flat(s.section)), None)
            if name is None:
                raise HTTPException(422, f"No section named {s.section}. The sections are: {', '.join(SECTIONS)}. Nothing "
                                         "was saved.")
            if name in [x["section"] for x in sections]:
                raise HTTPException(422, f"Given twice: the section {name}. An update holds one text for each section. "
                                         "Nothing was saved.")
            sections.append({"section": name, "text": s.text, "record_ids": ids_of(s.record_ids)})
        read = card_read(d(), card, today())
        check = update_check(d(), read, sections, today())
        holder = d().setdefault("mk_battlecard_updates", {}).setdefault(card["id"], {"id": card["id"]})
        v = st.add_draft(holder, "drafts", {
            "battlecard_id": card["id"], "competitor_id": card["competitor_id"], "summary": body.summary,
            "sections": sections, "check": check,
            "standing_when_saved": {"stale": read["stale"], "stale_because": read["stale_because"],
                                    "days_since_reviewed": read["days_since_reviewed"],
                                    "last_reviewed_on": card["last_reviewed_on"],
                                    "records_since_the_last_review": read["records_since_the_last_review"]}},
            body.drafted_by)
        return {"applied": True, "kind": "draft", "id": card["id"], "draft": v, "check": check,
                "message": f"Version {v['version']} of the update to {card['id']} is saved as a draft"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". The battlecard and its review date are not changed (BTC-6). " + NOTHING_SENT}


__all__ = ["register", "visibility", "question_month", "card_read", "records_since", "update_check"]

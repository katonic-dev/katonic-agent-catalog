"""Marketing, part 9: search demand and account signals, registered on the marketing app.

Search: the search queries with the pages of ours shown for each and what the figures say (`list_search_queries`), one
query with every month of every page (`get_search_query`), the review across the queries: the pages to refresh, the
dips in demand, the pages that compete and the briefs to write (`get_search_content_review`) and the plan drafts
(`save_search_content_plan`). Account signals: the target accounts with their signals of the newest four weeks set
against the four before (`list_target_accounts`), one account with every week and every signal
(`get_account_signals`) and the digest drafts (`save_account_signal_digest`).

The pages are pages of the brand register and pieces of the content library; the companies are accounts of the sales
system, and the opportunities, support cases and tickets opened in a week are read from the sales system and the
support system through the store as they stand. No contact is read and no person is named. Every label, share and
count is done here, in code. Nothing here publishes, posts, schedules or sends anything; no page, account or record of
another system is changed, and no company is given a score.
"""

from __future__ import annotations

import re

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_demand import (COMPETING_FROM_PERCENT, FEWEST_SIGNALS, POSITION_WORSE_BY, WEB_MOVED_FROM_PERCENT,
                                     WEEKS_IN_A_PERIOD)
from .marketing_competitive import page_shown
from .marketing_launch import ids_of, words_found
from .marketing_shared import (NOTHING_SENT, Author, NeededText, flat, found, join, long_date, looked_for, named,
                               normal, one, pct1, plural, product_label, upper)

STEADY_WITHIN_PERCENT = 5
LABELS = ("decaying", "dip in demand", "falling", "rising", "steady", "too little to say")
STANDINGS = ("change", "no change", "too few signals to say", "no signal held")


# ------------------------------------------------------------------ search
def months_held(d: dict) -> list[str]:
    return sorted({m["month"] for q in d.get("mk_search_queries", {}).values() for p in q["pages"] for m in p["monthly"]})


def movement(monthly: list) -> dict:
    """What the figures of one page for one query say (SCP-2, SCP-3): decaying, a dip in demand, falling, rising, steady
    or too little to say."""
    n = len(monthly)
    if n < 4:
        return {"label": "too little to say", "clicks_lost": None, "position_worse_by": None,
                "why": f"{plural(n, 'month')} of figures held; fewer than four are too little to say (SCP-3)."}
    then, now = monthly[-4], monthly[-1]
    clicks = [m["clicks"] for m in monthly[-4:]]
    shown = [m["impressions"] for m in monthly[-4:]]
    steps = [b - a for a, b in zip(clicks, clicks[1:])]
    shown_steps = [b - a for a, b in zip(shown, shown[1:])]
    worse = round(now["average_position"] - then["average_position"], 1)
    lost = clicks[0] - clicks[-1]
    span = f"from {clicks[0]} in {then['month']} to {clicks[-1]} in {now['month']}"
    place = f"its average position went from {then['average_position']} to {now['average_position']}"
    if all(s < 0 for s in steps):
        if worse >= POSITION_WORSE_BY:
            label, why = "decaying", (f"Clicks fell in each of the newest three months, {span}, and {place}, worse by "
                                      f"{worse} (SCP-2).")
        elif all(s < 0 for s in shown_steps):
            label, why = "dip in demand", (f"Clicks fell in each of the newest three months, {span}, and so did the "
                                           f"impressions, from {shown[0]:,} to {shown[-1]:,}; {place}, not worse by "
                                           f"{POSITION_WORSE_BY}. A dip in demand, not decay (SCP-3).")
        else:
            label, why = "falling", (f"Clicks fell in each of the newest three months, {span}; {place}, not worse by "
                                     f"{POSITION_WORSE_BY}, and the impressions did not fall in each month. Neither decay "
                                     "nor a dip in demand is shown.")
    elif all(s > 0 for s in steps):
        label, why = "rising", f"Clicks rose in each of the newest three months, {span}."
    elif all(abs(s) * 100 <= STEADY_WITHIN_PERCENT * before for s, before in zip(steps, clicks)):
        label, why = "steady", (f"None of the newest three months moved by more than {STEADY_WITHIN_PERCENT}% of the "
                                "month before.")
    else:
        label, why = "too little to say", "The clicks of the newest three months did not all move the same way."
    return {"label": label, "clicks_lost": lost if label in ("decaying", "dip in demand", "falling") else None,
            "position_worse_by": worse, "why": why}


def promoted(d: dict, pid: str | None) -> bool:
    mess = next((m for m in d.get("mk_product_messaging", {}).values() if m["product_id"] == pid), None)
    return bool(mess) and bool(mess.get("promoted"))


def query_read(d: dict, q: dict) -> dict:
    """One search query: each page of ours shown for it with its figures and what they say, the share of the newest
    month's impressions each page holds, whether two pages compete (SCP-4) and whether a brief is proposed (SCP-5)."""
    newest = months_held(d)[-1]
    pages = []
    for p in q["pages"]:
        now = next((m for m in p["monthly"] if m["month"] == newest), None)
        piece = d.get("mk_content_library", {}).get(p["page"].get("content_id") or "") or {}
        pages.append({"page": page_shown(d, p["page"]), "content_id": p["page"].get("content_id"),
                      "published_on": piece.get("published_on"), "word_count": piece.get("word_count"),
                      "monthly": p["monthly"], "months_held": len(p["monthly"]), "newest": now, **movement(p["monthly"])})
    total = sum(p["newest"]["impressions"] for p in pages if p["newest"])
    for p in pages:
        p["share_of_impressions_percent"] = pct1(p["newest"]["impressions"], total) if p["newest"] else None
        p["holds_a_tenth_or_more"] = bool(p["newest"]) and p["newest"]["impressions"] * 100 >= COMPETING_FROM_PERCENT * total
    rivals = [p for p in pages if p["holds_a_tenth_or_more"]]
    competing = len(rivals) > 1
    pages.sort(key=lambda p: -(p["newest"]["impressions"] if p["newest"] else 0))
    main = pages[0] if pages else None
    is_promoted = promoted(d, q["product_id"])
    brief = not pages and is_promoted
    if not pages:
        standing = "no page"
        words = ("No page of ours is shown for it. " + (
            "A brief is proposed (SCP-5)." if brief else
            f"{q['product_id']} is not promoted; no brief is proposed (SCP-5, CNR-3)."))
    else:
        standing = "competing" if competing else main["label"]
        words = (f"{main['page']['url']} ({main['content_id']}): {main['label']}. {main['why']}"
                 + (f" {plural(len(rivals), 'page')} of ours each hold at least {COMPETING_FROM_PERCENT}% of its "
                    f"impressions in {newest} and compete (SCP-4): "
                    + join([f"{p['content_id']} ({p['share_of_impressions_percent']}%)" for p in rivals]) + "."
                    if competing else "")
                 + (f" A second page, {pages[1]['content_id']}, holds {pages[1]['share_of_impressions_percent']}%, "
                    f"under {COMPETING_FROM_PERCENT}%; it is not named as competing (SCP-4)."
                    if len(pages) > 1 and not competing and pages[1]["newest"] else ""))
    return {**q, "product": product_label(d, q["product_id"]), "product_promoted": is_promoted,
            "owner_named": named(d, q["owner"]), "month": newest, "pages": pages, "pages_shown": len(pages),
            "impressions_newest_month": total, "clicks_newest_month": sum(p["newest"]["clicks"] for p in pages if p["newest"]),
            "standing": standing, "label": main["label"] if main else None, "competing": competing,
            "competing_content_ids": [p["content_id"] for p in rivals] if competing else [],
            "brief_proposed": brief, "sentence": f"{q['id']}, \"{q['query']}\": {words}"}


def review(d: dict) -> dict:
    """Across the queries: the pages to refresh by the clicks lost, the dips in demand, the pages that compete, the
    briefs to write and what is too little to say."""
    reads = [query_read(d, q) for q in sorted(d.get("mk_search_queries", {}).values(), key=lambda q: q["id"])]
    rows = [(r, p) for r in reads for p in r["pages"]]

    def line(r, p):
        then = p["monthly"][-4] if p["months_held"] >= 4 else None
        return {"content_id": p["content_id"], "url": p["page"]["url"], "title": p["page"]["title"],
                "query_id": r["id"], "query": r["query"], "label": p["label"], "clicks_lost": p["clicks_lost"],
                "clicks_three_months_before": then["clicks"] if then else None, "clicks_newest": p["newest"]["clicks"]
                if p["newest"] else None, "position_three_months_before": then["average_position"] if then else None,
                "position_newest": p["newest"]["average_position"] if p["newest"] else None,
                "published_on": p["published_on"], "why": p["why"]}

    refresh = sorted((line(r, p) for r, p in rows if p["label"] == "decaying"),
                     key=lambda x: (-x["clicks_lost"], x["content_id"]))
    dips = [line(r, p) for r, p in rows if p["label"] == "dip in demand"]
    little = [line(r, p) for r, p in rows if p["label"] == "too little to say" and p["holds_a_tenth_or_more"]]
    competing = [{"query_id": r["id"], "query": r["query"],
                  "pages": [{"content_id": p["content_id"], "url": p["page"]["url"],
                             "impressions": p["newest"]["impressions"],
                             "share_of_impressions_percent": p["share_of_impressions_percent"],
                             "average_position": p["newest"]["average_position"]}
                            for p in r["pages"] if p["holds_a_tenth_or_more"]]} for r in reads if r["competing"]]
    briefs = sorted(({"query_id": r["id"], "query": r["query"], "product_id": r["product_id"], "product": r["product"],
                      "searches_in_a_month": r["searches_in_a_month"]} for r in reads if r["brief_proposed"]),
                    key=lambda x: (-x["searches_in_a_month"], x["query_id"]))
    no_brief = [{"query_id": r["id"], "query": r["query"], "product_id": r["product_id"],
                 "why": f"{r['product_id']} is not promoted; no brief is proposed (SCP-5, CNR-3)."}
                for r in reads if not r["pages"] and not r["brief_proposed"]]
    month = months_held(d)[-1]
    return {"month": month, "months_held": months_held(d), "queries": len(reads), "pages_to_refresh": refresh,
            "dips_in_demand": dips, "competing": competing, "briefs_to_write": briefs, "no_brief": no_brief,
            "too_little_to_say": little,
            "rising": [r["id"] for r in reads if r["standing"] == "rising"],
            "steady": [r["id"] for r in reads if r["standing"] == "steady"],
            "sentence": f"{month}: {plural(len(reads), 'search query', 'search queries')}. "
                        f"{plural(len(refresh), 'page')} to refresh (SCP-2)"
                        + (": " + ", ".join(x["content_id"] for x in refresh) if refresh else "") + "; "
                        f"{plural(len(dips), 'dip')} in demand that is not decay (SCP-3)"
                        + (": " + ", ".join(x["content_id"] for x in dips) if dips else "") + "; "
                        f"{plural(len(competing), 'query', 'queries')} with pages that compete (SCP-4)"
                        + (": " + ", ".join(x["query_id"] for x in competing) if competing else "") + "; "
                        f"{plural(len(briefs), 'brief')} to write (SCP-5)"
                        + (": " + ", ".join(x["query_id"] for x in briefs) if briefs else "")
                        + ". No position and no number of visits is promised (SCP-6)."}


class PlanBody(ForgivingModel):
    title: str = Field("", description="The plan's title. May be empty.")
    text: NeededText = Field(..., min_length=1, description="The whole text of the plan as written, each item with the figures "
                                                     "it rests on.")
    refresh_content_ids: list[str] | str = Field(default_factory=list, description="The pieces of the content library "
                                                 "the plan proposes to refresh, by id, for example CLB-7604, as a list "
                                                 "or separated by commas.")
    brief_query_ids: list[str] | str = Field(default_factory=list, description="The search queries the plan proposes a "
                                             "brief for, by id, for example SQY-6106.")
    competing_query_ids: list[str] | str = Field(default_factory=list, description="The search queries the plan names as "
                                                 "having two pages of ours that compete, by id, for example SQY-6104.")
    drafted_by: Author = Field("agent", description="Who or what wrote the plan.")


# ------------------------------------------------------------------ account signals
def weeks_held(d: dict) -> list[tuple[str, str]]:
    return sorted({(s["week_starting"], s["week_ending"]) for s in d.get("mk_company_signals", {}).values()})


def target_asked(d: dict, ident: str) -> dict:
    """A target account by its own id or by the id of its account in the sales system."""
    rid = upper(ident)
    if rid.startswith("TAC-"):
        return one(d, "mk_target_list", "target account", rid)
    t = next((t for t in d.get("mk_target_list", {}).values() if t["account_id"] == rid), None)
    if t is None:
        raise HTTPException(404, f"{rid} is not on the target account list. The list holds "
                                 f"{', '.join(sorted(x['account_id'] for x in d.get('mk_target_list', {}).values()))}. "
                                 "Nothing else was looked up and nothing was saved.")
    return t


def opened_in_the_sales_and_support_systems(d: dict, acc: dict) -> tuple[list, list]:
    """The opportunities, support cases and tickets of a company with the day each was opened, read through the store."""
    opps = [{"id": o["id"], "opened_on": o["stage_history"][0]["on"], "stage": o["stage"],
             "source": "the sales system"}
            for o in sorted(d.get("sl_opportunities", {}).values(), key=lambda o: o["id"])
            if o["account_id"] == acc["id"] and o.get("stage_history")]
    cases = [{"id": c["id"], "opened_on": c["opened_on"], "about": c.get("about"), "state": c.get("state"),
              "source": "the sales system"}
             for c in sorted(d.get("sl_support_cases", {}).values(), key=lambda c: c["id"])
             if c.get("account_id") == acc["id"]]
    cus = acc.get("customer_id")
    if cus:
        cases += [{"id": t["id"], "opened_on": str(t.get("opened_at") or "")[:10], "about": t.get("category"),
                   "state": t.get("state"), "source": "the support system"}
                  for t in sorted(d.get("su_tickets", {}).values(), key=lambda t: t["id"]) if t.get("customer_id") == cus]
    return opps, cases


def period_of(rows: list) -> dict:
    sections: dict = {}
    for w in rows:
        for s in w["web_visits_by_section"]:
            sections[s["section"]] = sections.get(s["section"], 0) + s["visits"]
    top = sorted(sections.items(), key=lambda x: (-x[1], x[0]))
    out = {"from": rows[0]["week_starting"], "to": rows[-1]["week_ending"],
           "web_visits": sum(w["web_visits"] for w in rows),
           "web_visits_by_section": [{"section": s, "visits": v} for s, v in top],
           "section_most_visited": top[0][0] if top else None,
           "enquiry_forms": sum(w["enquiry_forms"] for w in rows),
           "downloads": [x for w in rows for x in w["downloads"]],
           "opportunities_opened": [x["id"] for w in rows for x in w["opportunities_opened"]],
           "support_cases_opened": [x["id"] for w in rows for x in w["support_cases_opened"]]}
    out["signals"] = (out["web_visits"] + out["enquiry_forms"] + len(out["downloads"]) + len(out["opportunities_opened"])
                      + len(out["support_cases_opened"]))
    return out


def signals_read(d: dict, t: dict) -> dict:
    """One target account: every week held with its signals, the newest four weeks set against the four before, what
    changed and the standing (ACS-2 to ACS-4)."""
    acc = d.get("sl_accounts", {}).get(t["account_id"]) or {"id": t["account_id"], "name": t["account_id"]}
    held = {s["week_starting"]: s for s in d.get("mk_company_signals", {}).values() if s["account_id"] == acc["id"]}
    opps, cases = opened_in_the_sales_and_support_systems(d, acc)
    weeks = []
    for first, last in weeks_held(d):
        s = held.get(first) or {}
        weeks.append({"week_starting": first, "week_ending": last, "signal_row_id": s.get("id"),
                      "web_visits": s.get("web_visits", 0), "web_visits_by_section": s.get("web_visits_by_section", []),
                      "enquiry_forms": s.get("enquiry_forms", 0), "downloads": list(s.get("downloads", [])),
                      "opportunities_opened": [o for o in opps if first <= o["opened_on"] <= last],
                      "support_cases_opened": [c for c in cases if first <= c["opened_on"] <= last]})
    before, newest = period_of(weeks[-2 * WEEKS_IN_A_PERIOD:-WEEKS_IN_A_PERIOD]), period_of(weeks[-WEEKS_IN_A_PERIOD:])
    total = before["signals"] + newest["signals"]
    a, b = before["web_visits"], newest["web_visits"]
    moved = (b != a) and (abs(b - a) * 100 >= WEB_MOVED_FROM_PERCENT * a)
    web = {"before": a, "newest": b, "change": b - a, "change_percent": pct1(b - a, a),
           "label": ("rose" if b > a else "fell") if moved else "steady"}
    who = f"{acc['name']} ({acc['id']})"
    changes = []
    if not total:
        standing = "no signal held"
        web["label"] = None
        words = f"No source holds a signal for {who} in the eight weeks to {long_date(newest['to'])}."
    elif total < FEWEST_SIGNALS:
        standing = "too few signals to say"
        web["label"], web["change_percent"] = "too few to say", None
        words = (f"{plural(total, 'signal')} in the two periods together, fewer than {FEWEST_SIGNALS}; what is held is "
                 "listed and no change is stated (ACS-3).")
    else:
        if moved:
            changes.append(f"Web visits {web['label']} from {a} to {b} ({web['change_percent']:+}%).")
        if moved and before["section_most_visited"] != newest["section_most_visited"] and newest["section_most_visited"]:
            changes.append(f"The section most visited moved from {before['section_most_visited']} to "
                           f"{newest['section_most_visited']}.")
        if newest["enquiry_forms"]:
            changes.append(f"{plural(newest['enquiry_forms'], 'enquiry form')} sent in the newest period, "
                           f"{before['enquiry_forms']} in the one before.")
        if newest["downloads"]:
            changes.append(f"{plural(len(newest['downloads']), 'download')} in the newest period: "
                           f"{', '.join(newest['downloads'])}.")
        if newest["opportunities_opened"]:
            changes.append(f"{plural(len(newest['opportunities_opened']), 'opportunity', 'opportunities')} opened in the "
                           f"sales system in the newest period: {', '.join(newest['opportunities_opened'])}.")
        if newest["support_cases_opened"]:
            changes.append(f"{plural(len(newest['support_cases_opened']), 'support case or ticket', 'support cases or tickets')} "
                           f"opened in the newest period: {', '.join(newest['support_cases_opened'])}.")
        standing = "change" if changes else "no change"
        words = (" ".join(changes) if changes else
                 f"Web visits {a} then {b} ({web['change_percent']:+}%), steady; nothing new in the newest period.")
    return {**t, "name": acc["name"], "town": acc.get("town"),
            "account_owner": named(d, acc["owner_id"]) if acc.get("owner_id") else None,
            "added_by_named": named(d, t["added_by"]), "weeks": weeks, "period_before": before, "period_newest": newest,
            "signals_in_the_two_periods": total, "fewest_signals": FEWEST_SIGNALS, "web_visits": web,
            "changes": changes, "standing": standing,
            "sentence": f"{who}, {long_date(newest['from'])} to {long_date(newest['to'])} against "
                        f"{long_date(before['from'])} to {long_date(before['to'])}: {standing}. {words} "
                        "No cause is given (ACS-4) and no score (ACS-5)."}


class DigestBody(ForgivingModel):
    title: str = Field("", description="The digest's title. May be empty.")
    text: NeededText = Field(..., min_length=1, description="The whole text of the digest as written. It names companies and "
                                                     "no person, and gives no score.")
    accounts_with_a_change: list[str] | str = Field(default_factory=list, description="The target accounts the digest "
                                                    "states a change for, by account id, for example ACC-1266, as a "
                                                    "list or separated by commas.")
    accounts_too_few_to_say: list[str] | str = Field(default_factory=list, description="The target accounts the digest "
                                                     "names as holding too few signals to say, by account id.")
    drafted_by: Author = Field("agent", description="Who or what wrote the digest.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def targets() -> list:
        return sorted(d().get("mk_target_list", {}).values(), key=lambda t: t["id"])

    def period_key() -> str:
        return weeks_held(d())[-1][1]

    # -------------------------------------------------------------- search
    @reg(app, "get", "/search-queries", "list_search_queries", "List the search queries with what the figures say",
         "List the search queries the team follows on search network A (SQY-6101 to SQY-6108; the network is simulated "
         "and named by letter), each with its text, the product it is about, a keyword tool's estimate of the searches "
         "in a month and, worked out in code for the newest month held: the pages of ours shown for it, the impressions "
         "and clicks, and its standing: decaying (clicks fell in each of the newest three months and the average "
         "position is worse by 1.0 or more, SCP-2), dip in demand (clicks and impressions fell and the position held, "
         "SCP-3), falling, rising, steady, too little to say (fewer than four months, or no steady movement), competing "
         "(two pages of ours each hold at least 10% of its impressions, SCP-4) or no page, with whether a brief is "
         "proposed (SCP-5). The average position is lower when it is better (SCP-1). Filters, all optional: a standing "
         "and a product. It reads only.")
    def list_search_queries(standing: str | None = Query(None, description="decaying, dip in demand, falling, rising, "
                                                                           "steady, too little to say, competing or no "
                                                                           "page."),
                            product_id: str | None = Query(None, description="Only queries about this product, for "
                                                                             "example PRD-1705.")):
        items = []
        for q in sorted(d().get("mk_search_queries", {}).values(), key=lambda q: q["id"]):
            if product_id and upper(product_id) != q["product_id"]:
                continue
            x = query_read(d(), q)
            if standing and flat(standing) != x["standing"]:
                continue
            items.append({k: x[k] for k in ("id", "query", "product_id", "product", "product_promoted",
                                            "searches_in_a_month", "pages_shown", "impressions_newest_month",
                                            "clicks_newest_month", "standing", "label", "competing",
                                            "competing_content_ids", "brief_proposed", "sentence")}
                         | {"content_ids": [p["content_id"] for p in x["pages"]]})
        return found(items, looked_for(standing=standing, product=product_id), "search query",
                     month=months_held(d())[-1], months_held=months_held(d()))

    @reg(app, "get", "/search-queries/{query_id}", "get_search_query", "Get a search query with every month of every page",
         "Read one search query whole: its text, product, whether the product is promoted, the keyword tool's estimate "
         "of the searches in a month, and under pages, the page with the most impressions in the newest month first, "
         "each page of ours shown for it: its address (a web domain of the brand register and a path), the piece of "
         "the content library with the date it was published and its word count, the impressions, clicks and average "
         "position of each month it holds figures for, the share of the newest month's impressions it holds, and what "
         "the figures say with a sentence of why: decaying, with the clicks lost and how much worse the position is "
         "(SCP-2); a dip in demand (SCP-3); falling, rising, steady or too little to say. competing says whether two "
         "pages each hold at least 10% of the impressions (SCP-4), and brief_proposed whether a brief is proposed for a "
         "query with no page (SCP-5). A page holds no figures for a month before it was published. No cause is given "
         "for a rise or a fall and no position is promised (SCP-6). A query not held answers 404 with the id written "
         "out. It reads only.")
    def get_search_query(query_id: str = Path(..., description="The search query's id, for example SQY-6101.")):
        return query_read(d(), one(d(), "mk_search_queries", "search query", query_id))

    @reg(app, "get", "/search-content-review", "get_search_content_review",
         "Get the pages to refresh, the pages that compete and the briefs to write",
         "Give, across every search query held and for the newest month, what a search content plan is written from: "
         "pages_to_refresh, the pages that are decaying for a query, most clicks lost first, each with the piece of the "
         "content library, its address, the query, the clicks and the average position three months before and now and "
         "the date it was published (SCP-2); dips_in_demand, the pages whose clicks and impressions fell with the "
         "position unchanged, for which no refresh is proposed (SCP-3); competing, the queries for which two pages of "
         "ours each hold at least 10% of the impressions, with each page's impressions, share and position (SCP-4); "
         "briefs_to_write, the queries no page of ours is shown for whose product is promoted, most searches first "
         "(SCP-5); no_brief, the queries with no page whose product is not promoted, with why; too_little_to_say; and "
         "the queries rising and steady. Under plans: the plan drafts saved for the month. Nothing is promised: no "
         "position, no ranking and no number of visits (SCP-6). It reads only.")
    def get_search_content_review():
        out = review(d())
        return {**out, "plans": d().get("mk_search_content_plans", {}).get(out["month"], {}).get("drafts", [])}

    @reg(app, "post", "/search-content-plans", "save_search_content_plan", "Save a search content plan (draft)",
         "Save the text of a search content plan as a draft, with the pieces of the content library it proposes to "
         "refresh, the search queries it proposes a brief for and the queries it names as having pages that compete. "
         "What the code found for the newest month is kept beside the text, and against_the_figures says whether the "
         "plan agrees with it: the pages to refresh found and not named, the pieces named that are not decaying with "
         "what the figures say of each (a dip in demand is not decay, SCP-3), the briefs found and not named, the "
         "queries named for a brief that hold a page or whose product is not promoted (SCP-5), and the competing "
         "queries found and not named or named and not competing (SCP-4). points names each word of the text that "
         "promises a position (SCP-6). This is a draft for the newest month held, kept with who wrote it, a time and a "
         "version number; no page, brief or calendar slot is made or changed, and nothing is published, posted, "
         "scheduled or sent. Refused with 422, and nothing saved, for a piece the content library does not hold or a "
         "query the marketing system does not hold.")
    def save_search_content_plan(body: PlanBody):
        refresh, briefs, rivals = (ids_of(body.refresh_content_ids), ids_of(body.brief_query_ids),
                                   ids_of(body.competing_query_ids))
        unknown = [c for c in refresh if c not in d().get("mk_content_library", {})]
        if unknown:
            raise HTTPException(422, f"Not a piece the content library holds: {', '.join(unknown)}. Nothing was saved.")
        unknown = [q for q in briefs + rivals if q not in d().get("mk_search_queries", {})]
        if unknown:
            raise HTTPException(422, f"Not a search query the marketing system holds: {', '.join(dict.fromkeys(unknown))}. "
                                     "Nothing was saved.")
        r = review(d())
        found_refresh = list(dict.fromkeys(x["content_id"] for x in r["pages_to_refresh"]))
        found_briefs = [x["query_id"] for x in r["briefs_to_write"]]
        found_rivals = [x["query_id"] for x in r["competing"]]
        says = {}
        for q in d().get("mk_search_queries", {}).values():
            for p in query_read(d(), q)["pages"]:
                says.setdefault(p["content_id"], []).append(f"{p['label']} for {q['id']}")
        against = {"pages_to_refresh_found_and_not_named": [c for c in found_refresh if c not in refresh],
                   "pieces_named_that_are_not_decaying": [
                       {"content_id": c, "the_figures_say": join(says[c]) if c in says else "no search query shows it"}
                       for c in refresh if c not in found_refresh],
                   "briefs_found_and_not_named": [q for q in found_briefs if q not in briefs],
                   "queries_named_for_a_brief_and_not_proposed": [q for q in briefs if q not in found_briefs],
                   "competing_found_and_not_named": [q for q in found_rivals if q not in rivals],
                   "queries_named_competing_and_not_found": [q for q in rivals if q not in found_rivals]}
        against = {"agrees": not any(against.values()), **against}
        promises = words_found(normal(body.text), d().get("mk_rules", {}).get("SCP-6", {}).get("words", []))
        points = [f"\"{w}\": a plan promises no position, no ranking and no number of visits (SCP-6)." for w in promises]
        holder = d().setdefault("mk_search_content_plans", {}).setdefault(r["month"], {"id": r["month"]})
        v = st.add_draft(holder, "drafts", {
            "month": r["month"], "title": body.title, "text": body.text, "refresh_content_ids": refresh,
            "brief_query_ids": briefs, "competing_query_ids": rivals,
            "found_when_saved": {"pages_to_refresh": found_refresh, "dips_in_demand": [x["content_id"] for x in r["dips_in_demand"]],
                                 "briefs_to_write": found_briefs, "competing": found_rivals,
                                 "no_brief": [x["query_id"] for x in r["no_brief"]]},
            "against_the_figures": against, "points": points}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["month"], "draft": v, "against_the_figures": against,
                "points": points,
                "message": f"Version {v['version']} of the search content plan for {r['month']} is saved as a draft"
                           + (", and agrees with the figures" if against["agrees"] else
                              ", and does not agree with the figures")
                           + (f", with {plural(len(points), 'point')} to correct" if points else "")
                           + ". No page is changed and no position is promised (SCP-6). " + NOTHING_SENT}

    # -------------------------------------------------------------- account signals
    @reg(app, "get", "/target-accounts", "list_target_accounts", "List the target accounts with what changed",
         "List the target accounts the team follows (TAC-6201 to TAC-6208), each a customer company of the sales system "
         "with the list it is on, why it is followed and the account's owner in the sales team, and, worked out in "
         "code for the newest four weeks set against the four weeks before (a week is seven days and the newest ends "
         "the day before the company date, ACS-2): the signals of each period (web visits, enquiry forms, downloads, "
         "opportunities opened and support cases or tickets opened), the web visits of the two periods with whether "
         "they rose, fell or were steady (a move of 50% or more, ACS-4), the changes as sentences and the standing: "
         "change, no change, too few signals to say (fewer than 10 signals in the two periods together, ACS-3) or no "
         "signal held. The opportunities, support cases and tickets are read from the sales system and the support "
         "system through the store. A signal is held for a company; no person is named, no contact is read and no "
         "company is given a score (ACS-5). Filters, all optional: a standing and a list. It reads only.")
    def list_target_accounts(standing: str | None = Query(None, description="change, no change, too few signals to say "
                                                                            "or no signal held."),
                             list_name: str | None = Query(None, description="Only the accounts on this list, for "
                                                                             "example house builders.")):
        items = []
        for t in targets():
            if list_name and flat(list_name) != flat(t["list"]):
                continue
            x = signals_read(d(), t)
            if standing and flat(standing) != x["standing"]:
                continue
            items.append({k: x[k] for k in ("id", "account_id", "name", "town", "list", "followed_for", "account_owner",
                                            "signals_in_the_two_periods", "web_visits", "changes", "standing", "sentence")}
                         | {"period_before": {k: v for k, v in x["period_before"].items() if k != "web_visits_by_section"},
                            "period_newest": {k: v for k, v in x["period_newest"].items() if k != "web_visits_by_section"}})
        weeks = weeks_held(d())
        by_standing = {s: [i["account_id"] for i in items if i["standing"] == s] for s in STANDINGS}
        return found(items, looked_for(standing=standing, list=list_name), "target account",
                     period_newest={"from": weeks[-WEEKS_IN_A_PERIOD][0], "to": weeks[-1][1]},
                     period_before={"from": weeks[-2 * WEEKS_IN_A_PERIOD][0], "to": weeks[-WEEKS_IN_A_PERIOD - 1][1]},
                     accounts_by_standing=by_standing,
                     digests_on_file=len(d().get("mk_company_signal_digests", {}).get(period_key(), {}).get("drafts", [])))

    @reg(app, "get", "/target-accounts/{account_id}", "get_account_signals",
         "Get a target account with every week of signals",
         "Read one target account whole, by its own id or by its account id in the sales system: the company's name "
         "and town, the list it is on, why it is followed and the account's owner in the sales team; under weeks, each "
         "of the eight weeks held, oldest first, with the web visits by section of the website, the enquiry forms sent "
         "and the pieces of the content library downloaded (the weekly signal rows SGW-6301 to SGW-6356), and the "
         "opportunities opened and the support cases and tickets opened in that week, read from the sales system and "
         "the support system through the store with the id, the day and the source of each; period_newest and "
         "period_before, the totals of the newest four weeks and of the four before with the section most visited; "
         "web_visits with whether they rose, fell or were steady (ACS-4); changes, each change as a sentence; and the "
         "standing: change, no change, too few signals to say (ACS-3) or no signal held. No cause is given for a "
         "change. A signal is held for a company: no person is named, no contact is read and no score is given "
         "(ACS-5). An account not on the list answers 404 with the list written out. It reads only.")
    def get_account_signals(account_id: str = Path(..., description="The target account's id, for example TAC-6201, or "
                                                                    "its account id in the sales system, for example "
                                                                    "ACC-1266.")):
        return signals_read(d(), target_asked(d(), account_id))

    @reg(app, "post", "/account-signal-digests", "save_account_signal_digest", "Save an account signal digest (draft)",
         "Save the text of an account signal digest for the newest period as a draft, with the target accounts it "
         "states a change for and the target accounts it names as holding too few signals to say, by account id. The "
         "standing of every target account as it stands when the digest is saved is kept beside the text, and "
         "against_the_signals says whether the digest agrees with what the code found: the changes found and not "
         "named, the accounts named with a change that hold none (with the standing of each), and the same for too few "
         "to say. points names each word of the text that scores, grades or ranks (ACS-5) and a contact detail in the "
         "text. This is a draft for the account owners in the sales team to read, kept with who wrote it, a time and a "
         "version number; nothing is sent, no account, opportunity or task is made or changed in the sales system "
         "(ACS-6), and nothing is published, posted or scheduled. Refused with 422, and nothing saved, for an account "
         "that is not on the target list.")
    def save_account_signal_digest(body: DigestBody):
        on_list = {t["account_id"]: t for t in targets()}
        by_tac = {t["id"]: t["account_id"] for t in targets()}
        changed = [by_tac.get(x, x) for x in ids_of(body.accounts_with_a_change)]
        few = [by_tac.get(x, x) for x in ids_of(body.accounts_too_few_to_say)]
        unknown = [x for x in changed + few if x not in on_list]
        if unknown:
            raise HTTPException(422, f"Not on the target account list: {', '.join(dict.fromkeys(unknown))}. The list "
                                     f"holds {', '.join(on_list)}. Nothing was saved.")
        standing = {t["account_id"]: signals_read(d(), t)["standing"] for t in targets()}
        found_changed = [a for a, s in standing.items() if s == "change"]
        found_few = [a for a, s in standing.items() if s == "too few signals to say"]
        against = {"changes_found_and_not_named": [a for a in found_changed if a not in changed],
                   "named_with_a_change_and_not_found": [{"account_id": a, "standing": standing[a]} for a in changed
                                                         if a not in found_changed],
                   "too_few_found_and_not_named": [a for a in found_few if a not in few],
                   "named_too_few_and_not_found": [{"account_id": a, "standing": standing[a]} for a in few
                                                   if a not in found_few]}
        against = {"agrees": not any(against.values()), **against}
        low = normal(body.text)
        points = [f"\"{w}\": no company and no salesperson is given a score, a grade or a rank (ACS-5)."
                  for w in words_found(low, d().get("mk_rules", {}).get("ACS-5", {}).get("words", []))]
        if "@" in body.text or re.search(r"\bCON-\d+", body.text):
            points.append("The text holds a contact detail; a digest is of companies and holds none (ACS-5).")
        key = period_key()
        holder = d().setdefault("mk_company_signal_digests", {}).setdefault(key, {"id": key})
        v = st.add_draft(holder, "drafts", {
            "period_ending": key, "title": body.title, "text": body.text, "accounts_with_a_change": changed,
            "accounts_too_few_to_say": few, "standing_when_saved": standing, "against_the_signals": against,
            "points": points}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": key, "draft": v, "against_the_signals": against, "points": points,
                "message": f"Version {v['version']} of the account signal digest for the four weeks to {long_date(key)} is "
                           "saved as a draft"
                           + (", and agrees with the signals" if against["agrees"] else
                              ", and does not agree with the signals")
                           + (f", with {plural(len(points), 'point')} to correct" if points else "")
                           + ". Nothing is sent and no account is changed (ACS-6). " + NOTHING_SENT}


__all__ = ["register", "movement", "query_read", "review", "signals_read", "weeks_held"]

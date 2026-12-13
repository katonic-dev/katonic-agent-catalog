"""Seed of the marketing system, part 9: search demand and account signals.

Search: the search queries SQY-6101 to SQY-6108 (a query buyers type into search network A, the product it is about, a
keyword tool's estimate of the searches in a month and, for each page of ours shown for it, the impressions, the clicks
and the average position for each of the six months ended before the company date's month; a page holds no figures for
a month before it was published) and the search content rules SCP-1 to SCP-6. A page is a page on a web domain of the
brand register and a piece of the content library. Search network A and the keyword tool are simulated.

Account signals: the target accounts TAC-6201 to TAC-6208 (customer companies of the sales system the team follows, each
with the list it is on and why), the weekly signal rows SGW-6301 to SGW-6356 (for one company in one week: the visits
to each section of the website, the enquiry forms sent and the pieces of the content library downloaded) for the eight
weeks ended the day before the company date, and the account signal rules ACS-1 to ACS-6. The opportunities, the
support cases and the tickets opened in a week are read from the sales system and the support system through the store
and are not copied here. A signal is held for a company. No person, no name and no contact detail is held, and no
company is given a score.

Planted: SQY-6101 is decaying on the isolation valve sheet (CLB-7604); SQY-6102 falls on the elbow sheet (CLB-7602)
with its position unchanged, a dip in demand and not decay; SQY-6103 rises, and the second page shown for it holds
under 10% of its impressions; for SQY-6104 the channel sheet (CLB-7606) and the channel guide (CLB-7614) compete;
SQY-6105 is steady; SQY-6106 is shown no page of ours; SQY-6107 is shown no page and is about PRD-1709, which is not
promoted; SQY-6108 holds two months of figures. ACC-1266 holds a real change (its visits rise from 6 to 31, with a
first enquiry and two downloads); ACC-1261 holds three support cases and tickets opened in the newest period; the
visits of ACC-1241 fall; ACC-1231 holds no change; the visits of ACC-1204 rise by exactly 50%; ACC-1252 is steady on
the web; ACC-1239 holds five signals, too few to say; ACC-1238 holds no signal.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_marketing_competitive import PAGES as PAGES_HELD
from .seed_marketing_content import months_ended
from .seed_registry import written_to_date

# ------------------------------------------------------------------ search
POSITION_WORSE_BY = 1.0
COMPETING_FROM_PERCENT = 10

SEARCH_RULES = [
    ("SCP-1", "A figure is given with the month it is for and what it counts: impressions (the times a page of ours was "
              "shown for the query), clicks, and the average position, which is lower when it is better. Search network "
              "A is simulated and named by letter.", {}),
    ("SCP-2", "A page is decaying for a query when its clicks fell in each of the newest three months and its average "
              "position in the newest month is worse than three months before by 1.0 or more. The pages to refresh are "
              "listed by the clicks lost over those three months, most first.", {}),
    ("SCP-3", "A fall is a dip in demand, not decay, when the clicks and the impressions fell in each of the newest "
              "three months and the average position is not worse by 1.0. No refresh is proposed for it. Fewer than "
              "four months of figures are too little to say.", {}),
    ("SCP-4", "Two pages compete for a query when, in the newest month, each holds at least 10% of the impressions of "
              "the query. Both are named and one is to be kept for the query. A second page with less than 10% is not "
              "named as competing.", {}),
    ("SCP-5", "A brief is proposed for a query no page of ours is shown for, where the query is about a product that is "
              "promoted. No brief is proposed for a product that is not promoted (CNR-3).", {}),
    ("SCP-6", "A plan is a draft and promises nothing: no position, no ranking and no number of visits. The words will "
              "rank, rank first, first page, top of the results, top spot and position one are not used. No page is "
              "changed, and no cause is given for a rise or a fall.",
     {"words": ["will rank", "rank first", "first page", "top of the results", "top spot", "position one"]}),
]
PAGES = {**PAGES_HELD, "tee sheet": ("BNR-7106", "/products/press-fit-tee-22-mm", "CLB-7603")}

# id, query, product, the keyword tool's searches in a month, the pages shown: (a key of PAGES, impressions, clicks and
# average position of the six months, oldest first; None is a month the page holds no figures for)
QUERIES = [
    ("SQY-6101", "isolation valve quarter turn", "PRD-1703", 2900, [
        ("valve sheet", [2400, 2450, 2400, 2380, 2350, 2300], [190, 192, 188, 160, 131, 104],
         [3.1, 3.0, 3.2, 4.4, 5.6, 6.8])]),
    ("SQY-6102", "press-fit elbow 22 mm", "PRD-1701", 6100, [
        ("elbow sheet", [5200, 5100, 5000, 4300, 3600, 3000], [416, 408, 400, 344, 288, 240],
         [2.1, 2.0, 2.1, 2.1, 2.0, 2.1])]),
    ("SQY-6103", "brackets for filled pipework", "PRD-1704", 2400, [
        ("brackets guide", [None, 1200, 1500, 1650, 1800, 1950], [None, 84, 120, 140, 160, 180],
         [None, 6.0, 4.8, 4.1, 3.6, 3.2]),
        ("bracket sheet", [300, 280, 260, 110, 105, 100], [9, 8, 8, 3, 3, 3], [9.5, 9.8, 10.2, 10.4, 10.3, 10.5])]),
    ("SQY-6104", "pipe support channel", "PRD-1705", 2100, [
        ("channel sheet", [None, None, 1400, 1500, 1100, 900], [None, None, 98, 105, 60, 45],
         [None, None, 4.0, 3.8, 5.5, 6.2]),
        ("channel guide", [None, None, None, None, 700, 800], [None, None, None, None, 35, 44],
         [None, None, None, None, 7.0, 6.5])]),
    ("SQY-6105", "what does msb 4410 require", "PRD-1702", 950, [
        ("standard guide", [None, None, 800, 820, 810, 830], [None, None, 64, 66, 65, 67], [None, None, 2.5, 2.4, 2.5, 2.4])]),
    ("SQY-6106", "pipe support channel load table", "PRD-1705", 720, []),
    ("SQY-6107", "legacy valve 15 mm replacement", "PRD-1709", 260, []),
    ("SQY-6108", "planned maintenance several sites", "PRD-1707", 1100, [
        ("maintenance guide", [None, None, None, None, 900, 880], [None, None, None, None, 90, 70],
         [None, None, None, None, 3.0, 3.4])]),
]


def queries(today: date) -> dict:
    months = [m[0] for m in months_ended(today)]
    out = {}
    for qid, query, pid, searches, pages in QUERIES:
        shown = []
        for key, impressions, clicks, positions in pages:
            domain, path, piece = PAGES[key]
            shown.append({"page": {"domain_id": domain, "path": path, "content_id": piece},
                          "monthly": [{"month": months[k], "impressions": impressions[k], "clicks": clicks[k],
                                       "average_position": positions[k]} for k in range(6) if impressions[k] is not None]})
        out[qid] = {"id": qid, "query": query, "product_id": pid, "network": "search network A",
                    "searches_in_a_month": searches, "searches_from": "a keyword tool's estimate (simulated)",
                    "pages": shown, "owner": "EMP-3472"}
    return out


# ------------------------------------------------------------------ account signals
WEEKS_HELD = 8
WEEKS_IN_A_PERIOD = 4
FEWEST_SIGNALS = 10
WEB_MOVED_FROM_PERCENT = 50

SIGNAL_RULES = [
    ("ACS-1", "A signal is something a source holds about a customer company in a week: a visit to a section of the "
              "website, an enquiry form sent, a piece of the content library downloaded, an opportunity opened in the "
              "sales system, or a support case or ticket opened. Each is given with its source and its week.", {}),
    ("ACS-2", "A week is seven days, and the newest ends the day before the company date. The newest period is the "
              "newest four weeks; it is set against the four weeks before it.", {}),
    ("ACS-3", "An account with fewer than 10 signals in the two periods together is too few to say: what is held is "
              "listed, and no change is stated for it.", {}),
    ("ACS-4", "Web visits rose or fell when the newest period differs from the one before by 50% of it or more; less is "
              "steady. An enquiry, a download, an opportunity or a support case in the newest period is named as new. No "
              "cause is given for a change.", {}),
    ("ACS-5", "A digest is of companies. No person is named and no contact detail is read or written. No company and no "
              "salesperson is given a score, a grade or a rank; the words score, scored, scoring, grade, graded, ranked, "
              "hot lead and hot account are not used.",
     {"words": ["score", "scored", "scoring", "grade", "graded", "ranked", "hot lead", "hot account"]}),
    ("ACS-6", "A digest is a draft for the account's owner in the sales team to read. Nothing is sent, no account is "
              "changed and no task is made in the sales system.", {}),
]
# id, account, the list it is on, why it is followed, added on
TARGETS = [
    ("TAC-6201", "ACC-1266", "housing providers", "Planned maintenance across several blocks.", "1 Sep 2026"),
    ("TAC-6202", "ACC-1261", "care estates", "Planned maintenance; a service customer already.", "1 Sep 2026"),
    ("TAC-6203", "ACC-1241", "hospital estates", "Heavy brackets and maintenance for the estate.", "1 Sep 2026"),
    ("TAC-6204", "ACC-1231", "house builders", "Press-fit fittings and installation for new homes.", "1 Sep 2026"),
    ("TAC-6205", "ACC-1252", "contractors", "Press-fit fittings; a trade account already.", "15 Sep 2026"),
    ("TAC-6206", "ACC-1204", "marine and docks", "Isolation valves for the dry dock.", "15 Sep 2026"),
    ("TAC-6207", "ACC-1239", "house builders", "Press-fit fittings for a first development.", "1 Oct 2026"),
    ("TAC-6208", "ACC-1238", "logistics parks", "Pipe support channel for warehouse fit-outs.", "1 Oct 2026"),
]
# For each account a source holds signals for: the visits of the eight weeks, oldest first; the two sections most
# visited in the four older weeks and in the four newer; the weeks with one enquiry form sent; the downloads as (week,
# piece). ACC-1238 holds nothing.
WEB_SIGNALS = {
    "ACC-1266": ([1, 2, 1, 2, 5, 7, 9, 10], ("guides", "installation services"),
                 ("maintenance and commissioning", "guides"), [5], [(5, "CLB-7627"), (6, "CLB-7608")]),
    "ACC-1261": ([3, 2, 3, 3, 3, 3, 2, 4], ("maintenance and commissioning", "guides"),
                 ("maintenance and commissioning", "guides"), [], []),
    "ACC-1241": ([4, 3, 4, 2, 1, 2, 0, 1], ("brackets and supports", "maintenance and commissioning"),
                 ("brackets and supports", "maintenance and commissioning"), [], [(1, "CLB-7612")]),
    "ACC-1231": ([4, 4, 5, 3, 4, 3, 4, 4], ("press-fit fittings", "installation services"),
                 ("press-fit fittings", "installation services"), [], [(2, "CLB-7601")]),
    "ACC-1252": ([5, 4, 5, 4, 5, 5, 4, 6], ("press-fit fittings", "guides"), ("press-fit fittings", "guides"), [], []),
    "ACC-1204": ([2, 3, 2, 3, 3, 4, 4, 4], ("valves", "guides"), ("valves", "guides"), [], []),
    "ACC-1239": ([0, 1, 0, 0, 1, 0, 1, 1], ("press-fit fittings", "guides"), ("press-fit fittings", "guides"), [], []),
}


def weeks(today: date) -> list[tuple[str, str]]:
    """The eight weeks ended the day before the company date, oldest first: (first day, last day)."""
    out = []
    for k in range(WEEKS_HELD):
        last = today - timedelta(days=1 + 7 * (WEEKS_HELD - 1 - k))
        out.append(((last - timedelta(days=6)).isoformat(), last.isoformat()))
    return out


def signals(today: date) -> dict:
    out, n = {}, 6300
    held = weeks(today)
    for _tid, account, *_ in TARGETS:
        if account not in WEB_SIGNALS:
            continue
        visits, older, newer, enquiry_weeks, downloads = WEB_SIGNALS[account]
        for k, (first, last) in enumerate(held):
            n += 1
            main, second = older if k < WEEKS_HELD - WEEKS_IN_A_PERIOD else newer
            by_section = [{"section": s, "visits": v} for s, v in ((main, visits[k] - visits[k] // 3), (second, visits[k] // 3))
                          if v]
            out[f"SGW-{n}"] = {"id": f"SGW-{n}", "account_id": account, "week_starting": first, "week_ending": last,
                               "web_visits": visits[k], "web_visits_by_section": by_section,
                               "enquiry_forms": 1 if k in enquiry_weeks else 0,
                               "downloads": [piece for week, piece in downloads if week == k]}
    return out


def build_demand(today: date) -> dict:
    rules = {rid: {"id": rid, "kind": "search content", "text": text, **extra} for rid, text, extra in SEARCH_RULES}
    rules.update({rid: {"id": rid, "kind": "account signal", "text": text, **extra} for rid, text, extra in SIGNAL_RULES})
    return {"mk_rules": rules, "mk_search_queries": queries(today), "mk_search_content_plans": {},
            "mk_target_list": {tid: {"id": tid, "account_id": account, "list": name, "followed_for": why,
                                         "added_on": written_to_date(today, added), "added_by": "EMP-3470"}
                                   for tid, account, name, why, added in TARGETS},
            "mk_company_signals": signals(today), "mk_company_signal_digests": {}}


def counts(d: dict) -> dict:
    return {"marketing target accounts": len(d.get("mk_target_list", {}))}

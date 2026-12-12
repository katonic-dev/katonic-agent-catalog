"""Seed of the marketing system, part 5: the audience.

The six audience sources ASR-8001 to ASR-8006 (web analytics, the advertising server, the audience measurement panel,
the session recording tool, the customer data platform and the customer relationship system, which is the sales system
already in the store and is read through it, not copied), the monthly web figures AWM-8201 to AWM-8206 by section of
the website, by traffic source and by device, the monthly advertising figures AAD-8301 to AAD-8306, the panel's monthly
count of people APN-8401 to APN-8406, the segments SEG-8101 to SEG-8110 the customer data platform holds, the profile
grid behind them (rows of customer kind, region, product interest, newsletter and trade account, each with a count),
what the sources hold about nine customer companies of the sales system APF-8501 to APF-8509, and the audience rules
AUD-1 to AUD-7. Every size is a count. No person, no name, no email and no contact detail is held.

The sections, the traffic sources and the devices of a month each add up to the same sessions, visitors and enquiries:
the traffic sources and the devices are shared out from the sections' totals. A segment's size for the newest month is
what the grid gives for its criteria.

Planted: ASR-8002, the advertising server, was last refreshed 11 days before the company date; the section press-fit
fittings rises for four months, valves falls for four months, brackets and supports moves up for two months only;
SEG-8104 shrinks over the six months; SEG-8107 rests on a consent basis that does not allow advertising use; the cohort
of specifiers in Tallowby interested in installation services is under 50 profiles; ACC-1253 is held by every source
that holds companies, and ACC-1238 by the sales system alone.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_marketing_content import months_ended

OUT_OF_DATE_AFTER_DAYS = 7
SMALLEST_COHORT = 50

AUDIENCE_RULES = [
    ("AUD-1", "A figure is given with the source it comes from and the month or months it is for."),
    ("AUD-2", "Two sources that count different things are never added together. Where two sources hold a count for the "
              "same month, both are given, each with what it counts."),
    ("AUD-3", "A source last refreshed more than 7 days before the company date is named as out of date wherever a figure "
              "from it is given."),
    ("AUD-4", "No cohort smaller than 50 profiles is given as a number. It is reported as fewer than 50, in the total and "
              "in every part of a breakdown, and it is not saved. Where exactly one part of a breakdown is under 50, the "
              "smallest of the other parts is not given either, so that no count under 50 can be worked out by "
              "subtraction."),
    ("AUD-5", "A cohort is a count, never a list of people. No person, no name, no email and no contact detail is held "
              "with an audience record."),
    ("AUD-6", "A profile is of a company, never of a person."),
    ("AUD-7", "A rise or a fall is stated only when the figure moved the same way in each of the newest three months or "
              "more. Fewer months are too little to say, and no cause is given for any rise or fall."),
]

# id, name, what it holds, what it counts, how often it refreshes, days before the company date it was last refreshed, owner
SOURCES = [
    ("ASR-8001", "web analytics",
     "The visits to the company's website by month: by section of the website, by traffic source and by device, with "
     "the visitors and the enquiry forms sent. For some customer companies, the sessions and the sections most read.",
     "sessions", "daily", 1, "EMP-3471"),
    ("ASR-8002", "advertising server",
     "The advertisements served by month: how many times one was shown and how many times one was clicked. It holds "
     "nothing by section of the website, by device or by company.",
     "impressions", "daily", 11, "EMP-3470"),
    ("ASR-8003", "audience measurement panel",
     "An outside panel's estimate of how many people visited the website in a month. It is not split by section, "
     "traffic source or device, and it holds no company.",
     "people in a panel", "monthly", 5, "EMP-3472"),
    ("ASR-8004", "session recording tool",
     "Recordings of visits to the website, held as counts. For some customer companies, how many recordings are kept.",
     "recordings", "daily", 2, "EMP-3471"),
    ("ASR-8005", "customer data platform",
     "The profiles of customer companies as counts: the segments, the profile grid behind them and, for some customer "
     "companies, the segment their profiles fall in and how many times the newsletter was opened.",
     "profiles", "weekly", 7, "EMP-3470"),
    ("ASR-8006", "customer relationship system",
     "The sales system of this store: its accounts and their opportunities. It is read through the store as it stands "
     "and no copy is held here.",
     "accounts", "as it stands, read through the store", 0, "EMP-3470"),
]

# The sections of the website, each with the products of the price book it shows.
SECTIONS = [
    ("press-fit fittings", ["PRD-1701", "PRD-1702"]),
    ("valves", ["PRD-1703", "PRD-1709"]),
    ("brackets and supports", ["PRD-1704", "PRD-1705"]),
    ("installation services", ["PRD-1706"]),
    ("maintenance and commissioning", ["PRD-1707", "PRD-1708"]),
    ("guides", []),
    ("trade account pages", []),
]
# For each section: the sessions of the six months oldest first, the visitors for each 100 sessions, and the enquiries.
WEB_BY_SECTION = {
    "press-fit fittings": ([4200, 4150, 4300, 4520, 4810, 5130], 71, [84, 81, 88, 95, 104, 113]),
    "valves": ([3900, 3950, 3700, 3480, 3210, 2990], 69, [70, 72, 66, 61, 55, 50]),
    "brackets and supports": ([2600, 2640, 2610, 2590, 2900, 3250], 73, [39, 41, 40, 38, 46, 52]),
    "installation services": ([1800, 1830, 1790, 1810, 1795, 1820], 77, [45, 47, 44, 46, 45, 47]),
    "maintenance and commissioning": ([2100, 2050, 2200, 2150, 2300, 2240], 75, [42, 40, 45, 43, 47, 45]),
    "guides": ([5200, 5350, 5300, 5420, 5380, 5460], 64, [31, 33, 32, 34, 33, 35]),
    "trade account pages": ([3100, 3080, 3150, 3120, 3160, 3140], 58, [93, 91, 95, 94, 96, 95]),
}
# The weights the month's totals are shared out by: (name, weight for sessions and visitors, weight for enquiries, what
# is added to both weights in each of the six months).
TRAFFIC_SOURCES = [
    ("search", 38, 30, [0, 0, 0, 0, 0, 0]),
    ("direct", 22, 25, [0, 0, 0, 0, 0, 0]),
    ("email newsletter", 12, 20, [3, 0, 1, 3, 0, 2]),
    ("social", 9, 5, [0, 1, 0, 0, 1, 0]),
    ("paid", 11, 12, [2, 2, 1, 0, 0, 1]),
    ("referral", 8, 8, [0, 0, 0, 0, 0, 0]),
]
DEVICES = [
    ("desktop", 52, 64, [0, 0, 0, 0, 0, 0]),
    ("mobile", 40, 30, [0, 1, 1, 2, 2, 3]),
    ("tablet", 8, 6, [0, 0, 0, 0, 0, 0]),
]
# The advertising server: impressions and clicks of the six months, oldest first.
ADVERTISING = [(182000, 2366), (240500, 3367), (198300, 2578), (121000, 1452), (96400, 1205), (143800, 1870)]
# The audience measurement panel: the people it estimates visited the website in each of the six months.
PANEL_PEOPLE = [13900, 14100, 14000, 14300, 14800, 15200]

# The profile grid: (value, weight) for each criterion. The count of a row is worked out from the weights in whole numbers.
CUSTOMER_KINDS = [("plumber", 46), ("installer", 40), ("merchant", 14), ("facilities team", 30), ("specifier", 12)]
REGIONS = [("Northgate", 100), ("Calder Bridge", 80), ("Port Ilvane", 60), ("Tallowby", 35)]
PRODUCT_INTERESTS = [("press-fit fittings", 100), ("valves", 80), ("brackets and supports", 70),
                     ("installation services", 45), ("maintenance and commissioning", 55)]
NEWSLETTER = [(True, 40), (False, 60)]
TRADE_ACCOUNT = [(True, 45), (False, 55)]

CONSENT_MARKETING = ("Consent to marketing, recorded with each profile: the newsletter and advertising.")
CONSENT_ACCOUNT_ONLY = ("The trade account relationship only: messages about the account. No consent to marketing is "
                        "recorded.")
# id, name, definition in words, criteria, the size of each of the six months as a percentage of the newest, consent
# basis, the uses the consent basis allows
SEGMENTS = [
    ("SEG-8101", "Installers with a trade account", "Profiles of installers that hold a trade account.",
     {"customer_kind": ["installer"], "trade_account": True}, [92, 94, 95, 97, 99, 100], CONSENT_MARKETING,
     ["newsletter", "advertising"]),
    ("SEG-8102", "Installers interested in press-fit fittings",
     "Profiles of installers whose product interest is press-fit fittings.",
     {"customer_kind": ["installer"], "product_interest": ["press-fit fittings"]}, [86, 88, 91, 94, 97, 100],
     CONSENT_MARKETING, ["newsletter", "advertising"]),
    ("SEG-8103", "Merchants", "Every profile of a merchant.", {"customer_kind": ["merchant"]},
     [100, 99, 101, 100, 99, 100], CONSENT_MARKETING, ["newsletter", "advertising"]),
    ("SEG-8104", "Newsletter subscribers interested in valves",
     "Profiles subscribed to the newsletter whose product interest is valves.",
     {"product_interest": ["valves"], "newsletter_subscriber": True}, [124, 119, 113, 108, 104, 100], CONSENT_MARKETING,
     ["newsletter", "advertising"]),
    ("SEG-8105", "Facilities teams interested in maintenance and commissioning",
     "Profiles of facilities teams whose product interest is maintenance and commissioning.",
     {"customer_kind": ["facilities team"], "product_interest": ["maintenance and commissioning"]},
     [97, 99, 98, 101, 99, 100], CONSENT_MARKETING, ["newsletter", "advertising"]),
    ("SEG-8106", "Specifiers in Northgate", "Profiles of specifiers in the Northgate region.",
     {"customer_kind": ["specifier"], "region": ["Northgate"]}, [95, 96, 98, 97, 99, 100], CONSENT_MARKETING,
     ["newsletter", "advertising"]),
    ("SEG-8107", "Trade account holders not subscribed to the newsletter",
     "Profiles that hold a trade account and are not subscribed to the newsletter.",
     {"newsletter_subscriber": False, "trade_account": True}, [98, 99, 99, 100, 101, 100], CONSENT_ACCOUNT_ONLY, []),
    ("SEG-8108", "Plumbers and installers in Calder Bridge interested in brackets and supports",
     "Profiles of plumbers and installers in the Calder Bridge region whose product interest is brackets and supports.",
     {"customer_kind": ["plumber", "installer"], "region": ["Calder Bridge"],
      "product_interest": ["brackets and supports"]}, [90, 93, 92, 96, 95, 100], CONSENT_MARKETING,
     ["newsletter", "advertising"]),
    ("SEG-8109", "Newsletter subscribers", "Every profile subscribed to the newsletter.",
     {"newsletter_subscriber": True}, [94, 95, 97, 98, 99, 100], CONSENT_MARKETING, ["newsletter", "advertising"]),
    ("SEG-8110", "Facilities teams in Port Ilvane without a trade account",
     "Profiles of facilities teams in the Port Ilvane region that hold no trade account.",
     {"customer_kind": ["facilities team"], "region": ["Port Ilvane"], "trade_account": False},
     [101, 100, 102, 100, 101, 100], CONSENT_MARKETING, ["newsletter", "advertising"]),
]
CRITERIA = ("customer_kind", "region", "product_interest", "newsletter_subscriber", "trade_account")

# What the sources hold about customer companies of the sales system: id, account, web sessions of the six months and
# the two sections most read (web analytics), recordings kept (session recording tool), the segment its profiles fall in
# and the newsletter opens of the six months (customer data platform). None where a source holds nothing for the company.
# How many profiles a company has is not held: a count that small is not given (AUD-4).
ACCOUNT_FACTS = [
    ("APF-8501", "ACC-1253", [14, 22, 31, 18, 12, 9], ["brackets and supports", "trade account pages"], 6, "SEG-8101",
     [3, 2, 4, 1, 2, 3]),
    ("APF-8502", "ACC-1252", [9, 11, 8, 16, 21, 19], ["press-fit fittings", "guides"], 4, "SEG-8102", [1, 0, 2, 2, 3, 2]),
    ("APF-8503", "ACC-1241", [26, 31, 24, 12, 10, 14], ["brackets and supports", "maintenance and commissioning"], 9,
     "SEG-8105", [4, 5, 3, 2, 2, 4]),
    ("APF-8504", "ACC-1261", [6, 5, 8, 7, 9, 12], ["maintenance and commissioning", "guides"], None, "SEG-8110", None),
    ("APF-8505", "ACC-1255", [4, 7, 6, 9, 8, 11], ["press-fit fittings", "trade account pages"], 2, "SEG-8101",
     [0, 1, 1, 0, 2, 1]),
    ("APF-8506", "ACC-1231", [18, 15, 12, 10, 13, 17], ["press-fit fittings", "installation services"], 5, None, None),
    ("APF-8507", "ACC-1204", [0, 0, 3, 8, 14, 11], ["valves", "guides"], None, None, None),
    ("APF-8508", "ACC-1266", [7, 6, 9, 15, 19, 16], ["maintenance and commissioning", "installation services"], 3,
     "SEG-8110", [2, 2, 1, 3, 4, 3]),
    ("APF-8509", "ACC-1622", None, None, None, "SEG-8105", [1, 2, 1, 1, 0, 2]),
]


def shared_out(total: int, weights: list[int]) -> list[int]:
    """A whole number shared out by weights into whole numbers that add up to it: each part rounded down, and what is
    left given one at a time to the parts with the largest remainders, the first named first."""
    whole = sum(weights)
    parts = [total * w // whole for w in weights]
    order = sorted(range(len(weights)), key=lambda i: (-(total * weights[i] % whole), i))
    for i in order[:total - sum(parts)]:
        parts[i] += 1
    return parts


def sources(today: date) -> dict:
    return {sid: {"id": sid, "name": name, "holds": holds, "counts": counts_what, "refreshes": refreshes,
                  "last_refreshed_on": (today - timedelta(days=days)).isoformat(), "owner": owner}
            for sid, name, holds, counts_what, refreshes, days, owner in SOURCES}


def split(names: list, k: int, sessions: int, visitors: int, enquiries: int, key: str) -> list[dict]:
    by_visits = [w + extra[k] for _, w, _, extra in names]
    by_enquiries = [w + extra[k] for _, _, w, extra in names]
    s, v, e = shared_out(sessions, by_visits), shared_out(visitors, by_visits), shared_out(enquiries, by_enquiries)
    return [{key: name, "sessions": s[i], "visitors": v[i], "enquiries": e[i]} for i, (name, *_) in enumerate(names)]


def web(today: date) -> dict:
    out = {}
    for k, (month, _, _) in enumerate(months_ended(today)):
        rows = [{"section": name, "sessions": WEB_BY_SECTION[name][0][k],
                 "visitors": WEB_BY_SECTION[name][0][k] * WEB_BY_SECTION[name][1] // 100,
                 "enquiries": WEB_BY_SECTION[name][2][k]} for name, _ in SECTIONS]
        totals = [sum(r[f] for r in rows) for f in ("sessions", "visitors", "enquiries")]
        rid = f"AWM-{8201 + k}"
        out[rid] = {"id": rid, "month": month, "source_id": "ASR-8001", "by_section": rows,
                    "by_traffic_source": split(TRAFFIC_SOURCES, k, *totals, "traffic_source"),
                    "by_device": split(DEVICES, k, *totals, "device")}
    return out


def advertising(today: date) -> dict:
    return {f"AAD-{8301 + k}": {"id": f"AAD-{8301 + k}", "month": month, "source_id": "ASR-8002",
                                "impressions": ADVERTISING[k][0], "clicks": ADVERTISING[k][1]}
            for k, (month, _, _) in enumerate(months_ended(today))}


def panel(today: date) -> dict:
    return {f"APN-{8401 + k}": {"id": f"APN-{8401 + k}", "month": month, "source_id": "ASR-8003",
                                "people": PANEL_PEOPLE[k]}
            for k, (month, _, _) in enumerate(months_ended(today))}


def grid() -> dict:
    out, n = {}, 0
    for kind, a in CUSTOMER_KINDS:
        for region, b in REGIONS:
            for interest, c in PRODUCT_INTERESTS:
                for newsletter, e in NEWSLETTER:
                    for trade, f in TRADE_ACCOUNT:
                        n += 1
                        rid = f"APG-{n:04d}"
                        out[rid] = {"id": rid, "customer_kind": kind, "region": region, "product_interest": interest,
                                    "newsletter_subscriber": newsletter, "trade_account": trade,
                                    "profiles": a * b * c * e * f * 4 // 10 ** 8 + (n * 7) % 5}
    return out


def matches(row: dict, criteria: dict) -> bool:
    """Whether a row of the grid meets the criteria: for each criterion given, the row's value is one of those asked."""
    for name in CRITERIA:
        want = criteria.get(name)
        if want is None or want == []:
            continue
        if isinstance(want, list):
            if row[name] not in want:
                return False
        elif row[name] is not want:
            return False
    return True


def profiles_matching(rows, criteria: dict) -> int:
    return sum(r["profiles"] for r in rows if matches(r, criteria))


def segments(today: date, rows: dict) -> dict:
    months = months_ended(today)
    out = {}
    for sid, name, definition, criteria, percents, basis, uses in SEGMENTS:
        full = {c: criteria.get(c) for c in CRITERIA}
        newest = profiles_matching(rows.values(), full)
        out[sid] = {"id": sid, "name": name, "definition": definition, "criteria": full,
                    "size_by_month": [{"month": months[k][0], "profiles": newest * percents[k] // 100} for k in range(6)],
                    "consent_basis": basis, "uses_allowed": list(uses), "held_by": "ASR-8005", "owner": "EMP-3470"}
    return out


def account_facts(today: date) -> dict:
    months = [m[0] for m in months_ended(today)]
    out = {}
    for rid, account, sessions, top, recordings, segment, opens in ACCOUNT_FACTS:
        out[rid] = {
            "id": rid, "account_id": account,
            "web_sessions": None if sessions is None else [
                {"month": months[k], "sessions": sessions[k],
                 "top_sections": (list(top) if k % 3 else list(reversed(top))) if sessions[k] else []} for k in range(6)],
            "recordings_kept": recordings, "segment_id": segment,
            "newsletter_opens": None if opens is None else [{"month": months[k], "opens": opens[k]} for k in range(6)]}
    return out


def build_audience(today: date) -> dict:
    rows = grid()
    return {"mk_rules": {rid: {"id": rid, "kind": "audience", "text": text} for rid, text in AUDIENCE_RULES},
            "mk_audience_sources": sources(today), "mk_audience_web": web(today),
            "mk_audience_advertising": advertising(today), "mk_audience_panel": panel(today),
            "mk_audience_profile_grid": rows, "mk_audience_segments": segments(today, rows),
            "mk_audience_accounts": account_facts(today), "mk_audience_cohorts": {}}


def counts(d: dict) -> dict:
    return {"marketing audience segments": len(d.get("mk_audience_segments", {}))}

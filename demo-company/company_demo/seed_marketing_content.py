"""Seed of the marketing system, part 3: what the content writer works from.

The content library CLB-7601 to CLB-7630 (title, kind, product, date published, author, word count, the claims it names, a
customer it names, and views and enquiries for each of the six months ended before the company date; a piece published
inside those months has no figures for the months before it; the figures of CLB-7629 are held as written), the
editorial calendar ECS-7701 to ECS-7716 (two slots a week for 8 weeks from the company date), the content rules CNR-1 to
CNR-8 and the briefs CBF-7801 to CBF-7806.

Planted: CBF-7801 is complete; CBF-7802 asks for the expired claim MCL-7206; CBF-7803 is for PRD-1709, which is not
promoted; CBF-7804 repeats CLB-7611, a blog post on the same product published 12 days before the company date; CBF-7805
names no audience; CBF-7806 names Hendra Cold Stores (ACC-1623), for which the sales system holds no reference.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_registry import written_to_date

CONTENT_RULES = [
    ("CNR-1", "Every draft is checked with the marketing text check and saved with the result beside it. Nothing is "
              "published, posted, scheduled or sent from the marketing system; the marketing manager approves a piece "
              "outside it."),
    ("CNR-2", "Each kind of piece has a length range: a blog post 700 to 1,200 words, a case study 600 to 1,000 words, a "
              "product sheet 250 to 400 words, a newsletter 400 to 800 words, a social post up to 700 characters, and a "
              "trade press advertisement 60 to 120 words."),
    ("CNR-3", "A product that is not promoted gets no content: no brief for it is written up and no draft for it is "
              "saved."),
    ("CNR-4", "A piece uses only claims usable on the day it is written. A brief that asks for a claim that is not usable "
              "has the claim named as a point, and the piece is written without it."),
    ("CNR-5", "No repeat: a brief for a piece of the same kind on the same product as a piece published in the 30 days "
              "before the company date goes back to its owner before it is written."),
    ("CNR-6", "A customer is named only when the sales system holds a reference for it whose consent includes a case "
              "study and is in date. A brief that names any other customer goes back to its owner."),
    ("CNR-7", "Every brief names its audience. A brief with no audience goes back to its owner before it is written."),
    ("CNR-8", "A piece is due two days before its calendar slot, so the marketing manager can read it before the slot."),
]
WORD_RANGES = {"blog post": (700, 1200, "words"), "case study": (600, 1000, "words"), "product sheet": (250, 400, "words"),
               "newsletter": (400, 800, "words"), "social post": (0, 700, "characters"),
               "trade press advertisement": (60, 120, "words")}
BASE_VIEWS = {"blog post": 900, "case study": 640, "product sheet": 1300, "newsletter": 1500, "social post": 2400}
# A piece whose views and enquiries are held as written here, oldest month first, and not worked out from its kind:
# CLB-7629 is read more each month and brings fewer enquiries each month.
FIGURES_AS_WRITTEN = {"CLB-7629": [(980, 16), (1010, 15), (1060, 15), (1120, 13), (1190, 11), (1270, 9)]}

LIBRARY = [
    ("CLB-7601", "Press-fit in occupied buildings: no hot works permit", "blog post", "PRD-1701", "12 May 2026", "EMP-3471",
     940, ["MCL-7201", "MCL-7202"], None),
    ("CLB-7602", "Press-fit elbow 22 mm: product sheet", "product sheet", "PRD-1701", "20 Mar 2026", "EMP-3471", 320,
     ["MCL-7201", "MCL-7202", "MCL-7204"], None),
    ("CLB-7603", "Press-fit tee 22 mm: product sheet", "product sheet", "PRD-1702", "2 Apr 2026", "EMP-3471", 300,
     ["MCL-7203", "MCL-7202", "MCL-7204"], None),
    ("CLB-7604", "Isolation valve 22 mm: product sheet", "product sheet", "PRD-1703", "4 Feb 2026", "EMP-3471", 340,
     ["MCL-7205", "MCL-7206", "MCL-7207"], None),
    ("CLB-7605", "Heavy wall bracket: product sheet", "product sheet", "PRD-1704", "6 May 2026", "EMP-3471", 310,
     ["MCL-7208", "MCL-7209", "MCL-7210"], None),
    ("CLB-7606", "Pipe support channel 3 m: product sheet", "product sheet", "PRD-1705", "8 Jul 2026", "EMP-3471", 290,
     ["MCL-7211", "MCL-7212"], None),
    ("CLB-7607", "Twelve blocks in 9 weeks at Corve Valley Housing", "case study", "PRD-1706", "3 Jun 2026", "EMP-3471", 860,
     ["MCL-7216", "MCL-7215"], "ACC-1661"),
    ("CLB-7608", "Planned maintenance at Nancledra Utilities", "case study", "PRD-1707", "14 Jul 2026", "EMP-3471", 780,
     ["MCL-7217"], "ACC-1663"),
    ("CLB-7609", "Services newsletter, summer", "newsletter", None, "1 Jul 2026", "EMP-3470", 620, ["MCL-7217", "MCL-7220"],
     None),
    ("CLB-7610", "Services newsletter, autumn", "newsletter", None, "1 Oct 2026", "EMP-3470", 650, ["MCL-7215", "MCL-7219"],
     None),
    ("CLB-7611", "Why a quarter turn matters in a plant room", "blog post", "PRD-1703", "18 Nov 2026", "EMP-3471", 880,
     ["MCL-7205", "MCL-7207"], None),
    ("CLB-7612", "Choosing brackets for filled pipework", "blog post", "PRD-1704", "9 Jun 2026", "EMP-3472", 1010,
     ["MCL-7209", "MCL-7210"], None),
    ("CLB-7613", "Commissioning records that speed up sign-off", "blog post", "PRD-1708", "21 Aug 2026", "EMP-3471", 760,
     ["MCL-7219", "MCL-7220"], None),
    ("CLB-7614", "Running long pipe routes on channel", "blog post", "PRD-1705", "16 Sep 2026", "EMP-3471", 820,
     ["MCL-7211", "MCL-7212"], None),
    ("CLB-7615", "Elbows rated to 16 bar", "social post", "PRD-1701", "22 May 2026", "EMP-3471", 45,
     ["MCL-7201", "MCL-7214"], None),
    ("CLB-7616", "A joint in under 10 seconds", "social post", "PRD-1701", "30 Jun 2026", "EMP-3471", 40, ["MCL-7202"], None),
    ("CLB-7617", "A like-for-like valve for older installations", "social post", "PRD-1709", "15 Jul 2026", "EMP-3471", 38,
     ["MCL-7221"], None),
    ("CLB-7618", "Channel cut to length on site", "social post", "PRD-1705", "12 Aug 2026", "EMP-3471", 36, ["MCL-7212"],
     None),
    ("CLB-7619", "A commissioning visit within 5 days", "social post", "PRD-1708", "2 Sep 2026", "EMP-3471", 42,
     ["MCL-7220"], None),
    ("CLB-7620", "A method statement on every site", "social post", "PRD-1706", "7 Oct 2026", "EMP-3471", 44, ["MCL-7215"],
     None),
    ("CLB-7621", "What MSB 4410 means for installers", "blog post", "PRD-1702", "28 Jul 2026", "EMP-3472", 1120,
     ["MCL-7204"], None),
    ("CLB-7622", "Forty years of fittings in Meridia", "blog post", None, "15 May 2026", "EMP-3470", 700, ["MCL-7222"], None),
    ("CLB-7623", "Trade newsletter, spring", "newsletter", None, "1 May 2026", "EMP-3470", 540, ["MCL-7201", "MCL-7211"],
     None),
    ("CLB-7624", "Trade newsletter, summer", "newsletter", None, "3 Aug 2026", "EMP-3470", 590, ["MCL-7203", "MCL-7210"],
     None),
    ("CLB-7625", "Trade newsletter, autumn", "newsletter", None, "2 Nov 2026", "EMP-3470", 610, ["MCL-7202", "MCL-7212"],
     None),
    ("CLB-7626", "Brackets after 500 hours of salt spray", "social post", "PRD-1704", "20 Oct 2026", "EMP-3471", 40,
     ["MCL-7210"], None),
    ("CLB-7627", "Planning maintenance across many sites", "blog post", "PRD-1707", "11 Sep 2026", "EMP-3471", 900,
     ["MCL-7217", "MCL-7215"], None),
    ("CLB-7628", "Commissioning visit: product sheet", "product sheet", "PRD-1708", "19 Mar 2026", "EMP-3471", 260,
     ["MCL-7219", "MCL-7220"], None),
    ("CLB-7629", "Planned maintenance: product sheet", "product sheet", "PRD-1707", "19 Mar 2026", "EMP-3471", 280,
     ["MCL-7217", "MCL-7215"], None),
    ("CLB-7630", "Tees tested to 1,000 cycles", "social post", "PRD-1702", "24 Nov 2026", "EMP-3471", 39, ["MCL-7203"], None),
]


def months_ended(today: date, n: int = 6) -> list[tuple[str, str, str]]:
    """The n months ended before the company date's month, oldest first: (YYYY-MM, first day, last day)."""
    out = []
    first = today.replace(day=1)
    for _ in range(n):
        last = first - timedelta(days=1)
        first = last.replace(day=1)
        out.append((first.isoformat()[:7], first.isoformat(), last.isoformat()))
    return list(reversed(out))


def library(today: date) -> dict:
    out = {}
    months = months_ended(today)
    for i, (cid, title, kind, pid, written, author, words, claims, account) in enumerate(LIBRARY):
        published = written_to_date(today, written)
        monthly = []
        for k, (month, first, last) in enumerate(months):
            if published > last:
                continue
            age = sum(1 for m in months[:k + 1] if m[2] >= published) - 1
            views = int(BASE_VIEWS[kind] * (6 + (i * 7 + k * 3) % 9) / 10 * (10 - min(age, 5)) / 10)
            enquiries = views // (60 + (i % 5) * 20)
            if cid in FIGURES_AS_WRITTEN:
                views, enquiries = FIGURES_AS_WRITTEN[cid][k]
            monthly.append({"month": month, "views": views, "enquiries": enquiries})
        out[cid] = {"id": cid, "title": title, "kind": kind, "product_id": pid, "published_on": published, "author": author,
                    "word_count": words, "claims": list(claims), "customer_account_id": account, "monthly": monthly}
    return out


SLOTS = [
    ("ECS-7701", 0, "social post", "planned", "Winter opening hours at the trade counters", None),
    ("ECS-7702", 0, "newsletter", "open", None, None),
    ("ECS-7703", 1, "blog post", "brief written", None, "CBF-7801"),
    ("ECS-7704", 1, "product sheet", "brief written", None, "CBF-7802"),
    ("ECS-7705", 2, "social post", "open", None, None),
    ("ECS-7706", 2, "social post", "brief written", None, "CBF-7803"),
    ("ECS-7707", 3, "blog post", "brief written", None, "CBF-7804"),
    ("ECS-7708", 3, "social post", "open", None, None),
    ("ECS-7709", 4, "newsletter", "brief written", None, "CBF-7805"),
    ("ECS-7710", 4, "social post", "planned", "Commissioning certificates explained", None),
    ("ECS-7711", 5, "blog post", "open", None, None),
    ("ECS-7712", 5, "case study", "brief written", None, "CBF-7806"),
    ("ECS-7713", 6, "trade press advertisement", "planned", "Press-fit range for the spring trade issue", None),
    ("ECS-7714", 6, "social post", "open", None, None),
    ("ECS-7715", 7, "blog post", "open", None, None),
    ("ECS-7716", 7, "newsletter", "planned", "Trade newsletter, winter", None),
]


def slot_date(today: date, sid: str, week: int) -> str:
    second = int(sid[-1]) % 2 == 0  # ECS-7702, 7704, ... are the second slot of their week
    return (today + timedelta(days=7 * week + (4 if second else 2))).isoformat()


def calendar(today: date) -> dict:
    return {sid: {"id": sid, "week": week + 1, "date": slot_date(today, sid, week), "channel": channel, "status": status,
                  "planned_title": title, "brief_id": brief, "owner": "EMP-3470"}
            for sid, week, channel, status, title, brief in SLOTS}


BRIEFS = [
    ("CBF-7801", "Press-fit for school refits", "blog post", "PRD-1701",
     "Installers and facilities teams refitting school heating in the holidays.",
     "Show that press-fit joints let a refit go ahead without hot works permits while the building is closed.",
     ["MCL-7201", "MCL-7202", "MCL-7204"], None, "ECS-7703", "EMP-3470"),
    ("CBF-7802", "Isolation valve 22 mm: product sheet, new edition", "product sheet", "PRD-1703",
     "Facilities managers and maintenance contractors who look after plant rooms.",
     "Replace the product sheet with the current claims.", ["MCL-7205", "MCL-7206", "MCL-7207"], None, "ECS-7704",
     "EMP-3470"),
    ("CBF-7803", "A reminder that the legacy valve fits older installations", "social post", "PRD-1709",
     "Customers repairing older 15 mm installations.", "Remind repair customers that the valve is still available.",
     ["MCL-7221"], None, "ECS-7706", "EMP-3351"),
    ("CBF-7804", "Quarter-turn isolation valves in plant rooms", "blog post", "PRD-1703",
     "Facilities managers who look after plant rooms.", "Explain why a valve that shuts off fully saves a drain-down.",
     ["MCL-7205", "MCL-7207"], None, "ECS-7707", "EMP-3039"),
    ("CBF-7805", "Planned maintenance for the new year", "newsletter", "PRD-1707", "",
     "Ask estates to book their planned maintenance visits early.", ["MCL-7217", "MCL-7215"], None, "ECS-7709",
     "EMP-3054"),
    ("CBF-7806", "Heavy brackets at Hendra Cold Stores", "case study", "PRD-1704",
     "Mechanical contractors fitting out cold stores and warehouses.",
     "Show the heavy wall bracket in a cold store loading bay.", ["MCL-7209", "MCL-7210"], "ACC-1623", "ECS-7712",
     "EMP-3056"),
]


def briefs(today: date, slots: dict) -> dict:
    out = {}
    for bid, title, kind, pid, audience, purpose, claims, account, slot, owner in BRIEFS:
        due = (date.fromisoformat(slots[slot]["date"]) - timedelta(days=2)).isoformat()
        out[bid] = {"id": bid, "title": title, "kind": kind, "product_id": pid, "audience": audience, "purpose": purpose,
                    "claims_wanted": list(claims), "customer_account_id": account, "calendar_slot_id": slot,
                    "requested_by": owner, "writer": "EMP-3471", "due_on": due,
                    "written_on": (today - timedelta(days=4)).isoformat()}
    return out


def build_content(today: date) -> dict:
    slots = calendar(today)
    return {"mk_rules": {rid: {"id": rid, "kind": "content", "text": text} for rid, text in CONTENT_RULES},
            "mk_content_library": library(today), "mk_editorial_calendar": slots,
            "mk_content_briefs": briefs(today, slots), "mk_content_drafts": {}}


def counts(d: dict) -> dict:
    return {"marketing content briefs": len(d.get("mk_content_briefs", {}))}

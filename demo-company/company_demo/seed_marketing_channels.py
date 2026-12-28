"""Seed of the marketing system, part 8: what goes out by channel.

Paid media: the ad groups ADG-9401 to ADG-9408 of the three campaigns of the campaigns part that buy advertising
(CMP-7901 and CMP-7910 on search network A, CMP-7906 on social network B), each with its share of the campaign's budget;
the search terms STM-9501 to STM-9518 (a search term that showed an advertisement of one ad group, with its spend, clicks
and enquiries for each month it holds figures for); the negative terms NGT-9601 to NGT-9603; and the paid media rules
PDM-1 to PDM-6. The networks are simulated and named by letter. The spend and the enquiries of the ad groups of a
campaign add up, month by month, to the spend and the leads the campaigns part holds for it; a difference stops the
build.

Channel variants: the variant channels VSP-1 to VSP-5 (a limit, what the channel requires and what it does not allow),
the source assets SAS-9701 to SAS-9705 (an approved text, the page it is published on, the piece of the content library
it is and the claims of the register it names) and the variant rules VAR-1 to VAR-6.

Lifecycle email: the lifecycle stages LCS-1 to LCS-5 of customer companies with their entry rules, the sequence requests
SQR-9801 to SQR-9806 (a stage, a segment of the audience part and a goal), the sequences on file ESQ-9901 to ESQ-9903,
the suppression rules SUP-1 to SUP-4 the sending system applies, and the lifecycle sequence rules LSQ-1 to LSQ-6.

An enquiry is a company that enquired, counted. A sequence is addressed to the companies of a segment. No person, no
name, no email address and no contact detail is held anywhere.

Planted: in CMP-7901, STM-9501 holds high spend and many enquiries, STM-9503, STM-9504 and STM-9508 hold high spend and
no enquiry, STM-9507 holds high spend and one enquiry, STM-9509 holds no enquiry and is already on the negative list,
STM-9510 holds spend under USD 500.00 and no enquiry, and ADG-9402 spent more than its budget while the campaign did
not; in CMP-7910, which is running, ADG-9404 is exactly on pace, ADG-9405 is over pace and ADG-9406 is under pace, and
STM-9515 holds exactly USD 500.00 and no enquiry. SAS-9701 fits both channels it is wanted for; SAS-9702 names the
expired claim MCL-7206; SAS-9703 is longer than both channels it is wanted for; SAS-9704 names a customer and is wanted
for a channel that names none; SAS-9705 is not approved. SQR-9801 is complete; SQR-9802 is for SEG-8107, whose consent
basis allows no email; SQR-9803 repeats ESQ-9901, a sequence in use; SQR-9804 is for the stage and segment of ESQ-9903,
which is retired; SQR-9805 asks for a person's first name; SQR-9806 asks for six emails.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_marketing_campaigns import CAMPAIGNS, FIGURES, by_month, months_of
from .seed_marketing_competitive import PAGES as PAGES_HELD
from .seed_registry import written_to_date

WASTED_FROM = 500.00
PACE_BAND_PERCENT = 10
MOST_EMAILS = 4
FEWEST_DAYS_APART = 3
UNSUBSCRIBE_SENTENCE = "You can stop these emails at any time from the link below."
MERGE_FIELD_ALLOWED = "company_name"

# ------------------------------------------------------------------ paid media
PAID_RULES = [
    ("PDM-1", "A review reads the figures held and recommends. It changes no bid, no budget, no ad group and no term; a "
              "named person decides each change, outside this system."),
    ("PDM-2", "Wasted spend is the spend of a search term that holds USD 500.00 or more across the months held and no "
              "enquiry. A term with less than USD 500.00 and no enquiry is too little to say and is not named as wasted."),
    ("PDM-3", "A search term that holds a phrase of the negative list is already barred and is not proposed again. A "
              "negative term is proposed only for a wasted term that is not on the list."),
    ("PDM-4", "Pace is the spend over the budget planned to the end of the newest month held, as a percentage to one "
              "decimal, the budget being shared evenly over the days of the campaign. An ad group of a running campaign "
              "is over pace above 110%, under pace below 90% and on pace from 90% to 110%. A finished ad group is over "
              "budget when its spend is more than its budget."),
    ("PDM-5", "The cost for each enquiry is the spend over the enquiries, to two decimals, and is not given where there "
              "is no enquiry (CPR-4). An enquiry is a company that enquired, counted; no person is held with a term. The "
              "figures of a running campaign are not final (CPR-2)."),
    ("PDM-6", "The networks are named by letter only. Whether a search term is about the product is a judgement; it is "
              "stated as one, beside the term and its figures. No result is promised for any change."),
]
NETWORKS = {"search": "search network A", "social": "social network B"}

# id, campaign, name, the kind of network, budget in USD (the budgets of a campaign's ad groups add up to its budget)
AD_GROUPS = [
    ("ADG-9401", "CMP-7901", "Brackets for filled pipework", "search", 12000.00),
    ("ADG-9402", "CMP-7901", "Heavy wall bracket by name", "search", 8000.00),
    ("ADG-9403", "CMP-7901", "Pipe brackets, general", "search", 4000.00),
    ("ADG-9404", "CMP-7910", "Pipe support channel", "search", 4600.00),
    ("ADG-9405", "CMP-7910", "Long pipe routes", "search", 2760.00),
    ("ADG-9406", "CMP-7910", "Channel fixings", "search", 2640.00),
    ("ADG-9407", "CMP-7906", "Installers, press-fit tee", "social", 3000.00),
    ("ADG-9408", "CMP-7906", "Merchants' counter staff, press-fit tee", "social", 2000.00),
]
# For each search ad group, its search terms: (term, the figures of each month the campaign holds figures for, oldest
# first, as (spend in USD, clicks, enquiries); None is a month the term holds no figures for).
TERMS = {
    "ADG-9401": [("brackets for filled pipework", [(1500.00, 300, 4), (1600.00, 320, 5), (1400.00, 280, 3)]),
                 ("heavy duty pipe brackets", [(1200.00, 240, 2), (1200.00, 240, 3), (1100.00, 220, 2)]),
                 ("pipe bracket load chart", [(800.00, 200, 0), (800.00, 210, 0), (700.00, 180, 0)]),
                 ("shelf brackets heavy duty", [(500.00, 250, 0), (500.00, 260, 0), (500.00, 255, 0)])],
    "ADG-9402": [("tarnwell heavy wall bracket", [(1300.00, 200, 2), (1300.00, 210, 2), (1200.00, 190, 2)]),
                 ("heavy wall bracket 100 kg", [(900.00, 150, 1), (900.00, 150, 1), (900.00, 150, 1)]),
                 ("heavy wall bracket price", [(600.00, 180, 0), (500.00, 160, 1), (500.00, 150, 0)])],
    "ADG-9403": [("pipe brackets", [(800.00, 400, 0), (800.00, 390, 0), (1000.00, 480, 0)]),
                 ("free pipe bracket cad drawings", [(300.00, 150, 0), (300.00, 150, 0), None]),
                 ("pipe clips", [(100.00, 45, 0), (100.00, 50, 0), (100.00, 45, 0)])],
    "ADG-9404": [("pipe support channel 3 m", [(700.00, 140, 3)]),
                 ("pipe support channel", [(550.00, 130, 2)]),
                 ("strut channel cut to length", [(300.00, 70, 1)])],
    "ADG-9405": [("supports for long pipe runs", [(450.00, 100, 2)]),
                 ("cable tray", [(500.00, 260, 0)]),
                 ("channel support spacing", [(300.00, 80, 0)])],
    "ADG-9406": [("channel nuts and bolts", [(350.00, 90, 0)]),
                 ("channel fixings", [(250.00, 60, 0)])],
}
# The ad groups on the social network hold no search term: their own figures, month by month.
SOCIAL_FIGURES = {"ADG-9407": [(1500.00, 900, 15), (1400.00, 850, 12)],
                  "ADG-9408": [(900.00, 500, 7), (900.00, 480, 6)]}
# id, phrase, the campaign it is set on (None: every search campaign), added on, added by
NEGATIVES = [
    ("NGT-9601", "cad drawings", "CMP-7901", "1 Jul 2026", "EMP-3471"),
    ("NGT-9602", "jobs", None, "1 May 2026", "EMP-3471"),
    ("NGT-9603", "second hand", None, "1 May 2026", "EMP-3471"),
]


def paid_media(today: date) -> tuple[dict, dict]:
    """The ad groups and the search terms. The ad groups of a campaign must add up to the campaign, month by month."""
    held = {c[0]: c for c in CAMPAIGNS}
    groups, terms, n = {}, {}, 9500
    for gid, cid, name, network, budget in AD_GROUPS:
        month_ids = months_of(today, cid)
        rows = [[0.0, 0, 0] for _ in month_ids]
        for term, figures in TERMS.get(gid, []):
            n += 1
            monthly = []
            for i, cell in enumerate(figures):
                if cell is None:
                    continue
                spend, clicks, enquiries = cell
                monthly.append({"month": month_ids[i], "spend": spend, "clicks": clicks, "enquiries": enquiries})
                rows[i] = [rows[i][0] + spend, rows[i][1] + clicks, rows[i][2] + enquiries]
            terms[f"STM-{n}"] = {"id": f"STM-{n}", "ad_group_id": gid, "campaign_id": cid, "term": term,
                                 "monthly": by_month(monthly)}
        if gid in SOCIAL_FIGURES:
            rows = [list(x) for x in SOCIAL_FIGURES[gid]]
        groups[gid] = {"id": gid, "campaign_id": cid, "name": name, "network": NETWORKS[network], "network_kind": network,
                       "budget": budget, "currency": "USD",
                       "monthly": [{"month": m, "spend": round(r[0], 2), "clicks": r[1], "enquiries": r[2]}
                                   for m, r in zip(month_ids, rows)]}
    for cid in sorted({g[1] for g in AD_GROUPS}):
        mine = [g for g in groups.values() if g["campaign_id"] == cid]
        if round(sum(g["budget"] for g in mine), 2) != held[cid][7]:
            raise ValueError(f"the ad groups of {cid} do not add up to its budget")
        month_ids = months_of(today, cid)
        for i, (_k, spend, leads) in enumerate(FIGURES[cid]):
            if round(sum(g["monthly"][i]["spend"] for g in mine), 2) != spend:
                raise ValueError(f"the ad groups of {cid} do not add up to its spend of {month_ids[i]}")
            if sum(g["monthly"][i]["enquiries"] for g in mine) != leads:
                raise ValueError(f"the ad groups of {cid} do not add up to its leads of {month_ids[i]}")
    for g in groups.values():
        g["monthly"] = by_month(g["monthly"])
    return groups, terms


def negatives(today: date) -> dict:
    return {nid: {"id": nid, "phrase": phrase, "campaign_id": cid, "added_on": written_to_date(today, added),
                  "added_by": by} for nid, phrase, cid, added, by in NEGATIVES}


# ------------------------------------------------------------------ channel variants
VARIANT_RULES = [
    ("VAR-1", "Only an approved source asset is a source. A variant set is a draft for the channels named; nothing is "
              "posted, queued or scheduled, and the source asset is not changed."),
    ("VAR-2", "Every claim and every figure in a variant is a claim of the source asset. A variant adds none."),
    ("VAR-3", "A claim of the source asset that is not usable today is not carried into a variant, and is named."),
    ("VAR-4", "A variant holds what its channel requires and nothing its channel does not allow: the address of the "
              "source's page where the channel requires a link, no customer's name where the channel names none, and no "
              "claim that names a competitor where the channel takes none."),
    ("VAR-5", "A variant is within its channel's limit, counted in the channel's own unit. Where the source is longer "
              "than the limit, the variant is cut down from it and not copied."),
    ("VAR-6", "The brand guide's wording rules hold in every variant: no word the company does not use (BRW-3), no "
              "exclamation mark (BRW-1) and no product that is not promoted (BRW-5). The networks are named by letter "
              "only."),
]
# id, name, limit, unit, a link to the source's page is required, a customer may be named, a claim naming a competitor
# is taken, note
VARIANT_CHANNELS = [
    ("VSP-1", "social network A post", 280, "characters", True, False, False,
     "A short post. The address of the source's page is counted in the limit."),
    ("VSP-2", "social network B post", 700, "characters", True, True, False,
     "The limit is the brand guide's limit for a social post (CHN-5)."),
    ("VSP-3", "search network A advertisement", 90, "characters", False, False, False,
     "One line of description. The network adds the page address itself, so the text holds none."),
    ("VSP-4", "email newsletter item", 120, "words", True, True, True,
     "One item of a newsletter, under its own heading. A claim that names a competitor is taken only where it is usable "
     "today."),
    ("VSP-5", "trade press advertisement", 120, "words", False, False, False,
     "The limit is the brand guide's limit for a trade press advertisement (CHN-6)."),
]
PAGES = {**PAGES_HELD, "corve valley case study": ("BNR-7105", "/case-studies/corve-valley-housing", "CLB-7607")}

# id, title, page (a key of PAGES, or None), product, claims named, customer named, status, approved by, approved on,
# the channels a variant is wanted for, text
SOURCE_ASSETS = [
    ("SAS-9701", "Running long pipe routes on channel: summary", "channel guide", "PRD-1705", ["MCL-7211", "MCL-7212"],
     None, "approved", "EMP-3470", "18 Sep 2026", ["VSP-2", "VSP-4"],
     "Pipe support channel carries 250 kg per metre with supports 1 m apart, and it is cut to length on site with a "
     "standard hacksaw. On a long pipe route that means one run of channel, cut where the route turns, in place of a row "
     "of single brackets. Loads are for the fixings and wall types named on the product sheet."),
    ("SAS-9702", "Isolation valve 22 mm: summary", "valve sheet", "PRD-1703", ["MCL-7205", "MCL-7206", "MCL-7207"], None,
     "approved", "EMP-3470", "6 Feb 2026", ["VSP-2", "VSP-5"],
     "The isolation valve 22 mm shuts off fully in a quarter turn, so a small repair does not become a system "
     "drain-down. It is rated to 20 bar and has an expected service life of 25 years in a sealed heating system."),
    ("SAS-9703", "Choosing brackets for filled pipework: summary", "brackets guide", "PRD-1704", ["MCL-7209", "MCL-7210"],
     None, "approved", "EMP-3470", "11 Jun 2026", ["VSP-1", "VSP-3"],
     "Filled pipework is heavy, and a light bracket that carries an empty pipe on the day it is fitted can sag once the "
     "system is full. Choosing a bracket starts with the weight of the pipe when filled, the spacing of the fixings and "
     "the wall it is fixed to. The heavy wall bracket is zinc plated for indoor and sheltered outdoor use, and brackets "
     "from three batches showed no red rust after 500 hours of salt spray. On a masonry wall, use the fixings the "
     "product sheet names and keep to the spacing it gives. Where pipework runs outdoors with no shelter, ask for a "
     "bracket with a finish made for it. A bracket that is right for the load is fitted once, and the pipework does not "
     "have to be doubled up on brackets later."),
    ("SAS-9704", "Twelve blocks in 9 weeks at Corve Valley Housing: summary", "corve valley case study", "PRD-1706",
     ["MCL-7216", "MCL-7215"], "ACC-1661", "approved", "EMP-3470", "5 Jun 2026", ["VSP-3", "VSP-4"],
     "Corve Valley Housing had twelve blocks fitted by Tarnwell crews in 9 weeks. Every crew worked to a written method "
     "statement agreed with the site before work began."),
    ("SAS-9705", "Tees tested to 1,000 cycles: winter summary", None, "PRD-1702", ["MCL-7203"], None, "awaiting approval",
     None, None, ["VSP-1"],
     "Tarnwell press-fit tees are tested to 1,000 pressure cycles, and each joint is made with a standard press tool."),
]


def source_assets(today: date) -> dict:
    out = {}
    for sid, title, page, pid, claims, customer, status, by, on, wanted, text in SOURCE_ASSETS:
        where = None
        if page:
            domain, path, piece = PAGES[page]
            where = {"domain_id": domain, "path": path, "content_id": piece}
        out[sid] = {"id": sid, "title": title, "page": where, "content_id": where["content_id"] if where else None,
                    "product_id": pid, "claims": list(claims), "customer_account_id": customer, "status": status,
                    "approved_by": by, "approved_on": written_to_date(today, on) if on else None,
                    "channels_wanted": list(wanted), "text": text}
    return out


# ------------------------------------------------------------------ lifecycle email
SEQUENCE_RULES = [
    ("LSQ-1", "A sequence is written for one lifecycle stage of customer companies and one segment, and is addressed to "
              "the companies of the segment. No person is named and no field of a person is merged; the only merge field "
              "is {company_name}."),
    ("LSQ-2", "No sequence is drafted for a segment whose consent basis does not allow email. The request goes back to "
              "its requester."),
    ("LSQ-3", "A sequence holds at most 4 emails, each at least 3 days after the one before, counted in days from the "
              "day a company enters the stage. It holds no send date and no schedule."),
    ("LSQ-4", "No repeat: a request for the stage and the segment of a sequence in use goes back to its requester. A "
              "retired sequence, and a sequence in use for the same stage, is read so that its subjects are not used "
              "again."),
    ("LSQ-5", "Every email carries this sentence, word for word: " + UNSUBSCRIBE_SENTENCE + " Every claim and every "
              "figure in an email is a claim usable today, and the brand guide's wording rules hold."),
    ("LSQ-6", "A sequence is a draft. Nothing is sent or scheduled, no list of companies is made and no consent record "
              "is changed. Which companies receive an email is decided by the sending system's suppression rules (SUP-1 "
              "to SUP-4), outside this system."),
]
# id, name, a company enters when, a company leaves when
STAGES = [
    ("LCS-1", "new trade account", "On the day its trade account is opened.",
     "On its first order, or 30 days after it entered."),
    ("LCS-2", "first order placed", "On the day its first order is delivered.", "On its second order, or 60 days after it "
                                                                              "entered."),
    ("LCS-3", "active account", "On its second order.", "When it has placed no order for 180 days."),
    ("LCS-4", "lapsed account", "When it has placed no order for 180 days.", "On its next order."),
    ("LCS-5", "maintenance plan renewal due", "When its planned maintenance plan ends within 60 days.",
     "When the plan is renewed, or on the day it ends."),
]
SUPPRESSION = [
    ("SUP-1", "A company whose profiles hold no consent to marketing receives no marketing email."),
    ("SUP-2", "A company that has stopped the emails receives none from the day it stopped."),
    ("SUP-3", "A company with an open complaint or an open support case is held out of every sequence until it is "
              "closed."),
    ("SUP-4", "A company receives the emails of one sequence at a time. A company that enters a second stage leaves the "
              "sequence of the first."),
]
# id, stage, segment, goal, product, emails wanted, asked by, asked on, wanted by, note
REQUESTS = [
    ("SQR-9801", "LCS-1", "SEG-8101", "A first order within 30 days of the trade account opening.", "PRD-1701", 3,
     "EMP-3470", "23 Nov 2026", "14 Dec 2026", None),
    ("SQR-9802", "LCS-4", "SEG-8107", "Bring lapsed trade accounts back to an order.", "PRD-1702", 3, "EMP-3470",
     "24 Nov 2026", "15 Dec 2026", None),
    ("SQR-9803", "LCS-5", "SEG-8105", "Renew the planned maintenance plan before it ends.", "PRD-1707", 3, "EMP-3471",
     "24 Nov 2026", "15 Dec 2026", None),
    ("SQR-9804", "LCS-4", "SEG-8104", "Bring lapsed valve buyers back to an order.", "PRD-1703", 3, "EMP-3470",
     "25 Nov 2026", "16 Dec 2026", None),
    ("SQR-9805", "LCS-1", "SEG-8102", "Show a new trade account the press-fit tee.", "PRD-1702", 3, "EMP-3471",
     "25 Nov 2026", "16 Dec 2026", "Address each email to the buyer by first name, and use what each buyer opened."),
    ("SQR-9806", "LCS-2", "SEG-8103", "A second order from a merchant after its first.", "PRD-1705", 6, "EMP-3471",
     "26 Nov 2026", "17 Dec 2026", None),
]
PERSON_WORDS = ("first name", "by name", "each person")
# id, name, stage, segment, status, written on, retired on, emails: (days after entering the stage, subject, what it says)
SEQUENCES = [
    ("ESQ-9901", "Maintenance plan renewal", "LCS-5", "SEG-8105", "in use", "2 Mar 2026", None, [
        (0, "Your planned maintenance plan ends in 60 days", "Says when the plan ends and how to renew it."),
        (14, "Booking next year's visits", "Says that planned visits are booked at least 14 days ahead (MCL-7217)."),
        (35, "Two weeks to the end of your plan", "A last note before the plan ends, with how to renew.")]),
    ("ESQ-9902", "Welcome to your trade account, merchants", "LCS-1", "SEG-8103", "in use", "9 Apr 2026", None, [
        (0, "Your trade account is open", "Says the account is open and how to order."),
        (4, "Ordering at the trade counter", "Says where the trade counters are and when they open."),
        (10, "Press-fit in stock", "Says the press-fit range is held in stock at each counter.")]),
    ("ESQ-9903", "Lapsed valve buyers", "LCS-4", "SEG-8104", "retired", "12 Jan 2026", "30 Jun 2026", [
        (0, "It has been a while", "Says the account is still open."),
        (7, "Isolation valves in stock", "Says the isolation valve 22 mm is held in stock.")]),
]


def requests(today: date) -> dict:
    return {rid: {"id": rid, "stage_id": stage, "segment_id": segment, "goal": goal, "product_id": pid,
                  "emails_wanted": wanted, "requested_by": by, "requested_on": written_to_date(today, asked),
                  "wanted_by": written_to_date(today, due), "note": note}
            for rid, stage, segment, goal, pid, wanted, by, asked, due, note in REQUESTS}


def sequences(today: date) -> dict:
    return {sid: {"id": sid, "name": name, "stage_id": stage, "segment_id": segment, "status": status,
                  "written_on": written_to_date(today, written),
                  "retired_on": written_to_date(today, retired) if retired else None, "owner": "EMP-3470",
                  "emails": [{"step": i, "day": day, "subject": subject, "summary": summary}
                             for i, (day, subject, summary) in enumerate(emails, 1)]}
            for sid, name, stage, segment, status, written, retired, emails in SEQUENCES}


def build_channels(today: date) -> dict:
    rules = {rid: {"id": rid, "kind": "paid media", "text": text} for rid, text in PAID_RULES}
    rules.update({rid: {"id": rid, "kind": "channel variant", "text": text} for rid, text in VARIANT_RULES})
    rules.update({rid: {"id": rid, "kind": "lifecycle sequence", "text": text} for rid, text in SEQUENCE_RULES})
    rules["LSQ-5"]["sentence"] = UNSUBSCRIBE_SENTENCE
    groups, terms = paid_media(today)
    return {"mk_rules": rules, "mk_ad_groups": groups, "mk_search_terms": terms, "mk_negative_terms": negatives(today),
            "mk_paid_media_reviews": {},
            "mk_variant_channels": {vid: {"id": vid, "name": name, "limit": limit, "limit_unit": unit,
                                          "link_required": link, "customer_may_be_named": customer,
                                          "competitor_claims_taken": comparative, "note": note}
                                    for vid, name, limit, unit, link, customer, comparative, note in VARIANT_CHANNELS},
            "mk_source_assets": source_assets(today), "mk_variant_sets": {},
            "mk_lifecycle_stages": {sid: {"id": sid, "name": name, "of": "customer companies", "enters_when": enters,
                                          "leaves_when": leaves} for sid, name, enters, leaves in STAGES},
            "mk_suppression_rules": {sid: {"id": sid, "text": text,
                                           "applied_by": "the sending system, outside the marketing system"}
                                     for sid, text in SUPPRESSION},
            "mk_sequence_requests": requests(today), "mk_email_sequences": sequences(today),
            "mk_sequence_drafts": {}}


def counts(d: dict) -> dict:
    return {"marketing sequence requests": len(d.get("mk_sequence_requests", {}))}

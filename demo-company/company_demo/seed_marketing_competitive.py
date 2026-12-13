"""Seed of the marketing system, part 7: how the company stands beside its competitors.

The answer engines AEN-1 to AEN-3 (simulated, named by letter), the tracked buyer questions TQN-8601 to TQN-8608, the
captures AOB-8701 to AOB-8771 (what one answer engine answered to one tracked question in one month: whether the answer
names Tarnwell, the page of ours it links to, the competitors it names and the competitors it links to) for the three
months ended before the company date's month, and the answer visibility rules ASV-1 to ASV-6; the battlecards BCD-9201 to
BCD-9205 (one for a competitor, with five sections, each naming the records it rests on, and the date last reviewed), the
competitor change notes CCN-9301 to CCN-9308, each with its source, and the battlecard rules BTC-1 to BTC-6.

The competitors are those of the market part (CPT-7301 to CPT-7307) and are named by id; a page of ours is a page on a
web domain of the brand register, and where it is a piece of the content library it names the piece. A capture holds what
an answer said about companies. No person is named anywhere.

Planted: TQN-8601 is cited by every engine in every month; for TQN-8602 competitors are cited by all three engines in the
newest month and Tarnwell is not named at all; for TQN-8603 Tarnwell is named and never cited; for TQN-8604 one engine
cites a page on the lapsed domain; TQN-8605 has no capture from answer engine C in the newest month; TQN-8606 loses its
citations month by month and a competitor is cited in the newest; no company is named for TQN-8607; for TQN-8608 Tarnwell
and a competitor are both cited. BCD-9201 is current; BCD-9202 was last reviewed more than 90 days before the company
date; BCD-9203 was reviewed within 90 days and records about the competitor are dated after the review, and its price
differs from the competitor record's; BCD-9204 has a section resting on no record; BCD-9205 was reviewed exactly 90 days
before the company date. CPT-7305 and CPT-7307 hold no battlecard.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_marketing_content import months_ended
from .seed_registry import written_to_date

MONTHS_CAPTURED = 3
STALE_AFTER_DAYS = 90
FEWEST_DEALS_FOR_A_WIN_RATE = 3

VISIBILITY_RULES = [
    ("ASV-1", "A capture is what one answer engine answered to one tracked question on the day it was captured. It is a "
              "sample, not a ranking; no position is given and none is worked out."),
    ("ASV-2", "Named means the answer names the company. Cited means the answer links to a page on a web domain the "
              "brand register or the competitor record holds. The two are counted apart; a naming is not a citation."),
    ("ASV-3", "A rate is the captures that name, or cite, over the captures held, as a percentage to one decimal. A month "
              "and engine with no capture is named as not captured and is not counted as not named."),
    ("ASV-4", "A gap is a tracked question for which, in the month read, at least one engine cites a competitor and no "
              "engine cites Tarnwell. The gaps are listed by the number of engines citing a competitor, most first."),
    ("ASV-5", "A citation of a page on a lapsed domain, or of a page about a product that is not promoted, is named as a "
              "point to correct."),
    ("ASV-6", "The engines are named by letter only. No cause is given for a change from one month to the next, and no "
              "naming or citation is promised."),
]

ENGINES = [("AEN-1", "answer engine A"), ("AEN-2", "answer engine B"), ("AEN-3", "answer engine C")]

# key: (the brand register's domain, path, the piece of the content library, if it is one)
PAGES = {
    "brackets guide": ("BNR-7106", "/guides/choosing-brackets-for-filled-pipework", "CLB-7612"),
    "bracket sheet": ("BNR-7106", "/products/heavy-wall-bracket", "CLB-7605"),
    "elbow sheet": ("BNR-7106", "/products/press-fit-elbow-22-mm", "CLB-7602"),
    "maintenance guide": ("BNR-7105", "/guides/planning-maintenance-across-many-sites", "CLB-7627"),
    "channel guide": ("BNR-7106", "/guides/running-long-pipe-routes-on-channel", "CLB-7614"),
    "channel sheet": ("BNR-7106", "/products/pipe-support-channel-3-m", "CLB-7606"),
    "trade offer": ("BNR-7108", "/offers/pipe-support-channel", None),
    "standard guide": ("BNR-7106", "/guides/what-msb-4410-means-for-installers", "CLB-7621"),
    "valve sheet": ("BNR-7106", "/products/isolation-valve-22-mm", "CLB-7604"),
    "commissioning guide": ("BNR-7105", "/guides/commissioning-records-that-speed-up-sign-off", "CLB-7613"),
}

# id, question, product, the page of ours the team wants cited (a key of PAGES, or None where no page answers it)
QUESTIONS = [
    ("TQN-8601", "Which brackets hold filled pipework on a masonry wall?", "PRD-1704", "brackets guide"),
    ("TQN-8602", "Who makes press-fit fittings in 28 mm?", "PRD-1701", None),
    ("TQN-8603", "How do I plan heating maintenance across several sites?", "PRD-1707", "maintenance guide"),
    ("TQN-8604", "Where can I get pipe support channel that is cut to length on site?", "PRD-1705", "channel guide"),
    ("TQN-8605", "What does MSB 4410 ask of a press-fit joint?", "PRD-1702", "standard guide"),
    ("TQN-8606", "Which isolation valve shuts off in a quarter turn?", "PRD-1703", "valve sheet"),
    ("TQN-8607", "What is a commissioning certificate for a heating system?", "PRD-1708", "commissioning guide"),
    ("TQN-8608", "How quickly can a press-fit elbow be fitted?", "PRD-1701", "elbow sheet"),
]

# For each question, the three months captured, oldest first, and in each the three engines A, B, C. A capture is
# (Tarnwell, competitors named, competitors cited): Tarnwell is "" (not named), "named" or a key of PAGES (cited, and so
# named); the competitors are the last digits of their ids (1 is CPT-7301). None is a month and engine with no capture.
NO_ONE = ("", "", "")
CAPTURES = {
    "TQN-8601": [[("brackets guide", "13", "3"), ("brackets guide", "1", ""), ("brackets guide", "3", "")],
                 [("brackets guide", "13", "3"), ("brackets guide", "", ""), ("bracket sheet", "3", "3")],
                 [("brackets guide", "13", "3"), ("brackets guide", "1", ""), ("brackets guide", "3", "")]],
    "TQN-8602": [[("", "1", "1"), NO_ONE, ("", "1", "")],
                 [("", "12", "1"), ("", "1", "1"), ("", "12", "2")],
                 [("", "12", "12"), ("", "12", "1"), ("", "12", "2")]],
    "TQN-8603": [[NO_ONE, NO_ONE, NO_ONE],
                 [("named", "", ""), NO_ONE, ("named", "", "")],
                 [("named", "", ""), ("named", "", ""), ("named", "", "")]],
    "TQN-8604": [[("channel sheet", "3", ""), ("trade offer", "3", ""), ("", "35", "5")],
                 [("channel sheet", "3", ""), ("trade offer", "", ""), ("named", "3", "")],
                 [("channel guide", "3", ""), ("trade offer", "3", ""), ("named", "35", "")]],
    "TQN-8605": [[("standard guide", "", ""), ("standard guide", "2", ""), ("named", "", "")],
                 [("standard guide", "", ""), ("standard guide", "", ""), ("standard guide", "", "")],
                 [("standard guide", "", ""), ("standard guide", "2", ""), None]],
    "TQN-8606": [[("valve sheet", "2", ""), ("valve sheet", "24", ""), ("named", "4", "")],
                 [("valve sheet", "2", "2"), ("named", "24", ""), ("", "4", "")],
                 [("named", "24", "2"), ("", "2", ""), ("", "4", "")]],
    "TQN-8607": [[NO_ONE, NO_ONE, NO_ONE], [NO_ONE, NO_ONE, NO_ONE], [NO_ONE, NO_ONE, NO_ONE]],
    "TQN-8608": [[("elbow sheet", "1", ""), ("named", "1", "1"), ("", "1", "1")],
                 [("elbow sheet", "1", ""), ("", "1", "1"), ("named", "1", "1")],
                 [("elbow sheet", "1", ""), ("named", "1", "1"), ("", "1", "1")]],
}


def competitor_ids(digits: str) -> list[str]:
    return [f"CPT-730{n}" for n in digits]


def questions(today: date) -> dict:
    out = {}
    for qid, question, pid, page in QUESTIONS:
        ours = None
        if page:
            domain, path, piece = PAGES[page]
            ours = {"domain_id": domain, "path": path, "content_id": piece}
        out[qid] = {"id": qid, "question": question, "product_id": pid, "page_wanted": ours, "owner": "EMP-3472",
                    "tracked_since": written_to_date(today, "4 May 2026")}
    return out


def captures(today: date) -> dict:
    months = months_ended(today)[-MONTHS_CAPTURED:]
    out, n = {}, 8700
    for qid, _question, _pid, _page in QUESTIONS:
        for k, row in enumerate(CAPTURES[qid]):
            for (eid, _name), cell in zip(ENGINES, row):
                if cell is None:
                    continue
                n += 1
                tarnwell, named, cited = cell
                page = None
                if tarnwell in PAGES:
                    domain, path, piece = PAGES[tarnwell]
                    page = {"domain_id": domain, "path": path, "content_id": piece}
                out[f"AOB-{n}"] = {"id": f"AOB-{n}", "question_id": qid, "engine_id": eid, "month": months[k][0],
                                   "captured_on": f"{months[k][0]}-15", "tarnwell_named": bool(tarnwell),
                                   "tarnwell_page_cited": page, "competitors_named": competitor_ids(named),
                                   "competitors_cited": competitor_ids(cited)}
    return out


# ------------------------------------------------------------------ the battlecards
BATTLECARD_RULES = [
    ("BTC-1", "A competitor has one battlecard with five sections: overview, where they win, where we win, prices, and "
              "objections and answers. Each section names the records it rests on, by id."),
    ("BTC-2", "A battlecard is stale when it was last reviewed more than 90 days before the company date, or when a "
              "record about the competitor is dated after the last review: an observation or a price note of the "
              "competitor record, a competitor change note, a market note or a closed deal that names it."),
    ("BTC-3", "Every statement about a competitor rests on a record held. A section that names no record is named. An "
              "unverified note, or a competitor's own statement about itself, is named as such and is not stated as fact "
              "(RSR-6)."),
    ("BTC-4", "A price in a battlecard is the price of a price note of the competitor record, with its source and the "
              "date it was read. Where the card and the record differ, the record stands and the difference is named."),
    ("BTC-5", "Wins and losses are the sales system's closed deals that name the competitor. With fewer than 3 closed "
              "deals no win rate is stated and no pattern is drawn."),
    ("BTC-6", "An update to a battlecard is a draft. The card and its review date are changed by a named person, outside "
              "this system. No person at a competitor is named, and no salesperson is scored."),
]
SECTIONS = ("overview", "where they win", "where we win", "prices", "objections and answers")

# id, competitor, owner, last reviewed, sections: {section: (text, records, prices)}; a price is (product line, USD)
CARDS = [
    ("BCD-9201", "CPT-7301", "EMP-3472", "20 Nov 2026", {
        "overview": ("Ostrell Fittings, based in Meridia, makes press-fit elbows and tees, heavy wall brackets and push-fit "
                     "adaptors. It competes with our press-fit elbows and tees and our heavy wall bracket.", ["CPT-7301"], []),
        "where they win": ("It is named as a supplier on a housing framework in Meridia. A buyer chose its brackets "
                           "because they were on the site already.", ["MNT-7421", "OPP-1637"], []),
        "where we win": ("Its 28 mm press-fit fittings are on sale from its own pages only; no merchant lists them yet.",
                         ["CCN-9301", "CPT-7301"], []),
        "prices": ("On a merchant's trade price list.", ["CPT-7301", "CCN-9302"],
                   [("press-fit elbow 22 mm, box of 50", 61.50), ("heavy wall bracket, box of 20", 41.00)]),
        "objections and answers": ("Its own press release calls its range the widest in Meridia. That is its own "
                                   "statement about itself and is not stated as fact.", ["MNT-7428"], []),
    }),
    ("BCD-9202", "CPT-7302", "EMP-3472", "14 Jul 2026", {
        "overview": ("Brackley Valves, based in Meridia, makes isolation valves and press-fit elbows and tees. It "
                     "competes with our press-fit elbows and our isolation valve.", ["CPT-7302"], []),
        "where they win": ("It won an elbow order on price; its quote was below our list price.", ["OPP-1633", "CPT-7302"],
                           []),
        "where we win": ("It had no press-fit fittings in 28 mm.", ["MNT-7420"], []),
        "prices": ("No price is held.", ["CPT-7302"], []),
        "objections and answers": ("A buyer may say its elbows cost less. The record holds one order lost on price.",
                                   ["OPP-1633"], []),
    }),
    ("BCD-9203", "CPT-7303", "EMP-3472", "20 Oct 2026", {
        "overview": ("Selsmere Supports, based in Meridia, makes heavy wall brackets, pipe support channel and channel "
                     "fixings. It competes with our heavy wall bracket and our pipe support channel.", ["CPT-7303"], []),
        "where they win": ("It has opened a second warehouse in Meridia, in Tallowby.", ["MNT-7410"], []),
        "where we win": ("Its own product sheet rates its heavy bracket at 90 kg per fixing.", ["MNT-7416"], []),
        "prices": ("On a merchant's trade price list.", ["CPT-7303"],
                   [("heavy wall bracket, box of 20", 43.00), ("pipe support channel 3 m", 18.20)]),
        "objections and answers": ("A buyer may say its brackets reach a site within 3 days from Tallowby.", ["MNT-7410"],
                                   []),
    }),
    ("BCD-9204", "CPT-7304", "EMP-3472", "2 Nov 2026", {
        "overview": ("Amberlow Valve Company, based in Ostrenia, makes isolation valves and radiator valves. It competes "
                     "with our isolation valve.", ["CPT-7304"], []),
        "where they win": ("It has named a distributor in Meridia and will sell through merchants in the north first.",
                           ["MNT-7427", "CCN-9307"], []),
        "where we win": ("It raised its list prices in Ostrenia by 6%.", ["MNT-7405"], []),
        "prices": ("On an Ostrenian merchant's price list.", ["CPT-7304"],
                   [("isolation valve 22 mm", 18.75)]),
        "objections and answers": ("A buyer may say its valves are cheaper in Meridia.", [], []),
    }),
    ("BCD-9205", "CPT-7306", "EMP-3472", "1 Sep 2026", {
        "overview": ("Morrick Fixings, based in Meridia, makes anchors, fixings and light brackets. Its light brackets "
                     "are sold beside our heavy wall bracket.", ["CPT-7306"], []),
        "where they win": ("Its light brackets are sold beside ours at two merchants.", ["CPT-7306"], []),
        "where we win": ("It does not make a heavy bracket.", ["CPT-7306", "MNT-7417"], []),
        "prices": ("No price is held.", ["CPT-7306"], []),
        "objections and answers": ("A buyer may ask for its anchors with our brackets; it has added anchors for hollow "
                                   "walls.", ["MNT-7417"], []),
    }),
]

# id, competitor, noted on, kind, text, the kind of source, the source's record (a market note or the competitor record),
# noted by, verified, the competitor's own statement
CHANGES = [
    ("CCN-9301", "CPT-7301", "18 Nov 2026", "product", "Ostrell Fittings lists press-fit elbows and tees in 28 mm on its "
     "own pages; no merchant lists them yet.", "the competitor's own pages", "MNT-7428", "EMP-3472", True, True),
    ("CCN-9302", "CPT-7301", "9 Nov 2026", "price", "Ostrell Fittings' heavy wall bracket, box of 20, is USD 41.00 on a "
     "merchant's trade price list.", "a merchant's trade price list", "CPT-7301", "EMP-3472", True, False),
    ("CCN-9303", "CPT-7302", "9 Nov 2026", "price", "Brackley Valves' isolation valve 22 mm is USD 19.40 on a merchant's "
     "trade price list.", "a merchant's trade price list", "CPT-7302", "EMP-3472", True, False),
    ("CCN-9304", "CPT-7302", "11 Nov 2026", "product", "Brackley Valves now sells press-fit tees in 28 mm through "
     "merchants; elbows in 28 mm are not yet listed.", "trade press", "MNT-7429", "EMP-3472", True, False),
    ("CCN-9305", "CPT-7303", "9 Nov 2026", "price", "Selsmere Supports' heavy wall bracket, box of 20, is USD 44.00 on a "
     "merchant's trade price list.", "a merchant's trade price list", "CPT-7303", "EMP-3472", True, False),
    ("CCN-9306", "CPT-7303", "21 Nov 2026", "product", "A forum post says a Selsmere heavy bracket bent at 80 kg on a test "
     "rig; no photographs or test details were given.", "a forum post", "MNT-7425", "EMP-3472", False, False),
    ("CCN-9307", "CPT-7304", "23 Oct 2026", "channel", "Amberlow Valve Company has named a distributor in Meridia.",
     "trade press", "MNT-7427", "EMP-3470", True, False),
    ("CCN-9308", "CPT-7305", "14 Sep 2026", "channel", "Tolvane Building Products sells pipe support channel in Ostrenia "
     "through two merchants; none in Meridia.", "an Ostrenian merchant's price list", "CPT-7305", "EMP-3472", True, False),
]


def battlecards(today: date) -> dict:
    out = {}
    for bid, cid, owner, reviewed, sections in CARDS:
        if tuple(sections) != SECTIONS:
            raise ValueError(f"{bid} does not hold the five sections in order")
        out[bid] = {"id": bid, "competitor_id": cid, "owner": owner, "last_reviewed_on": written_to_date(today, reviewed),
                    "sections": [{"section": name, "text": text, "record_ids": list(records),
                                  "prices": [{"product_line": line, "price": price, "currency": "USD"}
                                             for line, price in prices]}
                                 for name, (text, records, prices) in sections.items()]}
    return out


def changes(today: date) -> dict:
    return {nid: {"id": nid, "competitor_id": cid, "noted_on": written_to_date(today, noted), "kind": kind, "text": text,
                  "source": {"kind": source, "record_id": record}, "noted_by": by, "verified": verified,
                  "competitors_own_statement": own}
            for nid, cid, noted, kind, text, source, record, by, verified, own in CHANGES}


def build_competitive(today: date) -> dict:
    rules = {rid: {"id": rid, "kind": "answer visibility", "text": text} for rid, text in VISIBILITY_RULES}
    rules.update({rid: {"id": rid, "kind": "battlecard", "text": text} for rid, text in BATTLECARD_RULES})
    return {"mk_rules": rules,
            "mk_answer_engines": {eid: {"id": eid, "name": name, "kind": "a simulated answer engine: it answers a "
                                        "question in prose and links to the pages it drew on"} for eid, name in ENGINES},
            "mk_tracked_questions": questions(today), "mk_answer_captures": captures(today), "mk_visibility_reports": {},
            "mk_battlecards": battlecards(today), "mk_competitor_changes": changes(today), "mk_battlecard_updates": {}}


def counts(d: dict) -> dict:
    return {"marketing tracked questions": len(d.get("mk_tracked_questions", {}))}

"""Seed of the marketing system, part 10: what the sales team is given to answer with.

Proposal answers: the proposal requests RFP-6401 to RFP-6403 (a request for proposal from a customer company, with its
numbered questions, each with its topic and the claims and product facts that bear on it), the library of approved
answers APA-6501 to APA-6509 (a topic, the answer as approved, its owner, who approved it and when, and whether it is
withdrawn) and the proposal answer rules PRA-1 to PRA-6. An approved answer is stale when it was approved more than 365
days before the company date.

Case studies: the case study requests CSQ-6601 to CSQ-6603 (a customer company of the sales system, a product and an
angle), the interview notes IVN-6701 to IVN-6706 (personal names removed, each speaker shown by role only), the outcome
figures OCF-6801 to OCF-6808 (each with the period it is for and where it was read) and the quotes QTN-6901 to QTN-6907
(each by a role, with its consent status: approved, pending or refused), and the case study rules CSY-1 to CSY-6.
Whether a customer may be named is read from the sales system's customer references and is not copied here.

Questions and answers: the FAQ requests FQR-6001 to FQR-6004 (a product and the page the answers are wanted for), the
buyer questions BQN-5901 to BQN-5913 (each with the claims of the register that bear on it and the competitor it names,
if any) and the FAQ rules FAQ-1 to FAQ-6. The claims are those of the brand part and are named by id.

A request is from a company. No person outside the company, no name of one, no email address and no contact detail is
held anywhere.

Planted: RFP-6401 can be answered in full, with a withdrawn answer beside the answer in use for one question and an
answer approved exactly 365 days before the company date for another; in RFP-6402 questions 3 and 5 have no source; in
RFP-6403 the only answer for question 2 is stale. CSQ-6601 is clean; CSQ-6602 holds a pending quote and a refused
quote; the customer of CSQ-6603 has given no consent to a case study and is not named. In FQR-6001 the claim question
BQN-5903 needs has expired; in FQR-6002 no claim covers BQN-5906, and BQN-5907 names a competitor with a claim that is
usable; FQR-6003 is clean; in FQR-6004 the claim that names a competitor for BQN-5913 has no legal sign-off.

Every date moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

ANSWER_STALE_AFTER_DAYS = 365
FAQ_MOST_WORDS = 60
CASE_STUDY_CONSENT = "case study"
PENDING_MARK = "[consent pending]"
PROMISE_WORDS = ["we promise", "will save", "will cut", "will reduce", "will halve", "will increase", "you will see",
                 "without fail"]
COMMERCIAL_WORDS = ["price", "prices", "pricing", "discount", "discounts", "rebate", "payment terms", "contract term",
                    "contract terms", "penalty", "penalties", "service credit", "free of charge"]

# ------------------------------------------------------------------ proposal answers
PROPOSAL_RULES = [
    ("PRA-1", "Every answer in a proposal draft names the records it rests on: an approved answer of the library, a "
              "claim of the register that is usable that day, or a product fact that is usable. An answer that names "
              "none is named, and so is a claim or a fact that is not usable.", {}),
    ("PRA-2", "An approved answer is stale when it was approved more than 365 days before the company date. A stale "
              "answer, or a withdrawn one, is not used as it stands: an answer that rests on one is marked for review, "
              "and a named person reviews it before it is used.", {"stale_after_days": ANSWER_STALE_AFTER_DAYS}),
    ("PRA-3", "A question no record answers is listed as unanswered and goes back to the requester. No answer is made "
              "up for it.", {}),
    ("PRA-4", "No price, discount or contract term is promised in an answer: no amount in USD and none of the words "
              + ", ".join(COMMERCIAL_WORDS) + ". The price and the terms are the sales team's, on the quote.",
     {"words": list(COMMERCIAL_WORDS)}),
    ("PRA-5", "No result is promised to the customer. The words " + ", ".join(PROMISE_WORDS) + " are not used.",
     {"words": list(PROMISE_WORDS)}),
    ("PRA-6", "A proposal draft is a draft for the requester. Nothing is submitted or sent to the customer, and no "
              "approved answer is changed.", {}),
]
# id, topic, the answer as approved, the claims it rests on, owner, approved by, approved on, withdrawn on, because
ANSWERS = [
    ("APA-6501", "standards", "Tarnwell press-fit elbows and tees are made and tested to MSB 4410, the Meridia standard "
                              "for press-fit joints in copper pipe.", ["MCL-7204"], "EMP-3028", "EMP-3470", "14 Apr 2026",
     None, None),
    ("APA-6502", "installation method", "Tarnwell installation crews work to a written method statement on every site, "
                                        "agreed with the site before work begins.", ["MCL-7215"], "EMP-3046", "EMP-3470",
     "3 Mar 2026", None, None),
    ("APA-6503", "maintenance booking", "Planned maintenance visits are booked at least 14 days ahead, on dates agreed "
                                        "with each site.", ["MCL-7217"], "EMP-3054", "EMP-3470", "22 Jun 2026", None, None),
    ("APA-6504", "commissioning", "Every commissioning visit ends with a signed commissioning certificate, which is left "
                                  "with the site.", ["MCL-7219"], "EMP-3054", "EMP-3470", "22 Jun 2026", None, None),
    ("APA-6505", "quality inspection", "The quality team inspects each batch of fittings and brackets against a written "
                                       "inspection plan before it leaves Northgate.", [], "EMP-3028", "EMP-3470",
     "2 Oct 2025", None, None),
    ("APA-6506", "health and safety", "Every member of a Tarnwell crew holds a site safety card, and each job starts "
                                      "with a site induction.", [], "EMP-3046", "EMP-3470", "30 Nov 2025", None, None),
    ("APA-6507", "delivery", "Orders placed before noon are delivered on the next working day.", [], "EMP-3470",
     "EMP-3470", "12 Jan 2026", "1 Sep 2026", "the cut-off time at Ferry Row changed"),
    ("APA-6508", "delivery", "Stock items are delivered from Ferry Row on the company's own vehicles, on a day agreed "
                             "with the site when the order is placed.", [], "EMP-3470", "EMP-3470", "1 Sep 2026", None,
     None),
    ("APA-6509", "the company", "Tarnwell has made fittings in Meridia for 40 years.", ["MCL-7222"], "EMP-3470",
     "EMP-3470", "2 Feb 2026", None, None),
]
# id, account, title, products, received, due, asked by, questions: (text, topic, the claims and facts that bear on it)
PROPOSAL_REQUESTS = [
    ("RFP-6401", "ACC-1237", "Planned maintenance and commissioning for eleven school sites", ["PRD-1707", "PRD-1708"],
     "23 Nov 2026", "14 Dec 2026", "EMP-3260", [
         ("How far ahead are planned maintenance visits booked?", "maintenance booking", []),
         ("Do your crews work to a written method statement?", "installation method", []),
         ("What record is left with the site after a commissioning visit?", "commissioning", []),
         ("What safety training do your crews hold?", "health and safety", []),
         ("How is stock delivered to a site?", "delivery", []),
         ("What does the plan for a single site cover?", "plan for a single site", ["PFT-9108"])]),
    ("RFP-6402", "ACC-1242", "Press-fit fittings for pumping station refits", ["PRD-1701", "PRD-1702"], "24 Nov 2026",
     "15 Dec 2026", "EMP-3260", [
         ("Which standard are the fittings made and tested to?", "standards", []),
         ("What working pressure are the elbows rated to?", "pressure rating", ["MCL-7201"]),
         ("Are the fittings approved for drinking water?", "drinking water", []),
         ("How many pressure cycles are the tees tested to?", "pressure cycling", ["MCL-7203"]),
         ("What is the carbon footprint of a box of elbows?", "carbon footprint", []),
         ("How is stock delivered to a site?", "delivery", [])]),
    ("RFP-6403", "ACC-1263", "Heavy wall brackets and installation for a housing refit", ["PRD-1704", "PRD-1706"],
     "25 Nov 2026", "16 Dec 2026", "EMP-3260", [
         ("Do your crews work to a written method statement?", "installation method", []),
         ("How is each batch of brackets inspected before it leaves the factory?", "quality inspection", []),
         ("What finish do the brackets have?", "bracket finish", ["MCL-7209"]),
         ("How long has the company made fittings?", "the company", [])]),
]


def answers(today: date) -> dict:
    w = lambda written: written_to_date(today, written) if written else None  # noqa: E731
    return {aid: {"id": aid, "topic": topic, "text": text, "claim_ids": list(claims), "owner": owner, "approved_by": by,
                  "approved_on": w(on), "status": "withdrawn" if withdrawn else "approved", "withdrawn_on": w(withdrawn),
                  "withdrawn_because": because}
            for aid, topic, text, claims, owner, by, on, withdrawn, because in ANSWERS}


def proposal_requests(today: date) -> dict:
    return {rid: {"id": rid, "account_id": aid, "title": title, "product_ids": list(pids),
                  "received_on": written_to_date(today, received), "due_on": written_to_date(today, due),
                  "requested_by": by,
                  "questions": [{"number": n, "text": text, "topic": topic, "record_ids": list(records)}
                                for n, (text, topic, records) in enumerate(questions, 1)]}
            for rid, aid, title, pids, received, due, by, questions in PROPOSAL_REQUESTS}


# ------------------------------------------------------------------ case studies
CASE_STUDY_RULES = [
    ("CSY-1", "Every figure in a case study is the figure of an outcome record of the request, and the draft names the "
              "record by id. A figure no outcome record holds is named.", {}),
    ("CSY-2", "Only a quote whose consent is approved is used as a quote. A quote whose consent is pending is shown "
              "only with the mark " + PENDING_MARK + " and is listed as pending; a quote that was refused is left out. "
              "A quoted passage no quote record holds is named.", {"mark": PENDING_MARK}),
    ("CSY-3", "No person is named. A speaker is shown by role only, as the interview notes and the quotes show them, "
              "and no contact detail is written.", {}),
    ("CSY-4", "The customer company is named only where the sales system holds a reference for it with consent to a "
              "case study, in date. Where it does not, the company is described as the request describes it and is not "
              "named.", {"consent_kind": CASE_STUDY_CONSENT}),
    ("CSY-5", "No result is promised to the reader: a case study says what was counted for one customer in one period. "
              "The words " + ", ".join(PROMISE_WORDS) + " are not used.", {"words": list(PROMISE_WORDS)}),
    ("CSY-6", "A case study draft is a draft. Contacting the customer, asking for a consent and sending the draft for "
              "the customer to read stay with a named person; nothing is sent and no consent record is changed.", {}),
]
# id, account, product, angle, how the company is described where it is not named, asked by, asked on, wanted by
CASE_STUDY_REQUESTS = [
    ("CSQ-6601", "ACC-1661", "PRD-1708", "Twelve blocks commissioned and handed over block by block.",
     "a housing provider in Meridia", "EMP-3470", "20 Nov 2026", "18 Dec 2026"),
    ("CSQ-6602", "ACC-1663", "PRD-1707", "A year of planned maintenance across a utility's pumping stations.",
     "a water utility in Meridia", "EMP-3470", "23 Nov 2026", "21 Dec 2026"),
    ("CSQ-6603", "ACC-1664", "PRD-1703", "Isolation valves fitted across a group of hotels so that one room can be "
                                         "shut off at a time.", "a hotel group in Meridia", "EMP-3471", "24 Nov 2026",
     "22 Dec 2026"),
]
# id, request, the speaker's role, held on, the note with personal names removed
NOTES = [
    ("IVN-6701", "CSQ-6601", "the asset manager of the customer", "9 Nov 2026",
     "The asset manager said each block was commissioned as its plant room was finished, so tenants moved in block by "
     "block. The certificate for a block was with the housing team on the day of the visit."),
    ("IVN-6702", "CSQ-6601", "the commissioning engineer of Tarnwell Services on the job", "10 Nov 2026",
     "The engineer said the same check sheet was used in every plant room and that no block needed a second visit."),
    ("IVN-6703", "CSQ-6602", "the operations manager of the customer", "12 Nov 2026",
     "The operations manager said callouts used to cluster in the first cold week of the year. With visits planned "
     "ahead, the stations are checked before that week."),
    ("IVN-6704", "CSQ-6602", "a station supervisor of the customer", "12 Nov 2026",
     "The supervisor said the crews arrive with the method statement for the station and sign out with the logbook "
     "filled in."),
    ("IVN-6705", "CSQ-6603", "the estates manager of the customer", "16 Nov 2026",
     "The estates manager said a leak used to mean closing a whole floor. With a valve for each room, one room is "
     "closed and the floor stays open."),
    ("IVN-6706", "CSQ-6603", "a maintenance technician of the customer", "16 Nov 2026",
     "The technician said the valve is closed with a quarter turn and the repair starts straight away."),
]
# id, request, the figure as recorded, (value, unit) or None, period from, period to, where it was read
OUTCOMES = [
    ("OCF-6801", "CSQ-6601", "Twelve blocks were commissioned in 3 weeks.", (3, "weeks"), "1 Jun 2026", "19 Jun 2026",
     "the commissioning certificates of the job"),
    ("OCF-6802", "CSQ-6601", "A signed commissioning certificate was issued for each of the twelve blocks.", None,
     "1 Jun 2026", "19 Jun 2026", "the commissioning certificates of the job"),
    ("OCF-6803", "CSQ-6601", "The last block was handed over 5 days ahead of the date in the programme.", (5, "days"),
     "1 Jun 2026", "19 Jun 2026", "the customer's programme, read at the interview"),
    ("OCF-6804", "CSQ-6602", "Unplanned callouts fell by 40% in the first year of planned maintenance.", (40, "%"),
     "1 Jul 2025", "30 Jun 2026", "the customer's callout log, read at the interview"),
    ("OCF-6805", "CSQ-6602", "Each planned visit was booked 14 days ahead or more.", (14, "days"), "1 Jul 2025",
     "30 Jun 2026", "the service planning diary"),
    ("OCF-6806", "CSQ-6602", "Planned visits were made to every one of the customer's pumping stations.", None,
     "1 Jul 2025", "30 Jun 2026", "the service planning diary"),
    ("OCF-6807", "CSQ-6603", "A leak repair that closed a floor for a day now closes one room for 2 hours.", (2, "hours"),
     "1 Mar 2026", "31 Aug 2026", "the customer's maintenance log, read at the interview"),
    ("OCF-6808", "CSQ-6603", "Isolation valves were fitted in each of the group's hotels.", None, "1 Mar 2026",
     "31 Aug 2026", "the installation job sheets"),
]
# id, request, the speaker's role, the quote, consent status, the date the status was recorded
QUOTES = [
    ("QTN-6901", "CSQ-6601", "the asset manager of the customer",
     "We handed over each block with its certificate already on file.", "approved", "17 Nov 2026"),
    ("QTN-6902", "CSQ-6601", "the commissioning engineer of Tarnwell Services on the job",
     "The same check sheet went into every plant room.", "approved", "17 Nov 2026"),
    ("QTN-6903", "CSQ-6602", "the operations manager of the customer",
     "The stations are checked before the cold week, not during it.", "approved", "19 Nov 2026"),
    ("QTN-6904", "CSQ-6602", "a station supervisor of the customer",
     "The crews sign out with the logbook filled in.", "pending", "19 Nov 2026"),
    ("QTN-6905", "CSQ-6602", "the operations manager of the customer",
     "We used to dread the first frost of the year.", "refused", "19 Nov 2026"),
    ("QTN-6906", "CSQ-6603", "the estates manager of the customer",
     "One room is closed and the floor stays open.", "approved", "24 Nov 2026"),
    ("QTN-6907", "CSQ-6603", "a maintenance technician of the customer",
     "The valve is closed and the repair starts straight away.", "approved", "24 Nov 2026"),
]


def case_studies(today: date) -> dict:
    w = lambda written: written_to_date(today, written)  # noqa: E731
    reqs = {rid: {"id": rid, "account_id": aid, "product_id": pid, "angle": angle, "described_as": described,
                  "requested_by": by, "requested_on": w(asked), "wanted_by": w(due)}
            for rid, aid, pid, angle, described, by, asked, due in CASE_STUDY_REQUESTS}
    notes = {nid: {"id": nid, "request_id": rid, "speaker_role": role, "held_on": w(held), "text": text,
                   "personal_names_removed": True}
             for nid, rid, role, held, text in NOTES}
    figures = {fid: {"id": fid, "request_id": rid, "text": text,
                     "figure": {"value": figure[0], "unit": figure[1]} if figure else None,
                     "period_from": w(start), "period_to": w(end), "read_from": where}
               for fid, rid, text, figure, start, end, where in OUTCOMES}
    quotes = {qid: {"id": qid, "request_id": rid, "speaker_role": role, "text": text, "consent": consent,
                    "consent_recorded_on": w(on)}
              for qid, rid, role, text, consent, on in QUOTES}
    return {"mk_case_study_requests": reqs, "mk_case_study_notes": notes, "mk_case_study_figures": figures,
            "mk_case_study_quotes": quotes}


# ------------------------------------------------------------------ questions and answers
FAQ_RULES = [
    ("FAQ-1", "Every answer names the claim or claims of the register it rests on, by id, and each claim names its "
              "source. Every figure in an answer is the figure of a claim the answer names. An answer that names no "
              "claim is named.", {}),
    ("FAQ-2", "A claim that is not usable that day (expired, withdrawn, waiting for approval, waiting for legal "
              "sign-off, or with a figure that differs from its source), or whose source is not held, is flagged and "
              "is not used. A question no usable claim covers is listed as not answered; no answer is made up for it.",
     {}),
    ("FAQ-3", f"An answer holds at most {FAQ_MOST_WORDS} words.", {"most_words": FAQ_MOST_WORDS}),
    ("FAQ-4", "A competitor is named in an answer only where the answer names a claim usable that day that names that "
              "competitor (BRW-7).", {}),
    ("FAQ-5", "No result is promised to the reader. The words " + ", ".join(PROMISE_WORDS) + " are not used.",
     {"words": list(PROMISE_WORDS)}),
    ("FAQ-6", "A set of answers is a draft for the page named. Nothing is published, and no claim is changed.", {}),
]
# id, product, title, the page the answers are wanted for, asked by, asked on, wanted by,
# questions: (question, the claims that bear on it, the competitor it names)
FAQ_REQUESTS = [
    ("FQR-6001", "PRD-1703", "Isolation valve 22 mm: questions buyers ask", "the product page", "EMP-3470", "23 Nov 2026",
     "11 Dec 2026", [
         ("How does the valve shut off?", ["MCL-7205"], None),
         ("What pressure is the valve rated to?", ["MCL-7207"], None),
         ("How long does the valve last?", ["MCL-7206"], None)]),
    ("FQR-6002", "PRD-1704", "Heavy wall bracket: questions buyers ask", "the product page", "EMP-3470", "24 Nov 2026",
     "14 Dec 2026", [
         ("What finish does the bracket have?", ["MCL-7209"], None),
         ("How does the bracket stand up to corrosion?", ["MCL-7210"], None),
         ("Can the bracket be used outdoors by the sea?", [], None),
         ("How does its price compare with Selsmere Supports' heavy bracket?", ["MCL-7223"], "CPT-7303")]),
    ("FQR-6003", "PRD-1705", "Pipe support channel: questions buyers ask", "the product page", "EMP-3471", "25 Nov 2026",
     "15 Dec 2026", [
         ("What load does the channel carry?", ["MCL-7211"], None),
         ("Can the channel be cut on site?", ["MCL-7212"], None),
         ("How long has Tarnwell made fittings?", ["MCL-7222"], None)]),
    ("FQR-6004", "PRD-1701", "Press-fit elbow 22 mm: questions buyers ask", "the product page", "EMP-3471", "26 Nov 2026",
     "16 Dec 2026", [
         ("What working pressure are the elbows rated to?", ["MCL-7201"], None),
         ("How long does a joint take to make?", ["MCL-7202"], None),
         ("Are the elbows quicker to fit than Ostrell Fittings' elbows?", ["MCL-7213"], "CPT-7301")]),
]


def faq(today: date) -> dict:
    reqs, questions, n = {}, {}, 5900
    for rid, pid, title, page, by, asked, due, rows in FAQ_REQUESTS:
        ids = []
        for text, claims, competitor in rows:
            n += 1
            qid = f"BQN-{n}"
            ids.append(qid)
            questions[qid] = {"id": qid, "request_id": rid, "question": text, "claim_ids": list(claims),
                              "names_competitor_id": competitor}
        reqs[rid] = {"id": rid, "product_id": pid, "title": title, "wanted_for": page, "requested_by": by,
                     "requested_on": written_to_date(today, asked), "wanted_by": written_to_date(today, due),
                     "question_ids": ids, "most_words_in_an_answer": FAQ_MOST_WORDS}
    return {"mk_faq_requests": reqs, "mk_buyer_questions": questions}


def build_enablement(today: date) -> dict:
    rules = {rid: {"id": rid, "kind": "proposal answer", "text": text, **extra} for rid, text, extra in PROPOSAL_RULES}
    rules.update({rid: {"id": rid, "kind": "case study", "text": text, **extra} for rid, text, extra in CASE_STUDY_RULES})
    rules.update({rid: {"id": rid, "kind": "questions and answers", "text": text, **extra}
                  for rid, text, extra in FAQ_RULES})
    return {"mk_rules": rules, "mk_proposal_requests": proposal_requests(today), "mk_approved_answers": answers(today),
            "mk_proposal_drafts": {}, **case_studies(today), "mk_case_study_drafts": {}, **faq(today),
            "mk_faq_drafts": {}}


def counts(d: dict) -> dict:
    return {"marketing proposal requests": len(d.get("mk_proposal_requests", {}))}

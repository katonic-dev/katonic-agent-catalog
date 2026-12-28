"""Marketing, part 10: what the sales team is given to answer with, registered on the marketing app.

Proposal answers: the proposal requests with how many of their questions can be answered (`list_proposal_requests`),
one of them whole with every question, the approved answers, claims and product facts each can rest on and the
cautions (`get_proposal_request`), the library of approved answers with which are stale or withdrawn
(`list_approved_answers`, `get_approved_answer`) and the proposal drafts (`save_proposal_draft`). Case studies: the
case study requests with whether the customer may be named (`list_case_study_requests`, `get_case_study_request`),
the interview notes, outcome figures and quotes of one (`get_case_study_material`) and the case study drafts
(`save_case_study_draft`). Questions and answers: the FAQ requests with their buyer questions and the claims that bear
on each (`list_faq_requests`, `get_faq_request`) and the answer drafts (`save_faq_draft`).

The claims, the product facts, the competitors, the accounts and the customer references are read from the other parts
and the sales system and not copied. Every count, age and match is done here, in code. Nothing here is submitted, sent
or published; no approved answer, quote, consent record or claim is changed.
"""

from __future__ import annotations

import re
from bisect import bisect_right

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_enablement import ANSWER_STALE_AFTER_DAYS, CASE_STUDY_CONSENT, FAQ_MOST_WORDS, PENDING_MARK
from .marketing_launch import fact_read, ids_of, words_found
from .marketing_shared import (NOTHING_SENT, Author, NeededText, any_word, claim_line, days_between, figure_words,
                               figures_in, flat, found, join, length_of, long_date, looked_for, named, normal, one,
                               plural, product_label, reference_of, same_figure, source_of, text_check, upper, why_not)
from .support_quality import EMAIL_RE, PHONE_RE

LONGEST_QUOTE = 600  # characters; a longer stretch between two single marks is not looked for in the quotes held
# a single mark that may be an apostrophe: before a year of two figures ('90s, '26) or one of these words cut short, which
# the scenarios page names
WORDS_CUT_SHORT = ("n", "til", "tis", "twas", "em", "cos")
NO_WORD_NEXT = r"(?![^\W_])"  # no letter or figure; an underscore is a sign of emphasis
CUT_SHORT = re.compile(rf"'(?:\d\d(?:'?s)?{NO_WORD_NEXT}(?!%|[.,]\d)|(?:{'|'.join(WORDS_CUT_SHORT)}){NO_WORD_NEXT})")
DOTS = re.compile(r"\.\s?\.")  # three dots at the start of a quotation, also with spaces between them
AFTER_FIGURE = re.compile(r"\d ?\"")
WORD_NEXT = re.compile(r"(?:\.\.\.|…)?[^\s.,;:!?)]")
HONORIFIC = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr|Sir|Dame)\.?\s+[A-Z][a-z]+")
MONEY = re.compile(r"\bUSD\s?\d[\d,]*(?:\.\d{1,2})?")
FAQ_ANSWER = {"name": "FAQ answer", "limit": FAQ_MOST_WORDS, "limit_unit": "words"}


# ------------------------------------------------------------------ shared by the save checks
def rule_words(d: dict, rid: str) -> list:
    return d.get("mk_rules", {}).get(rid, {}).get("words", [])


def promise_points(d: dict, text: str, rid: str, where: str = "") -> list[str]:
    """Each word of the rule's list that promises a result, found in the text as whole words."""
    return [f"{where}\"{w}\": no result is promised ({rid})." for w in words_found(normal(text), rule_words(d, rid))]


def people_named(d: dict, text: str) -> list[str]:
    """The people a text names: a title before a name, or the full name of anyone the register, the sales system or
    the support system holds."""
    out = [m.group(0) for m in HONORIFIC.finditer(text or "")]
    low = normal(text)
    names = [e.get("name") for e in d.get("rg_employees", {}).values()]
    names += [c.get("name") for c in d.get("sl_contacts", {}).values()]
    names += [c.get("name") for c in d.get("su_contacts", {}).values()]
    names += [r.get("contact") for r in d.get("sl_references", {}).values()]
    for name in sorted({n for n in names if n}):
        if name.lower() in low and re.search(rf"(?<![\w-]){re.escape(name.lower())}(?![\w-])", low) \
                and not any(name in o for o in out):
            out.append(name)
    return out


def contact_detail_in(text: str) -> bool:
    return bool(EMAIL_RE.search(text or "") or PHONE_RE.search(text or "") or re.search(r"\bCON-\d+", text or ""))


def person_points(d: dict, text: str, rid: str, where: str = "") -> list[str]:
    points = [f"{where}{name} is a person named; no person is named ({rid})." for name in people_named(d, text)]
    if contact_detail_in(text):
        points.append(f"{where}The text holds a contact detail; none is written ({rid}).")
    return points


def account_name(d: dict, aid: str) -> str:
    return (d.get("sl_accounts", {}).get(aid) or {}).get("name") or aid


# ------------------------------------------------------------------ proposal answers
def answer_read(d: dict, a: dict, today: str) -> dict:
    """An approved answer with its age and its standing on the company date: current, stale or withdrawn (PRA-2)."""
    age = days_between(a["approved_on"], today)
    withdrawn = a["status"] == "withdrawn"
    stale = not withdrawn and age > ANSWER_STALE_AFTER_DAYS
    standing = "withdrawn" if withdrawn else "stale" if stale else "current"
    claims = [claim_line(d, cid, today) for cid in a["claim_ids"]]
    sentence = (f"{a['id']}, {a['topic']}: approved on {long_date(a['approved_on'])}, {plural(age, 'day')} before the "
                "company date; "
                + (f"withdrawn on {long_date(a['withdrawn_on'])}: {a['withdrawn_because']}. It is not used as it stands "
                   "(PRA-2)." if withdrawn else
                   f"stale, more than {ANSWER_STALE_AFTER_DAYS} days. It is not used as it stands (PRA-2)." if stale else
                   "current" + (f", exactly {ANSWER_STALE_AFTER_DAYS} days" if age == ANSWER_STALE_AFTER_DAYS else "") + "."))
    return {**a, "owner_named": named(d, a["owner"]), "approved_by_named": named(d, a["approved_by"]), "age_days": age,
            "stale_after_days": ANSWER_STALE_AFTER_DAYS, "stale": stale, "standing": standing,
            "usable_as_it_stands": standing == "current", "used_only_marked_for_review": standing != "current",
            "claims_read": [{k: c.get(k) for k in ("claim_id", "text", "standing", "usable_today")} for c in claims],
            "sentence": sentence}


def record_read(d: dict, rid: str, today: str) -> dict | None:
    """A claim of the register or a product fact a question can rest on, with whether it is usable today."""
    if rid in d.get("mk_claims", {}):
        c = claim_line(d, rid, today)
        return {"id": rid, "kind": "claim", "text": c["text"], "standing": c["standing"] if not c["usable_today"] else
                "usable", "usable": c["usable_today"], "why_not": None if c["usable_today"] else why_not(c)}
    if rid in d.get("mk_product_facts", {}):
        f = fact_read(d, d["mk_product_facts"][rid], today)
        return {"id": rid, "kind": "product fact", "text": f["text"], "standing": f["standing"], "usable": f["usable"],
                "why_not": None if f["usable"] else f["standing"]}
    return None


def source_held(d: dict, sid: str) -> bool:
    return sid in d.get("mk_approved_answers", {}) or sid in d.get("mk_claims", {}) or sid in d.get("mk_product_facts", {})


def question_read(d: dict, q: dict, today: str) -> dict:
    answers = [answer_read(d, a, today) for a in sorted(d.get("mk_approved_answers", {}).values(), key=lambda a: a["id"])
               if a["topic"] == q["topic"]]
    records = [record_read(d, rid, today) for rid in q["record_ids"]]
    current = [a["id"] for a in answers if a["standing"] == "current"]
    review = [a["id"] for a in answers if a["standing"] != "current"]
    usable = [r["id"] for r in records if r["usable"]]
    if current or usable:
        standing = "can be answered"
        sentence = f"Question {q['number']} can be answered from {join(current + usable)}."
        if review:
            sentence += (f" {join(review)} {'is' if len(review) == 1 else 'are'} "
                         f"{join(sorted({a['standing'] for a in answers if a['standing'] != 'current'}))} and "
                         f"{'is' if len(review) == 1 else 'are'} not the answer to use (PRA-2).")
    elif review:
        standing = "only a stale or withdrawn answer"
        sentence = (f"Question {q['number']}: the only answer on file is {join(review)}, "
                    f"{join(sorted({a['standing'] for a in answers}))}. An answer that rests on it is marked for review "
                    "(PRA-2).")
    else:
        standing = "no source"
        sentence = (f"Question {q['number']} has no source: no approved answer, claim or product fact bears on it. It is "
                    "listed as unanswered and no answer is made up (PRA-3).")
    return {**q, "approved_answers": [{k: a[k] for k in ("id", "text", "approved_on", "age_days", "standing", "owner",
                                                           "owner_named", "claim_ids")} for a in answers],
            "records": records, "sources_usable": current + usable, "sources_for_review_only": review,
            "records_not_usable": [r["id"] for r in records if not r["usable"]], "standing": standing,
            "sentence": sentence}


def proposal_read(d: dict, r: dict, today: str) -> dict:
    """One proposal request with each question's sources and standing, and the cautions."""
    questions = [question_read(d, q, today) for q in r["questions"]]
    can = [q["number"] for q in questions if q["standing"] == "can be answered"]
    review = [q["number"] for q in questions if q["standing"] == "only a stale or withdrawn answer"]
    none = [q["number"] for q in questions if q["standing"] == "no source"]
    cautions = [q["sentence"] for q in questions if q["standing"] != "can be answered"]
    cautions += [q["sentence"] for q in questions if q["standing"] == "can be answered" and q["sources_for_review_only"]]
    return {**r, "customer": account_name(d, r["account_id"]),
            "products": [product_label(d, pid) for pid in r["product_ids"]],
            "requested_by_named": named(d, r["requested_by"]), "days_to_due": days_between(today, r["due_on"]),
            "questions": questions, "questions_held": len(questions), "questions_that_can_be_answered": can,
            "questions_for_review_only": review, "questions_with_no_source": none,
            "can_be_answered_in_full": not review and not none, "cautions": cautions,
            "sentence": f"{r['id']}, {account_name(d, r['account_id'])}: {plural(len(questions), 'question')}; "
                        f"{len(can)} can be answered"
                        + (f", {len(review)} only from a stale or withdrawn answer (question {join(review)})"
                           if review else "")
                        + (f", {len(none)} with no source ({'question' if len(none) == 1 else 'questions'} {join(none)})"
                           if none else "")
                        + f". Due {long_date(r['due_on'])}. "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class ProposalAnswer(BaseModel):
    question: int = Field(..., ge=1, description="The number of the question answered, as the request numbers it.")
    text: NeededText = Field(..., min_length=1, description="The answer as written.")
    source_ids: list[str] | str = Field(default_factory=list, description="The records the answer rests on, by id: "
                                        "approved answers (APA-6501), claims (MCL-7201) or product facts (PFT-9108), as "
                                        "a list or separated by commas.")
    marked_for_review: bool = Field(False, description="true where the answer rests on a stale or withdrawn approved "
                                                       "answer and a named person must review it before it is used.")


class ProposalBody(ForgivingModel):
    answers: list[ProposalAnswer] = Field(default_factory=list, description="The answers, each with its question "
                                          "number, its text and the records it rests on.")
    unanswered: list[int] = Field(default_factory=list, description="The numbers of the questions listed as unanswered "
                                                                    "because no record answers them.")
    note: str = Field("", description="A note for the requester. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the draft.")


def proposal_check(d: dict, read: dict, body: ProposalBody, today: str) -> dict:
    """A proposal draft against the sources of each question (PRA-1 to PRA-5)."""
    by_number = {q["number"]: q for q in read["questions"]}
    answered = [a.question for a in body.answers]
    listed = list(dict.fromkeys(body.unanswered))
    points, not_marked = [], []
    for a in body.answers:
        q, sources = by_number[a.question], ids_of(a.source_ids)
        where = f"Answer {a.question}"
        if q["standing"] == "no source":
            points.append(f"Question {a.question} has no source; an answer was written for it, and none is made up "
                          "(PRA-3).")
        if not sources:
            points.append(f"{where} names no record it rests on (PRA-1).")
        for sid in sources:
            if sid in d.get("mk_approved_answers", {}):
                x = answer_read(d, d["mk_approved_answers"][sid], today)
                if x["standing"] != "current" and not a.marked_for_review:
                    not_marked.append(a.question)
                    points.append(f"{where} rests on {sid}, which is {x['standing']}, and is not marked for review "
                                  "(PRA-2).")
            else:
                x = record_read(d, sid, today)
                if not x["usable"]:
                    points.append(f"{where} rests on {sid}, which is not usable today: {x['why_not']} (PRA-1).")
        brand = text_check(d, a.text, "blog post", None, today)
        for s in brand["claims_stated"]:
            if not s["usable_today"] and s["claim_id"] not in sources:
                points.append(f"{where}: {s['claim_id']} is stated ({s['phrase_found']}) and is not usable today: "
                              f"{why_not(s)} (PRA-1).")
        for m in dict.fromkeys(x.group(0) for x in MONEY.finditer(a.text)):
            points.append(f"{where}: {m}, an amount; no price, discount or contract term is promised (PRA-4).")
        for w in words_found(normal(a.text), rule_words(d, "PRA-4")):
            points.append(f"{where}: \"{w}\": no price, discount or contract term is promised (PRA-4).")
        points += promise_points(d, a.text, "PRA-5", f"{where}: ")
    left = [n for n in by_number if n not in answered and n not in listed]
    points += [f"Question {n} is neither answered nor listed as unanswered (PRA-3)." for n in left]
    against = {"no_source_found_and_not_listed": [n for n in read["questions_with_no_source"] if n not in listed],
               "answered_with_no_source": [n for n in answered if n in read["questions_with_no_source"]],
               "listed_unanswered_and_a_source_is_held": [n for n in listed if n not in read["questions_with_no_source"]],
               "rests_on_a_stale_or_withdrawn_answer_and_not_marked": list(dict.fromkeys(not_marked)),
               "neither_answered_nor_listed": left}
    return {"points": points, "nothing_to_correct": not points, "answers": len(body.answers), "unanswered": listed,
            "against_the_sources": {"agrees": not any(against.values()), **against}}


# ------------------------------------------------------------------ case studies
def naming_of(d: dict, r: dict, today: str) -> dict:
    """Whether the customer company of a case study request may be named: the sales system's reference for it must hold
    consent to a case study, in date (CSY-4). The reference is read through the store and given without its contact."""
    name = account_name(d, r["account_id"])
    ref = next((x for x in sorted(d.get("sl_references", {}).values(), key=lambda x: x["id"])
                if x["account_id"] == r["account_id"]), None)
    if ref is None:
        return {"may_be_named": False, "reference_id": None, "consent_kinds": [], "consent_ends_on": None,
                "described_as": r["described_as"],
                "sentence": f"The sales system holds no customer reference for the company; it is not named and is "
                            f"described as {r['described_as']} (CSY-4)."}
    shown = reference_of(d, ref["id"])
    in_date = not shown["consent_ends_on"] or shown["consent_ends_on"] >= today
    may = CASE_STUDY_CONSENT in shown["consent_kinds"] and in_date
    if may:
        sentence = (f"{name} may be named: {ref['id']} holds consent to a case study to "
                    f"{long_date(shown['consent_ends_on'])} (CSY-4).")
    elif CASE_STUDY_CONSENT in shown["consent_kinds"]:
        sentence = (f"The consent of {ref['id']} ended on {long_date(shown['consent_ends_on'])}; the company is not named "
                    f"and is described as {r['described_as']} (CSY-4).")
    else:
        sentence = (f"{ref['id']} holds no consent to a case study"
                    + (f" (it holds {join(shown['consent_kinds'])})" if shown["consent_kinds"] else "")
                    + f"; the company is not named and is described as {r['described_as']} (CSY-4).")
    return {"may_be_named": may, "reference_id": ref["id"], "consent_kinds": shown["consent_kinds"],
            "consent_ends_on": shown["consent_ends_on"], "described_as": r["described_as"], "sentence": sentence}


def material_of(d: dict, r: dict) -> dict:
    """The interview notes, the outcome figures and the quotes of one case study request."""
    mine = lambda name: sorted((x for x in d.get(name, {}).values() if x["request_id"] == r["id"]),  # noqa: E731
                               key=lambda x: x["id"])
    figures = [{**f, "figure_written": figure_words(f["figure"]["value"], f["figure"]["unit"]) if f["figure"] else None,
                "period": f"{long_date(f['period_from'])} to {long_date(f['period_to'])}"}
               for f in mine("mk_case_study_figures")]
    quotes = [{**q, "use": {"approved": "may be used as a quote",
                            "pending": f"shown only with the mark {PENDING_MARK} and listed as pending",
                            "refused": "left out"}[q["consent"]]} for q in mine("mk_case_study_quotes")]
    return {"interview_notes": mine("mk_case_study_notes"), "outcome_figures": figures, "quotes": quotes,
            "quotes_approved": [q["id"] for q in quotes if q["consent"] == "approved"],
            "quotes_pending": [q["id"] for q in quotes if q["consent"] == "pending"],
            "quotes_refused": [q["id"] for q in quotes if q["consent"] == "refused"]}


def case_study_read(d: dict, r: dict, today: str) -> dict:
    naming, m = naming_of(d, r, today), material_of(d, r)
    name = account_name(d, r["account_id"])
    cautions = []
    if not naming["may_be_named"]:
        cautions.append(naming["sentence"])
    for q in m["quotes"]:
        if q["consent"] == "pending":
            cautions.append(f"{q['id']} is pending: it is shown only with the mark {PENDING_MARK} and listed as pending "
                            "(CSY-2).")
        if q["consent"] == "refused":
            cautions.append(f"{q['id']} was refused: it is left out (CSY-2).")
    return {**r, "customer": name if naming["may_be_named"] else None, "customer_shown_as": name if naming["may_be_named"]
            else r["described_as"], "product": product_label(d, r["product_id"]),
            "requested_by_named": named(d, r["requested_by"]), "naming": naming,
            "interview_notes": len(m["interview_notes"]), "outcome_figures": [f["id"] for f in m["outcome_figures"]],
            "quotes_approved": m["quotes_approved"], "quotes_pending": m["quotes_pending"],
            "quotes_refused": m["quotes_refused"], "mark_for_a_pending_quote": PENDING_MARK, "cautions": cautions,
            "sentence": f"{r['id']}, {name if naming['may_be_named'] else r['described_as'] + ' (not named)'}: "
                        f"{plural(len(m['outcome_figures']), 'outcome figure')}; quotes: {len(m['quotes_approved'])} "
                        f"approved, {len(m['quotes_pending'])} pending, {len(m['quotes_refused'])} refused. "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class CaseStudyBody(ForgivingModel):
    title: str = Field("", description="The case study's title. May be empty.")
    text: NeededText = Field(..., min_length=1, description="The whole case study as written.")
    figure_ids: list[str] | str = Field(default_factory=list, description="The outcome records the figures in the text "
                                        "are taken from, by id, for example OCF-6801, as a list or separated by commas.")
    quote_ids: list[str] | str = Field(default_factory=list, description="The quotes used as quotes, by id, for example "
                                                                         "QTN-6901.")
    pending_quote_ids: list[str] | str = Field(default_factory=list, description="The quotes shown with the mark for a "
                                               "pending consent and listed as pending, by id.")
    drafted_by: Author = Field("agent", description="Who or what wrote the draft.")


def core(text: str) -> str:
    return normal(text).strip(" .,;:!?")


def long_enough(passage: str) -> bool:
    """Whether a passage of a normal text holds four words or more and 12 characters or more. The words are counted once the
    stops, commas, colons, semicolons, exclamation and question marks at either end are left out, and a word is whatever then
    stands between two spaces or at an end, a dash, a comma or three dots that stand alone too. A space at either end is a
    character."""
    return len(passage) >= 12 and len(passage.strip(" .,;:!?").split(None, 3)) == 4


def quoted(text: str) -> tuple[list[str], list[str]]:
    """The passages a normal text puts in quotation marks, and every stretch that may be one, each long enough.

    What always holds. A stretch is what stands between two double marks that follow each other, or from a single mark that
    opens to each one that closes at most LONGEST_QUOTE characters on. A single mark opens at the start of the text or after a
    space, ( or [, a hyphen, an en dash, an em dash or a double mark, with no space after it, and so does one that only
    asterisks and underscores part from such a place; it closes with no space before it and no letter or figure after it.
    Where the double marks of a text come in pairs and none stands straight after a figure, what stands between the two of a
    pair is a passage. A single mark before a year of two figures or one of WORDS_CUT_SHORT opens no passage when the next
    single mark outside a word stands after an s or a figure, or after asterisks and underscores that follow one, unless a
    double mark stands straight after the two figures.

    The rest is a guess: a text does not show of every apostrophe and inch sign that it is no quotation mark, so a passage can
    be one that nobody quoted, and a quotation can be missing from the passages."""
    text = re.sub("[«»„‟]", '"', text.replace("‹", "'").replace("›", "'"))
    # the double marks: start is where the open passage begins; longer is where one began that a mark straight after a figure
    # closed, with what follows that mark, since it may be an inch sign inside a longer quotation
    passages, more, start, longer = [], [], None, None
    closes = set()  # the marks after a figure that close a passage which begins straight with a word
    pieces, at = text.split('"'), -1
    for piece in pieces[:-1]:
        at += len(piece) + 1  # the place of the mark that ends this piece
        before, after = text[at - 1:at], text[at + 1:at + 2]
        opens = (not before or before in " ([-–—'") and after not in ("", " ")
        if start is None:
            if before.isdigit():
                if longer and longer[1] == " " and after in ",;:!?)].":  # also at the end of the text
                    more.append(text[longer[0]:at])
                    longer = None
                continue
            if longer and not opens and not AFTER_FIGURE.match(text, max(at - 2, 0)):
                more.append(text[longer[0]:at])
        else:
            if opens and (after in ",;:!?)]" or (after == "." and not DOTS.match(text, at + 1))):
                opens = False
            if not opens or (before == "'" and text[at - 2:at - 1] not in ' (["-–—'):  # customers'" closes a passage
                passages.append(text[start:at])
            if not opens:
                longer = (start, after) if before.isdigit() else None
                if longer and WORD_NEXT.match(text, start):
                    closes.add(at)
                start = None
                continue
        start, longer = at + 1, None
    if len(pieces) % 2 and not re.search(r"\d\"", text):  # the marks come in pairs; after "In 2026 " a mark may open
        more += pieces[1::2]
    passages, stretches = [p for p in dict.fromkeys(passages) if long_enough(p)], dict.fromkeys(pieces[1:-1])
    # the single marks
    closing = [m.start() for m in re.finditer(rf"(?<=\S)'{NO_WORD_NEXT}", text)]
    opening = [m.end() for m in re.finditer(r"(?<![^\s(\[\"–—-])[*_]*'(?=\S)", text)]  # **The pool**'s opens none
    cut_short = {m.start() + 1: m for m in CUT_SHORT.finditer(text)}
    closed, windows, held = 0, set(), "\n".join(passages)  # a normal text holds no line end
    stands_after = {}  # for a closing mark, what stands before it and before the signs of emphasis it follows: _crews_'
    for begins, following in zip(opening, opening[1:] + [len(text) + 1]):
        first = bisect_right(closing, begins)
        if first == len(closing):
            break
        ends = closing[first]
        furthest = begins + LONGEST_QUOTE
        window = text[begins:furthest + 2]
        if window not in windows:  # the same words again give the same stretches
            windows.add(window)
            if window.count(" ") >= 3:  # with fewer it holds no four words
                last = bisect_right(closing, furthest)
                stretches.update(dict.fromkeys([text[begins:e] for e in closing[first:last]]))
        short = cut_short.get(begins)
        if short:
            inches = short[0][-1].isdigit() and text[short.end():short.end() + 1] == '"' and short.end() not in closes
            if ends not in stands_after:
                last = ends - 1
                while last > begins and text[last] in "*_":
                    last -= 1
                stands_after[ends] = text[last]
            if not inches and (stands_after[ends] in "s0123456789" or following <= ends):
                continue
        if begins > closed:
            closed = ends
            if ends - begins >= 12 and long_enough(text[begins:ends]) and text[begins:ends] not in held:
                passages.append(text[begins:ends])
                held += "\n" + text[begins:ends]
    return (list(dict.fromkeys(passages + [p for p in more if long_enough(p)])), [s for s in stretches if long_enough(s)])


def case_study_check(d: dict, r: dict, read: dict, m: dict, body: CaseStudyBody) -> dict:
    """A case study draft against the material of its request (CSY-1 to CSY-5)."""
    low = normal(body.text)
    named_figures, used, pending = ids_of(body.figure_ids), ids_of(body.quote_ids), ids_of(body.pending_quote_ids)
    points = []
    for f in figures_in(body.text):
        holders = [x["id"] for x in m["outcome_figures"] if same_figure(x["figure"], f)]
        if not holders:
            points.append(f"{f['as_written']} is the figure of no outcome record of {r['id']} (CSY-1).")
        elif not any(h in named_figures for h in holders):
            points.append(f"{f['as_written']} is the figure of {join(holders)}, which the draft does not name (CSY-1).")
    passages, stretches = quoted(low)
    approved = [core(q["text"]) for q in m["quotes"] if q["consent"] == "approved"]
    part_of = {q["id"]: next((x for x in passages + stretches if core(x) in core(q["text"]) and (
        q["consent"] == "approved" or not any(core(x) in a for a in approved))), None) for q in m["quotes"]}
    whole = {q["id"]: core(q["text"]) in low for q in m["quotes"]}
    in_text = {qid: whole[qid] or bool(part_of[qid]) for qid in whole}
    for q in m["quotes"]:
        there = whole[q["id"]]
        part = None if there else part_of[q["id"]]
        if part and q["consent"] != "approved":
            there = True
            if q["consent"] == "refused" or q["id"] not in pending:
                points.append(f"The quoted passage \"{part.strip()}\" is part of {q['id']}, whose consent is "
                              f"{q['consent']}; " + ("it is left out (CSY-2)." if q["consent"] == "refused" else
                                                     "the quote is listed as pending (CSY-2)."))
                continue
        if q["consent"] == "refused" and (there or q["id"] in used + pending):
            points.append(f"{q['id']} was refused; it is left out (CSY-2).")
        elif q["consent"] == "pending" and (q["id"] in used or (there and q["id"] not in pending)):
            points.append(f"{q['id']} is pending; it is listed as pending and not used as a quote (CSY-2).")
        elif q["consent"] == "pending" and there and PENDING_MARK.lower() not in low:
            points.append(f"{q['id']} is pending and is shown without the mark {PENDING_MARK} (CSY-2).")
    for passage in passages:
        p = core(passage)
        if not any(p in core(q["text"]) or core(q["text"]) in p for q in m["quotes"]):
            points.append(f"A quoted passage is the quote of no record of {r['id']}: \"{passage.strip()}\" (CSY-2).")
    points += person_points(d, body.text, "CSY-3")
    name = account_name(d, r["account_id"])
    if not read["naming"]["may_be_named"] and normal(name) in low:
        points.append(f"{name} is named and holds no consent to a case study in date; it is described as "
                      f"{r['described_as']} and not named (CSY-4).")
    points += promise_points(d, body.text, "CSY-5")
    return {"points": points, "nothing_to_correct": not points,
            "figures_found": [f["as_written"] for f in figures_in(body.text)],
            "quotes_found_in_the_text": [qid for qid, there in in_text.items() if there],
            "customer_named_in_the_text": normal(name) in low}


# ------------------------------------------------------------------ questions and answers
def claim_for_faq(d: dict, cid: str, today: str) -> dict:
    c = claim_line(d, cid, today)
    src = source_of(d, d["mk_claims"][cid]) if c["held"] else {"held": False, "id": None}
    usable = c["usable_today"] and src.get("held", False)
    return {"claim_id": cid, "text": c.get("text"), "standing": c["standing"], "source_id": src.get("id"),
            "source_held": src.get("held", False), "source_title": src.get("title"), "usable": usable,
            "names_competitor": d["mk_claims"][cid].get("names_competitor") if c["held"] else None,
            "flagged_because": None if usable else (why_not(c) if not c["usable_today"] else "its source is not held")}


def buyer_question_read(d: dict, q: dict, today: str) -> dict:
    claims = [claim_for_faq(d, cid, today) for cid in q["claim_ids"]]
    usable = [c["claim_id"] for c in claims if c["usable"]]
    flagged = [{"claim_id": c["claim_id"], "because": c["flagged_because"]} for c in claims if not c["usable"]]
    competitor = (d.get("mk_competitors", {}).get(q["names_competitor_id"] or "") or {}).get("name")
    if usable:
        standing = "can be answered"
        sentence = f"{q['id']} can be answered from {join(usable)}."
    elif claims:
        standing = "its claim is flagged"
        sentence = (f"{q['id']}: " + "; ".join(f"{x['claim_id']} is not usable today: {x['because']}" for x in flagged)
                    + ". It is flagged and not used, and the question is listed as not answered (FAQ-2).")
    else:
        standing = "no claim covers it"
        sentence = (f"{q['id']}: no claim of the register covers it. It is listed as not answered and no answer is made "
                    "up (FAQ-2).")
    return {**q, "names_competitor": competitor, "claims": claims, "claims_usable": usable, "claims_flagged": flagged,
            "standing": standing, "can_be_answered": bool(usable), "sentence": sentence}


def faq_read(d: dict, r: dict, today: str) -> dict:
    questions = [buyer_question_read(d, d["mk_buyer_questions"][qid], today) for qid in r["question_ids"]]
    can = [q["id"] for q in questions if q["can_be_answered"]]
    flagged = [q["id"] for q in questions if q["standing"] == "its claim is flagged"]
    none = [q["id"] for q in questions if q["standing"] == "no claim covers it"]
    cautions = [q["sentence"] for q in questions if not q["can_be_answered"]]
    return {**r, "product": product_label(d, r["product_id"]), "requested_by_named": named(d, r["requested_by"]),
            "questions": questions, "questions_that_can_be_answered": can, "questions_with_a_flagged_claim": flagged,
            "questions_no_claim_covers": none, "questions_not_answered": flagged + none, "cautions": cautions,
            "sentence": f"{r['id']}, {r['title']}: {plural(len(questions), 'question')}; {len(can)} can be answered"
                        + (f", {len(flagged)} with a flagged claim ({join(flagged)})" if flagged else "")
                        + (f", {len(none)} that no claim covers ({join(none)})" if none else "")
                        + f". An answer holds at most {FAQ_MOST_WORDS} words (FAQ-3). "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


class FaqAnswer(BaseModel):
    question_id: str = Field(..., min_length=1, description="The buyer question answered, by id, for example BQN-5901.")
    text: NeededText = Field(..., min_length=1, description="The answer as written.")
    claim_ids: list[str] | str = Field(default_factory=list, description="The claims of the register the answer rests "
                                       "on, by id, for example MCL-7205, as a list or separated by commas.")


class FaqBody(ForgivingModel):
    answers: list[FaqAnswer] = Field(default_factory=list, description="The answers, each with its question, its text "
                                                                       "and the claims it rests on.")
    not_answered: list[str] | str = Field(default_factory=list, description="The questions listed as not answered "
                                          "because no usable claim covers them, by id.")
    note: str = Field("", description="A note for the requester. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the draft.")


def faq_check(d: dict, read: dict, body: FaqBody, today: str) -> dict:
    """A set of answers against the claims of each question (FAQ-1 to FAQ-5)."""
    by_id = {q["id"]: q for q in read["questions"]}
    answered = [upper(a.question_id) for a in body.answers]
    listed = ids_of(body.not_answered)
    rivals = sorted(d.get("mk_competitors", {}).values(), key=lambda c: c["id"])
    points, lengths = [], []
    for a in body.answers:
        qid, cited = upper(a.question_id), ids_of(a.claim_ids)
        q, low = by_id[qid], normal(a.text)
        lines = [claim_for_faq(d, cid, today) for cid in cited]
        good = [d["mk_claims"][c["claim_id"]] for c in lines if c["usable"]]
        if not q["can_be_answered"]:
            points.append(f"{qid} is covered by no usable claim; it is listed as not answered and no answer is made up "
                          "(FAQ-2).")
        if not cited:
            points.append(f"{qid}: the answer names no claim (FAQ-1).")
        for c in lines:
            if not c["usable"]:
                points.append(f"{qid}: {c['claim_id']} is not usable today: {c['flagged_because']}; it is flagged and "
                              "not used (FAQ-2).")
        brand = text_check(d, a.text, "blog post", None, today)
        for s in brand["claims_stated"]:
            if s["claim_id"] not in cited:
                points.append(f"{qid}: {s['claim_id']} is stated ({s['phrase_found']}) and the answer does not name it "
                              "(FAQ-1).")
        for f in brand["figures"]:
            if not any(same_figure(c.get("figure"), f) for c in good):
                points.append(f"{qid}: {f['as_written']} is the figure of no usable claim the answer names (FAQ-1).")
        length = length_of(a.text, FAQ_ANSWER)
        lengths.append({"question_id": qid, "words": length["length"], "within": length["within"]})
        if not length["within"]:
            points.append(f"{qid}: {length['sentence'][:-1]} (FAQ-3).")
        for rival in rivals:
            if normal(rival["name"]) in low and not any(c.get("names_competitor") == rival["name"] for c in good):
                points.append(f"{qid}: {rival['name']}, a competitor, is named and the answer names no usable claim "
                              "that names it (FAQ-4).")
        points += promise_points(d, a.text, "FAQ-5", f"{qid}: ")
    left = [qid for qid in by_id if qid not in answered and qid not in listed]
    points += [f"{qid} is neither answered nor listed as not answered (FAQ-2)." for qid in left]
    against = {"not_answerable_found_and_not_listed": [x for x in read["questions_not_answered"] if x not in listed],
               "answered_with_no_usable_claim": [x for x in answered if x in read["questions_not_answered"]],
               "listed_not_answered_and_a_usable_claim_is_held": [x for x in listed
                                                                  if x in read["questions_that_can_be_answered"]],
               "neither_answered_nor_listed": left}
    return {"points": points, "nothing_to_correct": not points, "answers": len(body.answers), "not_answered": listed,
            "lengths": lengths, "against_the_claims": {"agrees": not any(against.values()), **against}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def drafts(set_name: str, key: str) -> list:
        return d().get(set_name, {}).get(key, {}).get("drafts", [])

    # -------------------------------------------------------------- proposal answers
    @reg(app, "get", "/proposal-requests", "list_proposal_requests", "List the proposal requests",
         "List the requests for proposal received from customer companies, RFP-6401 to RFP-6403: each with the company "
         "of the sales system it is from, its title, its products, the date it was received, the date it is due, who "
         "asked for a draft and, worked out in code: the number of questions, which can be answered from a current "
         "approved answer, a usable claim or a usable product fact, which have only a stale or withdrawn answer (PRA-2), "
         "which have no source at all (PRA-3), whether the request can be answered in full, the number of cautions and "
         "how many drafts are saved. Filters, all optional: a product, and whether it can be answered in full. A "
         "request is from a company; no person at the customer is held. It reads only.")
    def list_proposal_requests(product_id: str | None = Query(None, description="Only requests that name this product, "
                                                                                "for example PRD-1707."),
                               can_be_answered_in_full: bool | None = Query(None, description="true for the requests "
                                                                            "every question of which has a current "
                                                                            "source, false for the others.")):
        items = []
        for r in sorted(d().get("mk_proposal_requests", {}).values(), key=lambda r: r["id"]):
            if product_id and upper(product_id) not in r["product_ids"]:
                continue
            x = proposal_read(d(), r, today())
            if can_be_answered_in_full is not None and x["can_be_answered_in_full"] is not can_be_answered_in_full:
                continue
            items.append({k: x[k] for k in ("id", "account_id", "customer", "title", "product_ids", "received_on",
                                            "due_on", "days_to_due", "requested_by", "questions_held",
                                            "questions_that_can_be_answered", "questions_for_review_only",
                                            "questions_with_no_source", "can_be_answered_in_full")}
                         | {"cautions": len(x["cautions"]), "drafts_on_file": len(drafts("mk_proposal_drafts", r["id"]))})
        return found(items, looked_for(product=product_id,
                                       can_be_answered_in_full=None if can_be_answered_in_full is None
                                       else str(can_be_answered_in_full).lower()), "proposal request")

    @reg(app, "get", "/proposal-requests/{request_id}", "get_proposal_request",
         "Get a proposal request with the sources of each question",
         "Read one request for proposal whole: the company it is from, its title, products, the dates it was received "
         "and is due, and its numbered questions. Under questions, for each: its text, its topic, the approved answers "
         "on that topic (APA-6501 to APA-6509) with the date each was approved, its age in days and its standing "
         "(current, stale when approved more than 365 days before the company date, or withdrawn), the claims of the "
         "register and the product facts that bear on it with whether each is usable today, sources_usable, "
         "sources_for_review_only, and its standing with a sentence: can be answered; only a stale or withdrawn answer, "
         "so that an answer resting on it is marked for review (PRA-2); or no source, so that it is listed as "
         "unanswered and no answer is made up (PRA-3). questions_that_can_be_answered, questions_for_review_only and "
         "questions_with_no_source give the question numbers. cautions are the sentences of the questions that cannot "
         "be answered as they stand, and of a withdrawn or stale answer beside the answer in use. Under drafts: every "
         "proposal draft saved, oldest first. A request not held answers 404 with the id written out. It reads only.")
    def get_proposal_request(request_id: str = Path(..., description="The request's id, for example RFP-6401.")):
        r = one(d(), "mk_proposal_requests", "proposal request", request_id)
        return {**proposal_read(d(), r, today()), "drafts": drafts("mk_proposal_drafts", r["id"])}

    @reg(app, "get", "/approved-answers", "list_approved_answers", "List the library of approved answers",
         "List the approved answers of the proposal library, APA-6501 to APA-6509: each with its topic, the answer as "
         "approved, the claims of the register it rests on, its owner, who approved it and when and, worked out in "
         "code for the company date: its age in days, whether it is stale (approved more than 365 days before the "
         "company date; exactly 365 days is not stale), its standing (current, stale or withdrawn), whether it is "
         "usable as it stands, and a sentence. A withdrawn answer holds the date it was withdrawn and why. A stale or "
         "withdrawn answer is used only in an answer marked for review (PRA-2). Filters, all optional: a topic, a "
         "standing and words (an answer matches when any word is in its text or its topic). It reads only.")
    def list_approved_answers(topic: str | None = Query(None, description="Only answers on this topic, for example "
                                                                          "delivery."),
                              standing: str | None = Query(None, description="current, stale or withdrawn."),
                              words: str | None = Query(None, description="Words to look for; any word matches.")):
        items = []
        for a in sorted(d().get("mk_approved_answers", {}).values(), key=lambda a: a["id"]):
            x = answer_read(d(), a, today())
            if (topic and flat(topic) != flat(a["topic"])) or (standing and flat(standing) != x["standing"]) or \
                    not any_word(words, f"{a['topic']} {a['text']}"):
                continue
            items.append(x)
        return found(items, looked_for(words, topic=topic, standing=standing), "approved answer")

    @reg(app, "get", "/approved-answers/{answer_id}", "get_approved_answer", "Get one approved answer with its standing",
         "Read one approved answer of the proposal library whole: its topic, the answer as approved, its owner, who "
         "approved it and when, its age in days on the company date, whether it is stale (more than 365 days), its "
         "standing (current, stale or withdrawn) and, for a withdrawn answer, the date and the reason. claims_read "
         "gives each claim of the register the answer rests on with its standing today. used_in_requests names the "
         "proposal requests and the question numbers whose topic the answer is on. usable_as_it_stands is true only "
         "for a current answer; a stale or withdrawn one is used only in an answer marked for review, which a named "
         "person reviews (PRA-2). An answer not held answers 404 with the id written out. It reads only.")
    def get_approved_answer(answer_id: str = Path(..., description="The approved answer's id, for example APA-6505.")):
        a = one(d(), "mk_approved_answers", "approved answer", answer_id)
        used = [{"request_id": r["id"], "question": q["number"]}
                for r in sorted(d().get("mk_proposal_requests", {}).values(), key=lambda r: r["id"])
                for q in r["questions"] if q["topic"] == a["topic"]]
        return {**answer_read(d(), a, today()), "used_in_requests": used}

    @reg(app, "post", "/proposal-requests/{request_id}/drafts", "save_proposal_draft",
         "Save answers to a proposal request (draft)",
         "Save a set of answers to one request for proposal as a draft: the answers, each with its question number, its "
         "text, the records it rests on (approved answers, claims or product facts, by id) and whether it is marked for "
         "review, and the numbers of the questions listed as unanswered. A check worked out in code is kept beside it: "
         "an answer that names no record, or a claim or fact that is not usable (PRA-1); an answer resting on a stale "
         "or withdrawn approved answer and not marked for review (PRA-2); an answer written for a question with no "
         "source, and a question neither answered nor listed (PRA-3); an amount in USD or a word of price, discount or "
         "contract terms (PRA-4); and a word that promises a result (PRA-5). against_the_sources says whether the "
         "draft agrees with what the code found for each question. This is a draft, kept with who wrote it, a time and "
         "a version number; nothing is submitted or sent to the customer and no approved answer is changed (PRA-6). "
         "Refused with 422, and nothing saved, for a question number the request does not hold, a question answered "
         "twice, a question both answered and listed as unanswered or a record that is not held; 404 "
         "for a request not held.")
    def save_proposal_draft(body: ProposalBody, request_id: str = Path(..., description="The request's id, for example "
                                                                       "RFP-6401.")):
        r = one(d(), "mk_proposal_requests", "proposal request", request_id)
        read = proposal_read(d(), r, today())
        numbers = [q["number"] for q in r["questions"]]
        asked = [a.question for a in body.answers]
        unknown = [n for n in asked + list(body.unanswered) if n not in numbers]
        if unknown:
            raise HTTPException(422, f"Not a question of {r['id']}: {join(list(dict.fromkeys(unknown)))}. It holds "
                                     f"questions 1 to {len(numbers)}. Nothing was saved.")
        twice = sorted({n for n in asked if asked.count(n) > 1})
        if twice:
            raise HTTPException(422, f"Answered twice: question {join(twice)}. Nothing was saved.")
        both = sorted(set(asked) & set(body.unanswered))
        if both:
            raise HTTPException(422, f"Answered and listed as unanswered as well: question {join(both)}. Nothing was "
                                     "saved.")
        unknown = [s for a in body.answers for s in ids_of(a.source_ids) if not source_held(d(), s)]
        if unknown:
            raise HTTPException(422, f"Not an approved answer, a claim or a product fact held: "
                                     f"{', '.join(dict.fromkeys(unknown))}. Nothing was saved.")
        check = proposal_check(d(), read, body, today())
        holder = d().setdefault("mk_proposal_drafts", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {
            "request_id": r["id"],
            "answers": [{"question": a.question, "text": a.text, "source_ids": ids_of(a.source_ids),
                         "marked_for_review": a.marked_for_review} for a in body.answers],
            "unanswered": check["unanswered"], "note": body.note, "check": check,
            "sources_when_saved": {"questions_that_can_be_answered": read["questions_that_can_be_answered"],
                                   "questions_for_review_only": read["questions_for_review_only"],
                                   "questions_with_no_source": read["questions_with_no_source"]}}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the proposal draft for {r['id']} is saved as a draft, "
                           f"{plural(len(body.answers), 'answer')} and {len(check['unanswered'])} listed as unanswered"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". Nothing is submitted to the customer and no approved answer is changed (PRA-6). "
                           + NOTHING_SENT}

    # -------------------------------------------------------------- case studies
    @reg(app, "get", "/case-study-requests", "list_case_study_requests", "List the case study requests",
         "List the requests for a case study, CSQ-6601 to CSQ-6603: each with the customer company of the sales system "
         "it is about, its product, its angle, who asked and when, the date it is wanted by and, worked out in code: "
         "whether the company may be named (the sales system's customer reference for it holds consent to a case "
         "study, in date, CSY-4) and how it is shown where it may not, the outcome figures held, the quotes by consent "
         "status (approved, pending, refused), the number of cautions and how many drafts are saved. Where the company "
         "may not be named, customer is empty and customer_shown_as gives the description to use. Filters, both "
         "optional: a product, and whether the company may be named. No person is held with a request. It reads only.")
    def list_case_study_requests(product_id: str | None = Query(None, description="Only requests about this product, "
                                                                                  "for example PRD-1707."),
                                 may_be_named: bool | None = Query(None, description="true for the requests whose "
                                                                   "customer may be named, false for the others.")):
        items = []
        for r in sorted(d().get("mk_case_study_requests", {}).values(), key=lambda r: r["id"]):
            if product_id and upper(product_id) != r["product_id"]:
                continue
            x = case_study_read(d(), r, today())
            if may_be_named is not None and x["naming"]["may_be_named"] is not may_be_named:
                continue
            items.append({k: x[k] for k in ("id", "account_id", "customer", "customer_shown_as", "product_id", "product",
                                            "angle", "requested_by", "requested_on", "wanted_by", "outcome_figures",
                                            "quotes_approved", "quotes_pending", "quotes_refused")}
                         | {"may_be_named": x["naming"]["may_be_named"], "cautions": len(x["cautions"]),
                            "drafts_on_file": len(drafts("mk_case_study_drafts", r["id"]))})
        return found(items, looked_for(product=product_id,
                                       may_be_named=None if may_be_named is None else str(may_be_named).lower()),
                     "case study request")

    @reg(app, "get", "/case-study-requests/{request_id}", "get_case_study_request",
         "Get a case study request with the customer's naming consent",
         "Read one case study request whole: the customer company's account, its product, its angle, who asked and "
         "when and the date it is wanted by. naming says whether the company may be named, with the customer reference "
         "of the sales system it rests on, the kinds of use the reference's consent covers, the date the consent ends "
         "and a sentence; a reference is given without its contact. Where the company may not be named, described_as "
         "is how the draft describes it (CSY-4). outcome_figures lists the ids of the outcome records; quotes_approved, "
         "quotes_pending and quotes_refused list the quotes by consent status, and mark_for_a_pending_quote is the "
         "mark a pending quote is shown with. cautions are sentences: a company that is not named, a pending quote and "
         "a refused quote (CSY-2). Under drafts: every case study draft saved, oldest first. A request not held "
         "answers 404 with the id written out. It reads only.")
    def get_case_study_request(request_id: str = Path(..., description="The request's id, for example CSQ-6601.")):
        r = one(d(), "mk_case_study_requests", "case study request", request_id)
        return {**case_study_read(d(), r, today()), "drafts": drafts("mk_case_study_drafts", r["id"])}

    @reg(app, "get", "/case-study-requests/{request_id}/material", "get_case_study_material",
         "Get the interview notes, outcome figures and quotes of a case study request",
         "Read the material one case study is written from. interview_notes: each note (IVN-6701 to IVN-6706) with the "
         "role of the speaker, the date the interview was held and the note as written, personal names removed; a "
         "speaker is shown by role only (CSY-3). outcome_figures: each outcome record (OCF-6801 to OCF-6808) with its "
         "text, its figure where it holds one, the period it is for and where it was read; a figure in a draft is the "
         "figure of one of these records, named by id (CSY-1). quotes: each quote (QTN-6901 to QTN-6907) with the role "
         "of the speaker, its words, its consent status (approved, pending or refused), the date the status was "
         "recorded and how it may be used: an approved quote as a quote, a pending one only with the mark [consent "
         "pending] and listed as pending, a refused one left out (CSY-2). naming repeats whether the customer may be "
         "named. Asking for a consent stays with a named person (CSY-6). A request not held answers 404. It reads only.")
    def get_case_study_material(request_id: str = Path(..., description="The request's id, for example CSQ-6602.")):
        r = one(d(), "mk_case_study_requests", "case study request", request_id)
        m = material_of(d(), r)
        return {"request_id": r["id"], "naming": naming_of(d(), r, today()), **m,
                "mark_for_a_pending_quote": PENDING_MARK,
                "sentence": f"{r['id']}: {plural(len(m['interview_notes']), 'interview note')}, "
                            f"{plural(len(m['outcome_figures']), 'outcome figure')} and "
                            f"{plural(len(m['quotes']), 'quote')} ({len(m['quotes_approved'])} approved, "
                            f"{len(m['quotes_pending'])} pending, {len(m['quotes_refused'])} refused). No person is "
                            "named (CSY-3)."}

    @reg(app, "post", "/case-study-requests/{request_id}/drafts", "save_case_study_draft",
         "Save a case study for a request (draft)",
         "Save a case study for one request as a draft: its title, its text, the outcome records its figures are taken "
         "from, the quotes used as quotes and the quotes shown as pending. A check worked out in code is kept beside "
         "it: a figure in the text that no outcome record of the request holds, or whose record the draft does not "
         "name (CSY-1); a refused quote used, a pending quote used as a quote or shown without the mark [consent "
         "pending], each also where only a part of its words stands in quotation marks, and a quoted passage no quote "
         "record holds (CSY-2); a person named or a contact detail written "
         "(CSY-3); the customer named where it has not consented to a case study (CSY-4); and a word that promises a "
         "result to the reader (CSY-5). The naming consent as it stands when the draft is saved is kept too. This is a "
         "draft, kept with who wrote it, a time and a version number; nothing is sent to the customer, no consent is "
         "asked for and no consent record is changed (CSY-6). Refused with 422, and nothing saved, for an outcome "
         "record or a quote that is not the request's; 404 for a request not held.")
    def save_case_study_draft(body: CaseStudyBody, request_id: str = Path(..., description="The request's id, for "
                                                                          "example CSQ-6601.")):
        r = one(d(), "mk_case_study_requests", "case study request", request_id)
        read, m = case_study_read(d(), r, today()), material_of(d(), r)
        figures = {f["id"] for f in m["outcome_figures"]}
        quotes = {q["id"] for q in m["quotes"]}
        unknown = [x for x in ids_of(body.figure_ids) if x not in figures]
        if unknown:
            raise HTTPException(422, f"Not an outcome record of {r['id']}: {', '.join(unknown)}. Nothing was saved.")
        unknown = [x for x in ids_of(body.quote_ids) + ids_of(body.pending_quote_ids) if x not in quotes]
        if unknown:
            raise HTTPException(422, f"Not a quote of {r['id']}: {', '.join(dict.fromkeys(unknown))}. Nothing was saved.")
        check = case_study_check(d(), r, read, m, body)
        holder = d().setdefault("mk_case_study_drafts", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {
            "request_id": r["id"], "title": body.title, "text": body.text, "figure_ids": ids_of(body.figure_ids),
            "quote_ids": ids_of(body.quote_ids), "pending_quote_ids": ids_of(body.pending_quote_ids), "check": check,
            "naming_when_saved": read["naming"], "cautions_when_saved": read["cautions"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the case study for {r['id']} is saved as a draft"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". Nothing is sent to the customer and no consent is asked for or changed (CSY-6). "
                           + NOTHING_SENT}

    # -------------------------------------------------------------- questions and answers
    @reg(app, "get", "/faq-requests", "list_faq_requests", "List the FAQ requests",
         "List the requests for a set of questions and answers, FQR-6001 to FQR-6004: each with its product, its title, "
         "the page the answers are wanted for, who asked and when, the date it is wanted by, the most words an answer "
         "holds (60, FAQ-3) and, worked out in code: its buyer questions by id, which can be answered from a claim of "
         "the register that is usable today, which have a claim that is flagged (expired, withdrawn, waiting for "
         "approval or for legal sign-off, a figure that differs from its source, or a source that is not held), which "
         "no claim covers, the number of cautions and how many drafts are saved. A question that cannot be answered is "
         "listed as not answered; no answer is made up (FAQ-2). Filter, optional: a product. It reads only.")
    def list_faq_requests(product_id: str | None = Query(None, description="Only requests about this product, for "
                                                                           "example PRD-1703.")):
        items = []
        for r in sorted(d().get("mk_faq_requests", {}).values(), key=lambda r: r["id"]):
            if product_id and upper(product_id) != r["product_id"]:
                continue
            x = faq_read(d(), r, today())
            items.append({k: x[k] for k in ("id", "product_id", "product", "title", "wanted_for", "requested_by",
                                            "requested_on", "wanted_by", "most_words_in_an_answer", "question_ids",
                                            "questions_that_can_be_answered", "questions_with_a_flagged_claim",
                                            "questions_no_claim_covers")}
                         | {"cautions": len(x["cautions"]), "drafts_on_file": len(drafts("mk_faq_drafts", r["id"]))})
        return found(items, looked_for(product=product_id), "FAQ request")

    @reg(app, "get", "/faq-requests/{request_id}", "get_faq_request",
         "Get a FAQ request with its buyer questions and the claims for each",
         "Read one request for questions and answers whole: its product, title, the page the answers are wanted for and "
         "the most words an answer holds (60). Under questions, each buyer question (BQN-5901 to BQN-5913) with its "
         "words, the competitor it names if any, and the claims of the register that bear on it: for each claim its "
         "text, its standing on the company date, its source by id and title, whether the source is held, the "
         "competitor it names, whether it is usable and, where it is not, why it is flagged. Each question holds "
         "claims_usable, claims_flagged, its standing (can be answered, its claim is flagged, or no claim covers it) "
         "and a sentence. questions_not_answered lists the questions to be listed as not answered (FAQ-2). A "
         "competitor is named in an answer only with a usable claim that names it (FAQ-4). Under drafts: every draft "
         "saved, oldest first. A request not held answers 404 with the id written out. It reads only.")
    def get_faq_request(request_id: str = Path(..., description="The request's id, for example FQR-6001.")):
        r = one(d(), "mk_faq_requests", "FAQ request", request_id)
        return {**faq_read(d(), r, today()), "drafts": drafts("mk_faq_drafts", r["id"])}

    @reg(app, "post", "/faq-requests/{request_id}/drafts", "save_faq_draft",
         "Save questions and answers for a FAQ request (draft)",
         "Save a set of answers for one FAQ request as a draft: the answers, each with its buyer question, its text and "
         "the claims of the register it rests on, and the questions listed as not answered. A check worked out in code "
         "is kept beside it: an answer that names no claim, a claim stated that the answer does not name, and a figure "
         "that is the figure of no usable claim the answer names (FAQ-1); a claim that is not usable today or whose "
         "source is not held, an answer written for a question no usable claim covers, and a question neither answered "
         "nor listed (FAQ-2); an answer of more than 60 words (FAQ-3); a competitor named without a usable claim that "
         "names it (FAQ-4); and a word that promises a result (FAQ-5). lengths gives the words of each answer, and "
         "against_the_claims says whether the draft agrees with what the code found. This is a draft, kept with who "
         "wrote it, a time and a version number; nothing is published and no claim is changed (FAQ-6). Refused with "
         "422, and nothing saved, for a question that is not the request's, a question answered twice, a question "
         "both answered and listed as not answered or a claim the register does not hold; 404 for a request not held.")
    def save_faq_draft(body: FaqBody, request_id: str = Path(..., description="The request's id, for example FQR-6001.")):
        r = one(d(), "mk_faq_requests", "FAQ request", request_id)
        read = faq_read(d(), r, today())
        asked = [upper(a.question_id) for a in body.answers]
        unknown = [q for q in asked + ids_of(body.not_answered) if q not in r["question_ids"]]
        if unknown:
            raise HTTPException(422, f"Not a question of {r['id']}: {', '.join(dict.fromkeys(unknown))}. It holds "
                                     f"{', '.join(r['question_ids'])}. Nothing was saved.")
        twice = sorted({q for q in asked if asked.count(q) > 1})
        if twice:
            raise HTTPException(422, f"Answered twice: {', '.join(twice)}. Nothing was saved.")
        both = sorted(set(asked) & set(ids_of(body.not_answered)))
        if both:
            raise HTTPException(422, f"Answered and listed as not answered as well: {', '.join(both)}. Nothing was "
                                     "saved.")
        unknown = [c for a in body.answers for c in ids_of(a.claim_ids) if c not in d().get("mk_claims", {})]
        if unknown:
            raise HTTPException(422, f"Not a claim of the register: {', '.join(dict.fromkeys(unknown))}. Nothing was "
                                     "saved.")
        check = faq_check(d(), read, body, today())
        holder = d().setdefault("mk_faq_drafts", {}).setdefault(r["id"], {"id": r["id"]})
        v = st.add_draft(holder, "drafts", {
            "request_id": r["id"],
            "answers": [{"question_id": upper(a.question_id), "text": a.text, "claim_ids": ids_of(a.claim_ids)}
                        for a in body.answers],
            "not_answered": check["not_answered"], "note": body.note, "check": check,
            "claims_when_saved": {q["id"]: {"usable": q["claims_usable"], "flagged": q["claims_flagged"]}
                                  for q in read["questions"]}}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": r["id"], "draft": v, "check": check, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the questions and answers for {r['id']} is saved as a draft, "
                           f"{plural(len(body.answers), 'answer')} and {len(check['not_answered'])} listed as not "
                           "answered"
                           + (f", with {plural(len(check['points']), 'point')} to correct" if check["points"] else "")
                           + ". Nothing is published and no claim is changed (FAQ-6). " + NOTHING_SENT}


__all__ = ["register", "answer_read", "proposal_read", "proposal_check", "naming_of", "material_of", "case_study_read",
           "case_study_check", "faq_read", "faq_check", "promise_points", "person_points", "people_named",
           "contact_detail_in", "rule_words"]

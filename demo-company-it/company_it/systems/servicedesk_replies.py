"""Service desk, the reply part: the reply rules IT-RD-1 to IT-RD-4 and the open questions staff raised.

Two reads serve Service Desk Reply Draft. The question gives an open question's own words and the closed list of IT
help pages a model picks from. The review takes the model's answer, one page or none with the words of the ticket it
rests on, and measures the pick: on the list or not, and its words in the ticket or not. It gives the page's own words
as the reply, checks the record of pages that disagree, and checks whether the question names one person's own record.
Nothing here sends a reply, closes a ticket or writes to anyone.
"""

import ast
import json
import re

from fastapi import HTTPException, Path, Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_servicedesk_replies import OWN_RECORDS, SET
from .servicedesk_postchange import tickets
from .servicedesk_triage import _text
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "not worked out", "in order",
         "for the IT compliance lead", "look it up")
PROPOSALS = ("for the service desk analyst, the pick is missing or not on the list: reply by hand",
             "for the service desk analyst, check the words the pick rests on, then check the reply and send it",
             "for the IT compliance lead, settle which page applies before the reply is sent",
             "for the service desk analyst, look up the record the question names before the reply is sent",
             "for the service desk analyst, no page answers the question: reply by hand",
             "for the service desk analyst, check the reply and send it")
DRAFTS = {"reply_drafts": "reply_drafts"}
NONE = "none"
LONGEST_QUOTE = 200


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def question_or_404(ident: str) -> dict:
        tid = ident.strip().upper()
        r = d().get(SET, {}).get(tid)
        if r is None:
            if tid in tickets(d()):
                raise conflict(f"{tid} is not a question waiting for a reply. Only a question that waits for a reply is "
                               "read here. Nothing was saved.")
            raise not_found("ticket", tid, "The service desk system holds no ticket with that id. Nothing else was "
                                           "looked up and nothing was saved.")
        return r

    def pages() -> dict:
        return d().get("sd_howto", {})

    def question_of(t: dict) -> dict:
        return {"ticket": t["id"], "kind": t["kind"], "title": t["title"], "description": t["description"],
                "items": [{"item": "page",
                           "ask": "Which IT help page answers what the ticket asks? Pick the one page that speaks of the "
                                  "very thing asked. Where no page does, answer none.",
                           "choices": [{"choice": p["id"], "means": p["title"]} for p in pages().values()]}]}

    def parsed(answer: str) -> list:
        try:
            value = json.loads(answer)
        except ValueError:
            # A workflow builder may send the JSON answer as Python writes it (single quotes, True, None).
            # Only literal values are read, so nothing in the answer is run.
            try:
                value = ast.literal_eval(answer)
            except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
                value = None
        picks = value.get("picks") if isinstance(value, dict) else None
        if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
            raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing "
                                     "was measured and nothing was saved.")
        return picks

    def page_measure(t: dict, picks: list) -> tuple[dict, dict | None]:
        mine = [p for p in picks if _text(p.get("item")) == "page"]
        n = len(pages())
        if not mine:
            return measure("IT-RD-1", "Page", "not a choice", "The answer gives no pick for the page.", t["id"]), None
        if len(mine) > 1:
            return measure("IT-RD-1", "Page", "not a choice", f"The answer gives {len(mine)} picks for the page, and one "
                                                              "is asked for.", t["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        if _text(raw) == NONE:
            return measure("IT-RD-1", "Page", "none fits", f"The answer says that none of the {n} IT help pages answers "
                                                           "the question.", t["id"]), None
        page = pages().get(raw.upper())
        if page is None:
            return measure("IT-RD-1", "Page", "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                              f"{n} IT help pages.", t["id"], picked=raw[:60]), None
        whole = _text(t["title"] + " " + t["description"])
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in whole:
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the ticket"
            return measure("IT-RD-1", "Page", "check the words",
                           f"The answer picks {page['id']} {page['title']}, {said}, and the ticket's title and description "
                           "do not hold those words.", page["id"], picked=page["id"]), None
        return measure("IT-RD-1", "Page", "proposed", f'{page["id"]} {page["title"]}, from the words "{quote}".',
                       page["id"], picked=page["id"], quote=quote), page

    def whole(t: dict, answer: str) -> dict:
        first, page = page_measure(t, parsed(answer))
        rows = [first]
        if page is not None:
            rows.append(measure("IT-RD-2", "The reply", "proposed", f'The reply gives the words of {page["id"]} whole: '
                                                                    f'"{page["text"]}"', page["id"]))
            held = [h for h in d().get("sd_help_disagreements", {}).values() if page["id"] in h["pages"]]
            if held:
                h = held[0]
                rows.append(measure("IT-RD-3", "Pages that disagree", "for the IT compliance lead",
                                    f"{h['id']} holds {join(h['pages'])} as disagreeing on {h['on']}: {h['words']}. "
                                    "Neither is chosen here.", h["id"]))
            else:
                rows.append(measure("IT-RD-3", "Pages that disagree", "in order",
                                    f"The service desk holds no page as disagreeing with {page['id']}.", page["id"]))
        else:
            rows.append(measure("IT-RD-2", "The reply", "not worked out",
                                "The reply is not worked out: it gives the words of a proposed page, and none is "
                                "proposed.", "-"))
            rows.append(measure("IT-RD-3", "Pages that disagree", "not worked out",
                                "Not worked out: no page is proposed to check.", "-"))
        named_ids = sorted(set(re.findall(OWN_RECORDS, t["title"] + " " + t["description"])) - {t["id"]})
        if named_ids:
            rows.append(measure("IT-RD-4", "One person's record", "look it up",
                                f"The question names {join(named_ids)}, one person's own record. A page cannot answer "
                                "where it stands: the service desk analyst looks it up.", t["id"], named=named_ids))
        else:
            rows.append(measure("IT-RD-4", "One person's record", "in order",
                                "The question names no ticket, request, account or device of one person.", t["id"]))
        facts = [("title", t["title"]), ("raised by", named(d(), t["opened_by"])), ("opened", long_time(t["opened_at"])),
                 ("priority", t["priority"]), ("status", t["status"])]
        return {**received_only(t, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system sends no reply and closes nothing: the service desk analyst decides.")}

    @reg(app, "get", "/questions/reply-rules", "get_reply_rules", "Get the reply rules",
         "Read the reply rules IT-RD-1 to IT-RD-4, each with its id, title and words, and the record of IT help pages "
         "the service desk holds as disagreeing. It judges no question.")
    def get_reply_rules():
        return listing(list(d().get("sd_reply_rules", {}).values()),
                       disagreements=list(d().get("sd_help_disagreements", {}).values()),
                       sentence="The reply rules are IT-RD-1 to IT-RD-4.")

    tid_p = Path(..., description="The ticket's id, for example SDT-4801.")

    @reg(app, "get", "/questions/{ticket_id}/reply-question", "get_reply_question",
         "Get the reply question of one open question",
         "Read one question that waits for a reply, in one call, with the question of its reply. First the ticket as "
         "raised: its kind, its title and its description in the words of the person who raised it, its priority and its "
         "status. Then, under added_by_the_company: the day of the review and the question: the ticket's id, kind, title "
         "and description, and one item (page), with what is asked and the closed list of IT help pages, each with its "
         "title. The question names no person. The read changes nothing. A ticket that is not a question waiting for a "
         "reply answers 409; an id the system does not hold answers 404 with the id written out.")
    def get_reply_question(ticket_id: str = tid_p):
        t = question_or_404(ticket_id)
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(t)}}

    @reg(app, "get", "/questions/{ticket_id}/reply-review", "get_reply_review",
         "Get one open question with a reply answer measured",
         "Read one question that waits for a reply whole, in one call, with an answer to its reply question measured. The "
         'answer is one JSON object, {"picks": [{"item": "page", "choice": "HOW-1", "quote": "words of the ticket"}]}; '
         '"none" as the choice says no page answers the question. First the ticket as raised. Then, under '
         "added_by_the_company: the day of the review; the facts the reply opens with (title, raised by, opened, "
         "priority, status); and measures, one for each reply rule IT-RD-1 to IT-RD-4 in order, each with a standing in "
         "the words of the marks (proposed, check the words, not a choice, none fits, not worked out, in order, for the IT "
         "compliance lead, look it up), a sentence, a source and the facts. A page is proposed only when it is on the list "
         "and its words stand in the ticket's title or description; the reply then gives the page's own words whole. The "
         "read changes nothing. An answer that is not one JSON object with a list of picks answers 422. A ticket that is "
         "not a question waiting for a reply answers 409; an id the system does not hold answers 404 with the id written "
         "out.")
    def get_reply_review(ticket_id: str = tid_p,
                         answer: str = Query(..., description='The answer as JSON text, for example {"picks": [{"item": '
                                                              '"page", "choice": "HOW-7", "quote": "I left my tablet on the '
                                                              'train"}]}.')):
        return whole(question_or_404(ticket_id), answer)

    draft_operations(app, st, path="/questions/{ticket_id}/reply-drafts", id_name="ticket_id",
                     id_example="SDT-4801", record_or_404=question_or_404, field="reply_drafts",
                     label="reply_drafts", what="reply draft", list_op="list_reply_drafts",
                     save_op="save_reply_draft", for_whom="service desk analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a reply rule", model_name="ReplyDraft",
                     unchanged="The ticket is unchanged; no reply is sent, nothing is closed, and no one is written to.")

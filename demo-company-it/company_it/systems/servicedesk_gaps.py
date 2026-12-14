"""Service desk, the knowledge gap part: the gap rules IT-KG-1 to IT-KG-4 and the knowledge gaps whose report is still
to be drafted.

Two reads serve Knowledge Gap Report. The question gives a knowledge gap's topic and its questions, numbered, each
with what was asked and what was answered, and asks for the question and the answer, each to be picked as one of
them. The review takes the model's answer, one question or none for each part with the words it rests on, and measures
each pick: one of the gap's questions or not, and its words in that question or not. It counts the questions closed in
the last 30 days and says whether the help pages already hold a page on the topic. Nothing here writes a page, changes
a page or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_servicedesk_gaps import GAP_DAYS, GAP_QUESTIONS, SET
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "calls for a page", "too few", "no page",
         "page exists")
PROPOSALS = ("for the knowledge manager, a pick is missing or not one of the questions: write the report by hand",
             "for the knowledge manager, check the words a pick rests on, then the report",
             "for the knowledge manager, too few questions in 30 days: no page is called for yet",
             "for the knowledge manager, the help pages hold a page on the topic: decide whether that page is changed "
             "and no new one written",
             "for the knowledge manager, no reply holds the answer: ask the support group for it before a page is "
             "written",
             "for the knowledge manager, check the report and decide whether a how-to page is written")
DRAFTS = {"report_drafts": "knowledge_gap_reports"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("question", "answer")
RULE_OF = {"question": ("IT-KG-1", "The question", "the question people ask"),
           "answer": ("IT-KG-2", "The answer", "the answer")}
ASKS = {
    "question": "Which of these states the question people ask on this topic most plainly? Where none states it, "
                "answer none.",
    "answer": "Which of these holds, in what was answered, the answer a how-to page could give? A reply that passes "
              "the question on, or only says that steps were sent, holds no answer. Where none holds it, answer none.",
}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def gap_or_404(ident: str) -> dict:
        gid = ident.strip().upper()
        r = d().get(SET, {}).get(gid)
        if r is None:
            raise not_found("knowledge gap", gid, "The service desk system holds no knowledge gap with that id. "
                                                  "Nothing else was looked up and nothing was saved.")
        return r

    def question_of(r: dict) -> dict:
        asked = [{"choice": q["question"], "means": q["text"]} for q in r["questions"]]
        return {"knowledge_gap": r["id"], "topic": r["topic"],
                "items": [{"item": i, "ask": ASKS[i], "choices": asked} for i in ITEMS]}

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

    def pick_measure(r: dict, item: str, picks: list) -> dict:
        rule, title, words = RULE_OF[item]
        asked = {q["question"]: q for q in r["questions"]}
        count = plural(len(asked), "question")
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for {words}.", r["id"])
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for {words}, and one is "
                                                        "asked for.", r["id"])
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {count} holds {words}.", r["id"])
        q = asked.get(raw.upper())
        if q is None:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                        f"{count} of {r['id']}.", r["id"])
        source = f"{r['id']} {q['question']}"
        closed = long_date(q["closed_on"])
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(q["text"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of it"
            return measure(rule, title, "check the words", f"The answer picks {q['question']} of {closed}, {said}, and "
                                                           "that question does not hold those words.", source)
        return measure(rule, title, "proposed", f'{q["question"]} of {closed}: "{quote}".', source,
                       question=q["question"], quote=quote)

    def count_measure(r: dict) -> dict:
        today = st.settings.company_today.isoformat()
        recent = [q for q in r["questions"] if days_between(q["closed_on"], today) <= GAP_DAYS]
        of = f"{len(recent)} of the {plural(len(r['questions']), 'question')}"
        if len(recent) >= GAP_QUESTIONS:
            return measure("IT-KG-3", "Three in 30 days", "calls for a page",
                           f"{of} were closed in the last {GAP_DAYS} days, and {GAP_QUESTIONS} or more call for a "
                           "how-to page.", r["id"], recent=len(recent))
        return measure("IT-KG-3", "Three in 30 days", "too few",
                       f"{of} were closed in the last {GAP_DAYS} days, fewer than the {GAP_QUESTIONS} that call for a "
                       "how-to page.", r["id"], recent=len(recent))

    def page_measure(r: dict) -> dict:
        page = d().get("sd_howto", {}).get(r["same_topic_page_id"] or "")
        if page is None:
            return measure("IT-KG-4", "No page on the topic", "no page",
                           "The gap names no how-to page on the same topic.", r["id"])
        return measure("IT-KG-4", "No page on the topic", "page exists",
                       f"The gap names {page['id']}, {page['title']}, as a how-to page on the same topic.",
                       page["id"], page=page["id"])

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(r, item, picks) for item in ITEMS] + [count_measure(r), page_measure(r)]
        facts = [("topic", r["topic"]), ("found by the gap scan", long_date(r["found_on"])),
                 ("questions", str(len(r["questions"])))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system writes no page and changes none: the knowledge manager decides.")}

    @reg(app, "get", "/knowledge-gaps/rules", "get_gap_rules", "Get the knowledge gap rules",
         "Read the gap rules IT-KG-1 to IT-KG-4, each with its id, title and words. It judges no gap.")
    def get_gap_rules():
        return listing(list(d().get("sd_gap_rules", {}).values()), sentence="The gap rules are IT-KG-1 to IT-KG-4.")

    gid_p = Path(..., description="The knowledge gap's id, for example KGR-4901.")

    @reg(app, "get", "/knowledge-gaps/{gap_id}/gap-question", "get_gap_question",
         "Get the question of one knowledge gap",
         "Read one knowledge gap whose report is still to be drafted, in one call, with the question of its report. "
         "First the gap as held: its topic, the day the gap scan found it, the how-to page on the same topic if the "
         "analysts named one, and its questions, each with its number, the day it was closed and what was asked and "
         "answered. Then, under added_by_the_company: the day of the review and the question: the gap's id and topic, "
         "and two items (question, answer), each with what is asked and the closed list of the gap's questions by "
         "number, each with its words. The question names no person. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_gap_question(gap_id: str = gid_p):
        r = gap_or_404(gap_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/knowledge-gaps/{gap_id}/gap-review", "get_gap_review",
         "Get one knowledge gap with an answer measured",
         "Read one knowledge gap whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "question", "choice": "K1", "quote": "words of that question"}, ...]}, one pick '
         'for each of question and answer; "none" as the choice says none holds it. First the gap as held. Then, '
         "under added_by_the_company: the day of the review; the facts the reply opens with (topic, found by the gap "
         "scan, questions); and measures, one for each gap rule IT-KG-1 to IT-KG-4 in order, each with a standing in "
         "the words of the marks (proposed, check the words, not a choice, none fits, calls for a page, too few, no "
         "page, page exists), a sentence, a source and the facts. A pick is proposed only when it is one of the gap's "
         "questions and its words stand in that question. The 30 days are counted back from the day of the review. "
         "The read changes nothing. An answer that is not one JSON object with a list of picks answers 422. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_gap_review(gap_id: str = gid_p,
                       answer: str = Query(..., description='The answer as JSON text, for example {"picks": [{"item": '
                                                            '"question", "choice": "K1", "quote": "how to add a '
                                                            'shared calendar"}]}.')):
        return whole(gap_or_404(gap_id), answer)

    draft_operations(app, st, path="/knowledge-gaps/{gap_id}/report-drafts", id_name="gap_id",
                     id_example="KGR-4901", record_or_404=gap_or_404, field="report_drafts",
                     label="knowledge_gap_reports", what="knowledge gap report", list_op="list_gap_report_drafts",
                     save_op="save_gap_report_draft", for_whom="knowledge manager", marks=MARKS,
                     proposals=PROPOSALS, item_words="a gap rule", model_name="KnowledgeGapReport",
                     unchanged="The gap is unchanged; no page is written or changed, and no one is written to.")

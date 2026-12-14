"""Service desk, the knowledge article part: the article rules IT-KA-1 to IT-KA-5 and the article candidates whose
how-to page is still to be drafted.

Two reads serve Knowledge Article Draft. The question gives an article candidate's own words and the work notes of its
ticket, numbered, and asks for the symptom, the cause, the steps and the check, each to be picked as one work note.
The review takes the model's answer, one note or none for each part with the words of that note it rests on, and
measures each pick: one of the candidate's notes or not, and its words in that note or not. It says whether the help
pages already hold a page on the topic. Nothing here publishes a page, changes a page or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_servicedesk_articles import SET
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "no page", "page exists")
PROPOSALS = ("for the knowledge manager, a pick is missing or not one of the notes: write the article by hand",
             "for the knowledge manager, check the words a pick rests on, then the article",
             "for the knowledge manager, the help pages hold a page on the topic: decide whether that page is changed "
             "and no new one written",
             "for the knowledge manager, a part is not in the work notes: ask the technician, or leave it out",
             "for the knowledge manager, check the article and decide whether it is published")
DRAFTS = {"article_drafts": "knowledge_articles"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("symptom", "cause", "steps", "check")
RULE_OF = {"symptom": ("IT-KA-1", "Symptom", "what the person sees"), "cause": ("IT-KA-2", "Cause", "why it happens"),
           "steps": ("IT-KA-3", "Steps", "what the person does"),
           "check": ("IT-KA-4", "Check", "how the person can tell it worked")}
ASKS = {
    "symptom": "Which work note says what the person sees when it goes wrong? Where no note says it, answer none.",
    "cause": "Which work note says why it happens? Where no note says it, answer none.",
    "steps": "Which work note says what a person can do to put it right? Something only a technician can do, such as "
             "work on a server, is not a step for a how-to page. Where no note says it, answer none.",
    "check": "Which work note says how the person can tell it worked? Where no note says it, answer none.",
}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def candidate_or_404(ident: str) -> dict:
        cid = ident.strip().upper()
        r = d().get(SET, {}).get(cid)
        if r is None:
            raise not_found("article candidate", cid, "The service desk system holds no article candidate with that "
                                                      "id. Nothing else was looked up and nothing was saved.")
        return r

    def question_of(r: dict) -> dict:
        notes = [{"choice": n["note"], "means": n["text"]} for n in r["work_notes"]]
        return {"article_candidate": r["id"], "title": r["title"], "description": r["description"],
                "items": [{"item": i, "ask": ASKS[i], "choices": notes} for i in ITEMS]}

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
        notes = {n["note"]: n for n in r["work_notes"]}
        count = plural(len(notes), "work note")
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for {words}.", r["id"])
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for {words}, and one is "
                                                        "asked for.", r["id"])
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {count} says {words}.", r["id"])
        note = notes.get(raw.upper())
        if note is None:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                        f"{count} of {r['id']}.", r["id"])
        source = f"{r['id']} {note['note']}"
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(note["text"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the note"
            return measure(rule, title, "check the words", f"The answer picks {note['note']}, {said}, and that note "
                                                           "does not hold those words.", source)
        return measure(rule, title, "proposed", f'{note["note"]}: "{quote}".', source, note=note["note"], quote=quote)

    def page_measure(r: dict) -> dict:
        page = d().get("sd_howto", {}).get(r["same_topic_page_id"] or "")
        if page is None:
            return measure("IT-KA-5", "No page on the topic", "no page",
                           "The candidate names no how-to page on the same topic.", r["id"])
        return measure("IT-KA-5", "No page on the topic", "page exists",
                       f"The candidate names {page['id']}, {page['title']}, as a how-to page on the same topic.",
                       page["id"], page=page["id"])

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(r, item, picks) for item in ITEMS] + [page_measure(r)]
        facts = [("title", r["title"]), ("put forward by", named(d(), r["put_forward_by"])),
                 ("put forward", long_time(r["put_forward_at"])), ("work notes", str(len(r["work_notes"])))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system publishes no page and changes none: the knowledge manager decides.")}

    @reg(app, "get", "/article-candidates/rules", "get_article_rules", "Get the article rules",
         "Read the article rules IT-KA-1 to IT-KA-5, each with its id, title and words. It judges no candidate.")
    def get_article_rules():
        return listing(list(d().get("sd_article_rules", {}).values()),
                       sentence="The article rules are IT-KA-1 to IT-KA-5.")

    cid_p = Path(..., description="The article candidate's id, for example KBD-4701.")

    @reg(app, "get", "/article-candidates/{candidate_id}/article-question", "get_article_question",
         "Get the article question of one article candidate",
         "Read one article candidate whose how-to page is still to be drafted, in one call, with the question of its "
         "article. First the candidate as held: its title and what the ticket said, who put it forward and when, the "
         "how-to page on the same topic if the technician named one, and the work notes of its ticket, each with its "
         "number and words. Then, under added_by_the_company: the day of the review and the question: the candidate's "
         "id, title and description, and four items (symptom, cause, steps, check), each with what is asked and the "
         "closed list of the work notes by number, each with its words. The question names no person. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_article_question(candidate_id: str = cid_p):
        r = candidate_or_404(candidate_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/article-candidates/{candidate_id}/article-review", "get_article_review",
         "Get one article candidate with an article answer measured",
         "Read one article candidate whole, in one call, with an answer to its article question measured. The answer "
         'is one JSON object, {"picks": [{"item": "steps", "choice": "N3", "quote": "words of that note"}, ...]}, one '
         'pick for each of symptom, cause, steps and check; "none" as the choice says no note says it. First the '
         "candidate as held. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(title, put forward by, put forward, work notes); and measures, one for each article rule IT-KA-1 to IT-KA-5 "
         "in order, each with a standing in the words of the marks (proposed, check the words, not a choice, none "
         "fits, no page, page exists), a sentence, a source and the facts. A pick is proposed only when it is one of "
         "the candidate's work notes and its words stand in that note. The page on the same topic is the one the "
         "candidate names, read from the help pages. The read changes nothing. An answer that is not one JSON object "
         "with a list of picks answers 422. An id the system does not hold answers 404 with the id written out.")
    def get_article_review(candidate_id: str = cid_p,
                           answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                '[{"item": "steps", "choice": "N3", "quote": "open it '
                                                                'again"}]}.')):
        return whole(candidate_or_404(candidate_id), answer)

    draft_operations(app, st, path="/article-candidates/{candidate_id}/article-drafts", id_name="candidate_id",
                     id_example="KBD-4701", record_or_404=candidate_or_404, field="article_drafts",
                     label="knowledge_articles", what="knowledge article", list_op="list_article_drafts",
                     save_op="save_article_draft", for_whom="knowledge manager", marks=MARKS,
                     proposals=PROPOSALS, item_words="an article rule", model_name="KnowledgeArticle",
                     unchanged="The candidate is unchanged; no page is published or changed, and no one is written to.")

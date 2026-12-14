"""Service desk, the incident review part: the review rules IT-PR-1 to IT-PR-4 and the post-incident reviews still to
be written.

Two reads serve Post-Incident Review Draft. The question gives a review's own words and the notes of its review
meeting, numbered, and asks for what went well, what went badly and the action, each to be picked as one note. The
review read takes the model's answer, one note or none for each part with the words of that note it rests on, and
measures each pick: one of the review's notes or not, its words in that note or not, and whether those words name a
person, which a review does not. It works out whether the review is within 5 working days of the day the incident was
resolved. Nothing here writes the review, approves it or sends it to anyone.
"""

import ast
import json
import re

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, working_days_after
from ..seed_register import name_of
from ..seed_servicedesk_incidentreviews import REVIEW_WORKING_DAYS, SET
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "names a person", "check the words", "not a choice", "none fits", "met", "missed")
PROPOSALS = ("for the major incident manager, a pick is missing or not one of the notes: write the review by hand",
             "for the major incident manager, a pick rests on words that name a person: write that part without the "
             "name",
             "for the major incident manager, check the words a pick rests on, then the review",
             "for the major incident manager, a part is not in the meeting notes: ask the people who were at the "
             "meeting",
             "for the major incident manager, the review is past its 5 working days: finish it and note the reason",
             "for the major incident manager, check the review and send it to the people affected")
DRAFTS = {"review_drafts": "post_incident_reviews"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("strength", "weakness", "action")
RULE_OF = {"strength": ("IT-PR-1", "What went well", "what went well"),
           "weakness": ("IT-PR-2", "What went badly", "what went badly"),
           "action": ("IT-PR-3", "Action", "what is to be done")}
ASKS = {
    "strength": "Which meeting note says what went well in the response to the incident? Where no note says it, answer "
                "none.",
    "weakness": "Which meeting note says what went badly in the response to the incident? Where no note says it, "
                "answer none.",
    "action": "Which meeting note says what is to be done so that it goes better: something to change, write or test? "
              "Where no note says it, answer none.",
}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get(SET, {}).get(rid)
        if r is None:
            raise not_found("post-incident review", rid, "The service desk system holds no post-incident review with "
                                                         "that id. Nothing else was looked up and nothing was saved.")
        return r

    def question_of(r: dict) -> dict:
        notes = [{"choice": n["note"], "means": n["text"]} for n in r["meeting_notes"]]
        return {"review": r["id"], "title": r["title"], "description": r["description"],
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

    def names_a_person(note: dict, quote: str) -> bool:
        words = set(re.findall(r"[a-z']+", quote.lower()))
        for emp in note["names"]:
            if words & set(re.findall(r"[a-z']+", (name_of(d(), emp) or "").lower())):
                return True
        return False

    def pick_measure(r: dict, item: str, picks: list) -> dict:
        rule, title, words = RULE_OF[item]
        notes = {n["note"]: n for n in r["meeting_notes"]}
        count = plural(len(notes), "meeting note")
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
            said = "from words that note does not hold" if quote else "with no words of the note"
            return measure(rule, title, "check the words", f"The answer picks {note['note']}, {said}.", source)
        if names_a_person(note, quote):
            return measure(rule, title, "names a person", f"The answer picks {note['note']}, and the words it rests on "
                                                          "name a person. A review names no person, so the words are "
                                                          "not given here.", source)
        return measure(rule, title, "proposed", f'{note["note"]}: "{quote}".', source, note=note["note"], quote=quote)

    def days_measure(r: dict) -> dict:
        today = st.settings.company_today.isoformat()
        used = working_days_after(r["resolved_at"], today)
        resolved = long_date(r["resolved_at"][:10])
        if used <= REVIEW_WORKING_DAYS:
            return measure("IT-PR-4", "Within 5 working days", "met",
                           f"The incident was resolved on {resolved}, and the day of the review is "
                           f"{plural(used, 'working day')} after it, within the {REVIEW_WORKING_DAYS} working days.",
                           r["id"], working_days=used)
        return measure("IT-PR-4", "Within 5 working days", "missed",
                       f"The incident was resolved on {resolved}, and the day of the review is "
                       f"{plural(used, 'working day')} after it, {plural(used - REVIEW_WORKING_DAYS, 'working day')} "
                       f"past the {REVIEW_WORKING_DAYS} working days.", r["id"], working_days=used)

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(r, item, picks) for item in ITEMS] + [days_measure(r)]
        facts = [("major incident", r["title"]), ("priority", r["priority"]),
                 ("resolved", long_time(r["resolved_at"])), ("meeting notes", str(len(r["meeting_notes"])))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system writes no review, approves none and sends none: the major incident manager "
                          "decides.")}

    @reg(app, "get", "/incident-reviews/rules", "get_incident_review_rules", "Get the incident review rules",
         "Read the incident review rules IT-PR-1 to IT-PR-4, each with its id, title and words. It judges no review.")
    def get_incident_review_rules():
        return listing(list(d().get("sd_incident_review_rules", {}).values()),
                       sentence="The incident review rules are IT-PR-1 to IT-PR-4.")

    rid_p = Path(..., description="The post-incident review's id, for example PIR-4201.")

    @reg(app, "get", "/incident-reviews/{review_id}/review-question", "get_incident_review_question",
         "Get the question of one post-incident review",
         "Read one post-incident review that is still to be written, in one call, with the question of its review. "
         "First the review as held: the major incident's title and what happened, when it was resolved, and the notes "
         "of the review meeting, each with its number, its words and the people it names. Then, under "
         "added_by_the_company: the day of the review and the question: the review's id, title and description, and "
         "three items (strength, weakness, action), each with what is asked and the closed list of the meeting notes "
         "by number, each with its words. The read changes nothing. An id the system does not hold answers 404 with "
         "the id written out.")
    def get_incident_review_question(review_id: str = rid_p):
        r = review_or_404(review_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/incident-reviews/{review_id}/review", "get_incident_review",
         "Get one post-incident review with an answer measured",
         "Read one post-incident review whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "strength", "choice": "V1", "quote": "words of that note"}, ...]}, one pick '
         'for each of strength, weakness and action; "none" as the choice says no note says it. First the review as '
         "held. Then, under added_by_the_company: the day of the review; the facts the reply opens with (major "
         "incident, priority, resolved, meeting notes); and measures, one for each review "
         "rule IT-PR-1 to IT-PR-4 in order, each with a standing in the words of the marks (proposed, names a person, "
         "check the words, not a choice, none fits, met, missed), a sentence, a source and the facts. A pick is "
         "proposed only when it is one of the review's notes, its words stand in that note and they name no person "
         "the note names. Working days are counted from the day after the incident was resolved to the day of the "
         "review. The read changes nothing. An answer that is not one JSON object with a list of picks answers 422. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_incident_review(review_id: str = rid_p,
                            answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                 '[{"item": "action", "choice": "V3", "quote": "test '
                                                                 'it every quarter"}]}.')):
        return whole(review_or_404(review_id), answer)

    draft_operations(app, st, path="/incident-reviews/{review_id}/drafts", id_name="review_id",
                     id_example="PIR-4201", record_or_404=review_or_404, field="review_drafts",
                     label="post_incident_reviews", what="post-incident review", list_op="list_incident_review_drafts",
                     save_op="save_incident_review_draft", for_whom="major incident manager", marks=MARKS,
                     proposals=PROPOSALS, item_words="a review rule", model_name="PostIncidentReview",
                     unchanged="The review is unchanged; it is not written, not approved and not sent, and no one is "
                               "written to.")

"""Security assurance, the questionnaire part: the questionnaire rules SE-QQ-1 to SE-QQ-4, the approved answers with
their sources, and the customer questionnaires.

Two reads serve Customer Security Questionnaire Draft. The question gives a customer's questionnaire, one question in
each of four areas in the customer's words, with the approved answers of each area as the closed list a model picks
from. The review takes the model's answer, one pick for each area with the words of the customer's question it rests on,
and measures each pick: on the list or not, its words in the question or not, and its source current or not. It drafts
each answer word for word, with its source. Nothing here sends an answer to a customer or approves one.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_assurance import SET as POLICIES
from ..seed_assurance_questionnaires import AREAS, REVIEW_DAYS
from ..seed_common import days_between, long_date
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("not a choice", "check the words", "no approved source", "source out of date", "answer drafted")
PROPOSALS = (
    "for the security assurance lead, a pick is missing or not on its list: answer that question by hand",
    "for the security assurance lead, check the words a pick rests on, then approve or change the answers",
    "for the security assurance lead, write and approve an answer for each question with no approved source before the "
    "questionnaire is returned",
    "for the security assurance lead, renew the out-of-date source or answer that question by hand before the "
    "questionnaire is returned",
    "for the security assurance lead, approve the drafted answers for return to the customer")
DRAFTS = {"answer_drafts": "questionnaire_answers"}
NONE = "none"
LONGEST_QUOTE = 200
RULE_OF = {a: f"SE-QQ-{i}" for i, a in enumerate(AREAS, start=1)}


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .?\"'")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def questionnaire_or_404(ident: str) -> dict:
        qid = ident.strip().upper()
        r = d().get("sa_questionnaires", {}).get(qid)
        if r is None:
            raise not_found("questionnaire", qid, "Security assurance holds no questionnaire with that id. Nothing else "
                                                  "was looked up and nothing was saved.")
        return r

    def answers_of(area: str) -> list:
        return sorted((a for a in d().get("sa_approved_answers", {}).values() if a["area"] == area),
                      key=lambda a: a["id"])

    def asked(q: dict, area: str) -> str:
        return next(x["question"] for x in q["questions"] if x["area"] == area)

    def question_of(q: dict) -> dict:
        items = []
        for area in AREAS:
            items.append({"item": area,
                          "ask": f'Which approved answer answers the customer\'s {area} question: "{asked(q, area)}"? '
                                 "Pick the one approved answer that answers what the question asks. Where no approved "
                                 "answer does, answer none.",
                          "choices": [{"choice": a["id"], "means": a["answer"]} for a in answers_of(area)]})
        return {"questionnaire": q["id"], "items": items}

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

    def source_of(a: dict) -> tuple[bool, str]:
        """Whether the approved answer's source is current, and the words that say what it is."""
        src = a["source_id"]
        cert = d().get("sa_certificates", {}).get(src)
        if cert:
            ok = cert["valid_to"] >= today()
            gap = days_between(today(), cert["valid_to"]) if ok else days_between(cert["valid_to"], today())
            when = (f"valid to {long_date(cert['valid_to'])}, {plural(gap, 'day')} from the day of the review" if ok
                    else f"valid to {long_date(cert['valid_to'])}, {plural(gap, 'day')} before the day of the review")
            return ok, f"{cert['id']} {cert['name']}, {when}"
        pol = d()[POLICIES][src]
        reviews = sorted((r for r in d().get("sa_policy_reviews", {}).values() if r["policy_id"] == src),
                         key=lambda r: r["reviewed_on"])
        if not reviews:
            return False, f"{pol['id']} {pol['title']}, section {a['section']}, with no review on record"
        r = reviews[-1]
        age = days_between(r["reviewed_on"], today())
        edge = f", exactly the {REVIEW_DAYS} days that still count" if age == REVIEW_DAYS else \
            (f", more than {REVIEW_DAYS}" if age > REVIEW_DAYS else "")
        return age <= REVIEW_DAYS, (f"{pol['id']} {pol['title']}, section {a['section']}, version {r['version']}, "
                                    f"reviewed {long_date(r['reviewed_on'])}, {plural(age, 'day')} before{edge}")

    def area_measure(q: dict, area: str, picks: list) -> dict:
        rule, title = RULE_OF[area], area[0].upper() + area[1:]
        question = asked(q, area)
        said = f'Question: "{question}"'
        mine = [p for p in picks if _text(p.get("item")) == area]
        if not mine:
            return measure(rule, title, "not a choice", f"{said} The answer gives no pick for {area}.", q["id"])
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"{said} The answer gives {len(mine)} picks for {area}, and one "
                                                        "is asked for.", q["id"])
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {a["id"].lower(): a for a in answers_of(area)}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "no approved source", f"{said} None of the {n} approved answers for {area} "
                                                              "answers it, by the answer given: no answer is drafted.",
                           q["id"])
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'{said} The answer picks "{raw[:60]}", which is not one of the '
                                                        f"{n} approved answers for {area}.", q["id"], picked=raw[:60])
        a = listed[_text(raw)]
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(question):
            shown = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the question"
            return measure(rule, title, "check the words", f"{said} The answer picks {a['id']}, {shown}, and the "
                                                           "question does not hold those words.", a["id"],
                           picked=a["id"])
        current, source = source_of(a)
        if not current:
            return measure(rule, title, "source out of date",
                           f"{said} The approved answer {a['id']} rests on {source}, which is not current: no answer "
                           "is drafted.", f"{a['id']}; {a['source_id']}", picked=a["id"])
        return measure(rule, title, "answer drafted",
                       f'{said} Answer, from {a["id"]} word for word: "{a["answer"]}" Source: {source}.',
                       f"{a['id']}; {a['source_id']}", picked=a["id"], quote=quote)

    def whole(q: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [area_measure(q, area, picks) for area in AREAS]
        facts = [("customer", q["customer"]), ("received on", long_date(q["received_on"])),
                 ("due on", long_date(q["due_on"])), ("questions", str(len(q["questions"]))), ("status", q["status"])]
        return {**received_only(q, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system approves no answer and sends nothing to the customer: the security assurance "
                          "lead decides.")}

    @reg(app, "get", "/questionnaires/rules", "get_questionnaire_rules", "Get the questionnaire rules",
         "Read the questionnaire rules SE-QQ-1 to SE-QQ-4, each with its id, title and words, with the days within which "
         "a policy review is current. It drafts no answer.")
    def get_questionnaire_rules():
        return listing(list(d().get("sa_questionnaire_rules", {}).values()), review_days=REVIEW_DAYS,
                       sentence="The questionnaire rules are SE-QQ-1 to SE-QQ-4: a policy reviewed in the 365 days "
                                "before is current.")

    qid_p = Path(..., description="The questionnaire's id, for example SEQN-401.")

    @reg(app, "get", "/questionnaires/{questionnaire_id}/question", "get_questionnaire_question",
         "Get the answer question of one customer questionnaire",
         "Read one customer's security questionnaire, in one call, with the question of its answers. First the "
         "questionnaire as received: the customer, when it came, when it is due, and its four questions by area in the "
         "customer's words. Then, under added_by_the_company: the day of the review and the question: four items "
         "(access control, encryption, incident response, certification), each with the customer's question in what "
         "is asked and the approved answers of that area as its closed list of choices, each by its id with the "
         "answer's words. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_questionnaire_question(questionnaire_id: str = qid_p):
        q = questionnaire_or_404(questionnaire_id)
        return {**received_only(q, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(q)}}

    @reg(app, "get", "/questionnaires/{questionnaire_id}/review", "get_questionnaire_review",
         "Get one customer questionnaire with an answer measured",
         "Read one customer questionnaire whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "access control", "choice": "SEAN-101", "quote": "words of the customer\'s '
         'question"}, ...]}, one pick for each area; "none" as the choice says no approved answer answers it. First the '
         "questionnaire as received. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (customer, received on, due on, questions, status); and measures, one for each rule SE-QQ-1 to SE-QQ-4 "
         "in order, each with a standing in the words of the marks (not a choice, check the words, no approved source, "
         "source out of date, answer drafted), a sentence with the customer's question and, where drafted, the approved "
         "answer word for word with its source, a source and the facts. A policy reviewed exactly 365 days before is "
         "current. The read changes nothing. An answer that is not one JSON object with a list of picks answers 422; an "
         "id the system does not hold answers 404 with the id written out.")
    def get_questionnaire_review(questionnaire_id: str = qid_p,
                                 answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                      '[{"item": "access control", "choice": '
                                                                      '"SEAN-101", "quote": "multi-factor '
                                                                      'authentication"}]}.')):
        return whole(questionnaire_or_404(questionnaire_id), answer)

    draft_operations(app, st, path="/questionnaires/{questionnaire_id}/answer-drafts", id_name="questionnaire_id",
                     id_example="SEQN-401", record_or_404=questionnaire_or_404, field="answer_drafts",
                     label="questionnaire_answers", what="questionnaire answer set",
                     list_op="list_questionnaire_answer_sets", save_op="save_questionnaire_answer_set",
                     for_whom="security assurance lead", marks=MARKS, proposals=PROPOSALS, item_words="an area",
                     model_name="QuestionnaireAnswerSet",
                     unchanged="The questionnaire is unchanged; no answer is approved and nothing is sent to the "
                               "customer.")

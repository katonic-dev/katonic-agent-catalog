"""Reporting and metrics system, the triage part: the triage rules DT-AT-1 to DT-AT-5, the fixed list of request types
and the requests of the analytics queue.

Two reads serve Analytics Request Triage. The question gives a request's words with two closed lists a model picks
from: the request types and the dashboards of the inventory. The review takes the model's answer, one pick for each list
with the words of the request it rests on, and measures each pick: on the list or not, and its words in the request or
not. It gives the tables the picked dashboard reads, each certified or not, and the size of the type. Nothing here
assigns or declines a request.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_reporting_triage import TYPES, WORDS_RULE
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "no report", "certified", "not certified",
         "to scope", "sized", "not sized")
PROPOSALS = ("for the analytics lead, a pick is missing or not on its list: triage the request by hand",
             "for the analytics lead, no request type fits: triage the request by hand",
             "for the analytics lead, check the words a pick rests on, then assign or decline the request",
             "for the analytics lead, weigh the tables not certified, then assign or decline the request",
             "for the analytics lead, scope the data needed, then assign or decline the request",
             "for the analytics lead, assign or decline the request")
DRAFTS = {"triage_drafts": "triage_notes"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("request type", "existing report")
RULE_OF = {"request type": "DT-AT-1", "existing report": "DT-AT-2"}
TITLE_OF = {"request type": "Request type", "existing report": "Existing report"}


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'?")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get("rp_requests", {}).get(rid)
        if r is None:
            raise not_found("analytics request", rid, "The reporting and metrics system holds no analytics request with "
                                                      "that id. Nothing else was looked up and nothing was saved.")
        return r

    def choices() -> dict:
        return {
            "request type": [{"choice": t, "means": m} for t, m, _ in TYPES],
            "existing report": [{"choice": b["id"], "means": f"{b['name']}, which reads {join(b['reads'])}."}
                                for b in d().get("rp_dashboards", {}).values()],
        }

    def question_of(r: dict) -> dict:
        asks = {
            "request type": "What type of request is it? Pick the one type the request's words say. Where no type "
                            "fits, answer none.",
            "existing report": "Which dashboard of the inventory may already answer the request? Pick the one the "
                               "request's words point to. Where none does, answer none.",
        }
        lists = choices()
        return {"request": r["id"], "words": r["words"],
                "items": [{"item": i, "ask": asks[i], "choices": lists[i]} for i in ITEMS]}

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

    def pick_measure(r: dict, item: str, picks: list) -> tuple:
        rule, title = RULE_OF[item], TITLE_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", r["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", r["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices()[item]}
        n = len(listed)
        if _text(raw) == NONE:
            if item == "existing report":
                return measure(rule, title, "no report", f"The answer says that none of the {n} dashboards of the "
                                                         "inventory answers the request.", r["id"]), None
            return measure(rule, title, "none fits", f"The answer says that none of the {n} request types fits the "
                                                     "request.", r["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for the {item}.", r["id"], picked=raw[:60]), None
        choice = listed[_text(raw)]["choice"]
        if item == "existing report":
            b = d()["rp_dashboards"][choice]
            words = f"{b['id']} {b['name']}"
        else:
            words = f"a {choice}"
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(r["words"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the request"
            return measure(rule, title, "check the words", f"The answer picks {words}, {said}, and the request does "
                                                           "not hold those words.", r["id"], picked=choice), None
        lead = words[0].upper() + words[1:]
        return measure(rule, title, "proposed", f'{lead}, from the words "{quote}".', r["id"], picked=choice,
                       quote=quote), choice

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        type_row, kind = pick_measure(r, "request type", picks)
        report_row, board = pick_measure(r, "existing report", picks)
        rows = [type_row, report_row]
        if board:
            b = d()["rp_dashboards"][board]
            tables = [d()["ca_tables"][t] for t in b["reads"] if t in d().get("ca_tables", {})]
            parts = [f"{t['id']} {t['name']}, {'certified' if t['certified'] else 'not certified'}" for t in tables]
            loose = [t["id"] for t in tables if not t["certified"]]
            rows.append(measure("DT-AT-3", "Data needed", "not certified" if loose else "certified",
                                f"{b['id']} reads " + "; ".join(parts) + "."
                                + (f" Not certified: {join(loose)}." if loose else " Every table is certified."),
                                b["id"]))
        else:
            rows.append(measure("DT-AT-3", "Data needed", "to scope",
                                "No dashboard is proposed, so the data the request needs is to scope.", r["id"]))
        if kind:
            size = next(s for t, _, s in TYPES if t == kind)
            tail = f", or less if {board} already answers it" if board else ""
            rows.append(measure("DT-AT-4", "Size", "sized", f"A {kind} is sized at {size}{tail}.", "request types"))
        else:
            rows.append(measure("DT-AT-4", "Size", "not sized", "No request type is proposed, so the request is not "
                                                                "sized.", "request types"))
        facts = [("request", r["id"]), ("asked by", named(d(), r["asked_by"])), ("asked", long_time(r["asked_at"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system assigns and declines nothing: the analytics lead decides.")}

    @reg(app, "get", "/analytics-requests/rules", "get_triage_rules", "Get the rules of an analytics request triage",
         "Read the triage rules DT-AT-1 to DT-AT-5, each with its id, title and words, the rule on the words a pick "
         "rests on, and the request types with the size of each. It judges no request.")
    def get_triage_rules():
        return listing(list(d().get("rp_triage_rules", {}).values()), words_rule=WORDS_RULE,
                       request_types=[{"type": t, "means": m, "size": s} for t, m, s in TYPES],
                       sentence="The triage rules are DT-AT-1 to DT-AT-5.")

    rid_p = Path(..., description="The analytics request's id, for example DTRQ-501.")

    @reg(app, "get", "/analytics-requests/{analytics_request_id}/triage-question", "get_triage_question",
         "Get the triage question of one analytics request",
         "Read one analytics request, in one call, with the question a model picks from. First the request as it "
         "arrived: who asked, its words, when and its status. Then, under added_by_the_company: the day of the review "
         "and the question: the request's id and words, and two items (request type, existing report), each with what "
         "is asked and its closed list of choices. The question names no person. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_triage_question(analytics_request_id: str = rid_p):
        r = request_or_404(analytics_request_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/analytics-requests/{analytics_request_id}/triage-review", "get_triage_review",
         "Get one analytics request with an answer measured",
         "Read one analytics request whole, in one call, with an answer to its triage question measured. The answer is "
         'one JSON object, {"picks": [{"item": "request type", "choice": "data extract", "quote": "words of the '
         'request"}, ...]}, one pick for each of request type and existing report; "none" as the choice says no choice '
         "fits. First the request as it arrived. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (request, asked by, asked, status); and measures, one for each rule DT-AT-1 to DT-AT-4 in "
         "order, each with a standing in the words of the marks (proposed, check the words, not a choice, none fits, no "
         "report, certified, not certified, to scope, sized, not sized), a sentence and a source. A pick is proposed "
         "only when its choice is on the list and its words stand in the request. The read assigns nothing. An answer "
         "that is not one JSON object with a list of picks answers 422. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_triage_review(analytics_request_id: str = rid_p,
                          answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                               '[{"item": "request type", "choice": "data extract", '
                                                               '"quote": "an extract"}]}.')):
        return whole(request_or_404(analytics_request_id), answer)

    draft_operations(app, st, path="/analytics-requests/{analytics_request_id}/triage-notes",
                     id_name="analytics_request_id", id_example="DTRQ-501", record_or_404=request_or_404,
                     field="triage_drafts", label="triage_notes", what="triage note", list_op="list_triage_notes",
                     save_op="save_triage_note", for_whom="analytics lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a triage rule", model_name="TriageNote",
                     unchanged="The request is unchanged and still awaits the analytics lead; nothing is assigned.")

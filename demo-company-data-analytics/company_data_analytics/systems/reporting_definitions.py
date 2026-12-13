"""Reporting and metrics system, the definitions part: the metric definition rules DT-MD-1 to DT-MD-7 and the metric
definition requests.

Two reads serve Metric Definition Draft. The question gives a request's words, its source SQL and its BI calculations,
with two closed lists a model picks from: the glossary's terms and the expressions found in the SQL and the
calculations. The review takes the model's answer, one pick for each list with the words it rests on, and measures
each pick: on the list or not, and its words in the request, the SQL or a calculation or not. It checks the formula
against the SQL and every calculation, and gives the grain and filters of the SQL, the owner and a description from the
glossary. Nothing here publishes or certifies a metric.
"""

import ast
import json
import re

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_reporting_definitions import WORDS_RULE
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "matches", "differs", "not in the SQL",
         "not checked", "on file", "blank")
PROPOSALS = ("for the metric owner, a pick is missing or not on its list: define the metric by hand",
             "for the metric owner, no choice fits a part: define that part by hand",
             "for the metric owner, the formula picked is not in the source SQL: settle the formula before anything is "
             "approved",
             "for the metric owner, a BI calculation works the metric out differently: settle which is right before "
             "approving",
             "for the metric owner, check the words a pick rests on, then approve or change the definition",
             "for the metric owner, the owner field is blank: name an owner before the definition is approved",
             "for the metric owner, approve or change the definition; it is not published or certified")
DRAFTS = {"definition_drafts": "metric_definitions"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("business term", "formula")
RULE_OF = {"business term": "DT-MD-1", "formula": "DT-MD-2"}
TITLE_OF = {"business term": "Business term", "formula": "Formula"}
AS_ = re.compile(r"\s+AS\s+\w+", re.I)


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def _expr(value) -> str:
    """An expression as code compares it: no spaces, lower case."""
    return re.sub(r"\s+", "", str(value or "")).lower()


def sql_expressions(sql: str) -> list:
    """The aggregate expressions of the SELECT list, in order, without their names."""
    select = re.split(r"\bFROM\b", sql, 1, flags=re.I)[0]
    select = re.sub(r"^\s*SELECT\s+", "", select, flags=re.I)
    parts, depth, cur = [], 0, ""
    for ch in select:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [AS_.sub("", p).strip() for p in parts if "(" in p]


def clause(sql: str, word: str, until: tuple) -> str:
    m = re.search(rf"\b{word}\b\s+(.*?)(?=\b(?:{'|'.join(until)})\b|$)", sql, re.I | re.S)
    return " ".join(m.group(1).split()) if m else ""


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get("rp_definition_requests", {}).get(rid)
        if r is None:
            raise not_found("metric definition request", rid, "The reporting and metrics system holds no metric "
                                                              "definition request with that id. Nothing else was looked "
                                                              "up and nothing was saved.")
        return r

    def formulas(r: dict) -> list:
        seen, out = set(), []
        for e in sql_expressions(r["sql"]) + [c["expression"] for c in r["calculations"]]:
            if _expr(e) not in seen:
                seen.add(_expr(e))
                out.append(e)
        return out

    def choices(r: dict) -> dict:
        return {
            "business term": [{"choice": g["id"], "means": f"{g['name']}: {g['means']}"}
                              for g in d().get("ca_glossary", {}).values()],
            "formula": [{"choice": e, "means": "An expression found in the source SQL or a BI calculation."}
                        for e in formulas(r)],
        }

    def question_of(r: dict) -> dict:
        asks = {
            "business term": "Which term of the business glossary does the metric measure? Pick the one term the "
                             "words, the SQL or the calculations name. Where no term fits, answer none.",
            "formula": "Which expression works the metric out? Pick the one the words describe. Where none does, "
                       "answer none.",
        }
        lists = choices(r)
        return {"request": r["id"], "metric": r["metric"], "words": r["words"], "sql": r["sql"],
                "calculations": [c["expression"] for c in r["calculations"]],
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
        key = _expr if item == "formula" else _text
        listed = {key(c["choice"]): c for c in choices(r)[item]}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {n} choices for the {item} "
                                                     "fits the metric.", r["id"]), None
        if key(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:80]}", which is not one of the {n} '
                                                        f"choices for the {item}.", r["id"], picked=raw[:80]), None
        choice = listed[key(raw)]["choice"]
        if item == "business term":
            g = d()["ca_glossary"][choice]
            words = f"{g['id']} {g['name']}"
        else:
            words = choice
        whole = _text(" ".join([r["words"], r["sql"]] + [c["expression"] for c in r["calculations"]]))
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in whole:
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the request"
            return measure(rule, title, "check the words", f"The answer picks {words}, {said}, and neither the request, "
                                                           "the SQL nor a calculation holds those words.", r["id"],
                           picked=choice), None
        return measure(rule, title, "proposed", f'{words}, from the words "{quote}".', r["id"], picked=choice,
                       quote=quote), choice

    def agreement(r: dict, formula) -> dict:
        if not formula:
            return measure("DT-MD-3", "Source agreement", "not checked",
                           "No formula is proposed, so it is not checked against the SQL.", r["id"])
        in_sql = _expr(formula) in [_expr(e) for e in sql_expressions(r["sql"])]
        other = [c for c in r["calculations"] if _expr(c["expression"]) != _expr(formula)]
        if not in_sql:
            return measure("DT-MD-3", "Source agreement", "not in the SQL",
                           f"The source SQL does not hold {formula}; only a BI calculation does.", r["id"])
        if other:
            return measure("DT-MD-3", "Source agreement", "differs",
                           f"The source SQL holds {formula}, and "
                           + join(f"{c['dashboard_id']} works it out as {c['expression']}" for c in other) + ".",
                           join(c["dashboard_id"] for c in other))
        boards = join(c["dashboard_id"] for c in r["calculations"])
        return measure("DT-MD-3", "Source agreement", "matches",
                       f"The source SQL holds {formula}, and {boards} {'uses' if len(r['calculations']) == 1 else 'use'} "
                       f"it too.", r["id"])

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        term_row, term = pick_measure(r, "business term", picks)
        formula_row, formula = pick_measure(r, "formula", picks)
        rows = [term_row, formula_row, agreement(r, formula)]
        group = clause(r["sql"], "GROUP BY", ("ORDER", "HAVING"))
        where = clause(r["sql"], "WHERE", ("GROUP", "ORDER", "HAVING"))
        cols = [c.strip() for c in group.split(",") if c.strip()]
        grain = ("One row per " + join(cols)) if cols else "One figure over the whole table"
        table = clause(r["sql"], "FROM", ("WHERE", "GROUP", "ORDER"))
        rows.append(measure("DT-MD-4", "Grain and filters", "on file",
                            f"{grain}, from {table}; " + (f"filtered on {where}." if where else "no filter."), r["id"]))
        if r["owner_id"]:
            rows.append(measure("DT-MD-5", "Owner", "on file", f"{named(d(), r['owner_id'])}.", r["id"]))
        else:
            rows.append(measure("DT-MD-5", "Owner", "blank", "The request names no owner.", r["id"]))
        if term:
            g = d()["ca_glossary"][term]
            rows.append(measure("DT-MD-6", "Description", "on file", f"{r['metric']} measures {g['name'].lower()}: "
                                                                     f"{g['means']}", term))
        else:
            rows.append(measure("DT-MD-6", "Description", "blank", "No term is proposed, so the glossary gives no "
                                                                   "description.", r["id"]))
        facts = [("request", r["id"]), ("metric", r["metric"]),
                 ("shown on", join(c["dashboard_id"] for c in r["calculations"])),
                 ("opened", long_time(r["opened_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system publishes and certifies no metric: the metric owner decides.")}

    @reg(app, "get", "/metric-definition-requests/rules", "get_metric_definition_rules",
         "Get the rules of a metric definition",
         "Read the metric definition rules DT-MD-1 to DT-MD-7, each with its id, title and words, the rule on the words "
         "a pick rests on, and the glossary. It judges no request.")
    def get_metric_definition_rules():
        return listing(list(d().get("rp_definition_rules", {}).values()), words_rule=WORDS_RULE,
                       glossary=list(d().get("ca_glossary", {}).values()),
                       sentence="The metric definition rules are DT-MD-1 to DT-MD-7.")

    rid_p = Path(..., description="The metric definition request's id, for example DTMQ-601.")

    @reg(app, "get", "/metric-definition-requests/{definition_request_id}/definition-question",
         "get_metric_definition_question", "Get the definition question of one metric definition request",
         "Read one metric definition request, in one call, with the question a model picks from. First the request as "
         "opened: the metric, its owner (null where none), the requester's words, the source SQL, the BI calculations, "
         "when and its status. Then, under added_by_the_company: the day of the review and the question: the request's "
         "id, the metric, the words, the SQL and the calculations, and two items (business term, formula), each with "
         "what is asked and its closed list of choices. The question names no person. The read changes nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_metric_definition_question(definition_request_id: str = rid_p):
        r = request_or_404(definition_request_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/metric-definition-requests/{definition_request_id}/definition-review",
         "get_metric_definition_review", "Get one metric definition request with an answer measured",
         "Read one metric definition request whole, in one call, with an answer to its question measured. The answer is "
         'one JSON object, {"picks": [{"item": "business term", "choice": "DTG-2", "quote": "words of the request"}, '
         '...]}, one pick for each of business term and formula; "none" as the choice says no choice fits. First the '
         "request as opened. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(request, metric, shown on, opened, status); and measures, one for each rule DT-MD-1 to DT-MD-6 in order, each "
         "with a standing in the words of the marks (proposed, check the words, not a choice, none fits, matches, "
         "differs, not in the SQL, not checked, on file, blank), a sentence and a source. A pick is proposed only when "
         "its choice is on the list and its words stand in the request, the SQL or a calculation. The read publishes "
         "nothing. An answer that is not one JSON object with a list of picks answers 422. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_metric_definition_review(definition_request_id: str = rid_p,
                                     answer: str = Query(..., description='The answer as JSON text, for example '
                                                                          '{"picks": [{"item": "formula", "choice": '
                                                                          '"SUM(Revenue)", "quote": "net revenue"}]}.')):
        return whole(request_or_404(definition_request_id), answer)

    draft_operations(app, st, path="/metric-definition-requests/{definition_request_id}/definitions",
                     id_name="definition_request_id", id_example="DTMQ-601", record_or_404=request_or_404,
                     field="definition_drafts", label="metric_definitions", what="metric definition",
                     list_op="list_metric_definitions", save_op="save_metric_definition", for_whom="metric owner",
                     marks=MARKS, proposals=PROPOSALS, item_words="a definition rule", model_name="MetricDefinition",
                     unchanged="The semantic layer is unchanged; no metric is published or certified.")

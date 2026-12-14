"""Reporting and metrics, the questions part: the answer rules DT-QA-1 to DT-QA-5, the semantic model's metrics and the
business questions not yet answered.

Two reads serve Business Data Question Answer. The question gives a business question's own words and the three closed
lists a model picks from: the metrics, the breakdowns and the periods. The review takes the model's answer, one pick for
each list with the words of the question it rests on, and measures each pick: on the list or not, and its words in the
question or not. From proposed picks the system writes the query from the metric's definition, checks that it reads
only tables an answer may read, and only then runs it on the warehouse. The model writes no query and no figure.
Nothing here shares an answer, publishes a metric or writes to anyone.
"""

import ast
import json
import re
from datetime import date, timedelta

from fastapi import HTTPException, Path, Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time, usd
from ..seed_register import named
from ..seed_reporting_questions import BREAKDOWNS, PERIODS, WORDS_RULE, rows_of, week_label
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "not a breakdown", "written", "not allowed",
         "answered", "not worked out")
PROPOSALS = ("for the analyst, a pick is missing or not on its list: answer the question by hand",
             "for the analyst, no choice fits a part of the question: answer it by hand or ask the person who asked",
             "for the analyst, the metric has no such breakdown: answer by hand or ask the person who asked",
             "for the analyst, the answer needs a table this agent may not read: answer it through the data owner",
             "for the analyst, check the words a pick rests on, then check the answer before anyone sees it",
             "for the analyst, check the answer, its query and the tables it read before anyone shares it")
DRAFTS = {"answer_drafts": "answer_drafts"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("metric", "breakdown", "period")
RULE_OF = {"metric": "DT-QA-1", "breakdown": "DT-QA-2", "period": "DT-QA-3"}
TITLE_OF = {"metric": "Metric", "breakdown": "Breakdown", "period": "Period"}
ALIAS = re.compile(r"[^A-Za-z]")
FROM = re.compile(r"\b(?:FROM|JOIN)\s+([A-Za-z_]+\.[A-Za-z_]+)", re.IGNORECASE)


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .?\"'")


def span_of(period: str, today: date) -> tuple[date, date, str]:
    """The first and last day of a period, and its words."""
    monday = today - timedelta(days=today.weekday())
    if period == "last full month":
        last = today.replace(day=1) - timedelta(days=1)
        first = last.replace(day=1)
        return first, last, f"{last.strftime('%B')} {last.year}"
    if period == "last full week":
        first = monday - timedelta(days=7)
    else:
        first = monday - timedelta(days=28)
    last = monday - timedelta(days=1)
    return first, last, f"{long_date(first.isoformat())} to {long_date(last.isoformat())}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def question_or_404(ident: str) -> dict:
        qid = ident.strip().upper()
        q = d().get("rp_questions", {}).get(qid)
        if q is None:
            raise not_found("business question", qid, "The reporting and metrics system holds no business question "
                                                      "with that id. Nothing else was looked up and nothing was saved.")
        if q.get("status") != "new, not answered":
            raise conflict(f"{qid} is already answered. Only a question not yet answered is read here. Nothing was "
                           "saved.")
        return q

    def metrics() -> dict:
        return d().get("rp_metrics", {})

    def choices() -> dict:
        return {
            "metric": [{"choice": m["id"], "means": f"{m['name']}, in {m['unit']}"} for m in metrics().values()],
            "breakdown": [{"choice": k, "means": v[1]} for k, v in BREAKDOWNS.items()],
            "period": [{"choice": k, "means": v} for k, v in PERIODS.items()],
        }

    def question_of(q: dict) -> dict:
        asks = {
            "metric": "Which metric does the question ask for? Pick the one metric the words name. Where no metric "
                      "fits, answer none.",
            "breakdown": "How should the figure be broken down? Pick by what the words say; where they ask for one "
                         "figure, pick total. Where the words do not say, answer none.",
            "period": "Which period does the question ask about? Pick by what the words say. Where the words do not "
                      "say, answer none.",
        }
        lists = choices()
        return {"question": q["id"], "words": q["words"],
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

    def shown(item: str, choice: str) -> str:
        if item == "metric":
            m = metrics()[choice]
            return f"{m['id']} {m['name']}"
        return choice

    def pick_measure(q: dict, item: str, picks: list) -> tuple[dict, str | None]:
        rule, title = RULE_OF[item], TITLE_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", q["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", q["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices()[item]}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {n} choices for the {item} fits "
                                                     "the question.", q["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for the {item}.", q["id"], picked=raw[:60]), None
        choice = listed[_text(raw)]["choice"]
        words = shown(item, choice)
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(q["words"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the question"
            return measure(rule, title, "check the words", f"The answer picks {words}, {said}, and the question does "
                                                           "not hold those words.", q["id"], picked=choice), None
        return measure(rule, title, "proposed", f'{words[0].upper()}{words[1:]}, from the words "{quote}".', q["id"],
                       picked=choice, quote=quote), choice

    def query_of(m: dict, breakdown: str, first: date, last: date) -> str:
        t = d()["ca_tables"][m["table_id"]]
        column = BREAKDOWNS[breakdown][0]
        alias = ALIAS.sub("", m["name"].title())
        if m["table_id"] == "DTT-20":
            weeks = []
            monday = first + timedelta(days=(7 - first.weekday()) % 7)
            while monday <= last:
                weeks.append(f"'{week_label(monday)}'")
                monday += timedelta(days=7)
            where = f"Week IN ({', '.join(weeks)})"
        elif m["table_id"] == "DTT-16":
            where = f"Month = '{last.strftime('%Y-%m')}'"
        else:
            where = f"Day BETWEEN '{first.isoformat()}' AND '{last.isoformat()}'"
        if column:
            return (f"SELECT {column}, {m['expression']} AS {alias} FROM {t['name']} WHERE {where} GROUP BY {column} "
                    f"ORDER BY {column}")
        return f"SELECT {m['expression']} AS {alias} FROM {t['name']} WHERE {where}"

    def may_read(t: dict | None) -> bool:
        return bool(t) and t["certified"] and t["layer"] == "mart" and t["classification"] == "internal"

    def run(m: dict, breakdown: str, first: date, last: date) -> dict:
        """The query run on the simulated rows: one figure for each member of the breakdown, or one for total."""
        column = BREAKDOWNS[breakdown][0]
        rows = rows_of(m["table_id"], st.settings.company_today)
        if m["table_id"] == "DTT-20":
            rows = [r for r in rows if first <= date.fromisoformat(r["WeekStarts"]) <= last]
        else:
            rows = [r for r in rows if first.isoformat() <= r["Day"] <= last.isoformat()]
        groups: dict = {}
        for r in rows:
            groups.setdefault(r[column] if column else "total", []).append(r)

        def value(rs: list) -> float:
            if m["id"] == "DTL-3":
                visits = sum(r["Visits"] for r in rs)
                return sum(r["FirstTimeFixRate"] * r["Visits"] for r in rs) / visits if visits else 0.0
            if m["id"] == "DTL-4":
                return sum(r["DaysOfCover"] for r in rs) / len(rs) if rs else 0.0
            return float(sum(r["Revenue" if m["id"] == "DTL-1" else "Orders"] for r in rs))

        out = {k: value(v) for k, v in sorted(groups.items())}
        if column and m["id"] in ("DTL-1", "DTL-2"):
            out["total"] = sum(out.values())
        return out

    def figure(m: dict, v: float) -> str:
        if m["unit"] == "USD":
            return usd(v)
        if m["unit"] == "percent":
            return f"{v * 100:.1f}%"
        if m["unit"] == "days":
            return f"{v:.1f} days"
        return f"{round(v):,} {m['unit']}"

    def whole(q: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows, taken = [], {}
        for item in ITEMS:
            row, choice = pick_measure(q, item, picks)
            rows.append(row)
            taken[item] = choice
        m = metrics().get(taken["metric"]) if taken["metric"] else None
        if m and taken["breakdown"] and taken["breakdown"] != "total" and taken["breakdown"] not in m["breakdowns"]:
            rows[1] = measure("DT-QA-2", "Breakdown", "not a breakdown",
                              f"The answer picks {taken['breakdown']}, from the words \"{rows[1]['facts'].get('quote', '')}\", and {m['id']} {m['name']} has no breakdown by "
                              f"{taken['breakdown']}: its breakdowns are {join(m['breakdowns'])}, or total.", m["id"],
                              picked=taken["breakdown"])
            taken["breakdown"] = None
        if not (m and taken["breakdown"] and taken["period"]):
            rows.append(measure("DT-QA-4", "Query", "not worked out",
                                "No query is written: the query needs a proposed metric, breakdown and period.", "-"))
            rows.append(measure("DT-QA-5", "Answer", "not worked out",
                                "No answer is worked out, as no query was run.", "-"))
        else:
            first, last, period_words = span_of(taken["period"], st.settings.company_today)
            sql = query_of(m, taken["breakdown"], first, last)
            read = [next((t for t in d()["ca_tables"].values() if t["name"].lower() == name.lower()), None)
                    for name in FROM.findall(sql)]
            names = join(table_words(d(), t["id"]) if t else "a table the catalogue does not hold" for t in read)
            if not all(may_read(t) for t in read):
                why = "; ".join(f"{table_words(d(), t['id'])} is {'a certified' if t['certified'] else 'an uncertified'} "
                                f"{t['layer']} table classified {t['classification']}" for t in read if t)
                rows.append(measure("DT-QA-4", "Query", "not allowed",
                                    f"The query reads {names}, which an answer may not read ({why}), so it was not run. "
                                    f"The query as written: {sql}", m["table_id"], query=sql))
                rows.append(measure("DT-QA-5", "Answer", "not worked out",
                                    f"No answer is worked out, as the query was not run. {named(d(), d()['ca_tables'][m['table_id']]['owner_id'])} "
                                    f"owns {table_words(d(), m['table_id'])}.", "-"))
            else:
                rows.append(measure("DT-QA-4", "Query", "written",
                                    f"The query reads only {names}, a certified mart table classified internal that an "
                                    f"answer may read, and was run. The query: {sql}", m["table_id"], query=sql,
                                    tables_read=[t["id"] for t in read]))
                figures = run(m, taken["breakdown"], first, last)
                t = d()["ca_tables"][m["table_id"]]
                parts = "; ".join(f"{k} {figure(m, v)}" for k, v in figures.items() if k != "total")
                total = f"; total {figure(m, figures['total'])}" if "total" in figures and parts else ""
                body = (f"{parts}{total}" if parts else figure(m, figures.get("total", 0.0)))
                by = f", by {taken['breakdown']}" if taken["breakdown"] != "total" else ", for the whole company"
                rows.append(measure("DT-QA-5", "Answer", "answered",
                                    f"{m['name']} for {period_words}{by}: {body}. Read from {table_words(d(), t['id'])}, "
                                    f"certified, refreshed {t['refresh']}. Caveat: {m['caveat']}", t["id"],
                                    figures={k: round(v, 4) for k, v in figures.items()}))
        facts = [("question", q["words"]), ("asked by", named(d(), q["asked_by"])), ("asked", long_time(q["asked_at"])),
                 ("status", q["status"])]
        return {**received_only(q, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system shares no answer and writes to no one: an analyst checks the answer first.")}

    @reg(app, "get", "/questions/answer-rules", "get_answer_rules", "Get the rules of an answer to a business question",
         "Read the answer rules DT-QA-1 to DT-QA-5, each with its id, title and words, the rule on the words a pick rests "
         "on, and the semantic model's metrics, each with its unit, the table it reads, its expression, its breakdowns "
         "and its caveat. It judges no question.")
    def get_answer_rules():
        return listing(list(d().get("rp_answer_rules", {}).values()), words_rule=WORDS_RULE,
                       metrics=list(metrics().values()),
                       sentence="The answer rules are DT-QA-1 to DT-QA-5.")

    qid_p = Path(..., description="The business question's id, for example DTJ-301.")

    @reg(app, "get", "/questions/{question_id}/answer-question", "get_question_answer_question",
         "Get the picking question of one business question",
         "Read one business question not yet answered, in one call, with the question a model picks from. First the "
         "question as asked: who asked it, when, its words and its status. Then, under added_by_the_company: the day of "
         "the review and the picking question: the question's id and words, and three items (metric, breakdown, "
         "period), each with what is asked and its closed list of choices, each choice with what it means. The picking "
         "question names no person. The read changes nothing. A question already answered answers 409; an id the "
         "system does not hold answers 404 with the id written out.")
    def get_question_answer_question(question_id: str = qid_p):
        q = question_or_404(question_id)
        return {**received_only(q, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(q)}}

    @reg(app, "get", "/questions/{question_id}/answer-review", "get_question_answer_review",
         "Get one business question with an answer's picks measured, its query checked and run",
         "Read one business question whole, in one call, with an answer to its picking question measured. The answer is "
         'one JSON object, {"picks": [{"item": "metric", "choice": "DTL-1", "quote": "words of the question"}, ...]}, '
         'one pick for each of metric, breakdown and period; "none" as the choice says no choice fits. First the '
         "question as asked. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(question, asked by, asked, status); and measures, one for each answer rule DT-QA-1 to DT-QA-5 in order, each "
         "with a standing in the words of the marks (proposed, check the words, not a choice, none fits, not a "
         "breakdown, written, not allowed, answered, not worked out), a sentence, a source and the facts. A pick is "
         "proposed only when its choice is on the list and its words stand in the question. From proposed picks the "
         "system writes the query from the metric's definition and checks that it reads only certified mart tables "
         "classified internal; only then does it run it, and the answer gives the figures with the table read and the "
         "metric's caveat. The read shares nothing. An answer that is not one JSON object with a list of picks answers "
         "422. A question already answered answers 409; an id the system does not hold answers 404 with the id "
         "written out.")
    def get_question_answer_review(question_id: str = qid_p,
                                   answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                        '[{"item": "metric", "choice": "DTL-1", "quote": '
                                                                        '"net revenue"}]}.')):
        return whole(question_or_404(question_id), answer)

    draft_operations(app, st, path="/questions/{question_id}/answer-drafts", id_name="question_id",
                     id_example="DTJ-301", record_or_404=question_or_404, field="answer_drafts",
                     label="answer_drafts", what="answer draft", list_op="list_answer_drafts",
                     save_op="save_answer_draft", for_whom="analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="an answer rule", model_name="AnswerDraft",
                     unchanged="The question is unchanged and not marked answered; no answer is shared and no one is "
                               "written to.")

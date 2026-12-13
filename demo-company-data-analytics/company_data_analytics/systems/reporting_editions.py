"""Reporting and metrics system, the editions part: the summary rules DT-DS-1 to DT-DS-6 and the published editions of
operational dashboards.

Two reads serve Dashboard Summary Draft. The question gives an edition's cells and notes, with two closed lists a
model picks from: the cells, for the headline, and the notes, for the explanation. The review takes the model's
answer, one pick for each list with the words of the edition it rests on, and measures each pick: on the list or not,
and its words in the edition or not. It checks every number of the note picked against the edition's cells, and gives
every other cell's movement and the metric definitions. Nothing here sends a summary.
"""

import ast
import json
import re

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_reporting_editions import WORDS_RULE
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "no note", "all in the report",
         "figure not in the report", "nothing to check", "on file")
PROPOSALS = ("for the report owner, a pick is missing or not on its list: write the summary by hand",
             "for the report owner, no cell fits as the headline: write the summary by hand",
             "for the report owner, a note holds a figure the edition does not: check it before the summary is sent",
             "for the report owner, check the words a pick rests on, then edit and send the summary",
             "for the report owner, edit the summary and send it")
DRAFTS = {"summary_drafts": "dashboard_summaries"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("headline", "explanation")
RULE_OF = {"headline": "DT-DS-1", "explanation": "DT-DS-2"}
TITLE_OF = {"headline": "Headline", "explanation": "Explanation"}
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def fig(v, unit: str) -> str:
    text = f"{v:,}" if isinstance(v, int) else f"{v:,.1f}"
    return f"{text}%" if unit == "percent" else f"{text} {unit}" if unit != "USD" else f"USD {text}"


def movement(c: dict) -> str:
    change = c["this"] - c["before"]
    how = "up" if change > 0 else "down" if change < 0 else "unchanged"
    by = "" if how == "unchanged" else f" {how} {fig(abs(round(change, 4)), c['unit']).replace('%', ' points')}"
    if how == "unchanged":
        return f"{c['label']} ({c['cell']}): {fig(c['this'], c['unit'])}, unchanged from the period before"
    return f"{c['label']} ({c['cell']}): {fig(c['this'], c['unit'])} against {fig(c['before'], c['unit'])},{by}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def edition_or_404(ident: str) -> dict:
        eid = ident.strip().upper()
        e = d().get("rp_editions", {}).get(eid)
        if e is None:
            raise not_found("edition", eid, "The reporting and metrics system holds no published edition with that id. "
                                            "Nothing else was looked up and nothing was saved.")
        return e

    def choices(e: dict) -> dict:
        return {
            "headline": [{"choice": c["cell"], "means": movement(c) + "."} for c in e["cells"]],
            "explanation": [{"choice": n["note"], "means": n["words"]} for n in e["notes"]],
        }

    def question_of(e: dict) -> dict:
        b = d()["rp_dashboards"][e["dashboard_id"]]
        asks = {
            "headline": "Which cell should the summary lead with? Pick the one cell that moved most for its readers. "
                        "Where no cell fits, answer none.",
            "explanation": "Which note of the edition explains the headline? Pick the one note that bears on it. Where "
                           "no note does, answer none.",
        }
        lists = choices(e)
        return {"edition": e["id"], "dashboard": f"{b['id']} {b['name']}",
                "cells": [{"cell": c["cell"], "label": c["label"]} for c in e["cells"]],
                "notes": [n["words"] for n in e["notes"]],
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

    def pick_measure(e: dict, item: str, picks: list) -> tuple:
        rule, title = RULE_OF[item], TITLE_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", e["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", e["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices(e)[item]}
        n = len(listed)
        if _text(raw) == NONE:
            if item == "explanation":
                return measure(rule, title, "no note", f"The answer says that none of the {n} notes of the edition "
                                                       "explains the headline.", e["id"]), None
            return measure(rule, title, "none fits", f"The answer says that none of the {n} cells fits as the "
                                                     "headline.", e["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for the {item}.", e["id"], picked=raw[:60]), None
        choice = listed[_text(raw)]["choice"]
        if item == "headline":
            c = next(x for x in e["cells"] if x["cell"] == choice)
            words = movement(c)
            where = " ".join(x["label"] for x in e["cells"]) + " " + " ".join(x["words"] for x in e["notes"])
        else:
            nt = next(x for x in e["notes"] if x["note"] == choice)
            words = f"{nt['note']}: \"{nt['words']}\""
            where = nt["words"]
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(where):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the edition"
            return measure(rule, title, "check the words", f"The answer picks {choice}, {said}, and the edition does not "
                                                           "hold those words there.", e["id"], picked=choice), None
        return measure(rule, title, "proposed", f'{words}; from the words "{quote}".', e["id"], picked=choice,
                       quote=quote), choice

    def figures_row(e: dict, note) -> dict:
        if not note:
            return measure("DT-DS-3", "Figures checked", "nothing to check", "No note is proposed, so there is no "
                                                                             "figure to check.", e["id"])
        nt = next(x for x in e["notes"] if x["note"] == note)
        held = set()
        for c in e["cells"]:
            held |= {float(c["this"]), float(c["before"])}
        nums = NUMBER.findall(nt["words"])
        stray = [x for x in nums if float(x.replace(",", "")) not in held]
        if stray:
            return measure("DT-DS-3", "Figures checked", "figure not in the report",
                           f"The note {note} holds {join(stray)}, which no cell of the edition holds.", e["id"])
        if not nums:
            return measure("DT-DS-3", "Figures checked", "all in the report",
                           f"The note {note} holds no figure.", e["id"])
        return measure("DT-DS-3", "Figures checked", "all in the report",
                       f"Every figure of the note {note}, {join(nums)}, is a figure of a cell of the edition.", e["id"])

    def whole(e: dict, answer: str) -> dict:
        picks = parsed(answer)
        head_row, head = pick_measure(e, "headline", picks)
        note_row, note = pick_measure(e, "explanation", picks)
        rows = [head_row, note_row, figures_row(e, note)]
        others = [c for c in e["cells"] if c["cell"] != head]
        rows.append(measure("DT-DS-4", "Other movements", "on file",
                            ("; ".join(movement(c) for c in others) + ".") if others else "No other cell.", e["id"]))
        metrics = d().get("rp_metrics", {})
        defined, undefined = [], []
        for mid in dict.fromkeys(c["metric_id"] for c in e["cells"] if c["metric_id"]):
            m = metrics.get(mid)
            if m:
                defined.append(f"{m['id']} {m['name']} is {m['expression']} over {m['table_id']}")
        undefined = [c["cell"] for c in e["cells"] if not c["metric_id"]]
        rows.append(measure("DT-DS-5", "Definitions", "on file",
                            "; ".join(defined) + "." + (f" No metric is defined for {join(undefined)}."
                                                        if undefined else ""), "metric definitions"))
        b = d()["rp_dashboards"][e["dashboard_id"]]
        facts = [("edition", e["id"]), ("dashboard", f"{b['id']} {b['name']}"),
                 ("owner", named(d(), b["owner_id"])),
                 ("period", f"{long_date(e['period_from'])} to {long_date(e['period_to'])}, against the period before"),
                 ("published", long_time(e["published_at"])), ("status", e["status"])]
        return {**received_only(e, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system sends no summary: the report owner edits and sends it.")}

    @reg(app, "get", "/editions/rules", "get_summary_rules", "Get the rules of a dashboard summary",
         "Read the summary rules DT-DS-1 to DT-DS-6, each with its id, title and words, and the rule on the words a pick "
         "rests on. It judges no edition.")
    def get_summary_rules():
        return listing(list(d().get("rp_summary_rules", {}).values()), words_rule=WORDS_RULE,
                       sentence="The summary rules are DT-DS-1 to DT-DS-6.")

    eid_p = Path(..., description="The edition's id, for example DTPB-701.")

    @reg(app, "get", "/editions/{edition_id}/summary-question", "get_summary_question",
         "Get the summary question of one published edition",
         "Read one published edition, in one call, with the question a model picks from. First the edition as "
         "published: its dashboard, its period, its cells (each a figure against the period before, tied to a metric "
         "where one is defined), its notes, when and its status. Then, under added_by_the_company: the day of the "
         "review and the question: the edition's id, the dashboard, the cells and the notes, and two items (headline, "
         "explanation), each with what is asked and its closed list of choices. The question names no person. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_summary_question(edition_id: str = eid_p):
        e = edition_or_404(edition_id)
        return {**received_only(e, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(e)}}

    @reg(app, "get", "/editions/{edition_id}/summary-review", "get_summary_review",
         "Get one published edition with an answer measured",
         "Read one published edition whole, in one call, with an answer to its summary question measured. The answer is "
         'one JSON object, {"picks": [{"item": "headline", "choice": "C1", "quote": "words of the edition"}, ...]}, one '
         'pick for each of headline and explanation; "none" as the choice says no choice fits. First the edition as '
         "published. Then, under added_by_the_company: the day of the review; the facts the reply opens with (edition, "
         "dashboard, owner, period, published, status); and measures, one for each rule DT-DS-1 to DT-DS-5 in order, "
         "each with a standing in the words of the marks (proposed, check the words, not a choice, none fits, no note, "
         "all in the report, figure not in the report, nothing to check, on file), a sentence and a source. Every number "
         "of the note picked is checked against the cells. The read sends nothing. An answer that is not one JSON "
         "object with a list of picks answers 422. An id the system does not hold answers 404 with the id written out.")
    def get_summary_review(edition_id: str = eid_p,
                           answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                '[{"item": "headline", "choice": "C1", "quote": '
                                                                '"Days of cover, Northgate"}]}.')):
        return whole(edition_or_404(edition_id), answer)

    draft_operations(app, st, path="/editions/{edition_id}/summaries", id_name="edition_id", id_example="DTPB-701",
                     record_or_404=edition_or_404, field="summary_drafts", label="dashboard_summaries",
                     what="dashboard summary", list_op="list_dashboard_summaries", save_op="save_dashboard_summary",
                     for_whom="report owner", marks=MARKS, proposals=PROPOSALS, item_words="a summary rule",
                     model_name="DashboardSummary",
                     unchanged="The edition and the dashboard are unchanged; no summary is sent.")

"""Data catalogue, the documentation part: the documentation rules DT-TD-1 to DT-TD-4, the business glossary, the column
dictionary and the tables queued for documentation.

Two reads serve Table Documentation Draft. The question gives a queued table's transformation code and queries, with
two closed lists a model picks from: the glossary's terms and the table's possible grains. The review takes the model's
answer, one pick for each list with the words of the code or the queries it rests on, and measures each pick: on the
list or not, and its words in the code or the queries or not. It checks a proposed grain against the sample of rows,
describes every column from the column dictionary, and says whether the catalogue holds a description now. Nothing here
publishes a description or changes the catalogue.
"""

import ast
import json
import re

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_docs import WORDS_RULE
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "not unique", "covered", "gaps", "no description",
         "description held")
PROPOSALS = ("for the steward, a pick is missing or not on its list: document the table by hand",
             "for the steward, no choice fits a part: document that part by hand",
             "for the steward, the grain picked is not unique in the sample: settle the grain before anything is "
             "published",
             "for the steward, describe the columns the column dictionary does not cover, then approve or change the "
             "description",
             "for the steward, check the words a pick rests on, then approve or change the description",
             "for the steward, approve or change the description before it is published")
DRAFTS = {"doc_drafts": "table_descriptions"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("business term", "grain")
RULE_OF = {"business term": "DT-TD-1", "grain": "DT-TD-2"}
TITLE_OF = {"business term": "Business term", "grain": "Grain"}
NAMED = re.compile(r"\b([A-Z][a-z]+(?:[A-Z][a-z]*)+|[A-Z][a-z]+Id)\b")


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def grain_columns(grain: str) -> list:
    """'one row per Day, Region and Channel' -> ['Day', 'Region', 'Channel']."""
    tail = grain.split(" per ", 1)[-1]
    return [c.strip() for c in tail.replace(" and ", ", ").split(",") if c.strip()]


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def queued_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get("ca_doc_requests", {}).get(rid)
        if r is None:
            raise not_found("documentation request", rid, "The data catalogue holds no documentation request with that "
                                                          "id. Nothing else was looked up and nothing was saved.")
        return r

    def choices(r: dict) -> dict:
        return {
            "business term": [{"choice": g["id"], "means": f"{g['name']}: {g['means']}"}
                              for g in d().get("ca_glossary", {}).values()],
            "grain": [{"choice": g, "means": "What one row of the table is."} for g in r["grains"]],
        }

    def question_of(r: dict) -> dict:
        t = d()["ca_tables"][r["table_id"]]
        asks = {
            "business term": "Which term of the business glossary does the table hold? Pick the one term the code or "
                             "the queries name. Where no term fits, answer none.",
            "grain": "What is one row of the table? Pick the grain the code or the queries say. Where they do not say, "
                     "answer none.",
        }
        lists = choices(r)
        return {"request": r["id"], "table": t["id"], "name": t["name"], "columns": [c["name"] for c in t["columns"]], "code": r["code"],
                "queries": r["queries"], "items": [{"item": i, "ask": asks[i], "choices": lists[i]} for i in ITEMS]}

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

    def pick_measure(r: dict, item: str, picks: list) -> tuple[dict, str | None]:
        rule, title = RULE_OF[item], TITLE_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", r["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", r["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices(r)[item]}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {n} choices for the {item} fits "
                                                     "the table.", r["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for the {item}.", r["id"], picked=raw[:60]), None
        choice = listed[_text(raw)]["choice"]
        if item == "business term":
            g = d()["ca_glossary"][choice]
            words = f"{g['id']} {g['name']}"
        else:
            words = choice
        whole = _text(r["code"] + " " + " ".join(r["queries"]))
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in whole:
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the code or the queries"
            return measure(rule, title, "check the words", f"The answer picks {words}, {said}, and neither the "
                                                           "transformation code nor the queries hold those words.",
                           r["id"], picked=choice), None
        if item == "grain":
            cols = grain_columns(choice)
            seen: dict = {}
            for row in r["sample"]:
                key = tuple(row.get(c) for c in cols)
                seen[key] = seen.get(key, 0) + 1
            twice = [(k, n) for k, n in seen.items() if n > 1]
            if twice:
                k, n = twice[0]
                which = join(f"{c} {v}" for c, v in zip(cols, k))
                return measure(rule, title, "not unique",
                               f'The answer picks {choice}, from the words "{quote}", and the sample of '
                               f"{len(r['sample'])} rows holds {n} rows with {which}, so the grain does not hold.",
                               r["id"], picked=choice, quote=quote), None
            return measure(rule, title, "proposed",
                           f"{choice[0].upper()}{choice[1:]}, from the words \"{quote}\"; the "
                           f"{len(r['sample'])} rows of the sample are unique on it.", r["id"], picked=choice,
                           quote=quote), choice
        return measure(rule, title, "proposed", f'{words}, from the words "{quote}".', r["id"], picked=choice,
                       quote=quote), choice

    def columns_row(r: dict) -> dict:
        t = d()["ca_tables"][r["table_id"]]
        held = {c["name"] for c in t["columns"]}
        for src in t["built_from"]:
            held |= {c["name"] for c in d()["ca_tables"].get(src, {}).get("columns", [])}
        book = d().get("ca_column_dictionary", {})
        described, missing, stray = [], [], []
        for c in t["columns"]:
            entry = book.get(c["name"])
            if entry is None:
                missing.append(c["name"])
                continue
            described.append(f"{c['name']}: {entry['holds'].rstrip('.')}")
            stray += [f"{c['name']} names {x}" for x in NAMED.findall(entry["holds"]) if x not in held]
        text = "; ".join(described)
        if missing or stray:
            gaps = []
            if missing:
                gaps.append(f"{join(missing)} {'has' if len(missing) == 1 else 'have'} no entry in the column "
                            "dictionary, to describe by hand")
            if stray:
                gaps.append(f"the description of {join(stray)}, which neither the table nor a table it is built "
                            "from holds")
            return measure("DT-TD-3", "Columns", "gaps",
                           f"{'; '.join(gaps)[0].upper()}{'; '.join(gaps)[1:]}. The others are described: {text}.",
                           "the column dictionary", missing=missing)
        return measure("DT-TD-3", "Columns", "covered",
                       f"Every one of the {len(t['columns'])} columns is described from the column dictionary, and no "
                       f"description names a column the table or its sources do not hold: {text}.",
                       "the column dictionary")

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(r, item, picks)[0] for item in ITEMS]
        rows.append(columns_row(r))
        if r["description"]:
            rows.append(measure("DT-TD-4", "Current description", "description held",
                                f"The catalogue holds the description \"{r['description']}\", written on "
                                f"{long_date(r['described_on'])}; a published description would replace it.", r["id"]))
        else:
            rows.append(measure("DT-TD-4", "Current description", "no description",
                                "The catalogue holds no description of the table.", r["id"]))
        t = d()["ca_tables"][r["table_id"]]
        built = join(table_words(d(), x) for x in t["built_from"]) if t["built_from"] else "no other table"
        facts = [("table", f"{table_words(d(), t['id'])}, a {t['layer']} table, refreshed {t['refresh']}"),
                 ("owner", named(d(), t["owner_id"])), ("steward", named(d(), t["steward_id"])),
                 ("built from", built), ("queued", long_time(r["queued_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system publishes no description and changes nothing in the catalogue: the steward "
                          "decides.")}

    @reg(app, "get", "/doc-requests/rules", "get_documentation_rules", "Get the rules of a table description",
         "Read the documentation rules DT-TD-1 to DT-TD-4, each with its id, title and words, the rule on the words a "
         "pick rests on, the business glossary and the column dictionary. It judges no table.")
    def get_documentation_rules():
        return listing(list(d().get("ca_doc_rules", {}).values()), words_rule=WORDS_RULE,
                       glossary=list(d().get("ca_glossary", {}).values()),
                       column_dictionary=list(d().get("ca_column_dictionary", {}).values()),
                       sentence="The documentation rules are DT-TD-1 to DT-TD-4.")

    rid_p = Path(..., description="The documentation request's id, for example DTDR-401.")

    @reg(app, "get", "/doc-requests/{doc_request_id}/doc-question", "get_table_doc_question",
         "Get the documentation question of one queued table",
         "Read one documentation request, in one call, with the question a model picks from. First the request "
         "as queued: the table it is for, its transformation code, the queries of its query log, its possible grains, a sample of "
         "its rows, the description the catalogue holds now (null where none), when it was queued and its status. Then, "
         "under added_by_the_company: the day of the review and the question: the request's id, the table's id, name and columns, its "
         "code and queries, and two items (business term, grain), each with what is asked and its closed list of "
         "choices. The question names no person. The read changes nothing. An id the catalogue does not hold answers "
         "404 with the id written out.")
    def get_table_doc_question(doc_request_id: str = rid_p):
        r = queued_or_404(doc_request_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/doc-requests/{doc_request_id}/doc-review", "get_table_doc_review",
         "Get one queued table with an answer measured and its columns described",
         "Read one documentation request whole, in one call, with an answer to its documentation question measured. The answer is "
         'one JSON object, {"picks": [{"item": "business term", "choice": "DTG-2", "quote": "words of the code"}, ...]}, '
         'one pick for each of business term and grain; "none" as the choice says no choice fits. First the request as '
         "queued. Then, under added_by_the_company: the day of the review; the facts the reply opens with (table, "
         "owner, steward, built from, queued, status); and measures, one for each rule DT-TD-1 to DT-TD-4 in order, each "
         "with a standing in the words of the marks (proposed, check the words, not a choice, none fits, not unique, "
         "covered, gaps, no description, description held), a sentence and a source. A pick is proposed only when its "
         "choice is on the list and its words stand in the code or the queries; a grain is not unique when two rows of "
         "the sample share it. Every column is described from the column dictionary. The read publishes nothing. An "
         "answer that is not one JSON object with a list of picks answers 422. An id the catalogue does not hold answers "
         "404 with the id written out.")
    def get_table_doc_review(doc_request_id: str = rid_p,
                             answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                  '[{"item": "grain", "choice": "one row per Day", '
                                                                  '"quote": "GROUP BY OrderDate"}]}.')):
        return whole(queued_or_404(doc_request_id), answer)

    draft_operations(app, st, path="/doc-requests/{doc_request_id}/descriptions", id_name="doc_request_id",
                     id_example="DTDR-401",
                     record_or_404=queued_or_404, field="doc_drafts", label="table_descriptions",
                     what="table description", list_op="list_table_descriptions", save_op="save_table_description",
                     for_whom="steward", marks=MARKS, proposals=PROPOSALS, item_words="a documentation rule",
                     model_name="TableDescription",
                     unchanged="The catalogue is unchanged: no description is published and the request is still queued.")

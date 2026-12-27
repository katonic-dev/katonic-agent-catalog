"""Reporting and metrics, the semantic part: the semantic model rules DT-SM-1 to DT-SM-4, the query log and the semantic
model requests. One read gives every join, measure and dimension the query log of a domain shows, measured: a join
whose columns cover the whole key of the table joined to, a join that may multiply rows, a measure or a dimension,
each with its glossary term and synonyms. Nothing here merges or publishes a model.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_reporting_analyses import KEYS
from ..seed_reporting_semantic import COLUMN_TERMS, SYNONYMS
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("join", "may multiply rows", "measure", "dimension")
PROPOSALS = ("for the analytics engineer, settle each join that may multiply rows before the model is merged",
             "for the analytics engineer, review and merge the draft model: every join seen matches at most one row")
DRAFTS = {"semantic_drafts": "semantic_models"}


def _runs(n: int) -> str:
    return f"{n:,} time" + ("" if n == 1 else "s")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("rp_semantic_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("semantic model request", ident.strip().upper(),
                            "The reporting and metrics system holds no semantic model request with that id. Nothing "
                            "else was looked up and nothing was saved.")
        return r

    def term_words(column: str) -> str:
        g = d().get("ca_glossary", {}).get(COLUMN_TERMS.get(column, ""))
        if g is None:
            return "no glossary term on file"
        syn = SYNONYMS.get(g["id"], [])
        said = f", synonyms {join([chr(34) + x + chr(34) for x in syn])}" if syn else ", no synonyms on file"
        return f"glossary term {g['id']} {g['name']}{said}"

    def term_name(column: str) -> str:
        g = d().get("ca_glossary", {}).get(COLUMN_TERMS.get(column, ""))
        return g["name"] if g else column

    def column_of(expression: str) -> str:
        inner = expression[expression.find("(") + 1:expression.rfind(")")]
        return inner.split()[-1] if inner else expression

    def whole(r: dict) -> dict:
        log = [q for q in d().get("rp_query_log", {}).values() if q["domain"] == r["domain"]]
        joins: dict = {}
        measures: dict = {}
        grouped: dict = {}
        risky_runs: dict = {}
        for q in log:
            for j in q["joins"]:
                key = (j["from"], j["to"], tuple(tuple(p) for p in j["on"]))
                joins.setdefault(key, []).append(q)
            for m in q["measures"]:
                measures.setdefault((m["expression"], m["table_id"]), []).append(q)
            for g in q["grouped"]:
                grouped.setdefault((g["table_id"], g["column"]), []).append(q)
        rows, risky = [], 0
        for (frm, to, on), qs in sorted(joins.items(), key=lambda kv: -sum(q["runs"] for q in kv[1])):
            runs = sum(q["runs"] for q in qs)
            on_words = join(f"{a} = {b}" if a != b else a for a, b in on)
            key = KEYS.get(to)
            ids = join(q["id"] for q in qs)
            head = (f"{table_words(d(), frm)} is joined to {table_words(d(), to)} on {on_words}, in {ids}, "
                    f"run {_runs(runs)} in the last {r['window_days']} days")
            if key and set(key) <= {b for _, b in on}:
                rows.append(measure(f"{frm} to {to}", f"on {on_words}", "join",
                                    f"{head}. The columns cover the whole key of {to}, {join(key)}, so each row of "
                                    f"{frm} matches at most one row.", ids))
                continue
            risky += 1
            for q in qs:
                for m in q["measures"]:
                    if m["table_id"] == frm:
                        risky_runs[(m["expression"], frm)] = risky_runs.get((m["expression"], frm), 0) + q["runs"]
            left_out = join([c for c in (key or []) if c not in {b for _, b in on}])
            why = (f"{to} has no key on file, so it cannot be told how many rows each row of {frm} matches" if not key
                   else f"The key of {to} is {join(key)}, and the join leaves out {left_out}, so each row of {frm} may "
                        f"match more than one row")
            rows.append(measure(f"{frm} to {to}", f"on {on_words}", "may multiply rows", f"{head}. {why}.", ids))
        for (expr, table), qs in sorted(measures.items(), key=lambda kv: -sum(q["runs"] for q in kv[1])):
            runs = sum(q["runs"] for q in qs)
            across = risky_runs.get((expr, table), 0)
            note = (f" Of these runs, {across:,} read it across a join that may multiply rows." if across else "")
            rows.append(measure(f"{expr} on {table}", f"as {term_name(column_of(expr))}", "measure",
                                f"{expr} on {table_words(d(), table)}, in {join(q['id'] for q in qs)}, run "
                                f"{_runs(runs)}; {term_words(column_of(expr))}.{note}", join(q["id"] for q in qs)))
        for (table, column), qs in sorted(grouped.items(), key=lambda kv: -sum(q["runs"] for q in kv[1])):
            runs = sum(q["runs"] for q in qs)
            rows.append(measure(f"{table}.{column}", f"as {term_name(column)}", "dimension",
                                f"{column} of {table_words(d(), table)} is grouped by in {join(q['id'] for q in qs)}, run "
                                f"{_runs(runs)}; {term_words(column)}.", join(q["id"] for q in qs)))
        facts = [("domain", r["domain"]), ("query log", f"{len(log)} query shapes, the last {r['window_days']} days"),
                 ("joins seen", str(len(joins))), ("may multiply rows", str(risky)),
                 ("asked by", named(d(), r["asked_by"])), ("asked", long_time(r["asked_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system merges and publishes no model: the analytics engineer reviews and merges.")}

    @reg(app, "get", "/semantic-requests/rules", "get_semantic_rules", "Get the rules of a semantic model draft",
         "Read the rules of a semantic model draft, DT-SM-1 to DT-SM-4, each with its id, title and words: joins seen "
         "in use, joins that may multiply rows, measures and dimensions, and review. It judges no request.")
    def get_semantic_rules():
        return listing(list(d().get("rp_semantic_rules", {}).values()),
                       sentence="The rules of a semantic model draft are DT-SM-1 to DT-SM-4.")

    @reg(app, "get", "/query-log", "list_query_log", "List the query shapes of the query log",
         "List the query shapes the warehouse ran in the last 90 days: id, domain, joins (from, to, on as column pairs), "
         "measures (expression, table_id), grouped columns (table_id, column), runs and last_run_at. No filter. It "
         "reads only.")
    def list_query_log():
        items = list(d().get("rp_query_log", {}).values())
        return listing(items, sentence=f"The query log holds {len(items)} query shapes.")

    rid_p = Path(..., description="The semantic model request's id, for example DTSM-701.")

    @reg(app, "get", "/semantic-requests/{semantic_request_id}/review", "get_semantic_request_review",
         "Get one semantic model request with every join, measure and dimension seen in use measured",
         "Read one semantic model request whole, in one call, with every join, measure and dimension the query log of "
         "its domain shows, measured. First the request as raised: its domain, who asked, when, the window of the log "
         "in days and its status. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (domain, query log, joins seen, may multiply rows, asked by, asked, status); and measures, first one for "
         "each join, then one for each measure, then one for each dimension, each most run first, each with the join, "
         "measure or dimension as the item, its name as the title, a standing in the words of the marks (join, may "
         "multiply rows, measure, dimension), a sentence with the queries, how often they ran and the glossary term "
         "and synonyms, and the queries as the source. A join is safe only where its columns cover the whole key of the "
         "table joined to. The read changes nothing. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_semantic_request_review(semantic_request_id: str = rid_p):
        return whole(request_or_404(semantic_request_id))

    draft_operations(app, st, path="/semantic-requests/{semantic_request_id}/semantic-models",
                     id_name="semantic_request_id", id_example="DTSM-701",
                     record_or_404=request_or_404, review_of=whole,
                     field="semantic_drafts", label="semantic_models", what="semantic model draft",
                     list_op="list_semantic_models", save_op="save_semantic_model", for_whom="analytics engineer",
                     marks=MARKS, proposals=PROPOSALS, item_words="a join, measure or dimension",
                     model_name="SemanticModel",
                     unchanged="The semantic layer is unchanged; nothing is merged or published.")

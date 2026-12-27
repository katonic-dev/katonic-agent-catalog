"""Reporting and metrics, the analyses part: the check rules DT-AQ-1 to DT-AQ-5 and the drafted analyses. One read gives
the whole check of an analysis: the tables against certification, the metric against its definition, the joins against
the unique keys, the standard filters, and the total against the certified figure. Nothing here changes an analysis or
shares it.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time, usd
from ..seed_register import named
from ..seed_reporting_analyses import CORE_FORMS, KEYS, STANDARD_FILTERS, TOLERANCE, certified_figure, last_full_month
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("certified", "uncertified", "as defined", "differs", "no join", "no fan-out", "multiplies rows", "applied",
         "missing", "none needed", "matches", "does not match")
PROPOSALS = ("for the analyst, move the analysis onto certified tables before it is shared",
             "for the analyst, work the metric out as its definition does, then check the total again",
             "for the analyst, fix the join that multiplies rows, then check the total again",
             "for the analyst, add the standard filter, then check the total again",
             "for the analyst, find why the total departs from the certified figure before the analysis is shared",
             "for the analyst, no departure found: the analysis can go to review as it is")
DRAFTS = {"check_drafts": "query_checks"}


def _norm(text: str) -> str:
    return " ".join(str(text).replace(" ", "").lower().split())


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def analysis_or_404(ident: str) -> dict:
        a = d().get("rp_analyses", {}).get(ident.strip().upper())
        if a is None:
            raise not_found("analysis", ident.strip().upper(),
                            "The reporting and metrics system holds no drafted analysis with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return a

    def figure(metric_id: str, v: float) -> str:
        return usd(v) if metric_id in ("DTL-1",) else f"{v * 100:.2f}%"

    def whole(a: dict) -> dict:
        tables = d()["ca_tables"]
        m = d()["rp_metrics"][a["metric_id"]]
        rows = []
        uncertified = [t for t in a["tables"] if not tables[t]["certified"]]
        if uncertified:
            rows.append(measure("DT-AQ-1", "Tables", "uncertified",
                                f"The analysis reads {join(table_words(d(), t) for t in uncertified)}, which "
                                f"{'is' if len(uncertified) == 1 else 'are'} not certified.", join(uncertified)))
        else:
            rows.append(measure("DT-AQ-1", "Tables", "certified",
                                f"Every table the analysis reads is certified: "
                                f"{join(table_words(d(), t) for t in a['tables'])}.", join(a["tables"])))
        forms = [(m["table_id"], m["expression"])] + ([CORE_FORMS[m["id"]]] if m["id"] in CORE_FORMS else [])
        defined = " or ".join(f"{e} on {table_words(d(), t)}" for t, e in forms)
        if any(_norm(e) == _norm(a["expression"]) for _, e in forms):
            rows.append(measure("DT-AQ-2", "Metric", "as defined",
                                f"{m['id']} {m['name']} is worked out as {a['expression']}, as its definition does "
                                f"({defined}).", m["id"]))
        else:
            rows.append(measure("DT-AQ-2", "Metric", "differs",
                                f"{m['id']} {m['name']} is worked out as {a['expression']}, and its definition is "
                                f"{defined}.", m["id"]))
        if not a["joins"]:
            rows.append(measure("DT-AQ-3", "Joins", "no join", "The analysis joins no tables.", a["id"]))
        else:
            fan = [j for j in a["joins"] if not set(KEYS.get(j["to"], [])) <= set(j["on"])]
            if fan:
                j = fan[0]
                rows.append(measure("DT-AQ-3", "Joins", "multiplies rows",
                                    f"The join of {table_words(d(), j['from'])} to {table_words(d(), j['to'])} is on "
                                    f"{join(j['on'])}, and the unique key of {table_words(d(), j['to'])} is "
                                    f"{join(KEYS[j['to']])}, so each row of {table_words(d(), j['from'])} is repeated "
                                    f"for every matching row.", a["id"]))
            else:
                rows.append(measure("DT-AQ-3", "Joins", "no fan-out",
                                    "Each join is on the whole unique key of the table it joins to.", a["id"]))
        needed = [(t, STANDARD_FILTERS[t]) for t in a["tables"] if t in STANDARD_FILTERS]
        applied = {_norm(f) for f in a["filters"]}
        left_out = [(t, f) for t, f in needed if _norm(f) not in applied]
        if not needed:
            rows.append(measure("DT-AQ-4", "Standard filter", "none needed",
                                "No table the analysis reads has a standard filter.", a["id"]))
        elif left_out:
            rows.append(measure("DT-AQ-4", "Standard filter", "missing",
                                "; ".join(f"{table_words(d(), t)} has the standard filter {f}, and the analysis does "
                                          "not apply it" for t, f in left_out) + ".", a["id"]))
        else:
            rows.append(measure("DT-AQ-4", "Standard filter", "applied",
                                "The analysis applies the standard filter: "
                                + "; ".join(f"{f} on {table_words(d(), t)}" for t, f in needed) + ".", a["id"]))
        today = st.settings.company_today
        first, last = last_full_month(today)
        cert = certified_figure(m["id"], today)
        stated = a["stated_total"]
        gap = abs(stated - cert)
        pct = gap / cert * 100 if cert else 0.0
        places = 2 if m["unit"] == "USD" else 6
        rounded, allowed = round(gap, places), round(cert * TOLERANCE, places)
        within = rounded <= allowed
        words = (f"The analysis states {figure(m['id'], stated)} for {last.strftime('%B')} {last.year}, and the "
                 f"certified figure of {m['id']} {m['name']} on {table_words(d(), m['table_id'])} is "
                 f"{figure(m['id'], cert)}")
        if gap == 0:
            rows.append(measure("DT-AQ-5", "Total", "matches", f"{words}: the same.", m["table_id"]))
        elif within:
            exact = ", exactly the tolerance, which matches" if rounded == allowed else \
                f", within the tolerance of {TOLERANCE * 100:.1f}%"
            rows.append(measure("DT-AQ-5", "Total", "matches", f"{words}: {pct:.2f}% apart{exact}.", m["table_id"]))
        else:
            side = "above" if stated > cert else "below"
            rows.append(measure("DT-AQ-5", "Total", "does not match",
                                f"{words}: {pct:.2f}% {side} it, more than the tolerance of {TOLERANCE * 100:.1f}%.",
                                m["table_id"]))
        facts = [("analysis", a["title"]), ("analyst", named(d(), a["analyst_id"])),
                 ("metric", f"{m['id']} {m['name']}"),
                 ("period", f"{long_date(first.isoformat())} to {long_date(last.isoformat())}"),
                 ("query", a["query"]), ("drafted", long_time(a["drafted_at"])), ("status", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_company": worked(
            long_date(today.isoformat()), facts, rows,
            decision_note="The system changes no analysis and shares nothing: the analyst decides what to fix.")}

    @reg(app, "get", "/analyses/rules", "get_analysis_check_rules", "Get the rules of an analysis query check",
         "Read the rules of an analysis query check, DT-AQ-1 to DT-AQ-5, each with its id, title and words: tables, "
         "metric, joins, standard filter and total. It judges no analysis.")
    def get_analysis_check_rules():
        return listing(list(d().get("rp_analysis_rules", {}).values()),
                       sentence="The rules of an analysis query check are DT-AQ-1 to DT-AQ-5.")

    aid_p = Path(..., description="The drafted analysis's id, for example DTAN-101.")

    @reg(app, "get", "/analyses/{analysis_id}/review", "get_analysis_review",
         "Get one drafted analysis with its query check worked out",
         "Read one drafted analysis whole, in one call, with its query check worked out. First the analysis as drafted: "
         "the analyst, the title, the metric, the period, the tables it reads, its expression, its joins, its filters, "
         "the total it states and the query. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (analysis, analyst, metric, period, query, drafted, status); and measures, one for each rule "
         "DT-AQ-1 to DT-AQ-5 in order, each with a standing in the words of the marks (certified, uncertified, as "
         "defined, differs, no join, no fan-out, multiplies rows, applied, missing, none needed, matches, does not "
         "match), a sentence and a source. A total exactly 0.5% from the certified figure matches. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_analysis_review(analysis_id: str = aid_p):
        return whole(analysis_or_404(analysis_id))

    draft_operations(app, st, path="/analyses/{analysis_id}/query-checks", id_name="analysis_id",
                     id_example="DTAN-101", record_or_404=analysis_or_404, review_of=whole,
                     field="check_drafts", label="query_checks",
                     what="analysis query check", list_op="list_query_checks", save_op="save_query_check",
                     for_whom="analyst", marks=MARKS, proposals=PROPOSALS, item_words="a rule of the check",
                     model_name="QueryCheck",
                     unchanged="The analysis and its query are unchanged, and nothing is shared.")

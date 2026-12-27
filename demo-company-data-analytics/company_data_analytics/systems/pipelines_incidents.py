"""Pipelines and data quality, the quality incidents part: the brief rules DT-QI-1 to DT-QI-4, the monitors and the
quality incidents. One read gives the whole brief: the first bad run from the monitor's readings, the likely cause from
the change log, and the tables and dashboards the incident reaches by the lineage. Nothing here changes data, reruns a
pipeline or tells anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import downstream, table_of, table_words
from ..seed_common import long_date, long_time
from ..seed_pipelines_runs import changes_between
from ..seed_register import named
from ..seed_reporting import dashboards_reading
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("found", "not found", "affected", "none affected", "owner missing")
PROPOSALS = ("for the data engineer, the records do not show the first bad run or its cause: look into it before acting",
             "for the data engineer, act on the incident, and for the data governance lead, name the owner that is "
             "missing",
             "for the data engineer, act on the incident from the brief")
DRAFTS = {"brief_drafts": "quality_incident_briefs"}


def amount(value, unit: str) -> str:
    return f"{value:.1f}%" if unit == "%" else f"{value:,}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def incident_or_404(ident: str) -> dict:
        i = d().get("pi_quality_incidents", {}).get(ident.strip().upper())
        if i is None:
            raise not_found("quality incident", ident.strip().upper(),
                            "The pipelines and data quality system holds no quality incident with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return i

    def today() -> str:
        return st.settings.company_today.isoformat()

    def pipeline_words(pid) -> str:
        p = d().get("pi_pipelines", {}).get(pid)
        return f"{pid} {p['name']}" if p else str(pid)

    def breaks(m: dict, value) -> bool:
        return value < m["limit"] if m["limit_kind"] == "at least" else value > m["limit"]

    def reading(m: dict, value) -> str:
        return m["measure"].format(amount(value, m["unit"]))

    def limit_words(m: dict) -> str:
        return f"{m['limit_kind']} {reading(m, m['limit'])}"

    def started(run_id: str) -> str:
        run = d().get("pi_runs", {}).get(run_id, {})
        return long_time(run["started_at"]) if run else "at a time not on file"

    def owner_words(owner_id) -> str:
        return f"owned by {named(d(), owner_id)}" if owner_id else "with no owner on file"

    def first_bad(m: dict) -> tuple:
        """The index of the first bad reading of the stretch that runs to the latest, or None when every one is bad.
        Gives -1 when the latest reading does not break the limit."""
        readings = m["readings"]
        if not readings or not breaks(m, readings[-1]["value"]):
            return -1
        n = len(readings) - 1
        while n > 0 and breaks(m, readings[n - 1]["value"]):
            n -= 1
        return None if n == 0 else n

    def brief(i: dict) -> tuple:
        m = d()["pi_monitors"][i["monitor_id"]]
        table, readings = m["table_id"], m["readings"]
        beyond = "below" if m["limit_kind"] == "at least" else "above"
        n = first_bad(m)
        rows = []
        bad_run, good_run = None, None
        if n is None:
            r0 = readings[0]
            rows.append(measure("DT-QI-1", "The first bad run", "not found",
                                f"Every run of the run log breaks the limit: the first, {r0['run_id']}, started "
                                f"{started(r0['run_id'])}, gave {reading(m, r0['value'])}, {beyond} the limit of "
                                f"{limit_words(m)}. The first bad run is earlier than the log and is not found.",
                                join(r["run_id"] for r in readings)))
        elif n == -1:
            last = readings[-1]
            rows.append(measure("DT-QI-1", "The first bad run", "not found",
                                f"The latest run, {last['run_id']}, started {started(last['run_id'])}, gave "
                                f"{reading(m, last['value'])}, within the limit of {limit_words(m)}, so no bad run is "
                                "found.", last["run_id"]))
        else:
            bad, good = readings[n], readings[n - 1]
            bad_run, good_run = bad["run_id"], good["run_id"]
            on = (f"exactly the limit, which does not break it" if good["value"] == m["limit"]
                  else "within the limit")
            rows.append(measure("DT-QI-1", "The first bad run", "found",
                                f"{bad_run} of {pipeline_words(m['pipeline_id'])}, started {started(bad_run)}, is the "
                                f"first bad run, with {reading(m, bad['value'])}, {beyond} the limit of "
                                f"{limit_words(m)}. The run before it, {good_run}, started {started(good_run)}, gave "
                                f"{reading(m, good['value'])}, {on}.", f"{good_run}; {bad_run}",
                                first_bad_run=bad_run))
        if bad_run:
            runs = d()["pi_runs"]
            changes = changes_between(d(), m["pipeline_id"], runs[good_run]["started_at"], runs[bad_run]["started_at"])
            if changes:
                said = []
                for c in changes:
                    who = (f"merged by {named(d(), c['made_by'])}" if c["made_by"] else
                           "seen by the pipeline's schema reader")
                    said.append(f"{c['id']}, a {c['kind']} {who} on {long_time(c['at'])}: {c['what'].rstrip('.')}")
                rows.append(measure("DT-QI-2", "The likely cause", "found",
                                    f"Between the last good run {good_run} and the first bad run {bad_run}, the change log "
                                    f"holds {plural(len(changes), 'change')}: " + "; ".join(said) + ".",
                                    join(c["id"] for c in changes)))
            else:
                rows.append(measure("DT-QI-2", "The likely cause", "not found",
                                    f"The change log holds no change to {pipeline_words(m['pipeline_id'])} between the "
                                    f"last good run {good_run}, started {started(good_run)}, and the first bad run "
                                    f"{bad_run}, started {started(bad_run)}: the cause is not on file.", "the change log"))
        else:
            rows.append(measure("DT-QI-2", "The likely cause", "not found",
                                "The first bad run is not found, so the window in which a change would sit is not known: "
                                "the cause is not on file.", "the change log"))
        tables = downstream(d(), table)
        if tables:
            held = [table_of(d(), t) for t in tables]
            missing = [t for t in held if not t["owner_id"]]
            rows.append(measure("DT-QI-3", "The affected tables", "owner missing" if missing else "affected",
                                f"{plural(len(held), 'table is', 'tables are')} built from {table_words(d(), table)}: "
                                + "; ".join(f"{t['id']} {t['name']}, {owner_words(t['owner_id'])}" for t in held) + ".",
                                join(tables)))
        else:
            rows.append(measure("DT-QI-3", "The affected tables", "none affected",
                                f"No table is built from {table_words(d(), table)}.", table))
        boards = dashboards_reading(d(), [table] + tables)
        if boards:
            missing = [b for b in boards if not b["owner_id"]]
            rows.append(measure("DT-QI-4", "The affected dashboards", "owner missing" if missing else "affected",
                                f"{plural(len(boards), 'dashboard reads', 'dashboards read')} "
                                f"{table_words(d(), table)} or an affected table: "
                                + "; ".join(f"{b['id']} {b['name']}, {owner_words(b['owner_id'])}" for b in boards) + ".",
                                join(b["id"] for b in boards)))
        else:
            rows.append(measure("DT-QI-4", "The affected dashboards", "none affected",
                                f"No dashboard reads {table_words(d(), table)} or an affected table.", table))
        return rows, m

    def whole(i: dict) -> dict:
        rows, m = brief(i)
        pipe = d().get("pi_pipelines", {}).get(m["pipeline_id"], {})
        facts = [("table", table_words(d(), m["table_id"])),
                 ("monitor", f"{m['id']}, {limit_words(m)}"),
                 ("pipeline", f"{pipeline_words(m['pipeline_id'])}, owned by {named(d(), pipe.get('owner_id'))}"),
                 ("opened", long_time(i["opened_at"])), ("status", i["status"])]
        return {**received_only(i, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows, monitor=m,
            decision_note="The system changes no data and reruns nothing: the data engineer acts.")}

    @reg(app, "get", "/quality-incidents/rules", "get_quality_incident_rules", "Get the rules of a quality incident brief",
         "Read the rules of a quality incident brief, DT-QI-1 to DT-QI-4, each with its id, title and words: the first bad "
         "run, the likely cause, the affected tables and the affected dashboards. It judges no incident.")
    def get_quality_incident_rules():
        return listing(list(d().get("pi_quality_rules", {}).values()),
                       sentence="The rules of a quality incident brief are DT-QI-1 to DT-QI-4.")

    @reg(app, "get", "/monitors", "list_monitors", "List the data quality monitors",
         "List the data quality monitors: id, table_id, pipeline_id, the measure watched, the kind of limit (at least or "
         "at most), the limit and its unit, the column it watches (or null), and the readings, one for each run of the pipeline, oldest first, each with "
         "its run_id and value. A monitor switched on by decide_check_proposal has no reading. No filter. It reads only.")
    def list_monitors():
        items = list(d().get("pi_monitors", {}).values())
        return listing(items, sentence=f"{len(items)} monitors are on record.")

    iid_p = Path(..., description="The quality incident's id, for example DTI-401.")

    @reg(app, "get", "/quality-incidents/{quality_incident_id}/review", "get_quality_incident_review",
         "Get one quality incident with its brief worked out",
         "Read one quality incident whole, in one call, with its brief worked out. First the incident as opened: the "
         "monitor it was opened from, when, its status and, once it is closed, the decision with the cause and what was done. "
         "Then, under added_by_the_company: the day of the review; the "
         "facts the reply opens with (table, monitor, pipeline, opened, status); the monitor with its readings; and "
         "measures, one for each rule DT-QI-1 to DT-QI-4 in order, each with a standing in the words of the marks (found, "
         "not found, affected, none affected, owner missing), a sentence and a source: the first bad run, from the "
         "readings; the likely cause, from the change log between the last good run and the first bad run; the tables "
         "built from the monitored table, by the lineage, each with its owner; and the dashboards that read any of them, "
         "each with its owner. A reading exactly on the limit does not break it. The read changes no data and reruns "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_quality_incident_review(quality_incident_id: str = iid_p):
        return whole(incident_or_404(quality_incident_id))

    draft_operations(app, st, path="/quality-incidents/{quality_incident_id}/briefs", id_name="quality_incident_id",
                     id_example="DTI-401", record_or_404=incident_or_404, review_of=whole, field="brief_drafts",
                     label="quality_incident_briefs", what="quality incident brief",
                     list_op="list_quality_incident_briefs", save_op="save_quality_incident_brief",
                     for_whom="data engineer", marks=MARKS, proposals=PROPOSALS, item_words="a rule of the brief",
                     model_name="QualityIncidentBrief",
                     unchanged="The incident, the data and the pipeline are unchanged; nothing is rerun and no one is "
                               "told.")

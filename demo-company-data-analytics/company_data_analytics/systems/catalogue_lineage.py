"""Data catalogue, the lineage part: the lineage rules DT-LG-1 to DT-LG-4, the lineage graph and the lineage checks. One
read gives each critical table of a domain, and each dashboard that reads one, traced back to source through the
lineage graph against the table inventory and the job inventory: traced, missing lineage or broken lineage, each with
its owner. Nothing here records, repairs or changes lineage.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("traced", "missing lineage", "broken lineage")
PROPOSALS = ("for the data steward, find how each table or dashboard with missing lineage is built and have its "
             "lineage recorded",
             "for the data steward, investigate each break in the lineage back to source",
             "for the data steward, nothing to investigate: every critical table and dashboard traces back to source")
DRAFTS = {"lineage_drafts": "lineage_gap_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def check_or_404(ident: str) -> dict:
        c = d().get("ca_lineage_checks", {}).get(ident.strip().upper())
        if c is None:
            raise not_found("lineage check", ident.strip().upper(),
                            "The data catalogue holds no lineage check with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return c

    def words(asset_id: str) -> str:
        if asset_id in d().get("ca_tables", {}):
            return table_words(d(), asset_id)
        b = d().get("rp_dashboards", {}).get(asset_id, {})
        return f"{asset_id} {b.get('name', '')}".strip()

    def job_words(job_id: str) -> str:
        p = d().get("pi_pipelines", {}).get(job_id)
        return f"{job_id} {p['name']}" if p else job_id

    def trace(asset_id: str, seen=()) -> tuple:
        """(standing, sentence) of one table or dashboard, traced back to source."""
        tables, pipes = d()["ca_tables"], d().get("pi_pipelines", {})
        t = tables.get(asset_id)
        if t is not None and t["layer"] == "source":
            if t["pipeline_id"] in pipes:
                return "traced", f"{asset_id} is a source table loaded by {job_words(t['pipeline_id'])}"
            return "broken lineage", (f"{asset_id} is a source table loaded by {t['pipeline_id'] or 'no job'}, which "
                                      f"the job inventory does not hold")
        parents = t["built_from"] if t is not None else d()["rp_dashboards"][asset_id]["reads"]
        verb = "is built from" if t is not None else "reads"
        if not parents:
            return "missing lineage", f"{asset_id} is not a source table and has nothing on file it is built from"
        edges = {e["from_id"]: e for e in d().get("ca_lineage_edges", {}).values() if e["to_id"] == asset_id}
        lost = [p for p in parents if p not in edges]
        if lost:
            return "missing lineage", (f"the inventory says {asset_id} {verb} {join(lost)}, but the lineage graph holds "
                                       f"no edge for {'it' if len(lost) == 1 else 'them'}")
        bad_jobs = [e for e in edges.values() if e["job_id"] and e["job_id"] not in pipes]
        if bad_jobs:
            e = bad_jobs[0]
            return "broken lineage", (f"{asset_id} {verb} {e['from_id']} by the job {e['job_id']}, which the job "
                                      f"inventory does not hold")
        steps = []
        for p in parents:
            if p in seen:
                continue
            standing, said = trace(p, seen + (asset_id,))
            if standing != "traced":
                kind = "missing" if standing == "missing lineage" else "broken"
                return "broken lineage", f"{asset_id} {verb} {p}, whose own lineage is {kind}: {said}"
            via = f" by {edges[p]['job_id']}" if edges[p]["job_id"] else ""
            steps.append(f"{p}{via}; {said}")
        if t is None:
            return "traced", f"{asset_id} reads {join(parents)}, {'each ' if len(parents) > 1 else ''}traced back to source"
        return "traced", f"{asset_id} {verb} " + "; and ".join(steps)

    def whole(c: dict) -> dict:
        tables = [t for t in d()["ca_tables"].values() if t["domain_id"] == c["domain_id"] and t["critical"]]
        ids = {t["id"] for t in tables}
        boards = [b for b in d()["rp_dashboards"].values() if any(r in ids for r in b["reads"])]
        rows = []
        for asset_id, owner in [(t["id"], t["owner_id"]) for t in tables] + [(b["id"], b["owner_id"]) for b in boards]:
            standing, said = trace(asset_id)
            owned = f"owner {named(d(), owner)}" if owner else "with no owner on file"
            title = words(asset_id)[len(asset_id) + 1:]
            rows.append(measure(asset_id, title, standing, f"{words(asset_id)}, {owned}: {said}.", asset_id))
        dom = d()["ca_domains"][c["domain_id"]]
        facts = [("domain", f"{dom['id']} {dom['name']}"), ("critical tables", str(len(tables))),
                 ("dashboards reading them", str(len(boards))), ("steward", named(d(), c["steward_id"])),
                 ("opened", long_time(c["opened_at"])), ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system records, repairs and changes no lineage: the data steward investigates.")}

    @reg(app, "get", "/lineage-checks/rules", "get_lineage_rules", "Get the rules of a lineage gap check",
         "Read the rules of a lineage gap check, DT-LG-1 to DT-LG-4, each with its id, title and words: traced to "
         "source, missing lineage, broken lineage and in scope. It judges no check.")
    def get_lineage_rules():
        return listing(list(d().get("ca_lineage_rules", {}).values()),
                       sentence="The rules of a lineage gap check are DT-LG-1 to DT-LG-4.")

    @reg(app, "get", "/lineage-edges", "list_lineage_edges", "List the edges of the lineage graph",
         "List the edges of the lineage graph as the catalogue harvested them: id, from_id (a table), to_id (a table or "
         "a dashboard) and job_id (null where a dashboard reads a table). No filter. It reads only.")
    def list_lineage_edges():
        items = list(d().get("ca_lineage_edges", {}).values())
        return listing(items, sentence=f"The lineage graph holds {len(items)} edges.")

    cid_p = Path(..., description="The lineage check's id, for example DTLC-801.")

    @reg(app, "get", "/lineage-checks/{lineage_check_id}/review", "get_lineage_check_review",
         "Get one lineage check with each critical table and dashboard traced back to source",
         "Read one lineage check whole, in one call. First the check as opened: its domain, its steward, when and its "
         "status. Then, under added_by_the_company: the day of the review; the facts the reply opens with (domain, "
         "critical tables, dashboards reading them, steward, opened, status); and measures, first one for each critical "
         "table of the domain, then one for each dashboard that reads one, each with the table's or dashboard's id as "
         "the item, its name as the title, a standing in the words of the marks (traced, missing lineage, broken "
         "lineage), a sentence with its owner and the chain back to source or where it stops, and a source. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_lineage_check_review(lineage_check_id: str = cid_p):
        return whole(check_or_404(lineage_check_id))

    draft_operations(app, st, path="/lineage-checks/{lineage_check_id}/gap-lists", id_name="lineage_check_id",
                     id_example="DTLC-801", record_or_404=check_or_404, review_of=whole, field="lineage_drafts",
                     label="lineage_gap_lists", what="lineage gap list", list_op="list_lineage_gap_lists",
                     save_op="save_lineage_gap_list", for_whom="data steward", marks=MARKS, proposals=PROPOSALS,
                     item_words="a critical table or a dashboard", model_name="LineageGapList",
                     unchanged="The lineage graph and the inventory are unchanged.")

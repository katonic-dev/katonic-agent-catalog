"""Pipelines and data quality, the run log and the change log: the runs of the pipelines with their steps and logs, and
the changes made to the pipelines' code or seen in their sources' schemas. Three reads. Nothing here reruns a pipeline or
changes a record.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_pipelines_runs import CHANGES_SET, RUNS_SET


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    run_fields = ("id, pipeline_id, started_at, status (succeeded or failed), rows_loaded, steps (each with its name, its "
                  "status, succeeded, failed or skipped, and the error it recorded, with its kind and message, or null), "
                  "and log, the lines of the run's log")

    @reg(app, "get", "/runs", "list_runs", "List the runs of the pipelines",
         f"List the runs of the run log, each with these fields: {run_fields}. No filter. It reads only.")
    def list_runs():
        items = [{k: v for k, v in r.items() if not k.endswith("_drafts")} for r in d().get(RUNS_SET, {}).values()]
        return listing(items, sentence=f"The run log holds {len(items)} runs.")

    @reg(app, "get", "/runs/{run_id}", "get_run", "Get one run of a pipeline",
         f"Read one run of the run log with these fields: {run_fields}. An id the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_run(run_id: str = Path(..., description="The run's id, for example DTR-201.")):
        record = d().get(RUNS_SET, {}).get(run_id.strip().upper())
        if record is None:
            raise not_found("run", run_id.strip().upper(), "The run log holds no run with that id.")
        return {k: v for k, v in record.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/changes", "list_pipeline_changes", "List the changes of the change log",
         "List the changes the change log holds, each with these fields: id, pipeline_id, kind (code change or source "
         "schema change), at, made_by (the person who merged a code change, or null where the pipeline's schema reader "
         "saw a change in the source) and what changed. No filter. It reads only.")
    def list_pipeline_changes():
        items = list(d().get(CHANGES_SET, {}).values())
        return listing(items, sentence=f"The change log holds {len(items)} changes.")

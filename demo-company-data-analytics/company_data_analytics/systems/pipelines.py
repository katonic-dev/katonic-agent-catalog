"""Pipelines and data quality, the base. The pipelines and data quality system: the pipelines that load and transform the
company's data, each with its schedule and owner, their run logs, the transformation code with its tests and pull
requests, the schema changes, and the quality checks, monitor alerts and incidents. The base holds the pipelines; each
agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_pipelines import SET
from .shared import parts_of

KEY = "pipelines"
TITLE = "Pipelines and data quality"
LINE = (
    "The pipelines and data quality system: the pipelines that load and transform the company's data, "
    "each with its schedule and owner, their run logs, the transformation code with its tests and pull "
    "requests, the schema changes, and the quality checks, monitor alerts and incidents.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The pipelines and data quality system of the simulated company. It holds the pipelines, each with its "
        "schedule and owner. Beside them it holds the records each agent reads, under added_by_the_company with "
        "every rule measured. The saves are drafts for a named person. A schema change is approved, a change "
        "notice sent, a check switched on and a quality incident closed only by an operation marked (change), in "
        "the name of a member of staff: get_pipelines_authority_rules says who decides. No operation reruns or "
        "redeploys a pipeline, merges code or sends a real message."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/pipelines", "list_pipelines", "List the pipelines",
         "List the pipelines the pipelines and data quality system holds, each with these fields: id, name, schedule, owner_id. No filter. "
         "It reads only.")
    def list_pipelines():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} pipelines.")

    @reg(app, "get", "/pipelines/{pipeline_id}", "get_pipeline", "Get one pipeline",
         "Read one pipeline with these fields: id, name, schedule, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_pipeline(pipeline_id: str = Path(..., description="The pipeline id, for example DTP-1.")):
        record = d().get(SET, {}).get(pipeline_id.strip().upper())
        if record is None:
            raise not_found("pipeline", pipeline_id.strip().upper(),
                            "The pipelines are DTP-1 to DTP-8.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app

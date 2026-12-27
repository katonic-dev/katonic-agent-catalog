"""Security monitoring, the base. The security monitoring system: the log sources the security team collects, each with
its kind and its owner. The base holds the log sources; each agent's part registers its own operations on the same
app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_monitoring import SET
from .shared import parts_of

KEY = "monitoring"
TITLE = "Security monitoring"
LINE = (
    "The security monitoring system: the log sources the security team collects, each with its kind and "
    "its owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The security monitoring system of the simulated company. It holds the log sources the security team "
        "collects, each with its owner. Beside them it holds the records each agent reads, under "
        "added_by_the_company with every rule measured. The saves are drafts for a named person. An alert is "
        "settled and a containment approved only by an operation marked (change), in the name of a member of staff: "
        "get_monitoring_authority_rules says who decides. No operation isolates a host, disables an account or "
        "deploys a rule."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/log-sources", "list_log_sources", "List the log sources",
         "List the log sources the security monitoring system holds, each with these fields: id, name, kind, owner_id. No filter. "
         "It reads only.")
    def list_log_sources():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} log sources.")

    @reg(app, "get", "/log-sources/{log_source_id}", "get_log_source", "Get one log source",
         "Read one log source with these fields: id, name, kind, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_log_source(log_source_id: str = Path(..., description="The log source id, for example SELS-1.")):
        record = d().get(SET, {}).get(log_source_id.strip().upper())
        if record is None:
            raise not_found("log source", log_source_id.strip().upper(),
                            "The log sources are SELS-1 to SELS-6.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app

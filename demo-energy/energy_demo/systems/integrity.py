"""Integrity: the assets of the installation with their integrity programme and their inspection and test records, and the
planned shutdowns with their work lists.

The integrity check of an asset (integrity_assets) and the scope review of a shutdown (integrity_shutdowns) register their
operations on this app. The one decision is the technical authority's on a deferral request (integrity_deferrals). Nothing
here declares an asset fit for service, closes a finding or freezes a scope.
"""

from __future__ import annotations

from fastapi import HTTPException, Path

from ..common import Ctx, listing, make_subapp, reg
from . import (decisions, integrity_annulus, integrity_assets, integrity_backlog, integrity_deferrals, integrity_failures,
               integrity_pipelines, integrity_shutdowns)

KEY = "integrity"
TITLE = "Integrity"
LINE = ("Asset integrity and maintenance: the assets with their integrity programme, inspection and test records and "
        "deferrals, and the planned shutdowns with their work lists and the scope rules.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The integrity system of the simulated oil and gas company. It holds the wells and equipment of the Tolland Alpha "
        "installation, each with the tasks of its integrity programme and their intervals, its inspection and test records "
        "with their results, and any approved deferral; the integrity programme rules IP-1 to IP-4; the planned shutdowns, "
        "each with its freeze date, its work list and its approved scope changes; the shutdown scope rules SS-1 to SS-4; the "
        "maintenance work orders, each with its element group, estimated hours, due date and any approved deferral, the "
        "weekly backlog reports and the safety-critical backlog rules BKL-1 to BKL-4, and the requests to defer "
        "safety-critical maintenance with the deferral procedure MDR-1 to MDR-5; and the annulus pressure surveys of the "
        "wells with the annulus pressure rules ANP-1 to ANP-4; and the inline inspection runs of the pipelines with "
        "their anomalies and the anomaly response rules PIA-1 to PIA-4; and the equipment failures with the records behind "
        "them, the failure mode library and the failure cause rules EFC-1 to EFC-3. The saves are drafts. One "
        "operation is a change: the technical authority grants or refuses a deferral request, under the decision rules read "
        "with get_integrity_authority_rules. Nothing here declares an asset fit for service, completes a work order, "
        "approves a scope or closes a failure."))
    st = ctx.store

    def one(records: str, kind: str, ident: str) -> dict:
        r = st.data.get(records, {}).get(ident.strip().upper())
        if r is None:
            raise HTTPException(404, f"No {kind} with id {ident.strip().upper()}. The integrity system holds no {kind} with "
                                     "that id. Nothing else was looked up and nothing was saved.")
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/assets", "list_assets", "List the assets of the installation",
         "List every asset as held: id, name, kind, installation, the tasks of its integrity programme with their intervals "
         "in months, its inspection and test records (record id, task, date, pass or fail, by) and its deferrals. It reads "
         "only and works nothing out: the integrity check read does that.")
    def list_assets():
        return listing([{k: v for k, v in a.items() if not k.endswith("_drafts")} for a in st.data["in_assets"].values()])

    @reg(app, "get", "/assets/{asset_id}", "get_asset", "Get one asset as held",
         "Read one asset as held: id, name, kind, installation, the tasks of its integrity programme with their intervals, "
         "its inspection and test records and its deferrals. An id the system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_asset(asset_id: str = Path(..., description="The asset's id, for example AST-2201.")):
        return one("in_assets", "asset", asset_id)

    @reg(app, "get", "/programme-rules", "get_programme_rules", "Get the integrity programme rules IP-1 to IP-4",
         "Read the integrity programme rules IP-1 to IP-4, each with its id, title and words. It judges no asset.")
    def get_programme_rules():
        return listing(list(st.data["in_programme_rules"].values()))

    @reg(app, "get", "/shutdowns/{shutdown_id}", "get_shutdown", "Get one planned shutdown as held",
         "Read one planned shutdown as held: id, name, installation, freeze date, start date, length in days, the approved "
         "scope changes, and the work list, each item with its asset, the date it was added, its category and its "
         "justification. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_shutdown(shutdown_id: str = Path(..., description="The shutdown's id, for example TAR-7101.")):
        return one("in_shutdowns", "planned shutdown", shutdown_id)

    @reg(app, "get", "/scope-rules", "get_scope_rules", "Get the shutdown scope rules SS-1 to SS-4",
         "Read the shutdown scope rules SS-1 to SS-4, each with its id, title and words. It judges no work list.")
    def get_scope_rules():
        return listing(list(st.data["in_scope_rules"].values()))

    integrity_assets.register(app, ctx)
    integrity_shutdowns.register(app, ctx)
    integrity_backlog.register(app, ctx)
    integrity_deferrals.register(app, ctx)
    integrity_annulus.register(app, ctx)
    integrity_pipelines.register(app, ctx)
    integrity_failures.register(app, ctx)
    decisions.register_authority_rules(app, st, KEY)
    return app

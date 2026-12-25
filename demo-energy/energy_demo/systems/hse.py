"""HSE: health, safety and environment. The contractors' prequalification submissions, the incidents with their reports,
statements and actions, and the safety procedures SP-1 to SP-24.

Each part registers its operations on this app from a module of its own. The investigation lead sends a saved notice to the
regulator. Nothing here prequalifies a contractor, closes an investigation or changes a procedure.
"""

from __future__ import annotations

import importlib

from ..common import Ctx, make_subapp

KEY = "hse"
TITLE = "HSE"
LINE = ("Health, safety and environment: contractor prequalification, incidents with their statements and actions, and the "
        "safety procedures.")
PARTS = ["hse_prequalification", "hse_incidents", "hse_procedures", "hse_releases", "hse_leaks", "hse_water",
         "hse_notices"]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The HSE system of the simulated oil and gas company. It holds the contractors' prequalification submissions with their "
        "insurance, HSE certificate, safety record, trade certificates and declaration, and the requirements PQ-1 to PQ-6; the "
        "incidents with their report entries, witness statements, actions and any notification to the regulator, and the "
        "investigation rules IS-1 to IS-5; the safety procedures SP-1 to SP-24; and the release records with the process "
        "safety event rules PST-1 to PST-5; the methane leak detection surveys with the leak repair rules MLR-1 to "
        "MLR-4; and the produced water discharge records with the produced water rules PWD-1 to PWD-4. The saves are drafts. One "
        "operation changes a record: a named investigation lead sends a saved notice of an incident to the regulator, held to the "
        "decision rules AR-1, AR-2, AR-3 and AR-15. Nothing here prequalifies a contractor, closes an investigation, confirms a "
        "tier or changes a procedure."))
    for name in PARTS:
        importlib.import_module(f"{__package__}.{name}").register(app, ctx)
    return app

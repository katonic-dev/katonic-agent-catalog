"""QMS: the company's quality management system. Each agent that works on QMS records registers its operations from a
module of its own (qms_<part>.py), listed in PARTS."""

from __future__ import annotations

from ..common import Ctx, make_subapp
from . import (qms_approvals, qms_decisions, qms_declarations, qms_first_article, qms_gauges, qms_inspection, qms_ncr,
               qms_notices, qms_patterns, qms_procedures, qms_scar, qms_trends, qms_warranty)

KEY = "qms"
TITLE = "QMS"
LINE = "Quality management: specifications, gauges, inspection records and non-conformance reports."

PARTS: list = [qms_ncr, qms_scar, qms_warranty, qms_procedures, qms_gauges, qms_inspection, qms_patterns, qms_approvals,
               qms_notices, qms_first_article, qms_trends, qms_declarations, qms_decisions]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The quality management system of the simulated manufacturer. It holds the specifications of the inspected "
        "characteristics with their class, the gauges with their calibration dates, the rework instructions, the "
        "non-conformance reports with their inspection measurements, the corrective action requests to suppliers, the units shipped with the warranty claims on them, and the other quality records the agents read. It reads "
        "the ERP's master data and changes none of it. For each case one read gives the whole case with every rule worked "
        "out under added_by_the_company. The saves are drafts. A containment, a disposition, a notice "
        "to a supplier, an effectiveness check and a decision on a warranty claim are changes: each is made in the name of a "
        "member of staff, given by employee id, and refused when a decision rule forbids it."))
    for part in PARTS:
        part.register(app, ctx)
    return app

"""Compliance: the regulators' publications and the obligations register, the returns owed to the regulator, data subject
requests with the privacy procedure and the data map, and the staff policies. Four parts, each in a file of its own."""

from __future__ import annotations

from ..common import Ctx, make_subapp
from . import compliance_policies, compliance_privacy, compliance_regulatory, compliance_returns

KEY = "compliance"
TITLE = "Compliance"
LINE = ("The publications of the two simulated regulators with the obligations register, the returns owed to the Meridia Communications "
        "Authority with their formats and every figure worked out, data subject requests with the privacy procedure and the data "
        "map, and the staff policies as numbered sections.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The compliance system of the simulated operator. The Meridia Communications Authority (MCA) and the Meridia Data "
        "Protection Office (MDPO) are simulated regulators. The system holds their publications of the last weeks and the "
        "operator's obligations register; the returns owed to the MCA, with the format of each, and every figure a format asks "
        "for, worked out from the records of the assurance, care, customer and performance systems; data subject requests, with "
        "the privacy procedure, the data map, and for each request where the customer's records are, counted and dated; and the "
        "staff policies and procedures as numbered sections. The system does the sums, the counts and the dates. It does not say "
        "which obligation a publication bears on, it reads no note, it leaves no record out of a figure on its own reading, and "
        "it does not say what is released or erased. A draft changes nothing else. The four changes (noting a publication, "
        "submitting a return, releasing a response, erasing records) are for a named person and are given to no agent. Nothing "
        "real is sent to any regulator or any person."))
    compliance_regulatory.register(app, ctx)
    compliance_returns.register(app, ctx)
    compliance_privacy.register(app, ctx)
    compliance_policies.register(app, ctx)
    return app

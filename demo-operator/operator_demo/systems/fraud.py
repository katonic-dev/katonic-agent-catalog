"""Fraud: the fraud patterns and the flagged accounts, SIM swap requests, and scam reports. Three parts, each in a file of its own."""

from __future__ import annotations

from ..common import Ctx, make_subapp
from . import fraud_patterns, fraud_scams, fraud_swaps

KEY = "fraud"
TITLE = "Fraud"
LINE = ("The written fraud patterns with their measures and the accounts the night's screening put up, SIM swap requests with the "
        "identity procedure and the network's record of the last SIM change, and scam reports with the categories and the blocking procedure.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The fraud system of the simulated operator. It measures the written fraud patterns on an account, compares a SIM swap "
        "request with the account field by field and counts the hours since the last SIM change, and groups and counts scam "
        "reports by sender. It measures, compares and counts. It does not read a note or a document, it does not say what a "
        "pattern means, and it says of no person that they committed fraud. Every read returns the account, the customer and the "
        "lines it concerns whole. A draft changes nothing else. The three changes are for a named member of staff. The look-up of "
        "the last SIM change has the shape of the public CAMARA SIM Swap API; the operator is not an implementation of it."))
    fraud_patterns.register(app, ctx)
    fraud_swaps.register(app, ctx)
    fraud_scams.register(app, ctx)
    return app

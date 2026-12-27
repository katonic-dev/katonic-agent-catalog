"""Seed of the exception part of exposure management: the exception rules SE-EX-1 to SE-EX-5, the accepted
compensating controls SECC-1 and up, and the exception requests SEXR-9401 and up.

An exception request asks that one open finding is left unfixed for a time, and claims compensating controls. The
policy says which findings may have an exception, which controls are accepted, how long an exception may last by the
severity score of the vulnerability, how often it may be renewed and who may ask. Security Exception Request Review
reads one request with each rule checked and an expiry date proposed.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# severity score from, the most days an exception may last
LIMITS = ((9.0, 30), (0.0, 90))
MAX_RENEWALS = 1
RULES = [
    ("SE-EX-1", "The finding", "A request names one open finding. A finding whose vulnerability is on the "
     "known-exploited list gets no exception."),
    ("SE-EX-2", "Compensating controls", "A request claims at least one compensating control, and each control "
     "claimed is on the list of accepted controls. A control that is not on the list is not accepted."),
    ("SE-EX-3", "How long", "An exception lasts at most 30 days from the request where the vulnerability's severity "
     "score is 9.0 or more, and 90 days below that. Exactly the limit is allowed."),
    ("SE-EX-4", "Renewal", "An exception is renewed once at most."),
    ("SE-EX-5", "Who asks", "The request comes from the owner of the finding's asset."),
]

CONTROLS = [
    ("SECC-1", "Administration network only", "The affected service is reachable from the administration network only."),
    ("SECC-2", "Port blocked at the site firewall", "The affected port is blocked at the site firewall."),
    ("SECC-3", "Sign-in log reviewed weekly", "The asset's sign-in log is reviewed each week by its owner."),
    ("SECC-4", "Detection rule on the asset", "A detection rule watches the asset for the known signs of the "
     "vulnerability."),
    ("SECC-5", "Feature turned off", "The affected feature is turned off on the asset."),
]

# request: id, finding, requested by, requested (days ago), reason, claims (control id or None, words),
# requested expiry (days ahead of the request), renewals so far, is a renewal
REQUESTS = [
    ("SEXR-9401", "SEF-5222", "EMP-3033", 0, "The maker has published no fixed version of the device hub.",
     [("SECC-1", "The management page is allowed from the administration network only."),
      ("SECC-3", "The hub's sign-in log is reviewed each week.")], 90, 0, False),
    ("SEXR-9402", "SEF-5223", "EMP-3024", 2, "The press line cannot be stopped for a controller change before the "
     "spring shutdown.",
     [("SECC-2", "The line settings port is blocked at the site firewall."),
      (None, "The controller stands in a locked room.")], 180, 0, False),
    ("SEXR-9403", "SEF-5221", "EMP-3043", 1, "The sales laptops are on the road until the end of the quarter.",
     [("SECC-4", "A detection rule watches the laptops for the document preview fault.")], 30, 1, True),
    ("SEXR-9404", "SEF-5213", "EMP-3002", 3, "The report viewer upgrade is booked with the year-end release.",
     [("SECC-5", "The report viewer's script feature is turned off.")], 60, 0, True),
    # the records the changes are tried on (scenarios/exposure-decisions.md)
    ("SEXR-9405", "SEF-5231", "EMP-3028", 1, "The test software on the workstation does not run on the fixed version yet.",
     [("SECC-4", "A detection rule watches the workstation for a program saved under a false name.")], 90, 0, False),
    ("SEXR-9406", "SEF-5212", "EMP-3002", 1, "The database upgrade follows the year-end close.",
     [("SECC-1", "The database is reachable from the administration network only.")], 91, 0, False),
    ("SEXR-9407", "SEF-5205", "EMP-3018", 1, "The gateway is replaced next quarter.",
     [("SECC-1", "The tunnel settings are reachable from the administration network only.")], 60, 0, False),
    ("SEXR-9408", "SEF-5212", "EMP-3002", 1, "The database upgrade follows the year-end close.",
     [("SECC-1", "The database is reachable from the administration network only.")], 90, 0, False),
]


def request_record(today: date, rid, finding, by, days, reason, claims, ahead, renewals, renewal) -> dict:
    return {"id": rid, "finding_id": finding, "requested_by": by, "requested_on": d_ago(today, days), "reason": reason,
            "claimed_controls": [{"control_id": c, "claim": w} for c, w in claims],
            "requested_expiry": d_ago(today, days - ahead), "renewals_so_far": renewals, "is_renewal": renewal,
            "status": "awaiting review"}


def build(today: date) -> dict:
    return {
        "ex_exception_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ex_accepted_controls": {c: {"id": c, "name": n, "words": w} for c, n, w in CONTROLS},
        "ex_exception_requests": {r[0]: request_record(today, *r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"exception requests": len(d.get("ex_exception_requests", {}))}


def _arrive(store, n: int):
    """A new exception request: the warehouse manager asks again for the scanner hub, with the same claims."""
    rid = f"SEXR-{9491 + n}"
    store.data["ex_exception_requests"][rid] = request_record(store.settings.company_today, *((rid,) + REQUESTS[0][1:]))
    return rid, f"An exception request, {rid}, is in for the finding SEF-5222. It awaits review."


EVENTS = {"exception-requested": _arrive}

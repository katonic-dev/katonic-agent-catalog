"""Seed of the dormant account part of access security: the account rules SE-DA-1 to SE-DA-4, the leaver list SELV-1 and
up, and the account checks SEAK-8601 to SEAK-8604.

An account check covers a list of the directory's accounts: the people of one department, or the service accounts. The
leaver list names each employee who has left and the day they left. Dormant and Ownerless Account Check reads one check
with each account measured: whether its holder has left, whether it has an owner, and whether it has signed in within the
limit for its kind. The accounts of SEAK-8604 are the ones the change decide_checked_account is tried on.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

PERSON_DAYS = 60
SERVICE_DAYS = 90
RULES = [
    ("SE-DA-1", "Leaver", "An enabled account whose holder is on the leaver list is proposed for disabling."),
    ("SE-DA-2", "No owner", "A service account with no owner, or whose owner is on the leaver list, needs a new owner "
     "before anything else is done."),
    ("SE-DA-3", "Dormant", "A person's account with no sign-in in 60 days or more, a service account with none in 90 days "
     "or more, or an account never signed in and made 60 days or more before, is dormant. Exactly 60 and exactly 90 "
     "days count."),
    ("SE-DA-4", "Disabled", "An account already disabled is listed as such, and nothing is proposed."),
]

# leaver: employee, left days ago
LEAVERS = [("SELV-1", "EMP-3153", 12), ("SELV-2", "EMP-3170", 40), ("SELV-3", "EMP-3207", 30),
           ("SELV-4", "EMP-3208", 44)]

# check: scope, accounts, opened days ago
CHECKS = [
    ("SEAK-8601", "the people's accounts of Finance", ["SEU-8131", "SEU-8132", "SEU-8133", "SEU-8134"], 2),
    ("SEAK-8602", "the service accounts", ["SEU-8114", "SEU-8141", "SEU-8142", "SEU-8143", "SEU-8144", "SEU-8145"], 2),
    ("SEAK-8603", "the people's accounts of Customer service", ["SEU-8104", "SEU-8151", "SEU-8152", "SEU-8153",
                                                                 "SEU-8154"], 1),
    ("SEAK-8604", "the people's accounts of Plant engineering and three others", ["SEU-8162", "SEU-8163", "SEU-8164", "SEU-8165",
                                                                                  "SEU-8166"], 1),
]
STATUS = "open"


def check_record(today: date, cid, scope, accounts, opened) -> dict:
    return {"id": cid, "scope": scope, "account_ids": list(accounts), "opened_on": d_ago(today, opened),
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "ac_account_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ac_leavers": {lv: {"id": lv, "employee_id": e, "left_on": d_ago(today, n)} for lv, e, n in LEAVERS},
        "ac_account_checks": {row[0]: check_record(today, *row) for row in CHECKS},
    }


def counts(d: dict) -> dict:
    return {"account checks": len(d.get("ac_account_checks", {})), "leavers": len(d.get("ac_leavers", {}))}


def _arrive(store, n: int):
    """A new check: the service accounts again, opened on the company date."""
    cid = f"SEAK-{8901 + n}"
    store.data["ac_account_checks"][cid] = check_record(store.settings.company_today, cid, *CHECKS[1][1:3], 0)
    return cid, f"An account check is opened, {cid}. It awaits the identity security engineer."


EVENTS = {"account-check": _arrive}

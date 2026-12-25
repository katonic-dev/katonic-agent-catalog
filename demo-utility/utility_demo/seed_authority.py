"""The staff who may decide, and the rules for deciding AU-1 to AU-13. Every system reads them and none changes them.

A change names a member of staff by staff id. The roles stand here, so a caller cannot give itself an authority. The rules
say who may make each change; what the record itself must meet stands in the rules of its own system (SR, NR, CL, PW, PA
and DR), which are not repeated here. Everyone named here is simulated.
"""

from __future__ import annotations

from datetime import date

ALL = ["network", "outage", "assets", "meter", "customer"]

STAFF = [  # id, name, roles
    ("STF-201", "Tomas Brennick", ["switching planner", "control engineer"]),
    ("STF-202", "Halde Morrow", ["switching planner", "control engineer"]),
    ("STF-203", "Oren Castell", ["switching planner"]),
    ("STF-204", "Pia Lindqvane", ["switching planner"]),
    ("STF-205", "Ruben Askely", ["control engineer"]),
    ("STF-206", "Isolde Garran", ["control engineer"]),
    ("STF-207", "Veska Orrick", ["control manager"]),
    ("STF-208", "Perrin Ashlock", ["control room engineer"]),
    ("STF-209", "Sorrel Maddern", ["care agent"]),
    ("STF-210", "Nessa Dunmore", ["team leader"]),
    ("STF-211", "Ilka Brandreth", ["billing officer"]),
    ("STF-212", "Hallam Quarrick", ["billing manager"]),
    ("STF-213", "Maren Tolvey", ["credit manager"]),
    ("STF-214", "Quillan Dray", ["meter data analyst"]),
    ("STF-215", "Lorne Haskett", ["connections engineer"]),
    ("STF-216", "Tilda Stavrin", ["permit issuer"]),
    ("STF-217", "Edlyn Pask", ["work planner"]),
]

RULES = [  # id, systems, title, roles, the rule
    ("AU-1", ["outage"], "Who decides on a switching plan", ["control engineer"],
     "A control engineer decides on a switching plan, and is not its author, its checker or its permit holder."),
    ("AU-2", ["outage"], "Where the switching rules are silent", ["control manager"],
     "Where the switching rules are silent, the control manager decides and gives grounds."),
    ("AU-3", ["customer"], "Who decides on a payment arrangement", ["care agent", "team leader"],
     "A care agent agrees a payment arrangement when each policy rule is met or not stated: a rule that is not stated, such as "
     "no first payment date, does not stand in the way. A team leader decides any other, with grounds."),
    ("AU-4", ["customer"], "Who approves a corrected bill", ["billing officer", "billing manager"],
     "A billing officer approves a correction of up to USD 40.00. The billing manager approves a larger one."),
    ("AU-5", ["customer"], "Who decides on a disconnection", ["credit manager"],
     "The credit manager decides on a disconnection. A protected household is never disconnected."),
    ("AU-6", ["network"], "Who decides on a connection application", ["connections engineer"],
     "A connections engineer approves a load within the headroom that approved applications have left."),
    ("AU-7", ["assets"], "Who issues a contractor's permit", ["permit issuer"],
     "A permit issuer issues a permit only when no check has a gap and every check can be told."),
    ("AU-8", ["assets"], "Who schedules a work order", ["work planner"],
     "A work planner schedules a work order when its points are ready, for a working day from the utility date to 365 days "
     "after it. A crew has one work order a day."),
    ("AU-9", ["meter"], "Who settles a read exception", ["meter data analyst"],
     "A meter data analyst settles a read exception. A read lower than the last actual read is not accepted, nor a third read "
     "in a row with no use, nor a read while the records disagree on its meter. Only a read with no value is estimated."),
    ("AU-10", ALL, "A decision is made once", [],
     "A decision is made once. A record already decided is not decided again."),
    ("AU-11", ["customer"], "Who records a payment", ["care agent", "billing officer"],
     "A care agent or a billing officer records a payment. A payment is not more than the balance owed."),
    ("AU-12", ["outage"], "Who keeps the record of an open outage", ["control room engineer"],
     "A control room engineer records the customers back on supply, the phone calls to life-support and priority customers and "
     "the estimates of restoration."),
    ("AU-13", ["outage"], "Who puts a planned outage on file", ["switching planner", "control engineer"],
     "A switching planner or a control engineer puts a planned outage on file for a switching plan."),
]
FIGURES = {"AU-4": {"figure": 40.0, "unit": "USD", "on_the_limit": "A correction of exactly USD 40.00 is within the billing "
                                                                 "officer's limit."}}


def build_authority(today: date) -> dict:
    """The two record sets. They hold no date: `today` is taken so that this file is called as every other seed file is."""
    staff = {i: {"id": i, "name": name, "roles": list(roles)} for i, name, roles in STAFF}
    rules = {i: {"id": i, "title": title, "text": text, "roles": list(roles), "systems": list(systems), **FIGURES.get(i, {})}
             for i, systems, title, roles, text in RULES}
    return {"ut_staff": staff, "ut_decision_rules": rules}

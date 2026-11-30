"""The one change the service assurance and field area adds to the change system: CHG-9701, planned work that was carried
out at the Northgate Hill radio site SIT-173 over three days. The equipment readings of the radio unit RES-2703 rise while it
ran, and the performance system gives it beside those readings as planned work recorded at the site.
"""

from __future__ import annotations

from datetime import date

from .seed_change import BOARD_MEMBER, make_request
from .seed_common import at, long_time


def requests(today: date) -> dict:
    start, end = at(today, 4, "08:00"), at(today, 2, "17:00")
    mop = [
        "Tell the network operations centre that work on the cooling of SIT-173 is about to start.",
        "Fit the temporary cooling fan to the radio unit's cabinet and check that it runs.",
        "Take the old cooling unit out of the cabinet of RES-2703.",
        "Fit the new cooling unit and connect it to the site's supply.",
        "Take the temporary fan out and check that the new cooling unit holds the cabinet below 50 degrees C for two hours.",
        "Tell the network operations centre that the work is done.",
    ]
    rollback = ["Refit the old cooling unit.", "Check that it runs and that the cabinet stays below 50 degrees C."]
    c = make_request(
        today, "CHG-9701", "Replacement of the cooling unit of the radio unit at Northgate Hill radio site",
        "The cooling unit of the cabinet that holds the radio unit RES-2703 at the Northgate Hill radio site was replaced. A temporary "
        "fan cooled the cabinet while the work ran. The radio unit stayed in service.",
        ["RES-2703"], "completed", raised_days_ago=14, night_ahead=-4, start="08:00", end="17:00", category="site work",
        impact="No service was expected to be interrupted. The cabinet could run warmer than usual while the work ran.", risk="low",
        mop_steps=None, rollback_steps=None, rollback_minutes=60,
        customer_notice="None planned: no service loses its path during the work.",
        requested_by="the field maintenance team",
        decision={"decision": "approved", "decided_by": BOARD_MEMBER, "role": "member of the change board",
                  "decided_on": at(today, 9, "14:30"), "reason": "Approved at the change board."},
        actual=(start, end),
        extra_documents=[
            {"id": "CHG-9701-MOP", "kind": "method of procedure", "title": "Method of procedure for CHG-9701",
             "text": (f"Method of procedure for CHG-9701: replacement of the cooling unit of the radio unit at Northgate Hill radio "
                      f"site. Work planned from {long_time(start)} to {long_time(end)}.\n\n"
                      + "\n".join(f"{n}. {s}" for n, s in enumerate(mop, 1)))},
            {"id": "CHG-9701-RBK", "kind": "rollback plan", "title": "Rollback plan for CHG-9701",
             "text": ("Rollback plan for CHG-9701.\n\n" + "\n".join(f"{n}. {s}" for n, s in enumerate(rollback, 1))
                      + "\n\nTime estimate for the rollback: 60 minutes.")},
        ])
    c["plannedEndTime"] = end   # the work ran over three days: make_request sets an end on the day of the start
    return {"CHG-9701": c}

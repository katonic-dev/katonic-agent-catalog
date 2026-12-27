"""Seed of the change notices part of the pipelines and data quality system: the notice rules DT-CN-1 to DT-CN-4 and the
change notices DTCN-701 to DTCN-706, one for each approved schema change DTS-605 to DTS-607 and DTS-611 to DTS-613, each
with when the change takes effect, who approved it and how a consumer migrates, where that is on file. DTCN-704 to
DTCN-706 are the records the sending is tried on.

Schema Change Notice reads one notice with the change, each consumer that breaks and the migration measured.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at

RULES = [
    ("DT-CN-1", "What changes and when", "The notice gives the change to the column and the day it takes effect."),
    ("DT-CN-2", "Who is told", "Every table, dashboard and model feature that breaks, by the impact rules DT-SI-1 to "
     "DT-SI-3, is told through its owner. One with no owner on file is named for the change owner, who names one before "
     "the notice is sent."),
    ("DT-CN-3", "How to migrate", "The notice gives how a consumer migrates, as the change owner wrote it when the change "
     "was approved. Where none is on file, the notice is not sent until one is written."),
    ("DT-CN-4", "Sending", "The change owner edits and sends the notice. The draft sends nothing."),
]
# notice, schema change, approved by, approved days back, takes effect days ahead, how to migrate (or None)
NOTICES = [
    ("DTCN-701", "DTS-605", "EMP-3723", 3, 14, "Read OrderCount in place of Orders; the values are the same."),
    ("DTCN-702", "DTS-606", "EMP-3723", 2, 21, None),
    ("DTCN-703", "DTS-607", "EMP-3723", 1, 10, "Read Week as the date of the first day of the week in place of the "
     "label YYYY-Www; a filter on the label compares dates instead."),
    ("DTCN-704", "DTS-611", "EMP-3723", 3, 7, "Read CoverDate in place of Day; the values are the same."),
    ("DTCN-705", "DTS-612", "EMP-3723", 2, 14, None),
    ("DTCN-706", "DTS-613", "EMP-3723", 1, 6, "Round the rate to three decimals before comparing it."),
]
STATUS = "drafting, awaiting the change owner"
CLOSED = "closed, the owners are told by {}"  # the notice of the same change that was sent


def build(today: date) -> dict:
    return {
        "pi_notice_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_change_notices": {n: {"id": n, "schema_change_id": c, "approved_by": who,
                                  "approved_at": at(today, back, "16:00"),
                                  "takes_effect_on": (today + timedelta(days=ahead)).isoformat(),
                                  "migration": how, "status": STATUS}
                              for n, c, who, back, ahead, how in NOTICES},
    }


def counts(d: dict) -> dict:
    return {"change notices": len(d.get("pi_change_notices", {}))}


def _arrive(store, n: int):
    """A new notice to draft, a copy of DTCN-701. Where a notice of the change is sent already, it arrives closed."""
    nid = f"DTCN-{901 + n}"
    source = build(store.settings.company_today)["pi_change_notices"]["DTCN-701"]  # as at the start, undecided
    notices = store.data["pi_change_notices"]
    sent = next((x["id"] for x in notices.values()
                 if x["schema_change_id"] == source["schema_change_id"] and x["status"] == "sent"), None)
    notices[nid] = {**source, "id": nid}
    if sent:
        notices[nid]["status"] = CLOSED.format(sent)
        return nid, (f"A change notice, {nid}, was opened for DTS-605. The owners are told of it by {sent}, so it is not "
                     "to be sent.")
    return nid, f"A change notice, {nid}, is to be drafted for DTS-605. It awaits the change owner."


EVENTS = {"change-notice": _arrive}

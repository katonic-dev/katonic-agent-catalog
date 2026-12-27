"""Seed of the post-change part of the service desk system: the post-change rules IT-PC-1 to IT-PC-5, the changes
CHG-7201 to CHG-7206, made and waiting for their post-change review, and the incidents SDT-4101 and SDT-4102.

A made change carries what happened when the work was done: when it started and ended, how long the service stopped,
whether it was backed out and why, and the check of the service after the work. A change is reviewed once the 3 days
after its work have ended, so that an incident it caused has had time to show. The incidents are service desk tickets
(SDT-) of the kind incident, each on one configuration item. The rules are ITP-15 of the IT policy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_servicedesk import free_id
from .seed_servicedesk_changes import CHANGE_MANAGER, IT_MANAGER

RULES = [
    ("IT-PC-1", "The planned time", "The work started and ended inside the planned time. (ITP-15)"),
    ("IT-PC-2", "The outage given", "The service stopped for no longer than the request said, and not at all where the "
     "request said it does not stop. (ITP-15)"),
    ("IT-PC-3", "Checked after the work", "The service was checked after the work, and the check found that it works. "
     "(ITP-15)"),
    ("IT-PC-4", "Not backed out", "The change was kept: it was not backed out. (ITP-15)"),
    ("IT-PC-5", "No incident after it", "No incident on the change's configuration items began in the 3 days after the "
     "work ended. (ITP-15)"),
]
INCIDENT_HOURS = 72


def made(started: str, ended: str, outage: int, checked: dict | None, backed_out_at: str | None = None,
         why_backed_out: str | None = None) -> dict:
    return {"started": started, "ended": ended, "outage_minutes": outage, "backed_out_at": backed_out_at,
            "why_backed_out": why_backed_out, "checked": checked}


def check(by: str, when: str, works: bool, note: str) -> dict:
    return {"by": by, "at": when, "works": works, "note": note}


def made_changes(today: date) -> list[dict]:
    def chg(cid, title, cis, kind, risk, days_ago, start, end, stops, outage, backout, backout_minutes, implementer,
            requested_by, requested_on, approvals, tested, done, status, description):
        return {"id": cid, "title": title, "configuration_items": cis, "kind": kind, "risk_as_given": risk,
                "planned_start": at(today, days_ago, start), "planned_end": at(today, days_ago, end),
                "service_stops": stops, "outage_minutes": outage, "back_out": backout, "back_out_minutes": backout_minutes,
                "no_back_out_reason": None, "implementer_id": implementer, "requested_by": requested_by,
                "requested_on": requested_on, "approvals": approvals, "tested": tested, "made": done, "status": status,
                "description": description}

    def approval(role, by, when, how=None):
        return {"as": role, "by": by, "at": when, "how": how}

    def tested(where, days_ago):
        return {"where": where, "on": d_ago(today, days_ago), "result": "passed", "fault_open": None}

    waiting = "made, awaiting the post-change review"
    return [
        chg("CHG-7201", "File server antivirus engine update", ["CI-2011"], "normal", "low", 9, "02:00", "04:00", False, 0,
            "Load the earlier engine from the antivirus console.", 15, "EMP-3604", "EMP-3604", at(today, 13, "10:20"),
            [approval("change manager", CHANGE_MANAGER, at(today, 12, "15:05"))],
            tested("on the file server's spare shelf in the lab", 12),
            made(at(today, 9, "02:05"), at(today, 9, "04:00"), 0,
                 check("EMP-3604", at(today, 9, "04:10"), True, "a test file on each share was scanned and opened")),
            waiting, "The antivirus engine on the Northgate file server moves to the vendor's new engine. The shares stay "
            "up."),
        chg("CHG-7202", "ERP application server operating system patch", ["CI-2005"], "normal", "high", 8, "01:00", "03:00",
            True, 30, "Restore the server image taken before the patch.", 40, "EMP-3604", "EMP-3603",
            at(today, 14, "09:40"), [approval("change board", CHANGE_MANAGER, at(today, 11, "14:40"))],
            tested("on the ERP test server, CI-2007", 11),
            made(at(today, 8, "01:10"), at(today, 8, "03:35"), 65,
                 check("EMP-3604", at(today, 8, "03:45"), True, "a sales order and a purchase order were posted and "
                                                                 "printed")),
            waiting, "The ERP application server takes the month's operating system patches and restarts. The ERP stops "
            "for about 30 minutes."),
        chg("CHG-7203", "Field service app back end new job sheet fields", ["CI-2015"], "normal", "medium", 7, "05:00",
            "06:00", True, 20, "Put back the job sheet form saved before the change.", 20, "EMP-3606", "EMP-3100",
            at(today, 12, "11:30"), [approval("change manager", CHANGE_MANAGER, at(today, 10, "16:20"))],
            tested("on the field service app's test back end with two engineers' phones", 9),
            made(at(today, 7, "05:00"), at(today, 7, "05:40"), 15,
                 check("EMP-3606", at(today, 7, "05:50"), True, "a job sheet with the new fields was saved and read "
                                                                 "back")),
            waiting, "The engineers' job sheets gain the fields for the parts used and the customer's signature time. The "
            "field service app stops for about 20 minutes."),
        chg("CHG-7204", "Print server driver package update", ["CI-2012"], "normal", "low", 6, "19:00", "20:00", True, 15,
            "Reinstall the earlier driver package from the print server's store.", 15, "EMP-3615", "EMP-3615",
            at(today, 10, "14:05"), [approval("change manager", CHANGE_MANAGER, at(today, 8, "10:30"))],
            tested("on the print server's test queue with one office printer", 8),
            made(at(today, 6, "19:00"), at(today, 6, "19:50"), 10,
                 check("EMP-3615", at(today, 6, "19:55"), True, "a page was printed on each queue after the back-out"),
                 backed_out_at=at(today, 6, "19:35"),
                 why_backed_out="the warehouse label printers printed blank labels with the new drivers"),
            "backed out, awaiting the post-change review", "The print server's drivers move to the vendor's new package "
            "for every printer. Printing stops for about 15 minutes."),
        chg("CHG-7205", "Warehouse handheld network access point firmware", ["CI-2010"], "normal", "high", 5, "01:00",
            "03:00", True, 30, "Load the earlier firmware on each access point from the network console.", 45,
            "EMP-3605", "EMP-3605", at(today, 11, "13:50"), [approval("change board", CHANGE_MANAGER, at(today, 8, "14:40"))],
            tested("on the spare access point in the network lab", 9),
            made(at(today, 5, "01:05"), at(today, 5, "02:30"), 20, None),
            waiting, "The access points of the warehouse handheld network take the vendor's firmware for the dropped "
            "scans. The handhelds lose the network for about 30 minutes."),
        chg("CHG-7206", "Remote access gateway block on a flood of failed sign-ins", ["CI-2003"], "emergency", "high", 12,
            "21:00", "21:30", False, 0, "Remove the block rule from the gateway.", 5, "EMP-3605", "EMP-3605",
            at(today, 12, "22:40"), [approval("IT manager", IT_MANAGER, at(today, 12, "20:55"), "by phone, written into "
                                                                                              "the request after")],
            None,
            made(at(today, 12, "21:05"), at(today, 12, "21:25"), 0,
                 check("EMP-3605", at(today, 12, "21:30"), True, "two staff signed in from home through the gateway")),
            waiting, "The remote access gateway was hit by a flood of failed sign-ins from abroad. A rule blocks the "
            "addresses it came from. Remote access stays up. The request was raised after the work."),
    ]


# ticket, title, category, configuration item, days ago and time it was opened, who opened it, impact, urgency, priority,
# days ago and time it was resolved
INCIDENTS = [
    ("SDT-4101", "Backup of the Northgate shares ran into the morning", "SDC-12", "CI-2018", 8, "07:12", "EMP-3604",
     "a team or a site", "work can go on", "P3", 8, "11:40",
     "The nightly backup of the Northgate shares was still running at 07:00, as the backup server's storage was slow."),
    ("SDT-4102", "Job sheets saved offline lose the new fields", "SDC-11", "CI-2015", 4, "05:40", "EMP-3051",
     "a team or a site", "work is slowed", "P3", 3, "15:10",
     "A job sheet saved while the phone had no signal comes back without the parts used and the signature time."),
]


def build(today: date) -> dict:
    tickets = {}
    for tid, title, cat, ci, opened_ago, opened, by, impact, urgency, priority, resolved_ago, resolved, text in INCIDENTS:
        tickets[tid] = {"id": tid, "kind": "incident", "title": title, "category_id": cat, "configuration_item_id": ci,
                        "opened_at": at(today, opened_ago, opened), "opened_by": by, "impact": impact, "urgency": urgency,
                        "priority": priority, "status": "resolved", "resolved_at": at(today, resolved_ago, resolved),
                        "description": text}
    return {
        "sd_post_change_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sd_changes_made": {c["id"]: c for c in made_changes(today)},
        "sd_tickets_postchange": tickets,
    }


def counts(d: dict) -> dict:
    return {"service desk tickets": sum(len(v) for k, v in d.items()
                                        if (k == "sd_tickets" or k.startswith("sd_tickets_")) and isinstance(v, dict))}


def _arrive(store, n: int):
    """A post-change review falls due: a laptop update for the first ring, made 4 days before, its 3 days over."""
    today = store.settings.company_today
    cid = free_id(store, "CHG", 7801 + n)
    store.data["sd_changes_made"][cid] = {
        "id": cid, "title": "Laptop operating system update, first ring", "configuration_items": ["CI-2020"],
        "kind": "normal", "risk_as_given": "low", "planned_start": at(today, 4, "18:00"), "planned_end": at(today, 4, "19:00"),
        "service_stops": False, "outage_minutes": 0,
        "back_out": "Withdraw the update in device management; the laptops go back at their next check-in.",
        "back_out_minutes": 30, "no_back_out_reason": None, "implementer_id": "EMP-3615", "requested_by": "EMP-3615",
        "requested_on": at(today, 7, "09:10"),
        "approvals": [{"as": "change manager", "by": CHANGE_MANAGER, "at": at(today, 6, "11:20"), "how": None}],
        "tested": {"where": "on the laptops of the pilot ring", "on": d_ago(today, 6), "result": "passed",
                   "fault_open": None},
        "made": made(at(today, 4, "18:00"), at(today, 4, "18:45"), 0,
                     check("EMP-3615", at(today, 4, "18:55"), True, "three laptops of the ring took the update and "
                                                                     "restarted")),
        "status": "made, awaiting the post-change review",
        "description": "The month's operating system update goes to the laptops of the first ring."}
    return cid, f"The post-change review of {cid}, a laptop update for the first ring, is due. It awaits the change manager."


EVENTS = {"change-review-due": _arrive}

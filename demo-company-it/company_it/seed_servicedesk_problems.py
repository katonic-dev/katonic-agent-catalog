"""Seed of the problems part of the service desk system: the problem rules IT-PB-1 to IT-PB-4, the problem candidates
PBC-4401 to PBC-4407, the tickets on their configuration items, the problem records PBR-4381 and PBR-4382, and the made
changes CHG-7301 and CHG-7302.

The trend scan of the service desk tool runs each morning. It flags a configuration item with more than one incident,
or with a P1 incident, and lists the tickets on the item opened in the 60 days before the scan that are on no problem
record. Each listing is a problem candidate, for the problem manager. A ticket carries its kind (incident or request),
its priority from its impact and urgency, how it was resolved, and the ticket it duplicates, if any. A problem record
holds the incidents added to it. The rules are ITP-19 of the IT policy.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, d_ago
from .seed_servicedesk import CATEGORIES, MATRIX
from .seed_servicedesk_changes import CHANGE_MANAGER
from .seed_servicedesk_postchange import check, made

RULES = [
    ("IT-PB-1", "Three incidents in 30 days", "Three or more incidents on one configuration item that began within 30 "
     "days, the first to the last, call for a problem record. A ticket closed as a duplicate of another is counted once. "
     "(ITP-19)"),
    ("IT-PB-2", "A P1 incident", "One P1 incident calls for a problem record. (ITP-19)"),
    ("IT-PB-3", "One record for an item", "Incidents on a configuration item that has an open problem record are added to "
     "it, not to a new one. (ITP-19)"),
    ("IT-PB-4", "Changes before an incident", "A problem record names each change on the configuration item whose work "
     "ended in the 3 days before one of its incidents began. (ITP-19)"),
]
PROBLEM_MANAGER = "EMP-3608"
WINDOW_DAYS = 30
CHANGE_HOURS = 72
SCAN_DAYS = 60
NO_FAULT = "no fault found"
FLAG_CLOCK = "06:00"
SET = "sd_tickets_problems"

# ticket, kind, title, category, configuration item, days ago and time it was opened, who raised it, impact, urgency,
# days ago and time it was resolved, how it was resolved, the ticket it duplicates, the problem record it is on, text
TICKETS = [
    ("SDT-4301", "incident", "Pick lists print in the wrong order", "SDC-9", "CI-2009", 26, "07:40", "EMP-3034",
     "a team or a site", "work is slowed", 26, "11:20", "fixed", None, None,
     "The pick lists at Northgate print by item number, not by bin, and the pickers walk the aisles twice."),
    ("SDT-4302", "incident", "Warehouse management server stops taking scans", "SDC-9", "CI-2009", 13, "05:30",
     "EMP-3035", "the whole company or a tier 1 service", "work is slowed", 13, "08:10", "fixed", None, None,
     "The handhelds' scans do not reach the warehouse management server, and the pickers write the counts on paper."),
    ("SDT-4303", "incident", "Pick confirmations queue on the warehouse management server", "SDC-9", "CI-2009", 1, "06:55",
     "EMP-3034", "a team or a site", "work is slowed", 1, "10:05", "fixed", None, None,
     "Confirmed picks wait for minutes before the stock moves on the screens."),
    ("SDT-4311", "incident", "Password changes take hours to reach Ferry Row", "SDC-1", "CI-2016", 80, "09:10", "EMP-3009",
     "a team or a site", "work is slowed", 80, "15:00", "fixed", None, "PBR-4381",
     "A password changed at head office works at Ferry Row only hours later."),
    ("SDT-4312", "incident", "New starter cannot sign in at Ferry Row", "SDC-1", "CI-2016", 77, "08:45", "EMP-3016",
     "one person", "work has stopped", 77, "12:30", "fixed", None, "PBR-4381",
     "An account made at head office is not yet known at Ferry Row when the new starter arrives."),
    ("SDT-4313", "incident", "Password changes take an hour to reach Ferry Row", "SDC-1", "CI-2016", 31, "08:20",
     "EMP-3009", "a team or a site", "work is slowed", 31, "13:40", "fixed", None, None,
     "A password changed at head office works at Ferry Row only an hour later."),
    ("SDT-4314", "incident", "Group changes do not reach the Northgate directory server", "SDC-2", "CI-2016", 17, "07:20",
     "EMP-3015", "a team or a site", "work is slowed", 17, "12:05", "fixed", None, None,
     "People added to a group at head office cannot open the group's folders at Northgate."),
    ("SDT-4315", "incident", "Plant floor sign-in slow at shift change", "SDC-1", "CI-2016", 1, "05:50", "EMP-3027",
     "a team or a site", "work is slowed", 1, "09:30", "fixed", None, None,
     "Signing in to the plant floor terminals takes minutes when the shift changes."),
    ("SDT-4321", "incident", "ERP reports run slowly", "SDC-8", "CI-2006", 32, "16:40", "EMP-3010",
     "a team or a site", "work is slowed", 32, "18:10", "fixed", None, "PBR-4382",
     "Every report in the ERP takes several minutes to open."),
    ("SDT-4322", "incident", "ERP stock valuation report times out", "SDC-8", "CI-2006", 31, "17:20", "EMP-3011",
     "a team or a site", "work is slowed", 30, "09:40", "fixed", None, "PBR-4382",
     "The stock valuation report stops after ten minutes with no result."),
    ("SDT-4323", "incident", "ERP sales report times out", "SDC-8", "CI-2006", 24, "15:10", "EMP-3013",
     "a team or a site", "work is slowed", 24, "17:30", "fixed", None, None,
     "The sales report by customer stops after ten minutes with no result."),
    ("SDT-4324", "incident", "ERP slow for every user", "SDC-8", "CI-2006", 4, "11:30", "EMP-3002",
     "the whole company or a tier 1 service", "work is slowed", 4, "14:00", "fixed", None, None,
     "Every screen in the ERP takes seconds to open, for every user."),
    ("SDT-4325", "incident", "ERP purchase order search times out", "SDC-8", "CI-2006", 3, "16:05", "EMP-3004",
     "a team or a site", "work is slowed", 2, "10:20", "fixed", None, None,
     "Searching purchase orders by supplier stops with no result."),
    ("SDT-4331", "incident", "Press shop control server stopped", "SDC-10", "CI-2013", 3, "14:20", "EMP-3024",
     "the whole company or a tier 1 service", "work has stopped", 3, "16:35", "fixed", None, None,
     "The press shop control server stopped and the press line stood still until the server was restarted."),
    ("SDT-4341", "incident", "Mail to one customer's domain bounces", "SDC-3", "CI-2001", 20, "10:40", "EMP-3012",
     "a team or a site", "work is slowed", 20, "15:15", "fixed", None, None,
     "Mail to one customer's domain comes back undelivered; mail to other customers goes through."),
    ("SDT-4342", "incident", "Outbound mail held in the queue for an hour", "SDC-3", "CI-2001", 6, "09:10", "EMP-3057",
     "the whole company or a tier 1 service", "work is slowed", 6, "10:25", "fixed", None, None,
     "Mail sent from the company waits in the mail gateway's queue for about an hour before it goes out."),
    ("SDT-4343", "incident", "Mail not sending", "SDC-3", "CI-2001", 6, "09:25", "EMP-3044",
     "a team or a site", "work is slowed", 6, "09:30", "duplicate", "SDT-4342", None,
     "Mail to customers stays in the outbox. Closed as a duplicate of the ticket on the held queue."),
    ("SDT-4344", "request", "Allow mail from a new supplier's domain", "SDC-3", "CI-2001", 3, "13:00", "EMP-3006",
     "one person", "work can go on", 2, "11:00", "done", None, None,
     "A new supplier's mail is caught by the mail gateway; the vendor master team asks for the domain to be let through."),
    ("SDT-4351", "incident", "Finishing line labels print without the batch number", "SDC-10", "CI-2014", 25, "06:50",
     "EMP-3026", "a team or a site", "work is slowed", 25, "10:40", "fixed", None, None,
     "The finishing line's box labels print without the batch number."),
    ("SDT-4352", "incident", "Finishing line screens freeze for a minute", "SDC-10", "CI-2014", 12, "13:15", "EMP-3027",
     "a team or a site", "work is slowed", 11, "09:50", NO_FAULT, None, None,
     "The finishing line screens froze for about a minute. The server's logs show no fault, and the screens worked when "
     "the engineer came."),
    ("SDT-4353", "incident", "Finishing line stops on a label printer error", "SDC-10", "CI-2014", 2, "10:30", "EMP-3024",
     "a team or a site", "work has stopped", 2, "12:10", "fixed", None, None,
     "The finishing line stopped when the control server reported a label printer error."),
    ("SDT-4361", "incident", "Authenticator approvals time out", "SDC-1", "CI-2017", 18, "09:05", "EMP-3058",
     "a team or a site", "work is slowed", 18, "11:30", "fixed", None, None,
     "Approvals sent to the authenticator app arrive after the sign-in page has given up."),
    ("SDT-4362", "incident", "Sign-in page loops back to itself", "SDC-1", "CI-2017", 10, "14:30", "EMP-3005",
     "one person", "work has stopped", 10, "15:45", "fixed", None, None,
     "After the password and the approval, the sign-in page opens again instead of the system."),
    ("SDT-4363", "incident", "Sign-in asks twice for the authenticator code", "SDC-1", "CI-2017", 0, "08:40", "EMP-3013",
     "a team or a site", "work is slowed", 0, "10:15", "fixed", None, None,
     "The sign-in page asks for the authenticator code a second time before it opens the system."),
]

# problem record, title, configuration item, days ago and time it was opened, days ago it was closed, status, root cause
PROBLEMS = [
    ("PBR-4381", "Directory replication lag between sites", "CI-2016", 75, "10:30", 45, "closed",
     "The link between the sites replicated every 3 hours. It now replicates every 15 minutes."),
    ("PBR-4382", "ERP database slows under heavy reporting", "CI-2006", 28, "10:00", None,
     "open, root cause being looked for", None),
]

# problem candidate, configuration item, tickets the trend scan listed, the time of the scan where it is not 06:00
CANDIDATES = [
    ("PBC-4401", "CI-2009", ["SDT-4301", "SDT-4302", "SDT-4303"]),
    ("PBC-4402", "CI-2016", ["SDT-4313", "SDT-4314", "SDT-4315"]),
    ("PBC-4403", "CI-2006", ["SDT-4323", "SDT-4324", "SDT-4325"]),
    ("PBC-4404", "CI-2013", ["SDT-4331"]),
    ("PBC-4405", "CI-2001", ["SDT-4341", "SDT-4342", "SDT-4343", "SDT-4344"]),
    ("PBC-4406", "CI-2014", ["SDT-4351", "SDT-4352", "SDT-4353"]),
    # the candidate a problem record is opened from, no agent's case: flagged at 12:00, after SDT-4363 of that day
    ("PBC-4407", "CI-2017", ["SDT-4361", "SDT-4362", "SDT-4363"], "12:00"),
]
ARRIVAL_ITEMS = ["CI-2017", "CI-2014", "CI-2001"]


def tickets(today: date) -> dict:
    category = {c: (group, service) for c, _, group, service in CATEGORIES}
    out = {}
    for (tid, kind, title, cat, ci, opened_ago, opened, by, impact, urgency, resolved_ago, resolved, how, dup, problem,
         text) in TICKETS:
        group, service = category[cat]
        out[tid] = {"id": tid, "kind": kind, "title": title, "category_id": cat, "service_id": service,
                    "configuration_item_id": ci, "support_group_id": group, "opened_at": at(today, opened_ago, opened),
                    "opened_by": by, "impact": impact, "urgency": urgency, "priority": MATRIX[(impact, urgency)],
                    "status": "resolved", "resolved_at": at(today, resolved_ago, resolved), "resolution": how,
                    "duplicate_of": dup, "problem_id": problem, "description": text}
    return out


def problems(today: date, held: dict) -> dict:
    out = {}
    for pid, title, ci, opened_ago, opened, closed_ago, status, cause in PROBLEMS:
        out[pid] = {"id": pid, "title": title, "configuration_item_id": ci, "opened_at": at(today, opened_ago, opened),
                    "opened_by": PROBLEM_MANAGER, "status": status,
                    "closed_at": d_ago(today, closed_ago) if closed_ago is not None else None,
                    "incident_ids": sorted(t["id"] for t in held.values() if t["problem_id"] == pid),
                    "root_cause": cause}
    return out


def made_changes(today: date) -> dict:
    def approval(role, when):
        return {"as": role, "by": CHANGE_MANAGER, "at": when, "how": None}

    rows = [
        {"id": "CHG-7301", "title": "Warehouse management server database maintenance", "configuration_items": ["CI-2009"],
         "kind": "normal", "risk_as_given": "high", "planned_start": at(today, 16, "03:00"),
         "planned_end": at(today, 16, "06:00"), "service_stops": True, "outage_minutes": 60,
         "back_out": "Restore the database backup taken before the work.", "back_out_minutes": 45,
         "no_back_out_reason": None, "implementer_id": "EMP-3604", "requested_by": "EMP-3614",
         "requested_on": at(today, 23, "10:15"), "approvals": [approval("change board", at(today, 21, "15:30"))],
         "tested": {"where": "on a copy of the warehouse database in the lab", "on": d_ago(today, 20), "result": "passed",
                    "fault_open": None},
         "made": made(at(today, 16, "03:05"), at(today, 16, "05:30"), 50,
                      check("EMP-3604", at(today, 16, "05:40"), True, "a pick list was printed and a scan was taken")),
         "status": "closed after its post-change review",
         "description": "The warehouse management database is reorganised and its indexes rebuilt. The warehouse system "
                        "stops for about an hour."},
        {"id": "CHG-7302", "title": "Directory servers operating system patch", "configuration_items": ["CI-2016"],
         "kind": "normal", "risk_as_given": "medium", "planned_start": at(today, 21, "03:00"),
         "planned_end": at(today, 21, "05:00"), "service_stops": False, "outage_minutes": 0,
         "back_out": "Remove the patch from each directory server and restart it.", "back_out_minutes": 30,
         "no_back_out_reason": None, "implementer_id": "EMP-3603", "requested_by": "EMP-3603",
         "requested_on": at(today, 27, "11:00"), "approvals": [approval("change manager", at(today, 25, "16:10"))],
         "tested": {"where": "on the test directory server in the lab", "on": d_ago(today, 24), "result": "passed",
                    "fault_open": None},
         "made": made(at(today, 21, "03:10"), at(today, 21, "05:00"), 0,
                      check("EMP-3603", at(today, 21, "05:10"), True, "a sign-in at each site was checked")),
         "status": "closed after its post-change review",
         "description": "The directory servers take the month's operating system patches, one server at a time. "
                        "Sign-in stays up."},
    ]
    return {c["id"]: c for c in rows}


def listed_by_scan(held: dict, ci: str, flagged: str) -> list[str]:
    """The tickets the trend scan lists for an item: opened in the 60 days to the scan, on no problem record."""
    since = (datetime.fromisoformat(flagged) - timedelta(days=SCAN_DAYS)).isoformat(timespec="minutes")
    return [t["id"] for t in sorted(held.values(), key=lambda t: (t["opened_at"], t["id"]))
            if t.get("configuration_item_id") == ci and since <= t["opened_at"] <= flagged and not t.get("problem_id")]


def build(today: date) -> dict:
    held = tickets(today)
    candidates = {}
    for cid, ci, ids, *clock in CANDIDATES:
        flagged = at(today, 0, *(clock or [FLAG_CLOCK]))
        if listed_by_scan(held, ci, flagged) != ids:
            raise ValueError(f"{cid} lists {ids}, and the trend scan finds {listed_by_scan(held, ci, flagged)}")
        candidates[cid] = {"id": cid, "configuration_item_id": ci, "flagged_at": flagged, "ticket_ids": list(ids),
                           "status": "awaiting the problem manager"}
    return {
        "sd_problem_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        SET: held,
        "sd_problems": problems(today, held),
        "sd_changes_problems": made_changes(today),
        "sd_problem_candidates": candidates,
    }


def counts(d: dict) -> dict:
    return {"problem candidates": len(d.get("sd_problem_candidates", {})), "problem records": len(d.get("sd_problems", {}))}


def _arrive(store, n: int):
    """A new problem candidate: the trend scan flags a configuration item and lists its tickets."""
    ci = ARRIVAL_ITEMS[n % len(ARRIVAL_ITEMS)]
    cid = f"PBC-{4901 + n}"
    flagged = at(store.settings.company_today, 0, f"12:{(n * 7) % 60:02d}")
    held = {}
    for k, v in sorted(store.data.items()):
        if (k == "sd_tickets" or k.startswith("sd_tickets_")) and isinstance(v, dict):
            held.update(v)
    store.data["sd_problem_candidates"][cid] = {"id": cid, "configuration_item_id": ci, "flagged_at": flagged,
                                                "ticket_ids": listed_by_scan(held, ci, flagged),
                                                "status": "awaiting the problem manager"}
    return cid, f"A problem candidate, {cid}, was flagged for {ci}. It awaits the problem manager."


EVENTS = {"problem-candidate": _arrive}

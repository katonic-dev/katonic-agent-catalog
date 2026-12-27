"""Seed of the change part of the service desk system: the change requests, the change freezes, the risk matrix and the
change rules IT-CK-1 to IT-CK-5.

A change request names what is to change: its configuration items and so its services, when the work is planned, how
long the service stops, how it is backed out, the risk the requester gave it and the approvals so far. The rules are
ITP-15 of the IT policy. The maintenance windows are the operations system's (MW-1 to MW-4). CHG-7011 to CHG-7013 keep
every rule but the approval, so a decision can be tried on them (systems/servicedesk_decisions.py). Those on the laptops
are planned at midday, for the change requests that arrive take the evenings of the same window.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, working_day_back
from .seed_servicedesk import free_id

RULES = [
    ("IT-CK-1", "The risk the matrix gives", "The risk given to the change is at least the risk the risk matrix gives it. "
     "(ITP-15)"),
    ("IT-CK-2", "Inside a maintenance window", "The planned work starts and ends inside a maintenance window of each service "
     "it works on. (ITP-15)"),
    ("IT-CK-3", "Outside a change freeze", "The planned work falls outside every change freeze of its services, unless it "
     "is an emergency change approved by the IT manager. (ITP-15)"),
    ("IT-CK-4", "No clash", "No other change works on the same configuration item at the same time. (ITP-15)"),
    ("IT-CK-5", "The approval the risk needs", "A change of high risk by the matrix is approved by the change board, and any "
     "other change by the change manager. (ITP-15)"),
]
# The risk matrix: (tier of the service, the service stops) -> risk. A change with no way back out is one step higher.
MATRIX = {(1, True): "high", (1, False): "medium", (2, True): "medium", (2, False): "low", (3, True): "low",
          (3, False): "low"}
STEPS = ("low", "medium", "high")
CHANGE_MANAGER = "EMP-3607"
IT_MANAGER = "EMP-3018"

# freeze, name, days ahead of the company date it starts and ends, services, why
FREEZES = [
    ("CFZ-1", "Finance close freeze", 28, 38, ["SVC-103", "SVC-104"], "the close of the books, while finance and payroll "
     "post the period's last entries"),
    ("CFZ-2", "Stocktake freeze", 52, 55, ["SVC-105", "SVC-102"], "the stocktake of the three sites, while the "
     "handhelds count every bin"),
]


def _approval(role: str, by: str, when: str) -> dict:
    return {"as": role, "by": by, "at": when}


# where each change was tested, working days before the company date it passed
TESTED = {"CHG-7001": ("on the spare core switch in the network lab", 4), "CHG-7002": ("on the ERP test server, CI-2007", 3),
          "CHG-7003": ("on the ERP test server, CI-2007, with a copy of last month's data", 9),
          "CHG-7004": ("on the remote access gateway's test listener", 2),
          "CHG-7005": ("on the file server's spare shelf in the lab", 3),
          "CHG-7006": ("in the test directory, with the payroll and HR system's test feed", 5),
          "CHG-7007": ("on the payroll and HR system's test instance", 4),
          "CHG-7010": ("on the backup server's test client", 2),
          "CHG-7011": ("on the laptops of the pilot ring", 2),
          "CHG-7012": ("on the spare core switch in the network lab", 4),
          "CHG-7013": ("on the laptops of the pilot ring", 1)}
LAPTOP_BACK_OUT = "Withdraw the update in device management; the laptops go back at their next check-in."
# why a change cannot be backed out, where it cannot
NO_BACK_OUT = {"CHG-7006": "A schema extension cannot be taken back once it is made. The directory keeps the new fields, "
                           "empty, and nothing reads them until the payroll and HR system sends them."}


def change_records(today: date) -> list[dict]:
    def tested(cid: str) -> dict:
        where, back = TESTED[cid]
        return {"where": where, "on": working_day_back(today, back), "result": "passed"}

    def chg(cid, title, cis, kind, risk, start, end, stops, outage, backout, backout_minutes, implementer, requested_by,
            approvals, description):
        return {"id": cid, "title": title, "configuration_items": cis, "kind": kind, "risk_as_given": risk,
                "planned_start": start, "planned_end": end, "service_stops": stops, "outage_minutes": outage,
                "back_out": backout, "back_out_minutes": backout_minutes, "implementer_id": implementer,
                "requested_by": requested_by, "requested_on": at(today, 3, "10:30"), "approvals": approvals,
                "description": description, "status": "awaiting the change check"}

    board = _approval("change board", CHANGE_MANAGER, at(today, 1, "14:40"))
    manager = _approval("change manager", CHANGE_MANAGER, at(today, 1, "11:15"))
    return [dict(c, tested=tested(c["id"]), no_back_out_reason=NO_BACK_OUT.get(c["id"])) for c in [
        chg("CHG-7001", "Core switch firmware update", ["CI-2002"], "normal", "high", at(today, -6, "02:00"),
            at(today, -6, "06:00"), True, 20, "Load the earlier firmware from the switch's second slot and restart it.", 25,
            "EMP-3605", "EMP-3605", [board],
            "The head office core switch takes the vendor's firmware with the fix for dropped ports. The head office "
            "network stops for about 20 minutes while the switch restarts."),
        chg("CHG-7002", "ERP database index rebuild", ["CI-2006"], "normal", "low", at(today, -6, "01:00"),
            at(today, -6, "03:00"), False, 0, "Stop the rebuild and put back the statistics saved before it.", 15,
            "EMP-3604", "EMP-3614", [manager],
            "The ERP database's indexes are rebuilt online to speed up the month-end reports. The ERP stays up."),
        chg("CHG-7003", "ERP application upgrade to the new release", ["CI-2005"], "normal", "high",
            at(today, -34, "01:00"), at(today, -34, "05:00"), True, 180,
            "Restore the server image taken before the upgrade and the database backup of the same hour.", 90,
            "EMP-3614", "EMP-3002", [board],
            "The ERP application server moves to the new release of the ERP. The ERP stops for about three hours."),
        chg("CHG-7004", "Remote access gateway certificate renewal", ["CI-2003"], "normal", "high",
            at(today, -13, "05:00"), at(today, -13, "06:30"), True, 10, "Put back the earlier certificate, which stays "
            "valid until the end of the month.", 10, "EMP-3605", "EMP-3605", [board],
            "The remote access gateway gets its new certificate. Remote sessions drop for about 10 minutes."),
        chg("CHG-7005", "File server storage expansion", ["CI-2011"], "normal", "low", at(today, -6, "03:00"),
            at(today, -6, "05:00"), False, 0, "Remove the new volume before anything is written to it.", 20, "EMP-3604",
            "EMP-3603", [manager],
            "Two disks are added to the Northgate file server and the new volume is made ready. The shares stay up."),
        chg("CHG-7006", "Directory schema extension for the new HR fields", ["CI-2016"], "normal", "high",
            at(today, -13, "02:00"), at(today, -13, "04:00"), False, 0, None, None, "EMP-3610", "EMP-3610", [manager],
            "The directory's schema gains the fields the payroll and HR system sends. Sign-in stays up. A schema extension "
            "cannot be taken back once it is made."),
        chg("CHG-7007", "Payroll and HR application patch", ["CI-2008"], "normal", "medium", at(today, -9, "19:00"),
            at(today, -9, "20:00"), True, 30, "Reinstall the earlier patch level from the vendor's package.", 30, "EMP-3614",
            "EMP-3014", [manager],
            "The payroll and HR application takes the vendor's patch for the holiday pay sums. It stops for about 30 "
            "minutes."),
        chg("CHG-7010", "Backup agent update on the file server", ["CI-2011", "CI-2018"], "normal", "low",
            at(today, -6, "02:30"), at(today, -6, "04:00"), False, 0, "Reinstall the earlier agent from the backup server.",
            15, "EMP-3604", "EMP-3604", [manager],
            "The backup agent on the Northgate file server is updated to the backup server's new version."),
        chg("CHG-7011", "Laptop operating system update, second ring", ["CI-2020"], "normal", "low", at(today, -2, "12:15"),
            at(today, -2, "13:05"), False, 0, LAPTOP_BACK_OUT, 30, "EMP-3615", "EMP-3615", [],
            "The month's operating system update goes to the laptops of the second ring."),
        chg("CHG-7012", "Core switch firmware update, second unit", ["CI-2002"], "normal", "high", at(today, -13, "02:00"),
            at(today, -13, "06:00"), True, 20, "Load the earlier firmware from the switch's second slot and restart it.", 25,
            "EMP-3605", "EMP-3605", [],
            "The second unit of the head office core switch takes the firmware the first one has. The head office network "
            "stops for about 20 minutes while the switch restarts."),
        chg("CHG-7013", "Laptop operating system update, third ring", ["CI-2020"], "normal", "low", at(today, -4, "12:15"),
            at(today, -4, "13:05"), False, 0, LAPTOP_BACK_OUT, 30, "EMP-3615", "EMP-3607", [],
            "The month's operating system update goes to the laptops of the third ring, the last. The change manager asked "
            "for it."),
    ]]


def build(today: date) -> dict:
    return {
        "sd_change_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sd_change_freezes": {f: {"id": f, "name": n, "starts": d_ago(today, -a), "ends": d_ago(today, -b),
                                  "services": list(s), "why": why} for f, n, a, b, s, why in FREEZES},
        "sd_change_risk_matrix": {"cells": [{"tier": t, "service_stops": s, "risk": r} for (t, s), r in MATRIX.items()],
                                  "no_way_back_out": "one step higher, and high stays high"},
        "sd_changes": {c["id"]: c for c in change_records(today)},
    }


def counts(d: dict) -> dict:
    held = [v for k, v in d.items() if (k == "sd_changes" or k.startswith("sd_changes_")) and isinstance(v, dict)]
    return {"change requests": sum(len(v) for v in held)}


def _arrive(store, n: int):
    """A new change request: a laptop update for the pilot ring, in the daily window for end-user devices."""
    today = store.settings.company_today
    cid = free_id(store, "CHG", 7901 + n)
    hour = 18 + (n // 4) % 4
    store.data["sd_changes"][cid] = {
        "id": cid, "title": "Laptop operating system update, pilot ring", "configuration_items": ["CI-2020"],
        "kind": "normal", "risk_as_given": "low", "planned_start": at(today, -(1 + n % 4), f"{hour}:00"),
        "planned_end": at(today, -(1 + n % 4), f"{hour}:50"), "service_stops": False, "outage_minutes": 0,
        "back_out": LAPTOP_BACK_OUT,
        "back_out_minutes": 30, "no_back_out_reason": None, "implementer_id": "EMP-3615", "requested_by": "EMP-3615",
        "requested_on": at(today, 0, "09:10"),
        "approvals": [_approval("change manager", CHANGE_MANAGER, at(today, 0, "09:40"))],
        "description": "The month's operating system update goes to the laptops of the pilot ring.",
        "tested": {"where": "on the laptops of the IT team, the ring before the pilot", "on": working_day_back(today, 2),
                   "result": "passed"},
        "status": "awaiting the change check"}
    return cid, f"A change request, {cid}, arrived for the laptops of the pilot ring. It awaits the change check."


EVENTS = {"change-request": _arrive}

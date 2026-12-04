"""Seed of the change quality part of the service desk system: the quality rules IT-CQ-1 to IT-CQ-6 and the change
requests CHG-7101 to CHG-7107, raised and waiting for the quality check that comes before the risk check.

A change request is read for its quality before its risk: whether it names what it changes, gives a risk, says how it was
tested and how it is backed out, names who carries the work out, and whether its approvals so far name who gave them and
when. The rules are ITP-15 of the IT policy, and ITP-10 for a contractor's account. The change requests are held with
the other change requests (sd_changes), so the risk check reads them too.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, working_day_back
from .seed_servicedesk_changes import CHANGE_MANAGER, IT_MANAGER

RULES = [
    ("IT-CQ-1", "What changes", "The request names each configuration item it changes, and each is one the configuration "
     "database holds. (ITP-15)"),
    ("IT-CQ-2", "The risk given", "The request gives the change a risk: low, medium or high. (ITP-15)"),
    ("IT-CQ-3", "How it was tested", "The request says where the change was tested and that the test passed. (ITP-15)"),
    ("IT-CQ-4", "How it is backed out", "The request gives the steps to back the change out and the minutes they take, or "
     "says it cannot be backed out and why. (ITP-15)"),
    ("IT-CQ-5", "Who does the work", "The request names who carries the work out, with an account that is enabled on the "
     "planned day. (ITP-15, ITP-10)"),
    ("IT-CQ-6", "Who approved it", "Each approval names who gave it and when, and nobody approves a change they asked for or "
     "carry out. (ITP-15)"),
]
RISKS = ("low", "medium", "high")


def quality_records(today: date) -> list[dict]:
    def wd_at(n: int, clock: str) -> str:
        """A time on the working day n working days before the company date."""
        return f"{working_day_back(today, n)}T{clock}"

    def tested(where: str, back: int, result: str = "passed", fault_open: str | None = None) -> dict:
        return {"where": where, "on": working_day_back(today, back), "result": result, "fault_open": fault_open}

    def approval(role: str, by: str, when: str, how: str | None = None) -> dict:
        return {"as": role, "by": by, "at": when, "how": how}

    def chg(cid, title, cis, kind, risk, start, end, stops, outage, backout, backout_minutes, no_back_out_reason,
            implementer, requested_by, requested_on, approvals, test, description):
        return {"id": cid, "title": title, "configuration_items": cis, "kind": kind, "risk_as_given": risk,
                "planned_start": start, "planned_end": end, "service_stops": stops, "outage_minutes": outage,
                "back_out": backout, "back_out_minutes": backout_minutes, "no_back_out_reason": no_back_out_reason,
                "implementer_id": implementer, "requested_by": requested_by, "requested_on": requested_on,
                "approvals": approvals, "tested": test, "description": description, "status": "awaiting the change check"}

    emergency_day = working_day_back(today, 2)
    return [
        chg("CHG-7101", "Mail gateway spam filter rules update", ["CI-2001"], "normal", "low", at(today, -2, "18:30"),
            at(today, -2, "19:30"), False, 0, "Load the rule set saved before the update.", 10, None, "EMP-3615",
            "EMP-3600", wd_at(1, "09:20"), [approval("change manager", CHANGE_MANAGER, at(today, 0, "08:50"))],
            tested("on the mail gateway's test policy, with a day of held mail", 3),
            "The mail gateway takes the new spam filter rules that hold back the invoice scam mails the service desk has "
            "seen this month. Mail keeps flowing."),
        chg("CHG-7102", "Sign-in service number matching for authenticator approvals", ["CI-2017"], "normal", "medium",
            at(today, -20, "02:30"), at(today, -20, "03:30"), False, 0,
            "Turn number matching off again in the sign-in service's settings.", None, None, "EMP-3610", "EMP-3610",
            wd_at(2, "15:10"), [approval("change manager", CHANGE_MANAGER, wd_at(1, "10:05"))], None,
            "An approval in the authenticator app asks for the number the sign-in page shows, so that a push nobody asked "
            "for cannot be approved by a tap. Sign-in stays up."),
        chg("CHG-7103", "Warehouse pick screens and handheld scanner profile for short picks", ["CI-2009", "CI-2099"],
            "normal", None, at(today, -34, "01:30"), at(today, -34, "03:00"), True, 20,
            "Restore the pick screens and the scanner profile saved before the update.", 30, None, "EMP-3604", "EMP-3033",
            wd_at(1, "16:45"), [],
            tested("on the warehouse test server with two handhelds", 2, "passed with a fault open",
                   "the handheld beeps twice on a short pick"),
            "The pick screens on the warehouse management server and the handhelds' scanner profile change for short "
            "picks: a picker who finds fewer items than asked scans the bin and keys the count. The warehouse system stops "
            "for about 20 minutes."),
        chg("CHG-7104", "Production cloud account storage access logs", ["CI-2019"], "normal", "medium",
            at(today, -20, "04:00"), at(today, -20, "05:00"), False, 0, "Turn the storage access logs off again.", 5, None,
            "CNA-432", "EMP-3613", wd_at(2, "11:40"), [approval("change manager", CHANGE_MANAGER, wd_at(1, "14:20"))],
            tested("in the test cloud account", 4),
            "Every read and write to the production storage is logged, for the audit of who opened the customer files. "
            "Nothing stops."),
        dict(chg("CHG-7105", "Ferry Row site router routing moved to the second line card", ["CI-2004"], "emergency", "high",
            f"{emergency_day}T16:40", f"{emergency_day}T17:10", True, 5,
            "Put back the router's configuration saved that morning.", 10, None, "CNA-431", "EMP-3605",
            f"{emergency_day}T18:10",
            [approval("IT manager", IT_MANAGER, f"{emergency_day}T16:30", "by phone, written into the request after")],
            None,
            "The Ferry Row site router lost its routes when a line card failed at 16:05, and the site was off the network. "
            "The routing was moved to the second line card and the site came back at 17:10. The request was raised after "
            "the work."),
             made={"started": f"{emergency_day}T16:40", "ended": f"{emergency_day}T17:10", "outage_minutes": 5,
                   "backed_out_at": None, "why_backed_out": None,
                   "checked": {"by": "EMP-3605", "at": f"{emergency_day}T17:15", "works": True,
                               "note": "the Ferry Row laptops and printers reached the head office systems"}}),
        chg("CHG-7106", "Backup server storage firmware update", ["CI-2018"], "normal", "medium", at(today, -13, "02:00"),
            at(today, -13, "04:00"), False, 0, None, None,
            "The storage firmware cannot be taken back to the earlier version once it is loaded; the vendor supports only "
            "the new one.", "EMP-3604", "EMP-3603", wd_at(2, "09:30"),
            [approval("change manager", "EMP-3604", wd_at(1, "17:05"), "as deputy while the change manager is away")],
            tested("on the backup server's spare controller in the lab", 3),
            "The backup server's storage takes the vendor's firmware for the disk faults it has logged. Backups wait until "
            "it is back; the file shares stay up."),
        chg("CHG-7107", "Browser setting for the new expense site", ["CI-2020"], "normal", "low", at(today, -3, "12:00"),
            at(today, -3, "12:30"), False, 0,
            "Remove the setting in device management; the laptops drop it at their next check-in.", 30, None, None,
            "EMP-3600", wd_at(1, "13:15"), [approval("change manager", CHANGE_MANAGER, at(today, 0, "09:05"))],
            tested("on the laptops of the IT team", 1),
            "Company laptops open the new expense site without a certificate prompt. Nothing stops."),
    ]


def build(today: date) -> dict:
    return {
        "sd_change_quality_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sd_changes_quality": {c["id"]: c for c in quality_records(today)},
    }

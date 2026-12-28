"""Seed of the alerts part of the operations system: the alert rules IT-AL-1 to IT-AL-5, the monitoring alerts of
seven nights, ALM-9301 to ALM-9321, the alert reports ALR-8501 to ALR-8507, one for each night, and one open incident.
ALR-8507 is the report the change of the decisions part is tried on.

An alert is what monitoring raises on a configuration item: what it saw, whether it is a warning or critical, when it
began and when it cleared. An alert report is what monitoring writes each morning for the night before, from 18:00 to
06:00: the alerts that began in the period, by id, and the maintenance windows held in it. The daily end-user devices
window is held every evening, and the weekly infrastructure window in the night that ends the day before the company
date. The rules are ITP-22.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at
from .seed_operations import WINDOWS

RULES = [
    ("IT-AL-1", "One group", "Alerts on one configuration item that began within 30 minutes of one another are one "
     "group. (ITP-22)"),
    ("IT-AL-2", "Inside a maintenance window", "A group that began inside a maintenance window of its item's service and "
     "cleared before the window ended is set aside. (ITP-22)"),
    ("IT-AL-3", "An open incident", "A group on a configuration item with an open incident is added to that incident. "
     "(ITP-22)"),
    ("IT-AL-4", "A ticket", "A critical alert, and a warning that lasted 30 minutes or longer or is still on when the "
     "period ends, call for an incident ticket. (ITP-22)"),
    ("IT-AL-5", "No ticket", "Any other group is listed, and no ticket is opened. (ITP-22)"),
]
GROUP_MINUTES = 30
LONG_MINUTES = 30
PERIOD = ("18:00", "06:00")
SET = "sd_tickets_alerts"

# alert, night (0: the night that ends on the company date), configuration item, severity, what monitoring saw, the
# clock it began, the clock it cleared (None: still on when the period ended)
ALERTS = [
    ("ALM-9301", 5, "CI-2020", "warning", "check-ins below the usual number", "19:10", "19:25"),
    ("ALM-9302", 5, "CI-2012", "warning", "print queue above 50 jobs", "20:05", "20:17"),
    ("ALM-9303", 5, "CI-2011", "warning", "storage above 90 percent", "23:40", "23:55"),
    ("ALM-9304", 4, "CI-2010", "critical", "3 of 14 access points not answering", "03:12", "03:15"),
    ("ALM-9305", 4, "CI-2008", "warning", "response time above 2 seconds", "01:00", "01:30"),
    ("ALM-9306", 4, "CI-2005", "warning", "error rate above 1 percent", "04:20", "04:49"),
    ("ALM-9307", 3, "CI-2005", "warning", "response time above 2 seconds", "22:00", "22:10"),
    ("ALM-9308", 3, "CI-2005", "warning", "error rate above 1 percent", "22:30", "22:41"),
    ("ALM-9309", 3, "CI-2005", "warning", "response time above 2 seconds", "23:01", "23:09"),
    ("ALM-9310", 3, "CI-2003", "warning", "sessions above 80 percent of the licence", "05:20", None),
    ("ALM-9311", 2, "CI-2031", "critical", "host not answering", "02:40", "02:52"),
    ("ALM-9312", 2, "CI-2012", "warning", "print queue above 50 jobs", "00:10", "00:22"),
    ("ALM-9313", 1, "CI-2011", "warning", "load above 85 percent", "02:10", "02:25"),
    ("ALM-9314", 1, "CI-2011", "warning", "storage above 90 percent", "02:31", "03:05"),
    ("ALM-9315", 1, "CI-2018", "warning", "backup job running long", "05:40", "07:20"),
    ("ALM-9316", 1, "CI-2002", "critical", "port down", "01:58", "02:20"),
    ("ALM-9317", 0, "CI-2011", "warning", "load above 85 percent", "23:40", "00:25"),
    ("ALM-9318", 0, "CI-2020", "critical", "check-ins stopped", "19:30", "19:38"),
    ("ALM-9319", 0, "CI-2008", "warning", "response time above 2 seconds", "04:10", "04:22"),
    ("ALM-9320", 6, "CI-2015", "critical", "health check not answered", "03:12", "03:15"),
    ("ALM-9321", 6, "CI-2017", "warning", "error rate above 1 percent", "04:20", "04:49"),
]

# report, night
REPORTS = [("ALR-8501", 5), ("ALR-8502", 4), ("ALR-8503", 3), ("ALR-8504", 2), ("ALR-8505", 1), ("ALR-8506", 0),
           ("ALR-8507", 6)]

# what arrives: configuration item, severity, what monitoring saw
ARRIVALS = [
    ("CI-2015", "critical", "back end not answering"),
    ("CI-2008", "warning", "response time above 2 seconds"),
    ("CI-2009", "critical", "pick list service not answering"),
]


def clock(today: date, night: int, hhmm: str) -> str:
    """A clock of a night as a time: from 18:00 it is the evening before the night's last day."""
    return at(today, night + (1 if hhmm >= "18:00" else 0), hhmm)


def later(today: date, night: int, began: str, hhmm: str) -> str:
    """The clock an alert cleared, on or after the time it began."""
    cleared = clock(today, night, hhmm)
    return cleared if cleared >= began else at(today, night, hhmm)


def windows_held(today: date, night: int) -> list:
    """The maintenance windows held in a night: the daily one every evening, the weekly one where its date falls."""
    held = []
    for wid, _, _, ahead, _, _ in WINDOWS:
        if wid == "MW-4":
            held.append({"window_id": wid, "from": at(today, night + 1, "18:00"), "to": at(today, night + 1, "22:00")})
        if wid == "MW-1" and (ahead[0] + night) % 7 == 0:
            held.append({"window_id": wid, "from": at(today, night, "02:00"), "to": at(today, night, "06:00")})
    return sorted(held, key=lambda w: w["from"])


def report(today: date, rid: str, night: int, ids: list) -> dict:
    return {"id": rid, "from": at(today, night + 1, PERIOD[0]), "to": at(today, night, PERIOD[1]),
            "alert_ids": list(ids), "windows_held": windows_held(today, night),
            "status": "awaiting the infrastructure lead"}


def build(today: date) -> dict:
    alerts = {}
    for aid, night, ci, severity, what, began, cleared in ALERTS:
        start = clock(today, night, began)
        alerts[aid] = {"id": aid, "configuration_item_id": ci, "severity": severity, "what": what, "began_at": start,
                       "cleared_at": later(today, night, start, cleared) if cleared else None}
    reports = {}
    for rid, night in REPORTS:
        r = report(today, rid, night, [])
        r["alert_ids"] = sorted(a["id"] for a in alerts.values() if r["from"] <= a["began_at"] < r["to"])
        if r["alert_ids"] != sorted(a[0] for a in ALERTS if a[1] == night):
            raise ValueError(f"{rid} holds {r['alert_ids']}, which are not the alerts of its night")
        reports[rid] = r
    ticket = {"id": "SDT-4601", "kind": "incident", "title": "Northgate file server slow to open large drawings",
              "category_id": "SDC-12", "configuration_item_id": "CI-2011", "opened_at": at(today, 1, "16:20"),
              "opened_by": "EMP-3030", "impact": "a team or a site", "urgency": "work is slowed", "priority": "P3",
              "status": "open", "resolved_at": None,
              "description": "Large drawings on the Northgate shares take minutes to open from the engineering office."}
    return {
        "op_alert_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "op_alerts": alerts,
        "op_alert_reports": reports,
        SET: {ticket["id"]: ticket},
    }


def counts(d: dict) -> dict:
    return {"monitoring alerts": len(d.get("op_alerts", {})), "alert reports": len(d.get("op_alert_reports", {}))}


def _arrive(store, n: int):
    """A new alert report: the alerts since 06:00 on the company date, with one new alert."""
    today = store.settings.company_today
    ci, severity, what = ARRIVALS[n % len(ARRIVALS)]
    aid, rid = f"ALM-{9901 + n}", f"ALR-{8901 + n}"
    began = at(today, 0, f"06:{10 + (n * 7) % 45:02d}")
    store.data["op_alerts"][aid] = {"id": aid, "configuration_item_id": ci, "severity": severity, "what": what,
                                    "began_at": began, "cleared_at": at(today, 0, f"07:{(n * 7) % 45:02d}")}
    store.data["op_alert_reports"][rid] = {"id": rid, "from": at(today, 0, "06:00"), "to": at(today, 0, "12:00"),
                                           "alert_ids": [aid], "windows_held": [],
                                           "status": "awaiting the infrastructure lead"}
    return rid, f"An alert report, {rid}, was written for the morning. It awaits the infrastructure lead."


EVENTS = {"alert-report": _arrive}

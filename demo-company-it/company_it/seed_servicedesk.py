"""Seed of the service desk system, the base: the IT services with their tier and owner, the configuration items behind
them, the support groups with their members, the ticket categories, the priority matrix with its targets, and the IT
policy that every rule of the IT pack is taken from.

A part of the service desk system adds its own records beside these, each in a module seed_servicedesk_<part>.py, found
by file name. A part never changes a record of this file.
"""

from __future__ import annotations

from datetime import date

# service, name, tier (1 is the most critical), owner, support group, hours of support
SERVICES = [
    ("SVC-101", "Email and calendar", 2, "EMP-3018", "SDG-2", "working days, 07:00 to 19:00"),
    ("SVC-102", "Network and remote access", 1, "EMP-3603", "SDG-4", "every day, all hours"),
    ("SVC-103", "ERP (finance, purchasing and orders)", 1, "EMP-3002", "SDG-6", "every day, all hours"),
    ("SVC-104", "Payroll and HR system", 2, "EMP-3014", "SDG-6", "working days, 07:00 to 19:00"),
    ("SVC-105", "Warehouse management", 1, "EMP-3033", "SDG-6", "every day, all hours"),
    ("SVC-106", "File shares", 2, "EMP-3018", "SDG-3", "working days, 07:00 to 19:00"),
    ("SVC-107", "Laptops, tablets and phones", 3, "EMP-3603", "SDG-2", "working days, 08:00 to 18:00"),
    ("SVC-108", "Printing", 3, "EMP-3603", "SDG-2", "working days, 08:00 to 18:00"),
    ("SVC-109", "Plant floor systems", 1, "EMP-3024", "SDG-3", "every day, all hours"),
    ("SVC-110", "Field service app", 2, "EMP-3100", "SDG-6", "every day, 06:00 to 22:00"),
    ("SVC-111", "Sign-in and directory", 1, "EMP-3018", "SDG-5", "every day, all hours"),
    ("SVC-112", "Cloud hosting", 1, "EMP-3603", "SDG-7", "every day, all hours"),
]

# support group, name, lead, members
SUPPORT_GROUPS = [
    ("SDG-1", "Service desk", "EMP-3600", ["EMP-3600", "EMP-3601", "EMP-3602", "EMP-3019"]),
    ("SDG-2", "End-user computing", "EMP-3615", ["EMP-3615", "EMP-3019"]),
    ("SDG-3", "Infrastructure", "EMP-3603", ["EMP-3603", "EMP-3604"]),
    ("SDG-4", "Network", "EMP-3605", ["EMP-3605", "EMP-3603"]),
    ("SDG-5", "Identity and access", "EMP-3610", ["EMP-3610", "EMP-3018"]),
    ("SDG-6", "Business applications", "EMP-3614", ["EMP-3614", "EMP-3604"]),
    ("SDG-7", "Cloud platform", "EMP-3606", ["EMP-3606", "EMP-3603"]),
    ("SDG-8", "Change and problem", "EMP-3607", ["EMP-3607", "EMP-3608", "EMP-3616"]),
]

# category, name, the group it goes to, the service it is about
CATEGORIES = [
    ("SDC-1", "Sign-in, password or sign-in method", "SDG-1", "SVC-111"),
    ("SDC-2", "Access to a system or a shared folder", "SDG-5", "SVC-111"),
    ("SDC-3", "Email and calendar", "SDG-2", "SVC-101"),
    ("SDC-4", "Laptop, tablet or phone fault", "SDG-2", "SVC-107"),
    ("SDC-5", "Software install or licence", "SDG-2", "SVC-107"),
    ("SDC-6", "Network, wifi or remote access", "SDG-4", "SVC-102"),
    ("SDC-7", "Printing", "SDG-2", "SVC-108"),
    ("SDC-8", "ERP", "SDG-6", "SVC-103"),
    ("SDC-9", "Warehouse system", "SDG-6", "SVC-105"),
    ("SDC-10", "Plant floor systems", "SDG-3", "SVC-109"),
    ("SDC-11", "Field service app", "SDG-6", "SVC-110"),
    ("SDC-12", "File shares", "SDG-3", "SVC-106"),
]

# Impact: how many are stopped. Urgency: how soon it hurts. The matrix gives the priority.
IMPACTS = ("one person", "a team or a site", "the whole company or a tier 1 service")
URGENCIES = ("work can go on", "work is slowed", "work has stopped")
MATRIX = {
    ("one person", "work can go on"): "P4", ("one person", "work is slowed"): "P4", ("one person", "work has stopped"): "P3",
    ("a team or a site", "work can go on"): "P3", ("a team or a site", "work is slowed"): "P3",
    ("a team or a site", "work has stopped"): "P2",
    ("the whole company or a tier 1 service", "work can go on"): "P3",
    ("the whole company or a tier 1 service", "work is slowed"): "P2",
    ("the whole company or a tier 1 service", "work has stopped"): "P1",
}
# priority, first response target, resolution target, how the clock runs
TARGETS = [
    ("P1", "15 minutes", "4 hours", "every hour of every day"),
    ("P2", "30 minutes", "8 hours", "every hour of every day"),
    ("P3", "4 working hours", "3 working days", "working hours, 08:00 to 18:00 on working days"),
    ("P4", "1 working day", "5 working days", "working hours, 08:00 to 18:00 on working days"),
]
TARGET_MINUTES = {"P1": (15, 240), "P2": (30, 480), "P3": (240, 1800), "P4": (600, 3000)}

# configuration item, name, kind, service, environment, the group that looks after it
CONFIGURATION_ITEMS = [
    ("CI-2001", "Mail gateway", "application", "SVC-101", "production", "SDG-2"),
    ("CI-2002", "Head office core switch", "network device", "SVC-102", "production", "SDG-4"),
    ("CI-2003", "Remote access gateway", "network device", "SVC-102", "production", "SDG-4"),
    ("CI-2004", "Ferry Row site router", "network device", "SVC-102", "production", "SDG-4"),
    ("CI-2005", "ERP application server", "server", "SVC-103", "production", "SDG-6"),
    ("CI-2006", "ERP database", "database", "SVC-103", "production", "SDG-3"),
    ("CI-2007", "ERP test server", "server", "SVC-103", "test", "SDG-6"),
    ("CI-2008", "Payroll and HR application", "application", "SVC-104", "production", "SDG-6"),
    ("CI-2009", "Warehouse management server", "server", "SVC-105", "production", "SDG-6"),
    ("CI-2010", "Warehouse handheld network", "network device", "SVC-105", "production", "SDG-4"),
    ("CI-2011", "File server, Northgate", "server", "SVC-106", "production", "SDG-3"),
    ("CI-2012", "Print server", "server", "SVC-108", "production", "SDG-2"),
    ("CI-2013", "Press shop control server", "server", "SVC-109", "production", "SDG-3"),
    ("CI-2014", "Finishing line control server", "server", "SVC-109", "production", "SDG-3"),
    ("CI-2015", "Field service app back end", "application", "SVC-110", "production", "SDG-6"),
    ("CI-2016", "Directory servers", "server", "SVC-111", "production", "SDG-5"),
    ("CI-2017", "Sign-in service", "application", "SVC-111", "production", "SDG-5"),
    ("CI-2018", "Backup server", "server", "SVC-106", "production", "SDG-3"),
    ("CI-2019", "Production cloud account", "cloud account", "SVC-112", "production", "SDG-7"),
    ("CI-2020", "Device management service", "application", "SVC-107", "production", "SDG-2"),
]

# The IT policy. Every rule of the IT pack names the clause it comes from.
IT_POLICY = [
    ("ITP-1", "Scope and owner", "This policy holds for every person with a Tarnwell Group account, every company device and "
     "every system IT runs. The IT manager owns it and the IT compliance lead keeps it up to date."),
    ("ITP-2", "Accounts are personal", "Every account belongs to one person. An account is never shared and a password is "
     "never told to anyone, the service desk included: the service desk never asks for a password. A shared mailbox or a "
     "service account has a named owner."),
    ("ITP-3", "Passwords", "A password is at least 14 characters long. It is changed when it may be known to someone else, "
     "and not on a fixed timetable. A password used for a company account is not used anywhere else."),
    ("ITP-4", "Sign-in methods", "Every account registers an authenticator app as its second sign-in method. A text message "
     "is allowed only as a stopgap, for at most 30 days, while a new authenticator app is set up."),
    ("ITP-5", "Confirming a person before a reset", "Before a password or a sign-in method is reset, the service desk "
     "confirms the person by one of three methods: a prompt approved in the authenticator app already registered on the "
     "account, a video call in which the person shows the photo identity card held on the staff register, or a recorded "
     "call in which the person's line manager confirms them. Security questions, a message from a personal email address "
     "and a phone number that is not on record are never enough. A new password is given only to the account holder, in "
     "the call or through the sign-in page, and never sent to an address outside the company. The reset of an admin "
     "account needs a second service desk analyst to confirm the person as well."),
    ("ITP-6", "Access requests", "Access beyond what a person's role profile gives needs an access request. The person's "
     "line manager approves it. Access to a sensitive group is approved by the business system's owner as well, and access "
     "to a privileged group by the IT manager. Nobody approves their own request, and privileged access is held by a "
     "separate admin account. Two pairs of groups are kept apart, and nobody holds both of a pair: ERP purchasing and ERP "
     "finance posting, and the payroll and HR system's users and its administrators."),
    ("ITP-7", "Joiners", "A starter's account is created no earlier than 5 working days before the start date and stays "
     "disabled until the start date. The starter receives the access, the software and the devices of the role profile of "
     "their department, and nothing more without an access request. A person who rejoins does not get an earlier account "
     "back until the IT manager has checked what it still holds."),
    ("ITP-8", "Movers", "When a person moves to another department, the groups of the old role profile and the old "
     "department that the new ones do not give are removed within 5 working days of the move date, unless the new line "
     "manager approves keeping one through an access request. The groups of the new role profile and department are given "
     "from the move date."),
    ("ITP-9", "Leavers", "A leaver's accounts are disabled by the end of the last working day. Company devices are returned "
     "within 5 working days of the last working day. Software seats are taken back for others. The mailbox is kept for 90 "
     "days under the line manager and then removed."),
    ("ITP-10", "Contractors", "A contractor's account has a sponsor, who is an employee, and an end date at most 6 months "
     "ahead. The sponsor is asked 10 working days before the end date whether to extend it. The account is disabled on its "
     "end date unless the sponsor has extended it before then, and an extension is again at most 6 months."),
    ("ITP-11", "Access reviews", "Every quarter the owner of each business system reviews who holds its sensitive and "
     "privileged groups, and the IT manager reviews the owner's own access. An account with no sign-in for 90 days, an "
     "account of a leaver, access that neither the role profile nor an approved access request gives, and a person who "
     "holds both groups of a pair kept apart are each marked for the owner's decision."),
    ("ITP-12", "Devices", "A company device is encrypted and managed, and checks in with device management at least every "
     "30 days. A device that is not encrypted, not managed or has not checked in for more than 30 days is out of "
     "compliance. An exception is approved by the IT compliance lead, with an end date at most 90 days ahead."),
    ("ITP-13", "Patching", "Security updates go out in rings: the pilot ring within 3 days of release, the early ring within "
     "7 days and the broad ring within 14 days. A critical update reaches every ring within 7 days. A device that cannot "
     "take an update needs an exception under ITP-12."),
    ("ITP-14", "Software", "Only software of the approved catalogue is installed on a company device. A seat not used for 90 "
     "days is taken back, after the person's line manager has been told. A renewal is decided on the seats in use, and no "
     "fewer than the contract's minimum, before the vendor's notice date: a seat is in use when it was used in the 90 days "
     "before the renewal brief, or assigned in them. A renewal that costs more for the new term than for the term before "
     "is approved by the IT finance manager. Each install of a product licensed per user is covered by a seat of the "
     "device's holder, and a seat covers its holder's installs on every device the holder holds. An install on a device "
     "in stock is removed."),
    ("ITP-15", "Changes", "Every change to a production system has a change request with its risk, how it was tested, how it "
     "is backed out and who approved it. The request names the configuration items it changes and who carries the work "
     "out, and nobody approves a change they asked for or carry out. Its risk is at least what the risk matrix gives: a "
     "change that stops a tier 1 service is high; one that works on a tier 1 service and stops nothing, or stops a tier 2 service, is medium; any "
     "other is low; and a change with no way back out is one step higher. A high-risk change is approved by the change "
     "board, and any other change by the change manager. The work is done inside a maintenance window of each service it "
     "works on, and no two changes work on the same configuration item at the same time. No change is made in a change "
     "freeze except an emergency change approved by the IT manager. Every change is reviewed after it is made, once the 3 "
     "days after its work have ended: whether the work kept to its planned time and to the outage the request gave, "
     "whether the service was checked after the work and works, whether the change was backed out, and whether an "
     "incident on its configuration items began in those 3 days."),
    ("ITP-16", "Incidents and backups", "A major incident is run by the major incident manager, who sends an update to the "
     "people affected at least every hour until it is resolved, and a review is written within 5 working days. Production "
     "systems are backed up every night and backups are kept for 35 days. A restore of each production system is tested "
     "every quarter."),
    ("ITP-17", "Cloud", "Every cloud resource carries three tags: its cost centre, its owner and its environment. A resource "
     "without them is reported to its account's owner. Cloud costs are shown to each cost centre every month. A commitment "
     "to buy capacity ahead is proposed by the cloud cost lead and approved by the IT finance manager."),
    ("ITP-18", "Service desk", "Every ticket is given a priority from its impact and its urgency by the priority matrix, "
     "and its first response and its resolution are due within the targets of its priority. The clock of a P1 or P2 "
     "ticket runs every hour of every day; the clock of a P3 or P4 ticket runs in working hours, 08:00 to 18:00 on "
     "working days. The clock stops while a ticket waits on the person who raised it. A ticket with a quarter of a "
     "target's time or less left is at risk, and the service desk lead decides what is done about a ticket at risk or "
     "past its target."),
    ("ITP-19", "Problems", "Three or more incidents on one configuration item that began within 30 days, the first to the "
     "last, or one P1 incident, call for a problem record, which the problem manager opens. A ticket closed as a "
     "duplicate of another is counted once. Incidents on a configuration item that has an open problem record are added "
     "to it, not to a new one. A problem record names each change on the configuration item whose work ended in the 3 "
     "days before one of its incidents began."),
    ("ITP-20", "The asset register", "Every company device has a record in the asset register with its serial number, "
     "model, holder and status, and only the IT asset manager changes a record. Each month the register is reconciled, "
     "by serial number, with what the device management service saw in the 30 days before. A company device the service "
     "saw that has no record is given one. The holder of a device is the person who uses it: where the holder did not "
     "sign in to the device in the 30 days, or another person signed in to it on 14 or more of them, the holder is "
     "confirmed with the holder's line manager before the record is changed. A device in stock is signed in to by no "
     "one; where a person signed in to one, the IT asset manager finds who holds it."),
    ("ITP-21", "Refresh", "A device is replaced when its warranty ends, and before the support of its model ends. A "
     "replacement is ordered when 90 days or fewer of the warranty are left, and a device whose model's support ends "
     "within 180 days is replaced before that day. A device is replaced by the approved replacement of its model, which "
     "the IT asset manager orders, and the old device is collected when the new one is handed over. A device in stock "
     "whose model's support ends within 180 days is not issued again and is retired."),
    ("ITP-22", "Monitoring and alerts", "Every monitored configuration item raises an alert when it leaves its limits, a "
     "warning or a critical alert, kept with the time it began and the time it cleared. Each morning the alerts of the "
     "night are read as groups: alerts on one configuration item that began within 30 minutes of one another are one "
     "group. A group that began inside a maintenance window of its item's service and cleared before the window ended is "
     "set aside. A group on a configuration item with an open incident is added to that incident. A critical alert, and "
     "a warning that lasted 30 minutes or longer or is still on when the period ends, call for an incident ticket, which "
     "the infrastructure lead opens. Any other group is listed, and no ticket is opened."),
    ("ITP-23", "Backup checks", "Each morning the backup runs of the night are read, backup set by backup set. A run that "
     "failed or did not start is run again that day by the infrastructure engineer. A production system with no good "
     "backup for 2 nights or more is overdue, and the infrastructure lead is told. A restore test counts for a quarter, "
     "92 days from the day it passed; a restore test that failed counts for nothing, and the restore is tested again."),
    ("ITP-24", "Cloud rightsizing", "Each month every cloud account is scanned for resources that are larger than their "
     "use. A resource is measured over the 14 days before the scan, and one that has run for fewer than 14 days is not "
     "measured. A resource whose highest processor use in the 14 days was 5% or lower is idle, and is proposed to be shut "
     "down. A resource that is not idle, whose highest processor use and highest memory use were both 40% or lower, is "
     "proposed for the size below its own. The saving of a proposal is counted for a month of 730 hours at the price "
     "list. The owner of a resource decides whether it is resized or shut down, and the cloud engineer makes the change; "
     "a resource with no owner tag goes to the owner of its account. The cloud cost lead puts each month's list to the "
     "owners."),
    ("ITP-25", "Cloud cost anomalies", "Each day the cost of each cloud account is read, cost centre by cost centre, "
     "against the average of its cost on the 14 days before. A cost that is more than 25% above that average, and USD 20 "
     "or more above it, has broken its range. A deployment to the account that touched resources of the cost centre, "
     "made on the day or on one of the 2 days before, matches the cost; so does a change of a resource's cost centre tag "
     "to the cost centre, made on the day or the day before. The note on a cost that broke its range goes to the manager "
     "of the cost centre; a cost with no cost centre tag, or with a tag that names no cost centre, goes to the owner of "
     "its account. The cloud cost lead decides what is sent."),
    ("ITP-26", "Cloud showback", "Each month the cost of each cloud account is shown to the cost centres. The cost of a "
     "resource goes to the cost centre its tag names. A charge of the account that belongs to no resource is shared among "
     "the cost centres in proportion to the cost that goes to each, each share rounded down to the cent, with the cents "
     "left over going to the largest. The cost of resources with no cost centre tag is shown on its own line and takes "
     "no share; where it is more than 5% of the account's bill, the owner of the account tags the resources before the "
     "next month's report. The cost of a resource whose tag names no cost centre of the register is shown on its own "
     "line, and the report is not signed off until the tag is put right. The lines add up to the account's bill. The IT "
     "finance manager signs the report off."),
    ("ITP-27", "Cloud commitments", "A commitment buys capacity ahead: a number of units of one size in one cloud account "
     "for 12 months of 730 hours, paid at the start, at 30% below the price list, so that it breaks even after 8.4 "
     "months of full use. Only steady use is committed: the resources of the size that have run for 90 days or more. A "
     "resource on the rightsizing scan's list is not counted until its owner has decided. The units under a commitment "
     "the account already holds are taken off; a commitment that ends in 30 days or fewer counts as ended. The cloud "
     "cost lead proposes a commitment and the IT finance manager approves it; one of USD 10,000 or more is approved by "
     "the chief financial officer as well."),
    ("ITP-28", "Service levels", "Each month the levels of each IT service are reported to its owner. A tier 1 service "
     "is down for no more than 45 minutes in a month, a tier 2 service for no more than 240 and a tier 3 service for no "
     "more than 480; planned work that was announced does not count. A service keeps its first response level when 90% "
     "or more of the month's tickets had a first response within the target of their priority, and its resolution level "
     "when 90% or more were resolved within it. Exactly on a limit meets the level. A ticket that missed a target "
     "carries the reason on record; a miss with no reason goes back to the lead of the support group before the report "
     "is signed off. The owner of the service signs the report off."),
    ("ITP-29", "Control evidence", "What this policy asks to be done is also shown. When an auditor asks for the evidence "
     "of IT controls for a period, the pack holds, for each control, a record for each item the request lists. A record "
     "is evidence for the period when it is dated in it, the first and the last day included, and names who signed it. "
     "An item with no record, a record dated outside the period and a record nobody signed are gaps. The IT compliance "
     "lead decides what is submitted, and a pack with a gap is not submitted until the gap is closed."),
]


def build_servicedesk(today: date) -> dict:
    return {
        "sd_services": {s: {"id": s, "name": n, "tier": t, "owner_id": o, "support_group_id": g, "hours": h}
                        for s, n, t, o, g, h in SERVICES},
        "sd_support_groups": {g: {"id": g, "name": n, "lead_id": lead, "members": list(m)} for g, n, lead, m in SUPPORT_GROUPS},
        "sd_categories": {c: {"id": c, "name": n, "support_group_id": g, "service_id": s} for c, n, g, s in CATEGORIES},
        "sd_priority_matrix": {"impacts": list(IMPACTS), "urgencies": list(URGENCIES),
                               "cells": [{"impact": i, "urgency": u, "priority": p} for (i, u), p in MATRIX.items()],
                               "targets": [{"priority": p, "first_response": r, "resolution": f, "clock": c}
                                           for p, r, f, c in TARGETS]},
        "sd_configuration_items": {c: {"id": c, "name": n, "kind": k, "service_id": s, "environment": e, "support_group_id": g}
                                   for c, n, k, s, e, g in CONFIGURATION_ITEMS},
        "sd_it_policy": {p: {"id": p, "title": t, "text": w} for p, t, w in IT_POLICY},
    }


def free_id(store, prefix: str, number: int) -> str:
    """The id an arrival takes: the prefix with the number given, or the first number after it that no record has."""
    while any(f"{prefix}-{number}" in held for held in store.data.values() if isinstance(held, dict)):
        number += 1
    return f"{prefix}-{number}"


def build(today: date) -> dict:
    return build_servicedesk(today)


def counts(d: dict) -> dict:
    return {"IT services": len(d.get("sd_services", {})), "configuration items": len(d.get("sd_configuration_items", {}))}


EVENTS: dict = {}

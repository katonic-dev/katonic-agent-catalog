"""Seed of who may decide: the members of staff STF-901 to STF-917 with the role each holds, and the decision rules DA-1 to
DA-14. Both are part of the register: every system reads them and none changes them.

A change names a member of staff by id, and systems/decisions.py looks the person up here. The rules of each check (CR, BR, SG,
DD, CU, FZ, AU, PD, FL, CC) say what the records must show; the decision rules say who may then decide, and how far.
"""

from __future__ import annotations

from .seed_common import usd

COMMERCIAL_MANAGER = "commercial manager"
COMPLIANCE_OFFICER = "free zone compliance officer"
HARBOUR_DUTY_OFFICER = "harbour duty officer"
HARBOUR_MASTER = "harbour master"
RELEASE_DESK_OFFICER = "release desk officer"
TERMINAL_DUTY_MANAGER = "terminal duty manager"
TERMINAL_CASHIER = "terminal cashier"
DANGEROUS_GOODS_OFFICER = "dangerous goods officer"
COMMERCIAL_OFFICER = "commercial officer"
BROKER_SUPERVISOR = "customs broker supervisor"
PAYABLES_OFFICER = "freight payables officer"
FINANCE_MANAGER = "freight finance manager"
PAYMENTS_CLERK = "payments clerk"
SERVICE_TEAM_LEADER = "customer service team leader"
SERVICE_MANAGER = "customer service manager"
QUALITY_MANAGER = "quality manager"
FLEET_MANAGER = "fleet manager"

# The most each role may approve or credit on one record, in USD. None: any amount.
APPROVAL_LIMITS = {PAYABLES_OFFICER: 1000.0, FINANCE_MANAGER: None}
CREDIT_LIMITS = {COMMERCIAL_OFFICER: 500.0, COMMERCIAL_MANAGER: None}

STAFF = [
    # id, name, role, system, what the role decides
    ("STF-901", "Talia Vossberg", COMMERCIAL_MANAGER, "terminal", "demurrage and detention disputes: the reply, and a credit of any amount"),
    ("STF-902", "Rhea Tamsel", COMPLIANCE_OFFICER, "customs", "whether a recorded loss in the free zone is approved"),
    ("STF-903", "Corin Ashlock", HARBOUR_DUTY_OFFICER, "terminal", "vessel calls, where the berth and call rules give an answer"),
    ("STF-904", "Maeve Ostwin", HARBOUR_MASTER, "terminal", "vessel calls, also where the berth and call rules are silent"),
    ("STF-905", "Idris Fallowell", RELEASE_DESK_OFFICER, "terminal",
     "container releases, where the release rules give an answer, and the record that a hold is lifted"),
    ("STF-906", "Sunniva Crale", TERMINAL_DUTY_MANAGER, "terminal", "container releases, also where the release rules are silent"),
    ("STF-907", "Piers Womack", TERMINAL_CASHIER, "terminal", "the record of a payment on a container's charge"),
    ("STF-908", "Leontine Harrop", DANGEROUS_GOODS_OFFICER, "terminal", "dangerous goods declarations"),
    ("STF-909", "Hollis Wickery", COMMERCIAL_OFFICER, "terminal",
     f"the credit on a demurrage or detention invoice, up to {usd(CREDIT_LIMITS[COMMERCIAL_OFFICER])}"),
    ("STF-910", "Nadira Stowell", BROKER_SUPERVISOR, "customs", "whether an import declaration is filed, and at which rate"),
    ("STF-911", "Edmer Trask", PAYABLES_OFFICER, "freight",
     f"carrier invoices, up to {usd(APPROVAL_LIMITS[PAYABLES_OFFICER])}"),
    ("STF-912", "Yselle Norcott", FINANCE_MANAGER, "freight", "carrier invoices of any amount"),
    ("STF-913", "Barnaby Fisk", PAYMENTS_CLERK, "freight", "the record that an approved carrier invoice is paid"),
    ("STF-914", "Oona Pellister", SERVICE_TEAM_LEADER, "freight", "delivery disputes, where the records answer every disputed fact"),
    ("STF-915", "Caspian Rudd", SERVICE_MANAGER, "freight", "delivery disputes, also where the records or the rules give no answer"),
    ("STF-916", "Greta Holmstrand", QUALITY_MANAGER, "freight", "whether a reefer shipment's goods are released, held or rejected"),
    ("STF-917", "Joss Merriden", FLEET_MANAGER, "freight", "whether a driver and a vehicle are dispatched or stood down"),
]

ALL = ("terminal", "customs", "freight")
DECISION_RULES = [
    ("DA-1", ALL, "A decision or a payment is recorded in the name of one member of staff, given by staff id, who holds the role "
                  "it belongs to."),
    ("DA-2", ALL, "A decision is made once. Only a hold may be followed by another decision, the one it waits for."),
    ("DA-3", ALL, "A decision on a check rests on a saved draft of that check whose proposal is the one the rules give when the "
                  "decision is made. Where the records have moved since the draft, a new draft is saved first."),
    ("DA-4", ("terminal",), "A container is released when nothing blocks release. Where the release rules are silent, the terminal "
                            "duty manager decides and gives grounds. A charge with no amount recorded is never passed over."),
    ("DA-5", ("terminal",), "A hold is lifted on the reference of whoever placed it: customs, the line, port health, or the "
                            "terminal's own check record. The lift is not before the hold was placed and not after the "
                            "operator date."),
    ("DA-6", ("terminal",), "A payment on a container's charge is at most what is outstanding on that charge. One payment "
                            "reference is recorded once. The payment is not before the first day the request's records "
                            "give and not after the operator date."),
    ("DA-7", ("freight",), "A carrier is paid the lines the audit supports. A line as expected, within the tolerance or "
                           "undercharged is paid at the amount invoiced; a line overcharged is paid at the amount expected; every "
                           "other line is withheld. A charge of a shipment that is approved on another invoice is not "
                           "paid again: it is withheld. A duplicate is withheld until the invoice it repeats is decided; "
                           "where that decision does not approve the charge, the line is paid by its own standing."),
    ("DA-8", ("freight",), f"The freight payables officer approves a carrier invoice up to {usd(APPROVAL_LIMITS[PAYABLES_OFFICER])}, "
                           "exactly that included; the freight finance manager approves any amount. Only an approved invoice "
                           "is paid, at the amount approved. Whoever approved an invoice does not pay it."),
    ("DA-9", ("customs",), "An import declaration is filed with no error, no disagreement between the records and its duty worked "
                           "out. With a warning, the customs broker supervisor gives grounds and, where the duty is worked out at "
                          "two rates, names the rate."),
    ("DA-10", ("terminal",), "Dangerous goods are accepted only when every rule is met or does not apply. A class the table does "
                             "not hold is not accepted: it is held for a ruling. A declaration with every rule met is "
                             "neither returned nor held."),
    ("DA-11", ("terminal",), "A vessel is cleared before it arrives, with every rule met or not applying. Where the rules are "
                             "silent, the harbour master decides and gives grounds. A call with every rule met is not "
                             "returned."),
    ("DA-12", ("freight",), "A delivery dispute is settled as the records answer it. Where a disputed fact is unknown, the records "
                            "disagree or the rules are silent, the customer service manager settles it and gives grounds."),
    ("DA-13", ("freight",), "Goods with an excursion beyond the allowance, or with a gap in the temperature log, are not released. "
                            "Where the product sheet holds no limit, the quality manager gives grounds."),
    ("DA-14", ("terminal",), "A demurrage or detention invoice is corrected to the system's figure when the records give one "
                             "figure, below the invoice. The commercial officer credits up to "
                             f"{usd(CREDIT_LIMITS[COMMERCIAL_OFFICER])}, exactly that included, on the "
                             "commercial manager's behalf; the commercial manager credits any amount."),
]


def staff_records() -> list[dict]:
    return [{"id": sid, "name": name, "role": role, "system": system, "decides": decides}
            for sid, name, role, system, decides in STAFF]


def decision_rule_records() -> list[dict]:
    return [{"id": rid, "text": text, "systems": list(systems)} for rid, systems, text in DECISION_RULES]

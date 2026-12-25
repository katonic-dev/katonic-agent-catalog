"""The decision rules AR-1 to AR-16 and who holds each authority.

A decision is a change made in the name of a person. The rules say who may make it and what must be in order first. Each
rule and each authority names the systems it belongs to, and is stored once.

The area authority is a competence with an expiry date, held with the people of the installation (op_people), so it is not in
this list. The shore staff, PER-3101 to PER-3106, hold an authority and are not people of the installation.
"""

from __future__ import annotations

ALL = ("operations", "integrity", "hydrocarbons", "hse", "retail")

AUTHORITY_RULES = [
    ("AR-1", "Named person", ALL, "A decision names the person who makes it by id. The person holds the authority the decision "
                                  "belongs to."),
    ("AR-2", "Decided once", ALL, "A decision is recorded once. A second one on the same record is refused, not written over."),
    ("AR-3", "Saved draft", ALL, "A decision that rests on a check names the version of the saved draft. The check is read "
                                 "again. Where the rules then give another proposal, a draft that agrees with them is saved first."),
    ("AR-4", "Authorising a permit", ("operations",),
     "A permit is authorised by an area authority whose competence is in date on the day it starts, and who is not its "
     "performing authority. Where the rules are silent, the area authority writes the grounds."),
    ("AR-5", "Verifying an isolation", ("operations",),
     "An isolation point is verified by an area authority who is not the permit's performing authority."),
    ("AR-6", "Closing a permit", ("operations",),
     "An area authority closes a permit. It is closed as completed only once it has started, when its performing authority "
     "hands it back. A permit that has not started is withdrawn, with a reason."),
    ("AR-7", "Renewing an override", ("operations",),
     "An area authority removes or renews an override. It is renewed only while in date, for a covered system, with a risk "
     "assessment and a measure, to a day after the expiry date it has and no more than 7 days from the company date. Exactly "
     "7 days is within the rule. An override past its expiry is removed. A removal says how the system was put back in "
     "service."),
    ("AR-8", "Steps of a change", ("operations",),
     "The reviews of a change are recorded before the approvals still missing, each by the holder of the authority it is named "
     "for. A HAZOP is recorded by the process safety engineer and a pre-start-up review by the area supervisor, each with its "
     "reference."),
    ("AR-9", "Deciding a change", ("operations",),
     "A change is approved by the last approver its risk class names in MC-3, who is not its owner. The same approver "
     "may reject it. A change with no risk class is only rejected, by any approver MC-3 names. A rejection gives its reason."),
    ("AR-10", "Granting a deferral", ("integrity",),
     "A deferral is granted only on a complete request and for no more than MDR-4 allows. A repeat deferral needs written "
     "grounds. The day granted is no later than the request asks, after the task's present due day and not before the company "
     "date. A refusal gives its reason."),
    ("AR-11", "Accepting a well test", ("hydrocarbons",),
     "A well test is accepted only when the rules can judge it and every reading is there. A change of rate to query needs its "
     "answer in writing. A rejection gives its reason."),
    ("AR-12", "Accepting a nomination", ("hydrocarbons",),
     "An accepted nomination takes its slot, its vessel for the laycan and its barrels. Another nomination counts them as gone. "
     "A rejection gives its reason."),
    ("AR-13", "Approving a billing", ("hydrocarbons",),
     "A billing is approved only with nothing to query. The joint venture accountant approves up to USD 150,000, exactly that "
     "included; the finance manager approves more. An approved line uses up its budget for every other billing."),
    ("AR-14", "Filing a return", ("hydrocarbons",),
     "A return is filed once, with nothing to settle. Filed after its due day, it says why."),
    ("AR-15", "Notifying the regulator", ("hse",),
     "A notice to the regulator is sent once, from a saved draft, for an incident of high potential. Sent after its last day, it "
     "says why."),
    ("AR-16", "Ordering fuel", ("retail",),
     "An order is placed only for a tank the rules propose one for, in the litres proposed. A booking is changed only when it "
     "would overfill its tank."),
]

# id, authority, person, the systems it decides in
AUTHORITIES = [
    ("AUT-9001", "area supervisor", "PER-3002", ("operations",)),
    ("AUT-9002", "discipline engineer", "PER-3011", ("operations",)),
    ("AUT-9003", "process safety engineer", "PER-3008", ("operations",)),
    ("AUT-9004", "asset manager", "PER-3009", ("operations",)),
    ("AUT-9005", "technical authority", "PER-3010", ("operations", "integrity")),
    ("AUT-9006", "investigation lead", "PER-3008", ("hse",)),
    ("AUT-9007", "joint venture accountant", "PER-3101", ("hydrocarbons",)),
    ("AUT-9008", "finance manager", "PER-3102", ("hydrocarbons",)),
    ("AUT-9009", "lifting coordinator", "PER-3103", ("hydrocarbons",)),
    ("AUT-9010", "hydrocarbon accountant", "PER-3104", ("hydrocarbons",)),
    ("AUT-9011", "production engineer", "PER-3105", ("hydrocarbons",)),
    ("AUT-9012", "supply planner", "PER-3106", ("retail",)),
]
SHORE_STAFF = {"PER-3101": "Nessa Quillon", "PER-3102": "Edric Vale", "PER-3103": "Lowri Tamsett", "PER-3104": "Bram Oakhurst",
               "PER-3105": "Junia Pell", "PER-3106": "Cato Merrin"}
LIMITS = {"AUT-9007": (150000, "AR-13")}  # the most the holder may decide, and the rule that says so


def build(people: dict) -> dict:
    def authority(aid, name, pid, systems):
        limit, rule = LIMITS.get(aid, (None, None))
        return {"id": aid, "authority": name, "person_id": pid,
                "name": people[pid]["name"] if pid in people else SHORE_STAFF[pid],
                "limit_usd": limit, "limit_rule": rule, "systems": list(systems)}

    return {
        "op_authority_rules": {rid: {"id": rid, "title": t, "text": x, "systems": list(s)} for rid, t, s, x in AUTHORITY_RULES},
        "op_authorities": {a[0]: authority(*a) for a in AUTHORITIES},
    }

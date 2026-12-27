"""Seed of the engineering system, the rules of its changes: DER-1 to DER-5 for the extension and the closure of a
deferred defect, and AOR-1 to AOR-3 for the filing of a mandatory occurrence with the authority.

A rule that sets a figure or names a role holds it as data beside its text, and the change reads it from there.
"""

from __future__ import annotations

from .seed_common import rules_by_id
from .seed_eng_safety import FILE_WITHIN_DAYS


def control_rules(categories: dict) -> dict:
    """The rules by id. The most days of an extension are half the interval of each category, rounded down."""
    most = {c["category"]: c["interval_days"] // 2 for c in categories.values()}
    said = "; ".join(f"category {c}, {n} {'day' if n == 1 else 'days'}" for c, n in most.items())
    return rules_by_id([
        ("DER-1", "One extension", "A deferral is extended once."),
        ("DER-2", "By its last day", "A deferral is extended up to and including its last day. An overdue deferral is not "
                                     "extended."),
        ("DER-3", "Length of an extension", "An extension is at most half the interval of the deferral category, rounded "
                                            f"down: {said}. Exactly that many days is within the rule. A deferral with no "
                                            "category recorded is not extended.", {"most_days": most}),
        ("DER-4", "Closed on a signature", "A deferred defect is closed once, with the rectification and the certifying "
                                           "signature of the engineer who did the work."),
        ("DER-5", "Parts from stores", "A deferred defect is closed on its job card. Stores hold every part the card needs, "
                                       "exactly the quantity being enough, and the parts are taken from stores when it "
                                       "closes."),
        ("AOR-1", "Mandatory occurrences only", "A safety report is filed with the authority only when SRT-3 applies to it. "
                                                "Where SRT-3 cannot be told, the report is completed first."),
        ("AOR-2", "Filed once, by the safety manager", "A safety report is filed with the authority once, by the safety "
                                                       "manager.", {"roles": ["safety manager"]}),
        ("AOR-3", "A late filing", f"A mandatory occurrence is filed by day {FILE_WITHIN_DAYS} after it happened, that day "
                                   "included. A later filing is recorded as late and is not refused.",
         {"file_within_days": FILE_WITHIN_DAYS}),
    ])


def build_control(categories: dict) -> dict:
    return {"en_control_rules": control_rules(categories)}

"""Seed of the crew system, the rules of the roster: what a change to a planned duty must leave behind it, and what a
draft roster must meet to be published. The limits themselves are DL-1 to DL-3 of the flight time limitations scheme.
"""

from __future__ import annotations

from .seed_common import rules_by_id

ROSTER_RULES = [
    ("CRR-1", "What a change to a planned duty leaves",
     "A change to a planned duty leaves the duty within DL-1 and the rest on either side of it within DL-2, exactly on a "
     "limit included, and the duty at least as long as the flight time planned in it. The rest is measured to the crew "
     "member's planned duty before it and after it on the rosters crew planning has prepared. A duty or a rest that "
     "cannot be told is not within a limit."),
    ("CRR-2", "A published roster is not changed", "No planned duty of a published roster is changed."),
    ("CRR-3", "When a roster is published",
     "A roster is published once, on a saved roster rule check, when no crew member is over a limit of DL-1 to DL-3 and "
     "none cannot be told. A crew member at a limit is within it."),
    ("CRR-4", "Qualifications are a warning",
     "A planned duty after the last day of a qualification, or a qualification with no date recorded, is a warning to "
     "the crew planning manager. It does not stop the publication."),
]


def build_publish() -> dict:
    return {"cr_roster_rules": rules_by_id(ROSTER_RULES)}

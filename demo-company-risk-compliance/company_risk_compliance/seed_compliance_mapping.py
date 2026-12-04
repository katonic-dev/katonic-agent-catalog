"""Seed of the mapping part of the compliance system: the mapping rules RX-OM-1 to RX-OM-4, the topics of the controls
of the control library, the links between obligations and controls RXOL-1 to RXOL-5, and the mapping reviews
RXMR-9401 to RXMR-9405, one for each business line and one for the whole group.

The obligations register holds what the company must do, each with its business line, topic and status; the control
library holds the controls. A link says a control meets an obligation. The compliance officer reviews the links of
each business line: obligations with no control, links to retired obligations, and controls that share an obligation's
topic, proposed for a link. Obligation Control Mapping reads one review with every obligation measured. The control
owner accepts each link.
"""

from __future__ import annotations

from datetime import date

RULES = [
    ("RX-OM-1", "Linked", "Each live obligation is linked to at least one control."),
    ("RX-OM-2", "Unlinked control", "A control linked to no live obligation is listed."),
    ("RX-OM-3", "Retired", "A link to a retired obligation is listed, for the control owner to remove."),
    ("RX-OM-4", "Proposed link", "A control that shares the topic of a live obligation with no control is proposed for a "
     "link. The control owner accepts or declines it."),
]

# topic record, control, topic
TOPICS = [
    ("RXCT-1", "RXC-13", "machinery safety"), ("RXCT-2", "RXC-14", "machinery safety"), ("RXCT-3", "RXC-10", "pricing"),
    ("RXCT-4", "RXC-2", "payments fraud"), ("RXCT-5", "RXC-17", "bribery"), ("RXCT-6", "RXC-8", "workplace transport"),
]

# link, obligation, control
LINKS = [
    ("RXOL-1", "RXO-4", "RXC-13"), ("RXOL-2", "RXO-9", "RXC-13"), ("RXOL-3", "RXO-8", "RXC-8"),
    ("RXOL-4", "RXO-6", "RXC-2"), ("RXOL-5", "RXO-7", "RXC-17"),
]

# review, business line (None: the obligations of the whole group)
REVIEWS = [
    ("RXMR-9401", "RXB-1"),
    ("RXMR-9402", "RXB-2"),
    ("RXMR-9403", "RXB-4"),
    ("RXMR-9404", None),
    ("RXMR-9405", "RXB-3"),
]
STATUS = "awaiting the compliance officer"
ARRIVALS = [0, 1]


def review_record(today: date, rid, line) -> dict:
    return {"id": rid, "business_line_id": line, "opened_on": today.isoformat(), "status": STATUS}


def build(today: date) -> dict:
    return {
        "cp_mapping_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cp_control_topics": {t: {"id": t, "control_id": c, "topic": tp} for t, c, tp in TOPICS},
        "cp_obligation_links": {lk: {"id": lk, "obligation_id": o, "control_id": c} for lk, o, c in LINKS},
        "cp_mapping_reviews": {r[0]: review_record(today, *r) for r in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"obligation links": len(d.get("cp_obligation_links", {})),
            "mapping reviews": len(d.get("cp_mapping_reviews", {}))}


def _arrive(store, n: int):
    """A new review: a business line on file, reviewed again."""
    row = REVIEWS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXMR-{9901 + n}"
    store.data["cp_mapping_reviews"][rid] = review_record(store.settings.company_today, rid, row[1])
    return rid, f"The mapping review {rid} was opened. It awaits the compliance officer."


EVENTS = {"mapping-review": _arrive}

"""Seed of the operations system, the rules of the changes its named staff make: CGR-1 to CGR-4 for moving a cargo booking
to another flight, and SCR-1 and SCR-2 for deciding a schedule change request.
"""

from __future__ import annotations

from .seed_common import rules_by_id

CARGO_MOVE_RULES = [
    ("CGR-1", "Same route, a later flight",
     "A booking is moved to a flight that is scheduled, has the same origin and destination and leaves later than the "
     "flight the booking is on. A booking whose flight has left stays where it is."),
    ("CGR-2", "The load within the capacity",
     "The load on the flight with the booking on it is at most the aircraft's cargo capacity; exactly the capacity is within "
     "it. With no weight recorded on the booking, or on a booking the flight carries, the load cannot be told and the "
     "booking is not moved."),
    ("CGR-3", "Cargo aircraft only", "Goods for cargo aircraft only are moved to no flight that carries passengers."),
    ("CGR-4", "A review for each move",
     "A move stands on an exception review saved while the booking was on the flight it leaves. After a move a further one "
     "needs a further review."),
]

SCHEDULE_DECISION_RULES = [
    ("SCR-1", "Every constraint kept",
     "A schedule change is approved when each of its six constraints is kept or does not apply. One that is broken, or that "
     "cannot be told, stops the approval. A change may be rejected for any reason given."),
    ("SCR-2", "Decided once", "A schedule change request is decided once, on a saved review."),
]


def build_decision_rules() -> dict:
    return {"op_cargo_move_rules": rules_by_id(CARGO_MOVE_RULES),
            "op_schedule_decision_rules": rules_by_id(SCHEDULE_DECISION_RULES)}

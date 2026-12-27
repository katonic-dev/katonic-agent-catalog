"""The decision rules DR-1 to DR-16: what a change made by a named member of staff is held to. DR-1 to DR-3 are shared
and are kept here; each system keeps its own in seed_<system>_decisions.py. The record set decision_rules holds them all,
each with the systems it belongs to."""

from __future__ import annotations

from . import seed_cmms_decisions, seed_ehs_decisions, seed_erp_decisions, seed_mes_decisions, seed_qms_decisions

ALL = ("erp", "qms", "cmms", "mes", "ehs")
DRAFTS = ("erp", "qms", "cmms", "mes")  # the systems where a decision rests on a saved draft
SHARED_RULES = [
    # id, title, text
    ("DR-1", "Who decides",
     "A decision names the person who makes it by employee id. The person holds the role the decision belongs "
     "to and, where a plant is named, works at that plant."),
    ("DR-2", "Once",
     "A decision is recorded once. A second one on the same record is refused, not written over."),
    ("DR-3", "The saved draft",
     "A decision that rests on a saved draft names its version. The facts are read again on the day. Where the "
     "rules give another proposal than the draft holds, a new draft is saved first."),
]
SHARED_BY = {"DR-1": ALL, "DR-2": ALL, "DR-3": DRAFTS}
OWN_RULES = {"erp": seed_erp_decisions, "qms": seed_qms_decisions, "cmms": seed_cmms_decisions,
             "mes": seed_mes_decisions, "ehs": seed_ehs_decisions}


def build_decision_rules() -> dict:
    found = [(rule, SHARED_BY[rule[0]]) for rule in SHARED_RULES]
    found += [(rule, (system,)) for system, module in OWN_RULES.items() for rule in module.DECISION_RULES]
    found.sort(key=lambda x: int(x[0][0].split("-")[1]))
    return {rid: {"id": rid, "title": title, "text": text, "systems": list(systems)}
            for (rid, title, text), systems in found}

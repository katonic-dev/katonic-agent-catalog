"""Seed of the people system, joined from its parts: requisitions, budgets, candidates and offers (seed_people_hiring);
onboarding cases (seed_people_onboarding); grievances, probation reviews, training, leavers and the leave records they read
(seed_people_relations); the employee handbook (seed_people_handbook); the leave requests, teams, block lists, rosters, time
sheets and the records behind a pay change (seed_people_time, HR group 2); the rules and the grade table (seed_people_rules).

Two parts may add to the same record set (each adds its own ids, for example the facts beside the register or the leave
records); the join puts them together, and refuses an id two parts both hold. Group 2 of the HR pack adds its parts to
PARTS the same way.
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_people_handbook as handbook
from . import seed_people_hiring as hiring
from . import seed_people_onboarding as onboarding
from . import seed_people_relations as relations
from . import seed_people_time as time_part
from . import seed_people_permits as permits_part
from . import seed_people_benchmark as people_benchmark_part
from . import seed_people_references as people_references_part
from . import seed_people_promotion as people_promotion_part
from . import seed_people_absence as people_absence_part
from . import seed_people_training as training_part
from .seed_people_rules import grade_table, rules_built, TEMPLATES

PARTS = [hiring.build_hiring, onboarding.build_onboarding, relations.build_relations, handbook.build_handbook,
         time_part.build_time, training_part.build_training,
         permits_part.build_permits, people_benchmark_part.build_benchmark, people_references_part.build_references, people_promotion_part.build_promotion, people_absence_part.build_absence]


def build_people(today: date) -> dict:
    data: dict = {"pp_rules": {rid: {"id": rid, "text": text} for rid, text in rules_built(today)},
                  "pp_grade_table": grade_table(),
                  "pp_contract_templates": {k: {"contract_type": k, "template": v} for k, v in TEMPLATES.items()}}
    for build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            clash = set(held) & set(records)
            if clash:
                raise ValueError(f"Two parts of the people system hold the same id in {name}: {sorted(clash)}")
            held.update(records)
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    return {"requisitions open": sum(1 for x in d.get("pp_requisitions", {}).values() if x.get("state") in ("raised", "approved")),
            "offers ready to send": sum(1 for x in d.get("pp_offers", {}).values() if x.get("state") == "ready to send"),
            "grievances open": sum(1 for x in d.get("pp_grievances", {}).values() if x.get("status") in ("open", "investigated")),
            "leavers": len(d.get("pp_leavers", {}))}


EVENTS = {**hiring.EVENTS, **relations.EVENTS, **time_part.EVENTS}

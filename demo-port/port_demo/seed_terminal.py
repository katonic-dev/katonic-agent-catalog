"""Seed of the terminal system: vessel calls and the shipping lines' accounts (seed_terminal_calls), the dangerous goods
class table, declarations and containers (seed_terminal_dg), the berth and yard plans (seed_terminal_plan), and the
contracts, closures and demurrage and detention disputes (seed_terminal_dnd). This file joins the parts."""

from __future__ import annotations

import json
from datetime import date

from . import seed_terminal_calls as calls
from . import seed_terminal_dg as dg
from . import seed_terminal_dnd as dnd
from . import seed_terminal_plan as plan
from . import seed_terminal_release as release
from . import seed_terminal_equipment as equipment


def build_terminal(today: date) -> dict:
    data = {**calls.build_calls(today), **dg.build_dg(today)}
    part = dnd.build_dnd(today)
    for c in part.pop("dnd_containers"):
        data["tm_containers"][c["id"]] = c
    data["tm_vessel_calls"].update(part.pop("dnd_calls"))
    data.update(part)
    data.update(plan.build_plans(today, data))
    data.update(release.build_release(today))
    data.update(equipment.build_equipment(today))
    return json.loads(json.dumps(data))  # no record shares an object with another, or with the tables above


def counts(d: dict) -> dict:
    return {"vessel calls": len(d.get("tm_vessel_calls", {})),
            "dangerous goods declarations": len(d.get("tm_dg_declarations", {})),
            "open demurrage and detention disputes": sum(1 for c in d.get("tm_dispute_cases", {}).values()
                                                         if c.get("status") == "open")}


EVENTS = {"pre-arrival-notice": calls.pre_arrival_notice, "dg-declaration": dg.dg_declaration, "dd-dispute": dnd.dd_dispute,
          **release.EVENTS}

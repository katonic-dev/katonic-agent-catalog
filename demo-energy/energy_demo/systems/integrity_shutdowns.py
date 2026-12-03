"""Integrity, part 3: the scope review of a planned shutdown's work list against the scope rules SS-1 to SS-4 (Shutdown
Scope Review).

For each item of the work list the system works out whether it was added after the freeze date and has an approved scope
change, whether it names a justification, whether that justification stands (an inspection finding is a failed record of
the item's asset; a change is an approved change of the operations system), and whether its category is one the rules
cover. One row is given for each item: the first rule it does not keep to, or the three it keeps to. It removes nothing
from the scope and approves nothing.
"""

from __future__ import annotations

from ..seed_common import long_date
from ..seed_integrity import CATEGORIES
from .operations_permits import who
from .shared import Check, join, measure, register_check

SILENT = "for the shutdown manager, the scope rules are silent"
CHALLENGE = "for the shutdown manager, items to challenge"
IN_LINE = "for the shutdown manager, scope in line with the rules"
MARKS = ("met", "late addition", "no justification", "query", "rules silent")
ALL = "SS-1, SS-2, SS-3"


def stands(d: dict, s: dict, i: dict) -> tuple[bool, str]:
    j = i["justification"]
    if j["kind"] == "inspection finding":
        rec = next((r for r in d["in_assets"].get(i["asset_id"], {}).get("records", []) if r["record"] == j["reference"]), None)
        if rec and rec["result"] == "fail":
            return True, f"inspection finding {j['reference']}, a failed record of {i['asset_id']} on {long_date(rec['on'])}"
        why = f"a {rec['result']} record" if rec else f"no record of {i['asset_id']}"
        return False, f"inspection finding {j['reference']}, which is {why}, not a failed result"
    if j["kind"] == "approved change":
        moc = d.get("op_changes", {}).get(j["reference"])
        if moc and moc["status"] in ("approved", "in use"):
            return True, f"change {j['reference']}, {moc['status']} on the operations system"
        state = moc["status"] if moc else "not held by the operations system"
        return False, f"change {j['reference']}, which is {state}, not approved"
    if j["kind"] == "statutory requirement":
        return True, f"statutory requirement: {j['reference']}"
    return True, f"work order {j['reference']}: \"{j['reason']}\""


def build(d: dict, s: dict, today: str) -> dict:
    ms, approved = [], {c["item"]: c for c in s.get("scope_changes", [])}
    for i in s["items"]:
        item = f"{i['item']} {i['title']}"
        added = f"Added {long_date(i['added_on'])}"
        if i["category"] not in CATEGORIES:
            ms.append(measure(item, "SS-4", "rules silent", f"The category \"{i['category']}\" is not one the scope rules cover "
                              f"({join(CATEGORIES)}): whether the item belongs in the scope cannot be told from the rules.",
                              i["item"]))
            continue
        late = i["added_on"] > s["freeze_on"]
        if late and i["item"] not in approved:
            ms.append(measure(item, "SS-1", "late addition", f"{added}, after the scope froze on {long_date(s['freeze_on'])}, "
                              "and no approved scope change is recorded for it.", i["item"]))
            continue
        if not i.get("justification"):
            ms.append(measure(item, "SS-2", "no justification", f"{added}; the item names no justification.", i["item"]))
            continue
        ok, why = stands(d, s, i)
        if not ok:
            ms.append(measure(item, "SS-3", "query", f"{added}; justified by {why}.", i["justification"]["reference"]))
            continue
        if late:
            c = approved[i["item"]]
            when = (f"{added}, after the scope froze on {long_date(s['freeze_on'])}, with scope change {c['scope_change']} "
                    f"approved by {who(d, c['approved_by'])} on {long_date(c['approved_on'])}")
        elif i["added_on"] == s["freeze_on"]:
            when = f"{added}, the day the scope froze, so not a late addition"
        else:
            when = f"{added}, before the scope froze on {long_date(s['freeze_on'])}"
        ms.append(measure(item, ALL, "met", f"{when}; justified by {why}, which stands.", i["justification"]["reference"]))
    headline = (f"{s['id']}: {s['name']}, {s['installation']}, starting {long_date(s['starts_on'])} for {s['days']} days; "
                f"scope frozen on {long_date(s['freeze_on'])}; {len(s['items'])} items on the work list.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="scope review", op="scope_review", records="in_shutdowns", path="/shutdowns/{shutdown_id}/scope-review",
    id_param="shutdown_id", id_example="TAR-7101", kind="planned shutdown", system_words="integrity system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (CHALLENGE, ("late addition", "no justification", "query"))), default=IN_LINE,
    unchanged="The work list is unchanged: no item was added, removed or approved.", build=build,
    case_description=("for each item of the work list the date it was added against the freeze date, any approved scope "
                      "change, its justification and whether it stands (read from the asset's records and the operations "
                      "system's changes), and its category"),
    who="the shutdown manager", rules_words="the shutdown scope rules SS-1 to SS-4")


def register(app, ctx) -> None:
    register_check(app, ctx.store, CHECK, lambda: ctx.store.settings.energy_today.isoformat())

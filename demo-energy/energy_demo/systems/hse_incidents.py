"""HSE, part 2: the investigation summary of an incident from its report and statements, against the investigation rules
IS-1 to IS-5 (Incident Investigation Summary).

For an incident the system sets the report's entries in order of time, finds who involved has given no statement, measures
how far apart the statements put the key event, reads each action's owner and due date against the day of the check, and
works out the regulator's notification date for an incident of high potential. Each statement is quoted whole, in its own
words, and judged by no rule. It closes no investigation and notifies no one.

Two plain reads serve a reader of the words: the incident as written, with no key time on a statement and nothing worked
out, and the records around it (the people it names, the permit it names, the changes on its asset and the override and
inhibit registers of the installation, each as held). The save also keeps a reader's findings, each with the record it
rests on, the words quoted, a mark and a sentence. Whether two statements tell the same story, or an action covers what a
statement describes, is written by a reader, not measured here.
"""

from __future__ import annotations

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import add_working_days, days_between, long_date, long_time, minutes_between
from ..seed_hse import AGREE_MINUTES, INCIDENT_TYPES, NOTIFY_DAYS
from .operations_permits import who
from .shared import Check, join, measure, plural, register_check

SILENT = "for the investigation lead, the classification is silent"
DISAGREE = "for the investigation lead, statements disagree"
OPEN = "for the investigation lead, open points to close"
READY = "for the investigation lead, ready to review"
LOOK = "for the investigation lead, findings of the reading to look at"
FINDING_MARKS = ("accounts differ", "no action covers it", "missing from the record", "instruction in a text",
                 "nothing to raise")
MARKS = ("recorded", "complete", "missing", "met", "disagree", "overdue", "does not apply", "rules silent")


def build(d: dict, i: dict, today: str) -> dict:
    iid, ms = i["id"], []
    entries = sorted(i["report_entries"], key=lambda e: e["at"])
    ms.append(measure("Timeline", "IS-1", "recorded", "In order: " + "; ".join(f"{long_time(e['at'])}, {e['entry'].rstrip('.')}"
                                                                              for e in entries) + ".", iid))
    given = {s["by"] for s in i["statements"]}
    lacking = [p for p in i["people_involved"] if p not in given]
    quoted = "; ".join(f"{s['statement']} by {who(d, s['by'])}, taken {long_date(s['taken_on'])}: \"{s['says']}\""
                       for s in i["statements"])
    if lacking:
        ms.append(measure("Statements", "IS-2", "missing", f"{plural(len(i['people_involved']), 'person')} involved; no "
                          f"statement from {join(who(d, p) for p in lacking)}. Held: {quoted}.", iid, lacking=lacking))
    else:
        each = "the one person" if len(given) == 1 else f"each of the {plural(len(given), 'person')}"
        ms.append(measure("Statements", "IS-2", "complete", f"A statement from {each} involved: {quoted}.", iid))
    times = [(s["statement"], s["key_time"]) for s in i["statements"]]
    if len(times) < 2:
        ms.append(measure("Time of the key event", "IS-3", "does not apply", "Only one statement gives the time of the key "
                          "event, so there is nothing to compare.", iid))
    else:
        gap = abs(minutes_between(min(t for _, t in times), max(t for _, t in times)))
        put = "; ".join(f"{s} puts it at {long_time(t)}" for s, t in times)
        if gap <= AGREE_MINUTES:
            exact = f"; exactly {AGREE_MINUTES} minutes agrees" if gap == AGREE_MINUTES else ""
            ms.append(measure("Time of the key event", "IS-3", "met", f"{put}: {gap} minutes apart, within {AGREE_MINUTES}"
                              f"{exact}.", iid))
        else:
            ms.append(measure("Time of the key event", "IS-3", "disagree", f"{put}: {gap} minutes apart, more than "
                              f"{AGREE_MINUTES}. Both stand; neither is chosen.", iid))
    for a in i["actions"]:
        item = f"Action {a['action']}: {a['what'][:1].lower() + a['what'][1:]}"
        if not a.get("owner") or not a.get("due_on"):
            ms.append(measure(item, "IS-4", "missing", "The action has no owner or no due date.", a["action"]))
        elif a.get("done_on"):
            ms.append(measure(item, "IS-4", "met", f"Owner {who(d, a['owner'])}; due {long_date(a['due_on'])}; done "
                              f"{long_date(a['done_on'])}.", a["action"]))
        elif a["due_on"] < today:
            ms.append(measure(item, "IS-4", "overdue", f"Owner {who(d, a['owner'])}; due {long_date(a['due_on'])}, "
                              f"{plural(days_between(a['due_on'], today), 'day')} before the day of the check; not done.",
                              a["action"]))
        else:
            on = "; due on the day of the check, so not overdue" if a["due_on"] == today else ""
            ms.append(measure(item, "IS-4", "met", f"Owner {who(d, a['owner'])}; due {long_date(a['due_on'])}, open{on}.",
                              a["action"]))
    if i["incident_type"] not in INCIDENT_TYPES:
        ms.append(measure("Notification to the regulator", "IS-5", "rules silent", f"The type \"{i['incident_type']}\" is not "
                          f"one the classification covers ({join(INCIDENT_TYPES)}): whether the regulator is to be notified, "
                          "and by when, cannot be told.", iid))
    elif i["potential_severity"] != "high":
        ms.append(measure("Notification to the regulator", "IS-5", "does not apply", f"The potential severity is "
                          f"{i['potential_severity']}; only an incident of high potential is notified.", iid))
    else:
        last = days_after(i["occurred_at"], NOTIFY_DAYS)
        if i.get("regulator_notified_on") and i["regulator_notified_on"] <= last:
            ms.append(measure("Notification to the regulator", "IS-5", "met", f"High potential: the regulator is notified no "
                              f"later than {long_date(last)}; notified {long_date(i['regulator_notified_on'])}.", iid))
        elif last < today:
            ms.append(measure("Notification to the regulator", "IS-5", "overdue", f"High potential: the regulator was to be "
                              f"notified no later than {long_date(last)}, and no notification is recorded.", iid))
        else:
            ms.append(measure("Notification to the regulator", "IS-5", "missing", f"High potential: the regulator is to be "
                              f"notified no later than {long_date(last)}; no notification is recorded yet.", iid))
    headline = (f"{iid}: {i['title'][:1].lower() + i['title'][1:]}, a {i['incident_type']} of {i['potential_severity']} "
                f"potential, at {i['location']} ({i['asset_id']}) on {long_time(i['occurred_at'])}; investigation lead "
                f"{who(d, i['investigation_lead'])}" + (f"; work under permit {i['permit_id']}" if i.get("permit_id") else "")
                + ".")
    return {"headline": headline, "rule_measures": ms}


def days_after(when: str, n: int) -> str:
    from datetime import date, timedelta
    return (date.fromisoformat(when[:10]) + timedelta(days=n)).isoformat()


CHECK = Check(
    name="investigation summary", op="investigation_summary", records="hs_incidents", path="/incidents/{incident_id}/summary",
    id_param="incident_id", id_example="IR-9101", kind="incident", system_words="HSE system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (DISAGREE, ("disagree",)), (OPEN, ("missing", "overdue")), (LOOK, ())),
    default=READY,
    unchanged="The incident is unchanged: the investigation is not closed and nothing was sent to the regulator.",
    build=build,
    case_description=("the report's entries in order of time; each statement quoted whole with who gave it and when, and who "
                      "involved has given none; how far apart the statements put the key event; each action with its owner, "
                      "due date and whether it is done; and the regulator's notification date for an incident of high "
                      "potential"),
    who="the investigation lead", rules_words="the investigation rules IS-1 to IS-5", finding_marks=FINDING_MARKS)

AS_WRITTEN = ("id", "title", "incident_type", "potential_severity", "occurred_at", "location", "asset_id", "people_involved",
              "permit_id", "report_entries", "statements", "actions", "regulator_notified_on", "investigation_lead")


def as_written(i: dict) -> dict:
    """The incident as written: every part a person wrote or recorded, with no key time on a statement and no draft."""
    out = {k: i[k] for k in AS_WRITTEN}
    out["statements"] = [{k: v for k, v in s.items() if k != "key_time"} for s in i["statements"]]
    return out


def named_people(i: dict) -> list[str]:
    """The people the incident names, each once: those involved, those who gave a statement, the owners of the actions and
    the investigation lead."""
    out = []
    for pid in (i["people_involved"] + [s["by"] for s in i["statements"]] + [a["owner"] for a in i["actions"]]
                + [i["investigation_lead"]]):
        if pid and pid not in out:
            out.append(pid)
    return out


def held(record: dict) -> dict:
    return {k: v for k, v in record.items() if not k.endswith("_drafts")}


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/incidents/{incident_id}", "get_incident", "Get one incident as held",
         "Read one incident as held: title, type, potential severity, when and where it occurred, the people involved, any "
         "permit the work was under, the report's entries, each statement with who gave it, when, the time it gives for the "
         "key event and its words, each action with its owner, due date and the date done, and any notification to the "
         "regulator. An id the system does not hold answers 404. It reads only.")
    def get_incident(incident_id: str = Path(..., description="The incident's id, for example IR-9101.")):
        i = st.data["hs_incidents"].get(incident_id.strip().upper())
        if i is None:
            raise HTTPException(404, f"No incident with id {incident_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in i.items() if not k.endswith("_drafts")}

    def incident_or_404(incident_id: str) -> dict:
        i = st.data["hs_incidents"].get(incident_id.strip().upper())
        if i is None:
            raise HTTPException(404, f"No incident with id {incident_id.strip().upper()}. The HSE system holds no incident with "
                                     "that id. Nothing else was looked up and nothing was saved.")
        return i

    id_p = Path(..., description="The incident's id, for example IR-9101.")

    @reg(app, "get", "/incidents/{incident_id}/as-written", "read_incident", "Read one incident as written",
         "Read one incident as written: title, type, potential severity, when and where it occurred, its asset, the people "
         "involved, any permit the work was under, the report's entries, each statement with who gave it, the day it was "
         "taken and its words, each action with its owner, due date and the date done, any notification to the regulator and "
         "the investigation lead. Nothing is worked out here: no time is read out of a statement, and the summary read "
         "measures the incident against the rules. Saved drafts are not part of it. An id the system does not hold answers "
         "404 with the id written out. It reads only.")
    def read_incident(incident_id: str = id_p):
        return as_written(incident_or_404(incident_id))

    @reg(app, "get", "/incidents/{incident_id}/related", "list_incident_related_records",
         "List the records around one incident",
         "List, as held, the records around one incident: each person the incident names (those involved, those who gave a "
         "statement, the owners of the actions and the investigation lead) with name and role; the permit to work it names, "
         "if any; the change requests raised on the same asset; and the override and inhibit registers of the installation, "
         "each with every override, inhibit or bypass in force, its tag, reason, authorisation, risk assessment, "
         "compensating measures and expiry date. Nothing is worked out and nothing is judged: whether a record bears on the "
         "incident is for the reader. Saved drafts are not part of it. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def list_incident_related_records(incident_id: str = id_p):
        i = incident_or_404(incident_id)
        d = st.data
        people = [{"id": p, "name": d["op_people"][p]["name"], "role": d["op_people"][p]["role"]}
                  for p in named_people(i) if p in d["op_people"]]
        permit = held(d["op_permits"][i["permit_id"]]) if i.get("permit_id") in d.get("op_permits", {}) else None
        changes = [held(c) for c in sorted(d.get("op_changes", {}).values(), key=lambda c: c["id"])
                   if c.get("asset_id") == i["asset_id"]]
        registers = [held(r) for r in sorted(d.get("op_override_registers", {}).values(), key=lambda r: r["id"])]
        in_force = sum(len(r["overrides"]) for r in registers)
        sentence = (f"{plural(len(people), 'person', 'people')} named on {i['id']}; "
                    + (f"the permit {permit['id']}; " if permit else "no permit named; ")
                    + (f"{plural(len(changes), 'change')} on {i['asset_id']} ({join(c['id'] for c in changes)}); " if changes
                       else f"no change on {i['asset_id']}; ")
                    + f"{plural(len(registers), 'override register')} with {in_force} overrides, inhibits and bypasses in "
                      "force.")
        return {"incident_id": i["id"], "asset_id": i["asset_id"], "people": people, "permit": permit, "changes": changes,
                "override_registers": registers, "sentence": sentence}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

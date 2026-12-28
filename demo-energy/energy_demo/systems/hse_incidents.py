"""HSE, part 2: the investigation summary of an incident from its report and statements, against the investigation rules
IS-1 to IS-5 (Incident Investigation Summary).

For an incident the system sets the report's entries in order of time, finds who involved has given no statement, measures
how far apart the statements put the key event, reads each action's owner and due date against the day of the check, and
works out the regulator's notification date for an incident of high potential. Each statement is quoted whole, in its own
words, and judged by no rule. The check closes no investigation and notifies no one: a notice to the regulator is saved and
sent in hse_notices.
"""

from __future__ import annotations

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import add_working_days, days_between, long_date, long_time, minutes_between
from ..seed_hse import AGREE_MINUTES, INCIDENT_TYPES, NOTIFY_DAYS
from .shared import Check, join, measure, plural, register_check, who

SILENT = "for the investigation lead, the classification is silent"
DISAGREE = "for the investigation lead, statements disagree"
OPEN = "for the investigation lead, open points to close"
READY = "for the investigation lead, ready to review"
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
    ms.append(notification(i, today))
    headline = (f"{iid}: {i['title'][:1].lower() + i['title'][1:]}, a {i['incident_type']} of {i['potential_severity']} "
                f"potential, at {i['location']} ({i['asset_id']}) on {long_time(i['occurred_at'])}; investigation lead "
                f"{who(d, i['investigation_lead'])}" + (f"; work under permit {i['permit_id']}" if i.get("permit_id") else "")
                + ".")
    return {"headline": headline, "rule_measures": ms}


def notification(i: dict, today: str) -> dict:
    """The measure of the notice to the regulator, IS-5."""
    item, iid = "Notification to the regulator", i["id"]
    if i["incident_type"] not in INCIDENT_TYPES:
        return measure(item, "IS-5", "rules silent", f"The type \"{i['incident_type']}\" is not one the classification covers "
                       f"({join(INCIDENT_TYPES)}): whether the regulator is to be notified, and by when, cannot be told.", iid)
    if i["potential_severity"] != "high":
        return measure(item, "IS-5", "does not apply", f"The potential severity is {i['potential_severity']}; only an incident of "
                       "high potential is notified.", iid)
    last, told = days_after(i["occurred_at"], NOTIFY_DAYS), i.get("regulator_notified_on")
    if told and told <= last:
        on = ", the last day" if told == last else ""
        return measure(item, "IS-5", "met", f"High potential: the regulator is notified no later than {long_date(last)}; notified "
                       f"{long_date(told)}{on}.", iid)
    if told:
        return measure(item, "IS-5", "overdue", f"High potential: the regulator was to be notified no later than "
                       f"{long_date(last)}; notified {long_date(told)}, {plural(days_between(last, told), 'day')} after the last day.",
                       iid)
    if last < today:
        return measure(item, "IS-5", "overdue", f"High potential: the regulator was to be notified no later than "
                       f"{long_date(last)}, and no notification is recorded.", iid)
    on = ", the day of the check" if last == today else ""
    return measure(item, "IS-5", "missing", f"High potential: the regulator is to be notified no later than {long_date(last)}{on}; "
                   "no notification is recorded yet.", iid)


def days_after(when: str, n: int) -> str:
    from datetime import date, timedelta
    return (date.fromisoformat(when[:10]) + timedelta(days=n)).isoformat()


CHECK = Check(
    name="investigation summary", op="investigation_summary", records="hs_incidents", path="/incidents/{incident_id}/summary",
    id_param="incident_id", id_example="IR-9101", kind="incident", system_words="HSE system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (DISAGREE, ("disagree",)), (OPEN, ("missing", "overdue"))), default=READY,
    unchanged="The incident is unchanged: the investigation is not closed and nothing was sent to the regulator.",
    build=build,
    case_description=("the report's entries in order of time; each statement quoted whole with who gave it and when, and who "
                      "involved has given none; how far apart the statements put the key event; each action with its owner, "
                      "due date and whether it is done; and the regulator's notification date for an incident of high "
                      "potential"),
    who="the investigation lead", rules_words="the investigation rules IS-1 to IS-5")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/incidents/{incident_id}", "get_incident", "Get one incident as held",
         "Read one incident as held: title, type, potential severity, when and where it occurred, the people involved, any "
         "permit the work was under, the report's entries, each statement with who gave it, when, the time it gives for the "
         "key event and its words, each action with its owner, due date and the date done, and the day the regulator was "
         "notified, empty when it was not. An incident whose notice was sent through the system also holds the notice under "
         "regulator_notice: its text, who sent it and when, how many days late and the reason. An id the system does not hold "
         "answers 404. It reads only.")
    def get_incident(incident_id: str = Path(..., description="The incident's id, for example IR-9101.")):
        i = st.data["hs_incidents"].get(incident_id.strip().upper())
        if i is None:
            raise HTTPException(404, f"No incident with id {incident_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in i.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

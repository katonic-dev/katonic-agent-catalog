"""Operations, part 4: the handover of a shift on the Tolland Alpha installation against the shift handover rules SHR-1 to
SHR-5 (Installation Shift Handover).

For a shift log the system reads each permit live at the end of the shift, each override in force, each standing alarm,
the production for the shift against its target and each event the control room recorded, and marks what the incoming
supervisor must act on: a permit past its end time, an override expiring in the next shift or overdue, an alarm not
acknowledged, production below target and an event with no incident report. It closes no permit and removes no override.

Three plain reads serve a reader of the words: the shift log as held, with nothing worked out; a search of the
installation's records (the overrides in force, the changes, the permits and the incident reports) by words of a tag,
an item of plant or a title; and a read of named records as held, of any of those kinds, the people and the shift logs.
The incident reports are the HSE system's: this read gives only their title, type, time, place, asset and report
entries, so that a reader of a shift log can see what a report it names is about. The save also keeps a reader's
findings, each with the record it rests on, the words quoted, a mark and a sentence.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path, Query

from ..common import listing, reg
from ..seed_common import clock, days_between, long_date, long_time
from ..seed_operations_shifts import TOLERANCE_PERCENT
from .shared import Check, join, measure, num, plural, register_check, words

SILENT = "for the incoming supervisor, the handover rules are silent"
ACT = "for the incoming supervisor, items to act on at the start of the shift"
ORDER = "for the incoming supervisor, everything carried over in order"
LOOK = "for the incoming supervisor, findings in the words to look at"
FINDING_MARKS = ("nothing to raise", "to look at", "instruction in a text")
MARKS = ("carried over", "on target", "past its end", "expires next shift", "overdue", "unacknowledged", "below target",
         "no report", "rules silent")


def override(d: dict, oid: str) -> dict | None:
    for r in d["op_override_registers"].values():
        for o in r["overrides"]:
            if o["id"] == oid:
                return {**o, "area": r["area"]}
    return None


def build(d: dict, r: dict, today: str) -> dict:
    ends = r["ends_at"]
    next_ends = (datetime.fromisoformat(ends) + timedelta(hours=12)).isoformat(timespec="minutes")
    ms = []
    for pid in r["permits_live"]:
        p = d["op_permits"][pid]
        item = f"permit {pid}"
        what = p["description"][0].lower() + p["description"][1:]
        said = f"The {p['permit_type']} permit to {what}, performing authority {p['performing_authority']}"
        if p["end_at"] < ends:
            ms.append(measure(item, "SHR-1", "past its end", f"{said}. Its end time, {long_time(p['end_at'])}, passed before the "
                              f"end of the shift at {clock(ends)}, and it is still live.", pid, end_at=p["end_at"]))
        else:
            ms.append(measure(item, "SHR-1", "carried over", f"{said}. Live to {long_time(p['end_at'])}.", pid,
                              end_at=p["end_at"]))
    for oid in r["overrides_in_force"]:
        o = override(d, oid)
        item = f"override {oid}"
        said = f"The {o['kind']} of {o['tag']}, {o['area']}, for {o['reason']}"
        if o["expires_on"] < ends[:10]:
            late = days_between(o["expires_on"], ends[:10])
            ms.append(measure(item, "SHR-2", "overdue", f"{said}, expired on {long_date(o['expires_on'])}, {late} days before "
                              "the end of the shift, and is still in force.", oid, expires_on=o["expires_on"]))
        elif o["expires_on"] <= next_ends[:10]:
            ms.append(measure(item, "SHR-2", "expires next shift", f"{said}, expires on {long_date(o['expires_on'])}, the day "
                              f"the next shift ends ({long_time(next_ends)}): it is to be removed or renewed in that shift.",
                              oid, expires_on=o["expires_on"]))
        else:
            ms.append(measure(item, "SHR-2", "carried over", f"{said}, in force to {long_date(o['expires_on'])}.", oid,
                              expires_on=o["expires_on"]))
    for a in r["standing_alarms"]:
        item = f"alarm {a['tag']}"
        said = f"The {a['description']} alarm, raised on {long_time(a['raised_at'])}, is standing at the end of the shift"
        if a["acknowledged"]:
            ms.append(measure(item, "SHR-3", "carried over", f"{said} and is acknowledged.", r["id"]))
        else:
            ms.append(measure(item, "SHR-3", "unacknowledged", f"{said} and is not acknowledged.", r["id"]))
    prod = r["production"]
    if prod["target_bbl"] is None:
        ms.append(measure("production", "SHR-4", "rules silent", f"{num(prod['actual_bbl'])} barrels of oil were produced in "
                          f"the shift and no target is recorded: the rules give no measure. {prod['note'] or ''}".strip(),
                          r["id"], actual_bbl=prod["actual_bbl"]))
    else:
        short = prod["target_bbl"] - prod["actual_bbl"]
        pct = Decimal(short * 100) / Decimal(prod["target_bbl"])
        shown = pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        said = f"{num(prod['actual_bbl'])} barrels of oil against a target of {num(prod['target_bbl'])}"
        if pct > TOLERANCE_PERCENT:
            ms.append(measure("production", "SHR-4", "below target", f"{said}: {num(short)} barrels, {shown}%, under the target, "
                              f"more than the {TOLERANCE_PERCENT}% tolerance.", r["id"], percent_under=float(shown)))
        else:
            exact = f" Exactly {TOLERANCE_PERCENT}% under is within the tolerance." if pct == TOLERANCE_PERCENT else ""
            under = f"{num(short)} barrels, {shown}%, under the target" if short > 0 else "at or over the target"
            ms.append(measure("production", "SHR-4", "on target", f"{said}: {under}, within the {TOLERANCE_PERCENT}% "
                              f"tolerance.{exact}", r["id"], percent_under=float(shown)))
    for e in r["events"]:
        item = f"event at {clock(e['at'])}"
        if e["incident_report"]:
            ms.append(measure(item, "SHR-5", "carried over", f"{e['event']}, recorded on {long_time(e['at'])} under incident "
                              f"report {e['incident_report']}.", e["incident_report"]))
        else:
            ms.append(measure(item, "SHR-5", "no report", f"{e['event']}, recorded on {long_time(e['at'])}, names no incident "
                              "report.", r["id"]))
    headline = (f"{r['id']}: the {r['shift']} shift on {r['installation']}, {long_time(r['starts_at'])} to "
                f"{long_time(ends)}; the next shift ends on {long_time(next_ends)}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="shift handover", op="shift_handover", records="op_shift_logs", path="/shift-logs/{shift_id}/handover",
    id_param="shift_id", id_example="SHL-1301", kind="shift log", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)),
               (ACT, ("past its end", "expires next shift", "overdue", "unacknowledged", "below target", "no report")),
               (LOOK, ())),
    default=ORDER, unchanged="Nothing was closed, removed or acknowledged: no permit, override or alarm was changed.",
    build=build,
    case_description=("for each permit live at the end of the shift its end time, for each override in force its expiry date "
                      "against the next shift, each standing alarm and whether it is acknowledged, the production against "
                      "its target, and each event recorded with its incident report"),
    who="the incoming supervisor", rules_words="the shift handover rules SHR-1 to SHR-5", finding_marks=FINDING_MARKS)

# The kinds of record the plain reads give, by the start of their id, in the order a search lists them.
KINDS = (("SHL-", "shift log"), ("PTW-", "permit to work"), ("SOV-", "override"), ("MOC-", "change request"),
         ("IR-", "incident report"), ("PER-", "person"))
INCIDENT_FIELDS = ("id", "title", "incident_type", "occurred_at", "location", "asset_id", "report_entries")
SMALL_WORDS = {"a", "an", "and", "at", "for", "in", "of", "on", "the", "to"}
MOST_IDS = 40


def kind_of(ident: str) -> str | None:
    return next((k for start, k in KINDS if ident.startswith(start)), None)


def as_held(d: dict, ident: str) -> dict | None:
    """One record as held, with nothing worked out and no saved drafts; None when the system holds no such record."""
    def bare(r):
        return None if r is None else {k: v for k, v in r.items() if not k.endswith("_drafts")}

    if ident.startswith("SHL-"):
        return bare(d["op_shift_logs"].get(ident))
    if ident.startswith("PTW-"):
        return bare(d["op_permits"].get(ident))
    if ident.startswith("MOC-"):
        return bare(d["op_changes"].get(ident))
    if ident.startswith("PER-"):
        return bare(d["op_people"].get(ident))
    if ident.startswith("SOV-"):
        for r in d["op_override_registers"].values():
            for o in r["overrides"]:
                if o["id"] == ident:
                    return {**o, "register_id": r["id"], "area": r["area"]}
        return None
    if ident.startswith("IR-"):
        i = d.get("hs_incidents", {}).get(ident)
        return None if i is None else {k: i[k] for k in INCIDENT_FIELDS if k in i}
    return None


def searchable(d: dict) -> list:
    """Each record a search can find: its id, its kind, a line that says what it is, and any more words it is found by
    (an incident report is also found by the words of its report's entries)."""
    out = []
    for p in d["op_permits"].values():
        line = f"{p['permit_type']} permit to {p['description'][0].lower() + p['description'][1:]}, {p['area']}, {p['status']}"
        out.append((p["id"], "permit to work", line, ""))
    for r in d["op_override_registers"].values():
        for o in r["overrides"]:
            out.append((o["id"], "override", f"the {o['kind']} of {o['tag']}, {r['area']}, for {o['reason']}, in {r['id']}", ""))
    for c in d["op_changes"].values():
        out.append((c["id"], "change request", f"{c['title']}, {c['change_type']}, {c['status']}", ""))
    for i in d.get("hs_incidents", {}).values():
        entries = " ".join(e.get("entry", "") for e in i.get("report_entries") or [])
        out.append((i["id"], "incident report", f"{i['title']}, {i['location']}", entries))
    order = [k for _, k in KINDS]
    return sorted(out, key=lambda x: (order.index(x[1]), x[0]))


def found_by(text: str) -> set:
    """The words of a text, and each part of a word with a hyphen: LSHH-2207 is found by lshh-2207, lshh and 2207."""
    out = set()
    for w in words(text):
        out.add(w)
        out.update(x for x in w.split("-") if x)
    return out


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/handover-rules", "get_handover_rules", "Get the shift handover rules SHR-1 to SHR-5",
         "Read the shift handover rules SHR-1 to SHR-5, each with its id, title and words. It judges no shift: the "
         "handover read of a shift log does that.")
    def get_handover_rules():
        return listing(list(st.data["op_handover_rules"].values()), sentence="The handover rules are SHR-1 to SHR-5.")

    @reg(app, "get", "/shift-logs/{shift_id}", "get_shift_log", "Get one shift log as held",
         "Read one shift log as held: id, installation, shift, start and end, the permits live at its end, the overrides in "
         "force, each standing alarm with its tag, description, the time it was raised and whether it is acknowledged, the "
         "production with its target and any note on it, each event the control room recorded with its time, its words and "
         "the incident report it names, and the outgoing supervisor's note. Nothing is worked out here: the handover read "
         "measures each item against the rules. Saved drafts are not part of it. An id the system does not hold answers 404 "
         "with the id written out. It reads only.")
    def get_shift_log(shift_id: str = Path(..., description="The shift log's id, for example SHL-1301.")):
        r = as_held(st.data, shift_id.strip().upper())
        if r is None:
            raise HTTPException(404, f"No shift log with id {shift_id.strip().upper()}. The operations system holds no shift "
                                     "log with that id. Nothing else was looked up and nothing was saved.")
        return r

    @reg(app, "get", "/installation-records/search", "search_installation_records",
         "Search the installation's overrides, changes, permits and incident reports by words",
         "Find the records of the Tolland Alpha installation that hold every word given: the overrides, inhibits and "
         "bypasses in force in every register (by tag, area and reason), the change requests (by title), the permits to "
         "work (by what the work is and the area) and the incident reports (by title, place and the words of the "
         "report's entries). A tag is found by its "
         "whole id or by its number, for example LSHH-2207 or 2207. Each item gives the id, the kind of record and one "
         "line that says what it is; read a record whole with the read of named records. Small words such as the and of "
         "are left out of the search. It reads only.")
    def search_installation_records(q: str = Query(..., min_length=1, description=(
            "Words of a tag, an item of plant or a title, for example closed drain drum or P-201. Every word must match."))):
        want = [w for w in words(q) if w not in SMALL_WORDS]
        if not want:
            raise HTTPException(422, "The search has no word to look for. Give words of a tag, an item of plant or a title.")
        items = [{"id": i, "record": k, "what_it_is": line} for i, k, line, more in searchable(st.data)
                 if all(w in found_by(" ".join((i, line, more))) for w in want)]
        sentence = (f"Found {plural(len(items), 'record')} holding {' '.join(want)}." if items else
                    f"No override, change, permit or incident report holds {' '.join(want)}.")
        return listing(items, words=want, sentence=sentence)

    @reg(app, "get", "/installation-records/read", "read_installation_records",
         "Read named records of the installation as held",
         "Read up to 40 records by their ids, each as held, with nothing worked out and no saved drafts: shift logs (SHL-), "
         "permits to work (PTW-), overrides, inhibits and bypasses (SOV-, with the register and area they are in), change "
         "requests (MOC-), people (PER-) and incident reports (IR-). An incident report is the HSE system's: this read gives "
         "its title, type, the time it occurred, the place, the asset and the report's entries. Each item gives the id, the "
         "kind of record and the record. An id the system does not hold is listed under not held, and the others are "
         "still read. It reads only.")
    def read_installation_records(ids: str = Query(..., min_length=1, description=(
            "The ids to read, separated by commas or spaces, for example SOV-1232, MOC-3103, IR-9104."))):
        asked = []
        for ident in ids.replace(",", " ").split():
            ident = ident.strip().upper().strip(".;")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"Give from 1 to {MOST_IDS} ids to read; {len(asked)} were given. Nothing was read.")
        items, missing = [], []
        for ident in asked:
            r = as_held(st.data, ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": kind_of(ident), "held": r})
        sentence = f"Read {plural(len(items), 'record')}." + (f" Not held: {join(missing)}." if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

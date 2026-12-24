"""Engineering, the part of Maintenance Work Package Draft: one read of a planned check with every line of its work
package, grouped by zone, and the drafts of the work package.

The lines are the programme tasks overdue, due or cannot tell on the aircraft's due list on the day of the review, the
aircraft's open deferred defects, and the directives still open on it. Each line takes its zone, estimated hours, tools
and parts from its job card. A line is ready when its job card is held and stores hold every part it needs; exactly the
quantity needed is enough. A line is parts short when stores hold fewer of a part than the job card needs. A line with no
job card, or a task whose due point cannot be counted, cannot be told. The rows come by zone, then tasks, defects and
directives, each in id order; a line with no job card comes last.

Nothing here approves a work package, orders a part or signs off work. Every save is a draft.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_eng_package import ZONES
from ..seed_operations import aircraft_of
from . import en_due
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"work_package_drafts": "work_packages"}
MARKS = ("ready", "parts short", "cannot tell")
PROPOSALS = ("for the maintenance planner, parts to order before the check",
             "for the maintenance planner, work package lines to complete",
             "for the maintenance planner, a work package to approve")
KINDS = {"MPT": (0, "programme task"), "DFR": (1, "deferred defect"), "DIR": (2, "directive")}


def check_or_404(d: dict, cid: str) -> dict:
    rec = d.get("en_planned_checks", {}).get((cid or "").strip().upper())
    if rec is None:
        raise not_found("planned check", (cid or "").strip().upper(), "The engineering system holds no planned check "
                                                                      "with that id. Nothing else was looked up and "
                                                                      "nothing was saved.")
    return rec


def _hours(h: float) -> str:
    return f"{h:.1f} " + ("hour" if h == 1 else "hours")


def lines_of(d: dict, a: dict, today: str) -> list[tuple[str, str, str]]:
    """Each line as (id, title, what drew it in)."""
    out = []
    for t in d.get("en_programme_tasks", {}).values():
        if t["applies_to"] == a["kind"]:
            r = en_due.measure(d, a, t, today)
            if r["standing"] in ("overdue", "due", "cannot tell"):
                out.append((t["id"], t["title"], r["standing"]))
    for x in d.get("en_defects", {}).values():
        if x["aircraft_id"] == a["id"] and x["status"] == "open":
            out.append((x["id"], x["title"], f"open since {long_date(x['deferred_on'])}"))
    for x in d.get("en_directives", {}).values():
        if a["id"] in x["compliance"] and x["compliance"][a["id"]] is None:
            out.append((x["id"], x["title"], "open on the aircraft"))
    return out


def measure(d: dict, line: tuple[str, str, str]) -> dict:
    lid, title, drawn = line
    kind = KINDS[lid[:3]][1]
    item = f"{lid} {title}"
    card = next((c for c in d.get("en_job_cards", []) if c["source"] == lid), None)
    stores = {p["part_number"]: p for p in d.get("en_stores", [])}
    head = (f"{kind.capitalize()}, {drawn} on the due list." if kind == "programme task"
            else f"{kind.capitalize()}, {drawn}.")
    if drawn == "cannot tell":
        head = "Programme task, cannot tell on the due list: no accomplishment is recorded on the aircraft."
    if card is None:
        return row(item, "cannot tell", f"{head} No job card is held, so its zone, hours, tools and parts cannot be "
                                        "planned.", lid, zone=None, estimated_hours=None, parts_short=[],
                   job_card=False, due_counted=drawn != "cannot tell")
    parts, short = [], []
    for p in card["parts"]:
        held = stores.get(p["part_number"], {"description": "a part stores do not list", "on_hand": 0})
        words = f"{p['quantity']} x {held['description']} (part {p['part_number']}), {held['on_hand']} in stores"
        if held["on_hand"] < p["quantity"]:
            short.append(p["part_number"])
            words += f", {p['quantity'] - held['on_hand']} short"
        elif held["on_hand"] == p["quantity"]:
            words += ", exactly the quantity needed, which is enough"
        parts.append(words)
    said = (f"{head} {ZONES[card['zone']]}. Estimated {_hours(card['estimated_hours'])}; tools: "
            f"{', '.join(card['tools']) or 'none'}; parts: {'; '.join(parts) or 'none'}.")
    if drawn == "cannot tell":
        standing = "cannot tell"
        said += " Whether it falls due before the check cannot be told."
    else:
        standing = "parts short" if short else "ready"
    return row(item, standing, said, lid, zone=card["zone"], estimated_hours=card["estimated_hours"], parts_short=short,
               job_card=True, due_counted=drawn != "cannot tell")


def whole(d: dict, rec: dict, today: str) -> dict:
    a = aircraft_of(d, rec["aircraft_id"])
    rows = [measure(d, x) for x in lines_of(d, a, today)]
    rows.sort(key=lambda r: (r["facts"]["zone"] or "999", KINDS[r["source"][:3]][0], r["source"]))
    hours = sum(r["facts"]["estimated_hours"] or 0 for r in rows)
    return {**as_received(rec, OWN), "aircraft": a, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{rec['id']}, {rec['check']} of {a['id']} {a['name']}, {a['kind']}, planned for "
                     f"{long_date(rec['planned_on'])} at Marlow Reach Airport: {plural(len(rows), 'line')}, "
                     f"{_hours(hours)} estimated."),
        "detail": ("The lines: the programme tasks overdue, due or cannot tell on the aircraft's due list, its open "
                   "deferred defects and the directives still open on it, grouped by zone. A part is short when stores "
                   "hold fewer than the job card needs; exactly the quantity needed is enough."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system approves no work package, orders no part and signs off no work: the maintenance planner decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/planned-checks", "list_planned_checks", "List the planned checks",
         "List the planned checks: id, aircraft, the kind of check, the day it is planned for and the station. It reads "
         "only.")
    def list_planned_checks():
        items = [as_received(x, OWN) for x in d().get("en_planned_checks", {}).values()]
        return listing(items, sentence=f"The engineering system holds {plural(len(items), 'planned check')}.")

    @reg(app, "get", "/directives", "list_directives", "List the airworthiness directives",
         "List the airworthiness directives the engineering system holds: id, title, the kind of aircraft it applies to, "
         "the day it was issued, the days allowed to comply and, for each aircraft, the day it was complied with or "
         "empty while it is open. It reads only.")
    def list_directives():
        items = list(d().get("en_directives", {}).values())
        return listing(items, sentence=f"The engineering system holds {plural(len(items), 'directive')}.")

    @reg(app, "get", "/planned-checks/{check_id}/work-package", "get_work_package_draft",
         "Get a planned check with every line of its work package",
         "Read one planned check for its work package, in one call. First the check and its aircraft. Then, under "
         "added_by_the_system: a headline with the lines and the estimated hours, and rows: one for each line (each "
         "programme task overdue, due or cannot tell on the aircraft's due list, each open deferred defect and each "
         "directive still open on the aircraft), grouped by zone, each with a standing (ready, parts short, cannot tell), "
         "a sentence with what drew it in, the zone, estimated hours, tools and parts against stores, the line's id as "
         "the source, and the facts. A part is short when stores hold fewer than the job card needs; exactly the "
         "quantity is enough. A line with no job card cannot be told. standing_by_item gives the standing of each. The "
         "read approves nothing. An id the system does not hold answers 404 with the id written out.")
    def get_work_package_draft(check_id: str = Path(..., description="The planned check's id, for example CHK-9101.")):
        return whole(d(), check_or_404(d(), check_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/planned-checks/{check_id}/work-packages", find=lambda i: check_or_404(d(), i),
                    field="work_package_drafts", noun="work package", list_op="list_work_packages",
                    save_op="save_work_package", id_name="planned check", id_param="check_id",
                    id_desc="The planned check's id, for example CHK-9101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The line, by id and title, for example: MPT-101 Engine borescope inspection.",
                    who="the maintenance planner",
                    unchanged="The planned check, the job cards and stores stay as they were, and no part is ordered.")

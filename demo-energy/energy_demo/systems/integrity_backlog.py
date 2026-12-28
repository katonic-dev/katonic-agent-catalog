"""Integrity, part 3: the weekly safety-critical maintenance backlog of an installation against the backlog rules BKL-1 to
BKL-4 (Safety-Critical Maintenance Backlog Report).

For a backlog report the system takes the installation's maintenance work orders on safety-critical elements open at the
end of the week and sets out, for each element group, the open hours, the hours overdue and the hours deferred, naming
each work order overdue or deferred and each deferral that has lapsed. A work order with no element group is named on
its own. It completes, defers and plans nothing.
"""

from __future__ import annotations

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_integrity_backlog import ELEMENT_GROUPS
from .integrity_deferrals import deferrals_of
from .shared import Check, measure, num, plural, register_check

SILENT = "for the maintenance manager, the backlog rules are silent"
OVERDUE = "for the maintenance manager, overdue safety-critical work to respond to"
CLEAR = "for the maintenance manager, no safety-critical work overdue"
MARKS = ("within plan", "deferred", "overdue", "rules silent")


def hours(n: int) -> str:
    return plural(n, "hour")


def is_open(w: dict, cut: str) -> bool:
    return w["created_on"] <= cut and (w["completed_on"] is None or w["completed_on"] > cut)


def standing_of(w: dict, cut: str) -> tuple[str, str]:
    """overdue, deferred or within plan for one work order at the end of the week, with the words for it."""
    due = w["due_on"]
    if due >= cut:
        on = ", the last day of the week, and is not overdue" if due == cut else ""
        return "within plan", f"{w['id']} ({w['description']}, {hours(w['estimated_hours'])}) is due on {long_date(due)}{on}"
    f = next((x for x in reversed(deferrals_of(w)) if x["approved_on"] <= cut), None)  # the latest approved by the end of the week
    if f:
        if f["deferred_to"] >= cut:
            return "deferred", (f"{w['id']} ({w['description']}, {hours(w['estimated_hours'])}), due on {long_date(due)}, is "
                                f"deferred to {long_date(f['deferred_to'])} under {f['deferral']}")
        return "overdue", (f"{w['id']} ({w['description']}, {hours(w['estimated_hours'])}), due on {long_date(due)}, was "
                           f"deferred under {f['deferral']} to {long_date(f['deferred_to'])}, which has passed: "
                           f"{days_between(f['deferred_to'], cut)} days overdue")
    return "overdue", (f"{w['id']} ({w['description']}, {hours(w['estimated_hours'])}) was due on {long_date(due)}, "
                       f"{days_between(due, cut)} days before the end of the week, with no deferral")


def build(d: dict, r: dict, today: str) -> dict:
    cut = r["week_ending"]
    mine = [w for w in d["in_work_orders"].values() if w["installation"] == r["installation"] and is_open(w, cut)]
    sce = [w for w in mine if w["safety_critical"]]
    others = len(mine) - len(sce)
    ms = []
    totals = {"open": 0, "overdue": 0, "deferred": 0}
    for g in ELEMENT_GROUPS:
        group = [w for w in sce if w["element_group"] == g]
        if not group:
            ms.append(measure(g, "BKL-1", "within plan", "No work order on this element group is open at the end of the week.",
                              r["id"], open_hours=0, overdue_hours=0, deferred_hours=0))
            continue
        judged = [(w, *standing_of(w, cut)) for w in group]
        open_h = sum(w["estimated_hours"] for w in group)
        over_h = sum(w["estimated_hours"] for w, s, _ in judged if s == "overdue")
        def_h = sum(w["estimated_hours"] for w, s, _ in judged if s == "deferred")
        totals["open"] += open_h
        totals["overdue"] += over_h
        totals["deferred"] += def_h
        lead = (f"{plural(len(group), 'work order')} open, {hours(open_h)}: {hours(over_h)} overdue, {hours(def_h)} deferred. ")
        said = lead + "; ".join(t for _, _, t in judged) + "."
        ids = "; ".join(w["id"] for w in group)
        if over_h:
            ms.append(measure(g, "BKL-2", "overdue", said, ids, open_hours=open_h, overdue_hours=over_h, deferred_hours=def_h))
        elif def_h:
            ms.append(measure(g, "BKL-3", "deferred", said, ids, open_hours=open_h, overdue_hours=0, deferred_hours=def_h))
        else:
            ms.append(measure(g, "BKL-1", "within plan", said, ids, open_hours=open_h, overdue_hours=0, deferred_hours=0))
    for w in sce:
        if w["element_group"] not in ELEMENT_GROUPS:
            ms.append(measure(f"work order {w['id']}", "BKL-4", "rules silent", f"{w['id']} ({w['description']}, "
                              f"{hours(w['estimated_hours'])}, due on {long_date(w['due_on'])}) is on a safety-critical element "
                              "with no element group recorded: the rules count it in no group, so which group's hours it adds "
                              "to cannot be told.", w["id"], hours=w["estimated_hours"]))
    left = f" {plural(others, 'other open work order')} not on safety-critical elements {'is' if others == 1 else 'are'} left out." if others else ""
    headline = (f"{r['id']}: the safety-critical backlog of {r['installation']} at the end of the week ending "
                f"{long_date(cut)}; {hours(totals['open'])} open, {hours(totals['overdue'])} overdue and "
                f"{hours(totals['deferred'])} deferred.{left}")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="backlog report", op="backlog_report", records="in_backlog_reports", path="/backlog-reports/{report_id}/hours",
    id_param="report_id", id_example="SBL-1401", kind="backlog report", system_words="integrity system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (OVERDUE, ("overdue",))),
    default=CLEAR, unchanged="No work order was completed, deferred or planned.", build=build,
    case_description=("for each element group the open, overdue and deferred hours at the end of the week, with each work "
                      "order, its due date and any deferral and its new date"),
    who="the maintenance manager", rules_words="the safety-critical backlog rules BKL-1 to BKL-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/backlog-rules", "get_backlog_rules", "Get the safety-critical backlog rules BKL-1 to BKL-4",
         "Read the safety-critical backlog rules BKL-1 to BKL-4, each with its id, title and words. It counts no hours: "
         "the hours read of a backlog report does that.")
    def get_backlog_rules():
        return listing(list(st.data["in_backlog_rules"].values()), sentence="The backlog rules are BKL-1 to BKL-4.")

    @reg(app, "get", "/work-orders", "list_work_orders", "List the maintenance work orders",
         "List the maintenance work orders, each with its installation, equipment, whether it is on a safety-critical "
         "element and its element group, its estimated hours, due date, any approved deferral (the latest; the ones before it, "
         "where there are any, are earlier_deferrals) and the day it was completed.")
    def list_work_orders():
        return listing(list(st.data["in_work_orders"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

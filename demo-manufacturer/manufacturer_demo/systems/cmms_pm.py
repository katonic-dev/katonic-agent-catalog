"""CMMS, the preventive maintenance compliance of a report scope (Preventive Maintenance Compliance Report), against the
rules PM-1 to PM-5. Registered on the CMMS app by cmms.build.

For a report scope the system works out, from the preventive maintenance tasks on the assets of its lines, one row for
each line with its compliance for the week before the company date and its backlog, and one row for each overdue task on
a critical asset, each with a standing in the words of the marks, and the proposal the rules give. Nothing here moves or
closes a task.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who, work_centre_of
from .checks import draft_models, figure, measure, plural, register_check

PM_MARKS = ("on target", "below target", "overdue critical", "none", "cannot tell")
PM_OVERDUE = "for the maintenance planner, overdue tasks on critical assets to reschedule"
PM_BELOW = "for the maintenance planner, compliance below target"
PM_UNTOLD = "for the maintenance planner, cannot tell: records missing"
PM_ON = "for the maintenance planner, on target, nothing overdue on a critical asset"
PM_PROPOSALS = (PM_OVERDUE, PM_BELOW, PM_UNTOLD, PM_ON)
TARGET = 80.0


def line_of_asset(d: dict, a: dict):
    wc = work_centre_of(d, a.get("work_centre_id"))
    return wc["line_id"] if wc else None


def compliance_of(d: dict, scope: dict, today: str) -> dict:
    start = (date.fromisoformat(today) - timedelta(days=7)).isoformat()
    assets = d.get("cmms_assets", {})
    tasks = sorted(d.get("cmms_pm_tasks", {}).values(), key=lambda t: (t["due_on"], t["id"]))
    rows: list[dict] = []
    overdue_rows: list[dict] = []
    for line in scope["line_ids"]:
        mine = [t for t in tasks if t["asset_id"] in assets and line_of_asset(d, assets[t["asset_id"]]) == line]
        due = [t for t in mine if start <= t["due_on"] < today]
        untold = [t for t in due if t["status"] == "completed" and not t.get("completed_on")]
        on_time = [t for t in due if t.get("completed_on") and t["completed_on"] <= t["due_on"]]
        late = [t for t in due if t.get("completed_on") and t["completed_on"] > t["due_on"]]
        backlog = [t for t in mine if t["due_on"] < today and t["status"] != "completed"]
        pct = round(len(on_time) / len(due) * 100, 1) if due else None
        back_words = (f"; backlog {', '.join(t['id'] for t in backlog)}" if backlog else "; no backlog")
        if not due:
            standing = "none"
            s = f"{who(d, line)}: no task due from {long_date(start)}{back_words}."
        elif untold:
            standing = "cannot tell"
            s = (f"{who(d, line)}: {plural(len(due), 'task')} due; {', '.join(t['id'] for t in untold)} recorded as "
                 f"completed with no day of completion, so the compliance cannot be told{back_words}.")
        else:
            standing = "on target" if pct >= TARGET else "below target"
            late_words = f" ({', '.join(t['id'] + ' completed late' for t in late)})" if late else ""
            s = (f"{who(d, line)}: {len(on_time)} of {plural(len(due), 'task')} due done on time{late_words}, "
                 f"{figure(pct)} per cent against {figure(TARGET)} per cent{back_words}.")
        rows.append(measure(f"line {line}", "PM-2", standing, s, line, due=len(due), on_time=len(on_time),
                            untold=len(untold), compliance=pct, target=TARGET, backlog=[t["id"] for t in backlog]))
        for t in backlog:
            a = assets[t["asset_id"]]
            if a["criticality"] != "A":
                continue
            days = (date.fromisoformat(today) - date.fromisoformat(t["due_on"])).days
            overdue_rows.append(measure(f"overdue {t['id']}", "PM-3", "overdue critical",
                                        f"{t['id']} {t['task']} on {t['asset_id']} {a['name']}, criticality A: due "
                                        f"{long_date(t['due_on'])}, {plural(days, 'day')} overdue.", t["id"],
                                        criticality="A", due_on=t["due_on"], days_overdue=days, completed=False))
    rows.extend(overdue_rows)
    marks = [x["standing"] for x in rows]
    proposal = (PM_OVERDUE if "overdue critical" in marks else PM_BELOW if "below target" in marks else
                PM_UNTOLD if "cannot tell" in marks else PM_ON)
    return {
        "company_date": today,
        "week_from": start,
        "headline": (f"{scope['id']} {scope['name']}, the week from {long_date(start)} to "
                     f"{long_date((date.fromisoformat(today) - timedelta(days=1)).isoformat())}: "
                     f"{plural(len(scope['line_ids']), 'line')}, {plural(len(overdue_rows), 'overdue task')} on a critical "
                     f"asset."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The maintenance planner {who(d, scope['planner_id'])} decides what to reschedule.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/pm-rules", "get_pm_compliance_rules", "Get the preventive maintenance compliance rules PM-1 to PM-5",
         "Read the rules of a preventive maintenance compliance report, PM-1 to PM-5, each with its id, title and words: the "
         "week, compliance by line, overdue tasks on critical assets, the backlog and the proposal. It judges no task.")
    def get_pm_compliance_rules():
        return listing(list(d().get("cmms_pm_rules", {}).values()), sentence="The compliance rules are PM-1 to PM-5.")

    @reg(app, "get", "/pm-tasks", "list_pm_tasks", "List the preventive maintenance tasks",
         "List the preventive maintenance tasks as held: id, asset_id, task, interval, due_on, completed_on and status. It "
         "reads only.")
    def list_pm_tasks():
        items = list(d().get("cmms_pm_tasks", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'task')}.")

    models = draft_models(
        "PmCompliance", PM_MARKS, PM_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: line LN-00; overdue PMT-0000.",
        rule_example="PM-2", source_help="The record the fact comes from, by id: the line or the task.",
        proposal_help="The first that applies: " + "; ".join(PM_PROPOSALS) + ".",
        summary_help="The few lines of the weekly report for the maintenance planner. May be left empty.")
    register_check(
        app, ctx, path="pm-scopes/{id}", param="scope_id", param_help="The report scope's id, for example PMR-8201.",
        kind="maintenance report scope", holder="CMMS", lookup=lambda x: d().get("cmms_pm_scopes", {}).get(x),
        whole=lambda s: compliance_of(d(), s, today()), draft_field="report_drafts", draft_label="pm_reports",
        draft_path="pm-reports", models=models,
        get_op=("get_pm_scope", "Get one maintenance report scope as held",
                "Read one maintenance report scope as held: id, name, plant_id, line_ids and planner_id. Nothing is worked "
                "out here. Saved reports are not part of this read: drafts_on_file only counts them. An id the CMMS does "
                "not hold answers 404 with the id written out."),
        case_op=("get_pm_compliance", "Get one report scope with its preventive maintenance compliance worked out",
                 "Read one maintenance report scope whole, in one call. First the scope as held. Then, under "
                 "added_by_the_company: the company date and the first day of the week; the headline sentence; "
                 "check_rows: each line with the tasks due in the week, those done on time, its compliance against the "
                 "target and its backlog (PM-2, PM-4), then each overdue task on a critical asset (PM-3), each with the "
                 "rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the "
                 "sentence on who decides. It moves nothing. An id the CMMS does not hold answers 404 with the id written "
                 "out."),
        list_op=("list_pm_reports", "List the compliance reports saved on a report scope",
                 "Read every report saved on one scope, oldest first, each with its version number, who wrote it and when, "
                 "its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_pm_report", "Save a preventive maintenance compliance report for the maintenance planner (draft)",
                 "Save the weekly report of one scope: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(PM_MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
                 "It changes nothing else: no task is moved or closed. Refused with 422, and nothing saved, when a mark or "
                 "the proposal is not one of the words above or no row is sent."),
        saved_sentence="No task is moved or closed.")

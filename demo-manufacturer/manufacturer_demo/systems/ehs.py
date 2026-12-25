"""EHS: the company's environment, health and safety system. Safety incident reports with their witness statements and
reports to the regulator, with the review of a report worked out against the rules SI-1 to SI-6 (Safety Incident Report
Review). The safety manager records a report filed and the days lost after an injury (ehs_decisions.py). Nothing here sends a
report to the regulator, classifies an incident or closes a report.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx, listing, make_subapp, reg
from ..seed_common import days_between, long_date, long_time, minutes_between
from ..seed_ehs import REGULATOR_DAYS
from ..seed_erp import name_of, who
from . import ehs_decisions
from .checks import draft_models, measure, plural, register_check

KEY = "ehs"
TITLE = "EHS"
LINE = "Environment, health and safety: safety incident reports, witness statements and reports to the regulator."

MARKS = ("in time", "late", "reportable", "not reportable", "cannot tell", "filed", "due", "overdue", "recorded", "missing")
OVERDUE = "for the safety manager, a regulator report overdue"
UNTOLD = "for the safety manager, cannot tell: days lost not recorded"
DUE = "for the safety manager, a regulator report to file by its due date"
INCOMPLETE = "for the safety manager, report incomplete"
COMPLETE = "for the safety manager, report complete"
PROPOSALS = (OVERDUE, UNTOLD, DUE, INCOMPLETE, COMPLETE)


def review_of(d: dict, x: dict, today: str) -> dict:
    rows = []
    minutes = minutes_between(x["occurred_at"], x["reported_at"])
    hours, rest = divmod(minutes, 60)
    took = plural(hours, "hour") + (f" {plural(rest, 'minute')}" if rest else "")
    in_time = minutes <= 24 * 60
    rows.append(measure("reported", "SI-1", "in time" if in_time else "late",
                        f"Happened {long_time(x['occurred_at'])}, reported {long_time(x['reported_at'])} by "
                        f"{who(d, x['reported_by'])}: {took} after, {'within' if in_time else 'more than'} 24 hours"
                        f"{' (exactly 24 hours is in time)' if minutes == 24 * 60 else ''}.", x["id"], minutes=minutes))

    if x["kind"] == "dangerous occurrence":
        standing, s = "reportable", "A dangerous occurrence, which is reportable."
    elif x["kind"] == "near miss":
        standing, s = "not reportable", "A near miss, which is not reportable."
    elif x["days_lost"] is None:
        standing, s = "cannot tell", (f"An injury to {who(d, x['injured_person'])} with no days lost recorded, so whether it "
                                      f"is reportable cannot be told.")
    elif x["days_lost"] > 7:
        standing, s = "reportable", (f"An injury to {who(d, x['injured_person'])} with {plural(x['days_lost'], 'day')} lost, "
                                     f"more than 7: reportable.")
    else:
        standing, s = "not reportable", (f"An injury to {who(d, x['injured_person'])} with {plural(x['days_lost'], 'day')} "
                                         f"lost, not more than 7: not reportable.")
    rows.append(measure("reportable to the regulator", "SI-2", standing, s, x["id"], kind=x["kind"], days_lost=x["days_lost"]))

    if standing == "reportable":
        due = (date.fromisoformat(x["occurred_at"][:10]) + timedelta(days=REGULATOR_DAYS)).isoformat()
        filed = x["regulator_report"]
        late = max(0, days_between(due, filed["filed_on"] if filed else today))
        late_words = f", so {plural(late, 'day')} late" if late else ""
        if filed:
            st, s = "filed", (f"Reported to the regulator on {long_date(filed['filed_on'])} ({filed['id']}), due by "
                              f"{long_date(due)}{late_words}.")
        elif today <= due:
            st, s = "due", (f"No report to the regulator is on file; it is due by {long_date(due)}, "
                            f"{plural(days_between(today, due), 'day')} after the company date.")
        else:
            st, s = "overdue", (f"No report to the regulator is on file; it was due by {long_date(due)}, "
                                f"{plural(days_between(due, today), 'day')} before the company date.")
        rows.append(measure("regulator report", "SI-3", st, s, x["id"], due=due, filed=bool(filed),
                            days_past_due=late))

    if x["kind"] != "near miss":
        if x["statements"]:
            s = "Witness statements on file: " + "; ".join(
                f"{w['id']} by {who(d, w['by'])}, taken {long_date(w['taken_on'])}" for w in x["statements"]) + "."
        else:
            s = f"No witness statement is on file for this {x['kind']}."
        rows.append(measure("witness statements", "SI-4", "recorded" if x["statements"] else "missing", s, x["id"],
                            count=len(x["statements"])))

    if x["immediate_actions"]:
        rows.append(measure("immediate actions", "SI-5", "recorded", f"Recorded: \"{x['immediate_actions']}\"", x["id"],
                            recorded=True))
    else:
        rows.append(measure("immediate actions", "SI-5", "missing", "No immediate action is recorded on the report.",
                            x["id"], recorded=False))

    marks = [r["standing"] for r in rows]
    if "overdue" in marks:
        proposal = OVERDUE
    elif "cannot tell" in marks:
        proposal = UNTOLD
    elif "due" in marks:
        proposal = DUE
    elif "late" in marks or "missing" in marks:
        proposal = INCOMPLETE
    else:
        proposal = COMPLETE
    return {
        "headline": (f"{x['id']}: {x['kind']} on {x['line_id']} {name_of(d, x['line_id'])}, {x['title']}, happened "
                     f"{long_time(x['occurred_at'])}; the account as reported: \"{x['account']}\""),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The safety manager {who(d, 'EMP-411')} decides what is reported to the regulator and when.",
    }


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The environment, health and safety system of the simulated manufacturer. It holds the safety incident reports "
        "with their kind (injury, dangerous occurrence, near miss), the times they happened and were reported, the days "
        "lost, the immediate actions, the witness statements and any report made to the regulator. For a report one read "
        "gives its review with every rule worked out under added_by_the_company. The save is a draft. A change is "
        "made in the name of the safety manager, who records a report filed with the regulator and the days lost after an "
        "injury. Nothing here sends a report to the regulator, classifies an incident or closes a report."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/si-rules", "get_si_rules", "Get the incident rules SI-1 to SI-6",
         "Read the rules of a safety incident report review, SI-1 to SI-6, each with its id, title and words. It judges no "
         "report.")
    def get_si_rules():
        return listing(list(d().get("ehs_si_rules", {}).values()), sentence="The incident rules are SI-1 to SI-6.")

    @reg(app, "get", "/incidents", "list_safety_incidents", "List the safety incident reports",
         "List the safety incident reports as held: id, kind, line_id, occurred_at, reported_at, title, injured_person, "
         "days_lost (empty when not recorded), immediate_actions, account, reported_by, statements, regulator_report, "
         "status and, once the safety manager has recorded days lost, days_lost_records. Saved reviews are not "
         "listed. It reads only.")
    def list_safety_incidents():
        items = [{k: v for k, v in x.items() if k != "review_drafts"} for x in d().get("ehs_incidents", {}).values()]
        return listing(items, sentence=f"{plural(len(items), 'report')}.")

    models = draft_models(
        "IncidentReview", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows: reported; reportable to the regulator; regulator report (when reportable); "
                   "witness statements (not for a near miss); immediate actions.",
        rule_example="SI-2", source_help="The record the fact comes from, by id: the incident report.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the safety manager. May be left empty.")
    register_check(
        app, ctx, path="incidents/{id}", param="incident_id", param_help="The incident report's id, for example SIR-2101.",
        kind="safety incident report", holder="EHS system", lookup=lambda x: d().get("ehs_incidents", {}).get(x),
        whole=lambda x: review_of(d(), x, today()), draft_field="review_drafts", draft_label="incident_reviews",
        draft_path="reviews", models=models,
        get_op=("get_safety_incident", "Get one safety incident report as held",
                "Read one safety incident report as held: id, kind (injury, dangerous occurrence, near miss), line_id, "
                "occurred_at, reported_at, title, injured_person, days_lost (empty when not recorded), immediate_actions, "
                "account, reported_by, statements, regulator_report (empty when none is on file, otherwise its id, "
                "filed_on, by whom it was filed and recorded and on which day it was recorded), status and, once the safety "
                "manager has recorded days lost, days_lost_records (each figure with the one before it, by whom and on which "
                "day). Nothing is worked out here. Saved reviews are not part of this read: drafts_on_file only counts them. "
                "An id the EHS system does not hold answers 404 with the id written out."),
        case_op=("get_incident_review", "Get one safety incident report with its review worked out",
                 "Read one safety incident report whole, in one call. First the report as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: whether it was reported within 24 hours (SI-1; "
                 "exactly 24 hours is in time), whether it is reportable to the regulator (SI-2; more than 7 days lost; "
                 "exactly 7 is not), the regulator's report against its due date 15 days after the incident when reportable "
                 "(SI-3), the witness statements for an injury or a dangerous occurrence (SI-4) and the immediate actions "
                 "(SI-5), each with the rule, a standing, a sentence, a source and the facts; standing_by_row; "
                 "proposal_the_rules_give; and the sentence on who decides. An id the EHS system does not hold answers 404 "
                 "with the id written out."),
        list_op=("list_incident_reviews", "List the reviews saved on an incident report",
                 "Read every review saved on one safety incident report, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_incident_review", "Save an incident review for the safety manager (draft)",
                 "Save the review of one safety incident report: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an "
                 "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
                 "kept. It changes nothing else: nothing is filed with the regulator and the report stays as it was. Refused "
                 "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="Nothing was filed with the regulator and the report is as it was.")
    ehs_decisions.register(app, ctx, review_of)
    return app

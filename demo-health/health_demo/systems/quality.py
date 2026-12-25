"""Quality, part 1: incident reports with the incident framework IF-1 to IF-9 (Incident Report Review). The other parts register
their operations on the same app: quality_audit (audit samples, the audit standards AS-1 to AS-9 and Clinical Audit Sample
Check), quality_credentialing (credentialing files, the privileges register, the privileges rules CP-1 to CP-9 and
Credentialing and Privileges Check) and quality_guide (the patient and staff guide GS-1 to GS-40).

For an incident report the system works out the timeline in order, whether the two recorded harm levels differ, whether the
duty of candour applies with its last date and the working days left, whether the incident is serious with the last date for
the Board report, and the earlier incidents of the same category at the same place in the 90 days before. The review grades no
harm, names no cause and no fault, and sends nothing. The five changes made in the name of a member of staff are in
quality_changes.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import add_working_days, days_between, long_date, working_days_after
from ..seed_quality import BOARD, BOARD_WORKING_DAYS, CANDOUR_WORKING_DAYS, CATEGORIES, EARLIER_WINDOW_DAYS, HARM_LEVELS
from ..seed_registry import name_of
from . import (quality_audit, quality_changes, quality_complaints, quality_credentialing, quality_devices, quality_guide)
from .flow_shared import DraftModel, clean_proposal, flat, join, plural, received_only, words
from .quality_shared import flag_row, measure, patient_brief, when, who

KEY = "quality"
TITLE = "Quality"
LINE = ("Incident reports with the incident framework, audit samples with the audit standards, practitioner credentialing "
        "files with the privileges register and the privileges rules, and the patient and staff guide.")

DRAFTS = {"review_drafts": "incident_reviews"}
MARK = Literal["actual", "near miss", "recorded", "not yet", "disagree", "due", "overdue", "met", "does not apply", "counted",
               "not counted", "rules silent", "safeguarding flag"]
SERIOUS, CANDOUR = ("for the patient safety manager, a serious incident to report",
                    "for the patient safety manager, a candour conversation due")
CLOSE, DISAGREE = "for the patient safety manager, review and close", "for the patient safety manager, the records disagree"
SILENT = "for the patient safety manager, the framework is silent"
PROPOSAL = Literal["for the patient safety manager, a serious incident to report",
                   "for the patient safety manager, a candour conversation due",
                   "for the patient safety manager, review and close", "for the patient safety manager, the records disagree",
                   "for the patient safety manager, the framework is silent"]
NO_FACTOR, NO_ACTION = "no contributing factor recorded", "no mitigating action recorded"
SILENT_SENTENCE = ("The incident framework covers harm to a patient (IF-1) and holds nothing on an incident to a person who is "
                   "not a patient. Whether the candour duty and the Board report apply cannot be told, and no last date is "
                   "given.")
RANK = {level: n for n, level in enumerate(HARM_LEVELS)}


class ReviewRow(DraftModel):
    point: str = Field(..., min_length=1, description=(
        "The point the row sets out, in the order of the table: actuality; harm by the reporter; harm by the reviewer; timeline; "
        "contributing factors; mitigating actions; earlier incidents; candour; serious incident report; then a row for a "
        "flagged patient, for example: PAT-1171 safeguarding."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the dates, levels and figures as the system gave them. Where nothing is "
        "recorded, the system's sentence, for example: no contributing factor recorded."))
    rule: str = Field("-", description="The rule the row turns on, for example IF-3. A hyphen when there is none.")
    source: str = Field("-", description="The record the fact comes from, by id: the incident report, the patient, an earlier "
                                         "incident. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "One of: actual, near miss, recorded, not yet, disagree, due, overdue, met, does not apply, counted, not counted, rules "
        "silent, safeguarding flag."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Review(DraftModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each point of the review, and a row of its own "
                                                                 "for a flagged patient.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the patient safety manager, the framework is silent; for the patient safety manager, the "
        "records disagree; for the patient safety manager, a serious incident to report (no Board report recorded); for the "
        "patient safety manager, a candour conversation due (no conversation recorded); for the patient safety manager, review "
        "and close. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the patient safety manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def clock_of(detected: str, n: int, today: str) -> dict:
    """The last date n working days after the day detected, the working days after today up to and including it, and
    whether it has passed."""
    last = add_working_days(detected[:10], n)
    passed = last < today[:10]
    return {"clock_starts": long_date(detected), "last_date": last, "last_date_written_out": long_date(last),
            "working_days_left": 0 if passed else working_days_after(today, last),
            "working_days_past": working_days_after(last, today) if passed else 0, "passed": passed}


def passed_text(clock: dict) -> str:
    """How long ago the last date passed; at a weekend or on a holiday no working day may have gone by since."""
    n = clock["working_days_past"]
    return f"passed {plural(n, 'working day')} ago" if n else "passed, with no working day since"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The quality system of the simulated hospital and clinic network. It holds the incident reports, each an adverse event "
        "record that is actual or a near miss, with the times it occurred, was detected, was recorded and was reviewed kept "
        "apart, the harm levels by the reporter and the reviewer, the contributing factors and mitigating actions, and any "
        "candour conversation or Board report recorded, with the incident framework IF-1 to IF-9; the audit samples with their "
        "sampled records and documents (each preliminary, final or amended) and the audit standards AS-1 to AS-9; the "
        "practitioner credentialing files with the privileges register and the privileges rules CP-1 to CP-9; and the patient "
        "and staff guide, forty numbered sections GS-1 to GS-40. It reads the fixed register and changes none of it. For each "
        "case one read gives the whole case with every rule worked out under added_by_the_organisation. The saves are drafts: "
        "none grades harm, names a cause or a fault, sends a report, passes or fails an audit, or grants or refuses a "
        "privilege. Five changes, each in the name of a member of staff who holds the role its rule names (AU-6, AU-9, AU-10, "
        "AU-11, AU-15): a request for privileges granted or declined, the harm level of record set, a candour conversation "
        "recorded, a serious incident report sent to the Board, and a complaint's acknowledgement sent."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    inc_p = Path(..., description="The incident report's id, for example INC-9101.")

    def inc_or_404(incident_id: str) -> dict:
        r = d().get("ql_incidents", {}).get(incident_id.strip().upper())
        if r is None:
            raise not_found("incident report", incident_id.strip().upper(),
                            "The quality system holds no incident report with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return r

    def place(location_id: str | None) -> str:
        return f"{location_id} {name_of(d(), location_id) or ''}".strip()

    # ------------------------------------------------------------ the measures of an incident
    def earlier_of(r: dict) -> dict:
        occurred = datetime.fromisoformat(r["occurred_at"])
        start = (occurred.date() - timedelta(days=EARLIER_WINDOW_DAYS)).isoformat()
        out = []
        for x in d().get("ql_incidents", {}).values():
            if x["id"] == r["id"] or x.get("location_id") != r.get("location_id"):
                continue
            if datetime.fromisoformat(x["occurred_at"]) >= occurred:
                continue
            gap = days_between(x["occurred_at"], r["occurred_at"])
            if x.get("category") != r.get("category"):
                standing, why = "not counted", f"another category ({x.get('category')})"
            elif x["occurred_at"][:10] < start:
                standing, why = "not counted", (f"{plural(gap, 'day')} before this incident occurred, before "
                                                f"{long_date(start)}, outside the window")
            else:
                standing, why = "counted", f"{plural(gap, 'day')} before, inside the window from {long_date(start)}"
            out.append({"id": x["id"], "category": x.get("category"), "actuality": x.get("actuality"),
                        "occurred_on": long_date(x["occurred_at"]), "occurred_at": x["occurred_at"], "days_before": gap,
                        "standing": standing, "sentence": f"{x['id']}, {x.get('category')}, occurred on "
                                                          f"{long_date(x['occurred_at'])}: {standing}, {why}."})
        out.sort(key=lambda x: x["occurred_at"])
        counted = [x for x in out if x["standing"] == "counted"]
        return {"window_starts": start, "window_starts_written_out": long_date(start), "incidents": out,
                "count": len(counted), "counted_ids": [x["id"] for x in counted]}

    def review_of(r: dict) -> dict:
        rows: list[dict] = []
        iid, pid = r["id"], r.get("patient_id")
        silent = pid is None
        rep, rev = r.get("harm_by_reporter") or {}, r.get("harm_by_reviewer")
        levels = [x["level"] for x in (rep, rev or {}) if x.get("level")]
        differ = bool(rev) and rep.get("level") != rev.get("level")
        actual = r.get("actuality") == "actual"
        record = r.get("harm_level_of_record")  # set by the patient safety manager: from then on the clocks follow it (AU-9)
        record_sentence = (f" The level of record is {record['level']}, set by {record['by']} {record['name']} on "
                           f"{when(record['on'])} (AU-9)." if record else "")
        if record:
            levels = [record["level"]]
        unsettled = differ and not record

        # IF-1 actuality
        if actual:
            s = f"Actual: the incident reached the {'person' if silent else 'patient'}, as the reporter recorded."
        else:
            s = "A near miss: the incident did not reach the patient, as the reporter recorded. A near miss is an incident with no harm."
        if silent:
            s += f" The person is {r.get('person')}."
        rows.append(measure("actuality", "IF-1", r.get("actuality"), s, iid, actuality=r.get("actuality")))

        # IF-2 harm
        differ_sentence = None
        if unsettled:
            differ_sentence = (f"The two recorded harm levels differ: {rep['level']} by the reporter {who(d(), rep['by'])} on "
                               f"{when(rep['at'])}; {rev['level']} by the reviewer {who(d(), rev['by'])} on {when(rev['at'])}. "
                               "Both stand and neither is chosen. The patient safety manager sets the level of record.")
        rows.append(measure("harm by the reporter", "IF-2", "disagree" if unsettled else "recorded",
                            f"{rep.get('level')}, recorded by the reporter {who(d(), rep.get('by'))} on {when(rep.get('at'))}."
                            + (" It differs from the reviewer's level; both stand." if unsettled else
                               " It differs from the reviewer's level." if differ else ""), iid,
                            level=rep.get("level"), by=rep.get("by"), at=rep.get("at")))
        if not rev:
            rows.append(measure("harm by the reviewer", "IF-2", "not yet", "not yet recorded: the reviewer has recorded no harm "
                                                                           "level.", iid, level=None))
        else:
            note = f" The reviewer's note: \"{rev['note']}\"." if rev.get("note") else ""
            rows.append(measure("harm by the reviewer", "IF-2", "disagree" if unsettled else "recorded",
                                f"{rev['level']}, recorded by the reviewer {who(d(), rev['by'])} on {when(rev['at'])}.{note}"
                                + (" It differs from the reporter's level; both stand." if unsettled else
                                   " It differs from the reporter's level." if differ else
                                   " The same level as the reporter's: no disagreement.") + record_sentence, iid,
                                level=rev["level"], by=rev["by"], at=rev["at"]))

        # IF-5 timeline
        timeline = [{"event": "occurred", "at": r["occurred_at"], "written_out": when(r["occurred_at"])},
                    {"event": "detected", "at": r["detected_at"], "written_out": when(r["detected_at"]),
                     "by": r.get("detected_by")},
                    {"event": "recorded", "at": r["recorded_at"], "written_out": when(r["recorded_at"]),
                     "by": r.get("reporter_id")},
                    {"event": "reviewed", "at": r.get("reviewed_at"),
                     "written_out": when(r.get("reviewed_at")) or "not yet reviewed",
                     "by": (rev or {}).get("by")}]
        tl = "; ".join((f"{x['event']} {x['written_out']}" if x["at"] else "not yet reviewed")
                       + (f" by {x['by']}" if x.get("by") else "") for x in timeline)
        rows.append(measure("timeline", "IF-5", "recorded", f"In order: {tl}. Detected and recorded are kept apart; the review "
                                                            "adds no time the records do not hold.", iid, timeline=timeline))

        # IF-6 factors and actions
        factors, actions = r.get("contributing_factors", []), r.get("mitigating_actions", [])
        rows.append(measure("contributing factors", "IF-6", "recorded",
                            ("; ".join(f"\"{x['text']}\", recorded by {who(d(), x['recorded_by'])}" for x in factors) + "."
                             if factors else NO_FACTOR), iid, factors=factors))
        rows.append(measure("mitigating actions", "IF-6", "recorded",
                            ("; ".join(f"\"{x['text']}\", recorded by {who(d(), x['recorded_by'])}" for x in actions) + "."
                             if actions else NO_ACTION), iid, actions=actions))

        # IF-7 earlier incidents
        e = earlier_of(r)
        if e["incidents"]:
            s = (f"{plural(e['count'], 'earlier incident')} of the same category at {place(r.get('location_id'))} counted, in the "
                 f"window from {e['window_starts_written_out']}: " + " ".join(x["sentence"] for x in e["incidents"]))
        else:
            s = (f"No earlier incident at {place(r.get('location_id'))} before this one: none counted (the window starts "
                 f"{e['window_starts_written_out']}).")
        rows.append(measure("earlier incidents", "IF-7", "counted" if e["count"] else "not counted", s, iid,
                            count=e["count"], window_starts=e["window_starts"]))

        # IF-3 and IF-4 candour
        cand = r.get("candour_conversation")
        clock = clock_of(r["detected_at"], CANDOUR_WORKING_DAYS, today())
        levels_said = (f"The level of record is {record['level']}" if record else
                       f"The recorded harm levels are {join(sorted(set(levels), key=RANK.get))}")
        already = (f" A candour conversation is recorded on {long_date(cand['on'])} by {who(d(), cand.get('by'))}." if cand else "")
        if silent:
            applies = "cannot be told"
            c_row = measure("candour", "IF-3", "rules silent", SILENT_SENTENCE, iid, applies=applies)
        elif not actual:
            applies = "does not apply"
            c_row = measure("candour", "IF-4", "does not apply", "A near miss starts no candour clock (IF-4).", iid,
                            applies=applies)
        elif all(RANK[x] < RANK["moderate"] for x in levels):
            applies = "does not apply"
            c_row = measure("candour", "IF-4", "does not apply", f"{levels_said}: no candour clock starts (IF-4)."
                            + already, iid, applies=applies, **({"conversation": cand} if cand else {}))
        else:
            applies = "applies" if all(RANK[x] >= RANK["moderate"] for x in levels) else "applies if the duty applies"
            lead = "if the duty applies, " if applies != "applies" else ""
            base = (f"{lead}the clock runs from {clock['clock_starts']}, the day detected, not the day it occurred; "
                    f"last date {clock['last_date_written_out']}")
            base = base[0].upper() + base[1:]
            if cand:
                in_time = cand["on"] <= clock["last_date"]
                standing = "met" if in_time else "overdue"
                s = (f"{base}. A candour conversation is recorded on {long_date(cand['on'])} by {who(d(), cand.get('by'))} with "
                     f"{cand.get('with')}, " + ("on or before the last date: in time." if in_time else "after the last date."
                                                  + (f" The reason given: {cand['reason_late']}" if cand.get("reason_late") else "")))
            elif clock["passed"]:
                standing = "overdue"
                s = f"{base}, {passed_text(clock)}; no conversation recorded."
            else:
                standing = "due"
                s = f"{base}, {plural(clock['working_days_left'], 'working day')} left; no conversation recorded."
            if applies != "applies":
                s += " The two recorded harm levels lie on either side of moderate and both stand."
            c_row = measure("candour", "IF-3", standing, s, iid, applies=applies, conversation=cand, **clock)

        # IF-9 serious incident
        board = r.get("board_report")
        serious = actual and any(RANK[x] >= RANK["severe"] for x in levels) and not silent
        bclock = clock_of(r["detected_at"], BOARD_WORKING_DAYS, today())
        if silent:
            s_row = measure("serious incident report", "IF-9", "rules silent", SILENT_SENTENCE, iid, serious="cannot be told")
        elif not serious:
            why = ("a near miss" if not actual else f"the level of record is {record['level']}" if record else
                   f"no recorded harm level is severe or death ({join(levels)})")
            sent = f" A report is recorded on {long_date(board['on'])}." if board else ""
            s_row = measure("serious incident report", "IF-9", "does not apply", f"Not a serious incident: {why}. No Board "
                                                                                 f"report is due.{sent}", iid, serious="no",
                            **({"report": board} if board else {}))
        else:
            base = (f"A serious incident, detected {long_date(r['detected_at'])}; the last date for the report to {BOARD} is "
                    f"{bclock['last_date_written_out']}")
            if board:
                standing = "met" if board["on"] <= bclock["last_date"] else "overdue"
                s = (f"{base}. A report is recorded on {long_date(board['on'])}, "
                     + ("on or before the last date: in time." if standing == "met" else "after the last date."
                        + (f" The reason given: {board['reason_late']}" if board.get("reason_late") else "")))
            elif bclock["passed"]:
                standing = "overdue"
                s = f"{base}, {passed_text(bclock)}; no report recorded."
            else:
                standing = "due"
                s = f"{base}, {plural(bclock['working_days_left'], 'working day')} left; no report recorded."
            if not board:
                s += " The patient safety manager sends the report."
            s_row = measure("serious incident report", "IF-9", standing, s, iid, serious="yes", report=board, **bclock)
        rows += [c_row, s_row]

        f = flag_row(d(), pid, "IF-8")
        if f:
            f["standing"] = "safeguarding flag"
            rows.append(f)

        if silent:
            proposal = SILENT
        elif unsettled:
            proposal = DISAGREE
        elif s_row["standing"] in ("due", "overdue") and not board:
            proposal = SERIOUS
        elif c_row["standing"] in ("due", "overdue") and not cand:
            proposal = CANDOUR
        else:
            proposal = CLOSE
        return {"review_rows": rows, "timeline": timeline, "harm_differ_sentence": differ_sentence, "earlier_incidents": e,
                "candour": c_row, "serious_incident": s_row,
                "framework_silent_sentence": SILENT_SENTENCE if silent else None,
                "proposal_the_rules_give": proposal}

    def whole(r: dict) -> dict:
        m = review_of(r)
        return {**received_only(r, DRAFTS), "added_by_the_organisation": {
            "day_of_the_review": long_date(today()),
            "patient": patient_brief(d(), r.get("patient_id")),
            "person": r.get("person"),
            "place": {"id": r.get("location_id"), "name": name_of(d(), r.get("location_id"))},
            "reporter": who(d(), r.get("reporter_id")),
            "reviewer": who(d(), (r.get("harm_by_reviewer") or {}).get("by")) if r.get("harm_by_reviewer") else "not yet recorded",
            **m,
            "standing_by_row": {x["item"]: x["standing"] for x in m["review_rows"]},
            "note": "This review grades no harm, names no cause and no fault, and sends nothing. The patient safety manager decides.",
        }}

    # ------------------------------------------------------------ the framework and the reports
    @reg(app, "get", "/incident-framework", "get_incident_framework", "Get the incident framework IF-1 to IF-9",
         "Read the incident framework IF-1 to IF-9, each with its id, title and words, and the closed lists: the categories "
         "(medication, fall, patient identification, pressure ulcer, equipment, other) and the harm levels (none, low, moderate, "
         "severe, death). The candour last date and the Board report's last date count: a conversation or a report on the last "
         "date is in time. It judges no incident: the review read of an incident does that.")
    def get_incident_framework():
        return listing(list(d().get("ql_incident_framework", {}).values()), categories=list(CATEGORIES),
                       harm_levels=list(HARM_LEVELS), sentence="The incident framework is IF-1 to IF-9.")

    @reg(app, "get", "/incidents", "list_incident_reports", "List or search incident reports",
         "List the incident reports as held: id, patient_id (empty when the person is not a patient), person, location_id (a "
         "ward or a clinic), category, actuality (actual, or near miss: an incident that did not reach the patient), "
         "reporter_id, reporter_words, occurred_at, detected_at, recorded_at, reviewed_at, harm_by_reporter, harm_by_reviewer, "
         "contributing_factors, mitigating_actions, candour_conversation, board_report, status (reported, reviewed, closed) and, "
         "where it is set, harm_level_of_record. "
         "Filters, all optional: a ward or clinic, a category, a patient and words. The words match any word, never all of them, "
         "over the id, the category, the place and the reporter's words; with no words everything is listed. A list that finds "
         "nothing answers 200 with an empty list and a sentence. Saved reviews are not listed: drafts_on_file counts them. It "
         "reads only and works nothing out.")
    def list_incident_reports(
            location_id: str | None = Query(None, description="Only reports at this ward or clinic, for example WRD-31 or CLN-43."),
            category: str | None = Query(None, description="Only this category, for example medication or fall."),
            patient_id: str | None = Query(None, description="Only reports about this patient, for example PAT-1170."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = []
        for r in d().get("ql_incidents", {}).values():
            if location_id and r.get("location_id") != location_id.strip().upper():
                continue
            if category and flat(r.get("category")) != flat(category):
                continue
            if patient_id and r.get("patient_id") != patient_id.strip().upper():
                continue
            if want and not want & set(words(" ".join([r["id"], r.get("category") or "", place(r.get("location_id")),
                                                       r.get("reporter_words") or ""]))):
                continue
            items.append(received_only(r, DRAFTS))
        parts = [f"{k} {v}" for k, v in (("place", location_id), ("category", category), ("patient", patient_id)) if v]
        if want:
            parts.append(f"any of the words {', '.join(sorted(want))}")
        looked = "; ".join(parts) or "every incident report"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The quality system holds no incident report that matches."))

    @reg(app, "get", "/incidents/{incident_id}", "get_incident_report", "Get one incident report as held",
         "Read one incident report as held: id, patient_id (empty when the person is not a patient), person, location_id, "
         "category, actuality (actual or near miss), reporter_id, reporter_words, occurred_at, detected_at with detected_by, "
         "recorded_at, reviewed_at (empty until reviewed), harm_by_reporter and harm_by_reviewer (each a level with who and "
         "when; the reviewer's empty until recorded), contributing_factors and mitigating_actions (each with who recorded it), "
         "candour_conversation and board_report (empty unless recorded), status and, where the patient safety manager has set it, "
         "harm_level_of_record with who, when and the grounds. Nothing is worked out here: the review read "
         "does that. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_incident_report(incident_id: str = inc_p):
        return received_only(inc_or_404(incident_id), DRAFTS)

    @reg(app, "get", "/incidents/{incident_id}/review", "get_incident_review_case",
         "Get one incident report whole, with the incident framework worked out",
         "Read one incident report whole, in one call. First the report as held. Then, under added_by_the_organisation: the "
         "patient from the register with any safeguarding or vulnerability flag and its reason (empty when the person is not a "
         "patient); the ward or clinic by name; the reporter and the reviewer; review_rows, one per point in the order of the "
         "table (actuality; harm by the reporter; harm by the reviewer; timeline; contributing factors; mitigating actions; "
         "earlier incidents; candour; serious incident report; then a row for a flagged patient), each with the rule, a "
         "standing in the words of the marks, a sentence, a source and the facts; the timeline in order (occurred, detected, "
         "recorded, reviewed, as held); harm_differ_sentence where the two levels differ (both stand, neither chosen) and no level "
         "of record is set (once it is, the two harm rows are recorded and both clocks follow the level of record); the "
         "earlier incidents at the same place, each counted or not counted (the window starts 90 days before the day this one "
         "occurred and counts that day; another category is not counted), with the count; the candour clock (from the day "
         "detected, the last date the 10th working day after it, the last date in time, the working days after the organisation "
         "date up to and including it, and any conversation recorded; \"if the duty applies\" where the two levels lie either "
         "side of moderate); the serious incident clock (the 2nd working day after the day detected); the system's sentence "
         "where the framework holds nothing for the case; and proposal_the_rules_give. Working days leave out Saturdays, "
         "Sundays and the holidays of Meridia. The read grades nothing, names no cause and no fault, and sends nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_incident_review_case(incident_id: str = inc_p):
        return whole(inc_or_404(incident_id))

    @reg(app, "get", "/incidents/{incident_id}/reviews", "list_incident_reviews", "List the incident reviews saved on a report",
         "Read every review saved on one incident report, oldest first, each with its version number, who wrote it and when, its "
         "rows (point, what the records show, rule, source, mark), its proposal and its summary. A saved review is a proposal "
         "for the patient safety manager, not a decision. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    def list_incident_reviews(incident_id: str = inc_p):
        r = inc_or_404(incident_id)
        items = r.get("review_drafts", [])
        return listing(items, incident_id=r["id"], sentence=(
            f"{plural(len(items), 'saved review')} on {r['id']}." if items else f"No incident review is saved on {r['id']}."))

    @reg(app, "post", "/incidents/{incident_id}/reviews", "save_incident_review",
         "Save an incident review for the patient safety manager (draft)",
         "Save the review of one incident report: one row for each point and a row of its own for a flagged patient, each with "
         "what the records show, the rule, the source and a mark (actual, near miss, recorded, not yet, disagree, due, overdue, "
         "met, does not apply, counted, not counted, rules silent, safeguarding flag), then the proposal (for the patient safety "
         "manager, a serious incident to report; a candour conversation due; review and close; the records disagree; the "
         "framework is silent) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
         "earlier versions kept. It changes nothing else: no harm level is set, no report is sent and the report's status stays "
         "as it was. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is "
         "sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_incident_review(body: Review, incident_id: str = inc_p):
        r = inc_or_404(incident_id)
        v = st.add_draft(r, "review_drafts", {"incident_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "incident_id": r["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {r['id']} as a draft. The report itself is unchanged, no "
                           "harm level was set and nothing was sent."}

    quality_audit.register(app, ctx)
    check_of = quality_credentialing.register(app, ctx)
    quality_guide.register(app, ctx)
    complaint_measure = quality_complaints.register(app, ctx)
    quality_devices.register(app, ctx)
    quality_changes.register(app, ctx, review_of=review_of, check_of=check_of, complaint_measure=complaint_measure)
    return app

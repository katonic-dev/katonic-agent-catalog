"""Cases, the complaints register: one calendar year of complaints read as the parts of the yearly performance and
learning report, and the report drafts saved on it. Registered on the cases app by cases.build.

For a year the system counts the complaints received at stage 1 and taken to stage 2, the share answered within the
complaint rules' working days (CH-1 and CH-2) against the target, the outcomes, the complaints by service (a count under
5 is not shown, so that no resident can be identified), the ombudsman's decisions and the changes services recorded. A
complaint whose answer is dated before it was received is set apart, and neither date is chosen. The authority's year has
not ended, so its counts are not final. Counts only: no resident and no officer is named. Nothing here publishes a report.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_cases_complaints import STAGE_1_DAYS, STAGE_2_DAYS, TARGET_PERCENT
from ..seed_common import long_date
from .case_files import case_file_operations, draft_body, drafts_left_out, part
from .review_shared import plural

FIELD = "report_drafts"
SMALL = 5
STANDINGS = ("on file", "on target", "below target", "records disagree", "not final", "to check")
PROPOSALS = ("for the complaints manager, the records disagree: settle them before the report goes to the committee",
             "for the complaints manager, the year has not ended: the counts are not final",
             "for the complaints manager, complaints have no outcome recorded: record them before the report is final",
             "for the complaints manager, the report is ready to check before it goes to the committee")

ReportDraft = draft_body(
    "ComplaintsAnnualReportDraft",
    part_words="The year; Stage 1 answers (CH-1); Stage 2 answers (CH-2); Outcomes; By service; The ombudsman; Changes "
               "made; and, where they are, Records that disagree.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); the year has not ended "
                   "(any part is not final); complaints with no outcome (any part is to check); otherwise ready to check."))


def _pct(n: int, of: int) -> int:
    return round(100 * n / of) if of else 0


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def lookup(ident: str):
        return d().get("cs_complaint_years", {}).get(ident.strip())

    def whole(y: dict) -> dict:
        year, complaints = y["year"], y["complaints"]
        first, last = f"{year}-01-01", f"{year}-12-31"
        ended = last < today()
        entered = lambda c: c["stage_1_dates_entered"] or {}  # noqa: E731
        bad = [c for c in complaints if entered(c).get("answered_on", "9") < entered(c).get("received_on", "0")]
        good = [c for c in complaints if c not in bad]
        escalated = [c for c in complaints if c["stage_2_days"] is not None]
        parts = []

        if ended:
            text = (f"{long_date(first)} to {long_date(last)}: {plural(len(complaints), 'complaint')} received at stage 1, "
                    f"{len(escalated)} taken to stage 2.")
        else:
            text = (f"{long_date(first)} to {long_date(last)}: the year has not ended, so the counts to {long_date(today())} "
                    f"are not final. {plural(len(complaints), 'complaint')} received at stage 1 so far, {len(escalated)} "
                    "taken to stage 2.")
        parts.append(part("The year", text, f"the complaints register, {year}", "on file" if ended else "not final"))

        within = sum(1 for c in good if c["stage_1_days"] is not None and c["stage_1_days"] <= STAGE_1_DAYS)
        pct = _pct(within, len(good))
        text = (f"{within} of {len(good)} answered within {STAGE_1_DAYS} working days (CH-1), {pct}%; the target is "
                f"{TARGET_PERCENT}%." + (f" {plural(len(bad), 'complaint')} with dates that disagree {'is' if len(bad) == 1 else 'are'} "
                                         "left out of this count." if bad else ""))
        parts.append(part("Stage 1 answers (CH-1)", text, "CH-1", "on target" if pct >= TARGET_PERCENT else "below target"))

        if escalated:
            within2 = sum(1 for c in escalated if c["stage_2_days"] <= STAGE_2_DAYS)
            pct2 = _pct(within2, len(escalated))
            text = (f"{within2} of {len(escalated)} answered within {STAGE_2_DAYS} working days (CH-2), {pct2}%; the target "
                    f"is {TARGET_PERCENT}%.")
            standing = "on target" if pct2 >= TARGET_PERCENT else "below target"
        else:
            text, standing = "No complaint was taken to stage 2.", "on file"
        parts.append(part("Stage 2 answers (CH-2)", text, "CH-2", standing))

        counts = {k: sum(1 for c in complaints if c["outcome"] == k)
                  for k in ("upheld", "partly upheld", "not upheld", "withdrawn")}
        none = [c["id"] for c in complaints if not c["outcome"]]
        text = ", ".join(f"{k.capitalize() if i == 0 else k} {v}" for i, (k, v) in enumerate(counts.items())) + "."
        if none:
            text += f" {plural(len(none), 'complaint')} closed with no outcome recorded: {', '.join(none)}."
        parts.append(part("Outcomes", text, "the complaints register", "to check" if none else "on file"))

        groups = sorted({c["service_group"] for c in complaints})
        said = []
        for g in groups:
            n = sum(1 for c in complaints if c["service_group"] == g)
            said.append(f"{g} {n}" if n >= SMALL else f"{g} fewer than {SMALL}")
        text = ", ".join(said) + "."
        if any(sum(1 for c in complaints if c["service_group"] == g) < SMALL for g in groups):
            text += f" A count under {SMALL} is not shown, so that no resident can be identified."
        parts.append(part("By service", text, "the complaints register", "on file"))

        omb = y["ombudsman"]
        if omb:
            text = f"{plural(len(omb), 'decision')}: " + "; ".join(
                f"{o['id']} on {o['complaint']}, {o['decision']}" + (f", the remedy {o['remedy']}" if o["remedy"] else "")
                for o in omb) + "."
        else:
            text = "The ombudsman made no decision on the year's complaints."
        parts.append(part("The ombudsman", text, ", ".join(o["id"] for o in omb) or "-", "on file"))

        changed = [c for c in complaints if c["change_recorded"]]
        if changed:
            by = sorted({c["service_group"] for c in changed})
            text = (f"{plural(len(changed), 'upheld or partly upheld complaint')} led to a change the service recorded: "
                    + ", ".join(f"{g} {sum(1 for c in changed if c['service_group'] == g)}" for g in by) + ".")
        else:
            text = "No service recorded a change from the year's complaints."
        parts.append(part("Changes made", text, "the complaints register", "on file"))

        if bad:
            text = "; ".join(f"{c['id']}: the dates entered by hand put the answer on "
                             f"{long_date(entered(c)['answered_on'])}, before it was received on "
                             f"{long_date(entered(c)['received_on'])}" for c in bad) + ". Neither date is chosen."
            parts.append(part("Records that disagree", text, ", ".join(c["id"] for c in bad), "records disagree"))

        settle = [p for p in parts if p["standing"] in ("records disagree", "not final", "to check")]
        return {"id": y["id"], "year": year, "drafts_on_file": drafts_left_out(y, FIELD, "report drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": f"The complaints of {year}, for the yearly performance and learning report.",
                    "for_whom": "the complaints manager",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} parts, nothing to settle."),
                }}

    case_file_operations(
        app, st, base="/complaint-years", param="year", example="2025", noun="year of the complaints register",
        system="case system", lookup=lookup, whole=whole, field=FIELD, body=ReportDraft,
        read_op="get_complaints_year_report", read_summary="Get one year of complaints as the parts of the yearly report",
        read_description=(
            "Read one calendar year of the complaints register (the authority's year or one of the three before it) "
            "whole, in one call, as the parts of the yearly performance and learning report. Counts only: no resident and "
            "no officer is named. Under added_by_the_authority: case_line; for_whom; parts, each with part, sentence, "
            "source and standing (on file, on target, below target, records disagree, not final, to check): the year with "
            "the complaints received and taken to stage 2 (not final while the year has not ended); stage 1 answers within "
            "10 working days (CH-1) and stage 2 answers within 20 (CH-2), each against the target of 90%; the outcomes, "
            "with any complaint closed with no outcome recorded; the complaints by service, a count under 5 not shown; the "
            "ombudsman's decisions; the changes services recorded; and, where there are any, complaints answered before "
            "the day they were received, which are left out of the stage 1 count. Then a sentence. The read publishes "
            "nothing. Saved report drafts are not part of this read: drafts_on_file only counts them. A year the register "
            "does not hold answers 404 with the year written out."),
        list_op="list_complaints_report_drafts", list_summary="List the report drafts saved on a year of complaints",
        save_op="save_complaints_report_draft",
        save_summary="Save the yearly complaints report of a year for the complaints manager (draft)",
        save_description=(
            "Save the yearly report of one year: one row for each part, each with what the records show, the source and "
            "the standing (on file, on target, below target, records disagree, not final, to check), then the proposal "
            "(for the complaints manager: the records disagree, settle them before the report goes to the committee; the "
            "year has not ended, the counts are not final; complaints have no outcome recorded, record them before the "
            "report is final; or the report is ready to check before it goes to the committee) and an optional summary. "
            "This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It "
            "publishes nothing and changes no complaint. Refused with 422, and nothing saved, when a standing or the "
            "proposal is not one of the words above or no row is sent. A year the register does not hold answers 404 and "
            "nothing is saved."),
        draft_noun="report draft", unchanged="No complaint is changed and nothing is published.")

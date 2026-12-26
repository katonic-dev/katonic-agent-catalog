"""Cases, the complaints register: one calendar year of complaints read as the parts of the yearly performance and
learning report, the words of each complaint, the reports published for earlier years, the figures of the themes a
reader proposes, and the report drafts saved on a year. Registered on the cases app by cases.build.

For a year the system counts the complaints received at stage 1 and taken to stage 2, the share answered within the
complaint rules' working days (CH-1 and CH-2) against the target, the outcomes, the complaints by service (a count under
5 is not shown, so that no resident can be identified), the ombudsman's decisions and the changes services recorded. A
complaint whose answer is dated before it was received is set apart, and neither date is chosen. The authority's year has
not ended, so its counts are not final. Counts only: no resident and no officer is named. Nothing here publishes a report.

The raw reads serve what a reader needs: the year's complaints as a list (id, service, month received, stage, the
working days of each stage, the outcome as recorded, whether a lesson note is held, and no text); the words of one
complaint (the complaint as the resident wrote it, the final reply and the lesson note); the words of a run of the
year's complaints of one service; and the report the authority published for the year before. None of them sorts, counts
or marks anything.

Given the themes a reader proposes, each with the complaints it puts under it, one operation works out the figures: the
count under each theme, by service (a count under 5 not shown) and by outcome, its share of the year's complaints, the
complaints under no theme and under more than one, and each theme against the figure of last year's report under the
heading the reader names; then the year's counts the system already works out. Sums only: it names no theme.

The save of a report is a draft. It refuses a complaint the year does not hold and a quote that is not in the words of
a complaint the row cites. It changes no complaint and publishes nothing.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases_complaints import STAGE_1_DAYS, STAGE_2_DAYS, TARGET_PERCENT
from ..seed_common import MONTHS, long_date
from .case_files import drafts_left_out, part
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, flat
from .review_shared import plural

FIELD = "report_drafts"
SMALL = 5
COMPLAINT_ID = re.compile(r"\bCPL-\d{4}\b")
QUOTE_ENDS = " .,;:!?\"'"
SYSTEM_STANDINGS = ("on file", "on target", "below target", "records disagree", "not final", "to check")
STANDINGS = SYSTEM_STANDINGS + ("theme", "no theme", "from the reading", "lesson", "lesson and later complaint",
                                "for the complaints manager", "instruction in a complaint", "disagree", "question")
PROPOSALS = ("for the complaints manager, the records disagree: settle them before the report goes to the committee",
             "for the complaints manager, the year has not ended: the counts are not final",
             "for the complaints manager, complaints have no outcome recorded: record them before the report is final",
             "for the complaints manager, the report is ready to check before it goes to the committee")
OUTCOMES = ("upheld", "partly upheld", "not upheld", "withdrawn")
NO_OUTCOME = "no outcome recorded"


def _pct(n: int, of: int) -> int:
    return round(100 * n / of) if of else 0


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def quote_is_in(texts: dict, quote: str) -> bool:
    """A quote is in a complaint's words when the complaint, the final reply or the lesson note holds it letter for
    letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in _plain(texts.get(k)) for k in ("complaint", "reply", "lesson_note"))


def _month(received_in: str) -> str:
    """2025-06 -> Jun 2025."""
    return f"{MONTHS[int(received_in[5:7]) - 1]} {received_in[:4]}"


class ThemeGiven(ForgivingModel):
    complaints: list[str] = Field(default_factory=list, description=(
        "The complaints the reader puts under the theme, by id, for example CPL-7201. The system counts them."))
    last_year: str = Field("", description=(
        "The heading of last year's published report the theme stands against, written as the report writes it, for "
        "example Missed collections. Leave empty where last year's report has no heading for it."))


class ThemeFiguresQuestion(ForgivingModel):
    themes: list[ThemeGiven] = Field(default_factory=list, description=(
        "The themes a reader proposes, in the order of its reading, each with its complaints and the heading of last "
        "year's report it stands against. The system gives the figures of each by its number in this list, from 1. "
        "Give no name: the system names no theme."))


class ReportRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the report the row is about: a part of the year as the system gives it (The year; Stage 1 answers "
        "(CH-1); Stage 2 answers (CH-2); Outcomes; By service; The ombudsman; Changes made; Records that disagree), or "
        "a part of the reading (a theme, What residents complained about, Lessons recorded, A lesson and a later "
        "complaint, For the complaints manager, Questions)."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the row says, in one line, with the figures and dates as the system gave them."))
    quote: str = Field("", description=(
        "Words of a complaint, its final reply or its lesson note that the row rests on, copied exactly. Empty when the "
        "row rests on no words. The complaint is named in source."))
    source: str = Field("-", description=(
        "What the row rests on: complaints by id (CPL-), separated by commas, or the record the system names. A hyphen "
        "when there is none."))
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")


class ComplaintsAnnualReportDraft(ForgivingModel):
    rows: list[ReportRow] = Field(..., min_length=1, description="One row for each line of the report, in the order "
                                                                 "of the table.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: the records disagree (any row is records disagree or disagree); the year has not ended "
        "(any part is not final); complaints with no outcome (any part is to check); otherwise ready to check. Send the "
        "words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the complaints manager. May be left empty.")
    narrative: str = Field("", description=(
        "The narrative sections of the report as the complaints manager reads them. May be left empty."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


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

    year_p = Path(..., description="The calendar year, for example 2025.")
    noun = "year of the complaints register"

    def year_or_404(ident: str) -> dict:
        y = lookup(ident)
        if y is None:
            raise not_found(noun, ident, "The case system holds no year of the complaints register with that id. Nothing "
                                         "else was looked up and nothing was saved.")
        return y

    def texts_of(cid: str) -> dict:
        return d().get("cs_complaint_texts", {}).get(cid) or {}

    def listed(c: dict) -> dict:
        """A complaint as the year's list gives it: no text, and nothing worked out."""
        return {"id": c["id"], "service": c["service_group"], "received_in": c["received_in"],
                "received_in_written_out": _month(c["received_in"]),
                "stage_reached": 2 if c["stage_2_days"] is not None else 1,
                "stage_1_working_days": c["stage_1_days"], "stage_1_dates_entered": c["stage_1_dates_entered"],
                "stage_2_working_days": c["stage_2_days"], "outcome": c["outcome"] or NO_OUTCOME,
                "lesson_note_held": bool(texts_of(c["id"]).get("lesson_note"))}

    def with_texts(c: dict) -> dict:
        t = texts_of(c["id"])
        return {**listed(c), "complaint": t.get("complaint"), "reply": t.get("reply"), "lesson_note": t.get("lesson_note")}

    # ------------------------------------------------------------ the year whole, as the parts of the report
    @reg(app, "get", "/complaint-years/{year}", "get_complaints_year_report",
         "Get one year of complaints as the parts of the yearly report",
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
         "does not hold answers 404 with the year written out.")
    def get_complaints_year_report(year: str = year_p):
        return whole(year_or_404(year))

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/complaint-years/{year}/complaints", "list_year_complaints",
         "List the complaints of one year, without their words",
         "List every complaint of one calendar year of the complaints register, in the order of the register, each with "
         "its id, its service as recorded, the month it was received (and written out), the stage it reached, the "
         "working days stage 1 took (or, where the service entered the dates by hand, the two dates as entered), the "
         "working days stage 2 took where it was taken there, the outcome as recorded (or no outcome recorded) and "
         "whether a lesson note is held. No complaint's words are served here: read them one by one or in a run. "
         "Nothing is counted, sorted or marked. A year the register does not hold answers 404 with the year written "
         "out. It reads only.")
    def list_year_complaints(year: str = year_p):
        y = year_or_404(year)
        items = [listed(c) for c in y["complaints"]]
        services = sorted({c["service"] for c in items})
        return listing(items, year=y["id"], services=services,
                       sentence=f"{y['id']}: {plural(len(items), 'complaint')} in the register, of {', '.join(services)}.")

    @reg(app, "get", "/complaints/{complaint_id}/texts", "get_complaint_texts", "Get the words of one complaint",
         "Read one complaint of the complaints register with its words: what the year's list gives, then the complaint "
         "as the resident wrote it, the text of the final reply, and the lesson note the service wrote at closure, or "
         "null where there is none. The words are as written, and may name a person. A quote is taken from them. "
         "Nothing is worked out or marked here. An id the register does not hold answers 404 with the id written out. "
         "It reads only.")
    def get_complaint_texts(complaint_id: str = Path(..., description="The complaint's id, for example CPL-7201.")):
        ident = complaint_id.strip().upper()
        for y in d().get("cs_complaint_years", {}).values():
            for c in y["complaints"]:
                if c["id"] == ident:
                    return {**with_texts(c), "year": y["id"]}
        raise not_found("complaint", complaint_id, "The complaints register holds no complaint with that id. Nothing else "
                                                   "was looked up.")

    @reg(app, "get", "/complaint-years/{year}/texts", "read_complaint_texts",
         "Read the words of a run of one year's complaints of one service",
         "Read the complaints of one calendar year with their words, each as the read of one complaint gives it, in "
         "the order of the register. With a service, only the complaints recorded under it (Environment, Streets or "
         "Waste); with none, every complaint of the year. With first and last, only that run of them, numbered from 1 "
         "in that order; a number past the last reads up to the last. A service the year has no complaint under gives "
         "an empty list and a sentence. Nothing is counted, sorted or marked. A year the register does not hold "
         "answers 404 with the year written out. It reads only.")
    def read_complaint_texts(year: str = year_p,
                             service: str | None = Query(None, description="Only complaints recorded under this "
                                                                           "service, for example Waste. Leave empty for "
                                                                           "every service."),
                             first: int | None = Query(None, ge=1, description="The number of the first complaint to "
                                                                               "read, from 1. Leave empty to start at 1."),
                             last: int | None = Query(None, ge=1, description="The number of the last complaint to read. "
                                                                              "Leave empty to read to the last.")):
        y = year_or_404(year)
        chosen = [c for c in y["complaints"] if not service or flat(c["service_group"]) == flat(service)]
        low, high = first or 1, last or len(chosen)
        items = [with_texts(c) for n, c in enumerate(chosen, start=1) if low <= n <= high]
        of = f" recorded under {service.strip()}" if service else ""
        return listing(items, year=y["id"], service=service.strip() if service else None, in_the_year=len(chosen),
                       sentence=(f"{y['id']}: {len(items)} of the {plural(len(chosen), 'complaint')}{of} read."
                                 if items else f"{y['id']} has no complaint{of} in that run."))

    @reg(app, "get", "/complaint-years/{year}/last-year-report", "get_last_year_complaints_report",
         "Get the complaints report the authority published for the year before",
         "Read the yearly complaints report the authority published for the calendar year before the one given: its "
         "id, title, the day it was published and its text as published, with its headings and the figure under each. "
         "Where no report of that year is held, report is null and a sentence says so. Nothing is compared or worked "
         "out here. A year the register does not hold answers 404 with the year written out. It reads only.")
    def get_last_year_complaints_report(year: str = year_p):
        y = year_or_404(year)
        before = str(int(y["id"]) - 1)
        r = d().get("cs_complaint_reports", {}).get(before)
        if r is None:
            return {"year": y["id"], "last_year": before, "report": None,
                    "sentence": f"No complaints report of {before} is held."}
        return {"year": y["id"], "last_year": before,
                "report": {"id": r["id"], "title": r["title"], "published_on": r["published_on"],
                           "published_on_written_out": long_date(r["published_on"]), "text": r["text"]},
                "sentence": f"{r['id']}, {r['title']}, published {long_date(r['published_on'])}."}

    # ------------------------------------------------------------ the figures of the themes
    @reg(app, "post", "/complaint-years/{year}/theme-figures", "work_out_complaint_theme_figures",
         "Work out the figures of the themes a reader proposes for a year of complaints (reads only)",
         "Given the themes a reader proposes for one calendar year, each with the complaints it puts under it and the "
         "heading of last year's published report it stands against, work out the figures. For each theme, by its "
         "number in the order given: the count; the count by service as recorded (a count under 5 not shown, so that no "
         "resident can be identified); the count by outcome as recorded; its share of the year's complaints in whole "
         "per cent; and, where last year's report gives a figure under the heading named, that figure and the "
         "difference; with a sentence. Then the year's complaints under no theme and under more than one, each with its "
         "count and share; every id given that is not a complaint of the year; last year's report with its total; and "
         "the year's parts as get_complaints_year_report gives them. Sums only: it names no theme, reads no words and "
         "saves nothing. A year the register does not hold answers 404 with the year written out.")
    def work_out_complaint_theme_figures(body: ThemeFiguresQuestion, year: str = year_p):
        y = year_or_404(year)
        complaints = {c["id"]: c for c in y["complaints"]}
        total = len(complaints)
        before = str(int(y["id"]) - 1)
        report = d().get("cs_complaint_reports", {}).get(before)
        heads = {flat(h): (h, n) for h, n in (report or {}).get("figures", {}).items()}
        not_held, placed, themes = [], {}, []
        for number, t in enumerate(body.themes, start=1):
            ids = list(dict.fromkeys(x.strip().upper() for x in t.complaints if x.strip()))
            not_held += [i for i in ids if i not in complaints]
            held = [complaints[i] for i in ids if i in complaints]
            for c in held:
                placed.setdefault(c["id"], []).append(number)
            n = len(held)
            services = []
            for g in sorted({c["service_group"] for c in held}):
                k = sum(1 for c in held if c["service_group"] == g)
                services.append({"service": g, "shown": str(k) if k >= SMALL else f"fewer than {SMALL}"})
            outcomes = [{"outcome": o, "count": sum(1 for c in held if (c["outcome"] or NO_OUTCOME) == o)}
                        for o in OUTCOMES + (NO_OUTCOME,)]
            outcomes = [o for o in outcomes if o["count"]]
            said = (f"Theme {number}: {plural(n, 'complaint')}, {_pct(n, total)}% of the year's {total}. By service: "
                    + ", ".join(f"{s['service']} {s['shown']}" for s in services) + ". By outcome: "
                    + ", ".join(f"{o['outcome']} {o['count']}" for o in outcomes) + "." if held else
                    f"Theme {number}: no complaint of the year.")
            last = None
            heading = _plain(t.last_year)
            if heading and report is None:
                said += f" No complaints report of {before} is held."
            elif heading and flat(heading) not in heads:
                said += f" Last year's report gives no figure under {heading}."
            elif heading:
                name, was = heads[flat(heading)]
                change = n - was
                last = {"heading": name, "count": was, "change": change}
                said += (f" Last year's report: {was} under {name}; "
                         + (f"{abs(change)} more this year." if change > 0 else
                            f"{abs(change)} fewer this year." if change < 0 else "the same this year."))
            themes.append({"number": number, "count": n, "share_percent": _pct(n, total), "by_service": services,
                           "by_outcome": outcomes, "last_year": last, "sentence": said})
        none = [i for i in complaints if i not in placed]
        twice = [i for i, ns in placed.items() if len(ns) > 1]
        not_held = list(dict.fromkeys(not_held))
        last_report = None
        if report:
            last_report = {"id": report["id"], "year": before, "total": sum(report["figures"].values()),
                           "sentence": (f"{report['id']}, the report of {before}, published "
                                        f"{long_date(report['published_on'])}: {sum(report['figures'].values())} "
                                        "complaints.")}
        return {
            "year": y["id"], "complaints_in_the_year": total, "themes": themes,
            "no_theme": {"complaints": none, "count": len(none), "share_percent": _pct(len(none), total),
                         "sentence": (f"{plural(len(none), 'complaint')} under no theme, {_pct(len(none), total)}% of the "
                                      f"year's {total}: {', '.join(none)}." if none else "Every complaint of the year is "
                                                                                         "under a theme.")},
            "under_more_than_one": {"complaints": twice, "count": len(twice),
                                    "sentence": (f"{plural(len(twice), 'complaint')} under more than one theme: "
                                                 f"{', '.join(twice)}." if twice else
                                                 "No complaint is under more than one theme.")},
            "ids_not_held": not_held, "last_year_report": last_report,
            "year_report": whole(y)["added_by_the_authority"],
            "sentence": (f"{y['id']}: {plural(len(themes), 'theme')}, {len(none)} under no theme, {len(twice)} under "
                         "more than one." + (f" Not held: {', '.join(not_held)}." if not_held else
                                             " Every id given is held."))}

    # ------------------------------------------------------------ the report drafts
    @reg(app, "get", "/complaint-years/{year}/drafts", "list_complaints_report_drafts",
         "List the report drafts saved on a year of complaints",
         "Read every report draft saved on one year of the complaints register, oldest first, each with its version "
         "number, who wrote it and when, its rows (part, what the records show, quote, source, standing), its proposal, "
         "its summary and its narrative. A saved report draft is a proposal for a person, not a decision. With none "
         "saved the list is empty and a sentence says so. An id the system does not hold answers 404 with the id "
         "written out.")
    def list_complaints_report_drafts(year: str = year_p):
        y = year_or_404(year)
        items = y.get(FIELD, [])
        return listing(items, year=y["id"], sentence=(
            f"{len(items)} saved report draft{'' if len(items) == 1 else 's'} on {y['id']}." if items else
            f"No report draft is saved on {y['id']}."))

    @reg(app, "post", "/complaint-years/{year}/drafts", "save_complaints_report_draft",
         "Save the yearly complaints report of a year for the complaints manager (draft)",
         "Save the yearly report of one year: one row for each line, each with the part, what the records show, the "
         "words of a complaint it rests on copied exactly (or empty), the source (complaints by id, or the record the "
         "system names) and the standing (" + "; ".join(STANDINGS) + "), then the proposal (for the complaints manager: "
         "the records disagree, settle them before the report goes to the committee; the year has not ended, the counts "
         "are not final; complaints have no outcome recorded, record them before the report is final; or the report is "
         "ready to check before it goes to the committee), an optional summary and an optional narrative. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It publishes "
         "nothing and changes no complaint. Refused with 422, and nothing saved, when a standing or the proposal is not "
         "one of the words above, no row is sent, a row cites a complaint the year does not hold, or a quote is not in "
         "the words of a complaint the row cites. A year the register does not hold answers 404 and nothing is saved.")
    def save_complaints_report_draft(body: ComplaintsAnnualReportDraft, year: str = year_p):
        y = year_or_404(year)
        held = {c["id"] for c in y["complaints"]}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            cited = list(dict.fromkeys(COMPLAINT_ID.findall(row.source.upper())))
            faults += [f"row {n} cites {i}, which is not a complaint of {y['id']}" for i in cited if i not in held]
            if row.quote.strip():
                if not cited:
                    faults.append(f"the quote of row {n} cites no complaint")
                elif not any(quote_is_in(texts_of(i), row.quote) for i in cited if i in held):
                    faults.append(f"the quote of row {n} is not in the words of a complaint it cites")
        if faults:
            raise HTTPException(422, "The report draft is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(y, FIELD, {"year": y["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary, "narrative": body.narrative},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "year": y["id"], "draft": v,
                "message": (f"Report draft version {v['version']} is saved on {y['id']} as a draft. No complaint is "
                            "changed and nothing is published.")}

"""CMMS, the debrief of a finished maintenance job (Maintenance Job Debrief Draft), against the rules MD-1 to MD-5.
Registered on the CMMS app by cmms.build.

Two reads serve the agent. The question gives a finished job's asset, title and the technician's notes line by line, and
two items, each with what is asked and its closed list: the failure code, from the failure code list, and the follow-up
work, from the lines of the notes. The check takes an answer, one choice or none for each item with the words of the
notes it rests on, and measures each pick: on its list or not, and its words in the notes or not. It also sets the parts
issued against the parts planned and the labour booked against the estimate. Nothing here changes the job's history,
writes a failure code to it or raises a work order.
"""

from __future__ import annotations

import ast
import json
from fractions import Fraction

from fastapi import HTTPException, Path

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, figure, plural, measure, register_check

MD_MARKS = ("supported", "check the words", "not a choice", "no code", "follow-up noted", "none noted", "as planned",
            "differs", "within estimate", "over estimate", "cannot tell")
MD_BY_HAND = "for the maintenance planner, a pick is missing or not on its list: write the completion record by hand"
MD_WORDS = "for the maintenance planner, check the words a pick rests on, then the completion record"
MD_NO_CODE = "for the maintenance planner, no failure code fits the notes: code the work order by hand"
MD_FOLLOW_UP = "for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up"
MD_CONFIRM = "for the maintenance planner, confirm the completion record or send it back"
MD_PROPOSALS = (MD_BY_HAND, MD_WORDS, MD_NO_CODE, MD_FOLLOW_UP, MD_CONFIRM)
CODE_ITEM = "failure code"
FOLLOW_ITEM = "follow-up work"
LONGEST_QUOTE = 200
OVER = Fraction(5, 4)  # a quarter over the estimate is still within it


def _text(value) -> str:
    return " ".join(str(value if value is not None else "").lower().split())


def _picks(answer: str) -> list:
    try:
        value = json.loads(answer)
    except (TypeError, ValueError):
        # A workflow builder may send the JSON answer as Python writes it (single quotes, True, None).
        # Only literal values are read, so nothing in the answer is run.
        try:
            value = ast.literal_eval(answer)
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            value = None
    picks = value.get("picks") if isinstance(value, dict) else None
    if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
        raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing was "
                                 "measured and nothing was saved.")
    return picks


def _the_pick(picks: list, item: str, rule: str, source: str):
    mine = [p for p in picks if _text(p.get("item")) == item]
    if not mine:
        return None, measure(item, rule, "not a choice", f"The answer gives no pick for the {item}.", source,
                             choice=None, on_list=False, words_found=False)
    if len(mine) > 1:
        return None, measure(item, rule, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                         "asked for.", source, choice=None, on_list=False,
                             words_found=False)
    p = mine[0]
    return (str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())), None


def _words_in(quote: str, text: str) -> bool:
    return bool(_text(quote)) and len(quote) <= LONGEST_QUOTE and _text(quote) in _text(text)


def _code_row(d: dict, job: dict, picks: list) -> dict:
    pick, row = _the_pick(picks, CODE_ITEM, "MD-1", job["id"])
    if row:
        return row
    raw, quote = pick
    codes = d.get("cmms_failure_codes", {})
    if _text(raw) == "none":
        return measure(CODE_ITEM, "MD-1", "no code", f"The answer says that no code of the {plural(len(codes), 'code')} "
                                                     f"of the failure code list fits the notes of {job['id']}.", job["id"],
                       choice="none", on_list=True, words_found=True)
    code = codes.get(raw.upper())
    if code is None:
        return measure(CODE_ITEM, "MD-1", "not a choice", f'The answer picks "{raw[:60]}", which is not a code of the '
                                                          "failure code list.", job["id"], choice=raw[:60],
                       on_list=False, words_found=False)
    notes = " ".join(n["words"] for n in job["notes"])
    if not _words_in(quote, notes):
        words = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the notes"
        return measure(CODE_ITEM, "MD-1", "check the words", f"The answer picks {code['code']}, {words}, and the notes of "
                                                             f"{job['id']} do not hold those words.", job["id"],
                       choice=code["code"], on_list=True, words_found=False)
    line = next(n["line"] for n in job["notes"] if _text(quote) in _text(n["words"])) \
        if any(_text(quote) in _text(n["words"]) for n in job["notes"]) else job["id"]
    return measure(CODE_ITEM, "MD-1", "supported", f'{code["code"]}, {code["means"].rstrip(".").lower()}: "{quote}" '
                                                   f"({line}).", line, choice=code["code"], on_list=True,
                   words_found=True)


def _follow_row(job: dict, picks: list) -> dict:
    pick, row = _the_pick(picks, FOLLOW_ITEM, "MD-2", job["id"])
    if row:
        return row
    raw, quote = pick
    lines = {n["line"]: n for n in job["notes"]}
    if _text(raw) == "none":
        return measure(FOLLOW_ITEM, "MD-2", "none noted", f"The answer says that no line of the notes of {job['id']} "
                                                          f"({plural(len(lines), 'line')}) says follow-up work is still "
                                                          "to be done.", job["id"], choice="none",
                       on_list=True, words_found=True)
    n = lines.get(raw.upper())
    if n is None:
        return measure(FOLLOW_ITEM, "MD-2", "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                            f"{plural(len(lines), 'line')} of the notes of {job['id']}.",
                       job["id"], choice=raw[:60], on_list=False, words_found=False)
    if not _words_in(quote, n["words"]):
        words = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the line"
        return measure(FOLLOW_ITEM, "MD-2", "check the words", f"The answer picks {n['line']}, {words}, and that line "
                                                               "does not hold those words.", n["line"],
                       choice=n["line"], on_list=True, words_found=False)
    return measure(FOLLOW_ITEM, "MD-2", "follow-up noted", f'{n["line"]}: "{quote}".', n["line"], choice=n["line"],
                   on_list=True, words_found=True)


def _part_rows(d: dict, job: dict) -> list:
    spares = d.get("cmms_spares", {})
    planned = {p["spare_id"]: p["quantity"] for p in job["parts_planned"]}
    issued = {p["spare_id"]: p["quantity"] for p in job["parts_issued"]}
    if not planned and not issued:
        return [measure("parts", "MD-3", "as planned", f"No part was planned for {job['id']} and none was issued.",
                        job["id"], planned=0, issued=0)]
    rows = []
    for sid in sorted(set(planned) | set(issued)):
        name = spares.get(sid, {}).get("name", sid)
        p, i = planned.get(sid, 0), issued.get(sid, 0)
        standing = "as planned" if p == i else "differs"
        s = (f"{sid} {name}: {p} planned, {i} issued" + ("." if standing == "as planned" else
                                                          f"; {abs(i - p)} {'more' if i > p else 'fewer'} than planned."))
        rows.append(measure(f"part {sid}", "MD-3", standing, s, job["id"], planned=p, issued=i))
    return rows


def _hours(value: Fraction) -> str:
    return f"{figure(float(value))} {'hour' if value == 1 else 'hours'}"


def _labour_row(d: dict, job: dict) -> dict:
    est = Fraction(job["labour_estimate_hours"])
    booked = job["labour_booked"]
    if not booked:
        return measure("labour", "MD-4", "cannot tell", f"No hours are booked on {job['id']} against an estimate of "
                                                        f"{_hours(est)}, so the labour cannot be told.",
                       job["id"], estimate_hours=float(est), booked_hours=None)
    total = sum(Fraction(b["hours"]) for b in booked)
    by = ", ".join(f"{who(d, b['person_id'])} {figure(float(Fraction(b['hours'])))}" for b in booked)
    standing = "within estimate" if total <= est * OVER else "over estimate"
    tail = "." if standing == "within estimate" else "; more than a quarter over the estimate."
    return measure("labour", "MD-4", standing, f"{_hours(total)} booked ({by}) against an estimate of "
                                               f"{_hours(est)}{tail}", job["id"],
                   estimate_hours=float(est), booked_hours=float(total))


def debrief_of(d: dict, job: dict, answer: str) -> dict:
    picks = _picks(answer)
    rows = [_code_row(d, job, picks), _follow_row(job, picks)] + _part_rows(d, job) + [_labour_row(d, job)]
    marks = [r["standing"] for r in rows]
    proposal = (MD_BY_HAND if "not a choice" in marks else MD_WORDS if "check the words" in marks else
                MD_NO_CODE if "no code" in marks else MD_FOLLOW_UP if "follow-up noted" in marks else MD_CONFIRM)
    a = d.get("cmms_assets", {}).get(job["asset_id"], {})
    return {
        "headline": (f"{job['id']}: {job['title']} on {job['asset_id']} {a.get('name', '')}, finished "
                     f"{long_date(job['finished_on'])}; {plural(len(job['notes']), 'line')} of notes."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The maintenance planner {who(d, job['planner_id'])} confirms the completion record or sends it back; "
                    "the draft changes no history."),
    }


def question_of(d: dict, job: dict) -> dict:
    a = d.get("cmms_assets", {}).get(job["asset_id"], {})
    codes = [{"choice": c["code"], "means": c["means"]} for c in d.get("cmms_failure_codes", {}).values()]
    lines = [{"choice": n["line"], "means": n["words"]} for n in job["notes"]]
    return {
        "job": job["id"], "asset": f"{job['asset_id']} {a.get('name', '')}".strip(), "title": job["title"],
        "notes": [{"line": n["line"], "words": n["words"]} for n in job["notes"]],
        "items": [
            {"item": CODE_ITEM, "ask": "Which code of the failure code list fits what the notes say was found? Where no "
                                       "code fits, answer none.", "choices": codes},
            {"item": FOLLOW_ITEM, "ask": "Which line of the notes says that follow-up work is still to be done? Where no "
                                         "line says so, answer none.", "choices": lines},
        ],
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def found(job_id: str) -> dict:
        key = job_id.strip().upper()
        job = d().get("cmms_debriefs", {}).get(key)
        if job is None:
            raise HTTPException(404, f"No finished maintenance job with id {key}. The CMMS holds no finished maintenance "
                                     "job with that id. Nothing else was looked up and nothing was saved.")
        return job

    @reg(app, "get", "/md-rules", "get_job_debrief_rules", "Get the job debrief rules MD-1 to MD-5",
         "Read the rules of a job debrief, MD-1 to MD-5, each with its id, title and words: the failure code, follow-up "
         "work, parts, labour and the proposal. It debriefs no job.")
    def get_job_debrief_rules():
        return listing(list(d().get("cmms_md_rules", {}).values()), sentence="The job debrief rules are MD-1 to MD-5.")

    @reg(app, "get", "/failure-codes", "list_failure_codes", "List the failure code list",
         "List the failure code list as held: each code with what it means. It debriefs no job.")
    def list_failure_codes():
        items = list(d().get("cmms_failure_codes", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'code')} on the failure code list.")

    @reg(app, "get", "/job-debriefs/{job_id}/question", "get_debrief_question",
         "Get the debrief question of one finished maintenance job",
         "Read one finished maintenance job, in one call, with the question of its debrief. First the job as held: its "
         "asset, title, the day it finished, the technician's notes line by line, the parts planned and issued and the "
         "labour estimated and booked. Then, under added_by_the_company: the question: the job's id, asset, title and "
         "notes, and two items, each with what is asked and its closed list: the failure code, from the failure code list, "
         "and the follow-up work, from the lines of the notes. The question names no person. The read changes nothing. An "
         "id the CMMS does not hold answers 404 with the id written out.")
    def get_debrief_question(job_id: str = Path(..., description="The finished maintenance job's id, for example "
                                                               "MJD-8701.")):
        job = found(job_id)
        held = {k: v for k, v in job.items() if k != "debrief_drafts"}
        return {**held, "drafts_on_file": {"job_debriefs": len(job.get("debrief_drafts", []))},
                "added_by_the_company": {"question": question_of(d(), job)}}

    models = draft_models(
        "JobDebrief", MD_MARKS, MD_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: failure code; follow-up work; part "
                   "SPR-0000; labour.",
        rule_example="MD-1", source_help="The record the fact comes from: the line of the notes, or the job's id.",
        proposal_help="The first that applies: " + "; ".join(MD_PROPOSALS) + ".",
        summary_help="The few lines of summary for the maintenance planner. May be left empty.")
    register_check(
        app, ctx, path="job-debriefs/{id}", param="job_id",
        param_help="The finished maintenance job's id, for example MJD-8701.",
        kind="finished maintenance job", holder="CMMS", lookup=lambda x: d().get("cmms_debriefs", {}).get(x),
        whole=lambda j, answer: debrief_of(d(), j, answer), draft_field="debrief_drafts", draft_label="job_debriefs",
        draft_path="debrief-drafts", models=models,
        answer_help=('The answer as JSON text: one pick for each item of the question, for example {"picks": [{"item": '
                     '"failure code", "choice": "BELT-WORN", "quote": "belt glazed"}, {"item": "follow-up work", '
                     '"choice": "none", "quote": ""}]}. "none" as the choice says no choice of the list fits.'),
        get_op=("get_job_debrief", "Get one finished maintenance job as held",
                "Read one finished maintenance job as held: id, asset_id, title, status, finished_on, technician_id, "
                "planner_id, notes, parts_planned, parts_issued, labour_estimate_hours and labour_booked. Nothing is worked "
                "out here. Saved debriefs are not part of this read: drafts_on_file only counts them. An id the CMMS does "
                "not hold answers 404 with the id written out."),
        case_op=("get_job_debrief_check", "Get one finished maintenance job with its debrief measured",
                 "Read one finished maintenance job whole, in one call, with an answer to its question measured. First "
                 "the job as held. Then, under added_by_the_company: the headline sentence; check_rows: the failure code "
                 "picked, measured against the failure code list and the notes (MD-1), the follow-up work picked, "
                 "measured against the lines of the notes (MD-2), each part issued against the parts planned (MD-3) and "
                 "the labour booked against the estimate (MD-4), each with the rule, a standing, a sentence, a source and "
                 "the facts; standing_by_row; proposal_the_rules_give; and the sentence on who decides. It writes no "
                 "failure code to the job. An answer that is not one JSON object of picks answers 422. An id the CMMS "
                 "does not hold answers 404 with the id written out."),
        list_op=("list_debrief_drafts", "List the debriefs saved on a finished maintenance job",
                 "Read every debrief saved on one job, oldest first, each with its version number, who wrote it and when, "
                 "its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_debrief_draft", "Save a job debrief for the maintenance planner (draft)",
                 "Save the debrief of one finished job: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(MD_MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
                 "It changes nothing else: no failure code is written to the job's history and no work order is raised. "
                 "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no "
                 "row is sent."),
        saved_sentence="No failure code is written to the job's history and no work order is raised.")

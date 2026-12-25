"""Integrity, part 7: the cause map of an equipment failure against the failure cause rules EFC-1 to EFC-3 (Equipment
Failure Cause Draft).

Two reads serve the agent. The question gives a failure's own words and, for each possible cause of its failure mode as
the failure mode library gives them, what is asked and the closed list of the failure's records, each by its number with
its words. The cause map takes an answer, one record or none for each cause with the words of that record it rests on,
and measures each pick: one of the failure's records or not, and its words in that record or not. It also says whether
the same item failed in the same mode within 365 days before. Nothing here closes a failure, accepts a cause or changes
a record.
"""

from __future__ import annotations

import ast
import json

from fastapi import HTTPException, Path

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_integrity_failures import REPEAT_DAYS
from .shared import Check, measure, plural, received_only, register_check

NOT_A_CHOICE = "for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand"
CHECK_WORDS = "for the reliability engineer, check the words a cause rests on, then the cause map"
SILENT = "for the reliability engineer, the failure mode library is silent: map the causes by hand"
REPEAT = "for the reliability engineer, a repeat failure: check the cause map before accepting or rejecting it"
DEFAULT = "for the reliability engineer, check the cause map and accept or reject it"
MARKS = ("supported", "check the words", "not a choice", "no record", "first failure", "repeat failure", "rules silent")
NONE = "none"
LONGEST_QUOTE = 200


def _text(value) -> str:
    return " ".join(str(value if value is not None else "").lower().split())


def _parsed(answer: str) -> list:
    try:
        value = json.loads(answer)
    except (TypeError, ValueError, RecursionError):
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


def _cause_measure(r: dict, cause: str, picks: list) -> dict:
    records = {x["record"]: x for x in r["records"]}
    count = plural(len(records), "record")
    mine = [p for p in picks if _text(p.get("item")) == cause]
    if not mine:
        return measure(cause, "EFC-1", "not a choice", f"The answer gives no pick for {cause}.", r["id"])
    if len(mine) > 1:
        return measure(cause, "EFC-1", "not a choice", f"The answer gives {len(mine)} picks for {cause}, and one is asked "
                                                       "for.", r["id"])
    p = mine[0]
    raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
    if _text(raw) == NONE:
        return measure(cause, "EFC-1", "no record", f"The answer says that none of the {count} of {r['id']} shows "
                                                    f"{cause}.", r["id"])
    x = records.get(raw.upper())
    if x is None:
        return measure(cause, "EFC-1", "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {count} '
                                                       f"of {r['id']}.", r["id"])
    said = f"{x['record']}, {x['kind']} {x['source']} of {long_date(x['on'])}"
    if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(x["text"]):
        words = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the record"
        return measure(cause, "EFC-1", "check the words", f"The answer picks {said}, {words}, and that record does not "
                                                          "hold those words.", x["source"])
    return measure(cause, "EFC-1", "supported", f'{said}: "{quote}".', x["source"], record=x["record"], quote=quote)


def _repeat_measure(r: dict) -> dict:
    earlier = [x for x in r["records"] if x["kind"] == "earlier failure"
               and 0 < days_between(x["on"], r["failed_on"]) <= REPEAT_DAYS]
    if earlier:
        listed = "; ".join(f"{x['source']} of {long_date(x['on'])}, {days_between(x['on'], r['failed_on'])} days before"
                           for x in earlier)
        return measure("repeat", "EFC-2", "repeat failure", f"The {r['item']} failed in the same mode within "
                                                            f"{REPEAT_DAYS} days before: {listed}.",
                       "; ".join(x["source"] for x in earlier))
    return measure("repeat", "EFC-2", "first failure", f"No earlier failure of the {r['item']} in the same mode within "
                                                       f"{REPEAT_DAYS} days before.", r["id"])


def build(d: dict, r: dict, today: str, answer: str) -> dict:
    picks = _parsed(answer)
    mode = d["in_failure_modes"].get(r["failure_mode"])
    if mode is None:
        ms = [measure("causes", "EFC-3", "rules silent", f"The failure mode {r['failure_mode']} is not in the failure mode "
                                                         "library, so it gives no causes to map.", r["id"])]
    else:
        ms = [_cause_measure(r, c["cause"], picks) for c in mode["causes"]]
    ms.append(_repeat_measure(r))
    what = mode["title"] if mode else f"failure mode {r['failure_mode']}"
    headline = (f"{r['id']}: the {r['item']} failed on {long_date(r['failed_on'])}, {what}; "
                f"{plural(len(r['records']), 'record')} behind it.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="cause map", op="cause_map", records="in_failures", path="/failures/{failure_id}/cause-map",
    id_param="failure_id", id_example="EFR-2501", kind="failure", system_words="integrity system", marks=MARKS,
    proposals=((NOT_A_CHOICE, ("not a choice",)), (CHECK_WORDS, ("check the words",)), (SILENT, ("rules silent",)),
               (REPEAT, ("repeat failure",))), default=DEFAULT,
    unchanged="The failure is not closed, no cause is accepted and no record was changed.", build=build,
    case_description=("for each possible cause of the failure mode, the record picked for it measured: one of the "
                      "failure's records or not, and the words it rests on in that record or not; and whether the same "
                      "item failed in the same mode within 365 days before"),
    who="the reliability engineer", rules_words="the failure cause rules EFC-1 to EFC-3",
    answer_words=('The answer as JSON text: one pick for each possible cause, for example {"picks": [{"item": "dry '
                  'running", "choice": "R1", "quote": "Suction pressure fell to 0.4 bar"}]}. "none" as the choice says '
                  "no record shows that cause."))


def register(app, ctx) -> None:
    st = ctx.store

    def question_of(r: dict) -> dict:
        mode = st.data["in_failure_modes"].get(r["failure_mode"])
        choices = [{"choice": x["record"], "means": f"{x['kind']} {x['source']} of {long_date(x['on'])}: {x['text']}"}
                   for x in r["records"]]
        items = [{"item": c["cause"], "ask": f"Which record shows {c['cause']}: {c['means']}? Where no record shows it, "
                                             "answer none.", "choices": choices} for c in (mode or {}).get("causes", [])]
        q = {"failure": r["id"], "item": r["item"], "failure_mode": mode["title"] if mode else r["failure_mode"],
             "description": r["description"], "items": items}
        if mode is None:
            q["note"] = (f"The failure mode {r['failure_mode']} is not in the failure mode library, so there are no causes "
                         "to pick for.")
        return q

    @reg(app, "get", "/failure-rules", "get_failure_rules", "Get the failure cause rules EFC-1 to EFC-3",
         "Read the failure cause rules EFC-1 to EFC-3, each with its id, title and words. It maps no failure: the cause "
         "map read of a failure does that.")
    def get_failure_rules():
        return listing(list(st.data["in_failure_rules"].values()), sentence="The failure cause rules are EFC-1 to EFC-3.")

    @reg(app, "get", "/failure-modes", "list_failure_modes", "List the failure mode library",
         "List the failure mode library: each failure mode with its id, title, the class of equipment it is for and its "
         "possible causes, each with what it means. It maps no failure: the cause map read of a failure does that.")
    def list_failure_modes():
        return listing(list(st.data["in_failure_modes"].values()))

    @reg(app, "get", "/failures/{failure_id}/cause-question", "get_cause_map_question",
         "Get the cause question of one equipment failure",
         "Read one equipment failure, in one call, with the question of its cause map. First the failure as held: the "
         "item that failed, its failure mode, the day it failed, its own words and its records (corrective work orders, "
         "saved readings and earlier failures), each with its number, kind, source id, date and words. Then, under "
         "added_by_the_company: the day of the check and the question: the failure's id, item, failure mode and words, "
         "and one item for each possible cause of the failure mode as the failure mode library gives them, each with what "
         "is asked and the closed list of the failure's records by number, each with its words. A failure mode the "
         "library does not hold gives no items and a note that says so. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_cause_map_question(failure_id: str = Path(..., description="The failure's id, for example EFR-2501.")):
        key = failure_id.strip().upper()
        r = st.data["in_failures"].get(key)
        if r is None:
            raise HTTPException(404, f"No failure with id {key}. The integrity system holds no failure with that id. "
                                     "Nothing else was looked up and nothing was saved.")
        return {**received_only(r, CHECK.drafts_field, CHECK.drafts_label), "added_by_the_company": {
            "day_of_the_check": long_date(st.settings.energy_today.isoformat()), "question": question_of(r)}}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

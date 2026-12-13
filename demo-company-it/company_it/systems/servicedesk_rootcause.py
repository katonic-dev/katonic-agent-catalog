"""Service desk, the root cause part: the root cause rules IT-RC-1 to IT-RC-5 and the problem records whose root cause
analysis is still to be written.

Two reads serve Root Cause Analysis Draft. The question gives a problem record's own words and its timeline, numbered,
and asks for the trigger, the cause, the detection and the recovery, each to be picked as one timeline entry. The
review takes the model's answer, one entry or none for each part with the words of that entry it rests on, and measures
each pick: one of the record's entries or not, and its words in that entry or not. It works out whether the service was
restored within the resolution target of the incident's priority. Nothing here writes on the problem record, closes it
or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_register import named
from ..seed_servicedesk import TARGET_MINUTES, TARGETS
from ..seed_servicedesk_rootcause import SET
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "met", "missed")
PROPOSALS = ("for the problem manager, a pick is missing or not one of the timeline entries: write the analysis by hand",
             "for the problem manager, check the words a pick rests on, then the analysis",
             "for the problem manager, a part is not in the timeline: ask the engineer, or record it as not known",
             "for the problem manager, the service was restored past its target: say why in the analysis",
             "for the problem manager, check the analysis and decide what is done about the cause")
DRAFTS = {"analysis_drafts": "root_cause_analyses"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("trigger", "cause", "detection", "recovery")
RULE_OF = {"trigger": ("IT-RC-1", "Trigger", "what set it off"), "cause": ("IT-RC-2", "Cause", "why it went wrong"),
           "detection": ("IT-RC-3", "Detection", "how it was noticed"),
           "recovery": ("IT-RC-4", "Recovery", "what restored the service")}
ASKS = {
    "trigger": "Which timeline entry says what set the incident off: what was done or what happened just before it "
               "began? Where no entry says it, answer none.",
    "cause": "Which timeline entry says why it went wrong? An entry that says what will be looked at is not a cause. "
             "Where no entry says it, answer none.",
    "detection": "Which timeline entry says how the incident was noticed: who or what first reported it? Where no "
                 "entry says it, answer none.",
    "recovery": "Which timeline entry says what restored the service? Where no entry says it, answer none.",
}
TARGET_WORDS = {p: resolution for p, first, resolution, _ in TARGETS}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def problem_or_404(ident: str) -> dict:
        pid = ident.strip().upper()
        r = d().get(SET, {}).get(pid)
        if r is None:
            if pid in d().get("sd_problems", {}):
                raise conflict(f"{pid} is not a problem record whose root cause analysis is to be written. Nothing "
                               "was saved.")
            raise not_found("problem record", pid, "The service desk system holds no problem record with that id. "
                                                   "Nothing else was looked up and nothing was saved.")
        return r

    def question_of(r: dict) -> dict:
        entries = [{"choice": e["entry"], "means": e["text"]} for e in r["timeline"]]
        return {"problem_record": r["id"], "title": r["title"], "description": r["description"],
                "items": [{"item": i, "ask": ASKS[i], "choices": entries} for i in ITEMS]}

    def parsed(answer: str) -> list:
        try:
            value = json.loads(answer)
        except ValueError:
            # A workflow builder may send the JSON answer as Python writes it (single quotes, True, None).
            # Only literal values are read, so nothing in the answer is run.
            try:
                value = ast.literal_eval(answer)
            except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
                value = None
        picks = value.get("picks") if isinstance(value, dict) else None
        if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
            raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing "
                                     "was measured and nothing was saved.")
        return picks

    def pick_measure(r: dict, item: str, picks: list) -> dict:
        rule, title, words = RULE_OF[item]
        entries = {e["entry"]: e for e in r["timeline"]}
        count = plural(len(entries), "timeline entry", "timeline entries")
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for {words}.", r["id"])
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for {words}, and one is "
                                                        "asked for.", r["id"])
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {count} says {words}.", r["id"])
        entry = entries.get(raw.upper())
        if entry is None:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                        f"{count} of {r['id']}.", r["id"])
        when = long_time(entry["at"])
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(entry["text"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the entry"
            return measure(rule, title, "check the words", f"The answer picks {entry['entry']} of {when}, {said}, and "
                                                           "that entry does not hold those words.",
                           f"{r['id']} {entry['entry']}")
        return measure(rule, title, "proposed", f'{entry["entry"]} of {when}: "{quote}".',
                       f"{r['id']} {entry['entry']}", entry=entry["entry"], quote=quote)

    def restored_measure(r: dict) -> dict:
        p = r["priority"]
        used = minutes_between(r["began_at"], r["restored_at"])
        target = TARGET_MINUTES[p][1]

        def span(minutes: int) -> str:
            hours, rest = divmod(minutes, 60)
            if not hours:
                return plural(rest, "minute")
            return plural(hours, "hour") + (f" and {plural(rest, 'minute')}" if rest else "")

        if used <= target:
            return measure("IT-RC-5", "Restored within target", "met",
                           f"The service was restored after {span(used)}, within the resolution target of "
                           f"{TARGET_WORDS[p]} for {p}.", r["id"], minutes=used)
        return measure("IT-RC-5", "Restored within target", "missed",
                       f"The service was restored after {span(used)}, {span(used - target)} past the resolution "
                       f"target of {TARGET_WORDS[p]} for {p}.", r["id"], minutes=used)

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(r, item, picks) for item in ITEMS] + [restored_measure(r)]
        facts = [("title", r["title"]), ("priority of the incident", r["priority"]),
                 ("engineer", named(d(), r["engineer_id"])), ("began", long_time(r["began_at"])),
                 ("restored", long_time(r["restored_at"])), ("timeline entries", str(len(r["timeline"])))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system writes no analysis on the problem record and closes nothing: the problem manager "
                          "decides.")}

    @reg(app, "get", "/problem-records/root-cause-rules", "get_root_cause_rules", "Get the root cause rules",
         "Read the root cause rules IT-RC-1 to IT-RC-5, each with its id, title and words, and the resolution target "
         "of each priority. It judges no problem record.")
    def get_root_cause_rules():
        return listing(list(d().get("sd_rootcause_rules", {}).values()),
                       targets=d().get("sd_priority_matrix", {}).get("targets", []),
                       sentence="The root cause rules are IT-RC-1 to IT-RC-5.")

    pid_p = Path(..., description="The problem record's id, for example PBR-4391.")

    @reg(app, "get", "/problem-records/{problem_id}/root-cause-question", "get_root_cause_question",
         "Get the root cause question of one problem record",
         "Read one problem record whose root cause analysis is still to be written, in one call, with the question of "
         "its analysis. First the record as held: its title and description, the priority of its incident, when the "
         "incident began and when the service was restored, and its timeline, each entry with its number, time and "
         "words. Then, under added_by_the_company: the day of the review and the question: the record's id, title and "
         "description, and four items (trigger, cause, detection, recovery), each with what is asked and the closed "
         "list of the record's timeline entries by number, each with its words. The question names no person. The "
         "read changes nothing. A problem record with no analysis to write answers 409; an id the system does not "
         "hold answers 404 with the id written out.")
    def get_root_cause_question(problem_id: str = pid_p):
        r = problem_or_404(problem_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/problem-records/{problem_id}/root-cause-review", "get_root_cause_review",
         "Get one problem record with a root cause answer measured",
         "Read one problem record whole, in one call, with an answer to its root cause question measured. The answer "
         'is one JSON object, {"picks": [{"item": "cause", "choice": "T3", "quote": "words of that entry"}, ...]}, one '
         'pick for each of trigger, cause, detection and recovery; "none" as the choice says no entry says it. First '
         "the record as held. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(title, priority of the incident, engineer, began, restored, timeline entries); and measures, one for each "
         "root cause rule IT-RC-1 to IT-RC-5 in order, each with a standing in the words of the marks (proposed, check "
         "the words, not a choice, none fits, met, missed), a sentence, a source and the facts. A pick is proposed "
         "only when it is one of the record's timeline entries and its words stand in that entry. The time to restore "
         "counts every hour, from when the incident began. The read changes nothing. An answer that is not one JSON "
         "object with a list of picks answers 422. A problem record with no analysis to write answers 409; an id the "
         "system does not hold answers 404 with the id written out.")
    def get_root_cause_review(problem_id: str = pid_p,
                              answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                   '[{"item": "cause", "choice": "T3", "quote": "a '
                                                                   'format the server rejects"}]}.')):
        return whole(problem_or_404(problem_id), answer)

    draft_operations(app, st, path="/problem-records/{problem_id}/root-cause-analyses", id_name="problem_id",
                     id_example="PBR-4391", record_or_404=problem_or_404, field="analysis_drafts",
                     label="root_cause_analyses", what="root cause analysis", list_op="list_root_cause_analyses",
                     save_op="save_root_cause_analysis", for_whom="problem manager", marks=MARKS,
                     proposals=PROPOSALS, item_words="a root cause rule", model_name="RootCauseAnalysis",
                     unchanged="The problem record is unchanged; no analysis is written on it, it is not closed, and "
                               "no one is written to.")

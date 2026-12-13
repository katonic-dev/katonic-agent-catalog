"""Service desk, the major incident part: the update rules IT-MU-1 to IT-MU-5 and the open major incidents whose next
update is asked for.

Two reads serve Major Incident Update Draft. The question gives a major incident's own words and the log of its
incident call since the last update, numbered, and asks for where it stands, who is affected, what is done next and
what people can do meanwhile, each to be picked as one log entry. The review takes the model's answer, one entry or
none for each part with the words of that entry it rests on, and measures each pick: one of the incident's log entries
or not, and its words in that entry or not. It works out whether the update was asked for within the hour of the last
one. Nothing here sends an update, changes the incident or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_servicedesk_majorupdates import SET, UPDATE_MINUTES
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "met", "missed")
PROPOSALS = ("for the major incident manager, a pick is missing or not one of the log entries: write the update by hand",
             "for the major incident manager, check the words a pick rests on, then the update",
             "for the major incident manager, the update is past its hour: send it now and note the reason",
             "for the major incident manager, a part is not in the log: ask on the incident call, or leave it out",
             "for the major incident manager, check the update and send it to the people affected")
DRAFTS = {"update_drafts": "major_incident_updates"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("status", "impact", "step", "workaround")
RULE_OF = {"status": ("IT-MU-1", "Where it stands", "where things stand"),
           "impact": ("IT-MU-2", "Who is affected", "who is affected"),
           "step": ("IT-MU-3", "What is done next", "what is done next"),
           "workaround": ("IT-MU-4", "Meanwhile", "what people can do meanwhile")}
ASKS = {
    "status": "Which log entry says where things stand now: what has been found, or that nothing has yet? Where no "
              "entry says it, answer none.",
    "impact": "Which log entry says who is affected and what they cannot do? Where no entry says it, answer none.",
    "step": "Which log entry says what is being done next? Where no entry says it, answer none.",
    "workaround": "Which log entry says what the people affected can do meanwhile? Where no entry says it, answer "
                  "none.",
}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def incident_or_404(ident: str) -> dict:
        mid = ident.strip().upper()
        r = d().get(SET, {}).get(mid)
        if r is None:
            raise not_found("major incident", mid, "The service desk system holds no major incident with that id. "
                                                   "Nothing else was looked up and nothing was saved.")
        return r

    def question_of(r: dict) -> dict:
        entries = [{"choice": e["entry"], "means": e["text"]} for e in r["call_log"]]
        return {"major_incident": r["id"], "title": r["title"], "description": r["description"],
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
        entries = {e["entry"]: e for e in r["call_log"]}
        count = plural(len(entries), "log entry", "log entries")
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

    def hour_measure(r: dict) -> dict:
        used = minutes_between(r["last_update_at"], r["update_asked_at"])
        last = long_time(r["last_update_at"])
        if used <= UPDATE_MINUTES:
            return measure("IT-MU-5", "Within the hour", "met",
                           f"The last update went out on {last}, and this one was asked for "
                           f"{plural(used, 'minute')} after it, within the hour.", r["id"], minutes=used)
        return measure("IT-MU-5", "Within the hour", "missed",
                       f"The last update went out on {last}, and this one was asked for {plural(used, 'minute')} "
                       f"after it, {plural(used - UPDATE_MINUTES, 'minute')} past the hour.", r["id"], minutes=used)

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(r, item, picks) for item in ITEMS] + [hour_measure(r)]
        facts = [("major incident", r["title"]), ("declared", long_time(r["declared_at"])),
                 ("last update", long_time(r["last_update_at"])),
                 ("this update asked for", long_time(r["update_asked_at"])),
                 ("log entries since the last update", str(len(r["call_log"])))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system sends no update and changes nothing on the incident: the major incident manager "
                          "decides.")}

    @reg(app, "get", "/major-incidents/update-rules", "get_major_incident_update_rules",
         "Get the major incident update rules",
         "Read the update rules IT-MU-1 to IT-MU-5, each with its id, title and words. It judges no incident.")
    def get_major_incident_update_rules():
        return listing(list(d().get("sd_major_update_rules", {}).values()),
                       sentence="The major incident update rules are IT-MU-1 to IT-MU-5.")

    mid_p = Path(..., description="The major incident's id, for example MJI-4801.")

    @reg(app, "get", "/major-incidents/{major_incident_id}/update-question", "get_major_incident_update_question",
         "Get the update question of one major incident",
         "Read one open major incident whose next update is asked for, in one call, with the question of its update. "
         "First the incident as held: its title and what happened, when it was declared, when the last update went "
         "out, when this one was asked for, and the log of the incident call since the last update, each entry with "
         "its number, time and words. Then, under added_by_the_company: the day of the review and the question: the "
         "incident's id, title and description, and four items (status, impact, step, workaround), each with what is "
         "asked and the closed list of the log entries by number, each with its words. The question names no person. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_major_incident_update_question(major_incident_id: str = mid_p):
        r = incident_or_404(major_incident_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/major-incidents/{major_incident_id}/update-review", "get_major_incident_update_review",
         "Get one major incident with an update answer measured",
         "Read one open major incident whole, in one call, with an answer to its update question measured. The answer "
         'is one JSON object, {"picks": [{"item": "status", "choice": "L1", "quote": "words of that entry"}, ...]}, '
         'one pick for each of status, impact, step and workaround; "none" as the choice says no entry says it. First '
         "the incident as held. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (major incident, declared, last update, this update asked for, log entries since the last update); and "
         "measures, one for each update rule IT-MU-1 to IT-MU-5 in order, each with a standing in the words of the "
         "marks (proposed, check the words, not a choice, none fits, met, missed), a sentence, a source and the facts. "
         "A pick is proposed only when it is one of the incident's log entries and its words stand in that entry. The "
         "hour is counted from when the last update went out to when this one was asked for. The read changes "
         "nothing. An answer that is not one JSON object with a list of picks answers 422. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_major_incident_update_review(major_incident_id: str = mid_p,
                                         answer: str = Query(..., description='The answer as JSON text, for example '
                                                                              '{"picks": [{"item": "status", "choice": '
                                                                              '"L1", "quote": "the log disk full"}]}.')):
        return whole(incident_or_404(major_incident_id), answer)

    draft_operations(app, st, path="/major-incidents/{major_incident_id}/update-drafts", id_name="major_incident_id",
                     id_example="MJI-4801", record_or_404=incident_or_404, field="update_drafts",
                     label="major_incident_updates", what="major incident update",
                     list_op="list_major_incident_update_drafts", save_op="save_major_incident_update_draft",
                     for_whom="major incident manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="an update rule", model_name="MajorIncidentUpdate",
                     unchanged="The major incident is unchanged; no update is sent, and no one is written to.")

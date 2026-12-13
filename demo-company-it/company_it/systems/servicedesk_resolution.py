"""Service desk, the resolution part: the resolution rules IT-RS-1 to IT-RS-4 and the resolved tickets whose
resolution note is still to be written.

Two reads serve Resolution Notes. The question gives a resolved ticket's own words and its work notes, numbered, and
asks for the cause, the fix and the confirmation, each to be picked as one work note. The review takes the model's
answer, one note or none for each part with the words of that note it rests on, and measures each pick: one of the
ticket's notes or not, and its words in that note or not. It works out whether the ticket was resolved within the
target of its priority, on its clock. Nothing here writes the resolution note on the ticket, closes it or writes to
anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between, working_minutes_between
from ..seed_register import named
from ..seed_servicedesk import TARGET_MINUTES, TARGETS
from ..seed_servicedesk_resolution import SET, WALL_CLOCK
from .servicedesk_postchange import tickets
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "met", "missed")
PROPOSALS = ("for the technician who holds the ticket, a pick is missing or not one of the notes: write the note by hand",
             "for the technician who holds the ticket, check the words a pick rests on, then the resolution note",
             "for the technician who holds the ticket, a part is not in the work notes: write it, or ask the person, "
             "before the ticket is closed",
             "for the service desk lead, the ticket was resolved past its target: note the reason",
             "for the technician who holds the ticket, check the resolution note and close the ticket")
DRAFTS = {"resolution_drafts": "resolution_notes"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("cause", "fix", "confirmed")
RULE_OF = {"cause": ("IT-RS-1", "Cause"), "fix": ("IT-RS-2", "Fix"), "confirmed": ("IT-RS-3", "Confirmed")}
ASKS = {
    "cause": "Which work note says what the cause was? Pick the one note that says why it went wrong. Where no note says "
             "it, answer none.",
    "fix": "Which work note says what fixed it? Pick the one note that says what was done that made it work again. Where "
           "no note says it, answer none.",
    "confirmed": "Which work note says that the person who raised the ticket confirmed it works? A test the technician "
                 "ran alone is not the person's confirmation. Where no note says it, answer none.",
}
TARGET_WORDS = {p: resolution for p, first, resolution, _ in TARGETS}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def resolved_or_404(ident: str) -> dict:
        tid = ident.strip().upper()
        r = d().get(SET, {}).get(tid)
        if r is None:
            if tid in tickets(d()):
                raise conflict(f"{tid} is not a resolved ticket whose resolution note is to be written. Nothing was "
                               "saved.")
            raise not_found("ticket", tid, "The service desk system holds no ticket with that id. Nothing else was "
                                           "looked up and nothing was saved.")
        return r

    def question_of(t: dict) -> dict:
        notes = [{"choice": n["note"], "means": n["text"]} for n in t["work_notes"]]
        return {"ticket": t["id"], "title": t["title"], "description": t["description"],
                "items": [{"item": i, "ask": ASKS[i], "choices": notes} for i in ITEMS]}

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

    def pick_measure(t: dict, item: str, picks: list) -> dict:
        rule, title = RULE_OF[item]
        notes = {n["note"]: n for n in t["work_notes"]}
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", t["id"])
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", t["id"])
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {plural(len(notes), 'work note')} "
                                                     f"says the {item if item != 'confirmed' else 'confirmation'}.", t["id"])
        note = notes.get(raw.upper())
        if note is None:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                        f"{plural(len(notes), 'work note')} of {t['id']}.", t["id"])
        when = long_time(note["at"])
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(note["text"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the note"
            return measure(rule, title, "check the words", f"The answer picks {note['note']} of {when}, {said}, and that "
                                                           "note does not hold those words.", f"{t['id']} {note['note']}")
        return measure(rule, title, "proposed", f'{note["note"]} of {when}: "{quote}".', f"{t['id']} {note['note']}",
                       note=note["note"], quote=quote)

    def target_measure(t: dict) -> dict:
        p = t["priority"]
        used = (minutes_between(t["opened_at"], t["resolved_at"]) if p in WALL_CLOCK
                else working_minutes_between(t["opened_at"], t["resolved_at"]))
        target = TARGET_MINUTES[p][1]

        def span(minutes: int) -> str:
            hours, rest = divmod(minutes, 60)
            unit = "hour" if p in WALL_CLOCK else "working hour"
            if not hours:
                return plural(rest, "minute")
            return plural(hours, unit) + (f" and {plural(rest, 'minute')}" if rest else "")

        if used <= target:
            return measure("IT-RS-4", "Within target", "met",
                           f"{t['id']} was resolved after {span(used)}, within the resolution target of "
                           f"{TARGET_WORDS[p]} for {p}.", t["id"], minutes=used)
        return measure("IT-RS-4", "Within target", "missed",
                       f"{t['id']} was resolved after {span(used)}, {span(used - target)} past the "
                       f"resolution target of {TARGET_WORDS[p]} for {p}.", t["id"], minutes=used)

    def whole(t: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(t, item, picks) for item in ITEMS] + [target_measure(t)]
        facts = [("title", t["title"]), ("priority", t["priority"]), ("technician", named(d(), t["assignee_id"])),
                 ("opened", long_time(t["opened_at"])), ("resolved", long_time(t["resolved_at"])),
                 ("work notes", str(len(t["work_notes"])))]
        return {**received_only(t, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system writes no resolution note on the ticket and closes nothing: the technician who "
                          "holds the ticket decides.")}

    @reg(app, "get", "/resolved-tickets/resolution-rules", "get_resolution_rules", "Get the resolution rules",
         "Read the resolution rules IT-RS-1 to IT-RS-4, each with its id, title and words, and the resolution target of "
         "each priority. It judges no ticket.")
    def get_resolution_rules():
        return listing(list(d().get("sd_resolution_rules", {}).values()),
                       targets=d().get("sd_priority_matrix", {}).get("targets", []),
                       sentence="The resolution rules are IT-RS-1 to IT-RS-4.")

    tid_p = Path(..., description="The ticket's id, for example SDT-4611.")

    @reg(app, "get", "/resolved-tickets/{ticket_id}/resolution-question", "get_resolution_question",
         "Get the resolution question of one resolved ticket",
         "Read one resolved ticket whose resolution note is still to be written, in one call, with the question of its "
         "note. First the ticket as held: its title and description, its priority, when it was opened and resolved, and "
         "its work notes, each with its number, time, author and words. Then, under added_by_the_company: the day of the "
         "review and the question: the ticket's id, title and description, and three items (cause, fix, confirmed), each "
         "with what is asked and the closed list of the ticket's work notes by number, each with its words. The question "
         "names no person. The read changes nothing. A ticket that is not a resolved ticket with its note to write "
         "answers 409; an id the system does not hold answers 404 with the id written out.")
    def get_resolution_question(ticket_id: str = tid_p):
        t = resolved_or_404(ticket_id)
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(t)}}

    @reg(app, "get", "/resolved-tickets/{ticket_id}/resolution-review", "get_resolution_review",
         "Get one resolved ticket with a resolution answer measured",
         "Read one resolved ticket whole, in one call, with an answer to its resolution question measured. The answer is "
         'one JSON object, {"picks": [{"item": "cause", "choice": "N2", "quote": "words of that note"}, ...]}, one pick for '
         'each of cause, fix and confirmed; "none" as the choice says no note says it. First the ticket as held. Then, '
         "under added_by_the_company: the day of the review; the facts the reply opens with (title, priority, technician, "
         "opened, resolved, work notes); and measures, one for each resolution rule IT-RS-1 to IT-RS-4 in order, each "
         "with a standing in the words of the marks (proposed, check the words, not a choice, none fits, met, missed), a "
         "sentence, a source and the facts. A pick is proposed only when it is one of the ticket's notes and its words "
         "stand in that note. The time to resolve is counted on the ticket's clock: every hour for P1 and P2, working "
         "hours for P3 and P4. The read changes nothing. An answer that is not one JSON object with a list of picks "
         "answers 422. A ticket that is not a resolved ticket with its note to write answers 409; an id the system does "
         "not hold answers 404 with the id written out.")
    def get_resolution_review(ticket_id: str = tid_p,
                              answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                   '[{"item": "cause", "choice": "N1", "quote": "the '
                                                                   'certificate has expired"}]}.')):
        return whole(resolved_or_404(ticket_id), answer)

    draft_operations(app, st, path="/resolved-tickets/{ticket_id}/resolution-notes", id_name="ticket_id",
                     id_example="SDT-4611", record_or_404=resolved_or_404, field="resolution_drafts",
                     label="resolution_notes", what="resolution note", list_op="list_resolution_notes",
                     save_op="save_resolution_note", for_whom="technician who holds the ticket", marks=MARKS,
                     proposals=PROPOSALS, item_words="a resolution rule", model_name="ResolutionNote",
                     unchanged="The ticket is unchanged; no resolution note is written on it, it is not closed, and no "
                               "one is written to.")

"""Service desk, the investigation part: the investigation rules IT-IB-1 to IT-IB-5 and the incidents under
investigation whose brief is still to be written.

Two reads serve Incident Investigation Brief. The question gives an incident's own words and the reports sent in,
numbered, and asks for the symptom, the start, the reach and the change before, each to be picked as one report. The
review takes the model's answer, one report or none for each part with the words of that report it rests on, and
measures each pick: one of the incident's reports or not, and its words in that report or not. It works out whether the
first response was within the target of the incident's priority, on its clock. Nothing here changes the incident,
names a cause or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between, working_minutes_between
from ..seed_register import named
from ..seed_servicedesk import TARGET_MINUTES, TARGETS
from ..seed_servicedesk_investigation import SET, WALL_CLOCK
from .servicedesk_postchange import tickets
from .servicedesk_triage import _text
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "met", "missed")
PROPOSALS = ("for the technician who holds the incident, a pick is missing or not one of the reports: write the brief "
             "by hand",
             "for the technician who holds the incident, check the words a pick rests on, then the brief",
             "for the technician who holds the incident, a part is not in the reports: ask the people who reported it",
             "for the service desk lead, the first response was past its target: note the reason",
             "for the technician who holds the incident, check the brief and start the investigation from it")
DRAFTS = {"brief_drafts": "investigation_briefs"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("symptom", "start", "reach", "change")
RULE_OF = {"symptom": ("IT-IB-1", "Symptom", "the symptom"), "start": ("IT-IB-2", "Start", "when it began"),
           "reach": ("IT-IB-3", "Reach", "who or what is affected"),
           "change": ("IT-IB-4", "Change before", "a change just before it began")}
ASKS = {
    "symptom": "Which report says what is seen going wrong? Pick the one report that says it most plainly. Where no "
               "report says it, answer none.",
    "start": "Which report says when it began? Pick the one report that gives a time or a moment it began. Where no "
             "report says it, answer none.",
    "reach": "Which report says who or what is affected: which people, sites, lines or devices? Where no report says "
             "it, answer none.",
    "change": "Which report says what was changed just before it began? A report that nothing was changed is not a "
               "change. Where no report says it, answer none.",
}
FIRST_WORDS = {p: first for p, first, resolution, _ in TARGETS}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def incident_or_404(ident: str) -> dict:
        tid = ident.strip().upper()
        r = d().get(SET, {}).get(tid)
        if r is None:
            if tid in tickets(d()):
                raise conflict(f"{tid} is not an incident under investigation whose brief is to be written. Nothing "
                               "was saved.")
            raise not_found("ticket", tid, "The service desk system holds no ticket with that id. Nothing else was "
                                           "looked up and nothing was saved.")
        return r

    def question_of(t: dict) -> dict:
        reports = [{"choice": r["report"], "means": r["text"]} for r in t["reports"]]
        return {"incident": t["id"], "title": t["title"], "description": t["description"],
                "items": [{"item": i, "ask": ASKS[i], "choices": reports} for i in ITEMS]}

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
        rule, title, words = RULE_OF[item]
        reports = {r["report"]: r for r in t["reports"]}
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for {words}.", t["id"])
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for {words}, and one is "
                                                        "asked for.", t["id"])
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the "
                                                     f"{plural(len(reports), 'report')} says {words}.", t["id"])
        report = reports.get(raw.upper())
        if report is None:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the '
                                                        f"{plural(len(reports), 'report')} of {t['id']}.", t["id"])
        when = long_time(report["at"])
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in _text(report["text"]):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the report"
            return measure(rule, title, "check the words", f"The answer picks {report['report']} of {when}, {said}, and "
                                                           "that report does not hold those words.",
                           f"{t['id']} {report['report']}")
        return measure(rule, title, "proposed", f'{report["report"]} of {when}: "{quote}".',
                       f"{t['id']} {report['report']}", report=report["report"], quote=quote)

    def response_measure(t: dict) -> dict:
        p = t["priority"]
        used = (minutes_between(t["opened_at"], t["first_response_at"]) if p in WALL_CLOCK
                else working_minutes_between(t["opened_at"], t["first_response_at"]))
        target = TARGET_MINUTES[p][0]

        def span(minutes: int) -> str:
            hours, rest = divmod(minutes, 60)
            unit = "hour" if p in WALL_CLOCK else "working hour"
            if not hours:
                return plural(rest, "minute")
            return plural(hours, unit) + (f" and {plural(rest, 'minute')}" if rest else "")

        if used <= target:
            return measure("IT-IB-5", "First response", "met",
                           f"The first response to {t['id']} came after {span(used)}, within the first response "
                           f"target of {FIRST_WORDS[p]} for {p}.", t["id"], minutes=used)
        return measure("IT-IB-5", "First response", "missed",
                       f"The first response to {t['id']} came after {span(used)}, {span(used - target)} past the "
                       f"first response target of {FIRST_WORDS[p]} for {p}.", t["id"], minutes=used)

    def whole(t: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [pick_measure(t, item, picks) for item in ITEMS] + [response_measure(t)]
        facts = [("title", t["title"]), ("priority", t["priority"]), ("technician", named(d(), t["assignee_id"])),
                 ("opened", long_time(t["opened_at"])), ("first response", long_time(t["first_response_at"])),
                 ("reports", str(len(t["reports"])))]
        return {**received_only(t, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system names no cause and changes nothing on the incident: the technician who holds the "
                          "incident investigates.")}

    @reg(app, "get", "/incidents/investigation-rules", "get_investigation_rules", "Get the investigation rules",
         "Read the investigation rules IT-IB-1 to IT-IB-5, each with its id, title and words, and the first response "
         "target of each priority. It judges no incident.")
    def get_investigation_rules():
        return listing(list(d().get("sd_investigation_rules", {}).values()),
                       targets=d().get("sd_priority_matrix", {}).get("targets", []),
                       sentence="The investigation rules are IT-IB-1 to IT-IB-5.")

    tid_p = Path(..., description="The incident's ticket id, for example SDT-4501.")

    @reg(app, "get", "/incidents/{ticket_id}/investigation-question", "get_investigation_question",
         "Get the investigation question of one incident",
         "Read one incident under investigation whose brief is still to be written, in one call, with the question of "
         "its brief. First the incident as held: its title and description, its priority, when it was opened and first "
         "responded to, and its reports, each with its number, time, sender and words. Then, under "
         "added_by_the_company: the day of the review and the question: the incident's id, title and description, and "
         "four items (symptom, start, reach, change), each with what is asked and the closed list of the incident's "
         "reports by number, each with its words. The question names no person. The read changes nothing. A ticket "
         "that is not an incident under investigation with its brief to write answers 409; an id the system does not "
         "hold answers 404 with the id written out.")
    def get_investigation_question(ticket_id: str = tid_p):
        t = incident_or_404(ticket_id)
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(t)}}

    @reg(app, "get", "/incidents/{ticket_id}/investigation-review", "get_investigation_review",
         "Get one incident with an investigation answer measured",
         "Read one incident under investigation whole, in one call, with an answer to its investigation question "
         'measured. The answer is one JSON object, {"picks": [{"item": "symptom", "choice": "R1", "quote": "words of '
         'that report"}, ...]}, one pick for each of symptom, start, reach and change; "none" as the choice says no '
         "report says it. First the incident as held. Then, under added_by_the_company: the day of the review; the "
         "facts the reply opens with (title, priority, technician, opened, first response, reports); and measures, one "
         "for each investigation rule IT-IB-1 to IT-IB-5 in order, each with a standing in the words of the marks "
         "(proposed, check the words, not a choice, none fits, met, missed), a sentence, a source and the facts. A "
         "pick is proposed only when it is one of the incident's reports and its words stand in that report. The time "
         "to the first response is counted on the incident's clock: every hour for P1 and P2, working hours for P3 and "
         "P4. The read changes nothing. An answer that is not one JSON object with a list of picks answers 422. A "
         "ticket that is not an incident under investigation with its brief to write answers 409; an id the system "
         "does not hold answers 404 with the id written out.")
    def get_investigation_review(ticket_id: str = tid_p,
                                 answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                      '[{"item": "symptom", "choice": "R1", "quote": '
                                                                      '"takes over a minute"}]}.')):
        return whole(incident_or_404(ticket_id), answer)

    draft_operations(app, st, path="/incidents/{ticket_id}/investigation-briefs", id_name="ticket_id",
                     id_example="SDT-4501", record_or_404=incident_or_404, field="brief_drafts",
                     label="investigation_briefs", what="investigation brief", list_op="list_investigation_briefs",
                     save_op="save_investigation_brief", for_whom="technician who holds the incident", marks=MARKS,
                     proposals=PROPOSALS, item_words="an investigation rule", model_name="InvestigationBrief",
                     unchanged="The incident is unchanged; no cause is named on it, it is not resolved, and no one is "
                               "written to.")

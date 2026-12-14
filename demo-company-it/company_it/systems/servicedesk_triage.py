"""Service desk, the triage part: the triage rules IT-TR-1 to IT-TR-5 and the new tickets nobody has triaged yet.

Two reads serve Service Desk Ticket Triage. The question gives a new ticket's own words and the three closed lists a
model picks from: the categories, the impacts and the urgencies. The review takes the model's answer, one pick for each
list with the words of the ticket it rests on, and measures each pick: on the list or not, and its words in the ticket
or not. It works out the priority from the priority matrix and the support group from the category, and nothing else.
Nothing here sets a category, a priority or a group on a ticket, assigns it or writes to anyone.
"""

import ast
import json

from fastapi import HTTPException, Path, Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_servicedesk import IMPACTS, MATRIX, TARGETS, URGENCIES
from ..seed_servicedesk_triage import SET, WORDS_RULE
from .servicedesk_postchange import tickets
from .shared import draft_operations, measure, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none fits", "not worked out")
PROPOSALS = ("for the service desk lead, a pick is missing or not on its list: triage the ticket by hand",
             "for the service desk lead, check the words a pick rests on, then accept or change the triage",
             "for the service desk lead, no choice fits a part: triage that part by hand",
             "for the service desk lead, accept or change the proposed triage")
DRAFTS = {"triage_drafts": "triage_proposals"}
NONE = "none"
LONGEST_QUOTE = 200
ITEMS = ("category", "impact", "urgency")
RULE_OF = {"category": "IT-TR-1", "impact": "IT-TR-2", "urgency": "IT-TR-3"}
TITLE_OF = {"category": "Category", "impact": "Impact", "urgency": "Urgency"}
IMPACT_MEANS = {
    "one person": "One person is stopped or slowed.",
    "a team or a site": "A team, or the people of one site, are stopped or slowed, and the rest of the company is not.",
    "the whole company or a tier 1 service": "Everyone at the company, or a tier 1 service for everyone who uses it, is "
                                             "stopped or slowed.",
}
URGENCY_MEANS = {
    "work can go on": "The work it touches goes on as before, or can wait.",
    "work is slowed": "The work goes on, but more slowly or by another way.",
    "work has stopped": "The work it touches cannot be done at all.",
}
TARGET_WORDS = {p: (first, resolution) for p, first, resolution, _ in TARGETS}


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def new_ticket_or_404(ident: str) -> dict:
        tid = ident.strip().upper()
        r = d().get(SET, {}).get(tid)
        if r is None:
            if tid in tickets(d()):
                raise conflict(f"{tid} is already triaged: its category, impact and urgency are set. Only a new ticket "
                               "that nobody has triaged is read here. Nothing was saved.")
            raise not_found("ticket", tid, "The service desk system holds no ticket with that id. Nothing else was "
                                           "looked up and nothing was saved.")
        return r

    def services() -> dict:
        return d().get("sd_services", {})

    def tier1_names() -> list:
        return [s["name"] for s in services().values() if s["tier"] == 1]

    def choices() -> dict:
        cats = d().get("sd_categories", {})
        return {
            "category": [{"choice": c["id"], "means": c["name"]} for c in cats.values()],
            "impact": [{"choice": i, "means": IMPACT_MEANS[i]} for i in IMPACTS],
            "urgency": [{"choice": u, "means": URGENCY_MEANS[u]} for u in URGENCIES],
        }

    def question_of(t: dict) -> dict:
        tier1 = "; ".join(tier1_names())
        asks = {
            "category": "Which category is the ticket about? Pick the one category the words name. Where the ticket is "
                        "not about the company's IT at all, or no category fits, answer none.",
            "impact": "How many are stopped or slowed? Pick by what the words say, not by what might follow. The tier 1 "
                      f"services are: {tier1}. Where the words do not say, answer none.",
            "urgency": "How soon does it hurt? Pick by what the words say of the work. Where the words do not say, "
                       "answer none.",
        }
        lists = choices()
        return {"ticket": t["id"], "kind": t["kind"], "title": t["title"], "description": t["description"],
                "items": [{"item": i, "ask": asks[i], "choices": lists[i]} for i in ITEMS]}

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

    def pick_measure(t: dict, item: str, picks: list) -> tuple[dict, str | None]:
        """One row for a pick of the model: proposed, check the words, not a choice or none fits. Gives the choice taken
        when it is proposed."""
        rule, title = RULE_OF[item], TITLE_OF[item]
        mine = [p for p in picks if _text(p.get("item")) == item]
        if not mine:
            return measure(rule, title, "not a choice", f"The answer gives no pick for the {item}.", t["id"]), None
        if len(mine) > 1:
            return measure(rule, title, "not a choice", f"The answer gives {len(mine)} picks for the {item}, and one is "
                                                        "asked for.", t["id"]), None
        p = mine[0]
        raw, quote = str(p.get("choice") or "").strip(), " ".join(str(p.get("quote") or "").split())
        listed = {_text(c["choice"]): c for c in choices()[item]}
        n = len(listed)
        if _text(raw) == NONE:
            return measure(rule, title, "none fits", f"The answer says that none of the {n} choices for the {item} fits "
                                                     "the ticket.", t["id"]), None
        if _text(raw) not in listed:
            return measure(rule, title, "not a choice", f'The answer picks "{raw[:60]}", which is not one of the {n} '
                                                        f"choices for the {item}.", t["id"], picked=raw[:60]), None
        c = listed[_text(raw)]
        shown = f"{c['choice']} {c['means']}" if item == "category" else c["choice"]
        whole = _text(t["title"] + " " + t["description"])
        if not _text(quote) or len(quote) > LONGEST_QUOTE or _text(quote) not in whole:
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the ticket"
            return measure(rule, title, "check the words", f"The answer picks {shown}, {said}, and the ticket's title "
                                                           "and description do not hold those words.", t["id"],
                           picked=c["choice"]), None
        return measure(rule, title, "proposed", f'{shown[0].upper()}{shown[1:]}, from the words "{quote}".', t["id"], picked=c["choice"],
                       quote=quote), c["choice"]

    def whole(t: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows, taken = [], {}
        for item in ITEMS:
            row, choice = pick_measure(t, item, picks)
            rows.append(row)
            taken[item] = choice
        if taken["impact"] and taken["urgency"]:
            p = MATRIX[(taken["impact"], taken["urgency"])]
            first, resolution = TARGET_WORDS[p]
            rows.append(measure("IT-TR-4", "Priority", "proposed",
                                f"{p}, which the priority matrix gives for {taken['impact']} and {taken['urgency']}. Its "
                                f"targets are a first response within {first} and a resolution within {resolution}.",
                                "the priority matrix", priority=p))
        else:
            rows.append(measure("IT-TR-4", "Priority", "not worked out",
                                "The priority is not worked out: the matrix needs a proposed impact and a proposed "
                                "urgency.", "the priority matrix"))
        if taken["category"]:
            cat = d()["sd_categories"][taken["category"]]
            g = d()["sd_support_groups"][cat["support_group_id"]]
            rows.append(measure("IT-TR-5", "Support group", "proposed",
                                f"{g['id']} {g['name']}, the group of {cat['id']}. Its lead is {named(d(), g['lead_id'])}.",
                                cat["id"], support_group=g["id"]))
        else:
            rows.append(measure("IT-TR-5", "Support group", "not worked out",
                                "The support group is not worked out: it follows from the category, which is not "
                                "proposed.", "-"))
        facts = [("title", t["title"]), ("kind", t["kind"]), ("raised by", named(d(), t["opened_by"])),
                 ("opened", long_time(t["opened_at"])), ("status", t["status"])]
        return {**received_only(t, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system sets no category, priority or group on the ticket and assigns it to no one: the "
                          "service desk lead decides.")}

    @reg(app, "get", "/tickets/triage-rules", "get_triage_rules", "Get the triage rules",
         "Read the triage rules IT-TR-1 to IT-TR-5, each with its id, title and words and where it comes from, the rule on "
         "the words a pick rests on, the categories with the group each goes to, and the priority matrix. It judges no "
         "ticket.")
    def get_triage_rules():
        return listing(list(d().get("sd_triage_rules", {}).values()), words_rule=WORDS_RULE,
                       categories=list(d().get("sd_categories", {}).values()),
                       priority_matrix=d().get("sd_priority_matrix", {}),
                       sentence="The triage rules are IT-TR-1 to IT-TR-5.")

    tid_p = Path(..., description="The ticket's id, for example SDT-4701.")

    @reg(app, "get", "/tickets/{ticket_id}/triage-question", "get_ticket_triage_question",
         "Get the triage question of one new ticket",
         "Read one new ticket that nobody has triaged, in one call, with the question of its triage. First the ticket as "
         "raised: its kind, its title and its description in the words of the person who raised it, when it was opened "
         "and its status; its category, impact, urgency, priority and support group are empty. Then, under "
         "added_by_the_company: the day of the review and the question: the ticket's id, kind, title and description, and "
         "three items (category, impact, urgency), each with what is asked and its closed list of choices, each choice "
         "with what it means. The question names no person. The read changes nothing. A ticket that is already triaged "
         "answers 409; an id the system does not hold answers 404 with the id written out.")
    def get_ticket_triage_question(ticket_id: str = tid_p):
        t = new_ticket_or_404(ticket_id)
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(t)}}

    @reg(app, "get", "/tickets/{ticket_id}/triage-review", "get_ticket_triage_review",
         "Get one new ticket with a triage answer measured",
         "Read one new ticket whole, in one call, with an answer to its triage question measured. The answer is one JSON "
         'object, {"picks": [{"item": "category", "choice": "SDC-1", "quote": "words of the ticket"}, ...]}, one pick for '
         'each of category, impact and urgency; "none" as the choice says no choice fits. First the ticket as raised. '
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (title, kind, raised "
         "by, opened, status); and measures, one for each triage rule IT-TR-1 to IT-TR-5 in order, each with a "
         "standing in the words of the marks (proposed, check the words, not a choice, none fits, not worked out), a "
         "sentence, a source and the facts. A pick is proposed only when its choice is on the list and its words stand in "
         "the ticket's title or description. The priority comes from the matrix for a proposed impact and urgency, and "
         "the support group from a proposed category. The read changes nothing. An answer that is not one JSON object "
         "with a list of picks answers 422. A ticket that is already triaged answers 409; an id the system does not hold "
         "answers 404 with the id written out.")
    def get_ticket_triage_review(ticket_id: str = tid_p,
                                 answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                      '[{"item": "category", "choice": "SDC-4", "quote": '
                                                                      '"the screen stays black"}]}.')):
        return whole(new_ticket_or_404(ticket_id), answer)

    draft_operations(app, st, path="/tickets/{ticket_id}/triage-proposals", id_name="ticket_id",
                     id_example="SDT-4701", record_or_404=new_ticket_or_404, field="triage_drafts",
                     label="triage_proposals", what="triage proposal", list_op="list_triage_proposals",
                     save_op="save_triage_proposal", for_whom="service desk lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a triage rule", model_name="TriageProposal",
                     unchanged="The ticket is unchanged: no category, priority or group is set on it, it is assigned "
                               "to no one, and no one is written to.")

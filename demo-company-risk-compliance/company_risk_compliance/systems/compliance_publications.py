"""Compliance, the publications part: the triage rules RX-PT-1 to RX-PT-4, the obligations register and the regulator
publications of the feed.

Two reads serve Regulatory Publication Triage. The question gives a publication's title, scope and paragraphs, and asks
for the business line it likely bears on (from the closed list of the company's profile, or none) and the paragraph
that says what a firm must do. The review takes the model's answer and measures each pick, reads the day in force and
checks the obligations register for the same reference. Nothing here decides that a rule applies.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .picking import choices, measure_pick, not_shown, one_pick, parsed, text
from .shared import draft_operations, measure, received_only, worked

MARKS = ("likely to bear", "set aside", "cited", "check the words", "not a choice", "none fits", "dated", "no date",
         "new", "already held")
PROPOSALS = ("for the regulatory change analyst, a pick is missing or not a choice: triage the publication by hand",
             "for the regulatory change analyst, check the words a pick rests on, then the triage",
             "for the regulatory change analyst, the register already holds this reference: compare the versions",
             "for the regulatory change analyst, the publication gives no day in force: find it before an impact note",
             "for the regulatory change analyst, check the reason and keep the publication on the set-aside list",
             "for the regulatory change analyst, the publication likely bears on a business line: decide whether an "
             "impact note is written")
DRAFTS = {"triage_drafts": "publication_triages"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def publication_or_404(ident: str) -> dict:
        r = d().get("cp_publications", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("publication", ident.strip().upper(),
                            "The compliance system holds no regulator publication with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def lines() -> list:
        return sorted(d().get("cp_business_lines", {}).values(), key=lambda b: int(b["id"].split("-")[1]))

    def question_of(r: dict) -> dict:
        return {"publication": r["id"], "title": r["title"], "regulator": r["regulator"], "scope": r["scope"],
                "items": [
                    {"item": "business line",
                     "ask": "Which business line of the company's profile does the publication likely bear on? Quote "
                            "the words of the publication that show it. Where it bears on none, answer none.",
                     "choices": [{"choice": b["id"], "means": b["name"]} for b in lines()]},
                    {"item": "requirement", "ask": "Which paragraph says what a firm must do? Where none does, answer none.",
                     "choices": choices(r["paragraphs"])}]}

    def line_row(r: dict, picks: list) -> dict:
        rule, title = "RX-PT-1", "Business line"
        pick, problem = one_pick(picks, "business line")
        if pick is None:
            return measure(rule, title, "not a choice", problem, r["id"])
        raw, quote = str(pick.get("choice") or "").strip(), " ".join(str(pick.get("quote") or "").split())
        if text(raw) == "none":
            return measure(rule, title, "set aside",
                           f"The answer says the publication bears on none of the business lines. It is kept on the "
                           f"set-aside list with its scope, {r['scope']}.", r["id"])
        line = d().get("cp_business_lines", {}).get(raw.upper())
        if line is None:
            return measure(rule, title, "not a choice",
                           f'The answer picks "{raw[:60]}", which is not a business line of the company\'s profile.', r["id"])
        # The quote stands in one paragraph, or in the scope: words that run from one into the next are no one's.
        faults = [not_shown(quote, said, "") for said in [p["text"] for p in r["paragraphs"]] + [r["scope"]]]
        if None not in faults:
            few = next((f for f in faults if f), "")
            return measure(rule, title, "check the words",
                           f"The answer picks {line['id']} {line['name']}, "
                           + (f'from the words "{quote}", and {few}.' if few else
                              "from words the publication does not hold."), line["id"])
        return measure(rule, title, "likely to bear",
                       f'Likely to bear on {line["id"]} {line["name"]}: "{quote}". Whether the rule applies is for the '
                       "regulatory change analyst.", line["id"], business_line=line["id"])

    def date_row(r: dict) -> dict:
        if not r["in_force_on"]:
            return measure("RX-PT-3", "In force", "no date",
                           f"The publication gives no day in force; {r['regulator']} has not set one.", r["id"])
        return measure("RX-PT-3", "In force", "dated", f"In force on {long_date(r['in_force_on'])}, as "
                                                        f"{r['regulator']} gives it.", r["id"])

    def register_row(r: dict) -> dict:
        held = [o for o in d().get("cp_obligations", {}).values() if o["source_reference"] == r["reference"]]
        if held:
            o = held[0]
            return measure("RX-PT-4", "Already held", "already held",
                           f"The obligations register holds {o['id']}, {o['title']}, from the same reference, "
                           f"{r['reference']}. This publication is a version of it (RX-PT-4).", o["id"])
        return measure("RX-PT-4", "Already held", "new",
                       f"The obligations register holds nothing from the reference {r['reference']}.", r["id"])

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [line_row(r, picks),
                measure_pick("RX-PT-2", "What it requires", picks, "requirement", r["paragraphs"], r["id"],
                             ok_mark="cited", none_mark="none fits",
                             none_sentence="The answer says no paragraph says what a firm must do."),
                date_row(r), register_row(r)]
        facts = [("regulator", r["regulator"]), ("reference", r["reference"]), ("title", r["title"]),
                 ("scope", r["scope"]), ("received on", long_date(r["received_on"])),
                 ("paragraphs", str(len(r["paragraphs"]))), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system decides no rule applies: the regulatory change analyst decides.")}

    @reg(app, "get", "/publications/rules", "get_triage_rules", "Get the publication triage rules",
         "Read the publication triage rules RX-PT-1 to RX-PT-4, each with its id, title and words. It judges no "
         "publication.")
    def get_triage_rules():
        return listing(list(d().get("cp_triage_rules", {}).values()), sentence="The triage rules are RX-PT-1 to RX-PT-4.")

    @reg(app, "get", "/obligations", "list_obligations", "List the obligations register",
         "List the obligations of the obligations register: id, the reference of the publication it came from "
         "(source_reference), title, the business line (business_line_id, none for the whole group), the topic and the "
         "status (live or retired). No filter. It reads only.")
    def list_obligations():
        items = list(d().get("cp_obligations", {}).values())
        return listing(items, sentence=f"The obligations register holds {len(items)} obligations.")

    pid_p = Path(..., description="The publication's id, for example RXH-8101.")

    @reg(app, "get", "/publications/{publication_id}/question", "get_publication_question",
         "Get the triage question of one regulator publication",
         "Read one regulator publication, in one call, with its triage question. First the publication as received: "
         "the regulator, the reference, the title, the scope, the day received, the day in force if given, and its "
         "paragraphs. Then, under added_by_the_company: the day of the review and the question: the publication's id, "
         "title, regulator and scope, and two items: the business line (the closed list of the business lines of the "
         "company's profile) and the requirement (the closed list of the paragraphs by label). The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_publication_question(publication_id: str = pid_p):
        r = publication_or_404(publication_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/publications/{publication_id}/review", "get_publication_review",
         "Get one regulator publication with an answer measured",
         "Read one regulator publication whole, in one call, with an answer to its triage question measured. The answer "
         'is one JSON object, {"picks": [{"item": "business line", "choice": "RXB-1", "quote": "words of the '
         'publication"}, {"item": "requirement", "choice": "P2", "quote": "words of that paragraph"}]}; "none" as a '
         "choice says none. First the publication as received. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (regulator, reference, title, scope, received on, paragraphs, "
         "status); and measures, one for each rule RX-PT-1 to RX-PT-4 in order, each with a standing in the words of "
         "the marks (likely to bear, set aside, cited, check the words, not a choice, none fits, dated, no date, new, "
         "already held), a sentence and a source. The day in force and the register are the system's. The read changes "
         "nothing and decides no rule applies. An answer that is not one JSON object with a list of picks answers 422. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_publication_review(publication_id: str = pid_p,
                               answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                    '[{"item": "requirement", "choice": "P2", "quote": '
                                                                    '"must be checked"}]}.')):
        return whole(publication_or_404(publication_id), answer)

    draft_operations(app, st, path="/publications/{publication_id}/triages", id_name="publication_id",
                     id_example="RXH-8101", record_or_404=publication_or_404, field="triage_drafts",
                     label="publication_triages", what="publication triage", list_op="list_publication_triages",
                     save_op="save_publication_triage", for_whom="regulatory change analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="a triage rule", model_name="PublicationTriage",
                     unchanged="The publication and the obligations register are unchanged; no rule is decided to apply.")

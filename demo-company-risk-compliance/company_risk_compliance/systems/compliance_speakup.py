"""Compliance, the speak-up part: the intake rules RX-SU-1 to RX-SU-6, the fixed list of categories and the speak-up
reports.

A report is held as the speak-up line received it, and no read gives it out so. Every read gives the report with names,
telephone numbers, mail addresses and staff numbers removed by code, and the count of each kind removed. Two reads
serve Speak-Up Report Intake. The question gives the report's passages (S1 onwards) and the categories (K1 to K8), and
asks for the passage that says what happened, when and where, and who is concerned, and for a category. The review
takes the model's answer and measures each pick: one of the passages or not, and its words in it or not. It names a
fact the report does not give, as a question for the reporter through the speak-up line, and a pick that describes the
reporter. Nothing here identifies or contacts the reporter, or judges whether a report is true.
"""

import re

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, join, plural, worked

MARKS = ("proposed", "check the words", "not a choice", "missing fact", "none fits", "about the reporter")
PROPOSALS = ("for the ethics and investigations lead, a pick is missing or not one of the passages: read the report "
             "by hand",
             "for the ethics and investigations lead, check the words a pick rests on, then the summary",
             "for the ethics and investigations lead, a pick describes the reporter: take it out of the summary before "
             "it goes further",
             "for the ethics and investigations lead, a fact is missing: ask the reporter through the speak-up line",
             "for the ethics and investigations lead, no category fits: set the category",
             "for the ethics and investigations lead, the summary is complete: read it and decide how the report is "
             "handled")
DRAFTS = {"intake_drafts": "speak_up_summaries"}
ASK = "a question for the reporter, through the speak-up line"
ITEMS = {"what": ("RX-SU-1", "What happened", "Which passage says what happened?", "report", "missing fact",
                  f"The report does not say what happened: {ASK} (RX-SU-1)."),
         "when": ("RX-SU-2", "When and where", "Which passage says when and where it happened?", "report",
                  "missing fact", f"The report does not say when or where it happened: {ASK} (RX-SU-2)."),
         "who": ("RX-SU-3", "Who is concerned", "Which passage gives the role of the person the report is about?",
                 "report", "missing fact", f"The report does not say who is concerned: {ASK} (RX-SU-3)."),
         "category": ("RX-SU-4", "Category", "Which category of the fixed list fits the report?", "category",
                      "none fits", "The answer says no category of the list fits: the ethics and investigations lead "
                                   "sets it (RX-SU-4).")}
KINDS = (("name", "[name]"), ("telephone number", "[telephone number]"), ("mail address", "[mail address]"),
         ("staff number", "[staff number]"))
PATTERNS = {"mail address": re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"),
            "staff number": re.compile(r"\bEMP-\d+\b"),
            "telephone number": re.compile(r"\+?\d[\d ]{8,}\d")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def report_or_404(ident: str) -> dict:
        r = d().get("cp_speakup_reports", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("speak-up report", ident.strip().upper(),
                            "The compliance system holds no speak-up report with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def removed(words: str, found: dict) -> str:
        """The words with every identifier replaced by its kind, counting each kind in found."""
        names = sorted((e["name"] for e in d().get("rg_employees", {}).values()), key=len, reverse=True)
        for name in names:
            if name in words:
                found["name"] += words.count(name)
                words = words.replace(name, "[name]")
        for kind in ("mail address", "staff number", "telephone number"):
            words, n = PATTERNS[kind].subn(f"[{kind}]", words)
            found[kind] += n
        return words

    def as_read(r: dict) -> tuple[dict, list]:
        found = {k: 0 for k, _ in KINDS}
        passages = [{"label": p["label"], "text": removed(p["text"], found), "about_reporter": p["about_reporter"]}
                    for p in r["as_sent"]]
        gone = [plural(found[k], k) for k, _ in KINDS if found[k]]
        view = {"id": r["id"], "received_on": r["received_on"], "channel": r["channel"],
                "passages": [{"label": p["label"], "text": p["text"]} for p in passages],
                "identifiers_removed": join(gone) if gone else "none", "status": r["status"],
                "drafts_on_file": {label: len(r.get(field, [])) for field, label in DRAFTS.items()},
                **({"decision": r["decision"]} if "decision" in r else {})}
        return view, passages

    def categories() -> list:
        return [{"label": k["id"], "text": k["words"]} for k in d()["cp_speakup_categories"].values()]

    def question_of(r: dict, passages: list) -> dict:
        listed = {"report": choices(passages), "category": choices(categories())}
        return {"report": r["id"],
                "items": [{"item": i, "ask": f"{ask} Where none does, answer none.", "choices": listed[kind]}
                          for i, (_, _, ask, kind, _, _) in ITEMS.items()]}

    def judge_for(item: str):
        def check(p: dict):
            if item == "who" and p.get("about_reporter"):
                return ("about the reporter", f"{p['label']} describes the reporter, not the person concerned; the "
                                              "summary never describes the reporter (RX-SU-3).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        view, passages = as_read(r)
        lists = {"report": passages, "category": categories()}
        rows = [measure_pick(rule, title, picks, item, lists[kind], r["id"], ok_mark="proposed", none_mark=none_mark,
                             none_sentence=none_sentence, judge=judge_for(item))
                for item, (rule, title, _, kind, none_mark, none_sentence) in ITEMS.items()]
        for row in rows:  # a pick that fails is never echoed: its words may not be the report's (RX-SU-5)
            label = row["source"].split(" ")[-1] if row["source"] != r["id"] else ""
            if row["standing"] == "check the words":
                row["sentence"] = (f"The answer picks {label}, and that passage does not hold the words given; they "
                                   "are not repeated here (RX-SU-5).")
            elif row["standing"] == "not a choice" and row["sentence"].startswith('The answer picks "'):
                row["sentence"] = (f"The answer picks a choice that is not on the list of {r['id']}; it is not "
                                   "repeated here (RX-SU-5).")
        facts =[("report", r["id"]), ("received on", long_date(r["received_on"])), ("channel", r["channel"]),
                 ("identifiers removed by code (RX-SU-5)", view["identifiers_removed"]),
                 ("handling (RX-SU-6)", "by the ethics and investigations lead"), ("status", r["status"])]
        return {**view, "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system identifies and contacts no one and judges nothing true or false: the ethics and "
                          "investigations lead decides.")}

    @reg(app, "get", "/speak-up/rules", "get_speak_up_rules", "Get the speak-up intake rules",
         "Read the speak-up intake rules RX-SU-1 to RX-SU-6, each with its id, title and words: what happened, when and "
         "where, who is concerned, the category, identity, and that the ethics and investigations lead decides how a "
         "report is handled. It decides nothing.")
    def get_speak_up_rules():
        return listing(list(d().get("cp_speakup_rules", {}).values()),
                       sentence="The speak-up intake rules are RX-SU-1 to RX-SU-6.")

    @reg(app, "get", "/speak-up/categories", "list_speak_up_categories", "List the speak-up categories",
         "List the fixed list of speak-up categories K1 to K8, each with its id and words. No filter. It reads only.")
    def list_speak_up_categories():
        return listing(list(d().get("cp_speakup_categories", {}).values()),
                       sentence="The speak-up categories are K1 to K8.")

    rid_p = Path(..., description="The speak-up report's id, for example RXSR-9401.")

    @reg(app, "get", "/speak-up/reports/{report_id}/question", "get_speak_up_question",
         "Get the question of one speak-up report",
         "Read one speak-up report, in one call, with its question. First the report with identifiers removed by code: "
         "the day received, the channel, its passages, each with its label and words, the identifiers removed by kind, "
         "and the status, with the decision once open_ethics_case has opened a case. No read gives the "
         "report as sent. Then, under added_by_the_company: the day of the review "
         "and the question: the report's id and four items (what, when, who, category), each with what is asked and a "
         "closed list: the report's passages S1 onwards for the first three, the categories K1 to K8 for the last. The "
         "read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_speak_up_question(report_id: str = rid_p):
        r = report_or_404(report_id)
        view, passages = as_read(r)
        return {**view, "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()),
            "question": question_of(r, passages)}}

    @reg(app, "get", "/speak-up/reports/{report_id}/review", "get_speak_up_review",
         "Get one speak-up report with an answer measured",
         "Read one speak-up report whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "when", "choice": "S2", "quote": "words of that passage"}, ...]}, one pick for '
         'each of what, when, who and category; "none" as the choice says none does. First the report with identifiers '
         "removed by code, and the decision once open_ethics_case has opened a case. Then, under added_by_the_company: the "
         "day of the review; the facts the reply opens with "
         "(report, received on, channel, identifiers removed, handling, status); and measures, one for each rule "
         "RX-SU-1 to RX-SU-4 in order, each with a standing in the words of the marks (proposed, check the words, not "
         "a choice, missing fact, none fits, about the reporter), a sentence and a source. Which passages describe the "
         "reporter is the system's. The read changes nothing, identifies no one and contacts no one. An answer that is "
         "not one JSON object with a list of picks answers 422. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_speak_up_review(report_id: str = rid_p,
                            answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                 '[{"item": "category", "choice": "K1", "quote": '
                                                                 '"Fraud or theft"}]}.')):
        return whole(report_or_404(report_id), answer)

    draft_operations(app, st, path="/speak-up/reports/{report_id}/summaries", id_name="report_id",
                     id_example="RXSR-9401", record_or_404=report_or_404, field="intake_drafts",
                     label="speak_up_summaries", what="speak-up summary", list_op="list_speak_up_summaries",
                     save_op="save_speak_up_summary", for_whom="ethics and investigations lead", marks=MARKS,
                     proposals=PROPOSALS, item_words="a fact of the report", model_name="SpeakUpSummary",
                     unchanged="The report is unchanged; no one is identified or contacted.")

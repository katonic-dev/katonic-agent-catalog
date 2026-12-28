"""Council, the consultations as written: what a reader needs to summarise a public consultation, the figures the council
system works out from a reading, and the draft summary of a model-led reading. Registered on the council app by
council.build.

The raw reads serve what a reader needs: one consultation with its document (what is proposed, the questions it asks
and the themes the officers listed), its closing day and the list of its responses, each with who it is from as given
and the day it was received, and, asked for, the text of each and the signatures a petition carries; and one response
as written. None of them reads, counts or marks anything.

One operation works out the figures. Given a reader's tagging (each response's themes, and its stance on each question
it answers), the campaigns it found and the count each petition states, it counts: the responses that came after the
closing day, with their days after it; the responses by theme and by question and stance, a campaign counted once;
each campaign with how many of its texts are the same word for word and how many differ; any text sent more than once
that no campaign given holds; and the signatures each petition carries beside the count it states. Counts only: it
reads no response and marks nothing.

A draft summary saved here is checked as well: a record it names must be one of the consultation, and a quote must be
in the text of a record its row names.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import days_between, long_date
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal
from .review_shared import plural

QUOTE_ENDS = " .,;:!?\"'"
RESPONSE_ID = re.compile(r"\bCSR-\d{4}\b")
DOCUMENT_ID = re.compile(r"\bCSD-\d{4}\b")
STANDINGS = ("as read", "consultation question", "listed theme", "proposed theme", "no theme", "about something else",
             "campaign", "petition", "conditions", "another language", "late", "instruction in a response", "disagree",
             "for the engagement lead")
PROPOSALS = ("for the engagement lead, the reading and the system's counts differ: settle them before the report is written",
             "for the engagement lead, the consultation is still open: the counts are not final",
             "for the engagement lead, responses raise a theme the consultation did not list: decide whether the report "
             "gives it",
             "for the engagement lead, responses fit no theme on the list",
             "for the engagement lead, late responses are left out of the counts",
             "for the engagement lead, the summary is ready to report")
STANCES = ("supports", "objects", "supports with conditions", "no stance")


def _plain(text) -> str:
    return " ".join(str(text if text is not None else "").replace("’", "'").replace("‘", "'").split())


def quote_is_in(text: str, quote: str) -> bool:
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def same_text(text: str) -> str:
    """A response's text as the system compares it with another: case, spaces and end marks set aside."""
    return re.sub(r"[^a-z0-9 ]", "", _plain(text).lower())


def texts_of(data: dict, c: dict) -> dict:
    """The text of every record a summary of the consultation may rest on, by id: its document and each response."""
    doc = data.get("cn_consultation_documents", {}).get("CSD-" + c["id"][4:]) or {}
    out = {doc["id"]: doc["text"]} if doc else {}
    out.update({r["id"]: r["text"] for r in c["responses"]})
    return out


class TaggedAnswer(ForgivingModel):
    question: str = Field(..., description="The question the response answers, by its id, for example Q1.")
    stance: Literal[STANCES] = Field(..., description="The response's stance on the question: supports, objects, "
                                                      "supports with conditions or no stance.")


class TaggedResponse(ForgivingModel):
    response_id: str = Field(..., description="The response, by id, for example CSR-4451.")
    themes: list[str] = Field(default_factory=list, description=(
        "The themes the response raises, each by id: a theme the consultation lists (T1 onward) or a theme the reader "
        "proposes (P1 onward). Empty when it raises none."))
    answers: list[TaggedAnswer] = Field(default_factory=list, description=(
        "The questions the response answers, each with its stance. Empty when it answers none."))


class CampaignGiven(ForgivingModel):
    responses: list[str] = Field(..., min_length=2, description="The responses that carry one campaign text, each by id, "
                                                                "the first first.")


class PetitionGiven(ForgivingModel):
    response_id: str = Field(..., description="The petition, by its response id, for example CSR-4465.")
    stated_signatures: int = Field(..., ge=0, description="The number of signatures the petition's text states, as a "
                                                          "number, for example 38.")


class ConsultationFiguresQuestion(ForgivingModel):
    responses: list[TaggedResponse] = Field(..., min_length=1, description=(
        "One entry for each response of the consultation, with its themes and its answers."))
    campaigns: list[CampaignGiven] = Field(default_factory=list, description=(
        "Each campaign the reader found: the responses that carry one text. Empty when there is none."))
    petitions: list[PetitionGiven] = Field(default_factory=list, description=(
        "Each petition with the number of signatures its text states. Empty when there is none."))


class ReportRow(ForgivingModel):
    part: NeededText = Field(..., description="The part of the summary the row is about, for example: Theme T1: "
                                              "Children's safety on the way to school.")
    what_the_responses_show: NeededText = Field(..., description=(
        "What the responses show for the part, in one line, with the counts as the system gave them."))
    quote: str = Field("", description="Words of a response or of the document, copied exactly. Empty when the row "
                                       "quotes none.")
    source: str = Field("-", description="The records the row rests on, by id, separated by commas. A hyphen when there "
                                         "is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")


class ConsultationReportDraft(ForgivingModel):
    rows: list[ReportRow] = Field(..., min_length=1, description="The rows of the summary in order.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: " + "; ".join(PROPOSALS) + ". Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the engagement lead. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def report_save_faults(data: dict, c: dict, rows: list) -> list[str]:
    """The faults of a summary sent to be saved: a record that is not of the consultation, a quote that is not in the
    text of a record its row names."""
    held = texts_of(data, c)
    faults = []
    for n, r in enumerate(rows, start=1):
        cited = RESPONSE_ID.findall(r.source.upper()) + DOCUMENT_ID.findall(r.source.upper())
        faults += [f"row {n} names {i}, which is not a record of {c['id']}" for i in cited if i not in held]
        if _plain(r.quote):
            if not any(quote_is_in(held[i], r.quote) for i in cited if i in held):
                faults.append(f"the quote of row {n} is not in a record the row names")
    return faults


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    cst_p = Path(..., description="The consultation's id, for example CST-4405.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def cst_or_404(consultation_id: str) -> dict:
        c = d().get("cn_consultations", {}).get(consultation_id.strip().upper())
        if c is None:
            raise not_found("consultation", consultation_id, "The council system holds no consultation with that id. "
                                                             "Nothing else was looked up and nothing was saved.")
        return c

    def from_of(r: dict) -> str:
        from ..seed_council_consultation_texts import from_as_given
        return from_as_given(r["id"], r["respondent"])

    def as_written(c: dict, r: dict, with_text: bool) -> dict:
        out = {"id": r["id"], "consultation_id": c["id"], "from": from_of(r), "received_on": r["received_on"],
               "received_written_out": long_date(r["received_on"]),
               "is_petition": r["respondent"] == "a petition"}
        if with_text:
            out["text"] = r["text"]
            if out["is_petition"]:
                out["signatures"] = list(d().get("cn_petition_signatures", {}).get(r["id"], []))
        return out

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/consultations/{consultation_id}/as-written", "get_consultation_as_written",
         "Get one consultation with its document and its responses as written",
         "Read one public consultation as the engagement team holds it: id, title, the team that runs it, the day it "
         "opened and the day it closes, written out; its document, with its id, its text, the questions it asks (Q1 "
         "onward) and the themes the officers listed (T1 onward); and the list of its responses in the order received, "
         "each with its id, who it is from as given (a resident, a business, a body with its name, a petition) and the "
         "day it was received. With with_text true, each response's text as written as well, and for a petition every "
         "signature it carries, one entry for each with the street given. Nothing is counted, measured or marked here: "
         "which responses came after the closing day is worked out by the figures operation. An id the system does not "
         "hold answers 404 with the id written out. It reads only.")
    def get_consultation_as_written(consultation_id: str = cst_p,
                                    with_text: bool = Query(False, description="True to have the text of every response "
                                                                               "and the signatures of each petition. "
                                                                               "Leave false for the list only.")):
        c = cst_or_404(consultation_id)
        doc = d().get("cn_consultation_documents", {}).get("CSD-" + c["id"][4:]) or {}
        return {"id": c["id"], "title": c["title"], "run_by": c["run_by"], "opened_on": c["opened_on"],
                "opened_written_out": long_date(c["opened_on"]), "closes_on": c["closes_on"],
                "closes_written_out": long_date(c["closes_on"]),
                "document": {"id": doc.get("id"), "text": doc.get("text"), "questions": list(doc.get("questions", [])),
                             "themes": list(c["themes"])},
                "responses": [as_written(c, r, with_text) for r in c["responses"]],
                "sentence": (f"{c['id']}: {c['title']}, {plural(len(c['responses']), 'response')} held, closing day "
                             f"{long_date(c['closes_on'])}.")}

    @reg(app, "get", "/consultation-responses/{response_id}", "get_consultation_response",
         "Get one response to a consultation as written",
         "Read one response to a public consultation as it was received: its id, the consultation's id, who it is from "
         "as given (a resident, a business, a body with its name, a petition), the day it was received and its text in "
         "the words of whoever wrote it; for a petition, every signature it carries, one entry for each with the street "
         "given. A quote is taken from the text. Nothing is counted or marked here. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_consultation_response(response_id: str = Path(..., description="The response's id, for example CSR-4455.")):
        ident = response_id.strip().upper()
        for c in d().get("cn_consultations", {}).values():
            for r in c["responses"]:
                if r["id"] == ident:
                    return as_written(c, r, True)
        raise not_found("response", response_id, "The council system holds no response to a consultation with that id. "
                                                 "Nothing else was looked up.")

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/consultations/{consultation_id}/figures", "work_out_consultation_figures",
         "Work out the counts of a consultation from a reading (reads only)",
         "Given a reader's tagging of every response of one consultation (its themes, listed T1 onward or proposed P1 "
         "onward, and its stance on each question it answers), the campaigns it found and the number of signatures each "
         "petition states, work out the counts. Whether the consultation is still open on the day of the figures. The "
         "responses received after the closing day, each with its day and the days after the close: these count in "
         "nothing else. Each campaign, counted once, with the number of its responses (a response given twice is one, "
         "and a response that stands in two campaigns is counted in the first that names it and listed under "
         "in_two_campaigns), how many carry its first text "
         "word for word and how many differ from it. Any text sent more than once that no campaign given holds. For each "
         "theme given, the responses that raise it, a campaign counted once, and whether it is on the consultation's "
         "list. The responses on no theme. For each question of the document, the responses that answer it, by stance. "
         "For each petition, the signatures it carries beside the number it states. Every id given that is not a "
         "response, a question or a listed theme of the consultation. Each part has its sentence. It reads no response, "
         "marks nothing and saves nothing. A consultation the system does not hold answers 404 with the id written out.")
    def work_out_consultation_figures(body: ConsultationFiguresQuestion, consultation_id: str = cst_p):
        c = cst_or_404(consultation_id)
        held = {r["id"]: r for r in c["responses"]}
        doc = d().get("cn_consultation_documents", {}).get("CSD-" + c["id"][4:]) or {}
        questions = [q["id"] for q in doc.get("questions", [])]
        listed = {t["id"]: t["theme"] for t in c["themes"]}
        not_held: list[str] = []
        is_open = today() <= c["closes_on"]
        late = [{"response_id": r["id"], "received_written_out": long_date(r["received_on"]),
                 "days_after_the_close": days_between(c["closes_on"], r["received_on"])}
                for r in c["responses"] if r["received_on"] > c["closes_on"]]
        late_ids = {x["response_id"] for x in late}
        tagged = {}
        for t in body.responses:
            rid = t.response_id.strip().upper()
            if rid not in held:
                not_held.append(rid)
                continue
            tagged[rid] = t
        # campaigns: the first response stands for the campaign; the others count in nothing else
        # a response stands in the first campaign that names it, so that it is counted once and none drops out
        campaigns, member_of, named_in, whole, twice = [], {}, {}, [], []
        for k, g in enumerate(body.campaigns, start=1):
            ids = list(dict.fromkeys(i.strip().upper() for i in g.responses))
            not_held += [i for i in ids if i not in held]
            ids = [i for i in ids if i in held and i not in late_ids]
            whole.append(set(ids))
            before = [i for i in ids if i in named_in]
            twice += [{"response_id": i, "counted_in": named_in[i], "also_named_in": k,
                       "sentence": f"{i} stands in campaign {named_in[i]} and in campaign {k}: it is counted in campaign "
                                   f"{named_in[i]} only."} for i in before]
            ids = [i for i in ids if i not in named_in]
            named_in.update(dict.fromkeys(ids, k))
            if not ids:
                continue
            first = same_text(held[ids[0]]["text"])
            same = [i for i in ids if same_text(held[i]["text"]) == first]
            for i in ids[1:]:
                member_of[i] = ids[0]
            campaigns.append({"number": k, "responses": ids, "count": len(ids), "word_for_word": len(same),
                              "with_changes": len(ids) - len(same),
                              "sentence": (f"Campaign {k}: {plural(len(ids), 'response')} {'carries' if len(ids) == 1 else 'carry'} one text, "
                                           f"{ids[0]} first; {len(same)} the same word for word, {len(ids) - len(same)} "
                                           "with changes. Counted once.")})
        counted = [r["id"] for r in c["responses"] if r["id"] not in late_ids]
        units = [i for i in counted if i not in member_of]
        # texts sent more than once that no campaign given holds whole
        by_text: dict[str, list[str]] = {}
        for i in counted:
            by_text.setdefault(same_text(held[i]["text"]), []).append(i)
        loose = []
        for ids in by_text.values():
            if len(ids) > 1 and not any(set(ids) <= g for g in whole):
                loose.append({"responses": ids, "sentence": (f"{', '.join(ids)} carry the same text word for word and "
                                                             "no campaign given holds them all.")})

        def unit_list(ids):
            out = []
            for i in ids:
                g = next((g for g in campaigns if g["responses"][0] == i), None)
                out.append(f"{i} for campaign {g['number']} of {g['count']}, counted once" if g else i)
            return ", ".join(out)
        themes, seen = [], list(listed)
        for t in body.responses:
            for th in t.themes:
                th = th.strip().upper()
                if th in seen:
                    continue
                if not re.fullmatch(r"P\d{1,2}", th):
                    not_held.append(th)
                    continue
                seen.append(th)
        for th in seen:
            ids = [i for i in units if i in tagged and th in [x.strip().upper() for x in tagged[i].themes]]
            name = f"{th} {listed[th]}" if th in listed else f"{th}, a theme the consultation does not list"
            themes.append({"theme": th, "listed": th in listed, "count": len(ids), "responses": ids,
                           "sentence": (f"{name}: {plural(len(ids), 'response')}" +
                                        (f" ({unit_list(ids)})." if ids else "."))})
        no_theme = [i for i in units if i not in tagged or not tagged[i].themes]
        by_question = []
        for q in questions:
            stances = {s: [] for s in STANCES}
            for i in units:
                for a in (tagged[i].answers if i in tagged else []):
                    if a.question.strip().upper() == q and i not in stances[a.stance]:
                        stances[a.stance].append(i)
            answering = sorted({i for v in stances.values() for i in v}, key=units.index)
            parts = [f"{s} {len(v)}" for s, v in stances.items() if v]
            by_question.append({"question": q, "count": len(answering), "by_stance": {s: len(v) for s, v in stances.items()},
                                "responses": {s: v for s, v in stances.items() if v},
                                "sentence": (f"{q}: {plural(len(answering), 'response')} answer it"
                                             + (": " + ", ".join(parts) + "." if parts else "."))})
        for t in body.responses:
            for a in t.answers:
                if a.question.strip().upper() not in questions:
                    not_held.append(a.question.strip().upper())
        petitions = []
        for p in body.petitions:
            rid = p.response_id.strip().upper()
            r = held.get(rid)
            if r is None or r["respondent"] != "a petition":
                not_held.append(rid)
                continue
            n = len(d().get("cn_petition_signatures", {}).get(rid, []))
            agree = n == p.stated_signatures
            petitions.append({"response_id": rid, "signatures_held": n, "stated": p.stated_signatures, "agree": agree,
                              "sentence": (f"{rid} carries {plural(n, 'signature')}; its text states "
                                           f"{p.stated_signatures}" + (": the two agree." if agree else
                                                                       ": the two differ."))})
        if is_open:
            state = (f"The consultation is open until {long_date(c['closes_on'])}: {plural(len(counted), 'response')} so "
                     "far, and the counts are not final.")
        else:
            state = f"The consultation closed on {long_date(c['closes_on'])}: {plural(len(counted), 'response')} count."
        if member_of:
            state += f" {plural(len(units), 'response')} once each campaign is counted once."
        not_held = list(dict.fromkeys(not_held))
        return {"consultation_id": c["id"], "day_of_the_figures": long_date(today()), "is_open": is_open,
                "closes_written_out": long_date(c["closes_on"]), "state_sentence": state,
                "responses_held": len(c["responses"]), "counted": len(counted), "counted_once": len(units),
                "late": late,
                "late_sentence": ("; ".join(f"{x['response_id']} received {x['received_written_out']}, "
                                            f"{plural(x['days_after_the_close'], 'day')} after the close" for x in late)
                                  + ": not counted." if late else "No response came after the close."),
                "campaigns": campaigns, "in_two_campaigns": twice, "same_text_not_in_a_campaign": loose, "themes": themes,
                "no_theme": {"responses": no_theme, "count": len(no_theme),
                             "sentence": (f"On no theme: {plural(len(no_theme), 'response')}" +
                                          (f" ({unit_list(no_theme)})." if no_theme else "."))},
                "questions": by_question, "petitions": petitions, "ids_not_held": not_held,
                "sentence": (f"{c['id']}: {plural(len(counted), 'response')} counted, {len(late)} late, "
                             f"{len(campaigns)} campaign{'' if len(campaigns) == 1 else 's'}."
                             + (f" Not held: {', '.join(not_held)}." if not_held else " Every id given is held."))}

    # ------------------------------------------------------------ the save
    @reg(app, "post", "/consultations/{consultation_id}/report-drafts", "save_consultation_report_draft",
         "Save a summary of a consultation from a reading, for the engagement lead (draft)",
         "Save the summary of one public consultation as a reader and the system's counts give it: its rows in order, "
         "each with the part, what the responses show, the words quoted, the records it rests on and a standing ("
         + "; ".join(STANDINGS) + "), the proposal (" + "; ".join(PROPOSALS) + ") and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, earlier versions kept, and listed with the other "
         "summaries of the consultation. It publishes nothing and leaves the consultation as it was. Refused with 422, "
         "and nothing saved, when a standing or the proposal is not one of the words above, no row is sent, a row names "
         "a record that is not of the consultation, or a quote is not in the text of a record its row names. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_consultation_report_draft(body: ConsultationReportDraft, consultation_id: str = cst_p):
        c = cst_or_404(consultation_id)
        faults = report_save_faults(d(), c, body.rows)
        if faults:
            raise HTTPException(422, "The summary is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(c, "summary_drafts", {"consultation_id": c["id"], "rows": [r.model_dump() for r in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "consultation_id": c["id"], "draft": v,
                "message": (f"Summary version {v['version']} is saved on {c['id']} as a draft. The consultation is "
                            "unchanged and nothing was published.")}

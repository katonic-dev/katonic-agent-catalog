"""Cases, the notices: the notices and letters the authority is about to send to a resident (ONT-), each as the officer
wrote it, paragraph by paragraph (ONT-8401-P01); the language each resident reads as the contact team recorded it; the
authority's plain-language standard PLS-1 to PLS-8; the figures the case system works out for a notice; and the drafts
of a plain version and a translation saved on a notice. Registered on the cases app by cases.build.

The raw reads serve what a reader needs: one notice with every paragraph as written; the language on record for a
resident; the standard section by section. The resident as the registry records them is read with get_case_resident.
None of them marks, rewrites or judges anything.

One operation works out the figures of a notice: each date and amount the notice writes, with its written form in each
language the authority writes in and the days from the notice date to each date; the language on record for the
notice's resident; and the reading-ease measures of the notice and of any text sent to it. Sums, dates and look-ups
only: it reads no paragraph for meaning and marks no rule.

The save is a draft of the plain version and the translation with the table of facts. It refuses a paragraph the notice
does not hold, a quote that is not in the paragraph the row cites, and words a row gives that are not in the version it
names. It sends nothing: the officer named on the notice reads both versions and sends the notice.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases_notices import (LANGUAGES, LEGAL_HEADINGS, READING_EASE, STANDARD_CLOSE, WORDS_A_SENTENCE,
                                  amount_forms, date_forms, en)
from ..seed_common import long_date
from ..seed_registry import resident_of
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal

FIELD = "plain_notice_drafts"
PARAGRAPH_ID = re.compile(r"\bONT-\d{4}-P\d{2}\b")
NOTICE_ID = re.compile(r"\bONT-\d{4}\b(?!-P)")
QUOTE_ENDS = " .,;:!?\"'"
SECTIONS = ("The notice", "Facts", "Instruction in the notice", "Questions")
MARKS = ("language on record", "no language on record", "meets the standard", "below the standard",
         "words a sentence only", "no change needed", "disagree", "date", "amount", "reference", "address", "deadline",
         "action", "appeal", "where to appeal", "instruction in the notice", "question")
PROPOSALS = ("plain version only, ask the officer", "draft ready, with questions",
             "no change needed, the translation only", "no change needed, the notice goes as written",
             "draft ready for the officer")
PROPOSAL = Literal[PROPOSALS]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def quote_is_in(text: str, quote: str) -> bool:
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def _syllables(word: str) -> int:
    word = word.lower()
    count = len(re.findall(r"[aeiouy]+", word))
    if word.endswith("e") and not word.endswith("le") and count > 1:
        count -= 1
    return max(count, 1)


def measures(text: str, language: str) -> dict:
    """The reading measures of a text: its sentences, its words, the words a sentence and, for a text in English, the
    reading ease (206.835 less 1.015 for each word a sentence less 84.6 for each syllable a word). A figure is not a
    word."""
    text = _plain(text)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if re.search(r"[^\W\d_]", s)]
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", text)
    per = len(words) / len(sentences) if sentences else 0.0
    english = (language or "").strip().lower() == "english"
    ease = None
    if english and words:
        ease = round(206.835 - 1.015 * per - 84.6 * sum(_syllables(w) for w in words) / len(words), 1)
    meets = (per <= WORDS_A_SENTENCE and ease >= READING_EASE) if ease is not None else None
    said = f"{len(sentences)} sentence{'' if len(sentences) == 1 else 's'}, {len(words)} words, {per:.1f} words a sentence"
    if ease is not None:
        said += (f", reading ease {ease:.1f}. The standard asks for {WORDS_A_SENTENCE} or fewer and {READING_EASE} or "
                 f"more: {'it meets both' if meets else 'it does not meet both'}.")
    else:
        said += (f". The standard asks for {WORDS_A_SENTENCE} or fewer: {'within it' if per <= WORDS_A_SENTENCE else 'over it'}"
                 ". Reading ease is worked out for English only.")
    return {"sentences": len(sentences), "words": len(words), "words_a_sentence": round(per, 1),
            "reading_ease": ease, "meets_the_standard": meets,
            "within_words_a_sentence": per <= WORDS_A_SENTENCE if sentences else None, "sentence": said}


class TextToMeasure(ForgivingModel):
    label: str = Field(..., description="A name for the text, given back as it was sent, for example plain or "
                                        "translation.")
    language: str = Field("English", description="The language the text is written in: English, Arabic, French or "
                                                 "Spanish. Reading ease is worked out for English only.")
    text: str = Field(..., description="The whole text to measure, for example a plain version of the notice.")


class NoticeFiguresQuestion(ForgivingModel):
    texts: list[TextToMeasure] = Field(default_factory=list, description=(
        "Texts to measure, each with a label and its language, for example the plain version and the translation of "
        "the notice. May be empty: the notice itself is always measured."))


class NoticeRow(ForgivingModel):
    section: Literal[SECTIONS] = Field(..., description="The section of the draft the row is in: " + "; ".join(SECTIONS)
                                                        + ".")
    finding: NeededText = Field(..., description="What the row says, in one or two plain sentences.")
    quote: str = Field("", description=(
        "The words of the notice the row rests on, copied exactly from the paragraph's text. Empty when the row rests on "
        "no words of the notice. The paragraph is named in source."))
    source: str = Field("-", description=(
        "The paragraphs the row rests on, by id, separated by commas, for example ONT-8401-P03; or the notice's id for "
        "a row about the whole notice. A hyphen when there is none."))
    plain: str = Field("", description="The words of the plain version that hold the same fact, copied exactly from the "
                                       "plain version sent. Empty when there is none.")
    translated: str = Field("", description="The words of the translation that hold the same fact, copied exactly from "
                                            "the translation sent. Empty when there is none.")
    mark: Literal[MARKS] = Field(..., description="One of: " + "; ".join(MARKS) + ".")


class PlainNoticeDraft(ForgivingModel):
    rows: list[NoticeRow] = Field(..., min_length=1, description="One row for each line of the draft's table, in order.")
    plain: str = Field("", description="The whole plain English version of the notice. Empty where no change is needed.")
    translation: str = Field("", description="The whole translation of the notice into the resident's language. Empty "
                                             "where the resident reads English or no language is on record.")
    language: str = Field(..., description="The language of the translation as the contact team recorded it for the "
                                           "resident: Arabic, French, Spanish or English; none where no language is on "
                                           "record.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: plain version only, ask the officer; draft ready, with questions; no change needed, the "
        "translation only; no change needed, the notice goes as written; draft ready for the officer. Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    notice_p = Path(..., description="The notice's id, for example ONT-8401.")

    def d() -> dict:
        return st.data

    def notice_or_404(notice_id: str) -> dict:
        n = d().get("cs_outgoing_notices", {}).get(notice_id.strip().upper())
        if n is None:
            raise not_found("notice", notice_id, "The case system holds no notice with that id. Nothing else was looked "
                                                 "up and nothing was saved.")
        return n

    def language_of(resident_id: str) -> str | None:
        found = record_of(resident_id)
        return found["language"] if found else None

    def record_of(resident_id: str) -> dict | None:
        return next((x for x in d().get("cs_language_records", []) if x["resident_id"] == resident_id), None)

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/outgoing-notices/{notice_id}", "get_outgoing_notice",
         "Get a notice the authority is about to send, with every paragraph",
         "Read one notice or letter the authority is about to send to a resident, as the officer wrote it: its id, the "
         "resident it goes to, the service, the title, the officer named on it who sends it, the notice date, that it "
         "is not sent, then every paragraph in order, each with its id, number, the heading of the authority's letter "
         "template it sits under and its text as written. Nothing is marked, rewritten or judged here. Saved drafts are "
         "not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the "
         "id written out. It reads only.")
    def get_outgoing_notice(notice_id: str = notice_p):
        n = notice_or_404(notice_id)
        cover = {k: x for k, x in n.items() if k not in ("paragraphs", FIELD)}
        return {**cover, "notice_date_written_out": en(date.fromisoformat(n["notice_date"])),
                "paragraph_count": len(n["paragraphs"]), "paragraphs": list(n["paragraphs"]),
                "drafts_on_file": {"plain_notice_drafts": len(n.get(FIELD, []))},
                "sentence": (f"{n['id']}: {n['title']}, to {n['resident_id']} {n['resident_name']}, dated "
                             f"{long_date(n['notice_date'])}, from {n['officer']}, {len(n['paragraphs'])} paragraphs. "
                             "Not sent.")}

    @reg(app, "get", "/residents/{resident_id}/language", "get_resident_language",
         "Get the language a resident reads, as the contact team recorded it",
         "Read the language one resident of the city register reads, as the contact team recorded it, with when it was "
         "recorded and by whom. Where no language is on record, language is empty and a sentence says so. The system "
         "does not guess a language from a name or an address. A resident the register does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_resident_language(resident_id: str = Path(..., description="The resident's id, for example RES-3151.")):
        rid = resident_id.strip().upper()
        r = resident_of(d(), rid)
        if r is None:
            raise not_found("resident", resident_id, "The register holds no resident with that id. Nothing was looked "
                                                     "up.")
        found = record_of(rid)
        if not found:
            return {"resident_id": rid, "name": r["name"], "language": None, "recorded_on": None, "recorded_by": None,
                    "sentence": f"No language is on record for {rid} {r['name']}."}
        return {**found, "name": r["name"],
                "sentence": (f"{rid} {r['name']} reads {found['language']}, recorded by {found['recorded_by']} on "
                             f"{long_date(found['recorded_on'])}.")}

    @reg(app, "get", "/plain-language-standard", "get_plain_language_standard",
         "Get the plain-language standard PLS-1 to PLS-8",
         "Read the authority's plain-language standard section by section, each with its id, title and words: what a "
         "notice says first, the length of its sentences and its reading ease, everyday words, every fact kept, the "
         "headings that hold legal duties and rights, no meaning changed, translation into the language on record, and "
         "a notice that is already plain; then who sends the notice. It judges no notice.")
    def get_plain_language_standard():
        sections = list(d().get("cs_plain_language_standard", {}).values())
        return listing(sections, closing=STANDARD_CLOSE, legal_headings=list(LEGAL_HEADINGS),
                       targets={"words_a_sentence_at_most": WORDS_A_SENTENCE, "reading_ease_at_least": READING_EASE},
                       sentence="The plain-language standard is PLS-1 to PLS-8.")

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/outgoing-notices/{notice_id}/figures", "work_out_notice_figures",
         "Work out the dates, amounts, language and reading measures of a notice (reads only)",
         "For one notice: each date the notice writes, as written, with the paragraph it is in, the date it reads as, "
         "the days from the notice date to it, and its written form in each language the authority writes in ("
         + ", ".join(LANGUAGES) + "); each amount the notice writes, as written, with its paragraph, its value and its "
         "written forms in each language; the language on record for the notice's resident, or none; and the reading "
         "measures of the notice as written (sentences, words, words a sentence, reading ease, and whether it meets "
         f"the standard's {WORDS_A_SENTENCE} words a sentence or fewer and reading ease of {READING_EASE} or more). "
         "Given texts, it measures each the same way: reading ease for a text in English only, the words a sentence "
         "for any. It reads no paragraph for meaning, rewrites nothing, marks nothing and saves nothing. A notice the "
         "system does not hold answers 404 with the id written out.")
    def work_out_notice_figures(body: NoticeFiguresQuestion | None = None, notice_id: str = notice_p):
        body = body or NoticeFiguresQuestion()  # a call with no body measures the notice alone
        n = notice_or_404(notice_id)
        held = next((x for x in d().get("cs_notice_figures", []) if x["notice_id"] == n["id"]),
                    {"dates": [], "amounts": []})
        nd = date.fromisoformat(n["notice_date"])
        dates = []
        for x in held["dates"]:
            day = date.fromisoformat(x["date"])
            days = (day - nd).days
            when = (f"{abs(days)} day{'' if abs(days) == 1 else 's'} {'after' if days >= 0 else 'before'} the notice date"
                    if days else "the notice date")
            dates.append({**x, "days_after_the_notice_date": days, "forms": date_forms(day),
                          "sentence": f"{x['as_written']} ({x['paragraph_id']}) is {when}, {en(nd)}."})
        amounts = [{**x, "forms": amount_forms(x["value"]),
                    "sentence": f"{x['as_written']} ({x['paragraph_id']})."} for x in held["amounts"]]
        language = language_of(n["resident_id"])
        whole = "\n".join(p["text"] for p in n["paragraphs"])
        texts = [{"label": t.label, "language": t.language, **measures(t.text, t.language)} for t in body.texts]
        return {"notice_id": n["id"], "resident_id": n["resident_id"], "notice_date": n["notice_date"],
                "notice_date_written_out": en(nd), "language_on_record": language, "languages": list(LANGUAGES),
                "dates": dates, "amounts": amounts, "the_notice": measures(whole, "English"), "texts": texts,
                "targets": {"words_a_sentence_at_most": WORDS_A_SENTENCE, "reading_ease_at_least": READING_EASE},
                "sentence": (f"{n['id']}: {len(dates)} date{'' if len(dates) == 1 else 's'}, {len(amounts)} "
                             f"amount{'' if len(amounts) == 1 else 's'}; the language on record for {n['resident_id']} "
                             f"is {language or 'none'}; {len(texts)} text{'' if len(texts) == 1 else 's'} measured.")}

    # ------------------------------------------------------------ the drafts
    @reg(app, "get", "/outgoing-notices/{notice_id}/plain-drafts", "list_plain_notice_drafts",
         "List the plain-language and translated drafts saved on a notice",
         "Read every draft saved on one notice, oldest first, each with its version number, who wrote it and when, its "
         "rows (section, finding, quote, source, plain, translated, mark), the plain version, the translation, the "
         "language, its proposal and its summary. A draft is the officer's to read; nothing is sent. With none saved "
         "the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_plain_notice_drafts(notice_id: str = notice_p):
        n = notice_or_404(notice_id)
        items = n.get(FIELD, [])
        return listing(items, notice_id=n["id"], sentence=(
            f"{len(items)} draft{'' if len(items) == 1 else 's'} saved on {n['id']}." if items else
            f"No draft is saved on {n['id']}."))

    @reg(app, "post", "/outgoing-notices/{notice_id}/plain-drafts", "save_plain_notice_draft",
         "Save the plain version and the translation of a notice for the officer (draft)",
         "Save the plain English version of one notice, its translation into the resident's language and the table of "
         "its facts: one row for each line, each with its section (" + "; ".join(SECTIONS) + "), the finding in plain "
         "words, the words of the notice it rests on copied exactly (or empty), the paragraphs it rests on by id, the "
         "words of the plain version and of the translation that hold the same fact, and a mark (" + "; ".join(MARKS)
         + "); then the language, the proposal (" + "; ".join(PROPOSALS) + ") and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, earlier versions kept. It sends nothing: the "
         "officer named on the notice reads both versions and sends it. The notice stays as it was. Refused with 422, "
         "and nothing saved, when a section, a mark or the proposal is not one of the words above, no row is sent, a "
         "row cites a paragraph the notice does not hold or another notice, a quote is not in a paragraph the row "
         "cites, a row's plain or translated words are not in the version sent, or the language is not the one on "
         "record. An id the system does not hold answers 404 and nothing is saved.")
    def save_plain_notice_draft(body: PlainNoticeDraft, notice_id: str = notice_p):
        n = notice_or_404(notice_id)
        paragraphs = {p["id"]: p for p in n["paragraphs"]}
        faults = []
        on_record = language_of(n["resident_id"]) or "none"
        if _plain(body.language).lower() != on_record.lower():
            faults.append(f"the language is {body.language!r}, and the language on record for {n['resident_id']} is "
                          f"{on_record}")
        for k, row in enumerate(body.rows, start=1):
            source = row.source.upper()
            cited = PARAGRAPH_ID.findall(source)
            faults += [f"row {k} cites {i}, which is not a paragraph of {n['id']}" for i in cited if i not in paragraphs]
            faults += [f"row {k} cites {i}, which is not this notice" for i in NOTICE_ID.findall(source) if i != n["id"]]
            if row.quote.strip() and not any(quote_is_in(paragraphs[i]["text"], row.quote) for i in cited
                                             if i in paragraphs):
                faults.append(f"the quote of row {k} is not in a paragraph it cites")
            if row.plain.strip() and not quote_is_in(body.plain, row.plain):
                faults.append(f"the plain words of row {k} are not in the plain version")
            if row.translated.strip() and not quote_is_in(body.translation, row.translated):
                faults.append(f"the translated words of row {k} are not in the translation")
        if faults:
            raise HTTPException(422, "The draft is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        saved = st.add_draft(n, FIELD, {"notice_id": n["id"], "rows": [x.model_dump() for x in body.rows],
                                        "plain": body.plain, "translation": body.translation,
                                        "language": on_record, "proposal": body.proposal, "summary": body.summary},
                             body.drafted_by)
        return {"applied": True, "kind": "draft", "notice_id": n["id"], "draft": saved,
                "message": (f"Draft version {saved['version']} is saved on {n['id']}. Nothing is sent: the officer "
                            f"named on the notice reads both versions and sends it.")}


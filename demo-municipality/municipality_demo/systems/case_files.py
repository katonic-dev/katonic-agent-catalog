"""Small pieces the case files of the licensing, cases, grants, procurement and council systems share: one part of a
case file as the system measures it, the body of a saved draft, and the three operations every case file has (read it
whole, list the drafts saved on it, save a draft).

A case file is one read that gives a record and, under added_by_the_authority, a line that names the case, a sentence
for the whole, for whom the draft is, and the parts of the file: each with what the records show as one sentence, the
record the fact comes from and a standing. The save takes one row for each part and a proposal, both from fixed words.
Nothing here serves, sends, publishes, pays, decides or changes a record: a save is a draft.
"""

from __future__ import annotations

import inspect
from typing import Callable, Literal

from fastapi import Path
from pydantic import Field, create_model, field_validator

from ..common import ForgivingModel, listing, not_found, reg
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal


def part(name: str, sentence: str, source: str, standing: str, **facts) -> dict:
    """One part of a case file: its name, what the records show as one sentence, the record it comes from, its standing."""
    return {"part": name, "sentence": sentence, "source": source or "-", "standing": standing, "facts": facts}


def draft_body(name: str, *, part_words: str, standings: tuple, proposals: tuple, proposal_rule: str):
    """The body of a save: one row for each part of the file, a proposal from the fixed words, a summary and an author."""
    row = create_model(
        f"{name}Row", __base__=ForgivingModel,
        part=(NeededText, Field(..., description=f"The part of the file the row is about: {part_words}")),
        what_the_records_show=(NeededText, Field(..., description=(
            "What the records show for the part, in one line, with the figures and dates as the system gave them."))),
        source=(str, Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")),
        standing=(Literal[standings], Field(..., description="One of: " + "; ".join(standings) + ".")),
    )

    def _proposal_as_written(cls, value):
        return clean_proposal(value, proposals)

    return create_model(
        name, __base__=ForgivingModel,
        __validators__={"_proposal": field_validator("proposal", mode="before")(_proposal_as_written)},
        rows=(list[row], Field(..., min_length=1, description="One row for each part of the file, in the order of the read.")),
        proposal=(Literal[proposals], Field(..., description=proposal_rule + " Send the words without the word Proposal in front.")),
        summary=(str, Field("", description="The few lines of summary for the person who decides. May be left empty.")),
        drafted_by=(DraftedBy, Field("agent", description="Who wrote the draft. Free text.")),
    )


def drafts_left_out(record: dict, field: str, label: str) -> dict:
    """A record as received: its saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k != field}, "drafts_on_file": {label: len(record.get(field, []))}}


def case_file_operations(app, st, *, base: str, param: str, example: str, noun: str, system: str,
                         lookup: Callable[[str], dict | None], whole: Callable[[dict], dict], field: str, body,
                         read_op: str, read_summary: str, read_description: str,
                         list_op: str, list_summary: str, save_op: str, save_summary: str, save_description: str,
                         draft_noun: str, unchanged: str) -> None:
    """Register the read of one case file, the list of its saved drafts and the save of a draft."""
    p = Path(..., description=f"The {noun}'s id or name, for example {example}.")

    def record_or_404(ident: str) -> dict:
        r = lookup(ident.strip())
        if r is None:
            raise not_found(noun, ident, f"The {system} holds no {noun} with that id. Nothing else was looked up and "
                                         "nothing was saved.")
        return r

    def read(**kw):
        return whole(record_or_404(kw[param]))

    def drafts(**kw):
        r = record_or_404(kw[param])
        items = r.get(field, [])
        return listing(items, **{param: r["id"]}, sentence=(
            f"{len(items)} saved {draft_noun}{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No {draft_noun} is saved on {r['id']}."))

    def save(**kw):
        r, b = record_or_404(kw[param]), kw["body"]
        v = st.add_draft(r, field, {param: r["id"], "rows": [x.model_dump() for x in b.rows], "proposal": b.proposal,
                                    "summary": b.summary}, b.drafted_by)
        return {"applied": True, "kind": "draft", param: r["id"], "draft": v,
                "message": f"{draft_noun.capitalize()} version {v['version']} is saved on {r['id']} as a draft. {unchanged}"}

    ident = inspect.Parameter(param, inspect.Parameter.KEYWORD_ONLY, default=p, annotation=str)
    read.__signature__ = drafts.__signature__ = inspect.Signature([ident])
    save.__signature__ = inspect.Signature([inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=body), ident])
    reg(app, "get", f"{base}/{{{param}}}", read_op, read_summary, read_description)(read)
    reg(app, "get", f"{base}/{{{param}}}/drafts", list_op, list_summary,
        f"Read every {draft_noun} saved on one {noun}, oldest first, each with its version number, who wrote it and when, "
        f"its rows (part, what the records show, source, standing), its proposal and its summary. A saved {draft_noun} is a "
        "proposal for a person, not a decision. With none saved the list is empty and a sentence says so. An id the system "
        "does not hold answers 404 with the id written out.")(drafts)
    reg(app, "post", f"{base}/{{{param}}}/drafts", save_op, save_summary, save_description)(save)


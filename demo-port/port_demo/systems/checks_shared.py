"""The operations of one check, built the same way for each: the rules, a list of the records, one record as held, one record
with every rule measured, the drafts saved on a record, and the one save of a draft.

Six checks are built on this (Container Release Check and Equipment Maintenance Due Check on the terminal, Customs Hold
Summary on customs, Warehouse Cycle Count Review, Route Cost Variance Review and Cold Chain Excursion Review on freight). Each
gives a CheckSpec: its record set, its words, its marks and proposals in the order they apply, and a function that works out
the measures of one record. The read gives the record as held and, under added_by_the_operator, what the system worked out:
a headline sentence, any figures, rule_measures (one row each: item, rule, standing, sentence, source), a sentence of the
totals where there is one, and proposal_the_rules_give. The save keeps a draft with its author, a time and a version number,
earlier versions kept, and changes nothing else.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from fastapi import Path
from pydantic import Field, create_model, model_validator

from ..common import Ctx, _choices_of, listing, not_found, reg
from .terminal_shared import DraftModel, clean_proposal, plural, received_only, standings_sentence


@dataclass
class CheckSpec:
    model: str                  # a name for the save's body in the OpenAPI document, such as ReleaseCheck
    system_words: str           # the terminal system, the customs system, the freight system
    table: str                  # the record set, such as tm_release_requests
    rules_table: str            # the record set of the rules
    kind: str                   # the record in words: release request
    kinds: str                  # the records in words: release requests
    example: str                # an id, for example RRQ-5401
    base: str                   # the path of the records: /release-requests
    rules_path: str             # the path of the rules: /release-rules
    param: str                  # the id's name in the path: request_id
    check_path: str             # the read with every rule measured: check
    saves_path: str             # the drafts: checks
    ops: dict                   # rules, list, get, check, drafts, save -> operationId
    rule_ids: str               # CR-1 to CR-6
    draft_words: str            # release check
    marks: tuple
    order: tuple                # ((proposal, (marks...)), ...) in the order they apply
    default: str                # the proposal when none of order applies
    decides: str                # the sentence of the note: who decides
    nothing_done: str           # what the save does not do: Nothing was released or charged.
    worked: Callable[[dict, dict], dict]   # (data, record) -> the figures, measures, headline, totals sentence
    held_words: str             # what the record as held gives, for the descriptions
    worked_words: str           # what the system works out, for the descriptions
    find: Callable[[str], str] | None = None   # the raw id from the path as the record set's key
    shown: Callable[[str], str] | None = None  # the key as a 404 writes it, where it is written otherwise
    extra_rules: dict = field(default_factory=dict)
    drafts_field: str = "check_drafts"


def proposal_from(order: tuple, default: str, standings: list) -> str:
    for proposal, marks in order:
        if any(s in marks for s in standings):
            return proposal
    return default


class _Cleaned(DraftModel):
    """A mark or a proposal sent as written in a reply: with the word Proposal in front, a full stop, or in capitals."""

    @model_validator(mode="before")
    @classmethod
    def _as_written(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for name in ("mark", "proposal"):
            if name in cls.model_fields and isinstance(out.get(name), str):
                out[name] = clean_proposal(out[name], _choices_of(cls.model_fields[name].annotation))
        return out


def whole_of(s: CheckSpec, d: dict, rec: dict) -> dict:
    """The read of one record with every rule measured."""
    w = s.worked(d, rec)
    rows = w.pop("rule_measures")
    standings = [r["standing"] for r in rows]
    silent = [r["sentence"] for r in rows if r["standing"] in ("rules silent", "cannot tell")]
    return {**received_only(rec, {s.drafts_field: s.saves_path.replace("-", "_")}), "added_by_the_operator": {
        **w,
        "rule_measures": rows,
        "standings_sentence": standings_sentence(rows),
        "cannot_tell_sentence": " ".join(silent) if silent else "The records and the rules give an answer for every row.",
        "proposal_the_rules_give": proposal_from(s.order, s.default, standings),
        "note": f"The system decides nothing. {s.decides}",
    }}


def register_check(app, ctx: Ctx, s: CheckSpec) -> None:
    st = ctx.store
    marks = Literal[s.marks]
    proposals = Literal[tuple([p for p, _ in s.order] + [s.default])]
    row = create_model(
        f"{s.model}Row", __base__=_Cleaned,
        item=(str, Field(..., min_length=1, description=f"The row's item, as the {s.draft_words} read gives it. Never a hyphen.")),
        what_the_records_show=(str, Field(..., min_length=1, description=(
            "What the records show, in one line, with the figures and dates as the system gave them."))),
        rule=(str, Field("-", description=f"The rule, {s.rule_ids}. A hyphen when there is none.")),
        mark=(marks, Field(..., description="One of: " + ", ".join(s.marks) + ".")))
    body_model = create_model(
        s.model, __base__=_Cleaned,
        rows=(list[row], Field(..., min_length=1, description="One row for each measure the read gives, in its order.")),
        proposal=(proposals, Field(..., description=(
            "The first that applies: " + "; ".join(p for p, _ in s.order) + "; otherwise " + s.default
            + ". Send the words without the word Proposal in front."))),
        summary=(str, Field("", description="The few lines of summary. May be left empty.")),
        drafted_by=(str, Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")))

    def d() -> dict:
        return st.data

    def key_of(raw: str) -> str:
        return s.find(raw) if s.find else raw.strip().upper()

    def record_or_404(raw: str) -> dict:
        key = key_of(raw)
        x = d().get(s.table, {}).get(key)
        if x is None:
            raise not_found(s.kind, (s.shown(key) if s.shown else key) or raw.strip(), f"The {s.system_words} holds no {s.kind} with that id. Nothing else "
                                                       "was looked up and nothing was saved.")
        return x

    id_p = Path(..., description=f"The {s.kind}'s id, for example {s.example}.")
    label = s.saves_path.replace("-", "_")

    @reg(app, "get", s.rules_path, s.ops["rules"], f"Get the rules {s.rule_ids}",
         f"Read the rules {s.rule_ids} of the {s.draft_words}, each with its id and text. It reads only.")
    def get_rules():
        return listing(list(d().get(s.rules_table, {}).values()), **s.extra_rules)

    @reg(app, "get", s.base, s.ops["list"], f"List the {s.kinds}",
         f"List the {s.kinds} as held: {s.held_words}. Saved drafts are not listed: drafts_on_file counts them. It works "
         "nothing out and changes nothing.")
    def list_records():
        items = [received_only(x, {s.drafts_field: label}) for x in d().get(s.table, {}).values()]
        return listing(items, sentence=f"The {s.system_words} holds {plural(len(items), s.kind)}.")

    get_desc = (f"Read one {s.kind} as held: {s.held_words}. Nothing is measured here: the {s.draft_words} read does that. "
                f"Saved drafts are not part of this read: drafts_on_file only counts them. An id the {s.system_words} does not "
                "hold answers 404 with the id written out.")
    reg(app, "get", f"{s.base}/{{{s.param}}}", s.ops["get"], f"Get one {s.kind} as held", get_desc)(
        _on_id(lambda raw: received_only(record_or_404(raw), {s.drafts_field: label}), s.param, id_p))

    check_desc = (f"Read one {s.kind} whole, in one call. First the {s.kind} as held: {s.held_words}. Then, under "
                  f"added_by_the_operator: {s.worked_words}; rule_measures, one row each with an item, the rule, a standing in "
                  f"the words of the marks ({', '.join(s.marks)}), a sentence and a source; a sentence of the rows by standing; "
                  "a sentence on where the records or the rules give no answer; proposal_the_rules_give. It decides nothing "
                  f"and changes nothing. An id the {s.system_words} does not hold answers 404 with the id written out.")
    reg(app, "get", f"{s.base}/{{{s.param}}}/{s.check_path}", s.ops["check"], f"Get one {s.kind} with every rule measured",
        check_desc)(_on_id(lambda raw: whole_of(s, d(), record_or_404(raw)), s.param, id_p))

    def list_drafts(raw):
        x = record_or_404(raw)
        items = x.get(s.drafts_field, [])
        return listing(items, **{s.param: x["id"]}, sentence=(
            f"{plural(len(items), s.draft_words)} saved on {x['id']}." if items else f"No {s.draft_words} is saved on {x['id']}."))

    reg(app, "get", f"{s.base}/{{{s.param}}}/{s.saves_path}", s.ops["drafts"],
        f"List the {s.draft_words} drafts saved on a {s.kind}",
        f"Read every {s.draft_words} saved on one {s.kind}, oldest first, each with its version number, who wrote it and "
        f"when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An id "
        f"the {s.system_words} does not hold answers 404 with the id written out.")(_on_id(list_drafts, s.param, id_p))

    def save_draft(body, raw):
        x = record_or_404(raw)
        v = st.add_draft(x, s.drafts_field, {s.param: x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", s.param: x["id"], "draft": v,
                "message": f"{s.draft_words.capitalize()} version {v['version']} is saved on {x['id']}. {s.nothing_done}"}

    reg(app, "post", f"{s.base}/{{{s.param}}}/{s.saves_path}", s.ops["save"],
        f"Save a {s.draft_words} (draft)",
        f"Save the {s.draft_words} of one {s.kind}: one row for each measure of the read, each with the item, what the "
        f"records show, the rule and a mark ({', '.join(s.marks)}), then the proposal ("
        + "; ".join([p for p, _ in s.order] + [s.default]) + ") and an optional summary. This is a draft: stored with who "
        f"wrote it, a time and a version number, earlier versions kept. {s.nothing_done} Refused with 422, and nothing "
        f"saved, when a mark or the proposal is not one of the words above or no row is sent. An id the {s.system_words} "
        "does not hold answers 404 and nothing is saved.")(_on_id(save_draft, s.param, id_p, body_model))


def _on_id(fn, param: str, id_p, body_model=None):
    """An operation whose path parameter has the spec's name: FastAPI reads the names of a function's parameters from its
    signature."""
    if body_model is None:
        def op(**kw):
            return fn(kw[param])
        params = [inspect.Parameter(param, inspect.Parameter.KEYWORD_ONLY, default=id_p, annotation=str)]
    else:
        def op(**kw):
            return fn(kw["body"], kw[param])
        params = [inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=body_model),
                  inspect.Parameter(param, inspect.Parameter.KEYWORD_ONLY, default=id_p, annotation=str)]
    op.__signature__ = inspect.Signature(params)
    return op

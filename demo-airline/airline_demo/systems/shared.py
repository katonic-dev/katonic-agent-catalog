"""Small pieces the systems share: words, proposals as an agent writes them, a record as received without its drafts,
figures to one decimal place, lists written out and amounts."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..seed_common import long_date


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def clean_proposal(value, choices):
    """A proposal or a mark may arrive as the agent wrote it in its reply: with the word Proposal in front, a full stop at the
    end, or in capitals."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if flat(choice) == flat(text):
            return choice
    return text


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in draft_sets},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def one_place(value) -> float:
    """A figure to one decimal place, a half rounded up."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def percent(part: int, whole: int) -> float | None:
    if not whole:
        return None
    return one_place(Decimal(part) * 100 / Decimal(whole))


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"


def money(amount) -> str:
    """An amount with the currency first and two decimals: USD 1,240.00."""
    return f"USD {float(amount):,.2f}"


def day_named(day: str) -> str:
    """A day asked for, written out; as it was sent when it is no day of the calendar."""
    try:
        return long_date(day) if len(day) == 10 else day
    except ValueError:
        return day


def as_received(record: dict, own: dict) -> dict:
    """A record as it is held: every saved draft left out (a record may carry the drafts of more than one agent), and
    only the count of this read's own drafts given. own maps the draft field to the label of its count."""
    return {**{k: v for k, v in record.items() if not k.endswith("_drafts")},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in own.items()}}


def tally(rows: list[dict]) -> str:
    """The items by standing, in one sentence: "Rebooked: A and B; not rebooked: C." """
    by: dict = {}
    for r in rows:
        by.setdefault(r["standing"], []).append(r["item"])
    return "; ".join(f"{k.capitalize() if i == 0 else k}: {join(v)}" for i, (k, v) in enumerate(by.items())) + "."


def row(item: str, standing: str, sentence: str, source: str, **facts) -> dict:
    """One row of a case read: the item, the system's standing in the words of the marks, its sentence, its source and
    the facts it turns on."""
    return {"item": item, "standing": standing, "sentence": sentence, "source": source or "-", "facts": facts}


def register_drafts(app, ctx, *, path: str, find, field: str, noun: str, list_op: str, save_op: str, id_name: str,
                    id_param: str, id_desc: str, marks: tuple, proposals: tuple, row_desc: str, who: str, unchanged: str) -> None:
    """The two operations every agent's draft has: list the drafts saved on a record, and save one more (a draft).

    find(ident) gives the record that holds the drafts, or raises the system's 404. A save is refused with 422 when a mark
    or the proposal is not one of the given words, no row is sent, or a row is blank, and then nothing is saved."""
    from typing import Literal

    from fastapi import Path as P
    from pydantic import Field, create_model, field_validator

    import inspect

    from ..common import ForgivingModel, listing, reg

    mark_type = Literal[marks]  # type: ignore[valid-type]
    proposal_type = Literal[proposals]  # type: ignore[valid-type]

    def without_blanks(value):
        return value.strip() if isinstance(value, str) else value

    class Row(ForgivingModel):
        item: str = Field(..., min_length=1, description=row_desc)
        what_the_records_show: str = Field(..., min_length=1, description=(
            "What the records show for the row, in one line, with the figures and dates as the system gave them."))
        source: str = Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")
        mark: mark_type = Field(..., description="One of: " + "; ".join(marks) + ".")  # type: ignore[valid-type]

        @field_validator("mark", mode="before")
        @classmethod
        def _mark_as_written(cls, value):
            return clean_proposal(value, marks)

        @field_validator("item", "what_the_records_show", mode="before")
        @classmethod
        def _text_without_blanks(cls, value):
            return without_blanks(value)

    class Draft(ForgivingModel):
        rows: list[Row] = Field(..., min_length=1, description="One row for each row of the table, in order.")
        proposal: proposal_type = Field(..., description=(  # type: ignore[valid-type]
            "One of: " + "; ".join(proposals) + ". Send the words without the word Proposal in front."))
        summary: str = Field("", description="The lines of the summary. May be left empty.")
        drafted_by: str = Field("agent", description="Who wrote the draft. Free text. A blank one is stored as agent.")

        @field_validator("proposal", mode="before")
        @classmethod
        def _proposal_as_written(cls, value):
            return clean_proposal(value, proposals)

        @field_validator("drafted_by", mode="before")
        @classmethod
        def _author_without_blanks(cls, value):
            return without_blanks(value)

    Row.__name__ = "".join(w.capitalize() for w in save_op.split("_")[1:]) + "Row"
    Draft.__name__ = "".join(w.capitalize() for w in save_op.split("_")[1:])
    Row.__qualname__, Draft.__qualname__ = Row.__name__, Draft.__name__
    st = ctx.store

    def named(function, with_body: bool):
        """The function with the record's id as a path parameter of the given name, as the OpenAPI document shows it."""
        params = [inspect.Parameter(id_param, inspect.Parameter.KEYWORD_ONLY, default=P(..., description=id_desc),
                                    annotation=str)]
        if with_body:
            params.insert(0, inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=Draft))
        function.__signature__ = inspect.Signature(params)
        return function

    def named_list(function):
        return named(function, False)

    def named_save(function):
        return named(function, True)

    @reg(app, "get", path, list_op, f"List the {noun}s saved on one {id_name}",
         f"Read every {noun} saved on one {id_name}, oldest first, each with its version number, who wrote it and when, "
         f"its rows (item, what the records show, source, mark), its proposal and its summary. A saved {noun} is a "
         f"proposal for {who}, not a decision. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    @named_list
    def list_drafts(**kw):
        rec = find(kw[id_param])
        items = rec.get(field, [])
        return listing(items, **{"id": rec["id"]}, sentence=(
            f"{plural(len(items), 'saved ' + noun)} on {rec['id']}." if items else f"No {noun} is saved on {rec['id']}."))

    @reg(app, "post", path, save_op, f"Save a {noun} for {who} (draft)",
         f"Save the {noun} of one {id_name}: the rows, each with what the records show, the source and a mark ("
         + ", ".join(marks) + "), then the proposal (" + "; ".join(proposals) + ") and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing "
         f"else: {unchanged} Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above, no row is sent, or a row has a blank item or says nothing of the records. An id "
         "the system does not hold answers 404 and nothing is saved.")
    @named_save
    def save_draft(**kw):
        body, rec = kw["body"], find(kw[id_param])
        v = st.add_draft(rec, field, {"id": rec["id"], "rows": [x.model_dump() for x in body.rows],
                                      "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": rec["id"], "draft": v,
                "message": f"{noun.capitalize()} version {v['version']} is saved on {rec['id']} as a draft. {unchanged}"}

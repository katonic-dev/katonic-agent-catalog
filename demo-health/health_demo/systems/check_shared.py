"""What the six checks share: a theatre list, a medicines reconciliation, a week of outpatient clinics, a complaint, a
week's rota and a recall notice are each read whole with every row measured, and each has one save of a draft.

Each check registers four operations on its system's app through register_check: the rules it is checked against, the
whole read of one record with every row measured (under added_by_the_organisation, a row for each item with a standing,
a sentence, a source and the facts), the drafts saved on the record, and the save of a draft. The save keeps the draft
with who wrote it, a time and a version number, and changes nothing else. The module of each check gives the record's
own list read, the measures and the words.

A row of a draft is {item, what_the_records_show, source, mark}; a mark and the proposal are one of the check's own words.
"""

from datetime import date, timedelta
from typing import Any, Callable, Literal

from fastapi import Path
from pydantic import Field, create_model, model_validator

from ..common import listing, not_found, reg
from ..seed_common import long_date
from .flow_shared import DraftModel, clean_proposal, plural, received_only

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


class _CheckRow(DraftModel):
    @model_validator(mode="before")
    @classmethod
    def _mark_as_written(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("mark"), str):
            data = {**data, "mark": clean_proposal(data["mark"], _choices(cls, "mark"))}
        return data


class _CheckBody(DraftModel):
    @model_validator(mode="before")
    @classmethod
    def _proposal_as_written(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("proposal"), str):
            data = {**data, "proposal": clean_proposal(data["proposal"], _choices(cls, "proposal"))}
        return data


def _choices(model, name: str) -> tuple:
    import typing
    return typing.get_args(model.model_fields[name].annotation)


def check_models(name: str, marks: tuple, proposals: tuple, item_doc: str, proposal_doc: str, rows_doc: str,
                 extra: dict | None = None):
    """The body of a save: rows, proposal, summary and author, with the check's own marks and proposals, and any extra
    text field the draft keeps (extra: field name -> description)."""
    row = create_model(
        f"{name}Row", __base__=_CheckRow,
        item=(str, Field(..., min_length=1, description=item_doc)),
        what_the_records_show=(str, Field(..., min_length=1, description=(
            "What the records show for the item, in one line, with dates, times and figures as the system gave them."))),
        source=(str, Field("-", description="The record the fact comes from. A hyphen when there is none.")),
        mark=(Literal[marks], Field(..., description="One of: " + ", ".join(marks) + ". Never a colour.")))
    body = create_model(
        name, __base__=_CheckBody,
        rows=(list[row], Field(..., min_length=1, description=rows_doc)),
        proposal=(Literal[proposals], Field(..., description=proposal_doc + " Send the words without the word Proposal "
                                                                            "in front.")),
        summary=(str, Field("", description="The few lines of summary. May be left empty.")),
        drafted_by=(str, Field("agent", description="Who wrote the draft. Free text.")),
        **{k: (str, Field("", description=v)) for k, v in (extra or {}).items()})
    return body


def register_check(app, ctx, *, system: str, kind: str, record_set: str, id_field: str, id_example: str, path: str,
                   key_of: Callable[[str], str | None], not_held: Callable[[str], str],
                   rules_set: str, rules_path: str, rules_op: str, rules_title: str, rules_text: str,
                   read_path: str, read_op: str, read_title: str, read_text: str, measure: Callable[[dict], dict],
                   drafts_path: str, drafts_field: str, drafts_label: str, draft_word: str,
                   list_drafts_op: str, list_drafts_title: str, list_drafts_text: str,
                   save_op: str, save_title: str, save_text: str, body_model, unchanged: str) -> Callable[[str], dict]:
    """Register the rules, the whole read, the drafts and the save of one check. Returns the record's look-up."""
    st = ctx.store
    drafts = {drafts_field: drafts_label}
    key_p = Path(..., alias=id_field, description=f"The {kind}'s id, for example {id_example}.")

    def record_or_404(raw: str) -> dict:
        key = key_of(raw)
        found = st.data.get(record_set, {}).get(key) if key else None
        if found is None:
            shown = key or raw.strip().upper()
            raise not_found(kind, shown, f"{not_held(shown)} Nothing else was looked up and nothing was saved.")
        return found

    @reg(app, "get", f"/{rules_path}", rules_op, rules_title, rules_text)
    def get_rules():
        items = list(st.data.get(rules_set, {}).values())
        return listing(items, sentence=f"The rules are {items[0]['id']} to {items[-1]['id']}.")

    @reg(app, "get", f"/{path}/{{{id_field}}}/{read_path}", read_op, read_title, read_text)
    def get_check(record_id: str = key_p):
        record = record_or_404(record_id)
        worked = measure(record)
        worked = {"day_of_the_check": long_date(st.settings.health_today.isoformat()), **worked,
                  "standing_by_item": {r["item"]: r["standing"] for r in worked["rows"]}}
        return {**received_only(record, drafts), "added_by_the_organisation": worked}

    @reg(app, "get", f"/{path}/{{{id_field}}}/{drafts_path}", list_drafts_op, list_drafts_title, list_drafts_text)
    def list_drafts(record_id: str = key_p):
        record = record_or_404(record_id)
        items = record.get(drafts_field, [])
        return listing(items, **{id_field: record["id"]}, sentence=(
            f"{plural(len(items), 'saved ' + draft_word)} on {record['id']}." if items else
            f"No {draft_word} is saved on {record['id']}."))

    def save(body: body_model, record_id: str = key_p):  # type: ignore[valid-type]
        record = record_or_404(record_id)
        sent = {k: v for k, v in body.model_dump(exclude={"drafted_by"}).items() if v is not None}  # an optional part left out
        v = st.add_draft(record, drafts_field, {id_field: record["id"], **sent}, body.drafted_by)
        return {"applied": True, "kind": "draft", id_field: record["id"], "draft": v,
                "message": f"Version {v['version']} of the {draft_word} is saved on {record['id']} as a draft. {unchanged}"}

    reg(app, "post", f"/{path}/{{{id_field}}}/{drafts_path}", save_op, save_title, save_text)(save)
    return record_or_404


def as_date(text: str) -> str | None:
    """2026-11-16, 16 Nov 2026 or 16 November 2026 -> 2026-11-16. None when it is not a date."""
    t = " ".join((text or "").strip().replace(",", " ").split())
    try:
        return date.fromisoformat(t).isoformat()
    except ValueError:
        pass
    parts = t.split(" ")
    if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit() and parts[1][:3].lower() in MONTHS:
        try:
            return date(int(parts[2]), MONTHS.index(parts[1][:3].lower()) + 1, int(parts[0])).isoformat()
        except (ValueError, OverflowError):
            return None
    return None


def week_key(text: str) -> str | None:
    """The week any day of it names, by its Monday: the id of a record of a week."""
    day = as_date(text)
    if not day:
        return None
    d = date.fromisoformat(day)
    return (d - timedelta(days=d.weekday())).isoformat()


def week_end(monday: str) -> str:
    """The last day of the week that starts on a Monday. The calendar ends on 31 Dec 9999, and so does its last week."""
    start = date.fromisoformat(monday)
    return (start + min(timedelta(days=6), date.max - start)).isoformat()

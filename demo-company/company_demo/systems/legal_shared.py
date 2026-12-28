"""Pieces the parts of the legal system share: names from the register, days between dates, a draft model built from a
table's columns, marks and proposals, and the shape of one whole-case read."""

from __future__ import annotations

import unicodedata
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException
from pydantic import Field, create_model, field_validator

from ..common import ForgivingModel
from ..seed_common import add_working_days, days_between, long_date, long_time, usd
from ..seed_legal_common import ENTITY_NAMES
from ..seed_registry import customer_of, employee_of, vendor_of
from .ledger_shared import amt, c, money, money_c, percent
from .payables_shared import clean_proposal, flat, join, measure, plural, standings_sentence, words
from .procurement_shared import any_word, drafts_listing, first_that_applies, received_only

RULES_HOLD_NOTHING = "the rules hold nothing on it"
LIMIT_SENTENCE = ("Every percentage is worked out in exact decimals, so a value exactly on a limit falls the way the rule "
                  "says.")
NOTE = ("The system names the records only and judges no person. It decides nothing, signs, sends, releases, files, "
        "approves and pays nothing.")


def first_up(t: str) -> str:
    return t[:1].upper() + t[1:] if t else t


def upper(x) -> str:
    return str(x or "").strip().upper()


def named(d: dict, ident) -> str:
    """EMP-3441 Casimir Leathley, senior legal counsel, commercial; VEN-590 Harcastle Pryde; CUS-601 Brightwell ..."""
    if not ident:
        return "none named"
    ident = upper(ident)
    if ident.startswith("EMP-"):
        e = employee_of(d, ident)
        return f"{ident} {e['name']}, {e['title']}" if e else f"{ident} (not in the register)"
    if ident.startswith("VEN-"):
        v = vendor_of(d, ident)
        return f"{ident} {v['name']}" if v else f"{ident} (not in the register)"
    if ident.startswith("CUS-"):
        cu = customer_of(d, ident)
        return f"{ident} {cu['name']}" if cu else f"{ident} (not in the register)"
    if ident.startswith("ENT-"):
        return f"{ENTITY_NAMES.get(ident, ident)} ({ident})"
    return ident


def short_name(d: dict, ident) -> str:
    ident = upper(ident)
    rec = (employee_of(d, ident) if ident.startswith("EMP-") else vendor_of(d, ident) if ident.startswith("VEN-")
           else customer_of(d, ident) if ident.startswith("CUS-") else None)
    if ident.startswith("ENT-"):
        return ENTITY_NAMES.get(ident, ident)
    return rec["name"] if rec else ident


def today_of(ctx) -> date:
    return ctx.settings.company_today


def iso(day: date) -> str:
    return day.isoformat()


def plus(iso_day: str, n: int) -> str:
    return (date.fromisoformat(iso_day[:10]) + timedelta(days=n)).isoformat()


def ahead(today: date, iso_day: str) -> int:
    """Calendar days from the company date to a date; negative when it has passed."""
    return days_between(today.isoformat(), iso_day)


def ahead_words(n: int) -> str:
    if n == 0:
        return "today"
    return f"{plural(n, 'day')} ahead" if n > 0 else f"{plural(-n, 'day')} ago"


def not_held(kind: str, ident: str, hint: str = "") -> HTTPException:
    return HTTPException(404, f"No {kind} with id {ident} is held by the legal system. {hint}".strip())


def refused(message: str) -> HTTPException:
    return HTTPException(409, message)


def read_answer(record: dict, drafts: dict, added: dict, **more) -> dict:
    rows = added["rule_measures"]
    silent = [r["sentence"] for r in rows if r["standing"] == "rules silent"]
    return {**received_only(record, drafts), **more,
            "added_by_the_company": {**added, "standings_sentence": standings_sentence(rows) if rows else "No row.",
                                     "rules_silent_sentence": " ".join(silent) if silent else "The rules cover every row.",
                                     "limit_sentence": LIMIT_SENTENCE, "note": NOTE}}


def _mark_check(choices):
    def check(cls, value):
        return clean_proposal(value, choices)
    return check


FILLERS = "\u115f\u1160\u3164\uffa0\u2800"  # letters and a symbol by their kind, but drawn as nothing


def shows_nothing(text: str) -> bool:
    """True when a text holds only spaces, control and format characters, marks with no letter, or fillers."""
    return not any(unicodedata.category(ch)[0] not in "ZC" and unicodedata.category(ch) != "Mn" and ch not in FILLERS
                   for ch in text)


def _first_column_check(cls, value):
    if shows_nothing(value):
        raise ValueError("the text shows nothing. Name what the row is about. Nothing was saved.")
    return value


def _author_check(cls, value):
    if not value:
        return "agent"
    if shows_nothing(value):
        raise ValueError("the text shows nothing. Name who wrote the draft, or leave the field out. Nothing was saved.")
    return value


def draft_model(name: str, columns: list[tuple[str, str]], marks: list[str], proposals: list[str],
                head: dict | None = None):
    """A save body: rows of the table's three middle columns and a mark, then the proposal, a summary and the author.
    `columns` are (field name, description); the first is never a hyphen or blank. `head` adds fields before the rows."""
    mark_t = Literal[tuple(marks)]  # type: ignore[valid-type]
    prop_t = Literal[tuple(proposals)]  # type: ignore[valid-type]
    fields: dict = {}
    for i, (field, desc) in enumerate(columns):
        fields[field] = (str, Field(..., min_length=1, description=desc + " Never a hyphen or blank.")) if i == 0 else \
            (str, Field("-", description=desc))
    fields["mark"] = (mark_t, Field(..., description="One of: " + ", ".join(marks) + "."))
    row = create_model(f"{name}Row", __base__=ForgivingModel,
                       __validators__={"check_mark": field_validator("mark", mode="before")(classmethod(_mark_check(marks))),
                                       "check_first": field_validator(columns[0][0])(classmethod(_first_column_check))},
                       **fields)
    body_fields: dict = dict(head or {})
    body_fields["rows"] = (list[row], Field(..., min_length=1, description="The rows, in the order of the table."))
    body_fields["proposal"] = (prop_t, Field(..., description="The first that applies, one of: " + "; ".join(proposals) +
                                             ". Send the words without the word Proposal in front."))
    body_fields["summary"] = (str, Field("", description="The few lines of summary. May be left empty."))
    body_fields["drafted_by"] = (str, Field("agent", description="Who wrote the draft. Free text. Left out or empty, it is saved as agent; "
                                                 "spaces or characters that show nothing are refused."))
    return create_model(name, __base__=ForgivingModel,
                        __validators__={"check_proposal": field_validator("proposal", mode="before")(
                            classmethod(_mark_check(proposals))),
                            "check_author": field_validator("drafted_by")(classmethod(_author_check))}, **body_fields)


def save_draft(store, record: dict, field: str, body, ident_name: str, ident: str, what: str, unchanged: str) -> dict:
    payload = body.model_dump()
    ver = store.add_draft(record, field, {ident_name: ident, **payload}, body.drafted_by)
    return {"applied": True, "kind": "draft", ident_name: ident, "draft": ver,
            "message": f"{what} version {ver['version']} is saved on {ident}. {unchanged}"}


ROW_COLUMNS = [("check", "The check, as the read gives it."), ("what_the_records_show", "What the records show."),
               ("rule", "The rule.")]


def held_record(d: dict, record_set: str, ident, kind: str, hint: str) -> dict:
    """The record of the set with this id, or 404 with the id written out."""
    rid = upper(ident)
    rec = d.get(record_set, {}).get(rid)
    if rec is None:
        raise not_held(kind, rid, hint)
    return rec


def written_out(added: dict, **dates) -> dict:
    """The worked-out part of a read with each date given also as it is written: issued -> issued_written_out."""
    return {**added, **{f"{k}_written_out": long_date(v) for k, v in dates.items() if v}}


__all__ = ["first_up", "ROW_COLUMNS", "held_record", "written_out", "RULES_HOLD_NOTHING", "LIMIT_SENTENCE", "NOTE", "upper", "named", "short_name", "today_of", "iso", "plus",
           "ahead", "ahead_words", "not_held", "refused", "read_answer", "draft_model", "save_draft", "amt", "c", "money",
           "money_c", "percent", "clean_proposal", "flat", "join", "measure", "plural", "words", "any_word",
           "drafts_listing", "first_that_applies", "received_only", "add_working_days", "days_between", "long_date",
           "long_time", "usd", "ENTITY_NAMES"]

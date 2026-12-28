"""Small pieces the parts of the sales system share (sales/spec/00-company-and-rules.md).

Amounts in cents and percentages to one decimal rounded half up come from the procurement and ledger parts. Here: the
search answer with the sales system's own sentence, the first proposal that applies, and `case_operations`, which puts the
three operations every workflow agent of the pack has on the sales app: the one read that gives the whole case with every
rule measured (rule_measures, then proposal_the_rules_give), the list of the drafts saved on the case, and the save of a
draft. A saved draft changes nothing else; its summary ends in "(draft)".
"""


from typing import Callable, Literal

from fastapi import HTTPException, Path
from pydantic import Field, create_model, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from .payables_shared import Author, blank_or_hyphen
from .procurement_shared import (NeededText, amt, any_word, c, cents_of, clean_proposal, days_between, dec,
                                 first_that_applies, flat, join, long_date, long_time, measure, money, money_c, pct_c, pct_words, plural,
                                 standings_sentence, upper)

LIMIT_SENTENCE = ("Every percentage is worked out in exact decimals and given to one decimal, rounded half up, so a value "
                  "exactly on a limit falls the way the rule says.")
NOT_A_DECISION = ("The system names the records only and judges no person. It sends, assigns, approves, signs, books and "
                  "changes nothing.")


def found(items: list, what: str, kind: str, **extra) -> dict:
    return {"count": len(items), "items": items, **extra,
            "sentence": (f"Looked for: {what}. Found {len(items)}." if items else
                         f"Looked for: {what}. The sales system holds no {kind} that matches.")}


def looked_for(query=None, **filters) -> str:
    from .payables_shared import words
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if query and words(query):
        parts.append(f"any of the words {', '.join(sorted(set(words(query))))}")
    return "; ".join(parts) or "everything"


def proposal_of(rows: list, order: list, otherwise: str) -> str:
    return first_that_applies([r["standing"] for r in rows], order, otherwise)


def received_only(record: dict, field: str, label: str) -> dict:
    """A record as held: the saved drafts left out, only their count given."""
    return {**{k: v for k, v in record.items() if k != field}, "drafts_on_file": {label: len(record.get(field, []))}}


def pct(part_cents: int, whole_cents: int):
    return pct_c(part_cents, whole_cents)


def row_model(name: str, name_field: str, name_help: str, marks: tuple, proposals: tuple, extra: dict | None = None):
    """The body of a save: rows with a name, what the records show, a rule and a mark; the proposal; a summary."""
    mark_type = Literal[marks]  # type: ignore[valid-type]
    proposal_type = Literal[proposals]  # type: ignore[valid-type]

    def mark_clean(cls, value):
        return clean_proposal(value, marks)

    def proposal_clean(cls, value):
        return clean_proposal(value, proposals)

    row = create_model(
        f"{name}Row", __base__=ForgivingModel,
        __validators__={"mark_as_written": field_validator("mark", mode="before")(classmethod(mark_clean))},
        **{name_field: (NeededText, Field(..., min_length=1, description=name_help + " Never a hyphen or a blank.")),
           "what_the_records_show": (NeededText, Field(..., min_length=1, description=(
               "What the records show, in one line, with the figures and dates as the system gave them."))),
           "rule": (str, Field("-", description="The rule the row is about. A hyphen when there is none.")),
           "mark": (mark_type, Field(..., description="One of: " + ", ".join(marks) + "."))})
    fields = {"rows": (list[row], Field(..., min_length=1, description="One row for each measure the system gives, in its order.")),
              "proposal": (proposal_type, Field(..., description=(
                  "One of: " + "; ".join(proposals) + ". Send the words without the word Proposal in front."))),
              "summary": (str, Field("", description="The few lines of summary. May be left empty.")),
              "drafted_by": (Author, Field("agent", description="Who wrote the draft. Free text; a blank is kept as agent."))}
    fields.update(extra or {})
    return create_model(
        name, __base__=ForgivingModel,
        __validators__={"proposal_as_written": field_validator("proposal", mode="before")(classmethod(proposal_clean))},
        **fields)


def case_operations(app, ctx: Ctx, *, base: str, param: str, example: str, what: str, find: Callable, check: Callable,
                    drafts: tuple, name: str, name_field: str, name_help: str, marks: tuple, proposals: tuple,
                    ops: tuple, read_help: str, save_help: str, decider: str, extra_fields: dict | None = None,
                    holder: Callable | None = None, context: Callable | None = None, save_check: Callable | None = None,
                    read_path: str = "check", drafts_path: str = "checks"):
    """Register the read, the list of drafts and the save of one kind of case.

    find(d, ident, today) gives the record or raises (404 not held, 409 a set reply); check(d, rec, today) gives
    {"rows", "proposal", ...extras}; holder(d, rec, save) gives the dict the drafts are kept on (default the record
    itself), made only for a save;
    context(d, rec) adds what the read shows beside the record."""
    st = ctx.store
    get_op, list_op, save_op = ops
    field, label = drafts
    body_model = row_model(name, name_field, name_help, marks, proposals, extra_fields)
    path_param = Path(..., alias=param, description=f"The {what}'s id, for example {example}.")

    def today():
        return st.settings.company_today.isoformat()

    def keep(rec, save=False):
        return holder(st.data, rec, save) if holder else rec

    @reg(app, "get", f"{base}/{{{param}}}/{read_path}", get_op, f"Get a {what} with every rule worked out",
         read_help + " " + LIMIT_SENTENCE + f" A {what} not held answers 404 with the id written out. It changes nothing.")
    def read_case(ident: str = path_param):
        rec = find(st.data, ident, today())
        out = check(st.data, rec, today())
        rows = out.pop("rows")
        proposal = out.pop("proposal")
        shown = received_only(rec, field, label) if not holder else {**rec, "drafts_on_file": {
            label: len(keep(rec).get(field, []))}}
        silent = [r["sentence"] for r in rows if r["standing"] == "rules silent"]
        return {**shown, **(context(st.data, rec) if context else {}),
                "added_by_the_company": {**out, "rule_measures": rows, "standings_sentence": standings_sentence(rows),
                                         "rules_silent_sentence": " ".join(silent) if silent else "The rules cover this case.",
                                         "proposal_the_rules_give": proposal, "note": NOT_A_DECISION + " " + decider}}

    read_case.__name__ = get_op

    @reg(app, "get", f"{base}/{{{param}}}/{drafts_path}", list_op, f"List the drafts saved on a {what}",
         f"Read every draft saved on one {what}, oldest first, each with its version, who wrote it and when, its rows, its "
         "proposal and its summary. With none saved the list is empty and a sentence says so. It reads only.")
    def list_drafts(ident: str = path_param):
        rec = find(st.data, ident, today())
        items = keep(rec).get(field, [])
        return {"count": len(items), "items": items, "id": rec["id"],
                "sentence": f"{plural(len(items), 'draft')} saved on {rec['id']}." if items else f"No draft is saved on {rec['id']}."}

    list_drafts.__name__ = list_op

    @reg(app, "post", f"{base}/{{{param}}}/{drafts_path}", save_op, f"Save a draft for the {what} (draft)",
         save_help + " This is a draft, kept with who wrote it, a time and a version number, earlier versions kept. It "
         "changes nothing else. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         f"above, no row is sent or a row's name or its words are blank; 404 for a {what} not held.")
    def save_case(body: body_model, ident: str = path_param):  # type: ignore[valid-type]
        rec = find(st.data, ident, today())
        if save_check:
            save_check(st.data, rec, body, today())
        payload = body.model_dump()
        drafted_by = payload.pop("drafted_by")
        v = st.add_draft(keep(rec, save=True), field, {param: rec["id"], **payload}, drafted_by)
        return {"applied": True, "kind": "draft", param: rec["id"], "draft": v,
                "message": f"Version {v['version']} is saved as a draft on {rec['id']}. Nothing else was changed."}

    save_case.__name__ = save_op
    return body_model


def holder_in(set_name: str):
    """Drafts of a case the system works out (a list, a forecast) are kept in a record set of their own, made by the first save."""
    def keep(d, rec, save):
        if save:
            return d.setdefault(set_name, {}).setdefault(rec["id"], {"id": rec["id"]})
        return d.get(set_name, {}).get(rec["id"], {})
    return keep


def one(d: dict, set_name: str, kind: str, ident) -> dict:
    rid = upper(ident)
    rec = d.get(set_name, {}).get(rid)
    if rec is None:
        raise not_found(kind, rid, f"The sales system holds no {kind} with that id. Nothing else was looked up and nothing "
                                   "was saved.")
    return rec


def conflict(message: str):
    raise HTTPException(409, message)


__all__ = ["LIMIT_SENTENCE", "NOT_A_DECISION", "found", "looked_for", "proposal_of", "received_only", "pct", "row_model",
           "case_operations", "holder_in", "one", "conflict", "amt", "any_word", "c", "cents_of", "days_between", "dec",
           "flat", "join", "long_date", "long_time", "measure", "money", "money_c", "pct_c", "pct_words", "plural",
           "standings_sentence", "upper", "NeededText", "Author", "blank_or_hyphen"]

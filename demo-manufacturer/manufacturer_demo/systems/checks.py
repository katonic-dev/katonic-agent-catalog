"""Pieces every system of the company shares: words and lists written out, a row of a check, the models of a saved
draft, and the four operations each check has (the record as held, the record with its check worked out, the drafts
saved on it, and the save of a draft).

A check is the work one agent does. The system works out every row of it: the point, the rule, a standing in the words
of the agent's marks, a sentence that says what the records show, the record it comes from and the facts. It works out
the proposal the rules give as well. An agent's work is the reading, and its save is a draft kept with its author, a
time and a version number. A draft changes nothing else.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Callable, Literal

from fastapi import Path, Query
from pydantic import Field, create_model, field_validator

from ..common import ForgivingModel, listing, not_found, reg


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def one_place(value) -> float:
    """A figure to one decimal place, a half rounded up."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def figure(value) -> str:
    """A figure written out: 12 for a whole number, 12.5 otherwise."""
    value = float(value)
    return str(int(value)) if value == int(value) else f"{value:g}"


def clean_choice(value, choices):
    """A proposal or a mark may arrive as the agent wrote it in its reply: with the word Proposal in front, a full stop at
    the end, or in capitals."""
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


def measure(item, rule, standing, sentence, source, **facts) -> dict:
    """One row of a check: the point, the rule it turns on, the standing, the sentence, the record it comes from."""
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}


def draft_models(prefix: str, marks: tuple, proposals: tuple, point_help: str, rule_example: str, source_help: str,
                 proposal_help: str, summary_help: str):
    """The models of one check's save: a row and the body. Built for each check, so that each check's marks and
    proposals are a closed list of its own."""

    def _mark(cls, value):
        return clean_choice(value, marks)

    def _proposal(cls, value):
        return clean_choice(value, proposals)

    def _trimmed(cls, value):
        return value.strip() if isinstance(value, str) else value

    def _author(cls, value):
        return (value.strip() or "agent") if isinstance(value, str) else value

    row = create_model(
        f"{prefix}Row", __base__=ForgivingModel,
        __validators__={"_mark_as_written": field_validator("mark", mode="before")(_mark),
                        "_text_trimmed": field_validator("point", "what_the_records_show", mode="before")(_trimmed)},
        point=(str, Field(..., min_length=1, description=point_help)),
        what_the_records_show=(str, Field(..., min_length=1, description=(
            "What the records show, in one line, with the dates, quantities and figures as the system gave them. Where "
            "nothing is recorded, the system's sentence that says so."))),
        rule=(str, Field("-", description=f"The rule the row turns on, for example {rule_example}. A hyphen when there "
                                          "is none.")),
        source=(str, Field("-", description=source_help + " A hyphen when there is none.")),
        mark=(Literal[marks], Field(..., description="One of: " + ", ".join(marks) + ".")),
    )
    body = create_model(
        f"{prefix}Draft", __base__=ForgivingModel,
        __validators__={"_proposal_as_written": field_validator("proposal", mode="before")(_proposal),
                        "_author_trimmed": field_validator("drafted_by", mode="before")(_author)},
        rows=(list[row], Field(..., min_length=1, description="One row for each row the system gives, in its order.")),
        proposal=(Literal[proposals], Field(..., description=proposal_help + " Send the words without the word Proposal "
                                                                            "in front.")),
        summary=(str, Field("", description=summary_help)),
        drafted_by=(str, Field("agent", description="Who wrote the draft. Free text.")),
    )
    return row, body


def register_check(app, ctx, *, path: str, param: str, param_help: str, kind: str, holder: str, lookup: Callable,
                   whole: Callable, draft_field: str, draft_label: str, draft_path: str, models,
                   get_op: tuple, case_op: tuple, list_op: tuple, save_op: tuple, saved_sentence: str,
                   hide: tuple = (), answer_help: str | None = None) -> None:
    """The four operations of one check. Each op is (operationId, summary, description). lookup(id) gives the record or
    None; whole(record) gives the record as held with the check worked out under added_by_the_company. hide names the
    draft fields of another check on the same record, left out of this check's reads. Where a model's answer is measured,
    answer_help describes it: the check read then takes it as the query parameter answer, and whole(record, answer)."""
    st = ctx.store
    _, body_model = models
    ident = Path(..., description=param_help)

    def found(record_id: str) -> dict:
        r = lookup(record_id.strip().upper())
        if r is None:
            raise not_found(kind, record_id.strip().upper(),
                            f"The {holder} holds no {kind} with that id. Nothing else was looked up and nothing was saved.")
        return r

    def held(record: dict) -> dict:
        return received_only({k: v for k, v in record.items() if k not in hide}, {draft_field: draft_label})

    def get_record(**kw):
        return held(found(kw[param]))

    def get_case(**kw):
        r = found(kw[param])
        return {**held(r), "added_by_the_company": whole(r, kw["answer"]) if answer_help else whole(r)}

    def list_drafts(**kw):
        r = found(kw[param])
        items = r.get(draft_field, [])
        return listing(items, **{param: r["id"]}, sentence=(
            f"{plural(len(items), 'saved draft')} on {r['id']}." if items else f"No draft is saved on {r['id']}."))

    def save_draft(body: Any, **kw):
        r = found(kw[param])
        v = st.add_draft(r, draft_field, {param: r["id"], "rows": [x.model_dump() for x in body.rows],
                                          "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", param: r["id"], "draft": v,
                "message": f"Version {v['version']} is saved on {r['id']} as a draft. {saved_sentence}"}

    _route(app, "get", path, param, ident, get_op, get_record)
    extra = [("answer", Query(..., description=answer_help))] if answer_help else []
    _route(app, "get", f"{path}/check", param, ident, case_op, get_case, extra=extra)
    _route(app, "get", f"{path}/{draft_path}", param, ident, list_op, list_drafts)
    _route(app, "post", f"{path}/{draft_path}", param, ident, save_op, save_draft, body_model)


def _route(app, method, path, param, ident, op, fn, body_model=None, extra=()):
    """Register fn under a path whose one parameter is named param. FastAPI reads the parameter's name from the
    function's signature, so the signature is written for it. extra gives query parameters, each (name, default)."""
    import inspect

    params = [inspect.Parameter(param, inspect.Parameter.KEYWORD_ONLY, default=ident, annotation=str)]
    params += [inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, default=default, annotation=str)
               for name, default in extra]
    if body_model is not None:
        params.insert(0, inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=body_model))

    def endpoint(**kw):
        if body_model is not None:
            body = kw.pop("body")
            return fn(body, **kw)
        return fn(**kw)

    endpoint.__signature__ = inspect.Signature(params)
    endpoint.__name__ = op[0]
    reg(app, method, f"/{path.strip('/')}".replace("{id}", "{" + param + "}"), op[0], op[1], op[2])(endpoint)

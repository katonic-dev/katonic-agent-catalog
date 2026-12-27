"""Pieces every system of the company shares: words, lists written out, a measure, a record as received without its drafts,
and the three operations every check is served with.

A check is one kind of draft an agent prepares (a permit review, an integrity check, a reconciliation...). For each, a
system serves:

  get_<check>_case    one read that gives the record as held and, under added_by_the_company, one measure for each rule
                      with a standing in the words of the marks, a sentence, a source and the facts, and the proposal the
                      rules give
  list_<check>s       the drafts saved on the record, oldest first
  save_<check>        save a draft: rows, proposal, summary, author. A draft changes nothing else

The system works out every figure, date and standing. A check decides nothing. The changes a named person makes rest on a
saved draft of a check, and what they share is in decisions.py.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Callable, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, create_model, field_validator

from ..common import ForgivingModel, listing, reg
from ..seed_common import long_date


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


BLANK_SIGNS = frozenset("\u115f\u1160\u2800\u3164\uffa0")  # signs of a letter's or a symbol's kind that show nothing


def seen(c: str) -> bool:
    """A sign a reader sees: no space of any kind, no control or zero-width sign, and no accent with no letter under it."""
    return unicodedata.category(c)[0] not in "CMZ" and c not in BLANK_SIGNS


def is_blank(text: str) -> bool:
    return not any(seen(c) for c in text)


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def num(n) -> str:
    """A figure as the systems write it: 12,400 or 0.42."""
    if isinstance(n, float) and not n.is_integer():
        return f"{n:,.2f}"
    return f"{int(n):,}"


def who(d: dict, pid: str | None) -> str:
    """A person by id and name. The shore staff are not people of the installation: their names are with their authority."""
    p = d["op_people"].get(pid or "") or next((a for a in d["op_authorities"].values() if a["person_id"] == pid), None)
    return f"{pid} {p['name']}" if p else (pid or "not named")


def competence_on(d: dict, pid: str | None, competence: str, day: str) -> tuple[str, str]:
    p = d["op_people"].get(pid or "")
    held = [c for c in (p or {}).get("competences", []) if c["competence"] == competence]
    if not held:
        return "missing", f"{who(d, pid)} holds no {competence} competence."
    expires = held[0]["expires_on"]
    if expires >= day[:10]:
        on = " It expires on that day and is in date on it." if expires == day[:10] else ""
        return "met", (f"{who(d, pid)} holds the {competence} competence, in date on {long_date(day)} (expires "
                       f"{long_date(expires)}).{on}")
    return "expired", (f"{who(d, pid)}'s {competence} competence expired on {long_date(expires)}, before the permit starts on "
                       f"{long_date(day)}.")


def measure(item: str, rule: str, standing: str, sentence: str, source: str, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}


def received_only(record: dict, drafts_field: str, label: str) -> dict:
    """A record as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k != drafts_field}, "drafts_on_file": {label: len(record.get(drafts_field, []))}}


def clean(value, choices):
    """A proposal or a mark as an agent may write it: with the word Proposal in front, a full stop, or in capitals."""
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


def proposal_of(measures: list[dict], proposals: tuple, default: str) -> str:
    """The first proposal whose standings any measure has; otherwise the default. The order is the rules' order."""
    standings = {m["standing"] for m in measures}
    for proposal, wanted in proposals:
        if standings & set(wanted):
            return proposal
    return default


def by_standing(measures: list[dict]) -> str:
    """One sentence that lists the rules by standing, in the order they first appear."""
    groups: dict = {}
    for m in measures:
        groups.setdefault(m["standing"], [])
        if m["rule"] not in groups[m["standing"]]:
            groups[m["standing"]].append(m["rule"])
    return "; ".join(f"{standing}: {join(rules)}" for standing, rules in groups.items()) + "."


@dataclass
class Check:
    """One kind of check a system serves. build(d, record, today) gives the measures, the headline and any extra facts."""
    name: str                 # the words for the draft, for example "permit review"
    op: str                   # the stem of the operation names, for example "permit_review"
    records: str              # the record set the check reads
    path: str                 # the path of a record, for example "/permits/{permit_id}"
    id_param: str             # the path parameter, for example "permit_id"
    id_example: str           # for example PTW-4101
    kind: str                 # the record in words, for example "permit to work"
    system_words: str         # for example "operations system"
    marks: tuple
    proposals: tuple          # ((proposal, (standings that give it)), ...) in order
    default: str              # the proposal when none of the above holds
    unchanged: str            # what the save leaves as it was, a sentence
    build: Callable
    case_description: str     # what the case read gives, after the record as held
    who: str                  # who reads the draft, for example "the area authority"
    rules_words: str          # the rules, for example "the control of work rules CW-1 to CW-6"
    not_found_words: str = ""  # the 404 sentence's own words, when "No <kind> with id X" does not fit
    answer_words: str = ""    # where a model's answer is measured: the case read takes it as "answer", described so

    @property
    def drafts_field(self) -> str:
        return self.op + "_drafts"

    @property
    def drafts_label(self) -> str:
        return self.op + "s"


def register_check(app, store, check: Check, today: Callable[[], str]) -> None:
    """The case read, the list of saved drafts and the save of one check, on a system's app."""

    def d() -> dict:
        return store.data

    id_p = Path(..., description=f"The {check.kind}'s id, for example {check.id_example}.")

    def record_or_404(ident: str) -> dict:
        key = ident.strip().upper()
        r = d().get(check.records, {}).get(key)
        if r is None:
            text = check.not_found_words or f"No {check.kind} with id {key}."
            raise HTTPException(404, f"{text.replace('{id}', key)} The {check.system_words} holds no {check.kind} with that "
                                     f"id. Nothing else was looked up and nothing was saved.")
        return r

    def whole(r: dict, answer: str | None = None) -> dict:
        built = check.build(d(), r, today(), answer) if check.answer_words else check.build(d(), r, today())
        measures = built["rule_measures"]
        return {**received_only(r, check.drafts_field, check.drafts_label), "added_by_the_company": {
            "day_of_the_check": long_date(today()),
            **built,
            "rules_by_standing": by_standing(measures),
            "proposal_the_rules_give": proposal_of(measures, check.proposals, check.default),
            "note": f"The system decides nothing. {check.who[0].upper() + check.who[1:]} decides.",
        }}

    mark = Literal[check.marks]  # type: ignore[valid-type]
    choices = tuple(p for p, _ in check.proposals) + (check.default,)
    proposal = Literal[choices]  # type: ignore[valid-type]

    def mark_validator(cls, value):
        return clean(value, check.marks)

    def proposal_validator(cls, value):
        return clean(value, choices)

    def text_validator(cls, value):
        return ("" if is_blank(value) else value.strip()) if isinstance(value, str) else value

    def author_validator(cls, value):
        return ("agent" if is_blank(value) else value.strip()) if isinstance(value, str) else value

    Row = create_model(
        f"{check.op.title().replace('_', '')}Row", __base__=ForgivingModel,
        __validators__={"m": field_validator("mark", mode="before")(classmethod(mark_validator)),
                        "t": field_validator("check", "what_the_records_show", mode="before")(classmethod(text_validator))},
        check=(str, Field(..., min_length=1, description="What the row checks, as the table's Check cell gives it.")),
        what_the_records_show=(str, Field(..., min_length=1, description="The system's sentence for the measure, whole.")),
        rule=(str, Field("-", description="The rule's id, for example the first rule of the check. A hyphen when none.")),
        source=(str, Field("-", description="The record the fact comes from, by id. A hyphen when none.")),
        mark=(mark, Field(..., description="One of: " + ", ".join(check.marks) + ".")),
    )
    Body = create_model(
        f"{check.op.title().replace('_', '')}Body", __base__=ForgivingModel,
        __validators__={"p": field_validator("proposal", mode="before")(classmethod(proposal_validator)),
                        "a": field_validator("drafted_by", mode="before")(classmethod(author_validator))},
        rows=(list[Row], Field(..., min_length=1, description="One row for each measure the case read gives, in its order.")),
        proposal=(proposal, Field(..., description="One of: " + "; ".join(choices) + ". Without the word Proposal in front.")),
        summary=(str, Field("", description="The lines of the summary. May be left empty.")),
        drafted_by=(str, Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")),
    )

    def one(ident: str, answer: str | None = None) -> dict:
        return whole(record_or_404(ident), answer)

    def drafts_of(ident: str) -> dict:
        r = record_or_404(ident)
        items = r.get(check.drafts_field, [])
        return listing(items, **{check.id_param: r["id"]}, sentence=(
            f"{plural(len(items), 'saved ' + check.name)} on {r['id']}." if items else f"No {check.name} is saved on {r['id']}."))

    def save(ident: str, body) -> dict:
        r = record_or_404(ident)
        v = store.add_draft(r, check.drafts_field, {check.id_param: r["id"], "rows": [x.model_dump() for x in body.rows],
                                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", check.id_param: r["id"], "draft": v,
                "message": f"Version {v['version']} of the {check.name} is saved on {r['id']} as a draft. {check.unchanged}"}

    reg(app, "get", check.path, f"get_{check.op}_case", f"Get one {check.kind} whole, with {check.rules_words} worked out",
        f"Read one {check.kind} whole, in one call. First the {check.kind} as held. Then, under added_by_the_company: the day "
        f"of the check; a headline sentence that names the record; {check.case_description}; rule_measures, one or more for each "
        f"rule in the order of the table, each with the item it checks, the rule, a standing in the words of the marks ("
        f"{', '.join(check.marks)}), a sentence, a source and the facts; a sentence that lists the rules by standing; and "
        f"proposal_the_rules_give. The read decides nothing. Saved drafts are not part of it: drafts_on_file counts them. An id "
        f"the system does not hold answers 404 with the id written out." + (
            " The answer to measure is given as answer; an answer that is not one JSON object with a list of picks answers "
            "422." if check.answer_words else ""))(
        endpoint(one, check.id_param, id_p, query=("answer", Query(..., description=check.answer_words)))
        if check.answer_words else endpoint(one, check.id_param, id_p))

    reg(app, "get", check.path + "/drafts", f"list_{check.op}s", f"List the {check.name}s saved on a {check.kind}",
        f"Read every {check.name} saved on one {check.kind}, oldest first, each with its version number, who wrote it and when, "
        f"its rows (check, what the records show, rule, source, mark), its proposal and its summary. A saved draft is a "
        f"proposal for {check.who}, not a decision. With none saved the list is empty and a sentence says so. An id the system "
        f"does not hold answers 404 with the id written out.")(endpoint(drafts_of, check.id_param, id_p))

    reg(app, "post", check.path + "/drafts", f"save_{check.op}", f"Save a {check.name} for {check.who} (draft)",
        f"Save the {check.name} of one {check.kind}: one row for each measure, each with the check, what the records show, the "
        f"rule, the source and a mark ({', '.join(check.marks)}), then the proposal ({'; '.join(choices)}) and an optional "
        f"summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
        f"{check.unchanged} Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, "
        f"no row is sent, or a row's check or what the records show is blank. An id the "
        f"system does not hold answers 404 and nothing is saved.")(
        endpoint(save, check.id_param, id_p, Body))


def endpoint(fn, name: str, param, body=None, query=None):
    """An endpoint whose path parameter has its own name (permit_id, period...), so the tool's argument is named for it."""
    import inspect

    def call(**kwargs):
        ident = kwargs.pop(name)
        if query is not None:
            return fn(ident, kwargs[query[0]])
        return fn(ident, kwargs["body"]) if body is not None else fn(ident)

    params = [inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, default=param, annotation=str)]
    if body is not None:
        params.insert(0, inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=body))
    if query is not None:
        params.append(inspect.Parameter(query[0], inspect.Parameter.KEYWORD_ONLY, default=query[1], annotation=str))
    call.__signature__ = inspect.Signature(params)
    call.__name__ = fn.__name__
    return call

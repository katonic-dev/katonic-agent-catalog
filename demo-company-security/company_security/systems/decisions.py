"""What the changes of every system share: a change is a decision on a record, made in the name of a member of staff and
refused when a rule or a record forbids it.

This file is the same in each department service of the company, and it names nothing of the service it stands in. The
rules of who decides are records, held in the sets whose names end in _authority_rules, and each rule carries its own id.

A change checks in this order, and the first check that fails refuses it: the form of the request (422, by the types
below), the record and the person (404), then with 409 a decision already made, the role, the person's own request, the
draft it rests on, and the business rule. A refusal gives the reason, ends with the closing sentence of the operation,
such as "Nothing was granted.", and changes nothing. A part looks a read up when a change is called and not in install:
the parts are installed in name order, so the read may not be there yet.
"""

import json
import re
from datetime import datetime
from typing import Annotated, Callable, ClassVar

from fastapi import FastAPI
from pydantic import AfterValidator, BeforeValidator, ConfigDict, Field, model_validator

from ..common import ForgivingModel, conflict, listing, not_found, reg
from ..seed_common import at, long_date
from ..seed_register import employee_of, named
from .shared import HALF_A_PAIR, is_blank, join, plain, plural

RULE_SETS = "_authority_rules"
IN_PLACE = "line manager, in place of the "  # how the role of a person who stands in for a holder is written
CLOSING = "Nothing was changed."  # the end of a refusal of the form, which no operation words for itself
FEWEST_CHARACTERS = 10  # of a reason


# ------------------------------------------------------------------ the fields of a change

def _whole(value):
    if isinstance(value, str) and HALF_A_PAIR.search(value):
        raise ValueError(f"the text holds half of a character pair, which cannot be written. {CLOSING}")
    return value


def _staff_id(value):
    return value.strip().upper() if isinstance(_whole(value), str) else value


def _shown(value):
    if isinstance(_whole(value), str) and is_blank(value):
        raise ValueError(f"this text is blank. {CLOSING}")
    return value


def _optional(value):
    """A text that may be left out. One that shows nothing is taken as left out."""
    return "" if isinstance(_whole(value), str) and is_blank(value) else value


def characters_shown(text: str) -> int:
    """How many characters a reader sees, a run of spaces counted once."""
    return len(" ".join("".join(" " if c.isspace() else "" if is_blank(c) else c for c in text).split()))


def _reason(value):
    value = _optional(value)
    if isinstance(value, str) and value and characters_shown(value) < FEWEST_CHARACTERS:
        raise ValueError(f"a reason has at least {FEWEST_CHARACTERS} characters. {CLOSING}")
    return value


def _number(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)  # JSON may write 1 as 1.0
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"a whole number is asked for. {CLOSING}")
    return value


def written_as(form: str, example: str) -> Callable:
    """The check of a day or a time sent as text: written as the example is, figure for figure and mark for mark, and one
    the calendar and the clock have. The text is held against the example and is not written again from the day read:
    some systems write a year below 1000 again without its zeros, and 0001-01-01 is a day in this form."""
    shape = re.compile("".join("[0-9]" if c.isdigit() else re.escape(c) for c in example))

    def check(value):
        try:
            if isinstance(value, str) and shape.fullmatch(value) and datetime.strptime(value, form):
                return value
        except ValueError:
            pass
        raise ValueError(f"a day or time written as {example} is asked for. {CLOSING}")
    return check


# A bound or a pattern stands before the check in front of it, so that the tool definition shows it.
StaffId = Annotated[str, Field(pattern="^EMP-[0-9]{4}$"), BeforeValidator(_staff_id), Field(
    description="The employee id of the member of staff who decides, for example EMP-3018. "
                "The register gives the name and the title.")]
Text = Annotated[str, BeforeValidator(_shown)]  # a text that must show something: a title, a name
Note = Annotated[str, BeforeValidator(_optional), Field(description="A note to keep with the decision. May be left out.")]
Reason = Annotated[str, BeforeValidator(_reason), Field(
    description=f"Why, in at least {FEWEST_CHARACTERS} characters. May be left out where the decision needs none.")]
Whole = Annotated[int, Field(ge=1), BeforeValidator(_number)]  # from 1
Version = Annotated[Whole, Field(description="The version number of the saved draft the decision rests on.")]
Day = Annotated[str, BeforeValidator(written_as("%Y-%m-%d", "2027-02-28")), Field(examples=["2027-02-28"])]
Minute = Annotated[str, BeforeValidator(written_as("%Y-%m-%dT%H:%M", "2027-02-28T09:30")), Field(examples=["2027-02-28T09:30"])]


def _if_any(check: Callable) -> Callable:
    """The check of a field that may be left out. A text that shows nothing is taken as left out."""
    return lambda value: "" if isinstance(_whole(value), str) and is_blank(value) else check(value)


_clock = written_as("%H:%M", "09:30")
Clock = Annotated[str, BeforeValidator(_clock), Field(examples=["09:30"], description=(
    "The time of day it is done, on the company date, written HH:MM. The company has no clock of its own."))]
# The same two fields where only some decisions need them. The operation asks for the one its decision needs.
ClockIfAny = Annotated[str, BeforeValidator(_if_any(_clock)), Field(examples=["09:30"])]
StaffIdIfAny = Annotated[str, Field(pattern="^(EMP-[0-9]{4})?$"), BeforeValidator(_if_any(_staff_id))]


class Pick(ForgivingModel):
    """One pick of the answer a draft rests on, as the review read takes it."""

    model_config = ConfigDict(extra="forbid")
    item: Text = Field(..., description="The item the pick is for, as the question read names it.")
    choice: Text = Field(..., description="The choice picked, in the words of the item's list.")
    quote: Annotated[str, BeforeValidator(_optional)] = Field(
        "", description="The words of the record the pick rests on. May be left out where the pick rests on none.")


def _each_once(picks: list) -> list:
    seen = set()
    for p in picks:
        if plain(p.item) in seen:
            raise ValueError(f'the picks give "{p.item[:80]}" twice, and one pick is asked for each item. {CLOSING}')
        seen.add(plain(p.item))
    return picks


Picks = Annotated[list[Pick], Field(min_length=1), AfterValidator(_each_once), Field(
    description="The picks the draft rests on, one for each item, the same as were sent to the review read. The system "
                "measures them again.")]


class StaffBody(ForgivingModel):
    """The body of a change. A change adds its own fields, and names in reason_needed_to the decisions that always need
    a reason."""

    reason_needed_to: ClassVar[tuple] = ()
    decided_by: StaffId

    @model_validator(mode="after")
    def _reason_given(self):
        if getattr(self, "decision", None) in self.reason_needed_to and not getattr(self, "reason", ""):
            raise ValueError(f"reason: to {self.decision} needs a reason. {CLOSING}")
        return self


# ------------------------------------------------------------------ the record and the person

def record_or_404(records: dict, kind: str, ident: str, closing: str) -> dict:
    """The record of a set by its id, as held, or 404."""
    ident = ident.strip().upper()
    if ident not in records:
        raise not_found(kind, ident, f"The system holds no {kind} with that id. {closing}")
    return records[ident]


def person_or_404(d: dict, employee_id: str, closing: str) -> dict:
    """The employee as the register holds them, or 404."""
    e = employee_of(d, employee_id)
    if e is None:
        raise not_found("employee", employee_id, f"The register holds no person with that id. {closing}")
    return e


# ------------------------------------------------------------------ who decides

def authority_rules(d: dict) -> dict:
    """Every rule of who decides, of every system, by id."""
    return {i: r for name in sorted(d) if name.endswith(RULE_SETS) for i, r in d[name].items()}


def own_request_rule(d: dict) -> dict:
    """The one rule that stands for every change: nobody decides on their own request. It names no operation."""
    rule, = [r for r in authority_rules(d).values() if not r["operation_id"]]
    return rule


def found(d: dict, who: str, record: dict) -> list:
    """The employee ids one `who` of a rule gives for a record. It is an employee id (EMP-3018); "title" and a title of
    the register; a field of the record (assignee_id); or a field of a record that a field names, read from the right:
    "manager_id of rg_employees of for" is the line manager of the person in the record's field `for`."""
    if who.startswith("EMP-"):
        return [who]
    if who.startswith("title "):
        return sorted(e["id"] for e in d["rg_employees"].values() if e["title"] == who[len("title "):])
    *steps, field = who.split(" of ")
    value = record.get(field)
    while steps:
        name = steps.pop()
        value = (d[name].get(value) or {}).get(steps.pop())
    return [value] if value else []


def holders(d: dict, rule: dict, record: dict, roles: tuple | None = None) -> list:
    """Who holds a decision on a record by a rule: one {as, employee_id} for each person. `roles` names the roles that
    hold it in this case. Left out, they are the roles of the rule with no `when`, the words that say when a role holds
    it in place of the first."""
    return [{"as": h["as"], "employee_id": e} for h in rule["held_by"]
            if (h["as"] in roles if roles is not None else not h.get("when")) for e in found(d, h["who"], record)]


def must_hold(d: dict, rule_id: str, record: dict, employee_id: str, closing: str, roles: tuple | None = None) -> str:
    """The role in which the person decides, or 409 with who holds the decision."""
    held = holders(d, authority_rules(d)[rule_id], record, roles)
    for h in held:
        if h["employee_id"] == employee_id:
            return h["as"]
    title = (employee_of(d, employee_id) or {}).get("title") or "no title"
    who = " or ".join(f"the {h['as']}, {named(d, h['employee_id'])}" for h in held) or "nobody the records name"
    raise conflict(f"{named(d, employee_id)}, {title}, does not hold this decision. By {rule_id} it is held by {who}. "
                   f"{closing}")


def not_own(d: dict, record: dict, fields: dict, employee_id: str, closing: str, instead: str = "") -> None:
    """409 when the person decides on their own request. `fields` gives, for each field of the record that names a
    person, what that person is to it: {"asked_by": "asked for ARQ-6011"}. `instead` is a sentence on who decides."""
    for field, words in fields.items():
        if record.get(field) == employee_id:
            raise conflict(" ".join(x for x in (f"{named(d, employee_id)} {words}, and nobody decides on their own request "
                                                f"({own_request_rule(d)['id']}).", instead, closing) if x))


def once(d: dict, record: dict, closing: str, field: str = "decision", item: str | None = None) -> None:
    """409 when the decision is made. With `item`, the field is a list and the decision is the one on that item."""
    made = record.get(field) if item is None else next((x for x in record.get(field, []) if x["item"] == item), None)
    if made:
        on = record["id"] if item is None else f"{item} in {record['id']}"
        raise conflict(f"A decision is already recorded on {on}, by {named(d, made['decided_by'])} on "
                       f"{long_date(made['decided_on'])}: {made['decision']}. {closing}")


def must_decide(d: dict, rule_ids: tuple, record: dict, own: dict, employee_id: str, closing: str,
                roles: tuple | None = None) -> tuple:
    """must_hold and not_own in one, where the line manager stands in: the role in which the person decides and the ids
    of the rules it rests on, or 409. Any of `rule_ids` may give the role. `own` is the `fields` of not_own. Where a
    holder may not decide because the record is their own, the holder of the rule that stands for every change does,
    which is their line manager; where it is that person's own as well, the next line manager."""
    rules, first = authority_rules(d), own_request_rule(d)
    theirs = {record[f] for f in own if record.get(f)}

    def in_place_of(e):
        passed = set()
        while e in theirs and e not in passed:
            passed.add(e)
            e = next((x for h in first["held_by"] for x in found(d, h["who"], {"employee_id": e})), None)
        return None if e in theirs else e

    held = []  # rule id, the role, who holds it, whether as a stand-in
    for i in rule_ids:
        for h in holders(d, rules[i], record, roles):
            e = h["employee_id"]
            if e == employee_id and e in theirs:
                other = in_place_of(e)
                not_own(d, record, own, e, closing, f"Their line manager decides: {named(d, other)}." if other else "")
            held.append((i, IN_PLACE + h["as"], in_place_of(e), True) if e in theirs else (i, h["as"], e, False))
    for i, role, e, stands_in in sorted(held, key=lambda x: x[3]):  # a role of one's own before a stand-in's
        if e == employee_id:
            return role, [i, first["id"]] if stands_in else [i]
    title = (employee_of(d, employee_id) or {}).get("title") or "no title"
    by = []
    for i in rule_ids:
        who = " or ".join(f"the {role}, {named(d, e)}" for r, role, e, _ in held if r == i and e) or "nobody the records name"
        by.append(f"{i} it is held by {who}")
    raise conflict(f"{named(d, employee_id)}, {title}, does not hold this decision. By {', and by '.join(by)}. {closing}")


# ------------------------------------------------------------------ two approvals on one record

def _role_of(held_as: str) -> str:
    return held_as.removeprefix(IN_PLACE)


def approval_open(d: dict, record: dict, employee_id: str, held_as: str, closing: str, field: str = "approvals") -> None:
    """409 when this person has given an approval of the record, or the approval of this role is given. Each approval a
    record needs is given by another person."""
    for made in record.get(field, []):
        if made["decided_by"] == employee_id:
            raise conflict(f"{named(d, employee_id)} gave an approval of {record['id']} on {long_date(made['decided_on'])}, "
                           f"and each approval is given by another person. {closing}")
        if _role_of(made["as"]) == _role_of(held_as):
            raise conflict(f"The approval of the {_role_of(held_as)} is already recorded on {record['id']}, by "
                           f"{named(d, made['decided_by'])} on {long_date(made['decided_on'])}. {closing}")


def approvals_awaited(record: dict, roles: tuple, field: str = "approvals") -> list:
    """The roles, of those whose approval the record needs, that have not given it. None left means it is granted."""
    given = {_role_of(made["as"]) for made in record.get(field, [])}
    return [r for r in roles if r not in given]


# ------------------------------------------------------------------ the draft a decision rests on

def saved_draft(record: dict, field: str, version: int, what: str, closing: str) -> dict:
    """The saved version of a draft, or 409."""
    held = record.get(field, [])
    draft = next((x for x in held if x["version"] == version), None)
    if draft is None:
        saved = f"The saved versions are {join(x['version'] for x in held)}." if held else "None is saved."
        raise conflict(f"{record['id']} has no saved {what} with version {version}. {saved} {closing}")
    return draft


def _starts_with(text: str, item: str) -> bool:
    """Whether a row's item is about this item: its id, then the end or a character that cannot carry an id on. So a
    row on R-10 or on R-1.2 is not one on R-1."""
    return bool(re.match(re.escape(" ".join(item.split())) + r"(?!\w)(?![-.]\w)", " ".join(text.split()), re.I))


def draft_agrees(draft: dict, measures: list, closing: str, item: str | None = None) -> None:
    """409 on the first mark of the draft that differs from the present standing of its item, on an item with no row and
    on a row about nothing measured. With `item`, only the rows on that item are compared."""
    version = f"Version {draft['version']}"
    rows: dict = {}
    for row in draft["rows"]:
        names = [m["item"] for m in measures if _starts_with(row["item"], m["item"])]
        rows.setdefault(max(names, key=len) if names else None, []).append(row)
    if item is None and None in rows:
        raise conflict(f'{version} has a row on "{rows[None][0]["item"][:60]}", which the system does not measure here. '
                       f"{closing}")
    for m in measures:
        if item is not None and m["item"] != item:
            continue
        if m["item"] not in rows:
            raise conflict(f"{version} has no row on {m['item']}, and the records now show {m['standing']}: {m['sentence']} "
                           f"{closing}")
        for row in rows[m["item"]]:
            if row["mark"] != m["standing"]:
                raise conflict(f"{version} marks {m['item']} {row['mark']}, and the records now show {m['standing']}: "
                               f"{m['sentence']} {closing}")


def rests_on_the_picks(draft: dict, measures: list, closing: str) -> None:
    """409 when a row of the draft does not name the choice picked for its item. Two choices of one list may have the same
    standing, so the marks alone would let a draft carry a decision on picks it was not written from. A measure of a pick
    gives the choice as the fact `picked`, and its sentence, which the row repeats, names it."""
    for m in measures:
        picked = m["facts"].get("picked")
        for row in draft["rows"] if picked else ():
            if _starts_with(row["item"], m["item"]) and plain(picked) not in plain(row["what_the_records_show"]):
                raise conflict(f"Version {draft['version']} does not rest on the picks sent: its row on {m['item']} does not "
                               f"name {picked}, which the picks give. {closing}")


def quotes_hold(draft: dict, entries: dict, closing: str, fault: Callable, marks: tuple = ("proposed",)) -> dict:
    """The words a draft quotes, by the item of their row, or 409 when they are not in the note they name. A row with one
    of `marks` rests on words: its source ends with the note's number, and its text holds the words in double quotes.
    `entries` gives the notes' words by number, and `fault(quote, text, missing)` is the check of the system's own read:
    why the words do not stand in the text, or None."""
    held = {}
    for row in draft["rows"]:
        if row["mark"] not in marks:
            continue
        note = (row["source"].split() or [""])[-1].upper()
        quote = re.search(r'"(.*)"', row["what_the_records_show"], re.S)
        about = f"Version {draft['version']}, on {row['item'][:60]},"
        if note not in entries:
            raise conflict(f'{about} rests on "{row["source"][:60]}", which is not one of the {plural(len(entries), "note")} '
                           f"of the record. {closing}")
        if not quote:
            raise conflict(f"{about} quotes no words of {note}. {closing}")
        why = fault(quote[1], entries[note], f"{note} does not hold those words")
        if why:
            raise conflict(f'{about} quotes "{quote[1][:200]}", and {why}. {closing}')
        held[row["item"]] = {"note": note, "quote": quote[1]}
    return held


def measured(app: FastAPI, operation_id: str, *ids, **query) -> dict:
    """The answer of a read of this system, called through its route: the same measure, and the same 404. A query argument
    the read has is given by name, for a default is filled in only over HTTP."""
    route = next(r for r in app.routes if getattr(r, "operation_id", None) == operation_id)
    return route.endpoint(*ids, **query)


def answer_of(picks: list) -> str:
    """The picks of a change as the text the review read takes: measured(app, op, ident, answer=answer_of(picks))."""
    return json.dumps({"picks": [p.model_dump() for p in picks]})


# ------------------------------------------------------------------ the decision, written

def on_the_day(st, clock: str) -> str:
    """A time of the company date, written as the records write one: 09:30 -> 2026-11-30T09:30."""
    return at(st.settings.company_today, 0, clock)


def decide(st, record: dict, *, decision: str, decided_by: str, held_as: str, rule_ids: list,
           draft_version: int | None = None, reason: str = "", note: str = "", field: str = "decision",
           item: str | None = None, one_of_several: bool = False, **more) -> dict:
    """Write a decision on a record, in the one shape every change writes, and return it. With `item`, or as
    `one_of_several`, such as one of two approvals, it is added to the list in the field."""
    made = {**({"item": item} if item is not None else {}), "decision": decision, "decided_by": decided_by,
            "decided_on": st.settings.company_today.isoformat(), "as": held_as, "rule_ids": list(rule_ids),
            "draft_version": draft_version, "reason": reason or None, "note": note or None, **more}
    if item is not None or one_of_several:
        record.setdefault(field, []).append(made)
    else:
        record[field] = made
    st.save()
    return made


def refused_when(kind: str, closing: str, *reasons: str) -> str:
    """The end of a change's description: every refusal, in the order of the checks. `reasons` are those of 409."""
    return (f"Refused, and nothing is changed: 422 when a field is missing, unknown or not of its form, a text that is "
            f"needed is blank, or a text holds half of a character pair; 404 when the system holds no such {kind} or the "
            f"register no such person; 409 when {'; '.join(reasons)}. A refusal of 404 or 409 gives the reason and ends: {closing}")


def authority_read(app: FastAPI, st, system: str, *set_names: str) -> None:
    """Register the read of the rules of who decides in a system: its own sets, after the rule that stands for every
    change."""
    def get_authority_rules():
        d = st.data
        own = own_request_rule(d)
        rules = {own["id"]: own, **{i: r for name in set_names for i, r in d[name].items()}}
        items = [{**r, "held_now": [{"as": h["as"], "employee_id": e, "name": employee_of(d, e)["name"],
                                     "title": employee_of(d, e)["title"]}
                                    for h in r["held_by"] if h["who"].startswith(("EMP-", "title ")) for e in found(d, h["who"], {})]}
                 for r in rules.values()]
        return listing(items, sentence=f"{plural(len(items), 'rule')} {'says' if len(items) == 1 else 'say'} who decides in "
                                       f"this system. {own['id']} stands for every change.")

    reg(app, "get", "/authority-rules", f"get_{system}_authority_rules", "Get the rules of who decides",
        "Read the rules that say who decides in this system, each with its id, title and words; operation_id, the change it "
        "is for (none for the rule that stands for every change); decision, what is decided; held_by, a list with each role "
        "that holds the decision (as), how the person is found (who: an employee id, a title, a field of the record, or a "
        "field of a record it names) and, for a role that holds it only at times, when; limit, a figure the rule sets, or "
        "none; and held_now, the employee id, name and title of each holder who is the same for every record. A holder who "
        "depends on the record is not in held_now: the refusal of the change names that person. It reads only.")(get_authority_rules)

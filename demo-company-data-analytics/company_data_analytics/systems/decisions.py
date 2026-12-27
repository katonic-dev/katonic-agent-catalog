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
import math
import re
from datetime import datetime
from typing import Annotated, Callable, ClassVar

from fastapi import FastAPI
from pydantic import AfterValidator, BeforeValidator, ConfigDict, Field, model_validator

from ..common import ForgivingModel, conflict, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import employee_of, management_line, named
from .shared import HALF_A_PAIR, is_blank, join, plural

RULE_SETS = "_authority_rules"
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


def _figure(value):
    try:
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            return value
    except OverflowError:  # a whole number past what a figure holds
        pass
    raise ValueError(f"a figure is asked for. {CLOSING}")


def _record_id(value):
    return _shown(value).strip().upper() if isinstance(value, str) else value


def each_once(field: str) -> Callable:
    """The check of a list of rows: no two rows are on the same thing, which the field of a row names."""
    def check(rows):
        seen = set()
        for row in rows:
            name = " ".join(getattr(row, field).split())
            if name.casefold() in seen:
                raise ValueError(f"{name[:80]} is given twice, and one row is asked for each. {CLOSING}")
            seen.add(name.casefold())
        return rows
    return check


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
Clock = Annotated[str, BeforeValidator(written_as("%H:%M", "14:30")), Field(examples=["14:30"])]  # a time of the company date
Figure = Annotated[float, BeforeValidator(_figure)]  # an amount or a share. The change sets its bounds
RecordId = Annotated[str, BeforeValidator(_record_id)]  # the id of a record, kept in capitals


class RowBody(ForgivingModel):
    """One row of a list in the body of a change. A field it does not have is refused, as one of the body is."""

    model_config = ConfigDict(extra="forbid")


class Pick(RowBody):
    """One pick of a model's answer, as the read that measures the answer takes it."""

    item: Text = Field(..., description="What the pick is for, as the question names it.")
    choice: Text = Field(..., description="The choice picked from the closed list of the item.")
    quote: Note = Field("", description="The words of the record the pick rests on, word for word.")


Picks = Annotated[list[Pick], AfterValidator(each_once("item")), Field(
    description="The picks the saved draft rests on: the answer its read measured, one pick for each item.")]


def answer_of(picks: list) -> str:
    """The picks as the answer the read measures, for the query argument `answer`."""
    return json.dumps({"picks": [p.model_dump() for p in picks]})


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


def deciders(d: dict, record: dict, rules: dict, own: tuple = ()) -> list:
    """Every decision a case needs, one {as, rule_ids, employee_id} for each person who must make it. `rules` gives for
    each rule id the roles that hold it in this case, or None for the roles with no `when`. One person named by two rules
    decides once, for both. `own` holds the ids of the people whose own request, proposal or access it is. In the place
    of such a person stands their line manager, or the next manager up where that one is in `own` or already decides in
    another role; stands_in_for then says for whom. A role nobody holds stays in the list with no employee_id, so what it
    must decide is never taken as decided."""
    held: list = []
    for rule_id, roles in rules.items():
        for h in authority_rules(d)[rule_id]["held_by"]:
            if h["as"] not in roles if roles is not None else h.get("when"):
                continue
            for e in found(d, h["who"], record) or [None]:
                seat = next((s for s in held if e and s["employee_id"] == e), None)
                if seat is None:
                    held.append({"as": h["as"], "rule_ids": [rule_id], "employee_id": e})
                    continue
                seat["rule_ids"].append(rule_id)
                if h["as"] not in seat["as"].split(" and "):
                    seat["as"] += f" and {h['as']}"
    taken = {s["employee_id"] for s in held} | set(own)
    for s in held:
        if s["employee_id"] in own:
            manager = next((m["id"] for m in management_line(d, s["employee_id"]) if m["id"] not in taken), None)
            taken.add(manager)
            s.update({"as": f"line manager of the {s['as']}", "employee_id": manager, "stands_in_for": s["employee_id"],
                      "rule_ids": [*s["rule_ids"], own_request_rule(d)["id"]]})
    return held


def must_decide(d: dict, held: list, employee_id: str, closing: str) -> dict:
    """The person's place among the deciders, or 409: with who decides instead where it is the person's own request, and
    with who holds the decision otherwise."""
    def who(s: dict) -> str:
        return f"the {s['as']}, {named(d, s['employee_id']) if s['employee_id'] else 'whom the records do not name'}"

    for s in held:
        if s["employee_id"] == employee_id:
            return s
    for s in held:
        if s.get("stands_in_for") == employee_id:
            raise conflict(f"{named(d, employee_id)} would decide on their own request, and nobody does "
                           f"({own_request_rule(d)['id']}). It is decided by {who(s)}. {closing}")
    title = (employee_of(d, employee_id) or {}).get("title") or "no title"
    rules = join(dict.fromkeys(r for s in held for r in s["rule_ids"]))
    raise conflict(f"{named(d, employee_id)}, {title}, does not hold this decision. By {rules} it is held by "
                   f"{join(who(s) for s in held) if held else 'nobody the records name'}. {closing}")


def given_once(d: dict, record: dict, employee_id: str, closing: str, field: str = "approvals",
               item: str | None = None) -> None:
    """409 when the person has given one of the approvals a record needs, on the item where one is named: two approvals
    are never one person's."""
    made = next((x for x in record.get(field, []) if x["decided_by"] == employee_id and x.get("item") == item), None)
    if made:
        on = record["id"] if item is None else f"{item} in {record['id']}"
        raise conflict(f"{named(d, employee_id)} already decided on {on}, on {long_date(made['decided_on'])}: "
                       f"{made['decision']}. {closing}")


def still_to_decide(held: list, record: dict, field: str = "approvals", item: str | None = None) -> list:
    """The deciders whose approval is not yet on the record."""
    given = {x["decided_by"] for x in record.get(field, []) if x.get("item") == item}
    return [s for s in held if s["employee_id"] not in given]


def once(d: dict, record: dict, closing: str, field: str = "decision", item: str | None = None) -> None:
    """409 when the decision is made. With `item`, the field is a list and the decision is the one on that item."""
    made = record.get(field) if item is None else next((x for x in record.get(field, []) if x["item"] == item), None)
    if made:
        on = record["id"] if item is None else f"{item} in {record['id']}"
        raise conflict(f"A decision is already recorded on {on}, by {named(d, made['decided_by'])} on "
                       f"{long_date(made['decided_on'])}: {made['decision']}. {closing}")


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


# ------------------------------------------------------------------ the decision, written

def decide(st, record: dict, *, decision: str, decided_by: str, held_as: str, rule_ids: list,
           draft_version: int | None = None, reason: str = "", note: str = "", field: str = "decision",
           item: str | None = None, one_of_several: bool = False, items: list | None = None, **more) -> dict:
    """Write a decision on a record, in the one shape every change writes, and return it. With `item`, or as
    `one_of_several`, such as one of two approvals, it is added to the list in the field. `items` names every item
    of the record that needs a decision: once each has one, the record's status is decided."""
    made = {**({"item": item} if item is not None else {}), "decision": decision, "decided_by": decided_by,
            "decided_on": st.settings.company_today.isoformat(), "as": held_as, "rule_ids": list(rule_ids),
            "draft_version": draft_version, "reason": reason or None, "note": note or None, **more}
    if item is not None or one_of_several:
        record.setdefault(field, []).append(made)
    else:
        record[field] = made
    if items is not None and set(items) <= {x.get("item") for x in record[field]}:
        record["status"] = "decided"
    st.save()
    return made


def decided_elsewhere(records: list, still_open: Callable) -> str:
    """Mark as decided each of these other records that a change leaves with nothing to decide, for the change closed its
    last open item: a grant revoked in another recertification, a record merged on another review. Give the sentence for
    the message, or no text. `records` are those that hold the item closed, and `still_open(record)` gives the items
    that still need a decision there. It is called once the change is written on the item and before `decide`, which
    saves."""
    closed = [r for r in records if r["status"] != "decided" and not still_open(r)]
    for r in closed:
        r["status"] = "decided"
    if not closed:
        return ""
    return (f" {join(r['id'] for r in closed)} {'has' if len(closed) == 1 else 'have'} nothing left to decide, so "
            f"{'its status' if len(closed) == 1 else 'the status of each'} is decided.")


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

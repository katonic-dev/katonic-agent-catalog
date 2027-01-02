"""The five tools of the Salesforce door that create, change and delete.

Every handler takes the same path. It finds the object and the record, checks the body against the schema (checked),
makes the change on a copy of the records it touches (Trial), adds what the company's own records say of such a change
(settle: histories, states, totals), asks whether the record is whole (whole), whether a rule stands against it and
whether the company can still read it (judge), and only then puts the copies in the place of the records (keep).
A refusal anywhere on the way leaves the company as it was, and uses no number for a new record.

rules.py holds the company's rules. objects.py holds how a field stands in the company's record. README.md beside this
file says what is refused and why.
"""

from __future__ import annotations

import difflib
import math
import re
from datetime import date

from ...systems.sales_deals import price_in_force
from ...systems.sales_shared import amt, cents_of, join
from ..door import Call
from . import ids, rules
from .objects import CLOSED, PLANNED, CannotHold, Org, line_numbers, line_place
from .schema import NUMBER_TYPES
from .shared import follow, org_for, refuse, shown, the_object, the_record

FIRST_NUMBER = 9001  # new records are numbered from here, away from the starting data and the arrivals
KEYS = {  # object -> the counter of its new records, the letters their keys start with
    "Account": ("salesforce-account", "ACC"), "Contact": ("salesforce-contact", "CON"),
    "Lead": ("salesforce-lead", "LD"), "Opportunity": ("salesforce-opportunity", "OPP"),
    "Quote": ("salesforce-quote", "QUO"), "Task": ("salesforce-activity", "ACT"),
    "Event": ("salesforce-activity", "ACT"), "Note": ("salesforce-note", "MTN"), "Case": ("salesforce-case", "CASE"),
    "Order": ("salesforce-order", "BKO"),
}
PARENT_FIELD = {"OpportunityLineItem": "OpportunityId", "QuoteLineItem": "QuoteId"}
LAST_LINE = ids.SLOTS - 1        # the highest number of a line that an id can carry
MOST = 1_000_000_000             # a larger number is not an amount of money or a quantity
LONGEST = {"textarea": 32_000}   # every other text holds 255 characters
A_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
A_FLOAT_S_ERROR = 1e-9           # of a dollar: how far off a whole number of cents a sum like 0.1 + 0.2 may be
AN_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
A_DOMAIN = re.compile(r"[a-z0-9-]+(\.[a-z0-9-]+)+")

# Fields that a new record fills by itself and that cannot be emptied afterwards, beyond those the schema says it needs.
ALWAYS_HELD = {"Account": ("Website",), "Task": ("OwnerId",), "Event": ("OwnerId", "Kind__c"), "Note": ("OwnerId",),
               "Order": ("OwnerId",)}

# Where the value of a field that cannot be written comes from. One of an object first, then one of any object.
COMES_FROM = {
    ("Account", "Type"): "It follows from the register of customers.",
    ("Account", "Owner_History__c"): "It follows from OwnerId: each change of the owner is added.",
    ("Contact", "Name"): "Write FirstName and LastName.", ("Lead", "Name"): "Write FirstName and LastName.",
    ("Lead", "Qualified_At__c"): "It is set when Qualified_By__c is written or the lead becomes sales-ready.",
    ("Opportunity", "IsClosed"): "Write StageName.", ("Opportunity", "IsWon"): "Write StageName.",
    ("Opportunity", "State__c"): "Write StageName.", ("Opportunity", "LastStageChangeDate"): "Write StageName.",
    ("Opportunity", "Close_Reason_Date__c"): "It is set when Close_Reason__c is written.",
    ("Opportunity", "Close_Reason_By__c"): "It is set when Close_Reason__c is written.",
    ("Opportunity", "Close_Date_History__c"): "Write CloseDate: each change is added.",
    ("OpportunityLineItem", "Name"): "It is the name of the product: write Product2Id on create.",
    ("QuoteLineItem", "LineNumber"): "The door numbers the lines.",
    ("Quote", "Name"): "It is the quote's key.", ("Quote", "QuoteNumber"): "It is the quote's key.",
    ("Quote", "AccountId"): "It is the account of the opportunity: write OpportunityId on create.",
    ("Quote", "Subtotal"): "It is worked out from the lines: write QuoteLineItem records.",
    ("Quote", "Discount"): "It is worked out from the lines: write UnitPrice of a QuoteLineItem.",
    ("Quote", "TotalPrice"): "It is worked out from the lines: write QuoteLineItem records.",
    ("Quote", "CreatedById"): "It is the user who makes the quote.",
    ("Quote", "Quote_Date__c"): "It is the company's date on the day the quote is made.",
    ("Task", "Subject"): "It is the kind of the activity: write TaskSubtype.",
    ("Task", "Kind__c"): "Write TaskSubtype.", ("Task", "Status"): "It follows from ActivityDate.",
    ("Task", "IsClosed"): "It follows from ActivityDate.", ("Event", "Subject"): "Write Kind__c.",
    ("Note", "Title"): "It is made from the name of the writer.", ("Note", "Account__c"): "Write ParentId on create.",
    ("Case", "CaseNumber"): "It is the case's key.", ("Case", "IsClosed"): "Write Status.",
    ("Case", "ClosedDate"): "It is set when Status becomes closed.",
    ("Case", "Closed_By__c"): "It is the user who writes Status closed.",
    ("Order", "OrderNumber"): "It is the order's key.",
    ("Order", "CreatedDate"): "It is the day the company booked the order.",
    "Id": "The door gives it.", "External_Id__c": "The door gives it.", "IsDeleted": "Delete the record instead.",
    "AccountId": "It follows from WhatId.", "TotalPrice": "It is Quantity times UnitPrice.",
    "CreatedDate": "It is set when the record is made.", "LastModifiedDate": "It follows from the changes made.",
}


# ------------------------------------------------------------------ the body against the schema
def checked(org: Org, sobject, body: dict, creating: bool) -> dict:
    """The values of a call under the schema's own field names, each of the right kind. An empty text is no value."""
    if not body:
        raise refuse("REQUIRED_FIELD_MISSING", "body holds no field. Give at least one field name and its value.", [])
    given: dict = {}
    for name, value in body.items():
        field = sobject.field(name)
        if field is None:
            close = difflib.get_close_matches(str(name).lower()[:80], [n.lower() for n in sobject.fields], 3, 0.5)
            near = [n for n in sobject.fields if n.lower() in close]
            hint = f" Close in spelling: {', '.join(near)}." if near else ""
            raise refuse("INVALID_FIELD", f"{sobject.name} has no field {shown(name)}.{hint}", [shown(name)])
        if not (field.createable if creating else field.updateable):
            if field.createable or field.updateable:
                why = f"{field.name} can be given only when the record is {'changed' if creating else 'made'}."
            else:
                why = COMES_FROM.get((sobject.name, field.name)) or COMES_FROM.get(field.name) or \
                    "The company's own work sets it, not this door."
                why = f"{field.name} of {sobject.name} cannot be written. {why}"
            raise refuse("INVALID_FIELD_FOR_INSERT_UPDATE", why, [field.name])
        if field.name in given:
            raise refuse("INVALID_FIELD", f"{field.name} is given twice.", [field.name])
        given[field.name] = _value(org, field, value)
    needed = [f.name for f in sobject.fields.values() if f.createable and not f.nillable]
    if creating:
        lacks = [name for name in needed if given.get(name) is None]
        lacks += [name for name in ALWAYS_HELD.get(sobject.name, ()) if name in given and given[name] is None]
        code, told = "REQUIRED_FIELD_MISSING", f"A new {sobject.name} needs a value for"
    else:
        lacks = [name for name in (*needed, *ALWAYS_HELD.get(sobject.name, ())) if name in given and given[name] is None]
        code, told = "FIELD_INTEGRITY_EXCEPTION", f"The company cannot hold a record of {sobject.name} without"
    if lacks:
        raise refuse(code, f"{told} {join(lacks)}.", lacks)
    return given


def _value(org: Org, field, value):
    """One value, of the kind its field takes, or a refusal."""
    def wrong(asked: str):
        return refuse("INVALID_TYPE_ON_FIELD_IN_RECORD", f"{field.name} takes {asked}, not {shown(value)!r}.",
                      [field.name])

    if isinstance(value, str) and not value.strip():
        value = None  # the product holds an empty text as no value
    if value is None:
        return None
    if field.type == "boolean":
        if not isinstance(value, bool):
            raise wrong("true or false")
        return value
    if field.type in NUMBER_TYPES:
        return _number(field, value, wrong)
    if not isinstance(value, str):
        raise wrong("an id" if field.type == "reference" else "a text")
    if field.type == "reference":
        return _reference(org, field, value)
    if field.type == "date":
        try:
            if A_DATE.fullmatch(value):
                return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
        raise wrong("a date that exists, written YYYY-MM-DD")
    if field.type == "picklist":
        if value not in field.picklist:
            raise refuse("INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST",
                         f"{field.name} has no value {shown(value)!r}. Its values: {', '.join(field.picklist)}.",
                         [field.name])
        return value
    if len(value) > LONGEST.get(field.type, 255):
        raise refuse("STRING_TOO_LONG", f"{field.name} holds at most {LONGEST.get(field.type, 255)} characters; "
                                        f"{len(value)} are given.", [field.name])
    if field.type == "textarea":
        return value
    value = value.strip()
    if field.type == "email":  # the rule on the web domain (QL-6) reads what stands after the @
        if not AN_EMAIL.fullmatch(value):
            raise wrong("an email address")
        name, _, domain = value.partition("@")
        return f"{name}@{domain.lower()}"
    return value


def _number(field, value, wrong):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise wrong("a number")
    if not 0 <= value <= MOST:  # what is no number at all (NaN) fails this as well
        raise refuse("NUMBER_OUTSIDE_VALID_RANGE", f"{field.name} is from 0 to {MOST:,}; {str(value)[:40]} is not.",
                     [field.name])
    if field.type == "int" and value != int(value):
        raise wrong("a whole number")
    if field.type == "currency" and abs(value - round(value, 2)) > max(A_FLOAT_S_ERROR, 8 * math.ulp(value)):
        raise refuse("INVALID_TYPE_ON_FIELD_IN_RECORD",
                     f"{field.name}: the company holds money in whole cents, and {value} is not. "
                     f"Send {cents_of(1, value) / 100:.2f}.", [field.name])
    return value


def _reference(org: Org, field, value: str) -> str:
    if not ids.is_id(value):
        raise refuse("MALFORMED_ID", f"{field.name} takes an id of 15 or 18 letters and digits; "
                                     f"{shown(value)!r} is none.", [field.name])
    target = ids.object_of(value)
    if target is not None and target not in field.reference_to:
        raise refuse("FIELD_INTEGRITY_EXCEPTION", f"{field.name} takes the id of {' or '.join(field.reference_to)}, not of "
                                                  f"{target}.", [field.name])
    if target is None or org.row(target, value) is None:
        raise refuse("INVALID_CROSS_REFERENCE_KEY", f"{field.name}: there is no record with the id {value}.", [field.name])
    return ids.full(value)


# ------------------------------------------------------------------ the change on a copy
def apart(value):
    """A copy that shares nothing with the original, and nothing inside itself."""
    if isinstance(value, dict):
        return {key: apart(each) for key, each in value.items()}
    return [apart(each) for each in value] if isinstance(value, list) else value


class Trial:
    """The company's data with one change in it. Only the records the change touches are copies: the rest is the
    company's own, which the checks read and never write."""

    def __init__(self, org: Org):
        self.real = org.data
        self.data = dict(org.data)
        self.org = Org(self, org.today, org.user_key)  # the org reads its records from .data, as from the store
        self.changed: list = []  # (record set, key) of every record changed, added or taken out

    def _open(self, record_set: str, key: str) -> dict:
        if self.data.get(record_set) is self.real.get(record_set):
            self.data[record_set] = dict(self.real.get(record_set) or {})
        self.changed.append((record_set, key))
        return self.data[record_set]

    def take(self, record_set: str, key: str) -> dict:
        records = self._open(record_set, key)
        records[key] = apart(records[key])
        return records[key]

    def add(self, record_set: str, key: str, rec: dict) -> None:
        self._open(record_set, key)[key] = rec

    def drop(self, record_set: str, key: str) -> None:
        del self._open(record_set, key)[key]

    def put(self, name: str, rec: dict, values: dict) -> None:
        try:
            self.org.put(name, rec, values)
        except CannotHold as problem:
            raise refuse("FIELD_INTEGRITY_EXCEPTION", str(problem), problem.fields) from None

    def keep(self) -> None:
        """The change becomes real: each record changed takes the place of the one held."""
        for record_set, key in self.changed:
            if key in self.data[record_set]:
                self.real.setdefault(record_set, {})[key] = self.data[record_set][key]
            else:
                self.real[record_set].pop(key, None)


def _cut_run(run: re.Match) -> str:
    """A long run without a space, cut, with the comma or the full stop of the sentence left after it."""
    text = run.group()
    body = text.rstrip(".,;:")
    return shown(body) + text[len(body):]


def judge(trial: Trial, name: str, action: str, key: str, values: dict | None = None, places: tuple = (None, None)) -> None:
    """Refuse a change that breaks a rule of the company, or one that its own checks could not read afterwards."""
    today = trial.org.today.isoformat()
    found = rules.breaks(rules.Change(action, name, key, trial.real, trial.data, today, values or {}, places))
    if found:
        fields = list(dict.fromkeys(field for each in found for field in each.fields))
        message = rules.say(found)
        for text in (values or {}).values():  # the company's own sentences repeat what the caller wrote: cut there too
            if isinstance(text, str) and len(text) > 80:
                message = re.sub(re.escape(text), lambda found, text=text: shown(text), message, flags=re.IGNORECASE)
        # ... and a part of it that such a sentence repeats: the domain of an address, a web address without its scheme
        message = re.sub(r"\S{100,}", _cut_run, message)
        raise refuse("DELETE_FAILED" if action == "delete" else found[0].code, message, fields)
    fault = rules.unreadable(trial.real, trial.data, trial.changed, today)
    if fault:
        raise refuse("FIELD_INTEGRITY_EXCEPTION", fault, list(values or {}))


# ------------------------------------------------------------------ what follows from a change
def settle(trial: Trial, name: str, was: dict, now: dict, given: dict) -> None:
    """What the company's records say of a change beside the fields written. was is empty for a new record."""
    org, today = trial.org, trial.org.today.isoformat()
    if name == "Account" and was and was.get("owner_id") != now["owner_id"]:  # TC-4 reads it
        now["owner_history"] = [*(now.get("owner_history") or []),
                                {"from": was.get("owner_id"), "to": now["owner_id"], "changed_on": today,
                                 "changed_by": org.user_key}]
    elif name == "Lead":
        _settle_lead(org, was, now, given)
    elif name == "Opportunity":
        if was.get("stage") != now["stage"]:
            history = now["stage_history"]
            if was and (not history or history[-1]["stage"] != was["stage"]):
                history.append({"stage": was["stage"], "on": today})  # a history that stopped short is completed first
            history.append({"stage": now["stage"], "on": today})
        if was and was["close_date"] != now["close_date"]:  # RC-7 counts them
            now["close_date_history"].append({"changed_on": today, "from": was["close_date"], "to": now["close_date"],
                                              "changed_by": org.user_key})
        if was and not was.get("account_id") and now.get("account_id"):
            _first_account(trial, now)


def _first_account(trial: Trial, deal: dict) -> None:
    """A deal that had no account has one now. A note, an activity or a quote of the deal holds the account of its deal
    as well, so one that held none holds this one now. (No deal of the starting data is without an account; a door that
    lets a deal be made first and its account be named afterwards leaves one for a while.)"""
    for record_set in ("sl_meeting_notes", "sl_activities", "sl_quotes"):
        for key, rec in list((trial.data.get(record_set) or {}).items()):
            if rec.get("opportunity_id") == deal["id"] and not rec.get("account_id"):
                trial.take(record_set, key)["account_id"] = deal["account_id"]


def _settle_lead(org: Org, was: dict, now: dict, given: dict) -> None:
    """Owner and state go together (SLP-6). A lead made sales-ready says who qualified it and when; a new one does not."""
    held = was.get("owner_id")
    if now["state"] == rules.READY and now["owner_id"] and now["owner_id"] != held:
        now["state"] = rules.HELD
    elif was.get("state") == rules.HELD and not now["owner_id"] and "Status" not in given:
        now["state"] = rules.READY
    ready = (rules.READY, rules.HELD)
    if now["state"] in ready and was.get("state") not in ready and not given.get("Qualified_By__c"):
        now["qualified_by"], now["qualified_at"] = org.user_key, org.now()
    elif now["state"] == "new" and was.get("state") in ready and not given.get("Qualified_By__c"):
        now["qualified_by"] = now["qualified_at"] = None


def whole(trial: Trial, name: str, rec: dict, given: dict) -> None:
    """Refuse a record whose values do not go together, before any rule is asked."""
    def broken(message: str, *fields: str):
        return refuse("FIELD_INTEGRITY_EXCEPTION", message, fields)

    if given.get("Website") and not A_DOMAIN.fullmatch(rec["web_domain"] or ""):
        raise refuse("INVALID_TYPE_ON_FIELD_IN_RECORD", f"Website takes a web address or a web domain, not "
                                                        f"{shown(given['Website'])!r}.", ["Website"])
    if name == "Account" and given.get("ParentId"):
        above, seen = rec["parent_id"], {rec["id"]}
        while above:
            if above in seen:
                raise broken("An account cannot stand above itself: ParentId would make a circle.", "ParentId")
            seen.add(above)
            above = trial.org.held("sl_accounts", above).get("parent_id")
    if name == "Opportunity" and rec["state"] in CLOSED and rec["forecast_category"] != "closed":
        raise broken("A closed deal has the forecast category closed. Leave ForecastCategoryName out.",
                     "ForecastCategoryName")
    today = trial.org.today.isoformat()
    if name == "Event" and str(given.get("Kind__c") or "").endswith(PLANNED) and rec["dated"] <= today:
        raise broken(f"Kind__c says planned and the event would be dated {rec['dated']}. A planned event needs an "
                     f"ActivityDate after {today}, the company's date.", "Kind__c", "ActivityDate")


# ------------------------------------------------------------------ the lines of a deal and of a quote
def _number_lines(parent: dict) -> None:
    """From the first line added or deleted here on, the parent holds the number of each line and the next to give."""
    if parent.get("line_numbers") is None:
        parent["line_numbers"] = line_numbers(parent)
        parent["line_numbers_next"] = len(parent["line_numbers"]) + 1


number_lines = _number_lines  # the HubSpot door takes this one and lines_changed


def _lines_changed(name: str, parent: dict) -> None:
    """A deal with lines has their total as its amount (RC-3). A quote has a line with a price. Neither total is above
    the most this door takes."""
    total = sum(cents_of(line["quantity"], line["unit_price"]) for line in parent["lines"])
    if name == "QuoteLineItem" and total <= 0:
        raise refuse("FIELD_INTEGRITY_EXCEPTION", "The quote would have no line with a price above zero, and the company's "
                                                  "quote check cannot read such a quote.", ["Quantity", "UnitPrice"])
    if total > MOST * 100:
        raise refuse("NUMBER_OUTSIDE_VALID_RANGE", f"The lines would add up to more than {MOST:,}.",
                     ["Quantity", "UnitPrice"])
    if name == "OpportunityLineItem" and parent["lines"]:
        parent["amount"] = amt(total)


lines_changed = _lines_changed


def _list_price(trial: Trial, product: str, on: str) -> float:
    entry = price_in_force(trial.data, product, on)
    if entry is None:
        raise refuse("FIELD_INTEGRITY_EXCEPTION", f"The price book holds no price of {product} on {on}, the quote's date.",
                     ["Product2Id"])
    return entry["list_price"]


def _quote_lines(trial: Trial, quote: dict) -> None:
    """A new quote takes the lines of its deal, each with the price book's price on the quote's date."""
    deal = trial.org.held("sl_opportunities", quote["opportunity_id"])
    if not any(cents_of(line["quantity"], line["unit_price"]) > 0 for line in deal["lines"]):
        raise refuse("FIELD_INTEGRITY_EXCEPTION", f"{deal['id']} has no line with a price above zero, and a quote takes the "
                                                  "lines of its opportunity. Add an OpportunityLineItem first.",
                     ["OpportunityId"])
    quote["lines"] = [{"product_id": line["product_id"], "quantity": line["quantity"], "unit_price": line["unit_price"],
                       "list_price_written": _list_price(trial, line["product_id"], quote["dated"])}
                      for line in deal["lines"]]


# ------------------------------------------------------------------ create
def create_record(call: Call) -> dict:
    org = org_for(call)
    sobject = the_object(org, call.args["sobject-name"])
    if not sobject.createable:
        raise _read_only(sobject)
    given = checked(org, sobject, call.args["body"], creating=True)
    if sobject.name in PARENT_FIELD:
        return _create_line(org, sobject.name, given)
    trial, name, record_set = Trial(org), sobject.name, org.source(sobject.name).record_set
    counter, letters = KEYS[name]
    held, number = org.data.get(record_set, {}), call.store.counters.get(counter, FIRST_NUMBER)
    while f"{letters}-{number}" in held:
        number += 1
    key = f"{letters}-{number}"  # the number the counter will give: it is taken only when nothing stands against it
    rec = trial.org.blank(name)
    rec["id"] = key
    trial.put(name, rec, given)
    if name == "Quote":
        _quote_lines(trial, rec)
    trial.add(record_set, key, rec)
    settle(trial, name, {}, rec, given)
    whole(trial, name, rec, given)
    judge(trial, name, "create", key, given)
    call.store.next_free(counter, FIRST_NUMBER, held, lambda n: f"{letters}-{n}")
    trial.keep()
    return _done(name, key)


def _create_line(org: Org, name: str, given: dict) -> dict:
    trial, source = Trial(org), org.source(name)
    parent_key = org.key_of(source.parent, given[PARENT_FIELD[name]])
    parent = trial.take(source.record_set, parent_key)
    _number_lines(parent)
    number = parent["line_numbers_next"]
    if number > LAST_LINE:
        raise refuse("FIELD_INTEGRITY_EXCEPTION", f"{parent_key} has given {LAST_LINE} line numbers, the most an id here "
                                                  "can carry.", [PARENT_FIELD[name]])
    line = trial.org.blank(name)
    if name == "QuoteLineItem":
        product = org.key_of("Product2", given["Product2Id"])
        price = _list_price(trial, product, parent["dated"])
        if given.get("ListPrice") is None:
            given["ListPrice"] = price
    trial.put(name, line, given)
    parent["lines"].append(line)
    parent["line_numbers"].append(number)
    parent["line_numbers_next"] = number + 1
    _lines_changed(name, parent)
    judge(trial, name, "create", parent_key, given, (None, len(parent["lines"]) - 1))
    trial.keep()
    return _done(name, f"{parent_key}-{number}")


# ------------------------------------------------------------------ update
def update_record(call: Call) -> dict:
    org = org_for(call)
    sobject = the_object(org, call.args["sobject-name"])
    return _update(org, sobject, the_record(org, sobject, call.args["id"]), call.args["body"])


def update_related(call: Call) -> dict:
    org = org_for(call)
    sobject, row = _the_one(org, call)
    return _update(org, sobject, row, call.args["body"])


def _update(org: Org, sobject, row: dict, body: dict) -> dict:
    if not sobject.updateable:
        raise _read_only(sobject)
    given = checked(org, sobject, body, creating=False)
    trial, name, key, source = Trial(org), sobject.name, row["External_Id__c"], org.source(sobject.name, row["Id"])
    if source.kind == "lines":
        held_in = key.rpartition("-")[0]
        parent = trial.take(source.record_set, held_in)
        place = line_place(parent, key)
        line = parent["lines"][place]
        if "ListPrice" in given and given["ListPrice"] is None:  # emptied, it is again what a new line starts with
            given["ListPrice"] = _list_price(trial, line["product_id"], parent["dated"])
        trial.put(name, line, given)
        _lines_changed(name, parent)
        judge(trial, name, "update", held_in, given, (place, place))
    else:
        rec = trial.take(source.record_set, key)
        trial.put(name, rec, given)
        settle(trial, name, org.held(source.record_set, key), rec, given)
        whole(trial, name, rec, given)
        judge(trial, name, "update", key, given)
    trial.keep()
    return _done(name, key)


# ------------------------------------------------------------------ delete
def delete_record(call: Call) -> dict:
    org = org_for(call)
    sobject = the_object(org, call.args["sobject-name"])
    return _delete(org, sobject, the_record(org, sobject, call.args["id"]))


def delete_related(call: Call) -> dict:
    org = org_for(call)
    return _delete(org, *_the_one(org, call))


def _delete(org: Org, sobject, row: dict) -> dict:
    if not sobject.deletable:
        raise _read_only(sobject)
    trial, name, key, source = Trial(org), sobject.name, row["External_Id__c"], org.source(sobject.name, row["Id"])
    if source.record_set == "sl_calendar_meetings":
        raise refuse("INSUFFICIENT_ACCESS_OR_READONLY", f"{key} is a meeting of the calendar. It is not made or deleted "
                                                        "here.", [])
    if source.kind == "lines":
        held_in = key.rpartition("-")[0]
        parent = trial.take(source.record_set, held_in)
        _number_lines(parent)
        place = line_place(parent, key)
        del parent["lines"][place], parent["line_numbers"][place]
        if name == "QuoteLineItem" and not any(cents_of(x["quantity"], x["unit_price"]) > 0 for x in parent["lines"]):
            raise refuse("DELETE_FAILED", f"It is the last line of {held_in} with a price. The company's quote check cannot "
                                          "read a quote without one. Delete the quote instead.", [])
        _lines_changed(name, parent)
        judge(trial, name, "delete", held_in, places=(place, None))
    else:
        pointing = rules.pointing_at(org.data, name, key)
        if pointing:
            raise refuse("DELETE_FAILED", f"Other records of the company point at {key}: {'; '.join(pointing)}. Nothing "
                                          "another record points at is deleted here.", [])
        trial.drop(source.record_set, key)
        judge(trial, name, "delete", key)
    trial.keep()
    return _done(name, key)


# ------------------------------------------------------------------ what the handlers share
def _the_one(org: Org, call: Call) -> tuple:
    """The object and the one record a relationship path reaches, up to a parent or down to a child."""
    path = call.args["relationship-path"]
    sobject, rows, _ = follow(org, call.args["sobject-name"], call.args["id"], path)
    if not rows:
        raise refuse("NOT_FOUND", f"{shown(path)} reaches no record of {sobject.name}: 0 records, and exactly one is "
                                  "needed.", [])
    if len(rows) > 1:
        some = ", ".join(row["Id"] for row in rows[:10]) + (", ..." if len(rows) > 10 else "")
        raise refuse("INVALID_OPERATION", f"{shown(path)} reaches {len(rows)} records of {sobject.name}, and exactly "
                                          f"one is needed: {some}. Name the record itself with its id.", [])
    return sobject, rows[0]


def _read_only(sobject):
    return refuse("INSUFFICIENT_ACCESS_OR_READONLY", f"{sobject.name} is read only here.", [])


def _done(name: str, key: str) -> dict:
    return {"id": ids.to_sf(name, key), "success": True, "errors": []}


CHANGES = {"createSobjectRecord": create_record, "updateSobjectRecord": update_record, "updateRelatedRecord": update_related,
           "deleteSobjectRecord": delete_record, "deleteRelatedRecord": delete_related}

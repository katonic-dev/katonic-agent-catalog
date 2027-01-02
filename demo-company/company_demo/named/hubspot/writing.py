"""One call of a writing tool: records made and changed and links set, on one trial, kept whole or not at all.

The Salesforce door writes the same records of the company, and this door writes through its code: Trial (a copy of what
the call touches), Org.blank and Org.put (a field to its place in the company's record), settle (histories, states) and
the helpers for the lines of a deal. What is of this door is which property may be written, what the company's records
can hold, and every word of a refusal. No rule of the company is asked here: README.md beside this file says why.

    Work(call)          one call
    .create(kind, one)  one input of a create: the values, then its associations through link
    .update(kind, one, end)
    .link(...)          one association: there already, written into an empty place, or refused
    .keep()             the company's own checks must still read every record touched; then everything becomes real

A refusal anywhere leaves the company as it was: nothing is real before keep, and no number is taken.
"""

from __future__ import annotations

from typing import NamedTuple

from ...systems.sales_deals import price_in_force
from ...systems.sales_shared import cents_of, join
from ..door import Call
from ..salesforce import ids as sf
from ..salesforce.changes import (A_DOMAIN, FIRST_NUMBER, KEYS, LAST_LINE, MOST, Trial, lines_changed, number_lines,
                                  settle)
from ..salesforce.objects import CLOSED, CannotHold, Org, base_kind, line_place
from ..salesforce.rules import unreadable
from . import ids
from .portal import (_BY_NAME, _SCHEMA, DEAL_STAGES, LINKS, TICKET_STAGES, Link, ObjectType, Portal, Prop, names_of,
                     portal_for, scopes_for)
from .shared import Refused, missing_scope, shown
from .values import (NOT_READ, NOT_TAKEN, Bad, a, address_taken, empty, input_of, needed_left_out, no_such_end,
                     no_such_property, not_valid, other_start, sentence, set_by_the_product, value_of)

_DEAL_STAGE = {made: word for word, made in DEAL_STAGES.items()}
_TICKET_STAGE = {made: word for word, made in TICKET_STAGES.items()}
_ACTIVITY = {"call": "calls", "email": "emails", "": None}  # every other kind of an activity is a meeting
_SUBTYPE = {"calls": "Call", "emails": "Email"}
_PLACE = {"ACC": ("companies", "Account"), "CON": ("contacts", "Contact"), "LD": ("contacts", "Lead"),
          "OPP": ("deals", "Opportunity"), "CASE": ("tickets", "Case"), "MTN": ("notes", "Note"),
          "ACT": ("", "Task"), "CAL": ("meetings", "Event")}  # the letters of a key -> the type and the object
_LINE = {"OPP": "OpportunityLineItem", "QUO": "QuoteLineItem"}
_ABOUT = {"Note": "ParentId", "Task": "WhatId", "Event": "WhatId"}
_PERSON = {1, 279}  # an association of a new contact that makes it a person at an account
_LINK_OF = {type_id: (link, forward) for link in LINKS for forward, types in ((True, link.there), (False, link.back))
            for type_id, _ in types}

# What a new record needs, as the product asks for it, and what a record keeps once it is there.
NEEDED = {"deals": ("dealname", "dealstage"), "tickets": ("subject", "hs_pipeline_stage"),
          **dict.fromkeys(("notes", "calls", "emails", "meetings"), ("hs_timestamp",))}
KEPT = {"deals": ("dealname", "dealstage", "pipeline", "closedate"),
        "tickets": ("subject", "hs_pipeline", "hs_pipeline_stage"), "contacts": ("lifecyclestage",),
        "notes": ("hs_timestamp", "hubspot_owner_id"), "calls": ("hs_timestamp", "hubspot_owner_id"),
        "emails": ("hs_timestamp", "hubspot_owner_id"),
        "meetings": ("hs_timestamp", "hubspot_owner_id", "hs_activity_type"), "line_items": ("quantity", "price")}
_LOG = "the kind, the day, who recorded it and what it is about, and no text"
_AS_NOTE = " A text can be written as a note."
HOLD = {  # object -> (what a person calls such a record, what the company's record of it holds, a way to go)
    "Account": ("a company", "its name, web domain, town, country, owner, registration number, territory, partner and "
                             "parent company", ""),
    "Contact": ("a person at an account", "a name, a role and whether the person signs for the account", ""),
    "Lead": ("an enquiry", "the person, the company that enquires, the enquiry with its state, its owner and the "
                           "consent", ""),
    "Opportunity": ("a deal", "its name, amount, close date, stage, owner, forecast category, lead source, next step, "
                              "term, delivery days and why it closed", ""),
    "Case": ("a ticket", "one line (subject), whether it is open and its company", ""),
    "Note": ("a note", "the text, the day, who wrote it and what it is about", ""),
    "Task": ("a call or an email", _LOG, _AS_NOTE), "Event": ("a meeting", _LOG, _AS_NOTE),
    "OpportunityLineItem": ("a line of a deal", "the product, the quantity and the price", "")}
NO_TASKS = ("The company's records hold no tasks. They keep calls, emails, meetings and site visits, and on a deal the "
            "next step with its date (next_step and next_step_date).")
NOT_KEPT = {"tasks": NO_TASKS, **{name: f"The company's records hold no {word}. They keep calls, emails, meetings and "
                                        "notes." for name, word in (("postal_mail", "postal mail"),
                                                                    ("communications", "communications"))}}


class End(NamedTuple):
    """One record of the trial."""

    type_name: str
    obj: str          # the object of the Salesforce door
    record_set: str   # for a line, that of the deal or the quote it stands in
    key: str
    id: str

    @property
    def calendar(self) -> bool:
        return self.key.startswith("CAL-")

    @property
    def parent(self) -> str:
        return self.key.rpartition("-")[0]

    def __str__(self) -> str:
        word = "enquiry" if self.obj == "Lead" else _BY_NAME[self.type_name].singular.replace("_", " ")
        return f"the {word} {self.id}"


class Work:
    """One call of a writing tool."""

    def __init__(self, call: Call):
        self.portal, self.store = portal_for(call), call.store
        self.org = self.portal.org
        self.trial = Trial(self.org)
        self.today = self.org.today.isoformat()
        self._new: list[str] = []     # the objects of the records made, one for each number to take
        self._touched: list[int] = []  # after each input, how many changes the trial has

    @property
    def data(self) -> dict:
        return self.trial.data

    # ----- records of the trial
    def find(self, type_name: str, record_id) -> End | None:
        """A record of a type by its id, as the trial holds it now, or None."""
        key = ids.to_key(record_id)
        letters, *numbers = key.split("-") if key else ("",)
        if len(numbers) == 2:
            obj = _LINE.get(letters) if type_name == "line_items" else None
            if obj is None:
                return None
            record_set = self.org.source(obj).record_set
            parent = self.data[record_set].get(key.rpartition("-")[0])
            if parent is None or line_place(parent, key) is None:
                return None
            return End(type_name, obj, record_set, key, ids.to_id(key))
        place, obj = _PLACE.get(letters, ("", ""))
        if not obj:
            return None
        record_set = "sl_calendar_meetings" if letters == "CAL" else self.org.source(obj).record_set
        rec = self.data.get(record_set, {}).get(key)
        if rec is None:
            return None
        if letters == "ACT":
            place = _ACTIVITY.get(base_kind(rec["kind"]), "meetings")
            obj = "Event" if place == "meetings" else "Task"
        return End(type_name, obj, record_set, key, ids.to_id(key)) if place == type_name else None

    def rec(self, end: End) -> dict:
        return self.data[end.record_set][end.key]

    def enquiry(self, address: str) -> End | None:
        """The enquiry with an email address, or None."""
        key = self.by_address(address)
        return self.find("contacts", ids.to_id(key)) if key else None

    def by_address(self, address: str, but: str = "") -> str | None:
        """The enquiry with this email address in any letter case, or None. but names one to leave out."""
        wanted = address.strip().casefold()
        return next((key for key, rec in self.data["sl_leads"].items()
                     if key != but and wanted and (rec["contact"].get("email") or "").casefold() == wanted), None)

    # ----- the values of one input
    def _reference(self, prop: Prop, field, value: str) -> str:
        """The id of the Salesforce door for a record another one names: a product, a territory or a partner."""
        obj = field.reference_to[0]
        kind = next(t for t in _BY_NAME.values() if obj in t.objects)
        record = self.portal.record(kind, value)
        if record is None:
            raise sentence(f"{prop.name} takes the id of a {kind.singular} of this account; {shown(value)} is none.",
                           NOT_TAKEN)
        return sf.to_sf(obj, record.key)

    def _value(self, prop: Prop, obj: str, value: str):
        field = _SCHEMA.sobject(obj).fields.get(prop.fields.get(obj, ""))
        if field is not None and field.type == "reference" and not prop.owner:
            return self._reference(prop, field, value)
        made = value_of(self.store, prop, field.type if field is not None else "", value)
        if prop.owner:
            return sf.to_sf("User", made)
        return {"dealstage": _DEAL_STAGE, "hs_pipeline_stage": _TICKET_STAGE}.get(prop.name, {}).get(made, made)

    def values(self, kind: ObjectType, obj: str, props: dict, end: End | None = None) -> dict:
        """The properties of one input, checked, each as its field takes it. end is the record of a change. What the
        API would not take is told first, all together; then what is missing; then the first sentence of ours."""
        given, bad, unheld, told = {}, [], [], []
        for name, value in props.items():
            prop = kind.props.get(name)
            if prop is None:
                bad.append((name, value, no_such_property(name)))
            elif end is None and empty(value):
                continue  # on a new record the same as leaving it out
            elif obj not in prop.write and (prop.read_only and not prop.unheld or name == "lifecyclestage"):
                bad.append((name, value, set_by_the_product(name)))
            elif end is not None and end.calendar and name != "hs_timestamp":
                told.append(sentence(f"The company's calendar holds of {end} only its day for this door to change "
                                     f"(hs_timestamp), not {name}."))
            elif obj not in prop.write:
                unheld.append(name)
            elif ("c" if end is None else "u") not in prop.write[obj]:
                told.append(sentence(f"The company's records keep the product a line was made with: {name} is given "
                                     "when the line is made. Make another line for another product."))
            elif empty(value):
                if name in KEPT.get(kind.name, ()):
                    told.append(self._kept(kind, name))
                given[name] = None
            else:
                try:
                    given[name] = self._value(prop, obj, value)
                except Bad as wrong:
                    bad.append((name, value, wrong))
                except Refused as refused:
                    told.append(refused)
        if bad:
            raise not_valid(bad)
        lacks = [name for name in NEEDED.get(kind.name, ()) if end is None and given.get(name) is None]
        if lacks and not (told or unheld):
            raise needed_left_out(kind.singular, lacks)
        if unheld:
            what, holds, way = HOLD[obj]
            many = f" and {len(unheld) - 10} more" if len(unheld) > 10 else ""
            raise sentence(f"The company's records hold of {what} {holds}. They have no place for "
                           f"{', '.join(unheld[:10])}{many}.{way}")
        if told:
            raise told[0]
        return given

    @staticmethod
    def _kept(kind: ObjectType, name: str) -> Refused:
        if name == "lifecyclestage":
            return sentence("The company's records always hold how far an enquiry is, so lifecyclestage cannot be "
                            "cleared. Write enquiry_state to move it in any direction.")
        return sentence(f"The company's records cannot hold {a(kind.singular.replace('_', ' '))} without {name}, so it "
                        "cannot be cleared.")

    def _stage_of_life(self, given: dict, state: str) -> None:
        """lifecyclestage of an enquiry, as the state it stands for. It moves forward only."""
        stage = given.pop("lifecyclestage", None)
        if stage is None:
            return
        after = (given["enquiry_state"] or "new") if "enquiry_state" in given else state
        if stage == ("lead" if after == "new" else "salesqualifiedlead"):
            return  # the record has it already, or enquiry_state brings it there
        if stage == "salesqualifiedlead" and "enquiry_state" not in given:
            given["enquiry_state"] = "sales-ready"
            return
        raise sentence(f"The company's records hold an enquiry as lead (new) or salesqualifiedlead (sales-ready or with "
                       f"an owner), and lifecyclestage moves it forward only: it cannot become {stage} here. "
                       "enquiry_state can be written in any direction.")

    def _fields(self, kind: ObjectType, obj: str, given: dict) -> dict:
        """The values under the field names of the Salesforce door. A pipeline is no value of a record: there is one. The
        two names of a contact are one value of its record: see _names."""
        named = {**{name: prop.fields.get(obj) for name, prop in kind.props.items()}, "pipeline": None,
                 "hs_pipeline": None, "firstname": None, "lastname": None,
                 **({"hs_timestamp": None} if obj == "Note" else {})}
        return {named[name]: value for name, value in given.items() if named[name]}

    @staticmethod
    def _names(obj: str, rec: dict, given: dict) -> dict:
        """The one name of a person after firstname and lastname are written, for the two fields of the Salesforce door.
        That door has a single word as the last name, and keeps beside the name where a longer last name starts."""
        if not {"firstname", "lastname"} & set(given):
            return {}
        held = names_of((rec["contact"] if obj == "Lead" else rec)["name"])
        first, last = given.get("firstname", held[0]), given.get("lastname", held[1])
        one = "The company's records hold one name for a contact and read its first word as the firstname"
        if first and len(first.split()) > 1:
            raise sentence(f"{one}, so a firstname is one word and {shown(first)} is not. Give what "
                           "follows the first word as lastname.")
        if last and not first:
            raise sentence(f"{one}, so a lastname cannot stand without a firstname. Give firstname as well.")
        if (first, last) == held:
            return {}
        return {"FirstName": first, "LastName": last} if last else {"FirstName": None, "LastName": first}

    # ----- what the company's record can hold together
    def _together(self, obj: str, rec: dict, given: dict) -> None:
        """Before the values go in: the pairs the company holds only together, as given or as the record has them, and
        the 0 that stands for a number not known."""
        unknown = "enquiry_employees" if obj == "Lead" else "amount" if obj == "Opportunity" and not rec["lines"] else ""
        if unknown and given.get(unknown) == 0:
            raise sentence(f"The company's records read 0 as not known, so {unknown} cannot be 0. An empty {unknown} says "
                           "the same.")

        def after(name: str, held: dict, key: str):
            return given[name] if name in given else held.get(key)

        if obj == "Lead":
            held = rec.get("consent") or {}
            yes = after("consent_given", held, "given")
            if not yes and (given.get("consent_date") or given.get("consent_where")):
                raise sentence("The company's records hold consent_date and consent_where only with consent_given true.")
            if yes and not (after("consent_date", held, "on") and after("consent_where", held, "where")) and (
                    {"consent_given", "consent_date", "consent_where"} & set(given)):
                raise sentence("The company's records hold a consent with its day and where it was given: give "
                               "consent_date and consent_where with consent_given true.")
            if given.get("email"):
                other = self.by_address(given["email"], rec["id"])
                if other:
                    raise address_taken(ids.to_id(other))
        elif obj == "Opportunity":
            held = rec.get("next_step") or {}
            text, on = after("next_step", held, "text"), after("next_step_date", held, "on")
            if (text or given.get("next_step_date")) and not (text and on) and {"next_step", "next_step_date"} & set(given):
                raise sentence("The company's records hold a next step with its date: give next_step and next_step_date "
                               "together.")
            if given.get("competitor") and not after("close_reason", rec.get("close_reason") or {}, "reason"):
                raise sentence("The company's records hold a competitor only with the reason a deal closed: give "
                               "close_reason as well.")

    def _whole(self, obj: str, rec: dict, given: dict, new: bool) -> None:
        """After the values are in: what a record must have to be told apart, and what a value cannot say."""
        where = "domain" if obj == "Account" else "website"
        if given.get(where) and not A_DOMAIN.fullmatch(rec["web_domain"] or ""):
            raise sentence(f"{where} takes a web domain or a web address, such as company.example, not "
                           f"{shown(given[where])}.", NOT_TAKEN)
        needs: tuple = ()  # what a new one lacks, and what the company's records do with it
        if obj == "Account" and not rec["name"] and not rec["web_domain"]:
            needs = ("company needs a name or a domain",
                     "tell a company by its name or its domain: they cannot all be empty")
        elif obj == "Contact" and not rec["name"]:
            needs = ("contact at an account needs a firstname", "tell a person by firstname: it cannot be empty")
        elif obj == "Lead" and not rec["contact"]["name"] and not rec["contact"]["email"]:
            needs = ("contact needs an email or a firstname",
                     "tell the person of an enquiry by email or firstname: they cannot both be empty")
        if needs and new:
            raise sentence(f"A new {needs[0]}.", NOT_TAKEN)
        if needs and {"name", "domain", "firstname", "lastname", "email"} & set(given):
            raise sentence(f"The company's records {needs[1]}.")
        if obj == "Opportunity" and rec["state"] in CLOSED and rec["forecast_category"] != "closed":
            raise sentence("The company's records hold a closed deal with the forecast_category closed. Leave "
                           "forecast_category out.")

    def _put(self, kind: ObjectType, obj: str, rec: dict, fields: dict) -> None:
        try:
            self.trial.org.put(obj, rec, fields)
        except CannotHold as problem:  # every known case is refused before this: a sentence of ours all the same
            names = [name for name, prop in kind.props.items()
                     if obj in prop.write and prop.fields.get(obj) in problem.fields]
            raise sentence("The company's records cannot hold these values together: "
                           f"{', '.join(names) or 'what the record is about'}.") from None

    # ----- a new record
    def _next_key(self, obj: str) -> str:
        """The key the counter will give. A number is taken only when the whole call stands (keep)."""
        counter, letters = KEYS[obj]
        held, number = self.data.get(self.org.source(obj).record_set, {}), self.store.counters.get(counter, FIRST_NUMBER)
        while f"{letters}-{number}" in held:
            number += 1
        self._new.append(obj)
        return f"{letters}-{number}"

    def create(self, kind: ObjectType, one: dict) -> End:
        if kind.name in NOT_KEPT:
            raise sentence(NOT_KEPT[kind.name])
        entries = one.get("associations") or []
        said = {each["associationTypeId"] for entry in entries for each in entry["types"]}
        obj = "OpportunityLineItem" if kind.name == "line_items" else kind.objects[0]
        if kind.name == "contacts" and not said & _PERSON:
            obj = "Lead"
        given = self.values(kind, obj, one["properties"])
        links = self._entries(kind, entries)
        if obj == "OpportunityLineItem":
            made = self._new_line(kind, given, links)
        else:
            made = self._new_record(kind, obj, given)
        for link, forward, far in links:
            self.link(link, forward, made, far)
        self._touched.append(len(self.trial.changed))
        return made

    def _new_record(self, kind: ObjectType, obj: str, given: dict) -> End:
        if obj == "Opportunity" and not given.get("closedate"):
            raise sentence("The company's records cannot hold a deal without a close date: give closedate as well.")
        rec, record_set = self.trial.org.blank(obj), self.org.source(obj).record_set
        if obj in ("Account", "Opportunity"):
            rec["owner_id"] = None  # the product gives a new record to no one; the blank has the user
        if obj == "Lead":
            self._stage_of_life(given, "new")
        self._together(obj, rec, given)
        fields = {**self._fields(kind, obj, given), **self._names(obj, rec, given)}
        if kind.name in _SUBTYPE:
            fields["TaskSubtype"] = _SUBTYPE[kind.name]
        rec["id"] = key = self._next_key(obj)
        self._put(kind, obj, rec, fields)
        if obj == "Note":
            rec["written_on"] = given["hs_timestamp"]
        self.trial.add(record_set, key, rec)
        settle(self.trial, obj, {}, rec, fields)
        self._whole(obj, rec, given, new=True)
        return End(kind.name, obj, record_set, key, ids.to_id(key))

    def _new_line(self, kind: ObjectType, given: dict, links: list) -> End:
        deal = next((far for _, _, far in links if far.type_name == "deals"), None)
        if deal is None:
            raise sentence("The company's records keep a line inside its deal: give an association to the deal (type 20) "
                           "in the same call. A line cannot be linked to a deal afterwards.")
        if not given.get("hs_product_id"):
            raise sentence("A new line item needs hs_product_id, the id of a product of this account.", NOT_TAKEN)
        parent = self.trial.take(deal.record_set, deal.key)
        number_lines(parent)
        number = parent["line_numbers_next"]
        if number > LAST_LINE:
            raise sentence(f"The company's records number the lines of a deal, and {deal} has given {LAST_LINE} numbers, "
                           "the most a line id here can carry.")
        fields = {"Quantity": 1, **self._fields(kind, "OpportunityLineItem", given)}
        if "UnitPrice" not in fields:
            product = sf.from_sf(fields["Product2Id"])[1]
            entry = price_in_force(self.data, product, self.today)
            if entry is None:
                raise sentence(f"The company's price list has no price for the product {ids.to_id(product)} on "
                               f"{self.today}, the company's date: give price as well.")
            fields["UnitPrice"] = entry["list_price"]
        line = self.trial.org.blank("OpportunityLineItem")
        self._put(kind, "OpportunityLineItem", line, fields)
        parent["lines"].append(line)
        parent["line_numbers"].append(number)
        parent["line_numbers_next"] = number + 1
        self._total(parent, deal)
        key = f"{deal.key}-{number}"
        return End("line_items", "OpportunityLineItem", deal.record_set, key, ids.to_id(key))

    @staticmethod
    def _total(parent: dict, deal) -> None:
        """The amount of a deal with lines is their total."""
        if sum(cents_of(line["quantity"], line["unit_price"]) for line in parent["lines"]) > MOST * 100:
            raise sentence(f"The company's records hold an amount up to {MOST:,}, and the lines of {deal} would add up to "
                           "more: see quantity and price.")
        lines_changed("OpportunityLineItem", parent)

    # ----- a change
    def change(self, end: End, fields: dict, given: dict | None = None) -> None:
        """Fields of the Salesforce door into a record, with what the company's records say of such a change."""
        given, was = given or {}, self.rec(end)
        rec = self.trial.take(end.record_set, end.key)
        self._put(_BY_NAME[end.type_name], end.obj, rec, fields)
        if end.obj == "Note" and given.get("hs_timestamp"):
            rec["written_on"] = given["hs_timestamp"]
        settle(self.trial, end.obj, was, rec, fields)
        self._whole(end.obj, rec, given, new=False)

    def update(self, kind: ObjectType, one: dict, end: End) -> End:
        if end.obj == "QuoteLineItem":
            raise missing_scope(scopes_for("quotes", write=True))
        given = self.values(kind, end.obj, one["properties"], end)
        if given and end.obj == "OpportunityLineItem":
            parent = self.trial.take(end.record_set, end.parent)
            self._put(kind, end.obj, parent["lines"][line_place(parent, end.key)], self._fields(kind, end.obj, given))
            self._total(parent, self.find("deals", ids.to_id(end.parent)))
        elif given:
            rec = self.rec(end)
            if end.obj == "Lead":
                self._stage_of_life(given, rec["state"])
            self._together(end.obj, rec, given)
            self.change(end, {**self._fields(kind, end.obj, given), **self._names(end.obj, rec, given)}, given)
        self._touched.append(len(self.trial.changed))
        return end

    # ----- associations
    def _entries(self, kind: ObjectType, entries: list) -> list[tuple[Link, bool, End]]:
        """The associations given with a new record: each type of each entry, with the record it leads to."""
        found = []
        for entry in entries:
            for each in entry["types"]:
                number = each["associationTypeId"]
                link, forward = _LINK_OF.get(number, (None, True)) if each["associationCategory"] == "HUBSPOT_DEFINED" \
                    else (None, True)
                if link is None:
                    raise sentence(f"{shown(number)} ({each['associationCategory']}) is no association type of this "
                                   f"account. {_types_from(kind.name)}", NOT_TAKEN)
                near, far = (link.one, link.two) if forward else (link.two, link.one)
                if near != kind.name:
                    raise other_start(_BY_NAME[near].type_id, kind.type_id)
                found.append((link, forward, self._end(far, entry["to"]["id"])))
        return found

    def _end(self, type_name: str, record_id: str) -> End:
        if type_name == "quotes":
            raise missing_scope(scopes_for("quotes", write=True))
        end = self.find(type_name, record_id)
        if end is None:
            raise no_such_end(_BY_NAME[type_name].singular, record_id)
        return end

    def pair(self, from_type: str, to_type: str, types: list) -> tuple[str, str, list]:
        """The two object types of a call and the links its association types stand for, or refused."""
        one, two = self.portal.type_name(from_type), self.portal.type_name(to_type)
        for name in (one, two):
            if name not in _BY_NAME:
                raise missing_scope(scopes_for(name, write=True))
        known = {each["typeId"] for each in self.portal.labels(one, two)}
        if not known:
            raise sentence(f"The company's records hold no association between {one} and {two}, so this account has no "
                           "type for one.")
        if "quotes" in (one, two):
            raise missing_scope(scopes_for("quotes", write=True))
        for each in types:
            if each["associationCategory"] != "HUBSPOT_DEFINED" or each["associationTypeId"] not in known:
                raise sentence(f"{shown(each['associationTypeId'])} ({each['associationCategory']}) is no association "
                               f"type from {one} to {two} in this account. It has {join(map(str, sorted(known)))} "
                               "(HUBSPOT_DEFINED).", NOT_TAKEN)
        return one, two, [_LINK_OF[each["associationTypeId"]] for each in types]

    def associate(self, one: str, two: str, links: list, pair: dict) -> tuple[End, End]:
        near, far = self._end(one, pair["from"]["id"]), self._end(two, pair["to"]["id"])
        for link, forward in links:
            self.link(link, forward, near, far)
        self._touched.append(len(self.trial.changed))
        return near, far

    def link(self, link: Link, forward: bool, near: End, far: End) -> None:
        """One association. The company's record of a thing has one place for each kind: what is there already is left,
        an empty place is filled, and anything else is refused."""
        one, two = (near, far) if forward else (far, near)
        if "Lead" in (one.obj, two.obj):
            enquiry, other = (one, two) if one.obj == "Lead" else (two, one)
            raise sentence(f"The company's records hold an enquiry by itself: {enquiry} cannot be linked to {other}. A "
                           "contact does not change its kind. A person at an account is made by creating the contact with "
                           "its company in the same call (association type 1).")
        if link.one in ("contacts", "deals", "tickets") and link.two == "companies":
            self._stand_on(one, two)
        elif link.two == "contacts":
            self._primary(one, two)
        elif link.two == "line_items":
            if two.parent != one.key or two.obj != "OpportunityLineItem":
                holder = "quote" if two.obj == "QuoteLineItem" else "deal"
                raise sentence(f"The company's records keep a line inside the {holder} it was made in: {two} stands in "
                               f"the {holder} {ids.to_id(two.parent)}, not in {one}.")
        elif link.one == "companies":
            self._parent(one, two)
        elif link.two == "deals":
            self._about_deal(one, two)
        else:
            self._about_company(one, two)

    def _stand_on(self, end: End, company: End) -> None:
        held = self.rec(end)["account_id"]
        if held and held != company.key:
            word = _BY_NAME[end.type_name].singular
            raise sentence(f"The company's records hold one company for {a(word)}: {end} stands on the company "
                           f"{ids.to_id(held)} already and cannot be linked to {company} as well.")
        if not held:
            self.change(end, {"AccountId": sf.to_sf("Account", company.key)})

    def _primary(self, deal: End, person: End) -> None:
        held = self.rec(deal)["primary_contact_id"]
        if held and held != person.key:
            raise sentence(f"The company's records hold one contact for a deal: {deal} has the contact {ids.to_id(held)} "
                           f"already and cannot be linked to {person} as well.")
        if not held:
            self.change(deal, {"ContactId": sf.to_sf("Contact", person.key)})

    def _parent(self, parent: End, child: End) -> None:
        held = self.rec(child)["parent_id"]
        if held == parent.key:
            return
        if held:
            raise sentence(f"The company's records hold one parent for a company: {child} stands below the company "
                           f"{ids.to_id(held)} already and cannot stand below {parent} as well.")
        above, seen = parent.key, set()
        while above and above not in seen:
            if above == child.key:
                raise sentence(f"The company's records cannot hold a company above itself: {child} stands above {parent}, "
                               "or is the same.")
            seen.add(above)
            above = (self.data["sl_accounts"].get(above) or {}).get("parent_id")
        self.change(child, {"ParentId": sf.to_sf("Account", parent.key)})

    def _about(self, end: End, target: End) -> None:
        """Through the one field the Salesforce door writes both places by: a deal takes its company with it."""
        self.change(end, {_ABOUT[end.obj]: sf.to_sf(target.obj, target.key)})

    def _calendar(self, end: End, target: End) -> Refused:
        return sentence(f"The company's calendar keeps what {end} is about: it stands on the deal "
                        f"{ids.to_id(self.rec(end)['opportunity_id'])}, and {target} cannot be linked to it.")

    def _about_deal(self, end: End, deal: End) -> None:
        rec, its = self.rec(end), self.rec(deal)["account_id"]
        word = _BY_NAME[end.type_name].singular
        held, company = rec["opportunity_id"], rec.get("account_id")
        if held == deal.key:
            return
        if end.calendar:
            raise self._calendar(end, deal)
        if held:
            raise sentence(f"The company's records hold one deal for {a(word)}: {end} is about the deal {ids.to_id(held)} "
                           f"already and cannot be linked to {deal} as well.")
        if company and company != its:
            stands = f"on the company {ids.to_id(its)}" if its else "on no company yet"
            way = "" if its else " Link the deal to that company first."
            raise sentence(f"The company's records hold {a(word)} that is about a deal on the company of that deal: {end} "
                           f"stands on the company {ids.to_id(company)}, and {deal} {stands}.{way}")
        self._about(end, deal)

    def _about_company(self, end: End, company: End) -> None:
        rec = self.rec(end)
        word = _BY_NAME[end.type_name].singular
        held, deal = rec.get("account_id"), rec["opportunity_id"]
        its = (self.data["sl_opportunities"].get(deal) or {}).get("account_id") if deal else None
        if company.key == held or (company.key == its and end.obj != "Note"):
            return
        if end.calendar:
            raise self._calendar(end, company)
        if deal and company.key == its and not held:  # a note shows the company it holds itself: the deal brings it
            self._about(end, End("deals", "Opportunity", "sl_opportunities", deal, ids.to_id(deal)))
            return
        if deal:
            stands = f"on the company {ids.to_id(its)}." if its else ("on no company yet. Link the deal to the company, "
                                                                     "and what is about the deal follows.")
            raise sentence(f"The company's records hold {a(word)} that is about a deal on the company of that deal: {end} "
                           f"is about the deal {ids.to_id(deal)}, which stands {stands}")
        if held:
            raise sentence(f"The company's records hold one company for {a(word)}: {end} stands on the company "
                           f"{ids.to_id(held)} already and cannot be linked to {company} as well.")
        self._about(end, company)

    # ----- the end
    def keep(self, inputs: list | None = None) -> Portal:
        """The changes become real, and the account as it then stands. Refused when a check of the company could read a
        record before and not after; inputs are those of the call, so that the refusal can say which it is about."""
        self._readable(inputs or [{}])
        for obj in self._new:
            counter, letters = KEYS[obj]
            held = self.trial.real.get(self.org.source(obj).record_set, {})
            self.store.next_free(counter, FIRST_NUMBER, held, lambda n, letters=letters: f"{letters}-{n}")
        self.trial.keep()
        return Portal(Org(self.store, self.org.today, self.org.user_key))

    def _readable(self, inputs: list) -> None:
        real, data, changed = self.trial.real, self.data, self.trial.changed
        if not changed or not unreadable(real, data, changed, self.today):
            return
        start, number = 0, 1
        for number, end in enumerate(self._touched, 1):
            if unreadable(real, data, changed[start:end], self.today):
                break
            start = end
        with input_of(number, inputs):
            raise sentence("The company's own checks could not read the records after this change, so the company's records "
                           "cannot take it.", NOT_READ)


def _types_from(name: str) -> str:
    """The association types that start at an object type, in one sentence."""
    there = [f"{type_id} to {link.two if forward else link.one}" for type_id, (link, forward) in _LINK_OF.items()
             if (link.one if forward else link.two) == name]
    return f"From {name} it has {', '.join(there)}." if there else f"It has none from {name}."

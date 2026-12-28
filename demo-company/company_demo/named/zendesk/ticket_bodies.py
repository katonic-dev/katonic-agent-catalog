"""What the body of a change of a ticket means: each field a caller sends, checked, as the company's own keys and words.

Nothing is written here. A function takes the call, the Faults of the call and what was sent. It gives what the company
would hold. Where something cannot be taken it adds an entry to the Faults and goes on, so that one answer names every
fault. ticket_changes.py stops the call when there are any, and only then writes.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone

from ..routes import without_key
from . import ids, people
from .fields import OF_THE_COMPANY, Field, field_of, shown, value_of, word_of, words
from .shared import as_text, card_endings, entry, field_entry, has_inbox_seat, invalid, masked, spaced, teammates

BLANK, INVALID = "blank", "invalid"
LONGEST_TEXT = 65_536        # bytes of a comment: the product cuts there, the door refuses
CHANNEL_OF_VIA = {0: "web form", 4: "email", 29: "chat", 34: "phone"}   # the product's number of a channel
NEEDED_FIELDS = ("category", "impact")                                  # a new ticket needs them, and none is cleared
# The fields the product keeps and the company has no place for. Nothing in one of them passes, a value is refused.
WITHOUT_A_PLACE = (
    "type", "problem_id", "due_at", "brand_id", "ticket_form_id", "custom_status_id", "forum_topic_id", "recipient",
    "followers", "email_ccs", "collaborators", "collaborator_ids", "additional_collaborators", "sharing_agreement_ids",
    "macro_ids", "attribute_value_ids", "via_followup_source_id", "voice_comment", "metadata", "system_metadata")
NO_REQUESTER = ("A ticket needs a requester: a contact of a customer, by requester_id or by the contact's address in "
                "requester.")
_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]{1,6})?)?(Z|[+-][0-9]{2}:[0-9]{2})?")


class Faults:
    """Everything that is wrong with one body, by the name of the field, in the form that invalid() takes."""

    def __init__(self):
        self.details: dict[str, list[dict]] = {}

    def add(self, name: str, kind: str, sentence: str) -> None:
        self._put(name, entry(kind, sentence))

    def at_field(self, field: Field, kind: str, sentence: str) -> None:
        """A fault of a ticket field of the company: it stands under base, with the id of the field."""
        self._put("base", field_entry(kind, field.title, sentence, ids.field_id(field.number),
                                      "FieldTagger" if field.type == "tagger" else "FieldText"))

    def _put(self, name: str, one: dict) -> None:
        held = self.details.setdefault(name, [])
        if one not in held:
            held.append(one)

    def stop(self, call) -> None:
        """Refuse the call when anything was wrong."""
        if self.details:
            raise invalid(call, self.details)


# ------------------------------------------------------------------ words for a sentence
def told(call, value) -> str:
    """A value of the caller as a sentence names it. The company's key goes before the cut, so no part of it is left."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = masked(without_key(call.ctx, text))
    return text if len(text) <= 100 else text[:100] + "..."


def _organizations(keys: list[str]) -> str:
    return " and ".join(str(ids.organization_id(key)) for key in keys) or "none"


# ------------------------------------------------------------------ texts
def card_number(written: str, sent: str) -> str | None:
    """The sentence that refuses a card number (the company's rule EM-6), None where there is none. It is looked for in
    the text as it would be written and in what was sent, with a space for every tag."""
    endings = list(dict.fromkeys(card_endings(written, spaced(sent))))
    if not endings:
        return None
    return (f"The text holds what the company's rule EM-6 takes for a card number (13 to 19 digits, ending "
            f"{' and '.join(endings)}). The company keeps no card number in its records: leave it out, or give its last "
            "four digits only.")


def one_line(sent: str) -> str:
    """A text without its tags, every run of white space one space."""
    return " ".join(as_text(sent).split())


def comment_text(call, faults: Faults, sent: dict, name: str = "comment") -> str | None:
    """The text of a comment. name is the field that carried it: a new ticket may send its description instead."""
    if "body" in sent and "html_body" in sent:
        return faults.add("comment", INVALID, "Send body or html_body, not both.")
    given = sent.get("body", sent.get("html_body", ""))
    if len(given.encode("utf-8")) > LONGEST_TEXT:
        return faults.add("comment", INVALID, "The text is longer than 64 kB. The product would cut it; this door keeps "
                                              "nothing in part.")
    text = as_text(given)
    if not text:
        return faults.add("comment", BLANK, "The comment has no text.")
    card = card_number(text, given)
    if card:
        return faults.add(name, INVALID, card)
    return text


def no_uploads(faults: Faults, sent: dict) -> None:
    if sent.get("uploads"):
        faults.add("comment", INVALID, "The company's records have no place for uploads.")


def subject(faults: Faults, sent: dict) -> str | None:
    """The subject, None when neither name is sent or it cannot be taken. raw_subject wins."""
    name = next((name for name in ("raw_subject", "subject") if name in sent), None)
    if name is None:
        return None
    if name == "raw_subject" and "{{" in sent[name]:
        return faults.add(name, INVALID, "This door fills no placeholder. Send subject.")
    text = one_line(sent[name])
    card = card_number(text, sent[name])
    return faults.add(name, INVALID, card) if card else text


def tags(call, faults: Faults, sent: dict) -> list[str] | None:
    """The tags, each once. None when none are sent: null says the same."""
    if sent.get("tags") is None:
        return None
    kept = list(dict.fromkeys(tag.strip() for tag in sent["tags"]))
    for tag in kept:
        wrong = _wrong_in_a_tag(call, tag)
        if wrong:
            faults.add("tags", INVALID, wrong)
    return kept


def _wrong_in_a_tag(call, tag: str) -> str | None:
    if not tag:
        return "A tag cannot be empty."
    if any(sign.isspace() for sign in tag):
        return f'The tag "{told(call, tag)}" has a space in it.'
    # L, M and N: letters, the marks that many scripts write their vowels with, and digits
    other = [sign for sign in dict.fromkeys(tag) if sign not in "-_:/" and unicodedata.category(sign)[0] not in "LMN"]
    if other:
        return (f'The tag "{told(call, tag)}" holds {" ".join(other[:10])}. A tag takes letters, digits, - _ : and /.')
    return card_number(tag, tag)


# ------------------------------------------------------------------ who asks, and for which customer
def requester(call, faults: Faults, sent: dict) -> str | None:
    """The key of the contact that requester_id or requester names. None when neither is sent or it names no contact."""
    if "requester_id" in sent:
        return _contact(call, faults, "requester_id", sent["requester_id"])
    if "requester" not in sent:
        return None
    given = sent["requester"]
    if given is None:
        return faults.add("requester_id", BLANK, NO_REQUESTER)
    if isinstance(given, dict):
        other = [name for name in given if name not in ("email", "name")]
        if other:
            return faults.add("requester", INVALID, f"requester takes email, with name beside it, and not "
                                                    f"{told(call, ', '.join(other))}.")
        given = given.get("email")
        if not isinstance(given, str) or not given.strip():
            return faults.add("requester", INVALID, "requester needs the address of a contact in email.")
        return _by_address(call, faults, given)
    if isinstance(given, str) and given.strip() and not re.fullmatch(r"[0-9]+", given.strip()):
        return _by_address(call, faults, given)
    if isinstance(given, bool) or not isinstance(given, (int, str)) or given == "" or str(given).isspace():
        return faults.add("requester", INVALID, "requester is an id, an address, or an object with email.")
    return _contact(call, faults, "requester", given.strip() if isinstance(given, str) else given)


def _contact(call, faults: Faults, name: str, given) -> str | None:
    key = ids.user_key(call.store, given)
    if key in call.store.data["su_contacts"]:
        return key
    if key:
        return faults.add(name, INVALID, f"{told(call, given)} is an employee. The requester is a contact of a customer.")
    return faults.add(name, INVALID, f"There is no contact with the id {told(call, given)}. This door makes no contact.")


def _by_address(call, faults: Faults, given: str) -> str | None:
    wanted = given.strip().casefold()
    for key, contact in call.store.data["su_contacts"].items():
        if (contact.get("email") or "").casefold() == wanted:
            return key
    return faults.add("requester", INVALID, f"There is no contact with the address {told(call, given.strip())}. This door "
                                            "makes no contact.")


def customer(call, faults: Faults, sent: dict, contact: str, present: str | None = None) -> str | None:
    """The key of the customer the ticket belongs to, for this contact. present is the one it has now, None for a new
    ticket: it stays when the contact belongs to it and no other is sent."""
    of = people.customers_of(call.store, contact)
    if "organization_id" in sent:
        given = ids.organization_key(call.store, sent["organization_id"])
        if given in of:
            return given
        return faults.add("organization_id", INVALID, "The requester does not belong to "
                                                      f"{told(call, sent['organization_id'])}, but to {_organizations(of)}.")
    if present in of:
        return present
    if len(of) == 1:
        return of[0]
    if of:
        return faults.add("organization_id", BLANK, f"The requester belongs to {_organizations(of)}. Send organization_id.")
    return faults.add("requester_id", INVALID, "The requester belongs to no customer, and a ticket is a customer's.")


def organization_there(call, faults: Faults, sent: dict) -> None:
    """All that can be said of an organization while nobody knows who asks."""
    if "organization_id" in sent and not ids.organization_key(call.store, sent["organization_id"]):
        faults.add("organization_id", INVALID, f"There is no organization {told(call, sent['organization_id'])}.")


# ------------------------------------------------------------------ the ticket fields of the company
def fields(call, faults: Faults, sent: dict, record: dict | None = None) -> dict:
    """The values of custom_fields by the company's key, in the order of the fields. record is the ticket they are for,
    None for a new one: that needs NEEDED_FIELDS."""
    named: dict[int, Field] = {}
    values: dict[str, str | None] = {}
    for item in sent.get("custom_fields") or []:
        field = field_of(item["id"])
        if field is None:
            faults.add("custom_fields", INVALID, f"There is no ticket field with the id {told(call, item['id'])}.")
        elif not field.source:
            faults.add("custom_fields", INVALID, f"Send {field.title.lower()} itself, not as a custom field.")
        elif field.number in named:
            faults.at_field(field, INVALID, "sent twice.")
        else:
            named[field.number] = field
            if "value" not in item:
                faults.at_field(field, BLANK, "the value is missing. Send null to clear a field.")
            elif not field.editable:
                _read_only(faults, field, item["value"], record)
            else:
                values[field.source] = _value(call, faults, field, item["value"])
    if record is None:
        for field in OF_THE_COMPANY:
            if field.source in NEEDED_FIELDS and field.number not in named:
                faults.at_field(field, BLANK, f"needed. It takes {_options(call, field)}.")
    return {field.source: values[field.source] for field in OF_THE_COMPANY if field.source in values}


def _options(call, field: Field) -> str:
    return ", ".join(value_of(word) for word in words(call.store, field))


def _read_only(faults: Faults, field: Field, value, record: dict | None) -> None:
    """What the ticket shows already passes. A new ticket shows nothing yet."""
    if (None if value == "" else value) != (shown(field, record.get(field.source)) if record else None):
        faults.at_field(field, INVALID, "this field is read only.")


def _value(call, faults: Faults, field: Field, value) -> str | None:
    """The company's value for one field. None clears it."""
    if field.type == "tagger":
        if value is None or value == "":
            return faults.at_field(field, BLANK, f"needed. It takes {_options(call, field)}.")
        word = word_of(call.store, field, value) if isinstance(value, str) else None
        if word is None:
            faults.at_field(field, INVALID, f"{told(call, value)} is no option. It takes {_options(call, field)}.")
        return word
    if value is None:
        return None
    if not isinstance(value, str):
        return faults.at_field(field, INVALID, "the value is a text.")
    text = one_line(value)
    card = card_number(text, value)
    if card:
        return faults.at_field(field, INVALID, card)
    if field.source == "topic_id" and text and text not in call.store.data["su_topics"]:
        return faults.at_field(field, INVALID, f"there is no topic {told(call, text)}.")
    return text or None


# ------------------------------------------------------------------ with whom the ticket is
def with_whom(call, faults: Faults, sent: dict, owner: str | None = None, team: str | None = None) -> tuple:
    """(the key of the employee, the NAME of the team) the ticket goes to, each or None. owner and team are who has it.

    A group keeps only a person who has a seat in it, whoever names the two. Somebody without a seat in any group
    cannot be given a ticket and is refused.
    """
    store = call.store
    if sent.get("assignee_email") is not None:
        faults.add("assignee_email", INVALID, "No employee's address is held. Use assignee_id.")
    if sent.get("assignee_id") is not None:
        given = ids.user_key(store, sent["assignee_id"])
        if given is None:
            faults.add("assignee_id", INVALID, f"There is no user {told(call, sent['assignee_id'])}.")
        elif not has_inbox_seat(store, given):
            faults.add("assignee_id", INVALID, f"{told(call, sent['assignee_id'])} has no seat in a group and can be given "
                                               "no ticket.")
        owner = given
    elif "assignee_id" in sent:
        owner = None
    if "group_id" not in sent:
        return owner, team
    if sent["group_id"] is None:
        return None, None
    group = ids.group_key(store, sent["group_id"])
    if group is None:
        faults.add("group_id", INVALID, f"There is no group {told(call, sent['group_id'])}.")
        return owner, team
    return owner if owner in people.members(store, group) else None, store.data["su_teams"][group]["name"]


# ------------------------------------------------------------------ what cannot be written
def without_a_place(faults: Faults, sent: dict) -> None:
    for name in WITHOUT_A_PLACE:
        if name in sent and sent[name] is not None and sent[name] != [] and sent[name] != {}:
            faults.add(name, INVALID, f"The company's records have no place for {name}.")


def not_a_machine(faults: Faults, sent: dict) -> None:
    if sent.get("support_type", "agent") != "agent":
        faults.add("support_type", INVALID, "Every ticket of this company is with an agent.")


def no_hold(faults: Faults, sent: dict) -> None:
    if sent.get("status") == "hold":
        faults.add("status", INVALID, "The company has no state for a ticket on hold. Use pending.")


def is_employee(call, key: str | None) -> bool:
    """Whether a key is one of the 19 employees of customer service, who may write and open tickets."""
    return key in teammates(call.store)


# ------------------------------------------------------------------ the safe update
def seconds_of_stamp(given: str) -> float | None:
    """A time of the caller as Unix seconds, None when it is no time. One without a zone is read as UTC."""
    if not _STAMP.fullmatch(given):
        return None
    try:
        at = datetime.fromisoformat(given)
        return (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).timestamp()
    except (ValueError, OverflowError):
        return None

"""The ticket fields of the Zendesk door, their options, and the words of a ticket: its status, priority and channel.

Three fields are the product's own. Fifteen are the door's: they carry what the company holds of a ticket and the
product has no place for. A drop-down shows the company's word with _ for every space, as the product writes the value
of an option.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import ids
from .shared import masked, when

STATUSES = ("new", "open", "pending", "hold", "solved", "closed")   # in the product's order, which sorts and compares
PRIORITIES = ("low", "normal", "high", "urgent")
STATUS_OF_STATE = {"new": "new", "open": "open", "waiting on us": "open", "pending customer": "pending",
                   "resolved": "solved", "closed": "closed"}
CHANNELS = {"web form": "web", "email": "mail", "chat": "chat", "phone": "phone_call_inbound"}
# The words stand in a table inside systems/support_contacts.py and cannot be imported. A test compares them.
IMPACTS = ("a safety risk", "a site stopped", "one order", "a question")


@dataclass(frozen=True)
class Field:
    """A ticket field. number is the part of its id, key what the product calls it, source the company's key."""

    number: int
    key: str
    type: str
    title: str
    source: str = ""
    editable: bool = True
    more: str = ""       # what its description says beyond who keeps it

    @property
    def of_a_time(self) -> bool:
        """Whether it holds a time: First response, Resolved and Closed."""
        return self.source.endswith("_at")


FIELDS: tuple[Field, ...] = (
    Field(1, "standard::subject", "subject", "Subject"),
    Field(2, "standard::status", "status", "Status"),
    Field(3, "standard::priority", "priority", "Priority"),
    Field(101, "category", "tagger", "Category", "category", more="A new ticket needs it."),
    Field(102, "impact", "tagger", "Impact", "impact", more="A new ticket needs it."),
    Field(103, "order_id", "text", "Order", "order_id"),
    Field(104, "invoice_number", "text", "Invoice", "invoice_number"),
    Field(105, "site_address", "text", "Site address", "site_address"),
    Field(106, "job_number", "text", "Job number", "job_number"),
    Field(107, "asset_tag", "text", "Asset tag", "asset_tag"),
    Field(108, "topic_id", "text", "Help topic", "topic_id"),
    Field(109, "reporter", "text", "Reported by", "reporter", False, "Read only."),
    Field(110, "company_state", "tagger", "State in the company", "state", False,
          "Read only. It tells waiting on us from open."),
    Field(111, "first_response_at", "text", "First response", "first_response_at", False, "Read only."),
    Field(112, "resolved_at", "text", "Resolved", "resolved_at", False, "Read only."),
    Field(113, "closed_at", "text", "Closed", "closed_at", False, "Read only."),
    Field(114, "promised_updates", "textarea", "Promised updates", "promised_updates", False, "Read only."),
    Field(115, "attachment_names", "text", "Files named", "attachments", False,
          "Read only. The files themselves are not held."))
BY_NUMBER = {field.number: field for field in FIELDS}
OF_THE_COMPANY = tuple(field for field in FIELDS if field.source)
STATE_FIELD = 110


# ------------------------------------------------------------------ the words of a ticket
def status_of(state: str) -> str:
    """The product's status for a state of the company. A state that is not known is a fault of the door."""
    if state not in STATUS_OF_STATE:
        raise ValueError(f"The company's state {state!r} has no status here.")
    return STATUS_OF_STATE[state]


def value_of(word: str | None) -> str | None:
    """The value of an option for one of the company's words: damaged_or_faulty_goods."""
    return word.lower().replace(" ", "_") if word else None


def via_of(channel: str) -> dict:
    """The channel a ticket came by, as the product writes it."""
    if channel not in CHANNELS:
        raise ValueError(f"The company's channel {channel!r} has no word here.")
    return {"channel": CHANNELS[channel],
            "source": {"from": {}, "to": {}, "rel": "inbound" if channel == "phone" else None}}


# ------------------------------------------------------------------ the fields as records
def field_of(given) -> Field | None:
    """The ticket field with this id, None when there is none."""
    return BY_NUMBER.get(ids.field_number(given))


def words(store, field: Field) -> list[str]:
    """The company's words that a drop-down takes, in the order of its options. [] for any other field."""
    if field.source == "category":
        return [kept["category"] for kept in store.data["su_categories"].values()]
    return {"impact": list(IMPACTS), "state": list(STATUS_OF_STATE)}.get(field.source, [])


def word_of(store, field: Field, value) -> str | None:
    """The company's word for the value of an option, None where the drop-down has no such option."""
    return next((word for word in words(store, field) if value_of(word) == value), None)


def word_of_option(store, given) -> tuple[Field, str] | None:
    """(the field, the company's word) of an option's id, None when there is no such option."""
    found = ids.option_place(given)
    field = BY_NUMBER.get(found[0]) if found else None
    held = words(store, field) if field else []
    return (field, held[found[1] - 1]) if held and found[1] <= len(held) else None


def ticket_field(call, field: Field) -> dict:
    """The full form of a ticket field."""
    ident = ids.field_id(field.number)
    says = f"Kept by the company as {field.source}. {field.more}".strip() if field.source else "The product's own field."
    out = {
        "id": ident, "url": call.link(f"/api/v2/ticket_fields/{ident}.json"), "key": field.key, "type": field.type,
        "title": field.title, "raw_title": field.title, "title_in_portal": field.title, "raw_title_in_portal": field.title,
        "description": says, "raw_description": says, "agent_description": says,
        "position": FIELDS.index(field) + 1, "active": True, "required": False, "collapsed_for_agents": False,
        "visible_in_portal": False, "editable_in_portal": False, "required_in_portal": False,
        "agent_can_edit": field.editable, "removable": bool(field.source), "created_at": None, "updated_at": None}
    if field.type == "tagger":
        out["custom_field_options"] = [
            {"id": option, "name": word, "raw_name": word, "value": value_of(word), "default": False, "position": place,
             "url": call.link(f"/api/v2/ticket_fields/{ident}/options/{option}.json")}
            for place, word in enumerate(words(call.store, field), 1) for option in [ids.option_id(field.number, place)]]
    if field.key in ("standard::priority", "standard::status"):
        held = PRIORITIES if field.key == "standard::priority" else [word for word in STATUSES if word != "hold"]
        out["sub_type_id"] = 0
        out["system_field_options"] = [{"name": word.capitalize(), "value": word} for word in held]
    return out


# ------------------------------------------------------------------ the values of a ticket
def shown(field: Field, held):
    """What the company holds under a field, as the product shows the value. Nothing, an empty list and an empty text
    are null."""
    if not held:
        return None
    if field.type == "tagger":
        return value_of(held)
    if field.source == "promised_updates":
        return "\n".join(_promise(promise) for promise in held)
    if field.source == "attachments":
        return ",".join(held)
    if field.of_a_time:
        return when(held)
    return masked(held)


def _promise(promise: dict) -> str:
    given = f" (given {when(promise['given_at'])})" if promise.get("given_at") else ""
    return f"Due {when(promise['due_at'])}: {masked(promise['what'])}{given}"


def custom_fields(ticket: dict) -> list[dict]:
    """The values of the company's fields on a ticket, in the order of the fields."""
    return [{"id": ids.field_id(field.number), "value": shown(field, ticket.get(field.source))} for field in OF_THE_COMPANY]

"""The lists of the desk in the Zendesk door: views, the SLA policy, and the record types the company has none of.

A view holds its conditions and nothing else: the tickets in it are found with them at each call. The policy is read
from the two constants the company's own code works with. Macros, queues, requests and satisfaction ratings are empty:
the company has no record that could honestly stand as one.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...systems.support_shared import FIRST_RESPONSE_HOURS, RESOLUTION_DAYS
from . import ids, people
from .fields import PRIORITIES, STATUSES, status_of
from .paging import page_of, sorted_as_asked
from .shared import when
from .tickets import columns, group_key, tickets
from .trail import assigned_at, assignee_updated_at, requester_updated_at


# ------------------------------------------------------------------ views
@dataclass(frozen=True)
class View:
    """A view: every condition has to hold. A condition is (field, operator, value), as the product writes them."""

    number: int
    title: str
    conditions: tuple


_UNSOLVED = ("status", "less_than", "solved")
_STANDARD = (  # titles of the product's standard set; the conditions are the door's reading
    View(1, "Unassigned tickets", (_UNSOLVED, ("assignee_id", "is", ""))),
    View(2, "All unsolved tickets", (_UNSOLVED,)),
    View(3, "Pending tickets", (("status", "is", "pending"),)))


def views(store) -> list[View]:
    """All views in their order: three of the product's standard set, then one of the door's own for each team."""
    return [*_STANDARD, *(
        View(ids.team_view_number(key), f"Unsolved: {store.data['su_teams'][key]['name']}",
             (_UNSOLVED, ("group_id", "is", str(ids.group_id(key))))) for key in people.groups(store))]


def view_of(store, given) -> View | None:
    """The view with this id, None when there is none."""
    number = ids.view_number(given)
    return next((held for held in views(store) if held.number == number), None)


def view(call, held: View) -> dict:
    """The full form of a view."""
    return {
        "id": ids.view_id(held.number), "title": held.title, "active": True, "default": False,
        "position": views(call.store).index(held) + 1, "description": "A view of this door. The company keeps none.",
        "conditions": {"all": [{"field": name, "operator": operator, "value": value}
                               for name, operator, value in held.conditions], "any": []},
        "execution": {
            "group_by": None, "group_order": None, "sort_by": "nice_id", "sort_order": "asc",
            "sort": {"id": "nice_id", "title": "ID", "order": "asc"},
            "columns": [{"id": name, "title": title} for name, title in (
                ("nice_id", "ID"), ("status", "Status"), ("priority", "Priority"), ("description", "Subject"),
                ("created", "Requested"), ("updated", "Updated"), ("assignee", "Assignee"), ("group", "Group"))]},
        "restriction": None, "created_at": None, "updated_at": None}


def _meets(store, record: dict, condition: tuple) -> bool:
    name, operator, value = condition
    if name == "status":
        held = status_of(record["state"])
    elif name == "assignee_id":
        held = str(people.user_ref(store, record["owner_id"]) or "")
    elif name == "group_id":
        team = group_key(store, record)
        held = str(ids.group_id(team)) if team else ""
    else:
        raise ValueError(f"No view asks for {name}.")
    if operator == "is":
        return held == value
    if operator == "less_than" and name == "status":
        return STATUSES.index(held) < STATUSES.index(value)
    raise ValueError(f"No view compares {name} with {operator}.")


def tickets_of(store, held: View) -> list[dict]:
    """The company's records of the tickets that meet every condition of a view, by id."""
    return [record for record in tickets(store) if all(_meets(store, record, condition) for condition in held.conditions)]


def view_columns(store) -> dict:
    """What the tickets of a view can be sorted by: the columns of a view that the door serves."""
    of = columns(store)
    return {
        "nice_id": of["id"], "status": of["status"], "priority": of["priority"], "created": of["created_at"],
        "updated": of["updated_at"], "assignee": of["assignee"], "group": of["group"], "requester": of["requester"],
        "organization": of["organization"], "solved": lambda record: when(record.get("resolved_at")),
        "assigned": lambda record: when(assigned_at(record)),
        "updated_assignee": lambda record: when(assignee_updated_at(record)),
        "updated_requester": lambda record: when(requester_updated_at(store, record))}


# ------------------------------------------------------------------ the SLA policy
def sla_policy(call) -> dict:
    """The one policy: the company's times for a first response and for a resolution, day and night."""
    urgent_first = PRIORITIES[::-1]
    targets = [("first_reply_time", name, FIRST_RESPONSE_HOURS[name] * 60) for name in urgent_first]
    targets += [("total_resolution_time", name, RESOLUTION_DAYS[name] * 24 * 60) for name in urgent_first]
    return {
        "id": ids.SLA_POLICY, "url": call.link(f"/api/v2/slas/policies/{ids.SLA_POLICY}.json"),
        "title": "The company's service times", "description": "Rules SV-1 and SV-2 of the company, for every ticket.",
        "position": 1, "filter": {"all": [], "any": []},
        "policy_metrics": [{"priority": priority, "metric": name, "target": minutes, "target_in_seconds": minutes * 60,
                            "business_hours": False} for name, priority, minutes in targets],
        "created_at": None, "updated_at": None}


# ------------------------------------------------------------------ the types without a record
def nothing(call, wrapper: str, names: list | tuple = ()):
    """The answer of a list that is always empty. How it is sorted and paged is checked as on any other list; names is
    the side data that was asked for, each an empty list."""
    served = call.record["query"]["properties"]
    words = [word.removeprefix("-") for name in ("sort", "sort_by") for word in served.get(name, {}).get("enum", [])]
    rows = sorted_as_asked(call, [], dict.fromkeys(words, lambda record: None), lambda record: 0)
    return page_of(call, rows, wrapper, lambda record: {}, lambda shown: {name: [] for name in dict.fromkeys(names)})

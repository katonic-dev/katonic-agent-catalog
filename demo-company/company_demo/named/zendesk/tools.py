"""The three tools of the Zendesk door that are no route and have a handler of their own. The other 31 are routes.

Each asks first who acts, as a route does. The two utilities have the vendor's names and purposes; what they take and
answer is ours.
"""

from __future__ import annotations

from ..routes import without_key
from .shared import acting, not_there

LONGEST_SHOWN = 100  # characters of a name in a sentence


def list_active_incidents(call):
    """Disturbances of the vendor's own service. The company holds none, whatever subdomain says."""
    acting(call)
    return {"data": [], "included": []}


def check_execution(call):
    acting(call)
    raise not_there(call, "No tool of this door starts an execution: every call answers at once, so there is nothing to ask "
                          "about.")


def resolve_tool_schema(call):
    """The schema that tools/list gives for a tool of the door: of one that changes too, and at an address that reads."""
    acting(call)
    name = call.args["tool_name"]
    if name not in call.door.tools:
        shown = without_key(call.ctx, name)  # before it is cut, so that no part of the key is left
        shown = shown if len(shown) <= LONGEST_SHOWN else f"{shown[:LONGEST_SHOWN]}..."
        raise not_there(call, f"This door has no tool {shown}. tools/list gives the names.")
    return {"tool_name": name, "input_schema": call.door.tools[name]["inputSchema"]}


HANDLERS = {"C_incidents_list_active_incidents": list_active_incidents, "check_execution": check_execution,
            "resolve_tool_schema": resolve_tool_schema}

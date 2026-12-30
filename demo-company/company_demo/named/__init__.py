"""Named doors: a second MCP address on a system, with the tool list of a named product's own MCP server, and beside it,
where the door has one, a part of the product's own API.

README.md beside this file says what every named door keeps to and how one is added.
"""

from __future__ import annotations

import importlib
import json

from fastapi import FastAPI, Request

from ..common import Ctx, same_key
from .access_log import keep_out_of_the_log
from .api_http import WORDS, below, credential_of
from .door import INSTALLED, Blocks, Call, DoorError, NamedDoor, Server, arguments_problem, install_door, load_spec
from .routes import Answer, Fault, RouteCall, RouteError, cursor_for, fault_of, place_of, run_route

__all__ = ["Answer", "Blocks", "Call", "DoorError", "Fault", "NamedDoor", "RouteCall", "RouteError", "Server",
           "arguments_problem", "cursor_for", "doors", "fault_of", "forget", "has_key", "install_door", "install_named",
           "load_spec", "place_of", "reads_only", "run_route", "PACKAGES"]

MOST_READ = 256 * 1024  # a call that only reads is short: a longer body is never looked into to see whether it reads

# One package per door, beside this file. Each exposes DOOR, a NamedDoor.
PACKAGES: tuple = ("salesforce", "intercom", "hubspot", "zendesk")


def doors() -> list[NamedDoor]:
    """The named doors of this company, in the order of PACKAGES."""
    return [importlib.import_module(f"{__name__}.{name}").DOOR for name in PACKAGES]


def install_named(system_key: str, app: FastAPI, ctx: Ctx) -> list[NamedDoor]:
    """Add to a system's sub-application the named doors that sit on it. Returns them. The key of the
    service is kept out of the server's own log from here on."""
    keep_out_of_the_log(ctx.settings.api_key)
    mine = [door for door in doors() if door.system == system_key]
    for door in mine:
        install_door(app, ctx, door)
    return mine


def forget(system: str | None = None) -> None:
    """Forget the repeated writes of the doors on a system, or of every door. A reset calls it: the records that the
    first answers speak of are gone. The keys are in memory only, so a restart forgets them as well."""
    for door in list(INSTALLED):
        if system is None or door.system == system:
            door.kept.clear()


def _message_reads(door: NamedDoor, message) -> bool:
    """Whether one JSON-RPC message to a door certainly writes nothing."""
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return False
    if message.get("id") is None or message["method"] in ("initialize", "ping", "tools/list"):
        return True  # a message without an id is a notification: the door runs nothing for it
    params = message.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    return (message["method"] == "tools/call" and isinstance(name, str) and name in door.tools
            and door.effect(name) == "read")


def _door_reads(door: NamedDoor, path: str, method: str, body: bytes) -> bool:
    for word in WORDS if door.api else ():
        rest = below(path, f"/{door.system}/{door.key}/{word}")
        if rest is not None:
            found = door.paths.match(method, rest)
            return bool(found.route) and door.api["routes"][found.route]["effect"] == "read"
    rest = below(path, f"/{door.system}/{door.key}")
    served = {"", "mcp", "sse", "messages"} | {server.path for server in door.servers.values()}
    served |= {f"{server.path}/sse" for server in door.servers.values()}
    if method != "POST" or rest not in served:
        return False
    data = json.loads(body)
    messages = data if isinstance(data, list) else [data]
    return bool(messages) and all(_message_reads(door, message) for message in messages)


def has_key(ctx: Ctx, scope: dict) -> bool:
    """Whether a request carries the company's key in one of the forms a door may take. Looks at the headers alone."""
    return same_key(ctx, credential_of(Request({**scope, "headers": scope.get("headers") or []}))[1])


def reads_only(path: str, method: str, body: bytes) -> bool:
    """Whether a request goes to a named door and certainly writes nothing: the service then keeps nobody waiting for
    it and looks for no change after it.

    path is the path as it was sent, percent signs and all, from the root of the service. Whatever is not certain is
    False: another address, a body that cannot be read or is over MOST_READ, one message of several that is not known to
    read. Ask it only for a call that has the key (has_key): reading a body as JSON costs time and memory.
    """
    try:
        if len(body) > MOST_READ:
            return False
        parts = path.split("/")[1:3]
        mine = [door for door in list(INSTALLED) if [door.system, door.key] == parts]
        return bool(mine) and all(_door_reads(door, path, method, body) for door in mine)
    except Exception:  # whatever cannot be read is not certain
        return False


def check_systems(system_keys) -> None:
    """Stop the service when a door sits on a system the company does not have: it would never be served."""
    keys = [door.key for door in doors()]
    twice = sorted({key for key in keys if keys.count(key) > 1})
    if twice:
        raise RuntimeError(f"Two named doors share the key {', '.join(twice)}.")
    for door in doors():
        if door.system not in system_keys:
            raise RuntimeError(f"The named door {door.key} sits on {door.system}, which is not a system of this "
                               "company.")
        if door.key in system_keys:
            raise RuntimeError(f"The named door {door.key} has the name of a system of this company.")

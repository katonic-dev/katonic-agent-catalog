"""What every named door shares.

A named door is a second MCP address on a system of the company. Its tool list is the tool list of a named
product's own MCP server, as recorded in specs/<door>.json. This module serves that list: the protocol, the two
transports, the key, narrower addresses, recording calls, the notice. checks.py checks arguments against the spec.
What a tool answers with is the door's own code (one package per door).

A door whose spec records an API has a second face: a part of the product's own API (routes.py, api_spec.py,
api_http.py). A tool may be one of its routes, and is then answered by the route's code.

The plain door of the system (mcp_doors.py) is not touched and does not know about this module.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import uuid
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

from fastapi import FastAPI, Request
from starlette.responses import Response, StreamingResponse

from ..common import Ctx, DemoJSONResponse, key_is_valid, public_scheme
from ..config import COMPANY_NAME, SIMULATED_NOTICE
from ..mcp_doors import HINTS, SUPPORTED
from ..runs import effects_problem, parse_effects
from .api_http import MOST, describe_api, headers_read, install_api, key_in_address
from .api_spec import Paths, derived_schema
from .checks import KEY_OUTSIDE, DoorError, arguments_problem, printable
from .routes import (Answer, Marks, RouteError, ask_from_tool, check_user, holds_key, marks_of, outcome_of, outcome_with,
                     plain_problem, run_route, tool_call, without_key)
from .spec_problems import api_problems, tool_problems

log = logging.getLogger("demo-company.named")
SPECS = Path(__file__).resolve().parent / "specs"
EFFECTS_HERE = ("read", "change")  # a named door has no drafts
RESERVED = ("messages", "rest", "rest-read")  # the paths under the door that no server may take
HINT_NAMES = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")  # what a spec may record of a tool
INSTALLED: "weakref.WeakSet[NamedDoor]" = weakref.WeakSet()  # the doors that some service of this process serves
_KEY = re.compile(r"^[a-z][a-z0-9-]*$")
_PATH = re.compile(r"^[A-Za-z0-9._~-]+(/[A-Za-z0-9._~-]+)*$")


class Blocks(list):
    """An answer in several text blocks: one text per block. A handler gives it where the product answers so."""


@dataclass(frozen=True)
class Server:
    """One MCP server of the product, as the door serves it."""

    id: str
    name: str
    path: str
    real_address: str
    tools: tuple
    info: dict
    info_published: bool


@dataclass
class Call:
    """One call of one tool: what a handler is given."""

    ctx: Ctx
    door: "NamedDoor"
    server: Server
    tool: str
    args: dict
    origin: str = ""  # the address of the door's system as the caller reached it, without a trailing slash
    options: dict | None = None  # what the address carries after ?, other than effects: for example user=EMP-3351
    base: str = ""  # the base address of the door's API face, for the links of an answer
    request_id: str = ""  # the number this call has in the list of calls
    marks: Marks = field(default_factory=Marks)  # what the routes it asks have to say in the list of calls

    def option(self, name: str, default: str = "") -> str:
        return (self.options or {}).get(name, default)

    def ask(self, route_id: str, path: dict | None = None, query: dict | None = None, body: Any = None,
            headers: dict | None = None) -> Answer:
        """Run a route of the door as the same user. Gives its Answer or raises its RouteError."""
        return ask_from_tool(self, route_id, path, query, body, headers)

    @property
    def store(self):
        return self.ctx.store

    @property
    def today(self):
        return self.ctx.settings.company_today


def load_spec(key: str) -> dict:
    path = SPECS / f"{key}.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class NamedDoor:
    """A door: the recorded tool list of a product, and the code that answers each tool."""

    def __init__(self, spec: dict, handlers: dict[str, Callable[[Call], Any]], routes: dict[str, Callable] | None = None,
                 refusal: Callable | None = None, accepts: Callable | None = None):
        self.spec = spec
        self.handlers = dict(handlers)
        self.api: dict = spec.get("api") or {}  # {} for a door without an API face
        self.routes = None if routes is None else dict(routes)
        self.refusal, self.accepts = refusal, accepts
        self.media_type: str = self.api.get("media_type") or "application/json"
        # the repeated writes, by the store of the service that serves the door: in memory, never among the records
        self.kept: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()
        self.key: str = spec.get("door", "")
        self.product: str = spec.get("product", "")
        self.vendor: str = spec.get("vendor", "")
        self.system: str = spec.get("system", "")
        self.tools: dict[str, dict] = spec.get("tools") or {}
        self.servers: dict[str, Server] = {}
        for s in spec.get("servers") or []:
            self.servers[s.get("id", "")] = Server(
                id=s.get("id", ""), name=s.get("name", ""), path=str(s.get("path", "")).strip("/"),
                real_address=s.get("real_address", ""), tools=tuple(s.get("tools") or ()),
                info=dict(s.get("server_info") or {}), info_published=bool(s.get("server_info_published")))
        self.default: str = spec.get("default_server", "")
        problems = self._problems()
        if problems:
            raise RuntimeError(f"The named door {self.key or '(no key)'} cannot be served: " + " ".join(problems))
        if self.api:
            self.paths, self.headers_read = Paths(self.api), headers_read(self.api)
            self.tools = {name: {**tool, "inputSchema": derived_schema(tool, self.api["routes"])} if "route" in tool else tool
                          for name, tool in self.tools.items()}

    @classmethod
    def from_spec(cls, key: str, handlers: dict[str, Callable[[Call], Any]], routes: dict[str, Callable] | None = None,
                  refusal: Callable | None = None, accepts: Callable | None = None) -> "NamedDoor":
        return cls(load_spec(key), handlers, routes, refusal, accepts)

    def _problems(self) -> list[str]:
        out = []
        if self.api:
            out += api_problems(self.api, self.routes, self.refusal, self.accepts)
        elif any(given is not None for given in (self.routes, self.refusal, self.accepts)):
            out.append("The door gives routes, a refusal or accepts, and its spec records no API.")
        records = self.api.get("routes") if isinstance(self.api.get("routes"), dict) else {}
        if not _KEY.match(self.key):
            out.append("Its key must be lower-case letters, digits and hyphens.")
        for name in ("product", "vendor", "system"):
            if not getattr(self, name):
                out.append(f"The spec gives no {name}.")
        if not self.servers:
            out.append("The spec lists no server.")
        if self.default not in self.servers:
            out.append(f"The default server {self.default or '(none)'} is not one of its servers.")
        seen_paths: dict[str, str] = {}
        for server in self.servers.values():
            if not server.id or not server.name:
                out.append("A server has no id or no name.")
            if server.id == "api":
                out.append("A server has the id api, which the list of calls keeps for the API face.")
            if not _PATH.match(server.path) or server.path.split("/")[0] in RESERVED:
                out.append(f"The path of server {server.id} is not usable: {server.path!r}.")
            if server.path in seen_paths:
                out.append(f"Servers {seen_paths[server.path]} and {server.id} share the path {server.path}.")
            seen_paths[server.path] = server.id
            if not server.info.get("name") or not server.info.get("version"):
                out.append(f"Server {server.id} has no server_info name and version.")
            if len(set(server.tools)) != len(server.tools):
                out.append(f"Server {server.id} lists a tool twice.")
            for name in server.tools:
                if name not in self.tools:
                    out.append(f"Server {server.id} lists the tool {name}, which the spec does not describe.")
        listed = {name for server in self.servers.values() for name in server.tools}
        for name, tool in self.tools.items():
            if name not in listed:
                out.append(f"The tool {name} is on no server.")
            if tool.get("effect") not in EFFECTS_HERE:
                out.append(f"The tool {name} has the effect {tool.get('effect')!r}. Use read or change.")
            if not tool.get("description"):
                out.append(f"The tool {name} has no description.")
            schema = tool.get("inputSchema")
            if "route" in tool:
                out += tool_problems(name, tool, records)
                if name in self.handlers:
                    out.append(f"The tool {name} is a route and has a handler. It must have one of the two.")
            elif not isinstance(schema, dict) or schema.get("type") != "object":
                out.append(f"The inputSchema of the tool {name} is not an object schema.")
            hints = tool.get("annotations")
            if hints is not None:
                reads = tool.get("effect") == "read"
                if not isinstance(hints, dict) or any(k not in HINT_NAMES or not isinstance(v, bool)
                                                      for k, v in hints.items()):
                    out.append(f"The annotations of the tool {name} must be true or false for some of: "
                               f"{', '.join(HINT_NAMES)}.")
                elif hints.get("readOnlyHint", reads) != reads:
                    out.append(f"The tool {name} is recorded with readOnlyHint {str(hints['readOnlyHint']).lower()} "
                               f"and has the effect {tool.get('effect')!r}. The two must agree.")
            if name not in self.handlers and "route" not in tool:
                out.append(f"The tool {name} has no handler.")
        for name in self.handlers:
            if name not in self.tools:
                out.append(f"There is a handler for {name}, which is not a tool of the spec.")
        return out

    # ----- what the door shows

    def effect(self, name: str) -> str:
        return self.tools[name]["effect"]

    def tool(self, name: str) -> dict:
        """The tool as an MCP client is given it."""
        t = self.tools[name]
        out: dict = {"name": name}
        if t.get("title"):
            out["title"] = t["title"]
        out["description"] = t["description"]
        out["inputSchema"] = t["inputSchema"]
        # the hints of its effect; where the vendor publishes the hints of the tool, the vendor's, as recorded
        out["annotations"] = {**HINTS[t["effect"]], **(t.get("annotations") or {})}
        return out

    def notice(self, server: Server) -> str:
        return (f"{SIMULATED_NOTICE} This address plays {server.name} of {self.product} for {COMPANY_NAME}, "
                f"from the company's simulated records. It is not {self.product}, and it is not affiliated with "
                f"or endorsed by {self.vendor.rstrip('.')}.")

    def api_notice(self) -> str:
        return (f"The addresses under rest play a part of the {self.api['name']} for {COMPANY_NAME}, from the same simulated "
                f"records. They are not {self.product}, and they are not affiliated with or endorsed by "
                f"{self.vendor.rstrip('.')}.")

    def describe(self, base: str = "") -> dict:
        """What the door is, for a person or a page. base is the address of the door, without a trailing slash."""
        servers = []
        for server in self.servers.values():
            servers.append({
                "id": server.id, "name": server.name, "real_address": server.real_address,
                "address": f"{base}/{server.path}", "sse_address": f"{base}/{server.path}/sse",
                "default": server.id == self.default, "tools": list(server.tools),
                "reads": [n for n in server.tools if self.effect(n) == "read"],
                "changes": [n for n in server.tools if self.effect(n) == "change"]})
        about = {"door": self.key, "product": self.product, "vendor": self.vendor, "system": self.system,
                 "follows": self.spec.get("follows", ""), "checked_on": self.spec.get("checked_on", ""),
                 "sources": list(self.spec.get("sources") or []),
                 "notice": self.notice(self.servers[self.default]),
                 "address": f"{base}/mcp", "sse_address": f"{base}/sse", "servers": servers,
                 "not_published": list(self.spec.get("not_published") or []),
                 "not_served": list(self.spec.get("not_served") or [])}
        if self.api:
            about["notice"] += " " + self.api_notice()
            about["api"] = describe_api(self, base)
        return about


# ---------------------------------------------------------------- serving a door

def install_door(app: FastAPI, ctx: Ctx, door: NamedDoor) -> None:
    """Add the door's addresses to the sub-application of its system."""
    system = app.state.system_key
    if door.system != system:
        raise RuntimeError(f"The named door {door.key} sits on {door.system}, not on {system}.")
    if door.api and not door.accepts(ctx, door.api["users"]["default"]):
        raise RuntimeError(f"The named door {door.key} does not accept its own default employee, "
                           f"{door.api['users']['default']}.")
    INSTALLED.add(door)
    base = f"/{door.key}"
    sessions: dict[str, tuple] = {}

    def note(server: Server, name: str, outcome: str, reason: str = "", marks: Marks | None = None) -> None:
        call = {"system": system, "operation": name, "method": "MCP", "path": f"{base}/{server.path}",
                "effect": door.effect(name), "door": door.key, "server": server.id, "status": None,
                "outcome": outcome}
        if reason:
            call["reason"] = printable(without_key(ctx, reason) if door.api else reason)[:300]
        if marks is not None:
            call.update(marks_of(ctx, marks))
        ctx.store.note_call(call)

    def refusal(server: Server, name: str, text: str, payload: Any = None, marks: Marks | None = None) -> dict:
        note(server, name, "refused", text, marks)
        shown = text if payload is None else payload
        if not isinstance(shown, str):
            shown = json.dumps(shown, ensure_ascii=False)
        return {"isError": True, "content": [{"type": "text", "text": shown}], "_meta": {"demo_data": True}}

    def run(server: Server, name: str, args: Any, allowed, origin: str, options: dict) -> dict:
        effect = door.effect(name)
        if allowed is not None and effect not in allowed:
            listed = " or ".join(e for e in ("read", "draft", "change") if e in allowed)
            why = (f"which lists only the tools that {listed}." if listed else
                   "which was opened with an empty effects and lists no tool. Leave effects out, or name what the address "
                   "may do, for example effects=read.")
            return refusal(server, name, f"{name} is not on this address, {why} Nothing was read, saved or changed.")
        tool = door.tools[name]
        reads_only = allowed is not None and "change" not in allowed
        asked = Call(ctx=ctx, door=door, server=server, tool=name, args=args, origin=origin, options=options,
                     base=f"{origin}{base}/{'rest-read' if reads_only else 'rest'}",
                     request_id=str(ctx.store.calls_made + 1))
        if "route" in tool:
            return run_as_route(server, name, tool, asked)
        problem = plain_problem(asked, tool["inputSchema"])
        if problem:
            return refusal(server, name, problem)
        asked.args = dict(args)
        try:
            with ctx.store.lock:
                value = door.handlers[name](asked)
        except DoorError as refused:
            return refusal(server, name, refused.reason, refused.payload, asked.marks)
        note(server, name, outcome_with(asked.marks, "applied" if effect == "change" else "answered"), marks=asked.marks)
        if isinstance(value, Blocks):
            texts = list(value)
        else:
            texts = [value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)]
        return {"content": [{"type": "text", "text": text} for text in texts], "_meta": {"demo_data": True}}

    def run_as_route(server: Server, name: str, tool: dict, asked: Call) -> dict:
        """A tool that is a route: the route checks the user and the values and answers, and the body of its answer is the
        tool's."""
        made, problem = tool_call(asked, tool)
        if made is None:
            return refusal(server, name, problem)
        try:
            check_user(made)
            answer = run_route(door, made)
        except RouteError as refused:
            return refusal(server, name, refused.reason, refused.payload, made.marks)
        outcome = outcome_with(made.marks, outcome_of(answer, door.effect(name)))
        text = "" if answer.body is None else json.dumps(answer.body, ensure_ascii=False)
        note(server, name, outcome, answer.reason, made.marks)
        out: dict = {"content": [{"type": "text", "text": text}], "_meta": {"demo_data": True}}
        return {"isError": True, **out} if answer.status >= 400 else out

    def named(sent: Any) -> str:
        """A name of the caller as a sentence shows it: the key goes before the cut, so no part of it is left."""
        text = without_key(ctx, f"{sent}")
        return text if len(text) <= 100 else f"{text[:100]}..."

    def handle(server: Server, msg: Any, allowed, origin: str, options: dict, key_outside: bool) -> dict | None:
        """The reply to one message, None for a notification. key_outside: the address or a header of the request holds
        the company's key where it does not belong, so no message of it is answered."""
        if not isinstance(msg, dict):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Not a JSON-RPC message."}}
        method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
        if mid is None:  # a notification
            return None

        def ok(result):
            return {"jsonrpc": "2.0", "id": mid, "result": result}

        def err(code, text):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}

        # before anything of the message is read, and nothing of it is repeated
        if key_outside or holds_key(ctx, msg, as_written=True):
            mid = None if holds_key(ctx, mid, as_written=True) else mid
            name = params.get("name") if method == "tools/call" and isinstance(params, dict) else None
            if isinstance(name, str) and name in server.tools:
                return ok(refusal(server, name, KEY_OUTSIDE))
            if isinstance(name, str) and name in door.tools:
                note(server, name, "refused", KEY_OUTSIDE)
            return err(-32602, KEY_OUTSIDE)
        if not isinstance(params, dict):
            return err(-32602, "params must be an object.")
        if method == "initialize":
            asked = params.get("protocolVersion")
            return ok({"protocolVersion": asked if asked in SUPPORTED else SUPPORTED[-1],
                       "capabilities": {"tools": {"listChanged": False}},
                       "serverInfo": {"name": server.info["name"], "version": server.info["version"]},
                       "instructions": door.notice(server)})
        if method == "ping":
            return ok({})
        if method == "tools/list":
            return ok({"tools": [door.tool(n) for n in server.tools if allowed is None or door.effect(n) in allowed]})
        if method == "tools/call":
            name = params.get("name", "")
            if not isinstance(name, str) or name not in server.tools:
                if isinstance(name, str) and name in door.tools:  # a tool of the door, on another of its servers
                    note(server, name, "refused", f"{name} is not a tool of {server.name}.")
                return err(-32602, f"Unknown tool {named(name)}")
            args = params.get("arguments")
            with ctx.store.lock:  # until the call is listed, so the number it is handed is the number it is listed under
                try:
                    return ok(run(server, name, {} if args is None else args, allowed, origin, options))
                except Exception as failed:  # a fault of the door, never of the caller: say so, and keep it in the log
                    log.exception("The named door %s failed on %s", door.key, name)
                    note(server, name, "refused", f"The door failed on this call: {type(failed).__name__}.")
                    return err(-32603, f"The door failed on this call: {type(failed).__name__}. Nothing more is known.")
        return err(-32601, f"Method not found: {named(method)}")

    def too_large(body: bytes, key_outside: bool) -> dict | None:
        """The refusal of a message over MOST, None for any other. Nobody looks into it, so the reply has no id."""
        if len(body) <= MOST:
            return None
        code, text = -32600, f"The body is over {MOST // (1024 * 1024)} MB. Send a smaller one."
        if key_outside:  # the address was looked at already, as on the API face
            code, text = -32602, KEY_OUTSIDE
        return {"jsonrpc": "2.0", "id": None, "error": {"code": code, "message": text}}

    def denied() -> Response:
        return DemoJSONResponse({"detail": "A valid key is needed. Send it in the X-API-Key header or as "
                                           "'Authorization: Bearer <key>'."}, status_code=401)

    def origin_of(request: Request) -> str:
        """The address of this system as the caller reached it: the root path here ends with the system's key."""
        root = request.scope.get("root_path", "").rstrip("/")
        return f"{public_scheme(request)}://{request.headers.get('host', request.url.netloc)}{root}"

    def options_of(request: Request) -> dict:
        """What the address carries after ?, other than the effects and the session: a door reads these itself."""
        return {k: v for k, v in request.query_params.items() if k not in ("effects", "session_id")}

    def opening(request: Request):
        """(allowed effects, None, whether the key stands where it does not belong) for a request that may go on, or
        (None, the answer that refuses it, False)."""
        if not key_is_valid(ctx, request):
            return None, denied(), False
        if key_in_address(ctx, request):
            return frozenset(), None, True
        raw = request.query_params.get("effects")
        if effects_problem(raw) is not None:
            return None, effects_problem(without_key(ctx, raw)), False
        return parse_effects(raw)[0], None, False

    def rpc_for(server: Server):
        async def rpc_post(request: Request) -> Response:
            allowed, refused, key_outside = opening(request)
            if refused is not None:
                return refused
            over = too_large(await request.body(), key_outside)
            if over is not None:
                return Response(json.dumps(over), media_type="application/json")
            try:
                data = await request.json()
            except (ValueError, RecursionError):  # also brackets nested too deep to read
                return DemoJSONResponse({"detail": "Body is not JSON."}, status_code=400)
            origin, options = origin_of(request), options_of(request)
            if isinstance(data, list):
                replies = [r for r in [handle(server, m, allowed, origin, options, key_outside) for m in data] if r]
                if not replies:
                    return Response(status_code=202)
                return Response(json.dumps(replies), media_type="application/json")
            reply = handle(server, data, allowed, origin, options, key_outside)
            if reply is None:
                return Response(status_code=202)
            return Response(json.dumps(reply), media_type="application/json")

        return rpc_post

    async def mcp_other(request: Request) -> Response:
        if request.method == "DELETE":
            return Response(status_code=200)
        return Response("Use POST for streamable HTTP, or GET the address with /sse for the SSE transport.",
                        status_code=405, headers={"Allow": "POST, DELETE"})

    def sse_for(server: Server):
        async def sse_get(request: Request) -> Response:
            allowed, refused, key_outside = opening(request)
            if refused is not None:
                return refused
            if key_outside:  # there is no message to answer yet, and the stream would begin with the address again
                return DemoJSONResponse({"detail": KEY_OUTSIDE, "applied": False}, status_code=400)
            sid = uuid.uuid4().hex
            # The messages keep what the address carried: its effects and its options.
            kept = [(k, v) for k, v in request.query_params.items() if k != "session_id"]
            narrowed = "&" + urlencode(kept, safe=",") if kept else ""
            q: asyncio.Queue = asyncio.Queue()
            sessions[sid] = (q, server)
            root = request.scope.get("root_path", "").rstrip("/")

            async def stream():
                try:
                    yield f"event: endpoint\ndata: {root}{base}/messages?session_id={sid}{narrowed}\n\n"
                    idle = 0
                    while True:
                        try:
                            item = await asyncio.wait_for(q.get(), timeout=1)
                        except asyncio.TimeoutError:
                            if await request.is_disconnected():
                                return
                            idle += 1
                            if idle % 15 == 0:
                                yield ": ping\n\n"
                            continue
                        yield f"event: message\ndata: {json.dumps(item)}\n\n"
                finally:
                    sessions.pop(sid, None)

            return StreamingResponse(stream(), media_type="text/event-stream",
                                     headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

        return sse_get

    async def messages_post(request: Request) -> Response:
        allowed, refused, key_outside = opening(request)
        if refused is not None:
            return refused
        held = sessions.get(request.query_params.get("session_id", ""))
        if held is None:
            return DemoJSONResponse({"detail": "Unknown or closed session. Open the SSE address again."},
                                    status_code=404)
        q, server = held
        over = too_large(await request.body(), key_outside)
        if over is not None:
            await q.put(over)
            return Response("Accepted", status_code=202)
        try:
            data = await request.json()
        except (ValueError, RecursionError):
            return DemoJSONResponse({"detail": "Body is not JSON."}, status_code=400)
        origin, options = origin_of(request), options_of(request)
        for m in (data if isinstance(data, list) else [data]):
            reply = handle(server, m, allowed, origin, options, key_outside)
            if reply:
                await q.put(reply)
        return Response("Accepted", status_code=202)

    async def about(request: Request) -> Response:
        return DemoJSONResponse(door.describe(f"{origin_of(request)}{base}"))

    taken: set[str] = set()

    def serve(path: str, server: Server) -> None:
        """One server at one path under the door: streamable HTTP at the path, SSE at the path with /sse."""
        if path in taken:
            return
        taken.add(path)
        app.add_route(f"{base}/{path}", rpc_for(server), methods=["POST"], include_in_schema=False)
        app.add_route(f"{base}/{path}", mcp_other, methods=["GET", "DELETE"], include_in_schema=False)
        if f"{path}/sse" not in taken:
            taken.add(f"{path}/sse")
            app.add_route(f"{base}/{path}/sse", sse_for(server), methods=["GET"], include_in_schema=False)
            # Some gateways try a plain POST at the SSE address first: it answers stateless.
            app.add_route(f"{base}/{path}/sse", rpc_for(server), methods=["POST"], include_in_schema=False)

    for server in door.servers.values():
        serve(server.path, server)
    first = door.servers[door.default]
    serve("mcp", first)
    if "sse" not in taken:
        taken.add("sse")
        app.add_route(f"{base}/sse", sse_for(first), methods=["GET"], include_in_schema=False)
        app.add_route(f"{base}/sse", rpc_for(first), methods=["POST"], include_in_schema=False)
    app.add_route(f"{base}/messages", messages_post, methods=["POST"], include_in_schema=False)
    if door.api:
        install_api(app, ctx, door)
    app.add_route(base, about, methods=["GET"], include_in_schema=False)
    # A plain POST at the door's own address is an MCP call of its default server, as on the plain door.
    app.add_route(base, rpc_for(first), methods=["POST"], include_in_schema=False)

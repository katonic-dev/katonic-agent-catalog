"""One MCP door per system, generated from the system's own OpenAPI document.

Two transports are served for each system, so any client or gateway can use it:
  streamable HTTP : POST <system>/mcp   (stateless, JSON replies)
  SSE             : GET  <system>/sse   (then POST <system>/messages?session_id=...)
POST <system>/sse also answers stateless, because some gateways try a plain POST first.
The tool list is built from the OpenAPI document, so names and descriptions cannot drift.
"""

from __future__ import annotations

from .company import C

import asyncio
import json
import re
import uuid
from contextvars import ContextVar
from typing import Any
from urllib.parse import quote, urlencode

from fastapi import FastAPI, Request
from starlette.responses import Response, StreamingResponse

from .common import Ctx, public_scheme, DemoJSONResponse, KEY_HEADER, WRAPPER, key_is_valid, effect_of
from .config import SIMULATED_NOTICE
from .runs import effects_problem, parse_effects, tool_effect, unknown_names_text, unknown_tool_arguments

SUPPORTED = ["2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"]
METHODS = ("get", "post", "put", "patch", "delete")
# What each effect means to an MCP client, in the hints of the protocol. The company is a closed world: no tool
# reaches anything outside it. A draft only adds a draft, so it is not marked as destructive; a change is.
HINTS = {
    "read": {"readOnlyHint": True, "openWorldHint": False},
    "draft": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
    "change": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False},
}
# where the caller reached us, so a tool that returns an address (news page_url) gives one the caller can open
_caller: ContextVar[dict] = ContextVar("mcp_caller", default={})
# the effects the address asked for lists (?effects=read,draft), or None for all
_effects: ContextVar = ContextVar("mcp_effects", default=None)


def _resolve(doc: dict, node: Any, chain: tuple = ()) -> Any:
    """The node with every reference replaced by what it points to, however deep it sits.

    There used to be a limit of eight levels. A list of items that each hold a list went past it, and the tool
    was sent with the reference still in it: the model saw no shape for that argument, and one model provider
    refused the whole request. A reference that leads back to itself is cut to a plain object, so the walk
    always ends.
    """
    if isinstance(node, list):
        return [_resolve(doc, x, chain) for x in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        ref = node["$ref"]
        if ref in chain:
            return {"type": "object"}
        target: Any = doc
        for part in ref.lstrip("#/").split("/"):
            target = target[part]
        return _resolve(doc, target, chain + (ref,))
    if "allOf" in node and len(node["allOf"]) == 1:
        rest = {k: _resolve(doc, v, chain) for k, v in node.items() if k != "allOf"}
        return {**_resolve(doc, node["allOf"][0], chain), **rest}
    return {k: _resolve(doc, v, chain) for k, v in node.items()}


# Where a schema holds other schemas: by argument name, as one schema, or as a list of them. Anything else in a
# schema is a value (a default, the allowed values), and a value is never rewritten.
_BY_NAME = ("properties", "patternProperties", "$defs", "definitions")
_ONE = ("items", "additionalProperties", "not", "contains", "propertyNames", "if", "then", "else")
_LIST = ("allOf", "anyOf", "oneOf", "prefixItems")


def _standard(schema: Any) -> Any:
    """The schema as standard JSON Schema, which is what a tool definition has to be.

    The OpenAPI document is version 3.0, and that version writes two things its own way: "more than 0" is
    "minimum": 0 with "exclusiveMinimum": true, and "may be empty" is "nullable": true. A model provider checks
    each tool definition as JSON Schema and refuses the whole request when one tool fails: one provider
    answered "Invalid request parameters" and another "True is not of type 'number'". So the tool list says the
    same limit the standard way, "exclusiveMinimum": 0, and leaves "nullable" out, as it already did for the
    arguments in the address. The OpenAPI document itself is not changed.
    """
    if not isinstance(schema, dict):
        return schema
    out: dict = {}
    for k, v in schema.items():
        if k == "nullable":
            continue
        if k in _BY_NAME and isinstance(v, dict):
            out[k] = {name: _standard(sub) for name, sub in v.items()}
        elif k in _ONE:
            out[k] = _standard(v)
        elif k in _LIST and isinstance(v, list):
            out[k] = [_standard(x) for x in v]
        else:
            out[k] = v
    for bound, limit in (("exclusiveMinimum", "minimum"), ("exclusiveMaximum", "maximum")):
        flag = out.get(bound)
        if isinstance(flag, bool):
            del out[bound]
            if flag and limit in out:
                out[bound] = out.pop(limit)
    return out


def build_tools(doc: dict) -> dict[str, dict]:
    """operationId -> {tool, method, path, path_params, query_params, body_props}."""
    tools = {}
    for path, item in doc["paths"].items():
        for method in METHODS:
            op = item.get(method)
            if not op:
                continue
            props: dict = {}
            required: list = []
            pp, qp = [], []
            for p in op.get("parameters", []):
                p = _resolve(doc, p)
                sch = _standard(_resolve(doc, p.get("schema", {})))
                sch["description"] = p.get("description", "")
                props[p["name"]] = sch
                (pp if p["in"] == "path" else qp).append(p["name"])
                if p.get("required"):
                    required.append(p["name"])
            body_props: list = []
            body = op.get("requestBody")
            if body:
                schema = _resolve(doc, body["content"]["application/json"]["schema"])
                for k, v in schema.get("properties", {}).items():
                    props[k] = _standard(v)
                    body_props.append(k)
                required += [k for k in schema.get("required", []) if k not in required]
            input_schema = {"type": "object", "properties": props}
            if required:
                input_schema["required"] = required
            tools[op["operationId"]] = {
                "tool": {"name": op["operationId"], "title": op["summary"], "description": op["description"],
                         "inputSchema": input_schema,
                         "annotations": dict(HINTS[op.get("x-effect") or effect_of(method, op.get("summary", ""))])},
                "method": method, "path": path, "path_params": pp, "query_params": qp, "body_props": body_props}
    return tools


# Words that tell nothing apart in an argument name: "date_of_loss" and "loss_date" are the same two words.
_FILLER = {"of", "on", "the", "a", "an", "in", "for", "to", "by"}


def _words(name: str) -> set[str]:
    return {w for w in re.split(r"[_\W]+", name.lower()) if w and w not in _FILLER}


def nearest_argument(name: str, known: list[str]) -> str | None:
    """The argument of the tool that a guessed name most likely meant, or None when no word is shared."""
    words = _words(name)
    best, score = None, 0.0
    for k in known:
        shared = words & _words(k)
        if not shared:
            continue
        s = len(shared) / len(words | _words(k))
        if s > score:
            best, score = k, s
    return best


def unknown_arguments(spec: dict, args: dict) -> list[str]:
    """The names in a call that the tool does not have. An empty wrapper "arguments" names nothing."""
    known = set(spec["path_params"]) | set(spec["query_params"]) | set(spec["body_props"])
    return [k for k in args if k not in known and not (k == WRAPPER and not args[k])]


def refusal_for_unknown(name: str, spec: dict, args: dict, unknown: list[str]) -> str:
    """One answer that says which names are not arguments, what each most likely meant, and what the arguments are.

    A guessed name used to be dropped without a word: an optional field sent as "date_of_loss" saved a draft
    with no date, and the save answered that it was applied. Now nothing is sent, so nothing is half saved.
    """
    known = spec["path_params"] + spec["query_params"] + spec["body_props"]
    named = []
    for k in unknown:
        inner = args[k] if k == WRAPPER and isinstance(args[k], dict) else None
        if inner:
            inside = ", ".join(inner)
            named.append(f"{WRAPPER} (it holds {inside}: send each argument on its own, not inside {WRAPPER})")
            continue
        near = nearest_argument(k, known)
        named.append(f"{k} (the argument is {near})" if near else k)
    missing = [p for p in spec["path_params"] if p not in args]
    text = f"Not sent: {name} has no argument named " + "; ".join(named) + "."
    if missing:
        text += " Missing argument " + ", ".join(missing) + "."
    return text + f" Its arguments are: {', '.join(known)}. Nothing was read, saved or changed."


async def call_asgi(app: Any, method: str, path: str, query: str, body: bytes, headers: dict[str, str],
                    scheme: str = "http"):
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method.upper(),
             "scheme": scheme, "path": path, "raw_path": path.encode(), "query_string": query.encode(),
             "root_path": "", "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
             "server": ("internal", 80), "client": ("internal", 0), "state": {}, "demo_door": "mcp"}
    sent = {"done": False}
    out: dict = {"status": 500, "body": b""}

    async def receive():
        if not sent["done"]:
            sent["done"] = True
            return {"type": "http.request", "body": body, "more_body": False}
        await asyncio.sleep(3600)
        return {"type": "http.disconnect"}

    async def send(message):
        if message["type"] == "http.response.start":
            out["status"] = message["status"]
        elif message["type"] == "http.response.body":
            out["body"] += message.get("body", b"")

    await app(scope, receive, send)
    return out["status"], out["body"]


def install_mcp(app: FastAPI, ctx: Ctx) -> None:
    system = app.state.system_key
    summary_line = app.state.summary_line
    cache: dict = {}
    sessions: dict[str, asyncio.Queue] = {}

    def tools() -> dict:
        if "t" not in cache:
            cache["t"] = build_tools(app.openapi())
        return cache["t"]

    async def run_tool(name: str, args: dict) -> dict:
        spec = tools().get(name)
        if not spec:
            raise KeyError(name)
        unknown = unknown_arguments(spec, args)
        if unknown:
            return {"isError": True, "content": [{"type": "text", "text": refusal_for_unknown(name, spec, args, unknown)}]}
        path = spec["path"]
        for p in spec["path_params"]:
            if p not in args:
                return {"isError": True, "content": [{"type": "text", "text": f"Missing argument {p}."}]}
            path = path.replace("{" + p + "}", quote(str(args[p]), safe=""))
        query = urlencode([(k, args[k]) for k in spec["query_params"] if args.get(k) is not None])
        body_args = {k: args[k] for k in spec["body_props"] if k in args}
        headers = {"content-type": "application/json"}
        if ctx.settings.auth_enabled:
            headers[KEY_HEADER] = ctx.settings.api_key
        payload = json.dumps(body_args).encode() if spec["method"] in ("post", "put", "patch") else b""
        caller = _caller.get()
        if caller.get("host"):
            headers["x-public-root-path"] = caller.get("root_path", "")
            headers["host"] = caller["host"]
        status, raw = await call_asgi(app, spec["method"], path, query, payload, headers,
                                      scheme=caller.get("scheme", "http"))
        text = raw.decode("utf-8", "replace")
        if status >= 400:
            try:
                text = json.loads(text).get("detail", text)
            except ValueError:
                pass
            return {"isError": True, "content": [{"type": "text", "text": f"HTTP {status}: {text}"}]}
        return {"content": [{"type": "text", "text": text}]}

    async def handle(msg: dict) -> dict | None:
        method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
        if mid is None:  # notification
            return None

        def ok(result):
            return {"jsonrpc": "2.0", "id": mid, "result": result}

        def err(code, text):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}

        if method == "initialize":
            asked = params.get("protocolVersion")
            return ok({"protocolVersion": asked if asked in SUPPORTED else SUPPORTED[-1],
                       "capabilities": {"tools": {"listChanged": False}},
                       "serverInfo": {"name": f"{C.slug}-{system}", "version": "1.0.0"},
                       "instructions": f"{SIMULATED_NOTICE} {summary_line}"})
        if method == "ping":
            return ok({})
        if method == "tools/list":
            allowed = _effects.get()
            return ok({"tools": [t["tool"] for t in tools().values()
                                 if allowed is None or tool_effect(t["tool"]) in allowed]})
        if method == "tools/call":
            name = params.get("name", "")
            if name not in tools():
                return err(-32602, f"Unknown tool {name}")
            spec, allowed = tools()[name], _effects.get()

            def refused_here(text):
                ctx.store.note_call({"system": system, "operation": name, "method": spec["method"].upper(),
                                     "path": spec["path"], "effect": tool_effect(spec["tool"]), "door": "mcp",
                                     "status": None, "outcome": "refused", "reason": text[:300]})

            if allowed is not None and tool_effect(spec["tool"]) not in allowed:
                listed = " or ".join(e for e in ("read", "draft", "change") if e in allowed)
                text = (f"{name} is not on this address, which lists only the tools that {listed}. "
                        "Nothing was read, saved or changed.")
                refused_here(text)
                return ok({"isError": True, "content": [{"type": "text", "text": text}]})
            before = ctx.store.calls_made
            result = await run_tool(name, params.get("arguments") or {})
            if result.get("isError") and ctx.store.calls_made == before:  # refused here, before the operation was called
                refused_here(result["content"][0]["text"])
            return ok(result)
        return err(-32601, f"Method not found: {method}")

    def denied() -> Response:
        return DemoJSONResponse({"detail": "A valid key is needed. Send it in the X-API-Key header or as "
                                           "'Authorization: Bearer <key>'."}, status_code=401)

    def note_caller(request: Request) -> None:
        _caller.set({"host": request.headers.get("host", ""), "scheme": public_scheme(request),
                     "root_path": request.scope.get("root_path", "")})

    def note_effects(request: Request):
        """The effects this address lists (?effects=read,draft), or a 400 answer when they are not valid."""
        raw = request.query_params.get("effects")
        problem = effects_problem(raw)
        if problem is None:
            _effects.set(parse_effects(raw)[0])
        return problem

    async def rpc_post(request: Request) -> Response:
        if not key_is_valid(ctx, request):
            return denied()
        note_caller(request)
        problem = note_effects(request)
        if problem is not None:
            return problem
        try:
            data = await request.json()
        except ValueError:
            return DemoJSONResponse({"detail": "Body is not JSON."}, status_code=400)
        if isinstance(data, list):
            replies = [r for r in [await handle(m) for m in data] if r]
            if not replies:
                return Response(status_code=202)
            return Response(json.dumps(replies), media_type="application/json")
        reply = await handle(data)
        if reply is None:
            return Response(status_code=202)
        return Response(json.dumps(reply), media_type="application/json")

    async def mcp_other(request: Request) -> Response:
        if request.method == "DELETE":
            return Response(status_code=200)
        return Response("Use POST for streamable HTTP, or GET /sse for the SSE transport.", status_code=405,
                        headers={"Allow": "POST, DELETE"})

    async def sse_get(request: Request) -> Response:
        if not key_is_valid(ctx, request):
            return denied()
        note_caller(request)
        problem = note_effects(request)
        if problem is not None:
            return problem
        sid = uuid.uuid4().hex
        asked = request.query_params.get("effects")
        narrowed = f"&effects={quote(asked, safe=',')}" if asked else ""  # the messages keep the address's effects
        q: asyncio.Queue = asyncio.Queue()
        sessions[sid] = q
        root = request.scope.get("root_path", "").rstrip("/")

        async def stream():
            try:
                yield f"event: endpoint\ndata: {root}/messages?session_id={sid}{narrowed}\n\n"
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

    async def messages_post(request: Request) -> Response:
        if not key_is_valid(ctx, request):
            return denied()
        note_caller(request)
        problem = note_effects(request)
        if problem is not None:
            return problem
        q = sessions.get(request.query_params.get("session_id", ""))
        if q is None:
            return DemoJSONResponse({"detail": "Unknown or closed session. Open /sse again."}, status_code=404)
        try:
            data = await request.json()
        except ValueError:
            return DemoJSONResponse({"detail": "Body is not JSON."}, status_code=400)
        for m in (data if isinstance(data, list) else [data]):
            reply = await handle(m)
            if reply:
                await q.put(reply)
        return Response("Accepted", status_code=202)

    app.add_route("/mcp", rpc_post, methods=["POST"], include_in_schema=False)
    app.add_route("/mcp", mcp_other, methods=["GET", "DELETE"], include_in_schema=False)
    app.add_route("/sse", sse_get, methods=["GET"], include_in_schema=False)
    app.add_route("/sse", rpc_post, methods=["POST"], include_in_schema=False)
    app.add_route("/messages", messages_post, methods=["POST"], include_in_schema=False)

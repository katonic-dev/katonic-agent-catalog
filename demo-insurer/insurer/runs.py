"""What a tester needs around a run: narrower addresses, the list of calls, and refusing names an operation lacks.

- effects: an OpenAPI document or an MCP address can list only some effects, for example ?effects=read,draft.
- the call list: every operation called, through the API or through MCP, with its effect and what came of it.
- unknown names: an argument the operation does not have is refused, never dropped.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import HTTPException, Request
from pydantic import BaseModel

from .common import EFFECTS, DemoJSONResponse, effect_of

WRAPPER = "arguments"  # the object some platforms wrap a call in; empty, it names nothing
_BODY_KEPT = 262144  # the most of an answer read to see whether it was applied


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------- effects on an address

def parse_effects(raw: str | None) -> tuple[frozenset | None, str]:
    """The effects an address lists: (None, "") for all of them, (set, "") for some, (None, problem) when not valid."""
    if raw is None or not raw.strip():
        return None, ""
    asked = [x.strip().lower() for x in raw.split(",") if x.strip()]
    wrong = [x for x in asked if x not in EFFECTS]
    if wrong:
        return None, (f"effects holds {', '.join(wrong)}. Use one or more of {', '.join(EFFECTS)}, separated by commas, "
                      "for example effects=read,draft.")
    return frozenset(asked), ""


def effects_problem(raw: str | None):
    """A 400 answer when the effects asked for are not valid, else None."""
    _, problem = parse_effects(raw)
    if problem:
        return DemoJSONResponse({"detail": problem, "applied": False}, status_code=400)
    return None


def tool_effect(tool: dict) -> str:
    """The effect of an MCP tool, from the hints it carries."""
    hints = tool.get("annotations") or {}
    if hints.get("readOnlyHint"):
        return "read"
    return "change" if hints.get("destructiveHint", True) else "draft"


def narrow_document(doc: dict, allowed: frozenset) -> dict:
    """A copy of an OpenAPI document that holds only the operations with the effects allowed."""
    out = dict(doc)
    paths = {}
    for path, item in doc.get("paths", {}).items():
        kept = {m: op for m, op in item.items()
                if not (isinstance(op, dict) and "operationId" in op) or op.get("x-effect") in allowed}
        if any(isinstance(op, dict) and "operationId" in op for op in kept.values()):
            paths[path] = kept
    out["paths"] = paths
    out["x-effects-listed"] = [e for e in EFFECTS if e in allowed]
    info = dict(out.get("info", {}))
    info["description"] = (info.get("description", "") + " This document lists only the operations that "
                           + " or ".join(e for e in EFFECTS if e in allowed) + ". The key still opens every operation.")
    out["info"] = info
    return out


class EffectsAndCalls:
    """Two things on each system: the OpenAPI document narrowed by ?effects=, and every operation call noted."""

    def __init__(self, app, system: str, store):
        self.app, self.system, self.store = app, system, store

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        root = scope.get("root_path", "")
        path = scope.get("path", "")
        inner = path[len(root):] if root and path.startswith(root) else path
        if inner == "/openapi.json" and scope.get("method") == "GET":
            await self._document(scope, receive, send)
            return
        method = scope.get("method", "GET")
        status = {"code": None}
        body = bytearray()
        keep_body = method not in ("GET", "HEAD")

        async def watch(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            elif message["type"] == "http.response.body" and keep_body and len(body) < _BODY_KEPT:
                body.extend(message.get("body", b""))
            await send(message)

        await self.app(scope, receive, watch)
        route = scope.get("route")
        if route is None or not getattr(route, "include_in_schema", False) or not getattr(route, "operation_id", None):
            return
        applied = None
        if keep_body and status["code"] is not None and status["code"] < 400:
            try:
                answer = json.loads(bytes(body))
                if isinstance(answer, dict) and isinstance(answer.get("applied"), bool):
                    applied = answer["applied"]
            except ValueError:
                pass
        code = status["code"]
        if code is None or code >= 400:
            outcome = "refused"
        elif applied is True:
            outcome = "applied"
        elif applied is False:
            outcome = "not applied"
        else:
            outcome = "answered"
        self.store.note_call({
            "system": self.system, "operation": route.operation_id, "method": method, "path": inner,
            "effect": effect_of(method, getattr(route, "summary", "") or ""),
            "door": scope.get("demo_door", "api"), "status": code, "outcome": outcome})

    async def _document(self, scope, receive, send):
        query = scope.get("query_string", b"").decode("latin-1")
        raw = None
        for pair in query.split("&"):
            name, _, value = pair.partition("=")
            if name == "effects":
                from urllib.parse import unquote_plus
                raw = unquote_plus(value)
        allowed, problem = parse_effects(raw)
        if problem:
            await DemoJSONResponse({"detail": problem, "applied": False}, status_code=400)(scope, receive, send)
            return
        if allowed is None:
            await self.app(scope, receive, send)
            return
        start, chunks = {}, []

        async def hold(message):
            if message["type"] == "http.response.start":
                start.update(message)
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        await self.app(scope, receive, hold)
        if start.get("status") != 200:
            headers = start.get("headers", [])
            await send({"type": "http.response.start", "status": start.get("status", 500), "headers": headers})
            await send({"type": "http.response.body", "body": b"".join(chunks)})
            return
        doc = narrow_document(json.loads(b"".join(chunks)), allowed)
        raw_doc = json.dumps(doc).encode()
        headers = [(k, v) for k, v in start.get("headers", []) if k.lower() != b"content-length"]
        headers.append((b"content-length", str(len(raw_doc)).encode()))
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": raw_doc})


# ---------------------------------------------------------------- names an operation does not have

def _query_names(dependant) -> set:
    names = {getattr(f, "alias", None) or f.name for f in dependant.query_params}
    for sub in dependant.dependencies:
        names |= _query_names(sub)
    return names


def _body_params(dependant) -> list:
    found = list(dependant.body_params)
    for sub in dependant.dependencies:
        found += _body_params(sub)
    return found


def _field_names(model) -> set:
    names = set()
    for name, field in model.model_fields.items():
        names.add(name)
        if field.alias:
            names.add(field.alias)
    return names


def _body_names(dependant):
    """The names a body may hold, or None when the body is not an object with fixed fields."""
    params = _body_params(dependant)
    if not params:
        return set()
    if len(params) == 1:
        field = params[0]
        embed = bool(getattr(getattr(field, "field_info", None), "embed", False))
        model = getattr(field, "type_", None) or getattr(getattr(field, "field_info", None), "annotation", None)
        if not embed:
            if isinstance(model, type) and issubclass(model, BaseModel):
                return _field_names(model)
            return None
    return {getattr(f, "alias", None) or f.name for f in params}


def _body_model(dependant):
    """The form of the body, when the body is one form."""
    params = _body_params(dependant)
    if len(params) != 1 or getattr(getattr(params[0], "field_info", None), "embed", False):
        return None
    model = getattr(params[0], "type_", None) or getattr(getattr(params[0], "field_info", None), "annotation", None)
    return model if isinstance(model, type) and issubclass(model, BaseModel) else None


def _as_the_form_reads(model, body: dict):
    """The body after the form's own first reading, the step where a form takes a field under another name."""
    out = body
    try:
        for step in model.__pydantic_decorators__.model_validators.values():
            if step.info.mode == "before":
                out = step.func(out)
    except Exception as problem:  # the form refuses it itself, in its own words
        return type(problem).__name__
    return out


def _read_by_the_form(model, body: dict, name: str) -> bool:
    """Whether the form itself reads this name: without it, the form would see a different body.

    Some forms take a field under a second name, such as the rows of a draft sent as timeline. That name is not in
    the document, and it is not a guess that is dropped, so it is not refused here.
    """
    if model is None:
        return False
    with_it = _as_the_form_reads(model, body)
    without = _as_the_form_reads(model, {k: v for k, v in body.items() if k != name})
    if isinstance(with_it, dict):
        with_it = {k: v for k, v in with_it.items() if k != name}
    return with_it != without


def _closest(name: str, known: list) -> str | None:
    words = {w for w in name.lower().replace("-", "_").split("_") if w}
    best, score = None, 0.0
    for k in known:
        theirs = {w for w in k.lower().split("_") if w}
        shared = words & theirs
        if shared and len(shared) / len(words | theirs) > score:
            best, score = k, len(shared) / len(words | theirs)
    return best


def unknown_names_text(operation: str, unknown: list, known: list) -> str:
    named = []
    for k in unknown:
        near = _closest(k, known)
        named.append(f"{k} (the argument is {near})" if near else k)
    takes = ", ".join(known) if known else "no arguments"
    return (f"{operation} has no argument named {'; '.join(named)}. Its arguments are: {takes}. "
            "Nothing was read, saved or changed.")


async def refuse_unknown_names(request: Request) -> None:
    """Refuse a query argument or a body field the operation does not have, instead of dropping it.

    Dropped, a guessed name does harm without a word: an optional date sent as date_of_loss saves a draft with no
    date, and a filter sent under the wrong name lists everything. An empty "arguments", the wrapper some
    platforms put around every call, names nothing and is let through.
    """
    route = request.scope.get("route")
    dependant = getattr(route, "dependant", None)
    if dependant is None or getattr(route, "operation_id", None) in OWN_QUERY_CHECK:
        return
    path_names = {getattr(f, "alias", None) or f.name for f in dependant.path_params}
    query_known = _query_names(dependant)
    unknown = [k for k in dict.fromkeys(request.query_params.keys())
               if k not in query_known and not (k == WRAPPER and not request.query_params.get(k))]
    body_known: set | None = set()
    if request.method not in ("GET", "HEAD", "DELETE"):
        body_known = _body_names(dependant)
        if body_known is not None and body_known:
            try:
                body = await request.json()
            except Exception:  # an unreadable body is the body check's to refuse
                body = None
            if isinstance(body, dict):
                model = _body_model(dependant)
                # a field that repeats a path argument changes nothing: the address has already said which record
                unknown += [k for k in body if k not in body_known and k not in path_names
                            and not (k == WRAPPER and not body[k]) and not _read_by_the_form(model, body, k)]
    if unknown:
        known = sorted(path_names) + sorted(query_known) + sorted(body_known or ())
        raise HTTPException(422, unknown_names_text(route.operation_id, unknown, known))


# Operations that read their own query and answer an unknown name with a better sentence than a plain refusal.
OWN_QUERY_CHECK: set = {"run_exposure_query"}  # it names the warehouse field an unknown name stands for


def unknown_tool_arguments(spec: dict, args: dict) -> list:
    """The names in an MCP call that the tool does not have. An empty wrapper "arguments" names nothing."""
    known = set(spec["path_params"]) | set(spec["query_params"]) | set(spec["body_props"])
    return [k for k in args if k not in known and not (k == WRAPPER and not args[k])]

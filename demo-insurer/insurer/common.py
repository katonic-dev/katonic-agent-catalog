"""Shared pieces for the systems: app factory, sign-in, responses, OpenAPI 3.0.3 conversion."""

from __future__ import annotations

from .company import C

import copy
import hmac
import os
from dataclasses import dataclass
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, model_validator

try:  # offline docs when the package is installed, otherwise no docs UI at all
    from fastapi_offline import FastAPIOffline
except ImportError:  # pragma: no cover
    FastAPIOffline = None

from .config import SIMULATED_NOTICE, Settings
from .store import Store

KEY_HEADER = "X-API-Key"
OPENAPI_VERSION = "3.0.3"
# The object some platforms wrap a tool call in ({"arguments": {}, "loss_report_id": ...}). Empty, it names no field.
WRAPPER = "arguments"


@dataclass
class Ctx:
    settings: Settings
    store: Store


class DemoJSONResponse(JSONResponse):
    """JSON responses always say the data is simulated."""

    def render(self, content: Any) -> bytes:
        if isinstance(content, dict):
            content = {"demo_data": True, **content}
        return super().render(content)


def _plain(text: str) -> str:
    return "_".join(text.strip().lower().replace("-", " ").replace("_", " ").split())


class ForgivingModel(BaseModel):
    """A request body whose fixed choices may be sent as plain words, and whose fields have one name each.

    An agent that writes "condition met" in its reply tends to send the same words in a save, where the
    choice is spelt condition_met. A value that differs from a choice only in case, spaces, hyphens or
    underscores is read as that choice. Anything else is refused as before.

    A field the body does not have is refused, not dropped. An agent that is not shown the names guesses
    them from its instructions ("date_of_loss" for loss_date, "place" for loss_place). When the guessed
    field is optional, dropping it saved a draft without the value and answered that the draft was
    applied, so neither the agent nor a test could tell. The one name let through is an empty
    "arguments", the wrapper some platforms put around every call.
    """

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def _read_plain_words_as_choices(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if WRAPPER in out and not out[WRAPPER] and WRAPPER not in cls.model_fields:
            del out[WRAPPER]
        for name, field in cls.model_fields.items():
            value = out.get(name)
            if not isinstance(value, str):
                continue
            choices = [x for x in _choices_of(field.annotation) if isinstance(x, str)]
            if not choices or value in choices:
                continue
            hits = [x for x in choices if _plain(x) == _plain(value)]
            if len(hits) == 1:
                out[name] = hits[0]
        return out


def _choices_of(annotation: Any) -> list:
    """The values of a Literal, also when it sits inside an optional."""
    import typing

    if typing.get_origin(annotation) is typing.Literal:
        return list(typing.get_args(annotation))
    found = []
    for arg in typing.get_args(annotation):
        found += _choices_of(arg)
    return found


def public_scheme(request: Request) -> str:
    """The scheme the visitor used.

    INSURER_PUBLIC_SCHEME wins when it is set to http or https: some gateways end the
    secure connection before the last proxy, and then every header says http.
    Otherwise the first X-Forwarded-Proto value if present, else the request's own.
    """
    forced = os.environ.get("INSURER_PUBLIC_SCHEME", "").strip().lower()
    if forced in ("http", "https"):
        return forced
    fwd = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return fwd if fwd in ("http", "https") else request.url.scheme


def extract_key(request: Request) -> str:
    key = request.headers.get(KEY_HEADER, "").strip()
    if key:
        return key
    auth = request.headers.get("authorization", "").strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return ""


def key_is_valid(ctx: Ctx, request: Request) -> bool:
    if not ctx.settings.auth_enabled:
        return True
    supplied = extract_key(request)
    return bool(supplied) and hmac.compare_digest(supplied.encode(), ctx.settings.api_key.encode())


def make_auth(ctx: Ctx):
    scheme = APIKeyHeader(
        name=KEY_HEADER, auto_error=False, scheme_name="ApiKeyAuth",
        description="The service key. Send it in the X-API-Key header. "
                    "The header 'Authorization: Bearer <key>' is accepted as well.")

    async def require_key(request: Request, _key: str | None = Security(scheme)) -> None:
        if not key_is_valid(ctx, request):
            raise HTTPException(status_code=401, detail="A valid key is needed. Send it in the X-API-Key header "
                                                        "or as 'Authorization: Bearer <key>'.")

    return require_key


def not_found(kind: str, ident: str, hint: str = "") -> HTTPException:
    return HTTPException(404, f"No {kind} with id {ident}. {hint}".strip())


def conflict(message: str) -> HTTPException:
    return HTTPException(409, message)


def listing(items: list, **extra) -> dict:
    return {"count": len(items), "items": items, **extra}


def paged(items: list, limit: int, offset: int, **extra) -> dict:
    """One page of a list: count is the rows in this page, total the rows in all, next_offset where the next page starts."""
    page = items[offset:offset + limit]
    more = offset + limit < len(items)
    return {"count": len(page), "total": len(items), "limit": limit, "offset": offset,
            "next_offset": offset + limit if more else None, "items": page, **extra}


# ---------------------------------------------------------------- OpenAPI 3.0.3

def _schema(node: Any) -> Any:
    """Convert one JSON Schema (3.1 style) to the OpenAPI 3.0 dialect."""
    if not isinstance(node, dict):
        return node
    s = {k: v for k, v in node.items() if k != "title"}
    if "$ref" in s and len(s) > 1:  # OpenAPI 3.0 reads nothing beside a $ref, so the field's description would be lost
        s = {"allOf": [{"$ref": s.pop("$ref")}], **s}
    nullable = False
    if "anyOf" in s:
        variants = s.pop("anyOf")
        non_null = [v for v in variants if v != {"type": "null"}]
        nullable = len(non_null) != len(variants)
        if len(non_null) == 1:
            only = _schema(non_null[0])
            if "$ref" in only:
                s["allOf"] = [only]
            else:
                s = {**only, **s}
        elif non_null:
            s["anyOf"] = [_schema(v) for v in non_null]
    if isinstance(s.get("type"), list):
        kinds = [t for t in s["type"] if t != "null"]
        nullable = nullable or len(kinds) != len(s["type"])
        s["type"] = kinds[0] if kinds else "string"
    if "const" in s:
        s["enum"] = [s.pop("const")]
    if "examples" in s:
        ex = s.pop("examples")
        if isinstance(ex, list) and ex:
            s["example"] = ex[0]
    for key, flag in (("exclusiveMinimum", "minimum"), ("exclusiveMaximum", "maximum")):
        if isinstance(s.get(key), (int, float)) and not isinstance(s.get(key), bool):
            s[flag] = s.pop(key)
            s[key] = True
    for key in ("contentMediaType", "contentEncoding", "$schema", "prefixItems"):
        s.pop(key, None)
    if isinstance(s.get("properties"), dict):
        s["properties"] = {k: _schema(v) for k, v in s["properties"].items()}
    if "items" in s:
        s["items"] = _schema(s["items"])
    if isinstance(s.get("additionalProperties"), dict):
        s["additionalProperties"] = _schema(s["additionalProperties"])
    for key in ("allOf", "oneOf", "anyOf"):
        if key in s:
            s[key] = [_schema(v) for v in s[key]]
    if nullable:
        s["nullable"] = True
    return s


def to_openapi_303(raw: dict) -> dict:
    doc = copy.deepcopy(raw)
    doc["openapi"] = OPENAPI_VERSION
    doc.pop("jsonSchemaDialect", None)
    comps = doc.get("components", {})
    schemas = comps.get("schemas", {})
    for name in ("HTTPValidationError", "ValidationError"):
        schemas.pop(name, None)
    for name, sch in list(schemas.items()):
        schemas[name] = _schema(sch)
    for path_item in doc.get("paths", {}).values():
        for op in path_item.values():
            if not isinstance(op, dict):
                continue
            for p in op.get("parameters", []):
                if "schema" in p:
                    p["schema"] = _schema(p["schema"])
            body = op.get("requestBody")
            if body:
                for media in body.get("content", {}).values():
                    if "schema" in media:
                        media["schema"] = _schema(media["schema"])
            responses = op.get("responses", {})
            responses.pop("422", None)
            for resp in responses.values():
                for media in resp.get("content", {}).values():
                    media["schema"] = {"type": "object"}
    if not schemas:
        comps.pop("schemas", None)
    return doc


# ---------------------------------------------------------------- what an operation does to the data

EFFECTS = ("read", "draft", "change")
_EFFECT_WORDS = (("(reads only)", "read"), ("(draft)", "draft"), ("(change)", "change"))


def effect_of(method: str, summary: str) -> str:
    """What an operation does to the data: read, draft or change.

    A GET reads. Any other operation says which it is in the last words of its summary: (reads only) for a sum or
    a search that is sent as a body, (draft) for a save that only adds a draft, (change) for anything that changes
    a record. One that does not say is taken as a change, so nothing passes as harmless by mistake.
    """
    if method.lower() == "get":
        return "read"
    text = (summary or "").strip().lower()
    for words, effect in _EFFECT_WORDS:
        if text.endswith(words):
            return effect
    return "change"


def mark_effects(doc: dict) -> dict:
    """Write each operation's effect into the OpenAPI document as x-effect, where a client or a tester can read it."""
    for item in doc.get("paths", {}).values():
        for method, op in item.items():
            if isinstance(op, dict) and "operationId" in op:
                op["x-effect"] = effect_of(method, op.get("summary", ""))
    return doc


# ---------------------------------------------------------------- app factory

def make_subapp(ctx: Ctx, *, key: str, title: str, summary_line: str, description: str) -> FastAPI:
    """One system of the insurer: its own FastAPI app, OpenAPI document and docs page."""
    kwargs = dict(
        title=f"{C.name} (simulated): {title}",
        version="1.0.0",
        description=f"{SIMULATED_NOTICE} {description}",
        default_response_class=DemoJSONResponse,
        openapi_url="/openapi.json",
    )
    if FastAPIOffline is not None:
        app = FastAPIOffline(**kwargs)
    else:
        app = FastAPI(docs_url=None, redoc_url=None, **kwargs)
    app.state.system_key = key
    app.state.auth = make_auth(ctx)
    app.state.summary_line = summary_line
    from .runs import EffectsAndCalls  # here, because runs imports this module
    app.add_middleware(EffectsAndCalls, system=key, store=ctx.store)
    cache: dict = {}

    def openapi() -> dict:
        if "doc" not in cache:
            raw = get_openapi(title=app.title, version=app.version, openapi_version="3.1.0",
                              description=app.description, routes=app.routes)
            cache["doc"] = mark_effects(to_openapi_303(raw))
        return cache["doc"]

    app.openapi = openapi  # type: ignore[method-assign]

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException):
        return DemoJSONResponse({"detail": exc.detail, "applied": False}, status_code=exc.status_code,
                                headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        problems = [f"{'.'.join(str(x) for x in e['loc'])}: {e['msg']}" for e in exc.errors()]
        return DemoJSONResponse({"detail": "The request is not valid. " + "; ".join(problems), "applied": False},
                                status_code=422)

    return app




def _refuse_unknown_names():
    """The check that refuses a query argument or a body field an operation does not have (see runs.py)."""
    from .runs import refuse_unknown_names
    return refuse_unknown_names


def reg(app: FastAPI, method: str, path: str, op: str, summary: str, description: str):
    """Register one operation with a clean operationId, summary and description."""
    return getattr(app, method)(path, operation_id=op, summary=summary, description=description,
                                dependencies=[Depends(app.state.auth), Depends(_refuse_unknown_names())],
                                response_description="JSON object. The field list is in the description.")

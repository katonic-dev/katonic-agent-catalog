"""Assembles the service: the company's systems, admin routes, landing page, health."""

from __future__ import annotations

import asyncio
import html
import logging
import threading

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import events
from .common import Ctx, public_scheme, DemoJSONResponse, FastAPIOffline, make_auth, not_found
from .config import COMPANY_NAME, SIMULATED_NOTICE, load_settings
from .webhook_check import refuse_reason
from .connect import install_connect
from .mcp_doors import install_mcp
from .named import check_systems, forget, has_key, install_named, reads_only
from .named.api_http import raw_path
from .store import Store
from .systems import ledger, legal, marketing, payables, payroll, people, procurement, receivables, registry, sales, support

log = logging.getLogger("demo-company")
SYSTEMS = [registry, payables, ledger, receivables, people, payroll, procurement, sales, support, marketing, legal]


class DemoHeaderMiddleware:
    """Adds X-Demo-Data: simulated to every HTTP response, streaming ones included."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def wrapped(message):
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"x-demo-data"]
                headers.append((b"x-demo-data", b"simulated"))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, wrapped)


MOST_BODY = 16 * 1024 * 1024  # a request body over this is refused before any system sees it
_MOST_DRAINED = 4 * MOST_BODY  # the most that is read, and thrown away, so that the refusal reaches the caller


class BodyTooLarge(Exception):
    """The body of a request is over the limit."""


class WriteNotes:
    """Notes, after every request that may write, which records changed and for which system.

    That is what lets one system be put back without the others (POST /admin/reset/{system}).
    Requests that may write go through one at a time, so a change is never put down to the wrong system.
    A request takes its turn only once its whole body has arrived, so a caller who never finishes sending
    holds up nobody. Its answer is sent only once the turn is given back, so a caller who does not read
    holds up nobody either.
    A call to a named door that is known to read takes no turn, and no pass over the records follows it. Only a
    call with the key is looked at for that (has_key): without has_key every call takes its turn.
    """

    def __init__(self, app, store: Store, owner_of, has_key=None):
        self.app, self.store, self.owner_of, self.has_key = app, store, owner_of, has_key
        self.gate = threading.Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method", "GET") in ("GET", "HEAD", "OPTIONS"):
            await self.app(scope, receive, send)
            return
        try:
            body = await whole_body(receive)
        except BodyTooLarge:
            too_large = DemoJSONResponse(
                {"detail": f"The body is over {MOST_BODY // (1024 * 1024)} MB. Send a smaller one. Nothing was read, "
                           "saved or changed."}, status_code=413, headers={"X-Demo-Data": "simulated"})
            await too_large(scope, receive, send)
            return
        if body is None:  # the caller went away before the body was complete: there is nobody left to answer
            return
        if self.has_key is not None and self.has_key(scope) and reads_only(sent_path(scope), scope["method"], body):
            await self.app(scope, body_then(body, receive), send)
            return
        answer = []  # what the route sends is kept here, and sent on only once the turn is given back

        async def keep(message):
            answer.append(message)

        while not self.gate.acquire(blocking=False):
            await asyncio.sleep(0.005)
        try:
            await self.app(scope, body_then(body, receive), keep)
        finally:
            try:
                self.store.note_writes(self.owner_of(scope.get("path", "")))
            finally:
                self.gate.release()
        for message in answer:
            await send(message)


async def whole_body(receive) -> bytes | None:
    """The body of a request, read to its end. None when the caller went away before the end.

    Raises BodyTooLarge for a body over the limit, once it has been read and thrown away.
    """
    pieces, size = [], 0
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return None
        piece = message.get("body", b"")
        size += len(piece)
        if size <= MOST_BODY:
            pieces.append(piece)
        else:
            pieces.clear()
        if not message.get("more_body", False) or size > _MOST_DRAINED:
            if size > MOST_BODY:
                raise BodyTooLarge
            return b"".join(pieces)


def body_then(body: bytes, receive):
    """What a route reads from: first the body already read, whole and once, and after that the caller itself."""
    handed_over = False

    async def read():
        nonlocal handed_over
        if handed_over:
            return await receive()
        handed_over = True
        return {"type": "http.request", "body": body, "more_body": False}

    return read


def sent_path(scope) -> str:
    """The path of a request as it was sent, from the root of the service."""
    path, root = raw_path(scope), scope.get("root_path", "").rstrip("/")
    return path[len(root):] if root and path.startswith(f"{root}/") else path


class SubscriptionBody(BaseModel):
    event_kind: str = Field("*", description="Which events to send: * for all, or one of the kinds "
                            "POST /admin/simulate/<kind> accepts.")
    url: str = Field(..., description="Where to POST the event.")
    header_name: str = Field("", description="Name of the header that carries the secret.")
    secret_value: str = Field("", description="Value of that header.")


def create_app(env: dict | None = None) -> FastAPI:
    settings = load_settings(env)
    store = Store(settings)
    ctx = Ctx(settings=settings, store=store)
    if settings.key_was_generated and settings.auth_enabled:
        # Printed once for the person at the terminal. Never sent to the logger, and never made up on a cluster.
        print(f"No COMPANY_API_KEY was set. Generated a key for this run: {settings.api_key}", flush=True)
        log.warning("No COMPANY_API_KEY was set. A key was generated for this run and printed once on standard output.")
    if not settings.auth_enabled:
        log.warning("COMPANY_AUTH=off: the service needs no key. Use this only on a laptop.")

    app = FastAPI(title=f"{COMPANY_NAME} (simulated)", docs_url=None, redoc_url=None, openapi_url=None,
                  default_response_class=DemoJSONResponse)
    app.state.ctx = ctx
    app.add_middleware(DemoHeaderMiddleware)

    system_keys = {mod.KEY for mod in SYSTEMS}
    can_be_put_back = sorted(system_keys | set(events.SYSTEM_OF.values()))

    def owner_of(path: str) -> str:
        """The system a request's changes are put down to: the system in its path, or the system an arrival is for."""
        parts = [p for p in path.split("/") if p]
        for i, part in enumerate(parts):
            if part in system_keys:
                return part
            if part == "admin":
                if parts[i + 1:i + 2] == ["simulate"] and len(parts) > i + 2:
                    return events.SYSTEM_OF.get(parts[i + 2], "admin")
                return "admin"
        return "admin"

    app.add_middleware(WriteNotes, store=store, owner_of=owner_of, has_key=lambda scope: has_key(ctx, scope))

    check_systems(system_keys)
    subs = []
    named = []
    for mod in SYSTEMS:
        sub = mod.build(ctx)
        install_mcp(sub, ctx)
        named.extend(install_named(mod.KEY, sub, ctx))

        async def to_docs(request: Request):
            root = request.scope.get("root_path", "")
            target = f"{root}/docs" if FastAPIOffline is not None else f"{root}/openapi.json"
            return RedirectResponse(target)

        sub.add_route("/", to_docs, methods=["GET"], include_in_schema=False)
        # A plain POST at the system's address without a trailing slash is an MCP call too (some platforms send it there).
        app.add_route(f"/{mod.KEY}", sub.state.mcp_rpc, methods=["POST"], include_in_schema=False)
        app.mount(f"/{mod.KEY}", sub, name=mod.KEY)
        subs.append((mod, sub))

    @app.get("/health", include_in_schema=False)
    @app.get("/healthz", include_in_schema=False)
    async def health():
        return {"status": "ok", "company": COMPANY_NAME, "company_date": settings.company_today.isoformat(),
                "key_check": "on" if settings.auth_enabled else "off"}

    # ------------------------------------------------------------ admin
    admin = APIRouter(prefix="/admin", dependencies=[Depends(make_auth(ctx))], include_in_schema=False)

    @admin.post("/reset")
    async def reset():
        store.reset()
        forget()
        return {"applied": True, "message": "Back to the starting data.", "counts": store.counts()}

    @admin.post("/reset/{system}")
    async def reset_one(system: str):
        if system not in can_be_put_back:
            raise HTTPException(404, f"No system named {system}. Use one of: {', '.join(can_be_put_back)}. "
                                     "POST /admin/reset without a name puts everything back.")
        kinds = tuple(kind for kind, owner in events.SYSTEM_OF.items() if owner == system)
        put_back = store.reset_system(system, kinds)
        forget(system)
        message = (f"Put back what {system} had changed. The rest of the company is as it was." if put_back
                   else f"{system} had changed nothing, so nothing was put back.")
        return {"applied": True, "system": system, "message": message, "put_back": put_back, "counts": store.counts()}

    @admin.get("/state")
    async def state():
        return {"company_date": settings.company_today.isoformat(), "auth_enabled": settings.auth_enabled,
                "data_dir_set": settings.data_dir is not None, "counts": store.counts(),
                "subscriptions": len(store.subscriptions),
                "changed_by": {name: rec["sets"] for name, rec in sorted(store.changed.items())}}

    def from_mark(since: str | None) -> bool:
        """True when a read is asked from the mark (?since=mark). Refused when the value is wrong or no mark is set."""
        if since is None or since == "":
            return False
        if since != "mark":
            raise HTTPException(422, "since takes one value, mark. Leave it out to read from the starting data.")
        if store.run_mark is None:
            raise HTTPException(409, "No mark is set. POST /admin/mark sets one. A full reset clears it.")
        return True

    @admin.get("/changes")
    async def changes(values: bool = False, since: str | None = None):
        mark = from_mark(since)
        sets = store.changes(values, since_mark=mark)
        if not mark:
            return {"compared_with": "the starting data", "changed": bool(sets), "record_sets": sets,
                    "arrivals": dict(store.simulated),
                    "changed_by": {name: rec["sets"] for name, rec in sorted(store.changed.items())}}
        before = store.run_mark["arrivals"]
        arrivals = {k: n - before.get(k, 0) for k, n in sorted(store.simulated.items()) if n > before.get(k, 0)}
        by = {name: [s for s in rec["sets"] if s in sets] for name, rec in sorted(store.changed.items())}
        return {"compared_with": f"the mark set at {store.run_mark['set_at']}", "changed": bool(sets),
                "record_sets": sets, "arrivals": arrivals, "changed_by": {k: v for k, v in by.items() if v}}

    @admin.post("/mark")
    async def set_mark():
        mark = store.set_mark()
        return {"applied": True, "mark": mark,
                "message": "Marked. GET /admin/changes?since=mark and GET /admin/calls?since=mark now read from here. "
                           "A full reset clears the mark."}

    @admin.get("/calls")
    async def calls(since: str | None = None, system: str | None = None):
        mark = from_mark(since)
        with store.lock:
            after = store.run_mark["after_call"] if mark else 0
            items = [dict(c) for c in store.calls if c["n"] > after and (system is None or c.get("system") == system)]
            dropped = store.calls_dropped
        by_effect = {e: sum(1 for c in items if c.get("effect") == e) for e in ("read", "draft", "change")}
        by_outcome: dict = {}
        for c in items:
            by_outcome[c["outcome"]] = by_outcome.get(c["outcome"], 0) + 1
        return {"since": f"the mark set at {store.run_mark['set_at']}" if mark else "the start or the last full reset",
                "count": len(items), "by_effect": by_effect, "by_outcome": by_outcome,
                "older_calls_dropped": dropped, "items": items}

    @admin.get("/events")
    async def get_events():
        return {"count": len(store.events), "items": list(store.events)}

    @admin.get("/subscriptions")
    async def list_subs():
        items = [{**s, "secret_value": "***" if s["secret_value"] else ""} for s in store.subscriptions]
        return {"count": len(items), "items": items}

    @admin.post("/subscriptions")
    async def add_sub(body: SubscriptionBody):
        if body.event_kind != "*" and body.event_kind not in events.KINDS:
            raise HTTPException(422, f"Unknown kind {body.event_kind}. Use * or one of: {', '.join(events.KINDS)}. "
                                     "Nothing was saved.")
        reason = refuse_reason(body.url, settings.webhook_hosts, settings.on_cluster)
        if reason:
            raise HTTPException(422, reason)
        s = store.add_subscription(body.event_kind, body.url, body.header_name, body.secret_value)
        return {"applied": True, "subscription": {**s, "secret_value": "***" if s["secret_value"] else ""}}

    @admin.delete("/subscriptions/{subscription_id}")
    async def delete_sub(subscription_id: str):
        with store.lock:
            before = len(store.subscriptions)
            store.subscriptions = [s for s in store.subscriptions if s["subscription_id"] != subscription_id]
            if len(store.subscriptions) == before:
                raise not_found("subscription", subscription_id)
        return {"applied": True, "deleted": subscription_id}

    @admin.delete("/subscriptions")
    async def delete_all_subs():
        with store.lock:
            n = len(store.subscriptions)
            store.subscriptions = []
        return {"applied": True, "deleted": n}

    @admin.post("/simulate/{kind}")
    async def simulate(kind: str):
        if kind not in events.KINDS:
            raise HTTPException(404, f"Unknown kind {kind}. Use one of: {', '.join(events.KINDS)}.")
        return events.simulate(store, kind)

    app.include_router(admin)

    @app.exception_handler(HTTPException)
    async def _err(_: Request, exc: HTTPException):
        return DemoJSONResponse({"detail": exc.detail, "applied": False}, status_code=exc.status_code)

    # ------------------------------------------------------------ connect page
    install_connect(app, name=COMPANY_NAME, notice=SIMULATED_NOTICE, slug="company",
                    key_setting="COMPANY_API_KEY", systems=[(mod.KEY, mod.TITLE) for mod, _ in subs],
                    auth_enabled=settings.auth_enabled)

    # ------------------------------------------------------------ landing
    @app.get("/", include_in_schema=False)
    async def landing(request: Request):
        root = request.scope.get("root_path", "").rstrip("/")
        origin = f"{public_scheme(request)}://{request.headers.get('host', request.url.netloc)}{root}"
        counts = store.counts()
        rows = []
        for mod, _ in subs:
            k = mod.KEY
            docs = f'<a href="{root}/{k}/docs">docs</a>' if FastAPIOffline is not None else "docs are off"
            rows.append(f"<tr><td><b>{html.escape(mod.TITLE)}</b><br>{html.escape(mod.LINE)}</td><td>{docs}</td>"
                        f'<td><a href="{root}/{k}/openapi.json">{html.escape(origin)}/{k}/openapi.json</a></td>'
                        f"<td>{html.escape(origin)}/{k}/mcp<br>{html.escape(origin)}/{k}/sse</td></tr>")
        warn = ""
        if not settings.auth_enabled:
            warn = ('<p style="background:#fde8e8;border:2px solid #b00;padding:10px"><b>Warning: sign-in is OFF '
                    "(COMPANY_AUTH=off).</b> Anyone who can reach this address can read and change the data. "
                    "Use this only on your own laptop.</p>")
        count_rows = "".join(f"<tr><td>{html.escape(k.replace('_', ' '))}</td><td>{v}</td></tr>" for k, v in counts.items())
        named_part = ""
        if named:
            named_rows = "".join(
                f"<tr><td><b>{html.escape(d.product)}</b><br>on {html.escape(d.system)}</td><td>"
                + "<br>".join(f"{html.escape(s.name)}: {html.escape(origin)}/{d.system}/{d.key}/{html.escape(s.path)}"
                              for s in d.servers.values())
                + (f"<br>{html.escape(d.api['name'])}: {html.escape(origin)}/{d.system}/{d.key}/rest" if d.api else "")
                + f'</td><td><a href="{root}/{d.system}/{d.key}">what it is</a></td></tr>' for d in named)
            named_part = (
                "<h2>Named doors</h2><p>A named door is a second MCP address on a system. Its tool list is the tool "
                "list of a named product's own MCP server, answered from this company's simulated records. It is not "
                "the product, and it is not affiliated with or endorsed by its vendor. The plain addresses above "
                "stay as they are. Where a door has an address that ends in <code>/rest</code>, it also answers a part of "
                "the product's own API there.</p><table><tr><th>Product</th><th>Addresses</th><th>Facts</th></tr>"
                f"{named_rows}</table>")
        page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{COMPANY_NAME} (simulated)</title>
<style>body{{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1b2430}}
table{{border-collapse:collapse;width:100%;margin:1rem 0}}td,th{{border:1px solid #c9d1dc;padding:6px 10px;text-align:left;vertical-align:top;font-size:.92rem}}
th{{background:#eef2f7}}code{{background:#eef2f7;padding:1px 4px}}</style></head><body>
<h1>{COMPANY_NAME} (simulated)</h1>
<p><b>{html.escape(SIMULATED_NOTICE)}</b></p>
{warn}
<p>This service plays the systems of a company's finance and HR departments so that AI agents have something realistic to read and act on.
Every answer carries the header <code>X-Demo-Data: simulated</code>, and every JSON answer <code>"demo_data": true</code>,
but for the API addresses of a named door (<code>/rest</code>), whose answers hold only what the product's own do.</p>
<p>Company date: <b>{settings.company_today.isoformat()}</b>. Data operations need a key in the <code>X-API-Key</code> header
(or <code>Authorization: Bearer ...</code>). The key is not shown here.</p>
<h2>The systems</h2>
<table><tr><th>System</th><th>API docs</th><th>OpenAPI document</th><th>MCP addresses</th></tr>{''.join(rows)}</table>
{named_part}
<h2>Connect an agent</h2>
<p>The <a href="{root}/connect">Connect page</a> writes a ready project file for an MCP client, with this
service's address filled in and a choice of what the agent may do.</p>
<h2>Open items</h2><table>{count_rows}</table>
<h2>Start again</h2>
<p>Send <code>POST {html.escape(root)}/admin/reset</code> with the key. This puts all data back to the starting point.
<code>POST {html.escape(root)}/admin/reset/&lt;system&gt;</code> puts back only what that one system has changed,
so several people can test against one company.
<code>POST {html.escape(root)}/admin/simulate/&lt;kind&gt;</code> makes one new item arrive
(kinds: {', '.join(events.KINDS)}).</p>
</body></html>"""
        return HTMLResponse(page)

    return app

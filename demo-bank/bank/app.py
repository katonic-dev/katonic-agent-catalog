"""Assembles the service: twenty-two systems, the regulator's public feed, admin routes, landing page, health."""

from __future__ import annotations

import asyncio
import html
import logging
import threading
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import events, feeds
from .common import Ctx, public_scheme, DemoJSONResponse, FastAPIOffline, make_auth, not_found
from .config import BANK_NAME, SIMULATED_NOTICE, load_settings
from .webhook_check import refuse_reason
from .connect import install_connect
from .mcp_doors import install_mcp
from .store import Store
from .regulator import make_router as make_regulator_router
from .seed_reg import REGULATOR_NAME
from .systems import (aml, audit, cards, collections, complaints, core, crm, deposits, finance, fraud, funds, itops, legacy, lending, loans, news,
                      onboarding, payments, processing, recon, research, screening)

log = logging.getLogger("demo-bank")
SYSTEMS = [core, cards, screening, aml, payments, lending, fraud, recon, news, onboarding, complaints, collections, audit,
           itops, legacy, funds, crm, finance, research, deposits, loans, processing]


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


class WriteNotes:
    """Notes, after every request that may write, which records changed and for which system.

    That is what lets one system be put back without the others (POST /admin/reset/{system}).
    Requests that may write go through one at a time, so a change is never put down to the wrong system.
    A request takes its turn only once its whole body has arrived, so a caller who never finishes sending
    holds up nobody. Its answer is sent only once the turn is given back, so a caller who does not read
    holds up nobody either.
    """

    def __init__(self, app, store: Store, owner_of):
        self.app, self.store, self.owner_of = app, store, owner_of
        self.gate = threading.Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method", "GET") in ("GET", "HEAD", "OPTIONS"):
            await self.app(scope, receive, send)
            return
        body = await whole_body(receive)
        if body is None:  # the caller went away before the body was complete: there is nobody left to answer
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
    """The body of a request, read to its end. None when the caller went away before the end."""
    pieces = []
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return None
        pieces.append(message.get("body", b""))
        if not message.get("more_body", False):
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


class SubscriptionBody(BaseModel):
    event_kind: Literal["*", "screening-alert", "payment-repair", "payment-investigation", "loan-application",
                        "fraud-case", "reconciliation-break", "regulator-publication", "onboarding-application", "kyc-review",
                        "complaint", "collections-call", "incident", "contribution-batch", "client-meeting",
                        "monitoring-alert"] = Field(
        "*", description="Which events to send. * means all.")
    url: str = Field(..., description="Where to POST the event.")
    header_name: str = Field("", description="Name of the header that carries the secret.")
    secret_value: str = Field("", description="Value of that header.")


def create_app(env: dict | None = None) -> FastAPI:
    settings = load_settings(env)
    store = Store(settings)
    ctx = Ctx(settings=settings, store=store)
    if settings.key_was_generated and settings.auth_enabled:
        # Printed once for the person at the terminal. Never sent to the logger, and never made up on a cluster.
        print(f"No BANK_API_KEY was set. Generated a key for this run: {settings.api_key}", flush=True)
        log.warning("No BANK_API_KEY was set. A key was generated for this run and printed once on standard output.")
    if not settings.auth_enabled:
        log.warning("BANK_AUTH=off: the service needs no key. Use this only on a laptop.")

    app = FastAPI(title=f"{BANK_NAME} (simulated)", docs_url=None, redoc_url=None, openapi_url=None,
                  default_response_class=DemoJSONResponse)
    app.state.ctx = ctx
    app.add_middleware(DemoHeaderMiddleware)

    system_keys = {mod.KEY for mod in SYSTEMS}
    can_be_put_back = sorted(system_keys | set(events.SYSTEM_OF.values()) | {feeds.KEY})

    def owner_of(path: str) -> str:
        """The system a request's changes are put down to: the system in its path, or the system an arrival is for."""
        parts = [p for p in path.split("/") if p]
        for i, part in enumerate(parts):
            if part in system_keys:
                return part
            if part == "admin":
                if parts[i + 1:i + 2] == ["simulate"] and len(parts) > i + 2:
                    return events.SYSTEM_OF.get(parts[i + 2], "admin")
                if parts[i + 1:i + 2] == [feeds.KEY]:
                    return feeds.KEY
                return "admin"
        return "admin"

    app.add_middleware(WriteNotes, store=store, owner_of=owner_of)

    subs = []
    for mod in SYSTEMS:
        sub = mod.build(ctx)
        install_mcp(sub, ctx)

        async def to_docs(request: Request):
            root = request.scope.get("root_path", "")
            target = f"{root}/docs" if FastAPIOffline is not None else f"{root}/openapi.json"
            return RedirectResponse(target)

        sub.add_route("/", to_docs, methods=["GET"], include_in_schema=False)
        app.mount(f"/{mod.KEY}", sub, name=mod.KEY)
        subs.append((mod, sub))

    @app.get("/health", include_in_schema=False)
    @app.get("/healthz", include_in_schema=False)
    async def health():
        return {"status": "ok", "bank": BANK_NAME, "bank_date": settings.bank_today.isoformat(),
                "key_check": "on" if settings.auth_enabled else "off"}

    # ------------------------------------------------------------ admin
    admin = APIRouter(prefix="/admin", dependencies=[Depends(make_auth(ctx))], include_in_schema=False)

    @admin.post("/reset")
    async def reset():
        store.reset()
        return {"applied": True, "message": "Back to the starting data.", "counts": store.counts()}

    @admin.post("/reset/{system}")
    async def reset_one(system: str):
        if system not in can_be_put_back:
            raise HTTPException(404, f"No system named {system}. Use one of: {', '.join(can_be_put_back)}. "
                                     "POST /admin/reset without a name puts everything back.")
        kinds = tuple(kind for kind, owner in events.SYSTEM_OF.items() if owner == system)
        put_back = store.reset_system(system, kinds)
        message = (f"Put back what {system} had changed. The rest of the bank is as it was." if put_back
                   else f"{system} had changed nothing, so nothing was put back.")
        return {"applied": True, "system": system, "message": message, "put_back": put_back, "counts": store.counts()}

    @admin.get("/state")
    async def state():
        return {"bank_date": settings.bank_today.isoformat(), "auth_enabled": settings.auth_enabled,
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
    app.include_router(make_regulator_router(ctx))
    for router in feeds.make_routers(ctx):
        app.include_router(router)

    @app.exception_handler(HTTPException)
    async def _err(_: Request, exc: HTTPException):
        return DemoJSONResponse({"detail": exc.detail, "applied": False}, status_code=exc.status_code)

    # ------------------------------------------------------------ connect page
    install_connect(app, name=BANK_NAME, notice=SIMULATED_NOTICE, slug="bank",
                    key_setting="BANK_API_KEY", systems=[(mod.KEY, mod.TITLE) for mod, _ in subs],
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
                    "(BANK_AUTH=off).</b> Anyone who can reach this address can read and change the data. "
                    "Use this only on your own laptop.</p>")
        pubs = sorted(store.data["regulator_publications"].values(), key=lambda p: (p["published"], p["publication_id"]))
        first_pub = html.escape(pubs[-1]["publication_id"]) if pubs else ""
        count_rows = "".join(f"<tr><td>{html.escape(k.replace('_', ' '))}</td><td>{v}</td></tr>" for k, v in counts.items())
        page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{BANK_NAME} (simulated)</title>
<style>body{{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1b2430}}
table{{border-collapse:collapse;width:100%;margin:1rem 0}}td,th{{border:1px solid #c9d1dc;padding:6px 10px;text-align:left;vertical-align:top;font-size:.92rem}}
th{{background:#eef2f7}}code{{background:#eef2f7;padding:1px 4px}}</style></head><body>
<h1>{BANK_NAME} (simulated)</h1>
<p><b>{html.escape(SIMULATED_NOTICE)}</b></p>
{warn}
<p>This service plays the back-office systems of a bank so that AI agents have something realistic to read and act on.
Every JSON answer carries <code>"demo_data": true</code> and the header <code>X-Demo-Data: simulated</code>.</p>
<p>Bank date: <b>{settings.bank_today.isoformat()}</b>. Data operations need a key in the <code>X-API-Key</code> header
(or <code>Authorization: Bearer ...</code>). The key is not shown here.</p>
<h2>The twenty-two systems</h2>
<table><tr><th>System</th><th>API docs</th><th>OpenAPI document</th><th>MCP addresses</th></tr>{''.join(rows)}</table>
<h2>A regulator's public website (simulated)</h2>
<p><b>{html.escape(REGULATOR_NAME)}</b> is simulated. It is not one of the bank's systems: it stands for a regulator's
public website. It needs no key and has no MCP address.</p>
<ul><li><a href="{root}/regulator/feed.xml">{html.escape(origin)}/regulator/feed.xml</a> (RSS 2.0, newest first)</li>
<li><a href="{root}/regulator/publications.json">{html.escape(origin)}/regulator/publications.json</a> (the same list as JSON)</li>
<li>{html.escape(origin)}/regulator/publications/&lt;id&gt; (one publication as a web page, for example
<a href="{root}/regulator/publications/{first_pub}">{first_pub}</a>)</li></ul>
<h2>Connect an agent</h2>
<p>The <a href="{root}/connect">Connect page</a> writes a ready project file for an MCP client, with this
service's address filled in and a choice of what the agent may do.</p>
<h2>Open items</h2><table>{count_rows}</table>
<h2>Start again</h2>
<p>Send <code>POST {html.escape(root)}/admin/reset</code> with the key. This puts all data back to the starting point.
<code>POST {html.escape(root)}/admin/reset/&lt;system&gt;</code> puts back only what that one system has changed,
so several people can test against one bank.
<code>POST {html.escape(root)}/admin/simulate/&lt;kind&gt;</code> makes one new item arrive
(kinds: {', '.join(events.KINDS)}).</p>
</body></html>"""
        return HTMLResponse(page)

    return app

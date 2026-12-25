"""Meter data: the meters, one for each usage point, and the events they sent."""

from __future__ import annotations

import re
from datetime import datetime

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_time
from . import decisions
from . import meter_reads
from . import meter_rollout

KEY = "meter"
TITLE = "Meter data"
LINE = ("The meters, one for each usage point of the network model, and the events each meter sent: last gasp, power restored, "
        "power present, and for water meters continuous flow.")

EVENT_KINDS = ("last gasp", "power restored", "power present", "continuous flow")
WORDS_NOTE = ("A meter event is what the common information model calls an end device event. The utility is not an "
              "implementation of that standard.")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").replace("-", " ").split())


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The meter system of the simulated utility. It holds one meter for each usage point of the network model, with the "
        "meter's kind, its premises and the date it was fitted, and the events the meters sent through the head-end system: "
        "last gasp (the meter lost supply), power restored (supply came back), power present (the meter answered a poll and "
        "has supply) and, for water meters, continuous flow (water has run for 24 hours without stopping). A meter that sent "
        "nothing has no events: that says nothing either way about its supply. The meters and their events only read. The "
        "system saves two drafts, the review of a batch of read exceptions (save_read_exception_review) and the review of a batch of rollout "
        "exceptions (save_rollout_exception_review); neither changes a meter, an event or a read. It makes one change, in the "
        "name of a meter data analyst: the outcome of a read exception (settle_read_exception), which accepts a read, estimates one "
        "or orders a visit or a check. get_meter_decision_rules gives who may do so. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    def events_of(meter_id: str) -> list[dict]:
        return sorted((e for e in d()["md_events"].values() if e["meter_id"] == meter_id), key=lambda e: (e["at"], e["id"]))

    def described(e: dict) -> dict:
        return {**e, "sentence": f"{e['meter_id']} sent {e['kind']} on {long_time(e['at'])}. {e['text']}"}

    @reg(app, "get", "/meters", "list_meters", "List the meters",
         "List every meter the system holds: its id, its usage point, its service (electricity, water or gas), its kind, its "
         "premises, its status, the date it was fitted, and the number of events it sent. Two filters, both optional: a service, "
         "and a usage point id. A list that finds nothing answers with an empty list and a sentence. It reads only.")
    def list_meters(service: str | None = Query(None, description="Only meters of this service: electricity, water or gas."),
                    usage_point_id: str | None = Query(None, description="Only the meter on this usage point, for example UP-4105.")):
        svc, up = _flat(service or ""), (usage_point_id or "").strip().upper()
        items = [{**m, "event_count": len(events_of(m["id"]))} for m in d()["md_meters"].values()
                 if (not svc or m["service"] == svc) and (not up or m["usage_point_id"] == up)]
        looked = "; ".join(x for x in (f"service {svc}" if svc else "", f"usage point {up}" if up else "") if x) or "every meter"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items
                                        else f"Looked for: {looked}. The meter system holds no meter that matches."))

    @reg(app, "get", "/meters/{meter_id}", "get_meter", "Get one meter with its usage point and every event it sent",
         "Read one meter in one call: its id, its usage point, its service, its kind, its premises, its status, the date it was "
         "fitted and whether it communicates; then events, every event the meter sent, oldest first, each with its id, kind (last "
         "gasp, power restored, power present, continuous flow), the time, the text and a sentence with the time written out. "
         "Under added_by_the_utility: the usage point as the network model holds it (empty when the network holds none), the "
         "number of events, the last event, and a sentence. A meter that sent no event has an empty list; that says nothing "
         "either way about its supply. The meter system keeps the meter on the usage point it was fitted to; it does not read "
         "the work orders of the assets system. An id the system does not hold answers 404 with the id written out.")
    def get_meter(meter_id: str = Path(..., description="The meter's id, for example MTR-5199.")):
        m = d()["md_meters"].get(meter_id.strip().upper())
        if m is None:
            raise not_found("meter", meter_id, "The meter system holds no meter with that id. Nothing else was looked up.")
        evs = [described(e) for e in events_of(m["id"])]
        last = evs[-1] if evs else None
        return {**m, "events": evs, "added_by_the_utility": {
            "usage_point": d().get("nw_usage_points", {}).get(m["usage_point_id"], {}),
            "event_count": len(evs), "last_event": last,
            "sentence": (f"{m['id']} on {m['usage_point_id']} ({m['premises']}) sent {len(evs)} event"
                         f"{'' if len(evs) == 1 else 's'}. The last: {last['kind']} on {long_time(last['at'])}." if last else
                         f"{m['id']} on {m['usage_point_id']} ({m['premises']}) sent no event. That says nothing either way "
                         "about its supply.")}}

    @reg(app, "get", "/events", "list_meter_events", "List meter events",
         "List the events the meters sent, oldest first, each with its id, meter, usage point, kind (last gasp, power restored, "
         "power present, continuous flow), time, text and a sentence with the time written out. Four filters, all optional: a "
         "meter id, a usage point id, a kind, and the first time to list from (YYYY-MM-DDTHH:MM, that time included; "
         "a date alone counts from 00:00). A time "
         "in another form is refused with 422, and nothing is listed. With no filter every event is "
         "listed. A list that finds nothing answers with an empty list and a sentence; no event from a "
         "meter is not a reading of zero and says nothing about its supply. It reads only.")
    def list_meter_events(
            meter_id: str | None = Query(None, description="Only events of this meter, for example MTR-5101."),
            usage_point_id: str | None = Query(None, description="Only events of the meter on this usage point, for example UP-4101."),
            kind: str | None = Query(None, description="Only events of this kind: last gasp, power restored, power present or continuous flow."),
            since: str | None = Query(None, description="Only events at or after this time, YYYY-MM-DDTHH:MM. A date alone counts from 00:00.")):
        mid, up, k, s = (meter_id or "").strip().upper(), (usage_point_id or "").strip().upper(), _flat(kind or ""), (since or "").strip()
        if s:
            try:
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(T[0-9]{2}:[0-9]{2})?", s):
                    raise ValueError(s)
                s = datetime.fromisoformat(s).isoformat(timespec="minutes")
            except ValueError:
                raise HTTPException(422, f"The time {s} is not of the form YYYY-MM-DDTHH:MM. Nothing was listed.")
        items = [described(e) for e in sorted(d()["md_events"].values(), key=lambda e: (e["at"], e["id"]))
                 if (not mid or e["meter_id"] == mid) and (not up or e["usage_point_id"] == up)
                 and (not k or e["kind"] == k) and (not s or e["at"] >= s)]
        looked = "; ".join(x for x in (f"meter {mid}" if mid else "", f"usage point {up}" if up else "",
                                       f"kind {k}" if k else "", f"from {long_time(s)}" if s else "") if x) or "every event"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items
                                        else f"Looked for: {looked}. The meter system holds no event that matches."))

    meter_reads.register(app, ctx)
    meter_rollout.register(app, ctx)
    decisions.rules_read(app, ctx, "meter")
    return app

"""Data catalogue, the finder part: the trust rules DT-AF-1 to DT-AF-4, the state of each asset and the find requests.
One read gives every table and dashboard that covers the request's topic, each with its owner, last refresh,
certification and use, marked. Nothing here grants access to an asset or certifies one.
"""

from datetime import datetime

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("trusted", "not certified", "stale", "owner missing")
PROPOSALS = ("for the requester, pick from the trusted assets listed",
             "for the requester, no trusted asset covers the topic: ask the data steward before using one")
DRAFTS = {"finder_drafts": "asset_lists"}
LIMIT_HOURS = {"every 15 minutes": 1, "every hour": 2, "every night": 26, "every month": 32 * 24}
USE_WORDS = {"table": "queries", "dashboard": "views"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("ca_find_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("find request", ident.strip().upper(),
                            "The data catalogue holds no find request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def asset(state: dict) -> dict:
        aid = state["asset_id"]
        if aid.startswith("DTT-"):
            t = d().get("ca_tables", {}).get(aid, {})
            return {"kind": "table", "name": t.get("name", aid), "owner": t.get("owner_id"),
                    "refresh": t.get("refresh"), "certified": t.get("certified", False)}
        b = d().get("rp_dashboards", {}).get(aid, {})
        return {"kind": "dashboard", "name": b.get("name", aid), "owner": b.get("owner_id"),
                "refresh": state["refresh"], "certified": bool(state["certified"])}

    def age_words(hours: float) -> str:
        whole_hours = int(hours)
        minutes = int(round((hours - whole_hours) * 60))
        if whole_hours >= 48:
            return f"{whole_hours // 24} days"
        return f"{whole_hours} hours" + (f" {minutes} minutes" if minutes else "")

    def row(req: dict, state: dict) -> dict:
        a = asset(state)
        at_ = datetime.fromisoformat(req["requested_at"])
        last = datetime.fromisoformat(state["last_refreshed_at"])
        hours = (at_ - last).total_seconds() / 3600
        limit = LIMIT_HOURS.get(a["refresh"])
        owned = f"owned by {named(d(), a['owner'])}" if a["owner"] else "with no owner on file"
        cert = "certified" if a["certified"] else "not certified"
        n = state["uses_30_days"]
        head = (f"{state['asset_id']} {a['name']}, a {a['kind']} {owned}, {cert}, refreshed {a['refresh']}, last "
                f"refreshed {long_time(state['last_refreshed_at'])}, with {n:,} {USE_WORDS[a['kind']]} over the last 30 "
                "days.")
        if not a["owner"]:
            return measure(state["asset_id"], a["name"], "owner missing",
                           f"{head} It has no owner on file (DT-AF-2).", state["id"])
        if limit is not None and hours > limit:
            return measure(state["asset_id"], a["name"], "stale",
                           f"{head} At the time of the request its last refresh was {age_words(hours)} old, more than "
                           f"the {age_words(limit)} its schedule allows: it is stale (DT-AF-3).", state["id"])
        if limit is not None and hours == limit:
            head += (f" At the time of the request its last refresh was exactly {age_words(hours)} old, on the limit of its "
                     "schedule, which is not stale (DT-AF-3).")
        if not a["certified"]:
            return measure(state["asset_id"], a["name"], "not certified",
                           f"{head} It is up to date but not certified (DT-AF-4).", state["id"])
        return measure(state["asset_id"], a["name"], "trusted",
                       f"{head} It is certified, owned and up to date: trusted (DT-AF-4).", state["id"])

    def whole(req: dict) -> dict:
        states = [s for s in d().get("ca_asset_states", {}).values() if req["topic"] in s["topics"]]
        states.sort(key=lambda s: (0 if s["asset_id"].startswith("DTT-") else 1,
                                   int(s["asset_id"].split("-")[1])))
        rows = [row(req, s) for s in states]
        facts = [("topic", req["topic"]), ("requested", f"{long_time(req['requested_at'])} by "
                                                        f"{named(d(), req['requested_by'])}"),
                 ("status", req["status"])]
        return {**received_only(req, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system grants no access and certifies nothing: the requester picks.")}

    @reg(app, "get", "/find-requests/rules", "get_finder_rules", "Get the rules of an asset list",
         "Read the rules of a trusted asset list, DT-AF-1 to DT-AF-4, each with its id, title and words: topic, owner, "
         "refresh and certification. It judges no request.")
    def get_finder_rules():
        return listing(list(d().get("ca_finder_rules", {}).values()),
                       sentence="The rules of a trusted asset list are DT-AF-1 to DT-AF-4.")

    @reg(app, "get", "/asset-states", "list_asset_states", "List the state of the tables and dashboards",
         "List the state of each table and dashboard the finder knows: id, asset_id, topics, refresh (for a dashboard; a "
         "table carries its own), certified (for a dashboard), last_refreshed_at and uses_30_days. No filter. It reads "
         "only.")
    def list_asset_states():
        items = list(d().get("ca_asset_states", {}).values())
        return listing(items, sentence=f"The catalogue holds the state of {len(items)} assets.")

    rid_p = Path(..., description="The find request's id, for example DTA-701.")

    @reg(app, "get", "/find-requests/{find_request_id}/review", "get_find_request_review",
         "Get one find request with its assets worked out",
         "Read one find request whole, in one call, with every asset that covers its topic worked out. First the request "
         "as made: the topic, who asked and when, and its status. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (topic, requested, status); and measures, one for each table and then "
         "each dashboard tagged with the topic, each with the asset's id as the item, its name as the title, a standing "
         "in the words of the marks (trusted, not certified, stale, owner missing), a sentence and a source. A refresh "
         "exactly on its limit is not stale. The read grants nothing. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_find_request_review(find_request_id: str = rid_p):
        return whole(request_or_404(find_request_id))

    draft_operations(app, st, path="/find-requests/{find_request_id}/asset-lists", id_name="find_request_id",
                     id_example="DTA-701", record_or_404=request_or_404, review_of=whole,
                     field="finder_drafts", label="asset_lists",
                     what="trusted asset list", list_op="list_asset_lists", save_op="save_asset_list",
                     for_whom="requester", marks=MARKS, proposals=PROPOSALS, item_words="an asset",
                     model_name="AssetList",
                     unchanged="The request and the assets are unchanged; no access is granted and nothing is "
                               "certified.")

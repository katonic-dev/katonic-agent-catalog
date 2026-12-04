"""Internal audit, the request part: the request list rules RX-AR-1 to RX-AR-4, the request lists of the engagements,
the items of the prior year's lists and the receipts log. One read gives the whole tracker of a request list: one line
for each item of the prior year's list, with whether it is in this year's scope, the file received for it and, where
an item is past its due date, a chaser drafted for the area's owner. Nothing here sends a chaser or accepts a file.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("chase", "awaiting", "received", "left off")
PROPOSALS = ("for the auditor, check the chaser drafts and decide whether to send them",
             "for the auditor, items are still to arrive before the due date",
             "for the auditor, every item in scope has arrived: accept or query each file")
DRAFTS = {"tracker_drafts": "request_list_trackers"}


def number(ident: str) -> int:
    return int(ident.split("-")[1])


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def list_or_404(ident: str) -> dict:
        r = d().get("au_request_lists", {}).get(ident.strip().upper())
        if r is None or r.get("status") == "closed":
            raise not_found("request list", ident.strip().upper(),
                            "The internal audit system holds no open request list with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def one(item: dict, r: dict, owner: str, area: dict) -> dict:
        title = item["item"][0].upper() + item["item"][1:]
        if item["topic"] not in r["scope"]:
            return measure(item["id"], title, "left off",
                           f"Asked in the prior year under the topic {item['topic']}, which is not in this year's scope, "
                           "so it is left off this year's list (RX-AR-1).", item["id"])
        asked = f"Requested of {owner} under the topic {item['topic']}, due {long_date(r['due_on'])}."
        receipts = sorted((x for x in d().get("au_receipts", {}).values() if x["item_id"] == item["id"]
                           and x["arrived_on"] <= today()), key=lambda x: x["arrived_on"])
        mine = [x for x in receipts if x["list_id"] == r["id"]]
        if mine:
            x = mine[0]
            return measure(item["id"], title, "received",
                           f"{asked} Received: {x['id']}, {x['file']}, arrived {long_date(x['arrived_on'])}. The auditor "
                           "accepts or queries the file (RX-AR-4).", x["id"])
        other = [x for x in receipts if x["list_id"] != r["id"]]
        extra = ""
        source = item["id"]
        if other:
            x = other[-1]
            extra = (f" The receipts log holds {x['id']}, {x['file']}, given for the prior year's engagement "
                     f"{x['list_id']}; it does not count for this year (RX-AR-2).")
            source = f"{item['id']} and {x['id']}"
        late = days_between(r["due_on"], today())
        if late <= 0:
            when = ("It is due on the day of the review, so not yet overdue (RX-AR-3)." if late == 0 else
                    f"It is due in {plural(-late, 'day')}.")
            return measure(item["id"], title, "awaiting", f"{asked} Not received.{extra} {when}", source)
        chaser = (f"Chaser draft to {owner}: for the audit of {area['name']}, the item requested, {item['item']}, "
                  f"was due on {long_date(r['due_on'])}; please add it to the audit's request folder. Not sent.")
        return measure(item["id"], title, "chase",
                       f"{asked} Not received, {plural(late, 'day')} after the due date.{extra} {chaser}", source)

    def whole(r: dict) -> dict:
        area = d()["au_areas"][r["area_id"]]
        owner = named(d(), area["owner_id"])
        items = sorted((i for i in d().get("au_prior_requests", {}).values() if i["list_id"] == r["prior_list_id"]),
                       key=lambda i: number(i["id"]))
        measures = [one(i, r, owner, area) for i in items]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        in_scope = len(measures) - count["left off"]
        facts = [("auditable area", f"{area['id']} {area['name']}"), ("area owner", owner),
                 ("auditor", named(d(), r["auditor_id"])), ("sent on", long_date(r["sent_on"])),
                 ("due on", long_date(r["due_on"])), ("scope", ", ".join(r["scope"])),
                 ("items requested", str(in_scope)), ("items received", str(count["received"])),
                 ("chasers drafted", str(count["chase"]) if count["chase"] else "none"),
                 ("left off", str(count["left off"]) if count["left off"] else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system sends no chaser and accepts no file: the auditor decides.")}

    @reg(app, "get", "/request-lists/rules", "get_request_list_rules", "Get the request list rules",
         "Read the request list rules RX-AR-1 to RX-AR-4, each with its id, title and words: which items go on the list, "
         "when an item is received, when it is overdue, and that the auditor accepts each file. It judges no list.")
    def get_request_list_rules():
        return listing(list(d().get("au_request_rules", {}).values()),
                       sentence="The request list rules are RX-AR-1 to RX-AR-4.")

    @reg(app, "get", "/prior-requests", "list_prior_requests", "List the items of the prior year's request lists",
         "List the items of the prior year's request lists: id, the list it was on (list_id), the item and its topic. "
         "No filter. It reads only.")
    def list_prior_requests():
        items = list(d().get("au_prior_requests", {}).values())
        return listing(items, sentence=f"The prior year's lists hold {plural(len(items), 'item')}.")

    @reg(app, "get", "/receipts", "list_audit_receipts", "List the receipts log",
         "List the files of the receipts log: id, the request list it was given for (list_id), the item (item_id), the "
         "file's name and the day it arrived. No filter. A file received is not accepted until the auditor accepts it. "
         "It reads only.")
    def list_audit_receipts():
        items = list(d().get("au_receipts", {}).values())
        return listing(items, sentence=f"The receipts log holds {plural(len(items), 'file')}.")

    lid_p = Path(..., description="The request list's id, for example RXL-5101.")

    @reg(app, "get", "/request-lists/{request_list_id}/review", "get_request_list_review",
         "Get one request list with the whole tracker",
         "Read one open request list whole, in one call, with the tracker worked out. First the list as sent: the "
         "auditable area, the auditor, the prior year's list, the day sent, the due date and the scope. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (auditable area, area owner, "
         "auditor, sent on, due on, scope, items requested, items received, chasers drafted, left off, status); and "
         "measures, one for each item of the prior year's list in order, each with a standing in the words of the marks "
         "(chase, awaiting, received, left off), a sentence with the topic, the file received, or, where the item is "
         "past its due date, the chaser drafted for the area's owner, and a source. An item due on the day of the "
         "review is not yet overdue; a file given for the prior year's engagement does not count. The read sends "
         "nothing and accepts no file. An id the system does not hold answers 404 with the id written out.")
    def get_request_list_review(request_list_id: str = lid_p):
        return whole(list_or_404(request_list_id))

    draft_operations(app, st, path="/request-lists/{request_list_id}/trackers", id_name="request_list_id",
                     id_example="RXL-5101", record_or_404=list_or_404, field="tracker_drafts",
                     label="request_list_trackers", what="request list tracker", list_op="list_request_list_trackers",
                     save_op="save_request_list_tracker", for_whom="auditor", marks=MARKS, proposals=PROPOSALS,
                     item_words="an item of the request list", model_name="RequestListTracker",
                     unchanged="The request list and the receipts log are unchanged; no chaser is sent and no file is "
                               "accepted.")

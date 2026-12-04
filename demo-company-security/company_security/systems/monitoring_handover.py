"""Security monitoring, the handover part: the handover rules SE-SH-1 to SE-SH-4, the shifts and the shift items. One
read lists each item of a shift at the minute of its handover, with what changed, its owner and its deadline: overdue,
no owner, due this shift, open or closed. Nothing here closes an item, names an owner or tells anyone anything.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_monitoring_handover import SHIFT_MINUTES
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("overdue", "no owner", "due this shift", "open", "closed")
PROPOSALS = (
    "for the incoming shift lead, take up each item marked overdue first",
    "for the incoming shift lead, name an owner for each item marked no owner",
    "for the incoming shift lead, see that each item marked due this shift is done before the shift ends",
    "for the incoming shift lead, carry the open items forward",
    "for the incoming shift lead, nothing is open: note the items closed during the shift")
DRAFTS = {"note_drafts": "handover_notes"}


def span(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    return join(([plural(hours, "hour")] if hours else []) + ([plural(rest, "minute")] if rest or not hours else []))


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def shift_or_404(ident: str) -> dict:
        r = d().get("mo_shifts", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("shift", ident.strip().upper(),
                            "Security monitoring holds no shift with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return r

    def measured(shift: dict, i: dict) -> dict:
        end = shift["to_at"]
        owner = f"owner {named(d(), i['owner_id'])}" if i["owner_id"] else "no owner for the coming shift"
        case = f" (case {i['case_id']})" if i["case_id"] else ""
        left = minutes_between(end, i["deadline_at"]) if i["deadline_at"] else None
        if left is None:
            due = "no deadline set"
        elif left < 0:
            due = f"deadline {long_time(i['deadline_at'])}, {span(-left)} before the handover"
        elif left == SHIFT_MINUTES:
            due = f"deadline {long_time(i['deadline_at'])}, exactly eight hours after the handover, which counts"
        else:
            due = f"deadline {long_time(i['deadline_at'])}, {span(left)} after the handover"
        head = f"{i['id']}: {i['what']}{case}; {owner}; {due}. During the shift: {i['changed_during_the_shift']}"

        def m(standing, tail):
            return measure(i["id"], i["what"], standing, f"{head} {tail}", i["case_id"] or i["id"],
                           has_owner=bool(i["owner_id"]))

        if i["state"] == "closed":
            return m("closed", "Closed during the shift.")
        if left is not None and left < 0:
            return m("overdue", f"Overdue by {span(-left)} at the handover"
                                f"{', and with no owner' if not i['owner_id'] else ''}.")
        if not i["owner_id"]:
            return m("no owner", "The incoming shift lead names an owner.")
        if left is not None and left <= SHIFT_MINUTES:
            return m("due this shift", "Due in the coming shift.")
        return m("open", "Open, and not due in the coming shift." if left is not None else
                 "Open, with no deadline.")

    def whole(shift: dict) -> dict:
        items = [d()["mo_shift_items"][x] for x in shift["item_ids"]]
        measures = sorted((measured(shift, i) for i in items),
                          key=lambda m: (MARKS.index(m["standing"]), m["item"]))
        facts = [("shift", f"{shift['name']}, {long_time(shift['from_at'])} to {long_time(shift['to_at'])}"),
                 ("outgoing shift lead", named(d(), shift["outgoing_lead_id"])),
                 ("incoming shift lead", named(d(), shift["incoming_lead_id"])),
                 ("items", str(len(items))),
                 ("open", str(sum(1 for m in measures if m["standing"] != "closed")))]
        return {**received_only(shift, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system closes no item and names no owner: the incoming shift lead decides.")}

    @reg(app, "get", "/shifts/rules", "get_handover_rules", "Get the shift handover rules",
         "Read the handover rules SE-SH-1 to SE-SH-4 of the security operations standard, each with its id, title and "
         "words, and the length of a shift in minutes. It lists no item.")
    def get_handover_rules():
        return listing(list(d().get("mo_handover_rules", {}).values()), shift_minutes=SHIFT_MINUTES,
                       sentence="The handover rules are SE-SH-1 to SE-SH-4: a shift runs eight hours.")

    sid_p = Path(..., description="The shift's id, for example SESH-9701.")

    @reg(app, "get", "/shifts/{shift_id}/handover", "get_shift_handover",
         "Get one shift with each of its items measured at the handover",
         "Read one shift whole, in one call, with each item of its list measured at the minute of the handover. First "
         "the shift as held: its name, its hours, its outgoing and incoming leads and its items. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (shift, outgoing shift lead, "
         "incoming shift lead, items, open); and measures, one for each item, the ones to take up first, each with "
         "what it is, a standing in the words of the marks (overdue, no owner, due this shift, open, closed), a "
         "sentence with its case, its owner, its deadline and what changed during the shift, a source and the facts. "
         "A deadline exactly eight hours after the handover counts as due this shift. The read changes nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_shift_handover(shift_id: str = sid_p):
        return whole(shift_or_404(shift_id))

    draft_operations(app, st, path="/shifts/{shift_id}/handover-notes", id_name="shift_id",
                     id_example="SESH-9701", record_or_404=shift_or_404, field="note_drafts",
                     label="handover_notes", what="handover note", list_op="list_handover_notes",
                     save_op="save_handover_note", for_whom="incoming shift lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a shift item", model_name="HandoverNote",
                     unchanged="The shift and its items are unchanged; no item is closed and no owner is named.")

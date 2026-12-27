"""Operations, the decisions part: the changes a member of staff makes in this system, and the rules of who decides.
The helper of every change is decisions.py.

The infrastructure lead opens the ticket an alert report suggests for a group of alerts. The report's own read measures
the group and works out the ticket; the priority matrix gives the priority.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import long_date
from ..seed_operations_alerts import SET as TICKETS
from ..seed_operations_decisions import SET
from ..seed_register import named
from ..seed_servicedesk import IMPACTS, MATRIX, URGENCIES
from .decisions import (StaffBody, Text, Version, authority_read, decide, draft_agrees, measured, must_hold, person_or_404,
                        record_or_404, refused_when, saved_draft)
from .operations_alerts import DRAFTS
from .shared import join, received_only

END = "Nothing was opened."
START_OF_DAY = "08:00"  # the company has a date and no clock: a ticket is opened at the start of the working day


class TicketBody(StaffBody):
    draft_version: Version
    alert_id: Text = Field(..., description="The first alert of the group, as the report's review names it, for example "
                                            "ALM-9320.", examples=["ALM-9320"])
    impact: Literal[IMPACTS] = Field(..., description="How many are stopped or slowed.")  # type: ignore[valid-type]
    urgency: Literal[URGENCIES] = Field(..., description="How soon it hurts.")  # type: ignore[valid-type]


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "operations", SET)

    @reg(app, "post", "/alert-reports/{alert_report_id}/tickets", "open_alert_ticket",
         "Open the ticket suggested for a group of alerts (change)",
         "Open the incident ticket that the review of an alert report suggests for one group of alerts, in the name of the "
         "member of staff in decided_by. By IT-AU-41 the infrastructure lead opens it. alert_id is the first alert of the "
         "group. The title, the configuration item, the support group and the category are those of the suggested ticket. "
         "The caller gives the impact and the urgency, and the priority matrix gives the priority. The ticket is opened at "
         "08:00 on the company date, or at the end of the report's period where that is later, as the company has no clock. "
         "It is held on the report under tickets_opened, once for each group. The change rests on a saved alert digest, "
         "draft_version, and its row on this group is compared with the records as they stand. "
         + refused_when("alert report, or the report no such alert,", END, "a ticket is open from the group already",
                        "the person is not the infrastructure lead", "no digest is saved with that version",
                        "the alert is not the first of its group",
                        "the digest has no row on the group, or its mark differs from the records",
                        "the group is set aside, is to be added to an open incident, which is named, calls for no ticket, or "
                        "is one the rules are silent on, with the sentence of the review"))
    def open_alert_ticket(body: TicketBody, alert_report_id: str = Path(
            ..., description="The alert report's id, for example ALR-8507.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["op_alert_reports"], "alert report", alert_report_id, END)
            person, first = body.decided_by, body.alert_id.strip().upper()
            person_or_404(d, person, END)
            if first not in r["alert_ids"]:
                raise not_found("alert", first[:60], f"{r['id']} holds no alert with that id. {END}")
            made = next((x for x in r.get("tickets_opened", []) if first in x["alert_ids"]), None)
            if made:
                raise conflict(f"{made['ticket_id']} is open from the group of {made['item']} already, by "
                               f"{named(d, made['decided_by'])} on {long_date(made['decided_on'])}. {END}")
            role = must_hold(d, "IT-AU-41", r, person, END)
            draft = saved_draft(r, "alert_digest_drafts", body.draft_version, "alert digest", END)
            measures = measured(app, "get_alert_report_review", r["id"])["added_by_the_company"]["measures"]
            m = next((x for x in measures if x["item"] == first), None)
            if m is None:
                raise conflict(f"{first} is not the first alert of its group. The groups of {r['id']} begin with "
                               f"{join(x['item'] for x in measures)}. {END}")
            draft_agrees(draft, measures, END, item=first)
            if m["standing"] != "ticket suggested":
                raise conflict(f"The group of {first} is marked {m['standing']}: {m['sentence']} {END}")
            suggested = m["facts"]["suggested_ticket"]
            taken = {i for held in d.values() if isinstance(held, dict) for i in held}
            tid = st.next_free("alert-ticket", 4851, taken, lambda n: f"SDT-{n}")
            ticket = {"id": tid, "kind": suggested["kind"], "title": suggested["title"],
                      "description": m["sentence"].split(" Suggested ticket: ")[0],
                      "category_id": suggested["category_id"], "configuration_item_id": suggested["configuration_item_id"],
                      "support_group_id": suggested["support_group_id"], "assignee_id": None,
                      "opened_at": max(f"{st.settings.company_today.isoformat()}T{START_OF_DAY}", r["to"]),
                      "opened_by": person, "impact": body.impact, "urgency": body.urgency,
                      "priority": MATRIX[(body.impact, body.urgency)], "status": "open", "resolved_at": None,
                      "alert_report_id": r["id"], "alert_ids": list(suggested["alert_ids"])}
            d[TICKETS][tid] = ticket
            made = decide(st, r, decision="open", decided_by=person, held_as=role, rule_ids=["IT-AU-41"],
                          draft_version=body.draft_version, field="tickets_opened", item=first, ticket_id=tid,
                          alert_ids=list(ticket["alert_ids"]))
            return {"applied": True, "kind": "change", "alert_report_id": r["id"], "decision": made, "ticket": ticket,
                    "alert_report": received_only(r, DRAFTS),
                    "message": f"{tid}, a {ticket['priority']} incident for {suggested['support_group_id']} "
                               f"{suggested['support_group']}, is opened by {named(d, person)} for "
                               f"{join(ticket['alert_ids'])}. It is assigned to no one, and the alerts are unchanged. "
                               "get_alert_report_review shows it under tickets_opened; the mark of the group stays ticket "
                               "suggested."}

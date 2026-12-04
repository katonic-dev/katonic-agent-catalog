"""Service desk, the queue part: the breach rules IT-BR-1 to IT-BR-4 and the morning queue scans, one for each support
group. One read measures every open ticket the scan found against the targets of its priority, on its own clock.
Nothing here reassigns, escalates, reprioritises or closes a ticket, or writes to anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between, working_minutes_between
from ..seed_register import named
from ..seed_servicedesk import TARGET_MINUTES, TARGETS
from ..seed_servicedesk_queue import REQUESTER, WALL_CLOCK
from .servicedesk_postchange import tickets
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("past target", "at risk", "on track", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a ticket",
             "for the service desk lead, act on the tickets past their target first",
             "for the service desk lead, act on the tickets at risk",
             "for the service desk lead, every ticket on track")
DRAFTS = {"breach_list_drafts": "breach_risk_lists"}
TARGET_WORDS = {p: (first, resolution) for p, first, resolution, _ in TARGETS}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def scan_or_404(ident: str) -> dict:
        r = d().get("sd_queue_scans", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("queue scan", ident.strip().upper(),
                            "The service desk system holds no queue scan with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def clock(priority: str, first: str, second: str) -> int:
        if second <= first:
            return 0
        return minutes_between(first, second) if priority in WALL_CLOCK else working_minutes_between(first, second)

    def paused(t: dict, first: str, second: str) -> int:
        """Clock minutes between the two times while the ticket waited on the person who raised it."""
        total = 0
        for w in t.get("waits", []):
            if w["on"] == REQUESTER:
                a, b = max(w["from"], first), min(w["to"] or second, second)
                total += clock(t["priority"], a, b)
        return total

    def run(t: dict, first: str, second: str) -> int:
        return clock(t["priority"], first, second) - paused(t, first, second)

    def span(priority: str, minutes: int) -> str:
        """Minutes as hours and minutes, working hours on a working-hours clock."""
        hours, rest = divmod(abs(minutes), 60)
        unit = "hour" if priority in WALL_CLOCK else "working hour"
        if not hours:
            return plural(rest, "minute")
        return plural(hours, unit) + (f" and {plural(rest, 'minute')}" if rest else "")

    def share(left: int, target: int) -> str:
        return "exactly a quarter, which is at risk" if left * 4 == target else "a quarter of it or less"

    def ticket_measure(t: dict, scan_at: str) -> dict:
        tid, p = t["id"], t["priority"]
        title = t["title"]
        if p not in TARGET_MINUTES:
            return measure(tid, title, "rules silent", f"{tid} has the priority {p}, which the priority matrix does not "
                                                       "give, and the rules give targets only to the priorities it gives.",
                           tid)
        first_target, resolution_target = TARGET_MINUTES[p]
        first_words, resolution_words = TARGET_WORDS[p]
        current = next((w for w in t.get("waits", []) if w["to"] is None), None)
        if current and current["on"] != REQUESTER:
            return measure(tid, title, "rules silent",
                           f"{tid} has waited on {current['on']} since {long_time(current['from'])}. The rules stop the "
                           f"clock while a ticket waits on the person who raised it, and say nothing of a ticket waiting "
                           f"on {current['on']}.", tid, priority=p)
        used = run(t, t["opened_at"], scan_at)
        left = resolution_target - used
        stopped = (f" The clock has stopped since {long_time(current['from'])}, while the ticket waits on the person who "
                   "raised it." if current else "")
        # the first response
        if not t.get("first_response_at"):
            if used > first_target:
                return measure(tid, title, "past target",
                               f"{tid} has had no first response for {span(p, used)}, "
                               f"{span(p, used - first_target)} past the first response target of {first_words} for {p}.",
                               tid, priority=p, minutes_past=used - first_target)
            first_left = first_target - used
            if first_left * 4 <= first_target:
                return measure(tid, title, "at risk",
                               f"{tid} has had no first response for {span(p, used)}: {span(p, first_left)} of the first "
                               f"response target of {first_words} for {p} is left, {share(first_left, first_target)}.",
                               tid, priority=p, minutes_left=first_left)
        else:
            to_first = run(t, t["opened_at"], t["first_response_at"])
            if to_first > first_target:
                return measure(tid, title, "past target",
                               f"The first response to {tid} came after {span(p, to_first)}, "
                               f"{span(p, to_first - first_target)} past the first response target of {first_words} for "
                               f"{p}. The resolution target of {resolution_words} has {span(p, left)} left.",
                               tid, priority=p, minutes_past=to_first - first_target)
        # the resolution
        if left < 0:
            return measure(tid, title, "past target",
                           f"{tid} has been open for {span(p, used)}, {span(p, -left)} past "
                           f"the resolution target of {resolution_words} for {p}.{stopped}", tid, priority=p,
                           minutes_past=-left)
        if left * 4 <= resolution_target:
            return measure(tid, title, "at risk",
                           f"{tid} has {span(p, left)} of the resolution target of {resolution_words} for {p} left, "
                           f"{share(left, resolution_target)}.{stopped}", tid, priority=p, minutes_left=left)
        pending = ""
        if not t.get("first_response_at"):
            pending = f" It has had no first response yet, with {span(p, first_target - used)} of {first_words} left."
        return measure(tid, title, "on track",
                       f"{tid} has {span(p, left)} of the resolution target of {resolution_words} for {p} left."
                       f"{pending}{stopped}", tid, priority=p, minutes_left=left)

    def whole(s: dict) -> dict:
        held = tickets(d())
        group = d()["sd_support_groups"][s["support_group_id"]]
        found = [held[i] for i in s["ticket_ids"] if i in held]
        measures = [ticket_measure(t, s["scanned_at"]) for t in found]
        missing = [i for i in s["ticket_ids"] if i not in held]
        facts = [("support group", f"{group['id']} {group['name']}"), ("group lead", named(d(), group["lead_id"])),
                 ("scanned at", long_time(s["scanned_at"])), ("open tickets", str(len(found))),
                 ("status", s["status"])]
        if missing:
            facts.append(("tickets no longer held", join(missing)))
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system reassigns, escalates and closes nothing: the service desk lead decides.")}

    @reg(app, "get", "/queue-scans/rules", "get_breach_rules", "Get the breach rules",
         "Read the breach rules IT-BR-1 to IT-BR-4, each with its id, title and words and the clause of the IT policy it "
         "comes from, and the targets of each priority with the clock they run on. It judges no ticket.")
    def get_breach_rules():
        return listing(list(d().get("sd_breach_rules", {}).values()),
                       targets=d().get("sd_priority_matrix", {}).get("targets", []),
                       sentence="The breach rules are IT-BR-1 to IT-BR-4.")

    sid_p = Path(..., description="The queue scan's id, for example SDQ-4501.")

    @reg(app, "get", "/queue-scans/{queue_scan_id}/tickets", "get_queue_scan_tickets",
         "Get one queue scan with every open ticket measured",
         "Read one queue scan whole, in one call, with each open ticket it found measured against the targets of its "
         "priority. First the scan as run: the support group, when it ran and the tickets it found. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (support group, group lead, scanned "
         "at, open tickets, status); and measures, one for each ticket in the order the scan found them, each with a "
         "standing in the words of the marks (past target, at risk, on track, rules silent), a sentence with the minutes "
         "used and left on the ticket's clock, a source and the facts. A ticket with exactly a quarter of a target left is "
         "at risk; the clock of a P3 or P4 ticket counts working hours only, and stops while the ticket waits on the "
         "person who raised it. The read changes nothing. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_queue_scan_tickets(queue_scan_id: str = sid_p):
        return whole(scan_or_404(queue_scan_id))

    draft_operations(app, st, path="/queue-scans/{queue_scan_id}/breach-risk-lists", id_name="queue_scan_id",
                     id_example="SDQ-4501", record_or_404=scan_or_404, field="breach_list_drafts",
                     label="breach_risk_lists", what="breach risk list", list_op="list_breach_risk_lists",
                     save_op="save_breach_risk_list", for_whom="service desk lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="an open ticket the scan found", model_name="BreachRiskList",
                     unchanged="The scan and the tickets are unchanged; nothing is reassigned, escalated or closed, and "
                               "no one is written to.")

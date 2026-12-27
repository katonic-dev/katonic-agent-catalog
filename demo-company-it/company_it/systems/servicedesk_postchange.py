"""Service desk, the post-change part: the post-change rules IT-PC-1 to IT-PC-5, read for a change once it is made and
the 3 days after its work have ended. One read measures every rule for one change. Nothing here closes, reopens or
changes a change, or opens a problem record.
"""

from datetime import datetime, timedelta

from fastapi import Path

from ..common import Ctx, conflict, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_identity import account_of
from ..seed_register import named
from ..seed_servicedesk_postchange import INCIDENT_HOURS
from .servicedesk_changes import change_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("met", "not met", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the change manager, review it with the implementer before closing",
             "for the change manager, close it as made to plan")
DRAFTS = {"post_change_review_drafts": "post_change_reviews"}


def tickets(d: dict) -> dict:
    """Every service desk ticket, from every ticket set (sd_tickets and sd_tickets_<part>)."""
    out = {}
    for k, v in sorted(d.items()):
        if (k == "sd_tickets" or k.startswith("sd_tickets_")) and isinstance(v, dict):
            out.update(v)
    return out


def duration_words(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    if not hours:
        return plural(rest, "minute")
    return plural(hours, "hour") + (f" and {plural(rest, 'minute')}" if rest else "")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def change_or_404(ident: str) -> dict:
        c = change_of(d(), ident)
        if c is None:
            raise not_found("change request", ident.strip().upper(),
                            "The service desk system holds no change request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return c

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["sd_post_change_rules"][rid]["title"], standing, sentence, source, **facts)

    def item(ci: str) -> dict:
        return d().get("sd_configuration_items", {}).get(ci) or {}

    def ci_words(ci: str) -> str:
        return f"{ci} {item(ci)['name']}" if item(ci) else ci

    def span_words(first: str, last: str) -> str:
        if first[:10] == last[:10]:
            return f"on {long_date(first)} from {first[11:16]} to {last[11:16]}"
        return f"from {long_time(first)} to {long_time(last)}"

    def person(x) -> str:
        a = account_of(d(), x)
        if a and a.get("kind") == "contractor":
            return f"{a['name'].replace(' (contractor)', '')} ({a['id']}), a contractor"
        return named(d(), x)

    def window_end(c: dict) -> str:
        end = datetime.fromisoformat(c["made"]["ended"]) + timedelta(hours=INCIDENT_HOURS)
        return end.isoformat(timespec="minutes")

    def pc1(c):
        mk, cid = c["made"], c["id"]
        planned = span_words(c["planned_start"], c["planned_end"])
        same_day = mk["started"][:10] == mk["ended"][:10] == c["planned_start"][:10]
        ran = (f"the work ran from {mk['started'][11:16]} to {mk['ended'][11:16]} that day" if same_day
               else f"the work ran {span_words(mk['started'], mk['ended'])}")
        if c["kind"] == "emergency" and c["requested_on"] > mk["started"]:
            return m("IT-PC-1", "rules silent",
                     f"{cid} is an emergency change, raised on {long_time(c['requested_on'])}, after the work began at "
                     f"{mk['started'][11:16]}; its planned time, {planned}, was written after the work. The rules say the "
                     "work keeps to its planned time, and say nothing of a planned time written afterwards.", cid)
        if mk["started"] < c["planned_start"]:
            early = minutes_between(mk["started"], c["planned_start"])
            return m("IT-PC-1", "not met", f"{cid} was planned {planned}, and {ran}: it started "
                                           f"{duration_words(early)} before the planned start.", cid, minutes_early=early)
        if mk["ended"] > c["planned_end"]:
            late = minutes_between(c["planned_end"], mk["ended"])
            return m("IT-PC-1", "not met", f"{cid} was planned {planned}, and {ran}: it ended {duration_words(late)} after "
                                           "the planned end.", cid, minutes_late=late)
        exact = " The work ended exactly at the planned end, which keeps to it." if mk["ended"] == c["planned_end"] else ""
        return m("IT-PC-1", "met", f"{cid} was planned {planned}, and {ran}, inside it.{exact}", cid)

    def pc2(c):
        cid, said, got = c["id"], c.get("outage_minutes") or 0, c["made"].get("outage_minutes") or 0
        if not c.get("service_stops"):
            if got:
                return m("IT-PC-2", "not met", f"The request for {cid} said the service does not stop, and it stopped for "
                                               f"{duration_words(got)}.", cid, outage_minutes=got)
            return m("IT-PC-2", "met", f"The request for {cid} said the service does not stop, and it did not.", cid)
        if got > said:
            return m("IT-PC-2", "not met", f"The request for {cid} gave an outage of about {duration_words(said)}, and the "
                                           f"service stopped for {duration_words(got)}, {duration_words(got - said)} "
                                           "longer.", cid, outage_minutes=got)
        exact = ", exactly as long, which keeps to it" if got == said else ""
        return m("IT-PC-2", "met", f"The request for {cid} gave an outage of about {duration_words(said)}, and the service "
                                   f"stopped for {duration_words(got)}{exact}.", cid, outage_minutes=got)

    def pc3(c):
        cid, mk = c["id"], c["made"]
        k = mk.get("checked")
        if not k:
            return m("IT-PC-3", "not met", f"No check of the service after the work on {cid} is on file.", cid)
        if k["at"] < mk["ended"]:
            return m("IT-PC-3", "not met", f"The check on file for {cid}, at {k['at'][11:16]}, came before the work ended "
                                           f"at {mk['ended'][11:16]}.", cid)
        if not k.get("works"):
            return m("IT-PC-3", "not met", f"{named(d(), k['by'])} checked the service on {long_time(k['at'])}, and the "
                                           f"check found that it does not work: {k['note']}.", cid)
        return m("IT-PC-3", "met", f"{named(d(), k['by'])} checked the service on {long_time(k['at'])}, after the work, and "
                                   f"found that it works: {k['note']}.", cid)

    def pc4(c):
        cid, mk = c["id"], c["made"]
        if mk.get("backed_out_at"):
            return m("IT-PC-4", "not met", f"{cid} was backed out on {long_time(mk['backed_out_at'])}: "
                                           f"{mk.get('why_backed_out') or 'no reason is on file'}.", cid)
        return m("IT-PC-4", "met", f"{cid} was kept: it was not backed out.", cid)

    def pc5(c):
        cid, cis, end, until = c["id"], c["configuration_items"], c["made"]["ended"], window_end(c)
        inside = sorted((t for t in tickets(d()).values() if t.get("kind") == "incident" and end < t["opened_at"] <= until),
                        key=lambda t: (t["opened_at"], t["id"]))
        found = [t for t in inside if t.get("configuration_item_id") in cis]
        if found:
            t = found[0]
            gap = minutes_between(end, t["opened_at"])
            when = ("exactly 3 days after the work ended, which is within the 3 days" if t["opened_at"] == until
                    else f"{duration_words(gap)} after the work ended")
            more = (f" {join(x['id'] for x in found[1:])} also began on the change's configuration items in the 3 days."
                    if len(found) > 1 else "")
            return m("IT-PC-5", "not met", f"{t['id']} {t['title']}, on {ci_words(t['configuration_item_id'])}, began on "
                                           f"{long_time(t['opened_at'])}, {when}.{more}", t["id"],
                     minutes_after_the_work=gap)
        services = {item(ci).get("service_id") for ci in cis}
        others = [t for t in inside if item(t.get("configuration_item_id", "")).get("service_id") in services]
        note = (f" {join(t['id'] for t in others)}, on {join(ci_words(t['configuration_item_id']) for t in others)} of the "
                f"same service, {'is' if len(others) == 1 else 'are'} not on the change's configuration items."
                if others else "")
        return m("IT-PC-5", "met", f"No incident on {join(ci_words(x) for x in cis)} began in the 3 days after the work "
                                   f"ended, to {long_time(until)}.{note}", cid)

    def reviewable(ident: str) -> dict:
        c = change_or_404(ident)
        cid = c["id"]
        if not c.get("made"):
            raise conflict(f"{cid} has not been made: it is planned {span_words(c['planned_start'], c['planned_end'])}. A "
                           "post-change review reads a change after it is made. Nothing was saved.")
        until = window_end(c)
        if until > f"{st.settings.company_today.isoformat()}T00:00":
            raise conflict(f"The 3 days after the work on {cid} end on {long_time(until)}. A post-change review reads a "
                           "change once they have ended, so that an incident it caused has had time to show. Nothing was "
                           "saved.")
        return c

    def whole(c: dict) -> dict:
        cid, until = c["id"], window_end(c)
        mk = c["made"]
        k = mk.get("checked")
        measures = [pc1(c), pc2(c), pc3(c), pc4(c), pc5(c)]
        facts = [("change", f"{cid} {c['title']}"), ("kind", c["kind"]),
                 ("works on", join(ci_words(x) for x in c["configuration_items"])),
                 ("planned", span_words(c["planned_start"], c["planned_end"])),
                 ("work done", span_words(mk["started"], mk["ended"])),
                 ("service stopped", f"for {duration_words(mk['outage_minutes'])}" if mk.get("outage_minutes") else "no"),
                 ("backed out", f"yes, at {mk['backed_out_at'][11:16]}" if mk.get("backed_out_at") else "no"),
                 ("checked after the work", f"by {named(d(), k['by'])}, at {k['at'][11:16]}" if k else "no check on file"),
                 ("carried out by", person(c["implementer_id"]) if c.get("implementer_id") else "no one named"),
                 ("the 3 days after the work", f"to {long_time(until)}"), ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system closes, reopens and changes nothing: the change manager decides.")}

    @reg(app, "get", "/changes/post-change-rules", "get_post_change_rules", "Get the post-change rules",
         "Read the post-change rules IT-PC-1 to IT-PC-5, each with its id, title and words and the clause of the IT policy "
         "it comes from, and the hours after the work in which an incident counts. It judges no change.")
    def get_post_change_rules():
        return listing(list(d().get("sd_post_change_rules", {}).values()), incident_hours=INCIDENT_HOURS,
                       sentence="The post-change rules are IT-PC-1 to IT-PC-5.")

    cid_p = Path(..., description="The change request's id, for example CHG-7201.")

    @reg(app, "get", "/changes/{change_id}/post-change-review", "get_post_change_review",
         "Get one made change with every post-change rule measured",
         "Read one made change whole, in one call, with each of IT-PC-1 to IT-PC-5 measured. First the change as made: "
         "its title, the configuration items it works on, its kind, the planned start and end, the outage the request "
         "gave, who carried it out, and what happened: when the work started and ended, how long the service stopped, "
         "whether it was backed out and why, and the check after the work. Then, under added_by_the_company: the day of "
         "the review; the facts the reply opens with (change, kind, works on, planned, work done, service stopped, backed "
         "out, checked after the work, carried out by, the 3 days after the work, status); and measures, one for each "
         "rule with a standing in the words of the marks (met, not met, rules silent), a sentence, a source and the facts. "
         "An incident that began exactly 3 days after the work ended is within the 3 days; work that ends exactly at the "
         "planned end keeps to it. A change not yet made, or whose 3 days after the work have not ended, answers 409 with "
         "the sentence that says so. The read closes nothing. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_post_change_review(change_id: str = cid_p):
        return whole(reviewable(change_id))

    draft_operations(app, st, path="/changes/{change_id}/post-change-reviews", id_name="change_id", id_example="CHG-7201",
                     record_or_404=reviewable, field="post_change_review_drafts", label="post_change_reviews",
                     what="post-change review", list_op="list_post_change_reviews", save_op="save_post_change_review",
                     for_whom="change manager", marks=MARKS, proposals=PROPOSALS, item_words="a post-change rule",
                     model_name="PostChangeReview",
                     unchanged="The change is unchanged; nothing is closed or reopened, and no problem record is opened.")

"""Service desk, the service level part: the service level rules IT-SL-1 to IT-SL-5, the closed tickets, the
availability records, and the service level runs, the monthly run of one service. One read gives the whole report: the
three levels of the service for the month, and one line for each ticket that missed a target, with the reason on
record. Nothing here signs a report off, changes a ticket or writes a reason.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, month_name, percent
from ..seed_register import named
from ..seed_servicedesk import TARGET_MINUTES
from ..seed_servicedesk_levels import DOWN_ALLOWED, LEVEL_PERCENT
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("met", "missed", "reason on record", "no reason on record", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a ticket",
             "for the service owner, not ready to sign off until each miss has its reason on record",
             "for the service owner, ready to sign off, with a level missed",
             "for the service owner, ready to sign off, every level met")
DRAFTS = {"level_report_drafts": "service_level_reports"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("sd_level_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("service level run", ident.strip().upper(),
                            "The service desk system holds no service level run with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def share(part: int, whole: int) -> str:
        return f"{percent(part, whole):.1f}%"

    def availability(r: dict, service: dict, month: str):
        allowed = DOWN_ALLOWED[service["tier"]]
        tier = f"a tier {service['tier']} service"
        record = d().get("sd_availability", {}).get(r.get("availability_id"))
        if record is None:
            return measure("Availability", "of the service", "rules silent",
                           f"No availability record is on file for {month}. The rules count the minutes down from the "
                           "availability record, and say nothing of a month with none.", r["id"]), None
        down = [x for x in record["times_down"] if not x["planned"]]
        planned = [x for x in record["times_down"] if x["planned"]]
        minutes = sum(x["minutes"] for x in down)
        left_out = ""
        if planned:
            left_out = (" Planned work of " + join(f"{x['minutes']} minutes on {long_date(x['on'])} ({x['what']})"
                                                   for x in planned) + " was announced and is not counted.")
        if not down:
            return measure("Availability", "of the service", "met",
                           f"The service was not down in {month}.{left_out} {tier.capitalize()} may be down for "
                           f"{allowed} minutes in a month (IT-SL-1).", record["id"], minutes_down=0), 0
        times = join(f"{x['minutes']} minutes on {long_date(x['on'])} ({x['what']})" for x in down)
        if minutes == allowed:
            how = f"Down for exactly {minutes} minutes in {month}"
            end = f"That is within the {allowed} minutes {tier} may be down in a month, so the level is met (IT-SL-1)."
        elif minutes < allowed:
            how = f"Down for {minutes} minutes in {month}"
            end = f"{tier.capitalize()} may be down for {allowed} minutes in a month, so the level is met (IT-SL-1)."
        else:
            how = f"Down for {minutes} minutes in {month}"
            end = (f"That is more than the {allowed} minutes {tier} may be down in a month, so the level is missed "
                   "(IT-SL-1).")
        return measure("Availability", "of the service", "met" if minutes <= allowed else "missed",
                       f"{how}: {times}.{left_out} {end}", record["id"], minutes_down=minutes,
                       minutes_allowed=allowed), minutes

    def level(item: str, rule: str, what: str, one: str, within: list, counted: list, month: str, on_target: list,
              source: str, left_out: str = ""):
        if not counted:
            return measure(item, "within target", "met",
                           f"No ticket of the service that the rules cover was closed in {month}, so no target was "
                           f"missed ({rule}).", source, within=0, counted=0)
        part = share(len(within), len(counted))
        exact = percent(len(within), len(counted)) == LEVEL_PERCENT
        met = percent(len(within), len(counted)) >= LEVEL_PERCENT
        if exact:
            verdict = f"exactly {part}, which meets the {LEVEL_PERCENT}%, so the level is met"
        elif met:
            verdict = f"{part}, {LEVEL_PERCENT}% or more, so the level is met"
        else:
            verdict = f"{part}, less than {LEVEL_PERCENT}%, so the level is missed"
        notes = "".join(f" {t['id']} {one} after exactly {t[on_target[1]]} minutes on its clock, which is within its "
                        "target." for t in on_target[0])
        return measure(item, "within target", "met" if met else "missed",
                       f"{len(within)} of the {plural(len(counted), 'ticket')} closed in {month} {what} within target: "
                       f"{verdict} ({rule}).{notes}{left_out}", source, within=len(within), counted=len(counted))

    def whole(r: dict) -> dict:
        service = d().get("sd_services", {}).get(r["service_id"])
        if service is None:
            raise not_found("service", r["service_id"],
                            f"{r['id']} names a service the service desk system does not hold. Nothing was saved.")
        month = month_name(r["period"])
        group = d().get("sd_support_groups", {}).get(service["support_group_id"], {})
        held = [d().get("sd_closed_tickets", {}).get(i) for i in r.get("tickets", [])]
        held = sorted((t for t in held if t), key=lambda t: t["id"])
        twice = [t for t in held if t.get("resolved_again_clock_minutes")]
        counted = [t for t in held if t not in twice]

        def first_target(t):
            return TARGET_MINUTES[t["priority"]][0]

        def fix_target(t):
            return TARGET_MINUTES[t["priority"]][1]

        answered = [t for t in held if t["first_response_clock_minutes"] <= first_target(t)]
        fixed = [t for t in counted if t["resolution_clock_minutes"] <= fix_target(t)]
        first_exact = [t for t in held if t["first_response_clock_minutes"] == first_target(t)]
        fix_exact = [t for t in counted if t["resolution_clock_minutes"] == fix_target(t)]
        source = join(t["id"] for t in held) if held else r["id"]
        top, minutes_down = availability(r, service, month)
        measures = [top,
                    level("First response", "IT-SL-2", "had a first response", "had a first response", answered, held, month,
                          (first_exact, "first_response_clock_minutes"), source),
                    level("Resolution", "IT-SL-3", "were resolved", "was resolved", fixed, counted, month,
                          (fix_exact, "resolution_clock_minutes"), source,
                          "".join(f" {t['id']} was resolved twice and is left out." for t in twice))]
        no_reason = 0
        for t in held:
            start = f"{t['priority']} {t['kind']}."
            if t in twice:
                measures.append(measure(
                    t["id"], t["title"], "rules silent",
                    f"{start} Resolved after {t['resolution_clock_minutes']} minutes on its clock, opened again and "
                    f"resolved a second time after {t['resolved_again_clock_minutes']}, against a target of "
                    f"{fix_target(t)}. The rules count the minutes to the resolution, and say nothing of a ticket "
                    "resolved twice. It is left out of the resolution level.", t["id"]))
                continue
            missed = []
            if t not in answered:
                missed.append(f"First response after {t['first_response_clock_minutes']} minutes on its clock, against a "
                              f"target of {first_target(t)} (IT-SL-2).")
            if t not in fixed:
                missed.append(f"Resolved after {t['resolution_clock_minutes']} minutes on its clock, against a target of "
                              f"{fix_target(t)} (IT-SL-3).")
            if not missed:
                continue
            if t.get("miss_reason"):
                measures.append(measure(t["id"], t["title"], "reason on record",
                                        f"{start} {' '.join(missed)} The reason on record: {t['miss_reason']} (IT-SL-4).",
                                        t["id"], reason=t["miss_reason"]))
            else:
                no_reason += 1
                lead = named(d(), group.get("lead_id")) if group.get("lead_id") else "the lead of the support group"
                measures.append(measure(t["id"], t["title"], "no reason on record",
                                        f"{start} {' '.join(missed)} No reason is on record, so the miss goes back to "
                                        f"{lead}, who leads {group.get('name', 'the support group')}, before the report "
                                        "is signed off (IT-SL-4).", t["id"], goes_to=group.get("lead_id")))
        allowed = DOWN_ALLOWED[service["tier"]]
        facts = [("service", f"{service['id']} {service['name']}, tier {service['tier']}"),
                 ("service owner", named(d(), service["owner_id"])), ("month", month),
                 ("tickets closed", str(len(held))),
                 ("first response within target", f"{len(answered)} of {len(held)}"),
                 ("resolved within target", f"{len(fixed)} of {len(counted)}"),
                 ("minutes down", "no record" if minutes_down is None else f"{minutes_down} of {allowed} allowed"),
                 ("misses with no reason on record", str(no_reason)), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, service=service, month=month,
            decision_note="The system signs nothing off and writes no reason: the service owner decides.")}

    @reg(app, "get", "/service-levels/rules", "get_service_level_rules", "Get the service level rules",
         "Read the service level rules IT-SL-1 to IT-SL-5, each with its id, title and words and the clause of the IT "
         "policy it comes from, with the percent of a month's tickets that meets a level and the minutes a service of "
         "each tier may be down in a month. It judges no service.")
    def get_service_level_rules():
        return listing(list(d().get("sd_level_rules", {}).values()), level_percent=LEVEL_PERCENT,
                       minutes_down_allowed={f"tier {k}": v for k, v in DOWN_ALLOWED.items()},
                       sentence="The service level rules are IT-SL-1 to IT-SL-5.")

    @reg(app, "get", "/closed-tickets", "list_closed_tickets", "List the closed tickets",
         "List the tickets the service desk closed and keeps for the service level reports: id, kind, title, service_id, "
         "priority, the day it was opened, the month it was closed in as YYYY-MM, the minutes on its clock to the first "
         "response and to the resolution, the reason on record for a miss (null where none), and the minutes to a second "
         "resolution where it was opened again. No filter. It reads only.")
    def list_closed_tickets():
        items = list(d().get("sd_closed_tickets", {}).values())
        return listing(items, sentence=f"{len(items)} closed tickets are on record.")

    @reg(app, "get", "/availability", "list_availability_records", "List the availability records",
         "List the availability records monitoring saved: id, service_id, the month as YYYY-MM, and each time the service "
         "was down with its day, minutes, whether it was planned work, what it was and the ticket it belongs to. No "
         "filter. It reads only.")
    def list_availability_records():
        items = list(d().get("sd_availability", {}).values())
        return listing(items, sentence=f"{len(items)} availability records are on record.")

    rid_p = Path(..., description="The service level run's id, for example SLR-8601.")

    @reg(app, "get", "/service-level-runs/{service_level_run_id}/review", "get_service_level_run_review",
         "Get one service level run with the whole report",
         "Read one service level run whole, in one call, with the report worked out. First the run as made: the service, "
         "the month, the ids of the tickets of the service closed in it and the availability record. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (service, service owner, month, "
         "tickets closed, first response within target, resolved within target, minutes down, misses with no reason on "
         "record, status); and measures: the availability, the first response level and the resolution level, each met "
         "or missed, then one for each ticket that missed a target, with a standing in the words of the marks (met, "
         "missed, reason on record, no reason on record, rules silent), a sentence and a source. Exactly 90% meets a "
         "level, exactly the minutes allowed meets the availability, and a time exactly on a target is within it; a "
         "ticket resolved twice is a case the rules hold nothing for. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_service_level_run_review(service_level_run_id: str = rid_p):
        return whole(run_or_404(service_level_run_id))

    draft_operations(app, st, path="/service-level-runs/{service_level_run_id}/reports", id_name="service_level_run_id",
                     id_example="SLR-8601", record_or_404=run_or_404, field="level_report_drafts",
                     label="service_level_reports", what="service level report", list_op="list_service_level_reports",
                     save_op="save_service_level_report", for_whom="service owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a line of the report", model_name="ServiceLevelReport",
                     unchanged="The run, the tickets and the availability record are unchanged; nothing is signed off, "
                               "no reason is written and no one is told.")

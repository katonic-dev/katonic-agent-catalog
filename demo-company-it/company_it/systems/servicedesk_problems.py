"""Service desk, the problems part: the problem rules IT-PB-1 to IT-PB-4, read for a configuration item the trend scan
flagged. One read measures every rule for one problem candidate. Nothing here opens, changes or closes a problem
record, adds an incident to one, or reopens a ticket.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_servicedesk_problems import CHANGE_HOURS, NO_FAULT, SCAN_DAYS, WINDOW_DAYS
from .servicedesk_changes import changes
from .servicedesk_postchange import tickets
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("calls for a record", "add to the open record", "change to name", "nothing called for", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the problem manager, add the incidents to the open problem record",
             "for the problem manager, open a problem record",
             "for the problem manager, no problem record is called for")
DRAFTS = {"problem_proposal_drafts": "problem_record_proposals"}


def gap_words(minutes: int) -> str:
    days, rest = divmod(minutes, 1440)
    hours, mins = divmod(rest, 60)
    parts = ([plural(days, "day")] if days else []) + ([plural(hours, "hour")] if hours else []) + \
            ([plural(mins, "minute")] if mins else [])
    return join(parts) if parts else "0 minutes"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def candidate_or_404(ident: str) -> dict:
        r = d().get("sd_problem_candidates", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("problem candidate", ident.strip().upper(),
                            "The service desk system holds no problem candidate with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["sd_problem_rules"][rid]["title"], standing, sentence, source, **facts)

    def item(ci: str) -> dict:
        return d().get("sd_configuration_items", {}).get(ci) or {}

    def ci_words(ci: str) -> str:
        return f"{ci} {item(ci)['name']}" if item(ci) else ci

    def opened(t: dict) -> tuple:
        return t["opened_at"], t["id"]

    def day_of(t: dict) -> date:
        return date.fromisoformat(t["opened_at"][:10])

    def most_within(ts: list) -> list:
        """The most incidents that began within 30 days, the first to the last, by the days they began."""
        ts = sorted(ts, key=opened)
        best = []
        for i, t in enumerate(ts):
            group = [u for u in ts[i:] if (day_of(u) - day_of(t)).days <= WINDOW_DAYS]
            if len(group) > len(best):
                best = group
        return best

    def listed(ts: list) -> str:
        return join(f"{t['id']} on {long_date(t['opened_at'])}" for t in ts)

    def span(ts: list) -> str:
        days = (day_of(ts[-1]) - day_of(ts[0])).days
        if days == WINDOW_DAYS:
            return f"exactly {WINDOW_DAYS} days from the first to the last, which is within {WINDOW_DAYS} days"
        return f"{plural(days, 'day')} from the first to the last"

    def left_out(found: list) -> str:
        notes = []
        for t in found:
            if t.get("kind") != "incident":
                notes.append(f"{t['id']} is a {t.get('kind') or 'ticket'}, not an incident.")
            elif t.get("duplicate_of"):
                notes.append(f"{t['id']} is a duplicate of {t['duplicate_of']} and is not counted again.")
        return "".join(" " + n for n in notes)

    def pb1(c, ci, found, counted):
        firm = [t for t in counted if t.get("resolution") != NO_FAULT]
        unsure = [t for t in counted if t.get("resolution") == NO_FAULT]
        best_all, best_firm = most_within(counted), most_within(firm)
        notes = left_out(found)
        if len(best_firm) >= 3:
            outside = [t for t in firm if t not in best_firm]
            more = (f" {join(t['id'] for t in outside)} began outside those {WINDOW_DAYS} days." if outside else "")
            spare = (f" {join(t['id'] for t in unsure)}, resolved with no fault found, is not needed for the count."
                     if unsure else "")
            return m("IT-PB-1", "calls for a record",
                     f"{len(best_firm)} incidents on {ci_words(ci)} began within {WINDOW_DAYS} days: {listed(best_firm)}, "
                     f"{span(best_firm)}.{more}{spare}{notes}", best_firm[0]["id"],
                     incidents=len(best_firm))
        if len(best_all) >= 3:
            one = len(unsure) == 1
            return m("IT-PB-1", "rules silent",
                     f"Counted with {join(t['id'] for t in unsure)}, resolved with no fault found, {len(best_all)} "
                     f"incidents on {ci_words(ci)} began within {WINDOW_DAYS} days: {listed(best_all)}, {span(best_all)}. "
                     f"Without {'it' if one else 'them'}, {len(best_firm)}. The rules count incidents on a configuration "
                     f"item and say nothing of an incident resolved with no fault found.{notes}", unsure[0]["id"],
                     incidents=len(best_all))
        if not counted:
            return m("IT-PB-1", "nothing called for", f"No incident on {ci_words(ci)} is among the tickets found.{notes}",
                     c["id"], incidents=0)
        if len(best_all) == len(counted):
            verb = "is" if len(counted) == 1 else "are"
            return m("IT-PB-1", "nothing called for",
                     f"{plural(len(counted), 'incident')} on {ci_words(ci)} {verb} among the tickets found: "
                     f"{listed(counted)}. The rule calls for 3 within {WINDOW_DAYS} days.{notes}", counted[0]["id"],
                     incidents=len(counted))
        return m("IT-PB-1", "nothing called for",
                 f"No 3 incidents on {ci_words(ci)} began within {WINDOW_DAYS} days: {listed(counted)}; the most within "
                 f"{WINDOW_DAYS} days are {len(best_all)}.{notes}", counted[0]["id"], incidents=len(best_all))

    def pb2(c, ci, counted):
        p1 = [t for t in counted if t.get("priority") == "P1"]
        firm = [t for t in p1 if t.get("resolution") != NO_FAULT]
        if firm:
            t = firm[0]
            more = (f" {join(x['id'] for x in firm[1:])} {'is' if len(firm) == 2 else 'are'} also a P1."
                    if len(firm) > 1 else "")
            return m("IT-PB-2", "calls for a record", f"{t['id']} {t['title']}, opened on {long_time(t['opened_at'])}, "
                                                      f"is a P1 incident.{more}", t["id"])
        if p1:
            t = p1[0]
            return m("IT-PB-2", "rules silent",
                     f"{t['id']} {t['title']} is a P1 incident, resolved with no fault found. The rules say one P1 "
                     "incident calls for a problem record, and say nothing of one resolved with no fault found.", t["id"])
        if not counted:
            return m("IT-PB-2", "nothing called for", f"No incident on {ci_words(ci)} is among the tickets found.", c["id"])
        each = join(f"{t['id']} is {t['priority']}" for t in counted)
        return m("IT-PB-2", "nothing called for", f"No incident on {ci_words(ci)} is a P1: {each}.", c["id"])

    def pb3(c, ci, counted):
        records = sorted((p for p in d().get("sd_problems", {}).values() if p.get("configuration_item_id") == ci),
                         key=lambda p: (p["opened_at"], p["id"]))
        open_ = [p for p in records if str(p.get("status", "")).startswith("open")]
        if open_:
            p = open_[0]
            new = [t["id"] for t in counted if t["id"] not in p.get("incident_ids", [])]
            held = f"{p['id']} {p['title']} has been open on {ci_words(ci)} since {long_date(p['opened_at'])}"
            if new:
                return m("IT-PB-3", "add to the open record",
                         f"{held}, and holds {join(p.get('incident_ids', []))}. {join(new)} "
                         f"{'is' if len(new) == 1 else 'are'} not on it.", p["id"], problem_id=p["id"])
            return m("IT-PB-3", "nothing called for", f"{held}, and holds every incident found.", p["id"],
                     problem_id=p["id"])
        if records:
            p = records[-1]
            return m("IT-PB-3", "nothing called for",
                     f"{p['id']} {p['title']}, on {ci_words(ci)}, was closed on {long_date(p['closed_at'])}; no problem "
                     "record is open on the item.", p["id"])
        return m("IT-PB-3", "nothing called for", f"No problem record is open on {ci_words(ci)}.", c["id"])

    def pb4(c, ci, counted):
        made = sorted((x for x in changes(d()).values() if x.get("made") and ci in x.get("configuration_items", [])),
                      key=lambda x: (x["made"]["ended"], x["id"]))
        found, near = [], []
        for x in made:
            end = x["made"]["ended"]
            after = sorted((t for t in counted if t["opened_at"] >= end), key=opened)
            if not after:
                continue
            gap = minutes_between(end, after[0]["opened_at"])
            hits = [t for t in after if minutes_between(end, t["opened_at"]) <= CHANGE_HOURS * 60]
            if hits:
                found.append((x, hits[0], minutes_between(end, hits[0]["opened_at"])))
            elif gap <= WINDOW_DAYS * 1440:
                near.append((x, after[0], gap))

        def said(x, t, gap, tail):
            return (f"{x['id']} {x['title']}, on {ci}, ended on {long_time(x['made']['ended'])}, "
                    f"{'exactly 3 days' if gap == CHANGE_HOURS * 60 else gap_words(gap)} before {t['id']} began, {tail}.")

        outside = "".join(" " + said(x, t, gap, "outside the 3 days") for x, t, gap in near)
        if found:
            text = " ".join(said(x, t, gap, "which is within the 3 days" if gap == CHANGE_HOURS * 60
                                 else "within the 3 days") for x, t, gap in found)
            return m("IT-PB-4", "change to name", f"{text}{outside}", found[0][0]["id"],
                     changes=[x["id"] for x, _, _ in found])
        if not counted:
            return m("IT-PB-4", "nothing called for", f"No incident on {ci_words(ci)} is among the tickets found.", c["id"])
        return m("IT-PB-4", "nothing called for",
                 f"No change on {ci_words(ci)} ended in the 3 days before one of its incidents began.{outside}", c["id"])

    def whole(c: dict) -> dict:
        held = tickets(d())
        ci = c["configuration_item_id"]
        found = sorted((held[i] for i in c["ticket_ids"] if i in held), key=opened)
        missing = [i for i in c["ticket_ids"] if i not in held]
        counted = [t for t in found if t.get("kind") == "incident" and not t.get("duplicate_of")]
        measures = [pb1(c, ci, found, counted), pb2(c, ci, counted), pb3(c, ci, counted), pb4(c, ci, counted)]
        service = d().get("sd_services", {}).get(item(ci).get("service_id"))
        facts = [("configuration item", ci_words(ci) if item(ci) else f"{ci}, which the configuration database does not "
                                                                          "hold"),
                 ("service", f"{service['id']} {service['name']}, tier {service['tier']}" if service else "none held"),
                 ("flagged by the trend scan", long_time(c["flagged_at"])), ("tickets found", str(len(found))),
                 ("incidents counted", str(len(counted))), ("status", c["status"])]
        if missing:
            facts.append(("tickets no longer held", join(missing)))
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system opens, changes and links nothing: the problem manager decides.")}

    @reg(app, "get", "/problem-candidates/rules", "get_problem_rules", "Get the problem rules",
         "Read the problem rules IT-PB-1 to IT-PB-4, each with its id, title and words and the clause of the IT policy it "
         "comes from, with the days within which incidents are counted, the hours before an incident in which a change "
         "is named, and the days the trend scan looks back. It judges no candidate.")
    def get_problem_rules():
        return listing(list(d().get("sd_problem_rules", {}).values()), window_days=WINDOW_DAYS,
                       change_hours=CHANGE_HOURS, scan_days=SCAN_DAYS, sentence="The problem rules are IT-PB-1 to IT-PB-4.")

    pid_p = Path(..., description="The problem candidate's id, for example PBC-4401.")

    @reg(app, "get", "/problem-candidates/{problem_candidate_id}/review", "get_problem_candidate_review",
         "Get one problem candidate with every problem rule measured",
         "Read one problem candidate whole, in one call, with each of IT-PB-1 to IT-PB-4 measured. First the candidate as "
         "flagged: the configuration item, when the trend scan flagged it and the tickets it listed. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (configuration item, service, "
         "flagged by the trend scan, tickets found, incidents counted, status); and measures, one for each rule with a "
         "standing in the words of the marks (calls for a record, add to the open record, change to name, nothing called "
         "for, rules silent), a sentence, a source and the facts. Incidents that began exactly 30 days apart are within "
         "30 days; a change whose work ended exactly 3 days before an incident is within the 3 days; a request is not an "
         "incident, and a duplicate is counted once. The read opens nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_problem_candidate_review(problem_candidate_id: str = pid_p):
        return whole(candidate_or_404(problem_candidate_id))

    draft_operations(app, st, path="/problem-candidates/{problem_candidate_id}/problem-record-proposals",
                     id_name="problem_candidate_id", id_example="PBC-4401", record_or_404=candidate_or_404,
                     field="problem_proposal_drafts", label="problem_record_proposals", what="problem record proposal",
                     list_op="list_problem_record_proposals", save_op="save_problem_record_proposal",
                     for_whom="problem manager", marks=MARKS, proposals=PROPOSALS, item_words="a problem rule",
                     model_name="ProblemRecordProposal",
                     unchanged="The candidate and its tickets are unchanged; no problem record is opened, changed or "
                               "closed, and no incident is added to one.")

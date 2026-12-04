"""Security incident register, the timeline part: the timeline rules SE-TL-1 to SE-TL-4 and the incidents. One read
lists every alert, event and case note in an incident's scope in time order, each alert with the technique of its
detection rule, and names the entries just outside the window. Nothing here closes an alert, contains a host or changes
a record.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_incidents_timeline import NEAR_MINUTES
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("alert", "alert with no technique", "event", "case note")
PROPOSALS = ("for the incident lead, tag a technique on each alert that has none, then accept the timeline as the "
             "incident's record",
             "for the incident lead, accept the timeline as the incident's record")
DRAFTS = {"timeline_drafts": "incident_timelines"}
KIND_ORDER = {"event": 0, "alert": 1, "case note": 2}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def incident_or_404(ident: str) -> dict:
        r = d().get("ir_incidents", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("incident", ident.strip().upper(),
                            "The security incident register holds no incident with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def account_words(account: str) -> str:
        return f"the account of {named(d(), account)}" if account.startswith("EMP-") else f"the service account {account}"

    def where(host, account) -> str:
        parts = ([f"on host {host}"] if host else []) + ([f"for {account_words(account)}"] if account else [])
        return (", " + " ".join(parts)) if parts else ""

    def scope_words(inc: dict) -> str:
        hosts = inc["hosts_in_scope"]
        host_part = (("the host " if len(hosts) == 1 else "the hosts ") + join(hosts)) if hosts else ""
        account_part = join(account_words(a) for a in inc["accounts_in_scope"]) if inc["accounts_in_scope"] else ""
        return ", and ".join(p for p in (host_part, account_part) if p)

    def found(inc: dict) -> list:
        hosts, accounts = set(inc["hosts_in_scope"]), set(inc["accounts_in_scope"])
        out = []
        for a in d().get("mo_alerts", {}).values():
            if a.get("host") in hosts or a.get("account") in accounts:
                out.append({"kind": "alert", "at": a["raised_at"], "record": a})
        for e in d().get("mo_events", {}).values():
            if e.get("host") in hosts or e.get("account") in accounts:
                out.append({"kind": "event", "at": e["at"], "record": e})
        for n in d().get("ir_case_notes", {}).values():
            if n["incident_id"] == inc["id"]:
                out.append({"kind": "case note", "at": n["at"], "record": n})
        return sorted(out, key=lambda x: (x["at"], KIND_ORDER[x["kind"]], x["record"]["id"]))

    def row(inc: dict, x: dict, sharing: list) -> dict:
        r, when = x["record"], long_time(x["at"])
        tail = ""
        if x["kind"] != "case note" and r.get("host") and r["host"] not in inc["hosts_in_scope"]:
            tail += f" It is in scope by its account; its host {r['host']} is not named in the incident."
        if x["at"] == inc["window_from"]:
            tail += " It is at the first minute of the window, which is inside it."
        if x["at"] == inc["window_to"]:
            tail += " It is at the last minute of the window, which is inside it."
        if sharing:
            tail += (f" It shares its minute with {join(sharing)}: at one minute, events come first, then alerts, then "
                     "case notes.")
        if x["kind"] == "alert":
            rule = d()["mo_detections"][r["rule_id"]]
            tech = d()["mo_techniques"].get(rule["technique_id"]) if rule["technique_id"] else None
            head = f"Alert {r['id']}, {when}{where(r.get('host'), r.get('account'))}: {r['summary']}"
            if tech:
                return measure(r["id"], f"{when}, {rule['name']}", "alert",
                               f"{head} Raised by {rule['id']} {rule['name']}, tagged {tech['id']} {tech['name']} "
                               f"({tech['stage']}).{tail}", f"{r['id']}; {rule['id']}; {tech['id']}",
                               at=x["at"], kind="alert", technique_id=tech["id"])
            return measure(r["id"], f"{when}, {rule['name']}", "alert with no technique",
                           f"{head} Raised by {rule['id']} {rule['name']}, a rule that carries no technique, so the "
                           f"alert has none.{tail}", f"{r['id']}; {rule['id']}", at=x["at"], kind="alert",
                           technique_id=None)
        if x["kind"] == "event":
            src = d()["mo_log_sources"][r["source_id"]]
            return measure(r["id"], f"{when}, {r['kind']} event", "event",
                           f"{r['kind'][0].upper()}{r['kind'][1:]} event {r['id']}, {when}"
                           f"{where(r.get('host'), r.get('account'))}, from the {src['name'].lower()} ({src['id']}): "
                           f"{r['summary']}{tail}", f"{r['id']}; {src['id']}", at=x["at"], kind=r["kind"])
        return measure(r["id"], f"{when}, case note", "case note",
                       f"Case note {r['id']}, {when}, by {named(d(), r['author_id'])}: {r['text']}{tail}",
                       f"{r['id']}; {inc['id']}", at=x["at"], kind="case note")

    def whole(inc: dict) -> dict:
        start, end = inc["window_from"], inc["window_to"]
        every = found(inc)
        inside = [x for x in every if start <= x["at"] <= end]
        by_minute: dict = {}
        for x in inside:
            by_minute.setdefault(x["at"], []).append(x["record"]["id"])
        measures = [row(inc, x, [i for i in by_minute[x["at"]] if i != x["record"]["id"]]) for x in inside]
        near = []
        for x in every:
            if x["at"] < start and minutes_between(x["at"], start) <= NEAR_MINUTES:
                near.append(f"{x['record']['id']} ({long_time(x['at'])}, "
                            f"{plural(minutes_between(x['at'], start), 'minute')} before the window)")
            elif x["at"] > end and minutes_between(end, x["at"]) <= NEAR_MINUTES:
                near.append(f"{x['record']['id']} ({long_time(x['at'])}, "
                            f"{plural(minutes_between(end, x['at']), 'minute')} after the window)")
        facts = [("incident", inc["title"]), ("incident lead", named(d(), inc["lead_id"])), ("status", inc["status"]),
                 ("window", f"{long_time(start)} to {long_time(end)}, the first and the last minute inside it"),
                 ("in scope", scope_words(inc)), ("entries listed", str(len(measures))),
                 ("left out near the window", join(near))]
        return {**received_only(inc, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system closes no alert and contains nothing: the incident lead decides.")}

    @reg(app, "get", "/timeline-rules", "get_timeline_rules", "Get the rules of the incident timeline",
         "Read the timeline rules SE-TL-1 to SE-TL-4 of the incident response standard, each with its id, title and "
         "words, and the minutes outside a window within which an entry is named as left out. It lists no entry.")
    def get_timeline_rules():
        return listing(list(d().get("ir_timeline_rules", {}).values()), near_minutes=NEAR_MINUTES,
                       sentence="The timeline rules are SE-TL-1 to SE-TL-4. Entries up to 60 minutes outside the "
                                "window are named as left out.")

    iid_p = Path(..., description="The incident's id, for example SEIN-7101.")

    @reg(app, "get", "/incidents/{incident_id}/timeline", "get_incident_timeline",
         "Get one incident with its timeline",
         "Read one incident whole, in one call, with its timeline worked out against the timeline rules. First the "
         "incident as held: its title, lead, status, severity, window and the hosts and accounts it names. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (incident, incident lead, status, "
         "window, in scope, entries listed, left out near the window); and measures, one for each alert, event and case "
         "note in scope inside the window, in time order, each with its record id, its time and what it is, a standing "
         "in the words of the marks (alert, alert with no technique, event, case note), a sentence with the host, the "
         "account, the detection rule and its technique or the log source, a source and the facts. The first and the "
         "last minute of the window are inside it. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_incident_timeline(incident_id: str = iid_p):
        return whole(incident_or_404(incident_id))

    draft_operations(app, st, path="/incidents/{incident_id}/timelines", id_name="incident_id",
                     id_example="SEIN-7101", record_or_404=incident_or_404, field="timeline_drafts",
                     label="incident_timelines", what="incident timeline", list_op="list_incident_timelines",
                     save_op="save_incident_timeline", for_whom="incident lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="an alert, event or case note", model_name="IncidentTimeline",
                     unchanged="The incident, its alerts, events and case notes are unchanged; no alert is closed and "
                               "nothing is contained.")

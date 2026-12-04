"""Operations, the alerts part: the alert rules IT-AL-1 to IT-AL-5, the monitoring alerts and the alert reports, one for
each night. One read groups the alerts of a report by configuration item and time and measures every group. Nothing here
opens an incident, silences an alert or acts on one.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_operations_alerts import GROUP_MINUTES, LONG_MINUTES
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("set aside", "add to the incident", "ticket suggested", "no ticket", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a group",
             "for the infrastructure lead, open the tickets suggested",
             "for the infrastructure lead, add the groups marked to their open incidents",
             "for the infrastructure lead, no ticket is called for")
DRAFTS = {"alert_digest_drafts": "alert_digests"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def report_or_404(ident: str) -> dict:
        r = d().get("op_alert_reports", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("alert report", ident.strip().upper(),
                            "The operations system holds no alert report with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def tickets() -> list:
        """Every service desk ticket, from every ticket set, in the order they were opened."""
        out = {}
        for k, v in sorted(d().items()):
            if (k == "sd_tickets" or k.startswith("sd_tickets_")) and isinstance(v, dict):
                out.update(v)
        return sorted(out.values(), key=lambda t: (t["opened_at"], t["id"]))

    def clock(iso: str) -> str:
        return iso[11:16]

    def groups_of(r: dict) -> list:
        """The alerts of a report as groups: on one configuration item, each begun within the minutes of the one
        before. The groups come in the order they began."""
        held = d().get("op_alerts", {})
        mine = sorted((held[i] for i in r.get("alert_ids", []) if i in held),
                      key=lambda a: (a["configuration_item_id"], a["began_at"], a["id"]))
        out: list = []
        for a in mine:
            last = out[-1] if out else None
            if (last and last[-1]["configuration_item_id"] == a["configuration_item_id"]
                    and minutes_between(last[-1]["began_at"], a["began_at"]) <= GROUP_MINUTES):
                last.append(a)
            else:
                out.append([a])
        return sorted(out, key=lambda g: (g[0]["began_at"], g[0]["id"]))

    def alert_words(a: dict, r: dict) -> str:
        if a.get("cleared_at"):
            lasted = minutes_between(a["began_at"], a["cleared_at"])
            span = f"from {clock(a['began_at'])} to {clock(a['cleared_at'])}, {plural(lasted, 'minute')}"
        else:
            span = f"from {clock(a['began_at'])}, still on when the period ended at {clock(r['to'])}"
        return f"{a['id']}, {a['severity']}, {a['what']}, {span}"

    def lead_of(g: list, r: dict, before: dict | None) -> str:
        """What the group holds: its alerts, why they are one group, and why it is not part of the group before."""
        text = "; ".join(alert_words(a, r) for a in g) + "."
        if len(g) > 1:
            exact = [(x, y) for x, y in zip(g, g[1:]) if minutes_between(x["began_at"], y["began_at"]) == GROUP_MINUTES]
            if exact:
                x, y = exact[0]
                text += (f" One group: {y['id']} began exactly {GROUP_MINUTES} minutes after {x['id']}, which is within "
                         f"the {GROUP_MINUTES}.")
            else:
                text += f" One group: each began within {GROUP_MINUTES} minutes of the one before."
        if before is not None:
            gap = minutes_between(before["began_at"], g[0]["began_at"])
            text += (f" A group of its own: {g[0]['id']} began {gap} minutes after {before['id']}, more than "
                     f"{GROUP_MINUTES}.")
        return text

    def suggested(g: list, ci: dict) -> dict:
        first = next((a for a in g if a["severity"] == "critical"), g[0])
        group = d().get("sd_support_groups", {}).get(ci.get("support_group_id"), {})
        category = next((c for c in d().get("sd_categories", {}).values() if c.get("service_id") == ci.get("service_id")),
                        None)
        return {"kind": "incident", "title": f"{first['what'][0].upper()}{first['what'][1:]} on {ci['id']} {ci['name']}",
                "configuration_item_id": ci["id"], "support_group_id": ci.get("support_group_id"),
                "support_group": group.get("name"), "category_id": category["id"] if category else None,
                "alert_ids": [a["id"] for a in g]}

    def group_measure(g: list, r: dict, before: dict | None) -> dict:
        first, ci_id = g[0], g[0]["configuration_item_id"]
        ci = d().get("sd_configuration_items", {}).get(ci_id)
        lead = lead_of(g, r, before)
        if ci is None:
            return measure(first["id"], ci_id, "rules silent",
                           f"{lead} {ci_id} is not in the configuration records. The rules read alerts by configuration "
                           "item, and say nothing of an alert on an item the records do not hold.", first["id"])
        title = f"{ci_id} {ci['name']}"
        note = ""
        for w in r.get("windows_held", []):
            window = d().get("op_windows", {}).get(w["window_id"], {})
            if ci.get("service_id") not in window.get("services", []):
                continue
            name = f"{w['window_id']} {window.get('name', '')}".strip()
            inside = all(w["from"] <= a["began_at"] < w["to"] for a in g)
            if inside and all(a.get("cleared_at") and a["cleared_at"] <= w["to"] for a in g):
                return measure(first["id"], title, "set aside",
                               f"{lead} It began inside {name}, held from {clock(w['from'])} to {clock(w['to'])}, and "
                               "cleared before the window ended.", w["window_id"], window_id=w["window_id"])
            if inside:
                note = f" It began inside {name} and had not cleared when the window ended at {clock(w['to'])}."
            elif first["began_at"] < w["from"] and (not first.get("cleared_at") or first["cleared_at"] > w["from"]):
                note = (f" {first['id']} began at {clock(first['began_at'])}, before {name} started at "
                        f"{clock(w['from'])}, so the window does not set it aside.")
        incident = next((t for t in tickets() if t.get("kind") == "incident" and t.get("configuration_item_id") == ci_id
                         and t["opened_at"] <= first["began_at"]
                         and (not t.get("resolved_at") or t["resolved_at"] > first["began_at"])), None)
        if incident:
            return measure(first["id"], title, "add to the incident",
                           f"{lead}{note} {incident['id']} {incident['title']} has been open on {ci_id} since "
                           f"{long_time(incident['opened_at'])}, so the group is added to it and no new ticket is "
                           "suggested.", incident["id"], incident_id=incident["id"])
        critical = [a for a in g if a["severity"] == "critical"]
        still_on = [a for a in g if not a.get("cleared_at")]
        long_ones = [a for a in g if a.get("cleared_at")
                     and minutes_between(a["began_at"], a["cleared_at"]) >= LONG_MINUTES]
        why = None
        if critical:
            why = f"{critical[0]['id']} is critical, and a critical alert calls for a ticket"
        elif still_on:
            why = f"{still_on[0]['id']} was still on when the period ended"
        elif long_ones:
            lasted = minutes_between(long_ones[0]["began_at"], long_ones[0]["cleared_at"])
            why = (f"{long_ones[0]['id']} lasted exactly {LONG_MINUTES} minutes, which counts" if lasted == LONG_MINUTES
                   else f"{long_ones[0]['id']} lasted {lasted} minutes, {LONG_MINUTES} or longer")
        if why:
            ticket = suggested(g, ci)
            return measure(first["id"], title, "ticket suggested",
                           f"{lead}{note} {why[0].upper()}{why[1:]}. Suggested ticket: an incident for "
                           f"{ticket['support_group_id']} {ticket['support_group']}, {ticket['title']}.", first["id"],
                           suggested_ticket=ticket)
        longest = max(minutes_between(a["began_at"], a["cleared_at"]) for a in g)
        what = "A warning" if len(g) == 1 else "Warnings"
        return measure(first["id"], title, "no ticket",
                       f"{lead}{note} {what} that cleared, the longest after {plural(longest, 'minute')}, fewer than "
                       f"{LONG_MINUTES}: no ticket is called for.", first["id"])

    def whole(r: dict) -> dict:
        measures, last_on = [], {}
        for g in groups_of(r):
            ci_id = g[0]["configuration_item_id"]
            measures.append(group_measure(g, r, last_on.get(ci_id)))
            last_on[ci_id] = g[-1]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        windows = []
        for w in r.get("windows_held", []):
            name = d().get("op_windows", {}).get(w["window_id"], {}).get("name", "")
            windows.append(f"{w['window_id']} {name}, {clock(w['from'])} to {clock(w['to'])}".replace(" ,", ","))
        facts = [("period", f"from {long_time(r['from'])} to {long_time(r['to'])}"),
                 ("alerts", str(len(r.get("alert_ids", [])))), ("groups", str(len(measures))),
                 ("tickets suggested", str(count["ticket suggested"])),
                 ("to add to an open incident", str(count["add to the incident"])),
                 ("set aside", str(count["set aside"])), ("no ticket", str(count["no ticket"])),
                 ("windows held", "; ".join(windows) if windows else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            suggested_tickets=[m["facts"]["suggested_ticket"] for m in measures if m["standing"] == "ticket suggested"],
            decision_note="The system opens no incident and acts on no alert: the infrastructure lead decides.")}

    @reg(app, "get", "/alerts/rules", "get_alert_rules", "Get the alert rules",
         "Read the alert rules IT-AL-1 to IT-AL-5, each with its id, title and words and the clause of the IT policy it "
         "comes from, the minutes within which alerts on one item are one group and the minutes from which a warning "
         "calls for a ticket. It judges no alert.")
    def get_alert_rules():
        return listing(list(d().get("op_alert_rules", {}).values()), group_minutes=GROUP_MINUTES,
                       long_minutes=LONG_MINUTES, sentence="The alert rules are IT-AL-1 to IT-AL-5.")

    @reg(app, "get", "/alerts", "list_alerts", "List the monitoring alerts",
         "List the monitoring alerts on file: id, configuration_item_id, severity, what monitoring saw, when the alert "
         "began and when it cleared, or none where it is still on. No filter. It reads only and judges none.")
    def list_alerts():
        items = list(d().get("op_alerts", {}).values())
        return listing(items, sentence=f"{len(items)} monitoring alerts are on file.")

    rid_p = Path(..., description="The alert report's id, for example ALR-8501.")

    @reg(app, "get", "/alert-reports/{alert_report_id}/review", "get_alert_report_review",
         "Get one alert report with its alerts grouped and every group measured",
         "Read one alert report whole, in one call, with its alerts grouped and each group measured. First the report as "
         "written: the period, the ids of the alerts that began in it and the maintenance windows held in it. Then, "
         "under added_by_the_company: the day of the review; the facts the reply opens with (period, alerts, groups, "
         "tickets suggested, to add to an open incident, set aside, no ticket, windows held, status); the suggested "
         "tickets; and measures, one for each group in the order the groups began, with the configuration item, a "
         "standing in the words of the marks (set aside, add to the incident, ticket suggested, no ticket, rules silent), "
         "a sentence and a source. Alerts on one configuration item are one group where each began within 30 minutes of "
         "the one before, exactly 30 included. A group that began inside a maintenance window of its item's service and "
         "cleared before the window ended is set aside. A warning that lasted exactly 30 minutes calls for a ticket. The "
         "read opens nothing. An id the system does not hold answers 404 with the id written out.")
    def get_alert_report_review(alert_report_id: str = rid_p):
        return whole(report_or_404(alert_report_id))

    draft_operations(app, st, path="/alert-reports/{alert_report_id}/digests", id_name="alert_report_id",
                     id_example="ALR-8501", record_or_404=report_or_404, field="alert_digest_drafts",
                     label="alert_digests", what="alert digest", list_op="list_alert_digests",
                     save_op="save_alert_digest", for_whom="infrastructure lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a group of alerts", model_name="AlertDigest",
                     unchanged="The report, the alerts and the tickets are unchanged; no incident is opened, no alert is "
                               "silenced or acted on and no one is told.")

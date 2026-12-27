"""Service desk, the change part: the change rules IT-CK-1 to IT-CK-5, the change freezes, the risk matrix and the change
requests. One read measures every rule for one change. Nothing here approves, schedules or makes a change.
"""

from datetime import datetime, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_register import named
from ..seed_servicedesk_changes import CHANGE_MANAGER, IT_MANAGER, MATRIX, STEPS
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("met", "not met", "missing", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the change manager, not ready while a rule is not met",
             "for the change manager, an approval is missing",
             "for the change manager, every rule met")
DRAFTS = {"risk_check_drafts": "change_risk_checks"}


def _sets(d: dict, prefix: str) -> list[dict]:
    return [v for k, v in sorted(d.items()) if (k == prefix or k.startswith(prefix + "_")) and isinstance(v, dict)]


def changes(d: dict) -> dict:
    out = {}
    for records in _sets(d, "sd_changes"):
        out.update(records)
    return out


def change_of(d: dict, change_id) -> dict | None:
    return changes(d).get(str(change_id or "").strip().upper())


def periods_of(window: dict) -> list[tuple[datetime, datetime]]:
    """Every period of a maintenance window on its dates on file, as start and end times."""
    out = []
    for day in window["next_dates"]:
        for part in window["hours"].split(" and "):
            first, _, rest = part.partition(" to ")
            last = rest.split(" ")[0]
            start = datetime.fromisoformat(f"{day}T{first}")
            end = datetime.fromisoformat(f"{day}T{last}")
            if end <= start:
                end += timedelta(days=1)
            out.append((start, end))
    return out


def services_of(d: dict, change: dict) -> list[dict]:
    items = d.get("sd_configuration_items", {})
    seen = []
    for ci in change["configuration_items"]:
        sid = (items.get(ci) or {}).get("service_id")
        if sid and sid not in [s["id"] for s in seen]:
            seen.append(d["sd_services"][sid])
    return seen


def matrix_risk(d: dict, change: dict) -> tuple[str, str]:
    """The risk the matrix gives the change, with the reason in words."""
    best, why = "low", ""
    for s in services_of(d, change):
        risk = MATRIX[(s["tier"], bool(change["service_stops"]))]
        if STEPS.index(risk) >= STEPS.index(best):
            best = risk
            why = (f"{s['id']} {s['name']} is a tier {s['tier']} service and the change "
                   f"{'stops it' if change['service_stops'] else 'stops nothing'}")
    if not change.get("back_out"):
        stepped = STEPS[min(STEPS.index(best) + 1, len(STEPS) - 1)]
        why += f", which gives {best}, and with no way back out it is one step higher"
        best = stepped
    return best, why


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
        return measure(rid, d()["sd_change_rules"][rid]["title"], standing, sentence, source, **facts)

    def ci_words(ci: str) -> str:
        item = d().get("sd_configuration_items", {}).get(ci)
        return f"{ci} {item['name']}" if item else ci

    def planned_words(c: dict) -> str:
        if c["planned_start"][:10] == c["planned_end"][:10]:
            return f"on {long_date(c['planned_start'])} from {c['planned_start'][11:16]} to {c['planned_end'][11:16]}"
        return f"from {long_time(c['planned_start'])} to {long_time(c['planned_end'])}"

    def ck1(c):
        risk, why = matrix_risk(d(), c)
        given = c.get("risk_as_given")
        if given not in STEPS:
            return m("IT-CK-1", "not met", f"{c['id']} is given no risk of low, medium or high, and the risk matrix gives "
                                           f"{risk}: {why}.", c["id"], matrix=risk)
        gap = STEPS.index(risk) - STEPS.index(given)
        if gap <= 0:
            how = "as the risk matrix gives" if gap == 0 else f"above the {risk} the risk matrix gives, which keeps to it"
            return m("IT-CK-1", "met", f"{c['id']} is given {given} risk, {how}: {why}.", c["id"], matrix=risk)
        steps = "one step" if gap == 1 else "two steps"
        return m("IT-CK-1", "not met", f"{c['id']} is given {given} risk, {steps} below the {risk} the risk matrix gives: "
                                       f"{why}.", c["id"], matrix=risk)

    def ck2(c):
        start, end = datetime.fromisoformat(c["planned_start"]), datetime.fromisoformat(c["planned_end"])
        windows = list(d().get("op_windows", {}).values())
        for s in services_of(d(), c):
            mine = [w for w in windows if s["id"] in w["services"]]
            if not mine:
                return m("IT-CK-2", "rules silent", f"{s['id']} {s['name']} has no maintenance window on file. The rules "
                                                    "say work is done inside a window of its service, and say nothing of a "
                                                    "service that has none.", s["id"])
        found = []
        for s in services_of(d(), c):
            fits = [(w, a, b) for w in windows if s["id"] in w["services"] for a, b in periods_of(w)
                    if a <= start and end <= b]
            if not fits:
                near = [(w, a, b) for w in windows if s["id"] in w["services"] for a, b in periods_of(w)
                        if a.date() == start.date() or b.date() == end.date()]
                if near:
                    w, a, b = near[0]
                    if end > b:
                        late = minutes_between(b.isoformat(timespec="minutes"), c["planned_end"])
                        return m("IT-CK-2", "not met", f"{c['id']} is planned {planned_words(c)}, and {w['id']} {w['name']} "
                                                       f"closes at {b.strftime('%H:%M')} that day: the work ends "
                                                       f"{plural(late, 'minute')} after the window.", w["id"],
                                 minutes_after=late)
                    early = minutes_between(c["planned_start"], a.isoformat(timespec="minutes"))
                    return m("IT-CK-2", "not met", f"{c['id']} is planned {planned_words(c)}, and {w['id']} {w['name']} "
                                                   f"opens at {a.strftime('%H:%M')} that day: the work starts "
                                                   f"{plural(early, 'minute')} before the window.", w["id"],
                             minutes_before=early)
                dates = join(long_date(x) for w in windows if s["id"] in w["services"] for x in w["next_dates"])
                return m("IT-CK-2", "not met", f"{c['id']} is planned {planned_words(c)}, and no maintenance window of "
                                               f"{s['id']} {s['name']} falls on that day. Its windows on file fall on "
                                               f"{dates}.", s["id"])
            found.append((s, fits[0]))
        s, (w, a, b) = found[0]
        exact = " The work ends exactly at the window's end, which keeps to it." if end == b else ""
        return m("IT-CK-2", "met", f"{c['id']} is planned {planned_words(c)}, inside {w['id']} {w['name']}, "
                                   f"{a.strftime('%H:%M')} to {b.strftime('%H:%M')} that day.{exact}", w["id"])

    def ck3(c):
        start, end = c["planned_start"][:10], c["planned_end"][:10]
        services = services_of(d(), c)
        for f in d().get("sd_change_freezes", {}).values():
            hit = [s for s in services if s["id"] in f["services"]]
            if hit and f["starts"] <= end and start <= f["ends"]:
                if c["kind"] == "emergency" and any(x["by"] == IT_MANAGER for x in c.get("approvals", [])):
                    return m("IT-CK-3", "met", f"{c['id']} is planned inside {f['id']} {f['name']}, and it is an "
                                               f"emergency change approved by the IT manager, {named(d(), IT_MANAGER)}.",
                             f["id"])
                return m("IT-CK-3", "not met", f"{c['id']} is planned on {long_date(start)}, inside {f['id']} {f['name']} "
                                               f"({long_date(f['starts'])} to {long_date(f['ends'])}) of "
                                               f"{join(s['id'] + ' ' + s['name'] for s in hit)}, and it is a {c['kind']} "
                                               "change, not an emergency change approved by the IT manager.", f["id"])
        return m("IT-CK-3", "met", f"No change freeze covers {join(s['id'] + ' ' + s['name'] for s in services)} on "
                                   f"{long_date(start)}.", c["id"])

    def ck4(c):
        start, end = c["planned_start"], c["planned_end"]
        for other in sorted(changes(d()).values(), key=lambda x: x["id"]):
            if other["id"] == c["id"]:
                continue
            shared = [ci for ci in c["configuration_items"] if ci in other["configuration_items"]]
            if shared and other["planned_start"] < end and start < other["planned_end"]:
                return m("IT-CK-4", "not met", f"{other['id']} {other['title']} works on {join(ci_words(x) for x in shared)} "
                                               f"{planned_words(other)}, at the same time as {c['id']}, planned "
                                               f"{planned_words(c)}.", other["id"])
        return m("IT-CK-4", "met", f"No other change works on {join(ci_words(x) for x in c['configuration_items'])} "
                                   f"while {c['id']} is planned, {planned_words(c)}.", c["id"])

    def ck5(c):
        risk, _ = matrix_risk(d(), c)
        needed = "change board" if risk == "high" else "change manager"
        approvals = c.get("approvals", [])
        x = next((x for x in approvals if x["as"] == needed), None)
        if x:
            who = (f"the change board, chaired by {named(d(), x['by'])}," if needed == "change board"
                   else f"the change manager, {named(d(), x['by'])},")
            if x.get("in_place_of"):  # the IT manager decides on a change of the change manager's own
                chair = "the change board, chaired by " if needed == "change board" else ""
                who = f"{chair}{named(d(), x['by'])}, in place of the change manager,"
            return m("IT-CK-5", "met", f"{c['id']} is {risk} risk by the matrix, so the {needed} approves, and {who} "
                                       f"approved on {long_time(x['at'])}.", c["id"])
        held = (" " + "; ".join(f"The {y['as']}'s approval of {long_date(y['at'])} does not stand for it." for y in approvals)
                if approvals else "")
        return m("IT-CK-5", "missing", f"{c['id']} is {risk} risk by the matrix, so the {needed} approves, and no "
                                       f"approval of the {needed} is on {c['id']}.{held}", c["id"])

    def approvals_words(c: dict) -> str:
        items = [f"{x['as']}: {named(d(), x['by'])}, on {long_time(x['at'])}" for x in c.get("approvals", [])]
        return "; ".join(items) if items else "none yet"

    def whole(c: dict) -> dict:
        measures = [ck1(c), ck2(c), ck3(c), ck4(c), ck5(c)]
        risk, _ = matrix_risk(d(), c)
        items = d().get("sd_configuration_items", {})
        works_on = "; ".join(f"{ci_words(ci)}, of {s['id']} {s['name']}, a tier {s['tier']} service"
                             if s else f"{ci}, which the configuration database does not hold"
                             for ci in c["configuration_items"]
                             for s in [d()["sd_services"].get((items.get(ci) or {}).get("service_id"))]) or "none named"
        facts = [("change", f"{c['id']} {c['title']}"), ("works on", works_on), ("planned", planned_words(c)),
                 ("service stops", f"yes, for about {plural(c['outage_minutes'], 'minute')}" if c["service_stops"]
                  else "no"),
                 ("way back out", f"yes, in about {plural(c['back_out_minutes'], 'minute')}"
                  if c.get("back_out") and c.get("back_out_minutes") else "yes, minutes not given" if c.get("back_out")
                  else "none"),
                 ("risk as given", c.get("risk_as_given") or "none given"), ("risk by the matrix", risk),
                 ("implementer", named(d(), c["implementer_id"]) if c.get("implementer_id") else "none named"),
                 ("approvals so far", approvals_words(c)),
                 ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            services=[{"id": s["id"], "name": s["name"], "tier": s["tier"]} for s in services_of(d(), c)],
            risk_by_the_matrix=risk,
            decision_note="The system approves nothing and schedules nothing: the change manager decides.")}

    @reg(app, "get", "/changes/rules", "get_change_rules", "Get the change rules",
         "Read the change rules IT-CK-1 to IT-CK-5, each with its id, title and words and the clause of the IT policy it "
         "comes from, the risk matrix, and the change freezes with their dates and services. It judges no change.")
    def get_change_rules():
        return listing(list(d().get("sd_change_rules", {}).values()),
                       risk_matrix=d().get("sd_change_risk_matrix", {}),
                       change_freezes=list(d().get("sd_change_freezes", {}).values()),
                       change_manager=CHANGE_MANAGER, sentence="The change rules are IT-CK-1 to IT-CK-5.")

    cid_p = Path(..., description="The change request's id, for example CHG-7001.")

    @reg(app, "get", "/changes/{change_id}/risk-review", "get_change_risk_review",
         "Get one change request with every change rule measured",
         "Read one change request whole, in one call, with each of IT-CK-1 to IT-CK-5 measured. First the change as "
         "requested: its title, the configuration items it works on, its kind, the risk given to it, the planned start and "
         "end, whether the service stops and for how long, how it is backed out and in how long, the implementer, who "
         "asked, the approvals so far, its description and its status. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (change, works on, planned, service stops, way back out, risk as given, "
         "risk by the matrix, implementer, approvals so far, status); the services with their tiers; the risk the matrix "
         "gives; and measures, one for each rule with a standing in the words of the marks (met, not met, missing, rules "
         "silent), a sentence, a source and the facts. Work that ends exactly at the end of a window keeps to it. The read "
         "approves nothing. An id the system does not hold answers 404 with the id written out.")
    def get_change_risk_review(change_id: str = cid_p):
        return whole(change_or_404(change_id))

    draft_operations(app, st, path="/changes/{change_id}/risk-checks", id_name="change_id", id_example="CHG-7001",
                     record_or_404=change_or_404, field="risk_check_drafts", label="change_risk_checks",
                     what="change risk check", list_op="list_change_risk_checks", save_op="save_change_risk_check",
                     for_whom="change manager", marks=MARKS, proposals=PROPOSALS, item_words="a change rule",
                     model_name="ChangeRiskCheck",
                     unchanged="The change request is unchanged; nothing is approved, scheduled or made.")

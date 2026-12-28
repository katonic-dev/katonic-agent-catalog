"""Internal audit, the plan part: the plan rules RX-AP-1 to RX-AP-5, the audit universe, the prior audits, the links
between areas and risks, and the plan drafts. One read gives the whole draft plan: one line for each area of the scope,
in or out of the plan with the reason, from its cycle, the incidents logged against its risks since its last audit and
its open findings; and as facts the audit days of the areas in, set against the days available. Nothing here approves
the plan.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_audit_plan import CYCLE_YEARS
from ..seed_common import long_date
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("risk event", "open findings", "cycle due", "out of cycle")
PROPOSALS = ("for the chief audit executive, an area has an incident since its last audit: set its scope, and approve or "
             "change the plan before it goes to the audit committee",
             "for the chief audit executive, an area has findings still open: set the follow-up, and approve or change "
             "the plan before it goes to the audit committee",
             "for the chief audit executive, areas are due by their cycle: approve or change the plan before it goes to "
             "the audit committee",
             "for the chief audit executive, no area of the scope is due: confirm the plan leaves them out")
DRAFTS = {"plan_preparations": "internal_audit_plans"}


def years_on(iso: str, years: int) -> str:
    day = date.fromisoformat(iso)
    try:
        return day.replace(year=day.year + years).isoformat()
    except ValueError:
        return day.replace(year=day.year + years, day=28).isoformat()


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def plan_or_404(ident: str) -> dict:
        r = d().get("au_plan_drafts", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("plan draft", ident.strip().upper(),
                            "The internal audit system holds no plan draft with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def one(p: dict, area_id: str) -> tuple[dict, int]:
        area = d()["au_areas"][area_id]
        u = next(x for x in d()["au_universe"].values() if x["area_id"] == area_id)
        last = max((a for a in d()["au_prior_audits"].values() if a["area_id"] == area_id),
                   key=lambda a: a["completed_on"], default=None)
        year_end = f"{p['plan_year']}-12-31"
        head = f"{area['name']}, rated {u['rating']}, {plural(u['audit_days'], 'audit day')}."
        if last:
            due = years_on(last["completed_on"], CYCLE_YEARS[u["rating"]])
            cycle = (f" Last audited on {long_date(last['completed_on'])}, {last['opinion']}; next audit due on "
                     f"{long_date(due)} (RX-AP-1).")
            due_now = due <= year_end
        else:
            cycle, due_now = " Never audited, so due (RX-AP-1).", True
        since = last["completed_on"] if last else "0000-00-00"
        risks = {k["risk_id"] for k in d()["au_area_risks"].values() if k["area_id"] == area_id}
        events = sorted((i for i in d()["rk_incidents"].values() if i["risk_id"] in risks and i["logged_on"] > since),
                        key=lambda i: i["logged_on"])
        found = sorted((f for f in d()["au_findings"].values()
                        if f["area_id"] == area_id and not f.get("closed_on")), key=lambda f: f["id"])
        text = head + cycle
        if events:
            text += " Incidents since the last audit: " + "; ".join(
                f"{i['id']} {i['title']}, logged on {long_date(i['logged_on'])} against {i['risk_id']}"
                for i in events) + " (RX-AP-2)."
        if found:
            text += " Findings still open: " + "; ".join(f"{f['id']} {f['title']}" for f in found) + " (RX-AP-3)."
        if events:
            mark = "risk event"
        elif found:
            mark = "open findings"
        elif due_now:
            mark = "cycle due"
        else:
            mark = "out of cycle"
            text += f" Out of the plan; next audit due in {due[:4]} (RX-AP-4)."
        if mark != "out of cycle":
            text += f" In the plan for {p['plan_year']}."
        return measure(area_id, area["name"], mark, text, u["id"], rating=u["rating"],
                       incidents=[i["id"] for i in events], findings=[f["id"] for f in found]), \
            (u["audit_days"] if mark != "out of cycle" else 0)

    def whole(p: dict) -> dict:
        measures, days = [], 0
        for a in p["area_ids"]:
            m, n = one(p, a)
            measures.append(m)
            days += n
        inside = [m["item"] for m in measures if m["standing"] != "out of cycle"]
        out = [m["item"] for m in measures if m["standing"] == "out of cycle"]
        gap = p["days_available"] - days
        facts = [("plan draft", f"{p['id']} {p['title']}"), ("plan year", str(p["plan_year"])),
                 ("areas in the scope", str(len(measures))), ("in the plan", join(inside) if inside else "none"),
                 ("out of the plan", join(out) if out else "none"),
                 ("audit days of the areas in the plan (RX-AP-5)",
                  f"{days} of {p['days_available']} available, "
                  + (f"over by {-gap}" if gap < 0 else f"{gap} to spare" if gap else "exactly the days available")),
                 ("status", p["status"])]
        return {**received_only(p, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system approves no plan: the chief audit executive proposes it and the audit committee "
                          "approves it.")}

    @reg(app, "get", "/plan/rules", "get_plan_rules", "Get the audit plan rules",
         "Read the audit plan rules RX-AP-1 to RX-AP-5, each with its id, title and words: the cycle by rating, risk "
         "events since the last audit, open findings, areas out of cycle, and that the audit committee approves. It "
         "approves nothing.")
    def get_plan_rules():
        return listing(list(d().get("au_plan_rules", {}).values()), sentence="The audit plan rules are RX-AP-1 to RX-AP-5.")

    @reg(app, "get", "/audit-universe", "list_audit_universe", "List the audit universe",
         "List the audit universe: one entry for each auditable area, with id, area_id, rating (high, medium or low) and "
         "audit_days. No filter. It reads only.")
    def list_audit_universe():
        items = list(d().get("au_universe", {}).values())
        return listing(items, sentence=f"The audit universe holds {plural(len(items), 'area')}.")

    @reg(app, "get", "/prior-audits", "list_prior_audits", "List the prior audits",
         "List the prior audits: id, area_id, completed_on and opinion. No filter. It reads only.")
    def list_prior_audits():
        items = list(d().get("au_prior_audits", {}).values())
        return listing(items, sentence=f"The internal audit system holds {plural(len(items), 'prior audit')}.")

    pid_p = Path(..., description="The plan draft's id, for example RXIP-9701.")

    @reg(app, "get", "/plan-drafts/{plan_draft_id}/review", "get_plan_draft_review",
         "Get one plan draft with every area of its scope measured",
         "Read one plan draft whole, in one call, with every area of its scope measured. First the draft as opened: "
         "the title, the plan year, the areas of the scope and the audit days available. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (plan draft, plan year, areas in "
         "the scope, in the plan, out of the plan, the audit days of the areas in the plan against the days available, "
         "status); and measures, one for each area, each with a standing in the words of the marks (risk event, open "
         "findings, cycle due, out of cycle), a sentence with the rating, the last audit and the next due date, the "
         "incidents logged against the area's risks since the last audit and the findings still open, and a source. "
         "The read approves nothing. An id the system does not hold answers 404 with the id written out.")
    def get_plan_draft_review(plan_draft_id: str = pid_p):
        return whole(plan_or_404(plan_draft_id))

    draft_operations(app, st, path="/plan-drafts/{plan_draft_id}/plans", id_name="plan_draft_id",
                     id_example="RXIP-9701", record_or_404=plan_or_404, field="plan_preparations",
                     label="internal_audit_plans", what="internal audit plan", list_op="list_internal_audit_plans",
                     save_op="save_internal_audit_plan", for_whom="chief audit executive", marks=MARKS,
                     proposals=PROPOSALS, item_words="an area of the scope", model_name="InternalAuditPlan",
                     unchanged="The audit universe, the prior audits and the findings are unchanged; no plan is "
                               "approved.")

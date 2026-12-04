"""Security incident register, the severity part: the severity criteria SE-SC-1 to SE-SC-6 and the facts of each
incident. One read measures each criterion on an incident's facts, met, not met or unknown, and proposes the severity of
the highest level with a criterion met. Nothing here sets an incident's severity.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_incidents import SET as LEVELS
from ..seed_incidents_severity import MANY_PEOPLE
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("unknown", "met", "not met", "proposed")
PROPOSALS = ("for the incident lead, find out the facts marked unknown, then set the "
             "severity",
             "for the incident lead, set the severity as proposed or change it")
DRAFTS = {"severity_drafts": "severity_proposals"}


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
                            "The incident register holds no incident with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def facts_of(inc: dict) -> dict | None:
        return next((f for f in d().get("ir_incident_facts", {}).values() if f["incident_id"] == inc["id"]), None)

    def judged(rule: str, f: dict | None) -> tuple[str, str]:
        """The standing of one criterion on the facts, and the words that say why."""
        if f is None:
            return "unknown", "the incident has no facts on record"
        if rule == "SE-SC-1":
            v = f["core_system_down"]
            if v is None:
                return "unknown", "whether a core system is down is not yet known"
            return ("met", "a core system is down") if v else ("not met", "no core system is down")
        if rule == "SE-SC-2":
            n = f["people_data_left"]
            if n is None:
                return "unknown", "how many people's data has left the company is not yet known"
            if n >= MANY_PEOPLE:
                edge = f", exactly the {MANY_PEOPLE} that count" if n == MANY_PEOPLE else ""
                return "met", f"data of {n} people has left the company{edge}"
            return "not met", f"data of {n} people is known to have left the company, fewer than {MANY_PEOPLE}"
        if rule == "SE-SC-3":
            systems, sites = f["business_systems_affected"], f["sites_affected"]
            if sites is None:
                return "unknown", "how many sites are affected is not yet known"
            if sites or systems:
                parts = ([f"{sites} site{'s' if sites != 1 else ''}"] if sites else []) + \
                        ([f"the business system{'s' if len(systems) != 1 else ''} {join(systems)}"] if systems else [])
                return "met", f"{join(parts)} affected"
            return "not met", "no site and no business system is affected"
        if rule == "SE-SC-4":
            n = f["people_data_exposed"]
            if n is None:
                return "unknown", "how many people's data is exposed is not yet known"
            if 1 <= n < MANY_PEOPLE:
                return "met", f"data of {n} people is exposed"
            if n >= MANY_PEOPLE:
                return "not met", f"data of {n} people is exposed, which is above this level's 1 to 99"
            return "not met", "no person's data is exposed"
        if rule == "SE-SC-5":
            hosts, accounts = f["hosts_affected"], f["accounts_affected"]
            if hosts is None or accounts is None:
                return "unknown", "how many hosts and accounts are affected is not yet known"
            if hosts or accounts:
                return "met", f"{hosts} host{'s' if hosts != 1 else ''} and {accounts} account" \
                              f"{'s' if accounts != 1 else ''} affected"
            return "not met", "no host and no account is affected"
        v = f["blocked"]
        if v is None:
            return "unknown", "whether the attempt was blocked is not yet known"
        return ("met", "the attempt was blocked with no effect on any system") if v else \
            ("not met", "the incident is not a blocked attempt")

    def whole(inc: dict) -> dict:
        f = facts_of(inc)
        levels = d()[LEVELS]
        rows, met_levels, unknown_levels = [], [], []
        for c in sorted(d().get("ir_severity_criteria", {}).values(), key=lambda c: c["id"]):
            standing, why = judged(c["id"], f)
            lvl = levels[c["level_id"]]
            rows.append(measure(c["id"], f"{lvl['name']}: {c['words'].split('.')[0].lower()}", standing,
                                f"{standing[0].upper()}{standing[1:]}: {why}. {c['words']}",
                                f["id"] if f else inc["id"], level=c["level_id"]))
            (met_levels if standing == "met" else unknown_levels if standing == "unknown" else []).append(c["level_id"])
        top = min(met_levels) if met_levels else None
        if top:
            above = sorted({lv for lv in unknown_levels if lv <= top})
            words = (f" A criterion of {join(levels[lv]['name'] for lv in above)} is unknown, so the severity may be "
                     "higher." if above else "")
            rows.append(measure("SE-SC-7", "Proposed severity", "proposed",
                                f"{levels[top]['name']}, the highest level with a criterion met. {levels[top]['meaning']}"
                                f"{words}", f["id"], severity=top))
        else:
            rows.append(measure("SE-SC-7", "Proposed severity", "unknown",
                                "No criterion is met, so no severity is proposed.", inc["id"]))
        recorded = levels[inc["severity_id"]]["name"] if inc.get("severity_id") else "none set"
        facts = [("title", inc["title"]), ("opened", long_time(inc["opened_at"])), ("lead", named(d(), inc["lead_id"])),
                 ("status", inc["status"]), ("severity on record", recorded),
                 ("facts updated", long_time(f["updated_at"]) if f else "no facts on record")]
        return {**received_only(inc, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system sets no severity on the incident: the incident lead decides.")}

    @reg(app, "get", "/incidents/severity-criteria", "get_severity_criteria", "Get the severity criteria",
         "Read the severity criteria SE-SC-1 to SE-SC-6 of the incident response standard, each with its id, the level "
         "it belongs to and its words, with the severity levels. It judges no incident.")
    def get_severity_criteria():
        return listing(list(d().get("ir_severity_criteria", {}).values()), levels=list(d().get(LEVELS, {}).values()),
                       many_people=MANY_PEOPLE,
                       sentence="The severity criteria are SE-SC-1 to SE-SC-6, for the levels SESV-1 to SESV-4.")

    iid_p = Path(..., description="The incident's id, for example SEIN-7101.")

    @reg(app, "get", "/incidents/{incident_id}/severity-check", "get_incident_severity_check",
         "Get one incident with each severity criterion measured",
         "Read one incident whole, in one call, with each severity criterion measured on its facts and a severity "
         "proposed. First the incident as held. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (title, opened, lead, status, severity on record, facts updated); and measures, one for each "
         "criterion SE-SC-1 to SE-SC-6 and the proposed severity, each with a standing in the words of the marks "
         "(unknown, met, not met, proposed), a sentence, a source and the facts. Exactly 100 people counts for SE-SC-2. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_incident_severity_check(incident_id: str = iid_p):
        return whole(incident_or_404(incident_id))

    draft_operations(app, st, path="/incidents/{incident_id}/severity-proposals", id_name="incident_id",
                     id_example="SEIN-7101", record_or_404=incident_or_404, field="severity_drafts",
                     label="severity_proposals", what="severity proposal", list_op="list_severity_proposals",
                     save_op="save_severity_proposal", for_whom="incident lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a severity criterion", model_name="SeverityProposal",
                     unchanged="The incident is unchanged; no severity is set.")

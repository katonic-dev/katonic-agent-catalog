"""Security incident register, the fact sheet part: the fact sheet rules SE-FS-1 to SE-FS-7 and the notice details of
each incident. One read states each fact a notice is written from, or marks it not yet known: when the incident was
detected, its earliest known activity, the systems and the types of data affected, the counts of people, and its
containment. Nothing here writes a notice or tells anyone anything.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_incidents import SET as LEVELS
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("not yet known", "known")
PROPOSALS = ("for the incident lead, find out the facts marked not yet known, then confirm the fact sheet",
             "for the incident lead, confirm the fact sheet before any notice is written from it")
DRAFTS = {"fact_sheet_drafts": "fact_sheets"}


def span(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    parts = ([plural(hours, "hour")] if hours else []) + ([plural(rest, "minute")] if rest or not hours else [])
    return join(parts)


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

    def of(name: str, inc: dict) -> dict | None:
        return next((x for x in d().get(name, {}).values() if x["incident_id"] == inc["id"]), None)

    def people(n, did: str, src: str, item: str, title: str) -> dict:
        if n is None:
            return measure(item, title, "not yet known", f"How many people's data {did} is not yet known.", src)
        if n == 0:
            return measure(item, title, "known", f"Data of no person {did}: the count on record is 0, which is a known "
                                                 "fact.", src, people=0)
        return measure(item, title, "known", f"Data of {plural(n, 'person', 'people')} {did}.", src, people=n)

    def whole(inc: dict) -> dict:
        f, n = of("ir_incident_facts", inc), of("ir_notice_details", inc)
        src_f, src_n = (f["id"] if f else inc["id"]), (n["id"] if n else inc["id"])
        rows = []
        alert = d().get("mo_alerts", {}).get(n["detected_by_alert_id"]) if n and n["detected_by_alert_id"] else None
        if alert:
            gap = minutes_between(alert["raised_at"], inc["opened_at"])
            rows.append(measure("SE-FS-1", "When it was detected", "known",
                                f"Detected {long_time(alert['raised_at'])} by the alert {alert['id']}, "
                                f"{span(gap)} before the case was opened.", alert["id"]))
        else:
            rows.append(measure("SE-FS-1", "When it was detected", "known",
                                f"Detected {long_time(inc['opened_at'])}, the minute the case was opened: no alert is "
                                "named as the one that detected it.", inc["id"]))
        rows.append(measure("SE-FS-2", "Earliest known activity", "known",
                            f"The earliest known activity is {long_time(inc['window_from'])}, the first minute of the "
                            "incident's window.", inc["id"]))
        systems = list(f["business_systems_affected"]) if f else []
        parts = ([f"the business system{'s' if len(systems) != 1 else ''} {join(systems)}"] if systems else []) + \
                ([f"the host{'s' if len(inc['hosts_in_scope']) != 1 else ''} {join(inc['hosts_in_scope'])}"]
                 if inc["hosts_in_scope"] else []) + \
                ([f"the account{'s' if len(inc['accounts_in_scope']) != 1 else ''} "
                  f"{join(named(d(), a) if a.startswith('EMP-') else a for a in inc['accounts_in_scope'])}"]
                 if inc["accounts_in_scope"] else [])
        if f is None:
            rows.append(measure("SE-FS-3", "Systems affected", "not yet known",
                                "The incident has no facts on record, so the systems affected are not yet known.",
                                inc["id"]))
        else:
            rows.append(measure("SE-FS-3", "Systems affected", "known",
                                f"Affected: {join(parts)}." if parts else "No system, host or account is affected.",
                                src_f))
        types = n["data_types"] if n else None
        if types is None:
            rows.append(measure("SE-FS-4", "Types of data affected", "not yet known",
                                "The types of data affected are not yet recorded.", src_n))
        elif not types:
            rows.append(measure("SE-FS-4", "Types of data affected", "known",
                                "No type of data is affected: the incident lead recorded none, which is a known fact.",
                                src_n))
        else:
            rows.append(measure("SE-FS-4", "Types of data affected", "known",
                                f"The types of data affected are {join(types)}.", src_n))
        rows.append(people(f["people_data_left"] if f else None, "has left the company", src_f, "SE-FS-5",
                           "People whose data has left the company"))
        rows.append(people(f["people_data_exposed"] if f else None, "is exposed", src_f, "SE-FS-6",
                           "People whose data is exposed"))
        if n and n["contained_at"]:
            took = minutes_between(inc["opened_at"], n["contained_at"])
            rows.append(measure("SE-FS-7", "Containment", "known",
                                f"Contained {long_time(n['contained_at'])}, {span(took)} after the case was opened.",
                                src_n))
        else:
            rows.append(measure("SE-FS-7", "Containment", "known",
                                f"Not yet contained: the incident's status is {inc['status']}, and no minute of "
                                "containment is recorded.", src_n))
        levels = d()[LEVELS]
        recorded = levels[inc["severity_id"]]["name"] if inc.get("severity_id") else "none set"
        unknown = sum(1 for r in rows if r["standing"] == "not yet known")
        facts = [("title", inc["title"]), ("opened", long_time(inc["opened_at"])), ("lead", named(d(), inc["lead_id"])),
                 ("status", inc["status"]), ("severity on record", recorded),
                 ("facts updated", long_time(f["updated_at"]) if f else "no facts on record"),
                 ("facts not yet known", str(unknown))]
        return {**received_only(inc, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system writes no notice and tells no one: the incident lead confirms the facts, and "
                          "risk and compliance decides who is notified.")}

    @reg(app, "get", "/fact-sheet-rules", "get_fact_sheet_rules", "Get the fact sheet rules",
         "Read the fact sheet rules SE-FS-1 to SE-FS-7 of the incident response standard, each with its id, title and "
         "words: the facts a notice about an incident is written from. It states no fact of any incident.")
    def get_fact_sheet_rules():
        return listing(list(d().get("ir_fact_sheet_rules", {}).values()),
                       sentence="The fact sheet rules are SE-FS-1 to SE-FS-7. A count of 0 is a known fact.")

    iid_p = Path(..., description="The incident's id, for example SEIN-7101.")

    @reg(app, "get", "/incidents/{incident_id}/fact-sheet", "get_incident_fact_sheet",
         "Get one incident with each fact a notice is written from",
         "Read one incident whole, in one call, with each fact a notice is written from stated or marked not yet "
         "known. First the incident as held. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (title, opened, lead, status, severity on record, facts updated, facts not yet known); and "
         "measures, one for each fact SE-FS-1 to SE-FS-7 (when it was detected, earliest known activity, systems "
         "affected, types of data affected, people whose data has left the company, people whose data is exposed, "
         "containment), each with a standing in the words of the marks (not yet known, known), a sentence and a "
         "source. A count of 0 is a known fact. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_incident_fact_sheet(incident_id: str = iid_p):
        return whole(incident_or_404(incident_id))

    draft_operations(app, st, path="/incidents/{incident_id}/fact-sheets", id_name="incident_id",
                     id_example="SEIN-7101", record_or_404=incident_or_404, field="fact_sheet_drafts",
                     label="fact_sheets", what="fact sheet", list_op="list_incident_fact_sheets",
                     save_op="save_incident_fact_sheet", for_whom="incident lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a fact of the incident", model_name="IncidentFactSheet",
                     unchanged="The incident is unchanged; no notice is written or sent.")

"""Security monitoring, the indicator part: the sighting rules SE-IS-1 to SE-IS-4, the stored intelligence lookups,
the connection log and the indicator lists. One read enriches each indicator of a list from the stored lookups and
checks it against the company's own logs: sighted, no stored lookup or not sighted. Nothing here looks an indicator up
outside the company or contacts an address or a domain.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_monitoring_indicators import SIGHTING_DAYS
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("sighted", "no stored lookup", "not sighted")
PROPOSALS = (
    "for the threat intelligence analyst, open a case for each indicator marked sighted",
    "for the threat intelligence analyst, decide whether each indicator marked no stored lookup is looked up",
    "for the threat intelligence analyst, file the list: no indicator was sighted")
DRAFTS = {"table_drafts": "enrichment_tables"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def list_or_404(ident: str) -> dict:
        r = d().get("mo_indicator_lists", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("indicator list", ident.strip().upper(),
                            "Security monitoring holds no indicator list with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def entries(value: str) -> list[dict]:
        """Every log entry that names the indicator, with its age in days."""
        found = [{"id": e["id"], "at": e["at"], "where": e["host"] or e["account"] or "no host"}
                 for e in d().get("mo_events", {}).values() if value in e["summary"].replace(",", " ").split()
                 or value in e["summary"].rstrip(".").split()]
        found += [{"id": c["id"], "at": c["at"], "where": c["host"]}
                  for c in d().get("mo_connection_log", {}).values() if c["destination"] == value]
        for x in found:
            x["age"] = days_between(x["at"][:10], today())
        return sorted(found, key=lambda x: (x["at"], x["id"]))

    def measured(ind: dict) -> dict:
        v = ind["value"]
        look = next((x for x in d()["mo_indicator_lookups"].values() if x["indicator"] == v), None)
        known = (f"Stored lookup {look['id']}: {look['verdict']}, looked up {long_date(look['looked_up_on'])}. "
                 f"{look['note']}" if look else "The intelligence store holds no lookup of it.")
        found = entries(v)
        inside = [x for x in found if x["age"] <= SIGHTING_DAYS]
        outside = [x for x in found if x["age"] > SIGHTING_DAYS]

        def named(xs):
            return join(f"{x['id']} ({long_time(x['at'])}, {x['where']}"
                        f"{', exactly the ' + str(SIGHTING_DAYS) + ' days that count' if x['age'] == SIGHTING_DAYS else ''})"
                        for x in xs)

        head = f"{v}, {'an' if ind['kind'][0] in 'aeiou' else 'a'} {ind['kind']}. {known}"
        src = join(x["id"] for x in inside) if inside else (look["id"] if look else "-")

        def m(standing, tail):
            return measure(v, f"{ind['kind']} {v}", standing, f"{head} {tail}", src,
                           verdict=look["verdict"] if look else None, sightings=len(inside))

        if inside:
            return m("sighted", f"Sighted in the company's logs, {plural(len(inside), 'entry', 'entries')} in the last "
                                f"{SIGHTING_DAYS} days: {named(inside)}.")
        old = (f" The last entry that names it, {outside[-1]['id']}, is {plural(outside[-1]['age'], 'day')} before, "
               f"outside the {SIGHTING_DAYS} days." if outside else "")
        if look is None:
            return m("no stored lookup", f"Not sighted in the company's logs in the last {SIGHTING_DAYS} days.{old}")
        return m("not sighted", f"Not sighted in the company's logs in the last {SIGHTING_DAYS} days.{old}")

    def whole(r: dict) -> dict:
        measures = sorted((measured(i) for i in r["indicators"]),
                          key=lambda m: (MARKS.index(m["standing"]), m["item"]))
        facts = [("source", r["source"]), ("received on", long_date(r["received_on"])),
                 ("indicators", str(len(measures))),
                 ("sighted", str(sum(1 for m in measures if m["standing"] == "sighted")))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system looks nothing up outside the company and contacts no address or domain: the "
                          "threat intelligence analyst decides.")}

    @reg(app, "get", "/indicator-lists/rules", "get_sighting_rules", "Get the indicator sighting rules",
         "Read the sighting rules SE-IS-1 to SE-IS-4 of the threat intelligence standard, each with its id, title and "
         "words, and the days inside which a log entry counts as a sighting. It checks no indicator.")
    def get_sighting_rules():
        return listing(list(d().get("mo_indicator_rules", {}).values()), sighting_days=SIGHTING_DAYS,
                       sentence="The sighting rules are SE-IS-1 to SE-IS-4: a log entry counts for 30 days.")

    lid_p = Path(..., description="The indicator list's id, for example SEIX-9601.")

    @reg(app, "get", "/indicator-lists/{list_id}/sightings", "get_indicator_list_sightings",
         "Get one indicator list with each indicator enriched and checked against the logs",
         "Read one indicator list whole, in one call, with each indicator enriched from the stored lookups and checked "
         "against the company's own logs. First the list as held: its source, the day it was received and its "
         "indicators. Then, under added_by_the_company: the day of the review; the facts the reply opens with (source, "
         "received on, indicators, sighted); and measures, one for each indicator, the sighted ones first, each with a "
         "standing in the words of the marks (sighted, no stored lookup, not sighted), a sentence with the stored "
         "lookup and its verdict or that there is none and each log entry that names it, a source and the facts. An "
         "entry exactly 30 days before counts. The read contacts nothing outside the company and changes nothing. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_indicator_list_sightings(list_id: str = lid_p):
        return whole(list_or_404(list_id))

    draft_operations(app, st, path="/indicator-lists/{list_id}/tables", id_name="list_id",
                     id_example="SEIX-9601", record_or_404=list_or_404, field="table_drafts",
                     label="enrichment_tables", what="enrichment table", list_op="list_enrichment_tables",
                     save_op="save_enrichment_table", for_whom="threat intelligence analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="an indicator", model_name="EnrichmentTable",
                     unchanged="The list, the stored lookups and the logs are unchanged; nothing outside the company "
                               "is contacted.")

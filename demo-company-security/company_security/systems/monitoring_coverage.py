"""Security monitoring, the coverage part: the coverage rules SE-CM-1 to SE-CM-4, the threat profiles and the coverage
reviews. One read measures each technique of a review's threat profile against the detection rules tagged with it: not
covered, untested or covered, the gaps first. Nothing here writes a rule, switches one on or tests one.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_monitoring_coverage import TEST_DAYS
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("not covered", "untested", "covered")
PROPOSALS = (
    "for the detection engineer, write or switch on a rule for each technique marked not covered, the high priority "
    "ones first",
    "for the detection engineer, test the rules of each technique marked untested",
    "for the detection engineer, keep the rules as they are: every technique of the profile is covered")
DRAFTS = {"map_drafts": "coverage_maps"}
PRIORITIES = ("high", "medium", "low")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        r = d().get("mo_coverage_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("coverage review", ident.strip().upper(),
                            "Security monitoring holds no coverage review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def tested(rule: dict) -> str:
        if rule["last_tested_on"] is None:
            return "never tested"
        age = days_between(rule["last_tested_on"], today())
        edge = f", exactly the {TEST_DAYS} days that count" if age == TEST_DAYS else ""
        return f"tested {long_date(rule['last_tested_on'])}, {plural(age, 'day')} before{edge}"

    def fresh(rule: dict) -> bool:
        return rule["last_tested_on"] is not None and days_between(rule["last_tested_on"], today()) <= TEST_DAYS

    def measured(entry: dict) -> dict:
        t = d()["mo_techniques"][entry["technique_id"]]
        rules = sorted((r for r in d()["mo_detections"].values() if r["technique_id"] == t["id"]),
                       key=lambda r: r["id"])
        on = [r for r in rules if r["switched_on"]]
        head = f"{t['id']} {t['name']} ({t['stage']}), {entry['priority']} priority in the profile."

        def listed(rs):
            return join(f"{r['id']} {r['name']} ({'switched on' if r['switched_on'] else 'switched off'}, "
                        f"{tested(r)})" for r in rs)

        def m(standing, tail):
            return measure(t["id"], t["name"], standing, f"{head} {tail}", join(r["id"] for r in rules) if rules else t["id"],
                           priority=entry["priority"], rules=len(rules))

        if not rules:
            return m("not covered", "No detection rule is tagged with it.")
        if not on:
            return m("not covered", f"Every rule tagged with it is switched off: {listed(rules)}.")
        if not any(fresh(r) for r in on):
            return m("untested", f"No rule tagged with it was tested in the last {TEST_DAYS} days: {listed(rules)}.")
        return m("covered", f"Covered by {listed(rules)}.")

    def whole(r: dict) -> dict:
        p = d()["mo_threat_profiles"][r["profile_id"]]
        measures = sorted((measured(e) for e in p["techniques"]),
                          key=lambda m: (MARKS.index(m["standing"]), PRIORITIES.index(m["facts"]["priority"]),
                                         m["item"]))
        gaps = [m for m in measures if m["standing"] != "covered"]
        covered = len(measures) - len(gaps)
        facts = [("threat profile", f"{p['id']} {p['name']}: {p['words']}"), ("techniques", str(len(measures))),
                 ("covered", f"{covered} of {len(measures)}"),
                 ("top gaps", join(f"{m['item']} {m['title']}" for m in gaps[:3]) or "none"),
                 ("opened on", long_date(r["opened_on"]))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system writes no rule, switches none on and tests none: the detection engineer "
                          "decides.")}

    @reg(app, "get", "/coverage-reviews/rules", "get_coverage_rules", "Get the coverage rules",
         "Read the coverage rules SE-CM-1 to SE-CM-4 of the detection standard, each with its id, title and words, "
         "with the threat profiles and the days inside which a rule's test counts. It measures no technique.")
    def get_coverage_rules():
        return listing(list(d().get("mo_coverage_rules", {}).values()), test_days=TEST_DAYS,
                       threat_profiles=list(d().get("mo_threat_profiles", {}).values()),
                       sentence="The coverage rules are SE-CM-1 to SE-CM-4: a rule's test counts for 200 days.")

    rid_p = Path(..., description="The coverage review's id, for example SECV-9501.")

    @reg(app, "get", "/coverage-reviews/{review_id}/map", "get_coverage_review_map",
         "Get one coverage review with each technique of its threat profile measured",
         "Read one coverage review whole, in one call, with each technique of its threat profile measured against the "
         "detection rules tagged with it. First the review as held. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (threat profile, techniques, covered, top gaps, opened on); and "
         "measures, one for each technique, the gaps first and the high priority ones first inside each, each with a "
         "standing in the words of the marks (not covered, untested, covered), a sentence with its stage, its "
         "priority and each rule tagged with it, switched on or off and when it was tested, a source and the facts. A "
         "test exactly 200 days before counts. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_coverage_review_map(review_id: str = rid_p):
        return whole(review_or_404(review_id))

    draft_operations(app, st, path="/coverage-reviews/{review_id}/maps", id_name="review_id",
                     id_example="SECV-9501", record_or_404=review_or_404, field="map_drafts",
                     label="coverage_maps", what="coverage map", list_op="list_coverage_maps",
                     save_op="save_coverage_map", for_whom="detection engineer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a technique", model_name="CoverageMap",
                     unchanged="The review and the detection rules are unchanged; no rule is written, switched on or "
                               "tested.")

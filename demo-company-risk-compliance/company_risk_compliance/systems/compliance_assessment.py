"""Compliance, the assessment part: the assessment rules RX-CA-1 to RX-CA-5, the compliance risks, last year's ratings
and the assessment rounds. One read gives the whole round: one line for each compliance risk, with last year's rating
and the evidence since it (the obligations it covers, the incidents and indicator readings over threshold since, and
the audit findings still open), or that it was never rated. Nothing here suggests a rating.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("new evidence", "first assessment", "nothing new")
PROPOSALS = ("for the risk owners, evidence has arrived since last year's rating: rate each risk with it beside last "
             "year's",
             "for the risk owners, a risk has no rating from last year: rate it for the first time",
             "for the risk owners, nothing was logged since last year's rating: rate each risk with last year's beside it")
DRAFTS = {"form_drafts": "compliance_risk_assessments"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def round_or_404(ident: str) -> dict:
        r = d().get("cp_assessment_rounds", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("assessment round", ident.strip().upper(),
                            "The compliance system holds no assessment round with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def one(k: dict) -> dict:
        last = next((x for x in d()["cp_last_ratings"].values() if x["compliance_risk_id"] == k["id"]), None)
        obligations = sorted((o for o in d()["cp_obligations"].values()
                              if o["topic"] in k["topics"] and o["status"] == "live"),
                             key=lambda o: int(o["id"].split("-")[1]))
        head = f"{k['title']}, owned by {named(d(), k['owner_id'])}."
        head += (" Obligations: " + "; ".join(f"{o['id']} {o['title']}" for o in obligations) + "."
                 if obligations else " No live obligation shares its topics.")
        if not last:
            return measure(k["id"], k["title"], "first assessment",
                           f"{head} No rating was given last year, so it is rated for the first time (RX-CA-4).", k["id"])
        since = last["given_on"]
        text = (f"{head} Last year's rating: likelihood {last['likelihood']}, impact {last['impact']}, given on "
                f"{long_date(since)} (RX-CA-1).")
        found = []
        for i in sorted(d()["rk_incidents"].values(), key=lambda i: i["logged_on"]):
            if i["risk_id"] in k["risk_ids"] and i["logged_on"] > since:
                found.append(f"incident {i['id']} {i['title']}, logged on {long_date(i['logged_on'])}")
        for ind in sorted(d()["rk_indicators"].values(), key=lambda i: int(i["id"].split("-")[1])):
            over = [r for r in ind["readings"] if ind["risk_id"] in k["risk_ids"] and r["on"] > since
                    and r["value"] > ind["threshold"]]
            if over:
                found.append(f"indicator {ind['id']} {ind['title']} over its threshold of {ind['threshold']} at "
                             f"{plural(len(over), 'reading')}: " + ", ".join(f"{r['value']} on {long_date(r['on'])}"
                                                                           for r in over))
        for f in sorted(d()["au_findings"].values(), key=lambda f: f["id"]):
            if f["area_id"] in k["area_ids"] and not f.get("closed_on"):
                found.append(f"finding {f['id']} {f['title']}, still open")
        if not found:
            return measure(k["id"], k["title"], "nothing new", f"{text} Nothing logged since then (RX-CA-3).", last["id"])
        return measure(k["id"], k["title"], "new evidence", f"{text} Since then: {'; '.join(found)} (RX-CA-2).",
                       last["id"], evidence=len(found))

    def whole(r: dict) -> dict:
        measures = [one(d()["cp_compliance_risks"][k]) for k in r["compliance_risk_ids"]]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        facts = [("assessment round", f"{r['id']} {r['title']}"), ("compliance risks", str(len(measures))),
                 ("with new evidence", str(count["new evidence"]) if count["new evidence"] else "none"),
                 ("rated for the first time", str(count["first assessment"]) if count["first assessment"] else "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system suggests no rating: the risk owner rates and the compliance officer reviews.")}

    @reg(app, "get", "/assessment/rules", "get_assessment_rules", "Get the compliance risk assessment rules",
         "Read the compliance risk assessment rules RX-CA-1 to RX-CA-5, each with its id, title and words: last year's "
         "rating, the evidence since, nothing new, a first assessment, and that no rating is suggested. It rates nothing.")
    def get_assessment_rules():
        return listing(list(d().get("cp_assessment_rules", {}).values()),
                       sentence="The compliance risk assessment rules are RX-CA-1 to RX-CA-5.")

    @reg(app, "get", "/compliance-risks", "list_compliance_risks", "List the compliance risks",
         "List the compliance risks: id, title, owner_id, the obligation topics they cover, the register risks and the "
         "audit areas linked to them. No filter. It reads only.")
    def list_compliance_risks():
        items = list(d().get("cp_compliance_risks", {}).values())
        return listing(items, sentence=f"The compliance system holds {plural(len(items), 'compliance risk')}.")

    rid_p = Path(..., description="The assessment round's id, for example RXCA-9801.")

    @reg(app, "get", "/assessment-rounds/{assessment_round_id}/review", "get_assessment_round_review",
         "Get one assessment round with every compliance risk measured",
         "Read one assessment round whole, in one call, with every compliance risk of the round measured. First the "
         "round as opened: its title and its compliance risks. Then, under added_by_the_company: the day of the review; "
         "the facts the reply opens with (assessment round, compliance risks, with new evidence, rated for the first "
         "time, status); and measures, one for each compliance risk, each with a standing in the words of the marks "
         "(new evidence, first assessment, nothing new), a sentence with its owner, the obligations it covers, last "
         "year's likelihood and impact, and the incidents, indicator readings over threshold and open findings since, "
         "and a source. The read suggests no rating. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_assessment_round_review(assessment_round_id: str = rid_p):
        return whole(round_or_404(assessment_round_id))

    draft_operations(app, st, path="/assessment-rounds/{assessment_round_id}/forms", id_name="assessment_round_id",
                     id_example="RXCA-9801", record_or_404=round_or_404, field="form_drafts",
                     label="compliance_risk_assessments", what="compliance risk assessment",
                     list_op="list_compliance_risk_assessments", save_op="save_compliance_risk_assessment",
                     for_whom="risk owners", marks=MARKS, proposals=PROPOSALS, item_words="a compliance risk of the round",
                     model_name="ComplianceRiskAssessment",
                     unchanged="The compliance risks and last year's ratings are unchanged; no rating is given.")

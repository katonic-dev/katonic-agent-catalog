"""Exposure management, the fix shortlist part: the ranking rules SE-VF-1 to SE-VF-4 and the weekly scan runs. One read
ranks every open finding of a scan run against the asset inventory, the vulnerability catalogue and the stored
known-exploited list. Nothing here applies a fix, raises a ticket or runs a scan.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_exposure_shortlist import CRITICAL_SCORE
from .shared import draft_operations, measure, received_only, worked

MARKS = ("fix first", "fix next", "no fix published", "fix in cycle")
PROPOSALS = ("for the vulnerability management lead, accept the shortlist, the findings marked fix first ahead of all "
             "others",
             "for the vulnerability management lead, accept the shortlist, the findings marked fix next ahead of the "
             "normal cycle",
             "for the vulnerability management lead, decide a workaround for each finding with no fix published",
             "for the vulnerability management lead, every finding goes to the normal cycle")
DRAFTS = {"shortlist_drafts": "fix_shortlists"}
ORDER = {m: n for n, m in enumerate(MARKS)}


def known_exploited(d: dict, vulnerability_id: str) -> dict | None:
    """The entry of the stored known-exploited list for a vulnerability, if it is on the list."""
    found = sorted((k for k in d.get("ex_known_exploited", {}).values() if k["vulnerability_id"] == vulnerability_id),
                   key=lambda k: k["id"])
    return found[0] if found else None


def exposure_words(asset: dict) -> str:
    parts = (["faces the internet"] if asset["internet_facing"] else []) + (
        ["is critical"] if asset["criticality"] == "critical" else [])
    return " and ".join(parts)


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def run_or_404(ident: str) -> dict:
        r = d().get("ex_scan_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("scan run", ident.strip().upper(),
                            "Exposure management holds no scan run with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def ranked(f: dict) -> dict:
        asset = d()["ex_assets"][f["asset_id"]]
        v = d()["ex_vulnerabilities"][f["vulnerability_id"]]
        ke = known_exploited(d(), v["id"])
        score = v["severity_score"]
        crit = asset["criticality"]
        head = (f"{v['id']} {v['title']}, severity score {score}, on {asset['id']} {asset['name']} "
                f"({asset['product']} {asset['version']})")
        fix = f"upgrade {asset['product']} from {asset['version']} to {v['fixed_version']}"
        listed = f"is on the known-exploited list since {long_date(ke['added_on'])} ({ke['id']})" if ke else ""

        def m(standing, sentence):
            return measure(f["id"], f"{asset['name']}, {v['title']}", standing, sentence,
                           v["id"] + (f"; {ke['id']}" if ke else ""), severity_score=score,
                           known_exploited=bool(ke), asset_id=asset["id"])

        if not v.get("fixed_version"):
            return m("no fix published", f"{head}: no fixed version is published. The workaround the catalogue names: "
                                         f"{v['workaround']}.")
        if ke and exposure_words(asset):
            return m("fix first", f"{head} {listed}, and the asset {exposure_words(asset)}. Fix first: {fix}.")
        if ke:
            return m("fix next", f"{head} {listed}; the asset does not face the internet and its criticality is {crit}. "
                                 f"Fix next: {fix}.")
        if score >= CRITICAL_SCORE and crit in ("critical", "high"):
            limit = (f"its score of {score} is exactly the 9.0 at which a score counts as critical" if score == CRITICAL_SCORE
                     else f"its score of {score} is 9.0 or more, which counts as critical")
            return m("fix next", f"{head} is not on the known-exploited list; {limit}, on an asset of {crit} "
                                 f"criticality. Fix next: {fix}.")
        if score >= CRITICAL_SCORE:
            why = f", and the asset's criticality is {crit}"
        elif crit in ("critical", "high"):
            why = f", and its score of {score} is below the 9.0 at which a score counts as critical"
        else:
            why = f", and the asset's criticality is {crit}"
        return m("fix in cycle", f"{head} is not on the known-exploited list{why}. Normal cycle: {fix}.")

    def whole(r: dict) -> dict:
        findings = [d()["ex_findings"][i] for i in r["open_findings"] if i in d().get("ex_findings", {})]
        measures = sorted((ranked(f) for f in findings),
                          key=lambda x: (ORDER[x["standing"]], -x["facts"]["severity_score"], x["item"]))
        listed = sum(1 for x in measures if x["facts"]["known_exploited"])
        facts = [("scope", r["scope"]), ("ran on", long_date(r["ran_on"])),
                 ("assets scanned", str(len(r["assets_scanned"]))), ("open findings", str(len(findings))),
                 ("findings on the known-exploited list", str(listed) if listed else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system applies no fix and raises no ticket: the vulnerability management lead decides.")}

    @reg(app, "get", "/scan-runs/rules", "get_fix_ranking_rules", "Get the ranking rules of the fix shortlist",
         "Read the ranking rules SE-VF-1 to SE-VF-4 of the vulnerability management standard, each with its id, title "
         "and words, and the severity score at which a score counts as critical. It ranks no finding.")
    def get_fix_ranking_rules():
        return listing(list(d().get("ex_fix_rules", {}).values()), critical_score=CRITICAL_SCORE,
                       sentence="The ranking rules are SE-VF-1 to SE-VF-4. A severity score of 9.0 or more counts as "
                                "critical.")

    rid_p = Path(..., description="The scan run's id, for example SESR-5101.")

    @reg(app, "get", "/scan-runs/{scan_run_id}/ranking", "get_scan_run_ranking",
         "Get one scan run with every open finding ranked",
         "Read one scan run whole, in one call, with each open finding it found ranked against the ranking rules. First "
         "the run as made: its scope, the assets it scanned, the day it ran and its open findings. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (scope, ran on, assets scanned, "
         "open findings, findings on the known-exploited list, status); and measures, one for each open finding, "
         "ranked, each with the asset and the vulnerability's title, a standing in the words of the marks (fix first, "
         "fix next, no fix published, fix in cycle), a sentence with the severity score, the entry of the stored "
         "known-exploited list if any, the asset's exposure and criticality and the fix or workaround, a source and the "
         "facts. A severity score of exactly 9.0 counts as critical. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_scan_run_ranking(scan_run_id: str = rid_p):
        return whole(run_or_404(scan_run_id))

    draft_operations(app, st, path="/scan-runs/{scan_run_id}/shortlists", id_name="scan_run_id",
                     id_example="SESR-5101", record_or_404=run_or_404, field="shortlist_drafts",
                     label="fix_shortlists", what="fix shortlist", list_op="list_fix_shortlists",
                     save_op="save_fix_shortlist", for_whom="vulnerability management lead", marks=MARKS,
                     proposals=PROPOSALS, item_words="an open finding", model_name="FixShortlist",
                     unchanged="The scan run and its findings are unchanged; no fix is applied and no ticket is raised.")

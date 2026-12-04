"""Exposure management, the cloud posture part: the ranking rules SE-CP-1 to SE-CP-5, the cloud resources and their
tags, the posture checks and their fixes, the findings and the posture scans. One read ranks each finding of a scan:
exposed with sensitive data, exposed, sensitive data or routine, with its owner and the fix of its check. Nothing here
applies a fix or changes a resource.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_exposure_posture import SEVERITIES
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("exposed with sensitive data", "exposed", "sensitive data", "routine")
PROPOSALS = (
    "for the vulnerability management lead, send each finding marked exposed with sensitive data to its owner before "
    "anything else, then the rest in rank order",
    "for the vulnerability management lead, send each finding marked exposed to its owner first, then the rest in rank "
    "order",
    "for the vulnerability management lead, send each finding marked sensitive data to its owner, then the rest in "
    "rank order",
    "for the vulnerability management lead, send the routine findings to their owners in the usual round")
DRAFTS = {"triage_drafts": "posture_triage_lists"}
START = "the internet"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def scan_or_404(ident: str) -> dict:
        r = d().get("ex_posture_scans", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("posture scan", ident.strip().upper(),
                            "Exposure management holds no posture scan with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def measured(f: dict) -> dict:
        res, check = d()["ex_cloud_resources"][f["resource_id"]], d()["ex_posture_checks"][f["check_id"]]
        path, data, owner = f["exposure_path"], res["tags"]["data"], res["tags"]["owner"]
        exposed = bool(path) and path[0] == START
        route = ("no exposure path" if not path else
                 f"exposure path {' to '.join(path)}, which starts at the internet" if exposed else
                 f"path {' to '.join(path)}, which starts inside the company's network and does not count as exposed")
        holds = f"tagged as holding {data}" if data else "with no data tag"
        who = (f"owner {named(d(), owner)}" if owner else
               "no owner tag, so it has no owner and the cloud platform owner is asked")
        standing = ("exposed with sensitive data" if exposed and data else "exposed" if exposed else
                    "sensitive data" if data else "routine")
        article = "an" if check["severity"][0] in "aeiou" else "a"
        sentence = (f"{f['id']}: {check['title']} ({check['id']}, {article} {check['severity']} check) on the "
                    f"{res['kind']} {res['name']} ({res['id']}), {holds}; {route}; {who}. Found "
                    f"{long_date(f['found_on'])}. Fix: {check['fix']}")
        return measure(f["id"], f"{res['name']}: {check['title']}", standing, sentence, f["id"],
                       severity=check["severity"], has_owner=bool(owner))

    def whole(scan: dict) -> dict:
        fs = [d()["ex_posture_findings"][x] for x in scan["finding_ids"]]
        measures = sorted((measured(f) for f in fs),
                          key=lambda m: (MARKS.index(m["standing"]), SEVERITIES.index(m["facts"]["severity"])
                                         if "facts" in m else 0, m["item"]))
        for n, m in enumerate(measures, 1):
            m["sentence"] = f"Rank {n}. {m['sentence']}"
        facts = [("subscription", scan["subscription"]), ("run on", long_date(scan["run_on"])),
                 ("findings", str(len(fs))),
                 ("exposed", str(sum(1 for m in measures if m["standing"].startswith("exposed"))))]
        return {**received_only(scan, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system applies no fix and changes no resource: the vulnerability management lead "
                          "decides, with each owner.")}

    @reg(app, "get", "/posture-scans/rules", "get_posture_ranking_rules", "Get the cloud posture ranking rules",
         "Read the ranking rules SE-CP-1 to SE-CP-5 of the vulnerability management standard, each with its id, title "
         "and words, with the posture checks and the fix of each. It ranks no finding.")
    def get_posture_ranking_rules():
        return listing(list(d().get("ex_posture_rules", {}).values()),
                       checks=list(d().get("ex_posture_checks", {}).values()),
                       sentence="The ranking rules are SE-CP-1 to SE-CP-5: a path counts as exposed only where it "
                                "starts at the internet.")

    sid_p = Path(..., description="The posture scan's id, for example SECS-9301.")

    @reg(app, "get", "/posture-scans/{scan_id}/findings", "get_posture_scan_findings",
         "Get one posture scan with each finding ranked",
         "Read one cloud posture scan whole, in one call, with each of its findings ranked. First the scan as held: "
         "its subscription, the day it ran and its findings. Then, under added_by_the_company: the day of the review; "
         "the facts the reply opens with (subscription, run on, findings, exposed); and measures, one for each "
         "finding in rank order, each with the resource and the check, a standing in the words of the marks (exposed "
         "with sensitive data, exposed, sensitive data, routine), a sentence with its rank, the check and its "
         "severity, the resource and its data tag, the exposure path, the owner and the fix, a source and the facts. A "
         "path counts as exposed only where it starts at the internet. The read changes nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_posture_scan_findings(scan_id: str = sid_p):
        return whole(scan_or_404(scan_id))

    draft_operations(app, st, path="/posture-scans/{scan_id}/triage-lists", id_name="scan_id",
                     id_example="SECS-9301", record_or_404=scan_or_404, field="triage_drafts",
                     label="posture_triage_lists", what="posture triage list", list_op="list_posture_triage_lists",
                     save_op="save_posture_triage_list", for_whom="vulnerability management lead", marks=MARKS,
                     proposals=PROPOSALS, item_words="a posture finding", model_name="PostureTriageList",
                     unchanged="The scan, its findings and the resources are unchanged; no fix is applied.")

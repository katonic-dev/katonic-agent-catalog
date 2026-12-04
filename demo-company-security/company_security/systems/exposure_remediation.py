"""Exposure management, the remediation part: the remediation rules SE-VR-1 to SE-VR-5 and the accepted fix
shortlists. One read works out one remediation request for each asset owner of an accepted shortlist: the owner's
findings, the fix or workaround of each and its due date. Nothing here raises a ticket, applies a fix or writes to an
owner.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import is_working_day, long_date
from ..seed_exposure_remediation import DAYS
from ..seed_register import name_of, named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("workaround to agree", "request drafted")
PROPOSALS = ("for the vulnerability management lead, agree a workaround with each owner marked workaround to agree, "
             "then raise the requests",
             "for the vulnerability management lead, raise the requests as drafted")
DRAFTS = {"request_drafts": "remediation_requests"}


def due_of(accepted_on: str, days: int) -> tuple[str, str]:
    """The due date and, where it moved, the words that say why."""
    first = date.fromisoformat(accepted_on) + timedelta(days=days)
    day = first
    while not is_working_day(day):
        day += timedelta(days=1)
    if day == first:
        return day.isoformat(), ""
    return day.isoformat(), (f": {days} days after acceptance is {long_date(first.isoformat())}, not a working day, "
                             "so it moves to the next working day")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def shortlist_or_404(ident: str) -> dict:
        r = d().get("ex_accepted_shortlists", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("accepted shortlist", ident.strip().upper(),
                            "Exposure management holds no accepted shortlist with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def whole(s: dict) -> dict:
        by_owner: dict = {}
        for row in s["findings"]:
            f = d()["ex_findings"][row["finding_id"]]
            asset = d()["ex_assets"][f["asset_id"]]
            by_owner.setdefault(asset["owner_id"], []).append((row, f, asset))
        measures = []
        for owner, items in by_owner.items():
            parts, dues, workaround = [], [], False
            for row, f, asset in items:
                v = d()["ex_vulnerabilities"][f["vulnerability_id"]]
                where = f"{f['id']} on {asset['id']} {asset['name']}, {v['title']} ({v['id']})"
                if row["rank"] == "no fix published":
                    workaround = True
                    parts.append(f"{where}: no fix published, no due date; the catalogue's workaround is to "
                                 f"{v['workaround']}, to agree with the vulnerability management lead")
                    continue
                due, moved = due_of(s["accepted_on"], DAYS[row["rank"]])
                dues.append(due)
                parts.append(f"{where}: {row['rank']}, upgrade {asset['product']} from {asset['version']} to "
                             f"{v['fixed_version']}, due {long_date(due)}"
                             + (moved or f", {DAYS[row['rank']]} days after acceptance"))
            assets = sorted({a["id"] for _, _, a in items})
            head = f"Request to {named(d(), owner)}, owner of {join(assets)}: "
            standing = "workaround to agree" if workaround else "request drafted"
            measures.append(measure(owner, name_of(d(), owner) or owner, standing, head + "; ".join(parts) + ".",
                                    join(f["id"] for _, f, _ in items), first_due=min(dues) if dues else "",
                                    findings=len(items)))
        measures.sort(key=lambda m: (MARKS.index(m["standing"]), m["facts"]["first_due"] or "9999", m["item"]))
        facts = [("scan run", s["scan_run_id"]), ("accepted on", long_date(s["accepted_on"])),
                 ("accepted by", named(d(), s["accepted_by"])), ("findings", str(len(s["findings"]))),
                 ("owners", str(len(by_owner))), ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system raises no ticket and writes to no owner: the vulnerability management lead "
                          "decides.")}

    @reg(app, "get", "/accepted-shortlists/rules", "get_remediation_rules", "Get the remediation rules",
         "Read the remediation rules SE-VR-1 to SE-VR-5 of the vulnerability management standard, each with its id, "
         "title and words, and the days to fix for each rank. It drafts no request.")
    def get_remediation_rules():
        return listing(list(d().get("ex_remediation_rules", {}).values()), days_to_fix=DAYS,
                       sentence="The remediation rules are SE-VR-1 to SE-VR-5: 7, 14 and 30 days from acceptance, "
                                "moved to the next working day.")

    sid_p = Path(..., description="The accepted shortlist's id, for example SESL-5301.")

    @reg(app, "get", "/accepted-shortlists/{shortlist_id}/requests", "get_accepted_shortlist_requests",
         "Get one accepted shortlist with a request worked out for each owner",
         "Read one accepted fix shortlist whole, in one call, with one remediation request worked out for each asset "
         "owner. First the shortlist as held: its scan run, the day it was accepted, who accepted it and each finding "
         "with the rank accepted. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (scan run, accepted on, accepted by, findings, owners, status); and measures, one for each owner, each "
         "with the owner's name, a standing in the words of the marks (workaround to agree, request drafted), a "
         "sentence with each of the owner's findings, its fix or the catalogue's workaround and its due date, a source "
         "and the facts. A due date that is not a working day moves to the next working day. The read changes nothing. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_accepted_shortlist_requests(shortlist_id: str = sid_p):
        return whole(shortlist_or_404(shortlist_id))

    draft_operations(app, st, path="/accepted-shortlists/{shortlist_id}/remediation-requests",
                     id_name="shortlist_id", id_example="SESL-5301", record_or_404=shortlist_or_404,
                     field="request_drafts", label="remediation_requests", what="remediation request set",
                     list_op="list_remediation_request_sets", save_op="save_remediation_request_set",
                     for_whom="vulnerability management lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="an asset owner", model_name="RemediationRequestSet",
                     unchanged="The shortlist and its findings are unchanged; no ticket is raised and no owner is "
                               "written to.")

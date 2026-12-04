"""Control testing, the monitoring part: the monitoring rules RX-CM-1 to RX-CM-5, the automated control checks with their
runs, and the daily digests. One read gives the whole digest of a day: one line for each check, with its control, the
control's owner, what the run of the day found, the last good result and, where the check failed or drifted, a ticket
drafted for the owner. Nothing here fixes anything in a system or raises a ticket.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("failed", "drifted", "not run", "passed")
PROPOSALS = ("for the control owners, check the failed checks and the ticket drafts, and decide whether to raise them",
             "for the control owners, check the drift against the baseline and decide whether to raise a ticket",
             "for the compliance monitoring analyst, a check did not run: find out why before relying on it",
             "for the compliance monitoring analyst, every check passed: nothing to raise")
DRAFTS = {"digest_drafts": "monitoring_exception_digests"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def digest_or_404(ident: str) -> dict:
        r = d().get("ct_monitoring_digests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("monitoring digest", ident.strip().upper(),
                            "The control testing system holds no monitoring digest with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def one(check_id: str, day: str) -> dict:
        c = d()["ct_checks"][check_id]
        control = d()["ct_controls"][c["control_id"]]
        owner = named(d(), control["owner_id"])
        system = d().get("pv_systems", {}).get(c["system_id"], {}).get("name", c["system_id"])
        runs = sorted((r for r in c["runs"] if r["on"] <= day), key=lambda r: r["on"])
        today = [r for r in runs if r["on"] == day]
        good = [r for r in runs if r["on"] < day and r["result"] == "pass"]
        last_good = (f"The last good result was on {long_date(good[-1]['on'])}." if good else
                     "No run before the day of the digest passed.")
        head = f"{c['title']}, on the {system}, for {control['id']} {control['title']}, owned by {owner}."
        if not today:
            return measure(check_id, c["title"], "not run",
                           f"{head} The check has no run on {long_date(day)}, so it did not run and is not counted as "
                           f"passed (RX-CM-3). {last_good}", check_id)
        run = today[-1]
        if run["result"] == "pass":
            earlier = [r for r in runs if r["on"] < day and r["result"] != "pass"]
            note = ""
            if earlier:
                e = earlier[-1]
                note = (f" It recorded a {e['result']} on {long_date(e['on'])} and passed on the day of the digest, so "
                        "it has passed (RX-CM-5).")
            return measure(check_id, c["title"], "passed", f"{head} The run of {long_date(day)} passed.{note}", check_id)
        standing = "failed" if run["result"] == "fail" else "drifted"
        rule = "RX-CM-1" if standing == "failed" else "RX-CM-2"
        bad = [r for r in runs if r["result"] != "pass"]
        since = ""
        streak = []
        for r in reversed(runs):
            if r["result"] == "pass":
                break
            streak.append(r)
        if len(streak) > 1:
            since = f" It has not passed since {long_date(streak[-1]['on'])}."
        what = "recorded a fail" if standing == "failed" else "recorded a drift from its baseline"
        text = f"{head} The run of {long_date(day)} {what}: {run['found']} ({rule}).{since} {last_good}"
        issue = next((i for i in sorted(d().get("ct_issues", {}).values(), key=lambda i: i["opened_on"])
                      if i["control_id"] == control["id"] and i["status"] == "open"), None)
        if issue:
            text += (f" The issue {issue['id']}, {issue['title']}, is open for {control['id']}, so no new ticket is "
                     "drafted (RX-CM-4).")
            source = f"{check_id} and {issue['id']}"
        else:
            text += (f" Ticket draft for {owner}: the check {check_id}, {c['title']}, of {control['id']} {what} on "
                     f"{long_date(day)}: {run['found']}. {last_good} Not raised.")
            source = check_id
        return measure(check_id, c["title"], standing, text, source, runs_not_passed=len(bad))

    def whole(r: dict) -> dict:
        measures = [one(c, r["day"]) for c in r["checks"]]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        tickets = sum(1 for x in measures if "Ticket draft for" in x["sentence"])
        facts = [("day of the checks", long_date(r["day"])), ("checks in the digest", str(len(measures))),
                 ("failed", str(count["failed"]) if count["failed"] else "none"),
                 ("drifted", str(count["drifted"]) if count["drifted"] else "none"),
                 ("not run", str(count["not run"]) if count["not run"] else "none"),
                 ("ticket drafts", str(tickets) if tickets else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system raises no ticket and fixes nothing: the control owners and the compliance "
                          "monitoring analyst decide.")}

    @reg(app, "get", "/monitoring/rules", "get_monitoring_rules", "Get the control monitoring rules",
         "Read the control monitoring rules RX-CM-1 to RX-CM-5, each with its id, title and words: when a check failed, "
         "drifted or did not run, when no ticket is drafted, and what the last good result is. It judges no check.")
    def get_monitoring_rules():
        return listing(list(d().get("ct_monitoring_rules", {}).values()),
                       sentence="The control monitoring rules are RX-CM-1 to RX-CM-5.")

    @reg(app, "get", "/checks", "list_automated_checks", "List the automated control checks",
         "List the automated control checks: id, the control (control_id), title, the system it reads (system_id) and "
         "its runs, each with the day, the result (pass, fail or drift) and what it found. No filter. It reads only.")
    def list_automated_checks():
        items = list(d().get("ct_checks", {}).values())
        return listing(items, sentence=f"The system runs {plural(len(items), 'automated check')}.")

    did_p = Path(..., description="The monitoring digest's id, for example RXD-4101.")

    @reg(app, "get", "/monitoring-digests/{monitoring_digest_id}/review", "get_monitoring_digest_review",
         "Get one monitoring digest with every check measured",
         "Read one monitoring digest whole, in one call, with every check measured. First the digest as opened: the day "
         "of the checks and the checks it covers. Then, under added_by_the_company: the day of the review; the facts "
         "the reply opens with (day of the checks, checks in the digest, failed, drifted, not run, ticket drafts, "
         "status); and measures, one for each check in the digest's order, each with a standing in the words of the "
         "marks (failed, drifted, not run, passed), a sentence with the control, its owner, what the run of the day "
         "found, the last good result and, where the check failed or drifted and no issue is open for the control, a "
         "ticket drafted for the owner, not raised, and a source. A check with no run on the day did not run. The read "
         "fixes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_monitoring_digest_review(monitoring_digest_id: str = did_p):
        return whole(digest_or_404(monitoring_digest_id))

    draft_operations(app, st, path="/monitoring-digests/{monitoring_digest_id}/exception-digests",
                     id_name="monitoring_digest_id", id_example="RXD-4101", record_or_404=digest_or_404,
                     field="digest_drafts", label="monitoring_exception_digests", what="monitoring exceptions digest",
                     list_op="list_monitoring_exception_digests", save_op="save_monitoring_exception_digest",
                     for_whom="compliance monitoring analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="an automated check of the digest", model_name="MonitoringExceptionDigest",
                     unchanged="The checks, the systems and the issue tracker are unchanged; no ticket is raised and "
                               "nothing is fixed.")

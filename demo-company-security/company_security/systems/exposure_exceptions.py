"""Exposure management, the exception part: the exception rules SE-EX-1 to SE-EX-5, the accepted compensating
controls and the exception requests. One read checks a request against each rule, met or not met, and proposes an
expiry date. Nothing here grants or refuses an exception, or changes a finding.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_exposure_exceptions import LIMITS, MAX_RENEWALS
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("not met", "met", "proposed")
PROPOSALS = (
    "for the head of information security, refuse the request or return it to the requester for each rule marked not "
    "met",
    "for the head of information security, grant the exception to the proposed expiry date, or refuse it")
DRAFTS = {"memo_drafts": "exception_review_memos"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def request_or_404(ident: str) -> dict:
        r = d().get("ex_exception_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("exception request", ident.strip().upper(),
                            "Exposure management holds no exception request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def whole(r: dict) -> dict:
        f = d()["ex_findings"].get(r["finding_id"])
        v = d()["ex_vulnerabilities"][f["vulnerability_id"]] if f else None
        asset = d()["ex_assets"][f["asset_id"]] if f else None
        ke = next((k for k in d()["ex_known_exploited"].values() if v and k["vulnerability_id"] == v["id"]), None)
        rows = []
        # SE-EX-1, the finding
        if f is None:
            rows.append(measure("SE-EX-1", "The finding", "not met",
                                f"Exposure management holds no finding {r['finding_id']}.", r["id"]))
        elif ke:
            rows.append(measure("SE-EX-1", "The finding", "not met",
                                f"{f['id']} is {v['id']} {v['title']} on {asset['id']} {asset['name']}, and the "
                                f"vulnerability is on the known-exploited list ({ke['id']}): a known-exploited "
                                "finding gets no exception.", ke["id"]))
        else:
            rows.append(measure("SE-EX-1", "The finding", "met",
                                f"{f['id']} is {v['id']} {v['title']}, severity score {v['severity_score']}, on "
                                f"{asset['id']} {asset['name']}; it is {f['status']}, and the vulnerability is not on "
                                "the known-exploited list.", f["id"]))
        # SE-EX-2, the compensating controls
        controls = d()["ex_accepted_controls"]
        good = [c for c in r["claimed_controls"] if c["control_id"] in controls]
        bad = [c for c in r["claimed_controls"] if c["control_id"] not in controls]
        named_good = join(f"{c['control_id']} {controls[c['control_id']]['name']}" for c in good)
        if not r["claimed_controls"]:
            rows.append(measure("SE-EX-2", "Compensating controls", "not met",
                                "The request claims no compensating control.", r["id"]))
        elif bad:
            quoted = join("\"" + c["claim"].rstrip(".") + "\"" for c in bad)
            accepted = f" Accepted: {named_good}." if good else ""
            rows.append(measure("SE-EX-2", "Compensating controls", "not met",
                                f"{plural(len(bad), 'control')} claimed {'is' if len(bad) == 1 else 'are'} not on the "
                                f"list of accepted controls: {quoted}.{accepted}", r["id"], accepted=len(good)))
        else:
            rows.append(measure("SE-EX-2", "Compensating controls", "met",
                                f"Every control claimed is on the list of accepted controls: {named_good}.", r["id"],
                                accepted=len(good)))
        # SE-EX-3, how long
        limit_day = None
        if v:
            score = v["severity_score"]
            floor, most = next((lo, days) for lo, days in LIMITS if score >= lo)
            limit_day = (date.fromisoformat(r["requested_on"]) + timedelta(days=most)).isoformat()
            asked = days_between(r["requested_on"], r["requested_expiry"])
            why = (f"a severity score of {score} allows at most {most} days from the request, to "
                   f"{long_date(limit_day)}")
            if asked == most:
                rows.append(measure("SE-EX-3", "How long", "met",
                                    f"The request asks for {long_date(r['requested_expiry'])}, {asked} days from the "
                                    f"request: {why}, and exactly the limit is allowed.", v["id"], days=asked))
            elif asked < most:
                rows.append(measure("SE-EX-3", "How long", "met",
                                    f"The request asks for {long_date(r['requested_expiry'])}, {asked} days from the "
                                    f"request: {why}.", v["id"], days=asked))
            else:
                rows.append(measure("SE-EX-3", "How long", "not met",
                                    f"The request asks for {long_date(r['requested_expiry'])}, {asked} days from the "
                                    f"request, but {why}.", v["id"], days=asked))
        # SE-EX-4, renewal
        if not r["is_renewal"]:
            rows.append(measure("SE-EX-4", "Renewal", "met", "The request is a first exception, not a renewal.",
                                r["id"]))
        elif r["renewals_so_far"] >= MAX_RENEWALS:
            rows.append(measure("SE-EX-4", "Renewal", "not met",
                                f"The request is a renewal, and the exception was already renewed "
                                f"{plural(r['renewals_so_far'], 'time')}: an exception is renewed once at most.",
                                r["id"]))
        else:
            rows.append(measure("SE-EX-4", "Renewal", "met",
                                "The request is the first renewal of the exception, which is allowed.", r["id"]))
        # SE-EX-5, who asks
        if asset:
            who = named(d(), r["requested_by"])
            if r["requested_by"] == asset["owner_id"]:
                rows.append(measure("SE-EX-5", "Who asks", "met",
                                    f"{who} asks, and owns {asset['id']} {asset['name']}.", asset["id"]))
            else:
                rows.append(measure("SE-EX-5", "Who asks", "not met",
                                    f"{who} asks, but {asset['id']} {asset['name']} is owned by "
                                    f"{named(d(), asset['owner_id'])}.", asset["id"]))
        # SE-EX-6, the proposed expiry
        if f is None or ke:
            rows.append(measure("SE-EX-6", "Proposed expiry", "not met",
                                "No expiry date is proposed, because the finding may have no exception.", r["id"]))
        else:
            proposed = min(r["requested_expiry"], limit_day)
            how = ("the date the request asks for" if proposed == r["requested_expiry"] else
                   "the limit, in place of the later date the request asks for")
            rows.append(measure("SE-EX-6", "Proposed expiry", "proposed",
                                f"{long_date(proposed)}, {how}.", r["id"], expiry=proposed))
        facts = [("finding", r["finding_id"]), ("requested by", named(d(), r["requested_by"])),
                 ("requested on", long_date(r["requested_on"])), ("reason", r["reason"]),
                 ("requested expiry", long_date(r["requested_expiry"])),
                 ("rules not met", str(sum(1 for m in rows if m["standing"] == "not met" and m["item"] != "SE-EX-6")))]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system grants and refuses no exception: the head of information security decides.")}

    @reg(app, "get", "/exception-requests/rules", "get_exception_rules", "Get the exception rules",
         "Read the exception rules SE-EX-1 to SE-EX-5 of the vulnerability management standard, each with its id, title "
         "and words, with the accepted compensating controls and the most days an exception may last by severity "
         "score. It reviews no request.")
    def get_exception_rules():
        return listing(list(d().get("ex_exception_rules", {}).values()),
                       accepted_controls=list(d().get("ex_accepted_controls", {}).values()),
                       limits=[{"score_from": lo, "most_days": days} for lo, days in LIMITS],
                       sentence="The exception rules are SE-EX-1 to SE-EX-5: at most 30, 90 or 180 days.")

    rid_p = Path(..., description="The exception request's id, for example SEXR-9401.")

    @reg(app, "get", "/exception-requests/{request_id}/review", "get_exception_request_review",
         "Get one exception request checked against each rule",
         "Read one exception request whole, in one call, checked against each exception rule. First the request as "
         "held: its finding, who asks, the reason, the compensating controls claimed and the expiry asked for. Then, "
         "under added_by_the_company: the day of the review; the facts the reply opens with (finding, requested by, "
         "requested on, reason, requested expiry, rules not met); and measures, one for each rule SE-EX-1 to SE-EX-5 "
         "and the proposed expiry, each with a standing in the words of the marks (not met, met, proposed), a "
         "sentence, a source and the facts. Exactly the limit of days is allowed. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_exception_request_review(request_id: str = rid_p):
        return whole(request_or_404(request_id))

    draft_operations(app, st, path="/exception-requests/{request_id}/memos", id_name="request_id",
                     id_example="SEXR-9401", record_or_404=request_or_404, field="memo_drafts",
                     label="exception_review_memos", what="exception review memo",
                     list_op="list_exception_review_memos", save_op="save_exception_review_memo",
                     for_whom="head of information security", marks=MARKS, proposals=PROPOSALS,
                     item_words="an exception rule", model_name="ExceptionReviewMemo",
                     unchanged="The request and its finding are unchanged; no exception is granted or refused.")

"""Assets, the compliance part: the compliance rules IT-DC-1 to IT-DC-4, the exceptions on file and the compliance
scans of the plant's shared devices. One read measures every device a scan found. Nothing here approves, renews or ends
an exception, or changes a device.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import device_of
from ..seed_assets_compliance import CHECK_IN_DAYS, COMPLIANCE_LEAD, EXCEPTION_DAYS, exceptions
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("in order", "bring into compliance", "exception ended", "exception not valid", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover an exception",
             "for the IT compliance lead, an exception is not valid as it stands",
             "for the IT compliance lead, an exception has ended",
             "for the end-user computing engineer, bring the devices marked into compliance, or ask for an exception",
             "for the IT compliance lead, every device is in order")
DRAFTS = {"compliance_drafts": "compliance_exception_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def scan_or_404(ident: str) -> dict:
        s = d().get("as_compliance_scans", {}).get(ident.strip().upper())
        if s is None:
            raise not_found("compliance scan", ident.strip().upper(),
                            "The assets system holds no compliance scan with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return s

    def device_measure(did: str, day: str) -> dict:
        x = device_of(d(), did)
        if x is None:
            return measure(did, "no record", "rules silent",
                           f"The scan lists {did}, which the register does not hold. The rules cover the register's "
                           "devices and say nothing of a device it does not hold.", did)
        holder = x.get("assigned_to")
        title = x.get("location") or (named(d(), holder) if holder else x.get("status") or "no holder")
        keeper = f"Kept by {named(d(), x['kept_by'])}. " if x.get("kept_by") else ""
        last = x.get("last_check_in")
        since = days_between(last, day) if last else None
        faults = []
        if not x.get("encrypted"):
            faults.append("is not encrypted")
        if not x.get("managed"):
            faults.append("is not managed")
        if since is None:
            faults.append("has never checked in")
        elif since > CHECK_IN_DAYS:
            faults.append(f"last checked in {since} days before the scan, more than {CHECK_IN_DAYS}")
        mine = sorted((e for e in exceptions(d()).values() if e["device_id"] == did),
                      key=lambda e: (e["approved_on"], e["id"]))
        latest = mine[-1] if mine else None
        if not faults:
            seen = (f"last checked in exactly {CHECK_IN_DAYS} days before the scan, which is within the {CHECK_IN_DAYS}"
                    if since == CHECK_IN_DAYS else f"last checked in {plural(since, 'day')} before the scan")
            closing = f" {latest['id']} is on file and is no longer needed." if latest else ""
            return measure(did, title, "in order", f"{keeper}It is encrypted and managed and {seen}.{closing}", did)
        state = f"{keeper}It {join(faults)} (IT-DC-1)"
        if latest is None:
            return measure(did, title, "bring into compliance", f"{state}, and no exception is on file (IT-DC-2).", did,
                           kept_by=x.get("kept_by"))
        xid, approver = latest["id"], named(d(), latest["approved_by"])
        length = days_between(latest["approved_on"], latest["ends_on"])
        if latest["approved_by"] != COMPLIANCE_LEAD:
            return measure(did, title, "exception not valid",
                           f"{state}. {xid} was approved by {approver}; an exception is approved by the IT compliance "
                           "lead (IT-DC-2).", xid, kept_by=x.get("kept_by"))
        if length > EXCEPTION_DAYS:
            return measure(did, title, "exception not valid",
                           f"{state}. {xid} ends on {long_date(latest['ends_on'])}, {length} days after it was approved, "
                           f"more than {EXCEPTION_DAYS} (IT-DC-3).", xid, kept_by=x.get("kept_by"))
        left = days_between(day, latest["ends_on"])
        if left < 0:
            return measure(did, title, "exception ended",
                           f"{state}. {xid} ended on {long_date(latest['ends_on'])}, {plural(-left, 'day')} before the "
                           "scan, and holds no longer (IT-DC-4).", xid, kept_by=x.get("kept_by"))
        if latest.get("follows"):
            first = exceptions(d()).get(latest["follows"], latest)
            in_a_row = days_between(first["approved_on"], latest["ends_on"])
            return measure(did, title, "rules silent",
                           f"{state}. {xid}, approved by {approver} on {long_date(latest['approved_on'])}, follows "
                           f"{latest['follows']} for the same device: {in_a_row} days of exception in a row. The rules "
                           f"limit an exception to {EXCEPTION_DAYS} days and say nothing of one that follows another.", xid,
                           kept_by=x.get("kept_by"))
        if left == 0:
            until = f"{long_date(latest['ends_on'])}, the day of the scan, which still holds"
        elif length == EXCEPTION_DAYS:
            until = (f"{long_date(latest['ends_on'])}, exactly {EXCEPTION_DAYS} days after it was approved, which is "
                     "allowed")
        else:
            until = long_date(latest["ends_on"])
        return measure(did, title, "in order",
                       f"{state}. {xid}, approved by {approver} on {long_date(latest['approved_on'])}, holds until "
                       f"{until}.", xid, kept_by=x.get("kept_by"))

    def whole(s: dict) -> dict:
        measures = [device_measure(i, s["scanned_on"]) for i in s.get("devices_found", [])]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        scope = f"the shared devices of the {s['place']}"
        facts = [("scanned", scope), ("devices the scan found", str(len(measures))), ("in order", str(count["in order"])),
                 ("to bring into compliance", str(count["bring into compliance"])),
                 ("exceptions ended", str(count["exception ended"])),
                 ("exceptions not valid", str(count["exception not valid"])),
                 ("scanned on", long_date(s["scanned_on"])), ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures, scanned=scope,
            decision_note="The system approves, renews and ends no exception: the IT compliance lead decides.")}

    @reg(app, "get", "/device-compliance/rules", "get_compliance_rules", "Get the compliance rules",
         "Read the compliance rules IT-DC-1 to IT-DC-4, each with its id, title and words and the clause of the IT policy "
         "it comes from, the days in which a device checks in and the most days an exception runs. It judges no device.")
    def get_compliance_rules():
        return listing(list(d().get("as_compliance_rules", {}).values()), check_in_days=CHECK_IN_DAYS,
                       exception_days=EXCEPTION_DAYS, sentence="The compliance rules are IT-DC-1 to IT-DC-4.")

    @reg(app, "get", "/compliance-exceptions", "list_compliance_exceptions", "List the exceptions on file",
         "List every exception on file: id, device_id, what it is an exception from, the reason, who asked, who approved "
         "it and when, the day it ends, and the exception it follows, if any. No filter. It reads only and judges none.")
    def list_compliance_exceptions():
        items = list(exceptions(d()).values())
        return listing(items, sentence=f"{len(items)} exceptions are on file.")

    sid_p = Path(..., description="The compliance scan's id, for example DCS-8301.")

    @reg(app, "get", "/compliance-scans/{compliance_scan_id}/review", "get_compliance_scan_review",
         "Get one compliance scan with every device it found measured",
         "Read one compliance scan whole, in one call, with each device it found measured. First the scan as run: the "
         "place, the day and the ids of the devices it found. Then, under added_by_the_company: the day of the review; "
         "the facts the reply opens with (scanned, devices the scan found, in order, to bring into compliance, exceptions "
         "ended, exceptions not valid, scanned on, status); and measures, one for each device in the scan's order, with "
         "its place, a standing in the words of the marks (in order, bring into compliance, exception ended, exception "
         "not valid, rules silent), a sentence that names who keeps the device and the rule it fails, and a source. A "
         "check-in exactly 30 days before the scan is within; an end date exactly 90 days after the approval is allowed; "
         "an exception that ends on the day of the scan still holds. The read changes nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_compliance_scan_review(compliance_scan_id: str = sid_p):
        return whole(scan_or_404(compliance_scan_id))

    draft_operations(app, st, path="/compliance-scans/{compliance_scan_id}/lists", id_name="compliance_scan_id",
                     id_example="DCS-8301", record_or_404=scan_or_404, field="compliance_drafts",
                     label="compliance_exception_lists", what="compliance exception list",
                     list_op="list_compliance_exception_lists", save_op="save_compliance_exception_list",
                     for_whom="IT compliance lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a device the scan found", model_name="ComplianceExceptionList",
                     unchanged="The scan, the devices and the exceptions are unchanged; no exception is approved, renewed "
                               "or ended, no device is changed and no one is told.")

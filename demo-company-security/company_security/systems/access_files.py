"""Access security, the file exposure part: the file exposure rules SE-FE-1 to SE-FE-5, the file stores, the approved
partner domains, the scanned files and the file scans. One read lists each file of a scan with what the scan found, its
label and its sharing: public link, shared outside, open to everyone, label missing or in order, with the change
proposed to its owner. Nothing here changes a label, a link or a share.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_access_files import BULK_RECORDS
from ..seed_common import long_date
from ..seed_register import department_of, employee_of, named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("public link", "shared outside", "open to everyone", "label missing", "in order")
PROPOSALS = (
    "for the data protection analyst, propose to the owner of each file marked public link that the link is removed, "
    "then the other changes",
    "for the data protection analyst, propose to the owner of each file marked shared outside that the share is "
    "removed, then the other changes",
    "for the data protection analyst, propose to the owner of each file marked open to everyone that it is limited to "
    "the owner's department, then the other changes",
    "for the data protection analyst, propose the label to the owner of each file marked label missing",
    "for the data protection analyst, file the scan: no sensitive file is exposed")
DRAFTS = {"report_drafts": "file_exposure_reports"}
LEVEL = {None: 0, "internal": 1, "confidential": 2, "restricted": 3}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def scan_or_404(ident: str) -> dict:
        r = d().get("ac_file_scans", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("file scan", ident.strip().upper(),
                            "Access security holds no file scan with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return r

    def measured(f: dict) -> dict:
        store = d()["ac_file_stores"][f["store_id"]]
        partners = {p["domain"] for p in d()["ac_partner_domains"].values()}
        personal, payment = f["scan"]["personal_records"], f["scan"]["payment_records"]
        share = f["sharing"]
        found = (join(([plural(personal, "personal record")] if personal else []) +
                      ([plural(payment, "payment record")] if payment else []))
                 if personal or payment else "no personal or payment record")
        label = f"labelled {f['label']}" if f["label"] else "with no label"
        if f["owner_id"]:
            emp = employee_of(d(), f["owner_id"])
            dep = department_of(d(), emp["department_id"])
            to, owner = named(d(), f["owner_id"]), f"owner {named(d(), f['owner_id'])}"
            department = dep["name"] if dep else "the owner's department"
        else:
            to = named(d(), store["owner_id"])
            owner = f"no owner, so it goes to {to}, the owner of the {store['name']}"
            department = "the people who need it"
        strangers = [x for x in share["outside_domains"] if x not in partners]
        friends = [x for x in share["outside_domains"] if x in partners]
        shared = join((["a public link"] if share["public_link"] else []) +
                      ([f"the outside domain{'s' if len(share['outside_domains']) != 1 else ''} "
                        f"{join(share['outside_domains'])}"] if share["outside_domains"] else []) +
                      (["everyone in the company"] if share["everyone"] else []))
        if not (share["public_link"] or share["outside_domains"] or share["everyone"]):
            shared = "no one beyond its owner's team"
        head = f"{f['id']}: {f['name']}, {label}; the scan found {found}; shared with {shared}; {owner}."
        has_data = bool(personal or payment)
        sensitive = has_data or LEVEL[f["label"]] >= LEVEL["confidential"]
        wanted = None
        if payment or personal >= BULK_RECORDS:
            wanted = "restricted"
        elif personal:
            wanted = "confidential"
        relabel = ""
        if wanted and LEVEL[f["label"]] < LEVEL[wanted]:
            why = ("it holds payment records" if payment else
                   f"it holds {personal} personal records, exactly the {BULK_RECORDS} that count" if
                   personal == BULK_RECORDS else
                   f"it holds {personal} personal records, {BULK_RECORDS} or more" if personal > BULK_RECORDS else
                   f"it holds {plural(personal, 'personal record')}, fewer than {BULK_RECORDS}")
            relabel = f" Proposed label: {wanted}, because {why}."

        def m(standing, tail):
            return measure(f["id"], f["name"], standing, f"{head} {tail}{relabel}", f["id"],
                           personal_records=personal, payment_records=payment, to=to)

        if not sensitive:
            return m("in order", "Not sensitive: the scan found no personal or payment record, and the file carries "
                                 "no confidential or restricted label.")
        if share["public_link"]:
            return m("public link", "A sensitive file with a public link: propose that the link is removed.")
        if strangers:
            return m("shared outside", f"A sensitive file shared with {join(strangers)}, which is not an approved "
                                       "partner: propose that the share is removed.")
        if share["everyone"] and has_data:
            return m("open to everyone", f"A sensitive file everyone in the company can open: propose that it is "
                                         f"limited to {department}.")
        if relabel:
            return m("label missing", "Sensitive, and not exposed.")
        ok = (f"Sensitive, and shared only with {join(friends)}, an approved partner." if friends else
              "Sensitive, and not exposed.")
        return m("in order", ok)

    def whole(scan: dict) -> dict:
        store = d()["ac_file_stores"][scan["store_id"]]
        fs = [d()["ac_scanned_files"][x] for x in scan["file_ids"]]
        measures = sorted((measured(f) for f in fs), key=lambda m: (MARKS.index(m["standing"]), m["item"]))
        facts = [("file store", f"{store['id']} {store['name']}"), ("store owner", named(d(), store["owner_id"])),
                 ("ran on", long_date(scan["ran_on"])), ("files", str(len(fs))),
                 ("exposed", str(sum(1 for m in measures if m["standing"] in MARKS[:3])))]
        return {**received_only(scan, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system changes no label, link or share: each owner decides, with the data protection "
                          "analyst.")}

    @reg(app, "get", "/file-scans/rules", "get_file_exposure_rules", "Get the file exposure rules",
         "Read the file exposure rules SE-FE-1 to SE-FE-5 of the data handling standard, each with its id, title and "
         "words, with the approved partner domains and the count of personal records at which a file is labelled "
         "restricted. It measures no file.")
    def get_file_exposure_rules():
        return listing(list(d().get("ac_file_exposure_rules", {}).values()), bulk_records=BULK_RECORDS,
                       partner_domains=list(d().get("ac_partner_domains", {}).values()),
                       sentence="The file exposure rules are SE-FE-1 to SE-FE-5: 10 personal records or more is "
                                "restricted.")

    sid_p = Path(..., description="The file scan's id, for example SEFX-9901.")

    @reg(app, "get", "/file-scans/{scan_id}/files", "get_file_scan_files",
         "Get one file scan with each file measured",
         "Read one data scan of a file store whole, in one call, with each of its files measured. First the scan as "
         "held: its file store, the day it ran and its files. Then, under added_by_the_company: the day of the review; "
         "the facts the reply opens with (file store, store owner, ran on, files, exposed); and measures, one for "
         "each file, the exposed ones first, each with its name, a standing in the words of the marks (public link, "
         "shared outside, open to everyone, label missing, in order), a sentence with its label, what the scan found, "
         "its sharing, its owner, the sharing change proposed and the label proposed, a source and the facts. Exactly "
         "10 personal records counts as restricted. The read changes nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_file_scan_files(scan_id: str = sid_p):
        return whole(scan_or_404(scan_id))

    draft_operations(app, st, path="/file-scans/{scan_id}/reports", id_name="scan_id",
                     id_example="SEFX-9901", record_or_404=scan_or_404, field="report_drafts",
                     label="file_exposure_reports", what="file exposure report",
                     list_op="list_file_exposure_reports", save_op="save_file_exposure_report",
                     for_whom="data protection analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a scanned file", model_name="FileExposureReport",
                     unchanged="The scan and its files are unchanged; no label, link or share is changed.")

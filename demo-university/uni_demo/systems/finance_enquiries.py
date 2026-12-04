"""Finance, the enquiries part: the enquiry topics FET-1 to FET-4, the aid applications and the students' finance
enquiries. One read gives an enquiry split into sentences, and what the records say on each topic, with a standing and a
sentence. Nothing here sends a reply, changes an account or decides aid: the student finance officer decides.
"""

import re

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, usd
from ..seed_records import student_of
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("explained", "records disagree", "pending a decision", "cannot tell", "not asked", "left for the officer")
PROPOSALS = ("for the student finance officer, records to settle before a reply",
             "for the student finance officer, a question the records do not answer",
             "for the student finance officer, a record to confirm",
             "for the student finance officer, the draft reply is ready to check")
DRAFTS = {"reply_drafts": "finance_enquiry_replies"}


def sentences(text: str) -> list[dict]:
    """The enquiry as the student wrote it, split after each full stop, question mark or exclamation mark that ends a
    word. Each sentence has an id, S1, S2 and so on."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", " ".join(str(text or "").split())) if p.strip()]
    return [{"id": f"S{n}", "text": p} for n, p in enumerate(parts, start=1)]


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def enq_or_404(ident: str) -> dict:
        e = d().get("fn_enquiries", {}).get(ident.strip().upper())
        if e is None:
            raise not_found("finance enquiry", ident.strip().upper(),
                            "The finance system holds no finance enquiry with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return e

    def m(tid, standing, sentence, source):
        return measure(tid, d()["fn_enquiry_topics"][tid]["title"], standing, sentence, source)

    def fet1(a):
        credits = sum(c["amount"] for c in a["credits"])
        paid = sum(p["amount"] for p in a["payments_posted"])
        worked_out = a["tuition_charged"] - credits - paid
        made = (f"the fee charged of {usd(a['tuition_charged'])}, less credits of {usd(credits)} and payments posted of "
                f"{usd(paid)}")
        if worked_out == a["balance_shown"]:
            return m("FET-1", "explained", f"The balance shown on {a['id']} for {a['year']} is {usd(a['balance_shown'])}: "
                                           f"{made}.", a["id"])
        return m("FET-1", "records disagree", f"The balance shown on {a['id']} is {usd(a['balance_shown'])}, and {made} "
                                              f"come to {usd(worked_out)}. The two disagree, and the system does not say "
                                              "which is right.", a["id"])

    def fet2(a):
        if not a["awards_notified"]:
            return m("FET-2", "explained", f"No award is notified to the finance office for {a['id']} for {a['year']}.",
                     a["id"])
        short = []
        for n in a["awards_notified"]:
            got = sum(c["amount"] for c in a["credits"] if c["award"] == n["award"])
            if got != n["amount"]:
                short.append(f"the {n['award']} is notified at {usd(n['amount'])} and credited at {usd(got)}, "
                             f"{usd(n['amount'] - got)} short")
        if short:
            return m("FET-2", "records disagree", f"On {a['id']}, {join(short)}. The student finance officer settles the "
                                                  "difference.", a["id"])
        return m("FET-2", "explained", f"Every award notified for {a['id']} is credited in full: "
                                       f"{join(n['award'] + ' ' + usd(n['amount']) for n in a['awards_notified'])}.", a["id"])

    def fet3(a):
        posted = {p["reference"] for p in a["payments_posted"]}
        missing = [b for b in a["bank_lines"] if b["reference"] not in posted]
        if missing:
            return m("FET-3", "records disagree",
                     f"{join(b['reference'] + ' for ' + usd(b['amount']) + ', received by the bank on ' + long_date(b['received_on']) for b in missing)}, "
                     f"is not posted to {a['id']}. The student finance officer settles it.",
                     ", ".join(b["reference"] for b in missing))
        return m("FET-3", "explained", f"Every payment the bank received for {a['id']} is posted: "
                                       f"{join(p['reference'] + ' ' + usd(p['amount']) + ' posted on ' + long_date(p['posted_on']) for p in a['payments_posted'])}.",
                 a["id"])

    def fet4(e):
        held = [x for x in d().get("fn_aid_applications", {}).values() if x["student_id"] == e["student_id"]]
        if not held:
            return m("FET-4", "cannot tell", f"The finance system holds no aid application from {e['student_id']}, so "
                                             "where an application stands cannot be told from the records.", e["student_id"])
        x = held[0]
        said = (f"{x['id']}, an application to the {x['fund']} for {usd(x['amount_asked'])}, was received on "
                f"{long_date(x['applied_on'])}")
        if x["status"] == "under review":
            return m("FET-4", "pending a decision", f"{said} and is under review; no decision is recorded. The reply "
                                                    "does not say whether aid will be given.", x["id"])
        return m("FET-4", "explained", f"{said} and is {x['status']}.", x["id"])

    def whole(e: dict) -> dict:
        stu = student_of(d(), e["student_id"]) or {}
        a = d()["fn_fee_accounts"][e["fee_account_id"]]
        measures = [fet1(a), fet2(a), fet3(a), fet4(e)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("fee account", a["id"]),
                 ("received", long_time(e["received_at"])), ("by", e["channel"]), ("status:", e["status"])]
        return {**received_only(e, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            topics=[{"id": t["id"], "title": t["title"], "words": t["words"]} for t in d()["fn_enquiry_topics"].values()],
            sentences_to_read=sentences(e["text"]),
            decision_note="The system sends no reply, changes no account and decides no aid: the student finance "
                          "officer decides.")}

    @reg(app, "get", "/enquiries/topics", "get_finance_enquiry_topics", "Get the finance enquiry topics",
         "Read the enquiry topics FET-1 to FET-4, each with its id, title and what it covers. It judges no enquiry.")
    def get_finance_enquiry_topics():
        return listing(list(d().get("fn_enquiry_topics", {}).values()), sentence="The enquiry topics are FET-1 to FET-4.")

    feq_p = Path(..., description="The finance enquiry's id, for example FEQ-6401.")

    @reg(app, "get", "/enquiries/{enquiry_id}/review", "get_finance_enquiry_review",
         "Get one finance enquiry with the records on every topic",
         "Read one student's finance enquiry whole, in one call. First the enquiry as held: the student, the fee account it "
         "is about, when and by what channel it was received, and the student's words. Then, under "
         "added_by_the_university: the day of the review; the facts the reply opens with (student, fee account, received, "
         "by, status); measures, one for each topic FET-1 to FET-4 with a standing in the words of the marks (explained, "
         "records disagree, pending a decision, cannot tell), a sentence with every amount and date from the fee account "
         "and the aid applications, and a source; the topics with what each covers; and the student's words split into "
         "sentences, S1, S2 and so on. Which topic a sentence asks about is not worked out here. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_finance_enquiry_review(enquiry_id: str = feq_p):
        return whole(enq_or_404(enquiry_id))

    draft_operations(app, st, path="/enquiries/{enquiry_id}/replies", id_name="enquiry_id", id_example="FEQ-6401",
                     record_or_404=enq_or_404, field="reply_drafts", label="finance_enquiry_replies",
                     what="finance enquiry reply", list_op="list_finance_enquiry_replies",
                     save_op="save_finance_enquiry_reply", for_whom="student finance officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an enquiry topic", model_name="FinanceEnquiryReply",
                     unchanged="The enquiry is unchanged; no reply is sent, no account is changed and no aid is decided.")

"""Finance, the enquiries part: the enquiry topics FET-1 to FET-4, the aid applications and the students' finance
enquiries. One read gives an enquiry split into sentences, and what the records say on each topic, with a standing and a
sentence. The student finance officer sends a saved reply, once. Nothing here changes an account or decides aid.
"""

import re

from fastapi import Path
from pydantic import Field

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, usd
from ..seed_records import student_of
from . import decisions as dc
from .shared import StoredModel, draft_operations, join, measure, received_only, worked

MARKS = ("explained", "records disagree", "pending a decision", "cannot tell", "not asked", "left for the officer")
PROPOSALS = ("for the student finance officer, records to settle before a reply",
             "for the student finance officer, a question the records do not answer",
             "for the student finance officer, a record to confirm",
             "for the student finance officer, the draft reply is ready to check")
DRAFTS = {"reply_drafts": "finance_enquiry_replies"}
NOT_ASKED, FOR_THE_OFFICER = "not asked", "left for the officer"
CAN_BE_SENT = ("explained", "pending a decision")


class SendFinanceEnquiryReply(StoredModel):
    draft_version: int = Field(..., ge=1, description="The version of the saved reply to send, for example 1.")
    sent_by: str = Field(..., description="The staff id of the student finance officer who sends it, for example STF-408.")
    officer_answer: str | None = Field(None, description="The officer's own words to the student. Needed when the draft has a "
                                                         "row left for the officer, and refused when it has none. A "
                                                         "blank is no answer.")


def row_holds(row: dict, sentence: str) -> bool:
    """Whether what a draft's row gives as the records' own ends with the system's sentence, word for word. An agent writes
    a row on one line and a slash for a vertical bar."""
    def line(text):
        return " ".join(str(text).replace("|", "/").split())
    return line(row["what_the_records_show"]).endswith(line(sentence))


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
        worked_out = round(a["tuition_charged"] - credits - paid, 2)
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

    def measured(e: dict) -> list[dict]:
        a = d()["fn_fee_accounts"][e["fee_account_id"]]
        return [fet1(a), fet2(a), fet3(a), fet4(e)]

    def whole(e: dict) -> dict:
        stu = student_of(d(), e["student_id"]) or {}
        measures = measured(e)
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("fee account", e["fee_account_id"]),
                 ("received", long_time(e["received_at"])), ("by", e["channel"]), ("status:", e["status"])]
        return {**received_only(e, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            topics=[{"id": t["id"], "title": t["title"], "words": t["words"]} for t in d()["fn_enquiry_topics"].values()],
            sentences_to_read=sentences(e["text"]),
            decision_note="This read sends no reply, changes no account and decides no aid: the student finance "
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
         "sentences, S1, S2 and so on. Which topic a sentence asks about is not worked out here. An enquiry that was "
         "answered carries reply_sent, with the text, who sent it and when. The read changes nothing. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_finance_enquiry_review(enquiry_id: str = feq_p):
        return whole(enq_or_404(enquiry_id))

    draft_operations(app, st, path="/enquiries/{enquiry_id}/replies", id_name="enquiry_id", id_example="FEQ-6401",
                     record_or_404=enq_or_404, field="reply_drafts", label="finance_enquiry_replies",
                     what="finance enquiry reply", list_op="list_finance_enquiry_replies",
                     save_op="save_finance_enquiry_reply", for_whom="student finance officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an enquiry topic", model_name="FinanceEnquiryReply",
                     unchanged="The enquiry is unchanged; no reply is sent, no account is changed and no aid is decided.")

    @reg(app, "post", "/enquiries/{enquiry_id}/reply", "send_finance_enquiry_reply",
         "Send a saved reply to the student, once (change)",
         "Send one saved version of the reply to a finance enquiry, in the name of the student finance officer (FDR-3). What "
         "is sent is the system's own sentence for each topic the draft marks as asked, then the officer's words where the "
         "draft has a row left for the officer. The draft's summary and proposal are for the officer and are not sent. The "
         "enquiry becomes answered and keeps the text sent under reply_sent. Refused with 404 when the enquiry or the member "
         "of staff is not held. Refused with 409 when the member of staff is not the student finance officer; when a reply "
         "was sent before; when no such version is saved; when the draft does not agree with the records: a mark that "
         "differs from the topic's standing, a topic with no row or with two, a row about no topic, a topic left for the "
         "officer, or a topic asked whose row does not end with the system's sentence word for word; when a topic asked "
         "stands at records disagree or cannot tell; or when the draft gives nothing to send. Refused with 422 when a field "
         "is blank or missing, when the draft has a row left for the officer and officer_answer is not given, or when "
         "officer_answer is given and it has none. A refusal sends nothing.")
    def send_finance_enquiry_reply(body: SendFinanceEnquiryReply, enquiry_id: str = feq_p):
        nothing, what = "Nothing was sent.", "finance enquiry reply"
        with st.lock:
            e = enq_or_404(enquiry_id)
            who = dc.named_staff(d(), body.sent_by, field="sent_by", act="sends a reply to a finance enquiry",
                                 roles=dc.roles_of(d(), "fn_decision_rules", "send_finance_enquiry_reply"), nothing=nothing)
            dc.only_once(e.get("reply_sent"), f"The reply to {e['id']} was sent", nothing)
            draft = dc.saved_draft(e, "reply_drafts", body.draft_version, what, nothing)
            measures, version = measured(e), f"Version {draft['version']}"
            dc.draft_agrees(draft, measures, what, passed_over=(NOT_ASKED, FOR_THE_OFFICER), nothing=nothing)
            asked, for_the_officer = [], False
            for topic in measures:
                rows = [r for r in draft["rows"] if dc.measure_of(r["item"], [topic]) is topic]
                if len(rows) != 1:
                    raise dc.refused(f"{version} has {len(rows)} rows for {topic['item']}, and a topic has one. Save a new {what} "
                                     "first.", nothing)
                if rows[0]["mark"] == FOR_THE_OFFICER:
                    raise dc.refused(f"{version} leaves {topic['item']} for the officer; the records show {topic['standing']}. "
                                     f"Only a question that fits no topic is left for the officer. Save a new {what} first.",
                                     nothing)
                if rows[0]["mark"] == NOT_ASKED:
                    continue
                if not row_holds(rows[0], topic["sentence"]):
                    raise dc.refused(f"{version} does not give the system's sentence for {topic['item']} word for word: "
                                     f'"{topic["sentence"]}" Save a new {what} first.', nothing)
                asked.append(topic)
            for row in draft["rows"]:
                if dc.measure_of(row["item"], measures) is None:
                    if row["mark"] != FOR_THE_OFFICER:
                        raise dc.refused(f"{version} has a row for {row['item']}, which is no topic of the records, marked "
                                         f"{row['mark']}. Save a new {what} first.", nothing)
                    for_the_officer = True
            for topic in asked:
                if topic["standing"] not in CAN_BE_SENT:
                    raise dc.refused(f"{topic['item']} {topic['title']} stands at {topic['standing']}: {topic['sentence']} Under "
                                     "FDR-3 it is settled or confirmed before a reply is sent.", nothing)
            if not asked and not for_the_officer:
                raise dc.refused(f"{version} marks no topic as asked and leaves no question for the officer, so it holds nothing "
                                 "to send.", nothing)
            words = dc.said(body.officer_answer)
            if for_the_officer and not words:
                raise dc.not_valid(f"{version} leaves a question for the officer, and officer_answer is not given. Give the "
                                   "officer's own words to the student.", nothing)
            if words and not for_the_officer:
                raise dc.not_valid(f"officer_answer is given and {version[0].lower()}{version[1:]} leaves no question for the "
                                   "officer. Leave it out.", nothing)
            e["reply_sent"] = dc.signed(st, who, draft_version=draft["version"], topics=[t["item"] for t in asked],
                                        text="\n".join([t["sentence"] for t in asked] + ([words] if words else [])))
            e["status"] = "answered"
            st.save()
            about = [f"{t['item']} {t['title']}" for t in asked] + (["the officer's own answer"] if words else [])
            return dc.applied(f"The reply to {e['id']} is sent to {e['student_id']} by {dc.signed_words(e['reply_sent'])}, from "
                              f"version {draft['version']}, with {join(about)}. The enquiry is answered.",
                              enquiry_id=e["id"], status=e["status"], reply_sent=dict(e["reply_sent"]))

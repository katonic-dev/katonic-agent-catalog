"""Admissions, the applicant enquiries part: the enquiry topics AET-1 to AET-4 and the applicants' enquiries. One read
gives an enquiry split into sentences, and what the records say on each topic, with a standing and a sentence. Nothing
here sends a reply, changes an application or says whether an offer will be made: the admissions officer decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_admissions import DOCUMENTS, intake_dates
from ..seed_common import long_date, long_time
from ..seed_records import programme_of
from .finance_enquiries import sentences
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("explained", "pending a decision", "cannot tell", "not asked", "left for the officer")
PROPOSALS = ("for the admissions officer, a question the records do not answer",
             "for the admissions officer, a record to confirm",
             "for the admissions officer, the draft reply is ready to check")
DRAFTS = {"reply_drafts": "applicant_enquiry_replies"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def enq_or_404(ident: str) -> dict:
        e = d().get("ad_enquiries", {}).get(ident.strip().upper())
        if e is None:
            raise not_found("applicant enquiry", ident.strip().upper(),
                            "The admissions system holds no applicant enquiry with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return e

    def m(tid, standing, sentence, source):
        return measure(tid, d()["ad_enquiry_topics"][tid]["title"], standing, sentence, source)

    def application(e):
        return d().get("ad_applications", {}).get(e["application_id"] or "")

    def prog_words(pid):
        p = programme_of(d(), pid) or {}
        return f"{p.get('id')} {p.get('name')}"

    def entry(pid):
        return d()["ad_programme_entry"]["entry of " + pid]

    def aet1(e):
        a = application(e)
        if a is None:
            return m("AET-1", "cannot tell", f"The admissions system holds no application from {e['enquirer_name']}, so "
                                             "where an application stands cannot be told from the records.", e["id"])
        said = f"{a['id']}, to {prog_words(a['programme_id'])}, was received on {long_date(a['received_at'][:10])}"
        if a["status"] == "received, awaiting a decision":
            return m("AET-1", "pending a decision", f"{said} and is awaiting a decision; no decision is recorded. The "
                                                    "reply does not say whether an offer will be made.", a["id"])
        return m("AET-1", "explained", f"{said} and is {a['status']}.", a["id"])

    def aet2(e):
        pid = e["programme_id"]
        x = entry(pid)
        level = (programme_of(d(), pid) or {}).get("level", "")
        english = "6.5" if level.startswith("postgraduate") else "6.0"
        parts = [f"an overall result of at least {x['minimum_overall']} points out of 100 (ER-1)"]
        if x["required_subject"]:
            parts.append(f"a result in {x['required_subject']} of at least {x['minimum_subject']} (ER-2)")
        parts.append(f"for a qualification not taken in Meridia, an English language test score of at least {english} "
                     "overall (ER-3)")
        parts.append("an academic transcript, a personal statement and a reference (ER-4)")
        if x["portfolio"]:
            parts.append("a portfolio (ER-7)")
        return m("AET-2", "explained", f"The entry requirements of {prog_words(pid)} are: {'; '.join(parts[:-1])}; and {parts[-1]}.",
                 "entry of " + pid)

    def aet3(e):
        pid = e["programme_id"]
        days = intake_dates(st.settings.university_today)
        today = st.settings.university_today.isoformat()
        if entry(pid)["portfolio"]:
            close, which = days["early_closing_date"], "asks for a portfolio, so its closing date is the early closing date"
        else:
            close, which = days["closing_date"], "asks for no portfolio, so its closing date is the main closing date"
        passed = "which has passed" if close < today else "which has not passed"
        return m("AET-3", "explained", f"{prog_words(pid)} {which}, {long_date(close)}, {passed}. The programme starts on "
                                       f"{long_date(days['start_date'])}.", "the intake dates")

    def aet4(e):
        a = application(e)
        if a is None:
            return m("AET-4", "cannot tell", f"The admissions system holds no application from {e['enquirer_name']}, so "
                                             "what was received cannot be told from the records.", e["id"])
        got = [x for x in DOCUMENTS if x in a["documents_attached"]]
        missing = [x for x in DOCUMENTS if x not in a["documents_attached"]]
        said = f"{a['id']} carries {join(got)}"
        if missing:
            said += f"; {join(missing)} {'is' if len(missing) == 1 else 'are'} not attached"
        if entry(a["programme_id"])["portfolio"]:
            said += "; the portfolio is received" if a.get("portfolio_received") else "; no portfolio is received"
        return m("AET-4", "explained", said + ".", a["id"])

    def whole(e: dict) -> dict:
        measures = [aet1(e), aet2(e), aet3(e), aet4(e)]
        facts = [("enquirer", e["enquirer_name"]), ("programme", prog_words(e["programme_id"])),
                 ("application", e["application_id"] or "none held"), ("received", long_time(e["received_at"])),
                 ("by", e["channel"]), ("status:", e["status"])]
        return {**received_only(e, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            topics=[{"id": t["id"], "title": t["title"], "words": t["words"]} for t in d()["ad_enquiry_topics"].values()],
            sentences_to_read=sentences(e["text"]),
            decision_note="The system sends no reply, changes no application and says nothing of whether an offer will "
                          "be made: the admissions officer decides.")}

    @reg(app, "get", "/enquiries/topics", "get_applicant_enquiry_topics", "Get the applicant enquiry topics",
         "Read the enquiry topics AET-1 to AET-4, each with its id, title and what it covers. It judges no enquiry.")
    def get_applicant_enquiry_topics():
        return listing(list(d().get("ad_enquiry_topics", {}).values()),
                       sentence="The applicant enquiry topics are AET-1 to AET-4.")

    aeq_p = Path(..., description="The applicant enquiry's id, for example AEQ-6801.")

    @reg(app, "get", "/enquiries/{enquiry_id}/review", "get_applicant_enquiry_review",
         "Get one applicant enquiry with the records on every topic",
         "Read one applicant's enquiry whole, in one call. First the enquiry as held: the enquirer, the programme it is "
         "about, the application where one is held, when and by what channel it was received, and the applicant's words. "
         "Then, under added_by_the_university: the day of the review; the facts the reply opens with (enquirer, "
         "programme, application, received, by, status); measures, one for each topic AET-1 to AET-4 with a standing in "
         "the words of the marks (explained, pending a decision, cannot tell), a sentence with every figure and date from "
         "the application, the entry requirements and the intake dates, and a source; the topics with what each covers; "
         "and the applicant's words split into sentences, S1, S2 and so on. Which topic a sentence asks about is not "
         "worked out here. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_applicant_enquiry_review(enquiry_id: str = aeq_p):
        return whole(enq_or_404(enquiry_id))

    draft_operations(app, st, path="/enquiries/{enquiry_id}/replies", id_name="enquiry_id", id_example="AEQ-6801",
                     record_or_404=enq_or_404, field="reply_drafts", label="applicant_enquiry_replies",
                     what="applicant enquiry reply", list_op="list_applicant_enquiry_replies",
                     save_op="save_applicant_enquiry_reply", for_whom="admissions officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an enquiry topic", model_name="ApplicantEnquiryReply",
                     unchanged="The enquiry is unchanged; no reply is sent, no application is changed and nothing is "
                               "said of whether an offer will be made.")

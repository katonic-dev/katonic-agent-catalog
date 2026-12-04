"""Mail protection, the reply part: the verdicts the security analysts confirmed and the reports of each campaign. One read
drafts the reply to each employee who reported a campaign, in the approved wording for the confirmed verdict. Nothing here
sends a reply or changes a verdict.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_mail import SET as WORDINGS
from ..seed_register import name_of, named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("no approved wording", "already replied", "one reply covers it", "reply drafted")
PROPOSALS = ("for the security analyst, no approved wording fits the verdict: write the replies by hand",
             "for the security analyst, send the replies as drafted")
DRAFTS = {"reply_drafts": "reporter_replies"}
RULES = [
    ("SE-RR-1", "Approved wording", "Each employee who reported the campaign gets a reply in the approved wording for the "
     "confirmed verdict."),
    ("SE-RR-2", "One reply for each person", "A person who reported the campaign twice gets one reply."),
    ("SE-RR-3", "No second reply", "A person already sent a reply gets no second one."),
    ("SE-RR-4", "No wording", "A verdict with no approved wording gets no drafted reply: the analyst writes it."),
]


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def verdict_or_404(ident: str) -> dict:
        r = d().get("ml_confirmed_verdicts", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("confirmed verdict", ident.strip().upper(),
                            "Mail protection holds no confirmed verdict with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def wording_of(verdict: str) -> dict | None:
        return next((w for w in d().get(WORDINGS, {}).values() if w["verdict"] == verdict), None)

    def whole(v: dict) -> dict:
        reports = sorted((r for r in d().get("ml_campaign_reports", {}).values()
                          if r["sender_address"] == v["sender_address"] and r["subject"] == v["subject"]),
                         key=lambda r: (r["reported_at"], r["id"]))
        w = wording_of(v["verdict"])
        seen: dict = {}
        measures = []
        for r in reports:
            who = named(d(), r["reported_by"])
            head = f"{r['id']}: {who} reported it on {long_time(r['reported_at'])}"

            def m(standing, sentence, r=r):
                return measure(r["id"], name_of(d(), r["reported_by"]) or r["reported_by"], standing, sentence,
                               r["id"] + (f"; {w['id']}" if w else ""), reported_by=r["reported_by"])

            if w is None:
                measures.append(m("no approved wording",
                                  f"{head}. The verdict {v['verdict']} has none of the approved reply wordings, which "
                                  "are for phishing, spam, safe and simulation: no reply is drafted."))
            elif r["replied_on"]:
                measures.append(m("already replied", f"{head}, and a reply was sent on {long_date(r['replied_on'])}: "
                                                     "no second reply is drafted."))
            elif r["reported_by"] in seen:
                measures.append(m("one reply covers it", f"{head}, a second report by the same person after "
                                                         f"{seen[r['reported_by']]}: the reply drafted for "
                                                         f"{seen[r['reported_by']]} covers it."))
            else:
                seen[r["reported_by"]] = r["id"]
                measures.append(m("reply drafted", f"{head}. Reply in the approved wording {w['id']} for "
                                                   f"{v['verdict']}: \"{w['wording']}\""))
        facts = [("subject", v["subject"]), ("sender", v["sender_address"]), ("verdict", v["verdict"]),
                 ("confirmed by", named(d(), v["confirmed_by"])), ("confirmed", long_time(v["confirmed_at"])),
                 ("reports", str(len(reports))), ("status", v["status"])]
        return {**received_only(v, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system sends no reply and changes no verdict: the security analyst decides.")}

    @reg(app, "get", "/confirmed-verdicts/rules", "get_reporter_reply_rules", "Get the reporter reply rules",
         "Read the reply rules SE-RR-1 to SE-RR-4, each with its id, title and words, and the approved reply wording for "
         "each verdict. It drafts no reply.")
    def get_reporter_reply_rules():
        return listing([{"id": i, "title": title, "words": words} for i, title, words in RULES],
                       wordings=list(d().get(WORDINGS, {}).values()),
                       sentence="The reply rules are SE-RR-1 to SE-RR-4, with the approved wordings SERW-1 to SERW-4 "
                                "for phishing, spam, safe and simulation.")

    vid_p = Path(..., description="The confirmed verdict's id, for example SEVC-6501.")

    @reg(app, "get", "/confirmed-verdicts/{verdict_id}/replies", "get_confirmed_verdict_replies",
         "Get one confirmed verdict with a reply drafted for each reporter",
         "Read one confirmed verdict whole, in one call, with a reply worked out for each report of its campaign. First "
         "the verdict as held: the sender, the subject, the verdict, who confirmed it and when. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (subject, sender, verdict, "
         "confirmed by, confirmed, reports, status); and measures, one for each report, each with the reporter's name, a "
         "standing in the words of the marks (no approved wording, already replied, one reply covers it, reply drafted), "
         "a sentence with the approved wording where a reply is drafted, a source and the facts. The read changes "
         "nothing and sends nothing. An id the system does not hold answers 404 with the id written out.")
    def get_confirmed_verdict_replies(verdict_id: str = vid_p):
        return whole(verdict_or_404(verdict_id))

    draft_operations(app, st, path="/confirmed-verdicts/{verdict_id}/reporter-replies", id_name="verdict_id",
                     id_example="SEVC-6501", record_or_404=verdict_or_404, field="reply_drafts",
                     label="reporter_replies", what="reporter reply set", list_op="list_reporter_reply_sets",
                     save_op="save_reporter_reply_set", for_whom="security analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a report", model_name="ReporterReplySet",
                     unchanged="The verdict and its reports are unchanged; no reply is sent.")

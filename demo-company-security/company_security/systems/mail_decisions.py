"""Mail protection, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

An analyst confirms the verdict on a reported email. That closes every report of the campaign, the emails from the same
sender with the same subject, and opens the confirmed verdict the replies are drafted from. The analyst who confirmed a
verdict then sends the replies. Every gate is the measure of the read the agents use, and no real message is sent.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_common import long_date, long_time
from ..seed_mail import SET as WORDINGS
from ..seed_mail_decisions import SET
from ..seed_mail_replies import STATUS as TO_SEND
from ..seed_register import named
from .decisions import (Clock, Note, Picks, Reason, StaffBody, Version, answer_of, authority_read, decide, draft_agrees,
                        measured, must_decide, must_hold, on_the_day, once, person_or_404, record_or_404, refused_when,
                        rests_on_the_picks, saved_draft)
from .mail_replies import DRAFTS as REPLY_DRAFTS
from .mail_reported import DRAFTS as TRIAGE_DRAFTS
from .shared import join, plural, received_only

VERDICT_END = "Nothing was confirmed."
SEND_END = "Nothing was sent."
CLOSED = "closed, verdict confirmed"
SENT = "replies sent"
TO_REPLY = ("reply drafted", "one reply covers it")


class VerdictBody(StaffBody):
    draft_version: Version
    picks: Picks
    verdict: Literal["phishing", "spam", "safe", "simulation"] = Field(..., description="The verdict confirmed on the email.")
    at: Clock
    reason: Reason = ""
    note: Note = ""


class SendBody(StaffBody):
    draft_version: Version
    note: Note = ""


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "mail", SET)

    @reg(app, "post", "/reported-emails/{report_id}/verdict", "confirm_email_verdict",
         "Confirm the verdict on a reported email (change)",
         "Confirm the verdict on a reported email in the name of the member of staff in decided_by. The verdict stands for "
         "the whole campaign, the emails from the same sender with the same subject: every report of it is closed with the "
         "decision, and one confirmed verdict is opened with one campaign report for each, from which the replies are "
         "drafted. By SE-AU-51 a security analyst or a senior security analyst confirms. The verdict rests on a saved "
         "triage note, draft_version, and on picks, the answer that note was written from: the picks are measured again and "
         "each row of the note is compared: each row on a pick names the choice sent, in the words of its list. "
         "reason is needed where the verdict differs from the one the triage works out, "
         "or where the triage works out none. No mail is purged, no sender is blocked and no reply is sent. "
         + refused_when("reported email", VERDICT_END, "the report or its campaign has a confirmed verdict already",
                        "the person does not hold the decision",
                        "the person reported an email of the campaign (SE-AU-1; another analyst or the person's line "
                        "manager decides)",
                        "no triage note is saved with that version",
                        "a row of the note differs from the measure of the picks, is missing or is on nothing measured",
                        "a row of the note does not name the choice sent for it, in the words of its list",
                        "an email of a running exercise is given a verdict other than simulation, or any other email the "
                        "verdict simulation (SE-PH-6)",
                        "the verdict differs from the triage and no reason is given",
                        "the time is before an email of the campaign was reported"))
    def confirm_email_verdict(body: VerdictBody, report_id: str = Path(
            ..., description="The reported email's id, for example SERE-6301.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["ml_reported_emails"], "reported email", report_id, VERDICT_END)
            person = body.decided_by
            person_or_404(d, person, VERDICT_END)
            once(d, r, VERDICT_END)
            email = d["ml_messages"][r["message_id"]]
            sender, subject = email["from_address"], email["subject"]

            def of_campaign(x: dict) -> bool:
                return x["from_address"] == sender and x["subject"] == subject

            made = next((v for v in d["ml_confirmed_verdicts"].values()
                         if v["sender_address"] == sender and v["subject"] == subject), None)
            if made:
                raise conflict(f'The campaign of {r["id"]}, the emails from {sender} with the subject "{subject}", has its '
                               f"verdict: {made['id']}, {made['verdict']}, confirmed by {named(d, made['confirmed_by'])} on "
                               f"{long_time(made['confirmed_at'])}. {VERDICT_END}")
            reports = sorted((x for x in d["ml_reported_emails"].values() if of_campaign(d["ml_messages"][x["message_id"]])),
                             key=lambda x: (x["reported_at"], x["id"]))
            role, rule_ids = must_decide(d, ("SE-AU-51",), {x["id"]: x["reported_by"] for x in reports},
                                         {x["id"]: f"reported {x['id']}" for x in reports}, person, VERDICT_END)
            draft = saved_draft(r, "triage_drafts", body.draft_version, "phishing triage note", VERDICT_END)
            measures = measured(app, "get_reported_email_review", r["id"],
                                answer=answer_of(body.picks))["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, VERDICT_END)
            rests_on_the_picks(draft, measures, VERDICT_END)
            triage = next(m for m in measures if m["item"] == "SE-PH-6")
            if triage["standing"] == "simulation" and body.verdict != "simulation":
                raise conflict(f"By SE-PH-6 the verdict on {r['id']} is simulation and no other: {triage['sentence']} "
                               f"{VERDICT_END}")
            if body.verdict == "simulation" and triage["standing"] != "simulation":
                raise conflict(f"By SE-PH-6 an email is a simulation only with the mark of a running phishing exercise, and "
                               f"{email['id']} carries none. {triage['sentence']} {VERDICT_END}")
            if body.verdict != triage["standing"] and not body.reason:
                raise conflict(f"The verdict {body.verdict} differs from the triage and needs a reason. SE-PH-6: "
                               f"{triage['sentence']} {VERDICT_END}")
            at = on_the_day(st, body.at)
            if at < reports[-1]["reported_at"]:
                raise conflict(f"{reports[-1]['id']} was reported on {long_time(reports[-1]['reported_at'])}, and its verdict "
                               f"cannot be confirmed before that, at {body.at}. {VERDICT_END}")

            verdicts, answers = d["ml_confirmed_verdicts"], d["ml_campaign_reports"]
            vid = st.next_free("confirmed verdict", 6991, verdicts, lambda n: f"SEVC-{n}")
            verdicts[vid] = {"id": vid, "sender_address": sender, "subject": subject, "verdict": body.verdict,
                             "confirmed_by": person, "confirmed_at": at, "status": TO_SEND}
            opened = []
            for x in reports:
                cid = st.next_free("campaign report", 6991, answers, lambda n: f"SECR-{n}")
                answers[cid] = {"id": cid, "sender_address": sender, "subject": subject, "reported_by": x["reported_by"],
                                "reported_at": x["reported_at"], "replied_on": None}
                opened.append(answers[cid])
                x["status"] = CLOSED
                decide(st, x, decision=body.verdict, decided_by=person, held_as=role, rule_ids=rule_ids,
                       draft_version=body.draft_version, reason=body.reason, note=body.note, draft_of=r["id"],
                       confirmed_verdict_id=vid)
            return {"applied": True, "kind": "change", "report_id": r["id"], "decision": r["decision"],
                    "reported_email": received_only(r, TRIAGE_DRAFTS), "confirmed_verdict": verdicts[vid],
                    "campaign_reports": opened, "reports_closed": [x["id"] for x in reports],
                    "message": f"{named(d, person)} confirms the verdict {body.verdict} on {r['id']}, as {vid}. "
                               f"{plural(len(reports), 'report')} of the campaign {'is' if len(reports) == 1 else 'are'} "
                               f"closed: {join(x['id'] for x in reports)}. No mail is purged, no sender is blocked and no "
                               f"reply is sent. get_reported_email_review shows the decision, and "
                               f"get_confirmed_verdict_replies of {vid} the reply for each reporter."}

    @reg(app, "post", "/confirmed-verdicts/{verdict_id}/reporter-replies/send", "send_reporter_replies",
         "Send the replies to the people who reported an email (change)",
         "Record the replies to the people who reported a campaign as sent, in the name of the member of staff in "
         "decided_by. Every report not yet answered gets the company date as the day of its reply, and a person who "
         "reported twice gets one reply. The reply is the approved wording for the verdict, whatever the text of the "
         "draft. By SE-AU-52 the analyst who confirmed the verdict sends. The sending rests on a saved reporter reply set, "
         "draft_version, and each of its rows is compared with the reports as they stand. It is recorded in the simulated "
         "company: no real message is sent. "
         + refused_when("confirmed verdict", SEND_END, "the replies of the verdict are sent already",
                        "the person is not the analyst who confirmed the verdict",
                        "no reply set is saved with that version",
                        "a row of the set differs from the reports, is missing or is on nothing measured",
                        "the verdict has no approved wording (SE-RR-4)",
                        "every reporter has a reply already (SE-RR-3)"))
    def send_reporter_replies(body: SendBody, verdict_id: str = Path(
            ..., description="The confirmed verdict's id, for example SEVC-6501.")):
        with st.lock:
            d = st.data
            v = record_or_404(d["ml_confirmed_verdicts"], "confirmed verdict", verdict_id, SEND_END)
            person = body.decided_by
            person_or_404(d, person, SEND_END)
            once(d, v, SEND_END)
            role = must_hold(d, "SE-AU-52", v, person, SEND_END)
            draft = saved_draft(v, "reply_drafts", body.draft_version, "reporter reply set", SEND_END)
            measures = measured(app, "get_confirmed_verdict_replies", v["id"])["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, SEND_END)
            unworded = next((m for m in measures if m["standing"] == "no approved wording"), None)
            if unworded:
                raise conflict(f"By SE-RR-4 the analyst writes these replies by hand. {unworded['sentence']} {SEND_END}")
            open_reports = [m for m in measures if m["standing"] in TO_REPLY]
            if not open_reports:
                raise conflict(f"By SE-RR-3 there is no reply to send on {v['id']}. {measures[0]['sentence']} {SEND_END}")

            wording = next(w["id"] for w in d[WORDINGS].values() if w["verdict"] == v["verdict"])
            replies: dict = {}
            for m in open_reports:
                report = d["ml_campaign_reports"][m["item"]]
                report["replied_on"] = st.settings.company_today.isoformat()
                replies.setdefault(report["reported_by"], []).append(report["id"])
            v["status"] = SENT
            made = decide(st, v, decision="send", decided_by=person, held_as=role, rule_ids=["SE-AU-52"],
                          draft_version=body.draft_version, note=body.note, wording_id=wording,
                          replies=[{"to": e, "report_ids": ids} for e, ids in replies.items()])
            return {"applied": True, "kind": "change", "verdict_id": v["id"], "decision": made,
                    "confirmed_verdict": received_only(v, REPLY_DRAFTS),
                    "message": f"{plural(len(replies), 'reply', 'replies')} in the approved wording {wording} "
                               f"{'is' if len(replies) == 1 else 'are'} recorded as sent on {v['id']} by {named(d, person)} on "
                               f"{long_date(made['decided_on'])}: "
                               + "; ".join(f"{named(d, e)} for {join(ids)}" for e, ids in replies.items())
                               + ". No real message is sent, and the verdict is unchanged. get_confirmed_verdict_replies "
                                 "shows each report as already replied."}

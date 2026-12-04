"""Compliance, the attestations part: the attestation rules RX-PA-1 to RX-PA-4, the campaigns, the attestations, the long
leave on file and the follow-ups of each manager's team. One read gives the whole follow-up: one line for each member
of the team, with their due date, the attestation on file or a reminder drafted, and any exception. Nothing here sends a
reminder or proposes discipline.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_compliance_attestations import JOINER_DAYS
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("not attested", "exception", "not yet due", "attested")
PROPOSALS = ("for the compliance officer, check the reminder drafts and decide whether to send them",
             "for the compliance officer, check each exception and decide when the person attests",
             "for the compliance officer, every member of the team has attested or is not yet due: nothing to send")
DRAFTS = {"follow_up_drafts": "attestation_follow_ups"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def follow_up_or_404(ident: str) -> dict:
        r = d().get("cp_attestation_follow_ups", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("attestation follow-up", ident.strip().upper(),
                            "The compliance system holds no attestation follow-up with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def due_of(e: dict, c: dict) -> str:
        if e["start_date"] > c["opened_on"]:
            return date.fromordinal(date.fromisoformat(e["start_date"]).toordinal() + JOINER_DAYS).isoformat()
        return c["due_on"]

    def one(e: dict, c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        who = named(d(), e["id"])
        due = due_of(e, c)
        joined = (f" Joined on {long_date(e['start_date'])}, after the campaign opened, so due {JOINER_DAYS} days from "
                  "starting (RX-PA-1)." if due != c["due_on"] else "")
        done = next((a for a in d()["cp_attestations"].values()
                     if a["campaign_id"] == c["id"] and a["employee_id"] == e["id"]), None)
        head = f"{who}, {e['title']}. Due on {long_date(due)}.{joined}"
        if done:
            late = ", after the due date" if done["attested_on"] > due else ""
            return measure(e["id"], e["name"], "attested", f"{head} Attested on {long_date(done['attested_on'])}{late}.",
                           done["id"])
        if due >= today:
            return measure(e["id"], e["name"], "not yet due", f"{head} Not attested yet, and not yet due (RX-PA-1).", e["id"])
        leave = next((lv for lv in d()["cp_long_leave"].values()
                      if lv["employee_id"] == e["id"] and lv["from"] <= due <= lv["to"]), None)
        if leave:
            return measure(e["id"], e["name"], "exception",
                           f"{head} Not attested; on long leave from {long_date(leave['from'])} to "
                           f"{long_date(leave['to'])}, so an exception and no reminder is drafted (RX-PA-3).", leave["id"])
        return measure(e["id"], e["name"], "not attested",
                       f"{head} No attestation is on file (RX-PA-2). Reminder draft for {who}: the attestation of "
                       f"{c['title']} was due on {long_date(due)}. Not sent.", e["id"])

    def whole(r: dict) -> dict:
        c = d()["cp_campaigns"][r["campaign_id"]]
        today = st.settings.company_today.isoformat()
        team = sorted((e for e in d()["rg_employees"].values() if e["manager_id"] == r["manager_id"]),
                      key=lambda e: e["id"])
        started = [e for e in team if e["start_date"] <= today]
        later = [e for e in team if e["start_date"] > today]
        measures = [one(e, c) for e in started]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        exceptions = [x["item"] for x in measures if x["standing"] == "exception"]
        facts = [("campaign", f"{c['id']} {c['title']}"), ("due on", long_date(c["due_on"])),
                 ("manager", named(d(), r["manager_id"])), ("team", str(len(measures))),
                 ("attested", str(count["attested"])),
                 ("not attested", str(count["not attested"]) if count["not attested"] else "none"),
                 ("exceptions", ", ".join(exceptions) if exceptions else "none"),
                 ("not started yet, left out", ", ".join(f"{e['id']} from {long_date(e['start_date'])}" for e in later)
                  or "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today), facts, measures,
            decision_note="The system sends no reminder and proposes no discipline: the compliance officer decides.")}

    @reg(app, "get", "/attestations/rules", "get_attestation_rules", "Get the attestation rules",
         "Read the attestation rules RX-PA-1 to RX-PA-4, each with its id, title and words: the due date, who has not "
         "attested, the exceptions, and that no discipline is proposed. It judges no one.")
    def get_attestation_rules():
        return listing(list(d().get("cp_attestation_rules", {}).values()),
                       sentence="The attestation rules are RX-PA-1 to RX-PA-4.")

    @reg(app, "get", "/attestations/campaigns", "list_attestation_campaigns", "List the attestation campaigns",
         "List the attestation campaigns: id, title, opened_on and due_on. No filter. It reads only.")
    def list_attestation_campaigns():
        items = list(d().get("cp_campaigns", {}).values())
        return listing(items, sentence=f"The compliance system holds {plural(len(items), 'attestation campaign')}.")

    fid_p = Path(..., description="The attestation follow-up's id, for example RXAF-9301.")

    @reg(app, "get", "/attestation-follow-ups/{follow_up_id}/review", "get_attestation_follow_up_review",
         "Get one attestation follow-up with every member of the team measured",
         "Read one manager's attestation follow-up whole, in one call, with every member of the team measured. First "
         "the follow-up as opened: the campaign and the manager. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (campaign, due on, manager, team, attested, not attested, exceptions, "
         "not started yet, status); and measures, one for each member of the team who has started, each with a "
         "standing in the words of the marks (not attested, exception, not yet due, attested), a sentence with their "
         f"due date (a joiner after the campaign opened has {JOINER_DAYS} days), the attestation on file, any long "
         "leave, and a reminder drafted where none is on file, not sent, and a source. The read proposes no discipline "
         "and changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_attestation_follow_up_review(follow_up_id: str = fid_p):
        return whole(follow_up_or_404(follow_up_id))

    draft_operations(app, st, path="/attestation-follow-ups/{follow_up_id}/drafts", id_name="follow_up_id",
                     id_example="RXAF-9301", record_or_404=follow_up_or_404, field="follow_up_drafts",
                     label="attestation_follow_ups", what="attestation follow-up",
                     list_op="list_attestation_follow_ups", save_op="save_attestation_follow_up",
                     for_whom="compliance officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a member of the team", model_name="AttestationFollowUp",
                     unchanged="The campaign and the attestations are unchanged; no reminder is sent.")

"""Security monitoring, the data loss part: the data loss rules SE-DL-1 to SE-DL-4, the accepted business reasons, the
lines of the data handling policy and the data loss alerts.

Two reads serve Data Loss Alert Triage. The question gives one alert with the sender's reason in the sender's words, and
two closed lists a model picks from: the accepted business reasons, and what the sender says the file holds. The review
takes the model's answer, measures each pick against its list and the sender's words, matches the policy line for the
file's label and the kind of destination, and proposes a disposition. Nothing here closes an alert, blocks a transfer
or says anything about the sender.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_monitoring_dataloss import DESCRIBED
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, received_only, worked

MARKS = ("not a choice", "check the words", "policy breach to review", "manager confirms", "not worked out",
         "no accepted reason", "differs from the label", "matched", "allowed by policy")
PROPOSALS = (
    "for the data protection analyst, a pick is missing or not on its list: triage the alert by hand",
    "for the data protection analyst, check the words a pick rests on, then confirm or change the disposition",
    "for the data protection analyst, review the transfer as a possible policy breach, and decide the disposition",
    "for the data protection analyst, ask the sender's manager to confirm the reason, then decide the disposition",
    "for the data protection analyst, close the alert as allowed by policy, or change the disposition")
DRAFTS = {"triage_drafts": "data_loss_triage_notes"}
SENSITIVE = ("confidential", "restricted")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def alert_or_404(ident: str) -> dict:
        aid = ident.strip().upper()
        r = d().get("mo_data_loss_alerts", {}).get(aid)
        if r is None:
            raise not_found("data loss alert", aid, "Security monitoring holds no data loss alert with that id. "
                                                    "Nothing else was looked up and nothing was saved.")
        return r

    def reasons() -> list:
        return sorted(d().get("mo_accepted_reasons", {}).values(), key=lambda r: r["id"])

    def question_of(a: dict) -> dict:
        said = a["reason_given"]
        return {"alert": a["id"], "items": [
            {"item": "reason",
             "ask": f'Which accepted business reason does the sender give? The sender wrote: "{said}" Pick the one '
                    "accepted reason the sender's words state. Where they state none of them, answer none.",
             "choices": [{"choice": r["id"], "means": r["words"]} for r in reasons()]},
            {"item": "data",
             "ask": f'What does the sender say the file holds? The sender wrote: "{said}" Pick the one description '
                    "the sender's words give. Where the sender does not say, pick not said.",
             "choices": [{"choice": c, "means": f"The sender says the file holds {c}." if c != "not said" else
                          "The sender does not say what the file holds."} for c in DESCRIBED]}]}

    def whole(a: dict, answer: str) -> dict:
        picks, said = picks_of(answer), a["reason_given"]
        label, kind = a["file_label"], a["destination_kind"]
        rows = []
        # SE-DL-1, the business reason
        listed = {plain(r["id"]): r for r in reasons()}
        state, reason, quote, raw = pick_for(picks, "reason", listed, said)
        fault = pick_fault(state, "reason", len(listed), quote, raw, "reason the sender gave")
        if fault:
            rows.append(measure("SE-DL-1", "Business reason", fault[0], fault[1], a["id"]))
        elif state == "none":
            rows.append(measure("SE-DL-1", "Business reason", "no accepted reason",
                                f"The sender's words state none of the {len(listed)} accepted business reasons, by "
                                "the answer given.", a["id"]))
        else:
            rows.append(measure("SE-DL-1", "Business reason", "matched",
                                f'{reason["id"]}: {reason["words"]} The sender wrote: "{quote}".', reason["id"],
                                picked=reason["id"], quote=quote))
        reason_state = rows[-1]["standing"]
        # SE-DL-2, what the sender says the file holds
        kinds = {plain(c): c for c in DESCRIBED}
        state, told, quote, raw = pick_for(picks, "data", kinds, said)
        if state == "none" or (state in ("ok", "words") and told == "not said"):
            state, told = "ok", "not said"
        fault = pick_fault(state, "data", len(kinds), quote, raw, "reason the sender gave")
        differs = False
        if fault:
            rows.append(measure("SE-DL-2", "What the sender says the file holds", fault[0], fault[1], a["id"]))
        elif told == "not said":
            rows.append(measure("SE-DL-2", "What the sender says the file holds", "matched",
                                f"The sender does not say what the file holds, by the answer given. The file is "
                                f"labelled {label}.", a["id"], picked=told))
        elif told == "no sensitive data" and label in SENSITIVE:
            differs = True
            rows.append(measure("SE-DL-2", "What the sender says the file holds", "differs from the label",
                                f'The sender describes the file as holding no sensitive data ("{quote}"), and the '
                                f"file is labelled {label}.", a["id"], picked=told, quote=quote))
        else:
            rows.append(measure("SE-DL-2", "What the sender says the file holds", "matched",
                                f'The sender describes the file as holding {told} ("{quote}"). The file is labelled '
                                f"{label}.", a["id"], picked=told, quote=quote))
        data_state = rows[-1]["standing"]
        # SE-DL-3, the policy line
        line = next(p for p in sorted(d()["mo_data_policy_lines"].values(), key=lambda p: p["id"])
                    if p["label"] == label and kind in p["destination_kinds"])
        article = "an" if label[0] in "aeiou" else "a"
        rows.append(measure("SE-DL-3", "Policy matched", "matched",
                            f"{line['id']}, for {article} {label} file, destination kind {kind}: {line['words']}", line["id"],
                            allows=line["allows"]))
        # SE-DL-4, the proposed disposition
        faults = ("not a choice", "check the words")
        if line["allows"] == "never":
            rows.append(measure("SE-DL-4", "Proposed disposition", "policy breach to review",
                                f"A policy breach to review: {line['id']} never allows this transfer. This says what "
                                "the records show of the transfer, and nothing about the sender.", line["id"]))
        elif reason_state in faults or data_state in faults:
            rows.append(measure("SE-DL-4", "Proposed disposition", "not worked out",
                                "No disposition is proposed, because a pick above is not settled.", a["id"]))
        elif differs or (line["allows"] == "with a reason" and reason_state != "matched"):
            why = ([f"{line['id']} asks for an accepted business reason and none is matched"]
                   if line["allows"] == "with a reason" and reason_state != "matched" else []) + \
                  (["the sender's description differs from the file's label"] if differs else [])
            rows.append(measure("SE-DL-4", "Proposed disposition", "manager confirms",
                                f"The sender's manager, {named(d(), manager_of(a['sender_id']))}, confirms the "
                                f"transfer: {' and '.join(why)}. This says nothing about the sender.", a["id"]))
        else:
            how = (f"with the accepted reason {reason['id']}" if line["allows"] == "with a reason"
                   else "in the course of work")
            rows.append(measure("SE-DL-4", "Proposed disposition", "allowed by policy",
                                f"Allowed by policy: {line['id']} allows the transfer {how}.", line["id"]))
        facts = [("raised", long_time(a["raised_at"])), ("sender", named(d(), a["sender_id"])),
                 ("file", f"{a['file_name']}, labelled {label}"), ("destination", f"{a['destination']} ({kind})"),
                 ("status", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system closes no alert and blocks no transfer: the data protection analyst decides. "
                          "Nothing here is a finding about the sender.")}

    def manager_of(emp: str) -> str:
        return d()["rg_employees"][emp]["manager_id"]

    @reg(app, "get", "/data-loss-alerts/rules", "get_data_loss_rules", "Get the data loss rules",
         "Read the data loss rules SE-DL-1 to SE-DL-4, each with its id, title and words, with the accepted business "
         "reasons and the lines of the data handling policy. It triages no alert.")
    def get_data_loss_rules():
        return listing(list(d().get("mo_data_loss_rules", {}).values()), accepted_reasons=reasons(),
                       policy_lines=list(d().get("mo_data_policy_lines", {}).values()),
                       sentence="The data loss rules are SE-DL-1 to SE-DL-4, with the accepted reasons SEBR-1 to "
                                "SEBR-4 and the policy lines SEDP-1 to SEDP-5.")

    aid_p = Path(..., description="The data loss alert's id, for example SEDA-9401.")

    @reg(app, "get", "/data-loss-alerts/{alert_id}/question", "get_data_loss_alert_question",
         "Get the triage question of one data loss alert",
         "Read one data loss alert, in one call, with the question of its triage. First the alert as raised: the "
         "sender, the file and its label, the destination and its kind, and the reason the sender gave in the sender's "
         "words. Then, under added_by_the_company: the day of the review and the question: two items (reason, data), "
         "each with what is asked and a closed list of choices: the accepted business reasons by id, and what the "
         "sender says the file holds. The read changes nothing. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_data_loss_alert_question(alert_id: str = aid_p):
        a = alert_or_404(alert_id)
        return {**received_only(a, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(a)}}

    @reg(app, "get", "/data-loss-alerts/{alert_id}/review", "get_data_loss_alert_review",
         "Get one data loss alert with an answer measured",
         "Read one data loss alert whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "reason", "choice": "SEBR-1", "quote": "words the sender wrote"}, {"item": '
         '"data", "choice": "financial data", "quote": "words the sender wrote"}]}; "none" as the reason says the '
         "sender states no accepted reason. First the alert as raised. Then, under added_by_the_company: the day of "
         "the review; the facts the reply opens with (raised, sender, file, destination, status); and measures, one "
         "for each rule SE-DL-1 to SE-DL-4 in order (business reason, what the sender says the file holds, policy "
         "matched, proposed disposition), each with a standing in the words of the marks (not a choice, check the "
         "words, policy breach to review, manager confirms, not worked out, no accepted reason, differs from the "
         "label, matched, allowed by policy), a sentence, a source and the facts. The read changes nothing. An answer "
         "that is not one JSON object with a list of picks answers 422; an id the system does not hold answers 404 "
         "with the id written out.")
    def get_data_loss_alert_review(alert_id: str = aid_p,
                                   answer: str = Query(..., description='The answer as JSON text, for example '
                                                                        '{"picks": [{"item": "reason", "choice": '
                                                                        '"SEBR-1", "quote": "a signed framework '
                                                                        'contract"}]}.')):
        return whole(alert_or_404(alert_id), answer)

    draft_operations(app, st, path="/data-loss-alerts/{alert_id}/triage-notes", id_name="alert_id",
                     id_example="SEDA-9401", record_or_404=alert_or_404, field="triage_drafts",
                     label="data_loss_triage_notes", what="data loss triage note",
                     list_op="list_data_loss_triage_notes", save_op="save_data_loss_triage_note",
                     for_whom="data protection analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a data loss rule", model_name="DataLossTriageNote",
                     unchanged="The alert is unchanged; it is not closed and no transfer is blocked.")

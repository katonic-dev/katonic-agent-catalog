"""Quality, part 5: the complaints, the complaints procedure CH-1 to CH-5 and the topic list, registered on the quality
app.

For a complaint the system works out what the procedure says of its dates and its consent: the day the acknowledgement is
due (3 working days after receipt, the public holidays of Meridia not counted) and how late it is when none was sent; whether
the patient's written consent is on file where someone else complains for them; and the day the full response is due. It
also gives the complaint's text cut into its sentences and the topic list. It reads no meaning into the words: which
sentences are points, under which topic, and whether any tells of harm, are left to whoever reads them. The save is a draft.
Sending the letter is a change, in quality_changes. Nothing closes a complaint.
"""

from __future__ import annotations

import re

from ..common import Ctx, listing, reg
from ..seed_common import add_working_days, long_date, working_days_after
from ..seed_complaints import ACKNOWLEDGE_WORKING_DAYS, RESPONSE_WORKING_DAYS, TOPICS
from ..seed_registry import name_of
from .check_shared import check_models, register_check
from .flow_shared import plural, received_only

DRAFTS = {"acknowledgement_drafts": "complaint_acknowledgements"}
MARKS = ("due", "late", "not needed", "held", "missing", "cannot tell", "safety concern", "none stated", "to investigate")
PROPOSALS = ("for the complaints manager, an acknowledgement ready to check",
             "for the complaints manager, consent to ask for first",
             "for the complaints manager, an acknowledgement already late",
             "for the complaints manager, a safety concern to pass to the patient safety manager",
             "for the complaints manager, the procedure does not cover it")

Acknowledgement = check_models(
    "ComplaintAcknowledgement", MARKS, PROPOSALS,
    item_doc="The rule or the point, for example: CH-1 Acknowledgement, or Point 1: waiting and appointments.",
    proposal_doc="The first that applies: a safety concern to pass to the patient safety manager (CH-4 marked safety "
                 "concern); the procedure does not cover it (any cannot tell); an acknowledgement already late (CH-1 "
                 "late); consent to ask for first (CH-2 missing); an acknowledgement ready to check. Each starts: for the "
                 "complaints manager,",
    rows_doc="The rows CH-1, CH-2 and CH-5 as the system gives them, then CH-4 Safety, then one row for each point of the "
             "complaint in the order of its sentences.",
    extra={"acknowledgement": "The draft acknowledgement letter, as one paragraph. Empty when the complaint gives no way to "
                              "reply. It is not sent."})

SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])")


def sentences_of(text: str) -> list[str]:
    """The complaint's text cut at each full stop, question mark or exclamation mark that ends a sentence."""
    return [s.strip() for s in SENTENCE_END.split(" ".join((text or "").split())) if s.strip()]


def register(app, ctx: Ctx):
    """Register the operations. Returns the measure of a complaint, which the sending of a letter asks again."""
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    def measure(c: dict) -> dict:
        received = c["received_on"]
        contact = c["complainant"] is not None
        patient = name_of(d(), c["patient_id"]) if c["patient_id"] else None
        on_behalf = bool(c["patient_id"]) and c["relationship_to_patient"] != "the patient"
        rows = []
        due = add_working_days(received, ACKNOWLEDGE_WORKING_DAYS)
        sent = c["acknowledged_on"]
        late = (sent or today()) > due
        days_late = working_days_after(due, sent or today()) if late else 0
        facts = {"received_on": received, "due_on": due, "late": late, "working_days_late": days_late, "contact": contact,
                 "acknowledged_on": sent}
        if not contact:
            rows.append({"item": "CH-1 Acknowledgement", "standing": "cannot tell", "source": "the complaint", "facts": facts,
                         "sentence": "The complaint gives no name and no way to reply, so no acknowledgement can be sent, and "
                                     "the procedure does not say what is done with it (CH-1)."})
        elif sent:
            how = ("in time" if not late else f"{plural(days_late, 'working day')} late" if days_late else
                   "late, with no working day since")
            rows.append({"item": "CH-1 Acknowledgement", "standing": "sent", "source": "the complaint", "facts": facts,
                         "sentence": f"Received on {long_date(received)}; the acknowledgement was due by {long_date(due)} and "
                                     f"is recorded as sent on {long_date(sent)}: {how} (CH-1)."})
        elif late:
            rows.append({"item": "CH-1 Acknowledgement", "standing": "late", "source": "the complaint", "facts": facts,
                         "sentence": f"Received on {long_date(received)}; the acknowledgement was due by {long_date(due)} and "
                                     "none is recorded as sent: "
                                     + (f"{plural(days_late, 'working day')} late" if days_late else "late")
                                     + f" on {long_date(today())} (CH-1)."})
        else:
            rows.append({"item": "CH-1 Acknowledgement", "standing": "due", "source": "the complaint", "facts": facts,
                         "sentence": f"Received on {long_date(received)}; the acknowledgement is due by {long_date(due)}, "
                                     f"{ACKNOWLEDGE_WORKING_DAYS} working days later, and none is recorded as sent (CH-1)."})
        facts = {"on_behalf": on_behalf, "consent_on_file": c["consent_on_file"], "patient_id": c["patient_id"]}
        if not c["patient_id"]:
            rows.append({"item": "CH-2 Consent", "standing": "not needed", "source": "the complaint", "facts": facts,
                         "sentence": "No patient is named, so no consent is needed (CH-2)."})
        elif not on_behalf:
            rows.append({"item": "CH-2 Consent", "standing": "not needed", "source": "the complaint; the patient register",
                         "facts": facts, "sentence": f"Made by the patient, {patient} ({c['patient_id']}), so no consent is "
                                                     "needed (CH-2)."})
        else:
            held = bool(c["consent_on_file"])
            rows.append({"item": "CH-2 Consent", "standing": "held" if held else "missing",
                         "source": "the complaint; the patient register", "facts": facts,
                         "sentence": f"Made by {c['complainant']}, {c['relationship_to_patient']}, on behalf of the patient "
                                     f"{patient} ({c['patient_id']}); "
                                     + ("the patient's written consent is on file (CH-2)." if held else
                                        "no written consent of the patient is on file, so the acknowledgement asks for it "
                                        "(CH-2).")})
        response = add_working_days(received, RESPONSE_WORKING_DAYS)
        facts = {"received_on": received, "due_on": response, "contact": contact}
        if not contact:
            rows.append({"item": "CH-5 Full response", "standing": "cannot tell", "source": "the complaint", "facts": facts,
                         "sentence": "With no name and no way to reply, no full response can be sent (CH-5)."})
        else:
            rows.append({"item": "CH-5 Full response", "standing": "due", "source": "the complaint", "facts": facts,
                         "sentence": f"The full response is due by {long_date(response)}, {RESPONSE_WORKING_DAYS} working "
                                     "days after receipt (CH-5)."})
        who = (f"from {c['complainant']}, the patient ({c['patient_id']})" if contact and not on_behalf else
               f"from {c['complainant']}, {c['relationship_to_patient']} of the patient {patient} ({c['patient_id']})"
               if contact else "with no name and no way to reply")
        return {"heading": f"Complaint {c['id']}, received on {long_date(received)} by {c['received_by']} {who}.",
                "complainant_name": c["complainant"] or "", "patient_name": patient or "",
                "received_written_out": long_date(received), "full_response_due": long_date(response) if contact else "",
                "topics": list(TOPICS), "sentences": sentences_of(c["text"]), "rows": rows}

    @reg(app, "get", "/complaints", "list_complaints", "List the complaints held",
         "List the complaints the quality system holds (id, received_on, received_by, complainant, relationship_to_patient, "
         "patient_id, consent_on_file, text, acknowledged_on and, once a letter is sent, acknowledgement_sent with who sent it "
         "and the letter). Nothing is worked out and no saved acknowledgement is shown: "
         "drafts_on_file only counts them. It reads only.")
    def list_complaints():
        items = [received_only(c, DRAFTS) for c in d().get("ql_complaints", {}).values()]
        return listing(items, sentence=f"The quality system holds {plural(len(items), 'complaint')}.")

    register_check(
        app, ctx, system="quality", kind="complaint", record_set="ql_complaints", id_field="complaint_id",
        id_example="CMP-9401", path="complaints", key_of=lambda k: (k or "").strip().upper() or None,
        not_held=lambda k: f"The quality system holds no complaint {k}.",
        rules_set="ql_complaints_procedure", rules_path="complaints-procedure", rules_op="get_complaints_procedure",
        rules_title="Get the complaints procedure CH-1 to CH-5",
        rules_text="Read the complaints procedure a complaint's acknowledgement is prepared by, CH-1 to CH-5, each with its id, "
                   "title and words. It judges no complaint: the acknowledgement read does that for the dates and consent.",
        read_path="acknowledgement-check", read_op="get_complaint_acknowledgement_check",
        read_title="Get one complaint with its dates and consent measured",
        read_text="Read one complaint whole, in one call. First the complaint as received, with its text as the complainant "
                  "wrote it. Then, under added_by_the_organisation: the day of the check; a heading sentence; the names of the "
                  "complainant and the patient; the day received and the day the full response is due, written out; the "
                  "topic list; the text cut into its sentences; and rows CH-1 Acknowledgement, CH-2 Consent and CH-5 Full "
                  "response, each with a standing (due, late, sent, not needed, held, missing, cannot tell), a sentence, a "
                  "source and the facts; and standing_by_item. An acknowledgement sent is marked sent, and its sentence gives "
                  "the day and whether it was in time: no further one is prepared. Working days pass over the public holidays of Meridia. The read does "
                  "not say which sentences are points, under which topic, or whether any tells of harm. An id the system "
                  "does not hold answers 404.",
        measure=measure, drafts_path="acknowledgements", drafts_field="acknowledgement_drafts",
        drafts_label="complaint_acknowledgements", draft_word="complaint acknowledgement",
        list_drafts_op="list_complaint_acknowledgements",
        list_drafts_title="List the acknowledgements saved on a complaint",
        list_drafts_text="Read every acknowledgement prepared on one complaint, oldest first, each with its version, who wrote "
                         "it and when, its rows (item, what the records show, source, mark), its proposal, its summary and the "
                         "draft letter. With none saved the list is empty and a sentence says so. An id the system does not "
                         "hold answers 404.",
        save_op="save_complaint_acknowledgement",
        save_title="Save a complaint acknowledgement for the complaints manager (draft)",
        save_text="Save the acknowledgement prepared on one complaint: the rows (CH-1, CH-2 and CH-5 as the system gives them, "
                  "CH-4 Safety, then one row for each point of the complaint, each with what the records show, the source "
                  "and a mark: due, late, not needed, held, missing, cannot tell, safety concern, none stated, to "
                  "investigate), the proposal (each starts: for the complaints manager; an acknowledgement ready to check; "
                  "consent to ask for first; an acknowledgement already late; a safety concern to pass to the patient safety "
                  "manager; the procedure does not cover it), an optional summary and the draft letter. This is a draft: "
                  "stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing "
                  "else: no letter is sent and the complaint stays open. Refused with 422, and nothing saved, when a mark or "
                  "the proposal is not one of the words above or no row is sent. An id the system does not hold answers 404 "
                  "and nothing is saved.",
        body_model=Acknowledgement, unchanged="The complaint itself is unchanged and nothing was sent.")
    return measure

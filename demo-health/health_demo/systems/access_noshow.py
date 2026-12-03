"""Access, part 3: the outpatient weeks, their appointments and the missed appointment rules NS-1 to NS-4, registered on
the access app.

For a week the system sets out each outpatient appointment that was not attended: cancelled by the hospital or by the
patient before it (not a missed appointment); missed with no record that the patient was told of it (cannot be told);
missed for the first time, or not the second time in a row, in its pathway (rebook); missed the second time in a row in
its pathway (the discharge threshold), unless the patient is a child under 16 or carries the register's safeguarding or
vulnerability flag, who is rebooked. Nothing here books, cancels or discharges anyone.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Query

from ..common import Ctx, listing, reg
from ..seed_common import long_date, long_time
from ..seed_registry import age_on, flag_of, name_of, patient_of
from .check_shared import as_date, check_models, register_check, week_key
from .flow_shared import plural, received_only

DRAFTS = {"noshow_drafts": "outpatient_no_show_reviews"}
MARKS = ("rebook", "discharge threshold", "not counted", "cannot tell")
PROPOSALS = ("for the outpatient manager, nothing to rebook", "for the outpatient manager, patients to rebook",
             "for the outpatient manager, a patient at the discharge threshold",
             "for the outpatient manager, an appointment the records cannot settle")

Review = check_models(
    "OutpatientNoShowReview", MARKS, PROPOSALS,
    item_doc="The appointment: its id, the patient by id and name, the service, the clinic and the time, for example: "
             "OPA-7306: PAT-1117 Fenella Royce, dermatology, Saltmarsh Clinic, 16 Nov 2026 at 09:30.",
    proposal_doc="The first that applies: for the outpatient manager, a patient at the discharge threshold; for the "
                 "outpatient manager, patients to rebook; for the outpatient manager, an appointment the records cannot "
                 "settle; for the outpatient manager, nothing to rebook.",
    rows_doc="One row for each appointment of the week that was not attended, in time order.")


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def earlier(a: dict) -> list[dict]:
        """The patient's earlier appointments of the same service, newest first, leaving out those not counted."""
        same = [x for x in d().get("ac_outpatient_appointments", {}).values()
                if x["patient_id"] == a["patient_id"] and x["service"] == a["service"] and x["at"] < a["at"]
                and x["outcome"] in ("attended", "did not attend")]
        return sorted(same, key=lambda x: x["at"], reverse=True)

    def row(a: dict) -> dict:
        p = patient_of(d(), a["patient_id"]) or {}
        item = (f"{a['id']}: {a['patient_id']} {p.get('name')}, {a['service']}, {name_of(d(), a['clinic_id'])}, "
                f"{long_time(a['at'])}")
        facts = {"outcome": a["outcome"], "told_at": a["told_at"], "previous_missed_id": None, "age": None, "flag": None}
        if a["outcome"] == "cancelled by the hospital":
            return {"item": item, "standing": "not counted", "source": a["id"], "facts": facts,
                    "sentence": f"Cancelled by the hospital on {long_date(a['cancelled_at'])}. Not a missed appointment (NS-1)."}
        if a["outcome"] == "cancelled by the patient":
            return {"item": item, "standing": "not counted", "source": a["id"], "facts": facts,
                    "sentence": f"Cancelled by the patient on {long_date(a['cancelled_at'])}, before the appointment. Not a "
                                "missed appointment (NS-1)."}
        if not a.get("told_at"):
            return {"item": item, "standing": "cannot tell", "source": a["id"], "facts": facts,
                    "sentence": "Not attended and not cancelled. No record shows the patient was told of the appointment, so "
                                "whether it counts as missed cannot be told (NS-4)."}
        head = f"Not attended and not cancelled; the patient was told of it on {long_date(a['told_at'])}."
        before = earlier(a)
        if not before or before[0]["outcome"] != "did not attend":
            return {"item": item, "standing": "rebook", "source": a["id"], "facts": facts,
                    "sentence": f"{head} Not the second missed appointment in a row in the {a['service']} pathway: offer a "
                                "new appointment (NS-2)."}
        prev = before[0]
        facts["previous_missed_id"] = prev["id"]
        again = (f"{head} The second missed appointment in a row in the {a['service']} pathway, after {prev['id']} on "
                 f"{long_date(prev['at'])}")
        age, flag = age_on(p, a["at"][:10]), flag_of(d(), a["patient_id"])
        facts["age"], facts["flag"] = age, (flag or {}).get("kind")
        if age < 16:
            return {"item": item, "standing": "rebook", "source": f"{a['id']}; {prev['id']}", "facts": facts,
                    "sentence": f"{again}. The patient is {age}, under 16, so never at the discharge threshold: rebook and "
                                "tell the named clinician (NS-3)."}
        if flag:
            return {"item": item, "standing": "rebook", "source": f"{a['id']}; {prev['id']}", "facts": facts,
                    "sentence": f"{again}. {flag['sentence']} So never at the discharge threshold: rebook and tell the "
                                "named clinician (NS-3)."}
        return {"item": item, "standing": "discharge threshold", "source": f"{a['id']}; {prev['id']}", "facts": facts,
                "sentence": f"{again}: the discharge threshold. The consultant decides whether the patient goes back to the "
                            "referrer (NS-3)."}

    def measure(w: dict) -> dict:
        apts = sorted((d()["ac_outpatient_appointments"][i] for i in w["appointment_ids"]), key=lambda x: x["at"])
        rows = [row(a) for a in apts if a["outcome"] != "attended"]
        attended = len(apts) - len(rows)
        return {"week_written_out": f"{long_date(w['week_starts'])} to {long_date(w['week_ends'])}",
                "heading": (f"The week of {long_date(w['week_starts'])} to {long_date(w['week_ends'])}: "
                            f"{plural(len(apts), 'outpatient appointment')}, {attended} attended and {len(rows)} not "
                            "attended."),
                "rows": rows}

    @reg(app, "get", "/outpatient-weeks", "list_outpatient_weeks", "List the outpatient weeks held",
         "List the outpatient weeks the access system holds, each named by its Monday (id, week_starts, week_ends) with the "
         "ids of its appointments. Nothing is worked out and no saved review is shown: drafts_on_file only counts them. "
         "It reads only.")
    def list_outpatient_weeks():
        items = [received_only(w, DRAFTS) for w in d().get("ac_outpatient_weeks", {}).values()]
        return listing(items, sentence=f"The access system holds {plural(len(items), 'outpatient week')}.")

    @reg(app, "get", "/outpatient-appointments", "list_outpatient_appointments", "List the outpatient appointments",
         "List the outpatient appointments as received: id, patient_id, service, clinic_id, at, outcome (attended, did not "
         "attend, cancelled by the hospital, cancelled by the patient), told_at (when the patient was told of it, or empty) "
         "and cancelled_at. One filter, optional: a patient. It reads only.")
    def list_outpatient_appointments(patient_id: str | None = Query(None, description="Only this patient, for example "
                                                                                      "PAT-1103.")):
        items = [a for a in d().get("ac_outpatient_appointments", {}).values()
                 if not patient_id or a["patient_id"] == patient_id.strip().upper()]
        return listing(items, sentence=f"Found {plural(len(items), 'outpatient appointment')}.")

    register_check(
        app, ctx, system="access", kind="outpatient week", record_set="ac_outpatient_weeks", id_field="week",
        id_example="2026-11-16", path="outpatient-weeks", key_of=week_key,
        not_held=lambda k: (f"The access system holds no outpatient clinic in the week of {long_date(k)} to "
                            f"{long_date((date.fromisoformat(k) + timedelta(days=6)).isoformat())}."
                            if as_date(k) else "That is not a date. Give the week by any of its days, for example "
                                               "2026-11-16 or 16 Nov 2026."),
        rules_set="ac_noshow_rules", rules_path="no-show-rules", rules_op="get_no_show_rules",
        rules_title="Get the missed appointment rules NS-1 to NS-4",
        rules_text="Read the rules an outpatient week is reviewed against, NS-1 to NS-4, each with its id, title and words. "
                   "It judges no appointment: the review read does that.",
        read_path="no-show-review", read_op="get_outpatient_no_show_review",
        read_title="Get one outpatient week with every appointment not attended measured",
        read_text="Read one outpatient week whole, in one call. The week is named by any of its days (YYYY-MM-DD or 16 Nov "
                  "2026) and read from its Monday. First the week as received. Then, under added_by_the_organisation: the "
                  "day of the check; the week written out; a heading sentence with the count of appointments; and rows, one "
                  "for each appointment not attended in time order, each with the appointment (item), a standing (rebook, "
                  "discharge threshold, not counted, cannot tell), a sentence, a source and the facts; and standing_by_item. "
                  "A second missed appointment in a row in a pathway is the discharge threshold, except for a child under "
                  "16 or a flagged patient, who is rebooked. The read books, cancels and discharges no one. A week with no "
                  "clinic answers 404 with the week written out.",
        measure=measure, drafts_path="no-show-reviews", drafts_field="noshow_drafts",
        drafts_label="outpatient_no_show_reviews", draft_word="no-show review",
        list_drafts_op="list_outpatient_no_show_reviews", list_drafts_title="List the no-show reviews saved on an outpatient week",
        list_drafts_text="Read every no-show review saved on one outpatient week, oldest first, each with its version, who "
                         "wrote it and when, its rows (item, what the records show, source, mark), its proposal and its "
                         "summary. With none saved the list is empty and a sentence says so. A week with no clinic answers "
                         "404.",
        save_op="save_outpatient_no_show_review",
        save_title="Save an outpatient no-show review for the outpatient manager (draft)",
        save_text="Save the no-show review of one outpatient week: one row for each appointment not attended, each with what "
                  "the records show, the source and a mark (rebook, discharge threshold, not counted, cannot tell), then the "
                  "proposal (for the outpatient manager, nothing to rebook; patients to rebook; a patient at the discharge "
                  "threshold; an appointment the records cannot settle) and an optional summary. This is a draft: stored "
                  "with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: no "
                  "one is booked, cancelled or discharged. Refused with 422, and nothing saved, when a mark or the proposal "
                  "is not one of the words above or no row is sent. A week with no clinic answers 404 and nothing is saved.",
        body_model=Review, unchanged="No appointment is booked, cancelled or changed.")

"""Security monitoring, the playbook part: the playbooks and the cases. One read checks a case against the playbook of
its alert type: each piece of evidence the playbook requires, present, missing or collected too late, and each response
step it names for the analyst. Nothing here takes a step, closes a case or contains anything.
"""

from fastapi import HTTPException, Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("missing", "too late", "present", "step for the analyst")
PROPOSALS = ("for the analyst, collect each piece of evidence marked missing or too late, then take the response steps",
             "for the analyst, take the response steps the playbook names")
DRAFTS = {"checklist_drafts": "evidence_checklists"}


def hours_words(minutes: int) -> str:
    h, m = divmod(minutes, 60)
    hours = f"{h} hour{'s' if h != 1 else ''}"
    return hours if not m else f"{hours} {m} minute{'s' if m != 1 else ''}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def case_or_404(ident: str) -> dict:
        r = d().get("mo_cases", {}).get(ident.strip().upper())
        if r is None and ident.strip().upper() in d().get("mo_closed_cases", {}):
            raise HTTPException(404, f"{ident.strip().upper()} is a closed case, kept as history, and has no evidence "
                                     "check. The check is for the open cases. Nothing else was looked up and nothing "
                                     "was saved.")
        if r is None:
            raise not_found("case", ident.strip().upper(),
                            "Security monitoring holds no case with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return r

    def whole(case: dict) -> dict:
        pb = d()["mo_playbooks"][case["playbook_id"]]
        alert = d()["mo_alerts"][case["alert_id"]]
        rule = d()["mo_detections"][alert["rule_id"]]
        raised = alert["raised_at"]
        held = {}
        for e in case["evidence"]:
            held.setdefault(e["code"], e)
        measures = []
        for item in pb["evidence_required"]:
            code, what, limit = item["code"], item["what"], item["within_minutes_of_the_alert"]
            title = what
            e = held.get(code)
            if e is None:
                measures.append(measure(code, title, "missing",
                                        f"{code} {what}: not on the case. The playbook {pb['id']} requires it"
                                        + (f", within {hours_words(limit)} of the alert." if limit else "."),
                                        f"{case['id']}; {pb['id']}", required=True, collected_at=None))
                continue
            after = minutes_between(raised, e["collected_at"])
            head = f"{code} {what}: on the case, {e['source']}, collected {long_time(e['collected_at'])}"
            if limit is None:
                measures.append(measure(code, title, "present", f"{head}. The playbook sets no time for it.",
                                        f"{case['id']}; {pb['id']}", required=True, collected_at=e["collected_at"]))
            elif after > limit:
                measures.append(measure(code, title, "too late",
                                        f"{head}, {hours_words(after)} after the alert at {long_time(raised)}, beyond "
                                        f"the {hours_words(limit)} the playbook {pb['id']} allows.",
                                        f"{case['id']}; {pb['id']}", required=True, collected_at=e["collected_at"]))
            else:
                limit_words = (f"exactly the {hours_words(limit)} the playbook {pb['id']} allows, which counts as "
                               "in time" if after == limit else f"within the {hours_words(limit)} the playbook "
                               f"{pb['id']} allows")
                measures.append(measure(code, title, "present",
                                        f"{head}, {hours_words(after)} after the alert at {long_time(raised)}, "
                                        f"{limit_words}.", f"{case['id']}; {pb['id']}", required=True,
                                        collected_at=e["collected_at"]))
        for step in pb["response_steps"]:
            measures.append(measure(step["code"], step["words"], "step for the analyst",
                                    f"{step['code']} {step['words']}. The playbook {pb['id']} names this step for the "
                                    "analyst; the system takes no step.", pb["id"], required=False))
        facts = [("alert", f"{alert['id']} {rule['name']}, raised {long_time(raised)}"),
                 ("alert type", pb["alert_type"]), ("playbook", pb["id"]),
                 ("analyst", named(d(), case["analyst_id"])), ("opened", long_time(case["opened_at"])),
                 ("evidence on the case", join(sorted(held)) if held else "none"), ("status", case["status"])]
        return {**received_only(case, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system takes no response step: the analyst does.")}

    @reg(app, "get", "/playbooks", "list_playbooks", "List the playbooks of the alert types",
         "List the playbooks security monitoring holds, one for each type of alert, each with its id, the alert type, "
         "the evidence a case must hold (code, what, and the minutes after the alert by which it is collected where the "
         "playbook sets one) and the response steps. It reads only.")
    def list_playbooks():
        items = list(d().get("mo_playbooks", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} playbooks, SEPB-1 to SEPB-4.")

    cid_p = Path(..., description="The case's id, for example SEC-6201.")

    @reg(app, "get", "/cases/{case_id}/evidence-check", "get_case_evidence_check",
         "Get one case checked against its playbook",
         "Read one case whole, in one call, checked against the playbook of its alert type. First the case as held: its "
         "alert, playbook, analyst, the day it was opened and the evidence collected, each piece with its code, source "
         "and time. Then, under added_by_the_company: the day of the review; the facts the reply opens with (alert, "
         "alert type, playbook, analyst, opened, evidence on the case, status); and measures, first one for each piece "
         "of evidence the playbook requires, then one for each response step, each with its code and words, a standing "
         "in the words of the marks (missing, too late, present, step for the analyst), a sentence with the source, the "
         "time collected and the playbook's time limit where it sets one, a source and the facts. Evidence collected "
         "exactly at the time limit counts as in time. The read changes nothing. An id the system does not hold answers "
         "404 with the id written out, and so does a closed case, which has no evidence check.")
    def get_case_evidence_check(case_id: str = cid_p):
        return whole(case_or_404(case_id))

    draft_operations(app, st, path="/cases/{case_id}/evidence-checklists", id_name="case_id", id_example="SEC-6201",
                     record_or_404=case_or_404, field="checklist_drafts", label="evidence_checklists",
                     what="evidence checklist", list_op="list_evidence_checklists", save_op="save_evidence_checklist",
                     for_whom="analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a piece of evidence or a response step", model_name="EvidenceChecklist",
                     unchanged="The case and its evidence are unchanged; no step is taken and no case is closed.")

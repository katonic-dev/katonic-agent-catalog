"""QMS, the corrective action requests to one supplier (Supplier Corrective Action Follow-Up), with the follow-up rules
SC-1 to SC-6. Registered on the QMS app by qms.build.

For a supplier the system lists each request that is open or closed in the 90 days before the company date, each with a
standing in the words of the marks (overdue, awaiting response, answered not verified, closed, cannot tell), the working
days the system counts, and the proposal the rules give. A follow-up sends nothing to a supplier
and closes no request: the effectiveness check is recorded in qms_decisions.py.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx, listing, reg
from ..seed_common import long_date, working_days_after
from ..seed_erp import name_of, who
from .checks import draft_models, measure, plural, register_check

MARKS = ("overdue", "awaiting response", "answered not verified", "closed", "cannot tell")
CHASE = "for the supplier quality engineer, chase the overdue responses"
VERIFY = "for the supplier quality engineer, verify the answered requests"
MISSING = "for the supplier quality engineer, cannot tell: due dates missing"
NOTHING = "for the supplier quality engineer, nothing to follow up"
PROPOSALS = (CHASE, VERIFY, MISSING, NOTHING)
CLOSED_WINDOW = 90


def follow_up_of(d: dict, f: dict, today: str) -> dict:
    sid = f["id"]
    start = (date.fromisoformat(today) - timedelta(days=CLOSED_WINDOW)).isoformat()
    requests = sorted((x for x in d.get("qms_scars", {}).values() if x["supplier_id"] == sid
                       and (x["status"] == "open" or (x["verified_on"] or "") >= start)), key=lambda x: x["raised_on"])
    rows = []
    for x in requests:
        head = f"{x['id']}, raised {long_date(x['raised_on'])}: \"{x['problem']}\""
        ref = f" (from {x['ncr_id']})" if x["ncr_id"] else ""
        for e in x.get("earlier_responses", []):
            ref += (f"; an answer received {long_date(e['response_received_on'])} was found not effective on "
                    f"{long_date(e['effectiveness']['on'])}")
        facts = {"response_due": x["response_due"], "response_received_on": x["response_received_on"],
                 "verified_on": x["verified_on"]}
        if x["verified_on"]:
            rows.append(measure(x["id"], "SC-5", "closed",
                                f"{head}{ref}; response received {long_date(x['response_received_on'])}; effectiveness "
                                f"verified {long_date(x['verified_on'])} by {who(d, x['verified_by'])}: closed.", x["id"], **facts))
        elif x["response_received_on"]:
            rows.append(measure(x["id"], "SC-4", "answered not verified",
                                f"{head}{ref}; response received {long_date(x['response_received_on'])}: \"{x['response']}\"; "
                                "no effectiveness check recorded.", x["id"], **facts))
        elif not x["response_due"]:
            rows.append(measure(x["id"], "SC-5", "cannot tell",
                                f"{head}{ref}; no response due date is recorded, so whether it is overdue cannot be told.",
                                x["id"], **facts))
        elif x["response_due"] < today:
            n = working_days_after(x["response_due"], today)
            rows.append(measure(x["id"], "SC-2", "overdue",
                                f"{head}{ref}; response due {long_date(x['response_due'])}, none received: overdue by "
                                f"{plural(n, 'working day')}.", x["id"], working_days_overdue=n, **facts))
        else:
            n = working_days_after(today, x["response_due"])
            on = " The response is due on the company date and is not yet overdue." if x["response_due"] == today else ""
            rows.append(measure(x["id"], "SC-3", "awaiting response",
                                f"{head}{ref}; response due {long_date(x['response_due'])}, "
                                f"{plural(n, 'working day')} left; none received yet.{on}", x["id"],
                                working_days_left=n, **facts))
    marks = [r["standing"] for r in rows]
    proposal = (CHASE if "overdue" in marks else VERIFY if "answered not verified" in marks
                else MISSING if "cannot tell" in marks else NOTHING)
    open_n = sum(1 for x in requests if x["status"] == "open")
    return {
        "headline": (f"{sid} {name_of(d, sid)}: {plural(len(requests), 'corrective action request')} listed, "
                     f"{open_n} open and {len(requests) - open_n} closed in the {CLOSED_WINDOW} days from {long_date(start)}; "
                     f"day of the follow-up {long_date(today)}."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The supplier quality engineer {who(d, 'EMP-408')} decides what to send to the supplier and what to verify.",
        "closed_window_starts": long_date(start),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    def file_of(supplier_id: str):
        return d().get("qms_supplier_files", {}).get(f"SQF-{supplier_id[4:]}") if supplier_id.startswith("SUP-") else None

    @reg(app, "get", "/sc-rules", "get_sc_rules", "Get the follow-up rules SC-1 to SC-6",
         "Read the follow-up rules of corrective action requests to suppliers, SC-1 to SC-6, each with its id, title and "
         "words. It judges no request: the follow-up read of a supplier does that.")
    def get_sc_rules():
        return listing(list(d().get("qms_sc_rules", {}).values()), sentence="The follow-up rules are SC-1 to SC-6.")

    @reg(app, "get", "/corrective-actions", "list_corrective_actions", "List the corrective action requests to suppliers",
         "List the corrective action requests as held: id, supplier_id, ncr_id (empty when none), problem, raised_on, "
         "response_due (empty when none is recorded), response_received_on, response, verified_on, verified_by and status "
         "(open, closed). A request checked with record_effectiveness_check also holds the check, or the earlier answers "
         "found not effective. It reads only and works nothing out.")
    def list_corrective_actions():
        items = list(d().get("qms_scars", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'request')}.")

    models = draft_models(
        "SupplierFollowUp", MARKS, PROPOSALS,
        point_help="The request's id, in the order of the system's rows, for example SCA-8503.",
        rule_example="SC-2", source_help="The request the fact comes from, by id.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the supplier quality engineer. May be left empty.")
    register_check(
        app, ctx, path="suppliers/{id}", param="supplier_id", param_help="The supplier's id, for example SUP-3101.",
        kind="supplier file", holder="QMS", lookup=file_of, whole=lambda f: follow_up_of(d(), f, today()),
        draft_field="follow_up_drafts", draft_label="supplier_follow_ups", draft_path="follow-ups", models=models,
        get_op=("get_supplier_file", "Get one supplier's quality file as held",
                "Read one supplier's quality file: the supplier's id and the count of follow-ups saved on it. The requests "
                "are read with the follow-up read. An id the QMS holds no file for answers 404 with the id written out."),
        case_op=("get_supplier_follow_up", "Get one supplier's corrective action requests with the follow-up worked out",
                 "Read one supplier's corrective action requests whole, in one call. Under added_by_the_company: the "
                 "headline sentence; check_rows, one for each request that is open or closed in the 90 days before the "
                 "company date, oldest first, each with the rule, a standing (overdue, awaiting response, answered not "
                 "verified, closed, cannot tell), a sentence and the facts (overdue counts the working days after the due "
                 "date; a request due on the company date is not yet overdue; working days leave out Saturdays, Sundays and "
                 "the holidays of Meridia); standing_by_row; proposal_the_rules_give; and the sentence on who decides. It "
                 "sends nothing. An id the QMS holds no file for answers 404 with the id written out."),
        list_op=("list_supplier_follow_ups", "List the follow-ups saved on a supplier",
                 "Read every follow-up saved on one supplier, oldest first, each with its version number, who wrote it and "
                 "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_supplier_follow_up", "Save a supplier follow-up for the supplier quality engineer (draft)",
                 "Save the follow-up of one supplier's corrective action requests: one row for each row the system gives, "
                 "each with what the records show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the "
                 "proposal and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
                 "earlier versions kept. It changes nothing else: nothing is sent to the supplier and no request is closed. "
                 "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row "
                 "is sent."),
        saved_sentence="Nothing was sent to the supplier and no request was closed.")

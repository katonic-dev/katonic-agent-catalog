"""Records, the interruptions part: the interruption rules ISR-1 to ISR-5 and the requests to interrupt studies. One read
measures every rule of a request, with the fee effect and the visa effect. Nothing here approves an interruption,
changes a fee account or reports to the immigration authority: the registry officer decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import add_working_days, d_ago, days_between, long_date, usd
from ..seed_finance import SCHEDULE
from ..seed_interruptions import EVIDENCE_AFTER_MONTHS, LATE_DAYS, MOST_MONTHS, TERM_SHARES
from ..seed_records import programme_of, student_of
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("met", "not met", "cannot tell", "fee effect", "visa effect", "no visa effect")
PROPOSALS = ("for the registry officer, evidence to confirm",
             "for the registry officer, rules not met",
             "for the registry officer, every rule met, with the effects listed")
DRAFTS = {"check_drafts": "interruption_request_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def req_or_404(ident: str) -> dict:
        r = d().get("rc_interruption_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("interruption request", ident.strip().upper(),
                            "The records system holds no interruption request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def m(rid, standing, sentence, source):
        return measure(rid, d()["rc_interruption_rules"][rid]["title"], standing, sentence, source)

    def isr1(r):
        said = f"The interruption is for {plural(r['months'], 'month')}"
        if r["months"] > MOST_MONTHS:
            return m("ISR-1", "not met", f"{said}, {r['months'] - MOST_MONTHS} more than the limit of {MOST_MONTHS}.", r["id"])
        if r["months"] == MOST_MONTHS:
            return m("ISR-1", "met", f"{said}, exactly the limit of {MOST_MONTHS} months, which is within it.", r["id"])
        return m("ISR-1", "met", f"{said}, within the limit of {MOST_MONTHS} months.", r["id"])

    def isr2(r):
        late = days_between(r["starts_on"], r["received_on"])
        said = f"The interruption starts on {long_date(r['starts_on'])} and the request was received on {long_date(r['received_on'])}"
        if late <= 0:
            return m("ISR-2", "met", f"{said}, before it starts.", r["id"])
        if late <= LATE_DAYS:
            return m("ISR-2", "met", f"{said}, {plural(late, 'day')} after it starts, within {LATE_DAYS} days.", r["id"])
        return m("ISR-2", "not met", f"{said}, {plural(late, 'day')} after it starts, more than {LATE_DAYS} days.", r["id"])

    def isr3(r):
        said = f"The grounds are {r['grounds']} and the interruption is for {plural(r['months'], 'month')}"
        needs = r["grounds"] in ("health", "personal") and r["months"] > EVIDENCE_AFTER_MONTHS
        if not needs:
            return m("ISR-3", "met", f"{said}, so no evidence is needed.", r["id"])
        if r["evidence"] == "to follow":
            return m("ISR-3", "cannot tell", f"{said}, so evidence is needed; the request says it is to follow and none is "
                                             "held yet.", r["id"])
        if not r["evidence"]:
            return m("ISR-3", "not met", f"{said}, so evidence is needed, and none is held.", r["id"])
        return m("ISR-3", "met", f"{said}; the evidence held is {r['evidence']}.", r["id"])

    def isr4(r, stu):
        full = SCHEDULE.get((stu.get("fee_status"), "full-time"), 0.0)
        fee = full if stu.get("mode") == "full-time" else full / 2
        today = st.settings.university_today
        term, share = next(((t, s) for t, last, s in TERM_SHARES if r["starts_on"] <= d_ago(today, -last)),
                           TERM_SHARES[-1][::2])
        return m("ISR-4", "fee effect", f"The interruption starts in the {term}, so {int(share * 100)}% of the year's fee "
                                        f"is charged: {usd(fee * share)} of the {stu.get('fee_status')} {stu.get('mode')} "
                                        f"fee of {usd(fee)}. No account is changed.", r["student_id"])

    def isr5(r):
        sponsored = ("sponsorship of " + r["student_id"]) in d().get("rc_sponsored_students", {})
        if not sponsored:
            return m("ISR-5", "no visa effect", f"{r['student_id']} is not a sponsored student, so the interruption has no "
                                                "visa effect.", r["student_id"])
        due = add_working_days(r["starts_on"], 10)
        return m("ISR-5", "visa effect", f"{r['student_id']} is a sponsored student, so the interruption is reportable to "
                                         f"the immigration authority under SPD-1 by {long_date(due)}, 10 working days after "
                                         "it starts; the sponsor compliance officer reports it.", r["student_id"])

    def whole(r: dict) -> dict:
        stu = student_of(d(), r["student_id"]) or {}
        prog = programme_of(d(), stu.get("programme_id")) or {}
        measures = [isr1(r), isr2(r), isr3(r), isr4(r, stu), isr5(r)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("programme", f"{prog.get('id')} {prog.get('name')}"),
                 ("grounds", r["grounds"]), ("starts", long_date(r["starts_on"])), ("length", plural(r["months"], "month")),
                 ("received", long_date(r["received_on"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system approves no interruption, changes no fee account and reports nothing: the registry "
                          "officer decides.")}

    @reg(app, "get", "/interruptions/rules", "get_interruption_rules", "Get the interruption rules",
         "Read the interruption rules ISR-1 to ISR-5, each with its id, title and words. It judges no request.")
    def get_interruption_rules():
        return listing(list(d().get("rc_interruption_rules", {}).values()),
                       sentence="The interruption rules are ISR-1 to ISR-5.")

    irq_p = Path(..., description="The interruption request's id, for example IRQ-7101.")

    @reg(app, "get", "/interruptions/{request_id}/review", "get_interruption_review",
         "Get one interruption request with every rule measured",
         "Read one request to interrupt studies whole, in one call. First the request as held: the student, the grounds, "
         "the day the interruption starts, its length in months, the day it was received and any evidence. Then, under "
         "added_by_the_university: the day of the review; the facts the reply opens with (student, programme, grounds, "
         "starts, length, received, status); and measures, one for each rule ISR-1 to ISR-5 in order, each with a standing "
         "in the words of the marks (met, not met, cannot tell for ISR-1 to ISR-3; fee effect for ISR-4; visa effect or no "
         "visa effect for ISR-5), a sentence with every day, month and amount, and a source. Exactly 12 months is within "
         "the limit. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_interruption_review(request_id: str = irq_p):
        return whole(req_or_404(request_id))

    draft_operations(app, st, path="/interruptions/{request_id}/checks", id_name="request_id", id_example="IRQ-7101",
                     record_or_404=req_or_404, field="check_drafts", label="interruption_request_checks",
                     what="interruption request check", list_op="list_interruption_request_checks",
                     save_op="save_interruption_request_check", for_whom="registry officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an interruption rule", model_name="InterruptionRequestCheck",
                     unchanged="The request is unchanged; no interruption is approved, no fee account is changed and "
                               "nothing is reported.")

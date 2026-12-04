"""Security assurance, the supplier part: the supplier evidence rules SE-SE-1 to SE-SE-6 and the evidence sets.

Two reads serve Supplier Security Evidence Review. The question gives one evidence set with the report's scope and the
auditor's exceptions as text, and two closed lists a model picks from: the services the company buys from the supplier,
and the control areas. The review takes the model's answer, measures each pick against its list and the report's words,
checks the report's period, the certificate and the penetration test against the day of the review, and writes one
standard follow-up question for each thing found. Nothing here writes to a supplier or accepts its evidence.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_assurance_suppliers import AREAS, CURRENT_DAYS
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, plural, received_only, worked

MARKS = ("not a choice", "check the words", "questions", "out of date", "gap", "exclusion", "exception",
         "not worked out", "none stated", "current", "none")
PROPOSALS = (
    "for the security assurance lead, a pick is missing or not on its list: read that part of the report by hand",
    "for the security assurance lead, check the words a pick rests on against the report, then send the questions",
    "for the security assurance lead, send the follow-up questions to the supplier before the review is closed",
    "for the security assurance lead, record the supplier's evidence as complete, or change the memo")
DRAFTS = {"memo_drafts": "supplier_evidence_memos"}
FAULTS = ("not a choice", "check the words")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def set_or_404(ident: str) -> dict:
        sid = ident.strip().upper()
        r = d().get("sa_supplier_evidence", {}).get(sid)
        if r is None:
            raise not_found("supplier evidence set", sid, "Security assurance holds no supplier evidence set with "
                                                          "that id. Nothing else was looked up and nothing was saved.")
        return r

    def question_of(s: dict) -> dict:
        return {"evidence_set": s["id"], "items": [
            {"item": "exclusion",
             "ask": f'Which service does the report\'s scope exclude? The scope reads: "{s["report_scope"]}" Pick the '
                    "one service the scope says is excluded. Where it excludes none of them, answer none.",
             "choices": [{"choice": v, "means": f"The company buys {v} from the supplier."}
                         for v in s["services_bought"]]},
            {"item": "exception",
             "ask": f'In which control area did the auditor note an exception? The auditor wrote: '
                    f'"{s["report_exceptions"]}" Pick the one control area. Where no exception was noted, answer '
                    "none.",
             "choices": [{"choice": a, "means": f"An exception in {a}."} for a in AREAS]}]}

    def whole(s: dict, answer: str) -> dict:
        picks, now, rows, ask = picks_of(answer), today(), [], []
        # SE-SE-1, the report's period
        age = days_between(s["report_period_to"], now)
        edge = f", exactly the {CURRENT_DAYS} days that still count" if age == CURRENT_DAYS else ""
        if age <= CURRENT_DAYS:
            rows.append(measure("SE-SE-1", "Assurance report period", "current",
                                f"The report's period ended on {long_date(s['report_period_to'])}, {age} days before "
                                f"the day of the review{edge}.", s["id"], days=age))
        else:
            rows.append(measure("SE-SE-1", "Assurance report period", "out of date",
                                f"The report's period ended on {long_date(s['report_period_to'])}, {age} days before "
                                f"the day of the review, more than the {CURRENT_DAYS} days allowed.", s["id"],
                                days=age))
            ask.append(f"Please send the assurance report for the period after {long_date(s['report_period_to'])}.")
        # SE-SE-2, the certificate
        cert = s["certificate_valid_to"]
        if cert is None:
            rows.append(measure("SE-SE-2", "Certificate", "gap", "No security certificate is held for the supplier.",
                                s["id"]))
            ask.append("Please send a current security certificate.")
        elif cert >= now:
            rows.append(measure("SE-SE-2", "Certificate", "current",
                                f"The certificate is valid to {long_date(cert)}, {days_between(now, cert)} days after "
                                "the day of the review.", s["id"]))
        else:
            rows.append(measure("SE-SE-2", "Certificate", "out of date",
                                f"The certificate was valid to {long_date(cert)}, {days_between(cert, now)} days "
                                "before the day of the review.", s["id"]))
            ask.append(f"Please send the renewed certificate; the one held was valid to {long_date(cert)}.")
        # SE-SE-3, the penetration test
        age, open_high = days_between(s["test_made_on"], now), s["test_high_findings_open"]
        if age > CURRENT_DAYS:
            rows.append(measure("SE-SE-3", "Penetration test", "out of date",
                                f"The test was made on {long_date(s['test_made_on'])}, {age} days before the day of "
                                f"the review, more than the {CURRENT_DAYS} days allowed.", s["id"], days=age))
            ask.append(f"Please send the summary of a penetration test made in the {CURRENT_DAYS} days before.")
        elif open_high:
            rows.append(measure("SE-SE-3", "Penetration test", "gap",
                                f"The test of {long_date(s['test_made_on'])} is current, and "
                                f"{plural(open_high, 'high finding')} of it {'is' if open_high == 1 else 'are'} "
                                "still open.", s["id"], open_high=open_high))
            ask.append(f"Please say when the {plural(open_high, 'open high finding')} of the test of "
                       f"{long_date(s['test_made_on'])} will be closed.")
        else:
            rows.append(measure("SE-SE-3", "Penetration test", "current",
                                f"The test was made on {long_date(s['test_made_on'])}, {age} days before the day of "
                                "the review, and no high finding is open.", s["id"], days=age))
        # SE-SE-4, the scope exclusion
        listed = {plain(v): v for v in s["services_bought"]}
        state, service, quote, raw = pick_for(picks, "exclusion", listed, s["report_scope"])
        fault = pick_fault(state, "exclusion", len(listed), quote, raw, "report's scope")
        if fault:
            rows.append(measure("SE-SE-4", "Scope exclusion", fault[0], fault[1], s["id"]))
        elif state == "none":
            rows.append(measure("SE-SE-4", "Scope exclusion", "none stated",
                                ("The scope does not exclude the service the company buys, by the answer given."
                                 if len(listed) == 1 else
                                 f"The scope excludes none of the {len(listed)} services the company buys, by the "
                                 "answer given."), s["id"]))
        else:
            rows.append(measure("SE-SE-4", "Scope exclusion", "exclusion",
                                f'The report excludes {service}, which the company buys. The scope reads: "{quote}".',
                                s["id"], picked=service, quote=quote))
            ask.append(f"Please say what assurance covers {service}, which the report excludes.")
        # SE-SE-5, the exception noted
        areas = {plain(a): a for a in AREAS}
        state, area, quote, raw = pick_for(picks, "exception", areas, s["report_exceptions"])
        fault = pick_fault(state, "exception", len(areas), quote, raw, "auditor's words")
        if fault:
            rows.append(measure("SE-SE-5", "Exception noted", fault[0], fault[1], s["id"]))
        elif state == "none":
            rows.append(measure("SE-SE-5", "Exception noted", "none stated",
                                "The auditor noted no exception, by the answer given.", s["id"]))
        else:
            rows.append(measure("SE-SE-5", "Exception noted", "exception",
                                f'The auditor noted an exception in {area}. The auditor wrote: "{quote}".', s["id"],
                                picked=area, quote=quote))
            ask.append(f"Please say what was done about the exception in {area}.")
        # SE-SE-6, the follow-up questions
        if rows[3]["standing"] in FAULTS or rows[4]["standing"] in FAULTS:
            rows.append(measure("SE-SE-6", "Follow-up questions", "not worked out",
                                "The follow-up questions are not complete, because a pick above is not settled.",
                                s["id"]))
        elif ask:
            rows.append(measure("SE-SE-6", "Follow-up questions", "questions",
                                f"{plural(len(ask), 'question')} for {s['supplier']}: " +
                                " ".join(f"({n}) {q}" for n, q in enumerate(ask, 1)), s["id"], questions=ask))
        else:
            rows.append(measure("SE-SE-6", "Follow-up questions", "none",
                                f"No follow-up question for {s['supplier']}: every period is current, and no gap, "
                                "exclusion or exception is found.", s["id"], questions=[]))
        facts = [("supplier", s["supplier"]), ("services bought", ", ".join(s["services_bought"])),
                 ("reviewer", named(d(), s["reviewer_id"])), ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(now), facts, rows,
            decision_note="The system writes to no supplier and accepts no evidence: the security assurance lead "
                          "decides.")}

    @reg(app, "get", "/supplier-evidence/rules", "get_supplier_evidence_rules", "Get the supplier evidence rules",
         "Read the supplier evidence rules SE-SE-1 to SE-SE-6, each with its id, title and words, with the control "
         "areas and the days within which a report or a test is current. It reviews no evidence.")
    def get_supplier_evidence_rules():
        return listing(list(d().get("sa_supplier_evidence_rules", {}).values()), control_areas=list(AREAS),
                       current_days=CURRENT_DAYS,
                       sentence=f"The supplier evidence rules are SE-SE-1 to SE-SE-6. A report or a test is current "
                                f"for {CURRENT_DAYS} days.")

    sid_p = Path(..., description="The supplier evidence set's id, for example SESE-9701.")

    @reg(app, "get", "/supplier-evidence/{set_id}/question", "get_supplier_evidence_question",
         "Get the question of one supplier evidence set",
         "Read one supplier evidence set, in one call, with the question of its review. First the set as received: "
         "the supplier, the services the company buys, the day the report's period ended, the day the certificate is "
         "valid to, the day of the penetration test and its open high findings, and the report's scope and the "
         "auditor's exceptions as text. Then, under added_by_the_company: the day of the review and the question: two "
         "items (exclusion, exception), each with what is asked and a closed list of choices: the services the "
         "company buys, and the control areas. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_supplier_evidence_question(set_id: str = sid_p):
        s = set_or_404(set_id)
        return {**received_only(s, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(s)}}

    @reg(app, "get", "/supplier-evidence/{set_id}/review", "get_supplier_evidence_review",
         "Get one supplier evidence set with an answer measured",
         "Read one supplier evidence set whole, in one call, with an answer to its question measured. The answer is "
         'one JSON object, {"picks": [{"item": "exclusion", "choice": "a service the company buys", "quote": "words '
         'of the scope"}, {"item": "exception", "choice": "access control", "quote": "words of the auditor"}]}; '
         '"none" says the report states none. First the set as received. Then, under added_by_the_company: the day of '
         "the review; the facts the reply opens with (supplier, services bought, reviewer, status); and measures, one "
         "for each rule SE-SE-1 to SE-SE-6 in order (assurance report period, certificate, penetration test, scope "
         "exclusion, exception noted, follow-up questions), each with a standing in the words of the marks (not a "
         "choice, check the words, questions, out of date, gap, exclusion, exception, not worked out, none stated, "
         "current, none), a sentence, a source and the facts. The read changes nothing. An answer that is not one "
         "JSON object with a list of picks answers 422; an id the system does not hold answers 404 with the id "
         "written out.")
    def get_supplier_evidence_review(set_id: str = sid_p,
                                     answer: str = Query(..., description='The answer as JSON text, for example '
                                                                          '{"picks": [{"item": "exception", '
                                                                          '"choice": "none", "quote": ""}]}.')):
        return whole(set_or_404(set_id), answer)

    draft_operations(app, st, path="/supplier-evidence/{set_id}/memos", id_name="set_id",
                     id_example="SESE-9701", record_or_404=set_or_404, field="memo_drafts",
                     label="supplier_evidence_memos", what="supplier evidence memo",
                     list_op="list_supplier_evidence_memos", save_op="save_supplier_evidence_memo",
                     for_whom="security assurance lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a supplier evidence rule", model_name="SupplierEvidenceMemo",
                     unchanged="The evidence set is unchanged; nothing is sent to the supplier and no evidence is "
                               "accepted.")

"""Grants, the monitoring part: a recipient's progress report on a running grant, read against its grant agreement as the
parts of the monitoring review, and the review drafts saved on it. Registered on the grants app by grants.build.

For a progress report the system gives the grant with its payments, each milestone of the agreement as met, late, not
reported or not yet due at the end of the period, and each budget line as on plan or off plan (spent more than the line
agreed). A milestone the recipient reports done on a day after the report was received is set apart, and neither date
is chosen. Nothing here makes, holds back or claws back a payment.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import days_between, long_date, usd
from .case_files import case_file_operations, draft_body, drafts_left_out, part
from .review_shared import plural

FIELD = "review_drafts"
STANDINGS = ("on file", "met", "late", "not reported", "not yet due", "on plan", "off plan", "records disagree")
PROPOSALS = ("for the grants officer, the records disagree: settle them with the recipient before the next payment is "
             "considered",
             "for the grants officer, milestones are not reported or lines are off plan: ask the recipient before the next "
             "payment is considered",
             "for the grants officer, milestones were met late: note them on the grant file",
             "for the grants officer, the report is in line with the agreement: the next payment can be considered")

ReviewDraft = draft_body(
    "GrantMonitoringReviewDraft",
    part_words="The grant; Payments; one part for each milestone (M1, M2 and on); one part for each budget line.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); not reported or off plan "
                   "(any part is not reported or off plan); met late (any part is late); otherwise in line."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("gr_progress_reports", {}).get(ident.strip().upper())

    def name_of(bid: str) -> str:
        b = st.data.get("rg_businesses", {}).get(bid) or {}
        return f"{bid} {b['trading_name']}" if b.get("trading_name") else bid

    def whole(r: dict) -> dict:
        g = r["agreement"]
        done = {m["milestone"]: m["done_on"] for m in r["milestones_reported"]}
        spent = {s["line"]: s["spent_usd"] for s in r["spent"]}
        paid = sum(p["amount_usd"] for p in g["payments"])
        parts = [part("The grant", (f"{g['id']}, {g['title']}, {name_of(g['recipient_organisation_id'])}, round "
                                    f"{g['round_id']}, {usd(g['amount_awarded_usd'])} awarded. Progress report {r['id']} "
                                    f"received on {long_date(r['received_on'])}, for the period to "
                                    f"{long_date(r['period_end'])}."), g["id"], "on file"),
                 part("Payments", (f"{plural(len(g['payments']), 'instalment')} paid, {usd(paid)} of "
                                   f"{usd(g['amount_awarded_usd'])}: " + "; ".join(
                                       f"instalment {p['instalment']} of {usd(p['amount_usd'])} on "
                                       f"{long_date(p['paid_on'])}" for p in g["payments"])
                                   + f". The report gives {usd(sum(spent.values()))} spent."), g["id"], "on file")]
        for m in g["milestones"]:
            name, due, on = f"{m['id']} {m['what']}", m["due_on"], done.get(m["id"])
            if on and on > r["received_on"]:
                parts.append(part(name, (f"Due on {long_date(due)}. The report gives it done on {long_date(on)}, after "
                                         f"the report was received on {long_date(r['received_on'])}. Neither date is "
                                         "chosen."), r["id"], "records disagree"))
            elif on and on > due:
                parts.append(part(name, (f"Due on {long_date(due)}, done on {long_date(on)}: "
                                         f"{plural(days_between(due, on), 'day')} late."), r["id"], "late"))
            elif on:
                parts.append(part(name, f"Due on {long_date(due)}, done on {long_date(on)}.", r["id"], "met"))
            elif due <= r["period_end"]:
                parts.append(part(name, (f"Due on {long_date(due)}, within the period. The report does not say it was "
                                         "done."), r["id"], "not reported"))
            else:
                parts.append(part(name, f"Due on {long_date(due)}, after the period.", g["id"], "not yet due"))
        for line in g["budget_lines"]:
            got = spent.get(line["line"], 0.0)
            over = got > line["agreed_usd"]
            text = (f"{usd(got)} spent of {usd(line['agreed_usd'])} agreed"
                    + (f": {usd(got - line['agreed_usd'])} over the line." if over else "."))
            parts.append(part(f"Budget line: {line['line']}", text, r["id"], "off plan" if over else "on plan"))
        settle = [p for p in parts if p["standing"] in ("records disagree", "not reported", "off plan", "late")]
        return {"id": r["id"], "received_on": r["received_on"], "agreement_id": g["id"],
                "drafts_on_file": drafts_left_out(r, FIELD, "review drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": (f"{r['id']}, the progress report on {g['id']} {g['title']}, received on "
                                  f"{long_date(r['received_on'])}."),
                    "for_whom": "the grants officer",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} parts, nothing to settle."),
                }}

    case_file_operations(
        app, st, base="/progress-reports", param="report_id", example="GPR-8401", noun="progress report",
        system="grants system", lookup=lookup, whole=whole, field=FIELD, body=ReviewDraft,
        read_op="get_progress_report_review", read_summary="Get one progress report read against its grant agreement",
        read_description=(
            "Read one progress report a recipient sent on a running grant, whole, in one call, against its grant agreement. "
            "Under added_by_the_authority: case_line; for_whom; parts, each with part, sentence, source and standing (on "
            "file, met, late, not reported, not yet due, on plan, off plan, records disagree): the grant; the payments made "
            "with the amount the report gives as spent; one part for each milestone of the agreement (met, late with the "
            "days, not reported when due within the period, not yet due, or records disagree when the report gives it done "
            "after the report was received); and one part for each budget line (off plan when more was spent than the line "
            "agreed). Then a sentence. The read makes no payment. Saved review drafts are not part of this read: "
            "drafts_on_file only counts them. A report the system does not hold answers 404 with the id written out."),
        list_op="list_progress_report_reviews", list_summary="List the review drafts saved on a progress report",
        save_op="save_progress_report_review",
        save_summary="Save the monitoring review of a progress report for the grants officer (draft)",
        save_description=(
            "Save the monitoring review of one progress report: one row for each part, each with what the records show, "
            "the source and the standing (on file, met, late, not reported, not yet due, on plan, off plan, records "
            "disagree), then the proposal (for the grants officer: the records disagree, settle them with the recipient "
            "before the next payment is considered; milestones are not reported or lines are off plan, ask the recipient "
            "before the next payment is considered; milestones were met late, note them on the grant file; or the report "
            "is in line with the agreement, the next payment can be considered) and an optional summary. This is a draft: "
            "stored with who wrote it, a time and a version number, with earlier versions kept. It makes, holds back and "
            "claws back no payment. Refused with 422, and nothing saved, when a standing or the proposal is not one of the "
            "words above or no row is sent. A report the system does not hold answers 404 and nothing is saved."),
        draft_noun="review draft", unchanged="No payment is made, held back or clawed back.")

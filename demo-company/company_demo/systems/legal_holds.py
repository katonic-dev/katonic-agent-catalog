"""Legal, Litigation Hold Check, registered on the legal app: one whole-case read that works out every rule (rule_measures
in the order of the table, then proposal_the_rules_give), a listing of the drafts saved and one save of a draft. Nothing
here sends a notice or chases a custodian."""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, reg
from .legal_shared import (ENTITY_NAMES, ROW_COLUMNS, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model,
                           drafts_listing, first_that_applies, held_record, join, long_date, measure, money, named,
                           not_held, plural, plus, read_answer, save_draft, standings_sentence, upper, written_out)

SILENT = RULES_HOLD_NOTHING

LH_MARKS = ["acknowledged", "awaiting", "not acknowledged", "not notified", "not recorded"]
LH_PROPOSALS = ["for disputes counsel, the custodian list is not on record", "for disputes counsel, custodians not notified",
                "for disputes counsel, acknowledgements to chase", "for disputes counsel, acknowledgements awaited",
                "for disputes counsel, every custodian has acknowledged"]
ACK_DAYS = 7


def lh_check(d: dict, today: date, h: dict) -> dict:
    sent = {s["employee_id"]: s for s in h["sent"]}
    rows = []
    if not h.get("custodian_list"):
        rows.append(measure("Custodian list", "LH-1, LH-4", "not recorded",
                            f"{h['matter_id']} has no custodian list on record, so who must be sent the notice cannot be "
                            f"told (LH-4). The notice was sent to {plural(len(h['sent']), 'person', 'people')}: "
                            f"{join(named(d, s['employee_id']) for s in h['sent'])}.", "the custodian list"))
    for e in h.get("custodian_list") or []:
        who = named(d, e)
        s = sent.get(e)
        if s is None:
            rows.append(measure(who, "LH-1, LH-2", "not notified", f"On the custodian list of {h['matter_id']}; the notice "
                                "was not sent to this custodian.", "the custodian list", employee_id=e))
            continue
        n = -ahead(today, s["sent_on"])
        if s.get("acknowledged_on"):
            k = -ahead(date.fromisoformat(s["acknowledged_on"]), s["sent_on"])
            when = "the day it was sent" if k == 0 else f"{plural(k, 'day')} after it was sent"
            rows.append(measure(who, "LH-3", "acknowledged", f"Sent {long_date(s['sent_on'])}; acknowledged "
                                f"{long_date(s['acknowledged_on'])}, {when}.", "the hold notice", employee_id=e))
        elif n <= ACK_DAYS:
            edge = ", exactly 7 days" if n == ACK_DAYS else ""
            rows.append(measure(who, "LH-3", "awaiting", f"Sent {long_date(s['sent_on'])}, {ahead_words(-n)}{edge}; no "
                                "acknowledgement recorded, within 7 days.", "the hold notice", employee_id=e, days=n))
        else:
            rows.append(measure(who, "LH-3", "not acknowledged", f"Sent {long_date(s['sent_on'])}, {ahead_words(-n)}; no "
                                "acknowledgement recorded, more than 7 days.", "the hold notice", employee_id=e, days=n))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("not recorded",), LH_PROPOSALS[0]), (("not notified",), LH_PROPOSALS[1]),
                                   (("not acknowledged",), LH_PROPOSALS[2]), (("awaiting",), LH_PROPOSALS[3])],
                                  LH_PROPOSALS[4])
    return {"rows": rows, "proposal": proposal}


HoldDraft = draft_model("LitigationHoldCheck", ROW_COLUMNS, LH_MARKS, LH_PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    def held(record_set, ident, kind, hint):
        return held_record(d(), record_set, ident, kind, hint)

    def written(added: dict, **dates) -> dict:
        return written_out(added, **dates)

    lhn_p = Path(..., description="The hold notice's id, for example LHN-5201.")

    def hold_of(ident):
        return held("lg_hold_notices", ident, "hold notice", "Hold notices are LHN-5201 to LHN-5298.")

    @reg(app, "get", "/hold-notices", "list_hold_notices", "List the legal hold notices",
         "List the legal hold notices, each with its matter, the day issued, who issued it, the records it covers, the "
         "matter's custodian list and to whom it was sent. It reads only.")
    def list_hold_notices():
        items = list(d().get("lg_hold_notices", {}).values())
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'hold notice')}."}

    @reg(app, "get", "/litigation-hold-checks/{hold_id}", "get_litigation_hold_check",
         "Get a hold notice with every hold rule worked out",
         "Read one legal hold notice, whole, in one call: its matter with the title, the day issued, who issued it, the "
         "records it covers, the matter's custodian list and each person it was sent to with the day sent and any "
         "acknowledgement. Then under added_by_the_company: rule_measures, one row for each custodian of the list in its "
         "order (or one row Custodian list where the matter has none), each with a standing in the words of the marks "
         "(acknowledged, awaiting, not acknowledged, not notified, not recorded), standings_sentence and "
         "proposal_the_rules_give. Exactly 7 days after sending with no acknowledgement is awaiting; 8 is not "
         "acknowledged. A hold notice not held answers 404. It chases no one and sends nothing.")
    def get_litigation_hold_check(hold_id: str = lhn_p):
        h = hold_of(hold_id)
        r = lh_check(d(), today(), h)
        matter = d().get("lg_matters", {}).get(h["matter_id"], {})
        return read_answer(h, {"check_drafts": "litigation hold checks"},
                           written({"rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"]},
                                   issued=h["issued_on"]),
                           matter_title=matter.get("title"), issued_by_name=named(d(), h["issued_by"]),
                           custodians=[named(d(), e) for e in h.get("custodian_list") or []])

    @reg(app, "get", "/litigation-hold-checks/{hold_id}/reviews", "list_litigation_hold_checks",
         "List the litigation hold checks saved on a hold notice",
         "Read every litigation hold check saved on one hold notice, oldest first, with version, author, time, rows, "
         "proposal and summary. With none saved the list is empty and a sentence says so. A hold notice not held answers "
         "404.")
    def list_litigation_hold_checks(hold_id: str = lhn_p):
        h = hold_of(hold_id)
        return drafts_listing(h.get("check_drafts", []), h["id"], "litigation hold check")

    @reg(app, "post", "/litigation-hold-checks/{hold_id}/reviews", "save_litigation_hold_check",
         "Save a litigation hold check for disputes counsel (draft)",
         "Save the check of one hold notice: the rows in the order of the table, each with the check, what the records "
         "show, the rule and a mark (acknowledged, awaiting, not acknowledged, not notified, not recorded), the proposal "
         "and an optional summary. A draft kept on the hold notice. It chases no one and sends nothing. Refused with 422 "
         "when a mark or the proposal is not one of the words given; 404 for a hold notice not held.")
    def save_litigation_hold_check(body: HoldDraft, hold_id: str = lhn_p):
        h = hold_of(hold_id)
        return save_draft(st, h, "check_drafts", body, "hold_id", h["id"], "Litigation hold check",
                          "Nothing was sent and no custodian was chased.")

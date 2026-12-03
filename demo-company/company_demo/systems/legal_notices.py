"""Legal, Contract Expiry and Notice Watch, registered on the legal app: one whole-case read that works out every rule
(rule_measures in the order of the table, then proposal_the_rules_give), a listing of the drafts saved and one save of a
draft. Nothing here sends a notice."""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, reg
from .legal_shared import (ENTITY_NAMES, ROW_COLUMNS, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model,
                           drafts_listing, first_that_applies, held_record, join, long_date, measure, money, named,
                           not_held, plural, plus, read_answer, save_draft, standings_sentence, upper, written_out)

SILENT = RULES_HOLD_NOTHING
NOTE = ("The system names the records only and judges no person. It decides nothing, and sends, signs, files, changes "
        "and agrees nothing.")

CE_MARKS = ["notice due", "passed", "expires", "notice given", "nothing due", "not recorded"]
CE_PROPOSALS = ["for commercial counsel, a record is incomplete", "for commercial counsel, a notice day has passed",
                "for commercial counsel, notices to send", "for the contract owner, a contract expiring",
                "for commercial counsel, no notice to send"]
WINDOW = 90


def ce_proposal(rows) -> str:
    return first_that_applies([r["standing"] for r in rows],
                              [(("not recorded",), CE_PROPOSALS[0]), (("passed",), CE_PROPOSALS[1]),
                               (("notice due",), CE_PROPOSALS[2]), (("expires",), CE_PROPOSALS[3])], CE_PROPOSALS[4])


def ce_row(d: dict, today: date, c: dict) -> tuple[dict, str | None]:
    """One row for one contract, and the date it sorts by (None where none can be told)."""
    item = f"{c['id']}, {c['title']}"
    owner = f"Owner {named(d, c['owner_id'])}."
    where = f"{c['counterparty']}; {ENTITY_NAMES.get(c['entity_id'], c['entity_id'])} ({c['entity_id']})"
    end = c.get("end_date")
    if not c["renews_automatically"]:
        if not end:
            return measure(item, "CE-1, CE-7", "not recorded", f"Ends without renewing; the record gives no end date, so "
                           f"the end cannot be told (CE-7). {owner}", where), None
        n = ahead(today, end)
        st = "expires" if n <= WINDOW else "nothing due"
        edge = ", exactly 90 days" if n == WINDOW else ""
        tail = "; no notice is needed." if st == "expires" else ", more than 90 days."
        return measure(item, "CE-5", st, f"Ends on {long_date(end)}, {ahead_words(n)}{edge}, without renewing{tail} "
                       f"{owner}", where, end_date=end, days=n), end
    if not end or c.get("notice_days") is None:
        missing = "no end date" if not end else "no notice period"
        return measure(item, "CE-1, CE-7", "not recorded",
                       f"Renews automatically for {c['renewal_term']}" + (f"; ends {long_date(end)}" if end else "") +
                       f"; the record gives {missing}, so the last day to give notice cannot be told (CE-7). {owner}",
                       where), None
    last = plus(end, -c["notice_days"])
    n = ahead(today, last)
    head = (f"Renews automatically for {c['renewal_term']} unless notice is given; ends {long_date(end)}; notice period "
            f"{plural(c['notice_days'], 'day')}")
    if c.get("notice_given_on"):
        return measure(item, "CE-6", "notice given", f"{head}; notice was given on {long_date(c['notice_given_on'])}, for "
                       f"the last day {long_date(last)}. {owner}", where, last_day=last), last
    if n < 0:
        return measure(item, "CE-2, CE-4", "passed", f"{head}; the last day to give notice was {long_date(last)}, "
                       f"{ahead_words(n)}, and no notice is recorded, so the contract renews on its terms. {owner}",
                       where, last_day=last, days=n), last
    if n <= WINDOW:
        edge = ", exactly 90 days" if n == WINDOW else ""
        return measure(item, "CE-2, CE-3", "notice due", f"{head}; the last day to give notice is {long_date(last)}, "
                       f"{ahead_words(n)}{edge}. Notice goes to {c['notice_to']}. {owner}", where, last_day=last,
                       days=n), last
    return measure(item, "CE-2, CE-3", "nothing due", f"{head}; the last day to give notice is {long_date(last)}, "
                   f"{ahead_words(n)}, more than 90 days. {owner}", where, last_day=last, days=n), last


WatchDraft = draft_model("ContractNoticeWatch", ROW_COLUMNS, CE_MARKS, CE_PROPOSALS, head={
    "contract": (str, Field("", description="The contract the watch is for (LCT-5101), or today, a hyphen or nothing."))})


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

    def watch_case(contract) -> dict:
        t = today()
        word = (contract or "").strip()
        if word.lower() in ("", "today", "-", t.isoformat()):
            items = []
            for c in d().get("lg_term_contracts", {}).values():
                row, sort = ce_row(d(), t, c)
                if row["standing"] in ("notice due", "passed", "expires", "not recorded"):
                    items.append((sort or "9999-12-31", c["id"], row))
            items.sort()
            return {"for": f"today, {long_date(t.isoformat())}", "key": f"CNW-{t.isoformat()}",
                    "contracts_read": [i for _, i, _ in items], "rows": [r for _, _, r in items]}
        cid = upper(word)
        c = d().get("lg_term_contracts", {}).get(cid)
        if c is None:
            raise not_held("term contract", cid, "Term contracts are LCT-5101 to LCT-5198.")
        row, _ = ce_row(d(), t, c)
        return {"for": cid, "key": f"CNW-{cid}", "contracts_read": [cid], "rows": [row]}

    @reg(app, "get", "/term-contracts", "list_term_contracts", "List the register of term contracts",
         "List the term contracts of the register, each with its title, counterparty, entity, owner, end date, whether it "
         "renews automatically, the notice period in days, the party notice goes to and any notice given. Filters, "
         "optional: words (any word of the title or the counterparty). It reads only and works out no date.")
    def list_term_contracts(words: str | None = Query(None, description="Words to look for.")):
        items = [c for c in d().get("lg_term_contracts", {}).values() if any_word(words, c["title"], c["counterparty"])]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'contract')}." if items else "No term contract held matches."}

    @reg(app, "get", "/contract-notice-watch", "get_contract_notice_watch",
         "Get the contract notice watch of a contract, or for today, with every rule worked out",
         "Read the contract notice watch in one call, for one term contract (LCT-5101) or, with today, a hyphen or nothing, "
         "for the run for the company's date: each contract read with its title, counterparty, entity, owner, end date, "
         "renewal, notice period and notice given; and under added_by_the_company rule_measures, one row for each contract "
         "with the last day to give notice (the end date less the notice period) and its days, a standing in the words of "
         "the marks (notice due, passed, expires, notice given, nothing due, not recorded), standings_sentence and "
         "proposal_the_rules_give. Exactly 90 days ahead is due; 91 is not. The run for today lists each contract notice "
         "due, passed, expiring within 90 days or not recorded, in date order, those with no date last. A contract not "
         "held answers 404. It sends no notice.")
    def get_contract_notice_watch(contract: str | None = Query(None, description="LCT-5101, or today.")):
        r = watch_case(contract)
        saved = d().get("lg_contract_notice_watches", {}).get(r["key"], {})
        contracts = [{**d()["lg_term_contracts"][i], "owner": named(d(), d()["lg_term_contracts"][i]["owner_id"])}
                     for i in r["contracts_read"]]
        return {"for": r["for"], "watch_id": r["key"], "contracts_read": r["contracts_read"], "contracts": contracts,
                "drafts_on_file": {"contract notice watches": len(saved.get("check_drafts", []))},
                "added_by_the_company": {"rule_measures": r["rows"],
                                         "standings_sentence": standings_sentence(r["rows"]) if r["rows"] else "No row.",
                                         "proposal_the_rules_give": ce_proposal(r["rows"]), "note": NOTE}}

    @reg(app, "get", "/contract-notice-watch/reviews", "list_contract_notice_watches",
         "List the contract notice watches saved",
         "Read every contract notice watch saved for one contract, or for today, oldest first, with version, author, time, "
         "rows, proposal and summary. With none saved the list is empty and a sentence says so.")
    def list_contract_notice_watches(contract: str | None = Query(None, description="LCT-5101, or today.")):
        r = watch_case(contract)
        return drafts_listing(d().get("lg_contract_notice_watches", {}).get(r["key"], {}).get("check_drafts", []),
                              r["key"], "contract notice watch")

    @reg(app, "post", "/contract-notice-watch/reviews", "save_contract_notice_watch",
         "Save a contract notice watch for commercial counsel (draft)",
         "Save the contract notice watch of one contract, or for today (the field contract: LCT-5101, today, a hyphen or "
         "nothing): the rows, each with the check, what the records show, the rule and a mark (notice due, passed, "
         "expires, notice given, nothing due, not recorded), the proposal and an optional summary. A draft kept as "
         "CNW-<contract> or CNW-<date>. It sends no notice. Refused with 422 when a mark or the proposal is not one of the "
         "words given; 404 for a contract not held.")
    def save_contract_notice_watch(body: WatchDraft):
        r = watch_case(body.contract)
        rec = d().setdefault("lg_contract_notice_watches", {}).setdefault(r["key"], {"id": r["key"], "for": r["for"],
                                                                                    "check_drafts": []})
        return save_draft(st, rec, "check_drafts", body, "watch_id", r["key"], "Contract notice watch",
                          "No notice was sent.")

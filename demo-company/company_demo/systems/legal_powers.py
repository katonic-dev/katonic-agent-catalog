"""Legal, Power of Attorney Check, registered on the legal app: one whole-case read that works out every rule
(rule_measures in the order of the table, then proposal_the_rules_give), a listing of the drafts saved and one save of a
draft. Nothing here lets an act go ahead or signs anything."""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, reg
from .legal_shared import (ENTITY_NAMES, ROW_COLUMNS, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model,
                           drafts_listing, first_that_applies, held_record, join, long_date, measure, money, named,
                           not_held, plural, plus, read_answer, save_draft, standings_sentence, upper, written_out)

SILENT = RULES_HOLD_NOTHING

PA_MARKS = ["found", "in force", "expired", "revoked", "in scope", "out of scope", "not recorded"]
PA_PROPOSALS = ["for corporate counsel, the power is not on the register", "for corporate counsel, the power is revoked",
                "for corporate counsel, the power has expired", "for corporate counsel, the act is outside the power",
                "for corporate counsel, the power covers the act"]


def pa_check(d: dict, p: dict) -> dict:
    entry = d.get("lg_power_register", {}).get(p["register_id"])
    act = f"{p['act_kind']}: {p['act']}"
    rows = []
    if entry is None:
        rows.append(measure("Register entry", "PA-1, PA-5", "not recorded", f"The power names {p['register_id']}, which "
                            "the register of powers does not hold, so it cannot be checked (PA-5).", "the register"))
        rows.append(measure("In force on the date of the act", "PA-5", "not recorded", f"The act is on "
                            f"{long_date(p['act_on'])}; whether the power is in force cannot be told without the register "
                            "entry.", "the register"))
        rows.append(measure("Scope", "PA-5", "not recorded", f"The act, {act}; its scope cannot be told without the "
                            "register entry.", "the register"))
    else:
        ent = f"{ENTITY_NAMES.get(entry['entity_id'], entry['entity_id'])} ({entry['entity_id']})"
        rows.append(measure("Register entry", "PA-2", "found", f"{entry['id']} in the register: held by "
                            f"{named(d, entry['holder_id'])}, for {ent}, granted {long_date(entry['granted_on'])}, expires "
                            f"{long_date(entry['expires_on'])}.", "the register"))
        act_on, exp, rev = p["act_on"], entry["expires_on"], entry.get("revoked_on")
        if rev and rev <= act_on:
            rows.append(measure("In force on the date of the act", "PA-3", "revoked", f"The act is on {long_date(act_on)}; "
                                f"the power was revoked on {long_date(rev)}.", "the register"))
        elif act_on > exp:
            k = ahead(date.fromisoformat(exp), act_on)
            rows.append(measure("In force on the date of the act", "PA-3", "expired", f"The act is on {long_date(act_on)}; "
                                f"the power expired on {long_date(exp)}, {plural(k, 'day')} before.", "the register"))
        else:
            same = ", the same day, and is in force to the end of that day" if act_on == exp else ""
            rows.append(measure("In force on the date of the act", "PA-3", "in force", f"The act is on "
                                f"{long_date(act_on)}; the power expires on {long_date(exp)}{same}; no revocation is "
                                "recorded.", "the register"))
        scope = "; ".join(entry["scope"])
        if p["act_kind"] in entry["scope"]:
            rows.append(measure("Scope", "PA-4", "in scope", f"The act, {act}, is within the scope: {scope}.",
                                "the register"))
        else:
            rows.append(measure("Scope", "PA-4", "out of scope", f"The act, {act}, is not within the scope: {scope}.",
                                "the register"))
    proposal = first_that_applies([x["standing"] for x in rows],
                                  [(("not recorded",), PA_PROPOSALS[0]), (("revoked",), PA_PROPOSALS[1]),
                                   (("expired",), PA_PROPOSALS[2]), (("out of scope",), PA_PROPOSALS[3])], PA_PROPOSALS[4])
    return {"rows": rows, "proposal": proposal, "register_entry": entry}


PowerDraft = draft_model("PowerOfAttorneyCheck", ROW_COLUMNS, PA_MARKS, PA_PROPOSALS)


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

    poa_p = Path(..., description="The power of attorney's id, for example POA-5501.")

    def power_of(ident):
        return held("lg_powers_presented", ident, "power of attorney", "Powers of attorney presented are POA-5501 to "
                    "POA-5598.")

    @reg(app, "get", "/power-register", "list_power_of_attorney_register", "List the register of powers of attorney",
         "List the register of powers of attorney, each entry with its holder, the entity that granted it, the kinds of "
         "act it covers, the day granted, the expiry date and any revocation. It reads only.")
    def list_power_of_attorney_register():
        items = list(d().get("lg_power_register", {}).values())
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'register entry', 'register entries')}."}

    @reg(app, "get", "/power-of-attorney-checks/{poa_id}", "get_power_of_attorney_check",
         "Get a power of attorney presented, with the register worked out",
         "Read one power of attorney presented for an act, whole, in one call: the holder, the entity, the register entry "
         "it names, the kind of act, the act, the date of the act and the day presented; the register entry where the "
         "register holds it. Then under added_by_the_company: rule_measures in the order of the table (Register entry; In "
         "force on the date of the act; Scope), each with a standing in the words of the marks (found, in force, expired, "
         "revoked, in scope, out of scope, not recorded), standings_sentence and proposal_the_rules_give. A power is in "
         "force to the end of its expiry date. A power not held answers 404. It lets no act go ahead and signs nothing.")
    def get_power_of_attorney_check(poa_id: str = poa_p):
        p = power_of(poa_id)
        r = pa_check(d(), p)
        return read_answer(p, {"check_drafts": "power of attorney checks"},
                           written({"rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"]},
                                   presented=p["presented_on"], act=p["act_on"]),
                           register_entry=r["register_entry"], holder=named(d(), p["holder_id"]),
                           entity=named(d(), p["entity_id"]))

    @reg(app, "get", "/power-of-attorney-checks/{poa_id}/reviews", "list_power_of_attorney_checks",
         "List the power of attorney checks saved on a power",
         "Read every power of attorney check saved on one power presented, oldest first, with version, author, time, "
         "rows, proposal and summary. With none saved the list is empty and a sentence says so. A power not held answers "
         "404.")
    def list_power_of_attorney_checks(poa_id: str = poa_p):
        p = power_of(poa_id)
        return drafts_listing(p.get("check_drafts", []), p["id"], "power of attorney check")

    @reg(app, "post", "/power-of-attorney-checks/{poa_id}/reviews", "save_power_of_attorney_check",
         "Save a power of attorney check for corporate counsel (draft)",
         "Save the check of one power of attorney presented: the rows in the order of the table, each with the check, "
         "what the records show, the rule and a mark (found, in force, expired, revoked, in scope, out of scope, not "
         "recorded), the proposal and an optional summary. A draft kept on the power. It lets no act go ahead and signs "
         "nothing. Refused with 422 when a mark or the proposal is not one of the words given; 404 for a power not held.")
    def save_power_of_attorney_check(body: PowerDraft, poa_id: str = poa_p):
        p = power_of(poa_id)
        return save_draft(st, p, "check_drafts", body, "poa_id", p["id"], "Power of attorney check",
                          "No act was let go ahead and nothing was signed.")

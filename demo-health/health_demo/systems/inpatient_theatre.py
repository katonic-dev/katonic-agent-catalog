"""Inpatient, part 3: the theatre lists and the theatre readiness rules TR-1 to TR-4, registered on the inpatient app.

For a theatre list the system measures each case against TR-1 to TR-3: the consent form (signed, or printed and not
signed), the pre-assessment (its outcome and the days before the day of the list, against 84), and each item of
equipment the case lists against the theatre store's confirmations, or that the case does not say what it needs. A case
is ready, not ready, or cannot be told. Nothing here moves, cancels or books a case.
"""

from __future__ import annotations

from fastapi import HTTPException, Query

from ..common import Ctx, listing, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_registry import patient_of, practitioner_of
from ..seed_theatre import PRE_ASSESSMENT_DAYS
from .check_shared import as_date, check_models, register_check
from .flow_shared import join, plural, received_only

DRAFTS = {"readiness_check_drafts": "theatre_readiness_checks"}
MARKS = ("ready", "not ready", "cannot tell")
PROPOSALS = ("for the theatre manager, every case ready", "for the theatre manager, a case not ready",
             "for the theatre manager, a case the records cannot settle")
SOURCE = "the consent form; the pre-assessment; the theatre store"

Readiness = check_models(
    "TheatreReadiness", MARKS, PROPOSALS,
    item_doc="The case: its place on the list, the patient by id and name and the procedure, for example: Case 1: "
             "PAT-1107 Percival Lunt, a knee arthroscopy.",
    proposal_doc="The first that applies: for the theatre manager, a case not ready (any case not ready); for the theatre "
                 "manager, a case the records cannot settle (any case that cannot be told); for the theatre manager, every "
                 "case ready.",
    rows_doc="One row for each case of the list, in the order of the list.")


def key_of(text: str) -> str | None:
    t = (text or "").strip().upper()
    return t or None


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def who(pid) -> str:
        p = practitioner_of(d(), pid)
        return f"{pid} {p['name']}" if p else str(pid)

    def rule(rid, standing, sentence, **facts) -> dict:
        title = d().get("ip_theatre_rules", {}).get(rid, {}).get("title")
        return {"rule": rid, "title": title, "standing": standing, "sentence": sentence, "facts": facts}

    def tr1(c) -> dict:
        f = c.get("consent")
        if f and f.get("status") == "signed":
            return rule("TR-1", "met", f"The consent form for {c['procedure']} was signed by {f['signed_by']} on "
                                       f"{long_time(f['at'])}.", status="signed")
        if f:
            return rule("TR-1", "not met", f"The consent form for {c['procedure']} of {long_time(f['at'])} is {f['status']}. "
                                           "A form that is not signed does not meet the rule.", status=f["status"])
        return rule("TR-1", "not met", "No consent form is held.", status=None)

    def tr2(c, list_date) -> dict:
        p = c.get("pre_assessment")
        if not p:
            return rule("TR-2", "not met", "No pre-assessment is held.", days_before=None)
        days = days_between(p["at"], list_date)
        fit = p.get("outcome") == "fit for the procedure"
        ok = fit and days <= PRE_ASSESSMENT_DAYS
        text = (f"The pre-assessment of {long_date(p['at'])} by {who(p.get('by'))} gives {p['outcome']}, "
                f"{plural(days, 'day')} before the day of the list")
        if ok and days == PRE_ASSESSMENT_DAYS:
            text += ". A pre-assessment exactly 84 days before the day of the list meets the rule."
        elif ok:
            text += "."
        elif fit:
            text += ", more than the 84 days the rule allows."
        else:
            text += "; the outcome is not fit for the procedure."
        return rule("TR-2", "met" if ok else "not met", text, days_before=days, outcome=p.get("outcome"))

    def tr3(c) -> dict:
        if not c.get("equipment_stated"):
            return rule("TR-3", "cannot tell", "The case does not say what equipment it needs, so the rule cannot be checked.",
                        stated=False, missing=[])
        listed = c.get("equipment", [])
        if not listed:
            return rule("TR-3", "met", "The case needs no equipment.", stated=True, missing=[])
        got = {x["item"]: x for x in c.get("store_confirmations", [])}
        missing = [i for i in listed if i not in got]
        done = "; ".join(f"{i}, on {long_time(got[i]['confirmed_at'])}" for i in listed if i in got)
        if not missing:
            return rule("TR-3", "met", f"Confirmed by the theatre store: {done}.", stated=True, missing=[])
        note = c.get("store_note")
        text = f"Not confirmed by the theatre store: {join(missing)}."
        if done:
            text += f" Confirmed: {done}."
        if note:
            text += f" The store's note of {long_time(note['at'])} says: \"{note['says']}\""
        return rule("TR-3", "not met", text, stated=True, missing=missing)

    def case_row(c, list_date) -> dict:
        p = patient_of(d(), c["patient_id"]) or {}
        measures = [tr1(c), tr2(c, list_date), tr3(c)]
        standings = [m["standing"] for m in measures]
        standing = "not ready" if "not met" in standings else "cannot tell" if "cannot tell" in standings else "ready"
        sentence = " ".join(f"{m['rule']} {m['title']}, {m['standing']}: {m['sentence']}" for m in measures)
        return {"item": f"Case {c['order']}: {c['patient_id']} {p.get('name')}, {c['procedure']}", "standing": standing,
                "sentence": sentence, "source": SOURCE,
                "facts": {"order": c["order"], "patient_id": c["patient_id"], "rule_measures": measures}}

    def measure(tl: dict) -> dict:
        rows = [case_row(c, tl["list_date"]) for c in tl["cases"]]
        return {"list_date_written_out": long_date(tl["list_date"]),
                "days_to_the_list": days_between(st.settings.health_today.isoformat(), tl["list_date"]),
                "lead_surgeon": who(tl["lead_surgeon_id"]),
                "heading": (f"{tl['id']}: {tl['theatre']}, {tl['session']} list of {long_date(tl['list_date'])}; lead surgeon "
                            f"{who(tl['lead_surgeon_id'])}; {plural(len(rows), 'case')}."),
                "rows": rows}

    @reg(app, "get", "/theatre-lists", "list_theatre_lists", "List the theatre lists",
         "List the theatre lists as received: id, list_date, theatre, session, lead_surgeon_id and the cases in order, each "
         "with the patient, the procedure and the records behind each rule. One filter, optional: the day of the list "
         "(YYYY-MM-DD or 1 Dec 2026); a text that is not a date is refused with 422. A list that finds nothing answers "
         "200 with an empty list and a sentence. Nothing is worked out and no saved check is shown: drafts_on_file only "
         "counts them. It reads only.")
    def list_theatre_lists(list_date: str | None = Query(None, description="Only the lists of this day, for example "
                                                                           "2026-12-01.")):
        day = as_date(list_date) if list_date else None
        if list_date and day is None:
            raise HTTPException(422, f"{list_date} is not a date. Write it as 1 Dec 2026 or 2026-12-01. Nothing was looked up.")
        items = [received_only(x, DRAFTS) for x in d().get("ip_theatre_lists", {}).values()
                 if not day or x["list_date"] == day]
        looked = f"the lists of {long_date(day)}" if day else "every theatre list"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The inpatient system holds no theatre list that matches."))

    register_check(
        app, ctx, system="inpatient", kind="theatre list", record_set="ip_theatre_lists", id_field="list_id",
        id_example="THL-4101", path="theatre-lists", key_of=key_of,
        not_held=lambda k: "The inpatient system holds no theatre list with that id.",
        rules_set="ip_theatre_rules", rules_path="theatre-rules", rules_op="get_theatre_rules",
        rules_title="Get the theatre readiness rules TR-1 to TR-4",
        rules_text="Read the rules a theatre list is checked against, TR-1 to TR-4, each with its id, title and words. A "
                   "pre-assessment exactly 84 days before the day of the list meets TR-2. It judges no list: the readiness "
                   "read does that.",
        read_path="readiness", read_op="get_theatre_list_readiness",
        read_title="Get one theatre list with every case measured",
        read_text="Read one theatre list whole, in one call, with each case measured against TR-1 to TR-3. First the list as "
                  "received. Then, under added_by_the_organisation: the day of the check; the day of the list written out "
                  "and the days to it; the lead surgeon; a heading sentence; and rows, one for each case in the order of the "
                  "list, each with the case in words (item), a standing (ready, not ready, cannot tell), a sentence that "
                  "gives each rule's standing and record, a source and the facts with each rule's measure; and "
                  "standing_by_item. A case not met on any rule is not ready; a case whose equipment is not stated cannot be "
                  "told. The read moves, cancels and books nothing. An id the system does not hold answers 404 with the id "
                  "written out.",
        measure=measure, drafts_path="readiness-checks", drafts_field="readiness_check_drafts",
        drafts_label="theatre_readiness_checks", draft_word="readiness check",
        list_drafts_op="list_theatre_readiness_checks", list_drafts_title="List the readiness checks saved on a theatre list",
        list_drafts_text="Read every readiness check saved on one theatre list, oldest first, each with its version, who "
                         "wrote it and when, its rows (item, what the records show, source, mark), its proposal and its "
                         "summary. With none saved the list is empty and a sentence says so. An id the system does not hold "
                         "answers 404 with the id written out.",
        save_op="save_theatre_readiness_check", save_title="Save a theatre list readiness check for the theatre manager (draft)",
        save_text="Save the readiness check of one theatre list: one row for each case, each with what the records show, the "
                  "source and a mark (ready, not ready, cannot tell), then the proposal (for the theatre manager, every case "
                  "ready; for the theatre manager, a case not ready; for the theatre manager, a case the records cannot "
                  "settle) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
                  "with earlier versions kept. It changes nothing else: no case is moved, cancelled or booked. Refused with "
                  "422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id "
                  "the system does not hold answers 404 and nothing is saved.",
        body_model=Readiness, unchanged="The theatre list itself is unchanged.")

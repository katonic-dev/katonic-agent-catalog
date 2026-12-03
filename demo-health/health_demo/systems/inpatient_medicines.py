"""Inpatient, part 4: the medicines reconciliations and the rules MR-1 to MR-4, registered on the inpatient app.

For a reconciliation the system sets each medicine of the admission list against the current chart, and each medicine
of the chart that is not on the list against the changes a prescriber recorded: the same dose and how often; stopped,
changed or started in hospital with a prescriber's reason; a difference with no reason recorded; or an entry of the list
with no dose or no how often, which cannot be compared. Nothing here changes a chart or prescribes.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, listing, reg
from ..seed_common import long_time
from ..seed_registry import name_of, patient_of, practitioner_of
from .check_shared import check_models, register_check
from .flow_shared import plural, received_only

DRAFTS = {"reconciliation_drafts": "medicines_reconciliation_checks"}
MARKS = ("same", "explained", "difference", "cannot tell")
PROPOSALS = ("for the pharmacist, no difference to resolve", "for the pharmacist, differences to resolve",
             "for the pharmacist, a medicine the records cannot settle")
SOURCE = "the admission list; the chart"

Reconciliation = check_models(
    "MedicinesReconciliation", MARKS, PROPOSALS,
    item_doc="The medicine, as its name stands on the admission list or the chart, for example: Halprenol.",
    proposal_doc="The first that applies: for the pharmacist, differences to resolve (any difference); for the pharmacist, a "
                 "medicine the records cannot settle (any cannot tell); for the pharmacist, no difference to resolve.",
    rows_doc="One row for each medicine: those of the admission list in its order, then those only on the chart.")


def key_of(text: str) -> str | None:
    t = (text or "").strip().upper()
    return t or None


def _said(m) -> str:
    return f"{m['name']} {m['dose']} {m['how_often']}"


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def who(pid) -> str:
        p = practitioner_of(d(), pid)
        return f"{pid} {p['name']}" if p else str(pid)

    def by_change(c) -> str:
        return f"by {who(c['by'])} on {long_time(c['at'])}, with the reason: \"{c['reason']}\""

    def row(name, listed, charted, change, source_words) -> dict:
        facts = {"on_list": listed, "on_chart": charted, "change": change}
        if listed and (not listed.get("dose") or not listed.get("how_often")):
            on = f" On the chart: {_said(charted)}." if charted else " Not on the chart."
            return {"item": name, "standing": "cannot tell", "source": SOURCE, "facts": facts,
                    "sentence": f"On the admission list ({source_words}): {name}, with no dose or how often recorded.{on} The "
                                "two cannot be compared."}
        if listed and charted and (listed["dose"], listed["how_often"]) == (charted["dose"], charted["how_often"]):
            return {"item": name, "standing": "same", "source": SOURCE, "facts": facts,
                    "sentence": f"On the admission list ({source_words}): {_said(listed)}. On the chart: {_said(charted)}. The "
                                "same."}
        if listed and not charted:
            head = f"On the admission list ({source_words}): {_said(listed)}. Not on the chart"
            if change:
                return {"item": name, "standing": "explained", "source": SOURCE, "facts": facts,
                        "sentence": f"{head}: {change['change']} {by_change(change)}"}
            return {"item": name, "standing": "difference", "source": SOURCE, "facts": facts,
                    "sentence": f"{head}, and no reason for stopping it is recorded."}
        if listed and charted:
            head = f"On the admission list ({source_words}): {_said(listed)}. On the chart: {_said(charted)}"
            if change:
                return {"item": name, "standing": "explained", "source": SOURCE, "facts": facts,
                        "sentence": f"{head}; {change['change']} {by_change(change)}"}
            return {"item": name, "standing": "difference", "source": SOURCE, "facts": facts,
                    "sentence": f"{head}. No reason for the change is recorded."}
        head = f"Not on the admission list. On the chart: {_said(charted)}"
        if change:
            return {"item": name, "standing": "explained", "source": SOURCE, "facts": facts,
                    "sentence": f"{head}; {change['change']} {by_change(change)}"}
        return {"item": name, "standing": "difference", "source": SOURCE, "facts": facts,
                "sentence": f"{head}. No prescriber is recorded as starting it in hospital."}

    def measure(r: dict) -> dict:
        p = patient_of(d(), r["patient_id"]) or {}
        chart = {m["name"]: m for m in r["chart"]}
        changes = {c["name"]: c for c in r.get("chart_changes", [])}
        listed = {m["name"]: m for m in r["admission_list"]}
        rows = [row(m["name"], m, chart.get(m["name"]), changes.get(m["name"]), r["list_source"]) for m in r["admission_list"]]
        rows += [row(m["name"], None, m, changes.get(m["name"]), r["list_source"]) for m in r["chart"] if m["name"] not in listed]
        return {"patient": {"id": p.get("id"), "name": p.get("name")},
                "ward": {"id": r["ward_id"], "name": name_of(d(), r["ward_id"])},
                "heading": (f"{r['id']}: {r['patient_id']} {p.get('name')}, {r['ward_id']} {name_of(d(), r['ward_id'])}, "
                            f"admitted {long_time(r['admitted_at'])}; admission list from {r['list_source']}, taken "
                            f"{long_time(r['list_taken_at'])}; {plural(len(rows), 'medicine')}."),
                "rows": rows}

    @reg(app, "get", "/medicines-reconciliations", "list_medicines_reconciliations", "List the medicines reconciliations",
         "List the medicines reconciliations as received: id, patient_id, ward_id, admitted_at, the source of the admission "
         "list and when it was taken, the admission list, the chart and the changes a prescriber recorded. One filter, "
         "optional: a ward. A list that finds nothing answers 200 with an empty list and a sentence. Nothing is worked out "
         "and no saved check is shown: drafts_on_file only counts them. It reads only.")
    def list_medicines_reconciliations(ward_id: str | None = Query(None, description="Only this ward, for example WRD-31.")):
        items = [received_only(x, DRAFTS) for x in d().get("ip_medicines_reconciliations", {}).values()
                 if not ward_id or x["ward_id"] == ward_id.strip().upper()]
        looked = f"ward {ward_id}" if ward_id else "every reconciliation"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The inpatient system holds no reconciliation that matches."))

    register_check(
        app, ctx, system="inpatient", kind="medicines reconciliation", record_set="ip_medicines_reconciliations",
        id_field="reconciliation_id", id_example="MRC-5101", path="medicines-reconciliations", key_of=key_of,
        not_held=lambda k: "The inpatient system holds no medicines reconciliation with that id.",
        rules_set="ip_medicines_rules", rules_path="medicines-rules", rules_op="get_medicines_rules",
        rules_title="Get the medicines reconciliation rules MR-1 to MR-4",
        rules_text="Read the rules a medicines reconciliation is checked against, MR-1 to MR-4, each with its id, title and "
                   "words. It judges no reconciliation: the check read does that.",
        read_path="check", read_op="get_medicines_reconciliation_check",
        read_title="Get one medicines reconciliation with every medicine measured",
        read_text="Read one medicines reconciliation whole, in one call, with each medicine measured. First the "
                  "reconciliation as received. Then, under added_by_the_organisation: the day of the check; the patient; the "
                  "ward; a heading sentence; and rows, one for each medicine (those of the admission list in its order, then "
                  "those only on the chart), each with the medicine (item), a standing (same, explained, difference, cannot "
                  "tell), a sentence that gives the admission list and the chart, a source and the facts; and "
                  "standing_by_item. A medicine stopped, changed or started with a prescriber's reason is explained; with no "
                  "reason it is a difference; an entry of the list with no dose or how often cannot be told. The read changes "
                  "no chart. An id the system does not hold answers 404 with the id written out.",
        measure=measure, drafts_path="reconciliation-checks", drafts_field="reconciliation_drafts",
        drafts_label="medicines_reconciliation_checks", draft_word="reconciliation check",
        list_drafts_op="list_medicines_reconciliation_checks",
        list_drafts_title="List the checks saved on a medicines reconciliation",
        list_drafts_text="Read every check saved on one medicines reconciliation, oldest first, each with its version, who "
                         "wrote it and when, its rows (item, what the records show, source, mark), its proposal and its "
                         "summary. With none saved the list is empty and a sentence says so. An id the system does not hold "
                         "answers 404 with the id written out.",
        save_op="save_medicines_reconciliation_check",
        save_title="Save a medicines reconciliation check for the pharmacist (draft)",
        save_text="Save the check of one medicines reconciliation: one row for each medicine, each with what the records "
                  "show, the source and a mark (same, explained, difference, cannot tell), then the proposal (for the "
                  "pharmacist, no difference to resolve; for the pharmacist, differences to resolve; for the pharmacist, a "
                  "medicine the records cannot settle) and an optional summary. This is a draft: stored with who wrote it, a "
                  "time and a version number, with earlier versions kept. It changes nothing else: no chart is changed and "
                  "nothing is prescribed. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
                  "words above or no row is sent. An id the system does not hold answers 404 and nothing is saved.",
        body_model=Reconciliation, unchanged="The chart itself is unchanged.")

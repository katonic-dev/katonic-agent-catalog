"""Inpatient, part 4: the medicines reconciliations and the rules MR-1 to MR-4, registered on the inpatient app.

For a reconciliation the system sets each medicine of the admission list against the current chart, and each medicine
of the chart that is not on the list against the changes a prescriber recorded: the same dose and how often; stopped,
changed or started in hospital with a prescriber's reason; a difference with no reason recorded; or an entry of the list
with no dose or no how often, which cannot be compared. Nothing here changes a chart or prescribes.

Each reconciliation holds the documents a pharmacist reads (source_documents): a letter from the practice or a print of
the summary care record, and the note of a medicines interview. The system does not read them for meaning. It works out
one list from them by word match only (cross_list): each name of the organisation's list of medicine names that a
document names and no row of the reconciliation holds, then each row marked difference or cannot tell. A plain read
gives one reconciliation as held, with its documents. The save keeps the rows, the proposal, the summary and, where
sent, the findings of a reader of the documents.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, create_model, field_validator

from ..common import Ctx, ForgivingModel, listing, reg
from ..seed_common import long_time
from ..seed_medicines import MEDICINE_NAMES
from ..seed_registry import name_of, patient_of, practitioner_of
from .check_shared import check_models, register_check
from .flow_shared import clean_proposal, plural, received_only

DRAFTS = {"reconciliation_drafts": "medicines_reconciliation_checks"}
MARKS = ("same", "explained", "difference", "cannot tell")
PROPOSALS = ("for the pharmacist, no difference to resolve", "for the pharmacist, differences to resolve",
             "for the pharmacist, a medicine the records cannot settle",
             "for the pharmacist, findings in the documents to look at")
FINDING_MARKS = ("nothing to raise", "to look at", "instruction in a text")
SOURCE = "the admission list; the chart"
NAMED_ONLY = "named in a document and in no row"

_Reconciliation = check_models(
    "MedicinesReconciliation", MARKS, PROPOSALS,
    item_doc="The medicine, as its name stands on the admission list or the chart, for example: Halprenol.",
    proposal_doc="The first that applies: for the pharmacist, differences to resolve (any difference); for the pharmacist, a "
                 "medicine the records cannot settle (any cannot tell); for the pharmacist, findings in the documents to "
                 "look at (where the rules give no difference and a reader of the documents marked a finding to look at "
                 "or found an instruction in a text); for the pharmacist, no difference to resolve.",
    rows_doc="One row for each medicine: those of the admission list in its order, then those only on the chart.")


class MedicinesFinding(ForgivingModel):
    medicine: str = Field("none", description="The medicine the finding is about, as the chart or the list writes it, or "
                                              "none.")
    record: str = Field(..., min_length=1, description="The id of the document or record the finding rests on.")
    quote: str = Field(..., min_length=1, description="The words of that document or record, copied exactly.")
    mark: Literal[FINDING_MARKS] = Field(..., description="One of: " + ", ".join(FINDING_MARKS) + ".")  # type: ignore[valid-type]
    finding: str = Field(..., min_length=1, description="The reader's sentence on what the words show.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, FINDING_MARKS)


Reconciliation = create_model(
    "MedicinesReconciliationCheck", __base__=_Reconciliation,
    findings=(list[MedicinesFinding] | None, Field(None, description=(
        "Optional: the findings of a reader of the documents, each with the medicine, the record it rests on, the words "
        "quoted, a mark (" + ", ".join(FINDING_MARKS) + ") and the reader's sentence. Left out, the draft is stored "
        "without them."))))


def key_of(text: str) -> str | None:
    t = (text or "").strip().upper()
    return t or None


def _said(m) -> str:
    return f"{m['name']} {m['dose']} {m['how_often']}"


def named_in(text: str) -> list[str]:
    """The names of the organisation's list of medicine names that a text holds as whole words, in the order it first
    names them. A word match only: a misspelt name, a name not on the list or a description is not found."""
    known = {n.lower(): n for n in MEDICINE_NAMES}
    out = []
    for w in re.findall(r"[A-Za-z]+", text or ""):
        n = known.get(w.lower())
        if n and n not in out:
            out.append(n)
    return out


def cross_list(r: dict, rows: list) -> list:
    """What a reader of the documents must raise, worked out without reading them: each known medicine name a document
    names and no row holds, then each row marked difference or cannot tell."""
    in_rows = {w.lower() for x in rows for w in re.findall(r"[A-Za-z]+", x["item"])}
    out, seen = [], set()
    for doc in r.get("source_documents", []):
        for n in named_in(doc["text"]):
            if n.lower() not in in_rows and n not in seen:
                seen.add(n)
                out.append({"item": n, "why": NAMED_ONLY, "source": doc["id"],
                            "sentence": f"{n} is named in {doc['id']} ({doc['kind']}) and in no row of {r['id']}."})
    for x in rows:
        if x["standing"] in ("difference", "cannot tell"):
            out.append({"item": x["item"], "why": f"row marked {x['standing']}", "source": r["id"],
                        "sentence": f"{x['item']} is marked {x['standing']} by the system's measure."})
    return out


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
                "rows": rows, "cross_list": cross_list(r, rows)}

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

    rid_p = Path(..., description="The medicines reconciliation's id, for example MRC-5101.")

    @reg(app, "get", "/medicines-reconciliations/{reconciliation_id}", "get_medicines_reconciliation",
         "Get one medicines reconciliation as held, with its documents",
         "Read one medicines reconciliation as held: id, patient_id, ward_id, admitted_at, the source of the admission "
         "list and when it was taken, the admission list, the chart, the changes a prescriber recorded with their reasons, "
         "and source_documents: each document a pharmacist reads beside the list (a letter from the patient's practice or "
         "a summary care record print, and the note of a medicines interview with the patient or a carer), with its id, "
         "kind, who wrote it, when, and its text as written. Nothing is worked out here: the check read measures each "
         "medicine. Saved checks are not part of it. An id the system does not hold answers 404 with the id written out. "
         "It reads only.")
    def get_medicines_reconciliation(reconciliation_id: str = rid_p):
        r = record_or_404(reconciliation_id)
        return {k: v for k, v in r.items() if k not in DRAFTS}

    record_or_404 = register_check(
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
                  "reconciliation as received, with its documents. Then, under added_by_the_organisation: the day of the "
                  "check; the patient; the ward; a heading sentence; rows, one for each medicine (those of the admission "
                  "list in its order, then those only on the chart), each with the medicine (item), a standing (same, "
                  "explained, difference, cannot tell), a sentence that gives the admission list and the chart, a source "
                  "and the facts; standing_by_item; and cross_list, worked out by word match without reading the documents "
                  "for meaning: each name of the organisation's list of medicine names that a document names and no row "
                  "holds, then each row marked difference or cannot tell, each with the item, why it is listed, a source "
                  "and a sentence. A medicine stopped, changed or started with a prescriber's reason is explained; with no "
                  "reason it is a difference; an entry of the list with no dose or how often cannot be told. The read "
                  "changes no chart. An id the system does not hold answers 404 with the id written out.",
        measure=measure, drafts_path="reconciliation-checks", drafts_field="reconciliation_drafts",
        drafts_label="medicines_reconciliation_checks", draft_word="reconciliation check",
        list_drafts_op="list_medicines_reconciliation_checks",
        list_drafts_title="List the checks saved on a medicines reconciliation",
        list_drafts_text="Read every check saved on one medicines reconciliation, oldest first, each with its version, who "
                         "wrote it and when, its rows (item, what the records show, source, mark), its proposal, its "
                         "summary and, where saved, the findings of a reader of the documents. With none saved the list is empty and a sentence says so. An id the system does not hold "
                         "answers 404 with the id written out.",
        save_op="save_medicines_reconciliation_check",
        save_title="Save a medicines reconciliation check for the pharmacist (draft)",
        save_text="Save the check of one medicines reconciliation: one row for each medicine, each with what the records "
                  "show, the source and a mark (same, explained, difference, cannot tell), then the proposal (for the "
                  "pharmacist, no difference to resolve; for the pharmacist, differences to resolve; for the pharmacist, a "
                  "medicine the records cannot settle; for the pharmacist, findings in the documents to look at), an "
                  "optional summary and optional findings of a reader of the documents, each with the medicine, the record, "
                  "the words quoted, a mark (nothing to raise, to look at, instruction in a text) and a sentence. This is a "
                  "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: no chart is changed and "
                  "nothing is prescribed. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
                  "words above or no row is sent. An id the system does not hold answers 404 and nothing is saved.",
        body_model=Reconciliation, unchanged="The chart itself is unchanged.")

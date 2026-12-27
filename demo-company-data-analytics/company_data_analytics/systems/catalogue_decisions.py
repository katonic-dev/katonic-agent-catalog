"""Data catalogue, the decisions part: the changes a member of staff makes in this system, and the rules of who
decides. The description of a queued table is published, and a table is certified. The helper of every change is
decisions.py.
"""

import re
from typing import Annotated

from fastapi import Path
from pydantic import AfterValidator, Field

from ..common import Ctx, conflict, reg
from ..seed_catalogue_decisions import SET
from ..seed_catalogue_tables import table_words
from ..seed_register import named
from . import decisions as D
from .catalogue_docs import DRAFTS, NAMED
from .shared import WORD_ENDS, WORD_STARTS, is_blank, join, plain, received_only, words

NOT_PUBLISHED, NOT_CERTIFIED = "Nothing was published.", "Nothing was certified."
FEWEST_WORDS = 3  # of a description: a sentence, and not a name


class ColumnWords(D.RowBody):
    """What one column holds, in the steward's words."""

    column: D.Text = Field(..., description="The name of a column of the table, for example ContactPhone.")
    holds: D.Text = Field(..., description="What the column holds, in one line.")


class PublishBody(D.StaffBody):
    draft_version: D.Version
    picks: D.Picks
    description: D.Text = Field(..., description="The description to publish: one sentence at least, ending with a full stop.")
    columns: Annotated[list[ColumnWords], AfterValidator(D.each_once("column"))] = Field(default_factory=list, description=(
        "What each column holds that the column dictionary has no entry for, one row for each. A row for a column the "
        "dictionary describes stands in place of its entry, for this table only."))
    note: D.Note = ""


class CertifyBody(D.StaffBody):
    note: D.Note = ""


def is_a_sentence(text: str) -> bool:
    """One sentence at least: some words that show something, and a mark that ends a sentence after the last of them."""
    return len([w for w in words(text) if not is_blank(w)]) >= FEWEST_WORDS and bool(re.search(r"[.!?][\"')\]]*\s*$", text))


def matches_a_pattern(d: dict, column: dict) -> bool:
    """Whether a scanned column matches a personal data pattern, by its name or by every sampled value: the measure of
    get_field_scan_review, which is a read of the data warehouse."""
    return any(column["name"] in p["match"] if p["matched_by"] == "name" else
               column["samples"] and all(re.match(p["match"], v) for v in column["samples"])
               for p in d["wh_field_patterns"].values())


def still_to_classify(d: dict, table: dict) -> dict:
    """The scanned columns of a table that match a pattern, that the register does not hold as personal and that the
    privacy steward has not decided on, by the scan that holds them."""
    personal = {c["name"] for c in table["columns"] if c["personal"]}
    out = {}
    for s in d["wh_field_scans"].values():
        decided = {x["item"] for x in s.get("column_decisions", [])}
        left = [c["name"] for c in s["columns"] if s["table_id"] == table["id"] and c["name"] not in personal | decided
                and matches_a_pattern(d, c)]
        if left:
            out[s["id"]] = left
    return out


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "catalogue", SET)

    @reg(app, "post", "/doc-requests/{doc_request_id}/publish", "publish_table_description",
         "Publish the description of a table (change)",
         "Publish the description of a queued table, in the name of its data steward. Send the draft version it rests on, "
         "the picks of the business term and the grain that the draft was measured with, the description, and what each "
         "column holds that the column dictionary has no entry for. The description and its date are written on the table "
         "and on every documentation request for it, and the words on each column on the table (column_descriptions). The "
         "column dictionary, the columns and the certification are unchanged. " + D.refused_when(
             "documentation request", NOT_PUBLISHED, "the request's description is published already",
             "the person is not the data steward of the table", "the draft version is not saved",
             "the draft no longer agrees with the records and the picks", "the business term or the grain is not settled: "
             "no pick, a pick not on its list, a pick whose words do not stand in the code or the queries, or a grain that "
             "repeats in the sample", "the draft does not name the term or the grain picked",
             f"the description is not a sentence, with {FEWEST_WORDS} words or more and a full stop at the end",
             "a column is named that the table does not hold", "a column is left with no description",
             "the words on a column name a column that neither the table nor a table it is built from holds"))
    def publish_table_description(body: PublishBody, doc_request_id: str = Path(
            ..., description="The documentation request's id, for example DTDR-405.")):
        with st.lock:
            d = st.data
            r = D.record_or_404(d["ca_doc_requests"], "documentation request", doc_request_id, NOT_PUBLISHED)
            D.person_or_404(d, body.decided_by, NOT_PUBLISHED)
            D.once(d, r, NOT_PUBLISHED)
            held_as = D.must_hold(d, "DT-AU-61", r, body.decided_by, NOT_PUBLISHED)
            draft = D.saved_draft(r, "doc_drafts", body.draft_version, "table description", NOT_PUBLISHED)
            review = D.measured(app, "get_table_doc_review", r["id"], answer=D.answer_of(body.picks))
            measures = review["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, NOT_PUBLISHED)

            picked = {}
            for m in measures[:2]:  # the business term and the grain
                if m["standing"] != "proposed":
                    raise conflict(f"{m['sentence']} The {m['title'].lower()} is not settled ({m['item']}). {NOT_PUBLISHED}")
                picked[m["item"]] = choice = m["facts"]["picked"]
                shown = " ".join(plain(x["what_the_records_show"]) for x in draft["rows"]
                                 if re.match(re.escape(m["item"]) + WORD_ENDS, " ".join(x["item"].split()), re.I))
                if not re.search(WORD_STARTS + re.escape(plain(choice)) + WORD_ENDS, shown):
                    raise conflict(f"Version {draft['version']} does not name {choice} on {m['item']}, and the picks sent "
                                   f"do. {NOT_PUBLISHED}")

            if not is_a_sentence(body.description):
                raise conflict(f"A table's description is one sentence at least (DTSD-4): {FEWEST_WORDS} words or more, with "
                               f"a full stop at the end. {NOT_PUBLISHED}")
            table = d["ca_tables"][r["table_id"]]
            names = {c["name"].casefold(): c["name"] for c in table["columns"]}
            said = {}
            for row in body.columns:
                name = names.get(row.column.strip().casefold())
                if name is None:
                    raise conflict(f"{table_words(d, table['id'])} holds no column {row.column.strip()[:80]} (DT-TD-3). Its "
                                   f"columns are {join(names.values())}. {NOT_PUBLISHED}")
                said[name] = row.holds
            book = d["ca_column_dictionary"]
            missing = [c for c in names.values() if c not in said and c not in book]
            if missing:
                raise conflict(f"{join(missing)} {'has' if len(missing) == 1 else 'have'} no entry in the column dictionary "
                               f"and no words were sent for {'it' if len(missing) == 1 else 'them'}. Every column is "
                               f"described (DT-TD-3). {NOT_PUBLISHED}")
            holds = {c: said.get(c) or book[c]["holds"] for c in names.values()}
            known = set(names.values()) | {c["name"] for t in table["built_from"] for c in d["ca_tables"][t]["columns"]}
            stray = [f"{c} names {x}" for c, text in holds.items() for x in NAMED.findall(text) if x not in known]
            if stray:
                raise conflict(f"The description of {join(stray)}, which neither the table nor a table it is built from "
                               f"holds (DT-TD-3). {NOT_PUBLISHED}")

            written = {"description": body.description, "described_on": st.settings.company_today.isoformat()}
            table.update(written, column_descriptions=[{"column": c, "holds": text} for c, text in holds.items()])
            for other in d["ca_doc_requests"].values():  # each holds the description the catalogue holds
                if other["table_id"] == table["id"]:
                    other.update(written)
            r["status"] = "published"
            made = D.decide(st, r, decision="publish", decided_by=body.decided_by, held_as=held_as, rule_ids=["DT-AU-61"],
                            draft_version=body.draft_version, note=body.note, business_term=picked["DT-TD-1"],
                            grain=picked["DT-TD-2"], description=body.description,
                            columns=[{"column": c, "holds": text} for c, text in said.items()])
            return {"applied": True, "kind": "change", "doc_request_id": r["id"], "decision": made,
                    "doc_request": received_only(r, DRAFTS), "table": table, "message": (
                        f"The description of {table_words(d, table['id'])} is published in the simulated company's catalogue, "
                        f"with the words on each of its {len(holds)} columns. Its certification and its classification are "
                        f"unchanged. get_table shows it.")}

    @reg(app, "post", "/tables/{table_id}/certification", "certify_table", "Certify a table (change)",
         "Certify a table, in the name of the data governance lead. Three things must stand: the catalogue holds a "
         "description of the table, at least one quality check covers it, and no scanned column of it is still to be "
         "classified. What is missing is listed all at once. The table is marked certified, with who signed and when "
         "in certification. No agent drafts this, so no draft is named. " + D.refused_when(
             "table", NOT_CERTIFIED, "the table is certified already", "the person is not the data governance lead",
             "the catalogue holds no description of the table", "no quality check covers the table",
             "a scanned column of the table matches a personal data pattern and the privacy steward has not decided on it"))
    def certify_table(body: CertifyBody, table_id: str = Path(..., description="The table's id, for example DTT-24.")):
        with st.lock:
            d = st.data
            t = D.record_or_404(d["ca_tables"], "table", table_id, NOT_CERTIFIED)
            D.person_or_404(d, body.decided_by, NOT_CERTIFIED)
            D.once(d, t, NOT_CERTIFIED, field="certification")
            if t["certified"]:
                raise conflict(f"{table_words(d, t['id'])} is certified already. {NOT_CERTIFIED}")
            held_as = D.must_hold(d, "DT-AU-62", t, body.decided_by, NOT_CERTIFIED)

            missing = []
            if not t.get("description"):
                missing.append(f"the catalogue holds no description of it, which its data steward, "
                               f"{named(d, t['steward_id'])}, publishes")
            checks = [m["id"] for m in d["pi_monitors"].values() if m["table_id"] == t["id"]]
            if not checks:
                missing.append("no quality check covers it")
            missing += [f"in {scan} the privacy steward has yet to classify {join(left)}"
                        for scan, left in still_to_classify(d, t).items()]
            if missing:
                raise conflict(f"{table_words(d, t['id'])} cannot be certified (DTPL-5): {'; '.join(missing)}. {NOT_CERTIFIED}")
            t["certified"] = True
            made = D.decide(st, t, field="certification", decision="certify", decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["DT-AU-62"], note=body.note, checks=checks)
            return {"applied": True, "kind": "change", "table_id": t["id"], "decision": made, "table": t, "message": (
                f"{table_words(d, t['id'])} is certified in the simulated company: it is described, {join(checks)} "
                f"{'covers' if len(checks) == 1 else 'cover'} it, and no scanned column waits for the privacy steward. "
                f"get_table shows it.")}

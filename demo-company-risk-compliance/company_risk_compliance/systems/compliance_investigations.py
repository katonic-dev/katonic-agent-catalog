"""Compliance, the investigations part: the chronology rules RX-EI-1 to RX-EI-4 and the ethics cases. One read gives the
whole case: the document index as facts, and one line for each allegation, with its dated chronology from the case
log and the documents linked to it, or that it has no document yet. Nothing here reaches a finding about anyone or
changes the case.
"""

from fastapi import Path

from ..common import Ctx, not_found, listing, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("no document yet", "undated entry", "documented")
PROPOSALS = ("for the ethics investigator, an allegation has no linked document yet: decide what is gathered",
             "for the ethics investigator, date the log entries that have no date before the chronology is used",
             "for the ethics investigator, every allegation has a linked document: read the chronology and the index")
DRAFTS = {"chronology_drafts": "investigation_chronologies"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def case_or_404(ident: str) -> dict:
        r = d().get("cp_ethics_cases", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("ethics case", ident.strip().upper(),
                            "The compliance system holds no ethics case with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def one(r: dict, a: dict) -> dict:
        entries = [e for e in r["log"] if a["label"] in e["allegations"]]
        dated = sorted((e for e in entries if e["on"]), key=lambda e: e["on"])
        undated = [e for e in entries if not e["on"]]
        chron = "; ".join(f"{long_date(e['on'])}, {e['label']}: {e['words'].rstrip('.')}" for e in dated)
        chron += "".join(f"; undated, {e['label']}: {e['words'].rstrip('.')}" for e in undated)
        docs = [p for p in r["documents"] if a["label"] in p["allegations"]]
        text = f"{a['label']}, {a['words']}. Chronology (RX-EI-1): {chron or 'no log entry'}."
        if undated:
            text += f" {', '.join(e['label'] for e in undated)} has no date and is listed last (RX-EI-1)."
        if not docs:
            text += " No document of the register is linked to it, so it has no document yet (RX-EI-3)."
            return measure(a["label"], a["words"], "no document yet", text, r["id"])
        text += " Documents: " + "; ".join(f"{p['label']}, {p['title']}, received on {long_date(p['received_on'])}"
                                           for p in docs) + "."
        return measure(a["label"], a["words"], "undated entry" if undated else "documented", text, r["id"],
                       documents=[p["label"] for p in docs])

    def whole(r: dict) -> dict:
        measures = [one(r, a) for a in r["allegations"]]
        index = "; ".join(f"{p['label']} {p['title']}, received on {long_date(p['received_on'])}, linked to "
                          f"{', '.join(p['allegations']) or 'no allegation'}" for p in r["documents"])
        loose = [p["label"] for p in r["documents"] if not p["allegations"]]
        facts = [("ethics case", r["id"]), ("investigator", named(d(), r["investigator_id"])),
                 ("opened on", long_date(r["opened_on"])), ("allegations", str(len(r["allegations"]))),
                 ("log entries", str(len(r["log"]))), ("document index (RX-EI-2)", index or "no document"),
                 ("documents linked to no allegation", ", ".join(loose) or "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system reaches no finding about anyone: the ethics investigator decides what follows.")}

    @reg(app, "get", "/investigations/rules", "get_chronology_rules", "Get the chronology rules",
         "Read the chronology rules RX-EI-1 to RX-EI-4, each with its id, title and words: the chronology, the document "
         "index, the allegations with no document yet, and that no finding is reached. It judges no case.")
    def get_chronology_rules():
        return listing(list(d().get("cp_chronology_rules", {}).values()),
                       sentence="The chronology rules are RX-EI-1 to RX-EI-4.")

    cid_p = Path(..., description="The ethics case's id, for example RXEC-9201.")

    @reg(app, "get", "/ethics-cases/{ethics_case_id}/review", "get_ethics_case_review",
         "Get one ethics case with every allegation measured",
         "Read one ethics case whole, in one call, with every allegation measured. First the case as held: the "
         "investigator, the day opened, the allegations by label, the case log (each entry with its label, date if any, "
         "words and allegations) and the document register (each document with its label, title, day received and "
         "allegations). Then, under added_by_the_company: the day of the review; the facts the reply opens with (ethics "
         "case, investigator, opened on, allegations, log entries, the document index, documents linked to no "
         "allegation, status); and measures, one for each allegation, each with a standing in the words of the marks "
         "(no document yet, undated entry, documented), a sentence with its dated chronology and its documents, and a "
         "source. People are named only by role or code. The read reaches no finding and changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_ethics_case_review(ethics_case_id: str = cid_p):
        return whole(case_or_404(ethics_case_id))

    draft_operations(app, st, path="/ethics-cases/{ethics_case_id}/chronologies", id_name="ethics_case_id",
                     id_example="RXEC-9201", record_or_404=case_or_404, field="chronology_drafts",
                     label="investigation_chronologies", what="investigation chronology",
                     list_op="list_investigation_chronologies", save_op="save_investigation_chronology",
                     for_whom="ethics investigator", marks=MARKS, proposals=PROPOSALS,
                     item_words="an allegation of the case", model_name="InvestigationChronology",
                     unchanged="The case log and the document register are unchanged; no finding is reached.")

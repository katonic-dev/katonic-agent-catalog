"""Licensing, part 6: pre-inspection briefs, added to the licensing app.

For an inspection booked at premises the system gives, in one read, the parts of the brief an inspector reads before the
visit: the booking, the premises and the business the registry holds there, the licences held at the premises with any
condition outstanding, the last inspection of the same kind, the findings of that inspection to check again (each marked
when it repeats a finding of the same item in the 24 months before, as FU-6 counts), and the violation reports open at the
premises. Where the business the booking names is not the one the registry holds at the premises, the records disagree.

The papers of the premises (the earlier reports as the inspectors wrote them, the letters and replies, the complaints and
the file notes), their raw reads and the figures worked out from what a reader found are in licensing_briefs.

The save of a brief is a draft. A row may carry the words of a paper it rests on; the save refuses a paper that is not of
the booking's premises and a quote that is not in a paper the row cites. Nothing here moves the booking, serves a notice
or records an inspection.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_licensing_inspections import reports_at
from ..seed_registry import business_of, business_of_premises, premises_of, staff_of
from . import licensing_briefs
from .case_files import drafts_left_out, part
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join, same_date_months_before
from .review_shared import plural

FIELD = "brief_drafts"
STANDINGS = ("on file", "nothing held", "records disagree", "to check again", "risk to the inspector", "look first",
             "recurs", "follow-up open", "papers disagree", "disagree", "not on file", "another premises", "set aside",
             "instruction in a paper", "nothing taken", "question")
PROPOSALS = ("for the inspector, a risk to the inspector: read it before the visit",
             "for the inspector, the records disagree: settle them before the visit",
             "for the inspector, the brief is ready, with findings to check again",
             "for the inspector, the brief is ready, with no earlier finding to check")

PAPER_ID = re.compile(r"\bPBP-\d{4}\b")
QUOTE_ENDS = " .,;:!?\"'"


def _plain(text) -> str:
    return " ".join(str(text or "").replace("\u2019", "'").replace("\u2018", "'").split())


class BriefRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the brief the row is about, for example: the inspection booked; the premises and the business; risk "
        "to the inspector; look at first; earlier findings; follow-ups left open; papers that disagree; licences held "
        "here; violation reports open here; not on file."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records or the papers show for the part, in one line, with the figures and dates as the system gave "
        "them."))
    quote: str = Field("", description=(
        "The words of a paper the row rests on, copied exactly from the paper's text. Empty when the row rests on no "
        "words of a paper. The paper is named in source."))
    source: str = Field("-", description="The records or papers the row rests on, by id, separated by commas. A hyphen "
                                         "when there is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")


class BriefDraft(ForgivingModel):
    rows: list[BriefRow] = Field(..., min_length=1, description="One row for each line of the brief, in the order of "
                                                                "the table.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: a risk to the inspector is quoted; the records disagree (the business the booking "
        "names is not the one the registry holds there); findings to check again; otherwise no earlier finding to "
        "check. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the inspector. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        return d().get("lc_inspection_bookings", {}).get(ident.upper())

    def whole(b: dict) -> dict:
        data = d()
        standard = data.get("lc_inspection_standard", {})
        inspector = staff_of(data, b.get("inspector_id")) or {}
        booker = staff_of(data, b.get("booked_by")) or {}
        prem = premises_of(data, b.get("premises_id")) or {}
        named = business_of(data, b.get("business_id")) or {}
        held = business_of_premises(data, b.get("premises_id"))
        pid = b["premises_id"]
        parts = []

        parts.append(part("The inspection booked", (
            f"{b['id']}, a {b['kind']} inspection ({b['purpose']}) booked for {long_date(b['booked_for'])} with "
            f"{inspector.get('id')} {inspector.get('name')}, {inspector.get('role')}; booked on {long_date(b['booked_on'])} "
            f"by {booker.get('id')} {booker.get('name')}."), b["id"], "on file"))

        agree = b.get("business_id") in [x["id"] for x in held]
        if agree:
            text = (f"{pid}, {prem.get('address')}, {prem.get('district')}; the registry holds {named.get('id')} "
                    f"{named.get('trading_name')} there, the business the booking names.")
        else:
            there = join([f"{x['id']} {x['trading_name']}" for x in held]) if held else "no business"
            text = (f"The booking names {b.get('business_id')} {named.get('trading_name')} at {pid}, {prem.get('address')}; "
                    f"the registry holds {there} there. The two records disagree; neither is chosen.")
        parts.append(part("The premises and the business", text, f"{pid}, {b.get('business_id')}",
                          "on file" if agree else "records disagree"))

        licences = sorted([x for x in data.get("lc_licences", {}).values()
                           if x.get("premises_id") == pid and x.get("status") == "issued"], key=lambda x: x["id"])
        if licences:
            said = []
            for x in licences:
                out = [c["condition"].rstrip(".") + f" (outstanding, {c['record']})" for c in x.get("conditions", [])
                       if c.get("standing") == "outstanding"]
                said.append(f"{x['id']}, a {x['kind']} held by {x['business_id']}, expires on {long_date(x['expires_on'])}"
                            + (f", with a condition outstanding: {'; '.join(out)}" if out else ", no condition outstanding"))
            text = f"Licences issued at {pid}: " + "; ".join(said) + "."
        else:
            text = f"No licence issued at {pid} is held."
        parts.append(part("Licences held here", text, ", ".join(x["id"] for x in licences) or "-",
                          "on file" if licences else "nothing held"))

        reports = reports_at(data, pid, b["kind"])
        last = reports[0] if reports else None
        if last:
            text = (f"{last['id']}, a {last['kind']} inspection on {long_date(last['inspected_on'])} by "
                    f"{last['inspector_id']}, {last['purpose']}: "
                    + ("passed." if last["outcome"] == "passed" else f"{plural(len(last['findings']), 'finding')}."))
        else:
            text = f"No {b['kind']} inspection of {pid} is held."
        parts.append(part("The last inspection of this kind", text, last["id"] if last else "-",
                          "on file" if last else "nothing held"))

        open_findings = [f for f in (last or {}).get("findings", []) if not f.get("put_right_during_inspection")]
        put_right = [f for f in (last or {}).get("findings", []) if f.get("put_right_during_inspection")]
        if open_findings:
            start = same_date_months_before(last["inspected_on"], 24)
            earlier = [r for r in reports[1:] if r["inspected_on"] >= start]
            said = []
            for f in open_findings:
                item = standard.get(f.get("standard_item") or "", {})
                head = (f"{f['id']} ({f['standard_item']}, {item.get('severity')})" if item
                        else f"{f['id']} (no standard item)")
                rep = [g["id"] for r in earlier for g in r["findings"]
                       if f.get("standard_item") and g.get("standard_item") == f.get("standard_item")]
                said.append(f"{head}: {f['note'].rstrip('.')}" + (f", a repeat of {join(rep)}" if rep else ""))
            text = (f"From {last['id']}: " + "; ".join(said) + f". A repeat counts from {long_date(start)}, 24 months "
                    "before that inspection (FU-6).")
            if put_right:
                text += f" Put right during the inspection and not listed: {join([f['id'] for f in put_right])}."
        elif last:
            text = f"{last['id']} left no finding to check again."
        else:
            text = "No earlier inspection, so no finding to check again."
        parts.append(part("Findings to check again", text, last["id"] if open_findings else "-",
                          "to check again" if open_findings else "nothing held"))

        cases = sorted([x for x in data.get("lc_violation_reports", {}).values()
                        if x.get("premises_id") == pid and x.get("status") == "open"], key=lambda x: x["id"])
        if cases:
            text = "Open at " + pid + ": " + "; ".join(
                f"{x['id']}, {x['kind']}, reported on {long_date(x['reported_on'])} against {x['business_id']}"
                for x in cases) + "."
        else:
            text = f"No violation report is open at {pid}."
        parts.append(part("Violation reports open here", text, ", ".join(x["id"] for x in cases) or "-",
                          "on file" if cases else "nothing held"))

        settle = [p["part"] for p in parts if p["standing"] == "records disagree"]
        return {**drafts_left_out(b, FIELD, "pre-inspection briefs"), "added_by_the_authority": {
            "case_line": (f"{b['id']}, a {b['kind']} inspection of {pid}, {prem.get('address')}, booked for "
                          f"{long_date(b['booked_for'])} with {inspector.get('id')} {inspector.get('name')}."),
            "for_whom": "the inspector",
            "parts": parts,
            "sentence": (f"{len(parts)} parts, {len(settle)} to settle before the visit." if settle else
                         (f"{len(parts)} parts, {plural(len(open_findings), 'finding')} to check again." if open_findings else
                          f"{len(parts)} parts, no earlier finding to check again.")),
        }}

    booking_p = Path(..., description="The inspection booking's id or name, for example INB-5701.")

    def booking_or_404(booking_id: str) -> dict:
        b = lookup(booking_id.strip())
        if b is None:
            raise not_found("inspection booking", booking_id, "The licensing system holds no inspection booking with that "
                                                              "id. Nothing else was looked up and nothing was saved.")
        return b

    @reg(app, "get", "/inspection-bookings/{booking_id}", "get_pre_inspection_brief",
         "Get one inspection booking as a pre-inspection brief", (
            "Read one inspection booked at premises whole, in one call, as the parts of the brief the inspector reads before "
            "the visit. First the booking as made: the premises, the business the booking names, the kind (food or "
            "building), the day booked for, the inspector, who booked it and the purpose. Then, under added_by_the_authority: "
            "case_line, a sentence naming the visit; for_whom; parts, each with part, sentence, source and standing (on "
            "file, nothing held, records disagree, to check again): the inspection booked; the premises and the business the registry "
            "holds there (records disagree when it is not the business the booking names); the licences issued at the "
            "premises with any condition outstanding; the last inspection of the same kind; the findings of that inspection "
            "to check again, each with its standard item and severity and marked when it repeats a finding of the same "
            "item in the 24 months before (FU-6); and the violation reports open at the premises. Then a sentence. The "
            "read moves no booking and records no inspection. Saved briefs are not part of this read: drafts_on_file only "
            "counts them. An id the system does not hold answers 404 with the id written out."))
    def get_pre_inspection_brief(booking_id: str = booking_p):
        return whole(booking_or_404(booking_id))

    @reg(app, "get", "/inspection-bookings/{booking_id}/drafts", "list_pre_inspection_briefs",
         "List the briefs saved on an inspection booking",
         "Read every brief saved on one inspection booking, oldest first, each with its version number, who wrote it and "
         "when, its rows (part, what the records show, quote, source, standing), its proposal and its summary. A saved "
         "brief is a proposal for a person, not a decision. With none saved the list is empty and a sentence says so. An "
         "id the system does not hold answers 404 with the id written out.")
    def list_pre_inspection_briefs(booking_id: str = booking_p):
        b = booking_or_404(booking_id)
        items = b.get(FIELD, [])
        return listing(items, booking_id=b["id"], sentence=(
            f"{len(items)} saved brief{'' if len(items) == 1 else 's'} on {b['id']}." if items else
            f"No brief is saved on {b['id']}."))

    @reg(app, "post", "/inspection-bookings/{booking_id}/drafts", "save_pre_inspection_brief",
         "Save the pre-inspection brief of a booking for the inspector (draft)",
         "Save the brief of one inspection booking: one row for each line of the brief, each with the part, what the "
         "records or the papers show, the words of a paper it rests on copied exactly (or empty), the records or papers "
         "it rests on by id, and the standing (" + "; ".join(STANDINGS) + "); then the proposal (" + "; ".join(PROPOSALS)
         + ") and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with "
         "earlier versions kept. It changes nothing else: the booking stays as it is and no inspection is recorded. "
         "Refused with 422, and nothing saved, when a standing or the proposal is not one of the words above, no row is "
         "sent, a row cites a paper that is not of the booking's premises, or a quote is not in a paper the row cites. "
         "An id the system does not hold answers 404 and nothing is saved.")
    def save_pre_inspection_brief(body: BriefDraft, booking_id: str = booking_p):
        b = booking_or_404(booking_id)
        papers = {p["id"]: p for p in licensing_briefs.papers_of(d(), b["premises_id"])}
        faults = []
        for n, row in enumerate(body.rows, start=1):
            cited = PAPER_ID.findall(row.source.upper())
            faults += [f"row {n} cites {i}, which is not a paper of {b['premises_id']}" for i in cited if i not in papers]
            bare = _plain(row.quote).strip(QUOTE_ENDS)
            if _plain(row.quote) and not (says_something(bare) and any(bare in _plain(papers[i]["text"]) for i in cited if i in papers)):
                faults.append(f"the quote of row {n} is not in a paper it cites")
        if faults:
            raise HTTPException(422, "The brief is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(b, FIELD, {"booking_id": b["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "booking_id": b["id"], "draft": v,
                "message": f"Brief version {v['version']} is saved on {b['id']} as a draft. The booking itself is unchanged."}

    licensing_briefs.register(app, ctx)

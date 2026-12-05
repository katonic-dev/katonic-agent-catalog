"""Licensing, part 6: pre-inspection briefs, added to the licensing app.

For an inspection booked at premises the system gives, in one read, the parts of the brief an inspector reads before the
visit: the booking, the premises and the business the registry holds there, the licences held at the premises with any
condition outstanding, the last inspection of the same kind, the findings of that inspection to check again (each marked
when it repeats a finding of the same item in the 24 months before, as FU-6 counts), and the violation reports open at the
premises. Where the business the booking names is not the one the registry holds at the premises, the records disagree.
Nothing here moves the booking, serves a notice or records an inspection.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date
from ..seed_licensing_inspections import reports_at
from ..seed_registry import business_of, business_of_premises, premises_of, staff_of
from .case_files import case_file_operations, draft_body, drafts_left_out, part
from .licensing_shared import join, same_date_months_before
from .review_shared import plural

FIELD = "brief_drafts"
STANDINGS = ("on file", "nothing held", "records disagree", "to check again")
PROPOSALS = ("for the inspector, the records disagree: settle them before the visit",
             "for the inspector, the brief is ready, with findings to check again",
             "for the inspector, the brief is ready, with no earlier finding to check")

BriefDraft = draft_body(
    "PreInspectionBriefDraft",
    part_words="the inspection booked; the premises and the business; licences held here; the last inspection of this kind; "
               "findings to check again; violation reports open here.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); findings to check again "
                   "(any part is to check again); otherwise no earlier finding to check."))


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

    case_file_operations(
        app, st, base="/inspection-bookings", param="booking_id", example="INB-5701", noun="inspection booking",
        system="licensing system", lookup=lookup, whole=whole, field=FIELD, body=BriefDraft,
        read_op="get_pre_inspection_brief", read_summary="Get one inspection booking as a pre-inspection brief",
        read_description=(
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
            "counts them. An id the system does not hold answers 404 with the id written out."),
        list_op="list_pre_inspection_briefs", list_summary="List the briefs saved on an inspection booking",
        save_op="save_pre_inspection_brief",
        save_summary="Save the pre-inspection brief of a booking for the inspector (draft)",
        save_description=(
            "Save the brief of one inspection booking: one row for each part of the brief, each with what the records show, "
            "the source and the standing (on file, nothing held, records disagree, to check again), then the proposal (for the inspector: "
            "the records disagree, settle them before the visit; the brief is ready, with findings to check again; or the "
            "brief is ready, with no earlier finding to check) and an optional summary. This is a draft: stored with who "
            "wrote it, a time and a version number, with earlier versions kept. It changes nothing else: the booking stays "
            "as it is and no inspection is recorded. Refused with 422, and nothing saved, when a standing or the proposal "
            "is not one of the words above or no row is sent. An id the system does not hold answers 404 and nothing is "
            "saved."),
        draft_noun="brief", unchanged="The booking itself is unchanged.")

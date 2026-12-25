"""Customs, part 2: document sets (the commercial invoice, the packing list and each transport document) and the document
rules DR-1 to DR-6 (Shipment Document Discrepancy Review). Registered on the customs app by customs.build.

For a set the system compares the six fields (consignee, marks and numbers, container numbers, package count, gross weight,
description) on the invoice, the packing list and the issued transport document: each value as printed and normalised for
case, spacing and punctuation, each container's printed check digit against the one worked out, each gross weight against
the packing list's in kg and per cent, the fields on a transport document that is not issued kept apart as notes, and the
fields the rules do not compare where two documents print them differently. The review is saved as a draft with the
tolerance in force. Nothing here corrects a document or writes to the shipper.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_customs import DR6_TOLERANCE
from ..seed_registry import named, party_of, read_container_number
from .customs_shared import dec, letters, n, pct_text, per_cent, within
from .terminal_shared import DraftModel, clean_proposal, flat, join, looked_for, measure, plural, received_only, standings_sentence, words

DRAFTS = {"review_drafts": "document_reviews"}
MARK = Literal["agree", "discrepancy", "check digit fails", "blank", "note", "rules silent"]
AGREES = "for the documentation officer, the set agrees"
BACK = "back to the shipper, discrepancies to correct"
WAIT = "for the documentation officer, wait for the issued transport document"
UNCOVERED = "for the documentation officer, a field the rules do not cover"
PROPOSAL = Literal["for the documentation officer, the set agrees", "back to the shipper, discrepancies to correct",
                   "for the documentation officer, wait for the issued transport document",
                   "for the documentation officer, a field the rules do not cover"]
TOLERANCE = f"DR-6: the gross weight on the invoice and on the issued transport document differs from the packing list's by " \
            f"at most {DR6_TOLERANCE} per cent of the packing list's weight; exactly {DR6_TOLERANCE} per cent meets the rule."


class ReviewRow(DraftModel):
    field: str = Field(..., min_length=1, description=(
        "The field: consignee, marks and numbers, a container number (one row each), package count, gross weight, "
        "description, or a field the rules do not compare such as a seal number. Never a hyphen."))
    values_as_printed: str = Field(..., min_length=1, description=(
        "Each value as printed after its document, separated by semicolons, for example: invoice 9,800 kg; packing list "
        "9,800 kg; issued bill 9,950 kg. A blank value is written blank."))
    rule: str = Field("-", description="The document rule, DR-1 to DR-6. A hyphen when there is none, as for a field the rules "
                                       "do not compare.")
    mark: MARK = Field(..., description="One of: agree, discrepancy, check digit fails, blank, note, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DocumentReview(DraftModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "One row for each of the six fields, every container a row of its own, then the notes on a transport document that "
        "is not issued and any field the rules do not compare that two documents print differently."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: back to the shipper, discrepancies to correct (a discrepancy, a check digit that fails or a "
        "blank); for the documentation officer, wait for the issued transport document; for the documentation officer, a "
        "field the rules do not cover; for the documentation officer, the set agrees. Send the words without the word Proposal "
        "in front."))
    summary: str = Field("", description="The few lines of summary for the documentation officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def label(t: dict) -> str:
    return f"the {t.get('status')} bill {t.get('reference')}"


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def state_of(s: dict) -> str:
    tds = s.get("transport_documents", [])
    if not (s.get("invoice") and s.get("packing_list") and tds):
        return "incomplete"
    if any(t.get("status") == "issued" for t in tds):
        return "complete, issued transport document held"
    return "complete, no issued transport document"


def value_text(field: str, value) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return "blank"
    if field == "package count":
        return n(value)
    if field == "gross weight":
        return f"{n(value)} kg"
    return f"\"{value}\""


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    doc_p = Path(..., description="The document set's id, for example DOC-6201.")

    def set_or_404(set_id: str) -> dict:
        x = d().get("cu_document_sets", {}).get(set_id.strip().upper())
        if x is None:
            raise not_found("document set", set_id.strip().upper(),
                            "The customs system holds no document set with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return x

    # ------------------------------------------------------------ the review
    def review_of(s: dict) -> dict:
        inv, pl = s.get("invoice") or {}, s.get("packing_list") or {}
        tds = s.get("transport_documents", [])
        issued = [t for t in tds if t.get("status") == "issued"]
        others = [t for t in tds if t.get("status") != "issued"]
        compared = [("the invoice", inv)] if inv else []
        compared += [("the packing list", pl)] if pl else []
        compared += [(label(t), t) for t in issued]
        rows: list[dict] = []
        normalised: dict = {}

        def get(doc: dict, field: str):
            if field == "package count":
                return (doc.get("packages") or {}).get("count") if "packages" in doc else KeyError
            key = {"consignee": "consignee", "marks and numbers": "marks", "description": "description",
                   "gross weight": "gross_weight_kg"}[field]
            return doc[key] if key in doc else KeyError

        # DR-2 and DR-3: consignee, marks and numbers, description; DR-5 the package count
        for field, rule in (("consignee", "DR-3"), ("marks and numbers", "DR-3"), ("package count", "DR-5"),
                            ("description", "DR-3")):
            printed = [(name, get(doc, field)) for name, doc in compared if get(doc, field) is not KeyError]
            blank = [name for name, v in printed if v is None or (isinstance(v, str) and not v.strip())]
            held = [(name, v) for name, v in printed if name not in blank]
            norm = {name: (letters(v) if isinstance(v, str) else v) for name, v in held}
            normalised[field] = [{"document": name, "as_printed": v, "normalised": norm.get(name)} for name, v in printed]
            values = "; ".join(f"{name[4:]} {value_text(field, v)}" for name, v in printed)
            differ = len(set(norm.values())) > 1
            if differ:
                groups: dict = {}
                for name, v in held:
                    groups.setdefault(norm[name], []).append((name, v))
                each = "; ".join(f"{join([g[0] for g in grp])} {'print' if len(grp) > 1 else 'prints'} "
                                 f"{value_text(field, grp[0][1])}" for grp in groups.values())
                tail = " Whether the wordings mean the same is not settled by the review." if rule == "DR-3" else ""
                extra = f" Blank on {join(blank)}, not filled from another document (DR-2)." if blank else ""
                rows.append(measure(rule, "discrepancy", f"{field.capitalize()}: {each}; the documents differ, each value "
                                                         f"stands after its document.{tail}{extra}", "the documents",
                                    item=field, values_as_printed=values))
            elif blank and held:
                rows.append(measure("DR-2", "blank", f"{field.capitalize()} {'are' if field == 'marks and numbers' else 'is'} blank on {join(blank)}; {join([h[0] for h in held])} "
                                                     f"{'print' if len(held) > 1 else 'prints'} {value_text(field, held[0][1])}. "
                                                     "The blank is not filled from another document.", "the documents",
                                    item=field, values_as_printed=values))
            elif blank:
                rows.append(measure("DR-2", "blank", f"{field.capitalize()} is blank on every document that prints it.",
                                    "the documents", item=field, values_as_printed=values))
            else:
                rows.append(measure(rule, "agree", f"{field.capitalize()} {'are' if field == 'marks and numbers' else 'is'} the same on {join([h[0] for h in held])}: "
                                                   f"{value_text(field, held[0][1]) if held else 'none'}.", "the documents",
                                    item=field, values_as_printed=values))

        # DR-4 containers, a row each
        with_boxes = [(name, doc) for name, doc in compared if "containers" in doc]
        boxes: dict = {}
        checks = []
        for name, doc in with_boxes:
            for c in doc.get("containers", []):
                r = read_container_number(c)
                key = f"{r['owner_code']} {r['serial']}" if r["written"] else str(c)
                boxes.setdefault(key, []).append((name, c, r))
                checks.append({"document": name, "as_printed": c, "check_digit_printed": r["check_digit_given"],
                               "check_digit_worked_out": r["check_digit_worked_out"], "right": r["check_digit_right"]})
        for key, seen in boxes.items():
            printed_numbers = {c for _, c, _ in seen}
            fails = [(name, c, r) for name, c, r in seen if r["check_digit_right"] is False]
            missing = [name for name, _ in with_boxes if name not in {s_[0] for s_ in seen}]
            values = "; ".join(f"{name[4:]} {c}" for name, c, _ in seen)
            item = f"container {seen[0][1]}" if len(printed_numbers) == 1 else f"container {key}"
            if fails:
                worked = fails[0][2]["check_digit_worked_out"]
                text = "; ".join(f"{name}'s check digit {r['check_digit_given']} fails, the system works out {worked}"
                                 for name, c, r in fails)
                if len(printed_numbers) > 1:
                    text += f"; the number on {join([f[0] for f in fails])} differs from " + join(
                        [name for name, c, r in seen if (name, c, r) not in fails]) + "'s"
                rows.append(measure("DR-4", "check digit fails", f"{key}: {text}.", "the documents", item=item,
                                    values_as_printed=values))
            elif len(printed_numbers) > 1 or missing:
                text = (f"{key}: the documents print different numbers, {values}." if len(printed_numbers) > 1 else
                        f"{seen[0][1]} stands on {join([s_[0] for s_ in seen])} and not on {join(missing)}.")
                rows.append(measure("DR-4", "discrepancy", text, "the documents", item=item, values_as_printed=values))
            else:
                rows.append(measure("DR-4", "agree", f"{seen[0][1]} stands on {join([s_[0] for s_ in seen])}; the check digit "
                                                     f"printed is the one worked out, {seen[0][2]['check_digit_worked_out']}.",
                                    "the documents", item=item, values_as_printed=values))

        # DR-6 the gross weight against the packing list
        base = pl.get("gross_weight_kg")
        weights = []
        for name, doc in compared:
            if name == "the packing list" or "gross_weight_kg" not in doc:
                continue
            w = doc.get("gross_weight_kg")
            diff = None if None in (w, base) else w - base
            weights.append({"document": name, "gross_weight_kg": w, "packing_list_kg": base,
                            "difference_kg": abs(diff) if diff is not None else None,
                            "over_or_under": None if not diff else ("over" if diff > 0 else "under"),
                            "difference_per_cent": per_cent(diff, base) if diff is not None else None,
                            "within_tolerance": diff is not None and within(diff, base, DR6_TOLERANCE),
                            "on_the_limit": bool(diff) and dec(abs(diff)) * 100 == dec(base) * dec(DR6_TOLERANCE)})
        values = "; ".join(f"{name[4:]} {value_text('gross weight', doc.get('gross_weight_kg'))}" for name, doc in compared
                           if "gross_weight_kg" in doc)
        blank_w = [w["document"] for w in weights if w["gross_weight_kg"] is None]
        out = [w for w in weights if w["gross_weight_kg"] is not None and not w["within_tolerance"]]

        def w_text(w):
            if not w["difference_kg"]:
                return f"{w['document']} gives {n(w['gross_weight_kg'])} kg, the same"
            return (f"{w['document']} gives {n(w['gross_weight_kg'])} kg, {n(w['difference_kg'])} kg {w['over_or_under']}, "
                    f"{pct_text(w['difference_per_cent'])} of the packing list's weight, "
                    + ("within 2.0 per cent on the limit" if w["within_tolerance"] and w["on_the_limit"] else
                       "within 2.0 per cent" if w["within_tolerance"] else "more than 2.0 per cent"))
        lead = f"The packing list gives {n(base)} kg; " if base is not None else "The packing list gives no gross weight; "
        body = "; ".join(w_text(w) for w in weights if w["gross_weight_kg"] is not None) or "no other document gives one"
        if base is None:
            rows.append(measure("DR-2", "blank", lead + body + ".", "the documents", item="gross weight",
                                values_as_printed=values, weights=weights))
        elif out:
            rows.append(measure("DR-6", "discrepancy", lead + body + ".", "the documents", item="gross weight",
                                values_as_printed=values, weights=weights))
        elif blank_w:
            rows.append(measure("DR-2", "blank", lead + body + f". Blank on {join(blank_w)}.", "the documents",
                                item="gross weight", values_as_printed=values, weights=weights))
        else:
            rows.append(measure("DR-6", "agree", lead + body + ".", "the documents", item="gross weight",
                                values_as_printed=values, weights=weights))

        # DR-1 a transport document that is not issued: its differences are notes
        notes = []
        if not issued:
            rows.append(measure("DR-1", "note", "No issued transport document is held: its fields are not compared. "
                                + (f"Held: {join([label(t) for t in others])}." if others else "No transport document is held."),
                                "the document set", item="issued transport document"))
        for t in others:
            for field in ("consignee", "marks and numbers", "package count", "description", "gross weight"):
                mine = get(t, field)
                theirs = get(pl, field) if pl else KeyError
                if mine is KeyError or theirs is KeyError:
                    continue
                if field == "gross weight":
                    if mine is not None and theirs is not None and mine != theirs:
                        diff = mine - theirs
                        text = (f"{cap(label(t))} prints {n(mine)} kg, {n(abs(diff))} kg and "
                                f"{pct_text(per_cent(diff, theirs))} {'over' if diff > 0 else 'under'} the packing list's "
                                f"{n(theirs)} kg. A note to the shipper, not a discrepancy: it is not issued.")
                        notes.append(measure("DR-1", "note", text, label(t), item=f"{label(t)[4:]}: gross weight",
                                             values_as_printed=f"packing list {n(theirs)} kg; {label(t)[4:]} {n(mine)} kg"))
                    continue
                a = letters(mine) if isinstance(mine, str) else mine
                b = letters(theirs) if isinstance(theirs, str) else theirs
                if a != b:
                    text = (f"{cap(label(t))} prints the {field} {value_text(field, mine)}; the packing list prints "
                            f"{value_text(field, theirs)}. A note to the shipper, not a discrepancy: it is not issued.")
                    notes.append(measure("DR-1", "note", text, label(t), item=f"{label(t)[4:]}: {field}",
                                         values_as_printed=f"packing list {value_text(field, theirs)}; {label(t)[4:]} "
                                                           f"{value_text(field, mine)}"))
        rows += notes

        # fields the rules do not compare, where two documents print them differently: seals and the notify party
        silent = []
        seals: dict = {}
        for name, doc in compared:
            for c, seal in (doc.get("seals") or {}).items():
                r = read_container_number(c)
                key = f"{r['owner_code']} {r['serial']}" if r["written"] else c
                seals.setdefault(key, []).append((name, c, seal))
        for key, seen in seals.items():
            if len({letters(s_[2]) for s_ in seen}) > 1:
                box = next((c for _, c, _ in seen), key)
                values = "; ".join(f"{name[4:]} \"{seal}\"" for name, _, seal in seen)
                silent.append(measure("-", "rules silent", f"The seal on {box}: " + "; ".join(
                    f"{name} prints \"{seal}\"" for name, _, seal in seen) + ". The rules compare no seal numbers; both values "
                    "stand and neither is chosen.", "the documents", item=f"seal on {box}", values_as_printed=values))
        notify = [(name, doc.get("notify_party")) for name, doc in compared if "notify_party" in doc]
        if len({letters(v) for _, v in notify}) > 1:
            values = "; ".join(f"{name[4:]} {value_text('x', v)}" for name, v in notify)
            silent.append(measure("-", "rules silent", "The notify party: " + values + ". The rules do not compare the notify "
                                  "party; each value stands.", "the documents", item="notify party", values_as_printed=values))
        rows += silent

        standings = [r["standing"] for r in rows if r["standing"] != "note" or r["item"] == "issued transport document"]
        if {"discrepancy", "check digit fails", "blank"} & set(standings):
            proposal = BACK
        elif not issued:
            proposal = WAIT
        elif "rules silent" in standings:
            proposal = UNCOVERED
        else:
            proposal = AGREES
        return {"rows": rows, "normalised": normalised, "checks": checks, "weights": weights, "notes": notes,
                "silent": silent, "issued": issued, "proposal": proposal}

    def whole(s: dict) -> dict:
        m = review_of(s)
        return {**received_only(s, DRAFTS), "added_by_the_operator": {
            "consignee": party_of(d(), s.get("consignee_id")),
            "consignor": party_of(d(), s.get("consignor_id")),
            "state_worked_out": state_of(s),
            "transport_documents": [{"reference": t.get("reference"), "carrier": named(d(), t.get("carrier_id")),
                                     "status": t.get("status"), "compared": t.get("status") == "issued"}
                                    for t in s.get("transport_documents", [])],
            "fields_normalised": m["normalised"],
            "container_check_digits": m["checks"],
            "gross_weight_against_the_packing_list": m["weights"],
            "tolerance_in_force": TOLERANCE,
            "notes_on_transport_documents_not_issued": m["notes"],
            "fields_the_rules_do_not_compare": m["silent"],
            "issued_transport_document_sentence": (None if m["issued"] else
                                                   "No issued transport document is held: its fields are not compared."),
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "proposal_the_rules_give": m["proposal"],
            "note": "The system corrects no document and sends nothing to the shipper. The documentation officer decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/document-rules", "get_document_rules", "Get the document rules DR-1 to DR-6",
         "Read the document rules DR-1 to DR-6, each with its id and text, the statuses a transport document can have (draft, "
         "pending approval, approved, issued, surrendered, void; only issued is compared) and the tolerance in force (DR-6: 2.0 "
         "per cent of the packing list's gross weight, exactly 2.0 per cent meets it). It reads only.")
    def get_document_rules():
        from ..seed_customs import TRANSPORT_DOCUMENT_STATUSES
        return listing(list(d().get("cu_document_rules", {}).values()), transport_document_statuses=TRANSPORT_DOCUMENT_STATUSES,
                       tolerance_in_force=TOLERANCE)

    @reg(app, "get", "/document-sets", "list_document_sets", "List or search the document sets",
         "List the document sets as held: id, declaration_id (empty when the set backs no declaration), consignee_id, "
         "consignor_id, received_on, the invoice, the packing list and each transport document with every field as printed, "
         "and under state_worked_out whether the set is complete (an invoice, a packing list and at least one transport "
         "document) and whether an issued transport document is held. Filters, all optional: a consignee (party id or words of "
         "its name), a container (with or without spaces; the serial alone also matches) and a state (complete, incomplete, "
         "issued, no issued). A search that finds nothing answers 200 with an empty list and a sentence. Saved reviews are not "
         "listed: drafts_on_file counts them. It reads only.")
    def list_document_sets(consignee: str | None = Query(None, description="A party id such as PTY-1155, or words of the name."),
                           container: str | None = Query(None, description="A container number, for example ILVU 620101 3, or "
                                                                           "its six-digit serial."),
                           state: str | None = Query(None, description="complete, incomplete, issued or no issued.")):
        con = set(words(consignee))
        digits = "".join(c for c in str(container or "") if c.isdigit())
        serial = digits[:6] if len(digits) >= 6 else digits

        def boxes_of(s):
            out = list((s.get("packing_list") or {}).get("containers", []))
            for t in s.get("transport_documents", []):
                out += t.get("containers", [])
            return out

        def hit(s):
            if consignee and s.get("consignee_id") != consignee.strip().upper() and not (
                    con & set(words((party_of(d(), s.get("consignee_id")) or {}).get("name")))):
                return False
            if container and not any(serial and serial in c.replace(" ", "") for c in boxes_of(s)):
                return False
            if state:
                have = flat(state_of(s))
                want = flat(state)
                if want == "issued":
                    return have.endswith("issued transport document held")
                if want == "no issued":
                    return "no issued" in have
                return have.startswith(want)
            return True

        items = [{**received_only(s, DRAFTS), "state_worked_out": state_of(s)}
                 for s in d().get("cu_document_sets", {}).values() if hit(s)]
        what = looked_for(set(), consignee=consignee, container=container, state=state)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'document set')}." if items else
                                        f"Looked for: {what}. The customs system holds no document set that matches."))

    @reg(app, "get", "/document-sets/{set_id}", "get_document_set", "Get one document set as held",
         "Read one document set as held, every field of each document as printed, with the fields the list gives and "
         "state_worked_out. Nothing is compared here: the review read does that. Saved reviews are not part of this read: "
         "drafts_on_file only counts them. An id the customs system does not hold answers 404 with the id written out.")
    def get_document_set(set_id: str = doc_p):
        s = set_or_404(set_id)
        return {**received_only(s, DRAFTS), "state_worked_out": state_of(s)}

    @reg(app, "get", "/document-sets/{set_id}/review", "get_document_set_review",
         "Get one document set with every field compared",
         "Read one document set whole, in one call. First the set as held: the commercial invoice, the packing list and each "
         "transport document with every field as printed. Then, under added_by_the_operator: the consignee and the consignor "
         "from the register; each transport document with its reference, carrier, status and whether it is compared (only an "
         "issued one is); fields_normalised, for consignee, marks and numbers, package count and description, each document's "
         "value as printed and as normalised for case, spacing and punctuation; container_check_digits, each container number "
         "as printed with the check digit printed and the one worked out from the first ten characters; the gross weight on "
         "each document against the packing list's in kg and in per cent of the packing list's weight, within the 2.0 per cent "
         "tolerance or not (exactly 2.0 per cent within it); tolerance_in_force, kept with the review; the differences on a "
         "transport document that is not issued, kept apart as notes; the fields the rules do not compare (a seal number, the "
         "notify party) where two documents print them differently; the sentence where no issued transport document is held; "
         "rule_measures, one row for each of the six fields with every container a row of its own, then the notes and the "
         "fields the rules do not compare, each with an item, the rule, a standing in the words of the marks (agree, "
         "discrepancy, check digit fails, blank, note, rules silent), the values as printed after each document, a sentence and "
         "a source; proposal_the_rules_give. A blank stays blank and is never filled from another document. It corrects "
         "nothing. An id the customs system does not hold answers 404 with the id written out.")
    def get_document_set_review(set_id: str = doc_p):
        return whole(set_or_404(set_id))

    @reg(app, "get", "/document-sets/{set_id}/reviews", "list_document_reviews", "List the document reviews saved on a set",
         "Read every review saved on one document set, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal, its summary and the tolerance in force when it was saved. A saved review corrects nothing and "
         "sends nothing. With none saved the list is empty and a sentence says so. An id the customs system does not hold "
         "answers 404 with the id written out.")
    def list_document_reviews(set_id: str = doc_p):
        s = set_or_404(set_id)
        items = s.get("review_drafts", [])
        return listing(items, set_id=s["id"], sentence=(f"{plural(len(items), 'review')} saved on {s['id']}." if items else
                                                        f"No review is saved on {s['id']}."))

    @reg(app, "post", "/document-sets/{set_id}/reviews", "save_document_review",
         "Save a document discrepancy review for the documentation officer (draft)",
         "Save the review of one document set: one row per field, every container a row of its own, then the notes and the "
         "fields the rules do not compare, each with the field, the values as printed after each document, the rule and a mark "
         "(agree, discrepancy, check digit fails, blank, note, rules silent), then the proposal (for the documentation officer, "
         "the set agrees; back to the shipper, discrepancies to correct; for the documentation officer, wait for the issued "
         "transport document; for the documentation officer, a field the rules do not cover) and an optional summary. The "
         "tolerance in force is stored with the review. This is a draft: stored with who wrote it, a time and a version "
         "number, earlier versions kept. It corrects no document and sends nothing to the shipper. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the customs system "
         "does not hold answers 404 and nothing is saved.")
    def save_document_review(body: DocumentReview, set_id: str = doc_p):
        s = set_or_404(set_id)
        v = st.add_draft(s, "review_drafts", {"set_id": s["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary,
                                              "tolerance_in_force": TOLERANCE}, body.drafted_by)
        return {"applied": True, "kind": "draft", "set_id": s["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {s['id']}. No document was changed and nothing was sent."}

"""Terminal, part 3: dangerous goods declarations (Dangerous Goods Declaration Check) with the operator's simulated class table
and the segregation and declaration rules SG-1 to SG-9, registered on the terminal app.

For a declaration the system works out the net quantity against the class's limit, the distance from the yard slot (the
slot the container holds now, or the planned slot) to the nearest container of each class the table names for this one in
the same block, the same on board from the call's stowage plan, which rules apply under the limited quantity mark, the
figures under each class where the declaration and the booking differ, and the sentence where the table holds nothing for
the class. The check is saved as a draft. The one change records the dangerous goods officer's decision on a declaration:
accepted, returned to the shipper or held for a ruling (DA-10). Nothing here moves a container.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_authority import DANGEROUS_GOODS_OFFICER
from ..seed_common import long_date
from ..seed_registry import named
from ..seed_terminal_dg import CLASS_TABLE, distance_between
from . import decisions as dc
from .terminal_shared import (DraftModel, at_text, clean_proposal, flat, join, looked_for, measure, plural, received_only,
                              standings_sentence)

DRAFTS = {"check_drafts": "dangerous_goods_checks"}
MARK = Literal["safety point", "met", "not met", "does not apply", "disagree", "rules silent"]
ALL_MET, CORRECTED = "for the dangerous goods officer, every rule met", "back to the shipper for a corrected declaration"
NOT_MET = "for the dangerous goods officer, a quantity or segregation rule not met"
DISAGREE, SILENT = "for the dangerous goods officer, the records disagree", "for the dangerous goods officer, the rules do not cover it"
PROPOSAL = Literal["for the dangerous goods officer, every rule met", "back to the shipper for a corrected declaration",
                   "for the dangerous goods officer, a quantity or segregation rule not met",
                   "for the dangerous goods officer, the records disagree",
                   "for the dangerous goods officer, the rules do not cover it"]
GROUPS = ("I", "II", "III")
ACCEPT, RETURN, HOLD = "accept", "return to shipper", "hold for a ruling"
NOTHING = "Nothing was accepted, returned or held."


class DgRow(DraftModel):
    rule: str = Field(..., min_length=1, description="The rule, SG-1 to SG-9, or for the first row: the dangerous goods.")
    what_the_declaration_shows: str = Field(..., min_length=1, description=(
        "What the declaration shows, in one line, with the figures as the system gave them. Where nothing was found, say so in "
        "plain words, for example: no emergency contact given."))
    source: str = Field("-", description="The record the fact comes from: the declaration, the booking, the yard, the stowage plan, "
                                         "the class table. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: safety point, met, not met, does not apply, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DgCheck(DraftModel):
    rows: list[DgRow] = Field(..., min_length=1, description="The dangerous goods row first, then one row for each rule SG-1 to SG-9.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the dangerous goods officer, the rules do not cover it (a rule is silent); for the "
        "dangerous goods officer, the records disagree; for the dangerous goods officer, a quantity or segregation rule not met "
        "(SG-3, SG-4 or SG-5); back to the shipper for a corrected declaration (only SG-1, SG-2 or SG-6 not met); for the "
        "dangerous goods officer, every rule met. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the dangerous goods officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class DgDecision(dc.DecisionModel):
    decision: Literal["accept", "return to shipper", "hold for a ruling"] = Field(..., description=(
        "One of: accept (every rule is met or does not apply), return to shipper (for a corrected declaration), hold for a "
        "ruling (no one accepts the goods until the ruling is given)."))
    reasons: str = Field("", description="Why the declaration is returned or held, for example the rules not met. Needed for "
                                         "both; may be left empty when the goods are accepted.")
    decided_by: str = dc.staff_field("dangerous goods officer")
    draft_version: int | None = dc.version_field()
    note: str = dc.note_field()


def kg(value: float) -> str:
    return f"{value:,.0f} kg"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.port_today.isoformat()

    dgd_p = Path(..., description="The declaration's id, for example DGD-5201.")

    def decl_or_404(declaration_id: str) -> dict:
        x = d().get("tm_dg_declarations", {}).get(declaration_id.strip().upper())
        if x is None:
            raise not_found("dangerous goods declaration", declaration_id.strip().upper(),
                            "The terminal holds no dangerous goods declaration with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return x

    def in_yard_now(c: dict | None) -> bool:
        if not c:
            return False
        ev = c.get("events", [])
        return any(e.get("event") in ("discharged", "gated in") for e in ev) and not any(
            e.get("event") in ("gate out", "loaded") for e in ev)

    def gone(c: dict | None) -> dict | None:
        for e in (c or {}).get("events", []):
            if e.get("event") in ("gate out", "loaded"):
                return e
        return None

    def yard_neighbours(block_id: str, own: str) -> list[dict]:
        return [{"container": c["id"], "class": c["dangerous_goods"]["class"], "position_m": c["yard"]["position_m"]}
                for c in d().get("tm_containers", {}).values()
                if c["id"] != own and c.get("dangerous_goods") and (c.get("yard") or {}).get("block_id") == block_id
                and in_yard_now(c)]

    def nearest(position: dict, candidates: list[dict], klass: str, where: str) -> dict:
        """For each class the table names for this one: the nearest container of it, the distance, met or short."""
        out = []
        for other, limit in CLASS_TABLE[klass]["apart_from"].items():
            found = sorted((distance_between(position, c["position_m"]), c["container"]) for c in candidates if c["class"] == other)
            if not found:
                out.append({"class": other, "table_distance_m": float(limit), "container": None, "distance_m": None,
                            "standing": "met", "sentence": f"no container of class {other} {where}"})
                continue
            dist, cont = found[0]
            if dist > limit:
                text = f"{dist:.1f} m from {cont} ({other}) against the table's {limit} m: met"
            elif dist == limit:
                text = f"{dist:.1f} m from {cont} ({other}): exactly the table's {limit} m, which meets the rule"
            else:
                text = f"{dist:.1f} m from {cont} ({other}) against the table's {limit} m: short by {limit - dist:.1f} m"
            out.append({"class": other, "table_distance_m": float(limit), "container": cont, "distance_m": dist,
                        "standing": "met" if dist >= limit else "not met", "sentence": text})
        standing = "not met" if any(x["standing"] == "not met" for x in out) else "met"
        return {"standing": standing, "by_class": out, "sentence": "; ".join(x["sentence"] for x in out) + "."}

    def figures(x: dict, klass: str, yard: dict | None, stow: dict | None, call: dict) -> dict:
        row = CLASS_TABLE[klass]
        q = x["net_quantity"]["value"]
        limit = row["limit_kg"]
        if q < limit:
            sg3 = {"standing": "met", "sentence": f"{kg(q)} against {klass}'s limit of {kg(limit)}: {kg(limit - q)} under."}
        elif q == limit:
            sg3 = {"standing": "met", "sentence": f"{kg(q)} against {klass}'s limit of {kg(limit)}: exactly on the limit, which "
                                                  "meets the rule."}
        else:
            sg3 = {"standing": "not met", "sentence": f"{kg(q)} against {klass}'s limit of {kg(limit)}: {kg(q - limit)} over."}
        sg3["limit_kg"], sg3["net_kg"] = limit, q
        sg4 = nearest(yard["position_m"], yard_neighbours(yard["block_id"], x["container"]), klass,
                      f"in {yard['block_id']}") if yard else None
        others = [s for s in (call or {}).get("stowage_plan", []) if s["container"] != x["container"]]
        sg5 = nearest(stow["position_m"], others, klass, f"in the stowage plan of {x['call_id']}") if stow else None
        return {"class": klass, "SG-3": sg3, "SG-4": sg4, "SG-5": sg5}

    def check_of(x: dict) -> dict:
        container = d().get("tm_containers", {}).get(x["container"])
        call = d().get("tm_vessel_calls", {}).get(x.get("call_id") or "") or {}
        klass, b_class = x["class"], (x.get("booking") or {}).get("class")
        lq, b_lq = bool(x.get("limited_quantity")), bool((x.get("booking") or {}).get("limited_quantity"))
        lq_both, lq_differ = lq and b_lq, lq != b_lq
        left = gone(container)
        now_in_yard = in_yard_now(container)
        yard = None
        if now_in_yard and container.get("yard"):
            yard = {**container["yard"], "held_now": True}
        elif not left and x.get("planned_yard"):
            yard = {**x["planned_yard"], "held_now": False}
        discharged = next((e for e in (container or {}).get("events", []) if e.get("event") == "discharged"), None)
        stow = x.get("planned_stowage") if not (x.get("direction") == "import" and discharged) else None
        classes = [klass] + ([b_class] if b_class and b_class != klass else [])
        known = [k for k in classes if k in CLASS_TABLE]
        per_class = {k: figures(x, k, yard, stow, call) for k in known}
        rows: list[dict] = []

        where = (f"{yard['block_id']} slot {yard['slot']}" + (" (held now)" if yard["held_now"] else " (planned)")) if yard else \
            ("gone out of the terminal" if left else "no yard slot")
        safety = (f"Class {klass}, {x['proper_shipping_name']}, {kg(x['net_quantity']['value'])} net, {x['container']} "
                  f"({x['container_size']}), {where}, vessel call {x.get('call_id')}.")
        if yard and yard["held_now"]:
            safety += f" The container is already in {yard['block_id']}."
        rows.append(measure("the dangerous goods", "safety point", safety, x["id"], item="the dangerous goods"))
        # SG-1
        ok1 = bool(klass) and x.get("packing_group") in GROUPS
        rows.append(measure("SG-1", "met" if ok1 else "not met",
                            f"Class {klass}, packing group {x.get('packing_group')}." if ok1 else
                            f"The declaration gives class {klass or 'none'} and packing group {x.get('packing_group') or 'none'}.",
                            "the declaration"))
        # SG-2
        cont = x.get("emergency_contact") or {}
        if cont.get("name") and cont.get("telephone") and cont.get("answered_at_all_hours"):
            rows.append(measure("SG-2", "met", f"Emergency contact {cont['name']}, telephone {cont['telephone']}, answered at all "
                                               "hours.", "the declaration"))
        else:
            rows.append(measure("SG-2", "not met", "The emergency contact box is empty: no named person or office and no telephone "
                                                   "number." if not cont else "The emergency contact lacks a name, a telephone "
                                                   "number or answering at all hours.", "the declaration"))

        # SG-3, SG-4, SG-5
        def rule_row(rule: str, source: str, not_applying: str | None):
            if lq_both:
                fig = "; ".join(f"as {k}: {(per_class[k][rule] or {}).get('sentence', 'nothing to measure').rstrip('.')}" for k in known)
                return measure(rule, "does not apply", "Marked limited quantity on the declaration and the booking: SG-7 takes "
                                                       f"{rule} out, and the figures raise nothing ({fig}).", source)
            if any(k not in CLASS_TABLE for k in classes):
                return measure(rule, "rules silent", f"The class table holds no class {join(k for k in classes if k not in CLASS_TABLE)}: "
                                                     f"under SG-9 the rules hold no limit and no distance for it.", source)
            if not_applying:
                return measure(rule, "does not apply", not_applying, source)
            results = {k: per_class[k][rule] for k in known}
            if len(known) == 1:
                r = results[known[0]]
                return measure(rule, r["standing"], r["sentence"], source, figures=r)
            standings = {r["standing"] for r in results.values()}
            text = " ".join(f"As {k} by the {'declaration' if k == klass else 'booking'}: {r['sentence']}" for k, r in results.items())
            return measure(rule, standings.pop() if len(standings) == 1 else "disagree", text, source, under_each_class=results)

        rows.append(rule_row("SG-3", "the declaration and the class table", None))
        rows.append(rule_row("SG-4", "the yard", None if yard else (
            f"The container left the terminal on {at_text(left['at'])}: it holds no slot in the yard." if left else
            "No yard slot is planned or held.")))
        rows.append(rule_row("SG-5", f"the stowage plan of {x.get('call_id')}", None if stow else (
            f"An import container discharged from {x.get('call_id')} on {at_text(discharged['at'])}: there is no stowage on "
            "board to measure." if discharged and x.get("direction") == "import" else "No stowage position is planned.")))
        # SG-6
        sig = x.get("signature") or {}
        if sig.get("signer") and sig.get("signed_on"):
            rows.append(measure("SG-6", "met", f"Signed by {sig['signer']}, on {long_date(sig['signed_on'])}.", "the declaration"))
        else:
            dated = f" The date is given as {long_date(sig['signed_on'])}." if sig.get("signed_on") else ""
            rows.append(measure("SG-6", "not met", f"The signature box is empty: no signer's name.{dated}" if not sig.get("signer")
                                else "The declaration is signed but not dated.", "the declaration"))
        # SG-7
        if lq_both:
            rows.append(measure("SG-7", "met", "Marked limited quantity on the declaration and on the booking: SG-3, SG-4 and SG-5 "
                                               "do not apply; SG-1, SG-2, SG-6 and SG-8 still do.", "the declaration and the booking"))
        elif lq_differ:
            rows.append(measure("SG-7", "disagree", f"The declaration {'is' if lq else 'is not'} marked limited quantity and the "
                                                    f"booking {'is' if b_lq else 'is not'}; each stands and neither is chosen.",
                                "the declaration and the booking"))
        else:
            rows.append(measure("SG-7", "does not apply", "Not marked limited quantity on the declaration or the booking.",
                                "the declaration and the booking"))
        # SG-8
        rows.append(measure("SG-8", "met", f"Class {klass} on the declaration and on the booking.", "the declaration and the booking")
                    if klass == b_class else
                    measure("SG-8", "disagree", f"Class {klass} by the declaration {x['id']}, class {b_class} by the booking; each "
                                                "stands and neither is chosen. The system gives the figures under each class.",
                            "the declaration and the booking", declaration_class=klass, booking_class=b_class))
        # SG-9
        unknown = [k for k in classes if k not in CLASS_TABLE]
        rows.append(measure("SG-9", "rules silent", f"The class table holds classes K1 to K6 and no class {join(unknown)}: the rules "
                                                    "hold no limit and no distance, so SG-3, SG-4 and SG-5 are rules silent.",
                            "the class table") if unknown else
                    measure("SG-9", "does not apply", (f"Classes {join(classes)} are in the class table." if len(classes) > 1 else
                                                      f"Class {klass} is in the class table."), "the class table"))
        standing = {m["rule"]: m["standing"] for m in rows[1:]}
        if "rules silent" in standing.values():
            proposal = SILENT
        elif "disagree" in standing.values():
            proposal = DISAGREE
        elif any(standing[r] == "not met" for r in ("SG-3", "SG-4", "SG-5")):
            proposal = NOT_MET
        elif any(standing[r] == "not met" for r in ("SG-1", "SG-2", "SG-6")):
            proposal = CORRECTED
        else:
            proposal = ALL_MET
        return {"rows": rows, "standing": standing, "proposal": proposal, "per_class": per_class, "yard": yard, "stow": stow,
                "container": container, "call": call, "unknown": unknown, "lq_both": lq_both}

    def whole(x: dict) -> dict:
        m = check_of(x)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        return {**received_only(x, DRAFTS), "added_by_the_operator": {
            "shipper": named(d(), x.get("shipper_id")),
            "received_written_out": at_text(x["received_at"]),
            "class_table_row": ({"class": x["class"], **CLASS_TABLE[x["class"]]} if x["class"] in CLASS_TABLE else None),
            "booking_class_table_row": ({"class": x["booking"]["class"], **CLASS_TABLE[x["booking"]["class"]]}
                                        if x["booking"].get("class") in CLASS_TABLE and x["booking"]["class"] != x["class"] else None),
            "yard_slot": m["yard"], "planned_stowage": m["stow"],
            "vessel_call": ({"id": m["call"].get("id"), "vessel": named(d(), m["call"].get("vessel_id")),
                             "berth_id": m["call"].get("berth_id")} if m["call"] else None),
            "rules_under_limited_quantity": ("SG-3, SG-4 and SG-5 do not apply; SG-1, SG-2, SG-6 and SG-8 still do." if m["lq_both"]
                                             else "Every rule applies: the container is not marked limited quantity on both."),
            "figures_under_each_class": m["per_class"],
            "classes_the_table_does_not_hold": m["unknown"],
            "rule_measures": m["rows"],
            "standing_by_rule": m["standing"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every rule of this declaration.",
            "proposal_the_rules_give": m["proposal"],
            "note": "This read accepts or rejects no dangerous goods and moves no container. The dangerous goods officer decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/class-table", "get_class_table_and_segregation_rules", "Get the class table and the segregation rules",
         "Read the operator's simulated dangerous goods class table, K1 to K6, each with what it covers, the net quantity limit "
         "per container in kg and the classes it is kept apart from with the distance in metres (the same in the yard and on "
         "board; a pair not listed needs no distance; two containers of the same class need none), and the segregation and "
         "declaration rules SG-1 to SG-9. A quantity equal to the limit meets SG-3; exactly the distance meets SG-4 and SG-5. "
         "It reads only.")
    def get_class_table_and_segregation_rules():
        return listing(list(d().get("tm_segregation_rules", {}).values()),
                       class_table=list(d().get("tm_class_table", {}).values()))

    @reg(app, "get", "/dangerous-goods-declarations", "list_dangerous_goods_declarations",
         "List or search the dangerous goods declarations",
         "List the declarations as held: id, shipper_id, container, container_size, proper_shipping_name, class, packing_group, "
         "net_quantity, limited_quantity, booking (class and limited quantity), direction, call_id, planned_yard, "
         "planned_stowage, emergency_contact, signature and received_at; and decision, once the dangerous goods officer has "
         "decided, with a hold that came before it under earlier_decisions. Filters, all optional: a shipper, a container (with or "
         "without spaces), a class and a vessel call. A search that finds nothing answers 200 with an empty list and a "
         "sentence. Saved checks are not listed: drafts_on_file counts them. It reads only.")
    def list_dangerous_goods_declarations(
            shipper_id: str | None = Query(None, description="Only declarations of this shipper, for example PTY-1108."),
            container: str | None = Query(None, description="Only declarations for this container, for example ILVU 400412 3."),
            dangerous_goods_class: str | None = Query(None, description="Only declarations of this class, for example K5."),
            call_id: str | None = Query(None, description="Only declarations for this vessel call, for example VC-5124.")):
        box = "".join(container.split()).upper() if container else ""
        items = [received_only(x, DRAFTS) for x in d().get("tm_dg_declarations", {}).values()
                 if (not shipper_id or x.get("shipper_id") == shipper_id.strip().upper())
                 and (not box or "".join(x["container"].split()) == box)
                 and (not dangerous_goods_class or flat(x.get("class")) == flat(dangerous_goods_class))
                 and (not call_id or x.get("call_id") == call_id.strip().upper())]
        what = looked_for(set(), shipper=shipper_id, container=container, dangerous_goods_class=dangerous_goods_class, call=call_id)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The terminal holds no dangerous goods declaration that matches."))

    @reg(app, "get", "/dangerous-goods-declarations/{declaration_id}", "get_dangerous_goods_declaration",
         "Get one dangerous goods declaration as held",
         "Read one declaration as held, with the fields the list gives. Nothing is worked out here: the check read does that. "
         "Saved checks are not part of this read: drafts_on_file only counts them. An id the terminal does not hold answers 404 "
         "with the id written out.")
    def get_dangerous_goods_declaration(declaration_id: str = dgd_p):
        return received_only(decl_or_404(declaration_id), DRAFTS)

    @reg(app, "get", "/dangerous-goods-declarations/{declaration_id}/check", "get_dangerous_goods_check",
         "Get one dangerous goods declaration with every rule measured",
         "Read one declaration whole, in one call. First the declaration as held, with the booking's class and limited quantity "
         "mark. Then, under added_by_the_operator: the shipper; the class table's row for the class (and for the booking's class "
         "where it differs); yard_slot, the slot the container holds now or the planned slot; planned_stowage on the vessel call; "
         "which rules apply under the limited quantity mark; figures_under_each_class, for the declaration's class and, where "
         "the booking gives another, the booking's: SG-3 (the net quantity against the limit; equal meets it), SG-4 (the nearest "
         "container of each class the table names, in the same block, now in the yard, with the distance and met or short; "
         "exactly the distance meets it) and SG-5 (the same against the call's stowage plan); rule_measures, the dangerous goods "
         "row first (safety point) then one per rule SG-1 to SG-9 with a standing in the words of the marks (met, not met, does "
         "not apply, disagree, rules silent), a sentence and a source; standing_by_rule; rules_silent_sentence; "
         "proposal_the_rules_give, in the order of the proposals. A container marked limited quantity on both: SG-3, SG-4 and "
         "SG-5 do not apply and the figures are given only to show they raise nothing. A class outside K1 to K6: SG-3, SG-4 and "
         "SG-5 are rules silent. It accepts or rejects nothing. An id the terminal does not hold answers 404 with the id "
         "written out.")
    def get_dangerous_goods_check(declaration_id: str = dgd_p):
        return whole(decl_or_404(declaration_id))

    @reg(app, "get", "/dangerous-goods-declarations/{declaration_id}/checks", "list_dangerous_goods_checks",
         "List the checks saved on a dangerous goods declaration",
         "Read every check saved on one declaration, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An id the terminal does "
         "not hold answers 404 with the id written out.")
    def list_dangerous_goods_checks(declaration_id: str = dgd_p):
        x = decl_or_404(declaration_id)
        items = x.get("check_drafts", [])
        return listing(items, declaration_id=x["id"], sentence=(f"{plural(len(items), 'check')} saved on {x['id']}." if items
                                                                else f"No check is saved on {x['id']}."))

    @reg(app, "post", "/dangerous-goods-declarations/{declaration_id}/checks", "save_dangerous_goods_check",
         "Save a dangerous goods declaration check for the dangerous goods officer (draft)",
         "Save the check of one declaration: the dangerous goods row first, then one row per rule SG-1 to SG-9, each with what "
         "the declaration shows, the source and a mark (safety point, met, not met, does not apply, disagree, rules silent), "
         "then the proposal (for the dangerous goods officer, every rule met; back to the shipper for a corrected declaration; "
         "for the dangerous goods officer, a quantity or segregation rule not met; for the dangerous goods officer, the records "
         "disagree; for the dangerous goods officer, the rules do not cover it) and an optional summary. This is a draft: stored "
         "with who wrote it, a time and a version number, with earlier versions kept. It accepts or rejects no dangerous goods "
         "and moves no container. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above "
         "or no row is sent. An id the terminal does not hold answers 404 and nothing is saved.")
    def save_dangerous_goods_check(body: DgCheck, declaration_id: str = dgd_p):
        x = decl_or_404(declaration_id)
        v = st.add_draft(x, "check_drafts", {"declaration_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "declaration_id": x["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {x['id']}. No dangerous goods were accepted or rejected "
                           "and no container was moved."}

    @reg(app, "post", "/dangerous-goods-declarations/{declaration_id}/decision", "decide_dangerous_goods_declaration",
         "Accept a dangerous goods declaration, return it or hold it (change)",
         "Record the dangerous goods officer's decision on one declaration: accept, return to shipper, or hold for a ruling. This "
         "is a change made in the name of a member of staff, not for an agent. It writes the decision on the declaration with who "
         "decided, the role, the date, the version of the saved check it rests on and the reasons. It moves no container and "
         "changes nothing else. A hold may be followed by one of the other two decisions and is then kept under "
         "earlier_decisions; an acceptance and a return are final. Refused with 404 when the declaration or the member of staff is "
         "not held. Refused with 409, and nothing changed: the person is not the dangerous goods officer (DA-1); the declaration "
         "is already accepted or returned, or a held one is held again (DA-2); the container has left the terminal; no check is "
         "saved, the version named is not saved, or its proposal is not the one the rules give at that moment (DA-3); accept while "
         "a rule SG-1 to SG-9 is not met, in disagreement or silent, whoever asks (DA-10); return or hold while every rule is met "
         "or does not apply, since there is nothing to correct and nothing to rule on (DA-10); return of a class the table does not hold "
         "before it was held for a ruling (DA-10). Refused with 422 when a return or a hold gives no reasons, when no staff id is "
         "given, a blank one included, or when the decision is not one of the three.")
    def decide_dangerous_goods_declaration(body: DgDecision, declaration_id: str = dgd_p):
        with st.lock:
            x = decl_or_404(declaration_id)
            person = dc.holder(d(), body.decided_by, DANGEROUS_GOODS_OFFICER, NOTHING)
            before = x.get("decision")
            held = bool(before) and before["decision"] == HOLD
            if not held or body.decision == HOLD:
                dc.once(x["id"], before, "decided", NOTHING)
            m = check_of(x)
            left = gone(m["container"])
            if left:
                raise dc.refused(f"{x['container']} left the terminal on {at_text(left['at'])}: there is nothing left to decide on "
                                 f"{x['id']}.", NOTHING)
            draft = dc.standing_draft(x["id"], x.get("check_drafts", []), body.draft_version, m["proposal"],
                                      "dangerous goods declaration check", NOTHING)
            open_rows = [r for r in m["rows"][1:] if r["standing"] not in ("met", "does not apply")]
            if body.decision == ACCEPT and open_rows:
                why = " ".join(f"{r['rule']} {r['standing']}: {r['sentence']}" for r in open_rows)
                raise dc.refused(f"{x['id']} is accepted only when every rule is met or does not apply (DA-10). {why}", NOTHING)
            if body.decision != ACCEPT and not open_rows:
                raise dc.refused(f"Every rule SG-1 to SG-9 is met by {x['id']} or does not apply to it: there is nothing to correct "
                                 "and nothing to rule on (DA-10).", NOTHING)
            if body.decision == RETURN and m["unknown"] and not held:
                raise dc.refused(f"The class table holds no class {join(m['unknown'])}, so {x['id']} is held for a ruling first "
                                 "(DA-10, SG-9).", NOTHING)
            if body.decision != ACCEPT:
                dc.needed(body.reasons, f"Reasons are needed to {'return' if body.decision == RETURN else 'hold'} {x['id']}.", NOTHING)
            if held:
                x.setdefault("earlier_decisions", []).append(before)
            x["decision"] = dc.signed(person, "decided", today(), decision=body.decision, draft_version=draft["version"],
                                      reasons=body.reasons, note=body.note)
            st.save()
            done = {ACCEPT: "accepted", RETURN: "returned to the shipper", HOLD: "held for a ruling"}[body.decision]
            return {"applied": True, "kind": "change", "declaration_id": x["id"], "decision": x["decision"],
                    "message": f"{x['id']} is {done} by {dc.person_text(person)}, the {person['role']}, on check version "
                               f"{draft['version']}. No container was moved."}

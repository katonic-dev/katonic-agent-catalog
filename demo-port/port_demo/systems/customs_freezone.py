"""Customs, part 3: the free zone stock of the Northgate Free Zone Bonded Warehouse (WHS-41), its count calendar and the stock
rules FZ-1 to FZ-9 (Free Zone Stock Reconciliation). Registered on the customs app by customs.build.

For a month the system works out its dates from the count calendar, each stock line's opening balance (the count before),
the movements that belong to the month, whether each home use exit names a declaration held, whether each re-export holds a
proof of export, whether each recorded loss is approved and so taken out, the expected closing balance, the difference from
the count in units and in per cent, within the tolerance or not, and a mark per line. The reconciliation is saved as a
draft. The free zone compliance officer's decision on a recorded loss is the one change here (FZ-6): the month's figures follow
it. Nothing changes a counted balance or decides any duty.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, conflict, listing, not_found, reg
from .. import seed_authority as authority
from ..seed_customs_freezone import COMPLIANCE_OFFICER, FZ7_TOLERANCE, LISTED_KINDS, MONTH_NAMES, WAREHOUSE
from ..seed_common import MONTHS
from ..seed_registry import named
from . import decisions
from .customs_shared import date_text, dec, pct_text, per_cent, within
from .terminal_shared import DraftModel, clean_proposal, flat, looked_for, measure, plural, received_only, standings_sentence

DRAFTS = {"reconciliation_drafts": "stock_reconciliations"}
MARK = Literal["reconciles", "within tolerance", "difference", "not proved", "not supported", "rules silent"]
RECONCILES = "for the free zone compliance officer, the stock reconciles"
EXPLAIN = "for the free zone compliance officer, differences to explain"
UNCOVERED = "for the free zone compliance officer, the rules do not cover a movement"
PROPOSAL = Literal["for the free zone compliance officer, the stock reconciles",
                   "for the free zone compliance officer, differences to explain",
                   "for the free zone compliance officer, the rules do not cover a movement"]
NOT_DECIDED = "Nothing was decided and no stock was changed."
ORDER = ["rules silent", "not supported", "not proved", "difference", "within tolerance", "reconciles"]


class StockRow(DraftModel):
    stock_line: str = Field(..., min_length=1, description="The stock line with its goods, for example L01 frozen fish fillets. "
                                                           "Never a hyphen.")
    movements_and_balances: str = Field(..., min_length=1, description=(
        "The opening balance, each movement with its id, the expected closing balance and the counted balance, in one line, as "
        "the system gave them. For a line with no movement, say so in plain words."))
    difference: str = Field(..., min_length=1, description="none, or the size and the direction with the per cent, for example "
                                                           "5 short, 0.50 per cent. Never with a minus sign.")
    mark: MARK = Field(..., description="One of: reconciles, within tolerance, difference, not proved, not supported, rules "
                                        "silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class StockReconciliation(DraftModel):
    rows: list[StockRow] = Field(..., min_length=1, description="One row for each stock line of WHS-41, a line with no movement "
                                                                "included.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the free zone compliance officer, the rules do not cover a movement; for the free zone "
        "compliance officer, differences to explain (a line not supported, not proved or with a difference); for the free zone "
        "compliance officer, the stock reconciles. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the free zone compliance officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class LossDecision(decisions.DecisionModel):
    decision: Literal["approve", "refuse"] = Field(..., description="approve: the loss is taken out of the expected closing "
                                                                    "balance. refuse: it is not taken out.")
    reasons: str = Field("", description="Why. Needed to refuse. May be left empty to approve.")
    decided_by: str = decisions.staff_field(authority.COMPLIANCE_OFFICER)
    note: str = decisions.note_field()


def read_month(text: str) -> str | None:
    """2026-11, 2026-11-27, November 2026, Nov 2026 or 11/2026 -> 2026-11. None when it cannot be read."""
    raw = " ".join(str(text or "").strip().replace("_", " ").split())
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}(-[0-9]{2})?", raw):
        try:
            return date.fromisoformat(raw if len(raw) == 10 else f"{raw}-01").isoformat()[:7]
        except ValueError:
            return None
    slash = re.fullmatch(r"([0-9]{1,2}) ?/ ?([0-9]{4})", raw)
    if slash:
        return f"{slash[2]}-{int(slash[1]):02d}" if 1 <= int(slash[1]) <= 12 else None
    parts = raw.lower().split()
    if len(parts) == 2 and re.fullmatch(r"[0-9]{4}", parts[1]):
        for i, (long, short) in enumerate(zip(MONTH_NAMES, MONTHS)):
            if parts[0] in (long.lower(), short.lower()):
                return f"{parts[1]}-{i + 1:02d}"
    return None


def month_words(key: str) -> str:
    y, m = key.split("-")
    return f"{MONTH_NAMES[int(m) - 1]} {y}"


def units(qty: int, unit: str) -> str:
    return f"{qty:,} {unit}" if qty != 1 else f"1 {unit.rstrip('s')}"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.port_today.isoformat()

    month_p = Path(..., description="The month: 2026-11, November 2026 or Nov 2026.")

    def calendar() -> list[dict]:
        return sorted(d().get("cu_count_calendar", {}).values(), key=lambda m: m["month"])

    def month_or_404(text: str) -> dict:
        key = read_month(text)
        if key is None:
            raise HTTPException(422, f"{text} cannot be read as a month. Write it as 2026-11 or November 2026. Nothing was "
                                     "read and nothing was saved.")
        x = d().get("cu_count_calendar", {}).get(key)
        if x is None:
            months = calendar()
            start = (d().get("cu_stock_start", {}).get("opening") or {}).get("records_start_on")
            if months and key < months[0]["month"]:
                hint = f"The warehouse's stock records start on {date_text(start)}."
            elif months:
                hint = (f"The count calendar holds {month_words(months[0]['month'])} to {month_words(months[-1]['month'])} "
                        "only.")
            else:
                hint = "The count calendar holds no month."
            raise not_found("month in the count calendar", month_words(key), hint + " Nothing else was read and nothing was saved.")
        return x

    def movement_or_404(movement_id: str) -> dict:
        x = d().get("cu_stock_movements", {}).get(movement_id.strip().upper())
        if x is None:
            raise not_found("free zone stock movement", movement_id.strip().upper(),
                            "The customs system holds no free zone stock movement with that id. Nothing else was looked up.")
        return x

    def month_of_date(iso: str) -> str | None:
        for m in calendar():
            if m["starts_on"] <= iso <= m["count_date"]:
                return m["month"]
        return None

    def count_taken(m: dict) -> bool:
        return m.get("counted_balances") is not None and m["count_date"] <= today()

    def opening_of(m: dict) -> tuple[dict, str]:
        months = calendar()
        i = next(i for i, x in enumerate(months) if x["month"] == m["month"])
        if i == 0:
            start = d().get("cu_stock_start", {}).get("opening") or {}
            return dict(start.get("balances") or {}), (f"the balances on {date_text(start.get('records_start_on'))}, the day the "
                                                       "warehouse's stock records start")
        before = months[i - 1]
        return dict(before.get("counted_balances") or {}), f"the count of {month_words(before['month'])} on " \
                                                          f"{date_text(before['count_date'])}"

    def judge(mv: dict) -> dict:
        """What the rules make of one movement: whether it is taken out, and its standing."""
        kind = mv.get("kind")
        out = {"id": mv["id"], "kind": kind, "quantity": mv.get("quantity"), "date": mv.get("date"),
               "date_written_out": date_text(mv.get("date"))}
        if kind == "into-bond":
            out.update(sign=1, standing=None, sentence=f"into-bond {mv['quantity']:,} ({mv['id']}, {date_text(mv['date'])})")
        elif kind == "ex-bond to home use":
            did = mv.get("declaration_id")
            held = bool(did) and did in d().get("cu_declarations", {})
            out.update(sign=-1, declaration_id=did, declaration_held=held, standing=None if held else "not supported",
                       sentence=(f"home use {mv['quantity']:,} ({mv['id']}, {date_text(mv['date'])}, " +
                                 (f"{did} held)" if held else
                                  (f"{did} named but not held, not supported)" if did else "no declaration named, not supported)"))))
        elif kind == "re-export":
            proof = mv.get("proof_of_export") or None
            held, what = False, "no proof of export held"
            if proof and proof.get("kind") == "issued transport document":
                s = d().get("cu_document_sets", {}).get(proof.get("document_set_id") or "", {})
                t = next((t for t in s.get("transport_documents", []) if t.get("reference") == proof.get("transport_document")),
                         None)
                held = bool(t) and t.get("status") == "issued" and bool(t.get("shipped_on_board"))
                what = (f"proof: the issued bill {t['reference']} of {proof['document_set_id']}, shipped on board "
                        f"{date_text(t['shipped_on_board'])}" if held else
                        f"the transport document named in {proof.get('document_set_id')} is not an issued bill showing the "
                        "goods shipped on board")
            elif proof and proof.get("kind") == "exit gate record":
                held = bool(proof.get("record"))
                what = f"proof: the free zone exit gate record {proof.get('record')}" if held else "no exit gate record held"
            out.update(sign=-1, proof_of_export=proof, proof_held=held, standing=None if held else "not proved",
                       sentence=f"re-export {mv['quantity']:,} ({mv['id']}, {date_text(mv['date'])}, {what}"
                                + ("" if held else ", not proved") + ")")
        elif kind == "recorded loss":
            loss = mv.get("loss") or {}
            ap = loss.get("approval")
            ok = bool(ap and ap.get("approver") and ap.get("approved_on"))
            no = loss.get("decision") if not ok else None
            state = (f"approval refused by {no['decided_by_name']} on {date_text(no['decided_on'])}" if no else "not approved")
            out.update(sign=-1 if ok else 0, approved=ok, reason=loss.get("reason"), approval=ap, standing=None,
                       sentence=(f"recorded loss {mv['quantity']:,} \"{loss.get('reason')}\" ({mv['id']}, "
                                 f"{date_text(mv['date'])}), approved by {ap['approver']} on {date_text(ap['approved_on'])}, "
                                 "taken out" if ok else
                                 f"recorded loss {mv['quantity']:,} \"{loss.get('reason')}\" ({mv['id']}, "
                                 f"{date_text(mv['date'])}), {state}, not taken out"))
            if no:
                out["refusal"] = no
        else:
            what = f", \"{mv['description']}\"" if mv.get("description") else ""
            out.update(sign=None, standing="rules silent",
                       sentence=f"{kind} {mv.get('quantity', 0):,} ({mv['id']}, {date_text(mv['date'])}{what}), a kind the "
                                "rules do not list")
        return out

    def reconcile(m: dict) -> dict:
        lines = sorted(d().get("cu_stock_lines", {}).values(), key=lambda x: x["line"])
        if not count_taken(m):
            return {"count_taken": False, "lines": [], "rows": [], "proposal": None,
                    "sentence": f"The count for {month_words(m['month'])} is due on {date_text(m['count_date'])} and is not "
                                f"taken. The month is reconciled once its count is taken on {date_text(m['count_date'])}."}
        opening, opening_from = opening_of(m)
        counted = m.get("counted_balances") or {}
        moves = [x for x in d().get("cu_stock_movements", {}).values()
                 if x.get("warehouse_id", WAREHOUSE) == WAREHOUSE and m["starts_on"] <= x.get("date", "") <= m["count_date"]]
        out_lines, rows = [], []
        for ln in lines:
            mine = sorted([judge(x) for x in moves if x.get("line") == ln["line"]], key=lambda j: (j["date"], j["id"]))
            open_ = opening.get(ln["line"])
            sums = {k: sum(j["quantity"] for j in mine if j["kind"] == k) for k in LISTED_KINDS}
            approved = sum(j["quantity"] for j in mine if j["kind"] == "recorded loss" and j.get("approved"))
            unapproved = [j for j in mine if j["kind"] == "recorded loss" and not j.get("approved")]
            silent = [j for j in mine if j["standing"] == "rules silent"]
            if silent or open_ is None:
                expected = None
            else:
                expected = open_ + sums["into-bond"] - sums["ex-bond to home use"] - sums["re-export"] - approved
            count = counted.get(ln["line"])
            if expected is None or count is None:
                diff = p = ok = None
                diff_text = "cannot be told"
            else:
                diff = count - expected
                p = per_cent(diff, expected) if expected else None
                ok = within(diff, expected, FZ7_TOLERANCE) if expected else diff == 0
                diff_text = "none" if diff == 0 else f"{abs(diff):,} {'short' if diff < 0 else 'over'}, {pct_text(p)}"
            flags = {j["standing"] for j in mine if j["standing"]}
            if diff is not None and diff != 0:
                flags.add("within tolerance" if ok else "difference")
            standing = next((s for s in ORDER if s in flags), "reconciles")
            parts = [f"Opening {open_:,}" if open_ is not None else "Opening cannot be told"]
            parts += [j["sentence"] for j in mine] or ["no movement in the month"]
            parts.append(f"expected closing {expected:,}" if expected is not None else
                         "expected closing balance cannot be told: the rules are silent on a movement")
            parts.append(f"counted {count:,}" if count is not None else "counted cannot be told")
            text = "; ".join(parts) + "."
            if diff is not None:
                if diff == 0:
                    text += " Difference none."
                else:
                    on_limit = ok and dec(abs(diff)) * 100 == dec(expected) * dec(FZ7_TOLERANCE)
                    text += (f" Difference {abs(diff):,} {'short' if diff < 0 else 'over'}, {pct_text(p)} of the expected "
                             "closing balance, " + ("within the tolerance of 0.5 per cent on the limit." if on_limit else
                                                    "within the tolerance of 0.5 per cent." if ok else
                                                    f"a {'shortage' if diff < 0 else 'surplus'} to explain."))
            if unapproved:
                text += " " + " ".join(f"{j['id']}, a recorded loss of {j['quantity']:,} \"{j['reason']}\", is not approved "
                                       "and is not taken out." + (f" {j['refusal']['decided_by_name']} refused it on "
                                                                  f"{date_text(j['refusal']['decided_on'])}."
                                                                  if j.get("refusal") else "") for j in unapproved)
            if any(j["standing"] == "not proved" for j in mine):
                text += " Whether duty is due is the officer's."
            line_out = {"line": ln["line"], "depositor": named(d(), ln.get("depositor_id")), "goods": ln.get("goods"),
                        "unit": ln.get("unit"), "opening_balance": open_, "movements": mine,
                        "into_bond": sums["into-bond"], "ex_bond_to_home_use": sums["ex-bond to home use"],
                        "re_export": sums["re-export"], "approved_losses": approved,
                        "unapproved_losses": [j["id"] for j in unapproved], "movements_of_kinds_not_listed":
                            [j["id"] for j in silent], "expected_closing_balance": expected, "counted_balance": count,
                        "difference_counted_less_expected": diff, "difference_per_cent": p, "within_tolerance": ok,
                        "difference_written_out": diff_text, "standing": standing}
            out_lines.append(line_out)
            rows.append(measure("FZ-8" if standing == "rules silent" else "FZ-4" if standing == "not supported" else
                                "FZ-5" if standing == "not proved" else "FZ-7" if standing in ("difference", "within tolerance")
                                else "FZ-3", standing, text, "the stock movements and the count",
                                item=f"{ln['line']} {ln.get('goods')}", difference=diff_text))
        standings = {r["standing"] for r in rows}
        proposal = (UNCOVERED if "rules silent" in standings else
                    EXPLAIN if standings & {"not supported", "not proved", "difference"} else RECONCILES)
        return {"count_taken": True, "lines": out_lines, "rows": rows, "proposal": proposal,
                "opening_from": opening_from, "sentence": None}

    def whole(m: dict) -> dict:
        r = reconcile(m)
        return {"id": m["month"], **received_only(m, DRAFTS), "added_by_the_operator": {
            "warehouse": named(d(), WAREHOUSE),
            "month_written_out": month_words(m["month"]),
            "starts_on_written_out": date_text(m["starts_on"]),
            "count_date_written_out": date_text(m["count_date"]),
            "count_taken": r["count_taken"],
            "count_not_taken_sentence": r["sentence"],
            "opening_balances_from": r.get("opening_from"),
            "lines": r["lines"],
            "rule_measures": r["rows"],
            "standings_sentence": standings_sentence(r["rows"]) if r["rows"] else None,
            "proposal_the_rules_give": r["proposal"],
            "note": "The reconciliation adjusts no stock, approves no loss and decides no duty. The free zone compliance officer, "
                    f"{COMPLIANCE_OFFICER}, decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/free-zone/rules", "get_stock_rules", "Get the free zone stock rules, stock lines and count calendar",
         "Read the stock rules FZ-1 to FZ-9, each with its id and text; the stock lines of the Northgate Free Zone Bonded "
         "Warehouse (WHS-41), each with its depositor, goods and unit; the count calendar, each month with the day it starts, "
         "its count date and whether its count is taken; the day the stock records start; the four kinds of movement the rules "
         "list; and the tolerance (FZ-7: 0.5 per cent of the expected closing balance, exactly 0.5 per cent within it). It "
         "reads only.")
    def get_stock_rules():
        start = (d().get("cu_stock_start", {}).get("opening") or {}).get("records_start_on")
        return listing(list(d().get("cu_stock_rules", {}).values()),
                       stock_lines=[{**x, "depositor": named(d(), x.get("depositor_id"))}
                                    for x in sorted(d().get("cu_stock_lines", {}).values(), key=lambda x: x["line"])],
                       count_calendar=[{"month": m["month"], "month_written_out": month_words(m["month"]),
                                        "starts_on": m["starts_on"], "count_date": m["count_date"],
                                        "count_date_written_out": date_text(m["count_date"]), "count_taken": count_taken(m)}
                                       for m in calendar()],
                       records_start_on=start, records_start_on_written_out=date_text(start),
                       kinds_the_rules_list=LISTED_KINDS,
                       tolerance=f"FZ-7: {FZ7_TOLERANCE} per cent of the expected closing balance; exactly on it is within")

    @reg(app, "get", "/free-zone/movements", "list_stock_movements", "List the free zone stock movements",
         "List the free zone stock movements as held: id, warehouse_id, line (L01 to L06), kind (into-bond, ex-bond to home "
         "use, re-export, recorded loss, or another kind as written), quantity, date, declaration_id (for a home use exit), "
         "proof_of_export (for a re-export: an issued transport document in a document set, or the free zone exit gate "
         "record), loss (its reason, its approval with the approver's name and date, or none, and its decision once "
         "decide_stock_loss has made one) and description. Filters, all "
         "optional: a line, a kind and a month (2026-11 or November 2026: the movements from the day after the count before to "
         "the month's count date). A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_stock_movements(line: str | None = Query(None, description="A stock line, for example L02."),
                             kind: str | None = Query(None, description="A kind, for example re-export."),
                             month: str | None = Query(None, description="A month, for example 2026-11 or November 2026.")):
        m = month_or_404(month) if month else None
        items = [x for x in sorted(d().get("cu_stock_movements", {}).values(), key=lambda x: x["id"])
                 if (not line or x.get("line") == line.strip().upper())
                 and (not kind or flat(x.get("kind")) == flat(kind))
                 and (not m or m["starts_on"] <= x.get("date", "") <= m["count_date"])]
        what = looked_for(set(), line=line, kind=kind, month=month_words(m["month"]) if m else None)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'movement')}." if items else
                                        f"Looked for: {what}. The customs system holds no free zone movement that matches."))

    @reg(app, "get", "/free-zone/movements/{movement_id}", "get_stock_movement", "Get one free zone stock movement",
         "Read one free zone stock movement as held, with the fields the list gives. Under added_by_the_operator: the stock "
         "line with its depositor, goods and unit; the month of the count calendar it belongs to (a movement after a count "
         "date belongs to the next month); and what the rules make of it: for a home use exit whether its declaration is held "
         "(not supported when it is not), for a re-export whether a proof of export is held (not proved when it is not), for a "
         "recorded loss whether it is approved and so taken out, or refused, and for a kind the rules do not list that the "
         "rules are silent. An id the customs system does not hold answers 404 with the id written out. It reads only.")
    def get_stock_movement(movement_id: str = Path(..., description="The movement's id, for example FZM-6304.")):
        x = movement_or_404(movement_id)
        ln = d().get("cu_stock_lines", {}).get(x.get("line"), {})
        key = month_of_date(x.get("date", ""))
        j = judge(x)
        return {**x, "added_by_the_operator": {
            "stock_line": {**ln, "depositor": named(d(), ln.get("depositor_id"))} if ln else None,
            "month": key, "month_written_out": month_words(key) if key else None,
            "date_written_out": date_text(x.get("date")),
            "taken_out": None if j.get("sign") is None else j["sign"] != 0,
            "standing": j["standing"] or "as the rules list it",
            "sentence": j["sentence"][0].upper() + j["sentence"][1:] + "."}}

    @reg(app, "post", "/free-zone/movements/{movement_id}/loss-decision", "decide_stock_loss",
         "Approve or refuse a recorded loss in the free zone (change)",
         "Record the free zone compliance officer's decision on one recorded loss (FZ-6). It rests on the movement, not on a "
         "saved draft. approve writes the approval on the loss, with the approver's name, role and staff id and the date: the "
         "loss is then taken out of the expected closing balance of its month, and the next read of that month follows. refuse "
         "keeps the refusal with its reasons: the loss is not taken out and stays named on its line. A reconciliation saved "
         "before keeps its rows. Refused with 404 when the movement or the member of staff is not held. Refused with 409 when the "
         "person is not the free zone compliance officer (DA-1); when the movement is not a recorded loss (FZ-6); and when the "
         "loss is approved or refused already (DA-2). Refused with 422 when the decision is another word, when a refusal comes "
         "without reasons, or when decided_by is missing or blank. A refusal of the call changes nothing. It changes no quantity "
         "and no counted balance, and decides no duty.")
    def decide_stock_loss(body: LossDecision,
                          movement_id: str = Path(..., description="The movement's id, for example FZM-6309.")):
        with st.lock:
            x = d().get("cu_stock_movements", {}).get(movement_id.strip().upper())
            if x is None:
                raise not_found("free zone stock movement", movement_id.strip().upper(),
                                f"The customs system holds no free zone stock movement with that id. {NOT_DECIDED}")
            mid = x["id"]
            person = decisions.holder(d(), body.decided_by, authority.COMPLIANCE_OFFICER, NOT_DECIDED)
            if x.get("kind") != "recorded loss":
                raise decisions.refused(f"{mid} is recorded as {x.get('kind')}, not as a recorded loss: there is no loss to decide "
                                        "(FZ-6).", NOT_DECIDED)
            loss = x.get("loss") or {}
            decisions.once(mid, loss.get("decision"), "decided", NOT_DECIDED)
            ap = loss.get("approval")
            if ap:
                raise decisions.refused(f"{mid} is already approved, by {ap.get('approver')} on {date_text(ap.get('approved_on'))} "
                                        "(DA-2).", NOT_DECIDED)
            if body.decision == "refuse":
                decisions.needed(body.reasons, f"Reasons are needed to refuse the loss {mid}.", NOT_DECIDED)
            entry = decisions.signed(person, "decided", today(), decision=body.decision, reasons=body.reasons, note=body.note)
            loss["decision"] = entry
            if body.decision == "approve":
                loss["approval"] = {"approver": person["name"], "role": person["role"], "staff_id": person["id"],
                                    "approved_on": today()}
            x["loss"] = loss
            st.save()
        ln = d().get("cu_stock_lines", {}).get(x.get("line"), {})
        key = month_of_date(x.get("date", ""))
        what = f"The loss of {units(x['quantity'], ln.get('unit', 'units'))} on {x.get('line')} ({mid})"
        done = ("approved" if body.decision == "approve" else "refused")
        then = ("is taken out of" if body.decision == "approve" else "is not taken out of")
        return {"applied": True, "kind": "change", "movement_id": mid, "loss": loss,
                "message": f"{what} is {done} by {decisions.person_text(person)} on {date_text(today())}. It {then} the expected "
                           f"closing balance{f' of {month_words(key)}' if key else ''}. No counted balance was changed."}

    @reg(app, "get", "/free-zone/reconciliations/{month}", "get_stock_reconciliation",
         "Get one month of the free zone stock with every line worked out",
         "Read one month of the Northgate Free Zone Bonded Warehouse (WHS-41) whole, in one call. First the month as the count "
         "calendar holds it: the day it starts (the day after the count before), its count date, and the counted balance of "
         "each line once the count is taken. Then, under added_by_the_operator: whether the count is taken, and where it is "
         "not, the sentence that the month is reconciled once its count is taken on its count date (and nothing else); where "
         "the opening balances come from; one entry per stock line, a line with no movement included, each with its "
         "depositor, goods and unit, the opening balance, each movement of the month with its id, kind, quantity and date, "
         "the declaration of each home use exit held or not, the proof of export of each re-export held or not, each recorded "
         "loss with its reason and approval and whether it is taken out (only an approved loss is), the expected closing "
         "balance (opening plus into-bond less home use less re-export less approved losses; cannot be told where a movement "
         "is of a kind the rules do not list), the counted balance, the difference (counted less expected), the difference in "
         "per cent of the expected closing balance to two decimals, within the 0.5 per cent tolerance or not (exactly 0.5 per "
         "cent within it), and the difference written out (none, 5 short, 3 over, never with a minus sign); rule_measures, one "
         "row per line, each with the line as item, a standing in the words of the marks (reconciles, within tolerance, "
         "difference, not proved, not supported, rules silent: the first that applies), a sentence and the difference written "
         "out; proposal_the_rules_give. A month the count calendar does not hold answers 404 with the month written out and the "
         "day the stock records start. It adjusts no stock and approves no loss.")
    def get_stock_reconciliation(month: str = month_p):
        return whole(month_or_404(month))

    @reg(app, "get", "/free-zone/reconciliations/{month}/saved", "list_stock_reconciliations",
         "List the stock reconciliations saved for a month",
         "Read every reconciliation saved for one month, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal and its summary. A saved reconciliation adjusts no stock. With none saved the list is empty and a "
         "sentence says so. A month the count calendar does not hold answers 404 with the month written out.")
    def list_stock_reconciliations(month: str = month_p):
        m = month_or_404(month)
        items = m.get("reconciliation_drafts", [])
        return listing(items, month=m["month"], sentence=(
            f"{plural(len(items), 'reconciliation')} saved for {month_words(m['month'])}." if items else
            f"No reconciliation is saved for {month_words(m['month'])}."))

    @reg(app, "post", "/free-zone/reconciliations/{month}", "save_stock_reconciliation",
         "Save a free zone stock reconciliation for the free zone compliance officer (draft)",
         "Save the reconciliation of one month: one row per stock line, each with the stock line, the movements and balances, "
         "the difference (none, or the size and direction with the per cent) and a mark (reconciles, within tolerance, "
         "difference, not proved, not supported, rules silent), then the proposal (for the free zone compliance officer, the "
         "stock reconciles; for the free zone compliance officer, differences to explain; for the free zone compliance "
         "officer, the rules do not cover a movement) and an optional summary. This is a draft: stored with who wrote it, a "
         "time and a version number, earlier versions kept. It adjusts no stock, approves no loss and decides no duty. Refused "
         "with 409, and nothing saved, when the month's count is not taken; refused with 422, and nothing saved, when a mark or "
         "the proposal is not one of the words above or no row is sent. A month the count calendar does not hold answers 404 "
         "and nothing is saved.")
    def save_stock_reconciliation(body: StockReconciliation, month: str = month_p):
        m = month_or_404(month)
        if not count_taken(m):
            raise conflict(f"The count for {month_words(m['month'])} is not taken: it is due on {date_text(m['count_date'])}. "
                           "The month is reconciled once its count is taken. Nothing was saved.")
        v = st.add_draft(m, "reconciliation_drafts", {"month": m["month"], "rows": [r.model_dump() for r in body.rows],
                                                      "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "month": m["month"], "draft": v,
                "message": f"Reconciliation version {v['version']} is saved for {month_words(m['month'])}. No stock was "
                           "changed and no loss approved."}

"""Terminal, part 4: customer contracts, terminal closures, demurrage and detention disputes (Demurrage and Detention Review)
with the charge rules DD-1 to DD-9, and the two changes, the reply sent and the invoice corrected, registered on the terminal
app.

For each container and each charge of a case the system works out the days counted, each day not counted with its reason,
the free days used, the chargeable days and the charge by band, the difference from the invoice and from the claim, the
figures by each gate record where the two give different times, and both ways where the contract says nothing on public
holidays. The review and the reply are saved as a draft. One change records that the named commercial manager approved and
sent the reply; it changes no charge. The other corrects an invoice to the system's figure after the reply (DA-14).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from itertools import product
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..seed_authority import CREDIT_LIMITS
from ..seed_common import MERIDIA_HOLIDAYS, long_date, usd
from ..seed_registry import named, read_container_number
from ..seed_terminal_dnd import DEMURRAGE_TARIFF, DETENTION_TARIFF, contract_of
from ..store import now_iso
from . import decisions as dc
from .terminal_shared import DraftModel, at_text, clean_proposal, flat, join, looked_for, measure, plural, received_only, standings_sentence, visible, writable

DRAFTS = {"review_drafts": "dispute_reviews"}
MARK = Literal["as invoiced", "differs from the invoice", "not counted", "claim matches", "claim does not match", "disagree",
               "rules silent"]
AS_INVOICED = "for the commercial manager to approve, the charge stands as invoiced"
LOWER = "for the commercial manager to approve, the charge is lower than invoiced"
DISAGREE, SILENT = "for the commercial manager, the records disagree", "for the commercial manager, the rules do not cover it"
PROPOSAL = Literal["for the commercial manager to approve, the charge stands as invoiced",
                   "for the commercial manager to approve, the charge is lower than invoiced",
                   "for the commercial manager, the records disagree", "for the commercial manager, the rules do not cover it"]
NOT_CORRECTED = "The invoice was not corrected."
NO_DRAFT = "No draft reply is saved for this case. Nothing was sent."


class DisputeRow(DraftModel):
    item: str = Field(..., min_length=1, description=(
        "The item: a container and its charge (ILVU 410201 1 demurrage), a hold or a closure, the invoice, or the customer's "
        "claim. Never a hyphen."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the days, dates and amounts as the system gave them. Where nothing was found, "
        "say so in plain words."))
    rule: str = Field("-", description="The charge rule, DD-1 to DD-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: as invoiced, differs from the invoice, not counted, claim matches, claim does not "
                                        "match, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DisputeReview(DraftModel):
    rows: list[DisputeRow] = Field(..., min_length=1, description="One row for each container and charge, each day or period not "
                                                                  "counted, the invoice and the customer's claim.")
    reply_text: str = Field(..., min_length=1, description=(
        "The reply to the customer, as the agent wrote it under the heading The reply: the system's figures and the rule behind "
        "each difference. It promises no waiver, credit or new invoice."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the commercial manager, the rules do not cover it (a rule is silent); for the commercial "
        "manager, the records disagree; for the commercial manager to approve, the charge is lower than invoiced; for the "
        "commercial manager to approve, the charge stands as invoiced. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the commercial manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class SendReply(ForgivingModel):
    sent_by: str = Field(..., min_length=1, description="The name of the commercial manager who approved the reply and sends it "
                                                        "in their name. Required.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved draft to send. Leave empty for the latest "
                                                              "saved version.")
    approval_note: str = Field("", description="The commercial manager's note from the approval. May be left empty.")

    @field_validator("*")
    @classmethod
    def _can_be_written(cls, value):
        return writable(value)

    @field_validator("sent_by")
    @classmethod
    def _a_name(cls, value):
        if not any(c.isalpha() for c in visible(value)):
            raise ValueError("a name is needed: the commercial manager who sends the reply")
        return str(value).strip()


class CorrectInvoice(dc.DecisionModel):
    reason: str = Field(..., min_length=1, description="Why the invoice is corrected, for example the days under the terminal hold "
                                                       "that were billed. Needed.")
    corrected_by: str = dc.staff_field(f"commercial officer, for a credit up to {usd(CREDIT_LIMITS['commercial officer'])}, or "
                                       "commercial manager, for any amount")
    draft_version: int | None = dc.version_field()
    note: str = dc.note_field()


def days_from(first: str, last: str) -> list[str]:
    a, b = date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    return [(a + timedelta(days=i)).isoformat() for i in range((b - a).days + 1)]


def next_day(iso: str) -> str:
    return (date.fromisoformat(iso[:10]) + timedelta(days=1)).isoformat()


def span_text(days: list[str]) -> str:
    """Days written out, consecutive runs joined: '12 Nov 2026 to 21 Nov 2026', '11 Nov 2026, 22 Nov 2026'."""
    if not days:
        return "none"
    runs, start, prev = [], days[0], days[0]
    for x in days[1:]:
        if x == next_day(prev):
            prev = x
            continue
        runs.append((start, prev))
        start = prev = x
    runs.append((start, prev))
    return ", ".join(long_date(a) if a == b else f"{long_date(a)} to {long_date(b)}" for a, b in runs)


def holiday_of(iso: str) -> str | None:
    day = date.fromisoformat(iso[:10])
    return MERIDIA_HOLIDAYS.get((day.month, day.day))


def priced(chargeable: int, bands: list[tuple[int, int]]) -> list[dict]:
    out = []
    for i, (first, price) in enumerate(bands):
        last = bands[i + 1][0] - 1 if i + 1 < len(bands) else None
        n = max(0, (min(chargeable, last) if last else chargeable) - first + 1)
        if n:
            out.append({"band": f"days {first} to {last}" if last else f"day {first} and after", "days": n, "price": price,
                        "amount": float(n * price)})
    return out


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.port_today.isoformat()

    dnd_p = Path(..., description="The dispute case's id, for example DND-5301.")

    def case_or_404(case_id: str) -> dict:
        x = d().get("tm_dispute_cases", {}).get(case_id.strip().upper())
        if x is None:
            raise not_found("demurrage and detention case", case_id.strip().upper(),
                            "The terminal holds no demurrage and detention case with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return x

    # ------------------------------------------------------------ the count
    def count(charge: str, box: dict, first: str, last: str, contract: dict, holidays_counted: bool) -> dict:
        """One charge on one container, under one reading of the gate record and of the holidays."""
        days = days_from(first, last) if last >= first else []
        reasons: dict = {d_: [] for d_ in days}
        if charge == "demurrage":
            for c in d().get("tm_closures", {}).values():
                for d_ in days_from(c["from"], c["to"]):
                    if d_ in reasons:
                        reasons[d_].append(f"the terminal closure {c['id']} ({c['reason']})")
            for h in box.get("holds", []):
                end = h.get("lifted_at") or f"{last}T23:59"
                for d_ in days_from(h["placed_at"], end):
                    if d_ in reasons:
                        reasons[d_].append(f"the {h['kind']} ({h['for']})")
        if not holidays_counted:
            for d_ in days:
                if holiday_of(d_):
                    reasons[d_].append(f"{holiday_of(d_)}, a public holiday not counted")
        left = [d_ for d_ in days if not reasons[d_]]
        free_n = contract[f"{charge}_free_days"]
        free, chargeable = left[:free_n], left[free_n:]
        tariff = (DEMURRAGE_TARIFF if charge == "demurrage" else DETENTION_TARIFF)[box["size"]]
        bands = priced(len(chargeable), tariff)
        amount = float(sum(b["amount"] for b in bands))
        twice = [d_ for d_ in days if len(reasons[d_]) > 1]
        end_of_week = [d_ for d_ in days if date.fromisoformat(d_).weekday() >= 5 and not reasons[d_]]
        not_counted = [d_ for d_ in days if reasons[d_]]
        sentence = (f"{plural(len(days), 'day')} counted, {span_text(days)}; "
                    + (f"{plural(len(not_counted), 'day')} not counted ({span_text(not_counted)})" if not_counted else
                       "none not counted") + f"; {plural(len(free), 'free day')} used ("
                    + span_text(free) + f"); {plural(len(chargeable), 'chargeable day')}"
                    + (f" ({span_text(chargeable)})" if chargeable else "") + f", {usd(amount)}"
                    + (" (" + ", ".join(f"{b['days']} at {usd(b['price'])}" for b in bands) + ")" if len(bands) > 1 else "") + ".")
        return {"charge": charge, "container": box["id"], "size": box["size"], "first_day": first, "last_day": last,
                "days_counted": len(days), "days_counted_written_out": span_text(days),
                "days_not_counted": [{"day": d_, "day_written_out": long_date(d_), "reasons": reasons[d_]} for d_ in not_counted],
                "days_taken_out_once_for_two_reasons": [long_date(x) for x in twice],
                "days_left": len(left), "free_days": len(free), "free_days_written_out": span_text(free),
                "chargeable_days": len(chargeable), "chargeable_days_written_out": span_text(chargeable),
                "days_at_the_end_of_the_week_counted": [long_date(x) for x in end_of_week],
                "charge_by_band": bands, "amount": amount, "sentence": sentence}

    def gate_records(box: dict) -> list[dict]:
        return [e for e in box.get("events", []) if e.get("event") == "gate out"]

    def case_of(x: dict) -> dict:
        contract = contract_of(d(), x.get("customer_id")) or {}
        boxes = [d().get("tm_containers", {}).get(c) for c in x["containers"]]
        boxes = [b for b in boxes if b]
        charges = [c for c in ("demurrage", "detention") if c in x.get("charge", "")]
        # the readings: each gate record where they differ, and each way on holidays where the contract is silent
        gate_split = any(len({e["at"] for e in gate_records(b)}) > 1 for b in boxes)
        silent = contract.get("public_holidays") is None
        gate_ways = ["gate transaction record", "gate camera record"] if gate_split else [None]
        holiday_ways = [True, False] if silent else [contract.get("public_holidays") == "counted"]
        readings = []
        for gate, hol in product(gate_ways, holiday_ways):
            lines = []
            for b in boxes:
                outs = gate_records(b)
                out = next((e for e in outs if e.get("record") == gate), outs[0] if outs else None)
                discharged = next((e for e in b.get("events", []) if e.get("event") == "discharged"), None)
                empty = next((e for e in b.get("events", []) if e.get("event") == "empty returned"), None)
                for ch in charges:
                    if ch == "demurrage" and discharged:
                        last = out["at"][:10] if out else today()
                        lines.append(count(ch, b, next_day(discharged["at"]), last, contract, hol))
                    elif ch == "detention" and out and empty:
                        lines.append(count(ch, b, next_day(out["at"]), empty["at"][:10], contract, hol))
            readings.append({"gate_record": gate, "public_holidays_counted": hol, "lines": lines,
                             "total": float(sum(line["amount"] for line in lines))})
        # silence on holidays matters only when a day is taken out for a holiday and for nothing else
        silent_matters = silent and any(
            len(x_["reasons"]) == 1 and "public holiday" in x_["reasons"][0]
            for r in readings if not r["public_holidays_counted"] for ln in r["lines"] for x_ in ln["days_not_counted"])
        if silent and not silent_matters:
            readings = [r for r in readings if r["public_holidays_counted"]]
        for r in readings:
            label = [f"by the {r['gate_record']}"] if r["gate_record"] else []
            if silent_matters:
                label.append("with the public holidays counted" if r["public_holidays_counted"] else
                             "with the public holidays not counted")
            r["reading"] = "; ".join(label) or "as the records stand"
        invoice, claim = x.get("invoice") or {}, x.get("claim") or {}
        for r in readings:
            r["difference_from_the_invoice"] = round(invoice.get("total", 0.0) - r["total"], 2)
            r["difference_from_the_claim"] = round(r["total"] - claim.get("amount", 0.0), 2)
            r["total_written_out"] = usd(r["total"])
        rows: list[dict] = []
        many = len(readings) > 1
        split_mark = "rules silent" if silent_matters else "disagree"
        # each container and charge
        keys = [(ln["container"], ln["charge"]) for ln in readings[0]["lines"]]
        for cont, ch in keys:
            inv_line = next((ln for ln in invoice.get("lines", []) if ln["container"] == cont and ln["charge"] == ch), None)
            per = [(r, next(ln for ln in r["lines"] if ln["container"] == cont and ln["charge"] == ch)) for r in readings]
            box = next(b for b in boxes if b["id"] == cont)
            disc = next((e for e in box.get("events", []) if e.get("event") == "discharged"), None)
            lead = ""
            if ch == "demurrage" and disc:
                lead = (f"Discharged from {disc.get('call_id')} on {at_text(disc['at'])}; free time starts the day after, "
                        f"{long_date(next_day(disc['at']))}, whatever the hour of discharge. ")
            inv_text = (f" The invoice {invoice.get('number')} gave {plural(inv_line['chargeable_days'], 'chargeable day')}, "
                        f"{usd(inv_line['amount'])}." if inv_line else " The invoice holds no line for it.")
            if many:
                text = lead + " ".join(f"{r['reading'].capitalize()}: {ln['sentence']}" for r, ln in per) + inv_text
                rows.append(measure("DD-8" if not silent_matters else "DD-5", split_mark, text, "the gate records and the contract",
                                    item=f"{cont} {ch}", by_reading=[{"reading": r["reading"], **ln} for r, ln in per]))
            else:
                ln = per[0][1]
                same = inv_line and inv_line["amount"] == ln["amount"]
                diff = (inv_line["amount"] - ln["amount"]) if inv_line else None
                tail = "" if same or diff is None else f" {usd(abs(diff))} {'more' if diff > 0 else 'less'} on the invoice than the system's figure."
                rows.append(measure("DD-1" if ch == "demurrage" else "DD-2", "as invoiced" if same else "differs from the invoice",
                                    lead + ln["sentence"] + inv_text + tail, "the container's events and the contract",
                                    item=f"{cont} {ch}", counted=ln))
        # each hold, closure and holiday not counted (by the first reading; holds and closures do not change between readings)
        seen = set()
        for r in readings[:1]:
            for ln in r["lines"]:
                box = next(b for b in boxes if b["id"] == ln["container"])
                for h in box.get("holds", []):
                    under = [x_["day"] for x_ in ln["days_not_counted"] if any(h["for"] in s for s in x_["reasons"])]
                    if not under or (box["id"], h["for"]) in seen:
                        continue
                    seen.add((box["id"], h["for"]))
                    check = h.get("check_record")
                    check_text = (f" The check record says done on {at_text(check['done_at'])}, {check['finding']}; the hold "
                                  f"record gives the hold lifted on {at_text(h['lifted_at'])}." if check else "")
                    rows.append(measure("DD-4", "not counted", f"The {h['kind']} ({h['for']}) on {box['id']}, placed on "
                                                               f"{at_text(h['placed_at'])} and lifted on "
                                                               f"{at_text(h['lifted_at']) if h.get('lifted_at') else 'no date'}: "
                                                               f"{plural(len(under), 'day')} not counted, {span_text(under)}."
                                                               f"{check_text}", "the hold record",
                                        item=f"{box['id']} {h['kind']}", days=len(under)))
                for c in d().get("tm_closures", {}).values():
                    hit = [x_ for x_ in ln["days_not_counted"] if any(c["id"] in s for s in x_["reasons"])]
                    if not hit or (box["id"], c["id"]) in seen:
                        continue
                    seen.add((box["id"], c["id"]))
                    inside = [x_ for x_ in hit if len(x_["reasons"]) > 1]
                    extra = (f" It falls inside the hold and is taken out once." if inside else "")
                    rows.append(measure("DD-4", "not counted", f"The terminal closed on {long_date(c['from'])} from "
                                                               f"{c['from'][11:16]} to {c['to'][11:16]} ({c['reason']}), by the "
                                                               f"closure record {c['id']}: {span_text([x_['day'] for x_ in hit])} not "
                                                               f"counted.{extra}", "the closure record",
                                        item=f"terminal closure {c['id']}", days=len(hit)))
                hol = [x_ for x_ in ln["days_not_counted"] if any("public holiday" in s for s in x_["reasons"])]
                if hol and not silent_matters and (box["id"], "holiday") not in seen:
                    seen.add((box["id"], "holiday"))
                    rows.append(measure("DD-5", "not counted", f"{span_text([x_['day'] for x_ in hol])}, "
                                                               f"{holiday_of(hol[0]['day'])}, not counted on {box['id']}: the "
                                                               "contract does not count public holidays.", "the contract",
                                        item=f"{box['id']} public holiday", days=len(hol)))
        if silent_matters:
            hol_days = sorted({x_["day"] for r in readings if not r["public_holidays_counted"] for ln in r["lines"]
                               for x_ in ln["days_not_counted"] if any("public holiday" in s for s in x_["reasons"])})
            rows.append(measure("DD-5", "rules silent", f"The contract says nothing about public holidays, and "
                                                        f"{span_text(hol_days)} ({join(sorted({holiday_of(h) for h in hol_days}))}) "
                                                        "falls in the days: the rules are silent, and the system gives the "
                                                        "figures both ways. Neither is chosen.", "the contract",
                                item="public holidays"))
        # the invoice and the claim
        inv_total, claimed = invoice.get("total", 0.0), claim.get("amount", 0.0)
        above = not many and readings[0]["total"] > inv_total
        if above:
            rows.append(measure("DD-9", "rules silent", f"The system's figure, {usd(readings[0]['total'])}, is above the invoice "
                                                        f"{invoice.get('number')}, {usd(inv_total)}, by "
                                                        f"{usd(readings[0]['total'] - inv_total)}. The charge rules say nothing "
                                                        "about an invoice that asks less than the system's figure: what follows is "
                                                        "the commercial manager's.", "the charge rules",
                                item="a figure above the invoice"))
        if many:
            text = "; ".join(f"{r['reading']}, {usd(r['total'])}" for r in readings)
            rows.append(measure("DD-8" if not silent_matters else "DD-5", split_mark,
                                f"The invoice {invoice.get('number')} asks {usd(inv_total)}. The system's figures: {text}. "
                                + " ".join(f"The invoice matches the figure {r['reading']}." for r in readings if r["total"] == inv_total),
                                "the invoice", item="the invoice"))
            matched = [r["reading"] for r in readings if r["total"] == claimed]
            rows.append(measure("DD-8" if not silent_matters else "DD-5", split_mark,
                                f"The customer says: \"{claim.get('words')}\" The claim asks {usd(claimed)}" +
                                (f", the figure {join(matched)}." if matched else ", which matches none of the system's figures."),
                                "the customer's claim", item="the customer's claim"))
        else:
            r = readings[0]
            diff = r["difference_from_the_invoice"]
            rows.append(measure("DD-3", "as invoiced" if diff == 0 else "differs from the invoice",
                                f"The invoice {invoice.get('number')} asks {usd(inv_total)}; the system's figure is {usd(r['total'])}"
                                + ("." if diff == 0 else f": {usd(abs(diff))} {'more' if diff > 0 else 'less'} on the invoice."),
                                "the invoice", item="the invoice"))
            ends = list(dict.fromkeys(x_ for ln in r["lines"] for x_ in ln["days_at_the_end_of_the_week_counted"]))
            week = (f" {join(ends)} fall at the end of the week and count: the days run on calendar days (DD-1, DD-2)." if ends else "")
            if r["total"] == claimed:
                rows.append(measure("DD-3", "claim matches", f"The customer says: \"{claim.get('words')}\" The claim asks "
                                                             f"{usd(claimed)}, the system's figure.", "the customer's claim",
                                    item="the customer's claim"))
            else:
                rows.append(measure("DD-3", "claim does not match", f"The customer says: \"{claim.get('words')}\" The claim asks "
                                                                    f"{usd(claimed)}; the system's figure is {usd(r['total'])}, "
                                                                    f"{usd(abs(r['total'] - claimed))} "
                                                                    f"{'more' if r['total'] > claimed else 'less'}.{week}",
                                    "the customer's claim", item="the customer's claim"))
        if silent_matters or above:
            proposal = SILENT
        elif many:
            proposal = DISAGREE
        elif readings[0]["total"] < inv_total:
            proposal = LOWER
        else:
            proposal = AS_INVOICED
        return {"rows": rows, "readings": readings, "contract": contract, "boxes": boxes, "proposal": proposal,
                "silent": silent_matters, "gate_split": gate_split}

    def whole(x: dict) -> dict:
        m = case_of(x)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        closures = list(d().get("tm_closures", {}).values())
        return {**received_only(x, DRAFTS), "added_by_the_operator": {
            "customer": named(d(), x.get("customer_id")),
            "contract": m["contract"] or None,
            "contract_on_public_holidays": (m["contract"].get("public_holidays") or "says nothing") if m["contract"] else "no contract held",
            "containers": [{**b, "events_written_out": [{**e, "at_written_out": at_text(e["at"])} for e in b.get("events", [])]}
                           for b in m["boxes"]],
            "terminal_closures": [{**c, "written_out": f"{long_date(c['from'])} {c['from'][11:16]} to {c['to'][11:16]}"}
                                  for c in closures],
            "invoice_total_written_out": usd((x.get("invoice") or {}).get("total", 0.0)),
            "claim_written_out": usd((x.get("claim") or {}).get("amount", 0.0)),
            "readings": m["readings"],
            "gate_records_differ": m["gate_split"],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every day of this case.",
            "proposal_the_rules_give": m["proposal"],
            "note": "This read sends nothing and waives, credits or changes no charge. The commercial manager approves and sends "
                    "the reply.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/charge-rules", "get_charge_rules", "Get the demurrage and detention charge rules and the tariff",
         "Read the charge rules DD-1 to DD-9, each with its id and text, the demurrage tariff (per chargeable day, by the day's "
         "number: days 1 to 5, 6 to 10, 11 and after; 20 ft USD 40, 75, 120; 40 ft USD 80, 150, 240), the detention tariff "
         "(days 1 to 5, 6 and after; 20 ft USD 25, 50; 40 ft USD 50, 100), the terminal closures and the public holidays of "
         "Meridia. It reads only.")
    def get_charge_rules():
        return listing(list(d().get("tm_charge_rules", {}).values()),
                       demurrage_tariff={k: [{"from_day": a, "usd": b} for a, b in v] for k, v in DEMURRAGE_TARIFF.items()},
                       detention_tariff={k: [{"from_day": a, "usd": b} for a, b in v] for k, v in DETENTION_TARIFF.items()},
                       terminal_closures=list(d().get("tm_closures", {}).values()),
                       public_holidays=[{"day": f"{dd} {('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')[mm-1]}",
                                         "name": n} for (mm, dd), n in MERIDIA_HOLIDAYS.items()])

    @reg(app, "get", "/contracts/{customer_id}", "get_customer_contract", "Get a customer's contract with its free time",
         "Read one customer's contract: id, customer_id, demurrage_free_days, detention_free_days, public_holidays (counted, not "
         "counted, or empty when the contract says nothing about them) and the contract's words. A customer with no contract "
         "held answers 404 with the id written out. It reads only.")
    def get_customer_contract(customer_id: str = Path(..., description="The customer's party id, for example PTY-1112.")):
        c = contract_of(d(), customer_id.strip().upper())
        if c is None:
            raise not_found("contract for customer", customer_id.strip().upper(), "The terminal holds no contract for that "
                                                                                  "customer. Nothing else was looked up.")
        return {**c, "added_by_the_operator": {"customer": named(d(), c["customer_id"]),
                                               "public_holidays_in_words": c["public_holidays"] or "the contract says nothing"}}

    @reg(app, "get", "/dispute-cases", "list_dispute_cases", "List or search the demurrage and detention disputes",
         "List the dispute cases as held: id, customer_id, charge (demurrage, detention, or demurrage and detention), containers, "
         "status (open or answered), invoice (number, issued_on, lines with container, charge, chargeable days and amount, "
         "total), claim (received_at, the customer's words, amount) and replies_sent; and, once an invoice is corrected, "
         "correction and invoice_as_first_issued. Filters, all optional: a customer, a "
         "container (with or without spaces) and a state (open or answered). A search that finds nothing answers 200 with an "
         "empty list and a sentence. Saved reviews are not listed: drafts_on_file counts them. It reads only.")
    def list_dispute_cases(customer_id: str | None = Query(None, description="Only cases of this customer, for example PTY-1116."),
                           container: str | None = Query(None, description="Only cases on this container, for example ILVU 410234 6."),
                           state: str | None = Query(None, description="open or answered.")):
        box = read_container_number(container)["written"] if container else None
        items = [received_only(x, DRAFTS) for x in d().get("tm_dispute_cases", {}).values()
                 if (not customer_id or x.get("customer_id") == customer_id.strip().upper())
                 and (not container or box in x.get("containers", []))
                 and (not state or flat(x.get("status")) == flat(state))]
        what = looked_for(set(), customer=customer_id, container=container, state=state)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The terminal holds no dispute case that matches."))

    @reg(app, "get", "/dispute-cases/{case_id}", "get_dispute_case", "Get one demurrage and detention dispute as held",
         "Read one dispute case as held, with the fields the list gives. Nothing is worked out here: the review read does that. "
         "Saved reviews are not part of this read: drafts_on_file only counts them. An id the terminal does not hold answers 404 "
         "with the id written out.")
    def get_dispute_case(case_id: str = dnd_p):
        return received_only(case_or_404(case_id), DRAFTS)

    @reg(app, "get", "/dispute-cases/{case_id}/review", "get_dispute_review",
         "Get one demurrage and detention dispute with every charge worked out",
         "Read one dispute case whole, in one call. First the case as held, with the invoice and the customer's claim in its "
         "words. Then, under added_by_the_operator: the customer; the contract with its free days and what it says on public "
         "holidays; each container with its events written out (the discharge, the gate-out by the gate transaction record and "
         "by the gate camera record, the empty return and depot) and its holds (what for, placed, lifted, and any check record); "
         "the terminal closures; readings, one for each way the records can be read (by each gate record where the two give "
         "different times; with the public holidays counted and not counted where the contract says nothing and a holiday falls "
         "in the days), each with, for every container and charge, the days counted (calendar days from the day after discharge "
         "to the day of gate-out for demurrage, from the day after gate-out to the day of the empty return for detention), each "
         "day not counted with its reasons (a closure or a hold at any time that day, for demurrage; a public holiday the "
         "contract does not count; a day with two reasons taken out once), the free days used from the first day left, the "
         "chargeable days, the charge by band and the amount, then the total and its difference from the invoice and from the "
         "claim; rule_measures, one row per container and charge, per hold, closure or holiday not counted, a system's figure above "
         "the invoice (rules silent: the charge rules say nothing about it), the invoice and the claim, each with a standing in the words of the marks (as invoiced, differs from the invoice, not counted, claim "
         "matches, claim does not match, disagree, rules silent), a sentence and a source; proposal_the_rules_give. It sends "
         "nothing and waives nothing. An id the terminal does not hold answers 404 with the id written out.")
    def get_dispute_review(case_id: str = dnd_p):
        return whole(case_or_404(case_id))

    @reg(app, "get", "/dispute-cases/{case_id}/reviews", "list_dispute_reviews", "List the reviews and replies saved on a dispute",
         "Read every review saved on one case, oldest first, each with its version number, who wrote it and when, its rows, the "
         "reply's text, its proposal and its summary. A saved reply is not sent: the commercial manager approves and sends it. "
         "With none saved the list is empty and a sentence says so. An id the terminal does not hold answers 404 with the id "
         "written out.")
    def list_dispute_reviews(case_id: str = dnd_p):
        x = case_or_404(case_id)
        items = x.get("review_drafts", [])
        return listing(items, case_id=x["id"], sentence=(f"{plural(len(items), 'review')} saved on {x['id']}." if items else
                                                         f"No review is saved on {x['id']}."))

    @reg(app, "post", "/dispute-cases/{case_id}/reviews", "save_dispute_review",
         "Save a dispute review and its reply for the commercial manager (draft)",
         "Save the review of one case: one row for each container and charge, each hold, closure or holiday not counted, the "
         "invoice and the customer's claim, each with the item, what the records show, the rule and a mark (as invoiced, differs "
         "from the invoice, not counted, claim matches, claim does not match, disagree, rules silent), the reply's text, then "
         "the proposal (for the commercial manager to approve, the charge stands as invoiced; for the commercial manager to "
         "approve, the charge is lower than invoiced; for the commercial manager, the records disagree; for the commercial "
         "manager, the rules do not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, with earlier versions kept. It sends nothing and waives or changes no charge. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above, or no row or no reply text is sent, a blank text included. "
         "An id "
         "the terminal does not hold answers 404 and nothing is saved.")
    def save_dispute_review(body: DisputeReview, case_id: str = dnd_p):
        x = case_or_404(case_id)
        v = st.add_draft(x, "review_drafts", {"case_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                               "reply_text": body.reply_text, "proposal": body.proposal,
                                               "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "case_id": x["id"], "draft": v,
                "message": f"Review version {v['version']} with its reply is saved on {x['id']}. Nothing was sent and no charge "
                           "changed."}

    @reg(app, "post", "/dispute-cases/{case_id}/reply", "send_dispute_reply",
         "Record that the commercial manager approved and sent a dispute reply (change)",
         "Record that a named commercial manager approved one saved draft reply of a case and sent it in their name. This is a "
         "change for a named person, held for the commercial manager and not for an agent; the wrapper of Demurrage and "
         "Detention Review calls it only after the commercial manager approves. The simulated operator sends nothing real: it "
         "records on the case who sent the reply, the role, the date, the draft version it came from, the approval note and the "
         "text, and sets the case's status to answered. With no version given, the latest saved draft is sent. Refused with 409 "
         "and \"No draft reply is saved for this case. Nothing was sent.\" when no draft is saved; refused with 409, and nothing "
         "changed, when no saved draft has the version given, that version is already recorded as sent, or the case is already "
         "answered. Refused with 422 when no name is given, a blank one included. It waives, credits and changes no charge.")
    def send_dispute_reply(body: SendReply, case_id: str = dnd_p):
        with st.lock:
            x = case_or_404(case_id)
            drafts = x.get("review_drafts", [])
            if not drafts:
                raise conflict(NO_DRAFT)
            version = body.draft_version or len(drafts)
            if version > len(drafts):
                raise conflict(f"{x['id']} has no saved draft reply with version {version}. Nothing was sent.")
            if any(r.get("draft_version") == version and r.get("from_a_draft") for r in x.get("replies_sent", [])):
                raise conflict(f"Version {version} of the draft reply of {x['id']} is already recorded as sent. Nothing was changed.")
            if x.get("status") == "answered":
                last = x["replies_sent"][-1]
                raise conflict(f"{x['id']} is already answered: {last['sent_by']} sent the reply on {long_date(last['sent_on'])}. "
                               "Nothing was sent.")
            draft = drafts[version - 1]
            reply = {"sent_by": body.sent_by, "role": "commercial manager", "sent_on": today(), "sent_at": now_iso(),
                     "draft_version": version, "from_a_draft": True, "approval_note": body.approval_note,
                     "text": draft["reply_text"]}
            x.setdefault("replies_sent", []).append(reply)
            x["status"] = "answered"
            st.save()
        return {"applied": True, "kind": "change", "case_id": x["id"], "reply": reply,
                "message": f"The reply on {x['id']} is recorded as sent by {body.sent_by}, from draft version {version}. Nothing "
                           "real was sent: the operator is simulated. No charge was changed."}

    @reg(app, "post", "/dispute-cases/{case_id}/invoice-correction", "correct_dispute_invoice",
         "Correct a demurrage or detention invoice to the system's figure (change)",
         "Correct the invoice of one dispute case to the system's figure, after the reply is sent. This is a change made in the "
         "name of a member of staff, not for an agent. The caller types no amount: the system writes its own chargeable days and "
         "amounts on the invoice's lines and its own total, keeps the invoice as it was under invoice_as_first_issued, and writes "
         "under correction the credit, the reason, who corrected it, the role, the date and the version of the saved review it "
         "rests on. The commercial officer credits up to USD 500.00 on a case, exactly that included, on the commercial "
         "manager's behalf; the commercial manager credits any amount (DA-14). "
         "It sends nothing to the customer. Refused with 404 when the case or the member of staff is "
         "not held. Refused with 409, and nothing changed: the person holds neither role (DA-1); the invoice is already corrected "
         "(DA-2); no review is saved, the version named is not saved, or its proposal is not the one the rules give at that moment "
         "(DA-3); the contract says nothing about a public holiday in the days (DD-5); the system's figure is above the invoice (DD-9); the "
         "two gate records give different figures (DD-8); the charge stands as invoiced; no reply has been sent on the case; the "
         "credit is above the commercial officer's limit (DA-14). Refused with 422 when no reason or no staff id is given, a "
         "blank one included.")
    def correct_dispute_invoice(body: CorrectInvoice, case_id: str = dnd_p):
        with st.lock:
            x = case_or_404(case_id)
            person = dc.holder(d(), body.corrected_by, list(CREDIT_LIMITS), NOT_CORRECTED)
            dc.once(x["id"], x.get("correction"), "corrected", NOT_CORRECTED)
            m = case_of(x)
            draft = dc.standing_draft(x["id"], x.get("review_drafts", []), body.draft_version, m["proposal"], "dispute review",
                                      NOT_CORRECTED)
            asked = Decimal(str(x["invoice"]["total"]))
            if m["proposal"] == SILENT:
                why = " ".join(r["sentence"] for r in m["rows"] if r["standing"] == "rules silent" and r["item"] in
                               ("public holidays", "a figure above the invoice"))
                raise dc.refused(f"An invoice is corrected only where the records give one figure below it (DA-14, "
                                 f"{'DD-5' if m['silent'] else 'DD-9'}). {why}", NOT_CORRECTED)
            if m["proposal"] == DISAGREE:
                figures = " and ".join(f"{r['reading']}, {usd(r['total'])}" for r in m["readings"])
                raise dc.refused(f"The gate records of {x['id']} differ and give two figures: {figures}. Both stand (DD-8), and an "
                                 "invoice is corrected only where the records give one figure (DA-14).", NOT_CORRECTED)
            reading = m["readings"][0]
            if m["proposal"] != LOWER:
                raise dc.refused(f"The charge on {x['id']} stands as invoiced: the invoice {x['invoice']['number']} asks "
                                 f"{usd(float(asked))}, the system's figure (DA-14).", NOT_CORRECTED)
            if not x.get("replies_sent"):
                raise dc.refused(f"No reply has been sent on {x['id']}: the customer is answered first, and the invoice is "
                                 "corrected after it.", NOT_CORRECTED)
            credit = asked - Decimal(str(reading["total"]))
            dc.within_authority(person, credit, CREDIT_LIMITS, "DA-14", NOT_CORRECTED)
            first = x["invoice"]
            x["invoice_as_first_issued"] = first
            x["invoice"] = {**first, "total": reading["total"], "lines": [
                {k: ln[k] for k in ("container", "charge", "chargeable_days", "amount")} for ln in reading["lines"]]}
            x["correction"] = dc.signed(person, "corrected", today(), from_total=first["total"], to_total=reading["total"],
                                        credit=float(credit), draft_version=draft["version"], reason=body.reason, note=body.note)
            st.save()
            return {"applied": True, "kind": "change", "case_id": x["id"], "correction": x["correction"], "invoice": x["invoice"],
                    "message": f"The invoice {first['number']} on {x['id']} is corrected from {usd(first['total'])} to "
                               f"{usd(reading['total'])}, a credit of {usd(float(credit))}, by {dc.person_text(person)}, the "
                               f"{person['role']}. Nothing was sent to the customer."}

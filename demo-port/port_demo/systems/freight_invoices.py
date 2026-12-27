"""Freight, part 2: the carrier contracts with their rate cards, the carrier invoices and the audit rules AU-1 to AU-9
(Carrier Invoice Audit), registered on the freight app by freight.build.

For each line of an invoice the system finds the rate card in force on the shipment date (the day of the actual collection),
works out the expected amount (the base for the lane and size, fuel as the card's percentage of the base, waiting time from
the arrival and departure by each record, the toll on a toll lane, USD 0.00 for a charge the contract does not name), the
variance both ways and the tolerance (the higher of USD 10.00 and 2.0% of the expected amount, a variance exactly on it
within), the duplicates by the carrier's invoice number and by container and shipment date, and the lines for shipments not
held, then the invoice's totals. The audit is saved as a draft. Nothing here approves, disputes or pays an invoice.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_common import minutes_between
from ..seed_freight_invoices import FREE_MINUTES, PAYABLES, TOLERANCE_PER_CENT, TOLERANCE_USD
from ..seed_registry import named, party_of
from .customs_shared import cents, dec
from .freight_shared import actual, when, with_written_out
from .terminal_shared import DraftModel, clean_proposal, flat, join, looked_for, measure, plural, received_only, standings_sentence, words

DRAFTS = {"audit_drafts": "carrier_invoice_audits"}
MARK = Literal["as expected", "within tolerance", "overcharged", "undercharged", "not in the contract", "duplicate",
               "not a duplicate", "shipment not held", "disagree", "rules silent", "total"]
WITHIN = "for the freight payables officer, every line within the tolerance"
OUTSIDE = "for the freight payables officer, lines outside the tolerance"
DUPLICATE = "for the freight payables officer, a duplicate or a shipment not held"
DISAGREE = "for the freight payables officer, the records disagree"
SILENT = "for the freight payables officer, the rules do not cover it"
PROPOSAL = Literal["for the freight payables officer, every line within the tolerance",
                   "for the freight payables officer, lines outside the tolerance",
                   "for the freight payables officer, a duplicate or a shipment not held",
                   "for the freight payables officer, the records disagree",
                   "for the freight payables officer, the rules do not cover it"]
TOLERANCE = (f"AU-7: a line's tolerance is the higher of USD {TOLERANCE_USD:.2f} and {TOLERANCE_PER_CENT}% of its expected "
             "amount; a variance exactly at the tolerance is within it.")


class AuditRow(DraftModel):
    line: str = Field(..., min_length=1, description=(
        "The line, for example: line 1 SHP-7121 base. Then a row Duplicates and a row Invoice total. Never a hyphen."))
    what_the_invoice_and_the_card_show: str = Field(..., min_length=1, description=(
        "What the invoice and the card show, in one line, with the amounts as the system gave them: invoiced, expected, "
        "variance and tolerance. Where the card holds nothing, say so in plain words."))
    rule: str = Field("-", description="The audit rule, AU-1 to AU-9. A hyphen when there is none, as for the total row.")
    mark: MARK = Field(..., description="One of: as expected, within tolerance, overcharged, undercharged, not in the contract, "
                                        "duplicate, not a duplicate, shipment not held, disagree, rules silent, total.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class InvoiceAudit(DraftModel):
    rows: list[AuditRow] = Field(..., min_length=1, description=(
        "One row per invoice line, then a row Duplicates and a row Invoice total."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the freight payables officer, the rules do not cover it; the records disagree; a "
        "duplicate or a shipment not held; lines outside the tolerance; every line within the tolerance. Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the freight payables officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def money(x) -> str:
    return f"{cents(x):,.2f}"


def signed(x) -> str:
    x = cents(x)
    return "0.00" if x == 0 else f"{x:+,.2f}"


def tolerance_of(expected) -> float:
    return cents(max(dec(TOLERANCE_USD), dec(expected) * dec(TOLERANCE_PER_CENT) / 100))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    cin_p = Path(..., description="The carrier invoice's id, for example CIN-7201.")

    def invoice_or_404(invoice_id: str) -> dict:
        x = d().get("fr_carrier_invoices", {}).get(invoice_id.strip().upper())
        if x is None:
            raise not_found("carrier invoice", invoice_id.strip().upper(),
                            "The freight system holds no carrier invoice with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return x

    def contract_of_carrier(carrier_id: str | None) -> dict | None:
        return d().get("fr_carrier_contracts", {}).get(f"CCN-{(carrier_id or '')[4:]}")

    def shipment_date(ln: dict) -> str | None:
        s = d().get("fr_shipments", {}).get(ln.get("shipment_id") or "")
        if s:
            c = actual(s, "collected")
            return c[0]["at"][:10] if c else None
        return ln.get("collected_on")

    # ------------------------------------------------------------ one line
    def base_of(card: dict, s: dict) -> tuple[float | None, str]:
        lane = next((x for x in card.get("lanes", []) if x.get("lane") == s.get("lane")), None)
        if lane is None:
            return None, (f"Card {card['card']} prices {join(x['lane'] for x in card.get('lanes', []))} and holds nothing for "
                          f"the lane {s.get('lane')}.")
        if "rates_by_size" in lane:
            size = s.get("container_size")
            rate = lane["rates_by_size"].get(size or "")
            if rate is None:
                return None, (f"Card {card['card']} prices {join(lane['rates_by_size'])} containers and holds nothing for "
                              f"{size or 'a container of no size held'}.")
            return rate, f"{lane['lane']}, {size} container, {money(rate)}"
        return lane["rate"], f"{lane['lane']}, {money(lane['rate'])} a trip"

    def price(inv: dict, ln: dict) -> dict:
        out = {"line": ln["line"], "shipment_id": ln.get("shipment_id"), "container": ln.get("container"),
               "charge": ln.get("charge"), "invoiced": ln.get("amount"), "invoice_says": ln.get("invoice_says"),
               "card": None, "expected": None, "variance": None, "tolerance": None, "within_tolerance": None,
               "by_record": [], "priced": False}
        s = d().get("fr_shipments", {}).get(ln.get("shipment_id") or "")
        if s is None:
            out.update(standing="shipment not held", rule="AU-9",
                       sentence=f"{ln.get('shipment_id')} is not held by the freight system: the line is not priced.")
            return out
        day = shipment_date(ln)
        out["shipment_date"] = day
        contract = contract_of_carrier(inv.get("carrier_id")) or {}
        cards = contract.get("cards", [])
        card = next((c for c in cards if day and c["first_day"] <= day <= c["last_day"]), None)
        if card is None:
            out.update(standing="rules silent", rule="AU-1",
                       sentence=f"No rate card of the carrier is in force on the shipment date, {when(day)}: the line is not "
                                "priced.")
            return out
        out["card"] = card["card"]
        later = [c for c in cards if day < c["first_day"] <= inv.get("received_on", "")]
        card_words = (f"Card {card['card']} ({when(card['first_day'])} to {when(card['last_day'])}) is in force on the shipment "
                      f"date, {when(day)}")
        if later:
            card_words += (f"; card {later[0]['card']} starts on {when(later[0]['first_day'])}, after the shipment date, and "
                           "does not price it, whatever the invoice's date")
        charge = flat(ln.get("charge"))
        named_ = [flat(x) for x in contract.get("accessorials_named", [])]
        rule, by_record, not_in = "AU-2", [], False
        if charge == "base":
            expected, how = base_of(card, s)
            if expected is None:
                out.update(standing="rules silent", rule="AU-2", sentence=f"{card_words}. {how} Not priced.")
                return out
            how = f"base for {how}"
        elif charge == "fuel":
            rule = "AU-3"
            if card.get("fuel_included") or "fuel" not in named_:
                expected, not_in = 0.0, True
                how = ("the card includes fuel in its rate and takes no fuel line" if card.get("fuel_included") else
                       "the contract names no fuel charge")
            else:
                base, why = base_of(card, s)
                if base is None:
                    out.update(standing="rules silent", rule="AU-3",
                               sentence=f"{card_words}. Fuel is {card['fuel_per_cent']}% of a base the card does not price: "
                                        f"{why} Not priced.")
                    return out
                expected = cents(dec(base) * dec(card["fuel_per_cent"]) / 100)
                how = f"fuel {card['fuel_per_cent']}% of the base {money(base)}"
        elif charge in ("waiting time", "waiting"):
            rule = "AU-4"
            if "waiting time" not in named_ or not card.get("waiting_per_hour"):
                expected, not_in, how = 0.0, True, "the contract names no waiting time"
            else:
                rate = card["waiting_per_hour"]
                for record, t in (s.get("site_times") or {}).items():
                    mins = minutes_between(t["arrival"], t["departure"])
                    charged = max(0, mins - FREE_MINUTES)
                    exp = cents(dec(charged) / 60 * dec(rate))
                    by_record.append({"record": record, "arrival": t["arrival"], "departure": t["departure"],
                                      "minutes_at_the_site": mins, "chargeable_minutes": charged, "expected": exp,
                                      "variance": cents(dec(ln["amount"]) - dec(exp)), "tolerance": tolerance_of(exp),
                                      "within_tolerance": abs(dec(ln["amount"]) - dec(exp)) <= dec(tolerance_of(exp))})
                if not by_record:
                    out.update(standing="rules silent", rule="AU-4",
                               sentence=f"{card_words}. No arrival and departure is held for the site: the waiting time "
                                        "cannot be priced.")
                    return out
                expected = by_record[0]["expected"]
                how = (f"waiting {by_record[0]['minutes_at_the_site']} minutes at the site, "
                       f"{by_record[0]['chargeable_minutes']} chargeable after the first free hour, at {money(rate)} an hour")
        elif charge == "toll":
            rule = "AU-5"
            lane = next((x for x in card.get("lanes", []) if x.get("lane") == s.get("lane")), {})
            if "toll" not in named_:
                expected, not_in, how = 0.0, True, "the contract names no toll"
            elif lane.get("toll_lane"):
                expected, how = card["toll"], f"toll on {lane['lane']}, a toll lane, {money(card['toll'])}"
            else:
                expected, how = 0.0, f"{s.get('lane')} is not a toll lane of the card"
        else:
            rule, expected, not_in = "AU-6", 0.0, True
            how = f"the contract does not name \"{ln.get('charge')}\""
        variance = cents(dec(ln["amount"]) - dec(expected))
        tol = tolerance_of(expected)
        within = abs(dec(variance)) <= dec(tol)
        out.update(expected=expected, variance=variance, tolerance=tol, within_tolerance=within, by_record=by_record,
                   priced=True, rule=rule)
        disagree = len({b["expected"] for b in by_record}) > 1
        if disagree:
            parts = [f"{'By' if i == 0 else 'by'} {b['record']}, {b['minutes_at_the_site']} minutes, {b['chargeable_minutes']} chargeable, expected "
                     f"{money(b['expected'])}, variance {signed(b['variance'])}"
                     + ("" if b["variance"] == 0 else f", tolerance {money(b['tolerance'])}, "
                                                      f"{'within' if b['within_tolerance'] else 'outside'}")
                     for i, b in enumerate(by_record)]
            out.update(standing="disagree", sentence=f"{card_words}. Invoiced {money(ln['amount'])}. " + "; ".join(parts)
                       + ". Each stands after its record; neither is chosen.")
            return out
        if not_in:
            standing = "not in the contract"
        elif variance == 0:
            standing = "as expected"
        elif within:
            standing = "within tolerance"
        else:
            standing = "overcharged" if variance > 0 else "undercharged"
        on_limit = variance != 0 and abs(dec(variance)) == dec(tol)
        says = f" (the invoice says {ln['invoice_says']})" if ln.get("invoice_says") else ""
        sentence = (f"{card_words}. Expected {money(expected)}: {how}. Invoiced {money(ln['amount'])}{says}, variance "
                    f"{signed(variance)}" + ("" if variance == 0 else f", tolerance {money(tol)}")
                    + (": exactly at the tolerance, within." if on_limit else
                       ": outside the tolerance." if not within else "."))
        out.update(standing=standing, sentence=sentence)
        return out

    # ------------------------------------------------------------ the audit
    def audit_of(inv: dict) -> dict:
        lines = [price(inv, ln) for ln in inv.get("lines", [])]
        others = [x for x in d().get("fr_carrier_invoices", {}).values()
                  if x["id"] != inv["id"] and x.get("carrier_id") == inv.get("carrier_id")]
        same_number = [x["id"] for x in others if flat(x.get("carrier_invoice_number")) == flat(inv.get("carrier_invoice_number"))]
        dup_lines, other_dates = [], []
        for ln, p in zip(inv.get("lines", []), lines):
            box = ln.get("container")
            if not box:
                continue
            day = shipment_date(ln)
            for x in others:
                for o in x.get("lines", []):
                    if o.get("container") != box:
                        continue
                    o_day = shipment_date(o)
                    if o_day == day:
                        if not any(dl["line"] == ln["line"] and dl["invoice_id"] == x["id"] for dl in dup_lines):
                            dup_lines.append({"line": ln["line"], "invoice_id": x["id"], "other_line": o["line"],
                                              "container": box, "shipment_date": day})
                        p["duplicate_of"] = sorted(set(p.get("duplicate_of", [])) | {x["id"]})
                    elif not any(od["line"] == ln["line"] and od["other_date"] == o_day for od in other_dates):
                        other_dates.append({"line": ln["line"], "invoice_id": x["id"], "container": box, "shipment_date": day,
                                            "other_date": o_day})
        rows = []
        for p in lines:
            standing = p["standing"]
            sentence = p["sentence"]
            if p.get("duplicate_of"):
                standing = "duplicate"
                sentence = (f"Duplicate: the same container {p['container']} and shipment date {when(p['shipment_date'])} as a "
                            f"line on {join(p['duplicate_of'])}. " + sentence)
            rows.append(measure(p["rule"] if not p.get("duplicate_of") else "AU-8", standing, sentence,
                                "the invoice and the carrier's contract",
                                item=f"line {p['line']} {p['shipment_id']} {p['charge']}", expected=p["expected"],
                                variance=p["variance"], tolerance=p["tolerance"]))
        dup_any = bool(same_number or dup_lines)
        parts = []
        if same_number:
            parts.append(f"Duplicate by invoice number: {inv.get('carrier_invoice_number')} is also the number of "
                         f"{join(same_number)}")
        for dl in dup_lines:
            parts.append(f"line {dl['line']} has the same container {dl['container']} and shipment date "
                         f"{when(dl['shipment_date'])} as {dl['invoice_id']} line {dl['other_line']}")
        for od in other_dates:
            parts.append(f"line {od['line']}: {od['container']} on {when(od['shipment_date'])}, another date than its line on "
                         f"{od['invoice_id']} ({when(od['other_date'])}), is not a duplicate")
        if not parts:
            parts.append("No other invoice of the carrier has the same number, and no line has the same container and "
                         "shipment date as a line on another invoice of the carrier")
        rows.append(measure("AU-8", "duplicate" if dup_any else "not a duplicate", "; ".join(parts) + ".",
                            "the carrier's invoices", item="Duplicates", same_number=same_number, lines=dup_lines))

        # totals
        invoiced = cents(sum(dec(p["invoiced"]) for p in lines))
        priced = [p for p in lines if p["priced"]]
        not_priced = cents(sum(dec(p["invoiced"]) for p in lines if not p["priced"]))
        expected = cents(sum(dec(p["expected"]) for p in priced))
        priced_invoiced = cents(sum(dec(p["invoiced"]) for p in priced))
        records = sorted({b["record"] for p in priced if p["standing"] == "disagree" for b in p["by_record"]})
        by_record = []
        for r in records:
            total = cents(sum(dec(next((b["expected"] for b in p["by_record"] if b["record"] == r), p["expected"]))
                              if p["standing"] == "disagree" else dec(p["expected"]) for p in priced))
            by_record.append({"record": r, "expected": total, "variance": cents(dec(priced_invoiced) - dec(total))})
        if by_record:
            t_text = (f"Total invoiced {money(invoiced)}; expected " + "; ".join(f"{money(b['expected'])} by {b['record']}"
                                                                               for b in by_record) + ".")
        elif not_priced:
            t_text = (f"Total invoiced {money(invoiced)}; expected {money(expected)} for the "
                      f"{plural(len(priced), 'line')} priced; {money(not_priced)} not priced.")
        else:
            t_text = (f"Total invoiced {money(invoiced)}, expected {money(expected)}, variance "
                      f"{signed(cents(dec(invoiced) - dec(expected)))}.")
        totals = {"invoiced": invoiced, "expected_for_the_lines_priced": expected, "not_priced": not_priced,
                  "variance_of_the_lines_priced": cents(dec(priced_invoiced) - dec(expected)), "expected_by_record": by_record,
                  "sentence": t_text}
        rows.append(measure("AU-7", "total", t_text, "the invoice", item="Invoice total"))
        standings = [r["standing"] for r in rows]
        proposal = (SILENT if "rules silent" in standings else DISAGREE if "disagree" in standings else
                    DUPLICATE if dup_any or "shipment not held" in standings else
                    OUTSIDE if any(x in standings for x in ("overcharged", "undercharged", "not in the contract")) else WITHIN)
        return {"lines": lines, "same_number": same_number, "dup_lines": dup_lines, "other_dates": other_dates,
                "totals": totals, "rows": rows, "proposal": proposal, "others": others}

    def whole(inv: dict) -> dict:
        m = audit_of(inv)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        ships = {}
        for ln in inv.get("lines", []):
            s = d().get("fr_shipments", {}).get(ln.get("shipment_id") or "")
            if s and s["id"] not in ships:
                ships[s["id"]] = {"id": s["id"], "lane": s.get("lane"), "container": s.get("container"),
                                  "container_size": s.get("container_size"),
                                  "actual_collection": (actual(s, "collected") or [{}])[0].get("at"),
                                  "site_times": s.get("site_times")}
        return {**with_written_out(received_only(inv, DRAFTS), "received_on"), "added_by_the_operator": {
            "carrier": party_of(d(), inv.get("carrier_id")),
            "carrier_contract": contract_of_carrier(inv.get("carrier_id")),
            "shipments": list(ships.values()),
            "other_invoices_of_the_carrier": [{k: v for k, v in x.items() if k not in DRAFTS} for x in m["others"]],
            "lines_worked_out": m["lines"],
            "duplicates_by_number": m["same_number"],
            "duplicate_lines": m["dup_lines"],
            "same_container_on_another_date": m["other_dates"],
            "totals": m["totals"],
            "tolerance_in_force": TOLERANCE,
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The card holds something for every line of this invoice.",
            "proposal_the_rules_give": m["proposal"],
            "note": f"The system approves, disputes and pays nothing. {PAYABLES[0].upper()}{PAYABLES[1:]} decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/audit-rules", "get_audit_rules", "Get the audit rules AU-1 to AU-9",
         "Read the audit rules AU-1 to AU-9, each with its id and text, and the tolerance in force (the higher of USD 10.00 and "
         "2.0% of a line's expected amount; a variance exactly at the tolerance is within it). A card is in force from its first "
         "day to its last, both included; waiting time is charged for the minutes after the first free hour. It reads only.")
    def get_audit_rules():
        return listing(list(d().get("fr_audit_rules", {}).values()), tolerance_in_force=TOLERANCE,
                       free_minutes_before_waiting_time=FREE_MINUTES)

    @reg(app, "get", "/carrier-contracts/{carrier_id}", "get_carrier_contract", "Get one carrier's contract and rate cards",
         "Read one carrier's contract by the carrier's party id (PTY-1129) or the contract id (CCN-1129): the accessorials the "
         "contract names (fuel, waiting time, toll), and each rate card with its first and last day in force (both included), "
         "its lanes with the rate a trip (for rail, a rate for each container size), whether a lane is a toll lane, the fuel "
         "percentage or that fuel is included, the waiting rate an hour after the first free hour, and the toll. A carrier with "
         "no contract answers 404 with the id written out. It reads only.")
    def get_carrier_contract(carrier_id: str = Path(..., description="The carrier's party id, for example PTY-1129, or the "
                                                                     "contract id CCN-1129.")):
        raw = carrier_id.strip().upper()
        c = d().get("fr_carrier_contracts", {}).get(f"CCN-{raw[4:]}" if raw.startswith("PTY-") else raw)
        if c is None:
            raise not_found("carrier contract", raw, "The freight system holds no contract for that carrier.")
        return {**c, "added_by_the_operator": {"carrier": named(d(), c["carrier_id"]),
                                               "cards_written_out": [f"card {x['card']}: {when(x['first_day'])} to "
                                                                     f"{when(x['last_day'])}" for x in c["cards"]]}}

    @reg(app, "get", "/carrier-invoices", "list_carrier_invoices", "List or search the carrier invoices",
         "List the carrier invoices as held: id, carrier_id, carrier_invoice_number, received_on, state (received, or approved "
         "and paid with who approved it and the day paid) and each line with its shipment, container, the collection date the "
         "carrier wrote, the charge by name, the amount and what the invoice says of it. Filters, all optional: a carrier "
         "(party id or words of the name), the carrier's invoice number, a shipment id, a container (with or without spaces) "
         "and a state. A search that finds nothing answers 200 with an empty list and a sentence. Saved audits are not listed: "
         "drafts_on_file counts them. It works nothing out and changes nothing.")
    def list_carrier_invoices(carrier: str | None = Query(None, description="A party id such as PTY-1129, or words of the name."),
                              number: str | None = Query(None, description="The carrier's own invoice number, for example "
                                                                           "DH-5502."),
                              shipment: str | None = Query(None, description="A shipment id, for example SHP-7124."),
                              container: str | None = Query(None, description="A container number, for example ILVU 710134 3."),
                              state: str | None = Query(None, description="received, or approved and paid.")):
        cw = set(words(carrier))
        box = "".join(c for c in str(container or "").upper() if c.isalnum())

        def hit(x):
            if carrier and x.get("carrier_id") != carrier.strip().upper() and not (
                    cw & set(words((party_of(d(), x.get("carrier_id")) or {}).get("name")))):
                return False
            if number and flat(number) != flat(x.get("carrier_invoice_number")):
                return False
            if shipment and not any(ln.get("shipment_id") == shipment.strip().upper() for ln in x.get("lines", [])):
                return False
            if box and not any("".join(c for c in str(ln.get("container") or "") if c.isalnum()) == box
                               for ln in x.get("lines", [])):
                return False
            return not state or flat(state) == flat(x.get("state"))

        items = [received_only(x, DRAFTS) for x in d().get("fr_carrier_invoices", {}).values() if hit(x)]
        what = looked_for(set(), carrier=carrier, number=number, shipment=shipment, container=container, state=state)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'carrier invoice')}." if items else
                                        f"Looked for: {what}. The freight system holds no carrier invoice that matches."))

    @reg(app, "get", "/carrier-invoices/{invoice_id}", "get_carrier_invoice", "Get one carrier invoice as held",
         "Read one carrier invoice as the carrier sent it, every line as invoiced, with the fields the list gives. Under "
         "added_by_the_operator: the carrier by name. Nothing is priced here: the audit read does that. Saved audits are not "
         "part of this read: drafts_on_file only counts them. An id the freight system does not hold answers 404 with the id "
         "written out.")
    def get_carrier_invoice(invoice_id: str = cin_p):
        x = invoice_or_404(invoice_id)
        return {**received_only(x, DRAFTS), "added_by_the_operator": {"carrier": named(d(), x.get("carrier_id"))}}

    @reg(app, "get", "/carrier-invoices/{invoice_id}/audit", "get_carrier_invoice_audit",
         "Get one carrier invoice with every line priced against the carrier's contract",
         "Read one carrier invoice whole, in one call. First the invoice as held: the carrier, its own invoice number, the date "
         "received and each line (shipment, container, charge by name, amount, what the invoice says). Then, under "
         "added_by_the_operator: the carrier from the register; the carrier's contract with each rate card and its days in "
         "force; each shipment billed with its lane, actual collection, container and size, and the arrival and departure at "
         "the site by the driver's handheld and by the site's gate log; the carrier's other invoices with their numbers, lines "
         "and state; lines_worked_out, for each line the card in force on the shipment date (the day of the actual collection; "
         "both ends of a card included), the expected amount, the variance (invoiced minus expected) in USD, the tolerance (the "
         "higher of USD 10.00 and 2.0% of the expected amount) and whether the variance is within it (exactly at the tolerance "
         "is within), for waiting time the minutes at the site and the chargeable minutes after the first free hour by each "
         "record, and a sentence; duplicates_by_number; duplicate_lines (the same container and shipment date as a line on "
         "another invoice of the carrier); same_container_on_another_date (not a duplicate); totals (invoiced, expected for the "
         "lines priced, not priced, and the expected by each record where two records differ); rule_measures, one row per line "
         "then Duplicates and Invoice total, each with an item, the rule, a standing in the words of the marks (as expected, "
         "within tolerance, overcharged, undercharged, not in the contract, duplicate, not a duplicate, shipment not held, "
         "disagree, rules silent, total), a sentence and a source; proposal_the_rules_give. It approves, disputes and pays "
         "nothing. An id the freight system does not hold answers 404 with the id written out.")
    def get_carrier_invoice_audit(invoice_id: str = cin_p):
        return whole(invoice_or_404(invoice_id))

    @reg(app, "get", "/carrier-invoices/{invoice_id}/audits", "list_carrier_invoice_audits",
         "List the carrier invoice audits saved on an invoice",
         "Read every audit saved on one carrier invoice, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal, its summary and the tolerance in force when it was saved. A saved audit approves nothing. With "
         "none saved the list is empty and a sentence says so. An id the freight system does not hold answers 404 with the id "
         "written out.")
    def list_carrier_invoice_audits(invoice_id: str = cin_p):
        x = invoice_or_404(invoice_id)
        items = x.get("audit_drafts", [])
        return listing(items, invoice_id=x["id"], sentence=(f"{plural(len(items), 'audit')} saved on {x['id']}." if items else
                                                            f"No audit is saved on {x['id']}."))

    @reg(app, "post", "/carrier-invoices/{invoice_id}/audits", "save_carrier_invoice_audit",
         "Save a carrier invoice audit for the freight payables officer (draft)",
         "Save the audit of one carrier invoice: one row per invoice line, then a row Duplicates and a row Invoice total, each "
         "with the line, what the invoice and the card show, the rule and a mark (as expected, within tolerance, overcharged, "
         "undercharged, not in the contract, duplicate, not a duplicate, shipment not held, disagree, rules silent, total), "
         "then the proposal (for the freight payables officer, every line within the tolerance; lines outside the tolerance; a "
         "duplicate or a shipment not held; the records disagree; the rules do not cover it) and an optional summary. The "
         "tolerance in force is stored with the audit. This is a draft: stored with who wrote it, a time and a version number, "
         "earlier versions kept. It approves, disputes and pays nothing. Refused with 422, and nothing saved, when a mark or "
         "the proposal is not one of the words above or no row is sent. An id the freight system does not hold answers 404 and "
         "nothing is saved.")
    def save_carrier_invoice_audit(body: InvoiceAudit, invoice_id: str = cin_p):
        x = invoice_or_404(invoice_id)
        v = st.add_draft(x, "audit_drafts", {"invoice_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary,
                                             "tolerance_in_force": TOLERANCE}, body.drafted_by)
        return {"applied": True, "kind": "draft", "invoice_id": x["id"], "draft": v,
                "message": f"Audit version {v['version']} is saved on {x['id']}. Nothing was approved, disputed or paid."}

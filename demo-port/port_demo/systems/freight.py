"""Freight: shipments with their events, service levels and exceptions, the exception rules EX-1 to EX-9 and the customer
contracts (Shipment Exception Triage). The other parts register on the same app: the carrier contracts, invoices and the
audit rules AU-1 to AU-9 (freight_invoices), the proofs of delivery, disputes and the delivery rules PD-1 to PD-8
(freight_pod), and the driver duty records, logs, documents, inspections, defects and the fleet rules FL-1 to FL-9
(freight_fleet).

For an exception the system works out the promised time from the actual collection and the contract, the hours late from
actual events only (an estimate never counts), who holds the shipment from the last actual event, the hours late against the
claim threshold, any dangerous goods class from the terminal's class table, the earlier exceptions on the lane in the 30
days, and the route the rules give, by each record where two records disagree. The triage is saved as a draft. Nothing
here reroutes a shipment, opens a claim or tells the customer anything.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..seed_freight import CLAIM_THRESHOLD_HOURS, SERVICE_HOURS, contract_id
from ..seed_registry import OWN_FLEET, named, party_of
from . import decisions, freight_coldchain, freight_counts, freight_fleet, freight_invoices, freight_pod, freight_routes
from .freight_shared import actual, against_promise, contract_of, estimated, hm, promised_of, unit_for, when
from .terminal_shared import DraftModel, clean_proposal, flat, join, looked_for, measure, plural, received_only, standings_sentence, words

KEY = "freight"
TITLE = "Freight"
LINE = ("Shipments and exceptions, carrier contracts and invoices, proofs of delivery and disputes, driver duty and vehicle "
        "checks.")

DRAFTS = {"triage_drafts": "exception_triages"}
MARK = Literal["recorded", "not late", "on time", "late", "still open", "meets the claim threshold", "safety point", "counted",
               "repeat on the lane", "disagree", "rules silent"]
MOVE = "for the operations controller, a shipment to move"
CLAIM = "for the claims team, a claim to open"
TELL = "for the customer service team, the customer to be told"
DISAGREE = "for the operations controller, the records disagree"
SILENT = "for the operations controller, the rules do not cover it"
PROPOSAL = Literal["for the operations controller, a shipment to move", "for the claims team, a claim to open",
                   "for the customer service team, the customer to be told",
                   "for the operations controller, the records disagree",
                   "for the operations controller, the rules do not cover it"]
ROUTE_WORDS = {MOVE: "for the operations controller", CLAIM: "for the claims team", TELL: "for the customer service team"}
HOLDERS = {"carrier": "the carrier", "customs": "customs", "terminal": "the terminal"}


class TriageRow(DraftModel):
    point: str = Field(..., min_length=1, description=(
        "The point, in a few words: kind and evidence, promised time, hours late, who holds it, contract promise, dangerous "
        "goods, earlier exceptions on the lane. Never a hyphen."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the figures and times as the system gave them. Where nothing was found, say "
        "so in plain words, for example: no earlier exception on the lane."))
    rule: str = Field("-", description="The exception rule, EX-1 to EX-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: recorded, not late, on time, late, still open, meets the claim threshold, "
                                        "safety point, counted, repeat on the lane, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class ExceptionTriage(DraftModel):
    rows: list[TriageRow] = Field(..., min_length=1, description=(
        "One row for each point in this order: kind and evidence, promised time, hours late, who holds it, contract promise, "
        "dangerous goods (only where carried), earlier exceptions on the lane."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the operations controller, the rules do not cover it (a rule is silent); for the "
        "operations controller, the records disagree; then the route the rules give: for the operations controller, a "
        "shipment to move; for the claims team, a claim to open; for the customer service team, the customer to be told. Send "
        "the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the operations controller. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def route_of(*, dg_damaged_or_held: bool, hold_by_four: bool, late_open: bool, damage_or_short: bool, meets: bool) -> str:
    """EX-8: the first route that applies."""
    if dg_damaged_or_held or hold_by_four or late_open:
        return MOVE
    if damage_or_short or meets:
        return CLAIM
    return TELL


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The freight system of the simulated port and logistics operator. It holds the shipments of its freight forwarding and "
        "trucking arm, each with its customer, carrier, lane, goods and count on the transport document, its container, and "
        "every event with its time, place, classifier (actual or estimated) and the record that gives it; the exceptions raised "
        "on shipments with the exception rules EX-1 to EX-9; the customer contracts with their service level, claim threshold, "
        "site and authorised receivers; the carrier contracts with their rate cards, the carrier invoices and the audit rules "
        "AU-1 to AU-9; the proofs of delivery, the customers' disputes and the delivery rules PD-1 to PD-8; and the driver duty "
        "records with the drivers' logs, licences and medical certificates, the vehicle inspections and defects, and the fleet "
        "rules FL-1 to FL-9. It reads the fixed register and the terminal's containers, dangerous goods declarations and class "
        "table, and changes neither. The system does the sums: every hour late, count, amount, variance, tolerance, minute and "
        "driving total is a figure it returns. Saves are drafts. A text that cannot be written as UTF-8 is refused with 422. "
        "Five operations are changes, each made in the name "
        "of a member of staff: the decision on a carrier invoice and its payment, the settlement of a delivery dispute, the "
        "dispatch or stand down on a duty record, and the decision on a reefer shipment's goods. Nothing here reroutes a "
        "shipment, opens a claim, credits a customer, swaps a vehicle or tells a customer anything."))
    st = ctx.store

    def d() -> dict:
        return st.data

    shp_p = Path(..., description="The shipment's id, for example SHP-7101.")

    def shipment_or_404(shipment_id: str) -> dict:
        x = d().get("fr_shipments", {}).get(shipment_id.strip().upper())
        if x is None:
            raise not_found("shipment", shipment_id.strip().upper(),
                            "The freight system holds no shipment with that id. Nothing else was looked up and nothing was "
                            "saved.")
        return x

    def carrier_text(s: dict) -> str:
        return "the operator's own fleet" if s.get("carrier_id") == OWN_FLEET else named(d(), s.get("carrier_id"))

    # ------------------------------------------------------------ the dangerous goods on a shipment
    def dangerous_goods_of(s: dict) -> dict | None:
        table = d().get("tm_class_table", {})
        own = s.get("dangerous_goods") or {}
        box = d().get("tm_containers", {}).get(s.get("container") or "", {})
        box_dg = box.get("dangerous_goods") or {}
        decl = d().get("tm_dg_declarations", {}).get(box_dg.get("declaration_id") or "")
        klass = own.get("class") or (decl or {}).get("class") or box_dg.get("class")
        if not klass:
            return None
        row = table.get(klass)
        source = "the shipment's dangerous goods entry" if own.get("class") else "the terminal's declaration for the container"
        return {"class": klass, "covers": (row or {}).get("covers"), "in_the_class_table": row is not None,
                "container": s.get("container"), "declaration_id": (decl or {}).get("id") or box_dg.get("declaration_id"),
                "declaration_as_held": decl, "source": source}

    # ------------------------------------------------------------ who holds it (EX-4)
    def holder_of(s: dict) -> dict:
        holds = actual(s, "hold placed")
        lifts = actual(s, "hold lifted")
        open_holds = [h for h in holds if not any(x.get("held_by") == h.get("held_by") and x["at"] > h["at"] for x in lifts)]
        if open_holds:
            h = max(open_holds, key=lambda e: e["at"])
            who = HOLDERS.get(h.get("holder") or "")
            if who:
                return {"holder": who, "rules_silent": False, "hold_not_lifted": True, "last_actual_event": h,
                        "sentence": f"Held by {who}: a hold placed {when(h['at'])} at {h.get('place')}, not lifted "
                                    f"({h.get('record')})."}
            return {"holder": None, "rules_silent": True, "hold_not_lifted": True, "held_by": h.get("held_by"),
                    "last_actual_event": h,
                    "sentence": f"Held by {h.get('held_by')} since {when(h['at'])}, not lifted. EX-4 names customs, the terminal, "
                                "the carrier and the customer, and holds nothing on a hold by another body: the rules are "
                                "silent on who holds the shipment."}
        done = actual(s, "delivered", "delivery refused")
        if done:
            e = max(done, key=lambda x: x["at"])
            what = "delivered" if e["event"] == "delivered" else "a delivery the customer refused"
            return {"holder": "the customer", "rules_silent": False, "hold_not_lifted": False, "last_actual_event": e,
                    "sentence": f"Held by the customer: {what}."}
        moving = actual(s, "collected", "arrived at a depot", "departed a depot", "damage report", "hold lifted")
        if moving:
            e = max(moving, key=lambda x: x["at"])
            return {"holder": "the carrier", "rules_silent": False, "hold_not_lifted": False, "last_actual_event": e,
                    "sentence": f"Held by the carrier, in transit: the last actual event is {e['event']} at {e.get('place')} "
                                f"on {when(e['at'])}."}
        return {"holder": None, "rules_silent": False, "hold_not_lifted": False, "last_actual_event": None,
                "sentence": "No actual event is held, so who holds the shipment cannot be told."}

    # ------------------------------------------------------------ the triage
    def triage_of(s: dict) -> dict:
        exc = s.get("exception")
        if not exc:
            return {"exception": None, "rows": [], "proposal": None,
                    "sentence": f"No exception is raised on {s['id']}: there is nothing to triage."}
        kind, raised = exc.get("kind"), exc.get("raised_at")
        ev_ = exc.get("evidence") or {}
        contract = contract_of(d(), s.get("customer_id"))
        threshold = (contract or {}).get("claim_threshold_hours", CLAIM_THRESHOLD_HOURS)
        prom = promised_of(d(), s)
        promised = prom["promised"]
        dg = dangerous_goods_of(s)
        dg_in_table = bool(dg and dg["in_the_class_table"])
        holder = holder_of(s)
        rows: list[dict] = []

        # EX-1 kind and evidence
        short = None
        if kind == "short":
            counted = ev_.get("count_at_delivery", (s.get("proof_of_delivery") or {}).get("count_at_delivery"))
            on_td = (s.get("goods") or {}).get("count")
            unit = (s.get("goods") or {}).get("unit", "")
            if counted is not None and on_td is not None:
                short = {"count_on_the_transport_document": on_td, "count_at_delivery": counted, "short_by": on_td - counted,
                         "unit": unit}
                text = (f"Short: {counted} {unit} counted at delivery ({ev_.get('record')}) against {on_td} on the transport "
                        f"document, {on_td - counted} {unit_for(on_td - counted, unit)} short.")
            else:
                text = "Short: no count at delivery is held, so the difference cannot be told."
        elif kind == "damaged":
            photos = ev_.get("photos") or 0
            report = next((e for e in actual(s, "damage report")), None)
            where = f" at {report.get('place')} on {when(report['at'])}" if report else ""
            text = (f"Damaged: {ev_.get('record')}{where}, \"{ev_.get('text')}\", "
                    + (f"with {plural(photos, 'photo')}." if photos else "with no photo."))
        elif kind == "held":
            h = (actual(s, "hold placed") or [{}])[-1]
            text = (f"Held: a hold event on {when(h.get('at'))} at {h.get('place')}, \"{ev_.get('text')}\" "
                    f"({ev_.get('record')}).")
        else:
            text = f"Late: evidence \"{ev_.get('text')}\" ({ev_.get('record')})."
        text += f" Raised by {exc.get('raised_by')} on {when(raised)}."
        rows.append(measure("EX-1", "recorded", text, ev_.get("record") or "the exception", item="kind and evidence",
                            kind=kind, short=short))

        # EX-2 promised time
        rows.append(measure("EX-2", "recorded" if promised else "rules silent", prom["sentence"],
                            "the customer's contract and the shipment's events", item="promised time", promised=promised))

        # EX-3 hours late, by each delivery record
        deliveries = actual(s, "delivered")
        by_record = []
        late_open = False
        open_minutes = None
        if promised and deliveries:
            for e in deliveries:
                m, words_ = against_promise(promised, e["at"])
                meets = m >= threshold * 60
                by_record.append({"record": e.get("record"), "delivered_at": e["at"], "minutes_late": m,
                                  "hours_late_written_out": hm(m) if m > 0 else "not late",
                                  "standing": "late" if m > 0 else "on time", "meets_claim_threshold": meets,
                                  "sentence": f"By {e.get('record')}, delivered {when(e['at'])}, {words_}."})
            times_differ = len({b["delivered_at"] for b in by_record}) > 1
            if times_differ:
                late_text = (f"Promised {when(promised)}. " + " ".join(b["sentence"] for b in by_record)
                             + " Each stands after its record; neither is chosen (EX-9).")
                late_standing = "disagree"
            else:
                b = by_record[0]
                late_text = f"Promised {when(promised)}. {b['sentence']}"
                late_standing = b["standing"]
        elif promised:
            times_differ = False
            if promised < raised:
                late_open = True
                open_minutes = against_promise(promised, raised)[0]
                late_text = (f"Not delivered. The promised time {when(promised)} is before the raise time {when(raised)}: "
                             f"still open, at least {hm(open_minutes)} late.")
                late_standing = "still open"
            else:
                late_text = (f"Not delivered, and the promised time {when(promised)} had not passed at the raise time "
                             f"{when(raised)}: not late.")
                late_standing = "not late"
        else:
            times_differ = False
            late_text = "The promised time cannot be told, so neither can the hours late."
            late_standing = "rules silent"
        estimates = []
        if promised:
            for e in estimated(s, "estimated delivery"):
                m = against_promise(promised, e["at"])[0]
                estimates.append({"estimated_at": e["at"], "minutes_after_the_promise": m, "record": e.get("record")})
                late_text += (f" The estimated delivery {when(e['at'])}, {hm(m)} "
                              f"{'after' if m >= 0 else 'before'} the promise, is an estimate: it never makes a shipment late "
                              "and counts no hour.")
        rows.append(measure("EX-3; EX-9" if times_differ else "EX-3", late_standing, late_text,
                            "the shipment's actual events", item="hours late", by_record=by_record,
                            still_open_minutes=open_minutes, estimates=estimates))

        # EX-4 who holds it
        rows.append(measure("EX-4", "rules silent" if holder["rules_silent"] else "recorded", holder["sentence"],
                            (holder.get("last_actual_event") or {}).get("record") or "the shipment's events",
                            item="who holds it", holder=holder["holder"]))

        # EX-5 the contract's promise and the claim threshold
        level = (contract or {}).get("service_level", "no contract held")
        promise_words = (f"{level}, {SERVICE_HOURS[level]} hours from the actual collection" if level in SERVICE_HOURS
                         else level)
        meets_by = [b["meets_claim_threshold"] for b in by_record if b["standing"] == "late"]
        if by_record and times_differ and len({b["meets_claim_threshold"] for b in by_record}) > 1:
            parts = [f"by {b['record']}, {b['hours_late_written_out']} late, "
                     + ("meets it" if b["meets_claim_threshold"] else f"under the {threshold} hours, not met") for b in by_record]
            c_text, c_standing = f"Contract: {promise_words}; claim threshold late by {threshold} hours or more: " \
                                 + "; ".join(parts) + ".", "disagree"
        elif meets_by and all(meets_by):
            c_text, c_standing = (f"Contract: {promise_words}; claim threshold late by {threshold} hours or more: delivered "
                                  f"{by_record[0]['hours_late_written_out']} late, meets it."), "meets the claim threshold"
        else:
            why = ("not delivered" if not deliveries else "on time" if not meets_by else
                   f"delivered {by_record[0]['hours_late_written_out']} late, under the threshold")
            c_text, c_standing = (f"Contract: {promise_words}; claim threshold late by {threshold} hours or more: not met, "
                                  f"{why}."), "recorded"
        rows.append(measure("EX-5", c_standing, c_text, "the customer's contract", item="contract promise",
                            service_level=level, claim_threshold_hours=threshold))

        # EX-6 dangerous goods, only where carried
        if dg_in_table:
            decl = dg["declaration_id"]
            rows.append(measure("EX-6", "safety point",
                                f"{dg['container'] or 'no container'}, class {dg['class']}, {dg['covers']}, "
                                + (f"the terminal's declaration {decl} held." if decl and dg["declaration_as_held"] else
                                   f"by {dg['source']}.")
                                + (" A dangerous goods shipment that is damaged or held goes to the operations controller "
                                   "first." if kind in ("damaged", "held") else ""),
                                dg["source"], item="dangerous goods", dg_class=dg["class"], container=dg["container"],
                                declaration_id=decl))

        # EX-7 earlier exceptions on the lane
        raised_day = date.fromisoformat(raised[:10])
        window_from = (raised_day - timedelta(days=30)).isoformat()
        earlier = sorted((o for o in d().get("fr_shipments", {}).values()
                          if o["id"] != s["id"] and o.get("exception") and o.get("lane") == s.get("lane")
                          and o["exception"]["raised_at"] < raised), key=lambda o: o["exception"]["raised_at"], reverse=True)
        counted = [o for o in earlier if o["exception"]["raised_at"][:10] >= window_from]
        outside = [o for o in earlier if o["exception"]["raised_at"][:10] < window_from]
        repeat = len(counted) >= 3
        e_text = ((f"{plural(len(counted), 'earlier exception')} on the lane counted from {when(window_from)}" if counted
                   else f"No earlier exception on the lane from {when(window_from)}")
                  + (f": {join(o['id'] + ' of ' + when(o['exception']['raised_at'][:10]) for o in counted)}" if counted else "")
                  + (", a repeat on the lane" if repeat else ", not a repeat" if counted else "") + "."
                  + (f" Not counted, raised before {when(window_from)}: "
                     f"{join(o['id'] + ' of ' + when(o['exception']['raised_at'][:10]) for o in outside)}." if outside else "")
                  + " The count never changes the route.")
        rows.append(measure("EX-7", "repeat on the lane" if repeat else "counted", e_text, "the exceptions on the lane",
                            item="earlier exceptions on the lane", counted=[o["id"] for o in counted],
                            outside=[o["id"] for o in outside], window_from=window_from))

        # EX-8 the route, by each record where two disagree, and both ways where a holder is not one of the four
        base = dict(dg_damaged_or_held=dg_in_table and kind in ("damaged", "held"), hold_by_four=holder["hold_not_lifted"]
                    and not holder["rules_silent"], late_open=late_open,
                    damage_or_short=(kind == "damaged") or (kind == "short" and bool(short and short["short_by"] > 0)))
        routes = []
        if holder["rules_silent"]:
            routes = [{"by": "if held by one of the four the rule names", "route": route_of(**{**base, "hold_by_four": True},
                                                                                             meets=False)},
                      {"by": "if not held", "route": route_of(**base, meets=False)}]
        elif times_differ:
            routes = [{"by": b["record"], "route": route_of(**base, meets=b["standing"] == "late" and b["meets_claim_threshold"])}
                      for b in by_record]
        one = route_of(**base, meets=bool(by_record) and by_record[0]["standing"] == "late"
                       and by_record[0]["meets_claim_threshold"])
        also = None
        if base["dg_damaged_or_held"] and base["damage_or_short"]:
            also = ("The damage would also go to the claims team; a damaged dangerous goods shipment goes to the operations "
                    "controller first, and the route stays one.")
        standings = [r["standing"] for r in rows]
        if "rules silent" in standings:
            proposal = SILENT
            route_sentence = ("The rules are silent: " + "; ".join(f"{r['by']}, {ROUTE_WORDS[r['route']]}" for r in routes)
                              + ". Neither is chosen." if routes else "The rules are silent.")
        elif "disagree" in standings:
            proposal = DISAGREE
            route_sentence = ("The records disagree: " + "; ".join(f"by {r['by']}, {ROUTE_WORDS[r['route']]}" for r in routes)
                              + ". Neither is chosen.")
        else:
            proposal = one
            route_sentence = f"EX-8 gives one route: {ROUTE_WORDS[one]}." + (f" {also}" if also else "")
        return {"exception": exc, "contract": contract, "promised": prom, "holder": holder, "dg": dg, "by_record": by_record,
                "estimates": estimates, "late_open": late_open, "open_minutes": open_minutes, "short": short,
                "counted": counted, "outside": outside, "repeat": repeat, "window_from": window_from, "routes": routes,
                "route_one": None if routes else one, "route_sentence": route_sentence, "also": also, "rows": rows,
                "proposal": proposal}

    def whole(s: dict) -> dict:
        m = triage_of(s)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        added = {
            "customer": party_of(d(), s.get("customer_id")),
            "carrier": carrier_text(s),
            "driver": named(d(), s.get("driver_id")) if s.get("driver_id") else None,
            "lane": s.get("lane"),
        }
        if m["exception"] is None:
            return {**received_only(s, DRAFTS), "added_by_the_operator": {**added, "exception_sentence": m["sentence"],
                                                                          "rule_measures": [], "proposal_the_rules_give": None}}
        added.update({
            "customer_contract": m["contract"],
            "promised_time": m["promised"],
            "hours_late_by_record": m["by_record"],
            "still_open_at_least_minutes": m["open_minutes"],
            "still_open_at_least_written_out": hm(m["open_minutes"]) if m["open_minutes"] else None,
            "estimates_not_counted": m["estimates"],
            "holder_worked_out": m["holder"],
            "short_worked_out": m["short"],
            "dangerous_goods_worked_out": m["dg"],
            "earlier_exceptions_on_the_lane": {"window_from": m["window_from"], "window_from_written_out": when(m["window_from"]),
                                               "counted": [o["id"] for o in m["counted"]], "count": len(m["counted"]),
                                               "not_counted_outside_the_window": [o["id"] for o in m["outside"]],
                                               "repeat_on_the_lane": m["repeat"]},
            "routes_by_record": m["routes"],
            "route_worked_out": m["route_one"],
            "route_sentence": m["route_sentence"],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every point of this case.",
            "proposal_the_rules_give": m["proposal"],
            "note": "The system reroutes nothing, opens no claim and tells the customer nothing. The operations controller "
                    "decides a reroute and the claims team opens a claim.",
        })
        return {**received_only(s, DRAFTS), "added_by_the_operator": added}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/exception-rules", "get_exception_rules", "Get the exception rules and the service levels",
         "Read the exception rules EX-1 to EX-9, each with its id and text, the service levels in hours from the actual "
         "collection (express 24, standard 48, economy 72; a contract with delivery appointments takes the appointment as the "
         "promised time) and the claim threshold (late by 24 hours or more; exactly 24 hours meets it). A delivery exactly at "
         "the promised time is on time. It reads only.")
    def get_exception_rules():
        return listing(list(d().get("fr_exception_rules", {}).values()), service_level_hours=SERVICE_HOURS,
                       claim_threshold=f"late by {CLAIM_THRESHOLD_HOURS} hours or more; exactly {CLAIM_THRESHOLD_HOURS} hours "
                                       "meets it")

    @reg(app, "get", "/customer-contracts/{party_id}", "get_freight_contract", "Get one customer's contract with the freight arm",
         "Read one customer's contract with the freight arm by the customer's party id (PTY-1170) or the contract id "
         "(CTR-1170): service_level (express, standard, economy or delivery appointments), service_level_hours, "
         "claim_threshold_hours, authorised_receivers (a list of names, or empty when none is held), the site in words with "
         "its geofence, and in_force_from. Under added_by_the_operator: the customer from the register. A customer with no "
         "contract answers 404 with the id written out. It reads only.")
    def get_freight_contract(party_id: str = Path(..., description="The customer's party id, for example PTY-1176, or the "
                                                                    "contract id CTR-1176.")):
        raw = party_id.strip().upper()
        c = d().get("fr_customer_contracts", {}).get(contract_id(raw) if raw.startswith("PTY-") else raw)
        if c is None:
            raise not_found("customer contract", raw, "The freight system holds no contract for that customer.")
        return {**c, "added_by_the_operator": {"customer": named(d(), c["customer_id"]),
                                               "authorised_receivers_sentence": (
                                                   "The customer's account holds no list of authorised receivers."
                                                   if not c.get("authorised_receivers") else
                                                   f"{plural(len(c['authorised_receivers']), 'authorised receiver')}: "
                                                   f"{join(c['authorised_receivers'])}.")}}

    @reg(app, "get", "/shipments", "list_shipments", "List or search the shipments",
         "List the shipments as held: id, customer_id, carrier_id (a party id, or own fleet), driver_id, vehicle_id, origin, "
         "destination, lane, goods with the count on the transport document, container and size, delivery_appointment, "
         "dangerous_goods, events, site_times, tracker_geofence, proof_of_delivery and exception. Filters, all optional: a "
         "customer or a carrier (party id or words of the name) and words over the id, the lane and the goods, matching any "
         "word. With no filter everything is listed. A search that finds nothing answers 200 with an empty list and a sentence. "
         "Saved triages are not listed: drafts_on_file counts them. It reads only.")
    def list_shipments(customer: str | None = Query(None, description="A party id such as PTY-1170, or words of the name."),
                       carrier: str | None = Query(None, description="A party id such as PTY-1129, or words of the name."),
                       q: str | None = Query(None, description="Words to look for. Any word matches.")):
        want = set(words(q))
        items = [received_only(s, DRAFTS) for s in d().get("fr_shipments", {}).values()
                 if hit_party(s.get("customer_id"), customer) and hit_party(s.get("carrier_id"), carrier)
                 and (not want or want & set(words(f"{s['id']} {s.get('lane')} {(s.get('goods') or {}).get('description')}")))]
        what = looked_for(want, customer=customer, carrier=carrier)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'shipment')}." if items else
                                        f"Looked for: {what}. The freight system holds no shipment that matches."))

    def hit_party(pid: str | None, wanted: str | None) -> bool:
        if not wanted:
            return True
        if (pid or "").upper() == wanted.strip().upper():
            return True
        name = "own fleet" if pid == OWN_FLEET else (party_of(d(), pid) or {}).get("name")
        return bool(set(words(wanted)) & set(words(name)))

    @reg(app, "get", "/shipments/{shipment_id}", "get_shipment", "Get one shipment as held",
         "Read one shipment as held: every field the list gives, each event with its time, place, classifier (actual or "
         "estimated) and the record that gives it, and the exception if one is raised. Under added_by_the_operator: the "
         "customer, the carrier, the driver and the vehicle by name. Nothing is worked out here: the exception triage read does "
         "that. Saved triages are not part of this read: drafts_on_file only counts them. An id the freight system does not "
         "hold answers 404 with the id written out.")
    def get_shipment(shipment_id: str = shp_p):
        s = shipment_or_404(shipment_id)
        return {**received_only(s, DRAFTS), "added_by_the_operator": {
            "customer": named(d(), s.get("customer_id")), "carrier": carrier_text(s),
            "driver": named(d(), s.get("driver_id")) if s.get("driver_id") else None,
            "vehicle": s.get("vehicle_id"), "events_in_order": sorted(s.get("events", []), key=lambda e: e["at"])}}

    @reg(app, "get", "/exceptions", "list_shipment_exceptions", "List or search the shipment exceptions",
         "List the exceptions raised on shipments, newest first: shipment_id, kind (late, damaged, held or short), raised_at, "
         "raised_by, state (open or closed), customer_id, carrier_id, lane and the evidence as held. Filters, all optional: a "
         "shipment id, a customer or a carrier (party id or words of the name), words of the lane (any word matches), a kind "
         "and a state. With no filter every exception is listed. A search that finds nothing answers 200 with an empty list and "
         "a sentence. It works nothing out and changes nothing.")
    def list_shipment_exceptions(shipment: str | None = Query(None, description="A shipment id, for example SHP-7103."),
                                 customer: str | None = Query(None, description="A party id or words of the name."),
                                 carrier: str | None = Query(None, description="A party id or words of the name."),
                                 lane: str | None = Query(None, description="Words of the lane, for example QMNGZ DEP-59."),
                                 kind: str | None = Query(None, description="late, damaged, held or short."),
                                 state: str | None = Query(None, description="open or closed.")):
        lane_words = set(words(lane))
        items = []
        for s in d().get("fr_shipments", {}).values():
            x = s.get("exception")
            if not x:
                continue
            if shipment and s["id"] != shipment.strip().upper():
                continue
            if not (hit_party(s.get("customer_id"), customer) and hit_party(s.get("carrier_id"), carrier)):
                continue
            if lane_words and not lane_words & set(words(s.get("lane"))):
                continue
            if (kind and flat(kind) != flat(x.get("kind"))) or (state and flat(state) != flat(x.get("state"))):
                continue
            items.append({"shipment_id": s["id"], "kind": x.get("kind"), "raised_at": x.get("raised_at"),
                          "raised_by": x.get("raised_by"), "state": x.get("state"), "customer_id": s.get("customer_id"),
                          "carrier_id": s.get("carrier_id"), "lane": s.get("lane"), "evidence": x.get("evidence")})
        items.sort(key=lambda x: x["raised_at"], reverse=True)
        what = looked_for(set(), shipment=shipment, customer=customer, carrier=carrier, lane=lane, kind=kind, state=state)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'exception')}." if items else
                                        f"Looked for: {what}. The freight system holds no exception that matches."))

    @reg(app, "get", "/shipments/{shipment_id}/exception-triage", "get_shipment_exception_triage",
         "Get one shipment with its exception worked out against every exception rule",
         "Read one shipment whole, in one call. First the shipment as held: the customer, carrier, lane, goods with the count on "
         "the transport document, the container, the delivery appointment if any, each event with its time, place, classifier "
         "(actual or estimated) and record, and the exception with its kind, raise time, who raised it and its evidence. Then, "
         "under added_by_the_operator: the customer from the register; the customer's contract; promised_time (EX-2: the actual "
         "collection plus 24, 48 or 72 hours, or the appointment) with a sentence; hours_late_by_record, each actual delivery "
         "by its record with the minutes late (negative when early), the hours late written out and whether it meets the claim "
         "threshold (late by 24 hours or more; exactly 24 hours meets it; a delivery exactly at the promised time is on time); "
         "for a shipment not delivered, still_open_at_least_minutes when the promised time was before the raise time; "
         "estimates_not_counted, each estimated delivery with its minutes after the promise, never counted; holder_worked_out "
         "(EX-4: customs, the terminal, the carrier or the customer from the last actual event or a hold not lifted, or the "
         "sentence that the rules are silent on a hold by another body); short_worked_out (the count at delivery against the "
         "transport document and the difference); dangerous_goods_worked_out (the class from the shipment's entry or the "
         "terminal's declaration for the container, with the class table's words); earlier_exceptions_on_the_lane (those raised "
         "on or after the date 30 days before the raise date, counted, with those outside the window named; three or more are a "
         "repeat); routes_by_record where two records disagree or the rules are silent; route_worked_out (EX-8); rule_measures, "
         "one row per point in the order of the table, each with an item, the rule, a standing in the words of the marks "
         "(recorded, not late, on time, late, still open, meets the claim threshold, safety point, counted, repeat on the lane, "
         "disagree, rules silent), a sentence and a source; proposal_the_rules_give. A shipment with no exception says so. It "
         "reroutes nothing, opens no claim and tells the customer nothing. An id the freight system does not hold answers 404 "
         "with the id written out.")
    def get_shipment_exception_triage(shipment_id: str = shp_p):
        return whole(shipment_or_404(shipment_id))

    @reg(app, "get", "/shipments/{shipment_id}/exception-triages", "list_exception_triages",
         "List the exception triages saved on a shipment",
         "Read every triage saved on one shipment, oldest first, each with its version number, who wrote it and when, its rows, "
         "its proposal and its summary. A saved triage reroutes nothing. With none saved the list is empty and a sentence says "
         "so. An id the freight system does not hold answers 404 with the id written out.")
    def list_exception_triages(shipment_id: str = shp_p):
        s = shipment_or_404(shipment_id)
        items = s.get("triage_drafts", [])
        return listing(items, shipment_id=s["id"], sentence=(f"{plural(len(items), 'triage')} saved on {s['id']}." if items
                                                             else f"No triage is saved on {s['id']}."))

    @reg(app, "post", "/shipments/{shipment_id}/exception-triages", "save_exception_triage",
         "Save a shipment exception triage for the operations controller (draft)",
         "Save the triage of one shipment's exception: one row per point (kind and evidence, promised time, hours late, who "
         "holds it, contract promise, dangerous goods where carried, earlier exceptions on the lane), each with the point, what "
         "the records show, the rule and a mark (recorded, not late, on time, late, still open, meets the claim threshold, "
         "safety point, counted, repeat on the lane, disagree, rules silent), then the proposal (for the operations controller, "
         "a shipment to move; for the claims team, a claim to open; for the customer service team, the customer to be told; for "
         "the operations controller, the records disagree; for the operations controller, the rules do not cover it) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
         "reroutes nothing, opens no claim and tells the customer nothing. Refused with 409, and nothing saved, when no "
         "exception is raised on the shipment; refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the freight system does not hold answers 404 and "
         "nothing is saved.")
    def save_exception_triage(body: ExceptionTriage, shipment_id: str = shp_p):
        s = shipment_or_404(shipment_id)
        if not s.get("exception"):
            raise conflict(f"No exception is raised on {s['id']}: there is nothing to triage. Nothing was saved.")
        v = st.add_draft(s, "triage_drafts", {"shipment_id": s["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "shipment_id": s["id"], "draft": v,
                "message": f"Triage version {v['version']} is saved on {s['id']}. Nothing was rerouted, no claim was opened "
                           "and the customer was told nothing."}

    freight_invoices.register(app, ctx)
    freight_pod.register(app, ctx)
    freight_fleet.register(app, ctx)
    freight_counts.register(app, ctx)
    freight_routes.register(app, ctx)
    freight_coldchain.register(app, ctx)
    decisions.register(app, ctx, KEY)
    return app

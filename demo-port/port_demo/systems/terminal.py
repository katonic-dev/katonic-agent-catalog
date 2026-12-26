"""Terminal: vessel calls with their pre-arrival notices and documents, the berth and call rules BR-1 to BR-9 (Vessel Call
Readiness), and the containers with their events. The other parts register on the same app: the berth and yard plans
(terminal_plan), dangerous goods declarations (terminal_dg), and demurrage and detention disputes (terminal_dnd).

For a call the system works out the hours from the notice received to the estimated arrival, the margins of the length and
the draught against the berth's limits (by each record where two give a draught), the overlap with every other call on the
berth, the manifest's containers with no declaration, and the days each of the line's invoices is past its due date with
whether the account is on hold. The readiness check is saved as a draft. The one change of this part records that a call is
cleared to berth or returned to the shipping line (DA-11). Nothing here allocates a berth or changes a window.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_authority import HARBOUR_DUTY_OFFICER, HARBOUR_MASTER
from ..seed_common import days_between, long_date, usd
from ..seed_registry import location_of, named, read_container_number, vessel_of
from ..seed_terminal_calls import HOLD_AFTER_DAYS, NOTICE_HOURS, account_of_line
from ..seed_terminal_dg import CLASS_TABLE
from . import decisions as dc
from . import terminal_dg, terminal_dnd, terminal_equipment, terminal_plan, terminal_release
from .terminal_shared import (DraftModel, at_text, clean_proposal, hours, join, looked_for, measure, n_text, plural,
                              received_only, standings_sentence, window_text, words)

KEY = "terminal"
TITLE = "Terminal"
LINE = "Vessel calls, the berth plan and yard, dangerous goods declarations, demurrage and detention cases and replies."

DRAFTS = {"readiness_drafts": "vessel_call_readiness_checks"}
MARK = Literal["met", "not met", "does not apply", "disagree", "rules silent", "safety point"]
ALL_MET, DOCUMENTS = "for the harbour master's office, every rule met", "back to the shipping line for documents"
NOT_MET, DISAGREE = "for the harbour master's office, a rule not met", "for the harbour master's office, the records disagree"
SILENT = "for the harbour master's office, the rules do not cover it"
PROPOSAL = Literal["for the harbour master's office, every rule met", "back to the shipping line for documents",
                   "for the harbour master's office, a rule not met", "for the harbour master's office, the records disagree",
                   "for the harbour master's office, the rules do not cover it"]


class ReadinessRow(DraftModel):
    rule: str = Field(..., min_length=1, description="The rule, BR-1 to BR-9, or for a safety point row the container number, "
                                                     "for example ILVU 400501 1.")
    what_the_call_shows: str = Field(..., min_length=1, description=(
        "What the call shows, in one line, with the figures as the system gave them. Where nothing was found, say so in plain "
        "words, for example: no waste notice held."))
    source: str = Field("-", description="The record the fact comes from: the pre-arrival notice, the register, the berth plan, "
                                         "the line's account. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: met, not met, does not apply, disagree, rules silent, safety point.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Readiness(DraftModel):
    rows: list[ReadinessRow] = Field(..., min_length=1, description="One row for each rule BR-1 to BR-9, then one safety point row "
                                                                    "for each container the dangerous goods manifest lists.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the harbour master's office, the rules do not cover it (a rule is silent); for the "
        "harbour master's office, the records disagree; for the harbour master's office, a rule not met (BR-1, BR-2, BR-3, "
        "BR-4 or BR-9); back to the shipping line for documents (only BR-5 to BR-8 not met); for the harbour master's office, "
        "every rule met. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the harbour master's office. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


CLEAR, RETURN = "clear", "return to the line"
NOTHING = "Nothing was cleared or returned."


class CallDecision(dc.DecisionModel):
    decision: Literal["clear", "return to the line"] = Field(..., description=(
        "One of: clear (the vessel may come to its berth), return to the line (the shipping line puts the call right)."))
    reasons: str = Field("", description="Why the call is returned, for example the rules not met. Needed for a return; may be "
                                         "left empty when the vessel is cleared.")
    grounds: str = Field("", description="On what the harbour master clears a vessel where a rule is silent. Needed then, and may "
                                         "be left empty otherwise.")
    decided_by: str = dc.staff_field("harbour duty officer, or harbour master, who alone decides where a rule is silent")
    draft_version: int | None = dc.version_field()
    note: str = dc.note_field()


def parse_day(text: str | None) -> str | None:
    """2026-11-30, PLAN-2026-11-30 or 30 Nov 2026 -> 2026-11-30. None when it cannot be read."""
    raw = str(text or "").strip()
    if raw.upper().startswith("PLAN-"):
        raw = raw[5:]
    if re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}([T ]|$)", raw):  # a day, or a day with its time as the service writes one
        try:
            return datetime.fromisoformat(raw).date().isoformat()
        except ValueError:
            return None
    months = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
              "december")
    parts = raw.replace(",", " ").split()
    name = parts[1].lower().rstrip(".") if len(parts) == 3 else ""
    month = next((i for i, full in enumerate(months, 1) if len(name) >= 3 and full.startswith(name)), None)
    if month and parts[0].isdigit() and parts[2].isdigit():
        try:
            return date(int(parts[2]), month, int(parts[0])).isoformat()
        except ValueError:
            return None
    return None


def margin_sentence(what: str, value: float, limit: float, berth_id: str) -> tuple[str, str]:
    diff = round(limit - value, 1)
    if diff == 0:
        return "met", f"{what} {value:.1f} m against {berth_id}'s maximum {limit:.1f} m: exactly on the limit, which meets the rule."
    if diff > 0:
        return "met", f"{what} {value:.1f} m against {berth_id}'s maximum {limit:.1f} m: {diff:.1f} m under."
    return "not met", f"{what} {value:.1f} m against {berth_id}'s maximum {limit:.1f} m: {-diff:.1f} m over."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The container terminal of the simulated operator at Port Ilvane. It holds the vessel calls with their pre-arrival "
        "notices, departure reports, documents, dangerous goods manifests and stowage plans, and the berth and call rules "
        "BR-1 to BR-9; the berth and yard plans with the plan rules PL-1 to PL-5 and the engineering records of reefer plugs; "
        "the containers with their events, holds and yard slots; the dangerous goods declarations with the operator's simulated "
        "class table and the rules SG-1 to SG-9; and the customer contracts, terminal closures, demurrage and detention "
        "disputes and the charge rules DD-1 to DD-9. The system does the sums and the matching; every check is saved as a "
        "draft. A text that cannot be written as UTF-8 is refused with 422. "
        "Seven operations are changes, refused where a rule forbids them. Six name a member of staff by id, who "
        "holds the role; send_dispute_reply records the reply under the name given for the commercial manager. Nothing "
        "here allocates a berth or moves a container."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.port_today.isoformat()

    call_p = Path(..., description="The vessel call's id, for example VC-5101.")

    def call_or_404(call_id: str) -> dict:
        c = d().get("tm_vessel_calls", {}).get(call_id.strip().upper())
        if c is None:
            raise not_found("vessel call", call_id.strip().upper(), "The terminal holds no vessel call with that id. Nothing "
                                                                    "else was looked up and nothing was saved.")
        return c

    # ------------------------------------------------------------ the readiness measures
    def declaration_for(container: str, call_id: str) -> dict | None:
        for x in d().get("tm_dg_declarations", {}).values():
            if x.get("container") == container and x.get("call_id") == call_id:
                return x
        return None

    def other_calls(c: dict) -> list[dict]:
        return [x for x in d().get("tm_vessel_calls", {}).values() if x["berth_id"] == c["berth_id"] and x["id"] != c["id"]]

    def invoices_worked_out(c: dict) -> tuple[list[dict], bool, dict | None]:
        acc = account_of_line(d(), c.get("line_id"))
        out = []
        for inv in (acc or {}).get("invoices", []):
            if inv.get("paid_on"):
                continue
            past = days_between(inv["due_on"], today())
            out.append({**inv, "due_on_written_out": long_date(inv["due_on"]), "days_past_due": past,
                        "holds_the_account": past >= HOLD_AFTER_DAYS})
        return out, any(x["holds_the_account"] for x in out), acc

    def case_of(c: dict) -> dict:
        vessel = vessel_of(d(), c["vessel_id"]) or {}
        berth = location_of(d(), c["berth_id"]) or {}
        notice = c.get("pre_arrival_notice") or {}
        report = c.get("departure_report")
        docs = c.get("documents") or {}
        rows: list[dict] = []

        # BR-1
        h = hours(notice["received_at"], c["estimated_arrival"])
        if h >= NOTICE_HOURS:
            tail = " Exactly 24 hours meets the rule." if h == NOTICE_HOURS else ""
            rows.append(measure("BR-1", "met", f"The notice was received on {at_text(notice['received_at'])}, {n_text(h)} hours "
                                               f"before the estimated arrival on {at_text(c['estimated_arrival'])}.{tail}",
                                "the pre-arrival notice", hours_before_arrival=h))
        else:
            rows.append(measure("BR-1", "not met", f"The notice was received on {at_text(notice['received_at'])}, {n_text(h)} hours "
                                                   f"before the estimated arrival on {at_text(c['estimated_arrival'])}: "
                                                   f"{n_text(round(NOTICE_HOURS - h, 1))} hours short of 24.",
                                "the pre-arrival notice", hours_before_arrival=h, hours_short=round(NOTICE_HOURS - h, 1)))
        # BR-2
        standing, sentence = margin_sentence(f"Length overall of {vessel.get('name')} ({c['vessel_id']})",
                                             vessel.get("length_overall_m", 0.0), berth.get("maximum_length_m", 0.0), c["berth_id"])
        length_margin = round(berth.get("maximum_length_m", 0.0) - vessel.get("length_overall_m", 0.0), 1)
        rows.append(measure("BR-2", standing, sentence, "the register", margin_m=length_margin))
        # BR-3, by each record that gives a draught
        records = [("the pre-arrival notice", notice.get("arrival_draught_m"))]
        if report and report.get("draught_m") is not None and report["draught_m"] != notice.get("arrival_draught_m"):
            records.append((f"the departure report from {report.get('port')}", report["draught_m"]))
        draughts = []
        for source, value in records:
            s, text = margin_sentence(f"By {source}, the arrival draught", value, berth.get("maximum_draught_m", 0.0), c["berth_id"])
            draughts.append({"record": source, "draught_m": value, "margin_m": round(berth.get("maximum_draught_m", 0.0) - value, 1),
                             "standing": s, "sentence": text})
        if len({x["standing"] for x in draughts}) > 1:
            rows.append(measure("BR-3", "disagree", " ".join(x["sentence"] for x in draughts) + " The records give different "
                                "draughts and the rule falls a different way on each; both stand and neither is chosen.",
                                join(x["record"] for x in draughts), by_record=draughts))
        else:
            rows.append(measure("BR-3", draughts[0]["standing"], " ".join(x["sentence"] for x in draughts),
                                join(x["record"] for x in draughts), by_record=draughts))
        # BR-4
        overlaps, touching, near = [], [], []
        for o in other_calls(c):
            start, end = max(o["estimated_arrival"], c["estimated_arrival"]), min(o["estimated_departure"], c["estimated_departure"])
            if end > start:
                overlaps.append({"call_id": o["id"], "vessel": named(d(), o["vessel_id"]), "hours": hours(start, end),
                                 "from": start, "to": end, "window_written_out": window_text(start, end)})
            elif o["estimated_departure"] == c["estimated_arrival"] or o["estimated_arrival"] == c["estimated_departure"]:
                touching.append(o)
            if abs(hours(o["estimated_departure"], c["estimated_arrival"])) <= 48 or \
                    abs(hours(c["estimated_departure"], o["estimated_arrival"])) <= 48 or end > start:
                near.append({"call_id": o["id"], "vessel": named(d(), o["vessel_id"]),
                             "window_written_out": window_text(o["estimated_arrival"], o["estimated_departure"])})
        if overlaps:
            text = " ".join(f"{plural(x['hours'], 'hour')} of overlap with {x['call_id']} ({x['vessel']}), "
                            f"{x['window_written_out']}." for x in overlaps)
            rows.append(measure("BR-4", "not met", text, "the berth plan", overlaps=overlaps))
        else:
            parts = [f"No other call on {c['berth_id']} overlaps the window "
                     f"{window_text(c['estimated_arrival'], c['estimated_departure'])}."]
            for o in touching:
                if o["estimated_departure"] == c["estimated_arrival"]:
                    parts.append(f"{o['id']} ends at {o['estimated_departure'][11:16]} on {long_date(o['estimated_departure'])}, "
                                 f"the hour {c['id']} starts: a window that starts at the hour another ends does not overlap.")
                else:
                    parts.append(f"{o['id']} starts at {o['estimated_arrival'][11:16]} on {long_date(o['estimated_arrival'])}, "
                                 f"the hour {c['id']} ends: no overlap.")
            rows.append(measure("BR-4", "met", " ".join(parts), "the berth plan", overlaps=[]))
        # BR-5
        manifest = c.get("dangerous_goods_manifest", [])
        listed = []
        for m in manifest:
            decl = declaration_for(m["container"], c["id"])
            listed.append({"container": m["container"], "class": m["class"],
                           "covers": CLASS_TABLE.get(m["class"], {}).get("covers", "not in the class table"),
                           "declaration_id": decl["id"] if decl else None})
        none_held = [x["container"] for x in listed if not x["declaration_id"]]
        if not manifest:
            rows.append(measure("BR-5", "does not apply", "The dangerous goods manifest lists no container.",
                                "the dangerous goods manifest", without_declaration=[]))
        elif none_held:
            rows.append(measure("BR-5", "not met", f"No declaration is held for {join(none_held)}, of the "
                                                   f"{plural(len(manifest), 'container')} the manifest lists.",
                                "the dangerous goods manifest", without_declaration=none_held))
        else:
            rows.append(measure("BR-5", "met", (f"A declaration is held for each of the {len(manifest)} containers the manifest "
                                                "lists." if len(manifest) > 1 else "A declaration is held for the one container the "
                                                "manifest lists."), "the dangerous goods manifest", without_declaration=[]))
        # BR-6
        crew = docs.get("crew_list")
        if not crew:
            rows.append(measure("BR-6", "not met", "No crew list is held.", "the call's documents"))
        elif crew.get("for_call") != c["id"]:
            rows.append(measure("BR-6", "not met", f"The crew list held is dated for {crew['for_call']}, an earlier call of the "
                                                   "vessel, not for this call.", "the call's documents", dated_for=crew["for_call"]))
        else:
            rows.append(measure("BR-6", "met", f"A crew list dated for {c['id']} is held.", "the call's documents",
                                dated_for=c["id"]))
        # BR-7
        clearance = docs.get("port_clearance")
        if not c.get("previous_port"):
            rows.append(measure("BR-7", "rules silent", f"The notice gives the previous port as \"{notice.get('previous_port_given')}\". "
                                                        "BR-7 names a clearance from the previous port and the vessel has no "
                                                        "previous port: the rules do not say what holds here.",
                                "the pre-arrival notice"))
        elif not clearance:
            rows.append(measure("BR-7", "not met", f"No port clearance from {c['previous_port']} is held.", "the call's documents"))
        elif clearance.get("port") != c["previous_port"]:
            rows.append(measure("BR-7", "not met", f"The port clearance held is from {clearance.get('port')}, not from the "
                                                   f"previous port {c['previous_port']}.", "the call's documents"))
        else:
            rows.append(measure("BR-7", "met", f"A port clearance from {c['previous_port']} is held.", "the call's documents"))
        # BR-8
        waste = docs.get("waste_notice")
        rows.append(measure("BR-8", "met", f"A waste notice is held. Delivered at the port: {waste['delivered_at_the_port']}. "
                                           f"Kept on board: {waste['kept_on_board']}.", "the call's documents") if waste else
                    measure("BR-8", "not met", "No waste notice is held.", "the call's documents"))
        # BR-9
        invs, on_hold, acc = invoices_worked_out(c)
        line = named(d(), c.get("line_id"))
        if acc is None or not invs:
            new = " The account is new and holds no invoice." if acc is not None and not acc.get("invoices") else ""
            rows.append(measure("BR-9", "met", f"{line} has no unpaid invoice with the operator; the account is not on hold.{new}",
                                "the line's account", on_hold=False))
        else:
            parts = [f"Invoice {x['number']} of {usd(x['amount'])} for {x['for']}, due {x['due_on_written_out']}, unpaid, "
                     f"{plural(x['days_past_due'], 'day')} past its due date" for x in invs]
            if on_hold:
                text = "; ".join(parts) + f". An invoice unpaid {HOLD_AFTER_DAYS} days or more after its due date holds the account: on hold."
            else:
                short = min(HOLD_AFTER_DAYS - x["days_past_due"] for x in invs)
                text = "; ".join(parts) + (f". The hold starts at {HOLD_AFTER_DAYS} days; "
                                           f"{plural(short, 'day')} short of it, the account is not on hold.")
            rows.append(measure("BR-9", "not met" if on_hold else "met", text, "the line's account", on_hold=on_hold))
        rule_rows = list(rows)
        # the safety point rows
        for x in listed:
            held = f"declaration {x['declaration_id']} held" if x["declaration_id"] else "declaration none held"
            rows.append(measure("BR-5", "safety point", f"{x['container']}: class {x['class']} ({x['covers']}), {held}, by the "
                                                        "dangerous goods manifest.", "the dangerous goods manifest",
                                item=x["container"], dangerous_goods_class=x["class"], declaration_id=x["declaration_id"]))
        standing = {m["rule"]: m["standing"] for m in rule_rows}
        if "rules silent" in standing.values():
            proposal = SILENT
        elif "disagree" in standing.values():
            proposal = DISAGREE
        elif any(standing[r] == "not met" for r in ("BR-1", "BR-2", "BR-3", "BR-4", "BR-9")):
            proposal = NOT_MET
        elif any(standing[r] == "not met" for r in ("BR-5", "BR-6", "BR-7", "BR-8")):
            proposal = DOCUMENTS
        else:
            proposal = ALL_MET
        return {"rows": rows, "standing": standing, "proposal": proposal, "h": h, "length_margin": length_margin,
                "draughts": draughts, "overlaps": overlaps, "near": near, "listed": listed, "none_held": none_held,
                "invoices": invs, "on_hold": on_hold, "vessel": vessel, "berth": berth}

    def readiness_whole(c: dict) -> dict:
        m = case_of(c)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        return {**received_only(c, DRAFTS), "added_by_the_operator": {
            "day_of_the_check": long_date(today()),
            "vessel": m["vessel"], "line": named(d(), c.get("line_id")), "berth": m["berth"],
            "window_written_out": window_text(c["estimated_arrival"], c["estimated_departure"]),
            "notice_received_written_out": at_text(c["pre_arrival_notice"]["received_at"]),
            "hours_notice_to_arrival": m["h"],
            "length_margin_m": m["length_margin"],
            "draught_by_record": m["draughts"],
            "other_calls_on_the_berth": m["near"],
            "overlaps": m["overlaps"],
            "manifest_containers": m["listed"],
            "manifest_containers_without_declaration": m["none_held"],
            "unpaid_invoices": m["invoices"],
            "account_on_hold": m["on_hold"],
            "rule_measures": m["rows"],
            "standing_by_rule": m["standing"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every rule of this call.",
            "proposal_the_rules_give": m["proposal"],
            "note": "This read clears no vessel and allocates no berth. The harbour master's office decides.",
        }}

    # ------------------------------------------------------------ rules
    @reg(app, "get", "/berth-rules", "get_berth_rules", "Get the berth and call rules",
         "Read the berth and call rules BR-1 to BR-9, each with its id and text, and the berths' limits from the register "
         "(maximum length, maximum draught, cranes each takes). Exactly 24 hours of notice meets BR-1; a length or draught equal "
         "to the maximum meets BR-2 and BR-3; a window that starts at the hour another ends does not overlap (BR-4); an invoice "
         "unpaid 30 days or more after its due date holds the account and 29 days does not (BR-9). It reads only.")
    def get_berth_rules():
        rules = list(d().get("tm_berth_rules", {}).values())
        return listing(rules, berths=[x for x in d().get("rg_locations", {}).values() if x.get("kind") == "berth"])

    # ------------------------------------------------------------ vessel calls
    @reg(app, "get", "/vessel-calls", "list_vessel_calls", "List or search the vessel calls",
         "List the vessel calls as held: id, vessel_id, line_id, berth_id, estimated_arrival, estimated_departure, "
         "previous_port, purpose, cranes_planned, berth_booked_at, status (departed, expected, in port on the operator date), "
         "the pre-arrival notice, the departure report, the documents, the dangerous goods manifest, the stowage plan "
         "and, once the call is cleared or returned, the decision. Filters, all optional: a vessel, a line, a berth, a date "
         "(2026-12-01 or 1 Dec 2026: calls whose window touches that "
         "day) and words over the id, the vessel's name and the previous port, matching any word. A search that finds nothing "
         "answers 200 with an empty list and a sentence. Saved readiness checks are not listed: drafts_on_file counts them. It "
         "reads only.")
    def list_vessel_calls(vessel_id: str | None = Query(None, description="Only calls of this vessel, for example VSL-201."),
                          line_id: str | None = Query(None, description="Only calls of this shipping line, for example PTY-1102."),
                          berth_id: str | None = Query(None, description="Only calls on this berth, for example BER-32."),
                          on: str | None = Query(None, description="Only calls whose window touches this date, for example 2026-12-01."),
                          q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        day = parse_day(on) if on else None
        items = []
        for c in d().get("tm_vessel_calls", {}).values():
            if vessel_id and c["vessel_id"] != vessel_id.strip().upper():
                continue
            if line_id and c.get("line_id") != line_id.strip().upper():
                continue
            if berth_id and c["berth_id"] != berth_id.strip().upper():
                continue
            if on and not (day and c["estimated_arrival"][:10] <= day <= c["estimated_departure"][:10]):
                continue
            vessel = vessel_of(d(), c["vessel_id"]) or {}
            if want and not want & set(words(f"{c['id']} {c['vessel_id']} {vessel.get('name', '')} {c.get('previous_port') or ''}")):
                continue
            items.append(received_only(c, DRAFTS))
        what = looked_for(want, vessel=vessel_id, line=line_id, berth=berth_id, date=on)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The terminal holds no vessel call that matches."))

    @reg(app, "get", "/vessel-calls/{call_id}", "get_vessel_call", "Get one vessel call as held",
         "Read one vessel call as held: id, vessel_id, line_id, berth_id, estimated_arrival, estimated_departure, "
         "previous_port, purpose, cranes_planned, berth_booked_at, status, pre_arrival_notice (received_at, arrival_draught_m, "
         "previous_port_given), departure_report (port, draught_m, sent_at; empty with no previous port), documents (crew_list "
         "with the call it is dated for, port_clearance with its port, waste_notice; empty when not held), "
         "dangerous_goods_manifest (container and class), stowage_plan (container, class, position on board in metres) and, once "
         "the call is cleared or returned, decision. "
         "Nothing is worked out here: the readiness read does that. Saved readiness checks are not part of this read: "
         "drafts_on_file only counts them. An id the terminal does not hold answers 404 with the id written out.")
    def get_vessel_call(call_id: str = call_p):
        return received_only(call_or_404(call_id), DRAFTS)

    @reg(app, "get", "/vessel-calls/{call_id}/readiness", "get_vessel_call_readiness",
         "Get one vessel call with every berth and call rule measured",
         "Read one vessel call whole, in one call. First the call as held. Then, under added_by_the_operator: the vessel from "
         "the register with its length overall, the line, the berth with its limits, the window written out, the time the "
         "notice was received; hours_notice_to_arrival (whole and part hours); length_margin_m (the berth's maximum less the "
         "length; 0.0 is exactly on the limit and meets the rule); draught_by_record (the arrival draught by the pre-arrival "
         "notice, and by the departure report where it gives a different one, each with its margin and standing); "
         "other_calls_on_the_berth within 48 hours and overlaps (each with the hours and times; a window that starts at the hour "
         "another ends does not overlap); manifest_containers with class and declaration or none, and those without a "
         "declaration; unpaid_invoices with days_past_due and whether each holds the account (30 days or more holds it, 29 does "
         "not) and account_on_hold; rule_measures, one per rule BR-1 to BR-9 with a standing in the words of the marks (met, "
         "not met, does not apply, disagree, rules silent), a sentence and a source, then one safety point row for each "
         "manifest container; standing_by_rule; rules_silent_sentence; proposal_the_rules_give, in the order of the proposals. "
         "It clears no vessel and allocates no berth. An id the terminal does not hold answers 404 with the id written out.")
    def get_vessel_call_readiness(call_id: str = call_p):
        return readiness_whole(call_or_404(call_id))

    @reg(app, "get", "/vessel-calls/{call_id}/readiness-checks", "list_vessel_call_readiness_checks",
         "List the readiness checks saved on a vessel call",
         "Read every readiness check saved on one call, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An id the terminal does "
         "not hold answers 404 with the id written out.")
    def list_vessel_call_readiness_checks(call_id: str = call_p):
        c = call_or_404(call_id)
        items = c.get("readiness_drafts", [])
        return listing(items, call_id=c["id"], sentence=(f"{plural(len(items), 'readiness check')} saved on {c['id']}." if items
                                                         else f"No readiness check is saved on {c['id']}."))

    @reg(app, "post", "/vessel-calls/{call_id}/readiness-checks", "save_vessel_call_readiness",
         "Save a vessel call readiness check for the harbour master's office (draft)",
         "Save the readiness check of one call: one row per rule BR-1 to BR-9 and one safety point row per container the "
         "dangerous goods manifest lists, each with what the call shows, the source and a mark (met, not met, does not apply, "
         "disagree, rules silent, safety point), then the proposal (for the harbour master's office, every rule met; back to "
         "the shipping line for documents; for the harbour master's office, a rule not met; for the harbour master's office, "
         "the records disagree; for the harbour master's office, the rules do not cover it) and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It clears no vessel, "
         "allocates no berth and changes nothing on the call. Refused with 422, and nothing saved, when a mark or the proposal "
         "is not one of the words above or no row is sent. An id the terminal does not hold answers 404 and nothing is saved.")
    def save_vessel_call_readiness(body: Readiness, call_id: str = call_p):
        c = call_or_404(call_id)
        v = st.add_draft(c, "readiness_drafts", {"call_id": c["id"], "rows": [x.model_dump() for x in body.rows],
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "call_id": c["id"], "draft": v,
                "message": f"Readiness check version {v['version']} is saved on {c['id']}. No vessel was cleared and no berth "
                           "was changed."}

    @reg(app, "post", "/vessel-calls/{call_id}/clearance", "decide_vessel_call",
         "Clear a vessel to berth or return the call to the line (change)",
         "Record the harbour master's office's decision on one vessel call: clear, or return to the line. This is a change made in "
         "the name of a member of staff, not for an agent. It writes the decision on the call with who decided, the role, the "
         "date, the version of the saved readiness check it rests on, the reasons and the grounds. It allocates no berth and "
         "changes no window and no document. The harbour duty officer or the harbour master decides; where a rule is silent, the "
         "harbour master alone. A decision is made once. Refused with 404 when the call or the member of staff is not held. "
         "Refused with 409, and nothing changed: the person holds neither role (DA-1); the call is already cleared or returned "
         "(DA-2); the vessel is in port on the operator date or departed (DA-11); no readiness check is saved, the version named is not "
         "saved, or its proposal is not the one the rules give at that moment (DA-3); clear while a rule BR-1 to BR-9 is not met "
         "or the records disagree, whoever asks (DA-11); a rule is silent and the person is not the harbour master (DA-11); "
         "return while every rule is met or does not apply, since there is nothing to put right (DA-11). Refused with 422 when a return "
         "gives no reasons, when the harbour master clears where a rule is silent and gives no grounds, when no staff id is given, "
         "a blank one included, or when the decision is not one of the two.")
    def decide_vessel_call(body: CallDecision, call_id: str = call_p):
        with st.lock:
            c = call_or_404(call_id)
            person = dc.holder(d(), body.decided_by, (HARBOUR_DUTY_OFFICER, HARBOUR_MASTER), NOTHING)
            dc.once(c["id"], c.get("decision"), "decided", NOTHING)
            if c["status"] != "expected":
                raise dc.refused(f"{c['id']} is {c['status']}, by its window "
                                 f"{window_text(c['estimated_arrival'], c['estimated_departure'])}: a call is decided before the "
                                 "vessel arrives (DA-11).", NOTHING)
            m = case_of(c)
            draft = dc.standing_draft(c["id"], c.get("readiness_drafts", []), body.draft_version, m["proposal"],
                                      "vessel call readiness check", NOTHING)
            rows = [r for r in m["rows"] if r["standing"] != "safety point"]
            against = [r for r in rows if r["standing"] in ("not met", "disagree")]
            silent = [r for r in rows if r["standing"] == "rules silent"]
            if body.decision == CLEAR and against:
                why = " ".join(f"{r['rule']} {r['standing']}: {r['sentence']}" for r in against)
                raise dc.refused(f"{c['id']} is cleared only with every rule met or not applying (DA-11). {why}", NOTHING)
            if silent and person["role"] != HARBOUR_MASTER:
                why = " ".join(f"{r['rule']} rules silent: {r['sentence']}" for r in silent)
                raise dc.refused(f"Where a rule is silent the harbour master decides, and {dc.person_text(person)} is the "
                                 f"{person['role']} (DA-11). {why}", NOTHING)
            if body.decision == RETURN and not against and not silent:
                raise dc.refused(f"Every rule BR-1 to BR-9 is met by {c['id']} or does not apply to it: there is nothing for the "
                                 "line to put right (DA-11).", NOTHING)
            if body.decision == RETURN:
                dc.needed(body.reasons, f"Reasons are needed to return {c['id']} to the line.", NOTHING)
            elif silent:
                dc.needed(body.grounds, f"Grounds are needed to clear {c['id']}: {join(r['rule'] for r in silent)} is silent "
                                        "(DA-11).", NOTHING)
            c["decision"] = dc.signed(person, "decided", today(), decision=body.decision, draft_version=draft["version"],
                                      reasons=body.reasons, grounds=body.grounds, note=body.note)
            st.save()
            done = "cleared to berth" if body.decision == CLEAR else "returned to the line"
            return {"applied": True, "kind": "change", "call_id": c["id"], "decision": c["decision"],
                    "message": f"{c['id']} is {done} by {dc.person_text(person)}, the {person['role']}, on readiness check version "
                               f"{draft['version']}. No berth was allocated and no window changed."}

    # ------------------------------------------------------------ containers
    def container_whole(x: dict) -> dict:
        number = read_container_number(x["id"])
        events = [{**e, "at_written_out": at_text(e["at"])} for e in x.get("events", [])]
        gone = any(e.get("event") in ("gate out", "loaded") for e in x.get("events", []))
        came = any(e.get("event") in ("discharged", "gated in") for e in x.get("events", []))
        holds = [{**h, "placed_written_out": at_text(h["placed_at"]),
                  "lifted_written_out": at_text(h["lifted_at"]) if h.get("lifted_at") else "not lifted"} for h in x.get("holds", [])]
        return {**x, "added_by_the_operator": {
            "check_digit_right": number["check_digit_right"], "check_digit_sentence": number["sentence"],
            "customer": named(d(), x.get("customer_id")),
            "events_written_out": events, "holds_written_out": holds,
            "in_the_terminal": came and not gone,
            "where": (f"In {x['yard']['block_id']}, slot {x['yard']['slot']}." if came and not gone and x.get("yard") else
                      "Gone out of the terminal." if gone else "Not yet in the terminal.")}}

    @reg(app, "get", "/containers", "list_containers", "List or search the containers",
         "List the containers the terminal holds: id (the container number, for example ILVU 400311 1), size, kind, full, "
         "direction (import or export), customer_id, call_id, dangerous_goods (class and declaration, or empty), yard (block, "
         "slot and position in metres, or empty), events (discharged, gated in, gate out by each gate record, empty returned) "
         "and holds (customs or terminal, what for, placed and lifted). Filters, all optional: a yard block, a customer, a call "
         "and words over the number, matching any word. A search that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_containers(block_id: str | None = Query(None, description="Only containers whose slot is in this block, for example BLK-D2."),
                        customer_id: str | None = Query(None, description="Only containers of this customer, for example PTY-1114."),
                        call_id: str | None = Query(None, description="Only containers of this call, for example VC-5141."),
                        q: str | None = Query(None, description="Words or digits of the number. Any word matches.")):
        want = set(words(q))
        items = [x for x in d().get("tm_containers", {}).values()
                 if (not block_id or (x.get("yard") or {}).get("block_id") == block_id.strip().upper())
                 and (not customer_id or x.get("customer_id") == customer_id.strip().upper())
                 and (not call_id or x.get("call_id") == call_id.strip().upper())
                 and (not want or want & set(words(x["id"])) or any(w in x["id"].replace(" ", "").lower() for w in want))]
        what = looked_for(want, block=block_id, customer=customer_id, call=call_id)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The terminal holds no container that matches."))

    @reg(app, "get", "/containers/{container_number}", "get_container", "Get one container with its events",
         "Read one container by its number, written with or without spaces (ILVU 400311 1 or ILVU4003111): the container as "
         "held, and under added_by_the_operator whether its check digit is right, the customer by name, each event and hold "
         "with its time written out, whether it is in the terminal by its events, and where. A number the terminal does not "
         "hold answers 404 with the number written out.")
    def get_container(container_number: str = Path(..., description="The container number, for example ILVU 410234 6.")):
        read = read_container_number(container_number)
        x = d().get("tm_containers", {}).get(read["written"] or "")
        if x is None:
            raise not_found("container", read["written"] or container_number.strip(),
                            "The terminal holds no container with that number. Nothing else was looked up.")
        return container_whole(x)

    terminal_plan.register(app, ctx)
    terminal_dg.register(app, ctx)
    terminal_dnd.register(app, ctx)
    terminal_release.register(app, ctx)
    terminal_equipment.register(app, ctx)
    dc.register(app, ctx, KEY)
    return app

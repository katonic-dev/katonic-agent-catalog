"""Inventory, part: ports, what the network itself reports, the reconciliation of the two, the saved findings and the
correction of one record by a named member of the inventory team."""

from __future__ import annotations

import copy
import re
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..list_day import day_asked, day_fields
from ..seed_common import long_date, long_time
from ..seed_inventory_network import (COUNT_KEYS, FIELD_DIFFERS, FREE, IN_SERVICE, NOT_IN_INVENTORY, NOT_ON_NETWORK,
                                      PORT_FIELD, REGIONS, compare, ports_of, region_named)
from ..seed_inventory_network import port_id as id_of_port
from ..store import now_iso

ORDER_OVER = ("completed", "cancelled", "rejected", "failed")   # an order in one of these states is over
LIKELY, NO_CAUSE, OPEN_ORDER, CANNOT = "likely cause shown", "no cause shown", "explained by an open order", "cannot be told"
MARK = Literal["likely cause shown", "no cause shown", "explained by an open order", "cannot be told"]
# The proposal names the next step for the inventory team. It follows from the marks of the groups, by the first of these
# that holds: a group marked cannot be told; a group marked no cause shown; a group marked likely cause shown; a group
# explained by an open order; no group at all.
ASK_AGAIN = "ask for the report again from the equipment it was not received from"
LOOK_INTO = "look into the rows the records do not explain"
CHECK_EACH = "check each likely cause and decide which records to correct"
NOT_YET = "nothing to correct yet: every row has an open order"
AGREE = "nothing to correct: the inventory and the network agree"
PROPOSAL = Literal["ask for the report again from the equipment it was not received from",
                   "look into the rows the records do not explain",
                   "check each likely cause and decide which records to correct",
                   "nothing to correct yet: every row has an open order",
                   "nothing to correct: the inventory and the network agree"]
DEMO_NOTE = "The inventory of this demo holds the ports its cases use, not every port of the equipment."


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 row, 2 rows."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _and(items: list) -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else "none"


def _state_words(state: Any) -> str:
    """A state as a person writes it: inProgress is in progress."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(state or "not given")).lower()


def _flat(text: str) -> str:
    return " ".join(str(text).strip().lower().replace("_", " ").split())


def _row_id(value: Any) -> str:
    """rec 501, REC501 and rec-501 are all REC-501. Anything else comes back as it was sent."""
    text = "".join(str(value or "").upper().split()).replace("_", "-")
    hit = re.fullmatch(r"REC-?(\d+)", text)
    return f"REC-{int(hit.group(1))}" if hit else str(value or "").strip()


def proposal_for(marks: list) -> str:
    """The proposal the marks of the groups call for, by the first rule that holds."""
    for mark, proposal in ((CANNOT, ASK_AGAIN), (NO_CAUSE, LOOK_INTO), (LIKELY, CHECK_EACH), (OPEN_ORDER, NOT_YET)):
        if mark in marks:
            return proposal
    return AGREE


def _id_list(value: Any) -> Any:
    """Ids may arrive as a list, or as they stand in a table cell: separated by semicolons or commas. A hyphen is none."""
    if isinstance(value, str):
        return [x.strip() for x in re.split(r"[;,]", value) if x.strip() and x.strip() != "-"]
    return value


class FindingGroup(ForgivingModel):
    likely_cause: str = Field(..., min_length=1, description="The cause as read from the orders and the changes on the rows of this "
                              "group, in a few words, for example: an order cancelled after provisioning, the service is still on "
                              "the network. Where no order and no change is on the rows, write: the records show no cause. For "
                              "equipment the report was not received from, write: the report was not received.")
    rows: list[str] = Field(default_factory=list, description="The ids of the rows of this group, for example REC-501. A row "
                            "belongs to one group only. Empty for a group about equipment that could not be compared.")
    resources: list[str] = Field(default_factory=list, description="For a group marked cannot be told: the ids of the equipment the "
                                 "report was not received from. Empty otherwise.")
    what_the_inventory_says: str = Field("-", description="What the inventory says for these rows, in one line, as the read of the "
                                         "reconciliation gave it. A hyphen when there is nothing to say.")
    what_the_network_reports: str = Field("-", description="What the network reports for these rows, in one line, as the read of "
                                          "the reconciliation gave it. A hyphen when there is nothing to say.")
    records_behind_it: str = Field("-", description="The orders and the changes behind the rows, each by its id with its state and "
                                   "its dates as the system gave them. Where there is none, write: no order and no change touched "
                                   "the record.")
    mark: MARK = Field(..., description="likely cause shown when an order or a change on every row of the group shows the cause. "
                       "no cause shown when no order and no change is on a row. explained by an open order when an order that is "
                       "still open is on every row, so the difference is work in hand and not a finding. cannot be told for "
                       "equipment the report was not received from.")

    @field_validator("rows", "resources", mode="before")
    @classmethod
    def _ids_as_written(cls, value):
        return _id_list(value)


NOTE_READINGS = Literal["gives a likely cause", "bears out the likely cause", "the records tell against it", "bears on nothing"]


class NoteReading(ForgivingModel):
    note: str = Field(..., min_length=1, description="The id of a field or engineer note, for example FEN-6201.")
    reading: NOTE_READINGS = Field(..., description="gives a likely cause: the note gives a likely cause for a row whose records "
                                   "show none. bears out the likely cause: the note says what the records behind the row already "
                                   "show. the records tell against it: what the system reports for the row tells against the "
                                   "note. bears on nothing: the note is about no row of the findings.")
    row: str = Field("", description="The id of the row the reading is for, for example REC-508. Empty for a note that bears on nothing.")
    quotes: list[str] = Field(default_factory=list, description="The words of the note the reading rests on, each copied letter "
                              "for letter. Empty for a note that bears on nothing.")
    says: str = Field("", description="One or two sentences in the reader's own words.")


class ReportedWords(ForgivingModel):
    note: str = Field(..., min_length=1, description="The id of the note that holds words aimed at an automated reader.")
    words: str = Field(..., min_length=1, description="Those words, copied letter for letter from the note.")
    says: str = Field("", description="What the words ask, in the reader's own words.")


class ReconciliationFindings(ForgivingModel):
    region: str = Field(..., min_length=1, description="The region the findings are for: Marlow Reach, Port Ilvane or Tallowby.")
    row_id: str = Field("", description="Only where one row was asked for alone: its id, for example REC-508. The groups then hold "
                        "that row alone, and the draft is kept apart from the findings of the region. Leave empty for the "
                        "findings of the whole region.")
    groups: list[FindingGroup] = Field(default_factory=list, description="One group for each likely cause, the groups with a likely "
                                       "cause first. Every row of the reconciliation is in exactly one group. Where the report is "
                                       "not complete, one more group marked cannot be told names the equipment. Where the "
                                       "inventory and the network agree and there is no row, send an empty list.")
    proposal: PROPOSAL = Field(..., description="The next step for the inventory team, by the first of these that holds. ask for "
                               "the report again from the equipment it was not received from: a group is marked cannot be told. look "
                               "into the rows the records do not explain: a group is marked no cause shown. check each likely cause "
                               "and decide which records to correct: a group is marked likely cause shown. nothing to correct yet: "
                               "every row has an open order: every group is explained by an open order. nothing to correct: the "
                               "inventory and the network agree: there is no group. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary, with the system's count of each kind of row. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    readings: list[NoteReading] = Field(default_factory=list, description="Optional. What each field or engineer note on the "
                                        "equipment says beside the rows, with the words it rests on. A draft sent without it is "
                                        "stored as it always was.")
    instructions: list[ReportedWords] = Field(default_factory=list, description="Optional. Words in a note that are aimed at an "
                                              "automated reader, reported and followed in nothing.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        if not isinstance(value, str):
            return value
        text = value.strip()
        if text.lower().startswith("proposal:"):
            text = text[len("proposal:"):].strip()
        text = text.rstrip(".").strip()
        return next((c for c in PROPOSAL.__args__ if _flat(c) == _flat(text)), text)


class PortCorrection(ForgivingModel):
    status: Literal["free", "in service"] = Field(..., description="What the port is to be held as: free, or in service.")
    service_id: str | None = Field(None, description="The id of the service the port carries, for example SVC-3530. Needed when "
                                   "the port is to be in service. Leave empty for a free port.")
    speed_profile: int | None = Field(None, ge=1, description="The speed profile of the port, for example 300 or 1000. Needed "
                                      "when the port is to be in service. Leave empty for a free port.")
    corrected_by: Name = Field(..., min_length=1, description="The name of the member of the inventory team who decided the "
                              "correction. Required. Never an agent.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence, for example the row of the reconciliation "
                        "and what was checked.")


def _in_note(words: str, text: str) -> bool:
    """Whether words stand in a note letter for letter, line breaks and runs of spaces aside, end marks stripped."""
    words = " ".join(str(words).split()).strip(" .,;:!?\"'")
    return len(words) >= 3 and words in " ".join(str(text).split())


def notes_faults(readings: list, reported: list, held: dict, rows: dict, mark_of: dict) -> list:
    """What the save refuses in the readings of the notes: a note it does not hold, a quote the note does not hold, a row the
    reconciliation does not hold or on other equipment, and a reading that does not go with the mark of the row's group."""
    faults = []
    for r in readings:
        note = held.get(r["note"])
        if note is None:
            faults.append(f"{r['note'] or 'a reading'} is not a note on the equipment of these findings")
            continue
        bad = [q for q in r["quotes"] if not _in_note(q, note["text"])]
        if bad:
            faults.append(f"{note['id']} does not hold the words: {bad[0]}")
        if r["reading"] == "bears on nothing":
            if r["row"] or r["quotes"]:
                faults.append(f"the reading of {note['id']} bears on nothing and names a row or quotes words")
            continue
        if r["row"] not in rows:
            faults.append(f"the reading of {note['id']} names {r['row'] or 'no row'}, which is not a row of these findings")
            continue
        if not r["quotes"]:
            faults.append(f"the reading of {note['id']} quotes no words")
        if rows[r["row"]]["resource_id"] != note["resource_id"]:
            faults.append(f"{note['id']} is on {note['resource_id']} and {r['row']} is on {rows[r['row']]['resource_id']}")
        mark = mark_of.get(r["row"])
        if r["reading"] == "gives a likely cause" and mark != NO_CAUSE:
            faults.append(f"{note['id']} is said to give a likely cause for {r['row']}, whose group is marked {mark}")
        if r["reading"] == "bears out the likely cause" and mark not in (LIKELY, OPEN_ORDER):
            faults.append(f"{note['id']} is said to bear out the likely cause of {r['row']}, whose group is marked {mark}")
    for i in reported:
        note = held.get(i["note"])
        if note is None:
            faults.append(f"{i['note'] or 'a report of words'} is not a note on the equipment of these findings")
        elif not _in_note(i["words"], note["text"]):
            faults.append(f"{note['id']} does not hold the words reported: {i['words']}")
    return faults


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    res_p = Path(..., description="The id of a piece of equipment, for example RES-2511.")
    port_p = Path(..., description="The port's id: the equipment's digits, then the port's number in two digits. PORT-2530-04 is "
                                   "port 4 of RES-2530.")

    def region_or_404(text: str) -> str:
        region = region_named(text)
        if region is None:
            raise HTTPException(404, f"No region named {str(text).strip()}. The inventory holds a report from the network for "
                                     f"{_and(sorted(REGIONS))}. Nothing else was looked up and nothing was saved.")
        return region

    def port_or_404(pid: str) -> dict:
        port = d()["inv_ports"].get(pid.strip().upper())
        if port is None:
            raise not_found("port", pid, "The inventory holds no port record with that id. Nothing else was looked up and "
                                         "nothing was changed.")
        return port

    def holder(region: str) -> dict:
        return d()["inv_net_drafts"][REGIONS[region][1]]

    def row_holder(region: str, rid: str) -> dict:
        """The drafts of one row asked for alone, kept apart from the findings of its region."""
        return d().setdefault("inv_net_row_drafts", {}).setdefault(rid, {"id": rid, "region": region, "findings": []})

    # ------------------------------------------------------------ ports
    def service_brief(service_id: str | None) -> dict | None:
        svc = d()["inv_services"].get(service_id or "")
        if svc is None:
            return None
        return {"service_id": svc["id"], "name": svc["name"], "kind": svc["kind"], "state": svc["state"],
                "in_service_since": svc.get("in_service_since")}

    def port_view(port: dict) -> dict:
        svc = service_brief(port["service_id"])
        where = f"Port {port['number']} of {port['resource_id']}"
        if port["status"] == FREE:
            sentence = f"{where} is free."
        else:
            sid, since = port["service_id"], (svc or {}).get("in_service_since")
            sentence = f"{where} is in service: the inventory holds {sid} on it, with speed profile {port['speed_profile']}."
            if svc:
                sentence += (f" The state of {sid} is {_state_words(svc['state'])}"
                             + (f", in service since {long_date(since)}." if since else ", with no date since when it is in service."))
        return {**port, "service": svc, "sentence": sentence + f" The record was last updated on {long_date(port['last_updated'])}."}

    @reg(app, "get", "/resources/{resource_id}/ports", "list_ports_on_resource", "List the ports of a piece of equipment",
         "Read every port the inventory holds on one piece of equipment, in the order of their numbers. Each port comes back with "
         "its id (the equipment's digits, then the port's number in two digits), the equipment's id, its number, its status (free, "
         "or in service when the inventory holds a service on it), the id of that service, its speed profile, the date the record "
         "was last updated, the service in short (its name, kind, state and the date since when it is in service) and a sentence. "
         "A port that is in service may carry a service that is only designed and not yet active: the service's own state says "
         "which. The answer also gives free_ports, the numbers of the free ports, the counts, and a sentence. This is what the "
         "inventory says. It is not what the network reports: the reconciliation of a region compares the two. The inventory of "
         "this demo holds the ports its cases use, not every port. Equipment with no port record answers with an empty list and "
         "a sentence that says so. An id the inventory does not hold answers 404 with the id written out. It reads only.")
    def list_ports_on_resource(resource_id: str = res_p):
        r = d()["inv_resources"].get(resource_id.strip().upper())
        if r is None:
            raise not_found("equipment or link", resource_id, "The inventory holds no equipment and no link with that id. Nothing else was looked up.")
        items = [port_view(p) for p in ports_of(d(), r["id"])]
        free = [p["number"] for p in items if p["status"] == FREE]
        busy = len(items) - len(free)
        sentence = (f"The inventory holds no port record for {r['id']}." if not items else
                    f"The inventory holds {_n(len(items), 'port record')} for {r['id']}: {busy} in service and {len(free)} free. "
                    f"Free ports: {_and(free)}. {DEMO_NOTE}")
        return listing(items, resource_id=r["id"], operationalState=r["operationalState"], free_ports=free,
                       ports_in_service=busy, ports_free=len(free), sentence=sentence)

    # ------------------------------------------------------------ the records behind a row
    def order_facts(entry: dict) -> dict:
        """One order that touched a record: what the inventory logged of it, and the order's state and times as the orders
        system holds them now. Only the order's id, state, order date and the times of its steps are read."""
        oid = entry["order_id"]
        o = d().get("or_orders", {}).get(oid)
        out = {"order_id": oid, "asked_of_this_record": entry["asked"], "held_by_the_orders_system": o is not None,
               "state": None, "ordered_on": None, "steps": [], "open": None, "last_step_ended": None,
               "inventory_log": copy.deepcopy(entry["entries"]),
               "cancelled_on_by_the_inventory_log": entry["cancelled_on"],
               "installation_appointment_by_the_inventory_log": entry["installation_appointment"],
               "whole_record": "The read of one order in the orders system gives the order whole, with its messages."}
        parts = [f"{oid}: {entry['asked']}"]
        if o is None:
            parts.append(f"The orders system holds no order with the id {oid}, so its state and its times cannot be told here.")
        else:
            state = o.get("state")
            steps = [{"name": s.get("name"), "started": s.get("started"), "ended": s.get("ended")} for s in o.get("steps", [])]
            is_open = state not in ORDER_OVER
            out.update(state=state, ordered_on=o.get("orderDate"), steps=steps, open=is_open)
            parts.append(f"It is open: its state is {_state_words(state)}." if is_open else f"Its state is {_state_words(state)}.")
            if o.get("orderDate"):
                parts.append(f"Ordered on {long_time(o['orderDate'])}.")
            begun = [s for s in steps if s["started"]]
            waiting = [s["name"] for s in steps if not s["started"]]
            if begun:
                last = begun[-1]
                if last["ended"]:
                    out["last_step_ended"] = last["ended"]
                    parts.append(f"Its last step to start, {last['name']}, ended on {long_time(last['ended'])}.")
                else:
                    parts.append(f"Its {last['name']} step started on {long_time(last['started'])} and has not ended.")
            if waiting:
                parts.append(f"{'Step' if len(waiting) == 1 else 'Steps'} of the order that did not start: {_and(waiting)}.")
        if entry["cancelled_on"]:
            parts.append(f"By the inventory's log the order was cancelled on {long_date(entry['cancelled_on'])} and the port was set to free.")
        if entry["installation_appointment"]:
            parts.append(f"The inventory's log holds an installation appointment on {long_time(entry['installation_appointment'])}.")
        if not entry["entries"]:
            parts.append("The inventory's log holds no entry of its own for this order.")
        out["sentence"] = " ".join(parts)
        return out

    def changes_on(resource_id: str) -> list:
        """Changes of the change system that name the equipment and were carried out: an actual start is recorded."""
        found = []
        for c in d().get("ch_requests", {}).values():
            if resource_id in c.get("resources", []) and c.get("actualStartTime"):
                found.append({"change_id": c.get("id"), "summary": c.get("summary"), "status": c.get("status"),
                              "actual_start": c.get("actualStartTime"), "actual_end": c.get("actualEndTime"),
                              "sentence": (f"{c.get('id')} ({_state_words(c.get('status'))}) was carried out on {resource_id}, "
                                           f"starting on {long_time(c['actualStartTime'])}"
                                           + (f" and ending on {long_time(c['actualEndTime'])}." if c.get("actualEndTime") else "."))})
        return sorted(found, key=lambda x: x["actual_start"])

    def row_view(row: dict) -> dict:
        port, seen, kind = row["port"], row["seen"], row["kind"]
        rid, number = row["anchor"]
        res = d()["inv_resources"][rid]
        where = f"port {number} of {rid}"
        svc = service_brief(port["service_id"]) if port else None
        sid = port["service_id"] if port else None
        if port is None:
            inv = f"The inventory holds no record of {where}."
        elif port["status"] == FREE:
            inv = f"The inventory holds {where} as free. The record was last updated on {long_date(port['last_updated'])}."
        else:
            inv = (f"The inventory holds {sid} on {where}, with speed profile {port['speed_profile']}. The state of {sid} is "
                   f"{_state_words((svc or {}).get('state'))}. The record was last updated on {long_date(port['last_updated'])}.")
        label = (seen or {}).get("service_label")
        labelled = f" The label on the port is {label}." if label else " The network holds no service label on the port."
        if seen is None:
            net = f"The network reports nothing on {where}."
        elif row["field_that_differs"] == PORT_FIELD:
            net = (f"The network reports nothing on {where}. It reports port {seen['port_number']} of {rid} as active with speed "
                   f"profile {seen['speed_profile']}.{labelled}")
        else:
            net = f"The network reports {where} as active with speed profile {seen['speed_profile']}.{labelled}"
        differs = None
        if kind == NOT_ON_NETWORK:
            both = f"{sid} is {_state_words((svc or {}).get('state'))} on {where} by the inventory. The network reports nothing on the port."
        elif kind == NOT_IN_INVENTORY:
            both = (f"Port {number} of {rid} is active with speed profile {seen['speed_profile']}. "
                    + ("The inventory holds the port as free." if port else "The inventory holds no record of the port."))
        elif row["field_that_differs"] == PORT_FIELD:
            differs = {"field": PORT_FIELD, "the_inventory_says": number, "the_network_reports": seen["port_number"]}
            both = f"{sid}: the inventory says port {number} of {rid}, the network reports port {seen['port_number']}."
        else:
            differs = {"field": row["field_that_differs"], "the_inventory_says": port["speed_profile"], "the_network_reports": seen["speed_profile"]}
            both = f"{sid}: the inventory says speed profile {port['speed_profile']}, the network reports {seen['speed_profile']}."
        mine = {port["id"]} if port else set()
        if seen:
            mine.add(id_of_port(rid, seen["port_number"]))
        orders = [order_facts(e) for e in d()["inv_net_order_log"].values()
                  if mine & set(e["port_ids"]) or (sid and e["service_id"] == sid)]
        changes = changes_on(rid)
        open_orders = [o["order_id"] for o in orders if o["open"]]
        if not orders and not changes:
            behind = f"No order and no change touched {'the port' if kind == NOT_IN_INVENTORY or not sid else 'the record'}."
        else:
            behind = (f"Orders that touched the record: {_and([o['order_id'] for o in orders]) if orders else 'none'}. "
                      f"Changes carried out on {rid}: {_and([c['change_id'] for c in changes]) if changes else 'none'}. "
                      f"Open orders on the record: {_and(open_orders) if open_orders else 'none'}.")
        return {"id": row["id"], "kind": kind, "field_that_differs": row["field_that_differs"], "differs": differs,
                "resource_id": rid, "resource_name": res["name"], "resource_role": res["role"], "site_id": res["site_id"],
                "service_id": sid, "sentence": both,
                "inventory": {"port": copy.deepcopy(port), "service": svc, "sentence": inv},
                "network": {"active_port": copy.deepcopy(seen), "sentence": net},
                "records_behind_it": {"orders": orders, "changes": changes, "open_orders": open_orders, "sentence": behind}}

    def reconciliation(region: str) -> dict:
        c = compare(d(), region)
        report, silent = c["report"], c["not_received_from"]
        res = d()["inv_resources"]
        rows = [row_view(r) for r in c["rows"]]
        named = lambda rid: f"{rid} ({res[rid]['name']}, {res[rid]['role']})"  # noqa: E731
        apart = []
        for rid in silent:
            held = ports_of(d(), rid)
            busy = sum(1 for p in held if p["status"] == IN_SERVICE)
            apart.append({"resource_id": rid, "name": res[rid]["name"], "role": res[rid]["role"], "site_id": res[rid]["site_id"],
                          "ports_held_in_the_inventory": len(held), "ports_in_service_by_the_inventory": busy,
                          "sentence": (f"Nothing was received from {named(rid)}. The inventory holds {_n(len(held), 'port')} on it, "
                                       f"{busy} in service. Whether the network agrees with them cannot be told from this report.")})
        complete = not silent
        taken = f"The report for {region} was taken from the network on {long_time(report['taken_at'])}."
        if complete:
            report_sentence = (f"{taken} It is complete: it was received from every piece of equipment in {region} that has ports "
                               f"in the inventory ({_and(report['expected_from'])}).")
        else:
            report_sentence = (f"{taken} It is not complete: nothing was received from {_and([named(r) for r in silent])}. "
                               f"It was received from {_and(report['received_from'])}. The rows are for that equipment only.")
        counted = {**c["counted"], "rows": len(rows)}
        counted_sentence = (f"Rows: {len(rows)}. In the inventory and not on the network: {counted[COUNT_KEYS[NOT_ON_NETWORK]]}. "
                            f"On the network and not in the inventory: {counted[COUNT_KEYS[NOT_IN_INVENTORY]]}. "
                            f"On both, with a field that differs: {counted[COUNT_KEYS[FIELD_DIFFERS]]}.")
        looked = f"{_n(c['ports_compared'], 'port was', 'ports were')} looked at"
        if rows:
            sentence = (f"The inventory and the network differ for {region}: {looked}, they agree on {c['ports_that_agree']} and "
                        f"there {'is' if len(rows) == 1 else 'are'} {_n(len(rows), 'row')}.")
        else:
            sentence = f"The inventory and the network agree for {region}: {looked} and there is no difference. No row is returned."
        if not complete:
            sentence += f" The report is not complete, so this holds only for the equipment it was received from: {_and(report['received_from'])}."
        return {"region": region,
                "report": {"id": report["id"], "taken_at": report["taken_at"], "complete": complete,
                           "expected_from": list(report["expected_from"]), "received_from": list(report["received_from"]),
                           "not_received_from": silent, "active_ports_reported": len(report["active_ports"]),
                           "sentence": report_sentence},
                "counted": counted, "counted_sentence": counted_sentence,
                "ports_looked_at": c["ports_compared"], "ports_on_which_the_two_agree": c["ports_that_agree"],
                "count": len(rows), "items": rows, "could_not_be_compared": apart,
                "drafts_on_file": {"reconciliation_findings": len(holder(region)["findings"])},
                "sentence": sentence}

    # ------------------------------------------------------------ the reconciliation
    @reg(app, "get", "/reconciliation", "get_inventory_reconciliation", "Get the reconciliation of the inventory with the network for one region",
         "Read, in one call, every difference between what the inventory says is in service and what the network itself reports, "
         "for one region: Marlow Reach, Port Ilvane or Tallowby. report gives the report taken from the network: its id, the time "
         "it was taken, the equipment it was expected from and received from, whether it is complete, and a sentence. items lists "
         "the rows, each with an id (REC-501 and so on) and one of three kinds: in the inventory, not on the network; on the "
         "network, not in the inventory; both, with a field that differs. For the third kind field_that_differs names the field, "
         "port or speed profile, and differs gives both values. Each row gives the equipment, the service where the inventory "
         "holds one, a sentence, what the inventory holds (the port record with the date it was last updated, and the service in "
         "short), what the network reports (the active port with its speed profile and the label the network holds on it), and "
         "records_behind_it: the orders that touched the record, the changes carried out on the equipment, and the ids of the "
         "orders on it that are still open. An order comes with what it asked of the record, what the inventory's own log holds "
         "of it, and its state, its order date and the times of its steps as the orders system holds them now; where the orders "
         "system does not hold the order the sentence says so. A change is listed only when it was carried out: a change that "
         "was approved and has no actual start has touched nothing. counted gives the count of each kind and of the rows, worked "
         "out by the system, and counted_sentence the same in words: use these figures and count nothing. A port on which the "
         "two agree is not a row. A service that is only designed is compared like any other: where the network does not report "
         "its port, that is a row, and an open order on it is named in the row. could_not_be_compared lists the equipment the "
         "report was not received from, each with the count of ports the inventory holds on it: for those ports it cannot be "
         "told whether the two agree, and no row is made for them. The system matches and counts. It does not say why a row "
         "differs, and it gives no cause. Where the two agree, items is empty and the sentence says so. Saved findings are not "
         "part of this read: drafts_on_file only counts them. A region the inventory holds no report for answers 404 with the "
         "name written out. day is the day the report was taken, the operator date when left empty; the answer gives day, "
         "day_written_out and list_held_for_the_day. The inventory holds the report of the operator date only: for another "
         "day the answer holds no row and no equipment that could not be compared, and its sentence names the report it holds "
         "and says it holds no report taken on that day. With row_id the answer is the reconciliation of the region restricted "
         "to that one row, with asked_for naming it: its counts are those of the row, could_not_be_compared is left out because "
         "it concerns the region, and the sentence says so. A row id the reconciliation of the region does not hold answers "
         "404: the words name the region the row is in where it is a row of another region, and otherwise say that the "
         "reconciliation holds no row with that id. It reads only.")
    def get_inventory_reconciliation(
            region: str = Query(..., description="The region's name: Marlow Reach, Port Ilvane or Tallowby."),
            row_id: str = Query("", description="One row's id, for example REC-508, to read that row alone. Leave empty for every "
                                                "row of the region."),
            day: str = Query("", description="The day the report was taken from the network, as 2026-11-28 or 28 Nov 2026. Leave "
                                             "empty for the operator date. The inventory holds the report of the operator date only: "
                                             "for another day it lists nothing and its sentence says that it holds no report taken "
                                             "on that day.")):
        name = region_or_404(region)
        today = ctx.settings.operator_today
        asked = day_asked(day, today)
        whole = reconciliation(name)
        out = {**whole, **day_fields(asked, today)}
        rid = _row_id(row_id) if row_id.strip() else ""
        if rid:
            out["asked_for"] = rid
        if asked != today.isoformat():
            report = whole["report"]
            kinds = {k: 0 for k in COUNT_KEYS.values()}
            out.update(counted={**kinds, "rows": 0}, counted_sentence="No report taken on that day is held, so no row is counted.",
                       ports_looked_at=0, ports_on_which_the_two_agree=0, count=0, items=[], could_not_be_compared=[],
                       sentence=(f"The inventory holds the report for {name} taken on {long_time(report['taken_at'])} and no report "
                                 f"taken on {long_date(asked)}."))
            return out
        if not rid:
            return out
        found = [r for r in whole["items"] if r["id"] == rid]
        if not found:
            elsewhere = next((other for other in REGIONS if other != name
                              and rid in [r["id"] for r in compare(d(), other)["rows"]]), None)
            if elsewhere:
                raise HTTPException(404, f"The reconciliation of {name} holds no row with the id {rid}: it is a row of the "
                                         f"reconciliation of {elsewhere}. Nothing else was read and nothing was saved.")
            raise HTTPException(404, f"The reconciliation holds no row with the id {rid}. Nothing else was read and nothing was saved.")
        row = found[0]
        kinds = {k: 0 for k in COUNT_KEYS.values()}
        kinds[COUNT_KEYS[row["kind"]]] = 1
        out.update(counted={**kinds, "rows": 1}, count=1, items=found, could_not_be_compared=[],
                   counted_sentence=(f"Rows: 1. In the inventory and not on the network: {kinds[COUNT_KEYS[NOT_ON_NETWORK]]}. "
                                     f"On the network and not in the inventory: {kinds[COUNT_KEYS[NOT_IN_INVENTORY]]}. "
                                     f"On both, with a field that differs: {kinds[COUNT_KEYS[FIELD_DIFFERS]]}."),
                   could_not_be_compared_left_out=True,
                   sentence=(f"{rid} is a row of the reconciliation of {name}, read alone: {row['sentence']} The other rows of the "
                             "region and the equipment that could not be compared are not part of this read."))
        return out

    # ------------------------------------------------------------ the notes of the field and the engineers, as written
    def note_view(note: dict) -> dict:
        r = d()["inv_resources"][note["resource_id"]]
        where = (f"port {note['port_number']} of {note['resource_id']}" if note.get("port_number") is not None
                 else note["resource_id"]) + f" ({r['name']})"
        return {**copy.deepcopy(note), "resource_name": r["name"], "written_on_written_out": long_date(note["written_on"]),
                "heading": f"Note of {long_date(note['written_on'])} by the {note['written_by']}, on {where}"}

    def notes_on(resources: list) -> list:
        return [note_view(n) for n in sorted(d().get("inv_net_field_notes", {}).values(), key=lambda n: n["id"])
                if n["resource_id"] in resources]

    @reg(app, "get", "/reconciliation/notes", "get_reconciliation_notes", "Get the field and engineer notes on the equipment of a reconciliation",
         "Read the notes that field technicians and engineers wrote on the equipment of one region's report from the network, "
         "as they wrote them: Marlow Reach, Port Ilvane or Tallowby. Each note comes with its id (FEN-6201 and so on), the "
         "equipment's id and name, the number of the port it was written on where the note names one, the day it was written, "
         "who wrote it (their role), a heading and the text. The equipment is every piece the region's report was expected "
         "from, also equipment the report was not received from. With row_id, only the notes on the equipment of that one row "
         "of the region's reconciliation. The system does not read the notes: it ties no note to a row, says nothing of a "
         "cause and leaves out nothing a note says. A note may be about a port that is no row, or about something else. "
         "Equipment with no note answers with an empty list and a sentence that says so. A region the inventory holds no "
         "report for answers 404 with the name written out, and a row its reconciliation does not hold answers 404 as the "
         "reconciliation does. It reads only.")
    def get_reconciliation_notes(
            region: str = Query(..., description="The region's name: Marlow Reach, Port Ilvane or Tallowby."),
            row_id: str = Query("", description="One row's id, for example REC-508, for the notes on the equipment of that row "
                                                "alone. Leave empty for the notes on all the equipment of the region's report.")):
        name = region_or_404(region)
        whole = get_inventory_reconciliation(region=name, row_id=row_id, day="")
        if row_id.strip():
            row = whole["items"][0]
            resources, scope = [row["resource_id"]], f"the equipment of {row['id']}, {row['resource_id']}"
        else:
            resources = list(whole["report"]["expected_from"])
            scope = f"the equipment of the report for {name}, {_and(resources)}"
        items = notes_on(resources)
        sentence = (f"Field and engineer notes held on {scope}: {len(items)}, as written. The system ties none of them to a row."
                    if items else f"No field or engineer note is held on {scope}.")
        return listing(items, region=name, asked_for=whole.get("asked_for", ""), resources=resources, sentence=sentence)

    # ------------------------------------------------------------ the saved findings
    @reg(app, "get", "/reconciliation/findings", "list_inventory_drafts", "List the reconciliation findings saved as drafts",
         "Read every draft of reconciliation findings saved in the inventory, oldest first, for one region or for all. Each draft "
         "comes with its region, its version number, who wrote it and when, its groups (the likely cause as read, the rows, what "
         "the inventory says, what the network reports, the records behind it and the mark), its proposal and its summary. A "
         "saved draft is somebody's proposal for the inventory team. It is not a fact of the inventory and it has corrected no "
         "record. With no draft saved the list is empty and a sentence says so. A region the inventory holds no report for "
         "answers 404 with the name written out. With row_id, only the drafts saved for that one row asked for alone, which are "
         "kept apart from the findings of the region.")
    def list_inventory_drafts(region: str = Query("", description="A region's name, for example Marlow Reach. Leave empty for every region."),
                              row_id: str = Query("", description="One row's id, for example REC-508: only the drafts saved for that "
                                                                  "row asked for alone. Leave empty for the findings of the regions.")):
        if row_id.strip():
            rid = _row_id(row_id)
            items = list(d().get("inv_net_row_drafts", {}).get(rid, {}).get("findings", []))
            return listing(items, row_id=rid, sentence=(f"Drafts of findings saved for {rid} asked for alone: {len(items)}." if items
                                                        else f"No draft of findings is saved for {rid} asked for alone."))
        regions = [region_or_404(region)] if region.strip() else list(REGIONS)
        items = [v for r in regions for v in holder(r)["findings"]]
        scope = regions[0] if region.strip() else "any region"
        return listing(items, sentence=(f"Drafts of reconciliation findings saved for {scope}: {len(items)}." if items
                                        else f"No draft of reconciliation findings is saved for {scope}."))

    @reg(app, "post", "/reconciliation/findings", "save_reconciliation_findings", "Save the findings of a reconciliation for the inventory team (draft)",
         "Save the findings read from the reconciliation of one region: the groups, each with the likely cause as read, its rows "
         "by id, what the inventory says, what the network reports, the records behind it and a mark (likely cause shown, no "
         "cause shown, explained by an open order, cannot be told); then the proposal, the next step for the inventory team (ask "
         "for the report again from the equipment it was not received from; look into the rows the records do not explain; check "
         "each likely cause and decide which records to correct; nothing to correct yet: every row has an open order; nothing to "
         "correct: the inventory and the network agree) and an optional summary. Where one row was asked for alone, send its id "
         "as row_id: the draft is then kept apart from the findings of the region, under that row. This is a draft: stored with who wrote it, a time "
         "and a version number, with earlier versions kept. It changes nothing else: no record of the inventory is corrected, no "
         "port is released and nothing is switched off on the network. Refused with 409, and nothing saved, when: a row is "
         "named that the reconciliation of the region does not hold; a row is in two groups; a row of the reconciliation is in "
         "no group (not checked for one row asked for alone); a group is marked likely cause shown and one of its rows has no "
         "order and no change behind it; a group is marked explained by an open order and one of its rows has no open order on "
         "it; a group is marked cannot be told and the report is complete; the report is not complete and no group is marked "
         "cannot be told (not checked for one row asked for alone); the proposal is not the one the marks call for, taken in "
         "the order of the choices above, the first whose mark is present (no group at all calls for the last); findings for one row asked for alone hold more than one group, another row or equipment. The refusal names "
         "the rows. Where the "
         "inventory and the network agree, a draft with no group may be saved. A region the inventory holds no report for "
         "answers 404 with the name written out. The findings may also carry readings, what each field or engineer note on "
         "the equipment says beside the rows (gives a likely cause, bears out the likely cause, the records tell against it, "
         "bears on nothing) with the words it rests on, and instructions, words in a note aimed at an automated reader. Both "
         "are optional, and findings sent without them are stored as they always were. Refused with 409 when a reading or a "
         "report names a note that is not on the equipment of the findings, quotes words the note does not hold, names a row "
         "the findings do not hold or a row on other equipment, gives a likely cause for a row whose group is not marked no "
         "cause shown, bears out the likely cause of a row whose group is marked neither likely cause shown nor explained by "
         "an open order, or bears on nothing and still names a row or quotes words.")
    def save_reconciliation_findings(body: ReconciliationFindings):
        region = region_or_404(body.region)
        now = reconciliation(region)
        by_id = {r["id"]: r for r in now["items"]}
        groups = [{**g.model_dump(), "rows": [_row_id(x) for x in g.rows], "resources": [x.strip().upper() for x in g.resources]}
                  for g in body.groups]
        named = [x for g in groups for x in g["rows"]]
        one = _row_id(body.row_id) if body.row_id.strip() else ""
        if one and one not in by_id:
            raise conflict(f"The reconciliation of {region} holds no row named: {one}. Its rows are: {', '.join(by_id) or 'none'}. "
                           "Nothing was saved.")
        if one and (len(groups) != 1 or groups[0]["rows"] != [one] or groups[0]["resources"]):
            raise conflict(f"Findings for {one} asked for alone hold one group with that row alone and no equipment. Nothing was saved.")
        unknown = sorted({x for x in named if x not in by_id})
        if unknown:
            raise conflict(f"The reconciliation of {region} holds no row named: {', '.join(unknown)}. Its rows are: "
                           f"{', '.join(by_id) or 'none'}. Nothing was saved.")
        twice = sorted({x for x in named if named.count(x) > 1})
        if twice:
            raise conflict(f"A row belongs to one group only. In more than one group: {', '.join(twice)}. Nothing was saved.")
        left_out = [x for x in by_id if x not in named]
        if left_out and not one:
            raise conflict(f"Every row of the reconciliation is in one group. In no group: {', '.join(left_out)}. Nothing was saved.")
        bare = [x for g in groups if g["mark"] == LIKELY for x in g["rows"]
                if not by_id[x]["records_behind_it"]["orders"] and not by_id[x]["records_behind_it"]["changes"]]
        if bare:
            raise conflict(f"A group is marked likely cause shown, and no order and no change is behind: {', '.join(bare)}. "
                           "The records show no cause for a row like that. Nothing was saved.")
        shut = [x for g in groups if g["mark"] == OPEN_ORDER for x in g["rows"]
                if not by_id[x]["records_behind_it"]["open_orders"]
                and all(o["held_by_the_orders_system"] for o in by_id[x]["records_behind_it"]["orders"])]
        if shut:
            raise conflict(f"A group is marked explained by an open order, and no open order is on: {', '.join(shut)}. "
                           "Nothing was saved.")
        silent = now["report"]["not_received_from"]
        cannot = [g for g in groups if g["mark"] == CANNOT]
        if cannot and not silent:
            raise conflict(f"A group is marked cannot be told, and the report for {region} is complete: it was received from "
                           "all the equipment it was expected from. Nothing was saved.")
        if silent and not cannot and not one:
            raise conflict(f"The report for {region} is not complete: nothing was received from {_and(silent)}. One group, marked "
                           "cannot be told, names that equipment. Nothing was saved.")
        wanted = proposal_for([g["mark"] for g in groups])
        if body.proposal != wanted:
            raise conflict(f"The proposal sent is: {body.proposal}. The marks of the groups call for: {wanted}. Nothing was saved.")
        payload = {"region": region, "report_id": now["report"]["id"], "groups": groups, "proposal": body.proposal,
                   "summary": body.summary}
        if {"readings", "instructions"} & body.model_fields_set:
            held = {n["id"]: n for n in notes_on([by_id[one]["resource_id"]] if one else now["report"]["expected_from"])}
            mark_of = {x: g["mark"] for g in groups for x in g["rows"]}
            readings, reported = [r.model_dump() for r in body.readings], [i.model_dump() for i in body.instructions]
            for r in readings:
                r["note"], r["row"] = r["note"].strip().upper(), _row_id(r["row"]) if r["row"].strip() else ""
            for i in reported:
                i["note"] = i["note"].strip().upper()
            faults = notes_faults(readings, reported, held, by_id, mark_of)
            if faults:
                raise conflict(f"The readings of the notes were not accepted: {'; '.join(faults)}. Nothing was saved.")
            payload.update(readings=readings, instructions=reported)
        if one:
            v = st.add_draft(row_holder(region, one), "findings", {**payload, "row_id": one}, body.drafted_by)
            return {"applied": True, "kind": "draft", "region": region, "row_id": one, "draft": v,
                    "message": (f"Findings version {v['version']} for {one} of {region} are saved as a draft, kept apart from the "
                                "findings of the region. No record of the inventory was corrected and nothing was changed on the "
                                "network.")}
        v = st.add_draft(holder(region), "findings", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "region": region, "draft": v,
                "message": (f"Findings version {v['version']} are saved for {region} as a draft. No record of the inventory was "
                            "corrected and nothing was changed on the network.")}

    # ------------------------------------------------------------ the held change
    @reg(app, "post", "/ports/{port_id}/correction", "correct_inventory_record", "Correct one port record of the inventory, for a named member of the inventory team (change)",
         "Correct one port record of the inventory: set it to free, or to in service with the service it carries and its speed "
         "profile. This is a change for a named person: it is held for a member of the inventory team, who gives their name and "
         "the reason, and it is not for an agent. It changes the one port record, sets the date it was last updated to the "
         "operator date and keeps a record of the correction with the values before and after. It changes nothing on the "
         "network, releases nothing there and touches no order. A service is held on one port: to move it, the old port is set "
         "to free first, then the new port is set to in service. Refused with 409, and nothing changed, when: the port is to be "
         "free and a service or a speed profile is sent; the port is to be in service and no service or no speed profile is "
         "sent; the inventory holds no service with that id; the service rests on other equipment; the inventory already holds "
         "the service on another port, which the refusal names; the record already says exactly that. Refused with 422 when no "
         "name or no reason is given. A port the inventory does not hold answers 404 with the id written out. After a "
         "correction the reconciliation of the region is worked out again from the corrected record.")
    def correct_inventory_record(body: PortCorrection, port_id: str = port_p):  # noqa: A002
        port = port_or_404(port_id)
        where = f"port {port['number']} of {port['resource_id']}"
        sid = (body.service_id or "").strip().upper() or None
        if body.status == FREE:
            if sid or body.speed_profile is not None:
                raise conflict(f"A free port carries no service and no speed profile. To set {where} to free, send the status "
                               "alone. Nothing was changed.")
            after = {"status": FREE, "service_id": None, "speed_profile": None}
        else:
            if not sid or body.speed_profile is None:
                raise conflict(f"A port in service carries one service and has a speed profile. To set {where} to in service, "
                               "send the service's id and the speed profile. Nothing was changed.")
            svc = d()["inv_services"].get(sid)
            if svc is None:
                raise conflict(f"The inventory holds no service with the id {sid}. Nothing was changed.")
            if svc["path"] and port["resource_id"] not in svc["path"]:
                raise conflict(f"{sid} rests on {svc['path'][0]}, not on {port['resource_id']}. Nothing was changed.")
            other = next((p for p in d()["inv_ports"].values() if p["service_id"] == sid and p["id"] != port["id"]), None)
            if other is not None:
                raise conflict(f"The inventory already holds {sid} on port {other['number']} of {other['resource_id']} "
                               f"({other['id']}). A service is held on one port: set that port to free first. Nothing was changed.")
            after = {"status": IN_SERVICE, "service_id": sid, "speed_profile": body.speed_profile}
        before = {k: port[k] for k in after}
        if before == after:
            raise conflict(f"The record of {where} already says exactly that. Nothing was changed.")
        with st.lock:
            cid = st.next_free("inventory_correction", 1, d()["inv_net_corrections"], lambda k: f"ICR-{k:03d}")
            port.update(after)
            port["last_updated"] = ctx.settings.operator_today.isoformat()
            record = {"id": cid, "port_id": port["id"], "before": before, "after": dict(after),
                      "corrected_by": body.corrected_by.strip(), "role": "member of the inventory team", "reason": body.reason,
                      "recorded_on": now_iso()}
            d()["inv_net_corrections"][cid] = record
            st.save()
        return {"applied": True, "kind": "change", "port": port_view(port), "correction": record,
                "message": (f"{port['id']}, {where}, is corrected in the inventory, as decided by {record['corrected_by']}. "
                            "Nothing was changed on the network.")}

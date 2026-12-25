"""Network, part 2: applications for a new electricity connection and the checklist CL-1 to CL-6, added to the network app.

For an application the system measures each checklist item: each document supplied or missing, the load asked against the
headroom of the transformer named to supply it (rating less peak load; a load exactly equal to the headroom fits), and any
usage point the network model already holds at the address.

One change is made in the name of a member of staff: the decision on an application. It calls the same measure of the
checklist that the read gives. The load of an approved application is held against its transformer for the decisions that
follow, and is added up from the approved applications each time. Nothing here quotes a charge or changes the network model.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_network_connections import DOCUMENT_ITEMS
from . import decisions
from .decisions import NOTE, ChangeRequest, draft_version

DRAFT_SETS = ("check_drafts",)
CHECK_MARK = Literal["met", "not met", "not stated", "disagree"]
CHECK_PROPOSAL = Literal["for the connections engineer, complete", "for the connections engineer, a network study is needed",
                         "back to the applicant"]


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def same_address(a: str, b: str) -> bool:
    """Two addresses are the same when they match word for word, ignoring case and punctuation."""
    return bool(a and b) and _words(a.replace("'", "")) == _words(b.replace("'", ""))


class CheckRow(ForgivingModel):
    check: str = Field(..., min_length=1, description=(
        "What the row checks, in a few words, for example: proof of ownership, load against headroom, already connected. The "
        "checklist item's id (CL-1 to CL-6) may be used."))
    what_the_application_shows: str = Field(..., min_length=1, description=(
        "What the application or the system's measure shows, in one line, with the figures as the system gave them. Where "
        "nothing was found, say so in plain words, for example: no electrical contractor's certificate is supplied."))
    source: str = Field("-", description="Where the fact comes from: the application's id, the transformer, the usage point or "
                                         "the checklist item. A hyphen when there is no source to name.")
    mark: CHECK_MARK = Field(..., description=(
        "met when the item is in place. not met when it is not, for example a document missing or a load over the headroom. "
        "not stated when the application does not give what is needed to tell. disagree when the application and the network "
        "model say different things, for example a new connection asked where the model holds one."))


class ConnectionCheck(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each check, in the order of the table.")
    proposal: CHECK_PROPOSAL = Field(..., description=(
        "for the connections engineer, complete: every check is met. for the connections engineer, a network study is "
        "needed: the documents are in place and the load does not fit the headroom. back to the applicant: a document is "
        "missing, or the application and the network model disagree. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the connections engineer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, CHECK_PROPOSAL.__args__)


class ApplicationDecision(ChangeRequest):
    decision: Literal["approve", "network study", "return to applicant"] = Field(..., description=(
        "approve: the connection may go ahead for the load asked. network study: the load does not fit, and the network is studied "
        "first. return to applicant: the application goes back to the applicant."))
    decided_by: str = decisions.staff_field("the connections engineer who decides", "network")
    reasons: str | None = Field(None, description="Why the application goes back, or why it is studied or approved. Required for "
                                                  "return to applicant.")
    draft_version: int | None = draft_version("check of the application")
    note: str | None = NOTE


DECIDED = {"approve": "approved", "network study": "sent to a network study", "return to applicant": "returned to the applicant"}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    app_p = Path(..., description="The connection application's id, for example NC-8101.")

    def app_or_404(application_id: str) -> dict:
        a = d().get("nw_connection_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("connection application", application_id, "The network system holds no connection application "
                                                                      "with that id. Nothing else was looked up and nothing "
                                                                      "was saved.")
        return a

    def received(a: dict) -> dict:
        return {**{k: v for k, v in a.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"connection_checks": len(a.get("check_drafts", []))}}

    def item(iid: str) -> dict:
        return d().get("nw_connection_checklist", {}).get(iid, {"id": iid, "title": iid, "kind": None})

    def measure(iid, standing, sentence, source, **facts) -> dict:
        it = item(iid)
        return {"checklist_item": iid, "title": it.get("title"), "kind": it.get("kind"), "standing": standing,
                "sentence": sentence, "source": source, "facts": facts}

    # ------------------------------------------------------------ the measures
    def documents(a):
        supplied = {x["checklist_item"]: x["document"] for x in a.get("documents_supplied", [])}
        out = []
        for iid in DOCUMENT_ITEMS:
            title = item(iid).get("title", iid)
            if iid not in supplied:
                out.append(measure(iid, "not met", f"{a['id']} does not hold the {title[0].lower() + title[1:]}.", a["id"],
                                   supplied=False))
            elif iid == "CL-3" and a.get("load_kva") is None:
                out.append(measure(iid, "not stated", f"{a['id']} holds a load schedule, and the load asked in kVA is not "
                                                      "stated.", a["id"], supplied=True))
            else:
                extra = f" The load asked is {a['load_kva']} kVA." if iid == "CL-3" else ""
                out.append(measure(iid, "met", f"{a['id']} holds the {supplied[iid]}.{extra}", a["id"], supplied=True))
        return out

    def transformer(a):
        tid = a.get("supplying_transformer_id")
        dev = d().get("nw_devices", {}).get(tid or "")
        if not tid or not dev or dev.get("kind") != "distribution transformer":
            return None
        head = dev["rating_kva"] - dev["peak_load_kva"]
        return {"id": dev["id"], "place": dev.get("place"), "feeder_id": dev.get("feeder_id"), "region": dev.get("region"),
                "rating_kva": dev["rating_kva"], "peak_load_kva": dev["peak_load_kva"], "headroom_kva": head,
                "customers": dev.get("customers")}

    def load_measure(a, tx):
        tid, load = a.get("supplying_transformer_id"), a.get("load_kva")
        if not tid:
            return measure("CL-5", "not stated", f"{a['id']} names no transformer to supply it, so the headroom cannot be told.",
                           a["id"], load_kva=load, headroom_kva=None, fits=None)
        if tx is None:
            return measure("CL-5", "not stated", f"{a['id']} names {tid} to supply it, and the network model holds no "
                                                 "distribution transformer with that id, so the headroom cannot be told.",
                           a["id"], load_kva=load, headroom_kva=None, fits=None)
        rated = (f"{tx['id']} at {tx['place']} is rated {tx['rating_kva']} kVA with a peak load of {tx['peak_load_kva']} kVA, "
                 f"so its headroom is {tx['headroom_kva']} kVA.")
        if load is None:
            return measure("CL-5", "not stated", f"{rated} The load asked is not stated, so whether it fits cannot be told.",
                           tx["id"], load_kva=None, headroom_kva=tx["headroom_kva"], fits=None)
        if load == tx["headroom_kva"]:
            return measure("CL-5", "met", f"{rated} The load asked, {load} kVA, is exactly the headroom, and a load exactly "
                                          "equal to the headroom fits.", tx["id"], load_kva=load,
                           headroom_kva=tx["headroom_kva"], fits=True, headroom_left_kva=0, over_by_kva=0)
        if load < tx["headroom_kva"]:
            left = tx["headroom_kva"] - load
            return measure("CL-5", "met", f"{rated} The load asked, {load} kVA, fits, with {left} kVA of headroom left.",
                           tx["id"], load_kva=load, headroom_kva=tx["headroom_kva"], fits=True, headroom_left_kva=left,
                           over_by_kva=0)
        over = load - tx["headroom_kva"]
        return measure("CL-5", "not met", f"{rated} The load asked, {load} kVA, is more than the headroom by {over} kVA.",
                       tx["id"], load_kva=load, headroom_kva=tx["headroom_kva"], fits=False, headroom_left_kva=0, over_by_kva=over)

    def usage_points_at(a):
        return [u for u in d().get("nw_usage_points", {}).values() if same_address(u.get("premises", ""), a.get("address", ""))]

    def connected_measure(a, ups):
        elec = [u for u in ups if u.get("service") == a.get("service", "electricity")]
        others = [u for u in ups if u not in elec]
        other_text = (" The model also holds " + "; ".join(f"{u['id']}, a {u['service']} usage point" for u in others) +
                      ", at the address; a usage point of another service does not count." if others else "")
        if elec:
            names = "; ".join(f"{u['id']} on {u['connected_to']} with meter {u['meter_id']}" for u in elec)
            return measure("CL-6", "disagree", f"{a['id']} asks for a {a.get('connection_asked', 'new connection')} at "
                                               f"{a['address']}, and the network model already holds the electricity usage "
                                               f"point {names} at that address.{other_text}",
                           "; ".join(u["id"] for u in elec), electricity_usage_points=[u["id"] for u in elec],
                           other_usage_points=[u["id"] for u in others])
        return measure("CL-6", "met", f"The network model holds no electricity usage point at {a['address']}.{other_text}",
                       "the network model", electricity_usage_points=[], other_usage_points=[u["id"] for u in others])

    def measures_of(a) -> list[dict]:
        """The measure of CL-1 to CL-6: what the read of the application gives, and what a decision on it turns on."""
        return documents(a) + [load_measure(a, transformer(a)), connected_measure(a, usage_points_at(a))]

    def approved_loads(tx) -> dict | None:
        """The loads of the approved applications on a transformer and the headroom they leave. None when there is none."""
        held = [] if tx is None else [x for x in d().get("nw_connection_applications", {}).values()
                                      if x.get("supplying_transformer_id") == tx["id"]
                                      and (x.get("decision") or {}).get("decision") == "approved"]
        if not held:
            return None
        total = sum(x["load_kva"] for x in held)
        left = tx["headroom_kva"] - total
        return {"applications": [{"id": x["id"], "load_kva": x["load_kva"]} for x in held], "approved_load_kva": total,
                "headroom_left_kva": left,
                "sentence": f"{tx['id']} has {tx['headroom_kva']} kVA of headroom. Approved applications hold {total} kVA of it "
                            f"({_join([x['id'] + ', ' + str(x['load_kva']) + ' kVA' for x in held])}), which leaves {left} kVA."}

    def whole(a: dict) -> dict:
        tx = transformer(a)
        ups = usage_points_at(a)
        items = measures_of(a)
        held = approved_loads(tx)
        by: dict = {}
        for m in items:
            by.setdefault(m["standing"], []).append(m["checklist_item"])
        return {**received(a), "added_by_the_utility": {
            "received_written_out": long_date(a["received_on"]),
            "supplying_transformer": tx,
            "transformer_sentence": (f"{tx['id']} at {tx['place']}: rated {tx['rating_kva']} kVA, peak load {tx['peak_load_kva']} "
                                     f"kVA, headroom {tx['headroom_kva']} kVA (rating less peak load)." if tx else
                                     "The transformer to supply the premises cannot be told."),
            **({"approved_loads_on_the_transformer": held} if held else {}),
            "usage_points_at_the_address": [{"id": u["id"], "service": u["service"], "premises": u["premises"],
                                             "connected_to": u["connected_to"], "meter_id": u["meter_id"],
                                             "life_support_registered": u.get("life_support_registered")} for u in ups],
            "checklist_measures": items,
            "standing_by_item": {m["checklist_item"]: m["standing"] for m in items},
            "standings_sentence": (f"Met: {_join(by.get('met', []))}. Not met: {_join(by.get('not met', []))}. "
                                   f"Not stated: {_join(by.get('not stated', []))}. Disagree: {_join(by.get('disagree', []))}."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/connection-checklist", "get_connection_checklist", "Get the connection checklist CL-1 to CL-6",
         "Read the checklist an application for a new electricity connection is checked against, CL-1 to CL-6, each with its id, "
         "its title, its kind (a document the applicant supplies, or a network check the system measures) and what is checked. "
         "CL-5 compares the load asked with the headroom of the transformer named to supply the premises, its rating less its "
         "peak load; a load exactly equal to the headroom fits. CL-6 looks for an electricity usage point of the network model "
         "at the same address. The operation judges no application: the read of an application does that.")
    def get_connection_checklist():
        items = list(d().get("nw_connection_checklist", {}).values())
        return listing(items, sentence="The connection checklist is CL-1 to CL-6: four documents and two network checks.")

    @reg(app, "get", "/connection-applications", "list_connection_applications", "List connection applications",
         "List the applications for a new electricity connection, as received: id, status (awaiting check, approved, sent to a "
         "network study or returned to the applicant), the date received, the applicant, the "
         "kind of premises, the address, the region, the load asked in kVA, the transformer named to supply it and the documents "
         "supplied. Two filters, both optional: a status and words. The words match any word, never all of them, over the id, "
         "the applicant, the kind of premises and the address; with no words everything is listed. A list that finds nothing "
         "answers 200 with an empty list and a sentence. The list holds nothing worked out and no saved check: drafts_on_file "
         "only counts the checks.")
    def list_connection_applications(
            status: str | None = Query(None, description="Only applications with this status, for example awaiting check."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = set(_words(q or ""))
        want = _flat(status or "")
        items = []
        for a in d().get("nw_connection_applications", {}).values():
            if want and _flat(a.get("status", "")) != want:
                continue
            text = " ".join([a["id"], a.get("applicant", ""), a.get("premises_kind", ""), a.get("address", "")])
            if words and not words & set(_words(text)):
                continue
            items.append(received(a))
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                       f"any of the words {', '.join(sorted(words))}" if words else "") if x) or "every application"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The network system holds no connection application that matches."))

    @reg(app, "get", "/connection-applications/{application_id}", "get_connection_application",
         "Get one connection application with each checklist item measured",
         "Read one application for a new electricity connection, whole, in one call. First the application as received: id, "
         "status, received_on, the applicant and whether a person or a company, the kind of premises, the address, the region, "
         "the connection asked (a new connection), the service, load_kva (the load asked), supplying_transformer_id (named by "
         "the network planner from the address), documents_supplied (each with its checklist item) and what the applicant says. "
         "Then, under added_by_the_utility, what the system worked out: the date received written out; the supplying transformer "
         "from the network model with its rating, its peak load and its headroom in kVA (rating less peak load), or empty when "
         "the model holds no such transformer; every usage point the network model holds at the same address (matched word for "
         "word, ignoring case and punctuation), with its service, transformer or zone, meter and whether it is registered for life support; and checklist_measures, one for "
         "each of CL-1 to CL-6 with a standing in the words of the check's marks (met, not met, not stated, disagree), a "
         "sentence, a source and the facts it turns on. CL-1 to CL-4: the document supplied (met) or not (not met); CL-3 is not "
         "stated when the load is not given. CL-5: the load against the headroom; a load exactly equal to the headroom fits and "
         "is met; a larger load is not met, with the kVA over. CL-6: an electricity usage point at the address stands as "
         "disagree, because the application asks for a new connection; a usage point of another service is listed and does not "
         "count. The headroom is measured against the recorded peak load alone: other applications not yet connected are not "
         "taken off it. Where approved applications name the same transformer, approved_loads_on_the_transformer gives their loads "
         "and the headroom they leave, which a decision to approve turns on. An application that was decided on also holds "
         "decision: what was decided, by whom, the role, the date and the reasons given. The read approves "
         "nothing, quotes no charge and changes nothing in the network model. Saved checks are "
         "not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_connection_application(application_id: str = app_p):
        return whole(app_or_404(application_id))

    @reg(app, "get", "/connection-applications/{application_id}/checks", "list_connection_checks",
         "List the checks saved on a connection application",
         "Read every check saved on one connection application, oldest first, each with its version number, who wrote it and "
         "when, its rows (check, what the application shows, source, mark), its proposal and its summary. A saved check is a "
         "proposal for the connections engineer, not an approval. With no check saved the list is empty and a sentence says so. "
         "An id the system does not hold answers 404 with the id written out.")
    def list_connection_checks(application_id: str = app_p):
        a = app_or_404(application_id)
        items = a.get("check_drafts", [])
        return listing(items, application_id=a["id"], sentence=(f"{len(items)} saved check{'' if len(items) == 1 else 's'} on {a['id']}." if items
                                                                else f"No connection check is saved on {a['id']}."))

    @reg(app, "post", "/connection-applications/{application_id}/checks", "save_connection_check",
         "Save a check of a connection application for the connections engineer (draft)",
         "Save the check of one connection application: one row for each check, each with what the application shows, the "
         "source and a mark (met, not met, not stated, disagree), then the proposal (for the connections engineer, complete; "
         "for the connections engineer, a network study is needed; back to the applicant) and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: the "
         "status of the application stays as it was, nothing is approved, no charge is quoted and the network model is "
         "untouched. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is "
         "sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_connection_check(body: ConnectionCheck, application_id: str = app_p):
        a = app_or_404(application_id)
        rows = [r.model_dump() for r in body.rows]
        v = st.add_draft(a, "check_drafts", {"application_id": a["id"], "rows": rows, "proposal": body.proposal,
                                             "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {a['id']} as a draft. The application itself is unchanged."}

    @reg(app, "post", "/connection-applications/{application_id}/decision", "decide_connection_application",
         "Approve a connection application, send it to study or return it (change)",
         "Record the decision of a named connections engineer (AU-6) on one connection application: approve, send it to a network "
         "study, or return it to the applicant. This is a change, made by a person and never by an agent. The status becomes "
         "approved, sent to a network study or returned to the applicant, and the application keeps the decision with who made "
         "it, the role, the utility date, the reasons and the version of the saved check it rests on where one is given. The load "
         "of an approved application is held against its transformer: a later application is approved only within the headroom "
         "that approved applications have left, and a load exactly equal to what is left fits. CL-5 itself still measures against "
         "the recorded peak load alone. It connects nothing, quotes no charge and leaves the network model as it is. To approve, "
         "the system measures CL-1 to CL-6 as the read does, and each must be met. A study is for a load that does not fit the "
         "headroom, or does not fit what approved applications have left of it, once every other item is met. An application may "
         "be returned whatever the measures say. Refused, and nothing changed. With 404: the system does not hold the "
         "application, or does not hold the staff id. With 422: the decision is missing or not one of the three; the staff id is "
         "missing or blank; a return has no reasons; or a field is unknown or of the wrong form. With 409: the member of staff is "
         "not a connections engineer; the application is already decided (AU-10); no saved check has the version given; approve "
         "is asked while an item is not met, not stated or in disagreement, or while the headroom left is too small; or a study is "
         "asked while an item other than CL-5 is not met, not stated or in disagreement, while whether the load fits cannot be "
         "told, or while the load fits.")
    def decide_connection_application(body: ApplicationDecision, application_id: str = app_p):
        with st.lock:
            ident = application_id.strip().upper()
            a = d().get("nw_connection_applications", {}).get(ident)
            if a is None:
                raise decisions.refused(404, f"No connection application with id {ident}. The network system holds no connection "
                                             "application with that id.")
            reasons = decisions.written(body.reasons)
            if body.decision == "return to applicant":
                reasons = decisions.needed(body.reasons, f"{a['id']} goes back to the applicant with the reasons, and no reasons are "
                                                         "given.")
            who = decisions.holder(st, body.decided_by, ("connections engineer",))
            decisions.decided_once(a)
            check = decisions.saved_draft(a, "check_drafts", body.draft_version, "check")
            measures, tx = measures_of(a), transformer(a)
            against = [m for m in measures if m["standing"] != "met"]
            held = approved_loads(tx)
            left = None if tx is None else held["headroom_left_kva"] if held else tx["headroom_kva"]
            words = lambda ms: " ".join(f"{m['checklist_item']}, {m['standing']}: {m['sentence']}" for m in ms)  # noqa: E731
            if body.decision == "approve":
                if against:
                    raise decisions.refused(409, f"{a['id']} cannot be approved: {_join([m['checklist_item'] for m in against])} "
                                                 f"{'stands' if len(against) == 1 else 'stand'} against it. {words(against)}")
                if a["load_kva"] > left:
                    raise decisions.refused(409, f"{a['id']} cannot be approved: {held['sentence']} The load asked, {a['load_kva']} "
                                                 f"kVA, is more than that by {a['load_kva'] - left} kVA. "
                                                 f"{decisions.rule(st, 'AU-6')['text']} (AU-6)")
            elif body.decision == "network study":
                others = [m for m in against if m["checklist_item"] != "CL-5"]
                if others:
                    raise decisions.refused(409, f"{a['id']} is not ready for a network study: "
                                                 f"{_join([m['checklist_item'] for m in others])} "
                                                 f"{'stands' if len(others) == 1 else 'stand'} against it. {words(others)}")
                cl5 = next(m for m in measures if m["checklist_item"] == "CL-5")
                if cl5["standing"] == "not stated":
                    raise decisions.refused(409, f"Whether {a['id']} needs a network study cannot be told. {words([cl5])}")
                if a["load_kva"] <= left:
                    raise decisions.refused(409, f"{a['id']} needs no network study: its load fits. {words([cl5])}"
                                                 + (f" {held['sentence']}" if held else ""))
            decided = DECIDED[body.decision]
            record = {"decision": decided, **who}
            for name, value in (("reasons", reasons), ("note", decisions.written(body.note)),
                                ("check_version", check and check["version"])):
                if value:
                    record[name] = value
            a["decision"], a["status"] = record, decided
            st.save()
            after = approved_loads(tx) if body.decision == "approve" else None
            return {"applied": True, "kind": "change", "application_id": a["id"], "status": a["status"], "decision": record,
                    **({"approved_loads_on_the_transformer": after} if after else {}),
                    "message": f"{a['id']} is {decided} by {who['name']}, {who['role']}, on {long_date(who['on'])}."
                               + (f" {after['sentence']}" if after else "")
                               + " Nothing was connected and the network model is unchanged."}

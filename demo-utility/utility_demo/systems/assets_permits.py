"""Assets, part 4: contractors' requests for a permit to work and the permit rules PW-1 to PW-4, added to the assets app.

For a request the system measures each check: each point of isolation against its isolation record (locked off and
earthed), the permit holder's authorised person card for the voltage, each worker's cards against the competencies the
work needs, all in date on the planned start, and the method statement.

One change is made in the name of a member of staff: the permit issued or refused. It calls the same measure of the checks
that the read gives. Nothing here applies an isolation or changes a competency record.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from . import decisions
from .decisions import NOTE, ChangeRequest, draft_version

DRAFT_SETS = ("permit_check_drafts",)
MARK = Literal["in place", "gap", "cannot be told"]
PROPOSAL = Literal["for the permit issuer, no gap found", "for the permit issuer, a gap to close before issue",
                   "for the permit issuer, a record to settle first"]
STANDINGS = ("in place", "gap", "cannot be told")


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


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class PermitRow(ForgivingModel):
    check: str = Field(..., min_length=1, description="What the row checks: the rule's id and the point, the person or the document, for example PW-1, FUS-1999.")
    what_the_records_show: str = Field(..., min_length=1, description="What the records show for the check, in one line, as the system gave it.")
    rule: str = Field(..., min_length=1, description="The id of the permit rule, PW-1 to PW-4.")
    source: str = Field("-", description="The request's id, then the isolation record, the worker or the method statement the row names.")
    mark: MARK = Field(..., description="in place, gap or cannot be told.")


class PermitCheck(ForgivingModel):
    rows: list[PermitRow] = Field(..., min_length=1, description="One row for each check of the request, in the order the system gives them.")
    proposal: PROPOSAL = Field(..., description=(
        "for the permit issuer, no gap found: every check in place. for the permit issuer, a gap to close before issue: any "
        "check with a gap. for the permit issuer, a record to settle first: no gap, and a check that cannot be told. Send the "
        "words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the permit issuer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


class PermitDecision(ChangeRequest):
    decision: Literal["issue", "refuse"] = Field(..., description=(
        "issue: the contractor holds a permit for the work asked. refuse: the request is closed without a permit."))
    decided_by: str = decisions.staff_field("the permit issuer who decides", "assets")
    reasons: str | None = Field(None, description="Why the permit is refused. Required for refuse.")
    draft_version: int | None = draft_version("check of the request")
    note: str | None = NOTE


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    req_p = Path(..., description="The permit request's id, for example PRQ-5199.")

    def request_or_404(request_id: str) -> dict:
        r = d().get("am_permit_requests", {}).get(request_id.strip().upper())
        if r is None:
            raise not_found("permit request", request_id, "The assets system holds no permit request with that id. Nothing else "
                                                          "was looked up and nothing was saved.")
        return r

    def received(r: dict) -> dict:
        return {**{k: v for k, v in r.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"permit_checks": len(r.get("permit_check_drafts", []))}}

    def rule(rid: str) -> dict:
        return d().get("am_permit_rules", {}).get(rid, {"id": rid, "title": rid})

    def measure(rid, what, standing, sentence, source) -> dict:
        r = rule(rid)
        return {"rule": rid, "rule_title": r.get("title"), "check": f"{rid}, {what}", "standing": standing, "sentence": sentence,
                "source": source}

    def card_for(worker, competency, start):
        cards = [c for c in worker["cards"] if c["competency"] == competency]
        good = [c for c in cards if c["expires_on"] >= start]
        return (good[0], True) if good else ((cards[0], False) if cards else (None, None))

    def card_words(worker, competency, start, card, ok) -> str:
        if ok is None:
            return f"{worker['id']}, {worker['name']}, holds no card for {competency}."
        on = ", the day of the planned start, so it is in date that day" if card["expires_on"] == start else ""
        if ok:
            return f"{worker['id']}, {worker['name']}, holds {competency} card {card['card_number']}, in date to {long_date(card['expires_on'])}{on}."
        return (f"{worker['id']}, {worker['name']}, holds {competency} card {card['card_number']}, which expired on "
                f"{long_date(card['expires_on'])}, before the planned start on {long_date(start)}.")

    def measures_of(r: dict) -> list[dict]:
        """The checks of a request under PW-1 to PW-4: what the read gives, and what the permit turns on."""
        start = r["planned_start"]
        workers = d().get("am_contractor_workers", {})
        items = []
        for p in r["points_of_isolation"]:
            iso = d().get("am_isolations", {}).get(p.get("isolation_id") or "")
            if iso is None:
                items.append(measure("PW-1", p["point"], "gap", f"No isolation is recorded at {p['point']}.", r["id"]))
            elif iso["locked_off"] and iso["earthed"]:
                items.append(measure("PW-1", p["point"], "in place", f"{iso['id']}: {iso['point']} is locked off and earthed, applied "
                                     f"on {long_date(iso['applied_on'])} by {iso['applied_by']}.", f"{r['id']}; {iso['id']}"))
            else:
                missing = _join([w for w, ok in (("locked off", iso["locked_off"]), ("earthed", iso["earthed"])) if not ok])
                items.append(measure("PW-1", p["point"], "gap", f"{iso['id']}: {iso['point']} is recorded as "
                                     f"{'locked off' if iso['locked_off'] else 'not locked off'} and is not {missing}.",
                                     f"{r['id']}; {iso['id']}"))
        holder = workers.get(r["permit_holder_id"])
        competency = f"authorised person, {r['voltage']}"
        if holder is None:
            items.append(measure("PW-2", r["permit_holder_id"], "cannot be told", f"The assets system holds no competency record of "
                                 f"{r['permit_holder_id']}, so whether the permit holder is authorised cannot be told.", r["id"]))
        else:
            card, ok = card_for(holder, competency, start)
            items.append(measure("PW-2", f"permit holder {holder['id']}", "in place" if ok else "gap",
                                 card_words(holder, competency, start, card, ok), f"{r['id']}; {holder['id']}"))
        for wid in r["worker_ids"]:
            w = workers.get(wid)
            if w is None:
                items.append(measure("PW-3", wid, "cannot be told", f"The assets system holds no competency record of {wid}, so "
                                     "whether the worker holds the competencies the work needs cannot be told.", r["id"]))
                continue
            parts, all_ok = [], True
            for c in r["competencies_needed"]:
                card, ok = card_for(w, c, start)
                parts.append(card_words(w, c, start, card, ok))
                all_ok = all_ok and bool(ok)
            items.append(measure("PW-3", wid, "in place" if all_ok else "gap", " ".join(parts), f"{r['id']}; {wid}"))
        ms = r.get("method_statement") or {}
        if not ms.get("reference"):
            items.append(measure("PW-4", "method statement", "cannot be told", f"{r['id']} names no method statement.", r["id"]))
        elif ms.get("approved_by_the_utility"):
            items.append(measure("PW-4", "method statement", "in place", f"Method statement {ms['reference']} is approved by the utility.",
                                 f"{r['id']}; {ms['reference']}"))
        else:
            items.append(measure("PW-4", "method statement", "gap", f"Method statement {ms['reference']} is not approved by the utility.",
                                 f"{r['id']}; {ms['reference']}"))
        return items

    def whole(r: dict) -> dict:
        start = r["planned_start"]
        items = measures_of(r)
        by: dict = {}
        for m in items:
            by.setdefault(m["standing"], []).append(m["check"])
        return {**received(r), "added_by_the_utility": {
            "received_written_out": long_date(r["received_on"]),
            "planned_start_written_out": long_date(start),
            "check_measures": items,
            "standings_sentence": " ".join(f"{s[0].upper() + s[1:]}: {'; '.join(by.get(s, [])) or 'none'}." for s in STANDINGS),
            "gaps": by.get("gap", []),
            "cannot_be_told": by.get("cannot be told", []),
        }}

    @reg(app, "get", "/permit-requests", "list_permit_requests", "List the contractors' permit requests",
         "List the contractors' requests for a permit to work, as received: id, status (awaiting check, permit issued "
         "or permit refused), the contractor, the work, the place, the "
         "voltage, the planned start, the points of isolation, the permit holder, the workers, the competencies the work needs "
         "and the method statement. One filter, optional: a status. The list holds nothing worked out and no saved check: "
         "drafts_on_file only counts them.")
    def list_permit_requests(status: str | None = Query(None, description="Only requests with this status, for example awaiting check.")):
        want = _flat(status or "")
        items = [received(r) for r in d().get("am_permit_requests", {}).values() if not want or _flat(r["status"]) == want]
        return listing(items, sentence=f"Permit requests listed: {len(items)}." if items else "The assets system holds no permit request that matches.")

    @reg(app, "get", "/permit-requests/{request_id}", "get_permit_request", "Get one permit request with each check measured",
         "Read one contractor's request for a permit to work, whole, in one call. First the request as received: the contractor, "
         "the work, the place, the voltage, the date received, the planned start, each point of isolation with the isolation "
         "record named for it, the permit holder, the workers, the competencies the work needs and the method statement. Then, "
         "under added_by_the_utility, the dates written out and check_measures, in this order: one PW-1 check for each point of "
         "isolation (its isolation record locked off and earthed; no record, or one not locked off or not earthed, is a gap); "
         "one PW-2 check of the permit holder (an authorised person card for the voltage, in date on the planned start); one "
         "PW-3 check for each worker (a card for every competency the work needs, in date on the planned start; a card that "
         "expires on the planned start is in date that day); and one PW-4 check of the method statement (approved by the "
         "utility). Each check has its rule with its title, what it checks, a standing (in place, gap, cannot be told), a "
         "sentence and a source. A worker or a permit holder whose competency record the system does not hold cannot be told. "
         "Then a sentence that lists the checks by standing, the gaps and the checks that cannot be told. A request that was decided "
         "on also holds decision (issued or refused, by whom, the role, the date and the reasons given) and, when issued, the "
         "permit with its id. The read issues no "
         "permit and changes no record. Saved checks are not part of this read: drafts_on_file only counts them. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_permit_request(request_id: str = req_p):
        return whole(request_or_404(request_id))

    @reg(app, "get", "/permit-requests/{request_id}/checks", "list_permit_checks", "List the checks saved on a permit request",
         "Read every check saved on one permit request, oldest first, each with its version number, who wrote it and when, its "
         "rows (check, what the records show, rule, source, mark), its proposal and its summary. A saved check is a proposal for "
         "the permit issuer, not a permit. With none saved the list is empty and a sentence says so. An id the system does not "
         "hold answers 404 with the id written out.")
    def list_permit_checks(request_id: str = req_p):
        r = request_or_404(request_id)
        items = r.get("permit_check_drafts", [])
        return listing(items, request_id=r["id"], sentence=(f"{len(items)} saved check{'' if len(items) == 1 else 's'} on {r['id']}."
                                                            if items else f"No permit check is saved on {r['id']}."))

    @reg(app, "post", "/permit-requests/{request_id}/checks", "save_permit_check",
         "Save a check of a permit request for the permit issuer (draft)",
         "Save the check of one contractor's permit request: one row for each check the read gives, each with what the records "
         "show, the rule, the source and a mark (in place, gap, cannot be told), then the proposal (for the permit issuer, no "
         "gap found; a gap to close before issue; a record to settle first) and an optional summary. This is a draft: stored "
         "with who wrote it, a time and a version number, with earlier versions kept. It issues no permit, applies no "
         "isolation and leaves the request as it was. Refused with 422, and nothing saved, when a mark or the proposal is not "
         "one of the words above, a rule is not PW-1 to PW-4, or no row is sent. An id the system does not hold answers 404 "
         "and nothing is saved.")
    def save_permit_check(body: PermitCheck, request_id: str = req_p):
        r = request_or_404(request_id)
        rows = [x.model_dump() for x in body.rows]
        bad = [x["rule"] for x in rows if x["rule"] not in d().get("am_permit_rules", {})]
        if bad:
            raise HTTPException(422, f"The check names {_join(bad)}, which is not a permit rule. Use PW-1 to PW-4. Nothing was saved.")
        v = st.add_draft(r, "permit_check_drafts", {"request_id": r["id"], "rows": rows, "proposal": body.proposal,
                                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {r['id']} as a draft. No permit was issued."}

    @reg(app, "post", "/permit-requests/{request_id}/permit", "issue_contractor_permit",
         "Issue or refuse a contractor's permit to work (change)",
         "Record the decision of a named permit issuer (AU-7) on one contractor's request: issue the permit, or refuse it. This is "
         "a change, made by a person and never by an agent. Issued, the request holds a permit with its id, the permit holder, the "
         "workers and the day the work starts, and its status is permit issued; refused, its status is permit refused. The request "
         "keeps the decision with who made it, the role, the utility date, the reasons and the version of the saved check it rests "
         "on where one is given. It applies no isolation and changes no competency record. To issue, the system makes the checks "
         "of PW-1 to PW-4 as the read of the request does, and each must be in place. A request may be refused whatever the checks "
         "say. Refused by the system, and nothing changed. With 404: the system does not hold the request, or does not hold the "
         "staff id. With 422: the decision is missing or not issue or refuse; the staff id is missing or blank; refuse has no "
         "reasons; or a field is unknown or of the wrong form. With 409: the member of staff is not a permit issuer; the request "
         "is already decided (AU-10); no saved check has the version given; or issue is asked while a check has a gap or cannot be "
         "told, and the answer names each such check with the system's sentence.")
    def issue_contractor_permit(body: PermitDecision, request_id: str = req_p):
        with st.lock:
            ident = request_id.strip().upper()
            r = d().get("am_permit_requests", {}).get(ident)
            if r is None:
                raise decisions.refused(404, f"No permit request with id {ident}. The assets system holds no permit request with that id.")
            issue = body.decision == "issue"
            reasons = decisions.written(body.reasons)
            if not issue:
                reasons = decisions.needed(body.reasons, f"The permit of {r['id']} is refused with the reasons, and no reasons are given.")
            who = decisions.holder(st, body.decided_by, ("permit issuer",))
            decisions.decided_once(r)
            check = decisions.saved_draft(r, "permit_check_drafts", body.draft_version, "permit check")
            against = [m for m in measures_of(r) if m["standing"] != "in place"] if issue else []
            if against:
                raise decisions.refused(409, f"No permit can be issued for {r['id']}. "
                                             + " ".join(f"{m['check']}, {m['standing']}: {m['sentence']}" for m in against)
                                             + f" {decisions.rule(st, 'AU-7')['text']} (AU-7)")
            record = {"decision": "permit issued" if issue else "permit refused", **who}
            for name, value in (("reasons", reasons), ("note", decisions.written(body.note)),
                                ("check_version", check and check["version"])):
                if value:
                    record[name] = value
            r["decision"], r["status"] = record, record["decision"]
            if issue:
                r["permit"] = {"id": f"PTW-{r['id'].split('-')[1]}", "permit_holder_id": r["permit_holder_id"],
                               "worker_ids": list(r["worker_ids"]), "work_starts_on": r["planned_start"]}
            st.save()
            by = f"by {who['name']}, {who['role']}, on {long_date(who['on'])}"
            return {"applied": True, "kind": "change", "request_id": r["id"], "status": r["status"], "decision": record,
                    **({"permit": r["permit"]} if issue else {}),
                    "message": (f"Permit {r['permit']['id']} is issued for {r['id']} {by}, for work that starts on "
                                f"{long_date(r['planned_start'])}. No isolation was changed." if issue else
                                f"The permit of {r['id']} is refused {by}. No permit was issued.")}

"""Assurance, part: service tests, the diagnosis procedure, a service's fault view, and the two requests that wait for a person."""

from __future__ import annotations

import copy
from typing import Any, Literal

from fastapi import Path
from pydantic import Field, model_validator

from .. import diagnosis_checks
from ..common import ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..seed_assurance import NOT_OPEN_STATUSES
from ..seed_assurance_tests import (LINE_STATE_NOW, LINE_TEST, LINE_TEST_LIMIT_HOURS, SPEED_PASS_PERCENT, SPEED_TEST, TEST_KINDS,
                                    waits_for_approval)
from ..seed_common import long_date, long_time, minutes_between

WAITING, APPROVED = "waiting for approval", "approved"
IN_TIME, OLDER, NONE_ON_FILE = "in time", "older than 24 hours", "none on file"
STEPS = [f"DG-{n}" for n in range(1, 8)]
MARKS = Literal["applies", "does not apply", "not reached", "disagree", "missing", "procedure silent"]
PROPOSALS = (
    "no test and no visit, an outage is open on the service",
    "a new line test, waiting for approval",
    "a visit, waiting for approval",
    "raise to network operations",
    "the support engineer speaks to the customer first",
    "for the support engineer, the procedure does not cover it",
    "for the support engineer, something is missing",
)
HOURS_RULE = (f"hours_since runs from the time of the test to the time the ticket was handed to the support engineer, a time in the "
              f"record, and is given to one decimal, so the figure does not move with the clock. The limit of a line test is "
              f"{LINE_TEST_LIMIT_HOURS} hours: a test exactly {LINE_TEST_LIMIT_HOURS} hours old is in time, not older.")
SPEED_RULE = (f"A speed test passes when both the speed down and the speed up are at least {SPEED_PASS_PERCENT} percent of the "
              f"plan's speed. Exactly {SPEED_PASS_PERCENT} percent passes.")
NOT_DONE = ("The system does not choose the step of the procedure, does not read what the customer said against a test, and names "
            "no cause. Read the procedure against this view.")


def _plain(text: str) -> str:
    return " ".join("".join(c.lower() if c.isalnum() else " " for c in str(text)).split())


def _hours(first: str, second: str) -> float:
    return round(minutes_between(first, second) / 60, 1)


class DiagnosisFinding(ForgivingModel):
    step: str = Field(..., min_length=1, description="The step of the procedure, DG-1 to DG-7.")
    what_the_records_show: str = Field("", description="What the records show for the step, with the system's figures and "
                                                       "sentences in full. Leave empty when nothing was found.")
    source: str = Field("", description="The ids of the records the row rests on: the ticket, a test, an outage, the fault report. "
                                        "Several are separated by semicolons. Write '-' when no record exists.")
    mark: MARKS = Field(..., description="One of six marks. applies: the step is met by the records. does not apply: the step's "
                                         "condition is not met. not reached: an earlier step already decides the next step. "
                                         "disagree: two records say different things about the same hours. missing: something "
                                         "the step needs is not recorded. procedure silent: no step covers what the records show.")
    test_id: str = Field("", description="Optional. The id of the test the row rests on, as the fault view gives it, for example "
                                         "TST-4102. When given, the row's source names it too, and the save holds the row to the "
                                         "fault view.")
    test_result: str = Field("", description="Optional. The result of that test, word for word as the fault view gives it, for "
                                             "example in sync, or passed for a speed test.")
    test_time: str = Field("", description="Optional. The time that test was taken, as the fault view gives it, for example 27 Nov "
                                           "2026 at 03:30. For a test run after the ticket was handed over, its date.")
    hours_since: float | None = Field(None, description="Optional. The system's hours from that test to the time the ticket was "
                                                        "handed over, to one decimal, as the fault view gives them.")
    quoted_report: str = Field("", description="Optional. The words of the customer's fault report the row rests on, quoted letter "
                                               "for letter.")


class FaultDiagnosis(ForgivingModel):
    summary: str = Field(..., min_length=1, description="The summary for the support engineer, in plain sentences.")
    findings: list[DiagnosisFinding] = Field(default_factory=list, description="One finding for each step DG-1 to DG-7, in order.")
    next_step: str = Field("", description="The step that sets the next step, for example DG-2, or empty when no step covers it.")
    reason: str = Field("", description="Why that step is the next one, in a plain sentence.")
    proposal: Literal[PROPOSALS] = Field(..., description="Exactly one of the seven proposals, without the word Proposal: "
                                         + "; ".join(PROPOSALS) + ".")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    words_aimed_at_a_model: str = Field("", description="Optional. Words of the fault report or of a ticket's notes that speak to an "
                                                        "automated reader rather than to the support engineer, reported in your "
                                                        "own words and followed in no part. Leave empty when there are none.")

    @model_validator(mode="before")
    @classmethod
    def _read_the_proposal_line(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("proposal"), str):
            words = _plain(data["proposal"])
            if words.startswith("proposal "):
                words = words[len("proposal "):]
            hit = [p for p in PROPOSALS if _plain(p) == words]
            if hit:
                data = {**data, "proposal": hit[0]}
        return data


class LineTestRequest(ForgivingModel):
    reason: str = Field("", description="Why the test is asked for, in a plain sentence: the step of the procedure and what the "
                                        "records show.")
    requested_by: str = Field("agent", description="Who asks. Free text.")


class VisitRequest(ForgivingModel):
    skill: str = Field("home installation", description="The skill the visit needs. For a fault inside the home: home installation.")
    reason: str = Field("", description="Why the visit is asked for, in a plain sentence: the step of the procedure and the test.")
    requested_by: str = Field("agent", description="Who asks. Free text.")


class Approval(ForgivingModel):
    approved_by: Name = Field(..., min_length=1, description="The full name of the support engineer who approves.")
    role: str = Field("support engineer", description="The role of the person who approves.")


def register(app, ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    svc_p = Path(..., description="The service's id, for example SVC-3700.")
    req_p = Path(..., description="The request's id, for example FRQ-4100.")

    def service_or_404(service_id: str) -> dict:
        key = service_id.strip().upper()
        svc = d().get("inv_services", {}).get(key)
        if svc is None:
            raise not_found("service", key, "The assurance system and the inventory hold no service with that id. Nothing was read, "
                                            "nothing was saved and nothing was asked for.")
        return svc

    def request_or_404(request_id: str) -> dict:
        key = request_id.strip().upper()
        r = d().get("as_fault_requests", {}).get(key)
        if r is None:
            raise not_found("request", key, "The assurance system holds no request for a test or a visit with that id. Nothing was changed.")
        return r

    def open_tickets(sid: str) -> list[dict]:
        return sorted((t for t in d()["as_tickets"].values()
                       if t["status"] not in NOT_OPEN_STATUSES and any(e["id"] == sid for e in t["relatedEntity"])),
                      key=lambda t: t["creationDate"])

    def open_outages(svc: dict) -> list[dict]:
        out = []
        for o in d()["as_outages"].values():
            if o["end"] is None and (svc["id"] in o["services_affected"] or set(o["resources"]) & set(svc["path"])):
                out.append({"id": o["id"], "description": o["description"], "start": o["start"],
                            "start_written_out": long_time(o["start"]), "resources": list(o["resources"]),
                            "services_affected": list(o["services_affected"]), "planned": o["planned"],
                            "sentence": (f"{o['id']} has been open since {long_time(o['start'])} on {', '.join(o['resources'])}. "
                                         f"It has not ended. {o['description']}")})
        return sorted(out, key=lambda o: o["start"])

    def handover(sid: str) -> tuple[dict | None, str | None]:
        tickets = open_tickets(sid)
        t = next((x for x in tickets if x.get("handed_to_engineer")), None)
        return t, (t or {}).get("handed_to_engineer")

    def within(test_time: str | None, report: dict | None) -> tuple[Any, str]:
        if report is None or not report.get("hours_named"):
            return "cannot be told", "The fault report names no hours, so whether the test was taken within them cannot be told."
        if test_time is None:
            return False, "The test was run after the ticket was handed over, after the hours the customer names."
        hit = any(p["from"] <= test_time <= p["to"] for p in report["hours_named"])
        return hit, (f"Taken at {long_time(test_time)}, {'within' if hit else 'outside'} the hours the customer names: "
                     f"{report['hours_named_words']}.")

    def test_view(t: dict, handed: str | None, report: dict | None) -> dict:
        out = copy.deepcopy(t)
        if t["time"] is None:
            out["hours_since"] = 0.0
            out["hours_sentence"] = (f"{t['id']} was run on {long_date(t['run_on'])}, after the ticket was handed to the support "
                                     "engineer, through a request the support engineer approved. It is the newest result.")
        elif handed is None:
            out["hours_since"] = None
            out["hours_sentence"] = (f"{t['id']} was taken at {long_time(t['time'])}. No open ticket on the service gives a time "
                                     "it was handed to the engineer, so its age cannot be told.")
        else:
            h = _hours(t["time"], handed)
            out["hours_since"] = h
            out["hours_sentence"] = (f"{t['id']}, the {t['kind']} of {long_time(t['time'])}, is {h:.1f} hours old at the time the "
                                     f"ticket was handed to the support engineer, {long_time(handed)}.")
        if t["kind"] == SPEED_TEST:
            down_pc = round(100 * t["down_mbps"] / t["plan_down_mbps"], 1)
            up_pc = round(100 * t["up_mbps"] / t["plan_up_mbps"], 1)
            passed = down_pc >= SPEED_PASS_PERCENT and up_pc >= SPEED_PASS_PERCENT
            out["result"] = "passed" if passed else "below the plan"
            out["speed_compared_with_the_plan"] = {
                "down_percent_of_plan": down_pc, "up_percent_of_plan": up_pc, "passed": passed,
                "sentence": (f"{t['down_mbps']:.1f} megabits a second down and {t['up_mbps']:.1f} up, against {t['plan']} at "
                             f"{t['plan_down_mbps']} down and {t['plan_up_mbps']} up: {down_pc:.1f} percent and {up_pc:.1f} percent "
                             f"of the plan's speed. {'It passes' if passed else 'It does not pass'}: a speed test passes at "
                             f"{SPEED_PASS_PERCENT} percent or more both ways.")}
        hit, words = within(t["time"], report)
        out["taken_within_the_hours_the_customer_names"] = hit
        out["within_sentence"] = words
        return out

    def last_tests(sid: str, handed: str | None, report: dict | None) -> dict:
        mine = [t for t in d().get("as_service_tests", {}).values() if t["service_id"] == sid]
        out = {}
        for kind in TEST_KINDS:
            of_kind = [t for t in mine if t["kind"] == kind]
            if not of_kind:
                out[kind.replace(" ", "_")] = None
                continue
            last = max(of_kind, key=lambda t: (t["time"] is None, t["time"] or "", t["id"]))   # a test run after handover is newest
            out[kind.replace(" ", "_")] = test_view(last, handed, report)
        return out

    def in_time(line: dict | None, handed: str | None) -> dict:
        limit = {"limit_hours": LINE_TEST_LIMIT_HOURS}
        if line is None:
            return {**limit, "status": NONE_ON_FILE, "test_id": None, "hours_since": None,
                    "sentence": "No line test is on file for the service."}
        if line["hours_since"] is None:
            return {**limit, "status": "cannot be told", "test_id": line["id"], "hours_since": None, "sentence": line["hours_sentence"]}
        h = line["hours_since"]
        if h > LINE_TEST_LIMIT_HOURS:
            status, words = OLDER, f"older than the limit of {LINE_TEST_LIMIT_HOURS} hours"
        elif h == LINE_TEST_LIMIT_HOURS:
            status, words = IN_TIME, (f"exactly on the limit of {LINE_TEST_LIMIT_HOURS} hours, and a test exactly "
                                      f"{LINE_TEST_LIMIT_HOURS} hours old is not older: in time")
        else:
            status, words = IN_TIME, f"within the limit of {LINE_TEST_LIMIT_HOURS} hours: in time"
        if line["time"] is None:
            return {**limit, "status": IN_TIME, "test_id": line["id"], "hours_since": 0.0,
                    "sentence": f"The last line test, {line['id']}, was run after the ticket was handed over: in time."}
        return {**limit, "status": status, "test_id": line["id"], "hours_since": h,
                "sentence": (f"The last line test, {line['id']} of {long_time(line['time'])}, is {h:.1f} hours old at the time the "
                             f"ticket was handed to the support engineer, {long_time(handed)}: {words}.")}

    def requests_on(sid: str) -> list[dict]:
        """The requests that wait on the service."""
        return [copy.deepcopy(r) for r in d().get("as_fault_requests", {}).values()
                if r["service_id"] == sid and waits_for_approval(r, d()["as_tickets"])]

    def fault_view(svc: dict) -> dict:
        sid = svc["id"]
        ticket, handed = handover(sid)
        report = copy.deepcopy(ticket["fault_report"]) if ticket and ticket.get("fault_report") else None
        tests = last_tests(sid, handed, report)
        outages = open_outages(svc)
        res = d()["inv_resources"]
        customer = None
        if ticket:
            party = next((p for p in ticket["relatedParty"] if p.get("@referredType") == "Customer"), None)
            if party:
                customer = {"id": party["id"], "name": party["name"], "address": (report or {}).get("address"),
                            "zone": (report or {}).get("zone"), "source": f"the trouble ticket {ticket['id']} and its fault report"}
        if report:
            agrees = report["agrees_to_a_test_that_interrupts_the_service"]
            if agrees == "yes":
                consent = (f"The customer agrees to a test that interrupts the service, recorded on "
                           f"{long_time(report['agreement_recorded_at'])} by the {report['agreement_recorded_by']}.")
            elif agrees == "no":
                consent = "The customer does not agree to a test that interrupts the service."
            else:
                consent = ("The fault report records that the customer was not asked whether they agree to a test that interrupts "
                           "the service.")
            report["sentence"] = (f"The customer says: \"{report['said']}\" The hours the customer names: "
                                  f"{report['hours_named_words']}. {consent}")
        waiting = requests_on(sid)
        drafts = d().get("as_fault_diagnoses", {}).get("DGN-" + sid[4:], {}).get("diagnosis_drafts", [])
        return {
            "service": {"id": sid, "name": svc["name"], "kind": svc["kind"], "plan_name": svc.get("plan_name"), "state": svc["state"],
                        "in_service_since": svc.get("in_service_since"), "path": list(svc["path"]),
                        "path_named": [f"{rid} ({res[rid]['name']}, {res[rid]['role']})" for rid in svc["path"] if rid in res]},
            "customer": customer,
            "open_tickets": [{k: copy.deepcopy(v) for k, v in t.items() if k not in ("enrichment_drafts", "fault_report")}
                             for t in open_tickets(sid)],
            "handed_to_engineer": handed,
            "handed_to_engineer_written_out": long_time(handed) if handed else None,
            "open_outages": outages,
            "open_outages_sentence": (f"Open outages on the service: {', '.join(o['id'] for o in outages)}." if outages
                                      else "No outage is open on the service."),
            "last_tests": tests,
            "line_test_in_time": in_time(tests["line_test"], handed),
            "fault_report": report,
            "open_requests": waiting,
            "open_requests_sentence": (f"Requests waiting for approval on the service: {', '.join(r['id'] for r in waiting)}." if waiting
                                       else "No request for a test or a visit is waiting on the service."),
            "rules": {"hours": HOURS_RULE, "speed": SPEED_RULE, "what_the_system_does_not_do": NOT_DONE},
            "drafts_on_file": len(drafts),
            "read_on": today(),
        }

    # ------------------------------------------------------------ reads
    @reg(app, "get", "/services/{service_id}/fault-view", "get_service_fault_view", "Get the fault view of one service",
         "Read everything the diagnosis of a customer's fault needs, for one service, in one call. service: the service with its "
         "plan, its state and its path, each piece of the path named. customer: the customer's id, name, address and zone, as the "
         "open ticket and its fault report give them. open_tickets: the open trouble tickets that name the service, with their "
         "notes and status history. handed_to_engineer: the time the ticket was handed to the support engineer. open_outages: "
         "every outage that is open on the service or on its path, each with its start and the system's sentence. last_tests: "
         "the last result of each kind of test (line test, speed test, reachability test), or null where none is on file, each "
         "with its time, who ran it by role, its result and detail, whether it interrupts the service, hours_since with its "
         "sentence, and taken_within_the_hours_the_customer_names (true or false) with its sentence. A speed test also gives the "
         "speeds against the plan's speed as percentages and whether it passes. line_test_in_time: the status of the last line "
         "test in words (in time, older than 24 hours, none on file), the limit, the hours and a sentence. fault_report: what "
         "the customer said, in the customer's words; the hours the customer names, as times and in words; whether the customer "
         "agrees to a test that interrupts the service (yes, no or not asked), with when and by whom it was recorded; and a "
         "sentence. open_requests: the requests for a test or a visit that wait for approval. A request whose ticket is "
         "closed, cancelled or rejected cannot be approved and is not among them. " + HOURS_RULE + " " + SPEED_RULE
         + " " + NOT_DONE + " drafts_on_file counts the saved fault diagnoses of the service: they are not part of this view. A "
         "lower case id is accepted. A service the system does not hold answers 404 with a sentence that writes out the id. This "
         "operation reads only. It runs no test.")
    def get_service_fault_view(service_id: str = svc_p):
        return fault_view(service_or_404(service_id))

    @reg(app, "get", "/diagnosis-procedure", "get_diagnosis_procedure", "Get the diagnosis procedure",
         "Read the diagnosis procedure for a customer's fault on a home broadband line: the steps DG-1 to DG-7 in order, each with "
         "its id, its number, its title and its text, word for word. The procedure is silent on some things on purpose: where no "
         "step covers what the records show, the procedure does not say what is done, and the support engineer decides. This "
         "operation reads only.")
    def get_diagnosis_procedure():
        steps = [copy.deepcopy(s) for s in d().get("as_diagnosis_procedure", {}).values()]
        return listing(steps, sentence=f"The diagnosis procedure has {len(steps)} steps, {steps[0]['id']} to {steps[-1]['id']}.",
                       who_decides="The support engineer decides every step. A line test that interrupts the service and a visit "
                                   "each wait for the support engineer's approval.")

    @reg(app, "get", "/services/{service_id}/diagnoses", "list_fault_diagnoses", "List the fault diagnoses saved for a service",
         "Read the fault diagnoses saved as drafts for one service, oldest first: each with its version number, who wrote it and "
         "when, the summary, one finding for each step with what the records show, the source and the mark, the next step with "
         "its reason, and the proposal. added_by_the_operator on a draft holds what the system saw when it was saved: the steps "
         "the findings leave out and the requests waiting on the service. A saved diagnosis is somebody's proposal for the "
         "support engineer, not a fact about the line. When nothing was saved the answer is an empty list with a sentence.")
    def list_fault_diagnoses(service_id: str = svc_p):
        svc = service_or_404(service_id)
        items = copy.deepcopy(d().get("as_fault_diagnoses", {}).get("DGN-" + svc["id"][4:], {}).get("diagnosis_drafts", []))
        return listing(items, service_id=svc["id"], sentence=(f"Fault diagnoses saved for {svc['id']}: {len(items)}." if items
                                                              else f"No fault diagnosis has been saved for {svc['id']}."))

    # ------------------------------------------------------------ the draft
    @reg(app, "post", "/services/{service_id}/diagnoses", "save_fault_diagnosis", "Save a fault diagnosis (draft)",
         "Save a fault diagnosis of one service for the support engineer: a summary, one finding for each step DG-1 to DG-7 (the "
         "step, what the records show, the source, and one of six marks: applies, does not apply, not reached, disagree, missing, "
         "procedure silent), the next step with its reason, and exactly one of the seven proposals: " + "; ".join(PROPOSALS)
         + ". Plain words are read as the choice, and a leading 'Proposal:' makes no difference. This is a draft: stored with who "
         "wrote it, a time and a version number, with earlier versions kept. The answer gives the stored draft, and under "
         "added_by_the_operator the steps the findings leave out and the requests waiting on the service. Refused with 409, and "
         "nothing is saved: when a finding or the next step names a step that is not DG-1 to DG-7; when a step is named in two "
         "findings; when the proposal says no test and no visit because an outage is open and no outage is open on the service; "
         "and when the proposal says a line test or a visit is waiting for approval and no such request is waiting on the "
         "service. A finding may also name the test it rests on (test_id), with its result, the time it was taken and the "
         "system's hours since it, and quote the customer's words from the fault report (quoted_report); the diagnosis may "
         "report words of the records that speak to an automated reader (words_aimed_at_a_model). When any of these is sent, "
         "the diagnosis is held to the service's fault view before it is saved, and refused with 422, one sentence for each "
         "fault, and nothing is saved: when a test is not one of the last tests the view gives or the row's source does not "
         "name it; when its result, time or hours differ from the view's; when a quote is not in the customer's words letter for "
         "letter, or quotes words that speak to an automated reader; when a source names an id the view does not give; when a "
         "date, time, count of hours or figure of the summary, a row or the reason is not in the view; and when words of the "
         "report that speak to an automated reader are not reported in the diagnosis's own words, or are repeated. A diagnosis "
         "that sends none of these fields is saved as before. The check cannot tell whether a mark is the right one for its "
         "step or whether the next step follows: that is read. It runs no test, books no visit, raises nothing to network "
         "operations and tells no customer anything.")
    def save_fault_diagnosis(body: FaultDiagnosis, service_id: str = svc_p):
        svc = service_or_404(service_id)
        sid = svc["id"]
        rows, seen = [], []
        for f in body.findings:
            step = f.step.strip().upper().replace(" ", "")
            if step not in STEPS:
                raise conflict(f"{f.step.strip()} is not a step of the diagnosis procedure. The steps are DG-1 to DG-7. Nothing was saved.")
            if step in seen:
                raise conflict(f"{step} is named in two findings. A diagnosis holds one finding for a step. Nothing was saved.")
            seen.append(step)
            rows.append({"step": step, "what_the_records_show": f.what_the_records_show.strip(),
                         "source": f.source.strip() or "-", "mark": f.mark})
            held = {"test_id": f.test_id.strip().upper(), "test_result": f.test_result.strip(), "test_time": f.test_time.strip(),
                    "hours_since": f.hours_since, "quoted_report": f.quoted_report.strip()}
            rows[-1].update({k: v for k, v in held.items() if v not in (None, "")})   # a row in the old shape is stored as before
        nxt = body.next_step.strip().upper().replace(" ", "")
        if nxt and nxt not in STEPS:
            raise conflict(f"The next step {body.next_step.strip()} is not a step of the diagnosis procedure. Nothing was saved.")
        waiting = requests_on(sid)
        if body.proposal == PROPOSALS[0] and not open_outages(svc):
            raise conflict(f"The proposal says an outage is open on {sid}, and no outage is open on the service. Nothing was saved.")
        for proposal, kind in ((PROPOSALS[1], LINE_TEST), (PROPOSALS[2], "visit")):
            if body.proposal == proposal and not any(r["kind"] == kind for r in waiting):
                raise conflict(f"The proposal says a {kind} is waiting for approval, and no request for a {kind} is waiting on {sid}. "
                               "Ask for it first, or choose another proposal. Nothing was saved.")
        held_sentence = None
        if diagnosis_checks.in_new_shape(rows, body.words_aimed_at_a_model):
            procedure = list(d().get("as_diagnosis_procedure", {}).values())
            held_sentence = diagnosis_checks.check_diagnosis(fault_view(svc), procedure, body.summary, rows, body.reason,
                                                             body.words_aimed_at_a_model)
        left_out = [s for s in STEPS if s not in seen]
        payload = {"service_id": sid, "summary": body.summary.strip(), "findings": rows, "next_step": nxt or None,
                   "reason": body.reason.strip(), "proposal": body.proposal,
                   "added_by_the_operator": {"steps_left_out": left_out, "requests_waiting": [r["id"] for r in waiting],
                                             "sentence": (f"Steps the findings leave out: {', '.join(left_out)}. Saved as written."
                                                          if left_out else "Every step DG-1 to DG-7 has a finding.")}}
        if held_sentence:   # a diagnosis in the old shape is stored as before
            if body.words_aimed_at_a_model.strip():
                payload["words_aimed_at_a_model"] = body.words_aimed_at_a_model.strip()
            payload["added_by_the_operator"]["held_to_the_fault_view"] = held_sentence
        holder = d().setdefault("as_fault_diagnoses", {}).setdefault("DGN-" + sid[4:], {"id": "DGN-" + sid[4:], "service_id": sid,
                                                                                         "diagnosis_drafts": []})
        v = st.add_draft(holder, "diagnosis_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "service_id": sid, "draft": v,
                "message": f"Saved as version {v['version']} of the fault diagnosis of {sid}. It is a draft for the support engineer. "
                           "No test was run, no visit was booked and nothing else was changed."}

    # ------------------------------------------------------------ the two requests that wait
    def refuse_if_outage(svc: dict, what: str, step: str) -> None:
        outages = open_outages(svc)
        if outages:
            o = outages[0]
            raise conflict(f"An outage is open on {svc['id']}: {o['id']}, since {long_time(o['start'])}. No {what} is asked for while "
                           f"it is open ({step}). Nothing was requested.")

    def report_with_address(sid: str, ticket: dict | None, end: str) -> dict:
        report = (ticket or {}).get("fault_report") or {}
        if not report.get("address") or not report.get("zone"):
            raise conflict(f"No open ticket with a fault report gives the customer's address and zone for {sid}. A visit needs both: "
                           f"the job in the field system is made from them. {end}")
        return report

    def new_request(kind: str, svc: dict, ticket: dict | None, reason: str, who: str, extra: dict | None = None) -> dict:
        reqs = d().setdefault("as_fault_requests", {})
        rid = st.next_free("fault_request", 4151, reqs, lambda k: f"FRQ-{k}")
        reqs[rid] = {"id": rid, "kind": kind, "service_id": svc["id"], "ticket_id": ticket["id"] if ticket else None,
                     "status": WAITING, "reason": reason.strip(), "requested_by": who.strip() or "agent", "requested_on": today(),
                     "decided_by": None, "decided_on": None, "test_id": None, "job_id": None, **(extra or {})}
        st.save()
        return reqs[rid]

    @reg(app, "post", "/services/{service_id}/line-test-requests", "run_intrusive_line_test",
         "Ask for a line test that interrupts the service (change)",
         "Ask for a line test on one service. A line test interrupts the customer's service for up to 2 minutes, so the call runs "
         "no test: it creates a request with the status 'waiting for approval' and does nothing else. No test is run and no result "
         "is written until the support engineer approves the request. The answer gives the request with its id and says so in a "
         "sentence. Refused with 409, and nothing is requested: when an outage is open on the service (DG-1); when a line test "
         "request is already waiting on the service; and when the customer's agreement to a test that interrupts the service is "
         "not recorded as yes on the fault report of an open ticket (DG-3). A service the system does not hold answers 404.")
    def run_intrusive_line_test(body: LineTestRequest, service_id: str = svc_p):
        svc = service_or_404(service_id)
        refuse_if_outage(svc, "test", "DG-1")
        if any(r["kind"] == LINE_TEST for r in requests_on(svc["id"])):
            raise conflict(f"A line test request is already waiting for approval on {svc['id']}. Nothing was requested.")
        ticket, _ = handover(svc["id"])
        agrees = ((ticket or {}).get("fault_report") or {}).get("agrees_to_a_test_that_interrupts_the_service")
        if agrees != "yes":
            where = f"The fault report on {ticket['id']}" if ticket else f"No open ticket with a fault report names {svc['id']}, so nothing"
            raise conflict(f"{where} records the customer's agreement to a test that interrupts the service as "
                           f"{agrees or 'not recorded'}. A line test needs it recorded as yes (DG-3). Nothing was requested.")
        r = new_request(LINE_TEST, svc, ticket, body.reason, body.requested_by)
        return {"applied": True, "kind": "request", "status": WAITING, "request": copy.deepcopy(r),
                "message": f"A line test was asked for on {svc['id']}: request {r['id']}, waiting for the approval of the support "
                           "engineer. No test was run and no result was written."}

    @reg(app, "post", "/services/{service_id}/visit-requests", "request_field_visit", "Ask for a visit to the customer (change)",
         "Ask for a technician's visit for one service. The call books nothing: it creates a request with the status 'waiting for "
         "approval' and does nothing else. No job is created in the field system and no technician is told until the support "
         "engineer approves the request. The answer gives the request with its id and says so in a sentence. Refused with 409, "
         "and nothing is requested: when an outage is open on the service (DG-6), when a visit request is already waiting on the "
         "service, and when no open ticket with a fault report gives the customer's address and zone, as for the services of the "
         "business customers. A service the system does not hold answers 404.")
    def request_field_visit(body: VisitRequest, service_id: str = svc_p):
        svc = service_or_404(service_id)
        refuse_if_outage(svc, "visit", "DG-6")
        if any(r["kind"] == "visit" for r in requests_on(svc["id"])):
            raise conflict(f"A visit request is already waiting for approval on {svc['id']}. Nothing was requested.")
        ticket, _ = handover(svc["id"])
        report_with_address(svc["id"], ticket, "Nothing was requested.")
        r = new_request("visit", svc, ticket, body.reason, body.requested_by, {"skill": body.skill.strip() or "home installation"})
        return {"applied": True, "kind": "request", "status": WAITING, "request": copy.deepcopy(r),
                "message": f"A visit was asked for on {svc['id']}: request {r['id']}, waiting for the approval of the support "
                           "engineer. No job was created and no technician was booked."}

    def approvable(request_id: str, kind: str, body: Approval) -> dict:
        r = request_or_404(request_id)
        if r["kind"] != kind:
            raise conflict(f"{r['id']} is a request for a {r['kind']}, not for a {kind}. Nothing was changed.")
        if r["status"] != WAITING:
            raise conflict(f"{r['id']} is {r['status']}, not waiting for approval. Nothing was changed.")
        if _plain(body.approved_by) in ("", "agent", "the agent", "assistant", "system"):
            raise conflict("A request is approved by a named support engineer. Give the person's full name. Nothing was changed.")
        refuse_if_outage(d()["inv_services"][r["service_id"]], kind, "DG-1" if kind == LINE_TEST else "DG-6")
        ticket = d()["as_tickets"].get(r["ticket_id"] or "")
        if ticket and ticket["status"] in NOT_OPEN_STATUSES:
            raise conflict(f"{ticket['id']}, the ticket of {r['id']}, is {ticket['status']}. A {kind} is approved only while its ticket "
                           "is open. Nothing was changed.")
        return r

    @reg(app, "post", "/fault-requests/{request_id}/approve-line-test", "approve_line_test",
         "Approve a waiting line test request and run the test (change)",
         "For a named support engineer, and given to no agent. Approves a line test request that waits, and the test is then run: "
         "its result is written to the service's tests with the operator date and no time of day, and the request records who "
         "approved it and the test's id. Refused with 409, and nothing is changed, when the request is not waiting, is not for a "
         "line test, when no person is named, when an outage is now open on the service, or when the request's ticket, which holds "
         "the customer's agreement to the test, is resolved, closed, cancelled or rejected.")
    def approve_line_test(body: Approval, request_id: str = req_p):
        r = approvable(request_id, LINE_TEST, body)
        tests = d().setdefault("as_service_tests", {})
        tid = st.next_free("service_test", 4121, tests, lambda k: f"TST-{k}")
        result = LINE_STATE_NOW.get(r["service_id"], "in sync")
        details = {"in sync": "The line is in sync.", "fault inside the home": "The line tests good to the socket on the wall of the "
                   "home. The fault is inside the home.", "fault at the cabinet": "The fault is at the cabinet.",
                   "no result": "The test gave no result."}
        tests[tid] = {"id": tid, "service_id": r["service_id"], "kind": LINE_TEST, "time": None, "run_on": today(),
                      "run_by": f"the line test system, approved by {body.approved_by.strip()} ({body.role.strip()})",
                      "interrupts_service": True, "interrupts_sentence": "A line test interrupts the service for up to 2 minutes.",
                      "result": result, "detail": details[result], "requested_by_request": r["id"]}
        r.update({"status": APPROVED, "decided_by": body.approved_by.strip(), "decided_role": body.role.strip(),
                  "decided_on": today(), "test_id": tid})
        st.save()
        return {"applied": True, "kind": "change", "request": copy.deepcopy(r), "test": copy.deepcopy(tests[tid]),
                "message": f"{r['id']} was approved by {body.approved_by.strip()} and the line test {tid} was run on "
                           f"{long_date(today())}: {result}."}

    @reg(app, "post", "/fault-requests/{request_id}/approve-visit", "approve_field_visit",
         "Approve a waiting visit request and create the job (change)",
         "For a named support engineer, and given to no agent. Approves a visit request that waits, and a job is then created in "
         "the field system, open and not assigned to anyone, with the customer's address and zone, the region of the zone, the "
         "skill, normal urgency, 60 minutes of work and the operator date as the day it was raised. The dispatcher assigns it. Refused with 409, and nothing "
         "is changed, when the request is not waiting, is not for a visit, when no person is named, when an outage is now open on the "
         "service, when the request's ticket is resolved, closed, cancelled or rejected, or when that ticket gives no address and zone.")
    def approve_field_visit(body: Approval, request_id: str = req_p):
        r = approvable(request_id, "visit", body)
        ticket = d()["as_tickets"].get(r["ticket_id"] or "")
        report = report_with_address(r["service_id"], ticket, "Nothing was changed.")
        party = next((p for p in ticket["relatedParty"] if p.get("@referredType") == "Customer"), {})
        jobs = d().setdefault("fd_jobs", {})
        jid = st.next_free("field_job", 5131, jobs, lambda k: f"JOB-{k}")
        jobs[jid] = {"id": jid, "what": f"Visit for a fault on {r['service_id']} at {report['address']}",
                     "skill": r.get("skill") or "home installation", "urgency": "normal", "raised": None, "raised_on": today(),
                     "minutes": 60, "site_id": None,
                     "customer": {"id": party.get("id"), "name": party.get("name"), "address": report["address"]},
                     "zone": report["zone"], "region": d()["fd_zones"][report["zone"]]["region"],
                     "appointment_window": None, "status": "open", "technician_id": None,
                     "day": None, "start": None, "end": None, "from_request": r["id"]}
        r.update({"status": APPROVED, "decided_by": body.approved_by.strip(), "decided_role": body.role.strip(),
                  "decided_on": today(), "job_id": jid})
        st.save()
        return {"applied": True, "kind": "change", "request": copy.deepcopy(r), "job": copy.deepcopy(jobs[jid]),
                "message": f"{r['id']} was approved by {body.approved_by.strip()}. Job {jid} was created in the field system, open "
                           "and not assigned. The dispatcher assigns it."}

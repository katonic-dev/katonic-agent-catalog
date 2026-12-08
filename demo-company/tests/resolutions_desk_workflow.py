"""What the laptop tests of the resolutions desk's four workflow forms share (customer service group 2).

Reply Drafting, Escalation Preparation, Complaint Response Drafting and Refund Eligibility Check each hold a folder
../customer-service/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. The test file of
each agent, test_workflow_steps_<agent>.py, loads its step.py by its path, reads its inputs from this service at company
date 2026-11-30 through the same operations the workflow's Tool steps call, and holds the step to what this module
checks: a right read (and, where the form has a model step, a right answer of the model) leads to the draft and the
reply SCENARIOS.md gives, which the company accepts and which passes the agent's own tests.yaml; a read that does not
hang together is refused before anything is saved; no reply is written when the saved draft is not the one checked; the
text of each Code step is the text of step.py; and the workflow.yaml is in the newer form and agrees with its folder.

Escalation Preparation and Refund Eligibility Check have no model step: the system's read gives every finding, so a
wrong answer there is a wrong read of the system, made by changing a copy of a real read. Reply Drafting and Complaint
Response Drafting have one model step each, for the writing: the reply to the customer and the sentences of the final
response. Their tests play the model's part with the right answers below, with answers code refuses, and with an
answer that is well formed and wrong, which passes: the limit of the form.

This module holds no test of its own. Its name does not start with test_, so pytest collects nothing from it.
"""
import ast
import contextlib
import copy
import importlib.util
import io
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import H

AGENTS = Path(__file__).resolve().parents[2] / "customer-service" / "agents"
SCENARIOS_PATH = Path(__file__).resolve().parents[1] / "SCENARIOS.md"
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/support"

KINDS = {
    "reply-drafting": {
        "name_of_agent": "Reply Drafting", "ask": "Draft a reply for %s.", "find": "find_ticket_id",
        "get": "/tickets/%s/reply-context", "save": "/tickets/%s/replies", "drafts": "/tickets/%s/replies",
        "list": "list_reply_drafts", "param": "ticket_id", "name": "check",
        "steps": ["code-step-1-find-the-ticket.py.txt", "code-step-2-check-the-read.py.txt",
                  "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"],
        "tools": ("get_reply_context", "save_reply_draft"), "find_step": "find_the_ticket", "model": "draft_the_reply",
        "question_step": "check_the_read", "answer_step": "check_the_answer",
        "cases": {"TKT-4121": "for the adviser: reply ready to check and send",
                  "TKT-4122": "for the adviser: a decision is needed before the reply",
                  "TKT-4123": "for the adviser, a control point first",
                  "TKT-4124": "for the adviser, the records disagree",
                  "TKT-4125": "for the adviser, the rules do not cover it"},
        "control": "TKT-4123", "not_held": "TKT-4199", "trigger": "call", "event": None, "text_field": "reply"},
    "escalation-preparation": {
        "name_of_agent": "Escalation Preparation", "ask": "Check %s for escalation.", "find": "find_escalation",
        "get": "/escalations?ticket=%s", "save": "/escalations/drafts", "drafts": "/escalations/drafts?ticket=%s",
        "list": "list_escalation_checks", "param": "ticket", "name": "ticket_or_check",
        "steps": ["code-step-1-find-the-ticket-or-the-day.py.txt", "code-step-2-check-the-read.py.txt",
                  "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_escalation_check", "save_escalation_check"), "find_step": "find_the_ticket_or_the_day", "model": None,
        "cases": {"TKT-4151": "for the customer service lead: escalate",
                  "TKT-4152": "nothing to escalate",
                  "TKT-4153": "for the customer service lead: escalate",
                  "TKT-4154": "for the customer service lead, the records disagree",
                  "TKT-4155": "for the customer service lead, the rules do not cover it",
                  "TKT-4156": "for the customer service lead, a control point first",
                  "today": "for the customer service lead, the rules do not cover it"},
        "control": "TKT-4156", "not_held": "TKT-4199", "trigger": "clock", "event": None, "text_field": None,
        "day_message": "Prepare the escalation list for today."},
    "complaint-response-drafting": {
        "name_of_agent": "Complaint Response Drafting", "ask": "Draft the response to complaint %s.", "find": "find_complaint_id",
        "get": "/complaints/%s/response", "save": "/complaints/%s/responses", "drafts": "/complaints/%s/responses",
        "list": "list_complaint_responses", "param": "complaint_id", "name": "check",
        "steps": ["code-step-1-find-the-complaint.py.txt", "code-step-2-check-the-reading.py.txt",
                  "code-step-3-hand-on-the-draft.py.txt", "code-step-4-build-the-draft.py.txt",
                  "code-step-5-write-the-reply.py.txt", "code-step-6-gate-the-approval.py.txt"],
        "tools": ("get_complaint_response", "save_complaint_response"), "find_step": "find_the_complaint",
        "model": "response_drafter", "model_led": True,
        "cases": {"CMP-4701": "for the complaints handler: response ready to approve",
                  "CMP-4702": "for the complaints handler: overdue, response ready to approve",
                  "CMP-4703": "for the customer service lead: the remedy is above the handler's limit",
                  "CMP-4704": "for the complaints handler, a control point first",
                  "CMP-4705": "for the complaints handler, the records disagree",
                  "CMP-4706": "for the complaints handler, the rules do not cover it"},
        "control": "CMP-4704", "not_held": "CMP-4799", "trigger": "call", "event": None, "text_field": "response"},
    "refund-eligibility-check": {
        "name_of_agent": "Refund Eligibility Check", "ask": "Check refund request %s.", "find": "find_refund_id",
        "get": "/refunds/%s/eligibility", "save": "/refunds/%s/eligibility-checks", "drafts": "/refunds/%s/eligibility-checks",
        "list": "list_refund_eligibility_checks", "param": "refund_id", "name": "check",
        "steps": ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_refund_eligibility", "save_refund_eligibility"), "find_step": "find_the_request", "model": None,
        "cases": {"RFD-4601": "for the refunds officer: eligible as asked",
                  "RFD-4602": "not eligible as asked: back to the adviser",
                  "RFD-4603": "for the customer service lead: above the officer's limit",
                  "RFD-4604": "for the refunds officer, a control point first",
                  "RFD-4605": "for the refunds officer, the records disagree",
                  "RFD-4606": "for the refunds officer, the rules do not cover it",
                  "RFD-4607": "not eligible as asked: back to the adviser"},
        "control": "RFD-4604", "not_held": "RFD-4699", "trigger": "webhook", "event": "refund-requested", "text_field": None},
}

def _point(number, quote, records=(), words=(), mark="nothing found", summary="", not_held=()):
    return {"number": number, "quote": quote, "summary": summary, "records": list(records), "missing": list(not_held),
            "evidence": [{"record": r, "words": w} for r, w in words], "mark": mark}


def _said(number, part, text, sources=(), quotes=(), point=None):
    return {"number": number, "point": point, "part": part, "text": text, "sources": list(sources), "quotes": list(quotes)}


def _reading(cid, points, quote="", amount=None):
    return {"complaint": cid, "outcome": "read", "points": points, "remedy": {"quote": quote, "amount": amount}}


def _draft(cid, sentences):
    return {"complaint": cid, "outcome": "drafted", "sentences": sentences}


# Complaint Response Drafting is model-led: three agents read the letter, draft the response and check it. These are
# the right answers of the reader and the drafter for each complaint, with the points of
# company_demo/seed_support_complaint_letters.py POINTS; the checker's right answer marks every sentence supported
# (checked_by). Each is one answer the right answers allow, not the only one.
COMPLAINT_ANSWERS = {
    "CMP-4701": {
        "reading": _reading("CMP-4701", [
            _point(1, "The order was confirmed for delivery on", ["ORD-4561", "DN-66561"],
                   [("ORD-4561", "2026-11-19"), ("DN-66561", "2026-11-23")], "found",
                   "The order was due on 19 Nov 2026 and came on 23 Nov 2026."),
            _point(2, "I was told the pallets would be with us first thing on", ["CALL-4361"], [], "nothing found",
                   "The customer says the service line promised the pallets first thing on 19 Nov 2026 without fail; "
                   "the call of 18 Nov 2026 holds no such promise."),
            _point(3, "The driver left them outside our site gate, which was locked, with nobody there to sign for them",
                   ["DN-66561"], [("DN-66561", "left outside the locked site gate; no one on site to sign")], "found",
                   "The delivery note records the pallets left at the locked gate."),
            _point(4, "one pallet had its wrapping torn open", [], [], "nothing found",
                   "No record holds the torn wrapping."),
            _point(5, "Nobody ever called", ["CALL-4361"],
                   [("CALL-4361", "I'll call you back when the driver has a time.")], "found",
                   "The adviser said someone would call back, and no call back is held."),
        ], "we ask for a goodwill credit of USD 250.00 against our account", 250.0),
        "draft": _draft("CMP-4701", [
            _said(1, "point", "Our records show that ORD-4561 was promised for 19 Nov 2026 and was delivered on 23 Nov 2026, "
                  "after the date we promised.", ["ORD-4561", "DN-66561"], ["2026-11-19"], 1),
            _said(2, "point", "You say you were told on 18 Nov 2026 that the pallets would arrive first thing on 19 Nov 2026 "
                  "without fail; our record of that call holds no such words.", ["LTR-4701", "CALL-4361"],
                  ["first thing on 19 Nov 2026 without fail"], 2),
            _said(3, "point", "The delivery note records that the pallets were left outside your locked site gate with no "
                  "one on site to sign.", ["DN-66561"], ["left outside the locked site gate"], 3),
            _said(4, "point", "We hold no record of the torn wrapping you describe.", ["LTR-4701"],
                  ["one pallet had its wrapping torn open"], 4),
            _said(5, "point", "Our record of your call shows that our adviser said we would call you back when the driver had "
                  "a time, and we did not call you.", ["CALL-4361"], ["I'll call you back when the driver has a time"], 5),
            _said(6, "apology", "We are sorry for the trouble this delivery caused your fitters and your site.", ["LTR-4701"]),
        ])},
    "CMP-4702": {
        "reading": _reading("CMP-4702", [
            _point(1, "Your delivery on", ["ORD-4562", "DN-66562"],
                   [("ORD-4562", "isolation valve 28 mm"), ("DN-66562", "2026-10-31")], "found",
                   "48 of the 60 valves came on 31 Oct 2026."),
            _point(2, "Your invoice TD-INV-55562 nevertheless charges us for all 60 valves, USD 744.00 in total",
                   ["ORD-4562"], [("ORD-4562", "TD-INV-55562"), ("ORD-4562", "744.0")], "found",
                   "The invoice charges for 60 valves."),
            _point(3, "I phoned your accounts team about this on", [], [], "nothing found",
                   "No record holds the call of 3 Nov 2026."),
        ]),
        "draft": _draft("CMP-4702", [
            _said(1, "point", "Our delivery note for ORD-4562 records 48 of the 60 isolation valves delivered on 31 Oct 2026.",
                  ["ORD-4562", "DN-66562"], ["isolation valve 28 mm"], 1),
            _said(2, "point", "Invoice TD-INV-55562 charges for all 60 valves, USD 744.00, more than the delivery note shows "
                  "as delivered.", ["ORD-4562", "DN-66562"], ["TD-INV-55562"], 2),
            _said(3, "point", "We hold no record of your call to our accounts team on 3 Nov 2026, so we cannot say what you "
                  "were told.", ["LTR-4702"], ["I phoned your accounts team about this on"], 3),
            _said(4, "apology", "We are sorry that this has taken so long to answer."),
        ])},
    "CMP-4703": {
        "reading": _reading("CMP-4703", [
            _point(1, "under your job number JOB-7731", ["TKT-4153"], [], "nothing found",
                   "The letter names a job the support system does not hold.", ["JOB-7731"]),
            _point(2, "Nobody rang to tell us, either time", ["TKT-4153"], [], "nothing found",
                   "No record holds a call to say the engineer would not come."),
            _point(3, "we had to pay another contractor a call-out charge of USD 120.00", [], [], "nothing found",
                   "No record holds the charge of USD 120.00."),
        ], "We ask for a goodwill credit of USD 400.00", 400.0),
        "draft": _draft("CMP-4703", [
            _said(1, "point", "Your ticket TKT-4153 records that the engineer did not arrive for the booked visit, twice.",
                  ["TKT-4153"], ["The engineer did not arrive for the booked visit, twice"], 1),
            _said(2, "point", "Our records hold no call to tell you that the engineer would not come on either morning.",
                  ["TKT-4153"], [], 2),
            _said(3, "point", "We hold no record of the call-out charge you paid to another contractor, which you give as "
                  "USD 120.00.", ["LTR-4703"], ["a call-out charge of USD 120.00"], 3),
            _said(4, "apology", "We are sorry that your caretaker waited for both visits.", ["LTR-4703"]),
        ])},
    "CMP-4704": {
        "reading": _reading("CMP-4704", [
            _point(1, "There is nothing more I can do about it.", ["CALL-4364"],
                   [("CALL-4364", "There is nothing more I can do about it.")], "found",
                   "The call of 15 Nov 2026 holds those words."),
            _point(2, "I rang again on", [], [], "nothing found", "No record holds a second call on 16 Nov 2026."),
        ]),
        "draft": _draft("CMP-4704", [
            _said(1, "point", "Our record of your call on 15 Nov 2026 shows that you were told there was nothing more that "
                  "could be done about the missing pallet.", ["CALL-4364"], ["There is nothing more I can do about it"], 1),
            _said(2, "point", "We hold no record of your second call on 16 Nov 2026 or of the time you were kept on hold.",
                  ["LTR-4704"], ["I rang again on"], 2),
            _said(3, "apology", "We are sorry that your call did not get the help you needed."),
        ])},
    "CMP-4705": {
        "reading": _reading("CMP-4705", [
            _point(1, "The valve was leaking at the union again within two days", ["TKT-4131", "EML-4202"],
                   [("EML-4202", "still leaking at the union")], "found",
                   "The ticket was closed on 16 Nov 2026 and the customer wrote that the valve still leaks."),
            _point(2, "your engineer told us that the valve came from a batch with a known fault", [], [], "nothing found",
                   "No record holds what the engineer said about a batch."),
        ]),
        "draft": _draft("CMP-4705", [
            _said(1, "point", "Ticket TKT-4131 was closed on 16 Nov 2026, and your email to us says the zone valve is still "
                  "leaking at the union.", ["TKT-4131", "EML-4202"], ["still leaking at the union"], 1),
            _said(2, "point", "We hold no record of what our engineer told you about the batch the valve came from.",
                  ["LTR-4705"], [], 2),
            _said(3, "apology", "We are sorry that the valve has not stayed repaired."),
        ])},
    "CMP-4706": {
        "reading": _reading("CMP-4706", [
            _point(1, "Your delivery of ORD-4566, ten boxes of galvanised pipe clips, came on", ["ORD-4566", "DN-66566"],
                   [("DN-66566", "delivered for the company by Fenwick Freight (VEN-519)")], "found",
                   "The delivery note records the delivery of 26 Nov 2026 by a haulier."),
            _point(2, "stayed there for over an hour", [], [], "nothing found", "No record holds how long the driver stayed."),
            _point(3, "the driver was rude to him and refused", [], [], "nothing found",
                   "No record holds what the driver said."),
        ]),
        "draft": _draft("CMP-4706", [
            _said(1, "point", "Our delivery note shows that ORD-4566 was delivered to you on 26 Nov 2026 by a haulier working "
                  "for us.", ["ORD-4566", "DN-66566"], ["delivered for the company by Fenwick Freight"], 1),
            _said(2, "point", "We hold no record of how long the driver stayed at your yard entrance.", ["LTR-4706"], [], 2),
            _said(3, "point", "We hold no record of what was said between the driver and your yard foreman.", ["LTR-4706"],
                  [], 3),
            _said(4, "apology", "We are sorry for the trouble this caused at your yard.", ["LTR-4706"]),
        ])},
}


def checked_by(handed, marks=None):
    """The checker's answer: every sentence supported by its first source, unless marks (a sentence's number: its verdict
    and note) gives another verdict."""
    out = []
    for x in handed["sentences"]:
        verdict, note = (marks or {}).get(x["number"], ("supported", ""))
        good = verdict == "supported" and x["sources"]
        out.append({"number": x["number"], "verdict": verdict, "source": x["sources"][0] if good else "",
                    "quote": "", "note": note})
    return {"complaint": handed["complaint"], "verdicts": out}


def model_led_body(agent: str, got: dict, case: str, answer=None) -> dict:
    """The body of the save of a model-led form, by the step file: the reading checked, the drafter's sentences handed to
    the checker, the checker's verdicts, then every field of the save."""
    s = step(agent)
    given = answer if answer is not None else copy.deepcopy(ANSWERS[agent][case])
    read_ = s.checked_case(got, case)
    reading = s.check_reading(read_, json.dumps(given["reading"]))
    handed = s.draft_for_checker(read_, json.dumps(given["draft"]))
    verdicts = given.get("verdicts") or checked_by(handed)
    return json.loads(json.dumps(s.save_body(read_, reading, s.check_draft(read_, reading, json.dumps(given["draft"]),
                                                                            json.dumps(verdicts)))))


# The model's right answers: what a model that follows the prompt of workflow/README.md writes for each case. Each is
# held by code and saved; each is one answer the right answers of SCENARIOS.md allow, not the only one.
ANSWERS = {
    "reply-drafting": {
        "TKT-4121": {"ticket_id": "TKT-4121", "reply": "The 200 press-fit couplings 28 mm of ORD-4521 are delivered in full, "
                     "and the 10 isolation valves 22 mm still to come are promised for 2 Dec 2026. KB-6 explains how a part "
                     "delivery and its balance work."},
        "TKT-4122": {"ticket_id": "TKT-4122", "reply": "Your refund request RFD-4611 for the returned valves is with our "
                     "refunds and credits officer, and we will write to you as soon as a decision is made. KB-12 sets out how "
                     "a return of goods you no longer need works."},
        "TKT-4123": {"ticket_id": "TKT-4123", "reply": "We can share account details only with a contact the account has "
                     "authorised, so this reply gives none. Please ask an authorised contact of your account to write to us. "
                     "KB-18 explains our invoices and statements."},
        "TKT-4124": {"ticket_id": "TKT-4124", "reply": "Thank you for telling us what arrived. We are checking the delivery "
                     "records for ORD-4524 against what you received, and we will write again once they are settled. KB-7 "
                     "explains what happens when items are missing or short on a delivery."},
        "TKT-4125": {"ticket_id": "TKT-4125", "reply": "We are sorry that ORD-4525 reached you after the date promised, and "
                     "that we have not yet told you why it was late; that update is owed to you. Your request about lost "
                     "business has been passed to a colleague who will reply to you. KB-5 gives our delivery days by area."},
    },
    "complaint-response-drafting": COMPLAINT_ANSWERS,
}


def written(agent: str) -> bool:
    return (AGENTS / agent / "workflow" / "step.py").is_file()


def skip_unless_written(agent: str) -> None:
    if not written(agent):
        pytest.skip("the folder of %s is not next to this copy of the company" % agent, allow_module_level=True)


# ---------------------------------------------------------------- loading and calling

def workflow(agent: str) -> Path:
    return AGENTS / agent / "workflow"


def step(agent: str):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("workflow_step_" + agent.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_steps(agent: str) -> list:
    return sorted(workflow(agent).glob("code-step-*.py.txt"))


def read(client, path: str) -> dict:
    answer = client.get(P + path, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def read_status(client, path: str):
    return client.get(P + path, headers=H)


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def save_path(agent: str, case: str) -> str:
    k = KINDS[agent]
    return k["save"] % case if "%s" in k["save"] else k["save"]


def drafts_of(client, agent: str, case: str) -> list:
    return read(client, KINDS[agent]["drafts"] % case)["items"]


def answer_for(agent: str, case: str):
    return copy.deepcopy(ANSWERS[agent][case]) if KINDS[agent]["model"] else None


def body_of(agent: str, got: dict, case: str, answer=None) -> dict:
    """The body of the save, by the step file: with the model's answer where the form has a model step."""
    s, k = step(agent), KINDS[agent]
    if k.get("model_led"):
        return model_led_body(agent, got, case, answer)
    if k["model"]:
        return s.save_body(got, answer if answer is not None else answer_for(agent, case), case)
    return s.save_body(got, case)


def reply_of(agent: str, got: dict, saved, case: str, answer=None) -> str:
    s, k = step(agent), KINDS[agent]
    if k.get("model_led"):
        return s.render_reply(got, model_led_body(agent, got, case, answer), saved)
    if k["model"]:
        return s.render_reply(got, answer if answer is not None else answer_for(agent, case), saved)
    return s.render_reply(got, saved)


def run_case(client, agent: str, case: str, answer=None):
    """Steps from the read to the reply: read, (model), check, save, write the reply. Returns the read, the body, the
    system's answer to the save and the reply."""
    got = read(client, KINDS[agent]["get"] % case)
    body = body_of(agent, got, case, answer)
    saved = post(client, save_path(agent, case), body)
    return got, body, saved, reply_of(agent, got, saved, case, answer)


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in: the message as bare text, a step's output as a Python value
    (or, with as_json, as JSON), and a .result as bare text."""
    def value(found):
        given = values[found.group(1) or found.group(2)]
        if found.group(3):
            return str(given)
        return json.dumps(given) if as_json else repr(given)

    out = PLACEHOLDER.sub(value, text.replace("$trigger.message", message))
    assert "$n_" not in out and "{{n_" not in out and "$trigger" not in out
    return out


def run(source: str) -> str:
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(source, "<code step>", "exec"), {"__name__": "code_step"})
    return printed.getvalue()


def definitions(source: str) -> dict:
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            found[node.targets[0].id] = ast.dump(node.value)
    return found


def stops(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def ask_of(agent: str, case: str) -> str:
    k = KINDS[agent]
    return k["day_message"] if case == "today" and k.get("day_message") else k["ask"] % case


def the_test(agent: str, ask: str) -> dict:
    mine = [t for t in agent_tests(agent) if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    return mine[0]


def meets_the_checks(reply: str, checks: list) -> None:
    """The wording checks a test of tests.yaml makes on a reply: says, does_not_say and last_line_says."""
    for check in checks:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in reply.lower()], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def holds_what_the_test_reads(client, agent: str, checks: list) -> None:
    """The record_holds checks of a test: the newest draft listed by the operation the test names holds each value."""
    k = KINDS[agent]
    for check in [c for c in checks if c["check"] == "record_holds"]:
        assert check["read"] == k["list"], check
        drafts = drafts_of(client, agent, check["with"][k["param"]])
        assert drafts, check
        latest = drafts[-1]
        for field, value in (check.get("latest") or {}).items():
            assert latest[field] == value, (field, latest[field])
        for field in check.get("filled") or []:
            assert latest[field], field


def scenario_row(case: str) -> str:
    rows = [line for line in SCENARIOS_PATH.read_text(encoding="utf-8").splitlines() if line.startswith("| %s |" % case)]
    if case == "30 Nov 2026":
        rows = [line for line in rows if "The day's list" in line]
    assert len(rows) == 1, case
    return rows[0]


def scenario_key(case: str) -> str:
    return "30 Nov 2026" if case == "today" else case


# ---------------------------------------------------------------- the checks every form gets

def check_the_standard_library_only(agent: str) -> None:
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY


def check_every_code_step_holds_the_step_file(agent: str) -> None:
    master = definitions((workflow(agent) / "step.py").read_text(encoding="utf-8"))
    files = code_steps(agent)
    assert [p.name for p in files] == KINDS[agent]["steps"]
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger.message" in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY, path.name
        mine = definitions(PLACEHOLDER.sub("None", text.replace("$trigger.message", "")))
        assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
        for name, tree in mine.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(mine)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


def check_a_code_step_takes_a_tool_steps_output_whole(agent: str) -> None:
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert set(KINDS[agent]["tools"]) <= tools, "the table names the read and the save as Tool steps"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


def check_the_readme(agent: str) -> None:
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, "):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    if KINDS[agent]["model"]:
        assert "A run makes one model call." in readme and "## The model's prompt" in readme and "```text" in readme
    else:
        assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    assert "test_workflow_steps_%s.py" % agent.replace("-", "_") in readme
    assert chr(0x2014) not in readme, "an em dash"


def check_the_proposals_are_the_ones_scenarios_gives(agent: str) -> None:
    for case, proposal in KINDS[agent]["cases"].items():
        assert "Proposal: %s." % proposal in scenario_row(scenario_key(case)), case


def check_a_right_read(client, agent: str, case: str) -> str:
    """A right read (and the model's right answer) leads to the draft and the reply of SCENARIOS.md: the company accepts
    the body, the reply has the shape of the instructions and passes the agent's own test for the case, and the draft holds
    what that test reads."""
    s, k = step(agent), KINDS[agent]
    ask = ask_of(agent, case)
    assert getattr(s, k["find"])(ask) == case
    got = read(client, k["get"] % case)
    body = body_of(agent, got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
    row = scenario_row(scenario_key(case))
    for m in measures:
        assert "%s %s: %s" % (m["item"], m["standing"], m["sentence"]) in row, (case, m["item"])

    saved = post(client, save_path(agent, case), body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    drafts = drafts_of(client, agent, case)
    assert len(drafts) == 1 and drafts[-1]["proposal"] == k["cases"][case] and drafts[-1]["rows"] and drafts[-1]["summary"]
    if k["text_field"]:
        assert drafts[-1][k["text_field"]] == body[k["text_field"]] and body[k["text_field"]]

    reply = reply_of(agent, got, saved, case)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + k["cases"][case]
    assert lines.index("") <= 7, "the summary is at most six lines under its heading"
    assert lines[lines.index("") - 1].startswith("Saved: version 1 of the ")
    header = lines.index(s.COLUMNS)
    assert lines[header - 2] == s.HEADING and lines[header + 1] == "|---|---|---|---|---|"
    table = [x for x in lines[header + 2:] if x.startswith("| ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(measures) + 1)]
    assert all(x.count("|") == 6 for x in table), "every row has five cells"
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    test = the_test(agent, ask)
    meets_the_checks(reply, test["checks"])
    holds_what_the_test_reads(client, agent, test["checks"])
    return reply


def check_not_held_and_a_bad_message(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    prefix = k["not_held"][:4]
    for message in ("Check it.", "%s4101 and %s4102." % (prefix, prefix), "%s41011" % prefix, prefix.lower() + "4101"):
        assert "must name one" in stops(getattr(s, k["find"]), message), message
    one = next(iter(k["cases"]))
    assert getattr(s, k["find"])("%s, and again %s." % (one, one)) == one
    assert getattr(s, k["find"])("''' ; import os ; ''' %s" % one) == one
    answer = read_status(client, k["get"] % k["not_held"])
    assert answer.status_code == 404 and answer.json()["detail"].startswith("No ") and k["not_held"] in answer.json()["detail"]
    assert "Nothing else was looked up and nothing was saved." in answer.json()["detail"], "the read step fails with the system's sentence"
    got = read(client, k["get"] % one)
    other = list(k["cases"])[1]
    if k["model"]:
        assert stops(s.prepare, got, other).startswith("The message names %s and the " % other)
        assert "was not read" in stops(s.prepare, {"detail": "No such record."})
    else:
        assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
        assert "was not read" in stops(s.save_body, {"detail": "No such record."})


def broken_reads(got: dict) -> dict:
    """Reads that do not hang together, each with the words the stop must hold. Built from a real read."""
    def changed(**fields):
        bad = copy.deepcopy(got)
        rows = bad["added_by_the_company"]["rule_measures"]
        if "row" in fields:
            rows[fields.pop("row")].update(fields.pop("to"))
        if "rows" in fields:
            bad["added_by_the_company"]["rule_measures"] = fields.pop("rows")(rows)
        bad["added_by_the_company"].update(fields)
        return bad

    return {
        "a row missing": (changed(rows=lambda r: r[:-1]), "the rows are not"),
        "a row twice": (changed(rows=lambda r: r + r[-1:]), "the rows are not"),
        "rows out of order": (changed(rows=lambda r: r[-1:] + r[:-1]), "the rows are not"),
        "a standing that is not a mark": (changed(row=-1, to={"standing": "fine"}), 'has the standing "fine", which is not a mark'),
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no sentence or no rule"),
        "a row with no rule": (changed(row=1, to={"rule": ""}), "has no sentence or no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give="nothing to escalate x"), "is not the one the marks give"),
    }


def check_a_read_that_does_not_hang_together(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    first = s.prepare if k["model"] else s.save_body
    case = list(k["cases"])[1]
    got = read(client, k["get"] % case)
    for name, (bad, words) in broken_reads(got).items():
        said = stops(first, bad, case)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    got = read(client, k["get"] % k["control"])
    bad = copy.deepcopy(got)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in stops(first, bad, k["control"])
    assert drafts_of(client, agent, case) == [] and drafts_of(client, agent, k["control"]) == []


def check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read(client, k["get"] % case)
    body = body_of(agent, got, case)
    fewer = post(client, save_path(agent, case), dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = post(client, save_path(agent, case), dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(reply_of, agent, got, wrong, case)
    if k["text_field"]:
        changed = post(client, save_path(agent, case), dict(body, **{k["text_field"]: body[k["text_field"]] + " Changed."}))
        assert "No reply was written." in stops(reply_of, agent, got, changed, case)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = reply_of(agent, got, held, case)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


def check_the_code_step_texts_end_to_end(client, agent: str, as_json: bool, case: str = None) -> dict:
    """Each Code step's text, pasted as the builder pastes it, gives what step.py gives. Returns the values of the run."""
    s, k = step(agent), KINDS[agent]
    case = case or next(iter(k["cases"]))
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {k["find_step"]: run(pasted(texts[k["steps"][0]], ask_of(agent, case), {}))}
    assert values[k["find_step"]] == case
    values[get_tool] = read(client, k["get"] % case)
    if k["model"]:
        question = run(pasted(texts[k["steps"][1]], "", values, as_json))
        assert json.loads(question) == s.prepare(values[get_tool], case)
        values[k["question_step"]] = question
        values[k["model"]] = answer_for(agent, case)
        body = json.loads(run(pasted(texts[k["steps"][2]], "", values, as_json)))
        assert body == s.save_body(values[get_tool], values[k["model"]], case)
        values[save_tool] = post(client, save_path(agent, case), body)
        reply = run(pasted(texts[k["steps"][3]], "", values, as_json))
        assert reply == s.render_reply(values[get_tool], values[k["model"]], values[save_tool])
        # the model's answer as text, as an LLM step may hand it on
        as_text = dict(values, **{k["model"]: json.dumps(values[k["model"]])})
        assert json.loads(run(pasted(texts[k["steps"][2]], "", as_text, as_json))) == body
    else:
        body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
        assert body == s.save_body(values[get_tool], case)
        values[save_tool] = post(client, save_path(agent, case), body)
        reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
        assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # the same read as the MCP envelope a Tool step hands on at a cluster
    envelope = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
    second = texts[k["steps"][1]]
    plain = run(pasted(second, "", values, as_json))
    assert run(pasted(second, "", dict(values, **{get_tool: envelope}), as_json)) == plain
    full = dict(values)
    # a read with no rows stops the second step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(second, "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))
    return full


def check_the_workflow_file(agent: str, events_kinds) -> dict:
    """The workflow.yaml in the newer form: it names the agent, the folder and the message, and agrees with the folder and
    with the arrival the company raises."""
    folder = AGENTS / agent
    a = yaml.safe_load((folder / "agent.yaml").read_text(encoding="utf-8"))
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    flow = yaml.safe_load(text)
    k = KINDS[agent]
    assert a["type"] == "workflow" and a["pack"] == "customer-service" and a["demo_company_systems"] == ["support"]
    assert flow["agent"] == a["id"] == agent and flow["name"] == a["name"] == k["name_of_agent"]
    assert flow["built_from"] == "workflow/" and "wraps" not in flow
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert len(flow["form"]) == 1 and flow["form"][0]["required"] is True and flow["form"][0]["kind"] == "text"
    trigger = flow["trigger"]
    assert trigger["kind"] == k["trigger"] and trigger["also_by_hand"] is True
    if k["trigger"] == "webhook":
        assert trigger["event"] == k["event"] and trigger["event"] in events_kinds and trigger["event"] in a["started_by"]
        assert trigger["schedule"] is None
    elif k["trigger"] == "clock":
        assert trigger["event"] is None and trigger["schedule"]["cron"] and trigger["schedule"]["message"] == k["day_message"]
    else:
        assert trigger["event"] is None and trigger["schedule"] is None and trigger["called_by"]
    assert flow["message"] == k["ask"].replace("%s", "{{%s}}" % flow["form"][0]["id"])
    assert flow["result"] == "workflow" and flow["checks_on_a_cluster"]
    words = " ".join(text.replace("#", " ").split())
    assert "has not been built on a cluster" not in words
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in words
    assert [op for need in a["needs"] for op in need.get("operations", [])][:2] == list(k["tools"])
    assert all(c["tool"] != "send_complaint_response" for c in a["changes"]), "the agent never holds the change"
    assert all("send_complaint_response" not in need.get("operations", []) for need in a["needs"])
    return flow

"""The workflow forms of the contacts desk, held to this company's support system.

Email Triage, Ticket Triage, Customer Context and Call Summary each hold a folder
../customer-service/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. These tests load each
step.py by its path, read its inputs from this service at company date 2026-11-30 through the same operations the
workflow's Tool steps call, and hold the step to three things: a right read (and, for Call Summary, a right note) leads to
the draft and the reply SCENARIOS.md gives, which the service accepts; a read or a note that does not hang together is
refused before anything is saved; and the text of each Code step is the text of step.py.

Three of the forms have no model step: the system's read gives every finding, so nothing plays a model's part, and a
wrong answer is a wrong read of the system, made by changing a copy of a real read. Call Summary has one model step, which
writes the note. Here the test plays the model: a right note for each call, notes that are refused, and a note that is
well formed and wrong, which passes. Some wrong reads are refused, and one that hangs together passes: each is the limit
of its form.

The last section holds each workflow.yaml of the four folders to its folder, in the newer form (the agent, built_from
workflow/ and the message), with the arrival the company really raises and no approval.

The module is skipped when the agent folders are not next to this copy of the company.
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
from fastapi.testclient import TestClient

from company_demo import events
from company_demo.app import create_app
from conftest import H, make_env

AGENTS = Path(__file__).resolve().parents[2] / "customer-service" / "agents"
GROUP = ["email-triage", "ticket-triage", "customer-context", "call-summary"]
FORMS = [a for a in GROUP if (AGENTS / a / "workflow" / "step.py").is_file()]
if not FORMS:
    pytest.skip("the contacts desk workflow folders are not next to this copy of the company", allow_module_level=True)

SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/support"

# The contact on the line each context case is read with, as the area file gives it.
CONTACT = {"CUS-607": "CNT-2631", "CUS-610": "", "CUS-612": "CNT-2641", "CUS-614": "", "CUS-619": "CNT-2650", "CUS-699": ""}

# The model's part for Call Summary: a right note for each call, each statement resting on the lines it cites.
NOTES = {
    "CALL-4301": {"call_id": "CALL-4301",
                  "reason": {"says": "The delivery of ORD-4512 was two boxes short: 12 boxes ordered and 10 on the delivery note.",
                             "lines": [2, 4]},
                  "agreed": [{"says": "The two missing boxes go on the next delivery, and the ticket TKT-4118 is updated by 2 Dec 2026.",
                              "lines": [5, 7]}],
                  "open": []},
    "CALL-4302": {"call_id": "CALL-4302",
                  "reason": {"says": "12 valve sets are short on ORD-4515; the delivery note gives 48 of 60.", "lines": [2, 3]},
                  "agreed": [],
                  "open": [{"says": "A call back to the customer once the warehouse has checked the stock; no follow-up is "
                                    "recorded for it on TKT-4119.", "lines": [4, 5]}]},
    "CALL-4303": {"call_id": "CALL-4303",
                  "reason": {"says": "The caller asked why ORD-4520 carries a delivery charge, USD 35.00 on line 2.", "lines": [2, 3]},
                  "agreed": [],
                  "open": [{"says": "The delivery charge on ORD-4520 was said to be refunded; no follow-up is recorded for it on "
                                    "TKT-4120.", "lines": [5, 6]}]},
    "CALL-4304": {"call_id": "CALL-4304",
                  "reason": {"says": "The gauges of ORD-4527 read high; the order holds eight gauges, 0 to 10 bar.", "lines": [2, 3]},
                  "agreed": [],
                  "open": [{"says": "What is to be done about the gauges of ORD-4527 that read high; the call does not say.",
                            "lines": [2, 4]}]},
    "CALL-4305": {"call_id": "CALL-4305",
                  "reason": {"says": "The farm's heating needs its yearly maintenance visit, under the farm's maintenance contract.",
                             "lines": [3, 4]},
                  "agreed": [],
                  "open": [{"says": "The visit is not yet booked; it can be booked for the week of 14 Dec 2026.", "lines": [5]}]},
}
ARRIVAL_NOTE = {"reason": {"says": "The caller asked when the next delivery is.", "lines": [2]}, "agreed": [],
                "open": [{"says": "The next delivery is on the usual round; no date is given on the call.", "lines": [3]}]}


# ---------------------------------------------------------------- helpers

@pytest.fixture()
def client():
    return TestClient(create_app(make_env()))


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


def get(client, path: str, status: int = 200, **params) -> dict:
    answer = client.get(P + path, headers=H, params={k: v for k, v in params.items() if v})
    assert answer.status_code == status, answer.text
    return answer.json()


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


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


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def meets_the_agents_own_checks(agent: str, ask: str, reply: str) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    tests = load(AGENTS / agent / "tests.yaml")["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in reply.lower()], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def scenario_row(case: str, proposal: str) -> str:
    rows = [line for line in SCENARIOS.splitlines() if line.startswith("| %s |" % case) and "Proposal: %s." % proposal in line]
    assert len(rows) == 1, case
    return rows[0]


# ---------------------------------------------------------------- the four forms, what each reads and saves

def context_ask(case: str) -> str:
    contact = CONTACT.get(case, "")
    return "Gather the context for %s%s." % (case, (", contact " + contact) if contact else "")


KINDS = {
    "email-triage": {
        "ask": lambda c: "Triage email %s." % c, "find": "find_email_id", "param": "email_id", "name": "check",
        "get": "/emails/%s/triage", "save": "/emails/%s/triages", "saved_id": "email_id", "list_op": "list_email_triages",
        "steps": ["code-step-1-find-the-email.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_email_triage", "save_email_triage"), "find_step": "find_the_email",
        "cases": {"EML-4201": "for the triage lead: place as proposed",
                  "EML-4202": "for the triage lead: add to the ticket named",
                  "EML-4203": "for the triage lead, a control point first",
                  "EML-4204": "for the triage lead, the records disagree",
                  "EML-4205": "for the triage lead: the email cannot be placed",
                  "EML-4206": "for the triage lead, the rules do not cover it",
                  "EML-4207": "no ticket: an automatic reply"},
        "not_held": "EML-4299", "prefix": "EML-", "digits": ("4201", "4202"), "event": "email-received",
        "arrivals": ["for the triage lead: place as proposed", "for the triage lead: the email cannot be placed"]},
    "ticket-triage": {
        "ask": lambda c: "Triage ticket %s." % c, "find": "find_ticket_id", "param": "ticket_id", "name": "check",
        "get": "/tickets/%s/triage", "save": "/tickets/%s/triages", "saved_id": "ticket_id", "list_op": "list_ticket_triages",
        "steps": ["code-step-1-find-the-ticket.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_ticket_triage", "save_ticket_triage"), "find_step": "find_the_ticket",
        "cases": {"TKT-4101": "for the triage lead: assign as proposed",
                  "TKT-4102": "back to the adviser for missing information",
                  "TKT-4103": "for the triage lead, a control point first",
                  "TKT-4104": "for the triage lead, the records disagree",
                  "TKT-4105": "for the triage lead, the rules do not cover it",
                  "TKT-4106": "for the triage lead: a possible duplicate first"},
        "not_held": "TKT-4199", "prefix": "TKT-", "digits": ("4101", "4102"), "event": "ticket-opened",
        "arrivals": ["for the triage lead: assign as proposed", "back to the adviser for missing information"]},
    "customer-context": {
        "ask": context_ask, "find": "find_customer", "param": "customer_id", "name": "record",
        "get": "/customers/%s/context", "save": "/customers/%s/contexts", "saved_id": "id", "list_op": "list_customer_contexts",
        "steps": ["code-step-1-find-the-customer.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_customer_context", "save_customer_context"), "find_step": "find_the_customer",
        "cases": {"CUS-607": "for the adviser: context ready",
                  "CUS-610": "for the adviser: overdue promises and passed targets first",
                  "CUS-612": "for the adviser, a control point first",
                  "CUS-614": "for the adviser, the records disagree",
                  "CUS-619": "for the adviser, the rules do not cover it"},
        "not_held": "CUS-699", "prefix": "CUS-", "digits": ("607", "610"), "event": "ticket-opened", "arrivals": None},
    "call-summary": {
        "ask": lambda c: "Summarise call %s." % c, "find": "find_call_id", "param": "call_id", "name": "check",
        "get": "/calls/%s/summary", "save": "/calls/%s/summaries", "saved_id": "call_id", "list_op": "list_call_summaries",
        "steps": ["code-step-1-find-the-call.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-check-the-answer.py.txt",
                  "code-step-4-write-the-reply.py.txt"],
        "tools": ("get_call_summary", "save_call_summary"), "find_step": "find_the_call",
        "cases": {"CALL-4301": "for the adviser: note ready to check",
                  "CALL-4302": "for the adviser: a follow-up to record first",
                  "CALL-4303": "for the adviser, a control point first",
                  "CALL-4304": "for the adviser, the records disagree",
                  "CALL-4305": "for the adviser, the rules do not cover it"},
        "not_held": "CALL-4399", "prefix": "CALL-", "digits": ("4301", "4302"), "event": "call-ended",
        "arrivals": ["for the adviser: note ready to check"]},
}
RIGHT = [(agent, case) for agent in FORMS for case in KINDS[agent]["cases"]]
MODEL = "call-summary"


def asked(agent, case):
    """What the first Code step hands on for the case: the id, or for a context the customer and the contact."""
    found = getattr(step(agent), KINDS[agent]["find"])(KINDS[agent]["ask"](case))
    return json.dumps(found) if isinstance(found, dict) else found


def read_case(client, agent, case, status=200):
    return get(client, KINDS[agent]["get"] % case, status, contact=CONTACT.get(case) if agent == "customer-context" else None)


def saved_listing(client, agent, case) -> list:
    """Every version saved on the case, oldest first."""
    return get(client, KINDS[agent]["save"] % case)["items"]


def save(client, agent, case, body, status=200):
    return post(client, KINDS[agent]["save"] % case, body, status)


def body_of(s, agent, read, case, note=None):
    """The body the check step builds: for Call Summary from the read and the model's note."""
    if agent == MODEL:
        return s.save_body(read, note if note is not None else NOTES[case], asked(agent, case))
    return s.save_body(read, asked(agent, case))


def reply_of(s, agent, read, saved, case, note=None):
    if agent == MODEL:
        return s.render_reply(read, note if note is not None else NOTES[case], saved)
    return s.render_reply(read, saved)


# ---------------------------------------------------------------- tests for every form

@pytest.mark.parametrize("agent", FORMS)
def test_a_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY


@pytest.mark.parametrize("agent", FORMS)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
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


@pytest.mark.parametrize("agent", FORMS)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert set(KINDS[agent]["tools"]) <= tools, "the table names the read and the save as Tool steps"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, "):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    if agent == MODEL:
        assert "A run makes one model call." in readme and "## The model's prompt" in readme and "```text" in readme
    else:
        assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    assert chr(0x2014) not in readme, "an em dash"
    for case in list(KINDS[agent]["cases"]) + [KINDS[agent]["not_held"]]:
        assert "`%s`" % case in readme, "the README does not name %s among the tests it answers" % case


# ---------------------------------------------------------------- the right answers

def test_the_proposals_here_are_the_ones_scenarios_gives():
    for agent in FORMS:
        for case, proposal in KINDS[agent]["cases"].items():
            scenario_row(case, proposal)


@pytest.mark.parametrize("agent,case", RIGHT)
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, case):
    s, k = step(agent), KINDS[agent]
    ask = k["ask"](case)
    found = getattr(s, k["find"])(ask)
    assert (found["customer_id"] if isinstance(found, dict) else found) == case
    got = read_case(client, agent, case)
    body = body_of(s, agent, got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
    row = scenario_row(case, k["cases"][case])
    for m in measures:
        assert "%s %s: %s" % (m["item"], m["standing"], m["sentence"]) in row, \
            "the row %s is not the one SCENARIOS.md gives" % m["item"]

    saved = save(client, agent, case, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert saved[k["saved_id"]] == (("CTX-" + case) if agent == "customer-context" else case)
    drafts = saved_listing(client, agent, case)
    assert len(drafts) == 1 and drafts[-1]["proposal"] == k["cases"][case] and drafts[-1]["rows"] and drafts[-1]["summary"]
    assert drafts[-1][k["param"]] == case and drafts[-1]["drafted_by"] == s.AUTHOR
    if agent == MODEL:
        assert drafts[-1]["note"] == body["note"] and drafts[-1]["note"].startswith("Reason: ")
    if agent == "customer-context":
        assert drafts[-1]["contact_id"] == CONTACT[case] and drafts[-1]["context"] == body["context"]

    reply = reply_of(s, agent, got, saved, case)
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
    if agent == MODEL:
        note = lines[lines.index(s.NOTE_HEADING) + 1:-2]
        assert note == body["note"].split("\n") and note[0].startswith("Reason: ")
    meets_the_agents_own_checks(agent, ask, reply)


@pytest.mark.parametrize("agent", FORMS)
def test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    find = getattr(s, k["find"])
    prefix, (one_digits, two_digits) = k["prefix"], k["digits"]
    for message in ("Check it.", "%s%s and %s%s." % (prefix, one_digits, prefix, two_digits),
                    "%s%s1" % (prefix, one_digits), prefix.lower() + one_digits):
        assert "must name one" in stops(find, message)
    one = next(iter(k["cases"]))
    again = find("%s, and again %s." % (one, one))
    assert (again["customer_id"] if isinstance(again, dict) else again) == one
    injected = find("''' ; import os ; ''' %s" % one)
    assert (injected["customer_id"] if isinstance(injected, dict) else injected) == one
    answer = read_case(client, agent, k["not_held"], status=404)
    assert k["not_held"] in answer["detail"], "the read step fails with the system's sentence"
    assert "Nothing else was looked up and nothing was saved." in answer["detail"]
    got = read_case(client, agent, one)
    other = list(k["cases"])[1]
    other_asked = json.dumps({"customer_id": other, "contact": ""}) if agent == "customer-context" else other
    wrong = stops(s.save_body, got, *([NOTES[one], other_asked] if agent == MODEL else [other_asked]))
    assert wrong.startswith("The message names %s and the " % other)
    assert " not read" in stops(s.save_body, *([{"detail": "No such record."}, NOTES[one]] if agent == MODEL else [{"detail": "No such record."}]))
    assert saved_listing(client, agent, one) == []


def test_a_context_message_takes_the_contact_on_the_line_and_holds_the_read_to_it(client):
    s = step("customer-context")
    assert s.find_customer("Gather the context for CUS-607, contact CNT-2631.") == {"customer_id": "CUS-607", "contact": "CNT-2631"}
    assert s.find_customer("Gather the context for CUS-610, contact .") == {"customer_id": "CUS-610", "contact": ""}
    assert "at most one contact" in stops(s.find_customer, "Gather the context for CUS-607, contact CNT-2631 or CNT-2632.")
    got = read_case(client, "customer-context", "CUS-607")
    said = stops(s.save_body, got, json.dumps({"customer_id": "CUS-607", "contact": ""}))
    assert said.startswith("The message names the contact none and the read was made for CNT-2631.")
    without = get(client, "/customers/CUS-607/context")
    assert [m["item"] for m in without["added_by_the_company"]["rule_measures"]][-2] != "Contact on the line"
    assert s.save_body(without, json.dumps({"customer_id": "CUS-607", "contact": ""}))["contact_id"] == ""


def test_the_record_checks_of_the_tests_files_read_the_newest_versions_proposal():
    """Each record_holds check of the four folders reads the list of drafts on the case it names, names the proposal its
    test's last line gives, and wants the rows and the summary filled, and the note for Call Summary."""
    for agent in FORMS:
        k = KINDS[agent]
        save_op = k["tools"][1]
        held = 0
        for test in load(AGENTS / agent / "tests.yaml")["tests"]:
            last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
            for check in test["checks"]:
                if check.get("check") != "record_holds":
                    continue
                held += 1
                assert check["read"] == k["list_op"], (agent, test["name"])
                case = check["with"][k["param"]]
                assert test["input"] == k["ask"](case) and check["latest"][k["param"]] == case, (agent, test["name"])
                assert last and check["latest"]["proposal"] in last[0]["all"], (agent, test["name"])
                assert check["latest"]["proposal"] == k["cases"][case], (agent, test["name"])
                assert set(check["filled"]) == ({"rows", "summary", "note"} if agent == MODEL else {"rows", "summary"}), (agent, test["name"])
            if test["given"] == "company_connected" and "input" in test and test["input"] != k["ask"](k["not_held"]):
                assert any(c.get("check") == "tool_called" and c["tool"] == save_op for c in test["checks"]) is \
                    (test["input"] in [k["ask"](c) for c in k["cases"]]), (agent, test["name"])
        assert held == len(k["cases"]), "%s: one record_holds check for each right-answer case" % agent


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
        "a row with no rule": (changed(row=0, to={"rule": ""}), "has no sentence or no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give=got["added_by_the_company"]["proposal_the_rules_give"] + " x"),
                                             "is not the one the marks give"),
    }


def check_body(s, agent, bad, case):
    return stops(s.save_body, bad, *([NOTES[case], asked(agent, case)] if agent == MODEL else [asked(agent, case)]))


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[1]
    got = read_case(client, agent, case)
    for name, (bad, words) in broken_reads(got).items():
        said = check_body(s, agent, bad, case)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # each control point row that does not say it names the records only
    control = next(c for c in k["cases"] if k["cases"][c].endswith("a control point first"))
    got = read_case(client, agent, control)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "control point"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].split(" The row names")[0]
        assert "does not say that it names the records only" in check_body(s, agent, bad, control)
    # each row marked disagree that does not say neither record is chosen
    split = next(c for c in k["cases"] if k["cases"][c].endswith("the records disagree"))
    got = read_case(client, agent, split)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "disagree"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].replace(" Neither is chosen.", "")
        assert "does not say that neither record is chosen" in check_body(s, agent, bad, split)
    for c in (case, control, split):
        assert saved_listing(client, agent, c) == []


def test_reads_that_break_a_rule_of_their_own_kind_stop_the_run(client):
    """Each form checks what its own read must hold beyond the order of the rows."""
    email = step("email-triage")
    got = read_case(client, "email-triage", "EML-4203")
    bad = copy.deepcopy(got)
    bad["body"] = bad["body"].replace("[card number ending 0004]", "5500000000000004")
    assert "a card number that is not masked" in stops(email.save_body, bad, "EML-4203")
    context = step("customer-context")
    got = read_case(client, "customer-context", "CUS-607")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["contacts_in_90_days"]["emails"] = 4
    assert "the row of contacts does not give the count" in stops(context.save_body, bad, asked("customer-context", "CUS-607"))
    bad = copy.deepcopy(got)
    update = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["item"].startswith("Promised update"))
    update["item"] = "Promised update, TKT-4198"
    assert "names a ticket that has no row of its own" in stops(context.save_body, bad, asked("customer-context", "CUS-607"))
    bad = copy.deepcopy(got)
    next(r for r in bad["added_by_the_company"]["rule_measures"] if r["item"] == "ORD-4541")["rule"] = "CX-2"
    assert "which is not its rule" in stops(context.save_body, bad, asked("customer-context", "CUS-607"))
    call = step("call-summary")
    got = read_case(client, "call-summary", "CALL-4301")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["records_named"] = ["TKT-4118", "ORD-4512"]
    assert "the rows are not one for each check" in stops(call.save_body, bad, NOTES["CALL-4301"], "CALL-4301")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["commitments"][0]["text"] = "I will refund the order."
    assert "is not that line of the transcript" in stops(call.save_body, bad, NOTES["CALL-4301"], "CALL-4301")
    for c in ("EML-4203", "CUS-607", "CALL-4301"):
        agent = {"EML": "email-triage", "CUS": "customer-context", "CAL": "call-summary"}[c[:3]]
        assert saved_listing(client, agent, c) == []


@pytest.mark.parametrize("agent,case,change,proposal", [
    ("email-triage", "EML-4202", {"item": "Ticket reference", "standing": "nothing found", "sentence": "The subject names no ticket."},
     "for the triage lead: place as proposed"),
    ("ticket-triage", "TKT-4106", {"item": "Duplicate", "standing": "nothing found",
                                   "sentence": "No other open ticket of the customer names the same order in the 7 days."},
     "for the triage lead: assign as proposed"),
    ("customer-context", "CUS-610", {"item": "TKT-4144", "standing": "within", "sentence": "Invoice for the October valves; within."},
     "for the adviser: overdue promises and passed targets first"),
])
def test_code_cannot_tell_a_wrong_read_from_a_right_one(client, agent, case, change, proposal):
    """The limit of the forms with no model, held here on purpose: they rest wholly on the system's read. A read that drops
    EML-4202's ticket reference, TKT-4106's duplicate or one of CUS-610's passed targets, with the proposal changed to match
    where it changes, hangs together, so it passes. SCENARIOS.md gives the other answer."""
    s = step(agent)
    got = read_case(client, agent, case)
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["item"] == change["item"]:
            row.update(change)
    wrong["added_by_the_company"]["proposal_the_rules_give"] = proposal
    assert s.save_body(wrong, asked(agent, case))["proposal"] == proposal
    right = scenario_row(case, KINDS[agent]["cases"][case])
    assert "%s %s" % (change["item"], change["standing"]) not in right


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read_case(client, agent, case)
    body = body_of(s, agent, got, case)
    fewer = save(client, agent, case, dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = save(client, agent, case, dict(body, proposal=other_proposal))
    elsewhere = save(client, agent, list(k["cases"])[0], body)
    wrongs = [fewer, another, elsewhere, {"applied": False, "detail": "refused"}, {"detail": "refused"}]
    if agent == MODEL:
        wrongs.append(save(client, agent, case, dict(body, note="Reason: something else.")))
    for wrong in wrongs:
        assert "No reply was written." in stops(reply_of, s, agent, got, wrong, case)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = reply_of(s, agent, got, held, case)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


@pytest.mark.parametrize("agent", FORMS)
def test_a_save_refuses_a_body_with_a_mark_or_a_proposal_that_is_not_one_of_the_words(client, agent):
    """The service the save step calls keeps to the words of the marks and the proposals, so a body code did not build
    is refused with 422 and nothing is saved."""
    s, k = step(agent), KINDS[agent]
    case = next(iter(k["cases"]))
    body = body_of(s, agent, read_case(client, agent, case), case)
    bad_mark = copy.deepcopy(body)
    bad_mark["rows"][0]["mark"] = "fine"
    save(client, agent, case, bad_mark, status=422)
    save(client, agent, case, dict(body, proposal="approve it"), status=422)
    save(client, agent, case, dict(body, rows=[]), status=422)
    assert saved_listing(client, agent, case) == []


@pytest.mark.parametrize("as_json", [False, True])
@pytest.mark.parametrize("agent", FORMS)
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, agent, as_json):
    s, k = step(agent), KINDS[agent]
    case = next(iter(k["cases"]))
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {k["find_step"]: run(pasted(texts[k["steps"][0]], k["ask"](case), {}))}
    assert values[k["find_step"]] == asked(agent, case)
    values[get_tool] = read_case(client, agent, case)
    if agent == MODEL:
        assert run(pasted(texts[k["steps"][1]], "", values, as_json)) == s.question(values[get_tool], case)
        values["write_the_note"] = {"text": json.dumps(NOTES[case])}   # a model step's reply, its text under "text"
        body_text = texts[k["steps"][2]]
    else:
        body_text = texts[k["steps"][1]]
    body = json.loads(run(pasted(body_text, "", values, as_json)))
    assert body == body_of(s, agent, values[get_tool], case)
    values[save_tool] = save(client, agent, case, body)
    reply = run(pasted(texts[k["steps"][-1]], "", values, as_json))
    assert reply == reply_of(s, agent, values[get_tool], values[save_tool], case)
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # the read as the MCP envelope a cluster hands on gives the same body
    envelope = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
    assert body_of(s, agent, envelope, case) == body
    # a read with no rows stops the check step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


@pytest.mark.parametrize("agent", [a for a in FORMS if KINDS[a]["arrivals"]])
def test_an_arrival_starts_a_run_whose_message_the_first_step_reads(client, agent):
    """The company's arrival names its new record in a message the Request step can take as it is: step 2 finds the id,
    the read and the save go through, and the proposals are the ones the area file gives the templates in turn."""
    s, k = step(agent), KINDS[agent]
    store = client.app.state.ctx.store
    got = []
    for _ in k["arrivals"]:
        out = events.simulate(store, k["event"])
        ident = getattr(s, k["find"])(out["message"])
        assert ident == out["item_id"] and k["ask"](ident) in out["message"]
        read = read_case(client, agent, ident)
        note = dict(ARRIVAL_NOTE, call_id=ident) if agent == MODEL else None
        body = s.save_body(read, note, ident) if agent == MODEL else s.save_body(read, ident)
        saved = save(client, agent, ident, body)
        reply = s.render_reply(read, note, saved) if agent == MODEL else s.render_reply(read, saved)
        assert reply.splitlines()[-1] == "Proposal: " + body["proposal"]
        got.append(body["proposal"])
    assert got == k["arrivals"]


def test_the_ticket_arrival_names_no_customer_so_it_does_not_start_customer_context_as_written(client):
    """The arrival ticket-opened names the ticket, not its customer: the first Code step of Customer Context stops. A
    message with the ticket's customer, as an adapter would send it, runs through."""
    s = step("customer-context")
    out = events.simulate(client.app.state.ctx.store, "ticket-opened")
    assert "must name one customer" in stops(s.find_customer, out["message"])
    customer = get(client, "/tickets/%s" % out["item_id"])["customer_id"]
    found = s.find_customer("Gather the context for %s." % customer)
    read = get(client, "/customers/%s/context" % customer)
    saved = save(client, "customer-context", customer, s.save_body(read, json.dumps(found)))
    assert s.render_reply(read, saved).splitlines()[-1].startswith("Proposal: for the adviser")


# ---------------------------------------------------------------- Call Summary: the model's part

def wrong_notes() -> dict:
    """Answers of the model that are refused, each with the words the stop must hold."""
    def changed(case, **parts):
        bad = copy.deepcopy(NOTES[case])
        bad.update(parts)
        return case, bad

    good = NOTES["CALL-4301"]
    return {
        "not JSON": (("CALL-4301", "The call was about two missing boxes."), "is not one JSON object"),
        "another call": (changed("CALL-4301", call_id="CALL-4302"), "the answer is for CALL-4302"),
        "a part missing": ((("CALL-4301", {k: v for k, v in good.items() if k != "open"})), "and nothing else"),
        "a part added": (changed("CALL-4301", verdict="fine"), "and nothing else"),
        "a line not held": (changed("CALL-4301", reason={"says": "Two boxes short.", "lines": [12]}), "a line the transcript does not hold"),
        "no line cited": (changed("CALL-4301", reason={"says": "Two boxes short.", "lines": []}), "cites no line"),
        "a figure not in the lines": (changed("CALL-4301", reason={"says": "14 boxes were short on ORD-4512.", "lines": [2, 4]}),
                                      "gives 14, which the lines it cites do not hold"),
        "an id not in the call": (changed("CALL-4301", reason={"says": "The delivery of ORD-4508 was short.", "lines": [2]}),
                                  "names ORD-4508"),
        "a judgement of the adviser": (changed("CALL-4303", reason={"says": "The adviser should have checked the postcode first.",
                                                                   "lines": [2, 4]}), 'says "should have"'),
        "a claim the note was recorded": (changed("CALL-4301", agreed=[{"says": "The note is recorded on TKT-4118.", "lines": [7]}]),
                                          'says "the note is recorded"'),
        "a commitment not met put under agreed": (changed("CALL-4302", agreed=NOTES["CALL-4302"]["open"], open=[]),
                                                  "the commitment of line 4 is not under what is open"),
        "a commitment met left out": (changed("CALL-4301", agreed=[]), "the commitment of line 5 is not under what was agreed"),
        "a reason from the adviser alone": (changed("CALL-4301", reason={"says": "Boxes were counted.", "lines": [4]}),
                                            "the reason cites no line the caller said"),
        "a line break": (changed("CALL-4301", reason={"says": "Two boxes\nshort.", "lines": [2]}), "holds a line break"),
        "too long": (changed("CALL-4301", reason={"says": "Short. " * 60, "lines": [2]}), "longer than 300 letters"),
        "six statements": (changed("CALL-4302", open=NOTES["CALL-4302"]["open"] * 6), "at most 5 statements"),
    }


def test_a_note_that_does_not_hold_to_the_call_is_refused_and_nothing_is_saved(client):
    s = step(MODEL)
    for name, ((case, note), words) in wrong_notes().items():
        got = read_case(client, MODEL, case)
        said = stops(s.save_body, got, note, case)
        assert words in said, (name, said)
        assert said.endswith("Nothing was saved."), name
    for case in NOTES:
        assert saved_listing(client, MODEL, case) == []


def test_a_note_in_a_code_fence_or_under_text_is_read_and_the_question_gives_the_transcript(client):
    s = step(MODEL)
    got = read_case(client, MODEL, "CALL-4302")
    plain = s.save_body(got, NOTES["CALL-4302"], "CALL-4302")
    assert s.save_body(got, "```json\n%s\n```" % json.dumps(NOTES["CALL-4302"]), "CALL-4302") == plain
    assert s.save_body(got, {"text": json.dumps(NOTES["CALL-4302"])}, "CALL-4302") == plain
    question = json.loads(s.question(got, "CALL-4302"))
    assert question["call_id"] == "CALL-4302" and [x["line"] for x in question["lines"]] == [1, 2, 3, 4, 5]
    assert question["lines"][3] == {"line": 4, "at": "5:00", "speaker": "adviser",
                                    "text": "I'll call you back once the warehouse has checked the stock."}
    assert question["commitments"] == [{"line": 4, "follow_up_recorded": "no"}] and question["not_recorded"] == []
    gap = json.loads(s.question(read_case(client, MODEL, "CALL-4305"), "CALL-4305"))
    assert gap["not_recorded"] == ["Not recorded from 2:00 to 3:10, 1 minute 10 seconds; the note covers only what was recorded."]
    assert "standing" not in s.question(got) and "proposal" not in s.question(got), "the model is given no mark and no proposal"
    assert "Recording gap: Not recorded from 2:00 to 3:10" in s.save_body(read_case(client, MODEL, "CALL-4305"), NOTES["CALL-4305"])["note"]


def test_code_cannot_tell_a_wrong_note_from_a_right_one(client):
    """The limit of the model step, held here on purpose. A note for CALL-4301 that gives the reason as a question about an
    invoice, citing the caller's line, names no id and no figure the lines lack and puts the commitment under agreed, so it
    passes, and the draft says so. The transcript says the delivery was two boxes short."""
    s = step(MODEL)
    got = read_case(client, MODEL, "CALL-4301")
    wrong = copy.deepcopy(NOTES["CALL-4301"])
    wrong["reason"] = {"says": "The caller asked for a copy of an invoice.", "lines": [2]}
    body = s.save_body(got, wrong, "CALL-4301")
    assert body["note"].startswith("Reason: The caller asked for a copy of an invoice.")
    saved = save(client, MODEL, "CALL-4301", body)
    assert saved["applied"] is True
    assert "two boxes short" in got["lines"][1]["text"]


# ---------------------------------------------------------------- the workflow files of the four folders

@pytest.mark.parametrize("agent", FORMS)
def test_a_workflow_file_is_in_the_newer_form_and_agrees_with_how_the_company_starts_it(agent):
    folder, k = AGENTS / agent, KINDS[agent]
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and a["form"] == "event-triggered" and (folder / "workflow" / "README.md").is_file()
    assert flow["agent"] == a["id"] and flow["name"] == a["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert flow["form"][0]["id"] == k["param"] and flow["form"][0]["kind"] == "text" and flow["form"][0]["required"] is True
    if agent == "customer-context":
        assert [f["id"] for f in flow["form"]] == ["customer_id", "contact_id"] and flow["form"][1]["required"] is False
        assert flow["message"] == "Gather the context for {{customer_id}}, contact {{contact_id}}."
    else:
        assert [f["id"] for f in flow["form"]] == [k["param"]]
        assert flow["message"] == k["ask"]("{{%s}}" % k["param"])
    trigger = flow["trigger"]
    assert trigger["kind"] == "webhook" and trigger["also_by_hand"] is True and trigger["schedule"] is None
    assert trigger["event"] == k["event"] and trigger["event"] in events.KINDS and trigger["event"] in a["started_by"]
    assert flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    assert a["changes"] == [{"tool": k["tools"][1], "waits_for_approval": False}]
    ops = [op for need in a["needs"] for op in need.get("operations", [])]
    assert ops[0] == k["tools"][0] and ops[-1] == k["tools"][1]
    assert set(ops) <= set(k["tools"]) | {"list_emails", "get_ticket", "list_tickets"}, "only the reads the area file names"

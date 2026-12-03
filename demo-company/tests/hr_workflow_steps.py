"""What the laptop tests of the HR pack's workflows share.

Each workflow agent of the HR pack holds a folder ../hr/agents/<agent>/workflow/ with step.py: the logic of the Code
steps, plain Python. Each test file test_hr_workflow_steps_<agent>.py loads its step.py by its path, reads its inputs
from this service at company date 2026-11-30 through the same operations the workflow's Tool steps call, and holds the
step to three things: a run leads to a reply that passes the checks of the agent's tests.yaml and to a draft the
company saves, a read that does not hang together is refused before anything is saved, and the text of each Code step
is the text of step.py. test_hr_workflow_steps.py holds the tests that apply to every HR workflow folder.

No model runs here. Where a workflow has no model step, the part a model would play is played by changed copies of
real reads: wrong reads that the code must refuse.

This module holds no test of its own. Its name does not start with test_, so pytest does not collect it.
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

AGENTS = Path(__file__).resolve().parents[2] / "hr" / "agents"
FORMS = sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py"))  # every agent that has a workflow folder
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
# A step's output in a Code step: {{n_<step>}} for a Tool step's whole output, $n_<step> for a model step's, and
# "$n_<step>.result" for a Code step's printed text.
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
READ_LIMIT = 30000   # characters: the most one read may hand a Code step


def has_form(agent: str) -> bool:
    return (AGENTS / agent / "workflow" / "step.py").is_file()


def workflow(agent: str) -> Path:
    return AGENTS / agent / "workflow"


def step(agent: str):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("hr_workflow_step_" + agent.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_steps(agent: str) -> list:
    return sorted(workflow(agent).glob("code-step-*.py.txt"))


def code_files_of(agent: str) -> dict:
    """The text of each Code step by its number: {"1": ..., "2": ...}."""
    return {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(agent)}


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def single_message_inputs(agent: str) -> list:
    """The message of every test of tests.yaml that sends one message with the company connected."""
    return [t["input"] for t in agent_tests(agent) if t.get("input") and t["given"] != "nothing_connected"]


def the_test(agent: str, message: str) -> dict:
    """The one test of tests.yaml that sends this message alone with the company connected."""
    found = [t for t in agent_tests(agent) if t.get("input") == message and t["given"] != "nothing_connected"]
    assert len(found) == 1, (agent, message, len(found))
    return found[0]


def read(client, path: str, params: dict | None = None) -> dict:
    """One read of the company, as a Tool step gets it. It must stay under READ_LIMIT characters."""
    answer = client.get(path, headers=H, params=params)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < READ_LIMIT, "the read of %s is %d characters" % (path, len(answer.text))
    return answer.json()


def save(client, path: str, args: dict) -> dict:
    """One save, as the Tool step makes it: the record's id goes in the path, every field of the body is its own argument."""
    answer = client.post(path, json=args, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def as_mcp(value) -> dict:
    """A tool's output as an MCP tool gives it on a cluster: the JSON answer as the text of one content item."""
    return {"content": [{"type": "text", "text": json.dumps(value)}], "isError": False}


def changed(value):
    return copy.deepcopy(value)


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in, as the builder is recorded to do it: the message as bare
    text, a form field as bare text, a step's output as a Python value (or, with as_json, as JSON), and a .result as
    bare text."""
    def value(found):
        given = values[found.group(1) or found.group(2)]
        if found.group(3):
            return str(given)
        return json.dumps(given) if as_json else repr(given)

    out = PLACEHOLDER.sub(value, text.replace("$trigger.message", message))
    out = re.sub(r"\$trigger\.([a-z_]+)", lambda found: str(values.get("trigger." + found.group(1), "")), out)
    assert "$n_" not in out and "{{n_" not in out and "$trigger" not in out
    return out


def run(source: str) -> str:
    """Run the text of a Code step and return what it prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(source, "<code step>", "exec"), {"__name__": "code_step"})
    return printed.getvalue()


def definitions(source: str) -> dict:
    """Every function and every constant written at the top level of a Python text, by name, as a syntax tree."""
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            found[node.targets[0].id] = ast.dump(node.value)
    return found


def stops(call, *args) -> str:
    """The sentence a step stops with."""
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def failures(reply: str, checks: list) -> list:
    """The checks of a test in tests.yaml that read only the reply, applied to it. The checks on tools are the
    workflow's own steps: a workflow calls the tools its table names and no other."""
    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    last = lines[-1] if lines else ""
    out = []
    for c in checks:
        kind, text = c["check"], last if c["check"] == "last_line_says" else reply
        if kind == "does_not_say":
            found = [x for x in c["any"] if x.lower() in text.lower()]
            if found:
                out.append("%s found %s" % (kind, found))
        elif kind in ("says", "last_line_says"):
            if "all" in c and [x for x in c["all"] if x not in text]:
                out.append("%s missing %s" % (kind, [x for x in c["all"] if x not in text]))
            if "any" in c and not any(x in text for x in c["any"]):
                out.append("%s none of %s" % (kind, c["any"]))
    return out


def record_holds(client, check: dict, path: str) -> list:
    """A record_holds check of tests.yaml, applied to the newest draft the company holds at path."""
    items = read(client, path)["items"]
    if not items:
        return ["no draft is saved at %s" % path]
    latest, out = items[-1], []
    for key, want in (check.get("latest") or {}).items():
        if latest.get(key) != want:
            out.append("%s is %r, not %r" % (key, latest.get(key), want))
    for key in check.get("filled") or []:
        if not latest.get(key):
            out.append("%s is empty" % key)
    return out


def passes_its_test(client, agent: str, message: str, reply: str, drafts_path: str) -> None:
    """The reply passes every check of the test that sends this message, and the newest draft holds what it says."""
    test = the_test(agent, message)
    assert failures(reply, test["checks"]) == [], reply
    for check in [c for c in test["checks"] if c["check"] == "record_holds"]:
        assert record_holds(client, check, drafts_path) == [], reply


def table_rows(reply: str) -> list:
    """The cells of each row of the reply's table, the header and the line under it left out."""
    rows = [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| # ")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in rows]


def shapes_of(field: str, value: str, sentence: str) -> list:
    """Every shape a run can hand the first Code step: the bare value, a sentence that holds it, "<field>: <value>",
    "<field> <value>", the published form as JSON with the field after it, and the builder's test line."""
    return [value, sentence, "%s: %s" % (field, value), "%s %s" % (field, value), json.dumps({field: value}),
            "%s %s" % (json.dumps({field: value}), value), "%s: %s %s" % (field, value, value)]

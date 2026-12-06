"""Helpers for the tests of the office pack's workflows of fixed steps, held to this company at company date 2026-11-30.

Each folder ../office/agents/<agent>/workflow/ holds step.py: the logic of the Code steps, plain Python. The tests load
each step.py by its path, read its inputs from this service through the same operations the workflow's Tool steps
call, and hold the step to three things: a run leads to a reply that passes the checks of the agent's tests.yaml and to
a draft the company saves, a read or a model's answer that does not hang together is refused before anything is saved,
and the text of each Code step is the text of step.py, so the code pasted into the builder is the code tested here.

No model runs here. Each of these workflows has model steps: its test plays the model's part with the right answers of
office_cases.py and with wrong answers the code must refuse or correct. The tests of one workflow are in
test_office_workflow_steps_<agent>.py.

This module holds no test of its own. Its name does not start with test_, so pytest does not collect it.
"""
import ast
import contextlib
import importlib.util
import io
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import H

AGENTS = Path(__file__).resolve().parents[2] / "office" / "agents"
FORMS = sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py"))  # every agent of the pack with a workflow folder
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
# A step's output in a Code step: {{n_<step>}} for a Tool step's whole output and "$n_<step>.result" for a Code step's
# printed text. A bare $n_ of a Tool step gives only the text field of its output, so a Tool step is always written
# with the braces.
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
LONGEST_READ = 30000  # characters: a read is pasted into a Code step as a value, so it is kept short


def skip_unless(agent: str):
    if agent not in FORMS:
        pytest.skip("the workflow folder of %s is not next to this copy of the company" % agent, allow_module_level=True)


def workflow(agent: str) -> Path:
    return AGENTS / agent / "workflow"


def step(agent: str):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("office_workflow_step_" + agent.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_steps(agent: str) -> list:
    return sorted(workflow(agent).glob("code-step-*.py.txt"))


def code_files_of(agent: str) -> dict:
    """The text of each Code step by its number."""
    return {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(agent)}


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def the_test(agent: str, message: str) -> dict:
    """The one test of tests.yaml that sends this message alone with the company connected."""
    found = [t for t in agent_tests(agent) if t.get("input") == message and t["given"] != "nothing_connected"]
    assert len(found) == 1, (agent, message, len(found))
    return found[0]


def one_message_tests(agent: str) -> list:
    """Every test of tests.yaml that a workflow can run: one message, with the company connected."""
    return [t for t in agent_tests(agent) if "input" in t and t["given"] != "nothing_connected"]


def read(client, path: str, params: dict = None) -> dict:
    """One read of the company, as a Tool step gets it. A read is kept under LONGEST_READ characters."""
    answer = client.get(path, headers=H, params={k: v for k, v in (params or {}).items() if v not in (None, "")})
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < LONGEST_READ, "the read of %s is %d characters" % (path, len(answer.text))
    return answer.json()


def refused(client, path: str, params: dict = None):
    """A read the company refuses: the Tool step fails, and the run ends there with the system's own words."""
    answer = client.get(path, headers=H, params={k: v for k, v in (params or {}).items() if v not in (None, "")})
    assert answer.status_code >= 400, answer.text
    return answer.status_code, answer.json().get("detail", answer.text)


def save(client, path: str, args: dict, in_path: tuple) -> dict:
    """One save, as the Tool step makes it: the ids in the path, every other field its own argument of the body."""
    body = {k: v for k, v in args.items() if k not in in_path}
    answer = client.post(path, json=body, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def stopped(function, *args) -> str:
    """The sentence a step stops with."""
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in, as the builder does it: the message as bare text, a step's
    output as a Python value (or, with as_json, as JSON), a .result as bare text and a form field as bare text."""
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


def failures(reply: str, checks: list) -> list:
    """The checks of a test in tests.yaml that read only the reply, applied to it. The checks on tools are the
    workflow's own steps: a workflow calls the tools its table names and no other."""
    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    last = lines[-1] if lines else ""
    out = []
    for c in checks:
        kind, text = c["check"], last if c["check"] == "last_line_says" else reply
        if kind == "does_not_say":
            found = [x for x in c["any"] if x in text]
            if found:
                out.append("%s found %s" % (kind, found))
        elif kind in ("says", "last_line_says"):
            if "all" in c and [x for x in c["all"] if x not in text]:
                out.append("%s missing %s" % (kind, [x for x in c["all"] if x not in text]))
            if "any" in c and not any(x in text for x in c["any"]):
                out.append("%s none of %s" % (kind, c["any"]))
    return out


def record_holds(client, check: dict, path: str, params: dict = None) -> list:
    """A record_holds check of tests.yaml, applied to the newest draft the company holds at path."""
    items = read(client, path, params)["items"]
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


def shapes(field: str, value: str, sentence: str) -> list:
    """Every shape in which the platform hands the first Code step its input: the bare value, a sentence that holds
    it, "<field>: <value>", "<field> <value>", the published form as JSON text, and the form as JSON text with the
    field's value after it (the message with the form's field after it, as a run from the form gives it)."""
    form = json.dumps({field: value})
    return [value, sentence, "%s: %s" % (field, value), "%s %s" % (field, value), form, "%s %s" % (form, value)]


def check_every_code_step_holds_the_step_file(agent: str) -> None:
    """Every function and constant a Code step defines is the one of the same name in step.py, word for word, and the
    step file reads nothing beyond the standard library."""
    source = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    mine = definitions(source)
    for name, text in code_files_of(agent).items():
        theirs = definitions(text)
        assert theirs, "code step %s defines nothing" % name
        for key, tree in theirs.items():
            assert mine.get(key) == tree, "code step %s: %s is not the one of step.py" % (name, key)
    imported = {a.name.split(".")[0] for node in ast.walk(ast.parse(source)) if isinstance(node, (ast.Import, ast.ImportFrom))
                for a in (node.names if isinstance(node, ast.Import) else [ast.alias(node.module or "")])}
    assert imported <= STANDARD_LIBRARY, imported


def check_the_workflow_readme(agent: str) -> None:
    """The step table names every code file of the folder, the tools of the table are the agent's, and the README keeps
    no record of our own runs."""
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for p in code_steps(agent):
        assert p.name in readme, p.name
    agent_file = yaml.safe_load((AGENTS / agent / "agent.yaml").read_text(encoding="utf-8"))
    held = {op for need in agent_file["needs"] for op in need.get("operations", [])}
    assert set(TOOL_ROW.findall(readme)) == held, (set(TOOL_ROW.findall(readme)), held)
    for word in ("invented", "not yet been run", "has not been run", "cluster run of"):
        assert word not in readme.lower(), word

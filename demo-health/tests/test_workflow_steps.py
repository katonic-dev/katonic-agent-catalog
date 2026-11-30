"""The workflow of a healthcare agent checks the organisation's records in code, and that code agrees with this service.

Each folder ../healthcare/agents/<agent>/workflow/ holds step.py: the logic of the Code steps, plain Python. These tests
load each step.py by its path, read its inputs from this service at organisation date 2026-11-30 through the same
operations the workflow's Tool steps call, and hold the step to three things: the reply passes the checks of the
agent's tests.yaml and the organisation saves the draft, a wrong answer of the model (where there is a model step) is
refused before anything is saved, and the text of each Code step is the text of step.py.

No model runs here. Where a workflow has a model step, a test plays the model's part with the right answer, and with
wrong answers.

The helpers and the tests here apply to every agent folder that holds workflow/step.py. The tests of one workflow are
in a file test_workflow_steps_<agent>.py next to this one.

The module is skipped when the healthcare agent folders are not next to this copy of the organisation.
"""
import ast
import contextlib
import importlib.util
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import H

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "healthcare" / "agents"
FORMS = sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py"))  # every agent that has a workflow folder
if not FORMS:
    pytest.skip("the healthcare workflow folders are not next to this copy of the organisation", allow_module_level=True)

STANDARD_LIBRARY = {"json", "datetime", "fractions", "decimal", "sys", "re"}
# A step's output in a Code step: {{n_<step>}} for a Tool step's whole output, $n_<step> for a model step's or a Code
# step's, and "$n_<step>.result" for a Code step's printed text. On a cluster a bare $n_ of a Tool step gives only the
# text field of its output, so a Tool step is always written with the braces.
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)


# ---------------------------------------------------------------- helpers for every workflow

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


def code_step(agent: str, number: int) -> str:
    """The text of the Code step with that number in its file name."""
    found = [p for p in code_steps(agent) if p.name.startswith("code-step-%d-" % number)]
    assert len(found) == 1, (agent, number)
    return found[0].read_text(encoding="utf-8")


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def the_test(agent: str, message: str) -> dict:
    """The one test of tests.yaml that sends this message with the organisation connected."""
    found = [t for t in agent_tests(agent) if t.get("input") == message and t["given"] != "nothing_connected"]
    assert len(found) == 1, (agent, message)
    return found[0]


def read(client, path: str, **params) -> dict:
    """One read of the organisation, as a Tool step gets it."""
    answer = client.get(path, headers=H, params=params or None)
    assert answer.status_code == 200, answer.text
    return answer.json()


def save(client, path: str, body: dict, path_keys=()) -> dict:
    """One save, as the Tool step sends it: the ids in the path, every other field of the body by itself."""
    answer = client.post(path, json={k: v for k, v in body.items() if k not in path_keys}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in, as the builder is recorded to do it: the message as bare
    text, a step's output as a Python value (or, with as_json, as JSON), and a .result as bare text. A form field,
    $trigger.<field>, is filled from values["trigger.<field>"], and is empty when it is not given."""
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


def table_rows(reply: str) -> list:
    """The rows of the reply's Markdown table, each as its list of cells, without the head and the rule."""
    rows = [line for line in reply.splitlines() if line.startswith("| ")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in rows[1:] if not line.startswith("|---")]


# ---------------------------------------------------------------- tests for every workflow

@pytest.mark.parametrize("agent", FORMS)
def test_a_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
    assert imported <= STANDARD_LIBRARY, imported


@pytest.mark.parametrize("agent", FORMS)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
    """The two would drift apart if one were edited alone: every function and constant in a Code step's text must be
    the one of that name in step.py, and every function of step.py must be in at least one Code step."""
    source = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    master = definitions(source)
    files = code_steps(agent)
    assert files, "no code-step-*.py.txt in the folder"
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger." in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
        assert imported <= STANDARD_LIBRARY, (path.name, imported)
        filled = re.sub(r"\$trigger\.[a-z_]+", "", PLACEHOLDER.sub("None", text))
        mine = definitions(filled)
        assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
        for name, tree in mine.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(mine)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


@pytest.mark.parametrize("agent", FORMS)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    """On a cluster a bare $n_<tool step> in a Code step gives only the text field of the tool's output, and the code
    then fails to read it. A Tool step's output must be written {{n_<tool step>}}, which gives the whole output."""
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert tools, "no Tool step in the table"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", FORMS)
def test_every_tool_step_is_an_operation_the_agent_needs(agent):
    """A workflow calls only the operations its folder's agent.yaml lists under needs, so the tool connection and the
    approval policies of BUILD-ON-A-CLUSTER.md cover it.
    A Tool step after an Approve step is the held change of workflow.yaml's steps, which the agent never holds: it must
    be the tool step that workflow.yaml names after its approval step."""
    needed = {op for need in yaml.safe_load((AGENTS / agent / "agent.yaml").read_text(encoding="utf-8"))["needs"]
              for op in need.get("operations") or []}
    table = (workflow(agent) / "README.md").read_text(encoding="utf-8").split("## The steps", 1)[1].split("\n## ", 1)[0]
    before, _, after = table.partition("| Approve |")
    tools = set(TOOL_ROW.findall(before))
    assert tools <= needed, sorted(tools - needed)
    held = set(TOOL_ROW.findall(after))
    plain = yaml.safe_load((AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8"))
    assert held == {s["tool"] for s in plain.get("steps") or [] if s.get("kind") == "tool"}, held


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_says_how_far_it_was_run(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    status = re.search(r"^(Written\. Not yet run on a cluster\.|Built in Katonic Studio on a cluster on .*\. "
                       r"Not yet (?:published or )?started by a trigger\..*|Built in Katonic Studio on a cluster on .*\. "
                       r"Started by a trigger on .*\..*)$", readme, re.M)
    assert status, "no status line that says how far the workflow was run"
    if status.group(1).startswith("Built"):
        assert "**Built in Studio, " in readme, "a build claimed and not recorded"
    assert "—" not in readme, "an em dash"


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_lists_the_tests_it_answers_and_the_ones_it_leaves_out(agent):
    """The build plan asks each workflow/README.md to say which tests of tests.yaml it answers and which it leaves
    out, and why. Every test of the agent is named in one of the two lists."""
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    assert "## The tests it answers" in readme
    for test in agent_tests(agent):
        assert test["name"] in readme, "test not named in the README: %s" % test["name"]


@pytest.mark.parametrize("agent", FORMS)
def test_the_canvas_is_what_the_folder_gives(agent):
    """workflow.canvas.yaml is written from the folder by tools/make_workflow_canvas.py and must not drift from it."""
    script = ROOT / "demo-health" / "tools" / "make_workflow_canvas.py"
    done = subprocess.run([sys.executable, str(script), "--check", str(AGENTS / agent)], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


@pytest.mark.parametrize("agent", FORMS)
def test_the_workflow_file_names_the_folder_and_hands_no_work_to_an_agent(agent):
    """Since 30 November 2026 a workflow agent is built once, as the fixed steps of workflow/. Its workflow.yaml names
    the folder and the message, and holds no step that hands the work to a chat agent."""
    plain = yaml.safe_load((AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8"))
    assert plain.get("agent") == agent and plain.get("built_from") == "workflow/" and "wraps" not in plain
    assert plain.get("result") == "workflow" and plain.get("message")
    assert not [s for s in plain.get("steps") or [] if s.get("kind") == "agent"]

"""The workflow of an agent of the japan pack checks in code what a model or the system gives, and that code agrees with this company.

Each folder ../japan/agents/<agent>/workflow/ holds step.py: the logic of the Code steps, plain Python. These tests
load each step.py by its path, read its inputs from this service at company date 2026-11-30 through the same
operations the workflow's Tool steps call, and hold the step to three things: a run leads to a reply that passes the
checks of the agent's tests.yaml and to a draft the company saves, a wrong answer of a model step is refused before
anything is saved, and the text of each Code step is the one tools/make_workflow_files.py writes from step.py, so the code on a cluster is the code tested here.

No model runs here. Where a workflow has a model step, a test plays the model's part with the right answer and with
wrong answers.

The helpers and the tests at the top apply to every agent folder that holds workflow/step.py. The tests of one
workflow are in a file test_workflow_steps_<agent>.py next to this one.

Each test runs once for each agent that has a workflow folder. While the pack has none, each is listed once and skipped
with the reason, and it starts to check with the first workflow folder a builder adds. Every step.py begins with the
block of tools/step_shared.py, pasted unchanged: a test holds each copy to it.
"""
import ast
import contextlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

from conftest import H, each
from japanese_text import NOT_JAPANESE

AGENTS = Path(__file__).resolve().parents[2] / "japan" / "agents"
TOOLS = Path(__file__).resolve().parents[1] / "tools"
FORMS = sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py"))  # every agent that has a workflow folder
EACH = each(FORMS, "workflow folder in japan/agents")
# The headings of a workflow's README: the tests it answers, and every test of the agent under it or under the next.
ANSWERS = "## このワークフローが答えるテスト"

STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
# A step's output in a Code step: {{n_<step>}} for a Tool step's whole output, $n_<step> for a model step's,
# "$n_<step>.result" for a Code step's printed text and "$n_<step>.text" for the reply of an agent step. On a cluster a
# bare $n_ of a Tool step gives only the text field of its output, so a Tool step is always written with the braces.
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result|\.text)?")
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


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def the_test(agent: str, message: str) -> dict:
    """The one test of tests.yaml that sends this message alone with the company connected."""
    found = [t for t in agent_tests(agent) if t.get("input") == message and t["given"] != "nothing_connected"]
    assert len(found) == 1, (agent, message, len(found))
    return found[0]


def read(client, path: str) -> dict:
    """One read of the company, as a Tool step gets it."""
    answer = client.get(path, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def save(client, path: str, args: dict, id_field: str) -> dict:
    """One save, as the Tool step makes it: the record's id goes in the path, every other field is its own argument."""
    body = {k: v for k, v in args.items() if k != id_field}
    answer = client.post(path, json=body, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in, as the builder is recorded to do it: the message as bare
    text, a step's output as a Python value (or, with as_json, as JSON), and a .result as bare text."""
    def value(found):
        given = values[found.group(1) or found.group(2)]
        if found.group(3):
            return str(given)
        return json.dumps(given) if as_json else repr(given)

    out = PLACEHOLDER.sub(value, text.replace("$trigger.message", message))
    out = re.sub(r"\$trigger\.([a-z_]+)", lambda found: str(values.get("trigger." + found.group(1), "")), out)  # a form field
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


def code_files_of(agent: str) -> dict:
    return {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(agent)}


# ---------------------------------------------------------------- tests for every workflow

@pytest.mark.parametrize("agent", EACH)
def test_a_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
    assert imported <= STANDARD_LIBRARY, imported


@pytest.mark.parametrize("agent", EACH)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
    """The two would drift apart if one were edited alone: every function and constant in a Code step's text must be
    the one of that name in step.py, and every function of step.py but the ones for a laptop must be in a Code step."""
    source = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    master = definitions(source)
    files = code_steps(agent)
    assert files, "no code-step-*.py.txt in the folder"
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger." in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
        assert imported <= STANDARD_LIBRARY - {"sys"}, (path.name, imported)
        filled = PLACEHOLDER.sub("None", re.sub(r"\$trigger\.[a-z_]+", "", text))
        mine = definitions(filled)
        assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
        for name, tree in mine.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(mine)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


@pytest.mark.parametrize("agent", EACH)
def test_the_code_steps_are_the_ones_the_script_writes(agent):
    """tools/make_workflow_files.py writes each Code step file from step.py and tools/workflows/<agent>.yaml. A file edited by hand, or a step.py changed without running the script, fails here."""
    sys.path.insert(0, str(TOOLS))
    try:
        import make_workflow_files as maker
    finally:
        sys.path.remove(str(TOOLS))
    spec = maker.load_spec()
    assert agent in spec, "tools/workflows/%s.yaml is missing" % agent
    for path, text in maker.wanted_files(agent, spec[agent]).items():
        assert path.is_file(), "%s is not written: run tools/make_workflow_files.py %s" % (path.name, agent)
        assert path.read_text(encoding="utf-8") == text, "%s is not what the script writes: run it again" % path.name
    assert {p.name for p in code_steps(agent)} == {n["file"] for n in spec[agent]["nodes"] if n["kind"] == "code"}


@pytest.mark.parametrize("agent", EACH)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    """On a cluster a bare $n_<tool step> in a Code step gives only the text field of the tool's output, and the code
    then fails to read it. A Tool step's output must be written {{n_<tool step>}}, which gives the whole output."""
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert tools, "no Tool step in the table"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", EACH)
def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, ",
                    "クラスターで実行していません", "クラスターでは未実行", "クラスター上で構築", "まだ実行していません"):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    assert "—" not in readme, "an em dash"
    assert "invented" not in readme.lower() and "虚構" not in readme and "捏造" not in readme, \
        "the company is simulated (架空, 模擬データ), not invented"


@pytest.mark.parametrize("agent", EACH)
def test_the_readme_lists_the_tests_it_answers_and_the_ones_it_leaves_out(agent):
    """Each workflow/README.md says which tests of tests.yaml it answers and which it leaves out, and why. Every test
    of the agent is named in one of the two lists."""
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    assert ANSWERS in readme
    for test in agent_tests(agent):
        assert test["name"] in readme, "test not named in the README: %s" % test["name"]


@pytest.mark.parametrize("agent", EACH)
def test_the_readme_prompt_is_the_prompt_of_the_spec(agent):
    """Where a workflow has a model step, the prompt in README.md is the one tools/workflows/<agent>.yaml gives it."""
    sys.path.insert(0, str(TOOLS))
    try:
        import make_workflow_files as maker
    finally:
        sys.path.remove(str(TOOLS))
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for node in [n for n in maker.load_spec()[agent]["nodes"] if n["kind"] == "llm"]:
        assert node["prompt"].strip() in readme, "the prompt of %s is not in the README word for word" % node["id"]


# ---------------------------------------------------------------- the block every step.py begins with

def shared_block() -> dict:
    return definitions((TOOLS / "step_shared.py").read_text(encoding="utf-8"))


def test_the_shared_block_carries_the_service_set_of_what_is_not_japanese():
    """tools/step_shared.py is the block every step.py of the pack begins with. Its set of characters that are not
    Japanese is the one the service's own tests use, and the block itself writes nothing Japanese does not use."""
    sys.path.insert(0, str(TOOLS))
    try:
        import step_shared
    finally:
        sys.path.remove(str(TOOLS))
    assert step_shared.NOT_JAPANESE == NOT_JAPANESE
    assert step_shared._not_japanese("本次会议では未決定") == ["议"] and not step_shared._not_japanese("今回の会議では未決定。")
    answer = {"findings": [{"finding": "今回の会議では未決定。"}, {"finding": "本次会议では未決定"}], "note": "なし"}
    assert step_shared._language_faults(answer) == [step_shared.FOREIGN % ("findings[2].finding", "议")]
    assert step_shared._language_faults({"findings": [{"finding": "今回の会議では未決定。"}]}) == []
    with pytest.raises(SystemExit):
        step_shared._japanese_only("返信案의", "返信案")
    assert step_shared._japanese_only("返信案", "返信案") == "返信案"


def test_a_quote_with_a_space_the_record_does_not_have_is_found_and_named_as_a_fault_of_its_own():
    """An open-weight model writes 過去 6 か月間 for 過去6か月間: the quote is still found, so the reader is told the one
    thing to correct, the spaces, and not that the words are missing."""
    sys.path.insert(0, str(TOOLS))
    try:
        import step_shared
    finally:
        sys.path.remove(str(TOOLS))
    record = ["過去6か月間の平均で算定する。", "法務部 主任"]
    assert step_shared._is_in("過去 6 か月間", record) and step_shared._spaced("過去 6 か月間", record)
    assert step_shared._is_in("過去6か月間", record) and not step_shared._spaced("過去6か月間", record)
    assert not step_shared._spaced("法務部 主任", record) and not step_shared._spaced("見当たらない語", record)
    source = (TOOLS / "step_shared.py").read_text(encoding="utf-8")
    assert re.search(r"(?m)^NOT_JAPANESE = \"[^\n]+\"$", source), "NOT_JAPANESE is one constant on one line"
    text = re.sub(r"(?m)^NOT_JAPANESE = .*$", "", source)
    from japanese_text import not_japanese
    assert not not_japanese(text), not_japanese(text)


@pytest.mark.parametrize("agent", EACH)
def test_a_step_file_begins_with_the_shared_block_unchanged(agent):
    """Five agents are built apart: each pastes the block, and none edits it, so the checks every reply goes through
    are the same in every workflow of the pack."""
    mine = definitions((workflow(agent) / "step.py").read_text(encoding="utf-8"))
    for name, tree in shared_block().items():
        assert name in mine, "%s is not in step.py: paste the block of tools/step_shared.py" % name
        assert mine[name] == tree, "%s differs from tools/step_shared.py" % name

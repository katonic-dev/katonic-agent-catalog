"""The procurement pack's six newer workflows of fixed steps: the tests that apply to every one of them.

The helpers are in procurement_workflow_steps.py, and the tests of one workflow in
test_procurement_workflow_steps_<agent>.py. The module is skipped when the agent folders are not next to this copy of the
company.
"""
import json
import re

import pytest
import yaml

from procurement_workflow_steps import (AGENTS, FORMS, PLACEHOLDER, STANDARD_LIBRARY, TOOL_ROW, agent_tests, code_steps,
                                    definitions, step, workflow)

if not FORMS:
    pytest.skip("the procurement workflow folders are not next to this copy of the company", allow_module_level=True)


@pytest.mark.parametrize("agent", FORMS)
def test_a_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
    assert imported <= STANDARD_LIBRARY, imported


@pytest.mark.parametrize("agent", FORMS)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
    """The two would drift apart if one were edited alone: every function and constant in a Code step's text must be
    the one of that name in step.py, and every function of step.py must be in a Code step."""
    master = definitions((workflow(agent) / "step.py").read_text(encoding="utf-8"))
    files = code_steps(agent)
    assert files, "no code-step-*.py.txt in the folder"
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger." in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
        assert imported <= STANDARD_LIBRARY - {"sys"}, (path.name, imported)
        mine = definitions(PLACEHOLDER.sub("None", re.sub(r"\$trigger\.[a-z_]+", "", text)))
        assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
        for name, tree in mine.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(mine)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


@pytest.mark.parametrize("agent", FORMS)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    """A bare $n_<tool step> in a Code step gives only the text field of the tool's output, and the code then fails to
    read it. A Tool step's output must be written {{n_<tool step>}}, which gives the whole output."""
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert tools, "no Tool step in the table"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", FORMS)
def test_the_tools_of_the_steps_are_the_operations_the_agent_holds(agent):
    held = [op for need in yaml.safe_load((AGENTS / agent / "agent.yaml").read_text(encoding="utf-8"))["needs"]
            for op in need.get("operations", [])]
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    held_changes = {s["tool"] for s in yaml.safe_load((AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8"))["steps"] or []
                    if s["kind"] == "tool"}
    assert tools == set(held) | held_changes and not held_changes & set(held), (tools, held, held_changes)


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, ", "invented"):
        assert wording not in readme, "the page holds %r" % wording
    for wording in ("has not been tried", "was not tried", "None of them has been run"):
        assert wording not in readme, "the page holds %r" % wording
    assert "—" not in readme, "an em dash"


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_lists_the_tests_it_answers_and_the_ones_it_leaves_out(agent):
    """Each workflow/README.md says which tests of tests.yaml it answers and which it leaves out, and why. Every test
    of the agent is named in one of the two lists."""
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    assert "## The tests it answers" in readme
    for test in agent_tests(agent):
        assert test["name"] in readme, "test not named in the README: %s" % test["name"]


@pytest.mark.parametrize("agent", FORMS)
def test_the_agent_folder_says_simulated_and_holds_no_wrapper(agent):
    folder = AGENTS / agent
    for name in ("README.md", "workflow.yaml", "agent.yaml", "instructions.md", "tests.yaml"):
        assert "invented" not in (folder / name).read_text(encoding="utf-8").lower(), "%s says invented" % name
    flow = yaml.safe_load((folder / "workflow.yaml").read_text(encoding="utf-8"))
    assert flow["built_from"] == "workflow/" and "wraps" not in flow


@pytest.mark.parametrize("agent", FORMS)
def test_a_tool_output_in_the_mcp_envelope_is_read_as_its_answer(agent):
    """An MCP tool's output can reach a Code step as {"content": [{"type": "text", "text": "<the JSON answer>"}]}."""
    s = step(agent)
    answer = {"id": "X-1", "rows": [1, 2]}
    envelope = {"content": [{"type": "text", "text": json.dumps(answer)}], "isError": False}
    assert s._loaded(envelope) == answer and s._loaded(json.dumps(envelope)) == answer and s._loaded(answer) == answer

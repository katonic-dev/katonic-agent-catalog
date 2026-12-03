"""The tests that hold every workflow folder of the HR pack: the code steps are the text of step.py, they use the
standard library only, a Tool step's output is taken whole, and the README names every code step and every test.

The tests of one workflow, against this company, are in test_hr_workflow_steps_<agent>.py. The helpers are in
hr_workflow_steps.py. The module is skipped when the HR workflow folders are not next to this copy of the company.
"""
import re

import pytest

from hr_workflow_steps import (FORMS, PLACEHOLDER, STANDARD_LIBRARY, TOOL_ROW, agent_tests, code_steps, definitions,
                               workflow)

if not FORMS:
    pytest.skip("the HR workflow folders are not next to this copy of the company", allow_module_level=True)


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
    """On a cluster a bare $n_<tool step> in a Code step gives only the text field of the tool's output, and the code
    then fails to read it. A Tool step's output must be written {{n_<tool step>}}, which gives the whole output."""
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert tools, "no Tool step in the table"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_every_test(agent):
    """The README names each code step, and says of every test of tests.yaml whether the workflow answers it or leaves
    it out, and why."""
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    assert "## The tests it answers" in readme
    for test in agent_tests(agent):
        assert test["name"] in readme, "test not named in the README: %s" % test["name"]
    assert "—" not in readme, "an em dash"
    for wording in ("invented", "Not yet run on a cluster", "has not been tried", "have not been done"):
        assert wording not in readme, wording


@pytest.mark.parametrize("agent", FORMS)
def test_no_table_row_of_a_step_file_starts_its_second_cell_with_a_dash(agent):
    """A row's name is never a dash: step.py refuses one, and writes no row whose second cell starts with a dash."""
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    assert 'startswith("-")' in text

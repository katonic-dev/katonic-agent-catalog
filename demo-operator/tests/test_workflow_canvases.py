"""Each workflow agent of the telecom pack carries its canvas, and the canvas is its workflow/ folder, step for step."""
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import make_workflow_canvases as tool  # noqa: E402

AGENTS = sorted(p.parent.parent.name for p in tool.AGENTS.glob("*/workflow/step.py"))


@pytest.fixture(scope="module")
def bodies():
    return tool.body_fields()


def test_there_are_workflow_agents():
    assert len(AGENTS) >= 14


@pytest.mark.parametrize("agent", AGENTS)
def test_the_canvas_names_every_step_the_code_reads(agent):
    folder = tool.AGENTS / agent
    canvas = yaml.safe_load((folder / "workflow.canvas.yaml").read_text(encoding="utf-8"))
    assert canvas["type"] == "workflow_dag"
    ids = [n["id"] for n in canvas["nodes"]]
    assert len(ids) == len(set(ids)), "two steps share a name"
    assert ids[0] == "n_trigger" and ids[-1] == "n_output"
    code = [n["config"]["code"] for n in canvas["nodes"] if n["kind"] == "code"]
    assert len(code) == len(list((folder / "workflow").glob("code-step-*.py.txt")))
    for text in code:
        for name in re.findall(r"(?:\{\{|\$)(n_[a-z_]+)", text):
            assert name in ids, f"the code reads {name}, which is not a step of the canvas"
    for node in canvas["nodes"]:
        if node["kind"] == "tool":
            assert '"body"' not in node["config"]["args"], "a save gives its body's fields as separate arguments"
    assert [(e["source"], e["target"]) for e in canvas["edges"]] == list(zip(ids, ids[1:]))


@pytest.mark.parametrize("agent", [a for a in AGENTS if a not in tool.HAND_WRITTEN])
def test_the_canvas_is_what_the_tool_writes_from_the_folder(agent, bodies):
    canvas, _ = tool.build(agent, bodies)
    on_file = (tool.AGENTS / agent / "workflow.canvas.yaml").read_text(encoding="utf-8")
    assert on_file == tool.text_of(canvas), "run tools/make_workflow_canvases.py"

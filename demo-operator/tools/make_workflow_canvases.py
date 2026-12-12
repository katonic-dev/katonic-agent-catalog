"""Write workflow.canvas.yaml for each telecom workflow agent, from its workflow/ folder.

The canvas is the file the workflow builder's YAML editor takes: paste it into a blank workflow and press Apply. The
logic is shared by every pack and lives in tools/make_canvases.py at the top of the repository; this file is telecom's
entry point to it, and keeps telecom's rules:

- the step table of workflow/README.md (the order, the kind and the tool of each step, and a tool's arguments),
- the code-step files of workflow/ (the text of each Code step) and the model's prompt in workflow/README.md,
- the form of workflow.yaml (the field the Request step asks for).

A save's body is written out field by field from the operator's own OpenAPI document, because the builder gives a tool
its body's fields as separate arguments.

Run from demo-operator:  python tools/make_workflow_canvases.py [agent ...]
The same as, from the top of the repository:  py tools/make_canvases.py telecom [agent ...]
A canvas ends at the Result step. An Approve step and what follows it are added in the builder: the README says how.
A model-led agent, whose agent.yaml names model_agents, keeps its Approve steps and the steps after them in the canvas.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "tools"))
import make_canvases as shared  # noqa: E402

PACK = "telecom"
AGENTS = shared.agents_folder(PACK)
HAND_WRITTEN = shared.settings(PACK)["hand_written"]  # its canvas was written by hand first and is the model for the rest
HEADER = shared.settings(PACK)["header"]
slug, step_rows, prompts, body_fields = shared.slug, shared.step_rows, shared.prompts, shared.body_fields


def build(agent, bodies):
    return shared.build(PACK, agent, bodies)


def text_of(canvas):
    return shared.text_of(PACK, canvas)


def agents_with_steps():
    return shared.agents_with_steps(PACK)


if __name__ == "__main__":
    bodies = body_fields()
    for agent in sys.argv[1:] or agents_with_steps():
        canvas, notes = build(agent, bodies)
        (AGENTS / agent / "workflow.canvas.yaml").write_text(text_of(canvas), encoding="utf-8", newline="\n")
        print(f"{agent}: {len(canvas['nodes'])} steps" + "".join("\n    note: " + n for n in notes))

"""Every pack's workflow canvases are what tools/make_canvases.py writes from the agents' workflow/ folders, and each
canvas is a workflow the builder can take: one Request, one Result, unique step names, edges between steps that are
there, each Code step its code file, and each Tool step a tool the agent or its workflow holds."""
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
import make_canvases as tool  # noqa: E402

CASES = [(pack, agent) for pack in tool.WRITTEN_HERE for agent in tool.workflow_agents(pack)
         if agent not in tool.settings(pack)["left_out"]]
GENERATED = [(pack, agent) for pack, agent in CASES if agent not in tool.settings(pack)["hand_written"]]


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def bodies():
    return {pack: tool.bodies_for(pack) for pack in tool.WRITTEN_HERE}


def test_every_pack_with_canvases_is_written_here_or_said_to_be_written_elsewhere():
    with_canvases = sorted({p.parents[2].name for p in REPO.glob("*/agents/*/workflow.canvas.yaml")})
    assert with_canvases, "no canvas file found"
    for pack in with_canvases:
        assert pack in tool.WRITTEN_HERE or pack in tool.WRITTEN_ELSEWHERE, f"{pack} has canvases no tool is named for"
    assert not set(tool.WRITTEN_HERE) & set(tool.WRITTEN_ELSEWHERE)


@pytest.mark.parametrize("pack", tool.WRITTEN_HERE)
def test_every_workflow_agent_of_the_pack_has_a_canvas(pack):
    agents = tool.workflow_agents(pack)
    assert agents, f"{pack} has no workflow agent"
    left_out = tool.settings(pack)["left_out"]
    assert set(left_out) <= set(agents)
    have = {a for a in agents if (tool.agents_folder(pack) / a / "workflow.canvas.yaml").is_file()}
    assert have == set(agents) - set(left_out), f"run: py tools/make_canvases.py {pack}; an agent left out has no canvas"


@pytest.mark.parametrize("pack,agent", GENERATED, ids=lambda v: v)
def test_the_canvas_is_what_the_tool_writes_from_the_folder(pack, agent, bodies):
    canvas, notes = tool.build(pack, agent, bodies[pack])
    if tool.settings(pack)["strict"]:
        assert not notes, notes
    on_file = (tool.agents_folder(pack) / agent / "workflow.canvas.yaml").read_text(encoding="utf-8")
    assert on_file == tool.text_of(pack, canvas), f"a hand edit, or a folder changed since: run py tools/make_canvases.py {pack} {agent}"


@pytest.mark.parametrize("pack,agent", CASES, ids=lambda v: v)
def test_the_canvas_is_a_workflow_of_the_folder(pack, agent):
    folder = tool.agents_folder(pack) / agent
    canvas = load(folder / "workflow.canvas.yaml")
    flow = load(folder / "workflow.yaml")
    assert canvas["type"] == "workflow_dag"
    nodes = canvas["nodes"]
    ids = [n["id"] for n in nodes]
    assert len(ids) == len(set(ids)), "two steps share a name"
    kinds = [n["kind"] for n in nodes]
    assert kinds.count("in") == 1 and kinds.count("out") == 1, "a canvas has one Request step and one Result step"
    assert set(kinds) <= {"in", "code", "tool", "llm", "agent", "approve", "loop", "http", "compare_last", "out"}
    for node in [n for n in nodes if n["kind"] == "agent"]:  # a step that hands part of the job to a published agent
        config = node["config"]
        assert config["agent_id"] == tool.AGENT_ID and config["agent_type"] == "chat", f"{node['id']}: not a chat agent step"
        assert config["message"] and config["display_name"], f"{node['id']}: no message or no name"
        assert any(f"${node['id']}.text" in n["config"].get("code", "") for n in nodes if n["kind"] == "code"),             f"no Code step reads the reply of {node['id']} as ${node['id']}.text"

    edges = canvas["edges"]
    assert len({e["id"] for e in edges}) == len(edges), "two edges share an id"
    for edge in edges:
        assert edge["source"] in ids and edge["target"] in ids, f"edge {edge['id']} joins a step that is not there"

    # the Request step asks for the form's fields
    fields = tool.form_fields(flow)
    inputs = [i["id"] for i in nodes[kinds.index("in")]["config"]["inputs"]]
    assert inputs and inputs == [f["id"] for f in fields][:len(inputs)]
    if not tool.settings(pack)["first_field_only"]:
        assert inputs == [f["id"] for f in fields]

    # each Code step is the text of one of the folder's code files, as it is
    files = [tool.code_source(pack, p.read_text(encoding="utf-8"), fields)
             for p in sorted((folder / "workflow").glob("code-step-*.py.txt"))]
    if agent in tool.settings(pack)["hand_written"]:  # written by hand as a YAML block that drops the last line break
        files = [text.rstrip("\n") for text in files]
    for node in nodes:
        if node["kind"] == "code":
            assert node["config"]["code"] in files, f"{node['id']} is not the text of a code file of workflow/"

    # each Tool step is a tool the agent holds, or one its workflow runs after an approval
    rows = {r["title"]: r for r in tool.step_rows((folder / "workflow" / "README.md").read_text(encoding="utf-8"))}
    needs = {op for need in load(folder / "agent.yaml").get("needs", []) for op in need.get("operations", [])}
    after_approval = {s["tool"] for s in flow.get("steps") or [] if s.get("kind") == "tool"}
    approved = False
    for node in nodes:
        if node["kind"] == "approve":
            approved = True
        if node["kind"] != "tool":
            continue
        if not tool.settings(pack)["stop_at_approve"]:
            assert node["sub"], f"{node['id']} does not say which tool to pick"
        name = node["sub"].split()[0] if node["sub"] else tool.re.search(r"`([a-z_]+)`", rows[node["title"]]["uses"]).group(1)
        if approved:  # the agent may hold it, held for approval; else the workflow.yaml steps after the approval name it
            assert name in needs | after_approval, f"{name} runs after the approval but neither file names it"
        else:
            assert name in needs, f"{name} is not an operation agent.yaml lists under needs"
        if tool.settings(pack)["bodies"]:  # elsewhere a "body" argument is kept as the step table gives it
            assert '"body"' not in node["config"]["args"], "a save gives its body's fields as separate arguments"


@pytest.mark.parametrize("pack,agent", CASES, ids=lambda v: v)
def test_every_step_a_canvas_reads_is_a_step_of_the_canvas(pack, agent):
    """A step reads another step as $n_... or {{n_...}}. A name that is no step of the canvas is left unread on a
    cluster: the step is sent the name itself, as text. Found on a first build of Nursing Shift Handover Summary."""
    canvas = load(tool.agents_folder(pack) / agent / "workflow.canvas.yaml")
    steps = {node["id"] for node in canvas["nodes"]}
    for node in canvas["nodes"]:
        text = yaml.safe_dump(node.get("config") or {})
        read = set(tool.re.findall(r"\$(n_[A-Za-z0-9_-]+)", text)) | set(tool.re.findall(r"\{\{(n_[A-Za-z0-9_-]+)\}\}", text))
        assert read <= steps, f"{node['id']} reads {sorted(read - steps)}, which is no step of the canvas"

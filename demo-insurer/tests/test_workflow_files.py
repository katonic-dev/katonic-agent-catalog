"""Every workflow agent of the insurance pack has a workflow.yaml, and that file agrees with its folder.

The file is the plain form of docs/agent-folder-format.md: a trigger, a form, one work step that hands the tested chat
agent a message, and a result. For a model-led agent (an agent.yaml with model_agents) it is the model-led form
instead: the graph of workflow/ is the workflow, with the message the Request step receives and the graph's result. These tests hold each file to its agent.yaml, to the messages its tests.yaml sends and
to the events this insurer really raises. They do not show that a workflow was built or started on a cluster.

The module is skipped when the agent folders are not next to this copy of the insurer.
"""
import re
from pathlib import Path

import pytest
import yaml

from insurer import events

AGENTS = Path(__file__).resolve().parents[2] / "insurance" / "agents"
if not AGENTS.is_dir():
    pytest.skip("the agent folders are not next to this copy of the insurer", allow_module_level=True)

TRIGGERS = {"by_hand", "clock", "webhook", "call"}
FIELD_KINDS = {"text", "choice", "date", "number"}
PLACE = r"\{\{\s*([a-z_]+)\s*\}\}"


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


FOLDERS = sorted(p.parent for p in AGENTS.glob("*/agent.yaml"))
WORKFLOW_FOLDERS = [f for f in FOLDERS if load(f / "agent.yaml")["type"] == "workflow"]


def named_operations(agent: dict) -> set:
    return {op for need in agent.get("needs", []) for op in need.get("operations", [])}


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_a_workflow_agent_has_a_workflow_file_and_no_other_agent_has_one(folder):
    is_workflow = load(folder / "agent.yaml")["type"] == "workflow"
    assert (folder / "workflow.yaml").is_file() is is_workflow


def model_led(folder: Path) -> bool:
    """A model-led agent: its agent.yaml names the published model agents its graph hands the reading to."""
    return bool(load(folder / "agent.yaml").get("model_agents"))


WRAPPER_FOLDERS = [f for f in WORKFLOW_FOLDERS if not model_led(f)]
MODEL_LED_FOLDERS = [f for f in WORKFLOW_FOLDERS if model_led(f)]


def the_message(flow: dict) -> str:
    """The message a run sends: the work step's of a wrapper, the file's own of a model-led agent."""
    return flow["message"] if "message" in flow else flow["steps"][0]["message"]


@pytest.mark.parametrize("folder", MODEL_LED_FOLDERS, ids=lambda p: p.name)
def test_a_model_led_workflow_file_names_its_folder_a_form_a_message_and_the_graphs_result(folder):
    """The model-led form of docs/agent-folder-format.md: the graph of workflow/ is the workflow, so the file wraps no
    chat agent, holds no step of its own and gives the graph's result."""
    agent, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert "wraps" not in flow and flow["agent"] == agent["id"] and flow["name"] == agent["name"]
    assert flow["built_from"] == "workflow/" and (folder / "workflow" / "README.md").is_file()
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    fields = flow["form"]
    assert all(f["kind"] in FIELD_KINDS and f["id"] and f["label"] and f.get("required") is True for f in fields)
    assert sorted(re.findall(PLACE, flow["message"])) == sorted(f["id"] for f in fields), "the message uses every field of the form"
    assert flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["checks_on_a_cluster"] and all(isinstance(c, str) for c in flow["checks_on_a_cluster"])
    assert agent["platform"]["kind"] == "workflow"
    for reader in agent["model_agents"]:
        assert (folder / reader["instructions"]).is_file() and reader["tools"]
        assert set(reader["tools"]) <= named_operations(agent), "a model agent holds only operations the agent needs"


@pytest.mark.parametrize("folder", WRAPPER_FOLDERS, ids=lambda p: p.name)
def test_a_workflow_file_wraps_its_agent_with_a_form_one_work_step_and_a_result(folder):
    agent, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert flow["wraps"] == agent["id"] and flow["name"] == f"{agent['name']} (automation)"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    fields = flow["form"]
    assert all(f["kind"] in FIELD_KINDS and f["id"] and f["label"] and f.get("required") is True for f in fields)
    assert all(f.get("choices") for f in fields if f["kind"] == "choice")
    steps = flow["steps"]
    assert len(steps) == 1, "one work step hands the message to the agent; this pack's wrappers hold no other step"
    work = steps[0]
    assert work["kind"] == "agent" and work["agent"] == agent["id"] and work["tier"] == agent["platform"]["tier"]
    used = re.findall(PLACE, work["message"])
    assert sorted(used) == sorted(f["id"] for f in fields), "the message uses every field of the form and no other"
    assert flow["result"] == work["id"], "the workflow's result is the work step's text"
    assert flow["checks_on_a_cluster"] and all(isinstance(c, str) for c in flow["checks_on_a_cluster"])
    behind_a_desk = agent.get("meets_people_through") == "application"
    assert ("result_goes_to" in flow) is not behind_a_desk, "a result that goes to no desk names the team it goes to"


@pytest.mark.parametrize("folder", WORKFLOW_FOLDERS, ids=lambda p: p.name)
def test_the_trigger_is_the_one_the_agent_names_and_an_event_is_one_this_insurer_raises(folder):
    agent, trigger = load(folder / "agent.yaml"), load(folder / "workflow.yaml")["trigger"]
    assert trigger["kind"] in TRIGGERS and trigger["also_by_hand"] is True
    if agent["form"] == "scheduled":
        assert trigger["kind"] == "clock"
    if agent["form"] == "api":
        assert trigger["kind"] == "call"
    if trigger["kind"] == "clock":
        schedule = trigger["schedule"]
        assert schedule["in_words"] and len(schedule["cron"].split()) == 5
    else:
        assert trigger["schedule"] is None
    if trigger["kind"] == "webhook":
        assert trigger["event"] in events.KINDS, "a webhook trigger names an arrival this insurer raises"
        assert trigger["event"] in agent["started_by"], "the agent's own started_by names that event"
    else:
        assert trigger["event"] is None
    if trigger["kind"] == "call":
        assert trigger["called_by"]


@pytest.mark.parametrize("folder", WORKFLOW_FOLDERS, ids=lambda p: p.name)
def test_the_message_a_workflow_builds_is_a_message_the_tests_send(folder):
    """The wrapper hands the agent the same plain message its tests use, so the tested behaviour is what runs."""
    flow = load(folder / "workflow.yaml")
    message = the_message(flow)
    pattern = re.sub(r"\\\{\\\{\s*[a-z_]+\s*\\\}\\\}", r"(.+?)", re.escape(message))
    sent = [(t.get("input") or (t.get("turns") or [""])[0]).strip() for t in load(folder / "tests.yaml")["tests"]]
    assert any(re.fullmatch(pattern, m) for m in sent), f"no test sends a message of the form {message!r}"
    for field in flow["form"]:
        if field["kind"] != "choice":
            continue
        for choice in field["choices"]:
            filled = re.sub(PLACE, lambda m: re.escape(choice) if m.group(1) == field["id"] else "(.+?)",
                            re.sub(r"\\\{\\\{", "{{", re.sub(r"\\\}\\\}", "}}", re.escape(message))))
            assert any(re.fullmatch(filled, message) for message in sent), f"no test sends the choice {choice!r}"


@pytest.mark.parametrize("folder", WORKFLOW_FOLDERS, ids=lambda p: p.name)
def test_a_change_that_waits_for_a_person_is_held_by_a_rule_the_file_names(folder):
    """In this pack the agent holds its own tools. A wrapper has no approval step, so where the agent can make a real
    change the file must say that the platform's approval rule holds it, and a check on a cluster must cover the wait."""
    agent = load(folder / "agent.yaml")
    held = [c["tool"] for c in agent.get("changes", []) if c["waits_for_approval"]]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    if held:
        assert set(held) <= named_operations(agent)
        assert "approval rule" in text and "waiting for the claims handler's approval" in text
    else:
        assert "approval rule" not in text


@pytest.mark.parametrize("folder", WORKFLOW_FOLDERS, ids=lambda p: p.name)
def test_a_workflow_file_keeps_no_record_of_our_own_runs(folder):
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    for phrase in ("# Built on a development cluster on", "has not been built on a cluster", "# What was run:", "# Not done:"):
        assert phrase not in text, f"the file says how far our own build got: {phrase!r}"


CANVAS_FOLDERS = sorted(p.parent for p in AGENTS.glob("*/workflow.canvas.yaml"))
WORKFLOW_STEP_FOLDERS = sorted(p.parent.parent for p in AGENTS.glob("*/workflow/README.md"))
# The workflow agents whose canvas cannot be written from the folder; tools/make_canvases.py names what is missing.
LEFT_OUT = {"investigation-case-file", "treaty-recovery"}


def test_every_workflow_of_fixed_steps_has_a_canvas_but_those_left_out():
    """A workflow agent is built once, as a workflow of fixed steps: its canvas is that workflow, never a wrapper."""
    assert len(WORKFLOW_STEP_FOLDERS) >= 22
    assert {f.name for f in CANVAS_FOLDERS} == {f.name for f in WORKFLOW_STEP_FOLDERS} - LEFT_OUT


@pytest.mark.parametrize("folder", CANVAS_FOLDERS, ids=lambda p: p.name)
def test_a_canvas_file_is_the_workflow_of_fixed_steps(folder):
    """Request, the Code, Tool and model steps of workflow/README.md, Result: no Agent step that calls a chat agent,
    but for a model-led agent, whose Agent steps call its published model agent."""
    flow, canvas = load(folder / "workflow.yaml"), load(folder / "workflow.canvas.yaml")
    assert canvas["type"] == "workflow_dag"
    kinds = [n["kind"] for n in canvas["nodes"]]
    assert kinds[0] == "in" and kinds[-1] == "out" and kinds.count("in") == kinds.count("out") == 1
    if model_led(folder):
        agents = [n for n in canvas["nodes"] if n["kind"] == "agent"]
        assert agents and all(n["config"]["agent_id"] == "PICK-YOUR-PUBLISHED-AGENT" and n["config"]["message"] for n in agents)
    else:
        assert "agent" not in kinds, "a workflow agent is not a wrapper round a chat agent"
    assert "code" in kinds and "tool" in kinds
    request = canvas["nodes"][0]
    assert [i["id"] for i in request["config"]["inputs"]] == [f["id"] for f in flow["form"]]
    assert all(i["type"] == "text" and i["label"] for i in request["config"]["inputs"])
    code_files = {p.read_text(encoding="utf-8") for p in (folder / "workflow").glob("code-step-*.py.txt")}
    agent = load(folder / "agent.yaml")
    for node in canvas["nodes"]:
        if node["kind"] == "code":
            assert node["config"]["code"] in code_files, f"{node['id']} is not a code file of workflow/, as it is"
        if node["kind"] == "tool":
            assert re.fullmatch(r"[a-z_]+ \([a-z ]+ connection\)", node["sub"]), "a Tool step names its tool and connection"
            tool = node["sub"].split()[0]
            assert tool in named_operations(agent) or tool in {s.get("tool") for s in flow["steps"]}
    ids = [n["id"] for n in canvas["nodes"]]
    assert len(ids) == len(set(ids))
    assert [(e["source"], e["target"]) for e in canvas["edges"]] == list(zip(ids, ids[1:]))
    text = (folder / "workflow.canvas.yaml").read_text(encoding="utf-8")
    assert "tools/make_canvases.py" in text, "the canvas is written by the tool, not by hand"
    assert "has not been built on a cluster" not in text and "development cluster" not in text, "a record of our own runs"

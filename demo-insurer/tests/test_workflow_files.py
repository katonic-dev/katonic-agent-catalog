"""Every workflow agent of the insurance pack has a workflow.yaml that wraps it, and that file agrees with its folder.

The file is the plain form of docs/agent-folder-format.md: a trigger, a form, one work step that hands the tested chat
agent a message, and a result. These tests hold each file to its agent.yaml, to the messages its tests.yaml sends and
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


@pytest.mark.parametrize("folder", WORKFLOW_FOLDERS, ids=lambda p: p.name)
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
    work = flow["steps"][0]
    pattern = re.sub(r"\\\{\\\{\s*[a-z_]+\s*\\\}\\\}", r"(.+?)", re.escape(work["message"]))
    sent = [(t.get("input") or (t.get("turns") or [""])[0]).strip() for t in load(folder / "tests.yaml")["tests"]]
    assert any(re.fullmatch(pattern, message) for message in sent), f"no test sends a message of the form {work['message']!r}"
    for field in flow["form"]:
        if field["kind"] != "choice":
            continue
        for choice in field["choices"]:
            filled = re.sub(PLACE, lambda m: re.escape(choice) if m.group(1) == field["id"] else "(.+?)",
                            re.sub(r"\\\{\\\{", "{{", re.sub(r"\\\}\\\}", "}}", re.escape(work["message"]))))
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
def test_a_workflow_file_says_whether_it_was_built_and_what_was_run(folder):
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    built = "# Built on a development cluster on " in text
    assert built or "it has not been built on a cluster yet" in text
    if built:
        assert "# What was run:" in text, "a file that says it was built says what was run"
    else:
        for phrase in ("was started", "was built on", "passed on", "ran on"):
            assert phrase not in text


CANVAS_FOLDERS = [f for f in WORKFLOW_FOLDERS if (f / "workflow.canvas.yaml").is_file()]


def test_most_workflow_agents_have_a_canvas_file():
    assert len(CANVAS_FOLDERS) >= 20


@pytest.mark.parametrize("folder", CANVAS_FOLDERS, ids=lambda p: p.name)
def test_a_canvas_file_is_the_same_workflow_as_the_plain_file(folder):
    """Request, one Agent step, Result: the form's fields on the trigger, the tested message as the task."""
    flow, canvas = load(folder / "workflow.yaml"), load(folder / "workflow.canvas.yaml")
    assert canvas["type"] == "workflow_dag"
    kinds = [n["kind"] for n in canvas["nodes"]]
    assert kinds == ["in", "agent", "out"]
    request, work, done = canvas["nodes"]
    assert [i["id"] for i in request["config"]["inputs"]] == [f["id"] for f in flow["form"]]
    assert all(i["type"] == "text" and i["required"] is True and i["label"] for i in request["config"]["inputs"])
    expected = re.sub(PLACE, lambda m: "$trigger." + m.group(1), flow["steps"][0]["message"])
    assert work["config"]["message"] == expected
    assert work["config"]["agent_type"] == "chat"
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-", str(work["config"]["agent_id"])), "no id of a real cluster"
    assert done["config"] == {"shape": "$%s.text" % work["id"], "sideEffect": "none"}
    assert [(e["source"], e["target"]) for e in canvas["edges"]] == [(request["id"], work["id"]), (work["id"], done["id"])]
    text = (folder / "workflow.canvas.yaml").read_text(encoding="utf-8")
    built = "# Built on a development cluster on " in (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert ("has not been built on a cluster yet" in text) is not built

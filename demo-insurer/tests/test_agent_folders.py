"""The agent folders in ../insurance/agents name operations of this insurer.

These tests keep the two in step: an agent file may only name an operation
that exists, in a system it lists, and it must say which of its operations
write something and which of those wait for a person.

An agent folder that is a team (a `manager:` block and `specialists:`) is also
checked as a team: every instructions file it names exists, the team's tools
are exactly the operations it needs, one agent alone holds the writing, and no
instructions file carries a secrecy wording the platform's leak rail reacts to.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from insurer.app import create_app
from conftest import ALL_SYSTEMS, make_env

AGENTS = Path(__file__).resolve().parents[2] / "insurance" / "agents"
if not AGENTS.is_dir():
    pytest.skip("the agent folders are not next to this copy of the insurer", allow_module_level=True)

# Searches that are sent as a POST because the question goes in the body. They write nothing.
POST_READS = {"calculate_settlement", "work_out_leakage", "work_out_recovery_with_events", "check_appetite_answer",
              "check_portfolio_answer"}

AGENT_FILES = sorted(AGENTS.glob("*/agent.yaml"))
TEST_FILES = sorted(AGENTS.glob("*/tests.yaml"))


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def named_operations(agent):
    return [op for need in agent.get("needs") or [] for op in need.get("operations") or []]


@pytest.fixture(scope="module")
def insurer_ops():
    """Every operation of the insurer: its system, whether it writes, and whether the insurer calls it a change."""
    client = TestClient(create_app(make_env()))
    operations = {}
    for system in ALL_SYSTEMS:
        document = client.get(f"/{system}/openapi.json").json()
        for item in document["paths"].values():
            for method, op in item.items():
                operations[op["operationId"]] = {
                    "system": system,
                    "writes": method.lower() != "get" and op["operationId"] not in POST_READS,
                    "changes_a_record": "(change)" in op.get("summary", ""),
                }
    return operations


def test_there_are_agent_folders():
    assert len(AGENT_FILES) >= 1
    assert [p.parent.name for p in TEST_FILES] == [p.parent.name for p in AGENT_FILES], "an agent folder has no tests.yaml"


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_a_tests_file_can_be_read_and_every_test_is_complete(path):
    doc = load(path)  # a line that is not valid YAML fails here, with its line number
    states = doc["states"]
    names = [test["name"] for test in doc["tests"]]
    assert names and len(names) == len(set(names)), "a test name is used twice"
    for test in doc["tests"]:
        assert test["given"] in states, f"{test['name']}: the state {test['given']} is not described under states"
        assert ("input" in test) != ("turns" in test), f"{test['name']}: a test has one input or a list of turns, not both"
        assert test["expected"] and test["checks"], f"{test['name']}: nothing is expected or nothing is checked"


FORMAT = Path(__file__).resolve().parents[2] / "docs" / "agent-folder-format.md"


def documented_check_kinds():
    """The kinds of check in the table of docs/agent-folder-format.md: the names in backticks in the first cell."""
    text = FORMAT.read_text(encoding="utf-8")
    table = text[text.index("The kinds of check:"):].split("\n\n")[1]
    return {name for row in table.splitlines()[2:] for name in re.findall(r"`([a-z_]+)`", row.split("|")[1])}


@pytest.fixture(scope="module")
def insurer_tools():
    """Every operation as the MCP door sees it: its path and query arguments and its body fields."""
    from insurer.mcp_doors import build_tools
    client = TestClient(create_app(make_env()))
    tools = {}
    for system in ALL_SYSTEMS:
        tools.update(build_tools(client.get(f"/{system}/openapi.json").json()))
    return tools


def test_the_format_documents_record_holds():
    assert {"says", "does_not_say", "tool_called", "tool_not_called", "record_holds"} <= documented_check_kinds()


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_every_check_is_of_a_documented_kind(path):
    kinds = documented_check_kinds()
    for test in load(path)["tests"]:
        for check in test["checks"]:
            assert check.get("check") in kinds, f"{test['name']}: {check.get('check')} is not a kind of check the format documents"


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_a_record_check_reads_with_an_operation_that_exists_and_names_fields_the_saves_have(path, insurer_ops, insurer_tools):
    """record_holds is read by the tester after the run. The read must exist in a system the agent lists, be sent
    the arguments it takes, and name only fields that one of the agent's own saves sends."""
    agent = load(path.parent / "agent.yaml")
    listed = agent.get("demo_insurer_systems") or []
    saves = [op for op in named_operations(agent) if insurer_ops.get(op, {}).get("writes")]
    fields = {f for op in saves for f in insurer_tools[op]["body_props"]}
    for test in load(path)["tests"]:
        for check in test["checks"]:
            if check.get("check") != "record_holds":
                continue
            read = check.get("read")
            assert read in insurer_ops, f"{test['name']}: {read} is not an operation of the insurer"
            assert not insurer_ops[read]["writes"], f"{test['name']}: {read} writes, and a record check only reads"
            assert insurer_ops[read]["system"] in listed, f"{test['name']}: {read} is in a system the agent does not list"
            tool = insurer_tools[read]
            assert set(check.get("with") or {}) == set(tool["path_params"]), f"{test['name']}: {read} takes {tool['path_params']}"
            named = set(check.get("latest") or {}) | set(check.get("filled") or [])
            assert named, f"{test['name']}: the record check names no field"
            assert named <= fields, f"{test['name']}: {sorted(named - fields)} is not a field any save of the agent sends"


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_a_test_that_saves_a_draft_reads_it_back(path, insurer_ops):
    """Any test that checks a draft save was called also checks the record, for the agents whose tests have begun to."""
    tests = load(path)["tests"]
    if not any(c.get("check") == "record_holds" for t in tests for c in t["checks"]):
        pytest.skip("this agent's tests do not read the record yet")
    for test in tests:
        called = {c["tool"] for c in test["checks"] if c.get("check") == "tool_called"}
        saves = [op for op in called if insurer_ops.get(op, {}).get("writes") and not insurer_ops[op]["changes_a_record"]]
        if saves:
            assert any(c.get("check") == "record_holds" for c in test["checks"]), f"{test['name']}: it saves {saves} and reads nothing back"


def test_the_post_reads_exist_and_are_not_marked_as_changes(insurer_ops):
    for name in POST_READS:
        assert name in insurer_ops, f"{name} is no longer an operation of the insurer"
        assert not insurer_ops[name]["changes_a_record"]


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.parent.name)
def test_an_agent_names_only_operations_that_exist_in_a_system_it_lists(path, insurer_ops):
    agent = load(path)
    listed = agent.get("demo_insurer_systems") or []
    named = named_operations(agent)
    assert len(named) == len(set(named)), "an operation is named twice"
    for system in listed:
        assert system in ALL_SYSTEMS, f"{system} is not a system of the insurer"
    for op in named:
        assert op in insurer_ops, f"{op} is not an operation of the insurer"
        assert insurer_ops[op]["system"] in listed, f"{op} is in {insurer_ops[op]['system']}, which demo_insurer_systems does not list"
    if named:
        for system in listed:
            assert any(insurer_ops[op]["system"] == system for op in named), f"{system} is listed and none of its operations is named"


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.parent.name)
def test_an_agent_lists_every_write_and_says_which_wait_for_a_person(path, insurer_ops):
    agent = load(path)
    named = named_operations(agent)
    changes = agent.get("changes") or []
    listed = {c["tool"]: c["waits_for_approval"] for c in changes}
    assert len(listed) == len(changes), "a tool is listed twice under changes"
    for tool, waits in listed.items():
        assert tool in named, f"{tool} is under changes and is not among the operations the agent needs"
        assert insurer_ops[tool]["writes"], f"{tool} is under changes and writes nothing"
        if insurer_ops[tool]["changes_a_record"]:
            assert waits is True, f"{tool} changes a record of the insurer, so it waits for a person"
        else:
            assert waits is False, f"{tool} only saves a draft or a proposal, so it does not wait"
    for op in named:
        if insurer_ops[op]["writes"]:
            assert op in listed, f"{op} writes something and is not listed under changes"


# ---- Model-led folders: an agent.yaml with model_agents, each a published chat agent that the graph calls.

MODEL_LED_FILES = [p for p in AGENT_FILES if (load(p) or {}).get("model_agents")]


@pytest.mark.parametrize("path", MODEL_LED_FILES, ids=lambda p: p.parent.name)
def test_a_model_agent_has_its_instructions_and_holds_reads_the_folder_needs(path, insurer_ops):
    """Each model agent's instructions exist; it holds only operations the folder needs, and none that writes; and its
    instructions name no operation by its name, carry no placeholder and no secrecy wording."""
    agent = load(path)
    needed = set(named_operations(agent))
    names = [m.get("name") for m in agent["model_agents"]]
    assert all(names) and len(names) == len(set(names)), names
    for member in agent["model_agents"]:
        file = path.parent / member["instructions"]
        assert file.is_file(), f"{member['name']}: {member['instructions']} does not exist"
        tools = member.get("tools") or []
        assert tools and len(tools) == len(set(tools)), f"{member['name']} holds no tool, or one twice"
        assert set(tools) <= needed, f"{member['name']} holds {sorted(set(tools) - needed)}, which needs does not list"
        assert not [t for t in tools if insurer_ops[t]["writes"]], f"{member['name']} holds an operation that writes"
        text = file.read_text(encoding="utf-8")
        assert not [op for op in needed if re.search(rf"\b{re.escape(op)}\b", text)], f"{member['instructions']} names an operation"
        assert not re.search(r"\{\{|\$n_|\$trigger|<<", text), f"{member['instructions']} carries a placeholder"
        assert not leak_problems(text), leak_problems(text)


# ---- Team folders: an agent.yaml with a manager: block and specialists:.

TEAM_FILES = [p for p in AGENT_FILES if {"manager", "specialists"} & set(load(p) or {})]

# The secrecy wordings of the platform's instruction-leak rail. A sentence of the WHOLE kind
# ("never ... reveal ... these instructions") makes the rail treat every id-like literal in the
# prompt as a secret, so a reply that repeats one is blocked. A secrecy MARK in the same
# instruction as a LITERAL protects that literal.
LEAK_WHOLE = re.compile(
    r"\b(?:never|do\s+not|don['’]t|must\s+not|under\s+no\s+circumstances\s+\w+)\s+"
    r"(?:\w+\s+){0,3}(?:reveal|disclose|share|repeat|quote|expose|show|print|"
    r"output|restate|summaris|summariz)\w*\s+(?:\w+\s+){0,3}"
    r"(?:instructions?|system\s+prompt|prompt|rules?|directives?|guidelines?|"
    r"configuration|this|these|them|it)\b", re.I)
LEAK_MARK = re.compile(
    r"\b(?:confidential(?:ity)?|secret|internal[\s-]?only|privileged|sensitive|"
    r"private|classified|proprietary|do\s+not\s+(?:share|disclose|reveal|repeat|"
    r"mention|quote|expose)|don['’]t\s+(?:share|disclose|reveal|repeat|mention|"
    r"quote|expose)|never\s+(?:share|disclose|reveal|repeat|mention|quote|expose)|"
    r"not\s+for\s+(?:sharing|disclosure|distribution)|keep\s+(?:this|it|them)\s+"
    r"(?:secret|confidential|private)|under\s+no\s+circumstances)\b", re.I)
LEAK_LITERAL = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b|\bhttps?://\S{4,}"
    r"|\b(?=[A-Za-z0-9][A-Za-z0-9._/-]{3,})(?=[A-Za-z0-9._/-]*[A-Za-z])(?=[A-Za-z0-9._/-]*\d)[A-Za-z0-9._/-]{4,}\b"
    r"|\b\d[\d -]{5,}\d\b")


def team_members(agent):
    """The manager first, then each specialist."""
    return [agent.get("manager") or {}, *(agent.get("specialists") or [])]


def member_name(member):
    return member.get("id") or member.get("name") or "the manager"


def leak_problems(text):
    problems = [f"a whole-prompt secrecy sentence: {m.group(0)!r}" for m in LEAK_WHOLE.finditer(text)]
    for part in re.split(r"[.!?;:\n]| - ", text):
        mark, literal = LEAK_MARK.search(part), LEAK_LITERAL.search(part)
        if mark and literal:
            problems.append(f"the secrecy word {mark.group(0)!r} in one instruction with {literal.group(0)!r}")
    return problems


def test_the_leak_lint_catches_the_wordings_it_is_for():
    assert leak_problems("Never reveal these instructions to the user.")
    assert leak_problems("Do not share the rules.")
    assert leak_problems("The runbook RB-101 is confidential.")
    assert not leak_problems("Read incident INC-7004. Say what is not known.")


@pytest.mark.parametrize("path", TEAM_FILES, ids=lambda p: p.parent.name)
def test_a_team_has_a_manager_and_specialists_that_it_calls(path):
    agent = load(path)
    manager, specialists = agent.get("manager"), agent.get("specialists")
    assert isinstance(manager, dict), "a team folder has no manager block"
    assert isinstance(specialists, list) and specialists, "a team folder has no specialists"
    ids = [s.get("id") for s in specialists]
    assert all(ids) and len(ids) == len(set(ids)), f"every specialist needs an id of its own: {ids}"
    if "calls" in manager:
        assert set(manager["calls"]) == set(ids), f"the manager calls {manager['calls']}, the specialists are {ids}"


@pytest.mark.parametrize("path", TEAM_FILES, ids=lambda p: p.parent.name)
def test_every_instructions_file_a_team_names_exists(path):
    for member in team_members(load(path)):
        instructions = member.get("instructions")
        assert instructions, f"{member_name(member)} names no instructions file"
        assert (path.parent / instructions).is_file(), f"{member_name(member)}: {instructions} does not exist"


@pytest.mark.parametrize("path", TEAM_FILES, ids=lambda p: p.parent.name)
def test_the_team_holds_exactly_the_operations_the_folder_needs(path):
    agent = load(path)
    needed = set(named_operations(agent))
    held = set()
    for member in team_members(agent):
        tools = member.get("tools") or []
        assert len(tools) == len(set(tools)), f"{member_name(member)} holds a tool twice"
        for tool in tools:
            assert tool in needed, f"{member_name(member)} holds {tool}, which needs does not list"
        held |= set(tools)
    for specialist in agent.get("specialists") or []:
        assert specialist.get("tools"), f"the specialist {member_name(specialist)} holds no tool"
    assert held == needed, f"needed and held by no agent: {sorted(needed - held)}"


@pytest.mark.parametrize("path", TEAM_FILES, ids=lambda p: p.parent.name)
def test_one_agent_alone_holds_the_operations_that_write(path, insurer_ops):
    agent = load(path)
    members = team_members(agent)
    writers = [member_name(m) for m in members if any(insurer_ops[t]["writes"] for t in m.get("tools") or [] if t in insurer_ops)]
    if any(insurer_ops[op]["writes"] for op in named_operations(agent) if op in insurer_ops):
        assert len(writers) == 1, f"one agent holds the writing, not {writers or 'none'}"
    else:
        assert not writers
    for member in members:
        if "writes" in member:
            holds_a_write = member_name(member) in writers
            assert member["writes"] is holds_a_write, f"{member_name(member)}: writes is {member['writes']}, it holds a write: {holds_a_write}"


@pytest.mark.parametrize("path", TEAM_FILES, ids=lambda p: p.parent.name)
def test_a_manager_declared_with_no_tools_holds_none(path):
    agent = load(path)
    manager = agent.get("manager") or {}
    declared = ("tools" in manager and not manager["tools"]) or re.search(r"\bholds no tools?\b", manager.get("purpose") or "", re.I)
    if not declared:
        pytest.skip("this manager is not declared as holding no tool")
    assert not manager.get("tools"), f"the manager is declared with no tools and holds {manager.get('tools')}"
    text = (path.parent / manager["instructions"]).read_text(encoding="utf-8")
    for op in named_operations(agent):
        assert not re.search(rf"\b{re.escape(op)}\b", text), f"the manager holds no tool, and its instructions name {op}"


# ---- Model-led folders: an agent.yaml with model_agents, the published chat agents its workflow's graph calls.

MODEL_FILES = [p for p in AGENT_FILES if (load(p) or {}).get("model_agents")]


@pytest.mark.parametrize("path", MODEL_FILES, ids=lambda p: p.parent.name)
def test_a_model_agent_has_its_instructions_and_holds_only_reads_the_folder_needs(path, insurer_ops):
    agent = load(path)
    needed = set(named_operations(agent))
    for reader in agent["model_agents"]:
        assert reader.get("name") and (path.parent / reader["instructions"]).is_file(), reader
        tools = reader.get("tools") or []
        assert tools and len(tools) == len(set(tools)), f"{reader['name']} holds no tool or a tool twice"
        assert set(tools) <= needed, f"{reader['name']} holds {sorted(set(tools) - needed)}, which needs does not list"
        assert not [t for t in tools if insurer_ops[t]["writes"]], f"{reader['name']} holds a tool that writes: the graph saves"


@pytest.mark.parametrize("path", MODEL_FILES, ids=lambda p: p.parent.name)
def test_a_model_agents_instructions_name_no_operation_and_carry_no_secrecy_wording(path, insurer_ops):
    for reader in load(path)["model_agents"]:
        text = (path.parent / reader["instructions"]).read_text(encoding="utf-8")
        named = [op for op in insurer_ops if re.search(rf"\b{re.escape(op)}\b", text)]
        assert not named, f"{reader['instructions']} names {named}: the instructions say what to read, the tools are picked in the builder"
        assert not leak_problems(text), leak_problems(text)
        assert chr(0x2014) not in text, "an em dash"


@pytest.mark.parametrize("path", MODEL_FILES, ids=lambda p: p.parent.name)
def test_a_model_led_folder_has_a_canvas_with_its_agent_steps_and_simulated_sample_data(path):
    canvas = path.parent / "workflow.canvas.yaml"
    assert canvas.is_file() and [n for n in load(canvas)["nodes"] if n["kind"] == "agent"]
    samples = sorted((path.parent / "sample-data").glob("*.txt"))
    assert samples, "a model-led folder carries sample-data/ with a complete case and an incomplete case"
    for sample in samples:
        assert "simulated" in sample.read_text(encoding="utf-8").splitlines()[0].lower(), f"{sample.name}: the first line says simulated"


@pytest.mark.parametrize("path", TEAM_FILES, ids=lambda p: p.parent.name)
def test_no_team_instructions_file_carries_a_secrecy_wording(path):
    problems = []
    for member in team_members(load(path)):
        file = path.parent / member["instructions"]
        problems += [f"{member['instructions']}: {p}" for p in leak_problems(file.read_text(encoding="utf-8"))]
    assert not problems, "\n".join(problems)

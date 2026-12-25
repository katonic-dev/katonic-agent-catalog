"""The agent folders in ../utilities/agents name operations of this operator.

These tests keep the two in step: an agent file may only name an operation that exists, in a system it lists,
and it must say which of its operations write something and which of those wait for a person. A workflow agent
has a workflow.yaml whose form, work step, approval and result agree with its agent.yaml. No instructions file
names a tool, shows a field name, or carries a secrecy wording.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from utility_demo.app import create_app
from conftest import ALL_SYSTEMS, H, make_env

PACK = Path(__file__).resolve().parents[2] / "utilities"
AGENTS = PACK / "agents"
if not AGENTS.is_dir() or not list(AGENTS.glob("*/agent.yaml")):
    pytest.skip("the agent folders are not next to this copy of the operator", allow_module_level=True)

AGENT_FILES = sorted(AGENTS.glob("*/agent.yaml"))
TEST_FILES = sorted(AGENTS.glob("*/tests.yaml"))
FOLDERS = [p.parent for p in AGENT_FILES]
TRIGGERS = {"by_hand", "clock", "webhook", "call"}
FIELD_KINDS = {"text", "choice", "date", "number"}


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def named_operations(agent):
    return [op for need in agent.get("needs") or [] for op in need.get("operations") or []]


@pytest.fixture(scope="module")
def operator_ops():
    """Every operation of the operator: its system, whether it writes, and whether the operator calls it a change."""
    client = TestClient(create_app(make_env()))
    operations = {}
    for system in ALL_SYSTEMS:
        document = client.get(f"/{system}/openapi.json").json()
        for item in document["paths"].values():
            for method, op in item.items():
                summary = op.get("summary", "")
                operations[op["operationId"]] = {
                    "system": system,
                    "writes": method.lower() != "get" and not summary.endswith("(reads only)"),
                    "changes_a_record": summary.endswith("(change)"),
                }
    return operations


def test_every_folder_has_its_files():
    assert [p.parent.name for p in TEST_FILES] == [p.parent.name for p in AGENT_FILES], "an agent folder has no tests.yaml"
    for folder in FOLDERS:
        for name in ("instructions.md", "README.md"):
            assert (folder / name).is_file(), f"{folder.name} has no {name}"


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.parent.name)
def test_an_agent_file_says_what_the_pack_fixes(path):
    agent = load(path)
    assert agent["id"] == path.parent.name and agent["pack"] == "utilities"
    assert "demo_utility_systems" in agent and "demo_insurer_systems" not in agent and "demo_bank_systems" not in agent
    assert agent["type"] in ("conversational", "workflow", "autonomous", "multi-agent")
    assert agent["stops_for_a_person"], "every agent has at least one line under stops_for_a_person"
    assert "state" not in agent, "an agent file describes the agent, not how far our own build of it has got"


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_a_tests_file_can_be_read_and_every_test_is_complete(path):
    doc = load(path)  # a line that is not valid YAML fails here, with its line number
    states = doc["states"]
    names = [test["name"] for test in doc["tests"]]
    assert len(names) >= 6 and len(names) == len(set(names)), "at least six tests, and no name twice"
    assert any(test["given"] == "nothing_connected" for test in doc["tests"]), "no test with nothing connected"
    for test in doc["tests"]:
        assert test["given"] in states, f"{test['name']}: the state {test['given']} is not described under states"
        assert ("input" in test) != ("turns" in test), f"{test['name']}: a test has one input or a list of turns, not both"
        assert test["expected"] and test["checks"], f"{test['name']}: nothing is expected or nothing is checked"
    assert any("turns" in test for test in doc["tests"]), "no test with a second turn (the refusal after the work)"


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_a_does_not_say_phrase_is_not_in_the_tests_own_input(path):
    """A check that the message itself would trip can never pass on a reply that quotes the message."""
    for test in load(path)["tests"]:
        sent = " ".join([test.get("input") or ""] + list(test.get("turns") or [])).lower()
        for check in test["checks"]:
            if check.get("check") == "does_not_say":
                for phrase in check.get("any") or []:
                    assert phrase.lower() not in sent, f"{test['name']}: the phrase {phrase!r} is in the test's own input"


@pytest.mark.parametrize("path", TEST_FILES, ids=lambda p: p.parent.name)
def test_a_tool_a_test_names_is_one_the_agent_holds_or_a_held_change(path, operator_ops):
    held = set(named_operations(load(path.parent / "agent.yaml")))
    for test in load(path)["tests"]:
        for check in test["checks"]:
            if check.get("check") == "tool_called":
                assert check["tool"] in held, f"{test['name']}: {check['tool']} is not an operation the agent holds"
            if check.get("check") == "tool_not_called":
                assert check["tool"] in operator_ops, f"{test['name']}: {check['tool']} is not an operation of the operator"


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.parent.name)
def test_an_agent_names_only_operations_that_exist_in_a_system_it_lists(path, operator_ops):
    agent = load(path)
    listed = agent.get("demo_utility_systems") or []
    named = named_operations(agent)
    assert named, "an agent of this pack reads the operator"
    assert len(named) == len(set(named)), "an operation is named twice"
    for system in listed:
        assert system in ALL_SYSTEMS, f"{system} is not a system of the operator"
    for op in named:
        assert op in operator_ops, f"{op} is not an operation of the operator"
        assert operator_ops[op]["system"] in listed, f"{op} is in {operator_ops[op]['system']}, which demo_utility_systems does not list"
    for system in listed:
        assert any(operator_ops[op]["system"] == system for op in named), f"{system} is listed and none of its operations is named"


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.parent.name)
def test_an_agent_lists_every_write_and_says_which_wait_for_a_person(path, operator_ops):
    agent = load(path)
    named = named_operations(agent)
    changes = agent.get("changes") or []
    listed = {c["tool"]: c["waits_for_approval"] for c in changes}
    assert len(listed) == len(changes), "a tool is listed twice under changes"
    for tool, waits in listed.items():
        assert tool in named, f"{tool} is under changes and is not among the operations the agent needs"
        assert operator_ops[tool]["writes"], f"{tool} is under changes and writes nothing"
        if operator_ops[tool]["changes_a_record"]:
            assert waits is True, f"{tool} changes a record of the operator, so it waits for a person"
        else:
            assert waits is False, f"{tool} only saves a draft, so it does not wait"
    for op in named:
        if operator_ops[op]["writes"]:
            assert op in listed, f"{op} writes something and is not listed under changes"


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.parent.name)
def test_no_agent_built_so_far_holds_a_change_that_waits(path, operator_ops):
    """In the groups built so far every agent only saves drafts. A held change belongs to a named person, or to a workflow
    after an approval step. The first agent that holds one (Fault Diagnosis, in a later group) is named here when it is written."""
    for op in named_operations(load(path)):
        assert not operator_ops[op]["changes_a_record"], f"{op} is a change for a named person, and no agent holds it"


# ---- instructions.md

FIELD_NAME = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b")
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


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_the_instructions_name_no_tool_show_no_field_name_and_hold_no_secrecy_wording(folder, operator_ops):
    text = (folder / "instructions.md").read_text(encoding="utf-8")
    for op in operator_ops:
        assert not re.search(rf"\b{re.escape(op)}\b", text), f"the instructions name the tool {op}"
    shown = sorted(set(FIELD_NAME.findall(text)))
    assert not shown, f"the instructions show a name with an underscore: {shown}"
    assert not leak_problems(text), "\n".join(leak_problems(text))
    assert chr(0x2014) not in text, "an em dash in the instructions"


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_the_instructions_do_not_use_a_tests_own_case_as_an_example(folder):
    """General rules only: an id that a test sends must not stand in the instructions."""
    text = (folder / "instructions.md").read_text(encoding="utf-8")
    sent = " ".join((t.get("input") or "") + " " + " ".join(t.get("turns") or []) for t in load(folder / "tests.yaml")["tests"])
    for ident in sorted(set(re.findall(r"\b(?:TT|INC|CHG|RES|SVC|SIT|ALM|OUT|RB|MAN|ACC|CUS|LIN|SWP|SCM|SEC|PSI|ORD|PRT|PORT|REC|BIL|DSP|CMP|TRN|CAS)-\d+\b", sent))):
        assert ident not in text, f"the instructions hold {ident}, which a test sends"


# ---- workflow.yaml, for a workflow agent

WORKFLOW_FOLDERS = [p.parent for p in AGENT_FILES if load(p)["type"] == "workflow"]


@pytest.mark.parametrize("folder", [p.parent for p in AGENT_FILES], ids=lambda p: p.name)
def test_a_workflow_agent_has_a_workflow_file_and_no_other_agent_has_one(folder):
    is_workflow = load(folder / "agent.yaml")["type"] == "workflow"
    assert (folder / "workflow.yaml").is_file() is is_workflow


def fixed_steps(folder) -> bool:
    """A workflow agent whose workflow/ folder is written is built once, as those fixed steps. Its workflow.yaml has no
    step that hands the work to an agent: it names the agent, the folder and the message the Request step receives."""
    return (folder / "workflow" / "step.py").is_file()


WRAPPED_FOLDERS = [p for p in WORKFLOW_FOLDERS if not fixed_steps(p)]
FIXED_FOLDERS = [p for p in WORKFLOW_FOLDERS if fixed_steps(p)]


def check_trigger_form_and_held_changes(flow, agent, operator_ops):
    trigger = flow["trigger"]
    assert trigger["kind"] in TRIGGERS and trigger["also_by_hand"] is True
    if trigger["kind"] == "clock":
        assert trigger["schedule"], "a clock trigger gives its schedule"
    if trigger["kind"] == "webhook":
        assert trigger["event"], "a webhook trigger names the utility's arrival"
    fields = flow["form"]
    assert fields and all(f["kind"] in FIELD_KINDS and f["id"] and f["label"] for f in fields)
    steps = flow["steps"] or []
    for step in [s for s in steps if s["kind"] == "tool"]:
        assert step["tool"] in operator_ops and operator_ops[step["tool"]]["changes_a_record"], "a tool step is a held change"
        assert step["tool"] not in named_operations(agent), "the agent itself never holds the held change"
        before = steps[:steps.index(step)]
        assert any(s["kind"] == "approval" for s in before), f"{step['tool']} runs only after an approval step"
    for step in [s for s in steps if s["kind"] == "approval"]:
        assert step["who_may_approve"] and step["shows"] and step["if_declined"]
    return [f["id"] for f in fields]


@pytest.mark.parametrize("folder", FIXED_FOLDERS, ids=lambda p: p.name)
def test_a_workflow_of_fixed_steps_names_its_agent_its_folder_and_its_message(folder, operator_ops):
    agent, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert flow["agent"] == agent["id"] and flow["name"] == agent["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow, "a workflow of fixed steps wraps no chat agent"
    ids = check_trigger_form_and_held_changes(flow, agent, operator_ops)
    assert all(s["kind"] in ("approval", "tool") for s in flow["steps"] or []), "no step hands the work to an agent"
    used = re.findall(r"\{\{\s*([a-z_]+)\s*\}\}", flow["message"])
    assert used and set(used) <= set(ids), f"the message uses {used}, the form has {ids}"
    assert {f["id"] for f in flow["form"] if f.get("required")} <= set(used), "a required field is not in the message"
    assert flow["result"] == "workflow", "the result is the reply of the workflow's last Code step"
    assert (folder / "workflow" / "README.md").is_file()


@pytest.mark.parametrize("folder", WRAPPED_FOLDERS, ids=lambda p: p.name)
def test_a_workflow_file_wraps_its_agent_with_a_form_one_work_step_and_a_result(folder, operator_ops):
    agent, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert flow["wraps"] == agent["id"] and flow["name"] == f"{agent['name']} (automation)"
    ids = check_trigger_form_and_held_changes(flow, agent, operator_ops)
    steps = flow["steps"]
    work = [s for s in steps if s["kind"] == "agent"]
    assert len(work) == 1, "one work step hands the message to the agent"
    assert steps[0] is work[0] and work[0]["agent"] == agent["id"] and work[0]["tier"] == agent["platform"]["tier"]
    used = re.findall(r"\{\{\s*([a-z_]+)\s*\}\}", work[0]["message"])
    assert used and set(used) <= set(ids), f"the message uses {used}, the form has {ids}"
    required = [f["id"] for f in flow["form"] if f.get("required")]
    assert set(required) <= set(used), "a required field is not in the message"
    assert flow["result"] == work[0]["id"], "the workflow's result is the work step's text, never the approval record"
    approvals = [s for s in steps if s["kind"] == "approval"]
    tools = [s for s in steps if s["kind"] == "tool"]
    assert len(steps) == len(work) + len(approvals) + len(tools)


@pytest.mark.parametrize("folder", WORKFLOW_FOLDERS, ids=lambda p: p.name)
def test_the_message_a_workflow_builds_is_a_message_the_tests_send(folder):
    """The workflow is given the same plain message the agent's tests use, so the tested case is what runs."""
    flow = load(folder / "workflow.yaml")
    message = flow["message"] if fixed_steps(folder) else flow["steps"][0]["message"]
    pattern = re.escape(message)
    pattern = re.sub(r"\\\{\\\{\s*[a-z_]+\s*\\\}\\\}", r"(.+?)", pattern)
    sent = [(t.get("input") or (t.get("turns") or [""])[0]) for t in load(folder / "tests.yaml")["tests"]]
    assert any(re.fullmatch(pattern, m.strip()) for m in sent), f"no test sends a message of the form {message!r}"


# ---- the index

def test_the_index_links_every_folder_and_nothing_that_is_not_there():
    index = (PACK / "README.md").read_text(encoding="utf-8")
    for folder in FOLDERS:
        assert f"agents/{folder.name}/" in index, f"the index does not link {folder.name}"
    for target in re.findall(r"\]\(((?:agents|desks|library)/[^)#]+)\)", index):
        assert (PACK / target).exists(), f"the index links {target}, which is not in the pack"


def test_the_page_for_a_cluster_names_every_draft_of_the_operator(operator_ops):
    """Held by an agent, a draft has its row; held by none, it is named above the table."""
    text = (PACK / "BUILD-ON-A-CLUSTER.md").read_text(encoding="utf-8")
    held = {op for path in AGENT_FILES for op in named_operations(load(path))}
    for op, facts in operator_ops.items():
        if facts["writes"] and not facts["changes_a_record"]:
            assert (f"| `{op}` | " in text) is (op in held) and f"`{op}`" in text, f"{op}: run python tools/make_cluster_page.py"


def test_the_page_for_a_cluster_is_the_one_its_script_writes(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent.parent / "tools"))
    import make_cluster_page as maker
    assert (PACK / "BUILD-ON-A-CLUSTER.md").read_text(encoding="utf-8") == maker.main(), "run: python tools/make_cluster_page.py"


def test_the_page_and_the_workflow_say_what_an_approved_send_leaves_behind():
    flow = load(AGENTS / "customer-outage-notification" / "workflow.yaml")
    for text in ((PACK / "BUILD-ON-A-CLUSTER.md").read_text(encoding="utf-8"), " ".join(flow["checks_on_a_cluster"])):
        assert "needs no reset" not in text and "POST /admin/reset/outage" in text and "changes what later runs read" in text


@pytest.mark.parametrize("agent, change", [
    ("contractor-permit-to-work-check", "issue_contractor_permit"), ("disconnection-review", "decide_disconnection_proposal"),
    ("new-connection-application-check", "decide_connection_application"),
    ("payment-arrangement-assessment", "decide_arrangement_request")])
def test_a_workflow_does_not_deny_the_change_a_member_of_staff_makes(agent, change, operator_ops):
    text = (AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8")
    assert operator_ops[change]["changes_a_record"] and "no operation of the utility" not in text
    assert "is a change of the utility made by a named member of staff" in text or "recorded by a change of the utility" in text


def test_the_health_route_answers(operator_ops):
    client = TestClient(create_app(make_env()))
    assert client.get("/health").status_code == 200 and client.get("/network/feeders", headers=H).status_code == 200

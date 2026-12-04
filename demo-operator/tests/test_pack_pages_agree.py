"""The pages of the telecom pack say the same thing about each agent as the agent's own files.

An agent is described in four places: its agent.yaml, its workflow.yaml, its README and the pack's index. These tests
keep them in step: the area, the type and form, the builder, what starts it and the desk it is met through. The page
that says how to build the pack on a cluster is written from the folders by a tool, and must be what the tool writes.
"""
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT.parent / "telecom"
AGENTS = PACK / "agents"
if not AGENTS.is_dir() or not list(AGENTS.glob("*/agent.yaml")):
    pytest.skip("the agent folders are not next to this copy of the operator", allow_module_level=True)

sys.path.insert(0, str(ROOT / "tools"))
import make_cluster_page as cluster_page  # noqa: E402

FOLDERS = sorted(p.parent for p in AGENTS.glob("*/agent.yaml"))
TYPES = {"conversational": "Conversational", "workflow": "Workflow", "multi-agent": "Multi-agent", "autonomous": "Autonomous"}
FORMS = {"api": "API"}
BUILDER = {"conversational": "chat", "autonomous": "chat", "workflow": "workflow", "multi-agent": "team"}
FORM_OF_A_TRIGGER = {"webhook": "event-triggered", "clock": "scheduled", "call": "api"}


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def type_and_form(agent):
    kind = TYPES[agent["type"]]
    return kind if agent["form"] == agent["type"] else f"{kind}, {FORMS.get(agent['form'], agent['form'])}"


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def index_rows():
    """The index's table of agents: for each folder, the area heading it stands under and the cells of its row."""
    rows, area = {}, None
    for line in (PACK / "README.md").read_text(encoding="utf-8").splitlines():
        heading = re.fullmatch(r"\| \*\*(.+?)\*\* \|(?: \|)+", line.strip())
        link = re.match(r"\| \[[^\]]+\]\(agents/([a-z0-9-]+)/\) \|", line)
        if heading:
            area = heading.group(1)
        elif link and len(cells(line)) == 4:
            rows[link.group(1)] = {"area": area, "type_and_form": cells(line)[2], "meets": cells(line)[3]}
    return rows


def desks():
    """Each desk folder by the name its README gives it."""
    return {p.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip(): p.parent.name
            for p in sorted((PACK / "desks").glob("*/README.md"))}


def readme_row(folder, label):
    for line in (folder / "README.md").read_text(encoding="utf-8").splitlines():
        if line.startswith(f"| {label} |"):
            return cells(line)[1]
    raise AssertionError(f"{folder.name}: the README has no row {label!r}")


def test_the_index_has_one_row_for_each_folder():
    assert sorted(index_rows()) == [f.name for f in FOLDERS]


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_the_index_and_the_readme_give_the_area_type_and_form_of_the_agent_file(folder):
    agent, row = load(folder / "agent.yaml"), index_rows()[folder.name]
    assert row["area"] == agent["area"], "the index lists the agent under another area than its agent.yaml gives"
    assert row["type_and_form"] == type_and_form(agent), "the index gives another type and form than agent.yaml"
    assert readme_row(folder, "Type and form").startswith(type_and_form(agent)), "the README gives another type and form"


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_the_builder_is_the_one_the_type_is_built_in(folder):
    agent = load(folder / "agent.yaml")
    assert agent["platform"]["kind"] == BUILDER[agent["type"]]


@pytest.mark.parametrize("folder", [f for f in FOLDERS if (f / "workflow.yaml").is_file()], ids=lambda p: p.name)
def test_the_form_of_a_workflow_agent_is_what_starts_its_workflow(folder):
    agent, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert agent["form"] == FORM_OF_A_TRIGGER[flow["trigger"]["kind"]], \
        f"agent.yaml says {agent['form']} and the workflow is started by a {flow['trigger']['kind']}"


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda p: p.name)
def test_an_agent_is_met_through_a_desk_of_the_pack_or_through_none(folder):
    agent, row, names = load(folder / "agent.yaml"), index_rows()[folder.name], desks()
    desk = agent.get("application")
    if agent["meets_people_through"] == "application":
        assert desk in names, f"{desk!r} is not a desk of the pack: {sorted(names)}"
        assert row["meets"].startswith(desk), f"the index does not say the agent is met through the {desk}"
        assert desk in readme_row(folder, "How people meet it"), f"the README does not name the {desk}"
    else:
        assert desk is None, "an agent that is not met through an application names no desk"
        assert not any(name in row["meets"] for name in names), "the index names a desk for an agent that has none"


def test_the_table_of_desks_names_the_agents_behind_each_desk():
    index = (PACK / "README.md").read_text(encoding="utf-8")
    agents = [load(f / "agent.yaml") for f in FOLDERS]
    for name, folder in desks().items():
        line = next((l for l in index.splitlines() if l.startswith(f"| [{name}](desks/{folder}/)")), None)
        assert line, f"the index's table of desks has no row for the {name}"
        behind = sorted(a["name"] for a in agents if a.get("application") == name)
        assert sorted(c.strip() for c in cells(line)[1].split(",")) == behind, f"the {name}: the index names other agents"


def test_the_operator_is_called_simulated_everywhere():
    old = "invented " + "operator"
    found = []
    for top in (PACK, ROOT):
        for path in top.rglob("*"):
            if path.suffix in (".md", ".yaml", ".py", ".json", ".txt") and "__pycache__" not in path.parts:
                if old in path.read_text(encoding="utf-8", errors="ignore").lower():
                    found.append(str(path.relative_to(ROOT.parent)))
    assert not found, f"these files still use the old wording: {found[:10]}"


def test_the_cluster_page_is_what_the_tool_writes_from_the_folders():
    assert cluster_page.OUT.read_text(encoding="utf-8") == cluster_page.page(), \
        "telecom/BUILD-ON-A-CLUSTER.md is not what tools/make_cluster_page.py writes: run the tool"

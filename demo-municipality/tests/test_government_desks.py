"""The three case desks of the government pack agree with this authority and with the agents they send cases to.

Each folder ../government/desks/<desk>/ holds desk.config.json (the settings of the case desk engine), cases.json (the
demo cases) and demo-replies.json (the canned reply of the engine's stand-in platform for each demo case). These tests
hold them to the authority at its date 2026-11-30 and to the agent folders:

- the three files of each desk parse;
- every demo case names a record this authority holds, and a case written to show a record that is not held names one
  it does not hold;
- every demo case has one canned reply and every canned reply has a case;
- every mark a canned reply uses is a mark of the desk's settings, its proposal is one a decision of its kind offers,
  and a card it writes is one the settings name;
- for each agent whose desk kind is written for its workflow, each case ends with the message the agent's
  workflow.yaml builds, and the workflow's own first step finds the case's id or month, and no other, in what the desk
  sends: the kind's instruction and the case's fields, as the engine puts them together;
- for each other agent, also a workflow, the case holds the message its workflow.yaml builds and the workflow's first
  step finds the case's id in what the desk sends.

The engine reads a table by its header row: the mark sits in the column named "Mark", or in the sixth column.
No model runs here. The module is skipped when the desk folders are not next to this copy of the authority.
"""
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import H

GOVERNMENT = Path(__file__).resolve().parents[2] / "government"
DESKS = GOVERNMENT / "desks"
AGENTS = GOVERNMENT / "agents"
if not (DESKS / "citizen-service").is_dir():
    pytest.skip("the government desk folders are not next to this copy of the authority", allow_module_level=True)

NAMES = ("citizen-service", "licensing", "grants-procurement")
FILES = ("desk.config.json", "cases.json", "demo-replies.json")

# The kind of work, the agent it goes to and where this authority holds the record a case names.
KINDS = {
    "Inbound message": ("citizen-case-triage", "/cases/inbound-messages/{}"),
    "Reply to a resident": ("citizen-correspondence-reply", "/cases/requests/{}"),
    "Assistance application": ("benefit-eligibility-assessment", "/benefits/applications/{}"),
    "Licence application": ("business-licence-application-check", "/licensing/licence-applications/{}/file"),
    "Building permit": ("building-permit-review", "/licensing/building-permit-applications/{}"),
    "Inspection report": ("inspection-report-review", "/licensing/inspection-reports/{}"),
    "Renewal list": ("licence-renewal-and-lapse-check", "/licensing/licences/{}"),
    "Grant application": ("grant-application-screening", "/grants/applications/{}"),
    "Tender evaluation": ("tender-evaluation-support", "/procurement/tenders/{}"),
    "Supplier check": ("supplier-due-diligence", "/registry/businesses/{}"),
    "Information request": ("information-request-review", "/cases/information-requests/{}/as-received"),
}
# The agents rebuilt as model-led workflows, and the function of each workflow's step.py that finds the id.
WORKFLOWS = {
    "citizen-case-triage": "find_message_id",
    "citizen-correspondence-reply": "find_request_id",
    "benefit-eligibility-assessment": "find_application_id",
    "business-licence-application-check": "find_application_id",
    "grant-application-screening": "find_application_id",
    "information-request-review": "find_request_id",
    "licence-renewal-and-lapse-check": "find_month",
}
MONTH = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|November|December) \d{4}$")
STAND_IN = "This reply comes from the stand-in"


def load(desk: str, name: str) -> dict:
    return json.loads((DESKS / desk / name).read_text(encoding="utf-8"))


def every_case():
    for desk in NAMES:
        for case in load(desk, "cases.json")["cases"]:
            yield pytest.param(desk, case, id="%s %s" % (desk, case["reference"]))


CASES = list(every_case())


def reply_of(desk: str, case: dict) -> str:
    replies = load(desk, "demo-replies.json")["replies"]
    keys = [k for k in replies if case["title"].startswith(k)]
    assert len(keys) == 1, (case["title"], keys)
    return replies[keys[0]]


def is_not_held(reply: str) -> bool:
    """A reply that is only the system's words that it holds no such record."""
    return "|" not in reply and "Proposal:" not in reply and " holds no " in reply


def table_marks(reply: str) -> list:
    """The mark of each row, read as the engine reads it: by the column the header names Mark, else the sixth."""
    marks, at = [], 5
    for line in reply.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells[0] == "#":
            named = [i for i, c in enumerate(cells) if c.lower() == "mark"]
            at = named[0] if named else 5
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        marks.append(cells[at] if at < len(cells) else "")
    return marks


def kind_settings(config: dict, kind: str) -> dict:
    return config["routing"]["kinds"][kind]


def sent_by_desk(config: dict, case: dict) -> str:
    """What the desk sends the agent for a first draft: the kind's instruction, then every field of the case the desk
    holds, by its label, and the case's text last (katonic-case-desk, lib/cases.js, draftPrompt and caseText)."""
    lines = [kind_settings(config, case["kind"])["instruction"], "", "THE CASE"]
    for field in config["intake"]["fields"]:
        if field["key"] != "text" and (field.get("required") or case.get(field["key"])):
            lines.append("%s: %s" % (field["label"], case.get(field["key"], "")))
    lines += ["", "%s:" % [f for f in config["intake"]["fields"] if f["key"] == "text"][0]["label"], case["text"]]
    return "\n".join(lines)


@pytest.fixture(scope="module")
def authority():
    from fastapi.testclient import TestClient
    from municipality_demo.app import create_app
    from conftest import make_env
    return TestClient(create_app(make_env()))


@pytest.fixture(scope="module")
def steps():
    from test_workflow_steps import step
    return {agent: step(agent) for agent in WORKFLOWS if (AGENTS / agent / "workflow" / "step.py").is_file()}


@pytest.mark.parametrize("desk", NAMES)
@pytest.mark.parametrize("name", FILES)
def test_the_three_files_of_each_desk_parse(desk, name):
    data = load(desk, name)
    assert isinstance(data, dict) and data


@pytest.mark.parametrize("desk", NAMES)
def test_every_kind_of_case_is_a_kind_the_settings_route(desk):
    config, cases = load(desk, "desk.config.json"), load(desk, "cases.json")["cases"]
    kinds = config["routing"]["kinds"]
    options = [f for f in config["intake"]["fields"] if f["key"] == config["routing"]["field"]][0]["options"]
    assert list(kinds) == options
    assert {c["kind"] for c in cases} == set(kinds)
    assert set(kinds) <= set(KINDS)


@pytest.mark.parametrize("desk, case", CASES)
def test_every_case_names_a_record_the_authority_holds_or_shows_one_it_does_not(authority, desk, case):
    reference = case["reference"]
    if MONTH.match(reference):
        assert case["kind"] == "Renewal list"
        listing = authority.get("/licensing/licence-renewals", params={"month": reference}, headers=H)
        assert listing.status_code == 200 and listing.json()["items"], (reference, listing.text)
        return
    path = KINDS[case["kind"]][1].format(reference)
    code = authority.get(path, headers=H).status_code
    if is_not_held(reply_of(desk, case)):
        assert code == 404, (reference, code)
        assert reference in reply_of(desk, case)
    else:
        assert code == 200, (reference, code)


@pytest.mark.parametrize("desk", NAMES)
def test_every_case_has_one_canned_reply_and_every_reply_a_case(desk):
    cases, replies = load(desk, "cases.json")["cases"], load(desk, "demo-replies.json")["replies"]
    for case in cases:
        reply_of(desk, case)
    for key in replies:
        assert any(c["title"].startswith(key) for c in cases), key
    assert len(replies) == len(cases)


@pytest.mark.parametrize("desk, case", CASES)
def test_every_mark_proposal_and_card_of_a_canned_reply_is_in_the_settings(desk, case):
    config, reply = load(desk, "desk.config.json"), reply_of(desk, case)
    if is_not_held(reply):
        return
    marks = sorted(config["draft"]["marks"], key=len, reverse=True)
    kind = kind_settings(config, case["kind"])
    assert set(kind.get("marks", [])) <= set(marks)
    used = table_marks(reply)
    assert used, "the reply has no table"
    for cell in used:
        assert any(cell.lower().startswith(m) for m in marks), cell
    last = reply.rstrip().splitlines()[-1]
    assert last.startswith("Proposal: "), last
    proposal = last[len("Proposal: "):]
    offered = [d for d in config["decisions"] if d["id"] in kind["decisions"]]
    assert any(proposal.startswith(p) for d in offered for p in d.get("proposalPrefix", [])), proposal
    headings = {s["heading"] for s in config["draft"]["sections"] if isinstance(s, dict)}
    for line in reply.splitlines():
        if line.startswith("Questions for the") or line == "The reply":
            assert line in headings, line


@pytest.mark.parametrize("desk, case", [c for c in CASES if KINDS[c.values[1]["kind"]][0] in WORKFLOWS])
def test_a_case_of_a_rebuilt_agent_ends_with_the_message_its_workflow_builds(steps, desk, case):
    agent = KINDS[case["kind"]][0]
    built = yaml.safe_load((AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8"))
    form = built["form"]
    assert len(form) == 1, agent
    message = built["message"].replace("{{%s}}" % form[0]["id"], case["reference"])
    assert case["text"].rstrip().splitlines()[-1] == message
    reply = reply_of(desk, case)
    assert is_not_held(reply) or STAND_IN in reply
    if agent in steps:
        sent = sent_by_desk(load(desk, "desk.config.json"), case)
        assert getattr(steps[agent], WORKFLOWS[agent])(sent) == case["reference"]



# The kinds whose cases and settings were written before their agents became workflows: their cases carry the message
# the workflow builds on a line of the request, not on the last line. The function of each workflow's step.py that reads
# the message.
EARLIER = {
    "building-permit-review": "find_application_id",
    "inspection-report-review": "find_report_id",
    "tender-evaluation-support": "find_tender_id",
    "supplier-due-diligence": "find_case",
}


@pytest.mark.parametrize("desk, case", [c for c in CASES if KINDS[c.values[1]["kind"]][0] in EARLIER])
def test_a_case_of_an_earlier_agent_holds_the_message_its_workflow_builds_and_reads(desk, case):
    from test_workflow_steps import step
    agent = KINDS[case["kind"]][0]
    built = yaml.safe_load((AGENTS / agent / "workflow.yaml").read_text(encoding="utf-8"))
    pattern = "^" + re.sub(r"\\\{\\\{[a-z_]+\\\}\\\}", "(.+?)", re.escape(built["message"])) + "$"
    lines = [m for m in (re.match(pattern, line) for line in case["text"].splitlines()) if m]
    assert any(case["reference"] in m.groups() for m in lines), built["message"]
    try:
        found = getattr(step(agent), EARLIER[agent])(sent_by_desk(load(desk, "desk.config.json"), case))
    except SystemExit as stop:
        pytest.fail(str(stop))
    assert case["reference"] in (found.values() if isinstance(found, dict) else [found])

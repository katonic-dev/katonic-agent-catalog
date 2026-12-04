"""The workflow forms of the leads and accounts desk, held to this company's sales system.

Inbound Lead Check, Lead Routing, Duplicate Record Check and Partner Deal Registration Check each hold a folder
../sales/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. These tests load each step.py by
its path, read its inputs from this service at company date 2026-11-30 through the same operations the workflow's Tool
steps call, and hold the step to three things: a right read leads to the draft and the reply SCENARIOS.md gives, a read
that does not hang together is refused before anything is saved, and the text of each Code step is the text of step.py.

None of the four forms has a model step: the system's read gives every finding, so no model runs here and nothing plays
a model's part. A wrong answer here is a wrong read of the system, made by changing a copy of a real read: some are
refused, and one that hangs together passes, which is the limit of the form.

The last section holds each workflow.yaml of the four folders to its folder, in the newer form (the agent, built_from
workflow/ and the message), with the arrival the company really raises and no approval.

The module is skipped when the agent folders are not next to this copy of the company.
"""
import ast
import contextlib
import copy
import importlib.util
import io
import json
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_demo import events
from company_demo.app import create_app
from conftest import H, make_env

AGENTS = Path(__file__).resolve().parents[2] / "sales" / "agents"
GROUP = ["inbound-lead-check", "lead-routing", "duplicate-record-check", "partner-deal-registration-check"]
FORMS = [a for a in GROUP if (AGENTS / a / "workflow" / "step.py").is_file()]
if not FORMS:
    pytest.skip("the leads and accounts desk workflow folders are not next to this copy of the company", allow_module_level=True)

SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/sales"


# ---------------------------------------------------------------- helpers

@pytest.fixture()
def client():
    return TestClient(create_app(make_env()))


def workflow(agent: str) -> Path:
    return AGENTS / agent / "workflow"


def step(agent: str):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("workflow_step_" + agent.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_steps(agent: str) -> list:
    return sorted(workflow(agent).glob("code-step-*.py.txt"))


def get(client, path: str, status: int = 200) -> dict:
    answer = client.get(P + path, headers=H)
    assert answer.status_code == status, answer.text
    return answer.json()


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in: the message as bare text, a step's output as a Python value
    (or, with as_json, as JSON), and a .result as bare text."""
    def value(found):
        given = values[found.group(1) or found.group(2)]
        if found.group(3):
            return str(given)
        return json.dumps(given) if as_json else repr(given)

    out = PLACEHOLDER.sub(value, text.replace("$trigger.message", message))
    assert "$n_" not in out and "{{n_" not in out and "$trigger" not in out
    return out


def run(source: str) -> str:
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(source, "<code step>", "exec"), {"__name__": "code_step"})
    return printed.getvalue()


def definitions(source: str) -> dict:
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            found[node.targets[0].id] = ast.dump(node.value)
    return found


def stops(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def meets_the_agents_own_checks(agent: str, ask: str, reply: str) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    tests = load(AGENTS / agent / "tests.yaml")["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in reply.lower()], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def scenario_row(case: str, proposal: str) -> str:
    rows = [line for line in SCENARIOS.splitlines() if line.startswith("| %s |" % case) and "`%s`" % proposal in line]
    assert len(rows) == 1, case
    return rows[0]


# ---------------------------------------------------------------- the four forms, what each reads and saves

KINDS = {
    "inbound-lead-check": {
        "ask": lambda c: "Check inbound lead %s." % c, "find": "find_lead_id", "param": "lead_id", "name": "check",
        "get": "/leads/%s/check", "save": "/leads/%s/checks",
        "steps": ["code-step-1-find-the-lead.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_inbound_lead_check", "save_inbound_lead_check"), "find_step": "find_the_lead",
        "cases": {"LD-1401": "for the sales development lead, ready for an account executive",
                  "LD-1402": "back to marketing, a requirement not met",
                  "LD-1403": "for the sales development lead, a control point first",
                  "LD-1404": "for the sales development lead, the records disagree",
                  "LD-1405": "for the sales development lead, the rules do not cover it",
                  "LD-1406": "for the sales development lead, to nurture"},
        "not_held": "LD-1499", "prefix": "LD-", "digits": ("1401", "1402"), "event": "inbound-lead",
        "arrivals": ["for the sales development lead, ready for an account executive", "for the sales development lead, to nurture"]},
    "lead-routing": {
        "ask": lambda c: "Route lead %s." % c, "find": "find_lead_id", "param": "lead_id", "name": "check",
        "get": "/leads/%s/routing", "save": "/leads/%s/routings",
        "steps": ["code-step-1-find-the-lead.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_lead_routing", "save_lead_routing"), "find_step": "find_the_lead",
        "cases": {"LD-1411": "for the sales operations manager, route to the owner proposed",
                  "LD-1412": "for the sales operations manager, no owner has room",
                  "LD-1413": "for the sales operations manager, a control point first",
                  "LD-1414": "for the sales operations manager, the records disagree",
                  "LD-1415": "for the sales operations manager, the rules do not cover it"},
        "not_held": "LD-1499", "prefix": "LD-", "digits": ("1411", "1412"), "event": "lead-qualified",
        "arrivals": ["for the sales operations manager, route to the owner proposed",
                     "for the sales operations manager, no owner has room"]},
    "duplicate-record-check": {
        "ask": lambda c: "Check account %s for duplicates." % c, "find": "find_account_id", "param": "account_id",
        "name": "record_or_check", "get": "/accounts/%s/check", "save": "/accounts/%s/checks",
        "steps": ["code-step-1-find-the-account.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_duplicate_check", "save_duplicate_check"), "find_step": "find_the_account",
        "cases": {"ACC-1201": "for the sales operations manager, merge as proposed",
                  "ACC-1202": "for the sales operations manager, no duplicate found",
                  "ACC-1203": "for the sales operations manager, possible duplicates to look at",
                  "ACC-1204": "for the sales operations manager, a control point first",
                  "ACC-1205": "for the sales operations manager, the records disagree",
                  "ACC-1206": "for the sales operations manager, the rules do not cover it"},
        "not_held": "ACC-1299", "prefix": "ACC-", "digits": ("1201", "1202"), "event": "account-created",
        "arrivals": ["for the sales operations manager, no duplicate found", "for the sales operations manager, merge as proposed"]},
    "partner-deal-registration-check": {
        "ask": lambda c: "Check deal registration %s." % c, "find": "find_registration_id", "param": "registration_id",
        "name": "check", "get": "/deal-registrations/%s/check", "save": "/deal-registrations/%s/checks",
        "steps": ["code-step-1-find-the-registration.py.txt", "code-step-2-check-the-read.py.txt",
                  "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_deal_registration_check", "save_deal_registration_check"), "find_step": "find_the_registration",
        "cases": {"DR-2201": "for the partner manager, ready to approve",
                  "DR-2202": "back to the partner, a requirement not met",
                  "DR-2203": "for the partner manager, a control point first",
                  "DR-2204": "for the partner manager, the records disagree",
                  "DR-2205": "for the partner manager, the rules do not cover it"},
        "not_held": "DR-2299", "prefix": "DR-", "digits": ("2201", "2202"), "event": "deal-registration",
        "arrivals": ["for the partner manager, ready to approve", "back to the partner, a requirement not met"]},
}
RIGHT = [(agent, case) for agent in FORMS for case in KINDS[agent]["cases"]]


def read_case(client, agent, case, status=200):
    return get(client, KINDS[agent]["get"] % case, status)


def saved_listing(client, agent, case) -> list:
    """Every version saved on the case, oldest first."""
    return get(client, KINDS[agent]["save"] % case)["items"]


def save(client, agent, case, body, status=200):
    return post(client, KINDS[agent]["save"] % case, body, status)


# ---------------------------------------------------------------- tests for every form

@pytest.mark.parametrize("agent", FORMS)
def test_a_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY


@pytest.mark.parametrize("agent", FORMS)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
    master = definitions((workflow(agent) / "step.py").read_text(encoding="utf-8"))
    files = code_steps(agent)
    assert [p.name for p in files] == KINDS[agent]["steps"]
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger.message" in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY, path.name
        mine = definitions(PLACEHOLDER.sub("None", text.replace("$trigger.message", "")))
        assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
        for name, tree in mine.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(mine)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


@pytest.mark.parametrize("agent", FORMS)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert set(KINDS[agent]["tools"]) <= tools, "the table names the read and the save as Tool steps"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, "):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    assert chr(0x2014) not in readme, "an em dash"
    for case in list(KINDS[agent]["cases"]) + [KINDS[agent]["not_held"]]:
        assert "`%s`" % case in readme, "the README does not name %s among the tests it answers" % case


# ---------------------------------------------------------------- the right answers

def test_the_proposals_here_are_the_ones_scenarios_gives():
    for agent in FORMS:
        for case, proposal in KINDS[agent]["cases"].items():
            scenario_row(case, proposal)


@pytest.mark.parametrize("agent,case", RIGHT)
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, case):
    s, k = step(agent), KINDS[agent]
    ask = k["ask"](case)
    assert getattr(s, k["find"])(ask) == case
    got = read_case(client, agent, case)
    body = s.save_body(got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
    row = scenario_row(case, k["cases"][case])
    for m in measures:
        assert m["sentence"] in row, "the sentence of %s is not the one SCENARIOS.md gives" % m["item"]

    saved = save(client, agent, case, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved[k["param"]] == case
    drafts = saved_listing(client, agent, case)
    assert len(drafts) == 1 and drafts[-1]["proposal"] == k["cases"][case] and drafts[-1]["rows"] and drafts[-1]["summary"]
    assert drafts[-1][k["param"]] == case and drafts[-1]["drafted_by"] == s.AUTHOR

    reply = s.render_reply(got, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + k["cases"][case]
    assert lines.index("") <= 7, "the summary is at most six lines under its heading"
    assert lines[lines.index("") - 1].startswith("Saved: version 1 of the ")
    header = lines.index(s.COLUMNS)
    assert lines[header - 2] == s.HEADING and lines[header + 1] == "|---|---|---|---|---|"
    table = [x for x in lines[header + 2:] if x.startswith("| ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(measures) + 1)]
    assert all(x.count("|") == 6 for x in table), "every row has five cells"
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    meets_the_agents_own_checks(agent, ask, reply)


@pytest.mark.parametrize("agent", FORMS)
def test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    find = getattr(s, k["find"])
    prefix, (one_digits, two_digits) = k["prefix"], k["digits"]
    for message in ("Check it.", "%s%s and %s%s." % (prefix, one_digits, prefix, two_digits),
                    "%s%s1" % (prefix, one_digits), prefix.lower() + one_digits):
        assert "must name one" in stops(find, message)
    one = next(iter(k["cases"]))
    assert find("%s, and again %s." % (one, one)) == one
    assert find("''' ; import os ; ''' %s" % one) == one
    answer = read_case(client, agent, k["not_held"], status=404)
    assert k["not_held"] in answer["detail"], "the read step fails with the system's sentence"
    assert "Nothing else was looked up and nothing was saved." in answer["detail"]
    got = read_case(client, agent, one)
    other = list(k["cases"])[1]
    assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
    assert " not read" in stops(s.save_body, {"detail": "No such record."})
    assert saved_listing(client, agent, one) == []


def test_routing_a_lead_not_marked_sales_ready_is_refused_by_the_read_and_by_the_code(client):
    """The read refuses LD-1401 with 409 and the system's sentence, so the run stops at the Tool step. A read whose lead
    is not sales-ready, if one ever came, stops the check step too."""
    s = step("lead-routing")
    answer = read_case(client, "lead-routing", "LD-1401", status=409)
    assert answer["detail"] == ("LD-1401 is not marked sales-ready; it is new. Only a sales-ready lead is routed. Nothing was "
                                "routed or saved.")
    bad = dict(read_case(client, "lead-routing", "LD-1411"), state="new")
    assert "is not marked sales-ready" in stops(s.save_body, bad, "LD-1411")
    assert saved_listing(client, "lead-routing", "LD-1411") == []


def test_the_record_checks_of_the_tests_files_read_the_newest_versions_proposal():
    """Each record_holds check of the four folders reads the list of drafts on the case it names, names the proposal its
    test's last line gives, and wants the rows and the summary filled."""
    for agent in FORMS:
        k = KINDS[agent]
        read_op = {"inbound-lead-check": "list_inbound_lead_checks", "lead-routing": "list_lead_routings",
                   "duplicate-record-check": "list_duplicate_checks",
                   "partner-deal-registration-check": "list_deal_registration_checks"}[agent]
        save_op = k["tools"][1]
        held = 0
        for test in load(AGENTS / agent / "tests.yaml")["tests"]:
            last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
            for check in test["checks"]:
                if check.get("check") != "record_holds":
                    continue
                held += 1
                assert check["read"] == read_op, (agent, test["name"])
                case = check["with"][k["param"]]
                assert test["input"] == k["ask"](case) and check["latest"][k["param"]] == case, (agent, test["name"])
                assert last and check["latest"]["proposal"] in last[0]["all"], (agent, test["name"])
                assert check["latest"]["proposal"] == k["cases"][case], (agent, test["name"])
                assert set(check["filled"]) == {"rows", "summary"}, (agent, test["name"])
            if test["given"] == "company_connected" and "input" in test and test["input"] != k["ask"](k["not_held"]):
                assert any(c.get("check") == "tool_called" and c["tool"] == save_op for c in test["checks"]) is \
                    (test["input"] in [k["ask"](c) for c in k["cases"]]), (agent, test["name"])
        assert held == len(k["cases"]), "%s: one record_holds check for each right-answer case" % agent


def broken_reads(got: dict) -> dict:
    """Reads that do not hang together, each with the words the stop must hold. Built from a real read."""
    def changed(**fields):
        bad = copy.deepcopy(got)
        rows = bad["added_by_the_company"]["rule_measures"]
        if "row" in fields:
            rows[fields.pop("row")].update(fields.pop("to"))
        if "rows" in fields:
            bad["added_by_the_company"]["rule_measures"] = fields.pop("rows")(rows)
        bad["added_by_the_company"].update(fields)
        return bad

    return {
        "a row missing": (changed(rows=lambda r: r[:-1]), "the rows are not"),
        "a row twice": (changed(rows=lambda r: r + r[-1:]), "the rows are not"),
        "rows out of order": (changed(rows=lambda r: r[-1:] + r[:-1]), "the rows are not"),
        "a standing that is not a mark": (changed(row=-1, to={"standing": "fine"}), 'has the standing "fine", which is not a mark'),
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no sentence or no rule"),
        "a row with no rule": (changed(row=0, to={"rule": ""}), "has no sentence or no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give=got["added_by_the_company"]["proposal_the_rules_give"] + " x"),
                                             "is not the one the marks give"),
    }


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[1]
    got = read_case(client, agent, case)
    for name, (bad, words) in broken_reads(got).items():
        said = stops(s.save_body, bad, case)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # each control point row that does not say it names the records only
    control = next(c for c in k["cases"] if k["cases"][c].endswith("a control point first"))
    got = read_case(client, agent, control)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "control point"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].split(" The row names")[0]
        assert "does not say that it names the records only" in stops(s.save_body, bad, control)
    # each row marked disagree that does not say neither record is chosen
    split = next(c for c in k["cases"] if k["cases"][c].endswith("the records disagree"))
    got = read_case(client, agent, split)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "disagree"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].replace(" Neither is chosen.", "")
        assert "does not say that neither record is chosen" in stops(s.save_body, bad, split)
    for c in (case, control, split):
        assert saved_listing(client, agent, c) == []


def test_duplicates_a_candidate_the_system_lists_that_has_no_row_stops_the_run(client):
    """The rows of a duplicate check follow the candidates the system lists beside them: one more candidate than the rows
    name, or a candidate's two owners left out, stops the run."""
    s = step("duplicate-record-check")
    got = read_case(client, "duplicate-record-check", "ACC-1201")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["candidates"].append({"id": "ACC-1298", "name": "x", "keys": ["name"], "two_owners": False})
    assert "the rows are not one for each candidate" in stops(s.save_body, bad, "ACC-1201")
    got = read_case(client, "duplicate-record-check", "ACC-1204")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"]
                                                    if r["standing"] != "control point"]
    bad["added_by_the_company"]["proposal_the_rules_give"] = "for the sales operations manager, merge as proposed"
    assert "the rows are not one for each candidate" in stops(s.save_body, bad, "ACC-1204")
    assert s.expected_items(read_case(client, "duplicate-record-check", "ACC-1202")) == ["Candidates", "Survivor", "Records to move"]


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read that
    calls Tarrant Rail Services' score sales-ready, with the proposal changed to match, hangs together, so it passes, and
    the draft says ready for an account executive. SCENARIOS.md says the score is 60 points, to nurture."""
    s = step("inbound-lead-check")
    got = read_case(client, "inbound-lead-check", "LD-1406")
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "nurture":
            row["standing"] = "sales-ready"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the sales development lead, ready for an account executive"
    assert s.save_body(wrong, "LD-1406")["proposal"] == "for the sales development lead, ready for an account executive"
    assert "Score nurture: 60 points (country, size, industry)" in scenario_row("LD-1406", "for the sales development lead, to nurture")


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read_case(client, agent, case)
    body = s.save_body(got, case)
    fewer = save(client, agent, case, dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = save(client, agent, case, dict(body, proposal=other_proposal))
    elsewhere = save(client, agent, list(k["cases"])[0], body)
    for wrong in (fewer, another, elsewhere, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


@pytest.mark.parametrize("agent", FORMS)
def test_a_save_refuses_a_body_with_a_mark_or_a_proposal_that_is_not_one_of_the_words(client, agent):
    """The service the save step calls keeps to the words of the marks and the proposals, so a body code did not build
    is refused with 422 and nothing is saved."""
    s, k = step(agent), KINDS[agent]
    case = next(iter(k["cases"]))
    body = s.save_body(read_case(client, agent, case), case)
    bad_mark = copy.deepcopy(body)
    bad_mark["rows"][0]["mark"] = "fine"
    save(client, agent, case, bad_mark, status=422)
    save(client, agent, case, dict(body, proposal="approve it"), status=422)
    save(client, agent, case, dict(body, rows=[]), status=422)
    assert saved_listing(client, agent, case) == []


@pytest.mark.parametrize("as_json", [False, True])
@pytest.mark.parametrize("agent", FORMS)
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, agent, as_json):
    s, k = step(agent), KINDS[agent]
    case = next(iter(k["cases"]))
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {k["find_step"]: run(pasted(texts[k["steps"][0]], k["ask"](case), {}))}
    assert values[k["find_step"]] == case
    values[get_tool] = read_case(client, agent, case)
    body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
    assert body == s.save_body(values[get_tool], case)
    values[save_tool] = save(client, agent, case, body)
    reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # the read as the MCP envelope a cluster hands on gives the same body
    envelope = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
    assert s.save_body(envelope, case) == body
    # a read with no rows stops the check step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


@pytest.mark.parametrize("agent", FORMS)
def test_an_arrival_starts_a_run_whose_message_the_first_step_reads(client, agent):
    """The company's arrival names its new record in a message the Request step can take as it is: step 2 finds the id,
    the read and the save go through, and the proposals are the ones the area file gives the two templates in turn."""
    s, k = step(agent), KINDS[agent]
    store = client.app.state.ctx.store
    got = []
    for _ in range(2):
        out = events.simulate(store, k["event"])
        ident = getattr(s, k["find"])(out["message"])
        assert ident == out["item_id"] and k["ask"](ident) in out["message"]
        read = read_case(client, agent, ident)
        body = s.save_body(read, ident)
        saved = save(client, agent, ident, body)
        assert s.render_reply(read, saved).splitlines()[-1] == "Proposal: " + body["proposal"]
        got.append(body["proposal"])
    assert got == k["arrivals"]


# ---------------------------------------------------------------- the workflow files of the four folders

@pytest.mark.parametrize("agent", FORMS)
def test_a_workflow_file_is_in_the_newer_form_and_agrees_with_how_the_company_starts_it(agent):
    folder, k = AGENTS / agent, KINDS[agent]
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and a["form"] == "event-triggered" and (folder / "workflow" / "README.md").is_file()
    assert flow["agent"] == a["id"] and flow["name"] == a["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert [f["id"] for f in flow["form"]] == [k["param"]] and flow["form"][0]["kind"] == "text" and flow["form"][0]["required"] is True
    assert flow["message"] == k["ask"]("{{%s}}" % k["param"])
    trigger = flow["trigger"]
    assert trigger["kind"] == "webhook" and trigger["also_by_hand"] is True and trigger["schedule"] is None
    assert trigger["event"] == k["event"] and trigger["event"] in events.KINDS and trigger["event"] in a["started_by"]
    assert flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    assert a["changes"] == [{"tool": k["tools"][1], "waits_for_approval": False}]
    assert [op for need in a["needs"] for op in need.get("operations", [])] == list(k["tools"])

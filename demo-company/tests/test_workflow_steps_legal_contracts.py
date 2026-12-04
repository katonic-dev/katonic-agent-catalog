"""The workflow forms of the legal contracts desk, held to this company's legal system.

NDA Review, Contract Markup, Signature Packet Check and Obligation Register each hold a folder
../legal/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. These tests load each step.py by
its path, read its inputs from this service at company date 2026-11-30 through the same operations the workflow's Tool
steps call, and hold the step to three things: a right read leads to the draft and the reply SCENARIOS.md gives, a read
that does not hang together is refused before anything is saved, and the text of each Code step is the text of step.py.

None of the four forms has a model step: the system's read gives every finding, so no model runs. The part a model would
play is played by changed copies of real reads: wrong reads that the code must refuse, and one well-formed read for each
form that is wrong, which the code cannot tell from a right one (the limit of the form, held on purpose). Every right
answer is one SCENARIOS.md gives, and every body the code builds from a right read is posted to the service, which
accepts it.

The last section holds each workflow.yaml of the four folders to its folder, in the newer form (the agent, built_from
workflow/ and the message), with the arrival the company really raises, or the clock, and no approval.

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

AGENTS = Path(__file__).resolve().parents[2] / "legal" / "agents"
GROUP = ["nda-review", "contract-markup", "signature-packet-check", "obligation-register"]
FORMS = [a for a in GROUP if (AGENTS / a / "workflow" / "step.py").is_file()]
if not FORMS:
    pytest.skip("the legal contracts desk workflow folders are not next to this copy of the company", allow_module_level=True)

SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/legal"
CC = "for commercial counsel, "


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
    "nda-review": {
        "ask": lambda c: "Review NDA %s." % c, "find": "find_nda_id", "param": "nda_id", "saved_as": "nda_id",
        "name": "term_or_check", "text": "what_the_nda_says", "rule": "playbook",
        "get": lambda c: "/nda-reviews/%s" % c, "save": lambda c: "/nda-reviews/%s/reviews" % c,
        "listing": lambda c: "/nda-reviews/%s/reviews" % c,
        "steps": ["code-step-1-find-the-nda.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_nda_review", "save_nda_review"), "list_op": "list_nda_reviews", "find_step": "find_the_nda",
        "cases": {"NDA-9601": CC + "the NDA follows the playbook", "NDA-9602": CC + "fallback positions to decide",
                  "NDA-9603": "for the general counsel, positions beyond the fallback",
                  "NDA-9604": CC + "a control point first", "NDA-9605": CC + "the records disagree",
                  "NDA-9606": CC + "the playbook does not cover it", "NDA-9607": CC + "required terms missing"},
        "broken": "NDA-9602", "not_held": "NDA-9699", "refused": {}, "prefix": "NDA-", "digits": ("9601", "9602"),
        "event": "nda-received", "arrivals": [CC + "the NDA follows the playbook", CC + "fallback positions to decide"]},
    "contract-markup": {
        "ask": lambda c: "Review the markup %s." % c, "find": "find_markup_id", "param": "markup_id", "saved_as": "markup_id",
        "name": "clause", "text": "what_the_markup_does", "rule": "playbook",
        "get": lambda c: "/markup-reviews/%s" % c, "save": lambda c: "/markup-reviews/%s/reviews" % c,
        "listing": lambda c: "/markup-reviews/%s/reviews" % c,
        "steps": ["code-step-1-find-the-markup.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_markup_review", "save_markup_review"), "list_op": "list_markup_reviews", "find_step": "find_the_markup",
        "cases": {"MKP-9701": CC + "the changes are within the playbook", "MKP-9702": CC + "fallback positions to decide",
                  "MKP-9703": "for the general counsel, positions beyond the fallback",
                  "MKP-9704": CC + "a control point first", "MKP-9705": CC + "the records disagree",
                  "MKP-9706": CC + "the playbook does not cover it"},
        "broken": "MKP-9702", "not_held": "MKP-9749", "refused": {}, "prefix": "MKP-", "digits": ("9701", "9702"),
        "event": "markup-received", "arrivals": [CC + "the changes are within the playbook", CC + "fallback positions to decide"]},
    "signature-packet-check": {
        "ask": lambda c: "Check signature packet %s." % c, "find": "find_packet_id", "param": "packet_id",
        "saved_as": "packet_id", "name": "check", "text": "what_the_packet_shows", "rule": "rule",
        "get": lambda c: "/signature-packet-checks/%s" % c, "save": lambda c: "/signature-packet-checks/%s/reviews" % c,
        "listing": lambda c: "/signature-packet-checks/%s/reviews" % c,
        "steps": ["code-step-1-find-the-packet.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_signature_packet_check", "save_signature_packet_check"), "list_op": "list_signature_packet_checks",
        "find_step": "find_the_packet",
        "cases": {"SIG-9801": CC + "ready for signature", "SIG-9802": "back to the requester, a signatory with authority",
                  "SIG-9803": "back to commercial counsel, the final differs from the approved version",
                  "SIG-9804": CC + "a control point first", "SIG-9805": CC + "the records disagree",
                  "SIG-9806": CC + "the rules do not cover it"},
        "broken": "SIG-9802", "not_held": "SIG-9849",
        "refused": {"SIG-9807": "SIG-9807 has no approved version. A signature packet is checked once commercial counsel "
                                "has approved a version. Nothing was saved."},
        "prefix": "SIG-", "digits": ("9801", "9802"),
        "event": "signature-packet", "arrivals": [CC + "ready for signature", CC + "ready for signature"]},
    "obligation-register": {
        "ask": lambda c: "Prepare the obligation register for %s." % c, "find": "find_contract", "param": "contract",
        "saved_as": "register_id", "name": "obligation", "text": "due_date", "rule": None,
        "get": lambda c: "/obligation-register?contract=%s" % c, "save": lambda c: "/obligation-register/reviews",
        "listing": lambda c: "/obligation-register/reviews?contract=%s" % c,
        "steps": ["code-step-1-find-the-contract.py.txt", "code-step-2-check-the-read.py.txt",
                  "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_obligation_register", "save_obligation_register"), "list_op": "list_obligation_registers",
        "find_step": "find_the_contract",
        "cases": {"AGR-9761": "for the obligation owners, obligations due soon", "CTR-8603": CC + "an obligation overdue",
                  "AGR-9762": CC + "a control point first", "AGR-9763": CC + "the records disagree",
                  "CTR-8605": CC + "the rules do not cover it", "AGR-9764": "for the obligation owners, nothing due",
                  "today": CC + "the rules do not cover it"},
        "broken": "AGR-9761", "not_held": "AGR-9799",
        "refused": {"CTR-8650": "CTR-8650 is a draft. The obligation register covers signed contracts. Nothing was saved.",
                    "AGR-9751": "AGR-9751 is in negotiation. The obligation register covers signed contracts. Nothing was "
                                "saved."},
        "prefix": "AGR-", "digits": ("9761", "9762"), "event": None, "arrivals": []},
}
RIGHT = [(agent, case) for agent in FORMS for case in KINDS[agent]["cases"]]


def get(client, path: str, status: int = 200) -> dict:
    answer = client.get(P + path, headers=H)
    assert answer.status_code == status, answer.text
    return answer.json()


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def read_case(client, agent, case, status=200):
    return get(client, KINDS[agent]["get"](case), status)


def saved_listing(client, agent, case) -> list:
    """Every version saved on the case, oldest first."""
    return get(client, KINDS[agent]["listing"](case))["items"]


def save(client, agent, case, body, status=200):
    if agent == "obligation-register":
        body = dict(body, contract=body.get("contract", case))
    return post(client, KINDS[agent]["save"](case), body, status)


def saved_on(agent, case):
    """What the save answers with as the record it was saved on: the case, or for the register OBR-<contract> or
    OBR-<date>."""
    if agent != "obligation-register":
        return case
    return "OBR-2026-11-30" if case == "today" else "OBR-" + case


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
    for case in list(KINDS[agent]["cases"]) + [KINDS[agent]["not_held"]] + list(KINDS[agent]["refused"]):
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
    assert [(r[k["text"]], r[k["rule"]] if k["rule"] else r["contract_clause_and_owner"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"] if k["rule"] else m["source"], m["standing"]) for m in measures], \
        "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
    row = scenario_row(case, k["cases"][case])
    for n, m in enumerate(measures, start=1):
        assert "%d. %s: %s. %s" % (n, m["item"], m["standing"], m["sentence"]) in row, \
            "row %d, %s, is not the one SCENARIOS.md gives" % (n, m["item"])
    assert ("%d. " % (len(measures) + 1)) not in row.split("Proposal:")[0], "SCENARIOS.md gives more rows than the read"
    for point in got["added_by_the_company"].get("reply_points") or []:
        assert '"%s"' % point["standard_wording"] in row, "the reply point for clause %s" % point["clause"]

    saved = save(client, agent, case, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved[k["saved_as"]] == saved_on(agent, case)
    drafts = saved_listing(client, agent, case)
    assert len(drafts) == 1 and drafts[-1]["proposal"] == k["cases"][case] and drafts[-1]["rows"] and drafts[-1]["summary"]
    assert drafts[-1][k["saved_as"]] == saved_on(agent, case) and drafts[-1]["drafted_by"] == s.AUTHOR
    assert drafts[-1]["rows"] == body["rows"], "the service keeps the rows as sent"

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
    points = got["added_by_the_company"].get("reply_points") or []
    if points:
        start = lines.index(next(x for x in lines if x.startswith("Draft reply to ")))
        assert start == header + 2 + len(measures) + 1 and lines[start].endswith(". Not sent.")
        assert lines[start + 1:start + 1 + len(points)] == ['Clause %s (%s): "%s"' % (p["clause"], p["position"], p["standard_wording"])
                                                           for p in points]
    else:
        assert not [x for x in lines if x.startswith("Draft reply to ")]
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
    assert ("with id %s is held by the legal system" % k["not_held"]) in answer["detail"], "the read step fails with the system's sentence"
    got = read_case(client, agent, one)
    other = list(k["cases"])[1]
    assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
    assert " not read" in stops(s.save_body, {"detail": "No such record."})
    assert saved_listing(client, agent, one) == []


@pytest.mark.parametrize("agent", [a for a in FORMS if KINDS[a]["refused"]])
def test_a_case_the_rules_do_not_check_is_refused_by_the_read_with_the_systems_sentence(client, agent):
    """A packet with no approved version, and a contract not signed, answer 409 with the system's sentence. The run stops at
    the Tool step that reads, and nothing is saved."""
    s, k = step(agent), KINDS[agent]
    for case, sentence in k["refused"].items():
        assert getattr(s, k["find"])(k["ask"](case)) == case
        assert read_case(client, agent, case, status=409)["detail"] == sentence
        assert sentence in SCENARIOS
        if agent == "obligation-register":
            post(client, k["save"](case), {"contract": case, "rows": [{"obligation": "x", "mark": "done"}],
                                          "proposal": "for the obligation owners, nothing due"}, status=409)
        else:
            assert saved_listing(client, agent, case) == []


def test_the_obligation_register_finds_today_in_a_message_that_names_no_contract(client):
    s = step("obligation-register")
    assert s.find_contract("Prepare the obligation register for today.") == "today"
    assert s.find_contract("Prepare the obligation register for AGR-9761 today.") == "AGR-9761"
    assert "must name one contract" in stops(s.find_contract, "Prepare the obligation register.")
    got = read_case(client, "obligation-register", "today")
    assert got["for"] == "today, 30 Nov 2026" and s.save_body(got, "today")["contract"] == "today"
    assert stops(s.save_body, got, "AGR-9761").startswith("The message names AGR-9761 and the register")


def test_the_record_checks_of_the_tests_files_read_the_newest_versions_proposal():
    """Each record_holds check of the four folders reads the list of drafts on the case it names, names the proposal its
    test's last line gives, and wants the rows and the summary filled."""
    for agent in FORMS:
        k = KINDS[agent]
        save_op = k["tools"][1]
        held = 0
        for test in load(AGENTS / agent / "tests.yaml")["tests"]:
            last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
            for check in test["checks"]:
                if check.get("check") != "record_holds":
                    continue
                held += 1
                assert check["read"] == k["list_op"], (agent, test["name"])
                case = check["with"][k["param"]]
                assert test["input"] == k["ask"](case) and check["latest"][k["param"]] == case, (agent, test["name"])
                assert last and check["latest"]["proposal"] in last[0]["all"], (agent, test["name"])
                assert check["latest"]["proposal"] == k["cases"][case], (agent, test["name"])
                assert set(check["filled"]) == {"rows", "summary"}, (agent, test["name"])
            if test["given"] == "company_connected" and "input" in test:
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
        "a row missing": (changed(rows=lambda r: r[:-1]), ""),
        "a row twice": (changed(rows=lambda r: r + r[-1:]), ""),
        "rows out of order": (changed(rows=lambda r: r[-1:] + r[:-1]), ""),
        "a standing that is not a mark": (changed(row=-1, to={"standing": "fine"}), 'has the standing "fine", which is not a mark'),
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no sentence"),
        "a row with no rule": (changed(row=0, to={"rule": ""}), "no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give=got["added_by_the_company"]["proposal_the_rules_give"] + " x"),
                                             "is not the one the marks give"),
    }


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    case = k["broken"]
    got = read_case(client, agent, case)
    for name, (bad, words) in broken_reads(got).items():
        said = stops(s.save_body, bad, case)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # each control point row that does not say it names the record and no motive
    control = next(c for c in k["cases"] if k["cases"][c].endswith("a control point first"))
    got = read_case(client, agent, control)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "control point"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].replace(" The row names the record and no motive.", "")
        assert "does not say that it names the record and no motive" in stops(s.save_body, bad, control)
    # each row marked disagree that does not say neither record is chosen
    split = next(c for c in k["cases"] if k["cases"][c].endswith("the records disagree"))
    got = read_case(client, agent, split)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "disagree"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].replace("neither is chosen", "both stand").replace("Neither is chosen", "Both stand")
        assert "does not say that neither record is chosen" in stops(s.save_body, bad, split)
    for c in (case, control, split):
        assert saved_listing(client, agent, c) == []


def test_nda_review_holds_the_missing_terms_the_marks_and_the_reply_points_to_the_rules(client):
    s = step("nda-review")
    got = read_case(client, "nda-review", "NDA-9607")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"]
                                                    if r["item"] != "Missing, governing law"]
    assert "the rows are not one for each term" in stops(s.save_body, bad, "NDA-9607"), "a missing term with no row and no position"
    got = read_case(client, "nda-review", "NDA-9601")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][0]["standing"] = "standard"
    assert 'has the mark "standard", which that row cannot have' in stops(s.save_body, bad, "NDA-9601")
    got = read_case(client, "nda-review", "NDA-9602")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["reply_points"] = []
    assert "gives no reply point" in stops(s.save_body, bad, "NDA-9602")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["reply_points"].append(dict(bad["added_by_the_company"]["reply_points"][0], clause=5))
    assert "the reply point for clause 5 is for no row" in stops(s.save_body, bad, "NDA-9602")
    assert saved_listing(client, "nda-review", "NDA-9602") == []


def test_contract_markup_holds_the_rows_to_the_clauses_the_system_finds_changed(client):
    s = step("contract-markup")
    got = read_case(client, "contract-markup", "MKP-9704")
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[2], rows[3] = rows[3], rows[2]
    assert "does not come right after the row of its clause" in stops(s.save_body, bad, "MKP-9704")
    bad = copy.deepcopy(got)
    bad["listed_changes"] = [2, 9]
    assert "is for a clause the counterparty's list names" in stops(s.save_body, bad, "MKP-9704")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["clause_status"]["3"] = "changed"
    assert "one for each clause changed, deleted or added" in stops(s.save_body, bad, "MKP-9704")
    assert saved_listing(client, "contract-markup", "MKP-9704") == []


def test_signature_packet_check_holds_a_row_for_each_clause_that_differs(client):
    s = step("signature-packet-check")
    got = read_case(client, "signature-packet-check", "SIG-9803")
    assert got["added_by_the_company"]["clauses_that_differ"] == [8]
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"]
                                                    if not r["item"].startswith("Differs")]
    bad["added_by_the_company"]["proposal_the_rules_give"] = CC + "ready for signature"
    assert "one for each clause that differs" in stops(s.save_body, bad, "SIG-9803")
    assert saved_listing(client, "signature-packet-check", "SIG-9803") == []


def test_obligation_register_holds_its_rows_to_the_obligations_read_and_their_dates(client):
    s = step("obligation-register")
    got = read_case(client, "obligation-register", "AGR-9761")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = bad["added_by_the_company"]["rule_measures"][:1]
    assert "not one for each obligation of the contract" in stops(s.save_body, bad, "AGR-9761")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][1]["item"] = "OBL-9898"
    assert "an obligation the read does not hold" in stops(s.save_body, bad, "AGR-9761")
    got = read_case(client, "obligation-register", "AGR-9762")
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[0], rows[1] = rows[1], rows[0]
    assert "does not come right after the row of its obligation" in stops(s.save_body, bad, "AGR-9762")
    got = read_case(client, "obligation-register", "today")
    assert [s.due_of(r) for r in got["added_by_the_company"]["rule_measures"]][-1] is None
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[0], rows[3] = rows[3], rows[0]
    assert "not in the order of their due dates" in stops(s.save_body, bad, "today")
    assert saved_listing(client, "obligation-register", "today") == []


def _wrong(agent, got):
    """A well-formed read that is wrong: each form's sums turned to a lighter answer, with the proposal changed to match."""
    wrong = copy.deepcopy(got)
    added = wrong["added_by_the_company"]
    if agent == "nda-review":            # NDA-9602's fallback positions called standard, and no reply point
        for row in added["rule_measures"]:
            if row["standing"] == "fallback":
                row["standing"] = "standard"
        added["reply_points"] = []
        added["proposal_the_rules_give"] = CC + "the NDA follows the playbook"
    elif agent == "contract-markup":     # MKP-9703's deleted cap called standard, the rest fallback
        for row in added["rule_measures"]:
            if row["standing"] == "beyond the fallback":
                row["standing"] = "fallback" if "Late delivery" in row["item"] else "standard"
        added["reply_points"] = [p for p in added["reply_points"] if p["clause"] != 8]
        added["proposal_the_rules_give"] = CC + "fallback positions to decide"
    elif agent == "signature-packet-check":   # SIG-9802's sales director called within authority
        for row in added["rule_measures"]:
            if row["standing"] == "no authority":
                row["standing"] = "within authority"
        added["proposal_the_rules_give"] = CC + "ready for signature"
    else:                                # CTR-8603's overdue forecast called not due
        for row in added["rule_measures"]:
            if row["standing"] == "overdue":
                row["standing"] = "not due"
        added["proposal_the_rules_give"] = "for the obligation owners, nothing due"
    return wrong


WRONG = {"nda-review": ("NDA-9602", "3. Governing law: fallback."), "contract-markup": ("MKP-9703", "Clause 8 Limitation of liability: beyond the fallback."),
         "signature-packet-check": ("SIG-9802", "Signatory's authority: no authority."),
         "obligation-register": ("CTR-8603", "1. OBL-9853: overdue.")}


@pytest.mark.parametrize("agent", FORMS)
def test_code_cannot_tell_a_wrong_read_from_a_right_one(client, agent):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read whose
    sums give a lighter answer, with the proposal changed to match, hangs together, so it passes, and the draft carries the
    wrong proposal. SCENARIOS.md gives the right one. The service accepts the wrong draft too: it keeps to the words of the
    marks and the proposals, not to the rules."""
    s, k = step(agent), KINDS[agent]
    case, right_words = WRONG[agent]
    wrong = _wrong(agent, read_case(client, agent, case))
    body = s.save_body(wrong, case)
    assert body["proposal"] != k["cases"][case]
    assert right_words in scenario_row(case, k["cases"][case])
    saved = save(client, agent, case, body)
    assert saved["applied"] is True and s.render_reply(wrong, saved).splitlines()[-1] == "Proposal: " + body["proposal"]


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read_case(client, agent, case)
    body = s.save_body(got, case)
    fewer = save(client, agent, case, dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = save(client, agent, case, dict(body, proposal=other_proposal))
    first = list(k["cases"])[0]
    elsewhere = save(client, agent, first, dict(body, contract=first) if agent == "obligation-register" else body)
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


@pytest.mark.parametrize("agent", [a for a in FORMS if KINDS[a]["event"]])
def test_an_arrival_starts_a_run_whose_message_the_first_step_reads(client, agent):
    """The company's arrival names its new record in a message the Request step can take as it is: step 2 finds the id
    (and not the agreement's id beside it), the read and the save go through, and the proposals are the ones the area file
    gives the templates in turn."""
    s, k = step(agent), KINDS[agent]
    store = client.app.state.ctx.store
    got = []
    for _ in range(2):
        out = events.simulate(store, k["event"])
        ident = getattr(s, k["find"])(out["message"])
        assert ident == out["item_id"]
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
    assert a["type"] == "workflow" and a["pack"] == "legal" and (folder / "workflow" / "README.md").is_file()
    assert flow["agent"] == a["id"] and flow["name"] == a["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert [f["id"] for f in flow["form"]] == [k["param"]] and flow["form"][0]["kind"] == "text" and flow["form"][0]["required"] is True
    assert flow["message"] == k["ask"]("{{%s}}" % k["param"])
    trigger = flow["trigger"]
    assert trigger["also_by_hand"] is True and flow["checks_on_a_cluster"]
    if k["event"]:
        assert a["form"] == "event-triggered" and trigger["kind"] == "webhook" and trigger["schedule"] is None
        assert trigger["event"] == k["event"] and trigger["event"] in events.KINDS and trigger["event"] in a["started_by"]
    else:
        assert a["form"] == "scheduled" and trigger["kind"] == "clock" and trigger["event"] is None
        assert trigger["schedule"]["cron"] == "30 7 * * 1-5" and "07:30" in trigger["schedule"]["in_words"]
        assert flow["form"][0]["example"] == "today" and "07:30" in a["started_by"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    assert a["changes"] == [{"tool": k["tools"][1], "waits_for_approval": False}]
    assert [op for need in a["needs"] for op in need.get("operations", [])] == list(k["tools"])

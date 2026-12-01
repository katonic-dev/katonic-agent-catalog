"""What the laptop tests of the deal desk's four workflow forms share (sales group 2).

Record Check, Quote Check, Deal Approval Pack and Order Form Check each hold a folder
../sales/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. The test file of each agent,
test_workflow_steps_<agent>.py, loads its step.py by its path, reads its inputs from this service at company date
2026-11-30 through the same operations the workflow's Tool steps call, and holds the step to what this module checks:
a right read leads to the draft and the reply SCENARIOS.md gives, which the company accepts and which passes the agent's
own tests.yaml; a read that does not hang together is refused before anything is saved; a read that is wrong but hangs
together passes, which is the limit of a form with no model; no reply is written when the saved draft is not the one
checked; the text of each Code step is the text of step.py; and the workflow.yaml is in the newer form and agrees with
its folder and with the arrival the company really raises.

None of the four forms has a model step: the system's read gives every finding, so nothing plays a model's part. A wrong
answer here is a wrong read of the system, made by changing a copy of a real read.

This module holds no test of its own. Its name does not start with test_, so pytest collects nothing from it.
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

from conftest import H

AGENTS = Path(__file__).resolve().parents[2] / "sales" / "agents"
SCENARIOS_PATH = Path(__file__).resolve().parents[1] / "SCENARIOS.md"
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/sales"

KINDS = {
    "record-check": {
        "name_of_agent": "Record Check", "ask": "Check opportunity %s.", "find": "find_opportunity_id",
        "get": "/opportunities/%s/record", "save": "/opportunities/%s/records", "list": "list_record_checks",
        "param": "opportunity_id", "name": "check",
        "steps": ["code-step-1-find-the-opportunity.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_record_check", "save_record_check"), "find_step": "find_the_opportunity",
        "cases": {"OPP-1501": "for the sales operations manager, the record is complete",
                  "OPP-1502": "back to the owner, fields to complete",
                  "OPP-1503": "for the sales operations manager, a control point first",
                  "OPP-1504": "for the sales operations manager, the records disagree",
                  "OPP-1505": "for the sales operations manager, the rules do not cover it"},
        "control": "OPP-1503", "not_held": "OPP-1599", "event": "opportunity-updated",
        "arrivals": ["for the sales operations manager, the record is complete", "back to the owner, fields to complete"]},
    "quote-check": {
        "name_of_agent": "Quote Check", "ask": "Check quote %s.", "find": "find_quote_id",
        "get": "/quotes/%s/check", "save": "/quotes/%s/checks", "list": "list_quote_checks",
        "param": "quote_id", "name": "line_or_check",
        "steps": ["code-step-1-find-the-quote.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_quote_check", "save_quote_check"), "find_step": "find_the_quote",
        "cases": {"QUO-1801": "for the deal desk manager, the quote follows the rules",
                  "QUO-1802": "back to the account executive for corrections",
                  "QUO-1803": "for the deal desk manager, discount approval needed",
                  "QUO-1804": "for the deal desk manager, a control point first",
                  "QUO-1805": "for the deal desk manager, the records disagree",
                  "QUO-1806": "for the deal desk manager, the rules do not cover it"},
        "control": "QUO-1804", "not_held": "QUO-1899", "event": "quote-submitted",
        "arrivals": ["for the deal desk manager, the quote follows the rules", "for the deal desk manager, discount approval needed"]},
    "deal-approval-pack": {
        "name_of_agent": "Deal Approval Pack", "ask": "Prepare the deal approval pack for %s.", "find": "find_opportunity_id",
        "get": "/opportunities/%s/approval", "save": "/opportunities/%s/approval-packs", "list": "list_deal_approval_packs",
        "param": "opportunity_id", "name": "check",
        "steps": ["code-step-1-find-the-opportunity.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt",
                  "code-step-4-gate-the-approval.py.txt"],
        "tools": ("get_deal_approval", "save_deal_approval_pack"), "find_step": "find_the_opportunity",
        "cases": {"OPP-1511": "for the approver to decide, a pack is drafted",
                  "OPP-1512": "back to the account executive, the quote is not ready",
                  "OPP-1513": "for the approver, a control point first",
                  "OPP-1514": "for the approver, the records disagree",
                  "OPP-1515": "for the approver, the rules do not cover it"},
        "control": "OPP-1513", "not_held": "OPP-1599", "event": "approval-requested",
        "arrivals": ["for the approver to decide, a pack is drafted", "for the approver to decide, a pack is drafted"]},
    "order-form-check": {
        "name_of_agent": "Order Form Check", "ask": "Check order form %s.", "find": "find_order_form_id",
        "get": "/order-forms/%s/check", "save": "/order-forms/%s/checks", "list": "list_order_form_checks",
        "param": "order_form_id", "name": "check",
        "steps": ["code-step-1-find-the-order-form.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_order_form_check", "save_order_form_check"), "find_step": "find_the_order_form",
        "cases": {"ORF-1901": "for the deal desk manager, ready to book",
                  "ORF-1902": "back to the account executive for corrections",
                  "ORF-1903": "for the deal desk manager, a control point first",
                  "ORF-1904": "for the deal desk manager, the records disagree",
                  "ORF-1905": "for the deal desk manager, the rules do not cover it"},
        "control": "ORF-1903", "not_held": "ORF-1999", "event": "order-form-received",
        "arrivals": ["for the deal desk manager, ready to book", "back to the account executive for corrections"]},
}


def written(agent: str) -> bool:
    return (AGENTS / agent / "workflow" / "step.py").is_file()


def skip_unless_written(agent: str) -> None:
    if not written(agent):
        pytest.skip("the folder of %s is not next to this copy of the company" % agent, allow_module_level=True)


# ---------------------------------------------------------------- loading and calling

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


def read(client, path: str) -> dict:
    answer = client.get(P + path, headers=H)
    assert answer.status_code == 200, answer.text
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


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def the_test(agent: str, ask: str) -> dict:
    mine = [t for t in agent_tests(agent) if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    return mine[0]


def meets_the_checks(reply: str, checks: list) -> None:
    """The wording checks a test of tests.yaml makes on a reply: says, does_not_say and last_line_says."""
    for check in checks:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in reply.lower()], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def holds_what_the_test_reads(client, agent: str, checks: list) -> None:
    """The record_holds checks of a test: the newest draft listed by the operation the test names holds each value."""
    k = KINDS[agent]
    for check in [c for c in checks if c["check"] == "record_holds"]:
        assert check["read"] == k["list"], check
        drafts = read(client, k["save"] % check["with"][k["param"]])["items"]
        assert drafts, check
        latest = drafts[-1]
        for field, value in (check.get("latest") or {}).items():
            assert latest[field] == value, (field, latest[field])
        for field in check.get("filled") or []:
            assert latest[field], field


def scenario_row(case: str) -> str:
    rows = [line for line in SCENARIOS_PATH.read_text(encoding="utf-8").splitlines() if line.startswith("| %s |" % case)]
    assert len(rows) == 1, case
    return rows[0]


# ---------------------------------------------------------------- the checks every form gets

def check_the_standard_library_only(agent: str) -> None:
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY


def check_every_code_step_holds_the_step_file(agent: str) -> None:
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


def check_a_code_step_takes_a_tool_steps_output_whole(agent: str) -> None:
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert set(KINDS[agent]["tools"]) <= tools, "the table names the read and the save as Tool steps"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


def check_the_readme(agent: str) -> None:
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, "):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    assert "test_workflow_steps_%s.py" % agent.replace("-", "_") in readme
    assert chr(0x2014) not in readme, "an em dash"


def check_the_proposals_are_the_ones_scenarios_gives(agent: str) -> None:
    for case, proposal in KINDS[agent]["cases"].items():
        assert "`%s`" % proposal in scenario_row(case), case


def check_a_right_read(client, agent: str, case: str) -> str:
    """A right read leads to the draft and the reply of SCENARIOS.md: the company accepts the body, the reply has the
    shape of the instructions and passes the agent's own test for the case, and the draft holds what that test reads."""
    s, k = step(agent), KINDS[agent]
    assert getattr(s, k["find"])(k["ask"] % case) == case
    got = read(client, k["get"] % case)
    body = s.save_body(got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
    for m in measures:
        assert "%s %s: %s" % (m["item"], m["standing"], m["sentence"]) in scenario_row(case), (case, m["item"])

    saved = post(client, k["save"] % case, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    drafts = read(client, k["save"] % case)["items"]
    assert len(drafts) == 1 and drafts[-1]["proposal"] == k["cases"][case] and drafts[-1]["rows"] and drafts[-1]["summary"]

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
    test = the_test(agent, k["ask"] % case)
    meets_the_checks(reply, test["checks"])
    holds_what_the_test_reads(client, agent, test["checks"])
    return reply


def check_not_held_and_a_bad_message(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    prefix = k["not_held"][:4]
    for message in ("Check it.", "%s1501 and %s1502." % (prefix, prefix), "%s15011" % prefix, prefix.lower() + "1501"):
        assert "must name one" in stops(getattr(s, k["find"]), message)
    one = next(iter(k["cases"]))
    assert getattr(s, k["find"])("%s, and again %s." % (one, one)) == one
    assert getattr(s, k["find"])("''' ; import os ; ''' %s" % one) == one
    answer = read_status(client, k["get"] % k["not_held"])
    assert answer.status_code == 404 and answer.json()["detail"].startswith("No ") and k["not_held"] in answer.json()["detail"]
    assert "Nothing else was looked up and nothing was saved." in answer.json()["detail"], "the read step fails with the system's sentence"
    got = read(client, k["get"] % one)
    other = list(k["cases"])[1]
    assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
    assert "was not read" in stops(s.save_body, {"detail": "No such record."})


def read_status(client, path: str):
    return client.get(P + path, headers=H)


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
        "a row with no rule": (changed(row=1, to={"rule": ""}), "has no sentence or no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for the approver, the rules do not cover it x"),
                                             "is not the one the marks give"),
    }


def check_a_read_that_does_not_hang_together(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[1]
    got = read(client, k["get"] % case)
    for name, (bad, words) in broken_reads(got).items():
        said = stops(s.save_body, bad, case)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    got = read(client, k["get"] % k["control"])
    bad = copy.deepcopy(got)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in stops(s.save_body, bad, k["control"])
    assert read(client, k["save"] % case)["items"] == [] and read(client, k["save"] % k["control"])["items"] == []


def check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read(client, k["get"] % case)
    body = s.save_body(got, case)
    fewer = post(client, k["save"] % case, dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = post(client, k["save"] % case, dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


def check_the_code_step_texts_end_to_end(client, agent: str, as_json: bool) -> dict:
    """Each Code step's text, pasted as the builder pastes it, gives what step.py gives. Returns the values of the run."""
    s, k = step(agent), KINDS[agent]
    case = next(iter(k["cases"]))
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {k["find_step"]: run(pasted(texts[k["steps"][0]], k["ask"] % case, {}))}
    assert values[k["find_step"]] == case
    values[get_tool] = read(client, k["get"] % case)
    body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
    assert body == s.save_body(values[get_tool], case)
    values[save_tool] = post(client, k["save"] % case, body)
    reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # the same read as the MCP envelope a Tool step hands on at a cluster
    envelope = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
    assert json.loads(run(pasted(texts[k["steps"][1]], "", dict(values, **{get_tool: envelope}), as_json))) == body
    full = dict(values)
    # a read with no rows stops the second step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))
    return full


def check_the_arrivals(client, agent: str) -> None:
    """The arrival that starts the agent, twice: each new record is read, checked and saved, with the outcome the area
    file gives in turn."""
    s, k = step(agent), KINDS[agent]
    for want in k["arrivals"]:
        came = client.post("/admin/simulate/%s" % k["event"], headers=H)
        assert came.status_code == 200, came.text
        message = came.json()["message"]
        case = getattr(s, k["find"])(message)
        assert case == came.json()["item_id"] and (k["ask"] % case) in message
        got = read(client, k["get"] % case)
        body = s.save_body(got, case)
        assert body["proposal"] == want, case
        saved = post(client, k["save"] % case, body)
        assert s.render_reply(got, saved).splitlines()[-1] == "Proposal: " + want


def check_the_workflow_file(agent: str, events_kinds) -> dict:
    """The workflow.yaml in the newer form: it names the agent, the folder and the message, and agrees with the folder and
    with the arrival the company raises."""
    folder = AGENTS / agent
    a = yaml.safe_load((folder / "agent.yaml").read_text(encoding="utf-8"))
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    flow = yaml.safe_load(text)
    k = KINDS[agent]
    assert a["type"] == "workflow" and a["pack"] == "sales" and a["demo_company_systems"] == ["sales"]
    assert flow["agent"] == a["id"] == agent and flow["name"] == a["name"] == k["name_of_agent"]
    assert flow["built_from"] == "workflow/" and "wraps" not in flow
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert len(flow["form"]) == 1 and flow["form"][0]["required"] is True and flow["form"][0]["kind"] == "text"
    trigger = flow["trigger"]
    assert trigger["kind"] == "webhook" and trigger["also_by_hand"] is True and trigger["schedule"] is None
    assert trigger["event"] == k["event"] and trigger["event"] in events_kinds and trigger["event"] in a["started_by"]
    assert flow["message"] == k["ask"].replace("%s", "{{%s}}" % flow["form"][0]["id"])
    assert flow["result"] == "workflow" and flow["checks_on_a_cluster"]
    words = " ".join(text.replace("#", " ").split())
    assert "it has not been built on a cluster yet" in words
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in words
    assert a["state"]["built_on_a_cluster"] is False and a["state"]["tests_passed"] is False
    assert [op for need in a["needs"] for op in need["operations"]][:2] == list(k["tools"])
    return flow

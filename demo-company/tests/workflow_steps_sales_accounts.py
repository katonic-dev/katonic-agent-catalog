"""What the six laptop tests of the accounts, commission and reviews workflow forms share (sales group 4).

Account Plan Preparation, Discount Approval Check, Commission Statement Check, Win and Loss Review, Territory Coverage
Check and Reference Customer Check each hold a folder ../sales/agents/<agent>/workflow/ with step.py: the logic of the
Code steps, plain Python. Each test file (test_workflow_steps_sales_<agent>.py) loads its step.py by its path, reads its
inputs from this service at company date 2026-11-30 through the same operations the workflow's Tool steps call, and
holds the step to four things: the first step finds the case in a message of every shape, a right read leads to the
draft and the reply SCENARIOS.md gives for every case of the agent's tests.yaml, a read that does not hang together is
refused before anything is saved, and the text of each Code step is the text of step.py.

None of the six forms has a model step: the system's read gives every finding, so no model runs. The part a model would
play is played by changed copies of real reads: wrong reads that the code must refuse, and one well-formed read that is
wrong, which the code cannot tell from a right one (the limit of the form, held on purpose).

This module holds no test of its own. Its name does not start with test_, so pytest does not collect it.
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
SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/sales"
SD = "for the sales director, "
DD = "for the deal desk manager, "
SO = "for the sales operations manager, "
STEPS = ["code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"]


def _changed(marks: dict, proposal: str):
    """A read with some marks changed and the proposal changed to match: well formed, and wrong."""
    def make(got):
        for row in got["added_by_the_company"]["rule_measures"]:
            row["standing"] = marks.get(row["standing"], row["standing"])
        got["added_by_the_company"]["proposal_the_rules_give"] = proposal
        return got
    return make


KINDS = {
    "account-plan-preparation": {
        "name": "Account Plan Preparation", "id_field": "account_id", "find": "find_account", "find_step": "find_the_account",
        "message": "Prepare the account plan of {{account_id}}.", "form": ["account_id"], "trigger": "by_hand", "agent_form": "acting",
        "get": lambda i: "/accounts/%s/plan" % i, "save": lambda i: "/accounts/%s/plans" % i,
        "listing": "list_account_plans", "row_name": "section",
        "steps": ["code-step-1-find-the-account.py.txt"] + STEPS, "tools": ("get_account_plan", "save_account_plan"),
        "cases": {"ACC-1601": ("Prepare the account plan of ACC-1601.", SD + "the plan is ready to agree"),
                  "ACC-1602": ("Prepare the account plan of ACC-1602.", "back to the account owner, the record is incomplete"),
                  "ACC-1603": ("Prepare the account plan of ACC-1603.", SD + "open cases to review first"),
                  "ACC-1604": ("Prepare the account plan of ACC-1604.", SD + "a control point first"),
                  "ACC-1605": ("Prepare the account plan of ACC-1605.", SD + "the rules do not cover it")},
        "first": "ACC-1601", "broken": "ACC-1603", "control": "ACC-1604", "silent": "ACC-1605",
        "not_held": ("ACC-1699", 404, "ACC-1699", "nothing was saved"),
        "wrong": ("ACC-1603", _changed({"review": "met"}, SD + "the plan is ready to agree"), "CASE-4604, an engineer who did not arrive")},
    "discount-approval-check": {
        "name": "Discount Approval Check", "id_field": "quote_id", "find": "find_quote", "find_step": "find_the_quote",
        "message": "Check the discount approval of quote {{quote_id}}.", "form": ["quote_id"], "trigger": "by_hand", "agent_form": "acting",
        "get": lambda i: "/quotes/%s/discount-approval" % i, "save": lambda i: "/quotes/%s/discount-approval-checks" % i,
        "listing": "list_discount_approval_checks", "row_name": "check",
        "steps": ["code-step-1-find-the-quote.py.txt"] + STEPS,
        "tools": ("get_discount_approval_check", "save_discount_approval_check"),
        "cases": {"QUO-1841": ("Check the discount approval of quote QUO-1841.", DD + "the approver named is the one the matrix requires"),
                  "QUO-1842": ("Check the discount approval of quote QUO-1842.", "back to the account executive, name the approver the matrix requires"),
                  "QUO-1843": ("Check the discount approval of quote QUO-1843.", DD + "a control point first"),
                  "QUO-1844": ("Check the discount approval of quote QUO-1844.", DD + "the rules do not cover it"),
                  "QUO-1845": ("Check the discount approval of quote QUO-1845.", DD + "no approval is needed")},
        "first": "QUO-1841", "broken": "QUO-1842", "control": "QUO-1843", "silent": "QUO-1844",
        "not_held": ("QUO-1849", 404, "QUO-1849", "nothing was saved"),
        "refused": ("QUO-1805", 409, "QUO-1805", "Nothing was read or saved"),
        "wrong": ("QUO-1842", _changed({"not met": "met"}, DD + "the approver named is the one the matrix requires"),
                  "the sales director, Saskia Brandreth (EMP-3039)")},
    "commission-statement-check": {
        "name": "Commission Statement Check", "id_field": "statement_id", "find": "find_statement", "find_step": "find_the_statement",
        "message": "Check commission statement {{statement_id}}.", "form": ["statement_id"], "trigger": "by_hand", "agent_form": "acting",
        "get": lambda i: "/commission-statements/%s/check" % i, "save": lambda i: "/commission-statements/%s/checks" % i,
        "listing": "list_commission_statement_checks", "row_name": "line_or_check",
        "steps": ["code-step-1-find-the-statement.py.txt"] + STEPS,
        "tools": ("get_commission_statement_check", "save_commission_statement_check"),
        "cases": {"CMS-2501": ("Check commission statement CMS-2501.", SD + "the statement agrees with the plan"),
                  "CMS-2502": ("Check commission statement CMS-2502.", "back to the sales coordinator, the statement differs from the plan"),
                  "CMS-2503": ("Check commission statement CMS-2503.", "back to the sales coordinator, the statement differs from the plan"),
                  "CMS-2504": ("Check commission statement CMS-2504.", SD + "a control point first"),
                  "CMS-2505": ("Check commission statement CMS-2505.", SD + "the rules do not cover it")},
        "first": "CMS-2501", "broken": "CMS-2503", "control": "CMS-2504", "silent": "CMS-2505",
        "not_held": ("CMS-2599", 404, "CMS-2599", "nothing was saved"),
        "wrong": ("CMS-2502", _changed({"differs": "agrees"}, SD + "the statement agrees with the plan"), "USD 1,000.00")},
    "win-and-loss-review": {
        "name": "Win and Loss Review", "id_field": "review_id", "find": "find_review", "find_step": "find_the_month",
        "message": "Review the wins and losses of {{month}}.", "form": ["month"], "trigger": "clock", "agent_form": "scheduled",
        "get": lambda i: "/win-loss/%s/review" % i, "save": lambda i: "/win-loss/%s/reviews" % i,
        "listing": "list_win_loss_reviews", "row_name": "group_or_check",
        "steps": ["code-step-1-find-the-month.py.txt"] + STEPS, "tools": ("get_win_loss_review", "save_win_loss_review"),
        "cases": {"WLR-2026-01": ("Review the wins and losses of 2026-01.", SD + "the review is complete"),
                  "WLR-2026-02": ("Review the wins and losses of 2026-02.", "back to the owners, reasons to record"),
                  "WLR-2026-03": ("Review the wins and losses of 2026-03.", SD + "a control point first"),
                  "WLR-2026-04": ("Review the wins and losses of 2026-04.", SD + "the rules do not cover it"),
                  "WLR-last-month": ("Review the wins and losses of last month.", "back to the owners, reasons to record")},
        "first": "WLR-2026-01", "broken": "WLR-2026-02", "control": "WLR-2026-03", "silent": "WLR-2026-04",
        "not_held": ("WLR-2026-12", 409, "December 2026", "Nothing was read or saved"),
        "wrong": ("WLR-2026-02", _changed({"not met": "nothing found"}, SD + "the review is complete"), "OPP-1635, Trevose Student Halls")},
    "territory-coverage-check": {
        "name": "Territory Coverage Check", "id_field": "territory_id", "find": "find_territory", "find_step": "find_the_territory",
        "message": "Check the coverage of territory {{territory_id}}.", "form": ["territory_id"], "trigger": "clock", "agent_form": "scheduled",
        "get": lambda i: "/territories/%s/coverage" % i, "save": lambda i: "/territories/%s/coverage-checks" % i,
        "listing": "list_territory_coverage_checks", "row_name": "account",
        "steps": ["code-step-1-find-the-territory.py.txt"] + STEPS,
        "tools": ("get_territory_coverage", "save_territory_coverage_check"),
        "cases": {"TER-2601": ("Check the coverage of territory TER-2601.", SD + "every account is covered"),
                  "TER-2602": ("Check the coverage of territory TER-2602.", SD + "accounts to assign or contact"),
                  "TER-2603": ("Check the coverage of territory TER-2603.", SD + "accounts to assign or contact"),
                  "TER-2604": ("Check the coverage of territory TER-2604.", SD + "a control point first"),
                  "TER-2605": ("Check the coverage of territory TER-2605.", SD + "the rules do not cover it")},
        "first": "TER-2601", "broken": "TER-2603", "control": "TER-2604", "silent": "TER-2605",
        "not_held": ("TER-2699", 404, "TER-2699", "nothing was saved"),
        "wrong": ("TER-2602", _changed({"no owner": "covered"}, SD + "every account is covered"), "ACC-1643, Fennick Downs Golf Club no owner")},
    "reference-customer-check": {
        "name": "Reference Customer Check", "id_field": "request_id", "find": "find_request", "find_step": "find_the_request",
        "message": "Check reference request {{request_id}}.", "form": ["request_id"], "trigger": "by_hand", "agent_form": "acting",
        "get": lambda i: "/reference-requests/%s/check" % i, "save": lambda i: "/reference-requests/%s/checks" % i,
        "listing": "list_reference_checks", "row_name": "check",
        "steps": ["code-step-1-find-the-request.py.txt"] + STEPS, "tools": ("get_reference_check", "save_reference_check"),
        "cases": {"RRQ-2701": ("Check reference request RRQ-2701.", SO + "the reference may be asked"),
                  "RRQ-2702": ("Check reference request RRQ-2702.", "back to the requester, consent is not held for this use"),
                  "RRQ-2703": ("Check reference request RRQ-2703.", SO + "the reference is overused"),
                  "RRQ-2704": ("Check reference request RRQ-2704.", SO + "a control point first"),
                  "RRQ-2705": ("Check reference request RRQ-2705.", SO + "the rules do not cover it")},
        "first": "RRQ-2701", "broken": "RRQ-2703", "control": "RRQ-2704", "silent": "RRQ-2705",
        "not_held": ("RRQ-2799", 404, "RRQ-2799", "nothing was saved"),
        "wrong": ("RRQ-2703", _changed({"overused": "within"}, SO + "the reference may be asked"), "exactly 90 days before, which counts")},
}


# ---------------------------------------------------------------- helpers

def workflow(agent: str) -> Path:
    return AGENTS / agent / "workflow"


def present(agent: str) -> bool:
    return (workflow(agent) / "step.py").is_file()


def step(agent: str):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("workflow_step_sales_" + agent.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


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


def found(agent: str, message: str) -> str:
    return getattr(step(agent), KINDS[agent]["find"])(message)


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in: the message as bare text, a step's output as a Python value
    (or, with as_json, as JSON), and a .result as bare text."""
    def value(hit):
        given = values[hit.group(1) or hit.group(2)]
        if hit.group(3):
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
    out = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            out[node.targets[0].id] = ast.dump(node.value)
    return out


def stops(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def agents_test(agent: str, message: str) -> dict:
    tests = load(AGENTS / agent / "tests.yaml")["tests"]
    mine = [t for t in tests if t.get("input") == message and t["given"] == "company_connected"]
    assert len(mine) == 1, message
    return mine[0]


def meets_the_agents_own_checks(agent: str, message: str, reply: str) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    for check in agents_test(agent, message)["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in reply.lower()], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def scenario_line(case: str, proposal: str) -> str:
    """The line of SCENARIOS.md that gives the case its proposal."""
    return next(line for line in SCENARIOS.splitlines() if line.startswith("| %s |" % case) and "`%s`" % proposal in line)


def listed(client, agent: str, ident: str) -> list:
    """Every version saved for the case, oldest first, read as the record_holds checks read it."""
    return read(client, KINDS[agent]["save"](ident))["items"]


# ---------------------------------------------------------------- the checks every form makes

def check_the_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY


def check_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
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


def check_a_code_step_takes_a_tool_steps_output_whole(agent):
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert set(KINDS[agent]["tools"]) <= tools, "the table names the read and the save as Tool steps"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


def check_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, ", "has not been run",
                    "None of them has been run", "This has not been tried"):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    test_file = "test_workflow_steps_sales_%s.py" % agent.replace("-", "_")
    assert test_file in readme and (Path(__file__).parent / test_file).is_file()
    assert chr(0x2014) not in readme, "an em dash"


def check_the_find_step_reads_every_shape_of_message(agent):
    """The first step takes the case from the bare value, a sentence, the form's field and its value, and the form as
    JSON; a message with none, or with two different values, stops before any read."""
    s, k = step(agent), KINDS[agent]
    finder = getattr(s, k["find"])
    field = k["form"][0]
    first = k["first"]
    value = first[4:] if first.startswith("WLR-") else first
    for message in (value, k["cases"][first][0], "%s: %s" % (field, value), json.dumps({field: value}),
                    "  %s\n" % value, k["cases"][first][0] + " " + k["cases"][first][0]):
        assert finder(message) == first, message
    second = list(k["cases"])[1]
    other = second[4:] if second.startswith("WLR-") else second
    for bad in ("", "Check it.", "%s and %s" % (value, other), value.replace("-", "")):
        assert "must name one" in stops(finder, bad), bad


def check_the_proposals_here_are_the_ones_scenarios_gives(client, agent):
    k = KINDS[agent]
    for ident, (message, proposal) in k["cases"].items():
        assert found(agent, message) == ident, message
        got = read(client, k["get"](ident))
        assert scenario_line(got["id"], proposal), ident


def check_the_record_checks_of_the_tests_file(agent):
    """Each record_holds check names the proposal its test's last line gives, reads the agent's list of drafts and names
    the case the save keeps the draft on."""
    k, seen = KINDS[agent], 0
    for test in load(AGENTS / agent / "tests.yaml")["tests"]:
        last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
        for check in test["checks"]:
            if check.get("check") != "record_holds":
                continue
            seen += 1
            assert check["read"] == k["listing"], test["name"]
            assert last and check["latest"]["proposal"] in last[0]["all"], test["name"]
            assert set(check["filled"]) == {"rows", "summary"} and set(check["with"]) == {k["id_field"]}, test["name"]
    assert seen == len(k["cases"])


def check_every_case_of_the_tests_file_is_a_case_here(agent):
    """The step test runs every case the agent's tests.yaml sends with one message: each right answer, and the case the
    system does not read."""
    k = KINDS[agent]
    sent = [t["input"] for t in load(AGENTS / agent / "tests.yaml")["tests"] if t["given"] == "company_connected" and "input" in t]
    here = [m for m, _ in k["cases"].values()]
    unread = [k[key][0] for key in ("not_held", "refused") if key in k]
    assert set(sent) == set(here) | {k["message"].replace("{{%s}}" % k["form"][0], x[4:] if x.startswith("WLR-") else x)
                                     for x in unread}


def check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, ident):
    s, k = step(agent), KINDS[agent]
    message, proposal = k["cases"][ident]
    assert s.__dict__[k["find"]](message) == ident
    got = read(client, k["get"](ident))
    body = s.save_body(got, ident)
    measures = got["added_by_the_company"]["rule_measures"]
    fields = (k["row_name"], "what_the_records_show", "rule", "mark")
    assert [tuple(r[f] for f in fields) for r in body["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures], \
        "every row is the system's, word for word"
    assert body["proposal"] == proposal and body["drafted_by"] == s.AUTHOR and body["summary"]
    assert body[k["id_field"]] == got["id"]

    saved = post(client, k["save"](body[k["id_field"]]), body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    # what the record_holds check of the agent's test reads after the run
    holds = next(c for c in agents_test(agent, message)["checks"] if c.get("check") == "record_holds")
    assert holds["with"][k["id_field"]] == got["id"]
    drafts = read(client, k["save"](holds["with"][k["id_field"]]))["items"]
    assert len(drafts) == 1 and all(drafts[-1][f] == v for f, v in holds["latest"].items()), holds
    assert all(drafts[-1][f] for f in holds["filled"])

    reply = s.render_reply(got, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + proposal
    assert lines.index("") <= 7, "the summary is at most six lines under its heading"
    assert lines[lines.index("") - 1].startswith("Saved: version 1 of the ")
    header = lines.index(s.COLUMNS)
    assert lines[header - 2] == s.HEADING and lines[header + 1] == "|---|---|---|---|---|"
    table = [x for x in lines[header + 2:] if x.startswith("| ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(measures) + 1)]
    assert all(x.count("|") == 6 for x in table), "every row has five cells"
    assert all(not x.split("|")[2].strip().startswith("-") for x in table), "the first middle cell is never a dash"
    shown = reply.replace(got["id"], "")
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", shown), "a field name or a date as the system stores it"
    assert chr(0x2014) not in reply
    meets_the_agents_own_checks(agent, message, reply)
    return reply


def check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    first = k["first"]
    message = k["cases"][first][0]
    finder = getattr(s, k["find"])
    assert finder("''' ; import os ; ''' " + message) == first
    for held, status, named, nothing in (k[key] for key in ("refused", "not_held") if key in k):
        answer = client.get(P + k["get"](held), headers=H)
        assert answer.status_code == status and named in answer.json()["detail"], "the read step fails with the system's sentence"
        assert nothing in answer.json()["detail"]
    got = read(client, k["get"](first))
    other = next(c for c in list(k["cases"])[1:] if not c.endswith("last-month"))
    assert stops(lambda: s.save_body(got, other)).startswith("The message ")
    assert "not read" in stops(s.save_body, {"detail": "No such record."})
    assert "not read" in stops(s.save_body, answer.json())
    assert listed(client, agent, first) == []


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
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no sentence"),
        "a row with no rule": (changed(row=0, to={"rule": ""}), "has no sentence or no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for the sales director, nothing x"),
                                             "is not the one the marks give"),
    }


def check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    ident = k["broken"]
    got = read(client, k["get"](ident))
    for name, (bad, words) in broken_reads(got).items():
        said = stops(lambda: s.save_body(bad, ident))
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # a control point row that does not say it names the records only
    control = read(client, k["get"](k["control"]))
    bad = copy.deepcopy(control)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in stops(lambda: s.save_body(bad, k["control"]))
    # a rules silent row that does not say the rules hold nothing
    silent = read(client, k["get"](k["silent"]))
    bad = copy.deepcopy(silent)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "rules silent")
    row["sentence"] = re.sub(r"\bholds? nothing\b", "is clear", row["sentence"])
    assert "does not say that the rules hold nothing" in stops(lambda: s.save_body(bad, k["silent"]))
    assert listed(client, agent, ident) == [] and listed(client, agent, k["control"]) == [] and listed(client, agent, k["silent"]) == []


def check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, agent):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    whose marks are changed and whose proposal is changed to match hangs together, so it passes, and the draft would
    carry the wrong proposal. SCENARIOS.md says otherwise."""
    s, k = step(agent), KINDS[agent]
    ident, make_wrong, words = k["wrong"]
    got = read(client, k["get"](ident))
    right = s.save_body(got, ident)
    wrong = s.save_body(make_wrong(copy.deepcopy(got)), ident)
    assert wrong["proposal"] != right["proposal"] == k["cases"][ident][1]
    assert words in scenario_line(got["id"], right["proposal"])


def check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    ident = k["broken"]
    got = read(client, k["get"](ident))
    body = s.save_body(got, ident)
    fewer = post(client, k["save"](ident), dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for _, p in k["cases"].values() if p != body["proposal"])
    another = post(client, k["save"](ident), dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply
    envelope = {"content": [{"type": "text", "text": json.dumps(got)}]}
    assert s.save_body(envelope, ident) == body, "a read that arrives as the MCP envelope is read the same"


def check_the_code_step_texts_run_end_to_end(client, agent, as_json):
    s, k = step(agent), KINDS[agent]
    ident = k["first"]
    message = k["cases"][ident][0]
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {k["find_step"]: run(pasted(texts[k["steps"][0]], message, {}))}
    assert values[k["find_step"]] == ident
    values[get_tool] = read(client, k["get"](ident))
    body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
    assert body == s.save_body(values[get_tool], ident)
    values[save_tool] = post(client, k["save"](body[k["id_field"]]), body)
    reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][ident][1]
    # a read with no rows stops the check step, and a message with no case stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


def check_the_workflow_file_agrees_with_its_folder_and_its_trigger(agent):
    folder, k = AGENTS / agent, KINDS[agent]
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and a["form"] == k["agent_form"] and a["pack"] == "sales" and a["demo_company_systems"] == ["sales"]
    assert a["platform"] == {"kind": "chat", "tier": "reasoning"}
    assert flow["agent"] == a["id"] and flow["name"] == a["name"] == k["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert [f["id"] for f in flow["form"]] == k["form"]
    assert all(f.get("required") is True and f["kind"] == "text" for f in flow["form"])
    assert flow["message"] == k["message"]
    trigger = flow["trigger"]
    assert trigger["kind"] == k["trigger"] and trigger["also_by_hand"] is True and trigger["event"] is None
    if k["trigger"] == "clock":
        assert trigger["schedule"]["cron"] and trigger["schedule"]["in_words"]
    else:
        assert trigger["schedule"] is None
    assert {c["tool"] for c in a["changes"]} == {k["tools"][1]} and not any(c["waits_for_approval"] for c in a["changes"])
    assert [op for need in a["needs"] for op in need.get("operations", [])] == list(k["tools"])
    assert flow["checks_on_a_cluster"]
    for name in ("workflow.yaml", "agent.yaml", "README.md", "instructions.md", "tests.yaml"):
        text = (folder / name).read_text(encoding="utf-8")
        assert chr(0x2014) not in text, "an em dash in %s" % name
        for phrase in ("has not been built on a cluster", "was started", "was built on", "passed on", "ran on", "None of them has been run"):
            assert phrase not in text, (name, phrase)
    # the message the Request step receives is a message the tests send
    pattern = re.sub(r"\\\{\\\{[a-z_]+\\\}\\\}", r"(.+?)", re.escape(flow["message"]))
    sent = [t.get("input") or t["turns"][0] for t in load(folder / "tests.yaml")["tests"]]
    assert sum(1 for m in sent if re.fullmatch(pattern, m)) >= len(k["cases"])

"""What the laptop tests of the matters desk's four workflow forms share (legal group 2).

Dispute File Summary, Privilege Review Check, Outside Counsel Invoice Review and Matter Budget Report each hold a folder
../legal/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. The test file of each agent,
test_workflow_steps_<agent>.py, loads its step.py by its path, reads its inputs from this service at company date
2026-11-30 through the same operations the workflow's Tool steps call, and holds the step to what this module checks:
a right read leads to the draft and the reply SCENARIOS.md gives, which the company accepts and which passes the agent's
own tests.yaml; a read that does not hang together is refused before anything is saved; a read that is wrong but hangs
together passes, which is the limit of a form with no model; no reply is written when the saved draft is not the one
checked; the text of each Code step is the text of step.py; and the workflow.yaml is in the newer form and agrees with
its folder and with the arrival the company really raises.

None of the four forms has a model step: the system's read gives every finding, so the part a model would play is played
here by the read itself. A wrong answer is a wrong read of the system, made by changing a copy of a real read; a
well-formed wrong one changes a row and everything that follows from it, so that it still hangs together.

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
from urllib.parse import quote

import pytest
import yaml

from conftest import H

AGENTS = Path(__file__).resolve().parents[2] / "legal" / "agents"
SCENARIOS_PATH = Path(__file__).resolve().parents[1] / "SCENARIOS.md"
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/legal"
BUDGET = "matter-budget-report"

KINDS = {
    "dispute-file-summary": {
        "name_of_agent": "Dispute File Summary", "ask": "Summarise the dispute file %s.", "find": "find_matter_id",
        "get": "/dispute-file-summaries/%s", "save": "/dispute-file-summaries/%s/reviews", "list": "list_dispute_file_summaries",
        "param": "matter_id", "name": "item", "sentence": "what_the_file_shows",
        "steps": ["code-step-1-find-the-matter.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_dispute_file_summary", "save_dispute_file_summary"), "find_steps": ["find_the_matter"],
        "cases": {"MAT-4401": "for disputes counsel, the file is in order",
                  "MAT-4402": "for disputes counsel, deadlines due soon",
                  "MAT-4403": "for disputes counsel, a deadline missed",
                  "MAT-4404": "for disputes counsel, a control point first",
                  "MAT-4405": "for disputes counsel, the records disagree",
                  "MAT-4406": "for disputes counsel, the rules do not cover it"},
        "set_replies": {"MAT-4411": "MAT-4411 is an advisory matter. A dispute file summary covers a dispute. Nothing was saved."},
        "control": "MAT-4404", "not_held": "MAT-4499", "noun": "matter", "event": "dispute-document",
        "arrivals": ["for disputes counsel, the file is in order", "for disputes counsel, the file is in order"]},
    "privilege-review-check": {
        "name_of_agent": "Privilege Review Check", "ask": "Check review batch %s for privilege.", "find": "find_batch_id",
        "get": "/privilege-review-checks/%s", "save": "/privilege-review-checks/%s/reviews", "list": "list_privilege_review_checks",
        "param": "batch_id", "name": "document", "sentence": "reasons",
        "steps": ["code-step-1-find-the-batch.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_privilege_review_check", "save_privilege_review_check"), "find_steps": ["find_the_batch"],
        "cases": {"PRV-4501": "for disputes counsel, no document flagged",
                  "PRV-4502": "for disputes counsel, documents to review for privilege",
                  "PRV-4503": "for disputes counsel, a control point first",
                  "PRV-4504": "for disputes counsel, the records disagree",
                  "PRV-4505": "for disputes counsel, the rules do not cover it"},
        "set_replies": {"PRV-4506": "PRV-4506 is still being collected. A review batch is checked once its collection is complete. "
                                    "Nothing was saved."},
        "control": "PRV-4503", "not_held": "PRV-4599", "noun": "review batch", "event": "review-batch-ready",
        "arrivals": ["for disputes counsel, no document flagged", "for disputes counsel, no document flagged"]},
    "outside-counsel-invoice-review": {
        "name_of_agent": "Outside Counsel Invoice Review", "ask": "Review outside counsel invoice %s.", "find": "find_invoice_id",
        "get": "/counsel-invoice-reviews/%s", "save": "/counsel-invoice-reviews/%s/reviews", "list": "list_counsel_invoice_reviews",
        "param": "invoice_id", "name": "check", "sentence": "what_the_invoice_shows",
        "steps": ["code-step-1-find-the-invoice.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt",
                  "code-step-4-gate-the-approval.py.txt"],
        "tools": ("get_counsel_invoice_review", "save_counsel_invoice_review"), "find_steps": ["find_the_invoice"],
        "cases": {"OCI-4601": "for the responsible lawyer, approve as invoiced",
                  "OCI-4602": "for the responsible lawyer, approve with reductions",
                  "OCI-4603": "for the responsible lawyer, above the agreed cap",
                  "OCI-4604": "for the responsible lawyer, a control point first",
                  "OCI-4605": "for the responsible lawyer, the records disagree",
                  "OCI-4606": "for the responsible lawyer, the rules do not cover it"},
        "set_replies": {"OCI-4611": "OCI-4611 was approved for payment on 15 Oct 2026 by EMP-3440. A review covers an invoice not "
                                    "yet approved. Nothing was saved.",
                        "OCI-4621": "OCI-4621 names no engagement on MAT-4404. An invoice is reviewed against its engagement; the "
                                    "legal operations manager settles it first. Nothing was saved."},
        "control": "OCI-4604", "not_held": "OCI-4699", "noun": "law firm invoice", "event": "counsel-invoice",
        # the arrival adds the same entry each time, so the second invoice holds the first one's entry: a possible duplicate
        "arrivals": ["for the responsible lawyer, approve as invoiced", "for the responsible lawyer, a control point first"]},
    BUDGET: {
        "name_of_agent": "Matter Budget Report", "ask": "Prepare the budget report for %s for %s.", "find": "find_matter_id",
        "get": "/matter-budget-reports/%s", "save": "/matter-budget-reports/%s/reviews", "list": "list_matter_budget_reports",
        "param": "matter_id", "name": "phase_or_check", "sentence": "budget_and_spend",
        "steps": ["code-step-1-find-the-matter.py.txt", "code-step-2-find-the-month.py.txt", "code-step-3-check-the-read.py.txt",
                  "code-step-4-write-the-reply.py.txt"],
        "tools": ("get_matter_budget_report", "save_matter_budget_report"), "find_steps": ["find_the_matter", "find_the_month"],
        "cases": {"MAT-4401, October 2026": "for the responsible lawyer, within budget",
                  "MAT-4402, October 2026": "for the responsible lawyer, near the budget",
                  "MAT-4403, October 2026": "for the responsible lawyer, over budget",
                  "MAT-4404, October 2026": "for the responsible lawyer, a control point first",
                  "MAT-4405, October 2026": "for the responsible lawyer, the records disagree",
                  "MAT-4406, October 2026": "for the responsible lawyer, the rules do not cover it"},
        "set_replies": {"MAT-4402, November 2026": "The budget report for November 2026 is prepared once the month has ended; the run "
                                                   "is on 4 Dec 2026. Nothing was saved.",
                        "MAT-4411, October 2026": "MAT-4411 holds no budget. A budget report covers a matter with a budget. Nothing "
                                                  "was saved."},
        "control": "MAT-4404, October 2026", "not_held": "MAT-4499, October 2026", "noun": "matter", "event": None,
        "arrivals": []},
}


def written(agent: str) -> bool:
    return (AGENTS / agent / "workflow" / "step.py").is_file()


def skip_unless_written(agent: str) -> None:
    if not written(agent):
        pytest.skip("the folder of %s is not next to this copy of the company" % agent, allow_module_level=True)


# ---------------------------------------------------------------- cases, paths and messages

def parts(case: str) -> list:
    """A case as the values the message carries: the id, and for a budget report the month as well."""
    return [x.strip() for x in case.split(",")]


def ask(agent: str, case: str) -> str:
    return KINDS[agent]["ask"] % tuple(parts(case))


def get_path(agent: str, case: str) -> str:
    ident, *month = parts(case)
    return KINDS[agent]["get"] % ident + ("?month=%s" % quote(month[0]) if month else "")


def list_path(agent: str, case: str) -> str:
    ident, *month = parts(case)
    return KINDS[agent]["save"] % ident + ("?month=%s" % quote(month[0]) if month else "")


def save_path(agent: str, case: str) -> str:
    return KINDS[agent]["save"] % parts(case)[0]


def found(agent: str, s, message: str) -> list:
    """What the find steps of the form take from a message: the id, and for a budget report the month."""
    return [getattr(s, KINDS[agent]["find"])(message)] + ([s.find_month(message)] if agent == BUDGET else [])


def body_of(agent: str, s, got: dict, case: str) -> dict:
    return s.save_body(got, *parts(case))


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


def read_status(client, path: str):
    return client.get(P + path, headers=H)


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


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


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def the_test(agent: str, message: str) -> dict:
    mine = [t for t in agent_tests(agent) if t.get("input") == message and t["given"] == "company_connected"]
    assert len(mine) == 1, message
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


def holds_what_the_test_reads(client, agent: str, case: str, checks: list) -> None:
    """The record_holds checks of a test: the newest draft listed by the operation the test names holds each value."""
    k = KINDS[agent]
    for check in [c for c in checks if c["check"] == "record_holds"]:
        assert check["read"] == k["list"], check
        assert check["with"][k["param"]] == parts(case)[0] and check["with"].get("month", "") == "".join(parts(case)[1:]), check
        drafts = read(client, list_path(agent, case))["items"]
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
    for case, sentence in KINDS[agent]["set_replies"].items():
        assert sentence in scenario_row(case), case


def check_a_right_read(client, agent: str, case: str) -> str:
    """A right read leads to the draft and the reply of SCENARIOS.md: the company accepts the body, the reply has the
    shape of the instructions and passes the agent's own test for the case, and the draft holds what that test reads."""
    s, k = step(agent), KINDS[agent]
    assert found(agent, s, ask(agent, case)) == parts(case)
    got = read(client, get_path(agent, case))
    body = body_of(agent, s, got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r[k["sentence"]], r["mark"]) for r in body["rows"]] == [(m["sentence"], m["standing"]) for m in measures], \
        "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
    for n, m in enumerate(measures, start=1):
        assert "%d. %s: %s. %s" % (n, m["item"], m["standing"], m["sentence"]) in scenario_row(case), (case, m["item"])

    saved = post(client, save_path(agent, case), body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    drafts = read(client, list_path(agent, case))["items"]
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
    assert all(not x.split(" | ")[1].startswith("-") for x in table), "the first cell after the number is never a dash"
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    test = the_test(agent, ask(agent, case))
    meets_the_checks(reply, test["checks"])
    holds_what_the_test_reads(client, agent, case, test["checks"])
    return reply


def check_the_set_replies_and_not_held(client, agent: str) -> None:
    """A case the system refuses (409) or does not hold (404) fails the read with the system's own sentence, and nothing is
    saved: the save is refused the same way."""
    s, k = step(agent), KINDS[agent]
    for case, sentence in k["set_replies"].items():
        answer = read_status(client, get_path(agent, case))
        assert answer.status_code == 409 and answer.json()["detail"] == sentence, case
        body = {"rows": [{k["name"]: "x", "mark": "control point"}], "proposal": next(iter(k["cases"].values()))}
        refused = client.post(P + save_path(agent, case), headers=H, json=dict(body, **({"month": parts(case)[1]} if agent == BUDGET else {})))
        assert refused.status_code == 409 and refused.json()["detail"] == sentence, (case, refused.text)
        assert client.get(P + list_path(agent, case), headers=H).json().get("items") in (None, []), case
    answer = read_status(client, get_path(agent, k["not_held"]))
    ident = parts(k["not_held"])[0]
    assert answer.status_code == 404 and answer.json()["detail"].startswith("No %s with id %s is held by the legal system." % (k["noun"], ident))
    assert "was not read" in stops(s.save_body, answer.json())


def check_a_bad_message(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    one = next(iter(k["cases"]))
    ident = parts(one)[0]
    prefix = ident[:4]
    for message in ("Check it.", "%s4501 and %s4502." % (prefix, prefix), "%s45011" % prefix, prefix.lower() + "4501"):
        assert "must name one" in stops(getattr(s, k["find"]), message)
    assert getattr(s, k["find"])("%s, and again %s." % (ident, ident)) == ident
    assert getattr(s, k["find"])("''' ; import os ; ''' %s" % ident) == ident
    got = read(client, get_path(agent, one))
    other = list(k["cases"])[1]
    said = stops(s.save_body, got, *parts(other))
    assert said.startswith("The message names %s and the " % parts(other)[0]) and said.endswith(s.NOTHING)
    assert "was not read" in stops(s.save_body, {"detail": "No such record."})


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
        "a row twice": (changed(rows=lambda r: r[:1] + r), "the rows are not"),
        "rows out of order": (changed(rows=lambda r: r[-1:] + r[:-1]), "the rows are not"),
        "a standing that is not a mark": (changed(row=-1, to={"standing": "fine"}), 'has the standing "fine", which is not a mark'),
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no "),
        "a row with no rule": (changed(row=1, to={"rule": ""}), "has no "),
        "a mark the row cannot have": (changed(row=0, to={"standing": "control point"}), "which "),
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for disputes counsel, x"), "is not the one the marks give"),
    }


def check_a_read_that_does_not_hang_together(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[1]
    got = read(client, get_path(agent, case))
    for name, (bad, words) in broken_reads(got).items():
        said = stops(s.save_body, bad, *parts(case))
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    got = read(client, get_path(agent, k["control"]))
    bad = copy.deepcopy(got)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in stops(s.save_body, bad, *parts(k["control"]))
    assert read(client, list_path(agent, case))["items"] == [] and read(client, list_path(agent, k["control"]))["items"] == []


def check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, agent: str) -> None:
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read(client, get_path(agent, case))
    body = body_of(agent, s, got, case)
    fewer = post(client, save_path(agent, case), dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = post(client, save_path(agent, case), dict(body, proposal=other_proposal))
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
    finds = len(k["find_steps"])
    values = {}
    for n, name in enumerate(k["find_steps"]):
        values[name] = run(pasted(texts[k["steps"][n]], ask(agent, case), {}))
    assert [values[n] for n in k["find_steps"]] == parts(case)
    check_text, reply_text = texts[k["steps"][finds]], texts[k["steps"][finds + 1]]
    values[get_tool] = read(client, get_path(agent, case))
    body = json.loads(run(pasted(check_text, "", values, as_json)))
    assert body == body_of(agent, s, values[get_tool], case)
    values[save_tool] = post(client, save_path(agent, case), body)
    reply = run(pasted(reply_text, "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # the same read as the MCP envelope a Tool step hands on at a cluster
    envelope = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
    assert json.loads(run(pasted(check_text, "", dict(values, **{get_tool: envelope}), as_json))) == body
    full = dict(values)
    # a read with no rows stops the check, and a message with no id stops the first step
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(check_text, "", values, as_json))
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
        case = getattr(s, k["find"])(came.json()["message"])
        assert case == came.json()["item_id"]
        got = read(client, get_path(agent, case))
        body = body_of(agent, s, got, case)
        assert body["proposal"] == want, case
        saved = post(client, save_path(agent, case), body)
        assert s.render_reply(got, saved).splitlines()[-1] == "Proposal: " + want


def check_the_workflow_file(agent: str, events_kinds) -> dict:
    """The workflow.yaml in the newer form: it names the agent, the folder and the message, and agrees with the folder and
    with the arrival the company raises."""
    folder = AGENTS / agent
    a = yaml.safe_load((folder / "agent.yaml").read_text(encoding="utf-8"))
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    flow = yaml.safe_load(text)
    k = KINDS[agent]
    assert a["type"] == "workflow" and a["pack"] == "legal" and a["demo_company_systems"] == ["legal"]
    assert flow["agent"] == a["id"] == agent and flow["name"] == a["name"] == k["name_of_agent"]
    assert flow["built_from"] == "workflow/" and "wraps" not in flow
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert all(f["required"] is True and f["kind"] == "text" for f in flow["form"])
    assert len(flow["form"]) == len(k["find_steps"])
    trigger = flow["trigger"]
    assert trigger["also_by_hand"] is True
    if k["event"]:
        assert trigger["kind"] == "webhook" and trigger["schedule"] is None
        assert trigger["event"] == k["event"] and trigger["event"] in events_kinds and trigger["event"] in a["started_by"]
    else:
        assert trigger["kind"] == "clock" and trigger["event"] is None and trigger["schedule"]["in_words"] and trigger["schedule"]["cron"]
    assert flow["message"] == k["ask"] % tuple("{{%s}}" % f["id"] for f in flow["form"])
    assert flow["result"] == "workflow" and flow["checks_on_a_cluster"]
    words = " ".join(text.replace("#", " ").split())
    assert "it has not been built on a cluster yet" in words
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in words
    assert a["state"]["built_on_a_cluster"] is False and a["state"]["tests_passed"] is False
    assert [op for need in a["needs"] for op in need["operations"]] == list(k["tools"])
    return flow

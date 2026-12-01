"""What the laptop tests of the legal front door desk's workflow forms share (legal group 3).

Legal Request Triage, Data Subject Request Preparation and IP Renewal Check each hold a folder
../legal/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. The tests
(test_workflow_steps_legal_front.py) load each step.py by its path, read its inputs from this service at company date
2026-11-30 through the same operations the workflow's Tool steps call, and hold the step to three things: a right read
leads to the draft and the reply scenarios/legal-front.md gives, a read that does not hang together is refused before
anything is saved, and the text of each Code step is the text of step.py. The desk's tests (test_desk_legal_front.py)
use the same helpers.

None of the three forms has a model step: the system's read gives every finding, so no model runs. The part a model
would play is played by changed copies of real reads: wrong reads that the code must refuse, and one well-formed read
that is wrong, which the code cannot tell from a right one (the limit of the form, held on purpose).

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

AGENTS = Path(__file__).resolve().parents[2] / "legal" / "agents"
SCENARIOS = (Path(__file__).resolve().parents[1] / "scenarios" / "legal-front.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/legal"
OM = "for the legal operations manager, "
PC = "for privacy counsel, "
IC = "for IP counsel, "


def _wrong_triage(got):
    """LRQ-9501's contract review of exactly USD 250,000.00 sent to the general counsel: the rule that must not fire,
    fired. The owner is not a mark, so the marks and the proposal stay as they were."""
    row = next(r for r in got["added_by_the_company"]["rule_measures"] if r["item"] == "Owner")
    row["sentence"] = ("EMP-3440 Ottilie Brackenbury, general counsel: a contract review of USD 250,000.00 a year, at the "
                       "limit, goes to the general counsel.")
    row["facts"] = {"owner_id": "EMP-3440"}
    return got


def _wrong_dsr(got):
    """DSR-4803's due date exactly 7 days ahead called within time: the rule that must not fire, fired. The withholdings
    keep the proposal as it was."""
    row = next(r for r in got["added_by_the_company"]["rule_measures"] if r["item"] == "Due date")
    row["standing"] = "within time"
    row["sentence"] = row["sentence"].replace(", exactly 7 days.", ".")
    return got


def _wrong_ip(got):
    """IPR-4901 at exactly 90 days called nothing due, with the proposal changed to match: the rule that must not fire,
    fired."""
    row = got["added_by_the_company"]["rule_measures"][0]
    row["standing"] = "nothing due"
    row["sentence"] = row["sentence"].replace(", exactly 90 days, renew due.", ", nothing due.")
    got["added_by_the_company"]["proposal_the_rules_give"] = IC + "nothing due"
    return got


KINDS = {
    "legal-request-triage": {
        "name": "Legal Request Triage", "id_field": "request_id", "find": "find_request_id", "find_step": "find_the_request",
        "message": "Triage legal request {{request_id}}.", "form": ["request_id"], "form_kind": "event-triggered",
        "trigger": ("webhook", "legal-request"), "kind_word": "Triage legal request ",
        "get": lambda i: "/request-triages/%s" % i, "save": lambda i: "/request-triages/%s/reviews" % i,
        "listing": "list_legal_request_triages", "row_fields": ("check", "what_the_request_shows", "rule", "mark"),
        "steps": ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_legal_request_triage", "save_legal_request_triage"),
        "cases": {"LRQ-9501": ("Triage legal request LRQ-9501.", OM + "assign as proposed"),
                  "LRQ-9502": ("Triage legal request LRQ-9502.", "back to the requester, information missing"),
                  "LRQ-9503": ("Triage legal request LRQ-9503.", OM + "a control point first"),
                  "LRQ-9504": ("Triage legal request LRQ-9504.", OM + "the records disagree"),
                  "LRQ-9505": ("Triage legal request LRQ-9505.", OM + "the rules do not cover it")},
        "first": "LRQ-9501", "broken": "LRQ-9504", "control": "LRQ-9503", "not_held": "LRQ-9599",
        "wrong": ("LRQ-9501", _wrong_triage, "up to and including USD 250,000.00, goes to commercial counsel")},
    "data-subject-request-preparation": {
        "name": "Data Subject Request Preparation", "id_field": "request_id", "find": "find_request_id",
        "find_step": "find_the_request", "message": "Prepare data subject request {{request_id}}.", "form": ["request_id"],
        "form_kind": "event-triggered", "trigger": ("webhook", "data-subject-request"), "kind_word": "Prepare data subject request ",
        "get": lambda i: "/data-subject-request-checks/%s" % i, "save": lambda i: "/data-subject-request-checks/%s/reviews" % i,
        "listing": "list_data_subject_request_checks", "row_fields": ("check", "what_the_records_show", "rule", "mark"),
        "steps": ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_data_subject_request_check", "save_data_subject_request_check"),
        "cases": {"DSR-4801": ("Prepare data subject request DSR-4801.", PC + "ready to reply"),
                  "DSR-4802": ("Prepare data subject request DSR-4802.", "back to the privacy team, identity first"),
                  "DSR-4803": ("Prepare data subject request DSR-4803.", PC + "withholdings to decide"),
                  "DSR-4804": ("Prepare data subject request DSR-4804.", PC + "a control point first"),
                  "DSR-4805": ("Prepare data subject request DSR-4805.", PC + "the records disagree"),
                  "DSR-4806": ("Prepare data subject request DSR-4806.", PC + "the rules do not cover it"),
                  "DSR-4807": ("Prepare data subject request DSR-4807.", PC + "withholdings to decide")},
        "first": "DSR-4801", "broken": "DSR-4805", "control": "DSR-4804", "not_held": "DSR-4899",
        "wrong": ("DSR-4803", _wrong_dsr, "7 days ahead, exactly 7 days")},
    "ip-renewal-check": {
        "name": "IP Renewal Check", "id_field": "right", "find": "find_right", "find_step": "find_the_right",
        "message": "Prepare the IP renewal check for {{right}}.", "form": ["right"], "form_kind": "scheduled",
        "trigger": ("clock", None), "kind_word": "Prepare the IP renewal check for ",
        "get": lambda i: "/ip-renewal-check?right=%s" % i, "save": lambda i: "/ip-renewal-check/reviews",
        "listing": "list_ip_renewal_checks", "row_fields": ("right", "owner_and_territory", "renewal_date", "mark"),
        "steps": ["code-step-1-find-the-right.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_ip_renewal_check", "save_ip_renewal_check"),
        "cases": {"IPR-4901": ("Prepare the IP renewal check for IPR-4901.", IC + "renewals to instruct"),
                  "IPR-4902": ("Prepare the IP renewal check for IPR-4902.", IC + "renewals to instruct"),
                  "IPR-4903": ("Prepare the IP renewal check for IPR-4903.", IC + "a renewal in its grace period"),
                  "IPR-4904": ("Prepare the IP renewal check for IPR-4904.", IC + "a control point first"),
                  "IPR-4905": ("Prepare the IP renewal check for IPR-4905.", IC + "the records disagree"),
                  "IPR-4906": ("Prepare the IP renewal check for IPR-4906.", IC + "the rules do not cover it"),
                  "IPR-4907": ("Prepare the IP renewal check for IPR-4907.", IC + "nothing due"),
                  "today": ("Prepare the IP renewal check for today.", IC + "the rules do not cover it")},
        "first": "IPR-4901", "broken": "today", "control": "IPR-4904", "not_held": "IPR-4999",
        "wrong": ("IPR-4901", _wrong_ip, "exactly 90 days, renew due")},
}


# ---------------------------------------------------------------- helpers

def workflow(agent: str) -> Path:
    return AGENTS / agent / "workflow"


def present(agent: str) -> bool:
    return (workflow(agent) / "step.py").is_file()


def step(agent: str):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("workflow_step_legal_" + agent.replace("-", "_"), path)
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


def save_path(agent: str, body: dict) -> str:
    return KINDS[agent]["save"](body.get(KINDS[agent]["id_field"]))


def listing_path(agent: str, ident: str) -> str:
    """Where the record_holds check reads the drafts saved for a case."""
    if agent == "ip-renewal-check":
        return "/ip-renewal-check/reviews?right=%s" % ident
    return KINDS[agent]["save"](ident)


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
    """The line of scenarios/legal-front.md that gives the case its proposal."""
    return next(line for line in SCENARIOS.splitlines() if line.startswith("| %s |" % case) and "`%s`" % proposal in line)


def listed(client, agent: str, ident: str) -> list:
    """Every version saved for the case, oldest first, read as the record_holds checks read it."""
    return read(client, listing_path(agent, ident))["items"]


def measures_as_rows(agent: str, got: dict) -> list:
    """The system's rows as the save sends them, field by field."""
    if agent == "ip-renewal-check":
        return [(m["item"], m["source"], m["sentence"], m["standing"]) for m in got["added_by_the_company"]["rule_measures"]]
    return [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in got["added_by_the_company"]["rule_measures"]]


def record_id(agent: str, got: dict) -> str:
    return got["check_id"] if agent == "ip-renewal-check" else got["id"]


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


def check_the_readme_names_every_code_step_and_says_how_far_it_was_run(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, "):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    test_file = "test_workflow_steps_legal_front.py"
    assert test_file in readme and (Path(__file__).parent / test_file).is_file()
    assert chr(0x2014) not in readme, "an em dash"


def check_the_proposals_here_are_the_ones_scenarios_gives(client, agent):
    k = KINDS[agent]
    for ident, (message, proposal) in k["cases"].items():
        assert getattr(step(agent), k["find"])(message) == ident, message
        read(client, k["get"](ident))
        assert scenario_line(ident, proposal), ident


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


def check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, ident):
    s, k = step(agent), KINDS[agent]
    message, proposal = k["cases"][ident]
    assert getattr(s, k["find"])(message) == ident
    got = read(client, k["get"](ident))
    body = s.save_body(got, ident)
    assert [tuple(r[f] for f in k["row_fields"]) for r in body["rows"]] == measures_as_rows(agent, got), \
        "every row is the system's, word for word"
    assert body["proposal"] == proposal and body["drafted_by"] == s.AUTHOR and body["summary"]

    saved = post(client, save_path(agent, body), body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    # what the record_holds check of the agent's test reads after the run
    holds = next(c for c in agents_test(agent, message)["checks"] if c.get("check") == "record_holds")
    drafts = listed(client, agent, holds["with"][k["id_field"]])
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
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(body["rows"]) + 1)]
    assert all(x.count("|") == 6 for x in table), "every row has five cells"
    assert all(not x.split("|")[2].strip().startswith("-") for x in table), "the first middle cell is never a dash"
    shown = reply.replace(record_id(agent, got), "")
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", shown), "a field name or a date as the system stores it"
    meets_the_agents_own_checks(agent, message, reply)
    return reply


def check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    first = k["first"]
    message = k["cases"][first][0]
    finder = getattr(s, k["find"])
    assert finder(message + " " + message) == first
    assert finder("''' ; import os ; ''' " + message) == first
    for bad in ("Check it.", message.replace("-", ""), message + " " + message.replace(first[-1], "8")):
        assert "must name one" in stops(finder, bad)
    answer = client.get(P + k["get"](k["not_held"]), headers=H)
    assert answer.status_code == 404 and k["not_held"] in answer.json()["detail"], "the read step fails with the system's sentence"
    assert "is held by the legal system" in answer.json()["detail"]
    got = read(client, k["get"](first))
    other = next(c for c in list(k["cases"])[1:])
    assert stops(lambda: s.save_body(got, other)).startswith("The message ")
    assert "not read" in stops(s.save_body, {"detail": "No such record."})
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
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for counsel, nothing x"), "is not the one the marks give"),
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
    assert listed(client, agent, ident) == [] and listed(client, agent, k["control"]) == []


def check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, agent):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read in
    which the rule that must not fire has fired, and whose marks and proposal still agree, hangs together, so it passes,
    and the draft would carry the wrong row. scenarios/legal-front.md says otherwise. The body is posted, and the
    company accepts it: the save checks the words of the marks and the proposal, not whether they are right."""
    s, k = step(agent), KINDS[agent]
    ident, make_wrong, words = k["wrong"]
    got = read(client, k["get"](ident))
    right = s.save_body(got, ident)
    wrong = s.save_body(make_wrong(copy.deepcopy(got)), ident)
    assert wrong != right and words in json.dumps(right) and words not in json.dumps(wrong)
    assert words in scenario_line(ident, right["proposal"])
    assert post(client, save_path(agent, wrong), wrong)["applied"] is True


def check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    ident = k["broken"]
    got = read(client, k["get"](ident))
    body = s.save_body(got, ident)
    fewer = post(client, save_path(agent, body), dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for _, p in k["cases"].values() if p != body["proposal"])
    another = post(client, save_path(agent, body), dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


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
    values[save_tool] = post(client, save_path(agent, body), body)
    reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][ident][1]
    # an MCP tool's output, as a cluster hands it on, is read the same way
    wrapped = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
    assert json.loads(run(pasted(texts[k["steps"][1]], "", dict(values, **{get_tool: wrapped}), as_json)))["rows"] == body["rows"]
    # a read with no rows stops the check step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


def check_the_workflow_file_agrees_with_its_folder_and_its_trigger(agent):
    folder, k = AGENTS / agent, KINDS[agent]
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and a["form"] == k["form_kind"] and a["pack"] == "legal" and a["demo_company_systems"] == ["legal"]
    assert a["meets_people_through"] == "application" and a["application"] == "Legal front door desk"
    assert flow["agent"] == a["id"] and flow["name"] == a["name"] == k["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert [f["id"] for f in flow["form"]] == k["form"]
    assert all(f.get("required") is True and f["kind"] == "text" for f in flow["form"])
    assert flow["message"] == k["message"]
    trigger = flow["trigger"]
    kind, event = k["trigger"]
    assert trigger["kind"] == kind and trigger["also_by_hand"] is True and trigger["event"] == event
    if kind == "clock":
        assert trigger["schedule"]["cron"] and trigger["schedule"]["in_words"]
    else:
        assert trigger["schedule"] is None
    assert {c["tool"] for c in a["changes"]} == {k["tools"][1]} and not any(c["waits_for_approval"] for c in a["changes"])
    assert [op for need in a["needs"] for op in need["operations"]] == list(k["tools"])
    assert a["state"]["built_on_a_cluster"] is False and a["state"]["tests_passed"] is False
    assert flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    # the message the Request step receives is a message the tests send
    pattern = re.sub(r"\\\{\\\{[a-z_]+\\\}\\\}", r"(.+?)", re.escape(flow["message"]))
    sent = [t.get("input") or t["turns"][0] for t in load(folder / "tests.yaml")["tests"]]
    assert sum(1 for m in sent if re.fullmatch(pattern, m)) >= len(k["cases"])

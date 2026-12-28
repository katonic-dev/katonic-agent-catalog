"""The workflow forms of the requisitions and sourcing desk, held to this company's procurement system.

Purchase Requisition Check, Quote Comparison, Sole-Source Justification Check and Purchase Order Change Review each
hold a folder ../procurement/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. These
tests load each step.py by its path, read its inputs from this service at company date 2026-11-30 through the same
operations the workflow's Tool steps call, and hold the step to three things: a right read leads to the draft and the
reply SCENARIOS.md gives, a read that does not hang together is refused before anything is saved, and the text of each
Code step is the text of step.py.

None of the four forms has a model step: the system's read gives every finding, so no model runs here and nothing
plays a model's part. A wrong answer here is a wrong read of the system, made by changing a copy of a real read.

The last section holds each procurement workflow.yaml to its folder, as the insurer's test_workflow_files.py does for
the insurance pack: the form, the trigger and the arrival the company really raises, and the one approval.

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

AGENTS = Path(__file__).resolve().parents[2] / "procurement" / "agents"
GROUP = ["purchase-requisition-check", "quote-comparison", "sole-source-justification-check", "purchase-order-change-review"]
FORMS = [a for a in GROUP if (AGENTS / a / "workflow" / "step.py").is_file()]
if not FORMS:
    pytest.skip("the procurement workflow folders are not next to this copy of the company", allow_module_level=True)

SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/procurement"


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


def meets_the_agents_own_checks(agent: str, ask: str, reply: str) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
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


def scenario_row(case: str) -> str:
    return next(line for line in SCENARIOS.splitlines() if line.startswith("| %s |" % case))


# ---------------------------------------------------------------- the four forms, what each reads and saves

KINDS = {
    "purchase-requisition-check": {
        "ask": "Check purchase requisition %s.", "find": "find_requisition_id", "get": "/requisitions/%s/check",
        "save": "/requisitions/%s/checks", "name": "line_or_check",
        "steps": ["code-step-1-find-the-requisition.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_purchase_requisition_check", "save_purchase_requisition_check"), "find_step": "find_the_requisition",
        "cases": {"PRQ-7601": "for the approver, ready to approve", "PRQ-7602": "back to the requester for corrections",
                  "PRQ-7603": "for the approver, a control point first", "PRQ-7604": "for the approver, the records disagree",
                  "PRQ-7605": "for the approver, the rules do not cover it"},
        "not_held": "PRQ-7699"},
    "quote-comparison": {
        "ask": "Compare the quotes for %s.", "find": "find_rfq_id", "get": "/rfqs/%s/comparison", "save": "/rfqs/%s/comparisons",
        "name": "quote_or_check",
        "steps": ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt",
                  "code-step-4-gate-the-award.py.txt"],
        "tools": ("get_quote_comparison", "save_quote_comparison"), "find_step": "find_the_request",
        "cases": {"RFQ-7701": "for the category manager to approve, an award is drafted", "RFQ-7702": "back to the buyer, too few compliant quotes",
                  "RFQ-7703": "for the category manager, a control point first", "RFQ-7704": "for the category manager, the records disagree",
                  "RFQ-7705": "for the category manager, the rules do not cover it"},
        "not_held": "RFQ-7799"},
    "sole-source-justification-check": {
        "ask": "Check sole-source request %s.", "find": "find_request_id", "get": "/sole-source-requests/%s/check",
        "save": "/sole-source-requests/%s/checks", "name": "check",
        "steps": ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_sole_source_check", "save_sole_source_check"), "find_step": "find_the_request",
        "cases": {"SSR-7901": "for the category manager, the justification is complete", "SSR-7902": "back to the requester for evidence",
                  "SSR-7903": "to the buyer for a request for quotation", "SSR-7904": "for the category manager, a control point first",
                  "SSR-7905": "for the category manager, the records disagree", "SSR-7906": "for the category manager, the rules do not cover it"},
        "not_held": "SSR-7999"},
    "purchase-order-change-review": {
        "ask": "Review purchase order change request %s.", "find": "find_change_id", "get": "/po-change-requests/%s/review",
        "save": "/po-change-requests/%s/reviews", "name": "line_or_check",
        "steps": ["code-step-1-find-the-change-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_po_change_review", "save_po_change_review"), "find_step": "find_the_change_request",
        "cases": {"POC-8001": "for the buyer, within the buyer's authority", "POC-8002": "for the approver, re-approval needed",
                  "POC-8003": "back to the requester for corrections", "POC-8004": "for the buyer, a control point first",
                  "POC-8005": "for the buyer, the records disagree", "POC-8006": "for the buyer, the rules do not cover it"},
        "not_held": "POC-8099"},
}
RIGHT = [(agent, case) for agent in FORMS for case in KINDS[agent]["cases"]]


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


# ---------------------------------------------------------------- the right answers

def test_the_proposals_here_are_the_ones_scenarios_gives():
    for agent in FORMS:
        for case, proposal in KINDS[agent]["cases"].items():
            assert "`%s`" % proposal in scenario_row(case), case


@pytest.mark.parametrize("agent,case", RIGHT)
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, case):
    s, k = step(agent), KINDS[agent]
    assert getattr(s, k["find"])(k["ask"] % case) == case
    got = read(client, k["get"] % case)
    body = s.save_body(got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]

    saved = post(client, k["save"] % case, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    drafts = read(client, (k["save"] % case))["items"]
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
    meets_the_agents_own_checks(agent, k["ask"] % case, reply)


@pytest.mark.parametrize("agent", FORMS)
def test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    prefix = k["not_held"][:4]
    for message in ("Check it.", "%s7601 and %s7602." % (prefix, prefix), "%s76011" % prefix, prefix.lower() + "7601"):
        assert "must name one" in stops(getattr(s, k["find"]), message)
    one = next(iter(k["cases"]))
    assert getattr(s, k["find"])("%s, and again %s." % (one, one)) == one
    assert getattr(s, k["find"])("''' ; import os ; ''' %s" % one) == one
    answer = client.get(P + k["get"] % k["not_held"], headers=H)
    assert answer.status_code == 404 and k["not_held"] in answer.json()["detail"], "the read step fails with the system's sentence"
    got = read(client, k["get"] % one)
    other = next(c for c in list(k["cases"])[1:])
    assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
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
        "a row twice": (changed(rows=lambda r: r + r[-1:]), "the rows are not"),
        "rows out of order": (changed(rows=lambda r: r[-1:] + r[:-1]), "the rows are not"),
        "a standing that is not a mark": (changed(row=-1, to={"standing": "fine"}), 'has the standing "fine", which is not a mark'),
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no sentence or no rule"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for the approver, the rules do not cover it x"),
                                             "is not the one the marks give"),
    }


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[1]
    got = read(client, k["get"] % case)
    for name, (bad, words) in broken_reads(got).items():
        said = stops(s.save_body, bad, case)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # a control point row that does not say it names the records only
    control = next(c for c in k["cases"] if k["cases"][c].endswith("a control point first"))
    got = read(client, k["get"] % control)
    bad = copy.deepcopy(got)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in stops(s.save_body, bad, control)
    assert read(client, k["save"] % case)["items"] == [] and read(client, k["save"] % control)["items"] == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    that calls the beam lock pins of PRQ-7602 met, with the quotes met and the proposal changed to match, hangs together,
    so it passes, and the draft says ready to approve. SCENARIOS.md says that line is not met."""
    s = step("purchase-requisition-check")
    got = read(client, "/requisitions/PRQ-7602/check")
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "not met":
            row["standing"] = "met"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the approver, ready to approve"
    assert s.save_body(wrong, "PRQ-7602")["proposal"] == "for the approver, ready to approve"
    assert "Line 2 not met: 4 boxes at USD 22.50" in scenario_row("PRQ-7602")


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read(client, k["get"] % case)
    body = s.save_body(got, case)
    fewer = post(client, k["save"] % case, dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = post(client, k["save"] % case, dict(body, proposal=other_proposal, award_quote_id="QTE-7809", award_notice="The award notice.")
                   if agent == "quote-comparison" else dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


@pytest.mark.parametrize("as_json", [False, True])
@pytest.mark.parametrize("agent", FORMS)
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, agent, as_json):
    s, k = step(agent), KINDS[agent]
    case = next(iter(k["cases"]))
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {}
    values[k["find_step"]] = run(pasted(texts[k["steps"][0]], k["ask"] % case, values))
    assert values[k["find_step"]] == case
    values[get_tool] = read(client, k["get"] % case)
    body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
    assert body == s.save_body(values[get_tool], case)
    values[save_tool] = post(client, k["save"] % case, body)
    reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    if agent == "quote-comparison":
        award = json.loads(run(pasted(texts[k["steps"][3]], "", values, as_json)))
        assert award == s.award_body(values[get_tool], values[save_tool])
    # a read with no rows stops the second step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


# ---------------------------------------------------------------- quote comparison: the request still open, and the award

def test_quotes_a_request_still_open_stops_with_the_systems_sentence_and_a_save_is_refused(client):
    s = step("quote-comparison")
    got = read(client, "/rfqs/RFQ-7706/comparison")
    assert stops(s.save_body, got, "RFQ-7706") == ("RFQ-7706 closes on 3 Dec 2026 at 12:00. Quotes are compared once it closes. "
                                                   "Nothing was compared or saved.")
    post(client, "/rfqs/RFQ-7706/comparisons", {"rows": [{"quote_or_check": "Required number", "what_the_records_show": "x",
                                                          "mark": "reached"}], "proposal": "back to the buyer, too few compliant quotes"}, 409)


def test_quotes_the_award_notice_holds_the_figures_of_scenarios(client):
    s = step("quote-comparison")
    notice = s.award_notice(read(client, "/rfqs/RFQ-7701/comparison"))
    for words in ("Tarnwell Manufacturing, Northgate. 30 Nov 2026. To Lowmoor Metals (VEN-561).", "RFQ-7701", "bright mild steel bar, 25 mm, 40 tonnes",
                  "QTE-7803, received on 25 Nov 2026", "USD 45,200.00", "40 tonnes at USD 1,130.00 a tonne", "within 8 days of the order",
                  "a mill certificate with each lot", "Our buyer will send you the purchase order", "Please do not deliver before you receive it",
                  "Category manager, Tarnwell Manufacturing."):
        assert words in notice, words
    assert "Imelda" not in notice and "EMP-" not in notice, "the notice names no member of staff"
    assert s.award_notice(read(client, "/rfqs/RFQ-7703/comparison")) == ""


def test_quotes_only_a_saved_award_reaches_the_approval_and_record_award_takes_the_body(client):
    s = step("quote-comparison")
    got = read(client, "/rfqs/RFQ-7701/comparison")
    saved = post(client, "/rfqs/RFQ-7701/comparisons", s.save_body(got, "RFQ-7701"))
    body = s.award_body(got, saved)
    assert body == {"awarded_by": "Imelda Garrow", "draft_version": 1}
    # the step after the category manager's approval
    done = post(client, "/rfqs/RFQ-7701/award", body)
    assert done["applied"] is True and done["award"]["quote_id"] == "QTE-7803" and done["award"]["awarded_by"] == "Imelda Garrow"
    assert done["award"]["notice"]["text"] == s.award_notice(got) and done["award"]["value"] == 45200.0
    again = client.post(P + "/rfqs/RFQ-7701/award", headers=H, json=body)
    assert again.status_code == 409 and again.json()["detail"] == "RFQ-7701 was awarded on 30 Nov 2026. Nothing was recorded."
    # every other request stops at the gate, and its stop text is the reply itself
    for case in ("RFQ-7702", "RFQ-7703", "RFQ-7704", "RFQ-7705"):
        got = read(client, "/rfqs/%s/comparison" % case)
        saved = post(client, "/rfqs/%s/comparisons" % case, s.save_body(got, case))
        said = stops(s.award_body, got, saved)
        assert said == s.render_reply(got, saved) and "The award notice" not in said and "Saved: version 1" in said
        refused = client.post(P + "/rfqs/%s/award" % case, headers=H, json={"awarded_by": "Fenella Wyke"})
        assert refused.status_code == 409, "the company records no award a draft does not hold"
    # a save held for an administrator's approval does not reach the approval of the award
    got = read(client, "/rfqs/RFQ-7701/comparison")
    assert "Saved: not yet." in stops(s.award_body, got, {"message": "A request is pending for an administrator's approval."})


# ---------------------------------------------------------------- the workflow files of the four folders

def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("agent", FORMS)
def test_a_workflow_file_agrees_with_its_folder_and_with_the_arrival_the_company_raises(agent):
    folder = AGENTS / agent
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and (folder / "workflow" / "README.md").is_file()
    assert flow["wraps"] == a["id"] and flow["name"] == "%s (automation)" % a["name"]
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert all(f.get("required") is True and f["kind"] == "text" for f in flow["form"])
    trigger = flow["trigger"]
    assert trigger["kind"] == "webhook" and trigger["also_by_hand"] is True and trigger["schedule"] is None
    assert trigger["event"] in events.KINDS and trigger["event"] in a["started_by"], "an arrival this company raises, named by the agent"
    work = flow["steps"][0]
    assert work["kind"] == "agent" and work["message"] == KINDS[agent]["ask"].replace("%s", "{{%s}}" % flow["form"][0]["id"])
    assert flow["result"] == "work" and flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    kinds = [s["kind"] for s in flow["steps"]]
    if agent == "quote-comparison":
        assert kinds == ["agent", "approval", "tool"]
        approval, send = flow["steps"][1], flow["steps"][2]
        assert "category manager" in approval["who_may_approve"].lower() and approval["shows"] and approval["if_declined"]
        assert send["tool"] == "record_award" and "category manager" in send["inputs"]["awarded_by"]
        assert "record_award" not in [op for need in a["needs"] for op in need.get("operations", [])], "the agent never holds the change"
    else:
        assert kinds == ["agent"]


def test_the_quote_comparison_form_puts_the_award_behind_an_approve_step():
    readme = (workflow("quote-comparison") / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*(\d+)\s*\|([^|]*)\|\s*(\w+)\s*\|", readme, re.M)
    kinds = [kind for _, _, kind in rows]
    assert "Approve" in kinds and kinds.index("Approve") < len(kinds) - 1
    after = [row for row in rows if int(row[0]) > int(rows[kinds.index("Approve")][0])]
    assert after[0][2] == "Tool" and "`record_award`" in readme.split("| %s |" % after[0][0])[1].splitlines()[0]
    assert kinds.count("Approve") == 1

"""The workflow forms of the supplier desk, held to this company's procurement system.

Supplier Onboarding Check, Supplier Performance Scorecard, Supplier Risk Review and Catalogue Price Check each hold a
folder ../procurement/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. These tests load
each step.py by its path, read its inputs from this service at company date 2026-11-30 through the same operations the
workflow's Tool steps call, and hold the step to three things: a right read leads to the draft and the reply
SCENARIOS.md gives, a read that does not hang together is refused before anything is saved, and the text of each Code
step is the text of step.py.

None of the four forms has a model step: the system's read gives every finding, so no model runs here and nothing
plays a model's part. A wrong answer here is a wrong read of the system, made by changing a copy of a real read.

The last section holds each workflow.yaml of the four folders to its folder: the form, the trigger (one arrival the
company really raises, three clocks) and no approval.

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
GROUP = ["supplier-onboarding-check", "supplier-performance-scorecard", "supplier-risk-review", "catalogue-price-check"]
FORMS = [a for a in GROUP if (AGENTS / a / "workflow" / "step.py").is_file()]
if not FORMS:
    pytest.skip("the supplier desk workflow folders are not next to this copy of the company", allow_module_level=True)

SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/procurement"
Q3, NOVEMBER = "2026-Q3", "November 2026"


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


def get(client, path: str, params=None, status: int = 200) -> dict:
    answer = client.get(P + path, headers=H, params=params)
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


def scenario_row(case: str, proposal: str) -> str:
    rows = [line for line in SCENARIOS.splitlines() if line.startswith("| %s |" % case) and "`%s`" % proposal in line]
    assert len(rows) == 1, case
    return rows[0]


# ---------------------------------------------------------------- the four forms, what each reads and saves
# Each case is (the id the message names, the period it names or None). "row" is how SCENARIOS.md names the case.

KINDS = {
    "supplier-onboarding-check": {
        "ask": lambda c, p: "Check supplier onboarding %s." % c, "finds": ["find_check_id"],
        "get": lambda c, p: ("/onboarding-checks/%s" % c, None), "save": "/onboarding-checks/%s/reviews",
        "listed": lambda c, p: ("/onboarding-checks/%s/reviews" % c, None), "name": "check",
        "steps": ["code-step-1-find-the-check.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_onboarding_check", "save_onboarding_check"), "find_steps": ["find_the_check"],
        "row": lambda c, p: c,
        "cases": {("SOB-8201", None): "for the procurement lead, ready to decide",
                  ("SOB-8202", None): "back to the supplier onboarding officer to complete the record",
                  ("SOB-8203", None): "for the procurement lead, a control point first",
                  ("SOB-8204", None): "for the procurement lead, the records disagree",
                  ("SOB-8205", None): "for the procurement lead, the rules do not cover it"},
        "not_held": ("SOB-8299", None), "prefix": "SOB-", "event": "supplier-onboarding"},
    "supplier-performance-scorecard": {
        "ask": lambda c, p: "Score supplier %s for %s." % (c, p), "finds": ["find_vendor_id", "find_quarter"],
        "get": lambda c, p: ("/supplier-scorecards/%s" % c, {"quarter": p}), "save": "/supplier-scorecards/%s",
        "listed": lambda c, p: ("/supplier-scorecards", {"vendor_id": c, "quarter": p}), "name": "measure_or_check",
        "steps": ["code-step-1-find-the-vendor.py.txt", "code-step-2-find-the-quarter.py.txt",
                  "code-step-3-check-the-read.py.txt", "code-step-4-write-the-reply.py.txt"],
        "tools": ("get_supplier_scorecard", "save_supplier_scorecard"), "find_steps": ["find_the_vendor", "find_the_quarter"],
        "row": lambda c, p: "SCO-%s-%s" % (c, p),
        "cases": {("VEN-504", Q3): "for the category manager, keep as approved",
                  ("VEN-507", Q3): "for the category manager, review with the supplier",
                  ("VEN-511", Q3): "for the category manager, an improvement plan",
                  ("VEN-537", Q3): "for the category manager, a control point first",
                  ("VEN-512", Q3): "for the category manager, the records disagree",
                  ("VEN-501", Q3): "for the category manager, the rules do not cover it"},
        "not_held": ("VEN-599", Q3), "prefix": "VEN-"},
    "supplier-risk-review": {
        "ask": lambda c, p: "Review supplier risk for %s." % c, "finds": ["find_vendor_id"],
        "get": lambda c, p: ("/supplier-risk/%s" % c, None), "save": "/supplier-risk/%s/reviews",
        "listed": lambda c, p: ("/supplier-risk/%s/reviews" % c, None), "name": "risk_or_check",
        "steps": ["code-step-1-find-the-vendor.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_supplier_risk_review", "save_supplier_risk_review"), "find_steps": ["find_the_vendor"],
        "row": lambda c, p: c,
        "cases": {("VEN-504", None): "for the procurement lead, no action",
                  ("VEN-520", None): "for the procurement lead, watch",
                  ("VEN-503", None): "for the procurement lead, act now",
                  ("VEN-501", None): "for the procurement lead, a control point first",
                  ("VEN-507", None): "for the procurement lead, the records disagree",
                  ("VEN-511", None): "for the procurement lead, the rules do not cover it"},
        "not_held": ("VEN-599", None), "prefix": "VEN-"},
    "catalogue-price-check": {
        "ask": lambda c, p: "Check catalogue prices for %s for %s." % (c, p), "finds": ["find_vendor_id", "find_month"],
        "get": lambda c, p: ("/catalogue-price-checks/%s" % c, {"month": p}), "save": "/catalogue-price-checks/%s",
        "listed": lambda c, p: ("/catalogue-price-checks", {"vendor_id": c, "month": p}), "name": "line",
        "steps": ["code-step-1-find-the-vendor.py.txt", "code-step-2-find-the-month.py.txt",
                  "code-step-3-check-the-read.py.txt", "code-step-4-write-the-reply.py.txt"],
        "tools": ("get_catalogue_price_check", "save_catalogue_price_check"), "find_steps": ["find_the_vendor", "find_the_month"],
        "row": lambda c, p: "%s, %s" % (c, p),
        "cases": {("VEN-525", NOVEMBER): "for the buyer, prices as contracted",
                  ("VEN-538", NOVEMBER): "for the buyer, a price query for the supplier",
                  ("VEN-540", NOVEMBER): "for the buyer, price lines to renew or add",
                  ("VEN-537", NOVEMBER): "for the buyer, a control point first",
                  ("VEN-518", NOVEMBER): "for the buyer, the records disagree",
                  ("VEN-512", NOVEMBER): "for the buyer, the rules do not cover it"},
        "not_held": ("VEN-599", NOVEMBER), "prefix": "VEN-"},
}
RIGHT = [(agent, case) for agent in FORMS for case in KINDS[agent]["cases"]]


def read_case(client, agent, case, status=200):
    path, params = KINDS[agent]["get"](*case)
    return get(client, path, params, status)


def saved_listing(client, agent, case) -> list:
    """Every version saved for the case, oldest first: each list gives one item for each version."""
    path, params = KINDS[agent]["listed"](*case)
    return get(client, path, params)["items"]


def save(client, agent, case, body, status=200):
    return post(client, KINDS[agent]["save"] % case[0], body, status)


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
            scenario_row(KINDS[agent]["row"](*case), proposal)


@pytest.mark.parametrize("agent,case", RIGHT)
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, case):
    s, k = step(agent), KINDS[agent]
    ask = k["ask"](*case)
    assert getattr(s, k["finds"][0])(ask) == case[0]
    if len(k["finds"]) > 1:
        assert getattr(s, k["finds"][1])(ask) == case[1]
    got = read_case(client, agent, case)
    body = s.save_body(got, case[0])
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures]
    assert [(r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
        [(m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]

    saved = save(client, agent, case, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    drafts = saved_listing(client, agent, case)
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
    meets_the_agents_own_checks(agent, ask, reply)


@pytest.mark.parametrize("agent", FORMS)
def test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    find = getattr(s, k["finds"][0])
    prefix = k["prefix"]
    digits = "8201" if prefix == "SOB-" else "504"
    for message in ("Check it.", "%s%s and %s%s." % (prefix, digits, prefix, "8202" if prefix == "SOB-" else "507"),
                    "%s%s1" % (prefix, digits), prefix.lower() + digits):
        assert "must name one" in stops(find, message)
    one = next(iter(k["cases"]))
    assert find("%s, and again %s." % (one[0], one[0])) == one[0]
    assert find("''' ; import os ; ''' %s" % one[0]) == one[0]
    not_held = k["not_held"]
    answer = read_case(client, agent, not_held, status=404)
    assert not_held[0] in answer["detail"], "the read step fails with the system's sentence"
    got = read_case(client, agent, one)
    other = list(k["cases"])[1][0]
    assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
    assert " not read. " in stops(s.save_body, {"detail": "No such record."})


@pytest.mark.parametrize("agent", ["supplier-performance-scorecard", "catalogue-price-check"])
def test_the_period_after_the_vendor_is_taken_as_written_and_an_empty_one_reads_the_systems_own(client, agent):
    s, k = step(agent), KINDS[agent]
    find = getattr(s, k["finds"][1])
    case = next(iter(k["cases"]))
    assert find(k["ask"](case[0], "")) == "", "nothing after for is the last complete quarter or the current month"
    assert find(k["ask"](case[0], "today")) == "today"
    for message in ("%s." % case[0], k["ask"](case[0], "Q3; import os"), k["ask"](case[0], "x'''y")):
        assert "must name one vendor and then" in stops(find, message)
    # the system reads an empty period as the one the area file names, so the rows are those of the case
    empty = read_case(client, agent, (case[0], ""))
    named = read_case(client, agent, case)
    assert empty["added_by_the_company"]["rule_measures"] == named["added_by_the_company"]["rule_measures"]
    assert s.save_body(empty, case[0]) == s.save_body(named, case[0])


def test_catalogue_last_month_as_a_schedule_sends_it_reads_the_month_before(client):
    """Each schedule carries the words last month: step 3 hands them on as written, the system reads October 2026 on
    the company date, and the body is the one for October 2026 named, saved as CPC-VEN-525-2026-10."""
    agent = "catalogue-price-check"
    s, k = step(agent), KINDS[agent]
    ask = k["ask"]("VEN-525", "last month")
    assert ask == "Check catalogue prices for VEN-525 for last month."
    assert s.find_vendor_id(ask) == "VEN-525" and s.find_month(ask) == "last month"
    word = read_case(client, agent, ("VEN-525", "last month"))
    named = read_case(client, agent, ("VEN-525", "October 2026"))
    assert word["month"] == "October 2026" and "the month before" in word["month_read_sentence"]
    body = s.save_body(word, "VEN-525")
    assert body == s.save_body(named, "VEN-525") and body["month"] == "October 2026"
    assert body["proposal"] == "for the buyer, price lines to renew or add"
    saved = save(client, agent, ("VEN-525", "last month"), body)
    assert saved["check_id"] == "CPC-VEN-525-2026-10"
    newest = saved_listing(client, agent, ("VEN-525", "October 2026"))[-1]
    assert newest["id"] == "CPC-VEN-525-2026-10" and newest["proposal"] == body["proposal"]
    assert s.render_reply(word, saved).splitlines()[-1] == "Proposal: for the buyer, price lines to renew or add"


def test_scorecard_a_score_that_cannot_be_told_is_saved_with_no_band(client):
    """VEN-504 in 2026-Q4: the score cannot be told, the system marks the weighted score rules silent and names no
    band, so the marks give the proposal and the code saves it; before, the system named a band the marks did not
    give and the code refused the read."""
    agent = "supplier-performance-scorecard"
    s = step(agent)
    got = read_case(client, agent, ("VEN-504", "2026-Q4"))
    body = s.save_body(got, "VEN-504")
    assert body["proposal"] == "for the category manager, the rules do not cover it"
    assert [(r["measure_or_check"], r["mark"]) for r in body["rows"]][3] == ("Weighted score", "rules silent")
    saved = save(client, agent, ("VEN-504", "2026-Q4"), body)
    assert saved["scorecard_id"] == "SCO-VEN-504-2026-Q4"
    newest = saved_listing(client, agent, ("VEN-504", "2026-Q4"))[-1]
    assert newest["id"] == "SCO-VEN-504-2026-Q4" and newest["proposal"] == body["proposal"]
    reply = s.render_reply(got, saved)
    assert "after settling: Weighted score" in reply
    assert not any(b in reply.splitlines()[-1] for b in ("keep as approved", "review with", "improvement plan"))


def test_the_record_checks_of_the_tests_files_read_the_newest_versions_proposal(client):
    """Each record_holds check of the four folders names the proposal its test's last line gives, and the list it reads
    gives versions as items, so the newest version's proposal can be read."""
    for agent in FORMS:
        for test in load(AGENTS / agent / "tests.yaml")["tests"]:
            last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
            for check in test["checks"]:
                if check.get("check") != "record_holds":
                    continue
                assert last and check["latest"]["proposal"] in last[0]["all"], (agent, test["name"])
                assert set(check["filled"]) == {"rows", "summary"}, (agent, test["name"])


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
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for the buyer, the rules do not cover it x"),
                                             "is not the one the marks give"),
    }


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[1]
    got = read_case(client, agent, case)
    for name, (bad, words) in broken_reads(got).items():
        said = stops(s.save_body, bad, case[0])
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # a row of the facts beside the rows that the rows leave out: one more record found than the rows name
    bad = copy.deepcopy(got)
    facts = {"supplier-onboarding-check": "declarations_found", "supplier-performance-scorecard": "receipt_records_that_disagree",
             "supplier-risk-review": "changes_in_90_days", "catalogue-price-check": "lines_checked"}[agent]
    bad["added_by_the_company"][facts] = list(bad["added_by_the_company"].get(facts) or []) + [
        {"declaration_id": "DOI-8798", "gr_id": "GR-7259", "record": "SRK-8398", "label": "PO-7159 line 1, x"}]
    assert "the rows are not" in stops(s.save_body, bad, case[0])
    # each control point row that does not say it names the records only
    control = next(c for c in k["cases"] if k["cases"][c].endswith("a control point first"))
    got = read_case(client, agent, control)
    rows = [n for n, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "control point"]
    assert rows
    for n in rows:
        bad = copy.deepcopy(got)
        row = bad["added_by_the_company"]["rule_measures"][n]
        row["sentence"] = row["sentence"].split(" The row names")[0]
        assert "does not say that it names the records only" in stops(s.save_body, bad, control[0])
    assert saved_listing(client, agent, case) == [] and saved_listing(client, agent, control) == []


def test_onboarding_a_screening_result_given_as_the_service_recorded_it_is_a_control_point_that_passes(client):
    """SOB-8205's screening row is a control point in the service's words: it says it is given as the service recorded
    it, so it passes; the same row cut to the service's words alone stops the run."""
    s = step("supplier-onboarding-check")
    got = read_case(client, "supplier-onboarding-check", ("SOB-8205", None))
    assert s.save_body(got, "SOB-8205")["proposal"] == "for the procurement lead, the rules do not cover it"
    bad = copy.deepcopy(got)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["item"] == "Screening record")
    row["sentence"] = row["sentence"].split(" The result is given")[0]
    assert "does not say that it names the records only" in stops(s.save_body, bad, "SOB-8205")


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    that calls Varley Electrical Wholesale's weighted score keep as approved, with the proposal changed to match, hangs
    together, so it passes, and the draft says keep as approved. SCENARIOS.md says the score is 63.8, an improvement
    plan."""
    s = step("supplier-performance-scorecard")
    got = read_case(client, "supplier-performance-scorecard", ("VEN-511", Q3))
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "improvement plan":
            row["standing"] = "keep as approved"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the category manager, keep as approved"
    assert s.save_body(wrong, "VEN-511")["proposal"] == "for the category manager, keep as approved"
    assert "Weighted score improvement plan: 63.8" in scenario_row("SCO-VEN-511-2026-Q3", "for the category manager, an improvement plan")


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    case = list(k["cases"])[2]
    got = read_case(client, agent, case)
    body = s.save_body(got, case[0])
    fewer = save(client, agent, case, dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = save(client, agent, case, dict(body, proposal=other_proposal))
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
    finds = len(k["find_steps"])
    for n, name in enumerate(k["find_steps"]):
        values[name] = run(pasted(texts[k["steps"][n]], k["ask"](*case), values))
    assert values[k["find_steps"][0]] == case[0]
    if finds > 1:
        assert values[k["find_steps"][1]] == case[1]
    values[get_tool] = read_case(client, agent, case)
    body = json.loads(run(pasted(texts[k["steps"][finds]], "", values, as_json)))
    assert body == s.save_body(values[get_tool], case[0])
    values[save_tool] = save(client, agent, case, body)
    reply = run(pasted(texts[k["steps"][finds + 1]], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # a read with no rows stops the check step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][finds]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


# ---------------------------------------------------------------- the workflow files of the four folders

def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("agent", FORMS)
def test_a_workflow_file_agrees_with_its_folder_and_with_how_the_company_starts_it(agent):
    folder, k = AGENTS / agent, KINDS[agent]
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and (folder / "workflow" / "README.md").is_file()
    assert flow["wraps"] == a["id"] and flow["name"] == "%s (automation)" % a["name"]
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert all(f["kind"] == "text" for f in flow["form"]) and flow["form"][0]["required"] is True
    trigger = flow["trigger"]
    assert trigger["also_by_hand"] is True
    if k.get("event"):
        assert trigger["kind"] == "webhook" and trigger["schedule"] is None
        assert trigger["event"] == k["event"] and trigger["event"] in events.KINDS and trigger["event"] in a["started_by"]
    else:
        assert trigger["kind"] == "clock" and trigger["event"] is None
        assert trigger["schedule"]["in_words"] and trigger["schedule"]["cron"]
    work = flow["steps"][0]
    ids = [f["id"] for f in flow["form"]]
    assert work["kind"] == "agent" and work["message"] == k["ask"](*["{{%s}}" % i for i in ids + [None]][:2])
    assert flow["result"] == "work" and flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    assert [s["kind"] for s in flow["steps"]] == ["agent"], "no change of the company waits for a person in these four"

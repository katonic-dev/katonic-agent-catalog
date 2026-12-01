"""The workflow forms of the contracts desk, held to this company's procurement system.

Contract Renewal Watch, Off-Contract Spend Review and Contract Clause Check each hold a folder
../procurement/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. These tests load each
step.py by its path, read its inputs from this service at company date 2026-11-30 through the same operations the
workflow's Tool steps call, and hold the step to three things: a right read leads to the draft and the reply
SCENARIOS.md gives, a read that does not hang together is refused before anything is saved, and the text of each Code
step is the text of step.py.

None of the three forms has a model step: the system's read gives every finding, so no model runs here and nothing
plays a model's part. A wrong answer here is a wrong read of the system, made by changing a copy of a real read.

The last section holds each workflow.yaml of the three folders to its folder: the form, the trigger (two clocks and the
arrival the company really raises) and that no step waits for an approval. Procurement Policy Q&A is a chat agent and
has no workflow.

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
from urllib.parse import quote

import pytest
import yaml
from fastapi.testclient import TestClient

from company_demo import events
from company_demo.app import create_app
from conftest import H, make_env

AGENTS = Path(__file__).resolve().parents[2] / "procurement" / "agents"
GROUP = ["contract-renewal-watch", "off-contract-spend-review", "contract-clause-check"]
FORMS = [a for a in GROUP if (AGENTS / a / "workflow" / "step.py").is_file()]
if not FORMS:
    pytest.skip("the contracts desk workflow folders are not next to this copy of the company", allow_module_level=True)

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


def scenario_line(case: str, proposal: str) -> str:
    """The line of SCENARIOS.md that gives the case its proposal."""
    start = "**The clock's run of day 0**" if case == "today" else "| %s |" % case
    return next(line for line in SCENARIOS.splitlines() if line.startswith(start) and "`%s`" % proposal in line)


# ---------------------------------------------------------------- the three forms, what each reads and saves

def rnw_cells(m):
    return (m["facts"]["contract_cell"], m["facts"]["notice_date_and_renewal"], m["facts"]["spend_and_price_review"], m["standing"])


def ocr_cells(m):
    return (m["item"], m["facts"]["supplier_category_and_contract"], m["sentence"], m["standing"])


def cck_cells(m):
    return (m["item"], m["sentence"], m["rule"], m["standing"])


KINDS = {
    "contract-renewal-watch": {
        "ask": "Prepare the renewal watch for %s.", "finds": ["find_watch_for"],
        "get": lambda case: "/renewal-watch?contract=%s" % case, "save": lambda case: "/renewal-watch",
        "listing": lambda case: "/renewal-watches?contract=%s" % case, "cells": rnw_cells,
        "fields": ("contract", "notice_date_and_renewal", "spend_and_price_review", "mark"),
        "steps": ["code-step-1-find-the-contract.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "find_steps": ["find_the_contract"], "tools": ("get_renewal_watch", "save_renewal_watch"),
        "cases": {"CTR-8601": "for the category manager, a renewal to decide", "CTR-8602": "for the category manager, give notice",
                  "CTR-8603": "for the category manager, review terms", "CTR-8604": "for the category manager, nothing due",
                  "CTR-8605": "for the category manager, the records disagree", "CTR-8606": "for the category manager, the rules do not cover it",
                  "today": "for the category manager, the rules do not cover it"},
        "broken": "today", "control": "CTR-8603", "not_held": "CTR-8699", "first": "CTR-8601"},
    "off-contract-spend-review": {
        "ask": "Review off-contract spend for %s for %s.", "finds": ["find_cost_centre", "find_month"],
        "get": lambda case: "/off-contract-reviews/%s?month=%s" % (case.split("|")[0], quote(case.split("|")[1])),
        "save": lambda case: "/off-contract-reviews/%s" % case.split("|")[0],
        "listing": lambda case: "/off-contract-reviews?cost_centre_id=%s&month=%s" % (case.split("|")[0], quote(case.split("|")[1])),
        "cells": ocr_cells,
        "fields": ("spend_line", "supplier_category_and_contract", "amount_and_contract_price", "mark"),
        "steps": ["code-step-1-find-the-cost-centre.py.txt", "code-step-2-find-the-month.py.txt", "code-step-3-check-the-read.py.txt",
                  "code-step-4-write-the-reply.py.txt"],
        "find_steps": ["find_the_cost_centre", "find_the_month"], "tools": ("get_off_contract_review", "save_off_contract_review"),
        "cases": {"CC-113|October 2026": "for the procurement lead, nothing to follow up",
                  "CC-115|October 2026": "for the procurement lead, off-contract spend to follow up",
                  "CC-114|October 2026": "for the procurement lead, a control point first",
                  "CC-125|October 2026": "for the procurement lead, the records disagree",
                  "CC-126|October 2026": "for the procurement lead, the rules do not cover it"},
        "broken": "CC-114|October 2026", "control": "CC-114|October 2026", "not_held": "CC-199|October 2026",
        "first": "CC-113|October 2026"},
    "contract-clause-check": {
        "ask": "Check the clauses of draft contract %s.", "finds": ["find_contract_id"],
        "get": lambda case: "/clause-checks/%s" % case, "save": lambda case: "/clause-checks/%s/reviews" % case,
        "listing": lambda case: "/clause-checks/%s/reviews" % case, "cells": cck_cells,
        "fields": ("clause_or_check", "what_the_draft_shows", "rule", "mark"),
        "steps": ["code-step-1-find-the-contract.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "find_steps": ["find_the_contract"], "tools": ("get_clause_check", "save_clause_check"),
        "cases": {"CTR-8650": "for the procurement lead, the clauses follow the library",
                  "CTR-8651": "back to the category manager, required clauses missing",
                  "CTR-8652": "for the procurement lead, deviations to decide", "CTR-8653": "for the procurement lead, a control point first",
                  "CTR-8654": "for the procurement lead, the records disagree", "CTR-8655": "for the procurement lead, the rules do not cover it"},
        "broken": "CTR-8651", "control": "CTR-8653", "not_held": "CTR-8699", "first": "CTR-8650"},
}
RIGHT = [(agent, case) for agent in FORMS for case in KINDS[agent]["cases"]]


def ask(agent: str, case: str) -> str:
    return KINDS[agent]["ask"] % tuple(case.split("|"))


def found(s, agent: str, message: str) -> str:
    return "|".join(getattr(s, f)(message) for f in KINDS[agent]["finds"])


def body_of(s, agent: str, got: dict, case: str) -> dict:
    return s.save_body(got, *case.split("|"))


def drafts_saved(client, agent: str, case: str) -> list:
    """Every version saved for the case, oldest first: each list gives one item for each version."""
    return read(client, KINDS[agent]["listing"](case))["items"]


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
            assert scenario_line(case.replace("|", ", "), proposal), case


def test_the_record_checks_of_the_tests_files_read_the_newest_versions_proposal():
    """Each record_holds check of the three folders names the proposal its test's last line gives, and the list it reads
    gives versions as items, so the newest version's proposal can be read. The renewal watch for today is found by the
    filter contract: today, since its contract id is empty."""
    seen = 0
    for agent in FORMS:
        for test in load(AGENTS / agent / "tests.yaml")["tests"]:
            last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
            for check in test["checks"]:
                if check.get("check") != "record_holds":
                    continue
                seen += 1
                assert last and check["latest"]["proposal"] in last[0]["all"], (agent, test["name"])
                assert set(check["filled"]) == {"rows", "summary"}, (agent, test["name"])
                assert check["with"], (agent, test["name"])
    assert seen == 7 * ("contract-renewal-watch" in FORMS) + 5 * ("off-contract-spend-review" in FORMS) + \
        6 * ("contract-clause-check" in FORMS)


@pytest.mark.parametrize("agent,case", RIGHT)
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, case):
    s, k = step(agent), KINDS[agent]
    assert found(s, agent, ask(agent, case)) == case
    got = read(client, k["get"](case))
    body = body_of(s, agent, got, case)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [tuple(r[f] for f in k["fields"]) for r in body["rows"]] == [k["cells"](m) for m in measures], \
        "every row is the system's, word for word"
    assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]

    saved = post(client, k["save"](case), body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    drafts = drafts_saved(client, agent, case)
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
    assert all(not x.split("|")[2].strip().startswith("-") for x in table), "the first middle cell is never a dash"
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    meets_the_agents_own_checks(agent, ask(agent, case), reply)


@pytest.mark.parametrize("agent", FORMS)
def test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client, agent):
    s, k = step(agent), KINDS[agent]
    first = k["first"]
    one = ask(agent, first)
    assert found(s, agent, one + " " + one) == first
    assert found(s, agent, "''' ; import os ; ''' " + one) == first
    for message in ("Check it.", one.replace("-", "")):
        assert "must name one" in stops(lambda m: found(s, agent, m), message)
    answer = client.get(P + k["get"](k["not_held"]), headers=H)
    nh = k["not_held"].split("|")[0]
    assert answer.status_code == 404 and nh in answer.json()["detail"], "the read step fails with the system's sentence"
    got = read(client, k["get"](first))
    other = next(c for c in list(k["cases"])[1:] if c != "today")
    assert stops(lambda: body_of(s, agent, got, other)).startswith("The message ")
    assert "not read" in stops(s.save_body, {"detail": "No such record."})


def test_watch_two_ids_or_an_id_and_today_stop_the_first_step_and_a_draft_or_another_date_fails_the_read(client):
    s = step("contract-renewal-watch")
    for message in ("Prepare the renewal watch for CTR-8601 and CTR-8602.", "Prepare the renewal watch for CTR-8601 today.",
                    "Prepare the renewal watch for ."):
        assert "must name one contract" in stops(s.find_watch_for, message)
    assert s.find_watch_for("Prepare the renewal watch for Today.") == "today"
    draft = client.get(P + "/renewal-watch?contract=CTR-8650", headers=H)
    assert draft.status_code == 409 and draft.json()["detail"].startswith("CTR-8650 is a draft. The renewal watch covers active contracts.")
    other = client.get(P + "/renewal-watch?contract=4 Jan 2027", headers=H)
    assert other.status_code == 422 and other.json()["detail"].startswith("The renewal watch is worked out for today, 30 Nov 2026.")


def test_spend_a_month_not_ended_fails_the_read_and_a_month_with_no_line_stops_with_the_systems_sentence(client):
    s = step("off-contract-spend-review")
    assert "must name one" in stops(s.find_month, "Review off-contract spend for CC-115 for October 2026 and November 2026.")
    assert "must name one" in stops(s.find_cost_centre, "Review off-contract spend for CC-115 and CC-113 for October 2026.")
    nov = client.get(P + "/off-contract-reviews/CC-115?month=November%202026", headers=H)
    assert nov.status_code == 409 and nov.json()["detail"].startswith(
        "Off-contract spend for November 2026 is reviewed once the month has ended; the run is on 4 Dec 2026.")
    empty = read(client, "/off-contract-reviews/CC-101?month=September%202026")
    assert stops(s.save_body, empty, "CC-101", "September 2026") == (
        "No spend line is held for CC-101 in September 2026. Nothing was reviewed or saved.")
    assert read(client, "/off-contract-reviews")["items"] == []


def test_clauses_an_active_contract_fails_the_read(client):
    active = client.get(P + "/clause-checks/CTR-8601", headers=H)
    assert active.status_code == 409 and active.json()["detail"].startswith("CTR-8601 is active, not a draft. A clause check runs on a draft contract.")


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
        "a proposal the marks do not give": (changed(proposal_the_rules_give="for the category manager, nothing due x"),
                                             "is not the one the marks give"),
    }


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    s, k = step(agent), KINDS[agent]
    case = k["broken"]
    got = read(client, k["get"](case))
    for name, (bad, words) in broken_reads(got).items():
        said = stops(lambda: body_of(s, agent, bad, case))
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    # a control point row that does not say it names the records only
    control = k["control"]
    got = read(client, k["get"](control))
    bad = copy.deepcopy(got)
    row = next(r for r in bad["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in stops(lambda: body_of(s, agent, bad, control))
    assert drafts_saved(client, agent, case) == [] and drafts_saved(client, agent, control) == []


def test_watch_a_control_point_row_away_from_its_contract_and_summary_names_that_differ_are_refused(client):
    s = step("contract-renewal-watch")
    got = read(client, "/renewal-watch?contract=today")
    moved = copy.deepcopy(got)
    rows = moved["added_by_the_company"]["rule_measures"]
    rows.insert(0, rows.pop(next(i for i, r in enumerate(rows) if r["standing"] == "control point")))
    assert "does not follow its contract" in stops(s.save_body, moved, "today")
    names = copy.deepcopy(got)
    names["added_by_the_company"]["summary_names"] = ["CTR-8606"]
    assert "the rows the summary must name" in stops(s.save_body, names, "today")


def test_clauses_a_missing_clause_the_rows_leave_out_is_refused(client):
    s = step("contract-clause-check")
    got = read(client, "/clause-checks/CTR-8651")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if "STD-27" not in r["item"]]
    assert "the rows are not in the order of the table" in stops(s.save_body, bad, "CTR-8651")


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    that calls CTR-8652's three deviations met, with the proposal changed to match, hangs together, so it passes, and the
    draft says the clauses follow the library. SCENARIOS.md says the three are deviations."""
    s = step("contract-clause-check")
    got = read(client, "/clause-checks/CTR-8652")
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "deviation":
            row["standing"] = "met"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the procurement lead, the clauses follow the library"
    assert s.save_body(wrong, "CTR-8652")["proposal"] == "for the procurement lead, the clauses follow the library"
    assert "Liability cap deviation (CS-3)" in scenario_line("CTR-8652", "for the procurement lead, deviations to decide")


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    s, k = step(agent), KINDS[agent]
    case = k["broken"]
    got = read(client, k["get"](case))
    body = body_of(s, agent, got, case)
    fewer = post(client, k["save"](case), dict(body, rows=body["rows"][:-1]))
    other_proposal = next(p for c, p in k["cases"].items() if p != body["proposal"])
    another = post(client, k["save"](case), dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


@pytest.mark.parametrize("as_json", [False, True])
@pytest.mark.parametrize("agent", FORMS)
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, agent, as_json):
    s, k = step(agent), KINDS[agent]
    case = k["first"]
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(agent)}
    get_tool, save_tool = k["tools"]
    values = {}
    finds = k["find_steps"]
    for n, name in enumerate(finds):
        values[name] = run(pasted(texts[k["steps"][n]], ask(agent, case), values))
    assert "|".join(values[name] for name in finds) == case
    values[get_tool] = read(client, k["get"](case))
    check, write = k["steps"][len(finds)], k["steps"][len(finds) + 1]
    body = json.loads(run(pasted(texts[check], "", values, as_json)))
    assert body == body_of(s, agent, values[get_tool], case)
    values[save_tool] = post(client, k["save"](case), body)
    reply = run(pasted(texts[write], "", values, as_json))
    assert reply == s.render_reply(values[get_tool], values[save_tool])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
    # a read with no rows stops the check step, and a message with no id stops the first
    values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[check], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


# ---------------------------------------------------------------- the workflow files of the three folders

def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("agent", FORMS)
def test_a_workflow_file_agrees_with_its_folder_and_with_how_the_company_starts_it(agent):
    folder = AGENTS / agent
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and (folder / "workflow" / "README.md").is_file()
    assert flow["wraps"] == a["id"] and flow["name"] == "%s (automation)" % a["name"]
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    assert all(f.get("required") is True and f["kind"] == "text" for f in flow["form"])
    trigger = flow["trigger"]
    assert trigger["also_by_hand"] is True
    if agent == "contract-clause-check":
        assert trigger["kind"] == "webhook" and trigger["schedule"] is None
        assert trigger["event"] in events.KINDS and trigger["event"] in a["started_by"], "an arrival this company raises, named by the agent"
    else:
        assert trigger["kind"] == "clock" and trigger["event"] is None and trigger["schedule"]["cron"] and trigger["schedule"]["in_words"]
    work = flow["steps"][0]
    message = KINDS[agent]["ask"]
    for f in flow["form"]:
        message = message.replace("%s", "{{%s}}" % f["id"], 1)
    assert work["kind"] == "agent" and work["message"] == message
    assert flow["result"] == "work" and flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    assert [s["kind"] for s in flow["steps"]] == ["agent"], "no wrapper of the contracts desk holds an approval"

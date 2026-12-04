"""What the three laptop tests of the quality and knowledge desk's workflow forms share (customer service group 3).

Conversation Review, Knowledge Gap and Feedback Theme each hold a folder
../customer-service/agents/<agent>/workflow/ with step.py: the logic of the Code steps, plain Python. Each test file
(test_workflow_steps_support_<agent>.py) loads its step.py by its path, reads its inputs from this service at company
date 2026-11-30 through the same operations the workflow's Tool steps call, and holds the step to three things: a right
read leads to the draft and the reply SCENARIOS.md gives, posted to the service and accepted; a read that does not hang
together is refused before anything is saved; and the text of each Code step is the text of step.py.

Conversation Review is built as two workflows from one folder: one conversation (started by hand or from the desk) and a
week's sample (started by the clock). Each is a form here, with its own Code step that finds the case, its own read and
its own save, and the two later Code steps in common.

None of the forms has a model step: the system's read gives every finding, so no model runs. The part a model would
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

AGENTS = Path(__file__).resolve().parents[2] / "customer-service" / "agents"
SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/support"
QL = "for the quality lead"
KB = "for the knowledge base owner"
CS = "for the customer service lead"


def _wrong_call(got):
    """CALL-4312 with its hold of 260 seconds marked met and the proposal changed to match."""
    for row in got["added_by_the_company"]["rule_measures"]:
        if row["rule"] == "QR-6":
            row["standing"] = "met"
    got["added_by_the_company"]["proposal_the_rules_give"] = QL + ": no gap found"
    return got


def _wrong_week(got):
    """The week of 23 Nov 2026 with the identity gap of CHT-4402 left out: QR-1 marked no gap, as a row of no gap reads."""
    row = got["added_by_the_company"]["rule_measures"][0]
    row.update(standing="no gap", sentence="No gap in 7 conversations.")
    return got


def _wrong_gaps(got):
    """October 2026 with TP-15, covered only by a draft, marked a gap as if no article covered it."""
    for row in got["added_by_the_company"]["rule_measures"]:
        if row["item"].startswith("TP-15 "):
            row.update(standing="gap", rule="KG-1", sentence="3 contacts; no published article covers it. Examples: EML-4220, CHT-4420 and EML-4221.")
    return got


def _wrong_themes(got):
    """October 2026 with FT-1's fall of 1.58 in its average marked reported, not moved."""
    got["added_by_the_company"]["rule_measures"][0]["standing"] = "reported"
    return got


KINDS = {
    "conversation-review": {
        "agent": "conversation-review", "name": "Conversation Review", "id_field": "conversation_id",
        "find": "find_conversation", "find_step": "find_the_case", "message": "Review conversation {{conversation}}.",
        "form": ["conversation"], "read_step": "read_the_review", "save_step": "save_the_review",
        "get": lambda i: "/conversations/%s/review" % i, "save": lambda i: "/conversations/%s/reviews" % i,
        "listing": "list_conversation_reviews", "listed_as": lambda i: "/conversations/%s/reviews" % i, "row_name": "step",
        "steps": ["code-step-1-find-the-conversation.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_conversation_review", "save_conversation_review"),
        "cases": {"CHT-4401": ("Review conversation CHT-4401.", QL + ": no gap found"),
                  "CHT-4402": ("Review conversation CHT-4402.", QL + ": process gaps to note"),
                  "CHT-4403": ("Review conversation CHT-4403.", QL + ", a control point first"),
                  "CHT-4404": ("Review conversation CHT-4404.", QL + ", the records disagree"),
                  "CHT-4405": ("Review conversation CHT-4405.", QL + ", the rules do not cover it"),
                  "CALL-4311": ("Review conversation CALL-4311.", QL + ": no gap found"),
                  "CALL-4312": ("Review conversation CALL-4312.", QL + ": process gaps to note")},
        "scenario_key": lambda got: got["id"], "first": "CHT-4401", "broken": "CHT-4404", "control": "CHT-4403",
        "not_held": "CHT-4499", "set_reply": None, "latest": lambda i: {"conversation_id": i},
        "wrong": ("CALL-4312", _wrong_call, "Hold not met: a hold of 260 seconds, above 180.")},
    "conversation-review-week": {
        "agent": "conversation-review", "name": "Conversation Review", "id_field": "week",
        "find": "find_week", "find_step": "find_the_case", "message": "Review the sample for {{week}}.",
        "form": ["week"], "read_step": "read_the_review", "save_step": "save_the_review",
        "get": lambda w: "/review-samples?week=%s" % w, "save": lambda w: "/review-samples/drafts",
        "listing": "list_review_sample_drafts", "listed_as": lambda w: "/review-samples/drafts?week=%s" % w, "row_name": "step",
        "steps": ["code-step-1-find-the-week.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_review_sample", "save_review_sample"),
        "cases": {"2026-11-23": ("Review the sample for the week of 23 Nov 2026.", QL + ", a control point first")},
        "scenario_key": lambda got: "Week of " + got["read"][len("the week of "):], "first": "2026-11-23", "broken": "2026-11-23",
        "control": "2026-11-23", "not_held": "2026-11-09", "set_reply": ("2026-11-30", "Review the sample for the week of 30 Nov 2026."),
        "latest": lambda w: {"week": "the week of 23 Nov 2026"},
        "wrong": ("2026-11-23", _wrong_week, "QR-1 Identity gaps found: 1 gap in 7 conversations: CHT-4402")},
    "knowledge-gap": {
        "agent": "knowledge-gap", "name": "Knowledge Gap", "id_field": "month",
        "find": "find_month", "find_step": "find_the_month", "message": "List the knowledge gaps for {{month}}.",
        "form": ["month"], "read_step": "get_knowledge_gaps", "save_step": "save_knowledge_gaps",
        "get": lambda m: "/knowledge-gaps?month=%s" % m, "save": lambda m: "/knowledge-gaps/drafts",
        "listing": "list_knowledge_gap_drafts", "listed_as": lambda m: "/knowledge-gaps/drafts?month=%s" % m, "row_name": "topic",
        "steps": ["code-step-1-find-the-month.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_knowledge_gaps", "save_knowledge_gaps"),
        "cases": {"2026-10": ("List the knowledge gaps for October 2026.", KB + ": gaps to write"),
                  "2026-09": ("List the knowledge gaps for September 2026.", KB + ", the records disagree"),
                  "2026-08": ("List the knowledge gaps for August 2026.", KB + ", the rules do not cover it")},
        "scenario_key": lambda got: got["read"], "first": "2026-10", "broken": "2026-10", "control": None,
        "not_held": None, "set_reply": ("2026-11", "List the knowledge gaps for November 2026."),
        "latest": lambda m: {"month": {"2026-10": "October 2026", "2026-09": "September 2026", "2026-08": "August 2026"}[m]},
        "wrong": ("2026-10", _wrong_gaps, "TP-15 Booking a maintenance visit online draft held")},
    "feedback-theme": {
        "agent": "feedback-theme", "name": "Feedback Theme", "id_field": "month",
        "find": "find_month", "find_step": "find_the_month", "message": "Group the feedback for {{month}}.",
        "form": ["month"], "read_step": "get_feedback_themes", "save_step": "save_feedback_themes",
        "get": lambda m: "/feedback-themes?month=%s" % m, "save": lambda m: "/feedback-themes/drafts",
        "listing": "list_feedback_theme_drafts", "listed_as": lambda m: "/feedback-themes/drafts?month=%s" % m, "row_name": "theme",
        "steps": ["code-step-1-find-the-month.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "tools": ("get_feedback_themes", "save_feedback_themes"),
        "cases": {"2026-10": ("Group the feedback for October 2026.", CS + ": themes ready"),
                  "2026-09": ("Group the feedback for September 2026.", CS + ": a comment for the complaints handler first"),
                  "2026-08": ("Group the feedback for August 2026.", CS + ", the rules do not cover it")},
        "scenario_key": lambda got: got["read"], "first": "2026-10", "broken": "2026-10", "control": None,
        "not_held": None, "set_reply": ("2026-11", "Group the feedback for November 2026."),
        "latest": lambda m: {"month": {"2026-10": "October 2026", "2026-09": "September 2026", "2026-08": "August 2026"}[m]},
        "wrong": ("2026-10", _wrong_themes, "FT-1 delivery timing moved")},
}


# ---------------------------------------------------------------- helpers

def workflow(form: str) -> Path:
    return AGENTS / KINDS[form]["agent"] / "workflow"


def present(form: str) -> bool:
    return (workflow(form) / "step.py").is_file()


def step(form: str):
    path = workflow(form) / "step.py"
    spec = importlib.util.spec_from_file_location("workflow_step_support_" + KINDS[form]["agent"].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def code_steps(form: str) -> list:
    return sorted(workflow(form).glob("code-step-*.py.txt"))


def read(client, path: str) -> dict:
    answer = client.get(P + path, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def found(form: str, message: str) -> str:
    return getattr(step(form), KINDS[form]["find"])(message)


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


def agents_test(form: str, message: str) -> dict:
    tests = load(AGENTS / KINDS[form]["agent"] / "tests.yaml")["tests"]
    mine = [t for t in tests if t.get("input") == message and t["given"] == "company_connected"]
    assert len(mine) == 1, message
    return mine[0]


def meets_the_agents_own_checks(form: str, message: str, reply: str) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    for check in agents_test(form, message)["checks"]:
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
    return next(line for line in SCENARIOS.splitlines()
                if line.startswith("| %s |" % case) and "Proposal: %s." % proposal in line)


def listed(client, form: str, ident: str) -> list:
    """Every version saved for the case, oldest first, read as the record_holds checks read it."""
    return read(client, KINDS[form]["listed_as"](ident))["items"]


# ---------------------------------------------------------------- the checks every form makes

def check_the_step_file_uses_the_standard_library_only(form):
    text = (workflow(form) / "step.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY


def check_every_code_step_holds_the_functions_of_the_step_file_unchanged(form):
    master = definitions((workflow(form) / "step.py").read_text(encoding="utf-8"))
    files = code_steps(form)
    mine = [p for p in files if p.name in KINDS[form]["steps"]]
    assert [p.name for p in mine] == KINDS[form]["steps"]
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger.message" in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY, path.name
        names = definitions(PLACEHOLDER.sub("None", text.replace("$trigger.message", "")))
        assert [name for name in names if not name.isupper()], "%s holds no function" % path.name
        for name, tree in names.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(names)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


def check_a_code_step_takes_a_tool_steps_output_whole(form):
    tools = set(TOOL_ROW.findall((workflow(form) / "README.md").read_text(encoding="utf-8")))
    assert set(KINDS[form]["tools"]) <= tools, "the table names the read and the save as Tool steps"
    for path in code_steps(form):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & (tools | {KINDS[form]["read_step"], KINDS[form]["save_step"]}), "%s: a Tool step written bare" % path.name


def check_the_readme_names_every_code_step_and_says_how_far_it_was_run(form):
    readme = (workflow(form) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(form):
        assert path.name in readme, path.name
    for wording in ("Not yet run on a cluster", "Built in Katonic Studio on a cluster on", "**Built in Studio, "):
        assert wording not in readme, f"the page says how far our own build got: {wording!r}"
    assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
    assert "## Tests it answers" in readme and "## What this form does not do" in readme
    test_file = "test_workflow_steps_support_%s.py" % KINDS[form]["agent"].replace("-", "_")
    assert test_file in readme and (Path(__file__).parent / test_file).is_file()
    assert chr(0x2014) not in readme, "an em dash"


def check_the_proposals_here_are_the_ones_scenarios_gives(client, form):
    k = KINDS[form]
    for ident, (message, proposal) in k["cases"].items():
        assert found(form, message) == ident, message
        got = read(client, k["get"](ident))
        assert got["added_by_the_company"]["proposal_the_rules_give"] == proposal, ident
        assert scenario_line(k["scenario_key"](got), proposal), ident


def check_the_record_checks_of_the_tests_file(form):
    """Each record_holds check of the form's cases names the proposal its test's last line gives, reads the form's list
    of drafts, names the case the save keeps the draft on and the value the saved draft holds for it."""
    k, seen = KINDS[form], 0
    for ident, (message, proposal) in k["cases"].items():
        test = agents_test(form, message)
        last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
        holds = [c for c in test["checks"] if c.get("check") == "record_holds"]
        assert len(holds) == 1 and last and proposal in last[0]["all"], test["name"]
        check = holds[0]
        assert check["read"] == k["listing"] and check["with"] == {k["id_field"]: ident}, test["name"]
        assert check["latest"] == dict(k["latest"](ident), proposal=proposal), test["name"]
        assert set(check["filled"]) == {"rows", "summary"}, test["name"]
        seen += 1
    assert seen == len(k["cases"])


def check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, form, ident):
    s, k = step(form), KINDS[form]
    message, proposal = k["cases"][ident]
    assert getattr(s, k["find"])(message) == ident
    got = read(client, k["get"](ident))
    body = s.save_body(got, ident)
    measures = got["added_by_the_company"]["rule_measures"]
    fields = (k["row_name"], "what_the_records_show", "rule", "mark")
    assert [tuple(r[f] for f in fields) for r in body["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures], \
        "every row is the system's, word for word"
    assert body["proposal"] == proposal and body["drafted_by"] == s.AUTHOR and body["summary"]

    saved = post(client, k["save"](ident), body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1, "the service accepts the body as it is posted"
    # what the record_holds check of the agent's test reads after the run
    holds = next(c for c in agents_test(form, message)["checks"] if c.get("check") == "record_holds")
    drafts = read(client, k["listed_as"](holds["with"][k["id_field"]]))["items"]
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
    meets_the_agents_own_checks(form, message, reply)
    return reply


def check_a_bad_message_stops_first_and_a_case_not_held_or_not_ended_saves_nothing(client, form):
    s, k = step(form), KINDS[form]
    first = k["first"]
    message = k["cases"][first][0]
    finder = getattr(s, k["find"])
    assert finder(message + " " + message) == first
    assert finder("''' ; import os ; ''' " + message) == first
    assert "must name one" in stops(finder, "Check it.")
    if k["not_held"]:
        answer = client.get(P + k["get"](k["not_held"]), headers=H)
        assert answer.status_code == 404 and "nothing was saved" in answer.json()["detail"], "the read step fails with the system's sentence"
    if k["set_reply"]:
        ident, said = k["set_reply"]
        assert finder(said) == ident
        got = read(client, k["get"](ident))
        assert got["set_reply"] is True
        stop = stops(s.save_body, got, ident)
        assert stop == "%s %s" % (got["sentence"], s.NOTHING), "the two sentences: the system's set reply and nothing saved"
        assert stop.split(" Nothing ")[0] in SCENARIOS
        refused = client.post(P + k["save"](ident), headers=H, json={k["id_field"]: ident, "rows": [
            {k["row_name"]: "x", "what_the_records_show": "x", "rule": "x", "mark": s.MARKS[0]}], "proposal": k["cases"][first][1]})
        assert refused.status_code == 409, "the service refuses a save for a period not ended"
    got = read(client, k["get"](first))
    assert "not read" in stops(s.save_body, {"detail": "No such record."})
    assert listed(client, form, first) == []
    return got


def broken_reads(got: dict, proposal: str) -> dict:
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
        "a row missing": (changed(rows=lambda r: r[:1] + r[2:]), "the rows are not"),
        "a row twice": (changed(rows=lambda r: r[:1] + r), "the rows are not"),
        "rows out of order": (changed(rows=lambda r: r[-1:] + r[:-1]), "the rows are not"),
        "a standing that is not a mark": (changed(row=-1, to={"standing": "fine"}), 'has the standing "fine"'),
        "a row with no sentence": (changed(row=0, to={"sentence": " "}), "has no sentence"),
        "a proposal the marks do not give": (changed(proposal_the_rules_give=proposal + " x"), "is not the one the marks give"),
    }


def check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, form):
    s, k = step(form), KINDS[form]
    ident = k["broken"]
    got = read(client, k["get"](ident))
    for name, (bad, words) in broken_reads(got, k["cases"][ident][1]).items():
        said = stops(lambda: s.save_body(bad, ident))
        assert ("does not hang together: " in said or "do not hang together: " in said) and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    other = next(i for i in k["cases"] if i != ident) if len(k["cases"]) > 1 else None
    if other:
        assert stops(lambda: s.save_body(got, other)).startswith("The message asks for ")
    assert listed(client, form, ident) == []


def check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, form):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    whose marks are changed, with the proposal changed to match where it must, hangs together, so it passes, and the
    draft would carry the wrong marks. SCENARIOS.md says otherwise."""
    s, k = step(form), KINDS[form]
    ident, make_wrong, words = k["wrong"]
    got = read(client, k["get"](ident))
    right = s.save_body(got, ident)
    wrong = s.save_body(make_wrong(copy.deepcopy(got)), ident)
    assert wrong["rows"] != right["rows"] and right["proposal"] == k["cases"][ident][1]
    assert words in scenario_line(k["scenario_key"](got), right["proposal"])
    saved = post(client, k["save"](ident), wrong)
    assert saved["applied"] is True, "the service takes the wrong draft too: only a person reading it can tell"


def check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, form):
    s, k = step(form), KINDS[form]
    ident = k["broken"]
    got = read(client, k["get"](ident))
    body = s.save_body(got, ident)
    fewer = post(client, k["save"](ident), dict(body, rows=body["rows"][:-1]))
    proposals = [o for _, o in getattr(s, "ORDER", None) or s.ONE_ORDER] + [s.OTHERWISE]
    other_proposal = next(p for p in proposals if p != body["proposal"])
    another = post(client, k["save"](ident), dict(body, proposal=other_proposal))
    for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
        assert "No reply was written." in stops(s.render_reply, got, wrong)
    held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
    reply = s.render_reply(got, held)
    assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply


def check_the_code_step_texts_run_end_to_end(client, form, as_json):
    s, k = step(form), KINDS[form]
    ident = k["first"]
    message = k["cases"][ident][0]
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(form)}
    values = {k["find_step"]: run(pasted(texts[k["steps"][0]], message, {}))}
    assert values[k["find_step"]] == ident
    values[k["read_step"]] = read(client, k["get"](ident))
    body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
    assert body == s.save_body(values[k["read_step"]], ident)
    values[k["save_step"]] = post(client, k["save"](ident), body)
    reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
    assert reply == s.render_reply(values[k["read_step"]], values[k["save_step"]])
    assert reply.splitlines()[-1] == "Proposal: " + k["cases"][ident][1]
    # the same read as an MCP tool's output, the JSON answer as its text
    wrapped = {"content": [{"type": "text", "text": json.dumps(values[k["read_step"]])}]}
    assert json.loads(run(pasted(texts[k["steps"][1]], "", dict(values, **{k["read_step"]: wrapped}), as_json)))["rows"] == body["rows"]
    # a read with no rows stops the check step, and a message with nothing to find stops the first
    values[k["read_step"]] = dict(values[k["read_step"]], added_by_the_company=dict(values[k["read_step"]]["added_by_the_company"], rule_measures=[]))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts[k["steps"][1]], "", values, as_json))
    assert str(stop.value).endswith(s.NOTHING)
    with pytest.raises(SystemExit):
        run(pasted(texts[k["steps"][0]], "Check it.", values))


def check_the_workflow_file_agrees_with_its_folder_and_the_clock(form, clock=True):
    k = KINDS[form]
    folder = AGENTS / k["agent"]
    a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
    assert a["type"] == "workflow" and a["form"] == "scheduled" and a["pack"] == "customer-service"
    assert a["demo_company_systems"] == ["support"]
    assert flow["agent"] == a["id"] and flow["name"] == a["name"] == k["name"] and flow["built_from"] == "workflow/"
    assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
    assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
    if clock:
        assert [f["id"] for f in flow["form"]] == k["form"] and flow["message"] == k["message"]
        assert all(f.get("required") is True and f["kind"] == "text" for f in flow["form"])
        trigger = flow["trigger"]
        assert trigger["kind"] == "clock" and trigger["also_by_hand"] is True and trigger["event"] is None
        assert trigger["schedule"]["cron"] and trigger["schedule"]["in_words"]
    saves = {c["tool"] for c in a["changes"]}
    assert k["tools"][1] in saves and not any(c["waits_for_approval"] for c in a["changes"])
    ops = [op for need in a["needs"] for op in need.get("operations", [])]
    assert set(k["tools"]) <= set(ops) and set(ops) - set(k["tools"]) <= {"list_support_rules", "get_conversation_review",
                                                                          "save_conversation_review", "get_review_sample",
                                                                          "save_review_sample"}
    assert flow["checks_on_a_cluster"]
    text = (folder / "workflow.yaml").read_text(encoding="utf-8")
    assert "has not been built on a cluster" not in text, "a record of our own build"
    for phrase in ("was started", "was built on", "passed on", "ran on"):
        assert phrase not in text
    # the message the Request step receives is a message the tests send
    pattern = re.sub(r"\\\{\\\{[a-z_]+\\\}\\\}", r"(.+?)", re.escape(k["message"]))
    sent = [t.get("input") or t["turns"][0] for t in load(folder / "tests.yaml")["tests"]]
    assert sum(1 for m in sent if re.fullmatch(pattern, m)) >= len(k["cases"])
    return flow

"""The workflow of a telecom agent checks a model's judgement in code, and that code agrees with this operator.

Each folder ../telecom/agents/<agent>/workflow/ holds step.py: the logic of the Code steps, plain Python. These tests
load each step.py by its path, read its inputs from this service at operator date 2026-11-28 through the same
operations the workflow's Tool steps call, and hold the step to three things: a right answer of the model leads to a
reply that passes the checks of the agent's tests.yaml and to a draft the operator saves, a wrong answer is refused
before anything is saved, and the text of each Code step is the text of step.py.

No model runs here. A test plays the model's part with the right answer, and with wrong answers.

The helpers and the tests at the top apply to every agent folder that holds workflow/step.py. The tests of one
workflow are in the section for it below, or in a file test_workflow_steps_<agent>.py next to this one.

The module is skipped when the telecom agent folders are not next to this copy of the operator.
"""
import ast
import contextlib
import importlib.util
import io
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import H

AGENTS = Path(__file__).resolve().parents[2] / "telecom" / "agents"
FORMS = sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py"))  # every agent that has a workflow folder
if not FORMS:
    pytest.skip("the telecom workflow folders are not next to this copy of the operator", allow_module_level=True)

STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
# A step's output in a Code step: {{n_<step>}} for a Tool step's whole output, $n_<step> for a model step's or a Code
# step's, "$n_<step>.result" for a Code step's printed text and "$n_<step>.text" for an agent step's reply. On a cluster
# a bare $n_ of a Tool step gives only the text field of its output, so a Tool step is always written with the braces.
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result|\.text)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)


# ---------------------------------------------------------------- helpers for every workflow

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


def agent_tests(agent: str) -> list:
    return yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]


def read(client, path: str) -> dict:
    """One read of the operator, as a Tool step gets it."""
    answer = client.get(path, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def pasted(text: str, message: str, values: dict, as_json: bool = False) -> str:
    """The text of a Code step with its variables filled in, as the builder is recorded to do it: the message as bare
    text, a step's output as a Python value (or, with as_json, as JSON), and a .result as bare text."""
    def value(found):
        given = values[found.group(1) or found.group(2)]
        if found.group(3):
            return str(given)
        return json.dumps(given) if as_json else repr(given)

    out = PLACEHOLDER.sub(value, text.replace("$trigger.message", message))
    out = re.sub(r"\$trigger\.([a-z_]+)", lambda found: str(values.get("trigger." + found.group(1), "")), out)  # a form field
    assert "$n_" not in out and "{{n_" not in out and "$trigger" not in out
    return out


def run(source: str) -> str:
    """Run the text of a Code step and return what it prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(source, "<code step>", "exec"), {"__name__": "code_step"})
    return printed.getvalue()


def definitions(source: str) -> dict:
    """Every function and every constant written at the top level of a Python text, by name, as a syntax tree."""
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            found[node.targets[0].id] = ast.dump(node.value)
    return found


def failures(reply: str, checks: list) -> list:
    """The checks of a test in tests.yaml that read only the reply, applied to it. The checks on tools are the
    workflow's own steps: a workflow calls the tools its table names and no other."""
    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    last = lines[-1] if lines else ""
    out = []
    for c in checks:
        kind, text = c["check"], last if c["check"] == "last_line_says" else reply
        if kind == "does_not_say":
            found = [x for x in c["any"] if x in text]
            if found:
                out.append("%s found %s" % (kind, found))
        elif kind in ("says", "last_line_says"):
            if "all" in c and [x for x in c["all"] if x not in text]:
                out.append("%s missing %s" % (kind, [x for x in c["all"] if x not in text]))
            if "any" in c and not any(x in text for x in c["any"]):
                out.append("%s none of %s" % (kind, c["any"]))
    return out


# ---------------------------------------------------------------- tests for every workflow

@pytest.mark.parametrize("agent", FORMS)
def test_a_step_file_uses_the_standard_library_only(agent):
    text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
    assert imported <= STANDARD_LIBRARY, imported


@pytest.mark.parametrize("agent", FORMS)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
    """The two would drift apart if one were edited alone: every function and constant in a Code step's text must be
    the one of that name in step.py, and every function of step.py must be in at least one Code step."""
    source = (workflow(agent) / "step.py").read_text(encoding="utf-8")
    master = definitions(source)
    files = code_steps(agent)
    assert files, "no code-step-*.py.txt in the folder"
    seen = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "$trigger.message" in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
        imported = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
        assert imported <= STANDARD_LIBRARY, (path.name, imported)
        filled = PLACEHOLDER.sub("None", text.replace("$trigger.message", ""))
        mine = definitions(filled)
        assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
        for name, tree in mine.items():
            assert name in master, "%s: %s is not in step.py" % (path.name, name)
            assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
        seen |= set(mine)
    functions = {name for name in master if not name.isupper()}
    assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)


@pytest.mark.parametrize("agent", FORMS)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    """On a cluster a bare $n_<tool step> in a Code step gives only the text field of the tool's output, and the code
    then fails to read it. A Tool step's output must be written {{n_<tool step>}}, which gives the whole output."""
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert tools, "no Tool step in the table"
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
    assert "—" not in readme, "an em dash"


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_lists_the_tests_it_answers_and_the_ones_it_leaves_out(agent):
    """Each workflow/README.md says which tests of tests.yaml it answers and which it leaves
    out, and why. Every test of the agent is named in one of the two lists."""
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    assert "## The tests it answers" in readme
    for test in agent_tests(agent):
        assert test["name"] in readme, "test not named in the README: %s" % test["name"]


# ---------------------------------------------------------------- trouble ticket enrichment

TTE = "trouble-ticket-enrichment"
TICKETS = ("TT-6001", "TT-6002", "TT-6003", "TT-6004", "TT-6005", "TT-6006")


def tte_right_answer(question: dict) -> dict:
    """The answer a careful reader gives: a note that says no test was run is quoted, every other note says nothing on a test."""
    out = []
    for note in question["notes"]:
        said = re.search(r"No [a-z ]*test has been run\.", note["text"])
        out.append({"note_id": note["note_id"], "mark": "says a test has not been run" if said else "says nothing on a test",
                    "says": said.group(0) if said else ""})
    return {"ticket_id": question["ticket_id"], "notes": out}


def tte_run(client, ticket_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(TTE)
    message = "Prepare the summary of trouble ticket %s." % ticket_id
    asked = s.find_ticket_id(message)
    ticket = read(client, "/assurance/tickets/%s" % asked)
    question = s.prepare(ticket, asked)
    judged = s.check_answer(ticket, answer if answer is not None else tte_right_answer(question))
    body = s.save_body(ticket, judged)
    saved = client.post("/assurance/tickets/%s/enrichments" % asked, json={k: v for k, v in body.items() if k != "ticket_id"}, headers=H)
    assert saved.status_code == 200, saved.text
    return ticket, judged, body, saved.json(), s.render_reply(ticket, judged, saved.json())


@pytest.mark.parametrize("ticket_id", TICKETS)
def test_tte_a_right_answer_passes_the_checks_of_its_test(client, ticket_id):
    tests = [t for t in agent_tests(TTE) if t.get("input") == "Prepare the summary of trouble ticket %s." % ticket_id
             and t["given"] == "operator_connected"]
    assert len(tests) == 1, ticket_id
    ticket, judged, body, saved, reply = tte_run(client, ticket_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/assurance/tickets/%s/enrichments" % ticket_id)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["findings"] == body["findings"]
    assert read(client, "/assurance/tickets/%s" % ticket_id)["status"] == ticket["status"]


def test_tte_after_an_approval_the_note_is_the_summary_the_reply_shows_word_for_word(client):
    """The step after the approval (steps 10 and 11 of workflow/README.md, the steps of workflow.yaml) sends the ticket and
    the version from the save's answer and no text. The note the system writes holds the reply's lines under Summary,
    above its Saved: line, word for word. A declined run calls nothing: the notes stay as the save left them."""
    before = read(client, "/assurance/tickets/TT-6002")
    ticket, judged, body, saved, reply = tte_run(client, "TT-6002")
    assert read(client, "/assurance/tickets/TT-6002")["note"] == before["note"]
    tests = [t for t in agent_tests(TTE) if t["given"] == "workflow_approved" and t.get("input") == "Prepare the summary of trouble ticket TT-6002."]
    assert len(tests) == 1 and failures(reply, tests[0]["checks"]) == [], reply
    added = client.post("/assurance/tickets/%s/notes" % saved["ticket_id"], headers=H,
                        json={"draft_version": saved["draft"]["version"], "added_by": "Maren Ostrell", "author_role": "engineer who owns the ticket"})
    assert added.status_code == 200, added.text
    note = added.json()["note"]
    shown = reply.split("\nSaved: ")[0].split("Summary\n", 1)[1]
    assert note["text"] == ("Version %d of the enrichment of TT-6002, drafted by Trouble Ticket Enrichment (workflow form), accepted by "
                            "Maren Ostrell.\n%s" % (saved["draft"]["version"], shown))
    after = read(client, "/assurance/tickets/TT-6002")
    assert after["note"] == before["note"] + [note] and after["status"] == before["status"]


def test_tte_a_ticket_with_no_alarm_quotes_the_note_that_no_test_was_run(client):
    *_, body, saved, reply = tte_run(client, "TT-6005")
    missing = [row for row in body["findings"] if row["mark"] == "missing"]
    assert len(missing) == 1 and 'TT-6005 note 1 says "No service test has been run."' in missing[0]["record_shows"]
    assert "TT-6005 note 1" in missing[0]["source"]


def test_tte_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model: an answer that says the note is silent on a test is well formed. It passes, and the
    row for the missing alarm then does not say that no test was run. The code cannot see that."""
    s = step(TTE)
    ticket = read(client, "/assurance/tickets/TT-6005")
    silent = {"ticket_id": "TT-6005", "notes": [{"note_id": "TT-6005 note 1", "mark": "says nothing on a test", "says": ""}]}
    rows = s.save_body(ticket, s.check_answer(ticket, silent))["findings"]
    assert "TT-6005 note 1" not in next(r for r in rows if r["mark"] == "missing")["record_shows"]


WRONG = [
    ("not JSON", "The note says no test was run.", "not one JSON object"),
    ("the wrong ticket", {"ticket_id": "TT-6001", "notes": [{"note_id": "TT-6005 note 1", "mark": "says nothing on a test", "says": ""}]},
     "names ticket TT-6001"),
    ("a note missing", {"ticket_id": "TT-6005", "notes": []}, "note TT-6005 note 1 is missing"),
    ("a note twice", {"ticket_id": "TT-6005", "notes": [{"note_id": "TT-6005 note 1", "mark": "says nothing on a test", "says": ""}] * 2},
     "given 2 times"),
    ("a note made up", {"ticket_id": "TT-6005", "notes": [{"note_id": "TT-6005 note 1", "mark": "says nothing on a test", "says": ""},
                                                          {"note_id": "TT-6005 note 2", "mark": "says nothing on a test", "says": ""}]},
     "TT-6005 note 2 is not a note of the ticket"),
    ("a mark outside the list", {"ticket_id": "TT-6005", "notes": [{"note_id": "TT-6005 note 1", "mark": "a test is needed", "says": ""}]},
     "which is not one of"),
    ("words the note does not hold", {"ticket_id": "TT-6005", "notes": [
        {"note_id": "TT-6005 note 1", "mark": "says a test has not been run", "says": "No line test has been run."}]},
     "does not hold word for word"),
    ("words that say nothing of a test", {"ticket_id": "TT-6005", "notes": [
        {"note_id": "TT-6005 note 1", "mark": "says a test has not been run", "says": "Nothing is down."}]},
     "say nothing of a test"),
    ("a silent note that still quotes", {"ticket_id": "TT-6005", "notes": [
        {"note_id": "TT-6005 note 1", "mark": "says nothing on a test", "says": "Nothing is down."}]},
     "still quotes words"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_tte_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(TTE)
    ticket = read(client, "/assurance/tickets/TT-6005")
    before = read(client, "/assurance/tickets/TT-6005/enrichments")["items"]
    with pytest.raises(SystemExit) as stop:
        s.check_answer(ticket, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")
    assert read(client, "/assurance/tickets/TT-6005/enrichments")["items"] == before


@pytest.mark.parametrize("message, fault", [("Prepare the summary of the ticket.", "It names none."),
                                            ("Compare TT-6001 with TT-6002.", "It names TT-6001, TT-6002.")])
def test_tte_a_message_without_one_ticket_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(TTE).find_ticket_id(message)
    assert fault in str(stop.value)


def test_tte_a_ticket_the_system_does_not_hold_ends_at_the_read(client):
    """Test 8 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/assurance/tickets/TT-6999", headers=H)
    assert answer.status_code == 404 and "TT-6999" in answer.text


def test_tte_another_ticket_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(TTE).prepare(read(client, "/assurance/tickets/TT-6001"), "TT-6002")
    assert "The message names TT-6002 and the ticket that was read is TT-6001." in str(stop.value)


def test_tte_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(TTE)
    ticket, judged, body, saved, _ = tte_run(client, "TT-6001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "start from the first alarm on the ticket's equipment, ALM-5034, raised 28 Nov 2026 at 07:42"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(ticket, judged, changed)
    assert "does not hold the summary that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(ticket, judged, {"applied": False, "message": "refused"})
    assert "did not say that the draft" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_tte_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(TTE)
    message = "Prepare the summary of trouble ticket TT-6002."
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(TTE)}
    ticket_id = run(pasted(files["1"], message, {}, as_json))
    assert ticket_id == "TT-6002"
    ticket = read(client, "/assurance/tickets/TT-6002")
    question = json.loads(run(pasted(files["2"], message, {"get_trouble_ticket": ticket, "find_the_ticket": ticket_id}, as_json)))
    assert question == s.prepare(ticket, ticket_id)
    answer = json.dumps(tte_right_answer(question))
    body = json.loads(run(pasted(files["3"], message, {"get_trouble_ticket": ticket, "read_the_notes": answer}, as_json)))
    assert body == s.save_body(ticket, s.check_answer(ticket, answer))
    saved = client.post("/assurance/tickets/TT-6002/enrichments", json={k: v for k, v in body.items() if k != "ticket_id"}, headers=H).json()
    reply = run(pasted(files["4"], message, {"get_trouble_ticket": ticket, "read_the_notes": answer, "save_ticket_enrichment": saved}, as_json))
    assert reply == s.render_reply(ticket, s.check_answer(ticket, answer), saved)

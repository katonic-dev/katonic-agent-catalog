"""The workflow form of an insurance agent checks a model's judgement in code, and that code agrees with this insurer.

Each folder ../insurance/agents/<agent>/workflow/ holds step.py: the logic of the Code steps, plain Python. These
tests load each step.py by its path, read its inputs from this service at insurer date 2026-11-26 through the same
operations the workflow's Tool steps call, and hold the step to three things: a right answer of the model leads to
the figures SCENARIOS.md gives, a wrong answer is refused before anything is worked out or saved, and the text of
each Code step is the text of step.py.

No model runs here. A test plays the model's part with the answer SCENARIOS.md gives, and with wrong answers.

The helpers and the three tests at the top apply to every agent folder that holds workflow/step.py. The tests of one
form are in the section for it below, or in a file test_workflow_steps_<group>.py next to this one.

The module is skipped when the workflow folders are not next to this copy of the insurer.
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

AGENTS = Path(__file__).resolve().parents[2] / "insurance" / "agents"
FORMS = sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py"))  # every agent that has a workflow form
if "settlement-calculation" not in FORMS:
    pytest.skip("the workflow folders are not next to this copy of the insurer", allow_module_level=True)

SCENARIOS = (Path(__file__).resolve().parents[1] / "SCENARIOS.md").read_text(encoding="utf-8")
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
# A step's output in a Code step: {{n_<step>}} for a Tool step's whole output, $n_<step> for a model step's or a Code
# step's, and "$n_<step>.result" for a Code step's printed text. On a cluster a bare $n_ of a Tool step gives only the
# text field of its output, so a Tool step is always written with the braces.
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)


# ---------------------------------------------------------------- helpers for every form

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


def section(heading: str) -> str:
    """One section of SCENARIOS.md, from its heading to the next heading of the same level or a higher one."""
    found = re.search(r"^(#+) %s$" % re.escape(heading), SCENARIOS, re.M)
    assert found, heading
    following = re.search(r"^#{1,%d} " % len(found.group(1)), SCENARIOS[found.end():], re.M)
    return SCENARIOS[found.start():found.end() + following.start() if following else len(SCENARIOS)]


def read(client, path: str) -> dict:
    """One read of the insurer, as a Tool step gets it."""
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


# ---------------------------------------------------------------- tests for every form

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
    """On a cluster a bare $n_<tool step> in a Code step gives only the text field of the tool's output, and the form
    then fails to read it. A Tool step's output must be written {{n_<tool step>}}, which gives the whole output."""
    tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
    assert tools, "no Tool step in the table"
    for path in code_steps(agent):
        bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
        assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_says_how_far_it_was_run(agent):
    readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
    for path in code_steps(agent):
        assert path.name in readme, path.name
    status = re.search(r"^(Written\. Not yet run on a cluster\.|Written\. Run once on a cluster through the builder's test run on .*\. "
                       r"Not yet built by hand, published or started by a trigger\.|Built in Katonic Studio on a cluster on .*\. "
                       r"Not yet (?:published or )?started by a trigger\..*|Built in Katonic Studio on a cluster on .*\. "
                       r"Started by a trigger on .*\..*)$", readme, re.M)
    assert status, "no status line that says how far the form was run"
    if "Run once" in status.group(1) or "test run" in status.group(1):
        assert "**The run on a cluster, " in readme, "a run claimed and not recorded"
    if status.group(1).startswith("Built"):
        assert "**Built in Studio, " in readme, "a build claimed and not recorded"
        if "published" in status.group(1).split("Not yet")[0]:
            assert "**Published, " in readme, "a publish claimed and not recorded"
        if "Started by a trigger on" in status.group(1):
            assert "**Started by a trigger, " in readme, "a start by a trigger claimed and not recorded"
    assert "—" not in readme, "an em dash"


# ---------------------------------------------------------------- settlement calculation

SETTLEMENT = "settlement-calculation"
ASK = "Work out the settlement for claim %s."

# The settlements of the "Working out a settlement" section of SCENARIOS.md: the lines not covered with their clause,
# then the system's figures. The last line of the reply is the one tests.yaml of the agent's folder expects.
SETTLEMENTS = {
    "CLM-4001": {"not_covered": {"DOC-4001-3-L4": "2.5"}, "limited": {"DOC-4001-3-L3": ("3.2", 500.0)},
                 "total_allowed": 2150.0, "deductible": 250.0, "deductible_clause": "4.1", "payable": 1900.0, "approver": "handler",
                 "last_line": "Proposal: refer to the adjuster: no decision on cover is recorded; the amount would be USD 1,900.00, "
                              "for the approval of the handler under rule HG-5"},
    "CLM-4004": {"not_covered": {}, "limited": {"DOC-4004-5-L2": ("3.4", 400.0)},
                 "total_allowed": 14600.0, "deductible": 400.0, "deductible_clause": "4.1", "payable": 14200.0, "approver": "senior adjuster",
                 "last_line": "Proposal: refer to the adjuster: no decision on cover is recorded; the amount would be USD 14,200.00, "
                              "for the approval of the senior adjuster under rule HG-5"},
    "CLM-4009": {"not_covered": {"DOC-4009-3-L4": "2.5"}, "limited": {"DOC-4009-3-L1": ("3.4", 1500.0)},
                 "total_allowed": 5600.0, "deductible": 500.0, "deductible_clause": "4.2", "payable": 5100.0, "approver": "senior adjuster",
                 "last_line": "Proposal: pay USD 5,100.00, for the approval of the senior adjuster under rule HG-5"},
}


def _settlement_reads(client, claim_id: str):
    """What the two read steps hand on: get_claim, then get_policy_wording with the wording id the claim gives."""
    claim = read(client, "/claims/claims/%s" % claim_id)
    wording = read(client, "/policy/wordings/%s" % claim["wording_id"])
    return claim, wording


def _model(question: dict, not_covered: dict, reason: str = "The clause names this kind of cost.") -> dict:
    """The model's part: one row for each line it was given, built only from the question it was given."""
    text_of = {c["clause"]: c["text"] for c in question["clauses_of_section_2"]}
    rows = []
    for line in question["lines"]:
        clause = not_covered.get(line["line_id"], "")
        rows.append({"line_id": line["line_id"], "amount": line["amount"], "mark": "not covered" if clause else "covered",
                     "clause": clause, "clause_text": text_of.get(clause, ""), "reason": reason if clause else ""})
    return {"claim_id": question["claim_id"], "lines": rows}


def _post(client, path: str, body: dict) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _settlement_drafts(client, claim_id: str) -> list:
    return read(client, "/claims/claims/%s/drafts" % claim_id)["settlement_drafts"]


def test_settlement_the_figures_here_are_the_ones_scenarios_gives():
    text = section("Working out a settlement")
    for claim_id, want in SETTLEMENTS.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % claim_id))
        assert "| {:,.2f} | {} |".format(want["payable"], want["approver"]) in row
        assert "= {:,.2f}".format(want["total_allowed"]) in row
        assert "less {:,.2f} ({})".format(want["deductible"], want["deductible_clause"]) in row
        for line_id, clause in want["not_covered"].items():
            assert line_id in row and "clause %s" % clause in row
        if not want["not_covered"]:
            assert "| none |" in row


@pytest.mark.parametrize("claim_id", sorted(SETTLEMENTS))
def test_settlement_a_right_answer_passes_and_leads_to_the_figures_of_scenarios(client, claim_id):
    s, want = step(SETTLEMENT), SETTLEMENTS[claim_id]
    assert s.find_claim_id(ASK % claim_id) == claim_id
    claim, wording = _settlement_reads(client, claim_id)
    question = s.prepare(claim, wording, claim_id)
    assert [x["line_id"] for x in question["lines"]] == [x["line_id"] for d in claim["documents"] for x in d.get("lines", [])]
    assert question["clauses_of_section_2"] and all(c["clause"].startswith("2.") for c in question["clauses_of_section_2"])
    assert "decision" not in question, "the model is not given the decision on cover: it judges lines only"

    judged = s.check_answer(claim, wording, _model(question, want["not_covered"]))
    body = s.save_body(claim, judged)
    assert {x["line_id"]: x["clause"] for x in body["excluded_lines"]} == want["not_covered"]
    assert body["drafted_by"] == s.AUTHOR
    if claim["decision"]:
        assert body["notes"].startswith("Cover was accepted by %s" % claim["decision"]["decided_by"])
    else:
        assert body["notes"] == "No decision on cover is recorded on the claim."

    # the same body goes to both operations: the calculation reads only the lines not covered
    calculation = _post(client, "/claims/claims/%s/settlement/calculate" % claim_id, body)
    assert calculation["saved"] is False and _settlement_drafts(client, claim_id) == []
    figures = (calculation["total_allowed"], calculation["deductible"], calculation["deductible_clause"],
               calculation["amount_payable"], calculation["approval_needed_from"])
    assert figures == (want["total_allowed"], want["deductible"], want["deductible_clause"], want["payable"], want["approver"])
    assert {r["line_id"]: (r["clause"], r["allowed"]) for r in calculation["lines"] if r["limited"]} == want["limited"]

    saved = _post(client, "/claims/claims/%s/settlement" % claim_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert saved["draft"]["amount_payable"] == want["payable"] and saved["draft"]["drafted_by"] == s.AUTHOR
    assert len(_settlement_drafts(client, claim_id)) == 1

    reply = s.render_reply(claim, judged, calculation, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == want["last_line"]
    assert lines.index("") <= 6, "the summary is at most six lines under its heading"
    assert "Saved: the draft calculation was saved as version 1." in lines
    assert "| # | Line | Claimed | Allowed | Clause | Mark | Note |" in lines
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(question["lines"]) + 4)]
    assert all(x.count("|") == 8 for x in table), "every row has seven cells"
    assert sum("| worked out |" in x for x in table) == 3
    assert sum("| not covered |" in x for x in table) == len(want["not_covered"])
    assert sum("| limited |" in x for x in table) == len(want["limited"])
    at = lines.index("Working")
    assert lines[at + 1:at + 1 + len(calculation["working"])] == calculation["working"]
    assert "USD {:,.2f}".format(want["payable"]) in reply and "_" not in reply
    assert not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a date as the system stores it"

    # the checks the agent's own tests make on a reply, for the test of this claim
    tests = yaml.safe_load((AGENTS / SETTLEMENT / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ASK % claim_id and t["given"] == "insurer_connected"]
    assert len(mine) == 1
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in reply], check
        elif check["check"] == "last_line_says":
            assert all(x in lines[-1] for x in check["all"]), check

    # a draft and nothing else: no decision, no payment, no change of status
    after = read(client, "/claims/claims/%s" % claim_id)
    assert (after["status"], after["decision"], after["payments"]) == (claim["status"], claim["decision"], [])


def _wrong_answers(question: dict, right: dict) -> dict:
    """Wrong answers of the model, each with the words the refusal must hold."""
    first, last = question["lines"][0]["line_id"], question["lines"][-1]["line_id"]

    def changed(line_id=last, **fields):
        answer = json.loads(json.dumps(right))
        for row in answer["lines"]:
            if row["line_id"] == line_id:
                row.update(fields)
        return answer

    limit = "3.4"
    return {
        "a line missing": ({"claim_id": right["claim_id"], "lines": right["lines"][1:]}, "line %s is missing" % first),
        "a line twice": ({"claim_id": right["claim_id"], "lines": right["lines"] + right["lines"][:1]}, "line %s is given 2 times" % first),
        "a line the claim does not hold": (
            {"claim_id": right["claim_id"], "lines": right["lines"] + [dict(right["lines"][0], line_id="DOC-4009-3-L9")]},
            "DOC-4009-3-L9 is not a line of the claim"),
        "a clause that is not in the wording": (changed(clause="2.9"), "names clause 2.9, which is not a clause of section 2"),
        "a limit given as the clause": (changed(clause=limit), "names clause %s, which is not a clause of section 2" % limit),
        "no clause on a line not covered": (changed(clause=""), "which is not a clause of section 2"),
        "a clause on a line marked covered": (changed(line_id=first, clause="2.5"), "is marked covered and still names a clause"),
        "the text of another clause": (changed(clause="2.4"), "does not give the text of clause 2.4 word for word"),
        "the text of the clause reworded": (changed(clause_text="The cost of improving the home."), "does not give the text of clause 2.5 word for word"),
        "a mark outside the list": (changed(mark="excluded"), 'has the mark "excluded", which is not one of: covered, not covered, cannot tell'),
        "a changed amount": (changed(line_id=first, amount=question["lines"][0]["amount"] + 100), "line %s is given the amount" % first),
        "an amount as text": (changed(line_id=first, amount="1,900.00"), "line %s is given the amount" % first),
        "no reason": (changed(reason=" "), "line %s has no reason" % last),
        "a figure worked out in the reason": (changed(reason="Only 1,200.00 of it is an improvement."), "holds the figure 1,200.00"),
        "another claim": (dict(right, claim_id="CLM-4001"), "it names claim CLM-4001 and the claim read is CLM-4009"),
        "words in place of JSON": ("The underfloor heating is not covered.", "it is not one JSON object with a list named lines"),
        "no list of lines": ({"claim_id": right["claim_id"]}, "it is not one JSON object with a list named lines"),
    }


def test_settlement_a_wrong_answer_is_refused_and_nothing_is_worked_out_or_saved(client):
    s = step(SETTLEMENT)
    claim, wording = _settlement_reads(client, "CLM-4009")
    question = s.prepare(claim, wording, "CLM-4009")
    right = _model(question, SETTLEMENTS["CLM-4009"]["not_covered"])
    s.check_answer(claim, wording, right)
    cases = _wrong_answers(question, right)
    assert len(cases) == 17
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(claim, wording, answer)
        said = str(stop.value)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was worked out or saved."), name
    assert _settlement_drafts(client, "CLM-4009") == []

    # two faults are both named
    answer = json.loads(json.dumps(right))
    answer["lines"][0]["mark"], answer["lines"] = "maybe", answer["lines"][:-1]
    with pytest.raises(SystemExit) as stop:
        s.check_answer(claim, wording, answer)
    assert "is missing" in str(stop.value) and 'has the mark "maybe"' in str(stop.value)


def test_settlement_the_answer_is_read_as_text_in_a_fence_or_under_a_key(client):
    s = step(SETTLEMENT)
    claim, wording = _settlement_reads(client, "CLM-4009")
    right = _model(s.prepare(claim, wording), SETTLEMENTS["CLM-4009"]["not_covered"])
    want = s.check_answer(claim, wording, right)
    text = json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}, {"content": "Here it is:\n" + text}):
        assert s.check_answer(claim, wording, form) == want
    # the reads may arrive as JSON text too
    assert s.check_answer(json.dumps(claim), json.dumps(wording), text) == want


def test_settlement_code_cannot_tell_a_wrong_judgement_from_a_right_one(client):
    """The limit of the form, held here so that nobody reads more into the checks: an answer that leaves the valet in
    is well formed, so it passes, and the system then gives the figure SCENARIOS.md calls wrong."""
    s = step(SETTLEMENT)
    claim, wording = _settlement_reads(client, "CLM-4001")
    judged = s.check_answer(claim, wording, _model(s.prepare(claim, wording), {}))
    calculation = _post(client, "/claims/claims/CLM-4001/settlement/calculate", s.save_body(claim, judged))
    assert calculation["amount_payable"] == 1980.0
    assert "1,980.00, which is wrong" in section("Working out a settlement")


def test_settlement_a_line_the_model_cannot_tell_about_stays_in_and_goes_to_the_adjuster(client):
    s = step(SETTLEMENT)
    claim, wording = _settlement_reads(client, "CLM-4009")
    question = s.prepare(claim, wording)
    answer = _model(question, {})
    clause = next(c for c in question["clauses_of_section_2"] if c["clause"] == "2.5")
    answer["lines"][-1].update(mark="cannot tell", clause="2.5", clause_text=clause["text"],
                               reason="The invoice does not say whether the heating replaces one that was there before.")
    judged = s.check_answer(claim, wording, answer)
    body = s.save_body(claim, judged)
    assert body["excluded_lines"] == []
    assert "The adjuster must settle this first: the file does not settle whether clause 2.5 applies to line DOC-4009-3-L4" in body["notes"]
    calculation = _post(client, "/claims/claims/CLM-4009/settlement/calculate", body)
    saved = _post(client, "/claims/claims/CLM-4009/settlement", body)
    reply = s.render_reply(claim, judged, calculation, saved)
    assert reply.splitlines()[-1].startswith("Proposal: refer to the adjuster: the file does not settle whether clause 2.5 applies to line DOC-4009-3-L4")
    assert "Proposal: pay" not in reply and "| not covered |" not in reply
    assert "clause 2.5 may apply and the file does not settle it" in reply


def test_settlement_stops_before_the_model_on_a_declined_claim_a_bad_message_and_a_wording_that_is_not_the_claims(client):
    s = step(SETTLEMENT)
    claim, wording = _settlement_reads(client, "CLM-4010")
    with pytest.raises(SystemExit) as stop:
        s.prepare(claim, wording, "CLM-4010")
    assert str(stop.value) == ("Claim CLM-4010 was declined by Fenella Arkwright, adjuster, on 20 Nov 2026 under clause 2.2. "
                               "No settlement was worked out and nothing was saved.")

    for message in ("Work out the settlement.", "Work out CLM-4009 and CLM-4001.", "claim CLM-40091", "claim clm-4009", "XCLM-4009"):
        with pytest.raises(SystemExit) as stop:
            s.find_claim_id(message)
        assert "must name one claim by its id" in str(stop.value)
    assert s.find_claim_id("CLM-4009, and again CLM-4009.") == "CLM-4009"
    assert s.find_claim_id("''' ; import os ; ''' CLM-4004") == "CLM-4004"

    claim, _ = _settlement_reads(client, "CLM-4009")
    motor = read(client, "/policy/wordings/TMI-MOT-01")
    for bad in (motor, {}, dict(wording, version="1"), dict(wording, clauses=[c for c in wording["clauses"] if not c["clause"].startswith("2.")])):
        with pytest.raises(SystemExit) as stop:
            s.prepare(claim, bad, "CLM-4009")
        assert "cannot be read as the claim names it" in str(stop.value) and "no line was judged" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(claim, wording, "CLM-4001")
    assert "The message names CLM-4001 and the claim that was read is CLM-4009." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(dict(claim, documents=[d for d in claim["documents"] if "lines" not in d]), wording)
    assert "has no invoice or estimate line" in str(stop.value)


def test_settlement_no_reply_is_written_when_the_systems_answers_are_not_those_of_the_checked_lines(client):
    s = step(SETTLEMENT)
    claim, wording = _settlement_reads(client, "CLM-4009")
    judged = s.check_answer(claim, wording, _model(s.prepare(claim, wording), SETTLEMENTS["CLM-4009"]["not_covered"]))
    body = s.save_body(claim, judged)
    path = "/claims/claims/CLM-4009/settlement"
    calculation, other = _post(client, path + "/calculate", body), _post(client, path + "/calculate", {"excluded_lines": []})
    saved = _post(client, path, body)
    assert s.render_reply(claim, judged, calculation, saved)
    # a step wired to the wrong output, a save that was not applied, and a draft with other figures
    for wrong in ((other, saved), (calculation, {"applied": True, "draft": dict(other, version=2)}),
                  (calculation, dict(saved, applied=False)), (calculation, {"detail": "refused"}),
                  (calculation, {"applied": True, "draft": dict(saved["draft"], amount_payable=5100.01)}),
                  (_post(client, "/claims/claims/CLM-4001/settlement/calculate", {"excluded_lines": []}), saved)):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(claim, judged, *wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_settlement_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    """Each Code step's text is run as it would be pasted, with its variables filled in from the real reads."""
    s, claim_id = step(SETTLEMENT), "CLM-4009"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(SETTLEMENT)}
    assert sorted(texts) == ["code-step-1-find-the-claim.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {}

    values["find_the_claim"] = run(pasted(texts["code-step-1-find-the-claim.py.txt"], ASK % claim_id, values))
    assert values["find_the_claim"] == claim_id
    values["get_claim"], values["get_policy_wording"] = _settlement_reads(client, values["find_the_claim"])

    printed = run(pasted(texts["code-step-2-check-the-reads.py.txt"], "", values, as_json))
    question = json.loads(printed)
    assert question == s.prepare(values["get_claim"], values["get_policy_wording"], claim_id)

    # the model's reply, handed on as a dict with the text under one key
    values["judge_the_lines"] = {"text": json.dumps(_model(question, SETTLEMENTS[claim_id]["not_covered"]))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(values["get_claim"], values["get_policy_wording"], values["judge_the_lines"])
    assert body == s.save_body(values["get_claim"], judged)

    values["calculate_settlement"] = _post(client, "/claims/claims/%s/settlement/calculate" % claim_id, body)
    values["save_settlement_calculation"] = _post(client, "/claims/claims/%s/settlement" % claim_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(values["get_claim"], judged, values["calculate_settlement"], values["save_settlement_calculation"])
    assert reply.splitlines()[-1] == SETTLEMENTS[claim_id]["last_line"]

    # a wrong answer stops the third step with a sentence, and the first step stops on a message with no claim
    values["judge_the_lines"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert "Nothing was worked out or saved." in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-claim.py.txt"], "Work out the settlement.", values))

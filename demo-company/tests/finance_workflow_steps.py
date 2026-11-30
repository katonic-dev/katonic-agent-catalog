"""What the three test files of the finance workflows share. Not a test file itself.

Each finance workflow agent holds a folder ../finance/agents/<agent>/workflow/ with step.py: the logic of the Code
steps, plain Python. A test file of one group (test_workflow_steps_finance_*.py) describes each of its workflows in a
KINDS entry and calls generic_tests(KINDS), which gives it the tests every workflow must pass: a right read leads to the
draft and the reply the agent's tests.yaml expects, a read that does not hang together is refused before anything is
saved, a record the system does not hold fails the read, and the text of each Code step is the text of step.py and runs
end to end. None of the eleven has a model step: the system's read gives every finding, so nothing plays a model's part.

A KINDS entry:
  find      the name of the function of step.py that takes the message and returns what the read is asked for
  read      what the read step asks for, as a path of this service, from what find returned
  save      the path of the save, from what find returned; list: the path that lists the drafts (default: save)
  tools     the read and the save, as the Tool steps of the README's table name them
  steps     the code step files, in order: find, check the read (prints the body), write the reply, then any others
  find_step the id the later code files give the first step ($n_<find_step>.result or .json)
  cases     {message: proposal}, one for each right-answer test of tests.yaml that the workflow answers
  stops     {message: words}, a read the system answers and the code must stop before the save, with words of the stop
  not_held  [message], the system answers 404 and the run ends at the read step
  name      the field of a body row that names the row, which holds the system's item
  skip_tests {test name: reason}, a generic test that cannot hold for this workflow, and why; the group's file then
            holds the workflow to the same point in a test of its own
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

from company_demo.app import create_app
from conftest import H, make_env

AGENTS = Path(__file__).resolve().parents[2] / "finance" / "agents"
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result|\.json)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)


def forms(kinds):
    return [a for a in kinds if (AGENTS / a / "workflow" / "step.py").is_file()]


def workflow(agent):
    return AGENTS / agent / "workflow"


def step(agent):
    path = workflow(agent) / "step.py"
    spec = importlib.util.spec_from_file_location("finance_step_" + agent.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_steps(agent):
    return sorted(workflow(agent).glob("code-step-*.py.txt"))


def get(client, path):
    answer = client.get(path, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def post(client, path, body, status=200):
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def drafts(client, path):
    found = get(client, path)
    return found["items"] if isinstance(found, dict) and "items" in found else found


def pasted(text, message, values, as_json=False):
    """The text of a Code step with its variables filled in: the message and the form's fields as bare text, a step's
    output as a Python value (or, with as_json, as JSON), a .result as bare text and a .json as the JSON text."""
    def value(found):
        given = values[found.group(1) or found.group(2)]
        if found.group(3) == ".result":
            return str(given)
        if found.group(3) == ".json":
            return json.dumps(given)
        return json.dumps(given) if as_json else repr(given)

    out = re.sub(r"\$trigger\.message", lambda m: message, text)
    out = re.sub(r"\$trigger\.[a-z_]+", "", out)
    out = PLACEHOLDER.sub(value, out)
    assert "$n_" not in out and "{{n_" not in out and "$trigger" not in out
    return out


def run(source):
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(source, "<code step>", "exec"), {"__name__": "code_step"})
    return printed.getvalue()


def definitions(source):
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            found[node.targets[0].id] = ast.dump(node.value)
    return found


def stops(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def meets_the_agents_own_checks(agent, ask, reply):
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in reply.lower()], (check, [x for x in check["any"] if x.lower() in reply.lower()])
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def the_drafts_record(agent, ask):
    """What the record_holds check of the test with this message asks of the newest draft."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "company_connected"][0]
    return [c for c in mine["checks"] if c["check"] == "record_holds"]


def generic_tests(kinds):
    """The tests every finance workflow passes. Put them into the calling module: globals().update(generic_tests(KINDS))."""
    FORMS = forms(kinds)

    def only(test, items):
        """The agents, or (agent, message) pairs, a generic test is run for: all but those whose KINDS entry skips it."""
        return [i for i in items if test not in kinds[i if isinstance(i, str) else i[0]].get("skip_tests", {})]

    RIGHT = [(agent, ask) for agent in FORMS for ask in kinds[agent]["cases"]]
    STOPS = [(agent, ask) for agent in FORMS for ask in kinds[agent].get("stops", {})]

    @pytest.fixture()
    def client():
        return TestClient(create_app(make_env()))

    @pytest.mark.parametrize("agent", only("test_a_step_file_uses_the_standard_library_only", FORMS))
    def test_a_step_file_uses_the_standard_library_only(agent):
        text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
        assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY

    @pytest.mark.parametrize("agent", only("test_every_code_step_holds_the_functions_of_the_step_file_unchanged", FORMS))
    def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
        master = definitions((workflow(agent) / "step.py").read_text(encoding="utf-8"))
        files = code_steps(agent)
        assert [p.name for p in files] == sorted(kinds[agent]["steps"])
        seen = set()
        for path in files:
            text = path.read_text(encoding="utf-8")
            assert "$trigger.message" in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
            assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY, path.name
            mine = definitions(PLACEHOLDER.sub("None", re.sub(r"\$trigger\.[a-z_]+", "", text)))
            assert [name for name in mine if not name.isupper()], "%s holds no function" % path.name
            for name, tree in mine.items():
                assert name in master, "%s: %s is not in step.py" % (path.name, name)
                assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
            seen |= set(mine)
        functions = {name for name in master if not name.isupper()}
        assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)

    @pytest.mark.parametrize("agent", only("test_a_code_step_takes_a_tool_steps_output_whole", FORMS))
    def test_a_code_step_takes_a_tool_steps_output_whole(agent):
        tools = set(TOOL_ROW.findall((workflow(agent) / "README.md").read_text(encoding="utf-8")))
        assert set(kinds[agent]["tools"]) <= tools, "the table names the read and the save as Tool steps"
        for path in code_steps(agent):
            bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
            assert not bare & tools, "%s: a Tool step written bare: %s" % (path.name, sorted(bare & tools))

    @pytest.mark.parametrize("agent", only("test_the_readme_names_every_code_step_and_its_sections", FORMS))
    def test_the_readme_names_every_code_step_and_its_sections(agent):
        readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
        for path in code_steps(agent):
            assert path.name in readme, path.name
        assert "A run makes no model call." in readme
        for heading in ("## What this workflow guarantees, and what it does not", "## The steps", "## The trigger",
                        "## The tests it answers", "## Build it by hand", "## State", "## What this workflow does not do yet"):
            assert heading in readme, heading
        assert chr(0x2014) not in readme, "an em dash"

    @pytest.mark.parametrize("agent", only("test_the_canvas_holds_each_code_step_word_for_word", FORMS))
    def test_the_canvas_holds_each_code_step_word_for_word(agent):
        canvas = yaml.safe_load((AGENTS / agent / "workflow.canvas.yaml").read_text(encoding="utf-8"))
        codes = [n["config"]["code"] for n in canvas["nodes"] if n["kind"] == "code"]
        assert codes == [p.read_text(encoding="utf-8").rstrip("\n") for p in code_steps(agent)]
        assert [n["kind"] for n in canvas["nodes"]][0] == "in" and canvas["nodes"][-1]["kind"] == "out"

    @pytest.mark.parametrize("agent,ask", only("test_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect", RIGHT))
    def test_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect(client, agent, ask):
        s, k = step(agent), kinds[agent]
        found = getattr(s, k["find"])(ask)
        got = get(client, k["read"](found))
        body = s.save_body(got, found)
        measures = got["added_by_the_company"]["rule_measures"]
        assert [r[k["name"]] for r in body["rows"]] == [m["item"] for m in measures], "one row for each of the system's, in its order"
        assert body["proposal"] == k["cases"][ask] and body["drafted_by"] == s.AUTHOR and body["summary"]
        before = len(drafts(client, k.get("list", k["save"])(found)))
        saved = post(client, k["save"](found), body)
        assert saved["applied"] is True and saved["draft"]["version"] == before + 1
        newest = drafts(client, k.get("list", k["save"])(found))[-1]
        assert newest["proposal"] == k["cases"][ask] and newest["rows"] == body["rows"] and newest["summary"] == body["summary"]
        for check in the_drafts_record(agent, ask):
            assert all(newest.get(f) for f in check.get("filled", [])), check
            assert all(newest.get(f) == v for f, v in (check.get("latest") or {}).items()), check

        reply = s.render_reply(got, saved)
        lines = reply.splitlines()
        assert lines[0] == "Summary" and lines[-1] == "Proposal: " + k["cases"][ask]
        assert lines.index("") <= 7, "the summary is at most six lines under its heading"
        assert lines[lines.index("") - 1].startswith("Saved: version %d of the " % (before + 1))
        header = lines.index(s.COLUMNS)
        assert lines[header - 2] == s.HEADING and lines[header + 1] == s.RULE_LINE
        cells = s.COLUMNS.count("|")
        table = [x for x in lines[header + 2:] if x.startswith("| ")]
        assert len(table) == len(measures) and all(x.count("|") == cells for x in table), "every row has its cells"
        assert "_" not in reply, "a field name"
        assert not re.search(r"(?<![A-Z-])\d{4}-\d{2}-\d{2}", reply), "a date as the system stores it (a record id such as PR-2026-11-24 is not one)"
        meets_the_agents_own_checks(agent, ask, reply)

    @pytest.mark.parametrize("agent,ask", only("test_a_read_the_code_must_stop_saves_nothing", STOPS))
    def test_a_read_the_code_must_stop_saves_nothing(client, agent, ask):
        s, k = step(agent), kinds[agent]
        found = getattr(s, k["find"])(ask)
        got = get(client, k["read"](found))
        said = stops(s.save_body, got, found)
        assert k["stops"][ask] in said and said.endswith(s.NOTHING), said

    @pytest.mark.parametrize("agent", only("test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first", FORMS))
    def test_a_record_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client, agent):
        s, k = step(agent), kinds[agent]
        for ask in k["not_held"]:
            answer = client.get(k["read"](getattr(s, k["find"])(ask)), headers=H)
            assert answer.status_code == 404 and "Nothing" in answer.json()["detail"], "the read step fails with the system's sentence"
        for message in k.get("bad_messages", ["Do it."]):
            assert "must name" in stops(getattr(s, k["find"]), message), message
        assert "was not read" in stops(s.save_body, {"detail": "No such record."}, getattr(s, k["find"])(next(iter(k["cases"]))))

    @pytest.mark.parametrize("agent", only("test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved", FORMS))
    def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
        s, k = step(agent), kinds[agent]
        ask = list(k["cases"])[-1]
        found = getattr(s, k["find"])(ask)
        got = get(client, k["read"](found))
        before = len(drafts(client, k.get("list", k["save"])(found)))

        def changed(fn):
            bad = copy.deepcopy(got)
            fn(bad["added_by_the_company"])
            return bad

        def setrow(i, **to):
            return lambda a: a["rule_measures"][i].update(to)

        broken = {
            "a row missing": (changed(lambda a: a.update(rule_measures=a["rule_measures"][:-1])), ""),
            "a row twice": (changed(lambda a: a.update(rule_measures=a["rule_measures"] + a["rule_measures"][-1:])), ""),
            "a standing that is not a mark": (changed(setrow(-1, standing="fine")), 'has the standing "fine", which is not a mark'),
            "a row with no sentence": (changed(setrow(0, sentence=" ")), "has no sentence"),
            "a proposal the marks do not give": (changed(lambda a: a.update(proposal_the_rules_give="for nobody")), "is not the one the marks give"),
        }
        for name, (bad, words) in broken.items():
            said = stops(s.save_body, bad, found)
            assert "does not hang together: " in said and words in said, (name, said)
            assert said.endswith(s.NOTHING), name
        assert len(drafts(client, k.get("list", k["save"])(found))) == before

    @pytest.mark.parametrize("agent", only("test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so", FORMS))
    def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
        s, k = step(agent), kinds[agent]
        ask = list(k["cases"])[0]
        found = getattr(s, k["find"])(ask)
        got = get(client, k["read"](found))
        body = s.save_body(got, found)
        fewer = dict(post(client, k["save"](found), body))
        fewer["draft"] = dict(fewer["draft"], rows=body["rows"][:-1])
        another = dict(fewer, draft=dict(fewer["draft"], rows=body["rows"], proposal="something else"))
        for wrong in (fewer, another, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
            assert "No reply was written." in stops(s.render_reply, got, wrong)
        held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
        reply = s.render_reply(got, held)
        assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines() and "Saved: version" not in reply

    @pytest.mark.parametrize("as_json", [False, True])
    @pytest.mark.parametrize("agent", only("test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives", FORMS))
    def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, agent, as_json):
        s, k = step(agent), kinds[agent]
        ask = next(iter(k["cases"]))
        texts = [p.read_text(encoding="utf-8") for p in (workflow(agent) / n for n in k["steps"])]
        get_tool, save_tool = k["tools"]
        values = {}
        printed = run(pasted(texts[0], ask, values))
        found = getattr(s, k["find"])(ask)
        assert printed == (found if isinstance(found, str) else json.dumps(found))
        values[k["find_step"]] = found
        values[get_tool] = get(client, k["read"](found))
        body = json.loads(run(pasted(texts[1], "", values, as_json)))
        assert body == s.save_body(values[get_tool], found)
        values[save_tool] = post(client, k["save"](found), body)
        reply = run(pasted(texts[2], "", values, as_json))
        assert reply == s.render_reply(values[get_tool], values[save_tool])
        assert reply.splitlines()[-1] == "Proposal: " + k["cases"][ask]
        values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
        with pytest.raises(SystemExit) as stop:
            run(pasted(texts[1], "", values, as_json))
        assert str(stop.value).endswith(s.NOTHING)
        with pytest.raises(SystemExit):
            run(pasted(texts[0], k.get("bad_messages", ["Do it."])[0], values))

    @pytest.mark.parametrize("agent", only("test_the_workflow_file_names_its_agent_its_folder_and_a_message_the_tests_send", FORMS))
    def test_the_workflow_file_names_its_agent_its_folder_and_a_message_the_tests_send(agent):
        folder = AGENTS / agent
        a, flow = yaml.safe_load((folder / "agent.yaml").read_text(encoding="utf-8")), yaml.safe_load((folder / "workflow.yaml").read_text(encoding="utf-8"))
        assert flow["agent"] == a["id"] and flow["name"] == a["name"] and flow["built_from"] == "workflow/" and flow["result"] == "workflow"
        assert "wraps" not in flow and all(s["kind"] in ("approval", "tool") for s in flow.get("steps") or [])
        pattern = re.sub(r"\\\{\\\{\s*[a-z_]+\s*\\\}\\\}", r"(.*?)", re.escape(flow["message"]))
        assert any(re.fullmatch(pattern, ask) for ask in kinds[agent]["cases"]), flow["message"]

    return {name: value for name, value in locals().items() if name.startswith("test_") or name == "client"}

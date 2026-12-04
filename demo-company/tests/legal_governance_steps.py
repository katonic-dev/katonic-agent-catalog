"""The step tests of the legal pack's governance agents, written once and made for each agent by its own test file.

Contract Expiry and Notice Watch, Litigation Hold Check, Board Resolution Preparation, Regulatory Change Impact Note,
Power of Attorney Check and Vendor Data Processing Agreement Check each hold a folder ../legal/agents/<agent>/workflow/
with step.py: the logic of the Code steps, plain Python. make(agent) gives the tests of one agent; its file
test_workflow_steps_<agent>.py puts them in its own module. Each test loads step.py by its path, reads its inputs from
this service at company date 2026-11-30 through the same operations the workflow's Tool steps call, and holds the step to
three things: a right read leads to the draft and the reply SCENARIOS.md gives, a read that does not hang together is
refused before anything is saved, and the text of each Code step is the text of step.py.

None of the six forms has a model step: the system's read gives every finding, so no model runs. The part a model would
play is played by changed copies of real reads: wrong reads the code must refuse, and one well-formed read for each form
that is wrong, which the code cannot tell from a right one (the limit of the form, held on purpose).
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

AGENTS = Path(__file__).resolve().parents[2] / "legal" / "agents"
SCENARIOS_FILE = Path(__file__).resolve().parents[1] / "SCENARIOS.md"
STANDARD_LIBRARY = {"json", "datetime", "fractions", "sys", "re"}
PLACEHOLDER = re.compile(r"\{\{n_([a-z_]+)\}\}|\$n_([a-z_]+)(\.result)?")
TOOL_ROW = re.compile(r"^\|\s*\d+\s*\|[^|]*\|\s*Tool\s*\|\s*`([a-z_]+)`", re.M)
P = "/legal"
TODAY_ID = "2026-11-30"
CC, DC, GC, CO, PC = ("for commercial counsel, ", "for disputes counsel, ", "for the general counsel, ",
                      "for corporate counsel, ", "for privacy counsel, ")


def _by_id(base):
    return {"get": lambda c: base + "/" + c, "save": lambda c: base + "/" + c + "/reviews",
            "listing": lambda c: base + "/" + c + "/reviews"}


KINDS = {
    "contract-expiry-and-notice-watch": dict(
        ask="Watch the contract notices for %s.", find="find_contract", param="contract", saved_as="watch_id",
        get=lambda c: "/contract-notice-watch?contract=" + c, save=lambda c: "/contract-notice-watch/reviews",
        listing=lambda c: "/contract-notice-watch/reviews?contract=" + c,
        steps=["code-step-1-find-the-contract.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        tools=("get_contract_notice_watch", "save_contract_notice_watch"), list_op="list_contract_notice_watches",
        find_step="find_the_contract", prefix="LCT-", digits=("5101", "5102"), not_held="LCT-5199",
        cases={"LCT-5101": CC + "notices to send", "LCT-5102": CC + "no notice to send", "LCT-5103": CC + "notices to send",
               "LCT-5104": CC + "a notice day has passed", "LCT-5105": "for the contract owner, a contract expiring",
               "LCT-5106": CC + "no notice to send", "LCT-5107": CC + "a record is incomplete",
               "today": CC + "a record is incomplete"},
        broken="today", wrong=("LCT-5104", "passed", "nothing due"), form="scheduled"),
    "litigation-hold-check": dict(
        ask="Check litigation hold notice %s.", find="find_hold_id", param="hold_id", saved_as="hold_id",
        **_by_id("/litigation-hold-checks"),
        steps=["code-step-1-find-the-notice.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        tools=("get_litigation_hold_check", "save_litigation_hold_check"), list_op="list_litigation_hold_checks",
        find_step="find_the_notice", prefix="LHN-", digits=("5201", "5202"), not_held="LHN-5299",
        cases={"LHN-5201": DC + "every custodian has acknowledged", "LHN-5202": DC + "custodians not notified",
               "LHN-5203": DC + "acknowledgements to chase", "LHN-5204": DC + "acknowledgements awaited",
               "LHN-5205": DC + "the custodian list is not on record"},
        broken="LHN-5202", wrong=("LHN-5203", "not acknowledged", "acknowledged"), form="by_hand"),
    "board-resolution-preparation": dict(
        ask="Prepare the board resolution for decision request %s.", find="find_request_id", param="request_id",
        saved_as="request_id", **_by_id("/board-resolution-preparations"),
        steps=["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        tools=("get_board_resolution_preparation", "save_board_resolution_draft"), list_op="list_board_resolution_drafts",
        find_step="find_the_request", prefix="BDR-", digits=("5301", "5302"), not_held="BDR-5399",
        cases={"BDR-5301": GC + "a resolution to put to the board",
               "BDR-5302": GC + "no resolution needed, the decision is delegated",
               "BDR-5303": GC + "a control point first", "BDR-5304": "back to the requester, information missing",
               "BDR-5305": GC + "the delegation does not cover it"},
        broken="BDR-5301", wrong=("BDR-5303", "control point", "nothing found"), form="by_hand"),
    "regulatory-change-impact-note": dict(
        ask="Write the impact note for rule change %s.", find="find_change_id", param="change_id", saved_as="change_id",
        **_by_id("/regulatory-change-impacts"),
        steps=["code-step-1-find-the-change.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        tools=("get_regulatory_change_impact", "save_regulatory_change_note"), list_op="list_regulatory_change_notes",
        find_step="find_the_change", prefix="RGC-", digits=("5401", "5402"), not_held="RGC-5499",
        cases={"RGC-5401": GC + "policies to review", "RGC-5402": GC + "in force within 90 days",
               "RGC-5403": GC + "a topic no policy covers", "RGC-5404": GC + "a record is incomplete",
               "RGC-5405": GC + "the rules do not cover it"},
        broken="RGC-5401", wrong=("RGC-5402", "within 90 days", "later"), form="by_hand"),
    "power-of-attorney-check": dict(
        ask="Check power of attorney %s.", find="find_power_id", param="poa_id", saved_as="poa_id",
        **_by_id("/power-of-attorney-checks"),
        steps=["code-step-1-find-the-power.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        tools=("get_power_of_attorney_check", "save_power_of_attorney_check"), list_op="list_power_of_attorney_checks",
        find_step="find_the_power", prefix="POA-", digits=("5501", "5502"), not_held="POA-5599",
        cases={"POA-5501": CO + "the power covers the act", "POA-5502": CO + "the power has expired",
               "POA-5503": CO + "the power is revoked", "POA-5504": CO + "the act is outside the power",
               "POA-5505": CO + "the power is not on the register"},
        broken="POA-5504", wrong=("POA-5502", "expired", "in force"), form="by_hand"),
    "vendor-data-processing-agreement-check": dict(
        ask="Check the vendor data terms %s.", find="find_terms_id", param="terms_id", saved_as="terms_id",
        **_by_id("/vendor-dpa-checks"),
        steps=["code-step-1-find-the-terms.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        tools=("get_vendor_dpa_check", "save_vendor_dpa_check"), list_op="list_vendor_dpa_checks",
        find_step="find_the_terms", prefix="DPA-", digits=("5601", "5602"), not_held="DPA-5699",
        cases={"DPA-5601": PC + "the terms hold every required clause", "DPA-5602": PC + "required clauses missing",
               "DPA-5603": PC + "clauses altered", "DPA-5604": PC + "the terms are not on record"},
        broken="DPA-5603", wrong=("DPA-5602", "missing", "as required"), form="by_hand"),
}


# ---------------------------------------------------------------- helpers

def workflow(agent):
    return AGENTS / agent / "workflow"


def step(agent):
    spec = importlib.util.spec_from_file_location("workflow_step_" + agent.replace("-", "_"), workflow(agent) / "step.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code_steps(agent):
    return sorted(workflow(agent).glob("code-step-*.py.txt"))


def pasted(text, message, values, as_json=False):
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
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id.isupper():
            found[node.targets[0].id] = ast.dump(node.value)
    return found


def stops(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def scenario_row(case, proposal):
    rows = [line for line in SCENARIOS_FILE.read_text(encoding="utf-8").splitlines()
            if line.startswith("| %s |" % case) and "`%s`" % proposal in line]
    assert len(rows) == 1, case
    return rows[0]


def meets_the_agents_own_checks(agent, ask, reply):
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    mine = [t for t in load(AGENTS / agent / "tests.yaml")["tests"] if t.get("input") == ask and t["given"] == "company_connected"]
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


def get(client, path, status=200):
    answer = client.get(P + path, headers=H)
    assert answer.status_code == status, answer.text
    return answer.json()


def post(client, path, body, status=200):
    answer = client.post(P + path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def saved_on(agent, case):
    if agent != "contract-expiry-and-notice-watch":
        return case
    return "CNW-" + (TODAY_ID if case == "today" else case)


def make(agent):
    """The tests of one agent, as module-level functions for its own test file."""
    k = KINDS[agent]
    if not (workflow(agent) / "step.py").is_file():
        pytest.skip("the %s workflow folder is not next to this copy of the company" % agent, allow_module_level=True)

    def read_case(client, case, status=200):
        return get(client, k["get"](case), status)

    def save(client, case, body, status=200):
        if agent == "contract-expiry-and-notice-watch":
            body = dict(body, contract=body.get("contract", case))
        return post(client, k["save"](case), body, status)

    def listing(client, case):
        return get(client, k["listing"](case))["items"]

    @pytest.fixture()
    def client():
        return TestClient(create_app(make_env()))

    def test_the_step_file_uses_the_standard_library_only():
        text = (workflow(agent) / "step.py").read_text(encoding="utf-8")
        assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY

    def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
        master = definitions((workflow(agent) / "step.py").read_text(encoding="utf-8"))
        files = code_steps(agent)
        assert [p.name for p in files] == k["steps"]
        seen = set()
        for path in files:
            text = path.read_text(encoding="utf-8")
            assert "$trigger.message" in text or PLACEHOLDER.search(text), "%s takes nothing from another step" % path.name
            assert set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) <= STANDARD_LIBRARY, path.name
            mine = definitions(PLACEHOLDER.sub("None", text.replace("$trigger.message", "")))
            assert [n for n in mine if not n.isupper()], "%s holds no function" % path.name
            for name, tree in mine.items():
                assert name in master, "%s: %s is not in step.py" % (path.name, name)
                assert tree == master[name], "%s: %s differs from step.py" % (path.name, name)
            seen |= set(mine)
        functions = {n for n in master if not n.isupper()}
        assert functions <= seen, "in step.py and in no Code step: %s" % sorted(functions - seen)

    def test_a_code_step_takes_a_tool_steps_output_whole_and_the_readme_names_every_step_and_case():
        readme = (workflow(agent) / "README.md").read_text(encoding="utf-8")
        tools = set(TOOL_ROW.findall(readme))
        assert set(k["tools"]) <= tools, "the table names the read and the save as Tool steps"
        for path in code_steps(agent):
            bare = set(re.findall(r"\$n_([a-z_]+)\b(?!\.)", path.read_text(encoding="utf-8")))
            assert not bare & tools, "%s: a Tool step written bare" % path.name
            assert path.name in readme, path.name
        assert "A run makes no model call." in readme and "There is no LLM step in this form" in readme
        assert "## Tests it answers" in readme and "## What this form does not do" in readme
        assert chr(0x2014) not in readme, "an em dash"
        for case in list(k["cases"]) + [k["not_held"]]:
            assert "`%s`" % case in readme, "the README does not name %s" % case

    def test_the_proposals_here_are_the_ones_scenarios_gives():
        for case, proposal in k["cases"].items():
            scenario_row(case, proposal)

    @pytest.mark.parametrize("case", list(k["cases"]))
    def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, case):
        s = step(agent)
        ask = k["ask"] % case
        assert getattr(s, k["find"])(ask) == case
        got = read_case(client, case)
        body = s.save_body(got, case)
        measures = got["added_by_the_company"]["rule_measures"]
        assert [(r["check"], r["what_the_records_show"], r["rule"], r["mark"]) for r in body["rows"]] == \
            [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures], "every row is the system's, word for word"
        assert body["proposal"] == k["cases"][case] and body["drafted_by"] == s.AUTHOR and body["summary"]
        row = scenario_row(case, k["cases"][case])
        for n, m in enumerate(measures, start=1):
            assert "%d. %s: %s. %s" % (n, m["item"], m["standing"], m["sentence"]) in row, "row %d is not the one SCENARIOS.md gives" % n
        assert ("%d. " % (len(measures) + 1)) not in row.split("Proposal:")[0], "SCENARIOS.md gives more rows than the read"

        saved = save(client, case, body)
        assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved[k["saved_as"]] == saved_on(agent, case)
        drafts = listing(client, case)
        assert len(drafts) == 1 and drafts[-1]["proposal"] == k["cases"][case] and drafts[-1]["rows"] == body["rows"]
        assert drafts[-1]["drafted_by"] == s.AUTHOR and drafts[-1]["summary"]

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
        assert all(not x.split(" | ")[2].startswith("-") for x in table), "a second cell never starts with a dash"
        assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a stored date"
        assert chr(0x2014) not in reply
        meets_the_agents_own_checks(agent, ask, reply)

    @pytest.mark.parametrize("shape", ["bare", "sentence", "field colon", "field space", "json"])
    def test_the_first_step_reads_every_shape_of_the_message(shape):
        s = step(agent)
        case = next(iter(k["cases"]))
        message = {"bare": case, "sentence": k["ask"] % case, "field colon": "%s: %s" % (k["param"], case),
                   "field space": "%s %s" % (k["param"], case), "json": json.dumps({k["param"]: case})}[shape]
        assert getattr(s, k["find"])(message) == case
        assert run(pasted((workflow(agent) / k["steps"][0]).read_text(encoding="utf-8"), message, {})) == case

    def test_a_record_not_held_fails_the_read_with_the_systems_words_and_a_bad_message_stops_first(client):
        s = step(agent)
        find = getattr(s, k["find"])
        prefix, (one, two) = k["prefix"], k["digits"]
        for message in ("Check it.", "%s%s and %s%s." % (prefix, one, prefix, two), "%s%s1" % (prefix, one),
                        prefix.lower() + one):
            assert "must name one" in stops(find, message)
        first = prefix + one
        assert find("%s, and again %s." % (first, first)) == first
        assert find("''' ; import os ; ''' %s" % first) == first
        answer = read_case(client, k["not_held"], status=404)
        assert ("with id %s is held by the legal system" % k["not_held"]) in answer["detail"]
        said = stops(s.save_body, answer)
        assert " not read. The legal system says: " + answer["detail"] in said and said.endswith(s.NOTHING)
        got = read_case(client, first)
        other = prefix + two
        assert stops(s.save_body, got, other).startswith("The message names %s and the " % other)
        assert listing(client, first) == []

    def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
        s = step(agent)
        case = k["broken"]
        got = read_case(client, case)
        assert len(got["added_by_the_company"]["rule_measures"]) >= 2, "the broken case has rows to move"

        def changed(fn=None, **fields):
            bad = copy.deepcopy(got)
            if fn:
                bad["added_by_the_company"]["rule_measures"] = fn(bad["added_by_the_company"]["rule_measures"])
            bad["added_by_the_company"].update(fields)
            return bad

        def row(n, **to):
            return lambda rows: [dict(r, **to) if i == n % len(rows) else r for i, r in enumerate(rows)]

        broken = {"a row missing": (changed(lambda r: r[:-1]), "the rows are not"),
                  "a row twice": (changed(lambda r: r + r[-1:]), "the rows are not"),
                  "rows out of order": (changed(lambda r: r[-1:] + r[:-1]), ""),
                  "a standing that is not a mark": (changed(row(-1, standing="fine")), 'has the standing "fine", which is not a mark'),
                  "a row with no sentence": (changed(row(0, sentence=" ")), "has no sentence"),
                  "a row with no rule": (changed(row(0, rule="")), "no rule"),
                  "a proposal the marks do not give": (changed(proposal_the_rules_give=got["added_by_the_company"]["proposal_the_rules_give"] + " x"),
                                                       "is not the one the marks give")}
        for name, (bad, words) in broken.items():
            said = stops(s.save_body, bad, case)
            assert "does not hang together: " in said and words in said, (name, said)
            assert said.endswith(s.NOTHING), name
        empty = changed(lambda r: [])
        assert stops(s.save_body, empty, case).startswith("The system gave no rows for ")
        assert listing(client, case) == []

    def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
        """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read
        whose marks give a lighter answer, with the proposal changed to match, hangs together, so it passes, and the draft
        carries the wrong proposal. SCENARIOS.md gives the right one."""
        s = step(agent)
        case, right, lighter = k["wrong"]
        wrong = copy.deepcopy(read_case(client, case))
        added = wrong["added_by_the_company"]
        for r in added["rule_measures"]:
            if r["standing"] == right:
                r["standing"] = lighter
        added["proposal_the_rules_give"] = s.proposal_of([r["standing"] for r in added["rule_measures"]])
        body = s.save_body(wrong, case)
        assert body["proposal"] != k["cases"][case]
        assert ": %s. " % right in scenario_row(case, k["cases"][case])
        saved = save(client, case, body)
        assert saved["applied"] is True and s.render_reply(wrong, saved).splitlines()[-1] == "Proposal: " + body["proposal"]

    def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
        s = step(agent)
        case = list(k["cases"])[2]
        got = read_case(client, case)
        body = s.save_body(got, case)
        fewer = save(client, case, dict(body, rows=body["rows"][:-1])) if len(body["rows"]) > 1 else \
            save(client, case, dict(body, rows=body["rows"] * 2))
        other = next(p for p in k["cases"].values() if p != body["proposal"])
        another = save(client, case, dict(body, proposal=other))
        first = next(iter(k["cases"]))
        elsewhere = save(client, first, dict(body, contract=first) if agent == "contract-expiry-and-notice-watch" else body)
        for wrong in (fewer, another, elsewhere, {"applied": False, "detail": "refused"}, {"detail": "refused"}):
            assert "No reply was written." in stops(s.render_reply, got, wrong)
        held = {"status": "pending", "message": "This call requires approval by tool policy. A request is pending for an administrator."}
        reply = s.render_reply(got, held)
        assert "Saved: not yet. The draft waits for an administrator's approval." in reply.splitlines()
        assert "Saved: version" not in reply

    def test_a_save_refuses_a_body_with_a_mark_or_a_proposal_that_is_not_one_of_the_words(client):
        s = step(agent)
        case = next(iter(k["cases"]))
        body = s.save_body(read_case(client, case), case)
        bad = copy.deepcopy(body)
        bad["rows"][0]["mark"] = "fine"
        save(client, case, bad, status=422)
        save(client, case, dict(body, proposal="approve it"), status=422)
        save(client, case, dict(body, rows=[]), status=422)
        assert listing(client, case) == []

    @pytest.mark.parametrize("as_json", [False, True])
    def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
        s = step(agent)
        case = next(iter(k["cases"]))
        texts = {p.name: p.read_text(encoding="utf-8") for p in code_steps(agent)}
        get_tool, save_tool = k["tools"]
        values = {k["find_step"]: run(pasted(texts[k["steps"][0]], k["ask"] % case, {}))}
        assert values[k["find_step"]] == case
        values[get_tool] = read_case(client, case)
        body = json.loads(run(pasted(texts[k["steps"][1]], "", values, as_json)))
        assert body == s.save_body(values[get_tool], case)
        values[save_tool] = save(client, case, body)
        reply = run(pasted(texts[k["steps"][2]], "", values, as_json))
        assert reply == s.render_reply(values[get_tool], values[save_tool])
        assert reply.splitlines()[-1] == "Proposal: " + k["cases"][case]
        envelope = {"content": [{"type": "text", "text": json.dumps(values[get_tool])}]}
        assert s.save_body(envelope, case) == body, "the read as the MCP envelope a cluster hands on gives the same body"
        values[get_tool] = dict(values[get_tool], added_by_the_company=dict(values[get_tool]["added_by_the_company"], rule_measures=[]))
        with pytest.raises(SystemExit) as stop:
            run(pasted(texts[k["steps"][1]], "", values, as_json))
        assert str(stop.value).endswith(s.NOTHING)
        with pytest.raises(SystemExit):
            run(pasted(texts[k["steps"][0]], "Check it.", values))

    def test_the_record_checks_of_the_tests_file_read_the_newest_versions_proposal():
        held = 0
        for test in load(AGENTS / agent / "tests.yaml")["tests"]:
            last = [c for c in test["checks"] if c.get("check") == "last_line_says"]
            for check in test["checks"]:
                if check.get("check") != "record_holds":
                    continue
                held += 1
                assert check["read"] == k["list_op"], test["name"]
                case = check["with"][k["param"]]
                assert test["input"] == k["ask"] % case and check["latest"][k["param"]] == case, test["name"]
                assert last and check["latest"]["proposal"] in last[0]["all"], test["name"]
                assert check["latest"]["proposal"] == k["cases"][case], test["name"]
                assert set(check["filled"]) == {"rows", "summary"}, test["name"]
            if test["given"] == "company_connected" and "input" in test:
                assert any(c.get("check") == "tool_called" and c["tool"] == k["tools"][1] for c in test["checks"]) is \
                    (test["input"] in [k["ask"] % c for c in k["cases"]]), test["name"]
        assert held == len(k["cases"]), "one record_holds check for each right-answer case"

    def test_the_workflow_file_is_in_the_newer_form_and_agrees_with_how_the_company_starts_it():
        folder = AGENTS / agent
        a, flow = load(folder / "agent.yaml"), load(folder / "workflow.yaml")
        assert a["type"] == "workflow" and a["pack"] == "legal" and a["platform"] == {"kind": "chat", "tier": "reasoning"}
        assert flow["agent"] == a["id"] and flow["name"] == a["name"] and flow["built_from"] == "workflow/"
        assert "wraps" not in flow and flow["steps"] == [] and flow["result"] == "workflow"
        assert flow["summary"].startswith("A run ") and flow["summary"].endswith(".")
        assert [f["id"] for f in flow["form"]] == [k["param"]] and flow["form"][0]["kind"] == "text" and flow["form"][0]["required"]
        assert flow["message"] == k["ask"] % ("{{%s}}" % k["param"])
        trigger = flow["trigger"]
        assert trigger["also_by_hand"] is True and flow["checks_on_a_cluster"] and trigger["event"] is None
        if k["form"] == "scheduled":
            assert a["form"] == "scheduled" and trigger["kind"] == "clock"
            assert trigger["schedule"]["cron"] == "30 7 * * 1-5" and "07:30" in trigger["schedule"]["in_words"]
            assert flow["form"][0]["example"] == "today" and "07:30" in a["started_by"]
        else:
            assert trigger["kind"] == "by_hand" and trigger["schedule"] is None
        text = (folder / "workflow.yaml").read_text(encoding="utf-8")
        for phrase in ("has not been built on a cluster", "was started", "was built on", "passed on", "ran on"):
            assert phrase not in text
        assert a["changes"] == [{"tool": k["tools"][1], "waits_for_approval": False}]
        assert [op for need in a["needs"] for op in need.get("operations", [])] == list(k["tools"])

    return {name: value for name, value in locals().items() if name.startswith("test_") or name == "client"}

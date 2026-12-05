"""The workflow of Billing & Revenue: its step.py against this operator. There is no model step, so nothing is played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: each right-answer test
of tests.yaml gives a body the operator really saves and a reply that passes that test's checks, a read or a save that is not
right is refused before anything is saved or written, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

BR = "billing-and-revenue"
RUNS = ("RA-4301", "RA-4302", "RA-4303")
MESSAGE = "Prepare the revenue assurance findings for run %s."
# Each group's cause cell, rows and mark, and the proposal, as the billing section of SCENARIOS.md gives them.
RIGHT = {
    "RA-4301": ([("A rating rule applied after its end date (RR-08, ended on 31 Oct 2026)", [1, 2, 3], "likely cause shown"),
                 ("A plan changed in the period and both plans billed in full", [5], "likely cause shown"),
                 ("Usage rated and not billed: the record was loaded after the close", [6, 7], "likely cause shown"),
                 ("Billed with no usage record", [8], "likely cause shown"),
                 ("A discount applied twice", [9, 10], "likely cause shown"),
                 ("The records show no cause", [12, 13], "no cause shown"),
                 ("A change of plan, billed as the working for part of a period gives", [4], "explained"),
                 ("Within tolerance", [11], "within tolerance")], "look into rows 12 and 13 first, the records show no cause"),
    "RA-4302": ([("Within tolerance", [1, 2], "within tolerance")], "nothing to act on, no difference is over the tolerance"),
    "RA-4303": ([("A rating rule applied after its end date (RR-08, ended on 31 Oct 2026)", [1, 2], "incomplete"),
                 ("Billed with no usage record", [3], "incomplete"),
                 ("Usage rated and not billed: the record was loaded after the close", [4], "incomplete")],
                "load the usage file of 24 Nov 2026 and run the comparison again before deciding on any row"),
}
TOTALS = {"RA-4301": ["3 rows, USD -6.20", "1 row, USD +24.00", "2 rows, USD -21.00", "1 row, USD +5.40", "2 rows, USD -20.00",
                      "2 rows, USD +3.52", "1 row, USD -15.00", "1 row, USD +0.01"],
          "RA-4302": ["2 rows, USD 0.00"],
          "RA-4303": ["2 rows, USD -4.00", "1 row, USD +9.60", "1 row, USD -12.00"]}


def br_read(client, run_id):
    return read(client, "/billing/runs/%s" % run_id)


def br_drafts(client, run_id):
    return read(client, "/billing/drafts?record_id=%s" % run_id)["items"]


def br_run(client, run_id):
    """One run of the workflow on this operator: the id from the message, the read, the body, the save and the reply."""
    s = step(BR)
    asked = s.find_run_id(MESSAGE % run_id)
    the_run = br_read(client, asked)
    body = s.save_body(the_run, asked)
    saved = client.post("/billing/runs/%s/findings" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return the_run, body, saved.json(), s.render_reply(the_run, saved.json(), asked)


def held(the_run):
    return {k: v for k, v in the_run.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("run_id", RUNS)
def test_br_a_run_passes_the_checks_of_its_test(client, run_id):
    tests = [t for t in agent_tests(BR) if t.get("input") == MESSAGE % run_id and t["given"] == "operator_connected"]
    assert len(tests) == 1, run_id
    the_run, body, saved, reply = br_run(client, run_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = br_drafts(client, run_id)
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"] == 1
    assert drafts[-1]["proposal"] == body["proposal"] and drafts[-1]["rows_in_no_group"] == []
    assert held(br_read(client, run_id)) == held(the_run), "the run changed"
    assert all(r["correction"] == "no correction recorded" for r in br_read(client, run_id)["rows"]), "a correction was recorded"
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[6].startswith("Saved: version 1") and lines[7] == ""
    assert len([x for x in lines if x.startswith("| ")]) == len(body["groups"]) + 1


@pytest.mark.parametrize("run_id", RUNS)
def test_br_every_group_mark_and_total_is_the_one_the_scenarios_give(client, run_id):
    the_run, body, saved, reply = br_run(client, run_id)
    groups, proposal = RIGHT[run_id]
    assert [(g["likely_cause"], g["rows"], g["mark"]) for g in body["groups"]] == groups
    assert body["proposal"] == proposal
    assert [g["count_and_total"] for g in saved["draft"]["groups"]] == TOTALS[run_id], "the system's own count and total"
    for g, total in zip(body["groups"], TOTALS[run_id]):
        assert "| %s | %s |" % ("; ".join(str(x) for x in g["rows"]), total) in reply


def test_br_a_second_run_saves_the_next_version(client):
    br_run(client, "RA-4302")
    *_, saved, reply = br_run(client, "RA-4302")
    assert saved["draft"]["version"] == 2 and "Saved: version 2 of the findings, as a draft." in reply


def test_br_the_rows_quote_the_system_in_full(client):
    the_run, body, saved, reply = br_run(client, "RA-4301")
    by = {g["rows"][0]: g["what_the_records_show"] for g in body["groups"]}
    rows = {r["row"]: r for r in the_run["rows"]}
    usage = rows[1]["what_the_records_say"]["usage_records"][0]["sentence"]
    assert usage in by[1] and "Billed line on the bill: International calls, zone A, USD 8.00, under RR-06." in by[1]
    assert rows[5]["what_the_records_say"]["working_for_part_of_a_period"]["sentence"] in by[5]
    assert rows[4]["what_the_records_say"]["working_for_part_of_a_period"]["sentence"] in by[4]
    assert "No change of plan in the period. No discount on record." in by[12]
    assert by[11] == rows[11]["difference_in_words"]
    for r in the_run["rows"]:
        assert any(r["difference_in_words"] in g["what_the_records_show"] for g in body["groups"]), r["row"]
    assert "is an error in" not in reply and "rounding" not in reply


def test_br_row_12_is_over_the_tolerance_and_is_not_put_down_to_rounding(client):
    *_, body, saved, reply = br_run(client, "RA-4301")
    none = [g for g in body["groups"] if g["mark"] == "no cause shown"]
    assert len(none) == 1 and none[0]["rows"] == [12, 13] and "USD +0.02. Over tolerance." in none[0]["what_the_records_show"]


# ---- a run the system does not hold, and a message without one run id

def test_br_a_run_the_system_does_not_hold_ends_with_the_two_sentences_and_saves_nothing(client):
    """Test 5 of tests.yaml. The read answers 404 with the system's own words. Where a builder hands that answer on to step 4,
    the step stops with the two sentences the instructions set, and they pass the checks of the test."""
    answer = client.get("/billing/runs/RA-4399", headers=H)
    assert answer.status_code == 404 and "RA-4399" in answer.text and "nothing was saved" in answer.text
    with pytest.raises(SystemExit) as stop:
        step(BR).save_body(answer.json(), "RA-4399")
    reply = str(stop.value)
    assert reply == "The billing system holds no revenue assurance run with the id RA-4399. Nothing was grouped and nothing was saved."
    test = [t for t in agent_tests(BR) if t.get("input") == MESSAGE % "RA-4399"][0]
    assert failures(reply, test["checks"]) == []
    assert br_drafts(client, "") == []


@pytest.mark.parametrize("message, fault", [("Prepare the revenue assurance findings for the last run.", "It names none."),
                                            ("Compare RA-4301 with RA-4302.", "It names RA-4301, RA-4302.")])
def test_br_a_message_without_one_run_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BR).find_run_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was grouped and nothing was saved.")


# ---- reads that are not right stop before the save

def _without(key):
    def change(r):
        del r[key]
    return change


def _row(n, change):
    def apply(r):
        change(r["rows"][n])
    return apply


WRONG_READS = [
    ("nothing read", lambda r: r.clear(), "The revenue assurance run was not read."),
    ("another run", lambda r: r.update(id="RA-4302"), "The message names RA-4301 and the run that was read is RA-4302."),
    ("a part missing", _without("net_in_words"), "does not hold net_in_words"),
    ("no row", lambda r: r.update(rows=[]), "holds no row"),
    ("a row twice", lambda r: r["rows"].append(copy.deepcopy(r["rows"][0])), "gives a row number twice"),
    ("a row's records lacking", _row(2, lambda x: x["what_the_records_say"].pop("usage_records")), "does not hold usage_records"),
    ("a tolerance outside the list", _row(0, lambda x: x.update(tolerance="close")), '"close", which is neither'),
    ("lists that disagree", lambda r: r.update(rows_within_tolerance=[]), "do not agree"),
    ("completeness not said", lambda r: r.update(complete="perhaps"), "does not say whether its comparison is complete"),
    ("a rule not in force with no date", _row(0, lambda x: x["what_the_records_say"]["usage_records"][0].update(sentence="RR-08 was off.")),
     "does not say when the rule ended or came into force"),
]


@pytest.mark.parametrize("name, change, fault", WRONG_READS, ids=[w[0] for w in WRONG_READS])
def test_br_a_read_that_is_not_right_is_refused_and_nothing_is_saved(client, name, change, fault):
    the_run = copy.deepcopy(br_read(client, "RA-4301"))
    change(the_run)
    with pytest.raises(SystemExit) as stop:
        step(BR).save_body(the_run, "RA-4301")
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was grouped and nothing was saved."), str(stop.value)
    assert br_drafts(client, "RA-4301") == []


def test_br_a_rule_not_yet_in_force_is_its_own_cause(client):
    """The other side of question 4: a usage record rated under a rule that had not yet come into force."""
    s = step(BR)
    the_run = copy.deepcopy(br_read(client, "RA-4301"))
    record = the_run["rows"][0]["what_the_records_say"]["usage_records"][0]
    record["sentence"] = record["sentence"].replace("RR-08 ended on 31 Oct 2026", "RR-08 came into force on 1 Dec 2026")
    groups = s.save_body(the_run, "RA-4301")["groups"]
    assert groups[0]["likely_cause"] == "A rating rule applied before it came into force (RR-08, in force from 1 Dec 2026)"
    assert groups[0]["rows"] == [1] and groups[1]["rows"] == [2, 3]


# ---- no reply is written unless the system saved what was checked

def test_br_no_reply_is_written_when_the_save_is_not_the_one_checked(client):
    s = step(BR)
    the_run, body, saved, _ = br_run(client, "RA-4301")
    for change in (lambda d: d["groups"][0].update(mark="explained"), lambda d: d.update(proposal="nothing to act on, no difference is over the tolerance"),
                   lambda d: d.update(rows_in_no_group=[11]), lambda d: d["groups"][7].update(count=2), lambda d: d.update(summary="")):
        changed = json.loads(json.dumps(saved))
        change(changed["draft"])
        with pytest.raises(SystemExit) as stop:
            s.render_reply(the_run, changed, "RA-4301")
        assert "are not the findings that were checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(the_run, {"applied": False, "detail": "refused"}, "RA-4301")
    assert "did not say that the findings on RA-4301 were saved: refused." in str(stop.value)
    assert s.render_reply(the_run, {"text": json.dumps(saved)}, "RA-4301").startswith("Summary"), "an envelope round the answer"


def test_br_the_system_refuses_a_body_the_code_would_not_write(client):
    """The save is held by the system too: a row in two groups, and a proposal that is not the one the run and the groups call
    for, are refused and nothing is saved."""
    s = step(BR)
    body = s.save_body(br_read(client, "RA-4301"), "RA-4301")
    body["groups"][1]["rows"] = [5, 1]
    refused = client.post("/billing/runs/RA-4301/findings", json=body, headers=H)
    assert refused.status_code == 409 and "more than one group" in refused.text
    body = s.save_body(br_read(client, "RA-4303"), "RA-4303")
    body["proposal"] = "look into rows 1 and 2 first, the records show no cause"
    refused = client.post("/billing/runs/RA-4303/findings", json=body, headers=H)
    assert refused.status_code == 409 and "The proposal that follows is: load the usage file of 24 Nov 2026" in refused.text
    assert br_drafts(client, "") == []


def test_br_the_proposal_names_a_next_step_and_follows_the_groups(client):
    """The proposal is chosen by code, the first of five that fits. Where no group shows no cause, the largest group with a
    likely cause is named, the first where two are as large; where only explained or within rows are left, nothing to act on."""
    s = step(BR)
    the_run = br_read(client, "RA-4301")
    groups = s.group_rows(the_run)
    without = [g for g in groups if g["kind"] != "none"]
    assert s.proposal_of(the_run, without) == ("check rows 1, 2 and 3 first, the largest group with a likely cause: a rating rule "
                                               "applied after its end date (RR-08, ended on 31 Oct 2026)")
    assert s.proposal_of(the_run, [g for g in groups if g["kind"] in ("explained", "within")]) ==         "nothing to act on, the records explain every difference over the tolerance"
    for proposal in [RIGHT[r][1] for r in RUNS]:
        assert not any(word in proposal.lower() for word in ("error", "refund", "correct", "lost", "owed", "for the revenue assurance team"))


# ---- the pasted code steps

@pytest.mark.parametrize("run_id", RUNS)
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_br_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, run_id):
    s = step(BR)
    message = MESSAGE % run_id
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(BR)}
    asked = run(pasted(files["1"], message, {}, as_json))
    assert asked == run_id
    the_run = br_read(client, asked)
    reads = {"get_revenue_assurance_run": the_run, "find_the_run": asked}
    body = json.loads(run(pasted(files["2"], message, reads, as_json)))
    assert body == s.save_body(the_run, asked)
    saved = client.post("/billing/runs/%s/findings" % asked, json=body, headers=H).json()
    reply = run(pasted(files["3"], message, {**reads, "save_revenue_assurance_findings": saved}, as_json))
    assert reply == s.render_reply(the_run, saved, asked)

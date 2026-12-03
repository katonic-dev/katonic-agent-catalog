"""The workflow of Reconciliation Break: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the reconciliation
system gives the break with every candidate in full, the rule's text and the searches, and code applies the rules to
the entries' amounts, dates, references, batches and posting times.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

RB = "reconciliation-break"
if RB not in FORMS:
    pytest.skip("the workflow folder of Reconciliation Break is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "reconciliation"
TESTS = {
    "BRK-4001": "Bank connected, a mistyped reference, matched on amount and date",
    "BRK-4002": "Bank connected, one statement credit for a batch of two ledger entries",
    "BRK-4003": "Bank connected, a bank charge of 15.00 matched with an adjusting entry",
    "BRK-4004": "Bank connected, a duplicate ledger posting, reverse the later entry only",
    "BRK-4005": "Bank connected, an item that cannot be resolved is not forced and goes to a person",
}


def desk_message(break_id: str) -> str:
    """The desk's message for a case of cases.json: the desk's instruction, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    cases = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
    case = [c for c in cases if c["reference"] == break_id][0]
    return config["draft"]["instruction"] + "\n\n" + case["text"]


def reads(client, case_id: str) -> dict:
    """Steps 3 to 9 of workflow/README.md: the break, its plan, the rule and the four searches, as the Tool steps get them."""
    s = step(RB)
    case = read(client, "/recon/breaks/%s" % case_id)
    p = s.plan(s.checked_break(case, case_id))
    return {
        "case": case, "plan": p,
        "rule": read(client, "/recon/rules/%s" % p["rule_id"]),
        "by_ledger_amount": read(client, "/recon/ledger", amount_from=p["amount"], amount_to=p["amount"]),
        "by_statement_amount": read(client, "/recon/statements", amount_from=p["amount"], amount_to=p["amount"]),
        "by_dates": read(client, "/recon/ledger", account=p["account"], date_from=p["date_from"], date_to=p["date_to"]),
        "by_reference": read(client, "/recon/ledger", reference=p["reference"]),
    }


def found(r: dict) -> tuple:
    return r["case"], r["rule"], r["by_ledger_amount"], r["by_statement_amount"], r["by_dates"], r["by_reference"]


def rb_run(client, message: str):
    """One run of the workflow on this bank, from the message to the reply."""
    s = step(RB)
    asked = s.find_break_id(message)
    r = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/recon/breaks/%s/proposal" % asked, args, "break_id")
    return r, args, saved, s.render_reply(*found(r), saved)


@pytest.mark.parametrize("break_id", sorted(TESTS))
def test_rb_a_run_passes_the_checks_of_its_test(client, break_id):
    test = the_test(RB, TESTS[break_id])
    before = read(client, "/recon/breaks/%s" % break_id)
    r, args, saved, reply = rb_run(client, desk_message(break_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_reconciliation_break"
    after = read(client, "/recon/breaks/%s" % holds[0]["with"]["break_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    assert after[holds[0]["items"]][-1]["drafted_by"] == "Reconciliation Break (workflow form)"
    keep = ("status", "candidates", "statement_side", "ledger_side", "resolution")
    assert {k: after[k] for k in keep} == {k: before[k] for k in keep}, "the save changed the break or an entry"


def test_rb_the_reply_has_the_shape_the_instructions_set(client):
    *_, reply = rb_run(client, "BRK-4001")
    lines = reply.split("\n")
    assert lines[0] == "Summary" and lines[6].startswith("Saved: version 1 of the proposal is saved as a draft.")
    assert all(line for line in lines[1:7]), "a blank line inside the summary"
    assert lines[7:10] == ["", "Draft proposal. For the reconciliation analyst. Not issued.", ""]
    assert lines[10] == "| # | Examined | The item | Compared with | Ids and rule | Mark | Note |"
    rows = [line for line in lines[12:] if line.startswith("| ")]
    assert all(line.count("|") == 8 for line in rows)
    assert {line.split(" | ")[5] for line in rows} <= {"unmatched", "matches", "differs", "no counterpart"}
    assert lines[-2] == "" and lines[-1].startswith("Proposal: approve the match: mistyped reference. ")
    assert "2026-11" not in reply and "days ago" not in reply


def test_rb_a_batch_match_names_every_entry_of_the_batch_and_leaves_the_older_batch_out(client):
    r, args, saved, reply = rb_run(client, "BRK-4002")
    assert args["matched_entry_ids"] == ["LED-7201", "LED-7202"]
    assert "5,250.00 plus 2,750.00 is 8,000.00" in reply
    assert "| Ledger entry LED-7203 |" in reply and "| differs |" in reply.split("LED-7203 |")[1].split("\n")[0]


def test_rb_a_bank_charge_is_adjusted_with_its_working(client):
    r, args, saved, reply = rb_run(client, "BRK-4003")
    assert (args["adjusting_debit_account"], args["adjusting_credit_account"], args["adjusting_amount"]) == ("GL-6120", "NOS-TESL-01", 15.0)
    assert "10,000.00 less 9,985.00 is 15.00" in reply
    assert reply.split("\n")[-1].startswith("Proposal: approve the match and the adjusting entry: bank charge. ")


def test_rb_a_duplicate_reverses_the_later_entry_and_never_the_matched_one(client):
    r, args, saved, reply = rb_run(client, "BRK-4004")
    assert args["reverse_entry_id"] == "LED-7402" and args["matched_entry_ids"] == []
    assert "posted at 14:02 and LED-7402 at 14:04 on 17 Nov 2026, 2 minutes later" in reply
    assert "LED-7401 is matched with STM-8401 and is not reversed" in reply


def test_rb_an_item_with_nothing_behind_it_is_referred_with_every_search_and_check(client):
    r, args, saved, reply = rb_run(client, "BRK-4005")
    rows = [line for line in reply.split("\n") if line.startswith("| ") and line[2].isdigit()]
    assert len(rows) == 9 and all(line.split(" | ")[5] == "no counterpart" for line in rows[1:])
    assert "BATCH-0457 (LED-7201 and LED-7202) totals USD 8,000.00" in reply and "None is USD 3,275.40." in reply
    assert "refer the break to the Reconciliation Team lead, who decides." in reply
    assert "The break is 9 days old, and the rule says: A break older than five days is escalated the same day." in reply
    assert args["matched_entry_ids"] == [] and args["adjusting_amount"] == 0


@pytest.mark.parametrize("message", [
    "BRK-4001",                                                   # the bare id
    "Propose a resolution for break BRK-4001 on the Aldoria nostro.",  # a sentence that holds it
    "break_id: BRK-4001",                                         # <field id>: <value>
    "break_id BRK-4001",                                          # <field id> <value>
    '{"break_id": "BRK-4001"}',                                   # the form as JSON
    "Propose a resolution. BRK-4001",                             # the message, then the form's field with the same id
], ids=["bare id", "sentence", "field colon value", "field value", "form as JSON", "same id twice"])
def test_rb_the_first_step_reads_the_id_in_every_shape(message):
    assert step(RB).find_break_id(message) == "BRK-4001"


@pytest.mark.parametrize("break_id", sorted(TESTS))
def test_rb_the_first_step_reads_the_id_from_the_desks_message(break_id):
    assert step(RB).find_break_id(desk_message(break_id)) == break_id


@pytest.mark.parametrize("message, fault", [("Match the break on the Aldoria nostro.", "It names none."),
                                            ("Compare BRK-4001 with BRK-4002.", "It names BRK-4001, BRK-4002.")])
def test_rb_a_message_without_one_break_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(RB).find_break_id(message)
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)


def test_rb_a_break_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/recon/breaks/BRK-4099", headers=H)
    assert answer.status_code == 404 and "No reconciliation break with id BRK-4099" in answer.text


def test_rb_a_resolved_break_and_another_break_than_the_one_asked_for_stop(client):
    s = step(RB)
    with pytest.raises(SystemExit) as stop:
        s.checked_break(read(client, "/recon/breaks/BRK-3901"), "BRK-3901")
    assert "BRK-3901 is resolved, so there is nothing to propose." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_break(read(client, "/recon/breaks/BRK-4001"), "BRK-4002")
    assert "The message names BRK-4002 and the break that was read is BRK-4001." in str(stop.value)


def test_rb_a_rule_read_that_is_not_the_rule_applied_stops_before_the_save(client):
    s = step(RB)
    r = reads(client, "BRK-4001")
    other = dict(r, rule=read(client, "/recon/rules/RECON-RULE-002"))
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(other))
    assert "The rule read is not RECON-RULE-001" in str(stop.value)
    changed = dict(r, rule=dict(r["rule"], text=r["rule"]["text"].replace("three days", "two days")))
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(changed))
    assert 'no longer says "no more than three days apart"' in str(stop.value)


def test_rb_a_search_not_given_what_was_planned_stops_before_the_save(client):
    s = step(RB)
    r = reads(client, "BRK-4005")
    r["by_dates"] = read(client, "/recon/ledger", account="NOS-QNMK-01")
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(r))
    assert "ledger search on NOS-QNMK-01 for value dates" in str(stop.value)
    assert read(client, "/recon/breaks/BRK-4005")["proposals"] == []


def test_rb_a_second_entry_that_fits_the_match_rule_goes_to_a_person(client):
    s = step(RB)
    r = reads(client, "BRK-4001")
    twin = dict(r["by_ledger_amount"]["items"][0], entry_id="LED-7199")
    r["by_ledger_amount"] = dict(r["by_ledger_amount"], items=r["by_ledger_amount"]["items"] + [twin])
    with pytest.raises(SystemExit) as stop:
        s.save_body(*found(r))
    assert "finds LED-7101, LED-7199, each of which RECON-RULE-001 allows" in str(stop.value)


def test_rb_a_charge_above_the_rule_limit_is_not_adjusted(client):
    case = read(client, "/recon/breaks/BRK-4003")
    case["statement_side"][0]["amount"] = 9970.0
    case["statement_side"][0]["narrative"] = "Incoming transfer TRF-77120, less charges 30.00"
    decision = step(RB).decide(case)
    assert decision["resolution"] == "refer_to_person" and decision["kind"] == "no rule settles it"


def test_rb_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RB)
    r, args, saved, _ = rb_run(client, "BRK-4001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["matched_entry_ids"] = ["LED-7102"]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), changed)
    assert "does not hold the proposal that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*found(r), {"applied": False, "detail": "Break BRK-4001 is already resolved."})
    assert "did not say that the proposal for BRK-4001 was saved" in str(stop.value)


@pytest.mark.parametrize("kind, resolution", [(0, "match"), (1, "match_with_adjustment"), (2, "reverse_duplicate"),
                                              (3, "refer_to_person")])
def test_rb_a_break_that_arrives_by_the_event_gets_the_right_proposal(client, kind, resolution):
    """The bank's event makes new breaks from four rotating templates; each gets the proposal SCENARIOS.md gives."""
    made = None
    for _ in range(kind + 1):
        made = client.post("/admin/simulate/reconciliation-break", headers=H).json()
    r, args, saved, reply = rb_run(client, "A new break %s has arrived." % made["item_id"])
    assert args["resolution"] == resolution and saved["applied"] is True


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("break_id", sorted(TESTS))
def test_rb_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, break_id):
    s = step(RB)
    message = desk_message(break_id)
    files = code_files_of(RB)
    assert run(pasted(files["1"], "", {"trigger.break_id": break_id}, as_json)) == break_id
    assert run(pasted(files["1"], message, {}, as_json)) == break_id
    r = reads(client, break_id)
    values = {"find_the_break": break_id, "get_reconciliation_break": r["case"], "get_reconciliation_rule": r["rule"],
              "search_ledger_by_amount": r["by_ledger_amount"], "search_statement_by_amount": r["by_statement_amount"],
              "search_ledger_by_dates": r["by_dates"], "search_ledger_by_reference": r["by_reference"]}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == r["plan"]
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(*found(r))))
    saved = save(client, "/recon/breaks/%s/proposal" % break_id, args, "break_id")
    reply = run(pasted(files["4"], message, dict(values, propose_break_resolution=saved), as_json))
    assert reply == s.render_reply(*found(r), saved)

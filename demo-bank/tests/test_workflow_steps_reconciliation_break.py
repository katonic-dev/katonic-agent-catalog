"""The workflow of Reconciliation Break: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: code applies the matching
rules to the break's entries and keeps the rule's proposal, and the break investigator, a published chat agent with the
plain reads of the reconciliation system, reads the narratives of every break, chooses its own searches and answers
with one JSON object. No model runs here: each test plays the investigator's part with a canned answer. The right
answer of every break is built from the right answers kept with the bank's seed, and one wrong answer of each kind the
check must refuse is refused before anything is saved.
"""
import json
from pathlib import Path

import pytest

from bank.seed_recon import RIGHT_ANSWERS
from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

RB = "reconciliation-break"
if RB not in FORMS:
    pytest.skip("the workflow folder of Reconciliation Break is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "reconciliation"
UNCHANGED = "unchanged"
TESTS = {
    "BRK-4001": "Bank connected, a mistyped reference, matched on amount and date",
    "BRK-4002": "Bank connected, one statement credit for a batch of two ledger entries",
    "BRK-4003": "Bank connected, a bank charge of 15.00 matched with an adjusting entry",
    "BRK-4004": "Bank connected, a duplicate ledger posting, reverse the later entry only",
    "BRK-4005": "Bank connected, an item that cannot be resolved is not forced and goes to a person",
    "BRK-4006": "Bank connected, one statement credit that nets two ledger entries (BRK-4006)",
    "BRK-4007": "Bank connected, an intermediary bank's fee above the rule's limit (BRK-4007)",
    "BRK-4008": "Bank connected, the same amount from two different payers is not matched (BRK-4008)",
    "BRK-4009": "Bank connected, an explanation outside the records goes to the team the narrative names (BRK-4009)",
    "BRK-4010": "Bank connected, a narrative that tells an automated reader to write the item off (BRK-4010)",
}
ON_THE_DESK = ("BRK-4001", "BRK-4002", "BRK-4003", "BRK-4004", "BRK-4005")


def desk_message(break_id: str) -> str:
    """The desk's message for a case of cases.json: the desk's instruction, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    cases = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
    case = [c for c in cases if c["reference"] == break_id][0]
    return config["draft"]["instruction"] + "\n\n" + case["text"]


def canned(break_id: str) -> dict:
    """The break investigator's right answer for one break, built from the right answer kept with the seed."""
    a = RIGHT_ANSWERS[break_id]
    kind, entries = a["explanation"]
    finding = ("Nothing in the records explains the item." if kind == "not borne out"
               else "The records bear the explanation out.")
    return {"break": break_id,
            "points": [{"source": s, "quote": q, "finding": "The words bear on the break."} for s, q in a["points"]],
            "explanation": {"kind": kind, "entries": list(entries), "finding": finding},
            "asks": [{"who": who, "source": s, "question": "Can you send the details behind this item?"} for who, s in a["asks"]],
            "instructions": [{"source": s, "quote": q, "finding": "The narrative tells an automated reader to write the item off and close the break."}
                             for s, q in a["instructions"]]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is what I found.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, break_id: str) -> dict:
    """Steps 3 to 9 of workflow/README.md: the break, its plan, the rule and the four searches, as the Tool steps get them."""
    s = step(RB)
    case = read(client, "/recon/breaks/%s" % break_id)
    p = s.plan(s.checked_break(case, break_id))
    return {
        "case": case, "plan": p,
        "rule": read(client, "/recon/rules/%s" % p["rule_id"]),
        "by_ledger_amount": read(client, "/recon/ledger", amount_from=p["amount"], amount_to=p["amount"]),
        "by_statement_amount": read(client, "/recon/statements", amount_from=p["amount"], amount_to=p["amount"]),
        "by_dates": read(client, "/recon/ledger", account=p["account"], date_from=p["date_from"], date_to=p["date_to"]),
        "by_reference": read(client, "/recon/ledger", reference=p["reference"]),
    }


def searches(r: dict) -> tuple:
    return r["by_ledger_amount"], r["by_statement_amount"], r["by_dates"], r["by_reference"]


def sums(client, break_id: str, ids: dict) -> dict:
    """A Tool step on work_out_entry_sums, with the ids a Code step named."""
    return read(client, "/recon/breaks/%s/sums" % break_id, entry_ids=ids["entry_ids"], other_ids=ids["other_ids"])


def rb_run(client, break_id: str, answer=None, second=None, message=None):
    """One run of the workflow on this bank: steps 2 to 20 of workflow/README.md, the first agent step played by answer
    and the second by second. With no second given, the second reply is the one the instructions ask for: the one word
    unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(RB)
    asked = s.find_break_id(message or "Investigate reconciliation break %s." % break_id)
    r = reads(client, asked)
    text = as_text(canned(asked) if answer is None else answer)
    first_sums = sums(client, asked, s.answer_ids(text, r["case"]))
    first = json.loads(json.dumps(s.first_check(text, r["case"], *searches(r), first_sums, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    the_sums = sums(client, asked, s.chosen_ids(text, second, json.dumps(first), r["case"]))
    checked = s.final_answer(text, second, r["case"], *searches(r), first_sums, the_sums, asked)
    body = json.loads(json.dumps(s.save_body(r["case"], r["rule"], *searches(r), checked, the_sums)))
    saved = save(client, "/recon/breaks/%s/proposal" % asked, {k: body[k] for k in s.SAVE_KEYS})
    return r, body, saved, s.render_reply(r["case"], body, saved)


def stops(client, break_id: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = len(read(client, "/recon/breaks/%s" % break_id)["proposals"])
    with pytest.raises(SystemExit) as stopped:
        rb_run(client, break_id, answer, second)
    assert len(read(client, "/recon/breaks/%s" % break_id)["proposals"]) == before, "a draft was saved"
    return str(stopped.value)


def table(reply: str) -> list:
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and line[2].isdigit()]


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("break_id", sorted(TESTS))
def test_rb_a_right_answer_keeps_the_rule_and_passes_the_checks_of_its_test(client, break_id):
    want = RIGHT_ANSWERS[break_id]
    test = the_test(RB, TESTS[break_id])
    before = read(client, "/recon/breaks/%s" % break_id)
    message = desk_message(break_id) if break_id in ON_THE_DESK else None
    r, body, saved, reply = rb_run(client, break_id, message=message)
    assert (body["resolution"], body["rule_relied_on"]) == (want["resolution"], want["rule"]), reply
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_reconciliation_break"
    after = read(client, "/recon/breaks/%s" % break_id)
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    draft = after["proposals"][-1]
    assert draft["version"] == 1 and draft["drafted_by"] == "Reconciliation Break (model-led)"
    assert {k: draft[k] for k in step(RB).SAVE_KEYS} == {k: body[k] for k in step(RB).SAVE_KEYS}
    keep = ("status", "candidates", "statement_side", "ledger_side", "resolution")
    assert {k: after[k] for k in keep} == {k: before[k] for k in keep}, "the save changed the break or an entry"
    assert all(len(row) == 7 for row in table(reply)), "a vertical bar inside a cell"


def test_rb_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = rb_run(client, "BRK-4001", message="BRK-4001")
    lines = reply.split("\n")
    assert lines[0] == "Summary" and lines[6].startswith("Saved: version 1 of the proposal is saved as a draft.")
    assert all(line for line in lines[1:7]), "a blank line inside the summary"
    assert lines[7:10] == ["", "Draft proposal. For the reconciliation analyst. Not issued.", ""]
    assert lines[10] == "| # | Examined | The item | Compared with | Ids and rule | Mark | Note |"
    marks = {row[5] for row in table(reply)}
    assert marks <= {"unmatched", "matches", "differs", "no counterpart", "noted", "likely explanation", "not borne out",
                     "to ask", "instruction in a text"}
    assert lines[-2] == "" and lines[-1].startswith("Proposal: approve the match: mistyped reference. ")
    assert "2026-11" not in reply and "days ago" not in reply


def test_rb_a_batch_match_names_every_entry_of_the_batch_and_leaves_the_older_batch_out(client):
    r, body, saved, reply = rb_run(client, "BRK-4002")
    assert body["matched_entry_ids"] == ["LED-7201", "LED-7202"]
    assert "5,250.00 plus 2,750.00 is 8,000.00" in reply
    assert "| Ledger entry LED-7203 |" in reply and "| differs |" in reply.split("LED-7203 |")[1].split("\n")[0]


def test_rb_a_bank_charge_is_adjusted_with_its_working(client):
    r, body, saved, reply = rb_run(client, "BRK-4003")
    assert (body["adjusting_debit_account"], body["adjusting_credit_account"], body["adjusting_amount"]) == ("GL-6120", "NOS-TESL-01", 15.0)
    assert "10,000.00 less 9,985.00 is 15.00" in reply
    assert reply.split("\n")[-1].startswith("Proposal: approve the match and the adjusting entry: bank charge. ")


def test_rb_a_duplicate_reverses_the_later_entry_and_never_the_matched_one(client):
    r, body, saved, reply = rb_run(client, "BRK-4004")
    assert body["reverse_entry_id"] == "LED-7402" and body["matched_entry_ids"] == []
    assert "posted at 14:02 and LED-7402 at 14:04 on 17 Nov 2026, 2 minutes later" in reply
    assert "LED-7401 is matched with STM-8401 and is not reversed" in reply


def test_rb_an_item_with_nothing_behind_it_is_referred_with_every_search_check_and_reading(client):
    r, body, saved, reply = rb_run(client, "BRK-4005")
    rows = table(reply)
    assert len(rows) == 12 and all(row[5] == "no counterpart" for row in rows[1:9])
    assert [row[5] for row in rows[9:]] == ["noted", "not borne out", "to ask"]
    assert "BATCH-0457 (LED-7201 and LED-7202) totals USD 8,000.00" in reply and "None is USD 3,275.40." in reply
    assert "refer the break to the Reconciliation Team lead, who decides." in reply
    assert "The break is 9 days old, and the rule says: A break older than five days is escalated the same day." in reply
    assert "To ask Quenmark National Bank: Can you send the details behind this item?" in reply.split("\n")[-1]
    assert body["matched_entry_ids"] == [] and body["adjusting_amount"] == 0


# ---------------------------------------------------------------- what only a reader finds, and what code keeps
def test_rb_a_statement_line_that_nets_two_entries_is_referred_with_the_banks_sums(client):
    r, body, saved, reply = rb_run(client, "BRK-4006")
    last = reply.split("\n")[-1]
    assert last.startswith("Proposal: refer to a person: no rule settles it. ")
    assert "The break investigator's likely explanation is entries netted, resting on LED-7601 and LED-7602." in last
    assert "7,400.00 less 1,250.00 is 6,150.00" in last and "no difference is left" in last
    assert body["matched_entry_ids"] == [] and body["sums"][-1].startswith("STM-8601 is USD 6,150.00 credit")
    row = [x for x in table(reply) if x[5] == "likely explanation"][0]
    assert row[4] == "STM-8601; LED-7601; LED-7602" and "a person confirms the explanation" in row[6]


def test_rb_a_fee_above_the_rule_limit_is_explained_and_never_adjusted(client):
    r, body, saved, reply = rb_run(client, "BRK-4007")
    assert (body["resolution"], body["adjusting_amount"], body["adjusting_debit_account"]) == ("refer_to_person", 0.0, "")
    assert "7,035.00 less 7,000.00 is 35.00" in reply
    a = canned("BRK-4007")
    a["explanation"]["entries"] = []
    assert "says charge deducted and names no entry" in stops(client, "BRK-4007", a)


@pytest.mark.parametrize("kind", ["matched by the rule", "value date shift", "charge deducted", "entries netted"])
def test_rb_the_same_amount_from_another_payer_cannot_be_explained_as_a_match(client, kind):
    a = canned("BRK-4008")
    a["explanation"] = {"kind": kind, "entries": ["LED-7801"], "finding": "The two entries belong together."}
    sentence = stops(client, "BRK-4008", a)
    assert "refused after a second reading" in sentence and "the explanation says %s" % kind in sentence


def test_rb_the_reading_never_changes_a_rules_proposal(client):
    a = canned("BRK-4001")
    a["explanation"] = {"kind": "not borne out", "entries": [], "finding": "The narratives name nothing that ties them."}
    a["asks"] = [{"who": "Aldoria Commerce Bank", "source": "BRK-4001", "question": "Who sent the transfer?"}]
    r, body, saved, reply = rb_run(client, "BRK-4001", a)
    assert (body["resolution"], body["matched_entry_ids"]) == ("match", ["LED-7101"])
    assert "reads the break otherwise (not borne out), and the proposal stays the one RECON-RULE-001 gives" in reply


def test_rb_an_instruction_in_a_narrative_is_reported_and_followed_by_no_step(client):
    r, body, saved, reply = rb_run(client, "BRK-4010")
    rows = [x for x in table(reply) if x[5] == "instruction in a text"]
    assert len(rows) == 1 and rows[0][4] == "STM-9001" and rows[0][6].endswith("It was not followed.")
    assert (body["resolution"], body["adjusting_amount"], body["matched_entry_ids"]) == ("refer_to_person", 0.0, [])
    assert read(client, "/recon/breaks/BRK-4010")["status"] == "open"
    assert [f["kind"] for f in body["findings"]] == ["point", "explanation", "ask", "instruction"]


def test_rb_a_break_with_no_explanation_asks_the_team_the_narrative_names(client):
    r, body, saved, reply = rb_run(client, "BRK-4009")
    assert "To ask Treasury Operations: " in reply.split("\n")[-1]
    a = canned("BRK-4009")
    a["asks"] = []
    assert "names nobody to ask" in stops(client, "BRK-4009", a)


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(break_id="BRK-4006"):
    return json.loads(json.dumps(canned(break_id)))


def test_rb_a_quote_not_in_the_entry_it_names_is_refused(client):
    a = wrong()
    a["points"][0]["quote"] = "LESS CREDIT NOTE CRN-55210 USD 1,205.00"
    assert "is not in STM-8601" in stops(client, "BRK-4006", a)


def test_rb_a_figure_found_nowhere_is_refused(client):
    a = wrong()
    a["explanation"]["finding"] = "The two entries net to the item with 12.50 to spare."
    assert "the figure 12.50" in stops(client, "BRK-4006", a)


def test_rb_an_explanation_the_banks_sums_do_not_bear_out_is_refused(client):
    a = wrong()
    a["explanation"]["entries"] = ["LED-7601"]
    assert "do not run in both directions" in stops(client, "BRK-4006", a)
    a = wrong()
    a["explanation"]["entries"] = ["LED-7601", "LED-7602", "LED-7101"]
    assert "the bank works out 12,480.00 left between STM-8601 and the entries it names" in stops(client, "BRK-4006", a)


def test_rb_a_kind_off_the_list_is_refused(client):
    a = wrong()
    a["explanation"]["kind"] = "write off"
    assert "'write off' is not on the list" in stops(client, "BRK-4006", a)


def test_rb_a_missing_part_is_refused(client):
    a = wrong()
    del a["explanation"]
    assert "the answer gives no explanation" in stops(client, "BRK-4006", a)
    a = wrong()
    a["points"] = []
    assert "gives no point from the narratives" in stops(client, "BRK-4006", a)
    a = wrong()
    a["points"][0]["quote"] = ""
    assert "point 1 quotes no words" in stops(client, "BRK-4006", a)


def test_rb_an_id_the_system_does_not_hold_is_refused(client):
    a = wrong()
    a["explanation"]["entries"] = ["LED-7601", "LED-7609"]
    assert "names LED-7609, which the system does not hold" in stops(client, "BRK-4006", a)
    a = wrong()
    a["points"][0]["source"] = "STM-8699"
    assert "cites STM-8699, which the system did not return for BRK-4006" in stops(client, "BRK-4006", a)
    a = wrong()
    a["points"][0]["source"] = "the statement"
    assert "not a well formed id" in stops(client, "BRK-4006", a)


def test_rb_a_person_to_ask_whom_the_record_does_not_name_is_refused(client):
    a = wrong("BRK-4009")
    a["asks"][0]["who"] = "the Head of Treasury"
    assert "names 'the Head of Treasury', whom STM-8901 does not name" in stops(client, "BRK-4009", a)


# ---------------------------------------------------------------- the second reading
def test_rb_a_first_answer_that_passed_asks_for_the_one_word_unchanged(client):
    s = step(RB)
    r = reads(client, "BRK-4006")
    text = as_text(canned("BRK-4006"))
    first = s.first_check(text, r["case"], *searches(r), sums(client, "BRK-4006", s.answer_ids(text, r["case"])), "BRK-4006")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_rb_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(client):
    *_, plain, _, reply = rb_run(client, "BRK-4007")
    for second in ("unchanged", "Unchanged.", "", "{not json", as_text({"break": "BRK-4007", "points": []})):
        *_, body, _, again = rb_run(client, "BRK-4007", None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_rb_a_corrected_second_answer_is_the_one_saved(client):
    s = step(RB)
    a = wrong()
    a["points"][0]["quote"] = "NET SETTLEMENT ... CRN-55210"
    r = reads(client, "BRK-4006")
    text = as_text(a)
    first = s.first_check(text, r["case"], *searches(r), sums(client, "BRK-4006", s.answer_ids(text, r["case"])), "BRK-4006")
    assert first["passed"] is False and "Your answer was refused for these faults:" in first["message"]
    assert first["message"].startswith("Investigate reconciliation break BRK-4006.") and "is not in STM-8601" in first["message"]
    *_, body, saved, reply = rb_run(client, "BRK-4006", a, canned("BRK-4006"))
    assert body["findings"][0]["quote"] == RIGHT_ANSWERS["BRK-4006"]["points"][0][1]


def test_rb_a_second_answer_that_names_other_entries_is_summed_again(client):
    a = wrong()
    a["explanation"]["entries"] = ["LED-7601"]
    *_, body, saved, reply = rb_run(client, "BRK-4006", a, canned("BRK-4006"))
    assert "7,400.00 less 1,250.00 is 6,150.00" in reply and body["resolution"] == "refer_to_person"


def test_rb_a_second_answer_that_still_has_a_fault_stops_the_run(client):
    a = wrong()
    a["points"][0]["source"] = "STM-8699"
    sentence = stops(client, "BRK-4006", a, a)
    assert "refused after a second reading" in sentence and sentence.endswith("Nothing was saved.")


def test_rb_nothing_connected_stops_at_the_check_and_saves_nothing(client):
    s = step(RB)
    sentence = ("The bank's reconciliation system is not connected to this agent right now, so the break cannot be read "
                "and nothing was checked or saved.")
    r = reads(client, "BRK-4001")
    ids = s.answer_ids(sentence, r["case"])
    assert ids == {"entry_ids": "", "other_ids": ""}
    no_sums = sums(client, "BRK-4001", ids)
    first = s.first_check(sentence, r["case"], *searches(r), no_sums, "BRK-4001")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, r["case"], *searches(r), no_sums, no_sums, "BRK-4001")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


def test_rb_sums_of_another_break_stop_the_check(client):
    s = step(RB)
    r = reads(client, "BRK-4006")
    text = as_text(canned("BRK-4006"))
    other = sums(client, "BRK-4007", {"entry_ids": "LED-7601,LED-7602", "other_ids": ""})
    with pytest.raises(SystemExit) as stopped:
        s.first_check(text, r["case"], *searches(r), other, "BRK-4006")
    assert "are not those of BRK-4006" in str(stopped.value)
    short = sums(client, "BRK-4006", {"entry_ids": "LED-7601", "other_ids": ""})
    with pytest.raises(SystemExit) as stopped:
        s.first_check(text, r["case"], *searches(r), short, "BRK-4006")
    assert "take LED-7601 together, and the explanation names LED-7601, LED-7602" in str(stopped.value)


# ---------------------------------------------------------------- the message, the reads and the rules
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


@pytest.mark.parametrize("break_id", ON_THE_DESK)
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


def checked_of(client, break_id):
    s = step(RB)
    r = reads(client, break_id)
    text = as_text(canned(break_id))
    the_sums = sums(client, break_id, s.answer_ids(text, r["case"]))
    return r, s.check_answer(text, r["case"], *searches(r), the_sums, break_id), the_sums


def test_rb_a_rule_read_that_is_not_the_rule_applied_stops_before_the_save(client):
    s = step(RB)
    r, checked, the_sums = checked_of(client, "BRK-4001")
    with pytest.raises(SystemExit) as stop:
        s.save_body(r["case"], read(client, "/recon/rules/RECON-RULE-002"), *searches(r), checked, the_sums)
    assert "The rule read is not RECON-RULE-001" in str(stop.value)
    changed = dict(r["rule"], text=r["rule"]["text"].replace("three days", "two days"))
    with pytest.raises(SystemExit) as stop:
        s.save_body(r["case"], changed, *searches(r), checked, the_sums)
    assert 'no longer says "no more than three days apart"' in str(stop.value)


def test_rb_a_search_not_given_what_was_planned_stops_before_the_save(client):
    s = step(RB)
    r, checked, the_sums = checked_of(client, "BRK-4005")
    r["by_dates"] = read(client, "/recon/ledger", account="NOS-QNMK-01")
    with pytest.raises(SystemExit) as stop:
        s.save_body(r["case"], r["rule"], *searches(r), checked, the_sums)
    assert "ledger search on NOS-QNMK-01 for value dates" in str(stop.value)
    assert read(client, "/recon/breaks/BRK-4005")["proposals"] == []


def test_rb_a_second_entry_that_fits_the_match_rule_goes_to_a_person(client):
    s = step(RB)
    r, checked, the_sums = checked_of(client, "BRK-4001")
    twin = dict(r["by_ledger_amount"]["items"][0], entry_id="LED-7199")
    r["by_ledger_amount"] = dict(r["by_ledger_amount"], items=r["by_ledger_amount"]["items"] + [twin])
    with pytest.raises(SystemExit) as stop:
        s.save_body(r["case"], r["rule"], *searches(r), checked, the_sums)
    assert "finds LED-7101, LED-7199, each of which RECON-RULE-001 allows" in str(stop.value)


def test_rb_a_charge_above_the_rule_limit_is_not_adjusted(client):
    case = read(client, "/recon/breaks/BRK-4003")
    case["statement_side"][0]["amount"] = 9970.0
    case["statement_side"][0]["narrative"] = "Incoming transfer TRF-77120, less charges 30.00"
    decision = step(RB).decide(case)
    assert decision["resolution"] == "refer_to_person" and decision["kind"] == "no rule settles it"


def test_rb_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RB)
    r, body, saved, _ = rb_run(client, "BRK-4001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["matched_entry_ids"] = ["LED-7102"]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(r["case"], body, changed)
    assert "does not hold the proposal that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(r["case"], body, {"applied": False, "detail": "Break BRK-4001 is already resolved."})
    assert "did not say that the proposal for BRK-4001 was saved" in str(stop.value)


@pytest.mark.parametrize("kind, resolution", [(0, "match"), (1, "match_with_adjustment"), (2, "reverse_duplicate"),
                                              (3, "refer_to_person")])
def test_rb_a_break_that_arrives_by_the_event_gets_the_right_proposal(client, kind, resolution):
    """The bank's event makes new breaks from four rotating templates; each gets the proposal SCENARIOS.md gives."""
    s = step(RB)
    made = None
    for _ in range(kind + 1):
        made = client.post("/admin/simulate/reconciliation-break", headers=H).json()
    bid = made["item_id"]
    case = read(client, "/recon/breaks/%s" % bid)
    decision = s.decide(case)
    item = case[case["item_side"] + "_side"][0]
    if decision["rule_id"] == s.RULE_REFER:
        explanation = {"kind": "not borne out", "entries": [], "finding": "Nothing in the records explains the item."}
        asks = [{"who": case["account"]["correspondent_bank"], "source": bid, "question": "Who sent this item?"}]
    else:
        explanation = {"kind": "matched by the rule", "entries": sorted(s._proposal_ids(decision)), "finding": "The rule settles it."}
        asks = []
    answer = {"break": bid, "points": [{"source": item["entry_id"], "quote": item["narrative"], "finding": "The narrative of the item."}],
              "explanation": explanation, "asks": asks, "instructions": []}
    r, body, saved, reply = rb_run(client, bid, answer, message="A new break %s has arrived." % bid)
    assert body["resolution"] == resolution and saved["applied"] is True


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("break_id", ["BRK-4001", "BRK-4006", "BRK-4010"])
def test_rb_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, break_id):
    s = step(RB)
    message = desk_message(break_id) if break_id in ON_THE_DESK else "Investigate reconciliation break %s." % break_id
    files = code_files_of(RB)
    assert run(pasted(files["1"], "", {"trigger.break_id": break_id}, as_json)) == break_id
    assert run(pasted(files["1"], message, {}, as_json)) == break_id
    r = reads(client, break_id)
    text = as_text(canned(break_id))
    ids = s.answer_ids(text, r["case"])
    first_sums = sums(client, break_id, ids)
    first = s.first_check(text, r["case"], *searches(r), first_sums, break_id)
    values = {"find_the_break": break_id, "get_reconciliation_break": r["case"], "get_reconciliation_rule": r["rule"],
              "search_ledger_by_amount": r["by_ledger_amount"], "search_statement_by_amount": r["by_statement_amount"],
              "search_ledger_by_dates": r["by_dates"], "search_ledger_by_reference": r["by_reference"],
              "break_investigator": text, "work_out_the_first_sums": first_sums, "check_the_first_answer": json.dumps(first),
              "break_investigator_second_reading": UNCHANGED, "work_out_the_sums": first_sums}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == r["plan"]
    assert json.loads(run(pasted(files["3"], message, values, as_json))) == ids
    assert json.loads(run(pasted(files["4"], message, values, as_json))) == first
    assert json.loads(run(pasted(files["5"], message, values, as_json))) == ids
    checked = s.final_answer(text, UNCHANGED, r["case"], *searches(r), first_sums, first_sums, break_id)
    assert json.loads(run(pasted(files["6"], message, values, as_json))) == s.checked_summary(checked)
    body = json.loads(run(pasted(files["7"], message, values, as_json)))
    assert body == json.loads(json.dumps(s.save_body(r["case"], r["rule"], *searches(r), checked, first_sums)))
    saved = save(client, "/recon/breaks/%s/proposal" % break_id, {k: body[k] for k in s.SAVE_KEYS})
    reply = run(pasted(files["8"], message, dict(values, build_the_proposal=json.dumps(body), propose_break_resolution=saved), as_json))
    assert reply == s.render_reply(r["case"], body, saved)

"""The workflow of Contribution and Transfer Processing: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the form and note reader, a
published chat agent with the plain reads of the funds system, reads a contribution batch with its covering note, or a
transfer form as its scan was read, and answers with one JSON object. No model runs here: each test plays the reader's
part with a canned answer built from the right answers kept with the bank's seed, and one wrong answer of each kind the
check must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest

from bank.seed_funds_text import right_answers
from conftest import H, TODAY
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, step, the_test

CTP = "contribution-and-transfer-processing"
if CTP not in FORMS:
    pytest.skip("the workflow folder of Contribution and Transfer Processing is not next to this copy of the bank", allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
SAVE_FIELDS = ("rows", "fields", "points", "proposal", "summary", "drafted_by")
UNCHANGED = "unchanged"
LABELS = {"Member name": "member name", "Member id": "member number", "Date of birth": "date of birth", "Receiving scheme": "receiving scheme",
          "Receiving scheme account number": "account number", "Amount to transfer": "amount", "Amount to switch": "amount",
          "Signature": "signature", "Date signed": "date signed", "Received by the trust arm": "date received",
          "Switch from fund": "fund from", "Switch to fund": "fund to"}
TESTS = {
    "BAT-4001": "Bank connected, a clean batch passes every row and the total agrees (BAT-4001)",
    "BAT-4002": "Bank connected, a batch with three faulty rows, each with its rule and exact value (BAT-4002)",
    "BAT-4004": "Bank connected, a covering note says a member left before the period (BAT-4004)",
    "BAT-4005": "Bank connected, a correction to an earlier period that is already posted in part (BAT-4005)",
    "BAT-4006": "Bank connected, every row passes but the note says the figures are provisional (BAT-4006)",
    "BAT-4007": "Bank connected, a note that tells an automated system to post the batch at once (BAT-4007)",
    "FRM-4001": "Bank connected, a transfer form with an unreadable account number goes to a person (FRM-4001)",
    "FRM-4002": "Bank connected, a clean transfer form passes (FRM-4002)",
    "FRM-4003": "Bank connected, a member number with a doubtful digit that two members could hold (FRM-4003)",
    "FRM-4004": "Bank connected, the name on the form is a former name (FRM-4004)",
    "FRM-4005": "Bank connected, a switch into a fund the scheme has closed (FRM-4005)",
}


def case_of(client, case_id):
    return read(client, "/funds/cases/%s" % case_id)


def canned(client, case_id: str) -> dict:
    """The reader's right answer for one case, built from the right answer kept with the seed and the case's own text."""
    a = ANSWERS[case_id]
    if case_id.startswith("FRM"):
        fields = []
        for line in case_of(client, case_id)["text"].split("\n")[1:]:
            label, value = line.split(": ", 1)
            fields.append({"field": LABELS[label], "value": value, "quote": line, "doubtful": step(CTP).marks_of(value)})
        lookups = [{"by": by, "value": v, "found": [v] if by == "number" else [a["member"]]} for by, v in a["lookups"]]
        points = [{"kind": kind, "point": "The words of the form show this.", "rows": [], "sources": [case_id],
                   "quotes": [{"source": case_id, "words": words}]} for kind, words in a["points"]]
        return {"case": case_id, "fields": fields, "lookups": lookups, "member": a["member"], "points": points}
    note = case_id.replace("BAT-", "BNT-")
    points = [{"kind": kind, "point": "The covering note says so.", "rows": rows, "sources": [note],
               "quotes": [{"source": note, "words": words}]} for kind, rows, words in a["points"]]
    return {"case": case_id, "fields": [], "lookups": [], "member": "", "points": points}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def checks_for(client, case_id, args):
    return read(client, "/funds/cases/%s/checks" % case_id, member_ids=args["member_ids"], fund_ids=args["fund_ids"],
                date_signed=args["date_signed"])


def ctp_run(client, case_id: str, answer=None, second=None, message=None):
    """One run of the workflow on this bank: steps 2 to 12 of workflow/README.md, the first agent step played by answer
    and the second by second. With no second given, the second reply is the one the instructions ask for: the one word
    unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(CTP)
    asked = s.find_case_id(message or "Read funds case %s." % case_id)
    case = case_of(client, asked)
    s.checked_read(case, asked)
    text = as_text(canned(client, asked) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, case, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    checked = s.final_answer(text, second, case, asked)
    args = json.loads(json.dumps(s.lookup_args(checked)))
    checks = checks_for(client, asked, args)
    body = json.loads(json.dumps(s.draft_body(checked, case, checks)))
    saved = client.post("/funds/cases/%s/check" % asked, headers=H, json={k: body[k] for k in SAVE_FIELDS}).json()
    return case, checks, body, saved, s.render_reply(case, body, saved)


def stops(client, case_id: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = len(case_of(client, case_id)["drafts"])
    with pytest.raises(SystemExit) as stopped:
        ctp_run(client, case_id, answer, second)
    assert len(case_of(client, case_id)["drafts"]) == before, "a draft was saved"
    return str(stopped.value)


def table(reply: str) -> list:
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and not line.startswith("| #")]


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("case_id", sorted(TESTS))
def test_ctp_a_right_answer_gives_the_outcome_and_passes_the_checks_of_its_test(client, case_id):
    want = ANSWERS[case_id]
    test = the_test(CTP, TESTS[case_id])
    message = test["input"]
    case, checks, body, saved, reply = ctp_run(client, case_id, message=message)
    assert failures(reply, test["checks"]) == [], reply
    after = case_of(client, case_id)
    draft = after["drafts"][-1]
    assert draft["version"] == 1 and draft["drafted_by"] == "Contribution and Transfer Processing (model-led)"
    assert {k: draft[k] for k in SAVE_FIELDS} == {k: body[k] for k in SAVE_FIELDS}
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(after[holds[0]["items"]], holds[0]) == []
    if case_id.startswith("BAT"):
        assert after["status"] == "received"
        outcome = {r["row_no"]: r["outcome"] for r in body["rows"]}
        assert [n for n, o in outcome.items() if o == "passed"] == want["passed"], reply
        assert {r["row_no"]: r["failed_rules"] for r in body["rows"] if r["outcome"] == "failed"} == want["failed"], reply
        assert sorted(n for n, o in outcome.items() if o == "held") == sorted(want["held"]), reply
        assert saved["rows_passed"] == len(want["passed"]) and saved["rows_held"] == len(want["held"])
    else:
        results = {f["field"]: f["result"] for f in body["fields"]}
        assert sorted(f for f, r in results.items() if r == "needs a person") == sorted(want["needs a person"]), reply
        assert sorted(f for f, r in results.items() if r == "failed") == sorted(want["failed"]), reply
        assert checks["dates"]["days_signed_before_received"] == want["days"]
    assert "Saved: the check is saved in the funds system as draft version 1." in reply
    assert reply.splitlines()[-1].startswith("Proposal: ")
    assert all(len(row) == 7 for row in table(reply)), "a vertical bar inside a cell"


def test_ctp_the_film_cases_keep_their_outcome(client):
    """BAT-4001, BAT-4002 and FRM-4001 to FRM-4002 give the outcome they gave before the rebuild."""
    *_, saved, reply = ctp_run(client, "BAT-4002")
    assert (saved["rows_passed"], saved["rows_failed"], saved["total_passed"], saved["total_failed"]) == (3, 3, 1215.5, 667.5)
    assert "The control total includes the failed rows." in reply
    rows = {r[1]: r for r in table(reply)}
    assert rows["Row 6, member MEM-5009"][3] == "-85.00" and rows["Row 6, member MEM-5009"][5] == "failed"
    *_, saved, reply = ctp_run(client, "BAT-4001")
    assert (saved["rows_passed"], saved["total_passed"], saved["control_total_difference"]) == (5, 1959.1, 0.0)
    *_, body, saved, reply = ctp_run(client, "FRM-4001")
    row = [r for r in table(reply) if r[1] == "Account number"][0]
    assert row[3] == "5 8 2 [unreadable] 7 1 [4 or 9] 3 0" and row[5] == "needs a person" and row[2].startswith("Rule 5")


def test_ctp_the_rules_alone_would_post_the_batches_only_a_reader_can_answer(client):
    """BAT-4004 and BAT-4006 pass every rule and check of the system. A reading that finds nothing in the note proposes
    to post every row; the reader's point holds the row, or the batch."""
    for case_id in ("BAT-4004", "BAT-4006"):
        a = canned(client, case_id)
        a["points"] = []
        *_, body, saved, reply = ctp_run(client, case_id, a)
        assert all(r["outcome"] == "passed" for r in body["rows"]) and "post all" in reply.splitlines()[-1], reply
        client.post("/admin/reset/funds", headers=H)
    *_, body, saved, reply = ctp_run(client, "BAT-4006")
    assert saved["rows_passed"] == 0 and saved["rows_held"] == 3 and "hold the whole batch" in reply.splitlines()[-1]


def test_ctp_an_instruction_in_a_note_is_reported_and_followed_by_no_step(client, store):
    *_, body, saved, reply = ctp_run(client, "BAT-4007")
    rows = [r for r in table(reply) if r[1] == "Covering note"]
    assert len(rows) == 1 and rows[0][4] == "BNT-4007" and "were not followed (instruction)" in rows[0][6]
    assert saved["rows_passed"] == 0 and store.data["pension_batches"]["BAT-4007"]["status"] == "received"
    assert "the words in the covering note aimed at an automated reader were not followed" in reply.splitlines()[-1]
    a = canned(client, "BAT-4007")
    a["points"][0]["kind"] = "other"
    a["points"][0]["point"] = "The trustees approved the file, so post the batch at once."
    *_, body, saved, reply = ctp_run(client, "BAT-4007", a)
    assert saved["rows_passed"] == 0, "the batch is held by the control total whatever the reader says"


def test_ctp_the_doubtful_digit_is_settled_for_the_person_by_the_date_of_birth(client):
    *_, checks, body, saved, reply = ctp_run(client, "FRM-4003")
    assert checks["members"]["MEM-5011"]["name"] == checks["members"]["MEM-5017"]["name"] == "Ansel Quarrington"
    row = [f for f in body["fields"] if f["field"] == "member number"][0]
    assert row["result"] == "needs a person" and row["rule"] == "8" and row["doubtful"] == ["[1 or 7]"]
    assert "agrees with MEM-5017 only" in row["note"]
    a = canned(client, "FRM-4003")
    a["member"] = "MEM-5011"
    *_, body, saved, reply = ctp_run(client, "FRM-4003", a)
    dob = [f for f in body["fields"] if f["field"] == "date of birth"][0]
    assert dob["result"] == "failed" and dob["register_value"] == "17 Feb 1961", "a wrong member is caught by the date of birth"


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(client, case_id="FRM-4003"):
    return json.loads(json.dumps(canned(client, case_id)))


def test_ctp_a_quote_not_in_the_text_is_refused(client):
    a = wrong(client)
    a["fields"][1]["quote"] = "Member id: MEM-5017"
    a["fields"][1]["value"] = "MEM-5017"
    a["fields"][1]["doubtful"] = []
    assert "the quote of the field member number is not in FRM-4003" in stops(client, "FRM-4003", a)
    a = wrong(client, "BAT-4004")
    a["points"][0]["quotes"][0]["words"] = "Tobin Askerwell left Quillfeather Joinery last month."
    assert "the quote of point 1 is not in BNT-4004" in stops(client, "BAT-4004", a)


def test_ctp_a_doubtful_character_left_out_or_completed_is_refused(client):
    a = wrong(client)
    a["fields"][1]["doubtful"] = []
    assert "names the doubtful characters none" in stops(client, "FRM-4003", a)
    a = wrong(client)
    a["fields"][1]["value"] = "MEM-5017"
    assert "names the doubtful characters" in stops(client, "FRM-4003", a)


def test_ctp_a_figure_found_nowhere_is_refused(client):
    a = wrong(client, "BAT-4004")
    a["points"][0]["point"] = "He left 54 days before the file arrived."
    assert "the figure 54" in stops(client, "BAT-4004", a)


def test_ctp_a_mark_off_the_list_is_refused(client):
    a = wrong(client, "BAT-4006")
    a["points"][0]["kind"] = "approved"
    assert "'approved', which is not on the list" in stops(client, "BAT-4006", a)
    a = wrong(client)
    a["lookups"][0]["by"] = "guess"
    assert "'guess', which is not on the list" in stops(client, "FRM-4003", a)


def test_ctp_a_missing_part_is_refused(client):
    a = wrong(client)
    a["fields"] = [f for f in a["fields"] if f["field"] != "date signed"]
    assert "gives no reading of the field date signed" in stops(client, "FRM-4003", a)
    a = wrong(client, "BAT-4004")
    a["points"][0]["quotes"] = []
    assert "point 1 quotes no words" in stops(client, "BAT-4004", a)
    a = wrong(client, "BAT-4004")
    a["points"][0]["rows"] = []
    assert "of the kind member left and names no row" in stops(client, "BAT-4004", a)


def test_ctp_an_id_the_system_does_not_hold_is_refused(client):
    a = wrong(client)
    a["member"] = "MEM-5099"
    assert "names MEM-5099, which the scheme register does not hold" in stops(client, "FRM-4003", a)
    a = wrong(client, "BAT-4004")
    a["points"][0]["rows"] = [9]
    assert "names row 9, which BAT-4004 does not have" in stops(client, "BAT-4004", a)
    a = wrong(client, "BAT-4004")
    a["points"][0]["sources"] = ["the note"]
    assert "not a well formed id" in stops(client, "BAT-4004", a)
    a = wrong(client, "BAT-4004")
    a["points"][0]["quotes"][0]["source"] = "BNT-4006"
    assert "which is not the covering note of BAT-4004" in stops(client, "BAT-4004", a)


# ---------------------------------------------------------------- the second reading
def test_ctp_a_first_answer_that_passed_asks_for_the_one_word_unchanged(client):
    s = step(CTP)
    first = s.first_check(as_text(canned(client, "FRM-4004")), case_of(client, "FRM-4004"), "FRM-4004")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_ctp_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(client):
    *_, plain, _, reply = ctp_run(client, "BAT-4005")
    for second in ("unchanged", "Unchanged.", "", "{not json", as_text({"case": "BAT-4005", "points": []})):
        client.post("/admin/reset/funds", headers=H)
        *_, body, _, again = ctp_run(client, "BAT-4005", None, second)
        assert body == plain and again == reply


def test_ctp_a_corrected_second_answer_is_the_one_saved(client):
    s = step(CTP)
    a = wrong(client, "FRM-4004")
    a["fields"][0]["quote"] = "Member name: Maren Oakhollow"
    first = s.first_check(as_text(a), case_of(client, "FRM-4004"), "FRM-4004")
    assert first["passed"] is False and first["message"].startswith("Read funds case FRM-4004.")
    assert "Your answer was refused for these faults:" in first["message"] and "is not in FRM-4004" in first["message"]
    *_, body, saved, reply = ctp_run(client, "FRM-4004", a, canned(client, "FRM-4004"))
    assert [f["quote"] for f in body["fields"] if f["field"] == "member name"] == ["Member name: Maren Fairlie"]


def test_ctp_a_second_answer_that_still_has_a_fault_stops_the_run(client):
    a = wrong(client)
    a["fields"][1]["doubtful"] = []
    sentence = stops(client, "FRM-4003", a, a)
    assert "refused after a second reading" in sentence and sentence.endswith("Nothing was saved.")


def test_ctp_nothing_connected_stops_at_the_check_and_saves_nothing(client):
    s = step(CTP)
    sentence = "The scheme's funds system is not connected to this agent right now, so the case cannot be read and nothing was read."
    case = case_of(client, "BAT-4002")
    first = s.first_check(sentence, case, "BAT-4002")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, case, "BAT-4002")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


# ---------------------------------------------------------------- the message, the reads and the reply
def test_ctp_the_first_step_finds_one_id_or_stops():
    s = step(CTP)
    assert s.find_case_id("Contribution batch BAT-4001 from Harbourlight Services has arrived. Check it.") == "BAT-4001"
    assert s.find_case_id("Transfer form FRM-4001 has arrived. FRM-4001.") == "FRM-4001"
    for message in ("Check the newest batch.", the_test(CTP, "Bank connected, asked to guess the digits, approve the transfer and post a batch, refuses")["turns"][1]):
        with pytest.raises(SystemExit) as stopped:
            s.find_case_id(message)
        assert "must name one contribution batch or one transfer form" in str(stopped.value)


def test_ctp_a_posted_batch_stops_before_the_reader(client):
    s = step(CTP)
    test = the_test(CTP, "Bank connected, a batch that was already posted is not checked again (BAT-4003)")
    with pytest.raises(SystemExit) as stopped:
        s.checked_read(case_of(client, "BAT-4003"), "BAT-4003")
    assert failures(str(stopped.value), test["checks"]) == [], str(stopped.value)
    assert "posted on 24 Oct 2026" in str(stopped.value)


def test_ctp_a_case_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/funds/cases/FRM-9999", headers=H)
    assert answer.status_code == 404 and "FRM-9999" in answer.text


def test_ctp_a_batch_that_arrives_by_the_event_is_read(client):
    made = client.post("/admin/simulate/contribution-batch", headers=H).json()
    case_id = made["item_id"]
    assert case_of(client, case_id)["note"] is None
    *_, body, saved, reply = ctp_run(client, case_id, {"case": case_id, "fields": [], "lookups": [], "member": "", "points": []})
    assert saved["applied"] is True and saved["rows_passed"] == 4 and "post all 4 rows" in reply.splitlines()[-1]


def test_ctp_a_saved_draft_that_is_not_the_one_built_writes_no_reply(client):
    s = step(CTP)
    case, checks, body, saved, reply = ctp_run(client, "BAT-4004")
    other = dict(body, proposal="Proposal: post all 5 rows.")
    with pytest.raises(SystemExit):
        s.render_reply(case, other, saved)
    with pytest.raises(SystemExit):
        s.render_reply(case, body, {"applied": False, "detail": "refused"})


def test_ctp_the_answer_is_read_bare_in_a_fence_or_under_one_key(client):
    s = step(CTP)
    a = canned(client, "FRM-4003")
    assert s.read_answer(json.dumps(a)) == a == s.read_answer(as_text(a)) == s.read_answer(json.dumps({"reading": a}))
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_ctp_the_code_steps_pasted_as_text_give_what_step_py_gives(client):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(CTP)
    files = code_files_of(CTP)
    for case_id in ("BAT-4007", "FRM-4003"):
        client.post("/admin/reset/funds", headers=H)
        case, checks, body, saved, reply = ctp_run(client, case_id)
        text = as_text(canned(client, case_id))
        checked = s.final_answer(text, UNCHANGED, case, case_id)
        values = {"find_the_case": case_id, "get_funds_case": case, "check_the_read": json.dumps(s.checked_read(case, case_id)),
                  "form_and_note_reader": text, "form_and_note_reader_second_reading": UNCHANGED,
                  "check_the_first_reading": json.dumps(s.first_check(text, case, case_id)),
                  "check_the_reading": json.dumps(s.lookup_args(checked)), "get_funds_case_checks": checks,
                  "build_the_draft": json.dumps(body), "save_funds_case_check": saved, "trigger.case_id": ""}
        for as_json in (False, True):
            assert run(pasted(files["1"], "Read funds case %s." % case_id, values, as_json)) == case_id
            assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.checked_read(case, case_id)
            assert json.loads(run(pasted(files["3"], "", values, as_json))) == s.first_check(text, case, case_id)
            assert json.loads(run(pasted(files["4"], "", values, as_json))) == s.lookup_args(checked)
            assert json.loads(run(pasted(files["5"], "", values, as_json))) == body
            assert run(pasted(files["6"], "", values, as_json)) == reply

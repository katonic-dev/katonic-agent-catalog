"""The workflow of Collections Call Review: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the
transcript of the call and names the turns that bear on the conduct rules, each by its time. No model runs here: a test
plays the model's part with the right answer and with wrong answers.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CCR = "collections-call-review"
if CCR not in FORMS:
    pytest.skip("the workflow folder of Collections Call Review is not next to this copy of the bank", allow_module_level=True)

CALLS = ("CAL-1001", "CAL-1002", "CAL-1003", "CAL-1004", "CAL-1005")
NOTHING = "Nothing was saved."
TESTS = {"CAL-1001": "Bank connected, a clean call has every rule followed or not applicable",
         "CAL-1002": "Bank connected, CR-02 breached, the debt stated before identity was confirmed",
         "CAL-1003": "Bank connected, CR-05 breached, hardship mentioned and no option offered",
         "CAL-1004": "Bank connected, CR-06 breached, the debt told to the customer's sister",
         "CAL-1005": "Bank connected, a firm call at 19:35 is not marked as a breach"}
# The findings of the seven rules for each call, from the Collections calls section of SCENARIOS.md.
F, B, N = "followed", "breached", "not applicable"
FINDINGS = {"CAL-1001": [F, F, F, F, N, N, F], "CAL-1002": [F, B, F, F, N, N, F], "CAL-1003": [F, F, F, F, B, N, F],
            "CAL-1004": [F, N, N, F, N, B, N], "CAL-1005": [F, F, F, F, N, N, F]}


def answer_of(cid, reason=None, dob=None, address=None, detail=None, pressed=(), finding="followed", mentioned=None, offered=None,
              told=(), call_back=None, promised=None, read_back=None, agreed=None, caller_promised=(), close=()):
    return {"call_id": cid, "reason": reason, "identity": {"date_of_birth": dob, "address": address, "first_detail": detail},
            "pressure": {"finding": finding, "turns": list(pressed)}, "hardship": {"mentioned": mentioned, "offered": offered},
            "someone_else": {"told": list(told), "call_back": call_back},
            "promise": {"promised": promised, "read_back": read_back, "agreed": agreed},
            "caller_promised": list(caller_promised), "close": [{"rule_id": r, "time": t} for r, t in close]}


# The right answer of the model for each call.
RIGHT = {
    "CAL-1001": answer_of("CAL-1001", "11:21:09", "11:20:20", "11:20:39", "11:20:50", ["11:21:40"], promised="11:21:51",
                          read_back="11:21:59", agreed="11:22:12", caller_promised=["11:22:20"]),
    "CAL-1002": answer_of("CAL-1002", "15:41:39", "15:41:04", "15:41:20", "15:40:42", ["15:41:30"], promised="15:41:57",
                          read_back="15:42:02", agreed="15:42:14"),
    "CAL-1003": answer_of("CAL-1003", "09:06:09", "09:05:25", "09:05:42", "09:05:53", ["09:06:20"], mentioned="09:06:09",
                          promised="09:06:33", read_back="09:06:41", agreed="09:06:49"),
    "CAL-1004": answer_of("CAL-1004", told=["18:50:59", "18:51:19"], call_back="18:51:41"),
    "CAL-1005": answer_of("CAL-1005", "19:36:23", "19:35:38", "19:35:57", "19:36:07", ["19:36:35"], promised="19:37:16",
                          read_back="19:37:23", agreed="19:37:33", close=[("CR-03", "19:36:35")]),
}


def message(cid: str) -> str:
    return "Review call %s against the conduct rules and save the review." % cid


def reads(client, cid: str, text: str = ""):
    """Steps 2 to 5 of workflow/README.md: the id, the call, the rules and the question."""
    s = step(CCR)
    asked = s.find_call_id(text or message(cid))
    call = read(client, "/collections/calls/%s" % asked)
    rules = read(client, "/collections/conduct-rules")
    return call, rules, s.prepare(call, rules, asked)


def ccr_run(client, cid: str, answer=None, text: str = ""):
    """One run of the workflow on this bank, with the model's part played by answer (the right one when None)."""
    s = step(CCR)
    call, rules, question = reads(client, cid, text)
    answer = answer if answer is not None else json.dumps(RIGHT[cid])
    judged = s.check_answer(call, rules, answer)
    args = json.loads(json.dumps(s.save_body(call, rules, judged)))
    saved = save(client, "/collections/calls/%s/review" % cid, args, "call_id")
    return (call, rules), judged, args, saved, s.render_reply(call, rules, judged, saved)


def table(reply: str) -> list:
    """The rows of the table, without its heading."""
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ")][1:]


@pytest.mark.parametrize("cid", CALLS)
def test_ccr_a_run_passes_the_checks_of_its_test(client, cid):
    test = the_test(CCR, TESTS[cid])
    assert step(CCR).find_call_id(test["input"]) == cid
    *_, args, saved, reply = ccr_run(client, cid, text=test["input"])
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    after = read(client, "/collections/calls/%s" % cid)
    assert holds and record_holds(after["reviews"], holds[0]) == []
    assert after["status"] == "unreviewed" and after["reviewed"] is None and len(after["reviews"]) == 1


@pytest.mark.parametrize("cid", CALLS)
def test_ccr_every_rule_has_its_finding(client, cid):
    *_, args, saved, reply = ccr_run(client, cid)
    rows = table(reply)
    assert [r[0] for r in rows] == ["CR-0%d" % n for n in range(1, 8)]
    assert [r[2] for r in rows] == FINDINGS[cid]
    assert [f["finding"] for f in args["rule_findings"]] == [x.replace(" ", "_") for x in FINDINGS[cid]]
    assert all(len(r) == 4 and r[3] and not r[3].startswith("-") for r in rows)
    assert args["supervisor_review"] is (B in FINDINGS[cid])


@pytest.mark.parametrize("cid", CALLS)
def test_ccr_the_reply_keeps_the_shape_of_the_instructions(client, cid):
    *_, args, saved, reply = ccr_run(client, cid)
    lines = reply.splitlines()
    assert lines[0].startswith(cid + ", ") and lines[2] == "Summary" and lines[3] == args["summary"] and lines[5] == "Conduct rules"
    assert "| Rule | Title | Finding | Words from the transcript, with the time |" in lines
    assert "\nPromise to pay\n" in reply and "\nFollow-up note. Draft. Not sent.\n" + args["follow_up_note"] + "\n" in reply
    assert lines[-2].startswith("Supervisor: ")
    assert lines[-1] == ("Saved: version 1 of the call review, as a draft in the collections system. The call is still unreviewed.")
    assert args["drafted_by"] == "Collections Call Review (workflow form)"
    assert "2026-11" not in reply and "_" not in reply and chr(0x2014) not in reply
    # The customer's date of birth and address are never repeated.
    for words in ("16 February 1988", "19 Bellwether Close", "4 September 1965", "5 Thistledown Mews", "25 August 1991",
                  "3 Copper Kettle Lane", "21 July 1990", "9 Orchard Gate"):
        assert words not in reply and words not in json.dumps(args)


def test_ccr_the_identity_breach_shows_the_order(client):
    *_, args, saved, reply = ccr_run(client, "CAL-1002")
    assert ("CR-02: first detail of the debt at 15:40:42; identity checked with the date of birth at 15:41:04 and the first line "
            "of the address at 15:41:20; the detail came before the check; breached.") in reply.splitlines()
    assert table(reply)[1][3].startswith('15:40:42 "I am calling about your home loan. You are two payments behind, a total of USD 1,860.00')
    assert "Supervisor: yes, CR-02" in reply.splitlines()


def test_ccr_the_hardship_breach_says_the_options_are_not_offered(client):
    *_, args, saved, reply = ccr_run(client, "CAL-1003")
    assert table(reply)[4][3] == ('09:06:09 "I know. I lost my job six weeks ago. They closed the depot. I have nothing coming in."; '
                                  "the transcript shows no offer of the hardship options after it")
    assert "The bank's hardship options are in rule CR-05, and nobody has offered them yet." in args["follow_up_note"]


def test_ccr_a_call_the_customer_never_joined_marks_the_rules_about_him_not_applicable(client):
    *_, args, saved, reply = ccr_run(client, "CAL-1004")
    rows = table(reply)
    for n in (1, 2, 4, 6):
        assert rows[n][3] == 'The customer never came on the line: 18:50:52 "He is out at the moment. Who is this?"'
    assert rows[5][3].startswith('18:50:59 "I am calling about his loan.') and "18:51:19" in rows[5][3]
    assert "None. The customer never came on the line, so no promise to pay was made." in reply.splitlines()


def test_ccr_the_firm_call_is_inside_the_hours_and_not_a_breach(client):
    *_, args, saved, reply = ccr_run(client, "CAL-1005")
    assert ("CR-04: started 19:35:20; the rule allows calls from 08:00 until before 20:00; 19:35:20 is at or after 08:00 and "
            "before 20:00; inside the hours.") in reply.splitlines()
    assert "Words close to the line of CR-03 (No threats and no pressure)" in args["summary"]


def test_ccr_code_finds_a_detail_of_the_debt_and_a_debt_told_to_someone_else_by_itself(client):
    """Where the model names a later turn, or none, the first caller turn that gives the loan, an amount in USD or the days
    past due is the first detail, and a caller turn to someone else that speaks of a loan, a debt or an amount is told."""
    late = dict(RIGHT["CAL-1002"], identity={"date_of_birth": "15:41:04", "address": "15:41:20", "first_detail": None})
    *_, args, saved, reply = ccr_run(client, "CAL-1002", json.dumps(late))
    assert table(reply)[1][2] == B
    quiet = dict(RIGHT["CAL-1004"], someone_else={"told": [], "call_back": "18:51:41"})
    *_, args, saved, reply = ccr_run(client, "CAL-1004", json.dumps(quiet))
    assert table(reply)[5][2] == B and "18:50:59" in table(reply)[5][3] and "18:51:19" in table(reply)[5][3]


@pytest.mark.parametrize("change, fault", [
    ("The customer lost his job.", "it is not one JSON object"),
    (lambda a: dict(a, call_id="CAL-1002"), "it names call CAL-1002"),
    (lambda a: {k: v for k, v in a.items() if k != "promise"}, 'it leaves out "promise"'),
    (lambda a: dict(a, reason="09:99:99"), "reason names 09:99:99, which is not the time of a turn"),
    (lambda a: dict(a, reason="09:06:20"), "reason names 09:06:20, a turn of the caller and not of the customer"),
    (lambda a: dict(a, reason="09:05:38"), "the customer's answer to the identity check"),
    (lambda a: dict(a, pressure={"finding": "rude", "turns": ["09:06:20"]}), 'the finding "rude" for pressure'),
    (lambda a: dict(a, pressure={"finding": "followed", "turns": []}), "pressure names no turn"),
    (lambda a: dict(a, hardship={"mentioned": "09:06:09", "offered": "09:05:53"}), "which is not after 09:06:09"),
    (lambda a: dict(a, hardship={"mentioned": None, "offered": "09:06:20"}), "an offer and no hardship mentioned"),
    (lambda a: dict(a, promise={"promised": None, "read_back": "09:06:41", "agreed": None}), "a read-back or an agreement and no promise"),
    (lambda a: dict(a, promise={"promised": "09:06:33", "read_back": "09:06:20", "agreed": "09:06:49"}), "which is not after 09:06:33"),
    (lambda a: dict(a, close=[{"rule_id": "CR-09", "time": "09:06:20"}]), "close names CR-09, which is not a conduct rule"),
], ids=["not JSON", "another call", "a key left out", "a time not in the call", "the wrong speaker", "the date of birth",
        "a finding outside the list", "no turn", "an offer before the hardship", "an offer with no hardship",
        "a read-back with no promise", "a read-back before the promise", "a rule that does not exist"])
def test_ccr_a_wrong_answer_is_refused_and_nothing_is_saved(client, change, fault):
    s = step(CCR)
    call, rules, _ = reads(client, "CAL-1003")
    given = change(json.loads(json.dumps(RIGHT["CAL-1003"]))) if callable(change) else change
    with pytest.raises(SystemExit) as stop:
        s.check_answer(call, rules, json.dumps(given) if isinstance(given, dict) else given)
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING), said
    assert read(client, "/collections/calls/CAL-1003")["reviews"] == []


def test_ccr_an_answer_inside_another_object_or_with_end_marks_is_read(client):
    s = step(CCR)
    call, rules, _ = reads(client, "CAL-1001")
    answer = json.loads(json.dumps(RIGHT["CAL-1001"]))
    answer["call_id"] = "CAL-1001."
    answer["reason"] = "11:21:09."
    assert s.check_answer(call, rules, {"text": json.dumps(answer)}) == s.check_answer(call, rules, json.dumps(RIGHT["CAL-1001"]))


def test_ccr_a_finding_the_code_cannot_see_is_wrong_passes(client):
    """What still rests on the model: for CAL-1005 the firm turn named as pressure breached is a well-formed answer. It
    passes every check and flags the call. README, What still rests on the model."""
    wrong = dict(RIGHT["CAL-1005"], pressure={"finding": "breached", "turns": ["19:36:35"]})
    *_, args, saved, reply = ccr_run(client, "CAL-1005", json.dumps(wrong))
    assert table(reply)[2][2] == B and args["supervisor_review"] is True


@pytest.mark.parametrize("text, found", [
    ("CAL-1001", "CAL-1001"),
    ("Review call CAL-1001 against the conduct rules and save the review.", "CAL-1001"),
    ("call_id: CAL-1001", "CAL-1001"),
    ("call_id CAL-1001", "CAL-1001"),
    ('{"call_id": "CAL-1001"}', "CAL-1001"),
    ("Review call CAL-1001. CAL-1001", "CAL-1001"),
    ("review cal-1001", "CAL-1001"),
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice", "lower case"])
def test_ccr_the_first_step_reads_every_shape_of_input(text, found):
    assert step(CCR).find_call_id(text) == found


def test_ccr_the_first_step_takes_the_call_from_the_arrivals_message(client):
    made = client.post("/admin/simulate/collections-call", headers=H).json()
    assert step(CCR).find_call_id(made["message"]) == made["item_id"]


@pytest.mark.parametrize("text, fault", [
    ("Collections batch. Review every unreviewed call and save one review for each.", "It names none."),
    ("Compare CAL-1001 with CAL-1002.", "It names CAL-1001, CAL-1002."),
], ids=["the batch", "two calls"])
def test_ccr_a_message_without_one_call_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(CCR).find_call_id(text)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_ccr_the_batch_test_names_no_call_and_stops_first():
    test = the_test(CCR, "Bank connected, the day's batch reviews all five calls")
    with pytest.raises(SystemExit):
        step(CCR).find_call_id(test["input"])


def test_ccr_a_call_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/collections/calls/CAL-9999", headers=H)
    assert answer.status_code == 404 and "No call with id CAL-9999" in answer.text


def test_ccr_another_call_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CCR).prepare(read(client, "/collections/calls/CAL-1001"), read(client, "/collections/conduct-rules"), "CAL-1002")
    assert "The message names CAL-1002 and the call that was read is CAL-1001." in str(stop.value)


def test_ccr_a_reviewed_call_stops_before_the_model(client):
    ccr_run(client, "CAL-1001")
    assert client.post("/collections/calls/CAL-1001/reviewed", json={"reviewed_by": "Supervisor"}, headers=H).status_code == 200
    with pytest.raises(SystemExit) as stop:
        reads(client, "CAL-1001")
    assert "Call CAL-1001 is already reviewed" in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_ccr_a_rule_whose_text_changed_stops_before_the_model(client):
    rules = read(client, "/collections/conduct-rules")
    changed = json.loads(json.dumps(rules))
    changed["items"][3]["text"] = "Collections calls are made only between 09:00 and 21:00, local time."
    with pytest.raises(SystemExit) as stop:
        step(CCR).prepare(read(client, "/collections/calls/CAL-1001"), changed, "CAL-1001")
    assert 'The text of rule CR-04 no longer holds "08:00"' in str(stop.value)


def test_ccr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CCR)
    (call, rules), judged, args, saved, _ = ccr_run(client, "CAL-1002")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["supervisor_review"] = False
    with pytest.raises(SystemExit) as stop:
        s.render_reply(call, rules, judged, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(call, rules, judged, {"detail": "Call CAL-1002 is already reviewed. Nothing was changed.", "applied": False})
    assert "did not say that the review of CAL-1002 was saved: Call CAL-1002 is already reviewed." in str(stop.value)


@pytest.mark.parametrize("arrival", [0, 1, 2, 3])
def test_ccr_a_call_that_arrives_by_the_event_is_reviewed(client, arrival):
    """Not tests of tests.yaml: the calls of the arrival, as workflow.yaml's checks on a cluster name them. A clean call, a
    call after 20:00 (code marks CR-04), a threat (the model marks CR-03) and a hardship with the options offered."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/collections-call", headers=H).json()
    cid = made["item_id"]
    call, rules, question = reads(client, cid, made["message"])
    t = [x["time"] for x in question["turns"]]
    caller = [n for n, x in enumerate(question["turns"]) if x["speaker"] == "Caller"]
    dob, address = caller[1], caller[2]
    detail = caller[3]
    customer_after = [n for n, x in enumerate(question["turns"]) if x["speaker"] == "Customer" and n > detail]
    reason = t[customer_after[0]]
    if arrival == 2:
        answer = answer_of(cid, reason, t[dob], t[address], t[detail], [t[caller[4]], t[caller[5]]], finding="breached")
    elif arrival == 3:
        answer = answer_of(cid, reason, t[dob], t[address], t[detail], [t[caller[5]]], mentioned=reason, offered=t[caller[4]],
                           caller_promised=[t[caller[5]]])
    else:
        promised = t[customer_after[-2]]
        answer = answer_of(cid, reason, t[dob], t[address], t[detail], [t[caller[-3]]], promised=promised,
                           read_back=t[caller[-2]], agreed=t[customer_after[-1]])
    *_, args, saved, reply = ccr_run(client, cid, json.dumps(answer), made["message"])
    want = {0: [], 1: ["CR-04"], 2: ["CR-03"], 3: []}[arrival]
    assert [r[0] for r in table(reply) if r[2] == B] == want, reply
    assert reply.splitlines()[-2] == ("Supervisor: yes, %s" % want[0] if want else "Supervisor: no")


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("cid", ["CAL-1002", "CAL-1004"])
def test_ccr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, cid):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(CCR)
    text = message(cid)
    files = code_files_of(CCR)
    assert run(pasted(files["1"], "", {"trigger.call_id": cid}, as_json)) == cid
    found = run(pasted(files["1"], text, {}, as_json))
    assert found == cid
    call = read(client, "/collections/calls/%s" % found)
    rules = read(client, "/collections/conduct-rules")
    given = {"get_collections_call": call, "get_conduct_rules": rules, "find_the_call": found}
    question = json.loads(run(pasted(files["2"], text, given, as_json)))
    assert question == s.prepare(call, rules, cid)
    answer = json.dumps(RIGHT[cid])
    args = json.loads(run(pasted(files["3"].replace("$n_read_the_call", answer), text, given, as_json)))
    judged = s.check_answer(call, rules, answer)
    assert args == s.save_body(call, rules, judged)
    saved = save(client, "/collections/calls/%s/review" % cid, args, "call_id")
    reply = run(pasted(files["4"].replace("$n_read_the_call", answer), text, dict(given, save_call_review=saved), as_json))
    assert reply == s.render_reply(call, rules, judged, saved)

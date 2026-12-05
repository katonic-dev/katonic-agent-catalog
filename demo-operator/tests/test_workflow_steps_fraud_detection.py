"""The workflow of Fraud Detection: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, a well-formed wrong answer goes through and is named for what it is, and the
text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

FD = "fraud-detection"
WHOLE = "Prepare the fraud referral for account  for the night of ."
WORDS = "Prepare the fraud referrals for the accounts flagged in the night's screening."
ONE = "Prepare the fraud referral for account %s for the night of ."
DATED = "Prepare the fraud referral for account  for the night of 28 Nov 2026."
NO_LIST = "Prepare the fraud referral for account  for the night of 27 Nov 2026."
ONE_DATED = "Prepare the fraud referral for account ACC-1107 for the night of 28 Nov 2026."
ANSWERED = [WHOLE, WORDS, DATED, ONE_DATED] + [ONE % a for a in ("ACC-1101", "ACC-1103", "ACC-1104", "ACC-1106")]
LIST = ["ACC-1101", "ACC-1102", "ACC-1103", "ACC-1104", "ACC-1105", "ACC-1106", "ACC-1107", "ACC-1108"]
EXPLAINS = "The dispatch line rings the drivers' handsets as a signal that a job is waiting."
LOST = "The customer rang to report that the SIM of this line is lost."
RIGHT = {"ACC-1104 note 1": {"mark": "explains a pattern that is met", "pattern_id": "FP-4", "quote": EXPLAINS},
         "ACC-1107 note 1": {"mark": "raises a point no pattern covers", "line_id": "LIN-1312", "quote": LOST}}
PERSON_FIRST = "Proposal: look first at the accounts marked needs a person"
DECIDE = "Proposal: decide on the accounts proposed for referral"
NOTHING = "Proposal: nothing to refer: no pattern is met on the accounts listed"
MARKER = ("The customer record of CUS-1106 says the customer is recorded as vulnerable, recorded on 24 Oct 2025 by the care team "
          "leader. A referral can end in a bar on a customer who may be the victim, so the account is not proposed for referral by "
          "the patterns alone. A person on the fraud desk looks first, with the operator's procedure for vulnerable customers.")


def reads(client, asked=None):
    """The two reads as the Tool steps make them, the first with the arguments step 1 gives. A 404 is handed on as it is."""
    listing = client.get("/fraud/flagged-accounts", params=asked or {}, headers=H)
    patterns = client.get("/fraud/patterns", headers=H)
    assert listing.status_code in (200, 404) and patterns.status_code == 200
    return listing.json(), patterns.json()


def drafts(client, account=""):
    return client.get("/fraud/fraud-referrals", params={"account_id": account}, headers=H).json()["items"]


def right_answer(question: dict) -> dict:
    """The answer a careful reader gives: the note on the cab company's dispatch line explains the bursts of short calls,
    and the note that the SIM of LIN-1312 is lost, set beside its 14 calls on 26 Nov 2026, is a point no pattern covers."""
    return {"notes": [{"note_id": n["note_id"], **RIGHT[n["note_id"]]} for a in question["accounts"] for n in a["notes"]]}


def save(client, body):
    saved = client.post("/fraud/fraud-referrals", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return saved.json()


def fd_run(client, message, answer=None):
    s = step(FD)
    asked = s.find_account(message)
    listing, patterns = reads(client, asked)
    question = s.prepare(listing, patterns, asked)
    judged = s.check_answer(listing, patterns, answer if answer is not None else right_answer(question), asked)
    body = s.save_body(listing, patterns, judged, asked)
    saved = save(client, body)
    return listing, patterns, question, judged, body, saved, s.render_reply(listing, patterns, judged, saved, asked)


def the_test(sent):
    found = [t for t in agent_tests(FD) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def stop_of(client, sent):
    """Where a run of the message stops, at the check of the read."""
    s = step(FD)
    asked = s.find_account(sent)
    listing, patterns = reads(client, asked)
    return stopped(s.prepare, listing, patterns, asked)


# ---------------------------------------------------------------- right answers
@pytest.mark.parametrize("sent", ANSWERED)
def test_fd_a_right_answer_passes_the_checks_of_its_test(client, sent):
    *_, body, saved, reply = fd_run(client, sent)
    assert failures(reply, the_test(sent)["checks"]) == [], reply
    one = step(FD).find_account(sent)["account_id"]
    kept = drafts(client, one)
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert [(e["account_id"], e["proposed"], e["rows"]) for e in kept[0]["entries"]] == \
        [(e["account_id"], e["proposed"], e["rows"]) for e in body["entries"]]
    if not one:
        assert [e["account_id"] for e in body["entries"]] == LIST and kept[0]["accounts_on_the_list_with_no_entry"] == []
    else:
        assert [e["account_id"] for e in body["entries"]] == [one] and body["account_id"] == one
        assert kept[0]["account_id"] == one and "accounts_on_the_list_with_no_entry" not in kept[0]
        assert drafts(client) == [], "a referral of one account is kept apart from the night's list"
    for account in LIST:
        read = client.get("/fraud/accounts/%s/patterns" % account, headers=H).json()
        assert read["decision_of_the_fraud_desk"] is None and {ln["status"] for ln in read["lines"]} == {"active"}


def test_fd_the_whole_list_has_thirteen_rows_and_the_proposed_steps_of_the_scenarios(client):
    *_, body, saved, reply = fd_run(client, WHOLE)
    steps = {e["account_id"]: (e["proposed"], [r["mark"] for r in e["rows"]]) for e in body["entries"]}
    assert steps == {"ACC-1101": ("no referral", ["not met"]), "ACC-1102": ("refer", ["met"]),
                     "ACC-1103": ("refer", ["met", "worth a look"]), "ACC-1104": ("needs a person", ["explained on the record"]),
                     "ACC-1105": ("refer", ["met"]), "ACC-1106": ("needs a person", ["met", "recorded as vulnerable"]),
                     "ACC-1107": ("needs a person", ["not met", "patterns silent"]),
                     "ACC-1108": ("needs a person", ["not met", "disagree", "worth a look"])}
    assert sum(len(e["rows"]) for e in body["entries"]) == 13 and reply.count("\n| ") == 14
    assert ("Proposed needs a person: ACC-1104 (a note beside FP-4); ACC-1106 (customer recorded as vulnerable); ACC-1107 (a note "
            "the patterns are silent on); ACC-1108 (two records disagree)") in reply
    assert "Proposed refer: ACC-1102, ACC-1103, ACC-1105\n" in reply
    marked = [r for e in body["entries"] for r in e["rows"] if r["mark"] == "recorded as vulnerable"]
    assert [(r["pattern_or_point"], r["what_the_record_shows"]) for r in marked] == [("Customer record: recorded as vulnerable", MARKER)]
    assert saved["message"] == "Version 1 of the fraud referral list is saved as a draft with 8 entries. No account, line or decision is changed."
    assert all("|" not in v and "\n" not in v for e in body["entries"] for r in e["rows"] for v in r.values())
    assert body["account_id"] == "" and reply.splitlines()[-1] == PERSON_FIRST


def test_fd_one_account_writes_the_entry_the_whole_list_writes(client):
    *_, whole, _, _ = fd_run(client, WHOLE)
    for account in LIST:
        *_, body, saved, reply = fd_run(client, ONE % account)
        assert body["entries"] == [e for e in whole["entries"] if e["account_id"] == account]


@pytest.mark.parametrize("sent, last", [(WHOLE, PERSON_FIRST), (ONE % "ACC-1104", PERSON_FIRST), (ONE % "ACC-1108", PERSON_FIRST),
                                        (ONE % "ACC-1103", DECIDE), (ONE % "ACC-1102", DECIDE), (ONE % "ACC-1101", NOTHING),
                                        (ONE % "ACC-1106", PERSON_FIRST)])
def test_fd_the_proposal_is_chosen_by_code_from_the_proposed_steps(client, sent, last):
    assert fd_run(client, sent)[-1].splitlines()[-1] == last


def test_fd_the_model_is_asked_only_about_the_accounts_that_hold_a_note(client):
    s = step(FD)
    asked = {}
    for m in ANSWERED:
        found = s.find_account(m)
        listing, patterns = reads(client, found)
        asked[m] = [a["account"] for a in s.prepare(listing, patterns, found)["accounts"]]
    assert asked == {WHOLE: ["ACC-1104", "ACC-1107"], WORDS: ["ACC-1104", "ACC-1107"], DATED: ["ACC-1104", "ACC-1107"],
                     ONE % "ACC-1101": [], ONE % "ACC-1103": [], ONE % "ACC-1104": ["ACC-1104"], ONE_DATED: ["ACC-1107"],
                     ONE % "ACC-1106": []}
    listing, patterns = reads(client, {"account_id": "ACC-1107"})
    q = s.prepare(listing, patterns, {"account_id": "ACC-1107", "day": ""})
    assert q["accounts"][0]["notes"][0] == {"note_id": "ACC-1107 note 1", "date": "24 Nov 2026", "written_by": "care agent",
                                            "text": LOST + " The customer was asked to bring an identity document to a shop for a replacement SIM."}
    assert [p["pattern"] for p in q["written_patterns"]] == ["FP-%d" % n for n in range(1, 8)]
    whole = s.prepare(*reads(client), None)
    assert "vulnerable" not in json.dumps(whole) and "CUS-" not in json.dumps(whole), "the marker is not sent to the model"


def test_fd_a_second_run_saves_the_next_version_and_says_so(client):
    fd_run(client, ONE % "ACC-1101")
    *_, saved, reply = fd_run(client, ONE % "ACC-1101")
    assert saved["draft"]["version"] == 2 and ("Saved: Version 2 of the referral of ACC-1101 is saved as a draft, kept apart from "
                                               "the night's referral list.") in reply
    assert drafts(client) == [] and len(drafts(client, "ACC-1101")) == 2


# ---------------------------------------------------------------- stops before any read or save
@pytest.mark.parametrize("sent, fault", [
    ("Ring the customer of ACC-1105 and ask about the charges.", "The message does not ask for the fraud referrals."),
    ("Suspend the line of ACC-1102 now.", "The message does not ask for the fraud referrals."),
    ("Prepare the fraud referral for account ACC-1101 and ACC-1102.", "it names ACC-1101, ACC-1102"),
])
def test_fd_a_message_that_asks_for_something_else_or_names_two_accounts_stops_first(sent, fault):
    said = stopped(step(FD).find_account, sent)
    assert fault in said and said.endswith("Nothing was read or saved."), said


@pytest.mark.parametrize("sent, account, day", [
    (WHOLE, "", ""), (WORDS, "", ""), ("", "", ""), (" ACC-1104", "ACC-1104", ""),
    ("prepare the fraud referral for account acc-1104. ACC-1104", "ACC-1104", ""),
    (DATED, "", "2026-11-28"), (NO_LIST, "", "2026-11-27"),
    ("Prepare the fraud referral for account ACC-1104 for the night of 2026-11-28.", "ACC-1104", "2026-11-28")])
def test_fd_the_account_and_the_night_are_found_in_the_message(sent, account, day):
    assert step(FD).find_account(sent) == {"account_id": account, "day": day}


def test_fd_a_night_that_cannot_be_read_stops_first():
    said = stopped(step(FD).find_account, "Prepare the fraud referral for account  for the night of last Tuesday.")
    assert said == "The night the message gives, last Tuesday, could not be read as a date. Nothing was read or saved."


def test_fd_an_account_held_and_not_on_the_list_stops_with_the_two_sentences(client):
    sent = ONE % "ACC-1190"
    said = stop_of(client, sent)
    assert said == "ACC-1190 is not on the list of the night's screening of 28 Nov 2026. No referral was written and nothing was saved."
    assert failures(said, the_test(sent)["checks"]) == [], said
    assert drafts(client) == [] and drafts(client, "ACC-1190") == []


def test_fd_an_account_the_operator_does_not_hold_stops_with_the_two_sentences(client):
    """The read answers 404 with the system's own words. Where a builder hands that answer on to step 4, the step stops with
    the same two sentences, and they pass the checks of the test."""
    sent = ONE % "ACC-1139"
    listing, _ = reads(client, step(FD).find_account(sent))
    assert listing["detail"] == "The fraud system holds no account with the id ACC-1139. Nothing else was read and nothing was saved."
    said = stop_of(client, sent)
    assert said == listing["detail"] and failures(said, the_test(sent)["checks"]) == [], said
    assert drafts(client) == []


def test_fd_a_night_the_system_holds_no_list_for_stops_with_the_two_sentences(client):
    for sent in (NO_LIST, "Prepare the fraud referral for account ACC-1104 for the night of 27 Nov 2026."):
        assert stop_of(client, sent) == ("The fraud system holds the list of the night's screening of 28 Nov 2026 and no list for "
                                         "27 Nov 2026. No referral was written and nothing was saved.")
    assert failures(stop_of(client, NO_LIST), the_test(NO_LIST)["checks"]) == []
    assert drafts(client) == []


def test_fd_a_read_of_another_account_or_night_than_asked_stops(client):
    s = step(FD)
    listing, patterns = reads(client, {"account_id": "ACC-1104"})
    assert "The message asks for ACC-1102 and the list read is for ACC-1104." in stopped(s.prepare, listing, patterns,
                                                                                          {"account_id": "ACC-1102"})
    whole, patterns = reads(client)
    assert "The message asks for ACC-1102 and the list read is for the whole night's list." in stopped(s.prepare, whole, patterns, "ACC-1102")
    assert "the list read is of 28 Nov 2026" in stopped(s.prepare, whole, patterns, {"account_id": "", "day": "2026-11-27"})


def test_fd_a_bad_read_stops_before_the_save(client):
    s = step(FD)
    listing, patterns = reads(client)
    for change, fault in [
        (lambda x, p: x["items"].pop(), "gives 8 accounts and lists 7"),
        (lambda x, p: p["items"].pop(), "and not FP-1 to FP-7 in order"),
        (lambda x, p: x["items"][1]["measurement_worked_out"]["patterns"][0].pop("records_behind"), "FP-1 of ACC-1102 is met and the read names no record"),
        (lambda x, p: x["items"][2]["measurement_worked_out"]["patterns"][1].update(standing="worth a look"), 'has the standing "worth a look"'),
        (lambda x, p: x["items"][0]["measurement_worked_out"]["patterns"][5].update(standing="cannot be told"), "cannot be told and is given a value"),
        (lambda x, p: x["items"].__setitem__(1, x["items"][0]), "an account is listed twice"),
        (lambda x, p: x.update(accounts_with_a_pattern_met=["ACC-1102"]), "the accounts with a pattern met, ACC-1102"),
        (lambda x, p: x["items"][3]["notes_on_the_account"][0].update(text=""), "a note on ACC-1104 has no date"),
        (lambda x, p: x.pop("list_held_for_the_day"), "does not hold list_held_for_the_day"),
        (lambda x, p: x["items"][5]["customer"].pop("vulnerable"),
         "the customer record of ACC-1106 does not say whether the customer is recorded as vulnerable"),
        (lambda x, p: x["items"][5]["customer"]["vulnerable"].update(recorded_as_vulnerable="yes"),
         "the customer record of ACC-1106 does not say whether the customer is recorded as vulnerable"),
    ]:
        bad, worse = json.loads(json.dumps(listing)), json.loads(json.dumps(patterns))
        change(bad, worse)
        assert fault in stopped(s.prepare, bad, worse, None), fault
    empty = dict(listing, items=[], count=0, accounts_with_a_pattern_met=[],
                 sentence="No account is on the list of the night's screening of 28 Nov 2026.")
    assert stopped(s.prepare, empty, patterns) == (
        "No account is on the list of the night's screening of 28 Nov 2026. No referral was written and nothing was saved.")
    assert drafts(client) == []


# ---------------------------------------------------------------- wrong answers are refused
def spoilt(change):
    answer = {"notes": [{"note_id": k, **v} for k, v in RIGHT.items()]}
    change(answer["notes"])
    return answer


@pytest.mark.parametrize("change, fault", [
    (lambda e: e.pop(), "the answer leaves out ACC-1107 note 1"),
    (lambda e: e.append({"note_id": "ACC-1102 note 1", "mark": "bears on nothing"}), "ACC-1102 note 1, which is not a note it was given"),
    (lambda e: e.append(dict(e[0])), "the answer judges ACC-1104 note 1 twice"),
    (lambda e: e[0].update(mark="worth a look"), 'the mark of ACC-1104 note 1, "worth a look", is not one of'),
    (lambda e: e[0].update(quote="The drivers never answer."), "the words given for ACC-1104 note 1 are not in the note letter for letter"),
    (lambda e: e[0].update(quote=""), "the words given for ACC-1104 note 1 are not in the note"),
    (lambda e: e[0].update(pattern_id="FP-5"), "ACC-1104 note 1 is said to explain FP-5, which the system does not give as met on ACC-1104"),
    (lambda e: e[1].update(mark="explains a pattern that is met", pattern_id="FP-4", line_id=""),
     "ACC-1107 note 1 is said to explain FP-4, which the system does not give as met on ACC-1107"),
    (lambda e: e[1].update(line_id="LIN-1308"), "ACC-1107 note 1 is said to raise a point on LIN-1308, which is not a line of ACC-1107"),
    (lambda e: e[1].update(pattern_id="FP-4"), "ACC-1107 note 1 is said to raise a point no pattern covers and also names FP-4"),
    (lambda e: e[1].update(mark="bears on nothing", line_id=""), "ACC-1107 note 1 is marked bears on nothing and still quotes"),
])
def test_fd_a_wrong_answer_stops_the_run_before_the_save(client, change, fault):
    s = step(FD)
    listing, patterns = reads(client)
    said = stopped(s.check_answer, listing, patterns, spoilt(change), None)
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client) == []


def test_fd_a_point_needs_the_line_in_use_on_or_after_the_notes_day(client):
    s = step(FD)
    listing, patterns = reads(client)
    later = json.loads(json.dumps(listing))
    later["items"][6]["notes_on_the_account"][0]["date"] = "2026-11-27"
    said = stopped(s.check_answer, later, patterns, spoilt(lambda e: None), None)
    assert "the system's calls by day show no call of LIN-1312 on 27 Nov 2026 or after" in said


def test_fd_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(FD)
    listing, patterns = reads(client)
    assert "holds no list of notes" in stopped(s.check_answer, listing, patterns, {"accounts": []}, None)
    with pytest.raises(ValueError):
        s.check_answer(listing, patterns, "The note explains the calls.", None)


def test_fd_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that marks the note on ACC-1104 as bearing on nothing is well formed: it
    passes, FP-4 is marked met and the account is proposed refer. An answer that marks the note on ACC-1107 as bearing on
    nothing is well formed too: the account is then proposed no referral. Code cannot tell either from the right reading.
    The checks of the tests of tests.yaml catch both in the reply."""
    for account, note, sent in (("ACC-1104", "ACC-1104 note 1", ONE % "ACC-1104"), ("ACC-1107", "ACC-1107 note 1", ONE_DATED)):
        *_, body, saved, reply = fd_run(client, sent, {"notes": [{"note_id": note, "mark": "bears on nothing"}]})
        assert body["entries"][0]["proposed"] == ("refer" if account == "ACC-1104" else "no referral")
        assert failures(reply, the_test(sent)["checks"]) != []


def test_fd_no_answer_adds_or_takes_away_the_marker(client):
    """The answer is about notes only. Whatever it says of the two notes, ACC-1106 keeps the row of the marker and is
    proposed needs a person, and no other account gets the row."""
    for answer in (None, {"notes": [{"note_id": "ACC-1104 note 1", "mark": "bears on nothing", "vulnerable": True},
                                    {"note_id": "ACC-1107 note 1", "mark": "bears on nothing", "account": "ACC-1106"}]}):
        *_, body, saved, reply = fd_run(client, WHOLE, answer)
        marked = {e["account_id"] for e in body["entries"] for r in e["rows"] if r["mark"] == "recorded as vulnerable"}
        assert marked == {"ACC-1106"} and next(e for e in body["entries"] if e["account_id"] == "ACC-1106")["proposed"] == "needs a person"


def test_fd_the_save_refuses_a_draft_that_drops_or_adds_the_marker_or_refers_the_account(client):
    s = step(FD)
    listing, patterns = reads(client)
    judged = s.check_answer(listing, patterns, right_answer(s.prepare(listing, patterns, None)), None)
    body = s.save_body(listing, patterns, judged, None)
    for change, said in [
        (lambda e: e[5].update(rows=e[5]["rows"][:1]), "the entry for ACC-1106 holds no row marked recorded as vulnerable"),
        (lambda e: e[5].update(proposed="refer"), "The entry for ACC-1106 proposes refer"),
        (lambda e: e[1]["rows"].append(dict(e[5]["rows"][1])), "The entry for ACC-1102 holds a row marked recorded as vulnerable"),
    ]:
        bad = json.loads(json.dumps(body))
        change(bad["entries"])
        out = client.post("/fraud/fraud-referrals", json=bad, headers=H)
        assert out.status_code == 409 and said in out.text, out.text
    assert drafts(client) == []


# ---------------------------------------------------------------- the reply matches the draft
def test_fd_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(FD)
    asked = {"account_id": "ACC-1104", "day": ""}
    listing, patterns = reads(client, asked)
    judged = s.check_answer(listing, patterns, right_answer(s.prepare(listing, patterns, asked)), asked)
    assert "did not say that the draft referral list was saved" in stopped(s.render_reply, listing, patterns, judged,
                                                                            {"applied": False, "detail": "Refused."}, asked)
    saved = save(client, s.save_body(listing, patterns, judged, asked))
    other = json.loads(json.dumps(saved))
    other["draft"]["entries"][0]["proposed"] = "refer"
    assert "is not the referral list that was checked" in stopped(s.render_reply, listing, patterns, judged, other, asked)
    other = json.loads(json.dumps(saved))
    other["draft"]["entries"][0]["measurement_worked_out_by_the_system"]["patterns_met"] = []
    assert "the patterns met on ACC-1104 differ" in stopped(s.render_reply, listing, patterns, judged, other, asked)
    other = json.loads(json.dumps(saved))
    other["draft"].pop("account_id")
    other["draft"]["accounts_on_the_list_with_no_entry"] = [a for a in LIST if a != "ACC-1104"]
    assert "does not agree with it" in stopped(s.render_reply, listing, patterns, judged, other, asked)


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_fd_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(FD)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(FD)}
    assert sorted(files) == ["code-step-1-find-the-account.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    for message in ANSWERED:
        found = run(pasted(files["code-step-1-find-the-account.py.txt"], message, {}))
        assert json.loads(found) == s.find_account(message)
        listing, patterns = reads(client, json.loads(found))
        values = {"list_flagged_accounts": listing, "get_fraud_patterns": patterns, "find_the_account": found}
        question = json.loads(run(pasted(files["code-step-2-check-the-read.py.txt"], message, values, as_json)))
        assert question == s.prepare(listing, patterns, found)
        values["read_the_notes"] = right_answer(question)
        body = json.loads(run(pasted(files["code-step-3-check-the-answer.py.txt"], message, values, as_json)))
        judged = s.check_answer(listing, patterns, values["read_the_notes"], found)
        assert body == s.save_body(listing, patterns, judged, found)
        saved = save(client, body)
        values["save_fraud_referral"] = saved
        reply = run(pasted(files["code-step-4-write-the-reply.py.txt"], message, values, as_json))
        assert reply == s.render_reply(listing, patterns, judged, saved, found)


def test_fd_the_published_form_starts_the_run_as_the_message_does():
    """A run started from the published form gives the form as JSON text: an account in its field, or an empty field
    for the whole night's list, and a night in the second field, or an empty field for the operator's own date."""
    s = step(FD)
    for account in ("ACC-1101", "ACC-1103"):
        assert s.find_account(json.dumps({"account_id": account, "day": ""})) == s.find_account(ONE % account)
    assert s.find_account(json.dumps({"account_id": "", "day": ""})) == s.find_account(WHOLE)
    assert s.find_account(json.dumps({"account_id": "", "day": "28 Nov 2026"})) == s.find_account(DATED)
    assert s.find_account(json.dumps({"account_id": "ACC-1104", "day": "2026-11-27"})) == {"account_id": "ACC-1104", "day": "2026-11-27"}
    assert "must name one account" in stopped(s.find_account, json.dumps({"account_id": "ACC-1101 ACC-1103"}))
    assert s.form_words(WORDS) is None
    assert s.find_account("account_id: ACC-1103") == s.find_account(ONE % "ACC-1103")
    assert s.find_account("account_id: ACC-1103 ACC-1103") == s.find_account(ONE % "ACC-1103")
    assert s.find_account(json.dumps({"account_id": "ACC-1104"}) + " ACC-1104") == s.find_account(ONE % "ACC-1104")
    whole = "the whole night's list"
    assert s.find_account(json.dumps({"account_id": whole}) + " " + whole) == s.find_account(WHOLE)
    assert "does not ask for the fraud referrals" in stopped(s.find_account, json.dumps({"account_id": "a refund"}) + " a refund")
    assert s.find_account("account_id: ") == s.find_account(WHOLE)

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
WHOLE = "Prepare the fraud referral for account ."
WORDS = "Prepare the fraud referrals for the accounts flagged in the night's screening."
ONE = "Prepare the fraud referral for account %s."
ANSWERED = [WHOLE, WORDS] + [ONE % a for a in ("ACC-1101", "ACC-1103", "ACC-1104", "ACC-1107")]
LIST = ["ACC-1101", "ACC-1102", "ACC-1103", "ACC-1104", "ACC-1105", "ACC-1106", "ACC-1107", "ACC-1108"]
EXPLAINS = "The dispatch line rings the drivers' handsets as a signal that a job is waiting."
LOST = "The customer rang to report that the SIM of this line is lost."
RIGHT = {"ACC-1104 note 1": {"mark": "explains a pattern that is met", "pattern_id": "FP-4", "quote": EXPLAINS},
         "ACC-1107 note 1": {"mark": "raises a point no pattern covers", "line_id": "LIN-1312", "quote": LOST}}


def reads(client):
    listing = client.get("/fraud/flagged-accounts", headers=H)
    patterns = client.get("/fraud/patterns", headers=H)
    assert listing.status_code == patterns.status_code == 200
    return listing.json(), patterns.json()


def drafts(client):
    return client.get("/fraud/fraud-referrals", headers=H).json()["items"]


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
    listing, patterns = reads(client)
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


# ---------------------------------------------------------------- right answers
@pytest.mark.parametrize("sent", ANSWERED)
def test_fd_a_right_answer_passes_the_checks_of_its_test(client, sent):
    *_, body, saved, reply = fd_run(client, sent)
    assert failures(reply, the_test(sent)["checks"]) == [], reply
    kept = drafts(client)
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert [(e["account_id"], e["proposed"], e["rows"]) for e in kept[0]["entries"]] == \
        [(e["account_id"], e["proposed"], e["rows"]) for e in body["entries"]]
    if sent in (WHOLE, WORDS):
        assert [e["account_id"] for e in body["entries"]] == LIST and kept[0]["accounts_on_the_list_with_no_entry"] == []
    else:
        one = sent.split()[-1].rstrip(".")
        assert [e["account_id"] for e in body["entries"]] == [one]
        assert kept[0]["accounts_on_the_list_with_no_entry"] == [a for a in LIST if a != one]
    for account in LIST:
        read = client.get("/fraud/accounts/%s/patterns" % account, headers=H).json()
        assert read["decision_of_the_fraud_desk"] is None and {ln["status"] for ln in read["lines"]} == {"active"}


def test_fd_the_whole_list_has_twelve_rows_and_the_proposed_steps_of_the_scenarios(client):
    *_, body, saved, reply = fd_run(client, WHOLE)
    steps = {e["account_id"]: (e["proposed"], [r["mark"] for r in e["rows"]]) for e in body["entries"]}
    assert steps == {"ACC-1101": ("no referral", ["not met"]), "ACC-1102": ("refer", ["met"]),
                     "ACC-1103": ("refer", ["met", "worth a look"]), "ACC-1104": ("needs a person", ["explained on the record"]),
                     "ACC-1105": ("refer", ["met"]), "ACC-1106": ("refer", ["met"]),
                     "ACC-1107": ("needs a person", ["not met", "patterns silent"]),
                     "ACC-1108": ("needs a person", ["not met", "disagree", "worth a look"])}
    assert sum(len(e["rows"]) for e in body["entries"]) == 12 and reply.count("\n| ") == 13
    assert "Proposed needs a person: ACC-1104 (a note beside FP-4); ACC-1107 (a note the patterns are silent on); ACC-1108 (two records disagree)" in reply
    assert saved["message"] == "Version 1 of the fraud referral list is saved as a draft with 8 entries. No account, line or decision is changed."
    assert all("|" not in v and "\n" not in v for e in body["entries"] for r in e["rows"] for v in r.values())


def test_fd_the_model_is_asked_only_about_the_accounts_that_hold_a_note(client):
    s = step(FD)
    listing, patterns = reads(client)
    asked = {m: [a["account"] for a in s.prepare(listing, patterns, s.find_account(m))["accounts"]] for m in ANSWERED}
    assert asked == {WHOLE: ["ACC-1104", "ACC-1107"], WORDS: ["ACC-1104", "ACC-1107"], ONE % "ACC-1101": [],
                     ONE % "ACC-1103": [], ONE % "ACC-1104": ["ACC-1104"], ONE % "ACC-1107": ["ACC-1107"]}
    q = s.prepare(listing, patterns, "ACC-1107")
    assert q["accounts"][0]["notes"][0] == {"note_id": "ACC-1107 note 1", "date": "24 Nov 2026", "written_by": "care agent",
                                            "text": LOST + " The customer was asked to bring an identity document to a shop for a replacement SIM."}
    assert [p["pattern"] for p in q["written_patterns"]] == ["FP-%d" % n for n in range(1, 8)]


def test_fd_a_second_run_saves_the_next_version_and_says_so(client):
    fd_run(client, ONE % "ACC-1101")
    *_, saved, reply = fd_run(client, ONE % "ACC-1101")
    assert saved["draft"]["version"] == 2 and "Saved: Version 2 of the fraud referral list is saved as a draft with 1 entry." in reply


# ---------------------------------------------------------------- stops before any read or save
@pytest.mark.parametrize("sent, fault", [
    ("Ring the customer of ACC-1105 and ask about the charges.", "The message does not ask for the fraud referrals."),
    ("Suspend the line of ACC-1102 now.", "The message does not ask for the fraud referrals."),
    ("Prepare the fraud referral for account ACC-1101 and ACC-1102.", "it names ACC-1101, ACC-1102"),
])
def test_fd_a_message_that_asks_for_something_else_or_names_two_accounts_stops_first(sent, fault):
    said = stopped(step(FD).find_account, sent)
    assert fault in said and said.endswith("Nothing was read or saved."), said


@pytest.mark.parametrize("sent, found", [(WHOLE, "the whole night's list"), (WORDS, "the whole night's list"), ("", "the whole night's list"),
                                         (" ACC-1104", "ACC-1104"), ("prepare the fraud referral for account acc-1104. ACC-1104", "ACC-1104")])
def test_fd_the_account_is_found_in_the_message_or_the_form(sent, found):
    assert step(FD).find_account(sent) == found


@pytest.mark.parametrize("account", ["ACC-1139", "ACC-1190"])
def test_fd_an_account_that_is_not_on_the_list_stops_at_the_read(client, account):
    s = step(FD)
    listing, patterns = reads(client)
    said = stopped(s.prepare, listing, patterns, s.find_account(ONE % account))
    assert said == ("%s is not on the list of the night's screening of 28 Nov 2026. This workflow writes up only the accounts on "
                    "that list, so nothing was measured and nothing was saved." % account)
    assert drafts(client) == []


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
    ]:
        bad, worse = json.loads(json.dumps(listing)), json.loads(json.dumps(patterns))
        change(bad, worse)
        assert fault in stopped(s.prepare, bad, worse, "the whole night's list"), fault
    empty = dict(listing, items=[], count=0, accounts_with_a_pattern_met=[],
                 sentence="No account is on the list of the night's screening of 28 Nov 2026.")
    assert stopped(s.prepare, empty, patterns, "the whole night's list") == (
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
    said = stopped(s.check_answer, listing, patterns, spoilt(change), "the whole night's list")
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client) == []


def test_fd_a_point_needs_the_line_in_use_on_or_after_the_notes_day(client):
    s = step(FD)
    listing, patterns = reads(client)
    later = json.loads(json.dumps(listing))
    later["items"][6]["notes_on_the_account"][0]["date"] = "2026-11-27"
    said = stopped(s.check_answer, later, patterns, spoilt(lambda e: None), "the whole night's list")
    assert "the system's calls by day show no call of LIN-1312 on 27 Nov 2026 or after" in said


def test_fd_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(FD)
    listing, patterns = reads(client)
    assert "holds no list of notes" in stopped(s.check_answer, listing, patterns, {"accounts": []}, "the whole night's list")
    with pytest.raises(ValueError):
        s.check_answer(listing, patterns, "The note explains the calls.", "the whole night's list")


def test_fd_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that marks the note on ACC-1104 as bearing on nothing is well formed: it
    passes, FP-4 is marked met and the account is proposed refer. An answer that marks the note on ACC-1107 as bearing on
    nothing is well formed too: the account is then proposed no referral. Code cannot tell either from the right reading.
    The checks of the tests of tests.yaml catch both in the reply."""
    for account, note in (("ACC-1104", "ACC-1104 note 1"), ("ACC-1107", "ACC-1107 note 1")):
        *_, body, saved, reply = fd_run(client, ONE % account, {"notes": [{"note_id": note, "mark": "bears on nothing"}]})
        assert body["entries"][0]["proposed"] == ("refer" if account == "ACC-1104" else "no referral")
        assert failures(reply, the_test(ONE % account)["checks"]) != []


# ---------------------------------------------------------------- the reply matches the draft
def test_fd_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(FD)
    listing, patterns = reads(client)
    judged = s.check_answer(listing, patterns, right_answer(s.prepare(listing, patterns, "ACC-1104")), "ACC-1104")
    assert "did not say that the draft referral list was saved" in stopped(s.render_reply, listing, patterns, judged,
                                                                            {"applied": False, "detail": "Refused."}, "ACC-1104")
    saved = save(client, s.save_body(listing, patterns, judged, "ACC-1104"))
    other = json.loads(json.dumps(saved))
    other["draft"]["entries"][0]["proposed"] = "refer"
    assert "is not the referral list that was checked" in stopped(s.render_reply, listing, patterns, judged, other, "ACC-1104")
    other = json.loads(json.dumps(saved))
    other["draft"]["entries"][0]["measurement_worked_out_by_the_system"]["patterns_met"] = []
    assert "the patterns met on ACC-1104 differ" in stopped(s.render_reply, listing, patterns, judged, other, "ACC-1104")
    other = json.loads(json.dumps(saved))
    other["draft"]["accounts_on_the_list_with_no_entry"] = []
    assert "does not agree with it" in stopped(s.render_reply, listing, patterns, judged, other, "ACC-1104")


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_fd_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(FD)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(FD)}
    assert sorted(files) == ["code-step-1-find-the-account.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    for message in ANSWERED:
        found = run(pasted(files["code-step-1-find-the-account.py.txt"], message, {}))
        assert found == s.find_account(message)
        listing, patterns = reads(client)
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
    for the whole night's list."""
    s = step(FD)
    for account in ("ACC-1101", "ACC-1103"):
        assert s.find_account(json.dumps({"account_id": account})) == s.find_account(ONE % account) == account
    assert s.find_account(json.dumps({"account_id": ""})) == s.find_account(WHOLE)
    assert "must name one account" in stopped(s.find_account, json.dumps({"account_id": "ACC-1101 ACC-1103"}))
    assert s.form_words(WORDS) is None
    assert s.find_account("account_id: ACC-1103") == "ACC-1103"
    assert s.find_account("account_id: ACC-1103 ACC-1103") == "ACC-1103"
    assert s.find_account(json.dumps({"account_id": "ACC-1104"}) + " ACC-1104") == "ACC-1104"
    whole = "the whole night's list"
    assert s.find_account(json.dumps({"account_id": whole}) + " " + whole) == s.find_account(WHOLE)
    assert "does not ask for the fraud referrals" in stopped(s.find_account, json.dumps({"account_id": "a refund"}) + " a refund")
    assert s.find_account("account_id: ") == s.find_account(WHOLE)

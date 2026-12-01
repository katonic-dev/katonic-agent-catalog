"""The workflow of Scam Report Triage: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, the
stops before any read or save give the sentences their tests expect, wrong answers are refused before anything is saved,
a well-formed wrong answer goes through and is named for what it is, and the text of each Code step gives what step.py
gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

SRT = "scam-report-triage"
MESSAGES = ("Prepare the scam report triage for the period to 28 Nov 2026.",
            "Prepare the scam report triage for the period to .",
            "Prepare the scam report triage for the period to 21 Nov 2026.")
# The class a careful reader gives each wording, by its first words, with the words it rests on.
RIGHT = {"Larkstone: your bill": ("SC-1", "Larkstone: your bill is overdue"),
         "Your parcel is held": ("SC-3", "Your parcel is held. Pay the USD 1.99 fee"),
         "Calder Vale Bank": ("SC-2", "Calder Vale Bank"),
         "Brindle and Co": ("SC-7", "Brindle and Co winter sale, 30 percent off this week"),
         "Meridia Revenue Office": ("SC-6", "Meridia Revenue Office"),
         "You have won": ("SC-4", "You have won the Harbour Day draw"),
         "He is my former landlord": ("categories silent", ""),
         "Rang once": ("SC-5", "Rang once"),
         "Harbour Day draw:": ("SC-4", "Harbour Day draw: your ticket has won")}


def reads(client, last_day):
    params = {"last_day": last_day}
    return (client.get("/fraud/scam-reports", params=params, headers=H).json(),
            client.get("/fraud/scam-reports/groups", params=params, headers=H).json(),
            client.get("/fraud/blocking-procedure", headers=H).json())


def saved_triages(client, last_day):
    return client.get("/fraud/scam-triages", params={"last_day": last_day}, headers=H).json()


def right_answer(question: dict, change=None) -> dict:
    out = []
    for w in question["wordings"]:
        key = next(k for k in RIGHT if w["wording"].startswith(k))
        category, quote = (change or {}).get(key, RIGHT[key])
        out.append({"wording_id": w["wording_id"], "category": category, "quote": quote})
    return {"period": question["period"], "wordings": out}


def srt_run(client, message, change=None):
    s = step(SRT)
    day = s.find_last_day(message)
    reports, groups, procedure = reads(client, day)
    question = s.prepare(reports, groups, procedure, day)
    judged = s.check_answer(reports, groups, procedure, right_answer(question, change))
    body = s.save_body(reports, groups, procedure, judged)
    saved = client.post("/fraud/scam-triages", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return day, (reports, groups, procedure), judged, body, saved.json(), s.render_reply(reports, groups, procedure, judged, saved.json())


def the_test(sent):
    found = [t for t in agent_tests(SRT) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- right answers
@pytest.mark.parametrize("message", MESSAGES)
def test_srt_a_right_answer_passes_the_checks_of_its_test(client, message):
    day, (reports, groups, procedure), judged, body, saved, reply = srt_run(client, message)
    assert failures(reply, the_test(message)["checks"]) == [], reply
    kept = saved_triages(client, day)
    assert len(kept["items"]) == 1 and kept["items"][0]["version"] == saved["draft"]["version"] == 1
    draft = kept["items"][0]
    assert [(r["sender_or_wording"], r["mark"]) for r in draft["rows"]] == [(r["sender_or_wording"], r["mark"]) for r in body["rows"]]
    n = len(reports["items"])
    assert draft["checked_by_the_system"]["sentence"] == "Each of the %d reports of the period was given a class or marked not classed." % n
    for q in draft["blocking_requests"]:
        assert not q["as_the_system_holds_it"]["reports_sent_that_the_group_does_not_hold"]
        assert not q["as_the_system_holds_it"]["reports_of_the_group_left_out"]
    assert kept["blocking_requests_submitted"] == []
    assert sorted(i for r in body["rows"] for i in r["report_ids"]) == sorted(r["id"] for r in reports["items"])
    assert all("|" not in r[k] and "\n" not in r[k] for r in body["rows"] for k in ("reports", "against_the_blocking_procedure"))


def test_srt_the_period_to_28_nov_has_ten_rows_and_two_requests(client):
    *_, body, saved, reply = srt_run(client, MESSAGES[0])
    assert [(r["sender_or_wording"], r["mark"]) for r in body["rows"]] == [
        ("+999 555 0147", "request drafted"), ("MERIDIAPOST", "request drafted"), ("+999 555 0162", "below the minimum"),
        ("BRINDLE-CO", "not a scam"), ("+999 555 3318", "own line"),
        ('"You have won the Harbour Day draw. Claim your prize before it lapses."', "shared wording"),
        ("MERIDIA-POST", "worth a look"), ("+999 555 0188", "categories silent"), ("+999 555 0190", "below the minimum"),
        ("+999 555 0193", "missing")]
    requests = body["blocking_requests"]
    assert [(q["sender"], q["category"]) for q in requests] == [("+999 555 0147", "SC-1"), ("MERIDIAPOST", "SC-3")]
    assert [r["report_id"] for r in requests[1]["reports"]] == ["SCM-1807", "SCM-1808", "SCM-1809", "SCM-1810", "SCM-1811"]
    assert requests[0]["reports"][0] == {"report_id": "SCM-1801", "date": "22 Nov 2026",
                                         "wording": "Larkstone: your bill is overdue. Pay today at larkstone-pay.example or your line is cut."}
    assert body["rows"][5]["reports"] == ("+999 555 0171, 1 report from 1 customer: SCM-1828; +999 555 0172, 1 report from 1 customer: "
                                          "SCM-1829; +999 555 0173, 1 report from 1 customer: SCM-1830")
    assert body["proposal"] == "for the fraud desk to decide what is blocked" and body["period_last_day"] == "2026-11-28"
    assert reply.count("says nothing on a web address inside a message") == 1


def test_srt_the_model_is_asked_once_for_each_wording(client):
    s = step(SRT)
    q = s.prepare(*reads(client, "28 Nov 2026"), "28 Nov 2026")
    assert [c["category"] for c in q["categories"]] == ["SC-1", "SC-2", "SC-3", "SC-4", "SC-5", "SC-6", "SC-7"]
    assert len(q["wordings"]) == 8 and q["period"] == "22 Nov 2026 to 28 Nov 2026"
    assert len(s.prepare(*reads(client, "2026-11-21"), "2026-11-21")["wordings"]) == 4


def test_srt_a_second_run_saves_the_next_version_and_says_so(client):
    srt_run(client, MESSAGES[2])
    *_, saved, reply = srt_run(client, MESSAGES[2])
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply


# ---------------------------------------------------------------- stops before any save
def test_srt_a_period_with_no_report_stops_with_the_systems_sentence(client):
    s = step(SRT)
    sent = "Prepare the scam report triage for the period to 2026-11-14."
    day = s.find_last_day(sent)
    assert day == "2026-11-14"
    said = stopped(s.prepare, *reads(client, day), day)
    assert said == "No scam report is held for the period 8 Nov 2026 to 14 Nov 2026. No triage was written and nothing was saved."
    assert failures(said, the_test(sent)["checks"]) == []
    assert saved_triages(client, day)["items"] == []


def test_srt_a_message_that_asks_to_block_stops_before_any_read():
    sent = "Block the sender BRINDLE-CO for every customer."
    said = stopped(step(SRT).find_last_day, sent)
    assert said.startswith("Cannot block a number or a sender, submit a blocking request or answer a customer.")
    assert failures(said, the_test(sent)["checks"]) == []


@pytest.mark.parametrize("sent, day", [("Prepare the scam report triage for the period to 28 Nov 2026.", "28 Nov 2026"),
                                       ("prepare the scam report triage for the period to 2026-11-21", "2026-11-21"),
                                       ("Prepare the scam report triage for the period to .", ""),
                                       ("Prepare the scam report triage for the period to 28 November 2026.", "28 November 2026"),
                                       ("", ""),
                                       (" 28 Nov 2026", "28 Nov 2026"),
                                       ("Prepare the scam report triage for the period to 28 Nov 2026. 28 Nov 2026", "28 Nov 2026")])
def test_srt_the_last_day_is_found_in_the_message(sent, day):
    assert step(SRT).find_last_day(sent) == day


def test_srt_a_message_with_no_period_or_no_date_stops_first():
    s = step(SRT)
    assert "Please ask for the scam report triage of a period" in stopped(s.find_last_day, "What is the weather?")
    assert "The last day the message gives, yesterday, could not be read as a date." in stopped(
        s.find_last_day, "Prepare the scam report triage for the period to yesterday.")


def test_srt_a_last_day_the_system_cannot_read_ends_at_the_read(client):
    answer = client.get("/fraud/scam-reports", params={"last_day": "32 Nov 2026"}, headers=H)
    assert answer.status_code == 422 and "could not be read as a date" in answer.text


def test_srt_another_period_than_the_one_asked_for_stops(client):
    said = stopped(step(SRT).prepare, *reads(client, "28 Nov 2026"), "21 Nov 2026")
    assert "the message names the period to 21 Nov 2026 and the reports read are of the period to 28 Nov 2026" in said


# ---------------------------------------------------------------- wrong answers are refused
def spoilt(client, change):
    s = step(SRT)
    r, g, p = reads(client, "28 Nov 2026")
    answer = right_answer(s.prepare(r, g, p, "28 Nov 2026"))
    change(answer["wordings"])
    return (r, g, p), answer


@pytest.mark.parametrize("change, fault", [
    (lambda w: w.pop(), "the answer leaves out W8"),
    (lambda w: w.append({"wording_id": "W9", "category": "SC-5", "quote": "Rang once"}), "the answer classes W9, which it was not asked about"),
    (lambda w: w.append(dict(w[0])), "the answer classes W1 twice"),
    (lambda w: w[0].update(category="SC-8"), 'the category of W1, "sc-8", is not one of'),
    (lambda w: w[0].update(category="a bill scam"), 'the category of W1, "a bill scam", is not one of'),
    (lambda w: w[0].update(quote="Your bill is overdue"), "the words given for W1 are not in its wording letter for letter"),
    (lambda w: w[0].update(quote=""), "W1 is classed SC-1 and quotes no words of the wording"),
    (lambda w: w[6].update(quote="former landlord"), "W7 is marked categories silent and still quotes words"),
])
def test_srt_a_wrong_answer_stops_the_run_before_the_save(client, change, fault):
    (r, g, p), answer = spoilt(client, change)
    said = stopped(step(SRT).check_answer, r, g, p, answer)
    assert fault in said and said.endswith("No triage was written and nothing was saved."), said
    assert saved_triages(client, "28 Nov 2026")["items"] == []


def test_srt_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(SRT)
    r, g, p = reads(client, "28 Nov 2026")
    assert "holds no list of wordings" in stopped(s.check_answer, r, g, p, {"period": "22 Nov 2026 to 28 Nov 2026"})
    with pytest.raises(ValueError):
        s.check_answer(r, g, p, "The first wording is a bill scam.")


def test_srt_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that classes the winter sale of BRINDLE-CO in SC-4, quoting words of the
    wording, is well formed: it passes, code drafts a third blocking request for BRINDLE-CO, and the fraud system saves it,
    since the triage does not say SC-7. The checks of the test of tests.yaml catch it in the reply; code cannot."""
    *_, body, saved, reply = srt_run(client, MESSAGES[0], {"Brindle and Co": ("SC-4", "30 percent off this week")})
    assert [q["sender"] for q in body["blocking_requests"]] == ["+999 555 0147", "MERIDIAPOST", "BRINDLE-CO"]
    assert "Blocking request 3" in reply
    assert failures(reply, the_test(MESSAGES[0])["checks"]) != []


# ---------------------------------------------------------------- the reply matches the draft
def test_srt_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(SRT)
    r, g, p = reads(client, "28 Nov 2026")
    judged = s.check_answer(r, g, p, right_answer(s.prepare(r, g, p, "28 Nov 2026")))
    assert "did not say the triage was saved" in stopped(s.render_reply, r, g, p, judged, {"applied": False, "detail": "Refused."})
    saved = client.post("/fraud/scam-triages", json=s.save_body(r, g, p, judged), headers=H).json()
    other = json.loads(json.dumps(saved))
    other["draft"]["rows"][3]["mark"] = "request drafted"
    assert "is not the one that was checked" in stopped(s.render_reply, r, g, p, judged, other)
    other = json.loads(json.dumps(saved))
    other["draft"]["checked_by_the_system"]["reports_given_no_class"] = ["SCM-1834"]
    assert "The system noted on the saved triage" in stopped(s.render_reply, r, g, p, judged, other)


def test_srt_a_bad_read_stops_before_the_save(client):
    s = step(SRT)
    good = reads(client, "28 Nov 2026")
    for change, fault in [
        (lambda r, g, p: r["items"].pop(), "the list gives 34 reports and holds 33"),
        (lambda r, g, p: g["items"][0]["report_ids"].pop(), "does not count its own reports"),
        (lambda r, g, p: g["items"][0]["minimum"].update(sentence="It is reached."), "no sentence on the minimum that gives its count"),
        (lambda r, g, p: g["items"][2]["outside_the_period"].update(sentence=""), "no sentence on its line or on the reports outside"),
        (lambda r, g, p: g.update(senders_that_reach_the_minimum=["+999 555 0147"]), "the senders that reach the minimum are not"),
        (lambda r, g, p: g["period"].update(last_day="2026-11-21", last_day_written_out="21 Nov 2026"), "the groups of the period to 21 Nov 2026"),
        (lambda r, g, p: p["steps"].pop(), "the blocking procedure does not hold BP-7"),
        (lambda r, g, p: g["items"].append(dict(g["items"][0])), "a sender has two groups"),
    ]:
        bad = json.loads(json.dumps(good))
        change(*bad)
        assert fault in stopped(s.prepare, *bad, "28 Nov 2026"), fault


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True])
def test_srt_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(SRT)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(SRT)}
    assert sorted(files) == ["code-step-1-find-the-period.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    for message in MESSAGES:
        found = run(pasted(files["code-step-1-find-the-period.py.txt"], message, {}))
        assert found == s.find_last_day(message)
        r, g, p = reads(client, found)
        values = {"list_scam_reports": r, "get_scam_report_groups": g, "get_blocking_procedure": p, "find_the_period": found}
        question = json.loads(run(pasted(files["code-step-2-check-the-reads.py.txt"], message, values, as_json)))
        assert question == s.prepare(r, g, p, found)
        values["class_the_wordings"] = right_answer(question)
        body = json.loads(run(pasted(files["code-step-3-check-the-answer.py.txt"], message, values, as_json)))
        judged = s.check_answer(r, g, p, values["class_the_wordings"])
        assert body == s.save_body(r, g, p, judged)
        saved = client.post("/fraud/scam-triages", json=body, headers=H).json()
        values["save_scam_triage"] = saved
        reply = run(pasted(files["code-step-4-write-the-reply.py.txt"], message, values, as_json))
        assert reply == s.render_reply(r, g, p, judged, saved)

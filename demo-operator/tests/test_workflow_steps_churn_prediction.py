"""The workflow of Churn Prediction: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, a well-formed wrong answer goes through and is named for what it is, and the
text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

CP = "churn-prediction"
CONSUMER = "Prepare the retention list for the consumer segment."
BUSINESS = "Prepare the retention list for the business segment."
NO_SEGMENT = "Prepare the retention list."
SAID = "She asked not to be sent offers."
ASKED_ABOUT = ["LIN-1321", "LIN-1322", "LIN-1325", "LIN-1326", "LIN-1327", "LIN-1328", "LIN-1329"]


def listing_of(client, segment):
    return client.get("/customer/leaving-signs", params={"segment": segment}, headers=H).json()


def offers_of(client):
    return client.get("/catalogue/retention-offers", headers=H).json()


def drafts(client, segment):
    return client.get("/customer/retention-lists", params={"segment": segment}, headers=H).json()["items"]


def right_answer(question: dict) -> dict:
    """The answer a careful reader gives: the contact of LIN-1329 says she asked not to be sent offers, and no other record
    of a line it is asked about says anything against offers."""
    out = []
    for line in question["lines"]:
        hit = [r["record"] for r in line["records"] if SAID in r["text"]]
        out.append({"line": line["line"], "mark": "asked not to be sent offers", "record": hit[0], "quote": SAID} if hit
                   else {"line": line["line"], "mark": "says nothing against offers"})
    return {"segment": question["segment"], "lines": out}


def cp_run(client, message, answer=None):
    s = step(CP)
    asked = s.find_segment(message)
    listing, offers = listing_of(client, asked), offers_of(client)
    question = s.prepare(listing, offers, asked)
    judged = s.check_answer(listing, offers, answer if answer is not None else right_answer(question))
    body = s.save_body(listing, offers, judged)
    saved = client.post("/customer/retention-lists", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return listing, offers, question, judged, body, saved.json(), s.render_reply(listing, offers, judged, saved.json())


def the_test(sent):
    found = [t for t in agent_tests(CP) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- right answers
def test_cp_the_consumer_list_passes_the_checks_of_its_test(client):
    listing, offers, question, judged, body, saved, reply = cp_run(client, CONSUMER)
    assert failures(reply, the_test(CONSUMER)["checks"]) == [], reply
    kept = drafts(client, "consumer")
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert kept[0]["drafted_by"] == "Churn Prediction (workflow form)" and kept[0]["proposal"] == "for the retention team"
    assert [e["line_id"] for e in kept[0]["entries"]] == [i["line"]["id"] for i in listing["items"]]
    assert {e["line_id"] for e in kept[0]["entries"] if e["offer"] == "-"} == {"LIN-1323", "LIN-1324", "LIN-1325", "LIN-1329"}
    assert saved["lines_of_the_list_with_no_entry"] == [] and "9 of them have an entry in this draft" in saved["sentence"]
    assert drafts(client, "business") == []
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"customer": ["cu_lv_retention_lists"]}


def test_cp_the_model_is_asked_only_about_lines_with_contact_allowed_and_a_sign_left(client):
    s = step(CP)
    question = s.prepare(listing_of(client, "consumer"), offers_of(client), "consumer")
    assert [line["line"] for line in question["lines"]] == ASKED_ABOUT
    records = {line["line"]: [r["record"] for r in line["records"]] for line in question["lines"]}
    assert records["LIN-1329"] == ["CON-1369"] and records["LIN-1326"][0] == "ACC-1316 note 1"
    assert all("-" not in r["date"] for line in question["lines"] for r in line["records"])


def test_cp_the_rows_follow_the_rules_of_the_instructions(client):
    *_, body, saved, reply = cp_run(client, CONSUMER)
    rows = {e["line_id"]: e for e in body["entries"]}
    assert [(k, rows[k]["offer"], rows[k]["mark"]) for k in rows] == [
        ("LIN-1321", "OFR-1", "offer proposed"), ("LIN-1322", "OFR-2", "offer proposed"), ("LIN-1323", "-", "no contact"),
        ("LIN-1324", "-", "not a sign"), ("LIN-1325", "-", "no offer fits"), ("LIN-1326", "OFR-3", "offer proposed"),
        ("LIN-1327", "OFR-5", "offer proposed"), ("LIN-1328", "OFR-6", "offer proposed"), ("LIN-1329", "-", "disagree")]
    assert rows["LIN-1326"]["offers_also_fitting"] == ["OFR-4"] and all(rows[k]["offers_also_fitting"] == [] for k in rows if k != "LIN-1326")
    assert "OFR-5 does not fit: it asks for a tenure of 24 months or more, and the tenure is 11 months." in rows["LIN-1321"]["reasons"]
    assert ("OFR-1 does not fit: it asks for an account with no unpaid balance, and the account has an unpaid balance of USD 40.00."
            in rows["LIN-1327"]["reasons"])
    assert rows["LIN-1324"]["reasons"].startswith("CH-1 Usage down: 72.5 against 40 percent or more. Average data usage fell")
    assert ('Note of 2 Sep 2026 by the care agent: "The customer reported the handset stolen on 2 Sep 2026. The line LIN-1324 was '
            'suspended at his request."') in rows["LIN-1324"]["reasons"]
    assert "does not fit" not in rows["LIN-1326"]["reasons"] and "OFR-" not in rows["LIN-1324"]["reasons"]
    assert "OFR-" not in rows["LIN-1323"]["reasons"] and "OFR-" not in rows["LIN-1329"]["reasons"]
    assert all("|" not in e["reasons"] and "\n" not in e["reasons"] for e in body["entries"])
    assert body["segment"] == "consumer" and "Saved:" not in body["summary"] and len(body["summary"].splitlines()) == 4


def test_cp_a_second_run_saves_the_next_version_and_says_so(client):
    cp_run(client, CONSUMER)
    *_, saved, reply = cp_run(client, CONSUMER)
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply


# ---------------------------------------------------------------- stops before any read or save
def test_cp_the_business_list_holds_no_line_and_stops_with_the_systems_sentence(client):
    s = step(CP)
    asked = s.find_segment(BUSINESS)
    said = stopped(s.prepare, listing_of(client, asked), offers_of(client), asked)
    assert said == ("The business list for 28 Nov 2026 holds no line. The system holds usage and service-quality records for no "
                    "line of a business account, so none was measured. No retention list was written and nothing was saved.")
    assert failures(said, the_test(BUSINESS)["checks"]) == []
    assert drafts(client, "business") == []


def test_cp_a_message_with_no_segment_stops_before_any_read():
    said = stopped(step(CP).find_segment, NO_SEGMENT)
    assert said == "Please name the segment the retention list is for, consumer or business. Nothing was read or saved."
    assert failures(said, the_test(NO_SEGMENT)["checks"]) == []


@pytest.mark.parametrize("sent, segment", [(CONSUMER, "consumer"), (BUSINESS, "business"), (" consumer", "consumer"),
                                           ("prepare the retention list for BUSINESS customers", "business")])
def test_cp_a_segment_written_in_other_words_is_found(sent, segment):
    assert step(CP).find_segment(sent) == segment


def test_cp_a_line_or_both_segments_in_the_message_stop_first():
    s = step(CP)
    said = stopped(s.find_segment, "Prepare the retention entry for line LIN-1321.")
    assert "names the line LIN-1321" in said and said.endswith("Nothing was read or saved.")
    assert "names both" in stopped(s.find_segment, "Prepare the retention list for the consumer and business segments.")


# ---------------------------------------------------------------- wrong answers are refused
def spoilt(client, change):
    s = step(CP)
    answer = right_answer(s.prepare(listing_of(client, "consumer"), offers_of(client), "consumer"))
    change(answer["lines"])
    return answer


def at(lines, line):
    return next(entry for entry in lines if entry["line"] == line)


@pytest.mark.parametrize("change, fault", [
    (lambda e: e.pop(), "the answer leaves out LIN-1329"),
    (lambda e: e.append({"line": "LIN-1323", "mark": "says nothing against offers"}), "LIN-1323, which it was not asked about"),
    (lambda e: e.append({"line": "LIN-1324", "mark": "says nothing against offers"}), "LIN-1324, which it was not asked about"),
    (lambda e: e.append(dict(e[0])), "the answer judges LIN-1321 twice"),
    (lambda e: at(e, "LIN-1329").update(mark="may not be contacted"), 'the mark of LIN-1329, "may not be contacted", is not one of'),
    (lambda e: at(e, "LIN-1329").update(record="CON-1361"), "CON-1361 is not a note or a contact of LIN-1329"),
    (lambda e: at(e, "LIN-1329").update(quote="She asked not to receive any offers."), "is not in the text of CON-1369 letter for letter"),
    (lambda e: at(e, "LIN-1329").update(quote="The customer reported calls dropping in the evenings."),
     "the words quoted for LIN-1329 say nothing of offers or contact"),
    (lambda e: at(e, "LIN-1329").update(record="", quote=""), "LIN-1329 is marked asked not to be sent offers and quotes no record"),
    (lambda e: at(e, "LIN-1321").update(record="CON-1361"), "LIN-1321 is marked says nothing against offers and still quotes a record"),
])
def test_cp_a_wrong_answer_stops_the_run_before_the_save(client, change, fault):
    s = step(CP)
    listing, offers = listing_of(client, "consumer"), offers_of(client)
    said = stopped(s.check_answer, listing, offers, spoilt(client, change))
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client, "consumer") == []


def test_cp_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(CP)
    listing, offers = listing_of(client, "consumer"), offers_of(client)
    assert "holds no list of lines" in stopped(s.check_answer, listing, offers, {"segment": "consumer"})
    with pytest.raises(ValueError):
        s.check_answer(listing, offers, "LIN-1329 asked not to be sent offers.")


def test_cp_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that marks LIN-1329 as saying nothing against offers is well formed: it
    passes, the row proposes OFR-3, which fits on the facts alone, and no line is marked disagree. Code cannot tell it from
    the right one. The consumer test of tests.yaml catches it."""
    s = step(CP)
    listing, offers = listing_of(client, "consumer"), offers_of(client)
    answer = right_answer(s.prepare(listing, offers, "consumer"))
    at(answer["lines"], "LIN-1329").update(mark="says nothing against offers", record="", quote="")
    judged = s.check_answer(listing, offers, answer)
    body = s.save_body(listing, offers, judged)
    assert [(e["offer"], e["mark"]) for e in body["entries"] if e["line_id"] == "LIN-1329"] == [("OFR-3", "offer proposed")]
    saved = client.post("/customer/retention-lists", json=body, headers=H).json()
    reply = s.render_reply(listing, offers, judged, saved)
    assert failures(reply, the_test(CONSUMER)["checks"]) != []


# ---------------------------------------------------------------- the reply matches the draft
def test_cp_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(CP)
    listing, offers = listing_of(client, "consumer"), offers_of(client)
    judged = s.check_answer(listing, offers, right_answer(s.prepare(listing, offers, "consumer")))
    assert "did not say the retention list was saved" in stopped(s.render_reply, listing, offers, judged,
                                                                 {"applied": False, "detail": "Refused."})
    body = s.save_body(listing, offers, judged)
    saved = client.post("/customer/retention-lists", json=body, headers=H).json()
    other = json.loads(json.dumps(saved))
    other["draft"]["entries"][2]["offer"] = "OFR-1"
    assert "is not the one that was checked" in stopped(s.render_reply, listing, offers, judged, other)
    other = json.loads(json.dumps(saved))
    other["lines_of_the_list_with_no_entry"] = ["LIN-1329"]
    assert "does not match its list" in stopped(s.render_reply, listing, offers, judged, other)


def test_cp_a_bad_read_stops_before_the_model(client):
    s = step(CP)
    good, offers = listing_of(client, "consumer"), offers_of(client)
    for change, fault in [
        (lambda x: x["items"].pop(), "gives 9 lines and lists 8"),
        (lambda x: (x["items"].append(dict(x["items"][0])), x.update(count=10)), "a line is listed twice"),
        (lambda x: x["items"][0]["added_by_the_operator"].update(measures_met=["CH-1"]), "the measures met on LIN-1321"),
        (lambda x: x["items"][0]["customer"].update(marketing_contact=False), "say different things on marketing contact"),
        (lambda x: x["items"][3]["added_by_the_operator"]["measures"][0].update(sentence="Usage fell. CH-1 is met."),
         "does not name its two periods"),
        (lambda x: x.update(segment="business"), "The message names the consumer segment and the list read is of business"),
    ]:
        bad = json.loads(json.dumps(good))
        change(bad)
        assert fault in stopped(s.prepare, bad, offers, "consumer"), fault
    for change, fault in [
        (lambda x: x["items"][0].pop("conditions"), "the conditions of OFR-1 do not hold"),
        (lambda x: x.update(rule_of_the_list="Where more than one offer fits, the retention team chooses."), "the rule of the list"),
        (lambda x: x.update(items=[]), "were not read"),
    ]:
        bad = json.loads(json.dumps(offers))
        change(bad)
        assert fault in stopped(s.prepare, good, bad, "consumer"), fault


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True])
def test_cp_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(CP)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(CP)}
    assert sorted(files) == ["code-step-1-find-the-segment.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    found = run(pasted(files["code-step-1-find-the-segment.py.txt"], CONSUMER, {}))
    assert found == s.find_segment(CONSUMER) == "consumer"
    listing, offers = listing_of(client, found), offers_of(client)
    values = {"list_subscribers_with_leaving_signs": listing, "list_approved_retention_offers": offers, "find_the_segment": found}
    question = json.loads(run(pasted(files["code-step-2-check-the-reads.py.txt"], CONSUMER, values, as_json)))
    assert question == s.prepare(listing, offers, found)
    values["read_the_notes"] = right_answer(question)
    body = json.loads(run(pasted(files["code-step-3-check-the-answer.py.txt"], CONSUMER, values, as_json)))
    judged = s.check_answer(listing, offers, values["read_the_notes"])
    assert body == s.save_body(listing, offers, judged)
    saved = client.post("/customer/retention-lists", json=body, headers=H).json()
    values["save_retention_list"] = saved
    reply = run(pasted(files["code-step-4-write-the-reply.py.txt"], CONSUMER, values, as_json))
    assert reply == s.render_reply(listing, offers, judged, saved)
    assert failures(reply, the_test(CONSUMER)["checks"]) == []


@pytest.mark.parametrize("as_json", [False, True])
def test_cp_the_code_steps_stop_where_step_py_stops(client, as_json):
    s = step(CP)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(CP)}
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["code-step-1-find-the-segment.py.txt"], NO_SEGMENT, {}))
    assert str(stop.value) == stopped(s.find_segment, NO_SEGMENT)
    listing, offers = listing_of(client, "business"), offers_of(client)
    values = {"list_subscribers_with_leaving_signs": listing, "list_approved_retention_offers": offers, "find_the_segment": "business"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["code-step-2-check-the-reads.py.txt"], BUSINESS, values, as_json))
    assert str(stop.value) == stopped(s.prepare, listing, offers, "business")

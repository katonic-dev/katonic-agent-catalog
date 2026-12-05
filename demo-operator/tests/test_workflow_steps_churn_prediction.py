"""The workflow of Churn Prediction: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, one
line asked for by its id is written by the same code as the whole segment and kept apart, a day with no list and a line
with nothing to write stop with two sentences, wrong answers are refused before anything is saved, a well-formed wrong
answer goes through and is named for what it is, and the text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

CP = "churn-prediction"
FORM = "Prepare the retention list for the %s segment, for line %s, for %s."
CONSUMER = FORM % ("consumer", "", "")
BUSINESS = FORM % ("business", "", "")
NO_SEGMENT = "Prepare the retention list."
ONE = FORM % ("consumer", "%s", "")
ONE_DATED = FORM % ("consumer", "LIN-1321", "28 Nov 2026")
NO_LIST = FORM % ("consumer", "", "27 Nov 2026")
ANSWERED = [CONSUMER, ONE_DATED] + [ONE % line for line in ("LIN-1326", "LIN-1324", "LIN-1329", "LIN-1323", "LIN-1328")]
LIST = ["LIN-1321", "LIN-1322", "LIN-1323", "LIN-1324", "LIN-1325", "LIN-1326", "LIN-1327", "LIN-1328", "LIN-1329"]
SAID = "She asked not to be sent offers."
ASKED_ABOUT = ["LIN-1321", "LIN-1322", "LIN-1325", "LIN-1326", "LIN-1327", "LIN-1329"]
SETTLE = "Proposal: settle the records that disagree before any contact"
DECIDE = "Proposal: decide on the offers proposed, line by line"
NO_FIT = "Proposal: decide what to do for the lines no approved offer fits"
VULNERABLE = "Proposal: decide with the operator's procedure for vulnerable customers whether any contact is made"
MARKER = ("The customer record of CUS-1118 says the customer is recorded as vulnerable, recorded on 31 Jul 2026 by the care team "
          "leader. The customer is recorded as vulnerable, so no offer is proposed. The retention team decides with the operator's "
          "procedure for vulnerable customers whether any contact is made.")
NOTHING = "Proposal: nothing to offer: each line is barred from marketing contact or its measure is not read as a sign"


def listing_of(client, asked):
    asked = json.loads(asked) if isinstance(asked, str) else asked
    params = {k: v for k, v in asked.items() if v}
    return client.get("/customer/leaving-signs", params=params, headers=H).json()


def offers_of(client):
    return client.get("/catalogue/retention-offers", headers=H).json()


def drafts(client, segment):
    return client.get("/customer/retention-lists", params={"segment": segment}, headers=H).json()["items"]


def line_drafts(client, line):
    return client.get("/customer/retention-lists", params={"line_id": line}, headers=H).json()["items"]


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
    judged = s.check_answer(listing, offers, answer if answer is not None else right_answer(question), asked)
    body = s.save_body(listing, offers, judged, asked)
    saved = client.post("/customer/retention-lists", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return listing, offers, question, judged, body, saved.json(), s.render_reply(listing, offers, judged, saved.json(), asked)


def the_test(sent):
    found = [t for t in agent_tests(CP) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def stop_of(client, message):
    s = step(CP)
    asked = s.find_segment(message)
    return stopped(s.prepare, listing_of(client, asked), offers_of(client), asked)


# ---------------------------------------------------------------- right answers
def test_cp_the_consumer_list_passes_the_checks_of_its_test(client):
    listing, offers, question, judged, body, saved, reply = cp_run(client, CONSUMER)
    assert failures(reply, the_test(CONSUMER)["checks"]) == [], reply
    kept = drafts(client, "consumer")
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert kept[0]["drafted_by"] == "Churn Prediction (workflow form)" and "Proposal: " + kept[0]["proposal"] == SETTLE
    assert [e["line_id"] for e in kept[0]["entries"]] == [i["line"]["id"] for i in listing["items"]] == LIST
    assert {e["line_id"] for e in kept[0]["entries"] if e["offer"] == "-"} == {"LIN-1323", "LIN-1324", "LIN-1325", "LIN-1328", "LIN-1329"}
    assert saved["lines_of_the_list_with_no_entry"] == [] and "9 of them have an entry in this draft" in saved["sentence"]
    assert drafts(client, "business") == [] and body["line_id"] == ""
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"customer": ["cu_lv_retention_lists"]}


@pytest.mark.parametrize("sent", ANSWERED[1:])
def test_cp_one_line_passes_the_checks_of_its_test_and_is_kept_apart(client, sent):
    s = step(CP)
    line = s.find_segment(sent)["line_id"]
    *_, body, saved, reply = cp_run(client, sent)
    assert failures(reply, the_test(sent)["checks"]) == [], reply
    kept = line_drafts(client, line)
    assert len(kept) == 1 and [e["line_id"] for e in kept[0]["entries"]] == [line] and body["line_id"] == line
    assert drafts(client, "consumer") == [], "the entry of one line is kept apart from the segment's list"


def test_cp_one_line_writes_the_entry_the_whole_list_writes(client):
    *_, whole, _, _ = cp_run(client, CONSUMER)
    for line in LIST:
        *_, body, _, _ = cp_run(client, ONE % line)
        assert body["entries"] == [e for e in whole["entries"] if e["line_id"] == line]


@pytest.mark.parametrize("sent, last", [(CONSUMER, SETTLE), (ONE_DATED, DECIDE), (ONE % "LIN-1325", NO_FIT),
                                        (ONE % "LIN-1324", NOTHING), (ONE % "LIN-1323", NOTHING), (ONE % "LIN-1329", SETTLE),
                                        (ONE % "LIN-1328", VULNERABLE)])
def test_cp_the_proposal_is_chosen_by_code_from_the_marks(client, sent, last):
    assert cp_run(client, sent)[-1].splitlines()[-1] == last


def test_cp_the_model_is_asked_only_about_lines_with_contact_allowed_and_a_sign_left(client):
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    question = s.prepare(listing_of(client, asked), offers_of(client), asked)
    assert [line["line"] for line in question["lines"]] == ASKED_ABOUT
    records = {line["line"]: [r["record"] for r in line["records"]] for line in question["lines"]}
    assert records["LIN-1329"] == ["CON-1369"] and records["LIN-1326"][0] == "ACC-1316 note 1"
    assert all("-" not in r["date"] for line in question["lines"] for r in line["records"])
    one = s.find_segment(ONE % "LIN-1323")
    assert s.prepare(listing_of(client, one), offers_of(client), one)["lines"] == []
    marked = s.find_segment(ONE % "LIN-1328")
    assert s.prepare(listing_of(client, marked), offers_of(client), marked)["lines"] == []
    assert "vulnerable" not in json.dumps(question) and "CUS-1118" not in json.dumps(question)


def test_cp_the_rows_follow_the_rules_of_the_instructions(client):
    *_, body, saved, reply = cp_run(client, CONSUMER)
    rows = {e["line_id"]: e for e in body["entries"]}
    assert [(k, rows[k]["offer"], rows[k]["mark"]) for k in rows] == [
        ("LIN-1321", "OFR-1", "offer proposed"), ("LIN-1322", "OFR-2", "offer proposed"), ("LIN-1323", "-", "no contact"),
        ("LIN-1324", "-", "not a sign"), ("LIN-1325", "-", "no offer fits"), ("LIN-1326", "OFR-3", "offer proposed"),
        ("LIN-1327", "OFR-5", "offer proposed"), ("LIN-1328", "-", "recorded as vulnerable"), ("LIN-1329", "-", "disagree")]
    assert rows["LIN-1326"]["offers_also_fitting"] == ["OFR-4"] and all(rows[k]["offers_also_fitting"] == [] for k in rows if k != "LIN-1326")
    assert "OFR-5 does not fit: it asks for a tenure of 24 months or more, and the tenure is 11 months." in rows["LIN-1321"]["reasons"]
    assert ("OFR-1 does not fit: it asks for an account with no unpaid balance, and the account has an unpaid balance of USD 40.00."
            in rows["LIN-1327"]["reasons"])
    assert rows["LIN-1324"]["reasons"].startswith("CH-1 Usage down: 72.5 against 40 percent or more. Average data usage fell")
    assert ('Note of 2 Sep 2026 by the care agent: "The customer reported the handset stolen on 2 Sep 2026. The line LIN-1324 was '
            'suspended at his request."') in rows["LIN-1324"]["reasons"]
    assert "does not fit" not in rows["LIN-1326"]["reasons"] and "OFR-" not in rows["LIN-1324"]["reasons"]
    assert "OFR-" not in rows["LIN-1323"]["reasons"] and "OFR-" not in rows["LIN-1329"]["reasons"]
    assert rows["LIN-1328"]["reasons"].endswith(MARKER) and "OFR-" not in rows["LIN-1328"]["reasons"]
    assert all("vulnerable" not in rows[k]["reasons"] for k in rows if k != "LIN-1328")
    assert all("|" not in e["reasons"] and "\n" not in e["reasons"] for e in body["entries"])
    assert body["segment"] == "consumer" and "Saved:" not in body["summary"] and len(body["summary"].splitlines()) == 4


def test_cp_a_second_run_saves_the_next_version_and_says_so(client):
    cp_run(client, CONSUMER)
    *_, saved, reply = cp_run(client, CONSUMER)
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply
    cp_run(client, ONE % "LIN-1326")
    *_, saved, reply = cp_run(client, ONE % "LIN-1326")
    assert saved["draft"]["version"] == 2 and "saved as version 2, kept apart" in reply


# ---------------------------------------------------------------- stops before any save
def test_cp_the_business_list_holds_no_line_and_stops_with_the_systems_sentence(client):
    said = stop_of(client, BUSINESS)
    assert said == ("The business list for 28 Nov 2026 holds no line. The system holds usage and service-quality records for no "
                    "line of a business account, so none was measured. No retention list was written and nothing was saved.")
    assert failures(said, the_test(BUSINESS)["checks"]) == []
    assert drafts(client, "business") == []


def test_cp_a_day_with_no_list_stops_with_two_sentences(client):
    said = stop_of(client, NO_LIST)
    assert said == ("The customer system works out the consumer list for the operator date, 28 Nov 2026, and holds no list for "
                    "27 Nov 2026. No retention list was written and nothing was saved.")
    assert failures(said, the_test(NO_LIST)["checks"]) == []
    assert "holds no list for 27 Nov 2026" in stop_of(client, FORM % ("consumer", "LIN-1321", "2026-11-27"))
    assert drafts(client, "consumer") == [] and line_drafts(client, "LIN-1321") == []


def test_cp_a_line_the_system_does_not_hold_or_does_not_measure_stops_with_two_sentences(client):
    said = stop_of(client, ONE % "LIN-1339")
    assert said == "The customer system holds no line with the id LIN-1339. Nothing else was read and nothing was saved."
    assert failures(said, the_test(ONE % "LIN-1339")["checks"]) == []
    said = stop_of(client, ONE % "LIN-1290")
    assert said == ("The customer system holds LIN-1290, and it keeps no usage record and no service-quality record for it, so its "
                    "leaving measures are not worked out. It is not on the consumer list. No retention entry was written and "
                    "nothing was saved.")
    assert failures(said, the_test(ONE % "LIN-1290")["checks"]) == []


def test_cp_a_message_with_no_segment_stops_before_any_read():
    said = stopped(step(CP).find_segment, NO_SEGMENT)
    assert said == "Please name the segment the retention list is for, consumer or business. Nothing was read or saved."
    assert failures(said, the_test(NO_SEGMENT)["checks"]) == []


@pytest.mark.parametrize("sent, asked", [
    (CONSUMER, {"segment": "consumer", "line_id": "", "day": ""}),
    (BUSINESS, {"segment": "business", "line_id": "", "day": ""}),
    ("prepare the retention list for BUSINESS customers", {"segment": "business", "line_id": "", "day": ""}),
    (ONE % "lin-1326", {"segment": "consumer", "line_id": "LIN-1326", "day": ""}),
    ("Prepare the retention entry for line LIN-1321.", {"segment": "", "line_id": "LIN-1321", "day": ""}),
    (ONE_DATED, {"segment": "consumer", "line_id": "LIN-1321", "day": "2026-11-28"}),
    (FORM % ("consumer", "", "2026-11-27"), {"segment": "consumer", "line_id": "", "day": "2026-11-27"}),
])
def test_cp_what_the_message_asks_for_is_found(sent, asked):
    assert step(CP).find_segment(sent) == asked


def test_cp_two_lines_both_segments_a_bad_day_or_another_request_stop_first():
    s = step(CP)
    assert "names LIN-1321 and LIN-1322" in stopped(s.find_segment, FORM % ("consumer", "LIN-1321 LIN-1322", ""))
    assert "names both" in stopped(s.find_segment, "Prepare the retention list for the consumer and business segments.")
    assert "could not be read as a date" in stopped(s.find_segment, FORM % ("consumer", "", "next Tuesday"))
    said = stopped(s.find_segment, "Offer the customer of LIN-1321 40 percent off for 12 months.")
    assert said.startswith("The message does not ask for the retention list.") and said.endswith("Nothing was read or saved.")


def test_cp_the_published_form_starts_the_run_as_the_message_does():
    s = step(CP)
    assert s.find_segment(json.dumps({"preset": None, "segment": "consumer", "line_id": "", "day": "", "sources": []})) \
        == s.find_segment(CONSUMER)
    assert s.find_segment(json.dumps({"segment": "consumer", "line_id": "LIN-1321", "day": "28 Nov 2026"})) == s.find_segment(ONE_DATED)
    assert s.find_segment(json.dumps({"segment": "business"})) == s.find_segment(BUSINESS)
    assert s.form_words(CONSUMER) is None
    # The canvas puts the required first field beside the message.
    assert s.find_segment(CONSUMER + " consumer") == s.find_segment(CONSUMER)
    assert s.find_segment(ONE_DATED + " consumer") == s.find_segment(ONE_DATED)


# ---------------------------------------------------------------- wrong answers are refused
def spoilt(client, change):
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    answer = right_answer(s.prepare(listing_of(client, asked), offers_of(client), asked))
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
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    said = stopped(s.check_answer, listing, offers, spoilt(client, change), asked)
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client, "consumer") == []


def test_cp_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    assert "holds no list of lines" in stopped(s.check_answer, listing, offers, {"segment": "consumer"}, asked)
    with pytest.raises(ValueError):
        s.check_answer(listing, offers, "LIN-1329 asked not to be sent offers.", asked)


def test_cp_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that marks LIN-1329 as saying nothing against offers is well formed: it
    passes, the row proposes OFR-3, which fits on the facts alone, and no line is marked disagree. Code cannot tell it from
    the right one. The consumer test of tests.yaml catches it."""
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    answer = right_answer(s.prepare(listing, offers, asked))
    at(answer["lines"], "LIN-1329").update(mark="says nothing against offers", record="", quote="")
    judged = s.check_answer(listing, offers, answer, asked)
    body = s.save_body(listing, offers, judged, asked)
    assert [(e["offer"], e["mark"]) for e in body["entries"] if e["line_id"] == "LIN-1329"] == [("OFR-3", "offer proposed")]
    saved = client.post("/customer/retention-lists", json=body, headers=H).json()
    reply = s.render_reply(listing, offers, judged, saved, asked)
    assert failures(reply, the_test(CONSUMER)["checks"]) != []


def test_cp_an_answer_that_judges_the_line_of_a_marked_customer_stops(client):
    """The line of a customer recorded as vulnerable is not sent to the model. An answer that judges it, to bring an offer
    back, is refused before the save."""
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    answer = spoilt(client, lambda e: e.append({"line": "LIN-1328", "mark": "says nothing against offers"}))
    said = stopped(s.check_answer, listing, offers, answer, asked)
    assert "LIN-1328, which it was not asked about" in said and said.endswith("Nothing was saved."), said
    assert drafts(client, "consumer") == []


def test_cp_no_answer_adds_or_takes_away_the_marker(client):
    """Whatever the model says of the other lines, the row of LIN-1328 is the marker's row, and no other row is."""
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    answer = right_answer(s.prepare(listing, offers, asked))
    for entry in answer["lines"]:
        entry.update(vulnerable=True, mark=entry["mark"])
    at(answer["lines"], "LIN-1329").update(mark="says nothing against offers", record="", quote="")
    body = s.save_body(listing, offers, s.check_answer(listing, offers, answer, asked), asked)
    marks = {e["line_id"]: (e["offer"], e["mark"]) for e in body["entries"]}
    assert marks["LIN-1328"] == ("-", "recorded as vulnerable")
    assert [k for k, v in marks.items() if v[1] == "recorded as vulnerable"] == ["LIN-1328"]


def test_cp_the_save_refuses_a_draft_that_drops_or_adds_the_marker(client):
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    body = s.save_body(listing, offers, s.check_answer(listing, offers, right_answer(s.prepare(listing, offers, asked)), asked), asked)
    dropped = json.loads(json.dumps(body))
    at_line = next(e for e in dropped["entries"] if e["line_id"] == "LIN-1328")
    at_line.update(offer="OFR-6", mark="offer proposed")
    said = client.post("/customer/retention-lists", json=dropped, headers=H)
    assert said.status_code == 409 and "LIN-1328 (customer CUS-1118" in said.text and "Nothing was saved." in said.text
    added = json.loads(json.dumps(body))
    next(e for e in added["entries"] if e["line_id"] == "LIN-1325").update(mark="recorded as vulnerable")
    said = client.post("/customer/retention-lists", json=added, headers=H)
    assert said.status_code == 409 and "LIN-1325 (customer CUS-1115)" in said.text
    assert drafts(client, "consumer") == []


# ---------------------------------------------------------------- the reply matches the draft
def test_cp_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    listing, offers = listing_of(client, asked), offers_of(client)
    judged = s.check_answer(listing, offers, right_answer(s.prepare(listing, offers, asked)), asked)
    assert "did not say the retention list was saved" in stopped(s.render_reply, listing, offers, judged,
                                                                 {"applied": False, "detail": "Refused."}, asked)
    body = s.save_body(listing, offers, judged, asked)
    saved = client.post("/customer/retention-lists", json=body, headers=H).json()
    other = json.loads(json.dumps(saved))
    other["draft"]["entries"][2]["offer"] = "OFR-1"
    assert "is not the one that was checked" in stopped(s.render_reply, listing, offers, judged, other, asked)
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = "decide on the offers proposed, line by line"
    assert "is not the one that was checked" in stopped(s.render_reply, listing, offers, judged, other, asked)
    other = json.loads(json.dumps(saved))
    other["lines_of_the_list_with_no_entry"] = ["LIN-1329"]
    assert "does not match its list" in stopped(s.render_reply, listing, offers, judged, other, asked)


def test_cp_a_bad_read_stops_before_the_model(client):
    s = step(CP)
    asked = s.find_segment(CONSUMER)
    good, offers = listing_of(client, asked), offers_of(client)
    for change, fault in [
        (lambda x: x["items"].pop(), "gives 9 lines and lists 8"),
        (lambda x: (x["items"].append(dict(x["items"][0])), x.update(count=10)), "a line is listed twice"),
        (lambda x: x["items"][0]["added_by_the_operator"].update(measures_met=["CH-1"]), "the measures met on LIN-1321"),
        (lambda x: x["items"][0]["customer"].update(marketing_contact=False), "say different things on marketing contact"),
        (lambda x: x["items"][7]["customer"].pop("vulnerable"),
         "the customer record of LIN-1328 does not say whether the customer is recorded as vulnerable"),
        (lambda x: x["items"][3]["added_by_the_operator"]["measures"][0].update(sentence="Usage fell. CH-1 is met."),
         "does not name its two periods"),
        (lambda x: x.update(segment="business"), "The message names the consumer segment and the list read is of business"),
        (lambda x: x.update(asked_for="LIN-1321"), "The message asks for the whole segment and the list read is for LIN-1321"),
    ]:
        bad = json.loads(json.dumps(good))
        change(bad)
        assert fault in stopped(s.prepare, bad, offers, asked), fault
    dated = s.find_segment(NO_LIST)
    assert "The message asks for the list of 2026-11-27 and the list read is of 28 Nov 2026" in stopped(s.prepare, good, offers, dated)
    one = s.find_segment(ONE % "LIN-1321")
    assert "the read for LIN-1321 holds LIN-1321, LIN-1322" in stopped(
        s.prepare, dict(good, asked_for="LIN-1321", items=good["items"][:2], count=2), offers, one)
    for change, fault in [
        (lambda x: x["items"][0].pop("conditions"), "the conditions of OFR-1 do not hold"),
        (lambda x: x.update(rule_of_the_list="Where more than one offer fits, the retention team chooses."), "the rule of the list"),
        (lambda x: x.update(items=[]), "were not read"),
    ]:
        bad = json.loads(json.dumps(offers))
        change(bad)
        assert fault in stopped(s.prepare, good, bad, asked), fault


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True])
def test_cp_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(CP)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(CP)}
    assert sorted(files) == ["code-step-1-find-the-segment.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    for message in ANSWERED:
        found = run(pasted(files["code-step-1-find-the-segment.py.txt"], message, {}))
        assert json.loads(found) == s.find_segment(message)
        listing, offers = listing_of(client, found), offers_of(client)
        values = {"list_subscribers_with_leaving_signs": listing, "list_approved_retention_offers": offers, "find_the_segment": found}
        question = json.loads(run(pasted(files["code-step-2-check-the-reads.py.txt"], message, values, as_json)))
        assert question == s.prepare(listing, offers, found)
        values["read_the_notes"] = right_answer(question)
        body = json.loads(run(pasted(files["code-step-3-check-the-answer.py.txt"], message, values, as_json)))
        judged = s.check_answer(listing, offers, values["read_the_notes"], found)
        assert body == s.save_body(listing, offers, judged, found)
        saved = client.post("/customer/retention-lists", json=body, headers=H).json()
        values["save_retention_list"] = saved
        reply = run(pasted(files["code-step-4-write-the-reply.py.txt"], message, values, as_json))
        assert reply == s.render_reply(listing, offers, judged, saved, found)
        assert failures(reply, the_test(message)["checks"]) == []


@pytest.mark.parametrize("as_json", [False, True])
def test_cp_the_code_steps_stop_where_step_py_stops(client, as_json):
    s = step(CP)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(CP)}
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["code-step-1-find-the-segment.py.txt"], NO_SEGMENT, {}))
    assert str(stop.value) == stopped(s.find_segment, NO_SEGMENT)
    for message in (BUSINESS, NO_LIST, ONE % "LIN-1339", ONE % "LIN-1290"):
        found = json.dumps(s.find_segment(message))
        listing, offers = listing_of(client, found), offers_of(client)
        values = {"list_subscribers_with_leaving_signs": listing, "list_approved_retention_offers": offers, "find_the_segment": found}
        with pytest.raises(SystemExit) as stop:
            run(pasted(files["code-step-2-check-the-reads.py.txt"], message, values, as_json))
        assert str(stop.value) == stopped(s.prepare, listing, offers, found)

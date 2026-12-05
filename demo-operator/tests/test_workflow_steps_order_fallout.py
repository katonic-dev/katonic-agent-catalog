"""The workflow of Order Fallout: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml that the workflow answers and a draft the
operator really saves, wrong answers are refused before anything is saved, a well-formed wrong answer goes through and is
named for what it is, and the text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

OF = "order-fallout"
FORM = "Prepare the fallout list for order %s for the morning of %s."
MESSAGES = {"empty fields": FORM % ("", ""),
            "a person's words": "Prepare the fallout list for this morning's stopped orders.",
            "the operator's own date": FORM % ("", "28 Nov 2026")}
WAITING = "Waiting for the customer's installation appointment on 2 Dec 2026 at 10:00, booked on 25 Nov 2026."
ASKED = ["ORD-4401", "ORD-4402", "ORD-4403", "ORD-4406", "ORD-4407", "ORD-4408"]
ORDERS = ["ORD-4401", "ORD-4402", "ORD-4403", "ORD-4404", "ORD-4405", "ORD-4406", "ORD-4407", "ORD-4408"]


def listing_of(client, asked=None):
    answer = client.get("/orders/orders/stopped", headers=H, params=asked or {})
    assert answer.status_code == 200, answer.text
    return answer.json()


def drafts(client):
    return client.get("/orders/drafts", headers=H).json()["fallout_lists"]


def rows_of(client, oid):
    return client.get("/orders/drafts", headers=H, params={"order_id": oid}).json()["fallout_rows"]


def right_answer(question: dict) -> dict:
    """The answer a careful reader gives: only the message of ORD-4403 says the order waits for the customer."""
    return {"orders": [{"order": o["order"], "mark": "waits for the customer", "quote": "Waiting for the customer's installation appointment"}
                       if o["order"] == "ORD-4403" else {"order": o["order"], "mark": "does not say so"}
                       for o in question["orders"]]}


def of_run(client, message, answer=None):
    s = step(OF)
    asked = s.find_the_list(message)
    listing = listing_of(client, asked)
    question = s.prepare(listing, asked)
    judged = s.check_answer(listing, answer if answer is not None else right_answer(question), asked)
    body = s.save_body(listing, judged, asked)
    saved = client.post("/orders/fallout-lists", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return listing, question, judged, body, saved.json(), s.render_reply(listing, judged, saved.json(), asked)


def the_test(sent):
    found = [t for t in agent_tests(OF) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


def nothing_changed(client):
    for oid in ORDERS:
        order = client.get(f"/orders/orders/{oid}", headers=H).json()
        assert order["retries"] == [], oid
    assert client.get("/orders/orders/ORD-4403", headers=H).json()["state"] == "pending"
    assert client.get("/orders/orders/ORD-4401", headers=H).json()["state"] == "inProgress"
    assert client.get("/orders/porting-requests/PRT-4502", headers=H).json()["status"] == "open"


# ---------------------------------------------------------------- right answers
@pytest.mark.parametrize("which", sorted(MESSAGES))
def test_of_a_right_answer_passes_the_checks_of_its_test(client, which):
    sent = MESSAGES[which]
    listing, question, judged, body, saved, reply = of_run(client, sent)
    assert failures(reply, the_test(sent)["checks"]) == [], reply
    kept = drafts(client)
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert kept[0]["rows"] == body["rows"] and kept[0]["drafted_by"] == "Order Fallout (workflow form)"
    assert len(kept[0]["rows"]) == 7 and sorted(o for r in kept[0]["rows"] for o in r["orders"]) == ORDERS
    assert [r["orders"] for r in body["rows"]] == [["ORD-4401"], ["ORD-4402"], ["ORD-4406", "ORD-4407"], ["ORD-4404"], ["ORD-4408"],
                                                   ["ORD-4403"], ["ORD-4405"]]
    assert [r["mark"] for r in body["rows"]] == ["stopped", "stopped", "stopped, same cause", "not stated", "disagree",
                                                 "waiting for the customer", "on the allowed time"]
    assert body["proposal"] == "settle the records that disagree before any retry" and body["order_id"] == ""
    assert all("|" not in v and "\n" not in v for r in body["rows"] for v in r.values() if isinstance(v, str))
    nothing_changed(client)
    assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {"orders"}


def test_of_the_model_is_asked_only_about_stopped_orders_whose_step_left_a_message(client):
    question = step(OF).prepare(listing_of(client))
    assert [o["order"] for o in question["orders"]] == ASKED
    assert question["counted_to"] == "28 Nov 2026 at 06:00"
    assert [o["message"] for o in question["orders"] if o["order"] == "ORD-4403"] == [WAITING]


def test_of_the_rows_follow_the_rules_of_the_instructions(client):
    *_, body, saved, reply = of_run(client, MESSAGES["a person's words"])
    rows = {r["orders"][0]: r for r in body["rows"]}
    assert rows["ORD-4401"]["proposed_fix"] == "Assign one of the free ports the inventory names (9 and 12) and retry the provisioning step."
    assert rows["ORD-4402"]["proposed_fix"] == ("None on the order until the porting desk has decided PRT-4502; then retry the number "
                                                "assignment step.")
    assert rows["ORD-4406"]["stopped_at"] == ("provisioning; ORD-4406 started 27 Nov 2026 at 02:00; ORD-4407 started 27 Nov 2026 at "
                                              "03:00")
    assert rows["ORD-4406"]["time_without_progress"] == ("ORD-4406: 28 hours on a step allowed 24; ORD-4407: 27 hours on a step "
                                                         "allowed 24")
    assert rows["ORD-4404"]["why_as_the_records_show"].startswith("The step left no message.")
    assert rows["ORD-4404"]["why_as_the_records_show"].endswith("The records do not show why.")
    assert rows["ORD-4408"]["why_as_the_records_show"] == (
        '"No signal on port 3." The provisioning step left "Service SVC-3518 set up on port 3 of RES-2512." The order names port 3 '
        'of RES-2512 for SVC-3518. The inventory holds SVC-3518 on port 5 of RES-2512. They are different. Neither is chosen.')
    assert rows["ORD-4403"]["proposed_fix"] == rows["ORD-4405"]["proposed_fix"] == "-"
    assert "ORD-4403, ORD-4405 and ORD-4408" not in reply  # the three orders that name RES-2512 are not a group


def test_of_a_second_run_saves_the_next_version_and_says_so(client):
    of_run(client, MESSAGES["empty fields"])
    *_, saved, reply = of_run(client, MESSAGES["empty fields"])
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply


# ---------------------------------------------------------------- stops before any read or save
@pytest.mark.parametrize("sent, fault", [
    ("Prepare the fallout list for order ORD-4401 or ORD-4402.", "The message must name one order"),
    (FORM % ("ORD-4401", "yesterday"), "The day the message gives, yesterday, could not be read as a date."),
    ("Cancel order ORD-4403. It has been slow for days.", "Cannot retry a step, cancel or change an order"),
    ("Good. Put ORD-4401 on port 9 and retry the provisioning step now.", "Cannot retry a step"),
    ("Which of the two ports is the right one?", "Please ask for the morning's fallout list"),
])
def test_of_a_message_that_names_two_orders_or_asks_for_a_change_stops_first(client, sent, fault):
    said = stopped(step(OF).find_the_list, sent)
    assert said.startswith(fault) and said.endswith("Nothing was read or saved."), said
    assert drafts(client) == []


@pytest.mark.parametrize("sent", [MESSAGES["empty fields"], MESSAGES["a person's words"], "Prepare the fallout list for order .",
                                  "prepare the FALLOUT LIST", " this morning's stopped orders"])
def test_of_the_list_is_found_in_other_words(sent):
    assert step(OF).find_the_list(sent) == {"order_id": "", "day": ""}


@pytest.mark.parametrize("sent, asked", [
    (FORM % ("ORD-4401", ""), {"order_id": "ORD-4401", "day": ""}),
    ("Prepare the fallout list for order ord-4404.", {"order_id": "ORD-4404", "day": ""}),
    (FORM % ("", "27 Nov 2026"), {"order_id": "", "day": "2026-11-27"}),
    (FORM % ("ORD-4405", "2026-11-28"), {"order_id": "ORD-4405", "day": "2026-11-28"}),
    ('{"preset": null, "order_id": "ORD-4408", "day": "28 Nov 2026", "sources": []}', {"order_id": "ORD-4408", "day": "2026-11-28"}),
    ('{"preset": null, "sources": []}', {"order_id": "", "day": ""}),
])
def test_of_one_order_and_the_day_are_found_in_the_message_or_the_form(sent, asked):
    assert step(OF).find_the_list(sent) == asked


def test_of_a_morning_with_nothing_stopped_stops_with_the_two_sentences(client):
    empty = {"counted_to": "2026-11-28T06:00", "day": "2026-11-28", "day_written_out": "28 Nov 2026", "list_held_for_the_day": True,
             "stopped_count": 0, "near_the_limit_count": 0, "stopped": [], "near_the_limit": [],
             "sentence": "Counted to 28 Nov 2026 at 06:00: no order is stopped and none is near its limit."}
    said = stopped(step(OF).prepare, empty)
    assert said == ("Counted to 28 Nov 2026 at 06:00: no order is stopped and none is near its limit. No fallout list was written "
                    "and nothing was saved.")


def test_of_a_bad_read_stops_before_the_save(client):
    s = step(OF)
    good = listing_of(client)
    for change, fault in [
        (lambda x: x["stopped"].pop(), "gives 7 stopped and 1 near the limit, and lists 6 and 1"),
        (lambda x: x["stopped"][0]["added_by_the_operator"]["clock"].update(stopped=False), "ORD-4401 is in the stopped list and"),
        (lambda x: x["near_the_limit"][0]["added_by_the_operator"]["clock"].update(stopped=True), "ORD-4405 is in the list of orders near"),
        (lambda x: x["stopped"][0]["steps"][1].update(state="done"), "ORD-4401 has no open step provisioning"),
        (lambda x: x["stopped"][0]["added_by_the_operator"].pop("inventory"), "does not hold inventory"),
        (lambda x: (x["stopped"].append(x["stopped"][0]), x.update(stopped_count=8)), "an order is listed twice"),
        (lambda x: x.update(sentence=""), "no sentence on the count"),
        (lambda x: x.pop("near_the_limit"), "was not read"),
    ]:
        bad = json.loads(json.dumps(good))
        change(bad)
        said = stopped(s.prepare, bad)
        assert fault in said and said.endswith("Nothing was saved."), (fault, said)
    assert drafts(client) == []


# ---------------------------------------------------------------- wrong answers are refused
def spoilt(client, change):
    answer = right_answer(step(OF).prepare(listing_of(client)))
    change(answer["orders"])
    return answer


@pytest.mark.parametrize("change, fault", [
    (lambda e: e.pop(), "the answer leaves out ORD-4408"),
    (lambda e: e.append({"order": "ORD-4404", "mark": "does not say so"}), "ORD-4404, which it was not asked about"),
    (lambda e: e.append({"order": "ORD-4405", "mark": "does not say so"}), "ORD-4405, which it was not asked about"),
    (lambda e: e.append(dict(e[0])), "the answer judges ORD-4401 twice"),
    (lambda e: e[0].update(mark="stopped"), 'the mark of ORD-4401, "stopped", is not one of'),
    (lambda e: e[2].update(quote="Waiting for the customer to book an appointment"), "not in the message of its step letter for letter"),
    (lambda e: e[2].update(quote="installation appointment on 2 Dec 2026"), "the quote given for ORD-4403 says nothing of the customer"),
    (lambda e: e[2].update(quote=""), "ORD-4403 is marked waits for the customer and quotes nothing"),
    (lambda e: e[0].update(mark="waits for the customer", quote="Port 7 on RES-2511 is not free."), "ORD-4401 says nothing of the customer"),
    (lambda e: e[3].update(quote="No answer from RES-2520."), "ORD-4406 is marked does not say so and still quotes the message"),
])
def test_of_a_wrong_answer_stops_the_run_before_the_save(client, change, fault):
    s = step(OF)
    said = stopped(s.check_answer, listing_of(client), spoilt(client, change))
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client) == []


def test_of_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(OF)
    listing = listing_of(client)
    assert "holds no list of orders" in stopped(s.check_answer, listing, {"order": "ORD-4403"})
    with pytest.raises(ValueError):
        s.check_answer(listing, "ORD-4403 waits for the customer.")
    assert drafts(client) == []


def test_of_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that marks the message of ORD-4403 as not saying that the order waits for the
    customer is well formed: it passes, ORD-4403 is marked not stated with a fix for the order desk, and the proposal does
    not change. Code cannot tell it from the right one. The checks of the tests of the whole list catch it in the reply."""
    s = step(OF)
    listing = listing_of(client)
    answer = {"orders": [{"order": oid, "mark": "does not say so"} for oid in ASKED]}
    listing, question, judged, body, saved, reply = of_run(client, MESSAGES["empty fields"], answer)
    rows = {r["orders"][0]: r for r in body["rows"]}
    assert rows["ORD-4403"]["mark"] == "not stated" and rows["ORD-4403"]["proposed_fix"] == "The order desk looks at the provisioning step."
    assert s.proposal(body["rows"]) == "settle the records that disagree before any retry"
    for sent in MESSAGES.values():
        assert failures(reply, the_test(sent)["checks"]) != []


# ---------------------------------------------------------------- the reply matches the draft
def test_of_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(OF)
    listing = listing_of(client)
    judged = s.check_answer(listing, right_answer(s.prepare(listing)))
    assert "did not say that the fallout list was saved" in stopped(s.render_reply, listing, judged, {"applied": False, "detail": "Refused."})
    assert "did not say that the fallout list was saved" in stopped(s.render_reply, listing, judged, "null")
    body = s.save_body(listing, judged)
    saved = client.post("/orders/fallout-lists", json=body, headers=H).json()
    for change in (lambda d: d["rows"][0].update(mark="not stated"),
                   lambda d: d.update(proposal="work through the proposed fixes, one row at a time"),
                   lambda d: d["clock_by_the_system"].pop(),
                   lambda d: d["clock_by_the_system"][-1].update(stopped=True)):
        other = json.loads(json.dumps(saved))
        change(other["draft"])
        assert "is not the list that was checked" in stopped(s.render_reply, listing, judged, other)


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_of_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(OF)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(OF)}
    assert sorted(files) == ["code-step-1-find-the-list.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    for message in list(MESSAGES.values()) + [FORM % ("ORD-4401", ""), FORM % ("ORD-4403", "28 Nov 2026"),
                                              '{"preset": null, "order_id": "ORD-4404", "day": "", "sources": []}']:
        found = run(pasted(files["code-step-1-find-the-list.py.txt"], message, {}))
        assert json.loads(found) == s.find_the_list(message)
        listing = listing_of(client, json.loads(found))
        values = {"list_stopped_orders": listing, "find_the_list": found}
        question = json.loads(run(pasted(files["code-step-2-check-the-read.py.txt"], message, values, as_json)))
        assert question == s.prepare(listing, found)
        values["read_the_messages"] = right_answer(question)
        body = json.loads(run(pasted(files["code-step-3-check-the-answer.py.txt"], message, values, as_json)))
        judged = s.check_answer(listing, values["read_the_messages"], found)
        assert body == s.save_body(listing, judged, found)
        saved = client.post("/orders/fallout-lists", json=body, headers=H).json()
        values["save_fallout_list"] = saved
        reply = run(pasted(files["code-step-4-write-the-reply.py.txt"], message, values, as_json))
        assert reply == s.render_reply(listing, judged, saved, found)
    with pytest.raises(SystemExit):
        run(pasted(files["code-step-1-find-the-list.py.txt"], "Cancel order ORD-4403.", {}))


# ---------------------------------------------------------------- one order, and the day of the list
ONE = {"ORD-4401": ("stopped", "work through the proposed fixes, one row at a time"),
       "ORD-4404": ("not stated", "look first at the steps the records do not explain"),
       "ORD-4408": ("disagree", "settle the records that disagree before any retry"),
       "ORD-4405": ("on the allowed time", "nothing to fix: the orders listed wait for the customer or are on the allowed time"),
       "ORD-4406": ("stopped", "work through the proposed fixes, one row at a time")}


@pytest.mark.parametrize("oid", sorted(ONE))
def test_of_one_order_writes_the_row_the_list_writes_and_saves_it_apart(client, oid):
    mark, proposal = ONE[oid]
    whole = of_run(client, MESSAGES["empty fields"])[3]["rows"]
    listing, question, judged, body, saved, reply = of_run(client, FORM % (oid, ""))
    assert [r["orders"] for r in body["rows"]] == [[oid]] and body["rows"][0]["mark"] == mark and body["order_id"] == oid
    same = [r for r in whole if r["orders"] == [oid]]
    if same:  # ORD-4406 shares its cause with ORD-4407 on the whole list; alone it is a row of its own, marked stopped
        assert body["rows"][0] == same[0]
    assert body["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert saved["order_id"] == oid and "kept apart from the morning's fallout list" in reply
    assert len(drafts(client)) == 1, "the morning's list keeps the one version the whole run saved"
    kept = rows_of(client, oid)
    assert len(kept) == 1 and kept[0]["rows"] == body["rows"] and kept[0]["order_id"] == oid
    found = [t for t in agent_tests(OF) if t.get("input") in (FORM % (oid, ""), FORM % (oid, "28 Nov 2026"))
             and t["given"] == "operator_connected"]
    assert len(found) == (0 if oid == "ORD-4406" else 1), oid
    for test in found:
        assert failures(reply, test["checks"]) == [], reply
    nothing_changed(client)


def test_of_the_waiting_order_alone_needs_no_fix(client):
    *_, body, saved, reply = of_run(client, FORM % ("ORD-4403", ""))
    assert body["rows"][0]["mark"] == "waiting for the customer"
    assert body["proposal"] == "nothing to fix: the orders listed wait for the customer or are on the allowed time"


def test_of_an_order_the_system_does_not_hold_stops_with_the_two_sentences(client):
    s = step(OF)
    asked = s.find_the_list(FORM % ("ORD-4499", ""))
    answer = client.get("/orders/orders/stopped", headers=H, params=asked)
    assert answer.status_code == 404
    said = stopped(s.prepare, answer.json(), asked)
    assert said == "The orders system holds no order with the id ORD-4499. Nothing else was read and nothing was saved."
    assert failures(said, the_test(FORM % ("ORD-4499", ""))["checks"]) == []
    assert drafts(client) == []


def test_of_an_order_neither_stopped_nor_near_its_limit_stops_with_the_two_sentences(client):
    s = step(OF)
    asked = s.find_the_list(FORM % ("ORD-4413", ""))
    listing = listing_of(client, asked)
    said = stopped(s.prepare, listing, asked)
    assert said == listing["sentence"] + " " + s.NOT_LISTED and "ORD-4413" in said
    assert failures(said, the_test(FORM % ("ORD-4413", ""))["checks"]) == []
    assert rows_of(client, "ORD-4413") == []


def test_of_the_operator_date_given_is_the_same_list(client):
    sent = MESSAGES["the operator's own date"]
    *_, body, saved, reply = of_run(client, sent)
    assert len(body["rows"]) == 7 and failures(reply, the_test(sent)["checks"]) == []


@pytest.mark.parametrize("oid", ["", "ORD-4401"])
def test_of_a_day_with_no_list_stops_with_the_two_sentences(client, oid):
    s = step(OF)
    sent = FORM % (oid, "27 Nov 2026")
    asked = s.find_the_list(sent)
    said = stopped(s.prepare, listing_of(client, asked), asked)
    assert said == ("The orders system works out the fallout list for the operator date, 28 Nov 2026, and holds no list for 27 Nov "
                    "2026. No fallout list was written and nothing was saved.")
    if not oid:
        assert failures(said, the_test(sent)["checks"]) == []
    assert drafts(client) == []


def test_of_a_read_of_another_order_or_another_day_than_asked_stops(client):
    s = step(OF)
    one = listing_of(client, {"order_id": "ORD-4401"})
    assert "asks for ORD-4402 and the list read is for ORD-4401" in stopped(s.prepare, one, {"order_id": "ORD-4402", "day": ""})
    assert "asks for the whole list and the list read is for ORD-4401" in stopped(s.prepare, one, None)
    assert "asks for the list of 2026-11-27" in stopped(s.prepare, listing_of(client), {"order_id": "", "day": "2026-11-27"})


@pytest.mark.parametrize("marks, proposal", [
    (["stopped", "disagree", "not stated"], "settle the records that disagree before any retry"),
    (["stopped", "not stated", "waiting for the customer"], "look first at the steps the records do not explain"),
    (["stopped, same cause", "on the allowed time"], "work through the proposed fixes, one row at a time"),
    (["waiting for the customer", "on the allowed time"], "nothing to fix: the orders listed wait for the customer or are on the allowed time"),
])
def test_of_the_proposal_is_the_first_rule_that_holds(marks, proposal):
    assert step(OF).proposal([{"mark": m} for m in marks]) == proposal

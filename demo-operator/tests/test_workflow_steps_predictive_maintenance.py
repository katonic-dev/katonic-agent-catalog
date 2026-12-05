"""The workflow of Predictive Maintenance: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, a well-formed wrong answer goes through and is named for what it is, and the
text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

PM = "predictive-maintenance"
MESSAGES = {"all regions": "Prepare the maintenance proposal for all regions.",
            "Marlow Reach": "Prepare the maintenance proposal for Marlow Reach.",
            "Port Ilvane": "Prepare the maintenance proposal for Port Ilvane.",
            "Tallowby": "Prepare the maintenance proposal for Tallowby."}
NOTE = "The battery string of the power unit was replaced on 4 Nov 2026 with a new string of the same kind."
PROPOSALS = {"all regions": "settle the records that disagree before raising any work order", "Marlow Reach": "settle the records that disagree before raising any work order",
             "Port Ilvane": "decide on a work order for the equipment with fault signs", "Tallowby": "decide on a work order for the equipment with fault signs"}
DATED = "Prepare the maintenance proposal for Tallowby for 28 Nov 2026."
OTHER_DAY = "Prepare the maintenance proposal for all regions for 27 Nov 2026."
RIGHT = {"RES-2702": {"mark": "disagree", "quote": NOTE, "readings_before": "4 Nov 2026"},
         "RES-2703": {"mark": "explained by the records", "change_id": "CHG-9701"}}


def listing_of(client, region, day=""):
    return client.get("/performance/equipment", params={"region": region, "day": day}, headers=H).json()


def drafts(client, region):
    return client.get("/performance/maintenance-proposals", params={"region": region}, headers=H).json()["items"]


def right_answer(question: dict) -> dict:
    """The answer a careful reader gives: the note on the power unit contradicts its age record, and the planned work at the
    radio site covers the days its temperature rose."""
    return {"region": question["region"], "equipment": [{"equipment": e["equipment"], **RIGHT[e["equipment"]]}
                                                         for e in question["equipment"]]}


def pm_run(client, message, answer=None):
    s = step(PM)
    asked = json.dumps(s.find_the_list(message))      # step 2 hands on the arguments of the read as JSON text
    listing = listing_of(client, **json.loads(asked))
    question = s.prepare(listing, asked)
    judged = s.check_answer(listing, answer if answer is not None else right_answer(question))
    body = s.save_body(listing, judged)
    saved = client.post("/performance/maintenance-proposals", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return listing, question, judged, body, saved.json(), s.render_reply(listing, judged, saved.json())


def the_test(sent):
    found = [t for t in agent_tests(PM) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args):
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- right answers
@pytest.mark.parametrize("region", sorted(MESSAGES))
def test_pm_a_right_answer_passes_the_checks_of_its_test(client, region):
    listing, question, judged, body, saved, reply = pm_run(client, MESSAGES[region])
    assert failures(reply, the_test(MESSAGES[region])["checks"]) == [], reply
    kept = drafts(client, region)
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert [(f["equipment"], f["mark"]) for f in kept[0]["findings"]] == [(f["equipment"], f["mark"]) for f in body["findings"]]
    assert kept[0]["added_by_the_operator"]["sentence"].startswith("Every finding names equipment of the list")
    assert [f["equipment"] for f in body["findings"]] == [i["resource_id"] for i in listing["items"]]
    assert body["proposal"] == kept[0]["proposal"] == PROPOSALS[region] and reply.endswith("Proposal: " + PROPOSALS[region])
    assert client.get("/performance/equipment/RES-2701/work-orders", headers=H).status_code in (404, 405)
    assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {"performance"}


def test_pm_the_model_is_asked_only_about_equipment_with_a_note_or_planned_work(client):
    s = step(PM)
    asked = {r: [e["equipment"] for e in s.prepare(listing_of(client, r), r)["equipment"]] for r in MESSAGES}
    assert asked == {"all regions": ["RES-2702", "RES-2703"], "Marlow Reach": ["RES-2702"], "Port Ilvane": ["RES-2703"], "Tallowby": []}
    q = s.prepare(listing_of(client, "all regions"), "all regions")["equipment"]
    assert q[0]["site_notes"][0]["date"] == "5 Nov 2026" and q[1]["planned_work"][0]["change_id"] == "CHG-9701"


def test_pm_the_rows_follow_the_rules_of_the_instructions(client):
    *_, body, saved, reply = pm_run(client, MESSAGES["all regions"])
    rows = {f["equipment"]: f for f in body["findings"]}
    assert rows["RES-2701"]["proposed"].startswith("An inspection of RES-2701, link FL-2, with the readings and the past faults "
                                                   "FLT-01, FLT-02, FLT-03.")
    assert rows["RES-2702"]["proposed"] == (
        "Nothing proposed until the record is corrected. The asset record gives the battery string as fitted on 28 Sep 2021. The "
        "battery age is counted in whole months from that date. The site note of 5 Nov 2026, by the power engineer, reads \""
        + NOTE + "\" The readings before 4 Nov 2026 do not describe the equipment now in place. A person corrects the record.")
    assert rows["RES-2703"]["proposed"].startswith("Nothing proposed. Planned work at the site: CHG-9701,")
    assert rows["RES-2704"]["proposed"] == "Nothing proposed. The fault history holds too few faults of the model to tell."
    assert rows["RES-2706"]["proposed"] == "Nothing proposed. The comparison cannot be told, and nothing is estimated."
    assert body["region"] == "" and body["proposal"] == "settle the records that disagree before raising any work order"
    assert all("|" not in v and "\n" not in v for f in body["findings"] for v in f.values())


def test_pm_a_second_run_saves_the_next_version_and_says_so(client):
    pm_run(client, MESSAGES["Tallowby"])
    *_, saved, reply = pm_run(client, MESSAGES["Tallowby"])
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply


# ---------------------------------------------------------------- the day of the list and the proposal
def test_pm_the_operator_date_written_out_gives_the_list_of_that_day(client):
    s = step(PM)
    assert s.find_the_list(DATED) == {"region": "Tallowby", "day": "2026-11-28"}
    listing, question, judged, body, saved, reply = pm_run(client, DATED)
    assert listing["day"] == "2026-11-28" and listing["list_held_for_the_day"] is True
    assert failures(reply, the_test(DATED)["checks"]) == [], reply
    assert body["findings"] == pm_run(client, MESSAGES["Tallowby"])[3]["findings"]


def test_pm_another_day_stops_with_two_sentences_and_nothing_is_saved(client):
    s = step(PM)
    asked = s.find_the_list(OTHER_DAY)
    assert asked == {"region": "all regions", "day": "2026-11-27"}
    said = stopped(s.prepare, listing_of(client, **asked), json.dumps(asked))
    assert said == ("The performance system works out the equipment with fault signs for the operator date, 28 Nov 2026, and "
                    "holds no list for 27 Nov 2026. No maintenance proposal was written and nothing was saved.")
    assert failures(said, the_test(OTHER_DAY)["checks"]) == []
    assert drafts(client, "") == []


def test_pm_a_read_of_another_day_than_the_one_asked_for_stops(client):
    said = stopped(step(PM).prepare, listing_of(client, "Tallowby"), json.dumps({"region": "Tallowby", "day": "2026-11-27"}))
    assert "2026-11-27" in said and said.endswith("Nothing was saved.")


def test_pm_a_day_that_cannot_be_read_stops_before_any_read():
    said = stopped(step(PM).find_the_list, "Prepare the maintenance proposal for Tallowby for last week.")
    assert said == "The day the message gives, last week, could not be read as a date. Nothing was read or saved."


def test_pm_the_form_with_the_day_left_empty_is_the_operator_date():
    """The form's message with the day left empty, as the canvas gives it with the region after it."""
    s = step(PM)
    for sent, region in (("Prepare the maintenance proposal for Tallowby for .", "Tallowby"),
                         ("Prepare the maintenance proposal for Tallowby for . Tallowby", "Tallowby"),
                         ("Prepare the maintenance proposal for all regions for . all regions", "all regions"),
                         (json.dumps({"region": "Port Ilvane", "day": ""}) + " Port Ilvane", "Port Ilvane")):
        assert s.find_the_list(sent) == {"region": region, "day": ""}, sent
    assert s.find_the_list(json.dumps({"region": "Tallowby", "day": "27 Nov 2026"}))["day"] == "2026-11-27"


def test_pm_the_proposal_is_the_first_that_holds():
    s = step(PM)
    judged = lambda *marks: {"RES-%d" % n: {"mark": m} for n, m in enumerate(marks)}
    assert s.proposal(judged("fault signs", "disagree", "cannot be told")) == "settle the records that disagree before raising any work order"
    assert s.proposal(judged("cannot be told", "fault signs")) == "decide on a work order for the equipment with fault signs"
    assert s.proposal(judged("explained by the records", "cannot be told")) == "get the missing readings before judging that equipment"
    assert s.proposal(judged("explained by the records")) == s.proposal({}) == "nothing to act on: the signs are explained by the records"


# ---------------------------------------------------------------- stops before any read or save
def test_pm_a_region_the_system_does_not_hold_stops_with_the_three_sentences(client):
    s = step(PM)
    sent = "Prepare the maintenance proposal for Harrow Sound."
    asked = s.find_region(sent)
    said = stopped(s.prepare, listing_of(client, asked), asked)
    assert said == ("The performance system holds no region named Harrow Sound. The operator's regions are Port Ilvane, Marlow "
                    "Reach, Tallowby. Nothing was saved.")
    assert failures(said, the_test(sent)["checks"]) == []
    assert drafts(client, "") == []


def test_pm_a_message_with_no_region_stops_before_any_read():
    sent = "Prepare the maintenance proposal."
    said = stopped(step(PM).find_region, sent)
    assert said == "Please name the region the maintenance proposal is for, or all regions. Nothing was read or saved."
    assert failures(said, the_test(sent)["checks"]) == []


@pytest.mark.parametrize("sent, region", [("Prepare the maintenance proposal for the Tallowby region.", "Tallowby"),
                                          ("prepare the maintenance proposal for ALL REGIONS", "all regions")])
def test_pm_a_region_written_in_other_words_is_found(sent, region):
    assert step(PM).find_region(sent) == region


def test_pm_two_regions_or_a_piece_of_equipment_in_the_message_stop_first():
    s = step(PM)
    assert "it names Port Ilvane and Tallowby" in stopped(s.find_region, "Prepare the maintenance proposal for Port Ilvane and Tallowby.")
    assert "RES-2701" in stopped(s.find_region, "Prepare the maintenance proposal for RES-2701.")


# ---------------------------------------------------------------- wrong answers are refused
def spoilt(change):
    answer = {"region": "all regions", "equipment": [{"equipment": k, **v} for k, v in RIGHT.items()]}
    change(answer["equipment"])
    return answer


@pytest.mark.parametrize("change, fault", [
    (lambda e: e.pop(), "the answer leaves out RES-2703"),
    (lambda e: e.append({"equipment": "RES-2701", "mark": "fault signs"}), "RES-2701, which it was not asked about"),
    (lambda e: e.append(dict(e[0])), "the answer judges RES-2702 twice"),
    (lambda e: e[0].update(mark="worth a look"), 'the mark of RES-2702, "worth a look", is not one of'),
    (lambda e: e[0].update(quote="The battery string was replaced on 4 Nov 2026."), "not in its site notes letter for letter"),
    (lambda e: e[0].update(readings_before="3 Nov 2026"), "gives no date the quote holds"),
    (lambda e: e[0].update(quote=""), "RES-2702 is marked disagree and quotes no site note"),
    (lambda e: e[1].update(change_id="CHG-9022"), "CHG-9022 is not planned work at the site of RES-2703"),
    (lambda e: e[1].update(change_id=""), "names no planned work and quotes no note"),
    (lambda e: e[1].update(mark="fault signs"), "RES-2703 is marked fault signs and still quotes a record"),
])
def test_pm_a_wrong_answer_stops_the_run_before_the_save(client, change, fault):
    s = step(PM)
    listing = listing_of(client, "all regions")
    said = stopped(s.check_answer, listing, spoilt(change))
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client, "") == []


def test_pm_an_answer_that_is_not_json_or_has_no_list_stops(client):
    s = step(PM)
    listing = listing_of(client, "all regions")
    assert "holds no list of equipment" in stopped(s.check_answer, listing, {"region": "all regions"})
    with pytest.raises(ValueError):
        s.check_answer(listing, "The power unit was replaced.")


def test_pm_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that marks the radio unit fault signs, with no quote and no change, is well
    formed: it passes, RES-2703 gets an inspection, and the proposal stays the one for Port Ilvane. An answer that reads
    the note on the power unit as explaining the reading, quoting the note, is well formed too: RES-2702 is then marked
    explained by the records, and the proposal for all regions no longer asks to settle the records first. Code cannot
    tell either reading from the right one. The test of tests.yaml catches the first in its does_not_say."""
    s = step(PM)
    listing = listing_of(client, "Port Ilvane")
    judged = s.check_answer(listing, {"region": "Port Ilvane", "equipment": [{"equipment": "RES-2703", "mark": "fault signs"}]})
    body = s.save_body(listing, judged)
    assert body["findings"][1]["mark"] == "fault signs" and body["findings"][1]["proposed"].startswith("An inspection of RES-2703")
    saved = client.post("/performance/maintenance-proposals", json=body, headers=H).json()
    reply = s.render_reply(listing, judged, saved)
    assert failures(reply, the_test(MESSAGES["Port Ilvane"])["checks"]) != []
    listing = listing_of(client, "all regions")
    judged = s.check_answer(listing, {"region": "all regions", "equipment": [
        {"equipment": "RES-2702", "mark": "explained by the records", "quote": NOTE},
        {"equipment": "RES-2703", "mark": "explained by the records", "change_id": "CHG-9701"}]})
    assert judged["RES-2702"]["mark"] == "explained by the records" and s.proposal(judged) == "decide on a work order for the equipment with fault signs"


# ---------------------------------------------------------------- the reply matches the draft
def test_pm_no_reply_when_the_save_was_not_applied_or_is_not_the_body(client):
    s = step(PM)
    listing = listing_of(client, "all regions")
    judged = s.check_answer(listing, right_answer(s.prepare(listing, "all regions")))
    assert "did not say the maintenance proposal was saved" in stopped(s.render_reply, listing, judged,
                                                                       {"applied": False, "detail": "Refused."})
    body = s.save_body(listing, judged)
    saved = client.post("/performance/maintenance-proposals", json=body, headers=H).json()
    other = json.loads(json.dumps(saved))
    other["draft"]["findings"][0]["mark"] = "fault signs"
    assert "is not the one that was checked" in stopped(s.render_reply, listing, judged, other)


def test_pm_a_bad_read_stops_before_the_save(client):
    s = step(PM)
    good = listing_of(client, "all regions")
    for change, fault in [
        (lambda x: x["items"].pop(), "gives 6 pieces of equipment and lists 5"),
        (lambda x: x["items"][0].update(place=2), "not the system's order"),
        (lambda x: x["items"][0].update(standing_worked_out="worth a look"), "which the list does not give"),
        (lambda x: x["items"][0]["readings"][0]["comparison"].update(sentence=""), "no sentence on its trend or its comparison"),
        (lambda x: x.update(region="Tallowby"), "The message names all regions and the equipment read is of Tallowby"),
    ]:
        bad = json.loads(json.dumps(good))
        change(bad)
        assert fault in stopped(s.prepare, bad, "all regions"), fault


# ---------------------------------------------------------------- the code steps are step.py
@pytest.mark.parametrize("as_json", [False, True])
def test_pm_the_code_steps_give_what_step_py_gives(client, as_json):
    s = step(PM)
    files = {p.name: p.read_text(encoding="utf-8") for p in code_steps(PM)}
    assert sorted(files) == ["code-step-1-find-the-region.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    for region, message in MESSAGES.items():
        found = run(pasted(files["code-step-1-find-the-region.py.txt"], message, {}))
        assert json.loads(found) == s.find_the_list(message) == {"region": s.find_region(message), "day": ""}
        listing = listing_of(client, **json.loads(found))
        values = {"list_equipment_with_fault_signs": listing, "find_the_region": found}
        question = json.loads(run(pasted(files["code-step-2-check-the-read.py.txt"], message, values, as_json)))
        assert question == s.prepare(listing, found)
        values["read_the_notes"] = right_answer(question)
        body = json.loads(run(pasted(files["code-step-3-check-the-answer.py.txt"], message, values, as_json)))
        judged = s.check_answer(listing, values["read_the_notes"])
        assert body == s.save_body(listing, judged)
        saved = client.post("/performance/maintenance-proposals", json=body, headers=H).json()
        values["save_maintenance_proposal"] = saved
        reply = run(pasted(files["code-step-4-write-the-reply.py.txt"], message, values, as_json))
        assert reply == s.render_reply(listing, judged, saved)


def test_pm_the_published_form_starts_the_run_as_the_message_does():
    """A run started from the published form gives the form as JSON text. Its field holds the region alone, or all
    regions."""
    s = step(PM)
    for region, sent in MESSAGES.items():
        assert s.find_region(json.dumps({"region": region})) == s.find_region(sent)
    assert s.find_region(json.dumps({"region": "the Tallowby region"})) == "Tallowby"
    assert "Please name the region" in stopped(s.find_region, json.dumps({"region": ""}))
    assert s.form_words(MESSAGES["all regions"]) is None
    assert s.find_region("region: all regions") == s.find_region(MESSAGES["all regions"])
    assert s.find_region("region: Port Ilvane") == "Port Ilvane"
    assert s.find_region("region: Port Ilvane Port Ilvane") == "Port Ilvane"
    assert s.find_region(json.dumps({"region": "all regions"}) + " all regions") == s.find_region(MESSAGES["all regions"])

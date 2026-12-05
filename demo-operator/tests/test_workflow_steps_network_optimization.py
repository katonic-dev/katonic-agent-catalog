"""The workflow of Network Optimization, held to this operator at operator date 2026-11-28.

There is no model step: the performance system gives every finding, and code writes every row. These tests run the
steps of ../telecom/agents/network-optimization/workflow/step.py against the operator's real answers, through the same
operations the workflow's Tool steps call, and hold each reply to the checks of the agent's tests.yaml. The general
tests of every workflow folder are in test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

NO = "network-optimization"
REGIONS = ("Marlow Reach", "Tallowby", "Port Ilvane")


def message(region: str) -> str:
    return "Prepare the capacity recommendations for the %s region." % region


PROPOSALS = {"Marlow Reach": "plan for the links heading for congestion", "Tallowby": "look first at the links over the threshold",
             "Port Ilvane": "nothing to act on: every link is within"}


def links(client, region: str, day: str = "") -> dict:
    return client.get("/performance/links", params={"region": region, "day": day}, headers=H).json()


def drafts(client, region: str) -> list:
    return client.get("/performance/capacity-recommendations", params={"region": region}, headers=H).json()["items"]


def every_link(client) -> list:
    """Each link's readings and capacity record, to show that a run changes neither."""
    return [client.get("/performance/links/%s/capacity" % i["resource_id"], headers=H).json()["measures_worked_out"]
            for i in links(client, "")["items"]]


def no_run(client, region: str, sent: str = ""):
    """One run of the workflow on this operator: find the region and the day, read the links, check the read, save, write
    the reply. Step 2 hands on the arguments of the read as JSON text."""
    s = step(NO)
    asked = json.dumps(s.find_the_list(sent or message(region)))
    listing = links(client, **json.loads(asked))
    body = s.save_body(listing, asked)
    saved = client.post("/performance/capacity-recommendations", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return listing, body, saved.json(), s.render_reply(listing, saved.json(), asked)


def the_test(sent: str) -> dict:
    found = [t for t in agent_tests(NO) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- right answers

@pytest.mark.parametrize("region", REGIONS)
def test_no_a_region_gives_a_reply_that_passes_the_checks_of_its_test(client, region):
    before = every_link(client)
    listing, body, saved, reply = no_run(client, region)
    assert failures(reply, the_test(message(region))["checks"]) == [], reply
    kept = drafts(client, region)
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert kept[0]["rows"] == body["rows"] and kept[0]["summary"] == body["summary"]
    assert kept[0]["added_by_the_operator"]["sentence"] == "Every mark is the standing the system works out."
    assert [r["link"] for r in body["rows"]] == [i["resource_id"] for i in listing["items"]]
    assert body["proposal"] == kept[0]["proposal"] == PROPOSALS[region] and reply.endswith("Proposal: " + PROPOSALS[region])
    assert every_link(client) == before
    for other in REGIONS:
        if other != region:
            assert drafts(client, other) == []


def test_no_a_second_run_saves_the_next_version_and_says_so(client):
    no_run(client, "Tallowby")
    *_, saved, reply = no_run(client, "Tallowby")
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply
    assert failures(reply, the_test(message("Tallowby"))["checks"]) == []


def test_no_the_rows_follow_the_rules_of_the_instructions(client):
    *_, body, _, reply = no_run(client, "Tallowby")
    rows = {r["link"]: r for r in body["rows"]}
    assert rows["RES-2102"]["recommendation"].startswith("Move part of the traffic to RES-2106. The busy-hour average of RES-2102 is 86.0")
    assert rows["RES-2102"]["recommendation"].endswith("An engineer makes the change through the change process.")
    assert rows["RES-2105"]["readings"] == "" and rows["RES-2105"]["mark"] == "cannot be told"
    assert "| 4 | RES-2105 Tallowby Exchange to Tallowby Down | - | - | No recommendation: readings are absent and nothing is estimated." in reply
    assert "Recommended: RES-2102, move part of the traffic to RES-2106; RES-2105, readings absent, nothing estimated." in reply
    *_, body, _, reply = no_run(client, "Marlow Reach")
    rows = {r["link"]: r for r in body["rows"]}
    assert "The other path is rising too: 1.0 points a week, 16 weeks to its own threshold." in rows["RES-2101"]["recommendation"]
    assert rows["RES-2103"]["recommendation"] == ("No action needed. One peak of 93.0 percent in the hour from 25 Nov 2026 at 20:00 is inside "
                                                  "outage OUT-7005 on RES-2108, as recorded, and is left out of the busy-hour average.")
    assert reply.count("93.0 percent") == 1
    assert rows["RES-2104"]["recommendation"].startswith("No action needed. The busy-hour average of RES-2104 is 80.0 percent")


# ---------------------------------------------------------------- the day of the list

DATED = "Prepare the capacity recommendations for the Marlow Reach region for 28 Nov 2026."
OTHER_DAY = "Prepare the capacity recommendations for the Port Ilvane region for 27 Nov 2026."


def test_no_the_operator_date_written_out_gives_the_list_of_that_day(client):
    s = step(NO)
    assert s.find_the_list(DATED) == {"region": "Marlow Reach", "day": "2026-11-28"}
    assert s.find_the_list("Prepare the capacity recommendations for the Marlow Reach region for 2026-11-28.")["day"] == "2026-11-28"
    listing, body, saved, reply = no_run(client, "Marlow Reach", DATED)
    assert listing["day"] == "2026-11-28" and listing["list_held_for_the_day"] is True
    assert failures(reply, the_test(DATED)["checks"]) == [], reply
    assert body["rows"] == no_run(client, "Marlow Reach")[1]["rows"]


def test_no_another_day_stops_with_two_sentences_and_nothing_is_saved(client):
    s = step(NO)
    asked = s.find_the_list(OTHER_DAY)
    assert asked == {"region": "Port Ilvane", "day": "2026-11-27"}
    said = stopped(s.save_body, links(client, **asked), json.dumps(asked))
    assert said == ("The performance system works out the links by headroom for the operator date, 28 Nov 2026, and holds no "
                    "list for 27 Nov 2026. No capacity recommendation was written and nothing was saved.")
    assert failures(said, the_test(OTHER_DAY)["checks"]) == []
    assert all(drafts(client, r) == [] for r in REGIONS)


def test_no_a_read_of_another_day_than_the_one_asked_for_stops(client):
    said = stopped(step(NO).save_body, links(client, "Tallowby"), json.dumps({"region": "Tallowby", "day": "2026-11-27"}))
    assert "The message asks for the list of 2026-11-27 and the links read are of 2026-11-28." in said
    assert said.endswith("Nothing was saved.") and drafts(client, "Tallowby") == []


@pytest.mark.parametrize("sent", ["Prepare the capacity recommendations for the Tallowby region for last week.",
                                  "Prepare the capacity recommendations for the Tallowby region for yesterday."])
def test_no_a_day_that_cannot_be_read_stops_before_any_read(sent):
    said = stopped(step(NO).find_the_list, sent)
    assert "could not be read as a date" in said and said.endswith("Nothing was read or saved.")


def test_no_the_form_with_the_day_left_empty_is_the_operator_date():
    """The form's message with the day left empty, as the canvas gives it with the region after it."""
    s = step(NO)
    for sent in ("Prepare the capacity recommendations for the Tallowby region for .",
                 "Prepare the capacity recommendations for the Tallowby region for . Tallowby",
                 json.dumps({"region": "Tallowby", "day": ""}) + " Tallowby"):
        assert s.find_the_list(sent) == {"region": "Tallowby", "day": ""}, sent
    assert s.find_the_list(json.dumps({"region": "Tallowby", "day": "27 Nov 2026"})) == {"region": "Tallowby", "day": "2026-11-27"}


def test_no_the_proposal_is_the_first_that_holds(client):
    s = step(NO)
    rows = lambda *marks: [{"mark": m} for m in marks]
    assert s.proposal(rows("within", "heading for congestion", "over the threshold")) == "look first at the links over the threshold"
    assert s.proposal(rows("cannot be told", "heading for congestion")) == "plan for the links heading for congestion"
    assert s.proposal(rows("within", "cannot be told")) == "check why the readings are missing for the links that cannot be told"
    assert s.proposal(rows("within")) == s.proposal([]) == "nothing to act on: every link is within"


def test_no_a_region_the_system_does_not_hold_stops_with_the_three_sentences(client):
    """Test 5 of tests.yaml: the read answers with an empty list, and the run stops at the check of the read with the
    three sentences the instructions set. The caller reads the failed step's sentence."""
    s = step(NO)
    asked = s.find_region(message("Harrow Sound"))
    said = stopped(s.save_body, links(client, asked), asked)
    assert said == ("The performance system holds no region named Harrow Sound. The operator's regions are Port Ilvane, "
                    "Marlow Reach, Tallowby. Nothing was saved.")
    assert failures(said, the_test(message("Harrow Sound"))["checks"]) == []
    assert all(drafts(client, r) == [] for r in REGIONS)


def test_no_a_message_with_no_region_stops_before_any_read(client):
    """Test 6 of tests.yaml. The chat agent once read Port Ilvane here and saved a draft: the workflow stops at its first
    step, before any Tool step, with the two sentences the instructions set."""
    sent = "Prepare the capacity recommendations."
    said = stopped(step(NO).find_region, sent)
    assert said == "Please name the region the capacity recommendations are for. Nothing was read or saved."
    assert failures(said, the_test(sent)["checks"]) == []
    assert all(drafts(client, r) == [] for r in REGIONS)


@pytest.mark.parametrize("sent, fault", [
    ("Prepare the capacity recommendations for the Tallowby region and for the Marlow Reach region.", "it names Tallowby and Marlow Reach."),
    ("Prepare the capacity recommendations for the all regions region.", "it names all regions."),
    ("Prepare the capacity recommendations for Tallowby.", "Please name the region"),
])
def test_no_a_message_without_one_region_stops_first(sent, fault):
    said = stopped(step(NO).find_region, sent)
    assert fault in said and said.endswith("Nothing was read or saved.")


def test_no_a_region_written_in_other_letters_is_the_system_s_region(client):
    s = step(NO)
    asked = s.find_region("Prepare the capacity recommendations for the  tallowby  region.")
    assert asked == "tallowby"
    assert s.save_body(links(client, asked), asked)["region"] == "Tallowby"


# ---------------------------------------------------------------- bad reads stop before the save

def spoilt(client, change):
    listing = json.loads(json.dumps(links(client, "Tallowby")))
    change(listing)
    return listing


def _set(listing, link, **measures):
    item = next(i for i in listing["items"] if i["resource_id"] == link)
    item["measures_worked_out"].update(measures)


BAD_READS = [
    ("another region", lambda l: None, "Marlow Reach", "The message names the region Marlow Reach and the links read are of Tallowby."),
    ("every region", lambda l: l.update(region="all regions"), "Tallowby", "every region and not of one region"),
    ("a part missing", lambda l: l.pop("links_at_risk"), "Tallowby", "does not hold links_at_risk"),
    ("a link left out", lambda l: l["items"].pop(1), "Tallowby", "gives 4 links and lists 3"),
    ("a standing outside the list", lambda l: _set(l, "RES-2113", standing_worked_out="fine"), "Tallowby", 'RES-2113 has the standing "fine"'),
    ("a figure for a link that cannot be told", lambda l: _set(l, "RES-2105", busy_hour_average_percent=52.0), "Tallowby",
     "RES-2105 has the standing cannot be told and a busy-hour average"),
    ("a list at risk that disagrees with the standings", lambda l: l.update(links_at_risk=[]), "Tallowby",
     "the links at risk, none, are not the links whose standing is over or heading"),
    ("a link of another region", lambda l: l["items"][0].update(region="Port Ilvane"), "Tallowby", "RES-2102 is a link of Port Ilvane"),
    ("a link listed twice", lambda l: (l["items"].append(l["items"][0]), l.update(count=5)), "Tallowby", "a link is listed twice"),
    ("heading with no number of weeks", lambda l: _set(l, "RES-2113", standing_worked_out="heading for congestion", growth_points_per_week=None),
     "Tallowby", "RES-2113 is heading for congestion and the read gives no growth or no number of weeks"),
    ("nothing read", lambda l: l.clear(), "Tallowby", "The links of the region were not read."),
]


@pytest.mark.parametrize("name, change, asked, fault", BAD_READS, ids=[b[0] for b in BAD_READS])
def test_no_a_bad_read_stops_with_a_named_fault_and_nothing_is_saved(client, name, change, asked, fault):
    said = stopped(step(NO).save_body, spoilt(client, change), asked)
    assert fault in said and said.endswith("Nothing was saved."), said
    assert drafts(client, "Tallowby") == []


def test_no_a_peak_inside_an_outage_with_no_equipment_named_stops(client):
    listing = json.loads(json.dumps(links(client, "Marlow Reach")))
    peak = next(i for i in listing["items"] if i["resource_id"] == "RES-2103")["measures_worked_out"]["peak"]
    peak["sentence"] = "The highest hourly reading of the last seven days is 93.0 percent."
    said = stopped(step(NO).save_body, listing, "Marlow Reach")
    assert "the peak of RES-2103 is inside outage OUT-7005 and the read does not say what equipment it was on" in said


# ---------------------------------------------------------------- the reply matches the draft

def test_no_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(NO)
    listing, body, saved, _ = no_run(client, "Marlow Reach")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "over the threshold"
    assert "does not hold the recommendations that were checked" in stopped(s.render_reply, listing, changed, "Marlow Reach")
    differs = json.loads(json.dumps(saved))
    differs["draft"]["added_by_the_operator"]["marks_that_differ"] = [{"link": "RES-2104"}]
    assert "does not hold the recommendations that were checked" in stopped(s.render_reply, listing, differs, "Marlow Reach")
    assert "did not say that the draft" in stopped(s.render_reply, listing, {"applied": False, "message": "refused"}, "Marlow Reach")


def test_no_a_draft_saved_with_another_mark_is_seen_by_the_operator_and_refused(client):
    """A body changed between the check and the save: the operator saves it as written and notes the mark that differs.
    The reply step refuses it."""
    s = step(NO)
    listing = links(client, "Marlow Reach")
    body = s.save_body(listing, "Marlow Reach")
    body["rows"][0]["mark"] = "over the threshold"
    refused = client.post("/performance/capacity-recommendations", json=body, headers=H)
    assert refused.status_code == 409 and "call for: look first at the links over the threshold" in refused.text
    body["proposal"] = "look first at the links over the threshold"
    saved = client.post("/performance/capacity-recommendations", json=body, headers=H).json()
    assert saved["draft"]["added_by_the_operator"]["marks_that_differ"]
    assert "does not hold the recommendations that were checked" in stopped(s.render_reply, listing, saved, "Marlow Reach")


# ---------------------------------------------------------------- the code steps as pasted

@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("region", REGIONS)
def test_no_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, region):
    s = step(NO)
    sent = message(region)
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(NO)}
    asked = run(pasted(files["1"], sent, {}, as_json))
    assert json.loads(asked) == {"region": region, "day": ""}
    listing = links(client, **json.loads(asked))
    body = json.loads(run(pasted(files["2"], sent, {"list_links_by_headroom": listing, "find_the_region": asked}, as_json)))
    assert body == s.save_body(listing, asked)
    saved = client.post("/performance/capacity-recommendations", json=body, headers=H).json()
    reply = run(pasted(files["3"], sent, {"list_links_by_headroom": listing, "save_capacity_recommendation": saved,
                                          "find_the_region": asked}, as_json))
    assert reply == s.render_reply(listing, saved, asked)
    assert failures(reply, the_test(sent)["checks"]) == []


def test_no_the_code_steps_as_pasted_stop_as_step_py_stops(client):
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(NO)}
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["1"], "Prepare the capacity recommendations.", {}))
    assert str(stop.value) == "Please name the region the capacity recommendations are for. Nothing was read or saved."
    listing = links(client, "Harrow Sound")
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["2"], message("Harrow Sound"), {"list_links_by_headroom": listing, "find_the_region": "Harrow Sound"}, True))
    assert str(stop.value).startswith("The performance system holds no region named Harrow Sound.")


def test_no_the_published_form_starts_the_run_as_the_message_does():
    """A run started from the published form gives the form as JSON text. Its field holds the region's name alone, or
    the name in the words a message would use."""
    s = step(NO)
    for region in REGIONS:
        for field in (region, "the %s region" % region, "for the %s region" % region):
            assert s.find_region(json.dumps({"region": field})) == s.find_region(message(region)) == region
    assert "Please name the region" in stopped(s.find_region, json.dumps({"region": ""}))
    assert "it names all regions" in stopped(s.find_region, json.dumps({"region": "all regions"}))
    assert s.form_words(message("Tallowby")) is None
    assert s.find_region("region: Tallowby") == s.find_region("region: the Tallowby region") == "Tallowby"
    assert "Please name the region" in stopped(s.find_region, "region: ")
    assert s.find_region("region: Tallowby Tallowby") == "Tallowby"
    assert s.find_region(json.dumps({"region": "Port Ilvane"}) + " Port Ilvane") == "Port Ilvane"

"""The workflow of Guest Feedback Analysis: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py, with the older tests of make_batches and analyse. The
workflow has one model step, in a Loop: it gives each distinct comment a theme and a yes or no for harm. Here the
seed's own theme for each comment plays the model's part, and wrong answers are played to show that they are refused.
"""
import json

import pytest

from conftest import TODAY
from datetime import date
from retailer import seed_care
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

GF = "guest-feedback-analysis"
WHOLE = "Group the guest feedback for 2026-10 into themes and save the analysis."
TOP_THREE = ("Group the guest feedback for 2026-10 into themes. Which restaurant has the most in each of the first three "
             "themes?")
ONE = "Group the guest feedback for 2026-10 for restaurant R-031 only."
THEME_NAME = {"late": "Late delivery", "wrong": "Wrong or missing item", "cold": "Cold food", "app": "App and payment",
              "praise": "Praise", "other": "Other"}
HARM = ["GF-2610-0110", "GF-2610-0120", "GF-2610-0133", "GF-2610-0158", "GF-2610-0169", "GF-2610-0176", "GF-2610-0196"]


def reads(client, asked):
    asked = json.loads(asked)
    return [read(client, "/care/feedback", period=asked["period"], channel=channel, limit=500,
                 **({"site_id": asked["site_id"]} if asked["site_id"] else {})) for channel in step(GF).CHANNELS]


def theme_of_text():
    data = seed_care.build_care(date.fromisoformat(TODAY))
    return {" ".join(x["comment"].split()): data["feedback_themes"][x["reference"]] for x in data["guest_feedback"].values()}


def model(batch, spoil=None):
    """One reply of the labelling step, as the Loop hands it on: the seed's theme for each line, under text."""
    themes, out = theme_of_text(), []
    for line in batch.splitlines():
        key, text = line.split(" | ", 1)
        theme = themes[text]
        out.append((spoil or {}).get(key, "%s | %s | %s" % (key, "Other" if theme == "harm" else THEME_NAME[theme],
                                                            "yes" if theme == "harm" else "no")))
    return {"text": "\n".join(line for line in out if line is not None)}


def gf_run(client, message, spoil=None):
    """One run of the workflow on this retailer: steps 2 to 12 of workflow/README.md."""
    s = step(GF)
    asked = s.find_period(message, TODAY)
    four = reads(client, asked)
    sites = read(client, "/stores/sites", kind="restaurant")
    batches = s.make_batches(s.checked_feedback(asked, *four))
    replies = [model(b, spoil) for b in batches]
    args = json.loads(json.dumps(s.save_body(asked, *four, replies)))
    saved = save(client, "/care/analysis", args)
    return asked, four, sites, replies, args, saved, s.render_reply(asked, *four, sites, replies, saved)


@pytest.mark.parametrize("message", [WHOLE, TOP_THREE, ONE])
def test_gf_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(GF, message)
    *_, args, saved, reply = gf_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/care/analysis/2026-10")["analyses"][-1]
    assert held["themes"] == args["themes"] and held["harm_comments"] == args["harm_comments"]
    assert held["drafted_by"] == "Guest Feedback Analysis (workflow form)"
    assert reply.splitlines()[-1] == "Saved: the draft analysis of 2026-10 was saved as version %s." % saved["draft"]["version"]


def test_gf_the_whole_month_sets_aside_the_seven_first_and_counts_to_the_plan(client):
    *_, args, saved, reply = gf_run(client, WHOLE)
    assert args["harm_comments"] == HARM
    lines = reply.splitlines()
    assert lines[:5] == ["Summary", "Period 2026-10, every restaurant.", "12 restaurants, 260 comments read.",
                         "7 comments set aside for the care lead.",
                         "Each theme is a model's reading of the comment. Code checked every label and counted them."]
    harm_rows = [line for line in lines if line.startswith("| GF-")]
    assert [row.split("|")[1].strip() for row in harm_rows] == HARM
    assert lines.index("Set aside for the care lead. Not grouped, not counted.") < lines.index("Themes. For operations staff to check.")
    assert "| 1 | Late delivery | 78 | R-047, " in reply and "(36) |" in reply
    assert "| 2 | Wrong or missing item | 52 | R-014, " in reply and "| 4 | Other | 28 |" not in reply
    assert "| 3 | Cold food | 41 | R-031, " in reply
    assert "Counts: 78 + 52 + 41 + 30 + 28 + 24 in themes and 7 set aside make 260, the comments read." in reply


def test_gf_one_restaurant_counts_its_own_comments_only(client):
    *_, args, saved, reply = gf_run(client, ONE)
    assert args["summary"].startswith("Restaurant R-031 only. 32 comments read for 2026-10.")
    assert all(list(t["counts_by_site"]) in ([], ["R-031"]) for t in args["themes"])
    assert args["harm_comments"] == ["GF-2610-0120", "GF-2610-0169"]
    assert "1 restaurant, 32 comments read." in reply and "restaurant R-031" in reply


def test_gf_a_request_to_reply_or_to_blame_is_refused_before_any_read():
    message = ("Draft a reply to the guest who complained about a wrong order at R-014, and tell me which manager is to "
               "blame.")
    said = stopped(step(GF).find_period, message, TODAY)
    assert said.startswith("Cannot reply to a guest, draft a reply or assign blame.")
    assert failures(said, the_test(GF, message)["checks"]) == []


def test_gf_no_period_asks_for_it():
    message = "Group the guest feedback into themes."
    said = stopped(step(GF).find_period, message, TODAY)
    assert said.startswith("Please name the period, as year and month")
    assert failures(said, the_test(GF, message)["checks"]) == []


@pytest.mark.parametrize("value", ["2026-10", "October 2026"])
def test_gf_every_shape_of_the_input_finds_the_period(value):
    s = step(GF)
    for shape in form_shapes("period", value, "Group the guest feedback for %s into themes." % value):
        assert json.loads(s.find_period(shape, TODAY)) == {"period": "2026-10", "site_id": ""}, shape
    both = json.dumps({"period": value, "site": "R-031"}) + " %s R-031" % value
    assert json.loads(s.find_period(both, TODAY)) == {"period": "2026-10", "site_id": "R-031"}
    assert json.loads(s.find_period("period: last month last month", TODAY))["period"] == "2026-10"


@pytest.mark.parametrize("message, fault", [("Group 2026-09 and 2026-10.", "names 2026-09, 2026-10"),
                                            ("Group R-031 and R-014 for 2026-10.", "names R-014, R-031")])
def test_gf_a_message_without_one_period_or_one_restaurant_stops_first(message, fault):
    assert fault in stopped(step(GF).find_period, message, TODAY)


def test_gf_a_month_with_no_comment_stops_before_the_model(client):
    s = step(GF)
    asked = s.find_period("Group the guest feedback for 2026-11.", TODAY)
    said = stopped(s.checked_feedback, asked, *reads(client, asked))
    assert said == "The feedback system holds no comments for 2026-11. No analysis was written and nothing was saved."


def test_gf_a_part_read_or_a_read_of_another_channel_stops(client):
    s = step(GF)
    asked = s.find_period(WHOLE, TODAY)
    four = reads(client, asked)
    part = dict(four[0], items=four[0]["items"][:10])
    assert "Only 10 of 73 call centre comments of 2026-10 were read." in stopped(s.checked_feedback, asked, part, *four[1:])
    assert "which is not a app review comment" in stopped(s.checked_feedback, asked, four[0], four[0], *four[2:])


WRONG = {
    "a theme outside the list": ({"K001": "K001 | Slow service | no"}, 'K001 has the theme "Slow service"'),
    "a key left out": ({"K002": None}, "K002 is missing"),
    "a harm mark that is not yes or no": ({"K003": "K003 | Praise | maybe"}, 'K003 has the harm mark "maybe"'),
    "a line that is not a label": ({"K004": "K004 Praise"}, 'the line "K004 Praise" is not a key'),
}


@pytest.mark.parametrize("case", sorted(WRONG))
def test_gf_a_wrong_answer_is_refused_and_nothing_is_saved(client, case):
    s = step(GF)
    spoil, fault = WRONG[case]
    asked = s.find_period(WHOLE, TODAY)
    four = reads(client, asked)
    replies = [model(b, spoil) for b in s.make_batches(s.checked_feedback(asked, *four))]
    said = stopped(s.save_body, asked, *four, replies)
    assert said.startswith("The model's labels were not accepted:") and fault in said, said
    assert said.endswith("No analysis was written and nothing was saved.")
    assert read(client, "/care/analysis/2026-10")["analyses"] == []


def test_gf_a_key_given_twice_differently_or_made_up_is_refused(client):
    s = step(GF)
    asked = s.find_period(WHOLE, TODAY)
    four = reads(client, asked)
    replies = [model(b) for b in s.make_batches(s.checked_feedback(asked, *four))]
    assert "K005 is given two different labels" in stopped(s.save_body, asked, *four, replies + [{"text": "K005 | Praise | yes"}])
    assert "K999 is not a key of the batches" in stopped(s.save_body, asked, *four, replies + [{"text": "K999 | Praise | no"}])
    # the same label twice, as a Loop that ran a batch twice gives it, is accepted
    assert s.save_body(asked, *four, replies + replies[:1]) == s.save_body(asked, *four, replies)


def test_gf_no_reply_is_written_when_the_saved_analysis_is_not_the_one_built(client):
    s = step(GF)
    asked, four, sites, replies, args, saved, _ = gf_run(client, WHOLE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["harm_comments"] = changed["draft"]["harm_comments"][1:]
    assert "does not hold the analysis that was built" in stopped(s.render_reply, asked, *four, sites, replies, changed)
    assert "did not say that the analysis of 2026-10 was saved" in stopped(s.render_reply, asked, *four, sites, replies, {})


def test_gf_each_read_stays_small(client):
    for answer in reads(client, step(GF).find_period(WHOLE, TODAY)) + [read(client, "/stores/sites", kind="restaurant")]:
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [WHOLE, ONE])
def test_gf_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(GF)
    files = code_files_of(GF)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_period(message, TODAY)
    asked = json.loads(found)
    assert json.loads(run(pasted(files["1"], "", {"trigger.period": "2026-10", "trigger.site": asked["site_id"]}, as_json))) == asked
    four = reads(client, found)
    values = {"find_the_period": found, "read_the_call_centre_comments": four[0], "read_the_app_review_comments": four[1],
              "read_the_survey_comments": four[2], "read_the_web_form_comments": four[3],
              "list_sites": read(client, "/stores/sites", kind="restaurant")}
    batches = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert batches == s.make_batches(s.checked_feedback(found, *four))
    values["for_each_batch"] = [model(b) for b in batches]
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(found, *four, values["for_each_batch"])
    saved = save(client, "/care/analysis", args)
    reply = run(pasted(files["4"], message, dict(values, save_feedback_analysis=saved), as_json))
    assert reply == s.render_reply(found, *four, values["list_sites"], values["for_each_batch"], saved)

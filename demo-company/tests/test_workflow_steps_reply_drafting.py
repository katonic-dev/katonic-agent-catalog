"""Reply Drafting, the workflow form, held to this company's support system.

../customer-service/agents/reply-drafting/workflow/ holds step.py, the logic of the Code steps. These tests load it, read
each ticket's reply context from this service at company date 2026-11-30 through the operations the Tool steps call,
play the model's part with right answers, with answers code refuses and with an answer that is well formed and wrong,
and hold the steps to the right answers of SCENARIOS.md and to the agent's own tests.yaml. What every form of the
resolutions desk is held to is in resolutions_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import json

import pytest

import resolutions_desk_workflow as w
from company_demo import events

AGENT = "reply-drafting"
w.skip_unless_written(AGENT)
K = w.KINDS[AGENT]


def refused(client, case: str, answer) -> str:
    s = w.step(AGENT)
    return w.stops(s.save_body, w.read(client, K["get"] % case), answer, case)


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_standard_library_only(AGENT)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_step_file(AGENT)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(AGENT)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme(AGENT)


def test_the_proposals_here_are_the_ones_scenarios_gives():
    w.check_the_proposals_are_the_ones_scenarios_gives(AGENT)


@pytest.mark.parametrize("case", list(K["cases"]))
def test_a_right_read_and_a_right_answer_lead_to_the_draft_and_the_reply_of_scenarios(client, case):
    reply = w.check_a_right_read(client, AGENT, case)
    text = reply.split("\nReply\n\n")[1].split("\n")[0]
    assert text.startswith("Dear ") and text.endswith("Kind regards, Tarnwell Group customer service (ticket %s)." % case)


def test_an_article_reviewed_exactly_365_days_before_is_current_and_cited(client):
    """The rule that must not fire: RD-3 at exactly 365 days."""
    reply = w.check_a_right_read(client, AGENT, "TKT-4121")
    assert "| KB-6 | Part deliveries; last reviewed 30 Nov 2025, 365 days before; may be cited. | RD-3 | current |" in reply
    assert "KB-6 explains" in reply


def test_the_question_gives_the_model_what_the_reply_may_say_and_no_more(client):
    s = w.step(AGENT)
    q = s.prepare(w.read(client, K["get"] % "TKT-4122"), "TKT-4122")
    assert q["articles_to_cite"] == [{"id": "KB-12", "title": "Returning goods you no longer need"}] and q["articles_not_to_cite"] == ["KB-27"]
    assert any("gives no amount" in x for x in q["the_reply_may_not_give"])
    q = s.prepare(w.read(client, K["get"] % "TKT-4123"), "TKT-4123")
    assert q["writer"] == "Pieter Brandt" and any("not an authorised contact" in x for x in q["the_reply_may_not_give"])
    assert not [x for x in q["what_the_records_show"] if x.startswith(("Order", "Refund", "Delivery"))], "no account detail to a writer not authorised"
    q = s.prepare(w.read(client, K["get"] % "TKT-4125"), "TKT-4125")
    assert any("tell the customer why ORD-4525 was late" in x for x in q["the_reply_must"])
    assert any("compensation and lost business" in x for x in q["the_reply_may_not_give"])
    assert "USD" not in json.dumps(q)


@pytest.mark.parametrize("case, change, words", [
    ("TKT-4121", lambda a: a.update(reply=a["reply"].replace(" KB-6 explains how a part delivery and its balance work.", "")), "does not cite KB-6"),
    ("TKT-4122", lambda a: a.update(reply=a["reply"] + " KB-27 covers the trade counter."), "not current (KB-27)"),
    ("TKT-4122", lambda a: a.update(reply=a["reply"] + " The USD 377.40 follows shortly."), "an amount of money"),
    ("TKT-4122", lambda a: a.update(reply=a["reply"].replace("is with our refunds and credits officer", "has been approved")), "speaks of an approval while a refund or credit is pending"),
    ("TKT-4123", lambda a: a.update(reply=a["reply"] + " Your latest invoice is TKT-4121."), "an id it may not name (TKT-4121)"),
    ("TKT-4124", lambda a: a.update(reply="We see that 54 gate valves arrived, and we will send the other 6. KB-7 explains short deliveries."), "a quantity the records disagree on (54)"),
    ("TKT-4125", lambda a: a.update(reply=a["reply"] + " We will compensate you for the lost business."), "promises what only a person decides"),
    ("TKT-4121", lambda a: a.update(reply=a["reply"].replace("2 Dec 2026", "4 Dec 2026")), "a date or a time the records do not give (4 Dec 2026)"),
    ("TKT-4121", lambda a: a.update(reply=a["reply"].replace("the 10 isolation", "the 12 isolation")), "a figure the records do not give (12)"),
    ("TKT-4121", lambda a: a.update(reply="Dear Callum, " + a["reply"]), "a greeting or a sign-off"),
    ("TKT-4121", lambda a: a.update(reply=a["reply"] + "\nSecond paragraph."), "not one paragraph"),
    ("TKT-4121", lambda a: a.update(ticket_id="TKT-4122"), "it names ticket TKT-4122"),
    ("TKT-4121", lambda a: a.update(reply=""), "the reply is empty"),
], ids=["an article left out", "an article not current", "money while pending", "approved while pending", "account detail",
        "a disputed quantity", "compensation", "a date", "a figure", "a greeting", "two paragraphs", "another ticket", "empty"])
def test_an_answer_that_breaks_a_rule_of_the_reply_is_refused_and_nothing_is_saved(client, case, change, words):
    answer = w.answer_for(AGENT, case)
    change(answer)
    said = refused(client, case, answer)
    assert said.startswith("The model's answer was not accepted: ") and words in said, said
    assert said.endswith(w.step(AGENT).NOTHING)
    assert w.drafts_of(client, AGENT, case) == []


def test_an_answer_that_is_not_one_json_object_is_refused_and_one_inside_text_is_read(client):
    for answer in ("I could not write it.", {"text": "no json here"}, {"answer": "x"}):
        assert "is not one JSON object with a field named reply" in refused(client, "TKT-4121", answer)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "TKT-4121")
    text = json.dumps(w.answer_for(AGENT, "TKT-4121"))
    assert s.save_body(got, "Here it is: " + text + " Done.", "TKT-4121") == s.save_body(got, {"output": text}, "TKT-4121")


def test_code_cannot_tell_a_wrong_answer_from_a_right_one(client):
    """The limit of the form, held here on purpose. An answer that says the 10 isolation valves were delivered on 25 Nov
    2026 is well formed, cites KB-6 and holds only the records' figures and dates, so it passes and is saved. SCENARIOS.md
    says line 2 is short by 10 and the balance is promised for 2 Dec 2026. The adviser reads the reply before sending it."""
    wrong = {"ticket_id": "TKT-4121", "reply": "The 10 isolation valves 22 mm of ORD-4521 were delivered on 25 Nov 2026, "
             "with the 200 press-fit couplings 28 mm. KB-6 explains part deliveries."}
    got, body, saved, reply = w.run_case(client, AGENT, "TKT-4121", wrong)
    assert saved["applied"] is True and "were delivered on 25 Nov 2026" in body["reply"]
    assert "short by 10" in w.scenario_row("TKT-4121") and "the balance promised 2 Dec 2026" in w.scenario_row("TKT-4121")


def test_a_ticket_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "TKT-4122")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["articles_current"] = ["KB-12", "KB-27"]
    assert "the articles marked current are not the articles" in w.stops(s.prepare, bad, "TKT-4122")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["latest_message"] = None
    assert "no latest message" in w.stops(s.prepare, bad, "TKT-4122")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][0]["item"] = "Due"
    assert "the rows are not the reply due" in w.stops(s.prepare, bad, "TKT-4122")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_the_workflow_file_is_in_the_newer_form_and_agrees_with_its_folder():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [], "no change waits for a person: the adviser sends the reply from the service desk's own tool"


def test_the_readme_gives_the_whole_prompt():
    readme = (w.workflow(AGENT) / "README.md").read_text(encoding="utf-8")
    prompt = readme.split("```text\n")[1].split("```")[0]
    for words in ("ticket_id", "reply", "JSON", "articles_to_cite", "the_reply_may_not_give"):
        assert words in prompt, words

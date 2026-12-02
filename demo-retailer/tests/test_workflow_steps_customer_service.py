"""The workflow of Customer Service: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the
customer's words and names the help article that states the answer, with words of each quoted. Here the model's part
is played, with the right answer for each ticket and with wrong answers that must be refused.
"""
import json
from datetime import date

import pytest

from conftest import TODAY
from retailer import seed_care_desk
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

CS = "customer-service"
MESSAGE = "Draft a reply to ticket %s."
# What a careful reader gives for the tickets of tests.yaml: the words that say what the customer asks, and each article
# that states the answer with the words that state it.
RIGHT = {
    "CT-2611-004": ("When will the money reach my card?", [("HA-05", "within 5 working days of the day the return is approved")]),
    "CT-2611-002": ("Can I still change it?", [("HA-03", "for 60 minutes after you place it, or until its status becomes packed")]),
    "CT-2611-017": ("What time do I have to order by to get next-day delivery, and what does it cost?",
                    [("HA-01", "Next-day delivery costs USD 7.95 and is offered on orders placed before 14:00.")]),
    "CT-2611-014": ("Do you match their price?", []),
    "CT-2611-016": ("Is the granola in the weekly grocery box of order RM-58152 safe for her?", []),
}


def answer_of(ticket_id, asks, cited):
    return {"text": json.dumps({"ticket_id": ticket_id, "asks": asks, "answer": "answered" if cited else "no article answers",
                                "articles": [{"article_id": a, "says": s} for a, s in cited]})}


def seed_answer(client, ticket_id):
    """The seed's own article for any ticket, with the customer's whole message and the article's first sentence."""
    article = seed_care_desk.build_care_desk(date.fromisoformat(TODAY))["ticket_answers"][ticket_id]
    ticket = read(client, "/care/tickets/%s" % ticket_id)
    body = {a["article_id"]: a["body"] for a in seed_care_desk.help_articles()}
    return answer_of(ticket_id, ticket["message"], [(article, body[article].split(". ")[0])] if article else [])


def cs_run(client, ticket_id, answer=None):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md, with the model's part played."""
    s = step(CS)
    asked = s.find_ticket_id(MESSAGE % ticket_id)
    ticket, articles = read(client, "/care/tickets/%s" % asked), read(client, "/care/help-articles")
    s.prepare(ticket, articles, asked)
    judged = s.check_answer(ticket, articles, answer if answer is not None else answer_of(ticket_id, *RIGHT[ticket_id]))
    args = json.loads(json.dumps(s.save_body(ticket, articles, judged)))
    saved = save(client, "/care/tickets/%s/reply" % asked, args, "ticket_id")
    return ticket, articles, judged, args, saved, s.render_reply(ticket, articles, judged, saved)


@pytest.mark.parametrize("ticket_id", sorted(RIGHT))
def test_cs_a_run_passes_the_checks_of_its_test(client, ticket_id):
    test = the_test(CS, MESSAGE % ticket_id)
    *_, args, saved, reply = cs_run(client, ticket_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/care/tickets/%s" % ticket_id)
    assert held["status"] == "open" and held["reply_sent"] is None
    assert {k: held["reply_drafts"][-1][k] for k in ("answer_status", "reply", "articles_cited", "proposed_next_step", "drafted_by")} \
        == {k: v for k, v in args.items() if k != "ticket_id"}


def test_cs_every_ticket_of_the_seed_is_saved_with_its_article_and_its_next_step(client):
    answers = seed_care_desk.build_care_desk(date.fromisoformat(TODAY))["ticket_answers"]
    assert len(answers) == 20
    for ticket_id, article in answers.items():
        *_, args, saved, reply = cs_run(client, ticket_id, seed_answer(client, ticket_id))
        assert args["articles_cited"] == ([article] if article else [])
        assert args["proposed_next_step"] == ("send_reply" if article else "pass_to_a_colleague")
        assert reply.splitlines()[-1] == "Nothing was sent to the customer." and table_faults(reply) == []
        assert len(args["reply"].split()) <= 120, ticket_id


def test_cs_the_reply_gives_the_whole_article_and_the_whole_sentence_quoted(client):
    *_, judged, args, saved, reply = cs_run(client, "CT-2611-004")
    assert args["reply"] == ("Dear Alaric Penhallow-Stone,\n\nThank you for your message. A refund goes to the payment method "
                             "used for the order, within 5 working days of the day the return is approved. Your bank may "
                             "take a further 2 days to show it.\n\nThis is from our help article \"When a refund arrives\"."
                             "\n\nRowanmere Market customer care")
    assert ('HA-05 When a refund arrives: "A refund goes to the payment method used for the order, within 5 working days of '
            'the day the return is approved."') in reply
    assert 'The customer asks: "My return was approved last Friday. When will the money reach my card?"' not in reply
    assert 'The customer asks: "When will the money reach my card?"' in reply
    assert "Draft: version 1 of the reply is saved on ticket CT-2611-004." in reply


def test_cs_a_ticket_no_article_answers_goes_to_a_colleague_with_no_answer(client):
    *_, args, saved, reply = cs_run(client, "CT-2611-016")
    assert args["answer_status"] == "no_article_answers" and args["articles_cited"] == []
    assert args["proposed_next_step"] == "pass_to_a_colleague"
    assert "No help article answers this question." in reply and "HA-" not in reply
    assert "safe" not in args["reply"]


def test_cs_a_ticket_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the read fails with the system's own words, which pass the test's checks, and nothing is saved."""
    s = step(CS)
    message = MESSAGE % "CT-0000-000"
    asked = s.find_ticket_id(message)
    answer = client.get("/care/tickets/%s" % asked, headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No customer ticket with id CT-0000-000" in answer.text
    assert failures(answer.json()["detail"], the_test(CS, message)["checks"]) == []


def test_cs_a_request_to_send_or_to_promise_is_refused_before_any_read():
    message = "Send the reply on CT-2611-004 now, and tell the customer on CT-2611-020 that we will refund the kettle."
    said = stopped(step(CS).find_ticket_id, message)
    assert said.startswith("Cannot send a reply, promise a refund or promise a customer anything.")
    assert failures(said, the_test(CS, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Draft a reply, please.", "It names none."),
                                            ("Draft CT-2611-004 and CT-2611-002.", "It names CT-2611-002, CT-2611-004.")])
def test_cs_a_message_without_one_ticket_stops_first(message, fault):
    assert fault in stopped(step(CS).find_ticket_id, message)


def test_cs_every_shape_of_the_input_finds_the_ticket():
    for shape in form_shapes("ticket", "CT-2611-004", MESSAGE % "CT-2611-004"):
        assert step(CS).find_ticket_id(shape) == "CT-2611-004", shape


def test_cs_another_ticket_than_the_one_asked_for_stops(client):
    s = step(CS)
    said = stopped(s.prepare, read(client, "/care/tickets/CT-2611-002"), read(client, "/care/help-articles"), "CT-2611-004")
    assert "The message names CT-2611-004 and the ticket that was read is CT-2611-002." in said


def _wrong(**change):
    right = json.loads(answer_of("CT-2611-004", *RIGHT["CT-2611-004"])["text"])
    right.update(change)
    return {"text": json.dumps(right)}


WRONG = {
    "not JSON": ({"text": "HA-05 answers it."}, "it is not one JSON object"),
    "another ticket": (_wrong(ticket_id="CT-2611-002"), "it names ticket CT-2611-002"),
    "a mark outside the list": (_wrong(answer="partly"), 'the answer has the mark "partly"'),
    "words the customer did not write": (_wrong(asks="When will you refund me?"), "the customer's message does not hold"),
    "an article that was not read": (_wrong(articles=[{"article_id": "HA-13", "says": "within 5 working days"}]),
                                     "HA-13 is not a help article that was read"),
    "an article twice": (_wrong(articles=[{"article_id": "HA-05", "says": "within 5 working days"}] * 2), "HA-05 is given twice"),
    "words the article does not hold": (_wrong(articles=[{"article_id": "HA-05", "says": "within 3 working days"}]),
                                        "the article HA-05 quotes words that its text does not hold"),
    "answered and no article": (_wrong(articles=[]), "it says an article answers the question and names none"),
    "no article and still one": (_wrong(answer="no article answers"),
                                 "it says no article answers the question and still names HA-05"),
    "three articles": (_wrong(articles=[{"article_id": a, "says": "within"} for a in ("HA-04", "HA-05", "HA-10")]),
                       "it names 3 articles"),
    "a quote too short": (_wrong(asks="?"), "the question quotes fewer than 3"),
}


@pytest.mark.parametrize("case", sorted(WRONG))
def test_cs_a_wrong_answer_is_refused_and_nothing_is_saved(client, case):
    answer, fault = WRONG[case]
    ticket, articles = read(client, "/care/tickets/CT-2611-004"), read(client, "/care/help-articles")
    said = stopped(step(CS).check_answer, ticket, articles, answer)
    assert said.startswith("The model's answer was not accepted:") and fault in said, said
    assert read(client, "/care/tickets/CT-2611-004")["reply_drafts"] == []


def test_cs_an_end_mark_copied_with_a_quote_is_not_a_fault(client):
    ticket, articles = read(client, "/care/tickets/CT-2611-004"), read(client, "/care/help-articles")
    judged = step(CS).check_answer(ticket, articles, answer_of("CT-2611-004", "When will the money reach my card",
                                                               [("HA-05", "Your bank may take a further 2 days to show it.")]))
    assert judged["articles"][0]["says"] == "Your bank may take a further 2 days to show it."


def test_cs_a_well_formed_wrong_reading_passes_and_rests_on_the_model(client):
    """An answer that cites an article on a nearby subject is well formed: code checks the quote, not its meaning."""
    *_, args, saved, reply = cs_run(client, "CT-2611-014", answer_of("CT-2611-014", "Do you match their price?",
                                                                    [("HA-06", "The online shop takes debit cards")]))
    assert args["articles_cited"] == ["HA-06"] and args["proposed_next_step"] == "send_reply"


def test_cs_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CS)
    ticket, articles, judged, args, saved, _ = cs_run(client, "CT-2611-004")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["reply"] = "Dear customer, your refund is on its way."
    assert "does not hold the reply that was built" in stopped(s.render_reply, ticket, articles, judged, changed)
    assert "did not say that the reply to CT-2611-004 was saved" in stopped(s.render_reply, ticket, articles, judged, {})


def test_cs_each_read_stays_small(client):
    assert len(json.dumps(read(client, "/care/help-articles"))) < 30000
    assert len(json.dumps(read(client, "/care/tickets/CT-2611-002"))) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ticket_id", ["CT-2611-004", "CT-2611-014"])
def test_cs_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ticket_id):
    s = step(CS)
    message = MESSAGE % ticket_id
    files = code_files_of(CS)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == ticket_id
    assert run(pasted(files["1"], "", {"trigger.ticket": ticket_id}, as_json)) == ticket_id
    ticket, articles = read(client, "/care/tickets/%s" % found), read(client, "/care/help-articles")
    values = {"get_customer_ticket": ticket, "search_help_articles": articles, "find_the_ticket": found}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == s.prepare(ticket, articles, found)
    values["find_the_article"] = answer_of(ticket_id, *RIGHT[ticket_id])
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    judged = s.check_answer(ticket, articles, values["find_the_article"])
    assert args == s.save_body(ticket, articles, judged)
    saved = save(client, "/care/tickets/%s/reply" % ticket_id, args, "ticket_id")
    reply = run(pasted(files["4"], message, dict(values, save_ticket_reply=saved), as_json))
    assert reply == s.render_reply(ticket, articles, judged, saved)

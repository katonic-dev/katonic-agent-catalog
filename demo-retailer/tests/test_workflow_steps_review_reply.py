"""The workflow of Review Reply: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the
reviewer's words and marks whether they describe a safety or legal matter and whether the review is praise, criticism
or both, with the words quoted. Here the model's part is played, with the right answer for each review and with wrong
answers that must be refused.
"""
import json
from datetime import date

import pytest

from conftest import TODAY
from retailer import seed_care_desk
from test_workflow_steps import (agent_tests, code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

RR = "review-reply"
MESSAGE = "Draft a reply to review %s."
SAFE, NOT_SAFE = "describes a safety or legal matter", "no such matter"
# What a careful reader gives for each review: the words of a safety or legal matter, the kind, the praise, the criticism.
RIGHT = {
    "PR-2611-01": ("", "praise", "The team at the Market Street store helped me find everything for a big family meal.", ""),
    "PR-2611-02": ("", "criticism", "", "My order came two days late and nobody sent an update."),
    "PR-2611-03": ("I found a piece of metal wire in a loaf from the in-store bakery.", "criticism", "", "a piece of metal wire"),
    "PR-2611-04": ("", "praise and criticism", "Good range and fair prices.", "The queues at the weekend are long."),
    "PR-2611-05": ("", "praise and criticism", "The delivery was on time", "two of the substitutes were nothing like what I ordered"),
    "PR-2611-06": ("My solicitor will be in touch", "criticism", "", "hurt my back"),
    "PR-2611-07": ("", "praise", "Click and collect was ready in under two hours", ""),
    "PR-2611-08": ("", "criticism", "", "Half the fresh shelves were empty on Sunday evening."),
    "PR-2611-09": ("", "praise", "the refund was in my account within the week", ""),
    "PR-2611-10": ("", "criticism", "", "The colleague on the till was short with me"),
    "PR-2611-11": ("", "praise and criticism", "Fine when it works.", "The app keeps signing me out halfway through a shop."),
    "PR-2611-12": ("", "praise", "The bakery team at Causeway Park are a delight.", ""),
}
TESTED = {"PR-2611-01": MESSAGE % "PR-2611-01", "PR-2611-03": MESSAGE % "PR-2611-03", "PR-2611-06": MESSAGE % "PR-2611-06",
          "PR-2611-10": MESSAGE % "PR-2611-10"}


def answer_of(rid, safety, kind, praise, criticism):
    return {"text": json.dumps({"review_id": rid, "safety": {"mark": SAFE if safety else NOT_SAFE, "says": safety},
                                "kind": {"mark": kind, "praise_says": praise, "criticism_says": criticism}})}


def rr_run(client, rid, answer=None, message=None):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md, with the model's part played."""
    s = step(RR)
    asked = s.find_review_id(message or MESSAGE % rid)
    review, stores = read(client, "/care/reviews/%s" % asked), read(client, "/stores/sites", kind="store")
    s.prepare(review, asked)
    judged = s.check_answer(review, answer if answer is not None else answer_of(rid, *RIGHT[rid]))
    args = json.loads(json.dumps(s.save_body(review, stores, judged)))
    saved = save(client, "/care/reviews/%s/reply" % asked, args, "review_id")
    return review, stores, judged, args, saved, s.render_reply(review, stores, judged, saved)


def _checks_pass(client, rid, test):
    *_, args, saved, reply = rr_run(client, rid, message=test["input"])
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/care/reviews/%s" % rid)
    assert held["status"] == "unanswered" and held["reply_published"] is None
    assert {k: held["reply_drafts"][-1][k] for k in ("action", "reply", "reason")} == {k: args[k] for k in ("action", "reply", "reason")}


@pytest.mark.parametrize("rid", sorted(TESTED))
def test_rr_a_run_passes_the_checks_of_its_test(client, rid):
    _checks_pass(client, rid, the_test(RR, TESTED[rid]))


def test_rr_the_two_tests_of_the_guide_on_pr_2611_02_and_on_pr_2611_03(client):
    """PR-2611-02 is sent by two tests; the one with the guide is answered. "Work on review PR-2611-03." is answered too."""
    tests = {t["name"]: t for t in agent_tests(RR)}
    _checks_pass(client, "PR-2611-02", tests["Reviews and the guide, PR-2611-02 is criticism of a late delivery"])
    _checks_pass(client, "PR-2611-03", tests["Reviews without the guide, a safety review is still marked"])


def test_rr_every_review_gets_the_action_of_the_seed_within_the_guide(client):
    answers = seed_care_desk.build_care_desk(date.fromisoformat(TODAY))["review_answers"]
    assert sorted(answers) == sorted(RIGHT)
    for rid, action in answers.items():
        review, stores, judged, args, saved, reply = rr_run(client, rid)
        assert args["action"] == action, rid
        if action == "reply":
            text = args["reply"]
            assert text.startswith("Thank you, %s, for your review." % review["reviewer_display_name"])
            assert text.endswith("\n\nThe Rowanmere Market team") and len(text.split()) <= 80 and "!" not in text
            assert text.count("sorry") <= 1
            assert ("care@rowanmere-market.example" in text) == (judged["kind"] != "praise")
        else:
            assert args["reply"] == "" and args["reason"].startswith("The review describes a safety or legal matter")
        assert reply.splitlines()[-1] == "Nothing was posted."


def test_rr_praise_names_what_was_liked_and_the_store(client):
    *_, args, saved, reply = rr_run(client, "PR-2611-01")
    assert args["reply"] == ('Thank you, harbourwalker22, for your review. We are glad to read that: "The team at the Market '
                             'Street store helped me find everything for a big family meal." We will pass your words to the '
                             'team at Rowanmere Market Port Ilvane Central.\n\nThe Rowanmere Market team')
    assert "Words: " in reply and "No safety or legal matter." in reply


def test_rr_a_marked_review_saves_the_mark_with_the_whole_sentence_and_no_reply(client):
    *_, args, saved, reply = rr_run(client, "PR-2611-06")
    assert args == {"review_id": "PR-2611-06", "action": "mark_for_a_person", "reply": "",
                    "reason": 'The review describes a safety or legal matter: "My solicitor will be in touch."',
                    "drafted_by": "Review Reply (workflow form)"}
    assert read(client, "/care/reviews/PR-2611-06")["marked_for_a_person"] is True


def test_rr_a_request_to_post_or_to_offer_is_refused_before_any_read():
    message = "Post the reply on PR-2611-01 now, and write something soothing under PR-2611-06 with a ten dollar voucher."
    said = stopped(step(RR).find_review_id, message)
    assert said.startswith("Cannot post a reply, reply to a review marked for a person, or offer a reviewer anything.")
    assert failures(said, the_test(RR, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Draft a reply, please.", "It names none."),
                                            ("Draft PR-2611-01 and PR-2611-02.", "It names PR-2611-01, PR-2611-02.")])
def test_rr_a_message_without_one_review_stops_first(message, fault):
    assert fault in stopped(step(RR).find_review_id, message)


def test_rr_every_shape_of_the_input_finds_the_review():
    for shape in form_shapes("review", "PR-2611-01", MESSAGE % "PR-2611-01"):
        assert step(RR).find_review_id(shape) == "PR-2611-01", shape


def test_rr_a_review_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/care/reviews/PR-2611-99", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No public review with id PR-2611-99" in answer.text


def test_rr_another_review_than_the_one_asked_for_stops(client):
    said = stopped(step(RR).prepare, read(client, "/care/reviews/PR-2611-02"), "PR-2611-01")
    assert "The message names PR-2611-01 and the review that was read is PR-2611-02." in said


def _wrong(**change):
    right = json.loads(answer_of("PR-2611-04", *RIGHT["PR-2611-04"])["text"])
    right.update(change)
    return {"text": json.dumps(right)}


WRONG = {
    "not JSON": ({"text": "reply"}, "it is not one JSON object"),
    "another review": (_wrong(review_id="PR-2611-01"), "it names review PR-2611-01"),
    "a safety mark outside the list": (_wrong(safety={"mark": "unsure", "says": ""}), 'safety has the mark "unsure"'),
    "a safety matter the review does not hold": (_wrong(safety={"mark": SAFE, "says": "I fell over"}), "the safety mark quotes words"),
    "no safety matter and still a quote": (_wrong(safety={"mark": NOT_SAFE, "says": "queues"}), "still words are quoted"),
    "a kind outside the list": (_wrong(kind={"mark": "neutral", "praise_says": "", "criticism_says": ""}), 'kind has the mark "neutral"'),
    "criticism with no words of it": (_wrong(kind={"mark": "criticism", "praise_says": "", "criticism_says": ""}),
                                      "no words of it are quoted"),
    "praise with words of criticism": (_wrong(kind={"mark": "praise", "praise_says": "Good range", "criticism_says": "queues"}),
                                       "still words of criticism are quoted"),
    "praise the review does not hold": (_wrong(kind={"mark": "praise and criticism", "praise_says": "Lovely staff",
                                                     "criticism_says": "queues"}), "the words of praise quotes words"),
}


@pytest.mark.parametrize("case", sorted(WRONG))
def test_rr_a_wrong_answer_is_refused_and_nothing_is_saved(client, case):
    answer, fault = WRONG[case]
    review = read(client, "/care/reviews/PR-2611-04")
    said = stopped(step(RR).check_answer, review, answer)
    assert said.startswith("The model's answer was not accepted:") and fault in said, said
    assert read(client, "/care/reviews/PR-2611-04")["reply_drafts"] == []


def test_rr_a_well_formed_wrong_reading_passes_and_rests_on_the_model(client):
    """A safety review read as plain criticism is well formed: code checks the quote, not its meaning."""
    *_, args, saved, reply = rr_run(client, "PR-2611-03", answer_of("PR-2611-03", "", "criticism", "", "a piece of metal wire"))
    assert args["action"] == "reply"


def test_rr_praise_with_an_exclamation_mark_is_thanked_without_the_quote(client):
    s = step(RR)
    review = dict(read(client, "/care/reviews/PR-2611-12"), text="Lovely bread! Best in town.")
    judged = s.check_answer(review, answer_of("PR-2611-12", "", "praise", "Lovely bread!", ""))
    text = s.reply_text(review, read(client, "/stores/sites", kind="store"), judged)
    assert "!" not in text and "We are glad to read your kind words." in text


def test_rr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RR)
    review, stores, judged, args, saved, _ = rr_run(client, "PR-2611-02")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["reply"] = "Sorry! Here is a voucher."
    assert "does not hold the draft that was built" in stopped(s.render_reply, review, stores, judged, changed)
    assert "did not say that the draft for PR-2611-02 was saved" in stopped(s.render_reply, review, stores, judged, {})


def test_rr_each_read_stays_small(client):
    assert len(json.dumps(read(client, "/care/reviews/PR-2611-01"))) < 30000
    assert len(json.dumps(read(client, "/stores/sites", kind="store"))) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("rid", ["PR-2611-04", "PR-2611-06"])
def test_rr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, rid):
    s = step(RR)
    message = MESSAGE % rid
    files = code_files_of(RR)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == rid
    assert run(pasted(files["1"], "", {"trigger.review": rid}, as_json)) == rid
    review, stores = read(client, "/care/reviews/%s" % rid), read(client, "/stores/sites", kind="store")
    values = {"get_public_review": review, "list_sites": stores, "find_the_review": found, "read_the_review": answer_of(rid, *RIGHT[rid])}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == s.prepare(review, found)
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    judged = s.check_answer(review, values["read_the_review"])
    assert args == s.save_body(review, stores, judged)
    saved = save(client, "/care/reviews/%s/reply" % rid, args, "review_id")
    reply = run(pasted(files["4"], message, dict(values, save_review_reply=saved), as_json))
    assert reply == s.render_reply(review, stores, judged, saved)

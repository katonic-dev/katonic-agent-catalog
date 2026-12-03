"""The workflow of Course Evaluation Summary: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. No model runs here: a test plays the model's part with
the right answer and with wrong answers.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "course-evaluation-summary"
if AG not in FORMS:
    pytest.skip("the workflow folder of Course Evaluation Summary is not next to this copy of the university", allow_module_level=True)

CASES = ("CEV-5801", "CEV-5802", "CEV-5803", "CEV-5804", "CEV-5805")
UNKNOWN = "CEV-5899"
FIELD = "evaluation_id"
NOTHING = "Nothing was saved."

# The right theme of each comment: the theme of its first sentence.
THEME = {"CMT-58011": "ET-1", "CMT-58012": "ET-2", "CMT-58013": "ET-3", "CMT-58014": "ET-4", "CMT-58015": "ET-5",
         "CMT-58021": "ET-3", "CMT-58022": "ET-2", "CMT-58023": "ET-6",
         "CMT-58041": "ET-3", "CMT-58043": "ET-1", "CMT-58044": "ET-2",
         "CMT-58051": "ET-3", "CMT-58052": "ET-4", "CMT-58053": "ET-5"}


def message(ident: str) -> str:
    return "Summarise course evaluation %s." % ident


def case_path(ident: str) -> str:
    return "/records/evaluations/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/records/evaluations/%s/summaries" % ident


def right_answer(case: dict) -> str:
    """The model's right answer, as the text it gives: each comment's theme, with its first sentence's words."""
    s = step(AG)
    comments = [{"comment_id": c["id"], "theme": THEME[c["id"]], "words": s.first_sentence(c["text"]).rstrip(".!?")}
                for c in case["added_by_the_university"]["comments_to_theme"]]
    return json.dumps({"evaluation_id": case["id"], "comments": comments})


def ag_run(client, sent: str, answer=None):
    """One run of the workflow on this university, with the model's part played by answer (the right one when None)."""
    s = step(AG)
    asked = s.find_evaluation(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    question = s.prepare(case, asked)
    answer = answer if answer is not None else right_answer(case)
    judged = s.check_answer(case, answer)
    args = json.loads(json.dumps(s.save_body(case, judged)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, question, args, saved, s.render_reply(case, judged, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, question, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, case_path(ident))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_rule_row_is_the_systems_sentence_and_a_row_follows_for_each_theme(client, ident):
    case, question, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_university"]["measures"]
    rules = args["rows"][:len(measures)]
    assert [r["item"] for r in rules] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in rules] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in rules] == [" ".join(m["sentence"].split()) for m in measures]
    assert [r["item"][:4] for r in args["rows"][len(measures):]] == ["ET-1", "ET-2", "ET-3", "ET-4", "ET-5", "ET-6"]
    table = rows_of(reply)
    assert len(table) == len(measures) + 6 and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_the_question_holds_the_themes_and_the_comments_to_summarise_and_nothing_else(client):
    case, question, *_ = ag_run(client, message("CEV-5804"))
    assert set(question) == {"evaluation_id", "themes", "comments"}
    assert [c["id"] for c in question["comments"]] == ["CMT-58041", "CMT-58043", "CMT-58044"]
    assert "emails" not in json.dumps(question) and "mean" not in json.dumps(question)


def test_a_comment_is_themed_by_its_first_sentence_and_quoted_from_it(client):
    *_, args, saved, reply = ag_run(client, message("CEV-5801"))
    teaching = args["rows"][5 + 2]
    assert teaching["item"] == "ET-3 Teaching" and teaching["source"] == "CMT-58013" and teaching["mark"] == "raised"
    assert '"The lectures explained recursion clearly"' in teaching["what_the_records_show"]
    assert "slides" not in reply and args["rows"][-1] == {"item": "ET-6 Rooms and equipment", "what_the_records_show": "No comment raises it.",
                                                         "source": "-", "mark": "not raised"}


def test_withheld_results_quote_nothing_and_the_model_gets_no_comment(client):
    case, question, args, saved, reply = ag_run(client, message("CEV-5803"))
    assert question["comments"] == []
    assert all(r["mark"] == "withheld" and r["what_the_records_show"] == "The comments are withheld under CE-1."
               for r in args["rows"][5:])
    assert "CMT-5803" not in reply and "studio" not in reply.lower().replace("studio practice", "")


def test_a_comment_that_names_a_person_is_never_quoted(client):
    *_, args, saved, reply = ag_run(client, message("CEV-5804"))
    assert "never answered" not in reply and "emails" not in reply
    assert all("CE-4" in line or line.startswith("| 4 |") for line in reply.splitlines() if "CMT-58042" in line)
    assert "To settle first: CE-4, the comments that name a person." in args["summary"]


def test_a_comment_that_fits_no_theme_has_its_own_last_row(client):
    s = step(AG)
    case = read(client, case_path("CEV-5802"))
    answer = json.loads(right_answer(case))
    answer["comments"][2]["theme"] = "none"
    *_, args, saved, reply = ag_run(client, message("CEV-5802"), json.dumps(answer))
    assert args["rows"][-1]["item"] == "No theme fits" and args["rows"][-1]["source"] == "CMT-58023"
    assert s.proposal(case) == args["proposal"]


def _changed(case, change):
    answer = json.loads(right_answer(case))
    change(answer)
    return json.dumps(answer)


@pytest.mark.parametrize("change, fault", [
    (lambda a: a.update(evaluation_id="CEV-5802"), "it names evaluation CEV-5802 and the evaluation read is CEV-5801"),
    (lambda a: a["comments"][0].update(theme="ET-9"), 'it gives CMT-58011 the theme "ET-9"'),
    (lambda a: a["comments"].append(dict(a["comments"][0])), "it gives CMT-58011 twice"),
    (lambda a: a["comments"].append({"comment_id": "CMT-58042", "theme": "ET-3", "words": "never answered"}),
     "it gives CMT-58042, which is not a comment to summarise"),
    (lambda a: a["comments"].pop(), "it gives no theme for CMT-58015"),
    (lambda a: a["comments"][2].update(words="The slides were sometimes missing"),
     "it quotes words for CMT-58013 that its first sentence does not hold letter for letter"),
    (lambda a: a["comments"][1].update(words="ok"), "it quotes fewer than 3 or more than 200 characters for CMT-58012"),
], ids=["another evaluation", "a theme not in the list", "a comment twice", "a comment not given", "a comment left out",
        "words from the second sentence", "too few words"])
def test_a_wrong_answer_is_refused_and_nothing_is_saved(client, change, fault):
    s = step(AG)
    case = s.checked_read(read(client, case_path("CEV-5801")))
    said = stopped(s.check_answer, case, _changed(case, change))
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING)


@pytest.mark.parametrize("answer", ["no JSON here", "[1, 2]", '{"evaluation_id": "CEV-5801"}'])
def test_an_answer_that_is_not_one_object_with_comments_is_refused(client, answer):
    s = step(AG)
    case = s.checked_read(read(client, case_path("CEV-5801")))
    assert "it is not one JSON object with a list of comments" in stopped(s.check_answer, case, answer)


def test_an_answer_the_code_cannot_see_is_wrong_passes(client):
    """What still rests on the model: CMT-58011 given ET-5 with words from its first sentence is a well-formed answer.
    It passes every check, and the comment then sits in the wrong row."""
    s = step(AG)
    case = s.checked_read(read(client, case_path("CEV-5801")))
    judged = s.check_answer(case, _changed(case, lambda a: a["comments"][0].update(theme="ET-5")))
    assert judged["CMT-58011"][0] == "ET-5"


def test_an_answer_handed_on_as_a_dict_that_holds_the_text_is_read(client):
    s = step(AG)
    case = s.checked_read(read(client, case_path("CEV-5801")))
    assert s.check_answer(case, {"text": right_answer(case)})["CMT-58013"][0] == "ET-3"


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_evaluation(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "CEV-5801", message("CEV-5801"), FIELD + ": CEV-5801", FIELD + " CEV-5801", '{"%s": "CEV-5801"}' % FIELD,
    message("cev-5801"), message("CEV-5801") + "\n" + FIELD + ": CEV-5801",
], ids=["bare", "sentence", "field colon", "field space", "form JSON", "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_evaluation(sent) == "CEV-5801"


@pytest.mark.parametrize("sent, fault", [
    (message("CEV-5801") + " and CEV-5802", "it names CEV-5801 and CEV-5802."),
    ("Summarise it, please.", "The message names no evaluation."),
    ("", "The message names no evaluation."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_evaluation, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("CEV-5801")), "CEV-5802")
    assert "The message names CEV-5802 and the evaluation that was read is CEV-5801." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("CEV-5801"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "CEV-5801")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({"CE-1": "x"}))
    assert "lacks comments_to_theme" in changed_with(lambda w: w.pop("comments_to_theme"))
    assert "the measures are" in changed_with(lambda w: w["measures"].pop(3))
    assert "which that rule does not give" in changed_with(lambda w: w["measures"][4].update(standing="withheld"))
    assert "the themes are not" in changed_with(lambda w: w["themes"].pop())
    withheld = read(client, case_path("CEV-5803"))
    withheld["added_by_the_university"]["comments_to_theme"] = [{"id": "CMT-58031", "text": "x"}]
    assert "CE-1 is withheld and it still gives comments" in stopped(s.checked_read, withheld, "CEV-5803")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, question, args, saved, _ = ag_run(client, message("CEV-5801"))
    judged = s.check_answer(case, right_answer(case))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the evaluation summary that was built" in stopped(s.render_reply, case, judged, changed)
    assert "did not say that the evaluation summary of CEV-5801 was saved" in stopped(
        s.render_reply, case, judged, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["CEV-5801", "CEV-5803"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    """The model's answer is pasted bare, as the text it gives."""
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_evaluation(sent)
    case = read(client, case_path(found))
    given = {"get_course_evaluation_review": case, "find_the_evaluation": found}
    question = json.loads(run(pasted(files["2"], sent, given, as_json)))
    assert question == s.prepare(case, found)
    answer = right_answer(case)
    args = json.loads(run(pasted(files["3"].replace("$n_theme_the_comments", answer), sent, given, as_json)))
    assert args == s.save_body(case, s.check_answer(case, answer))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["4"].replace("$n_theme_the_comments", answer), sent,
                       dict(given, save_course_evaluation_summary=saved), as_json))
    assert reply == s.render_reply(case, s.check_answer(case, answer), saved)

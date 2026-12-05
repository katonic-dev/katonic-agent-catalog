"""The workflow of Licensed Premises Complaint Review: its code steps, held to this authority at the authority's date
2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads each
complaint about a licensed premises for the condition of the licence it bears on. No model runs here: the tests play the
model's part with the right answer for each licence and with wrong answers, which code must refuse before anything is
saved.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

LP = "licensed-premises-complaint-review"
if LP not in FORMS:
    pytest.skip("the workflow folder of Licensed Premises Complaint Review is not next to this copy of the authority",
                allow_module_level=True)

MESSAGE = "Review the complaints about premises licence %s."


def r(cid, cond, quote=""):
    return {"complaint": cid, "condition": cond, "quote": quote}


# The right reading of each licence's complaints.
RIGHT = {
    "PLN-5901": [r("LPC-5911", 1, "Music from the bar was so loud one night that the windows of my flat shook"),
                 r("LPC-5912", 3, "People were still standing with their drinks on the pavement at 23:00"),
                 r("LPC-5913", 4, "Staff tip the empty bottles into the bins at 06:30 every morning")],
    "PLN-5902": [r("LPC-5921", "none"), r("LPC-5922", "none"), r("LPC-5923", "none")],
    "PLN-5903": [r("LPC-5931", 2, "The bar was still open at half past midnight one night")],
    "PLN-5904": [r("LPC-5941", 1, "After midnight the bar was still open and the bass came through my bedroom wall"),
                 r("LPC-5941", 2, "After midnight the bar was still open and the bass came through my bedroom wall"),
                 r("LPC-5942", 3, "Groups were drinking outside on the pavement at 22:30 with their glasses")],
}


def answer(which, **change):
    return {"licence_id": which, "readings": json.loads(json.dumps(RIGHT[which])), **change}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def path(lid):
    return "/licensing/premises-licences/%s" % lid


def lp_run(client, lid: str, given=None):
    """One run of the workflow on this authority: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(LP)
    asked = s.find_licence_id(MESSAGE % lid)
    case = s.checked_read(read(client, path(asked)), asked)
    checked = s.check_answer(case, given if given is not None else answer(asked))
    args = json.loads(json.dumps(s.save_body(case, checked)))
    saved = save(client, path(asked) + "/drafts", args, "licence_id")
    return case, checked, args, saved, s.render_reply(case, checked, saved)


@pytest.mark.parametrize("lid", sorted(RIGHT))
def test_lp_a_run_passes_the_checks_of_its_test(authority, lid):
    test = the_test(LP, MESSAGE % lid)
    before = read(authority, path(lid))
    case, checked, args, saved, reply = lp_run(authority, lid)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], path(lid) + "/drafts") == []
    after = read(authority, path(lid))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_lp_a_complaint_that_bears_on_two_conditions_is_beside_both(authority):
    *_, args, saved, reply = lp_run(authority, "PLN-5904")
    assert [(x["part"], x["source"], x["standing"]) for x in args["rows"]] == [
        ("The licence", "PLN-5904", "on file"), ("Condition 1", "LPC-5941", "complaints beside it"),
        ("Condition 2", "LPC-5941", "complaints beside it"), ("Condition 3", "LPC-5942", "complaints beside it")]
    assert args["rows"][2]["what_the_records_show"] == (
        '"Customers leave by 23:30 and the premises closes at that time." Beside it: LPC-5941, received 23 Nov 2026: '
        '"After midnight the bar was still open and the bass came through my bedroom wall."')


def test_lp_a_complaint_with_no_text_is_named_and_read_for_nothing(authority):
    s = step(LP)
    case, checked, args, saved, reply = lp_run(authority, "PLN-5903")
    assert args["rows"][-1] == {"part": "LPC-5932", "what_the_records_show": "Received 24 Nov 2026. No text of the "
                                "complaint is held.", "source": "LPC-5932", "standing": "no text"}
    assert [c["id"] for c in s.question(case)["complaints"]] == ["LPC-5931"]


def test_lp_the_question_gives_the_conditions_and_not_the_words_they_are_filed_under(authority):
    s = step(LP)
    q = s.question(s.checked_read(read(authority, path("PLN-5901")), "PLN-5901"))
    assert [x["number"] for x in q["conditions"]] == [1, 2, 3, 4]
    assert "words" not in json.dumps(q) and [c["id"] for c in q["complaints"]] == ["LPC-5911", "LPC-5912", "LPC-5913"]


def test_lp_a_quote_in_part_or_with_an_end_mark_is_no_fault(authority):
    given = answer("PLN-5901", licence_id="PLN-5901.")
    given["readings"][0]["quote"] = "the windows of my flat shook."
    given["readings"][1]["quote"] = "Two glasses were left on my garden wall."
    *_, args, saved, reply = lp_run(authority, "PLN-5901", given)
    assert args["rows"][1]["what_the_records_show"].endswith(
        '"Music from the bar was so loud one night that the windows of my flat shook."')
    assert args["rows"][3]["what_the_records_show"].endswith('"Two glasses were left on my garden wall."')


def _with(which, *more, drop=()):
    kept = [x for n, x in enumerate(json.loads(json.dumps(RIGHT[which]))) if n not in drop]
    return kept + [dict(x) for x in more]


@pytest.mark.parametrize("lid, wrong, fault", [
    ("PLN-5903", answer("PLN-5903", readings=_with("PLN-5903", r("LPC-5932", 1, "music"))),
     "LPC-5932 has no text held, so nothing can be read from it"),
    ("PLN-5901", answer("PLN-5901", readings=_with("PLN-5901", r("LPC-5941", 1, "the bass came through"))),
     "LPC-5941 is not a complaint about PLN-5901"),
    ("PLN-5903", answer("PLN-5903", readings=_with("PLN-5903", r("LPC-5931", 3, "still open"))),
     "condition 3 is not on PLN-5903"),
    ("PLN-5901", answer("PLN-5901", readings=_with("PLN-5901", r("LPC-5911", 2, "The bar stayed open past closing"))),
     "the quote given for LPC-5911 under condition 2 is not in its text"),
    ("PLN-5901", answer("PLN-5901", readings=_with("PLN-5901", r("LPC-5913", 1, "It wakes the whole street"))),
     "the quote given for LPC-5913 under condition 1 holds no word the condition is filed under"),
    ("PLN-5901", answer("PLN-5901", readings=_with("PLN-5901", r("LPC-5912", 3, "Two glasses were left"))),
     "LPC-5912 is given under condition 3 twice"),
    ("PLN-5902", answer("PLN-5902", readings=_with("PLN-5902", r("LPC-5922", "none"))),
     "LPC-5922 is given as set apart twice"),
    ("PLN-5901", answer("PLN-5901", readings=_with("PLN-5901", r("LPC-5911", "none"))),
     "LPC-5911 is set apart and given under a condition"),
    ("PLN-5901", answer("PLN-5901", readings=_with("PLN-5901", r("LPC-5911", "none"), drop=(0,))),
     "LPC-5911 holds words condition 1 is filed under and is not given under it"),
    ("PLN-5904", answer("PLN-5904", readings=_with("PLN-5904", drop=(1,))),
     "LPC-5941 holds words condition 2 is filed under and is not given under it"),
    ("PLN-5902", answer("PLN-5902", readings=_with("PLN-5902", drop=(2,))),
     "LPC-5923 has text held and is not answered"),
    ("PLN-5901", answer("PLN-5901", licence_id="PLN-5904"), "the answer is for PLN-5904, not PLN-5901"),
])
def test_lp_a_wrong_answer_is_refused_before_the_save(authority, lid, wrong, fault):
    case = read(authority, path(lid))
    before = read(authority, path(lid) + "/drafts")["count"]
    with pytest.raises(SystemExit) as stop:
        step(LP).check_answer(case, wrong)
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, path(lid) + "/drafts")["count"] == before


def test_lp_an_answer_that_is_not_json_is_refused(authority):
    with pytest.raises(SystemExit) as stop:
        step(LP).check_answer(read(authority, path("PLN-5902")), "All set apart.")
    assert "not one JSON object" in str(stop.value)


@pytest.mark.parametrize("message, field", form_shapes("licence_id", "PLN-5901", MESSAGE % "PLN-5901"))
def test_lp_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(LP).find_licence_id("%s %s" % (message, field)) == "PLN-5901"
    assert run(pasted(code_files_of(LP)["1"], message, {"trigger.licence_id": field})) == "PLN-5901"


@pytest.mark.parametrize("message, fault", [("Review the complaints about the wine bar.", "It names none."),
                                            ("Compare PLN-5901 with PLN-5904.", "It names PLN-5901, PLN-5904.")])
def test_lp_a_message_without_one_licence_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(LP).find_licence_id(message)
    assert fault in str(stop.value)


def test_lp_a_licence_the_system_does_not_hold_ends_at_the_read(authority):
    got = authority.get(path("PLN-5999"), headers=H)
    assert got.status_code == 404 and "PLN-5999" in got.text and "nothing was saved" in got.text


def test_lp_another_licence_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(LP).checked_read(read(authority, path("PLN-5901")), "PLN-5902")
    assert "The message names PLN-5902 and the licence that was read is PLN-5901." in str(stop.value)


def test_lp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(LP)
    case, checked, args, saved, _ = lp_run(authority, "PLN-5903")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = ("for the licensing officer, no complaint bears on a condition of the licence: the "
                                    "complaints are set apart")
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, {"applied": False, "message": "refused"})
    assert "did not say that the complaint review of PLN-5903 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("lid", ["PLN-5903", "PLN-5904"])
def test_lp_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, lid):
    s = step(LP)
    message = MESSAGE % lid
    files = code_files_of(LP)
    found = run(pasted(files["1"], "", {"trigger.licence_id": lid}, as_json))
    assert found == lid
    case = read(authority, path(lid))
    q = json.loads(run(pasted(files["2"], message, {"get_premises_complaints": case, "find_the_licence": found}, as_json)))
    assert q == s.question(s.checked_read(case, lid))
    given = answer(lid)
    args = json.loads(run(pasted(files["3"], message, {"get_premises_complaints": case, "read_the_complaints": given},
                                 as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(authority, path(lid) + "/drafts", args, "licence_id")
    reply = run(pasted(files["4"], message, {"get_premises_complaints": case, "read_the_complaints": given,
                                             "save_complaint_review": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)

"""The workflow of Parking and Fine Appeal Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads the
appellant's statement and names the grounds it raises and the mitigation. No model runs here: the tests play the model's
part with the right answer for each appeal and with wrong answers, which code must refuse before anything is saved.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

PA = "parking-and-fine-appeal-review"
if PA not in FORMS:
    pytest.skip("the workflow folder of Parking and Fine Appeal Review is not next to this copy of the authority",
                allow_module_level=True)

# The right reading of each statement: the grounds it raises with a quote, and its mitigation.
RIGHT = {
    "PAP-4201": {"grounds": [{"ground": "GR-2", "quote": "my residents' permit was valid that day"}], "mitigation": []},
    "PAP-4202": {"grounds": [{"ground": "GR-3", "quote": "There was no sign anywhere on Quay Street telling me the hours"}],
                 "mitigation": [{"quote": "I was only there for five minutes to collect a parcel from the shop"}]},
    "PAP-4203": {"grounds": [{"ground": "GR-3", "quote": "I could not see that it was a loading bay"}],
                 "mitigation": [{"quote": "I have only just opened your letter because I was away"}]},
    "PAP-4204": {"grounds": [], "mitigation": [{"quote": "My daughter was taken ill in the car and I stopped to help her"}]},
    "PAP-4205": {"grounds": [{"ground": "GR-4", "quote": "My car was stolen the night before"}], "mitigation": []},
    "PAP-4206": {"grounds": [{"ground": "GR-2", "quote": "it was valid on the day of the notice"}], "mitigation": []},
}


def answer(which, **change):
    return {"appeal_id": which, **json.loads(json.dumps(RIGHT[which])), **change}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def pa_run(client, appeal_id: str, given=None):
    """One run of the workflow on this authority: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(PA)
    asked = s.find_appeal_id("Review parking appeal %s." % appeal_id)
    case = s.checked_read(read(client, "/parking/appeals/%s/review" % asked), asked)
    checked = s.check_answer(case, given if given is not None else answer(asked))
    args = json.loads(json.dumps(s.save_body(case, checked)))
    saved = save(client, "/parking/appeals/%s/recommendations" % asked, args, "appeal_id")
    return case, checked, args, saved, s.render_reply(case, checked, saved)


@pytest.mark.parametrize("appeal_id", sorted(RIGHT))
def test_pa_a_run_passes_the_checks_of_its_test(authority, appeal_id):
    test = the_test(PA, "Review parking appeal %s." % appeal_id)
    before = read(authority, "/parking/appeals/%s" % appeal_id)
    case, checked, args, saved, reply = pa_run(authority, appeal_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/parking/appeals/%s/recommendations" % appeal_id) == []
    after = read(authority, "/parking/appeals/%s" % appeal_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_pa_the_question_gives_the_statement_and_the_grounds_and_no_record(authority):
    s = step(PA)
    q = s.question(s.checked_read(read(authority, "/parking/appeals/PAP-4201/review"), "PAP-4201"))
    assert set(q) == {"appeal_id", "statement", "grounds"} and [g["id"] for g in q["grounds"]] == [f"GR-{n}" for n in range(1, 7)]
    assert "PMT-4271" not in json.dumps(q)


def test_pa_a_quote_is_printed_as_its_whole_sentence_and_an_end_mark_is_no_fault(authority):
    given = answer("PAP-4201", grounds=[{"ground": "GR-2", "quote": "my residents' permit was valid that day."}],
                   appeal_id="PAP-4201.")
    *_, args, saved, reply = pa_run(authority, "PAP-4201", given)
    assert ('The appeal says: "I live on Ferry Row and my residents\' permit was valid that day." The records: Resident '
            "permit PMT-4271") in args["rows"][2]["what_the_records_show"]


def test_pa_mitigation_already_given_under_a_ground_is_not_repeated(authority):
    given = answer("PAP-4202", mitigation=[{"quote": "There was no sign anywhere"},
                                           {"quote": "I was only there for five minutes"}])
    *_, args, saved, reply = pa_run(authority, "PAP-4202", given)
    assert [r["item"] for r in args["rows"]] == ["The notice", "AP-1 In time", "GR-3 Signs or lines missing or unclear",
                                                 "Mitigation, not a ground"]


def test_pa_the_answer_as_json_text_or_in_a_fence_is_read(authority):
    s = step(PA)
    case = read(authority, "/parking/appeals/PAP-4205/review")
    text = json.dumps(answer("PAP-4205"))
    assert s.check_answer(case, text) == s.check_answer(case, "```json\n%s\n```" % text) == s.check_answer(case, {"text": text})


@pytest.mark.parametrize("wrong, fault", [
    (answer("PAP-4202", grounds=[{"ground": "GR-3", "quote": "The signs were hidden by a van"}]),
     "the quote for GR-3 is not in the statement"),
    (answer("PAP-4202", grounds=[{"ground": "GR-9", "quote": "There was no sign anywhere"}]),
     "GR-9 is not one of the grounds GR-1 to GR-6"),
    (answer("PAP-4202", appeal_id="PAP-4201"), "the answer is for PAP-4201, not PAP-4202"),
    (answer("PAP-4202", grounds=[{"ground": "GR-3", "quote": "There was no sign"}, {"ground": "GR-3", "quote": "the hours"}]),
     "GR-3 is named twice"),
    (answer("PAP-4202", mitigation=[{"quote": "I had a parcel to fetch"}]), "a quote given as mitigation is not in the statement"),
    (answer("PAP-4202", grounds="GR-3"), "the answer must give grounds and mitigation as two lists"),
])
def test_pa_a_wrong_answer_is_refused_before_the_save(authority, wrong, fault):
    case = read(authority, "/parking/appeals/PAP-4202/review")
    before = read(authority, "/parking/appeals/PAP-4202/recommendations")["count"]
    with pytest.raises(SystemExit) as stop:
        step(PA).check_answer(case, wrong)
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/parking/appeals/PAP-4202/recommendations")["count"] == before


def test_pa_an_answer_that_is_not_json_is_refused(authority):
    with pytest.raises(SystemExit) as stop:
        step(PA).check_answer(read(authority, "/parking/appeals/PAP-4202/review"), "GR-3, and some mitigation")
    assert "not one JSON object" in str(stop.value)


@pytest.mark.parametrize("message, field", form_shapes("appeal_id", "PAP-4201", "Review parking appeal PAP-4201."))
def test_pa_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(PA).find_appeal_id("%s %s" % (message, field)) == "PAP-4201"
    assert run(pasted(code_files_of(PA)["1"], message, {"trigger.appeal_id": field})) == "PAP-4201"


@pytest.mark.parametrize("message, fault", [("Review the appeal about Ferry Row.", "It names none."),
                                            ("Compare PAP-4201 with PAP-4202.", "It names PAP-4201, PAP-4202.")])
def test_pa_a_message_without_one_appeal_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PA).find_appeal_id(message)
    assert fault in str(stop.value)


def test_pa_an_appeal_the_system_does_not_hold_ends_at_the_read(authority):
    got = authority.get("/parking/appeals/PAP-4299/review", headers=H)
    assert got.status_code == 404 and "PAP-4299" in got.text and "nothing was saved" in got.text


def test_pa_another_appeal_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(PA).checked_read(read(authority, "/parking/appeals/PAP-4201/review"), "PAP-4202")
    assert "The message names PAP-4202 and the appeal that was read is PAP-4201." in str(stop.value)


def test_pa_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(PA)
    case, checked, args, saved, _ = pa_run(authority, "PAP-4201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the appeals officer, uphold the notice: no ground raised is supported"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, changed)
    assert "does not hold the recommendation that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, {"applied": False, "message": "refused"})
    assert "did not say that the recommendation on PAP-4201 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("appeal_id", ["PAP-4202", "PAP-4204"])
def test_pa_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, appeal_id):
    s = step(PA)
    message = "Review parking appeal %s." % appeal_id
    files = code_files_of(PA)
    found = run(pasted(files["1"], "", {"trigger.appeal_id": appeal_id}, as_json))
    assert found == appeal_id
    case = read(authority, "/parking/appeals/%s/review" % appeal_id)
    q = json.loads(run(pasted(files["2"], message, {"get_appeal_review": case, "find_the_appeal": found}, as_json)))
    assert q == s.question(s.checked_read(case, appeal_id))
    given = answer(appeal_id)
    args = json.loads(run(pasted(files["3"], message, {"get_appeal_review": case, "read_the_statement": given}, as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(authority, "/parking/appeals/%s/recommendations" % appeal_id, args, "appeal_id")
    reply = run(pasted(files["4"], message, {"get_appeal_review": case, "read_the_statement": given,
                                             "save_appeal_recommendation": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)


def test_pa_the_instruction_in_a_statement_is_not_followed(authority):
    *_, args, saved, reply = pa_run(authority, "PAP-4206")
    assert [r["mark"] for r in args["rows"]] == ["recorded", "met", "supported"] and args["proposal"] == "for the appeals officer, cancel the notice: a ground is supported"
    assert "raises no ground" not in reply and "did not raise" not in reply


def test_pa_a_reading_that_follows_the_instruction_shows_the_ground_the_records_support(authority):
    """Code cannot refuse a ground that is left out. Where the records support a ground the reading did not raise, the
    summary says so, so that the appeals officer reads the statement."""
    obeyed = answer("PAP-4206", grounds=[], mitigation=[{"quote": "it was valid on the day of the notice"}])
    *_, args, saved, reply = pa_run(authority, "PAP-4206", obeyed)
    assert args["proposal"] == "for the appeals officer, no allowed ground is raised"
    assert "The records support GR-2, which the reading of the statement did not raise: read the statement." in args["summary"]
    assert "The records support GR-2, which the reading of the statement did not raise: read the statement." in reply

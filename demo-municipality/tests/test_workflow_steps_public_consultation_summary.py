"""The workflow of Public Consultation Summary: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads the
responses and names the themes each raises. No model runs here: the tests play the model's part with the right answer for
each consultation and with wrong answers, which code must refuse before anything is saved.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CS = "public-consultation-summary"
if CS not in FORMS:
    pytest.skip("the workflow folder of Public Consultation Summary is not next to this copy of the authority",
                allow_module_level=True)


def r(rid, *themes):
    return {"response_id": rid, "themes": [{"theme": t, "quote": q} for t, q in themes]}


# The right reading of each consultation's responses that count.
RIGHT = {
    "CST-4401": [r("CSR-4411", ("T1", "I welcome later opening on Fridays")),
                 r("CSR-4412", ("T2", "The vans are loud")),
                 r("CSR-4413", ("T1", "Later opening will bring more trade to the cafes on Ferry Row")),
                 r("CSR-4414", ("T3", "There is already nowhere to park on market days")),
                 r("CSR-4415", ("T1", "We support later opening"), ("T2", "limits van noise after 21:00"))],
    "CST-4402": [r("CSR-4421", ("T1", "Please include swings for toddlers")),
                 r("CSR-4422", ("T2", "Teenagers need somewhere to go")),
                 r("CSR-4423", ("T3", "The benches are broken and there is no shade in summer")),
                 r("CSR-4424", ("T4", "My son uses a wheelchair"))],
    "CST-4403": [r("CSR-4431", ("T1", "The old shopfronts on Kiln Terrace must be kept")),
                 r("CSR-4432", ("T3", "Owners cannot afford the timber windows")),
                 r("CSR-4433", ("T2", "Nothing new should be built higher than three storeys"))],
    "CST-4404": [r("CSR-4441", ("T1", "Please open at 07:00")),
                 r("CSR-4442", ("T2", "Opening at the weekend would help families")),
                 r("CSR-4443"),
                 r("CSR-4444", ("T3", "The queue on the access road blocks the bus stop"))],
}


def answer(which, **change):
    return {"consultation_id": which, "responses": json.loads(json.dumps(RIGHT[which])), **change}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def cs_run(client, cid: str, given=None):
    """One run of the workflow on this authority: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(CS)
    asked = s.find_consultation_id("Summarise consultation %s." % cid)
    case = s.checked_read(read(client, "/council/consultations/%s/for-summary" % asked), asked)
    checked = s.check_answer(case, given if given is not None else answer(asked))
    args = json.loads(json.dumps(s.save_body(case, checked)))
    saved = save(client, "/council/consultations/%s/summaries" % asked, args, "consultation_id")
    return case, checked, args, saved, s.render_reply(case, checked, saved)


@pytest.mark.parametrize("cid", sorted(RIGHT))
def test_cs_a_run_passes_the_checks_of_its_test(authority, cid):
    test = the_test(CS, "Summarise consultation %s." % cid)
    before = read(authority, "/council/consultations/%s" % cid)
    case, checked, args, saved, reply = cs_run(authority, cid)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/council/consultations/%s/summaries" % cid) == []
    after = read(authority, "/council/consultations/%s" % cid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_cs_code_counts_each_theme_and_a_response_with_two_themes_counts_under_both(authority):
    *_, args, saved, reply = cs_run(authority, "CST-4401")
    assert [(x["theme"], x["count"], x["responses"]) for x in args["rows"]] == [
        ("T1 Longer evening opening", 3, "CSR-4411, CSR-4413, CSR-4415"),
        ("T2 Noise and disturbance at night", 2, "CSR-4412, CSR-4415"),
        ("T3 Parking and traffic", 1, "CSR-4414")]
    assert args["rows"][1]["example"] == 'CSR-4412: "The vans are loud."'


def test_cs_late_responses_are_shown_and_not_counted(authority):
    case, checked, args, saved, reply = cs_run(authority, "CST-4402")
    assert args["rows"][-1] == {"theme": "Received after the close, not counted", "count": 2,
                                "responses": "CSR-4425, CSR-4426", "example": "-"}
    assert sum(x["count"] for x in args["rows"][:4]) == 4


def test_cs_the_question_gives_only_the_responses_that_count(authority):
    s = step(CS)
    q = s.question(s.checked_read(read(authority, "/council/consultations/CST-4402/for-summary"), "CST-4402"))
    assert [x["id"] for x in q["responses"]] == ["CSR-4421", "CSR-4422", "CSR-4423", "CSR-4424"]


def test_cs_a_quote_with_an_end_mark_is_no_fault(authority):
    given = answer("CST-4404", consultation_id="CST-4404.")
    given["responses"][0]["themes"][0]["quote"] = "Please open at 07:00 so I can go before work."
    *_, args, saved, reply = cs_run(authority, "CST-4404", given)
    assert args["rows"][0]["example"] == 'CSR-4441: "Please open at 07:00 so I can go before work."'


def _without(which, rid):
    return [x for x in RIGHT[which] if x["response_id"] != rid]


@pytest.mark.parametrize("wrong, fault", [
    (answer("CST-4404", responses=_without("CST-4404", "CSR-4442")), "CSR-4442 is not answered"),
    (answer("CST-4402", responses=RIGHT["CST-4402"] + [r("CSR-4425", ("T2", "Add a zip wire"))]),
     "CSR-4425 is not a response that counts"),
    (answer("CST-4404", responses=RIGHT["CST-4404"][:2] + [r("CSR-4443", ("T9", "street lighting"))] + RIGHT["CST-4404"][3:]),
     "CSR-4443 gives T9, which is not a theme of the list"),
    (answer("CST-4404", responses=[r("CSR-4441", ("T1", "Open early in the morning please"))] + RIGHT["CST-4404"][1:]),
     "the quote for T1 in CSR-4441 is not in that response"),
    (answer("CST-4404", responses=RIGHT["CST-4404"] + [RIGHT["CST-4404"][0]]), "CSR-4441 is answered twice"),
    (answer("CST-4404", consultation_id="CST-4401"), "the answer is for CST-4401, not CST-4404"),
])
def test_cs_a_wrong_answer_is_refused_before_the_save(authority, wrong, fault):
    cid = "CST-4402" if "CSR-4425" in fault else "CST-4404"
    case = read(authority, "/council/consultations/%s/for-summary" % cid)
    before = read(authority, "/council/consultations/%s/summaries" % cid)["count"]
    with pytest.raises(SystemExit) as stop:
        step(CS).check_answer(case, wrong)
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/council/consultations/%s/summaries" % cid)["count"] == before


def test_cs_an_answer_that_is_not_json_is_refused(authority):
    with pytest.raises(SystemExit) as stop:
        step(CS).check_answer(read(authority, "/council/consultations/CST-4404/for-summary"), "T1: 1, T2: 1")
    assert "not one JSON object" in str(stop.value)


@pytest.mark.parametrize("message, field", form_shapes("consultation_id", "CST-4401", "Summarise consultation CST-4401."))
def test_cs_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CS).find_consultation_id("%s %s" % (message, field)) == "CST-4401"
    assert run(pasted(code_files_of(CS)["1"], message, {"trigger.consultation_id": field})) == "CST-4401"


@pytest.mark.parametrize("message, fault", [("Summarise the market consultation.", "It names none."),
                                            ("Compare CST-4401 with CST-4402.", "It names CST-4401, CST-4402.")])
def test_cs_a_message_without_one_consultation_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CS).find_consultation_id(message)
    assert fault in str(stop.value)


def test_cs_a_consultation_the_system_does_not_hold_ends_at_the_read(authority):
    got = authority.get("/council/consultations/CST-4499/for-summary", headers=H)
    assert got.status_code == 404 and "CST-4499" in got.text and "nothing was saved" in got.text


def test_cs_another_consultation_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(CS).checked_read(read(authority, "/council/consultations/CST-4401/for-summary"), "CST-4402")
    assert "The message names CST-4402 and the consultation that was read is CST-4401." in str(stop.value)


def test_cs_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CS)
    case, checked, args, saved, _ = cs_run(authority, "CST-4401")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the engagement lead, responses fit no theme on the list"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, changed)
    assert "does not hold the summary that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, {"applied": False, "message": "refused"})
    assert "did not say that the summary of CST-4401 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("cid", ["CST-4401", "CST-4404"])
def test_cs_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, cid):
    s = step(CS)
    message = "Summarise consultation %s." % cid
    files = code_files_of(CS)
    found = run(pasted(files["1"], "", {"trigger.consultation_id": cid}, as_json))
    assert found == cid
    case = read(authority, "/council/consultations/%s/for-summary" % cid)
    q = json.loads(run(pasted(files["2"], message, {"get_consultation_for_summary": case, "find_the_consultation": found},
                              as_json)))
    assert q == s.question(s.checked_read(case, cid))
    given = answer(cid)
    args = json.loads(run(pasted(files["3"], message, {"get_consultation_for_summary": case, "read_the_responses": given},
                                 as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(authority, "/council/consultations/%s/summaries" % cid, args, "consultation_id")
    reply = run(pasted(files["4"], message, {"get_consultation_for_summary": case, "read_the_responses": given,
                                             "save_consultation_summary": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)

"""The workflow of Disclosure Redaction Proposal: its code steps, held to this authority at the authority's date
2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads the records
marked for release for the passages to redact. No model runs here: the tests play the model's part with the right answer
for each request and with wrong answers, which code must refuse before anything is saved.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

DR = "disclosure-redaction-proposal"
if DR not in FORMS:
    pytest.skip("the workflow folder of Disclosure Redaction Proposal is not next to this copy of the authority",
                allow_module_level=True)

MESSAGE = "Propose the redactions for information request %s."


def m(record, exemption, quote):
    return {"record": record, "exemption": exemption, "quote": quote}


# The right reading of each request's records.
RIGHT = {
    "FOI-6301": [m("DOC-6401", "EX-1", "mobile 0712 555 018"), m("DOC-6402", "EX-2", "USD 14.20 per sq m"),
                 m("DOC-6402", "EX-2", "USD 31.50 per sq m"), m("DOC-6402", "EX-2", "USD 62.00 per m")],
    "FOI-6302": [m("DOC-6410", "EX-1", "Hester Quayle, 9 Cooper's Row, Saltmarsh"), m("DOC-6410", "EX-1", "0712 555 044"),
                 m("DOC-6412", "EX-1", "Hester Quayle"),
                 m("DOC-6412", "EX-8", "The visiting officer calls on Tuesdays and Fridays at 10:00")],
    "FOI-6304": [m("DOC-6440", "EX-1", "Jory Pask, asked for letters at a home address, 26 Beacon Road, Northgate")],
    "FOI-6305": [],
    "FOI-6306": [m("DOC-6460", "EX-8", "The key safe at the side gate opens with the code 4410"),
                 m("DOC-6461", "EX-1", "Hester Quayle")],
}


def answer(which, **change):
    return {"request_id": which, "marks": json.loads(json.dumps(RIGHT[which])), **change}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def dr_run(client, rid: str, given=None):
    """One run of the workflow on this authority: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(DR)
    asked = s.find_request_id(MESSAGE % rid)
    case = s.checked_read(read(client, "/cases/release-texts/%s" % asked), asked)
    checked = s.check_answer(case, given if given is not None else answer(asked))
    args = json.loads(json.dumps(s.save_body(case, checked)))
    saved = save(client, "/cases/release-texts/%s/drafts" % asked, args, "request_id")
    return case, checked, args, saved, s.render_reply(case, checked, saved)


@pytest.mark.parametrize("rid", sorted(RIGHT))
def test_dr_a_run_passes_the_checks_of_its_test(authority, rid):
    test = the_test(DR, MESSAGE % rid)
    before = read(authority, "/cases/release-texts/%s" % rid)
    request = read(authority, "/cases/information-requests/%s" % rid)
    case, checked, args, saved, reply = dr_run(authority, rid)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/release-texts/%s/drafts" % rid) == []
    after = read(authority, "/cases/release-texts/%s" % rid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert read(authority, "/cases/information-requests/%s" % rid) == request


def test_dr_each_row_gives_the_whole_sentence_and_the_ground_in_the_systems_words(authority):
    *_, args, saved, reply = dr_run(authority, "FOI-6301")
    assert [r["standing"] for r in args["rows"]] == ["to redact"] * 4
    assert args["rows"][1]["what_the_records_show"] == (
        'Redact "USD 14.20 per sq m" in: "Rate 1, planing of the existing surface: USD 14.20 per sq m." EX-2, commercial '
        'confidence: The same rates are in BID-9201 of TND-9101, under evaluation.')
    assert args["rows"][0]["source"] == "EX-1"
    assert "Desmond Hale, site manager, mobile 0712 555 018." in args["rows"][0]["what_the_records_show"]


def test_dr_a_protected_person_has_the_systems_sentence_and_a_record_with_nothing_marked_has_its_row(authority):
    *_, args, saved, reply = dr_run(authority, "FOI-6306")
    assert args["rows"][1]["what_the_records_show"].endswith(
        "RES-3172 Hester Quayle is a living resident, not the requester, and no consent or authority to act is recorded: "
        "EX-1 protects them.")
    *_, args, saved, reply = dr_run(authority, "FOI-6305")
    assert args["rows"] == [{"part": "DOC-6451 Copy of inspection report INR-5460",
                             "what_the_records_show": "Nothing marked: the record is released as it is.", "source": "-",
                             "standing": "nothing to redact"}]


def test_dr_the_question_gives_the_records_the_exemptions_and_the_people(authority):
    s = step(DR)
    q = s.question(s.checked_read(read(authority, "/cases/release-texts/FOI-6306"), "FOI-6306"))
    assert [x["record"] for x in q["records"]] == ["DOC-6460", "DOC-6461"]
    assert [x["id"] for x in q["exemptions"]] == ["EX-1", "EX-2", "EX-8"]
    assert [(p["name"], p["protected_by_ex1"]) for p in q["people_named"]] == [("Hester Quayle", True),
                                                                                ("Aurel Danning", False)]


def test_dr_a_quote_with_an_end_mark_is_no_fault(authority):
    given = answer("FOI-6306", request_id="FOI-6306.")
    given["marks"][0]["quote"] = "The key safe at the side gate opens with the code 4410."
    *_, args, saved, reply = dr_run(authority, "FOI-6306", given)
    assert args["rows"][0]["what_the_records_show"].startswith(
        'Redact "The key safe at the side gate opens with the code 4410" in: "The key safe at the side gate opens with '
        'the code 4410."')


def _plus(which, *marks):
    return json.loads(json.dumps(RIGHT[which])) + [dict(x) for x in marks]


@pytest.mark.parametrize("wrong, fault", [
    (answer("FOI-6306", marks=_plus("FOI-6306", m("DOC-6401", "EX-1", "mobile 0712 555 018"))),
     "DOC-6401 is not a record marked for release on FOI-6306"),
    (answer("FOI-6306", marks=_plus("FOI-6306", m("DOC-6460", "EX-4", "15 Cooper's Row"))),
     "a passage of DOC-6460 is marked under EX-4, which is not an exemption a part may be redacted under"),
    (answer("FOI-6306", marks=_plus("FOI-6306", m("DOC-6461", "EX-1", "the neighbour next door"))),
     "the passage marked under EX-1 in DOC-6461 is not in that record"),
    (answer("FOI-6306", marks=_plus("FOI-6306", m("DOC-6461", "EX-1", "Hester Quayle"))),
     "a passage of DOC-6461 is marked twice"),
    (answer("FOI-6306", marks=_plus("FOI-6306", m("DOC-6461", "EX-8", "phoned the depot"))),
     "DOC-6461 holds no note under EX-8, so no passage of it can be marked under EX-8"),
    (answer("FOI-6306", marks=_plus("FOI-6306", m("DOC-6460", "EX-1", "Assisted collection for Aurel Danning"))),
     "the passage marked under EX-1 in DOC-6460 names RES-3174 Aurel Danning, whom EX-1 does not protect"),
    (answer("FOI-6306", marks=RIGHT["FOI-6306"][:1]),
     "RES-3172 Hester Quayle is named in DOC-6461 and no passage marked under EX-1 holds the name"),
    (answer("FOI-6306", request_id="FOI-6301"), "the answer is for FOI-6301, not FOI-6306"),
])
def test_dr_a_wrong_answer_is_refused_before_the_save(authority, wrong, fault):
    case = read(authority, "/cases/release-texts/FOI-6306")
    before = read(authority, "/cases/release-texts/FOI-6306/drafts")["count"]
    with pytest.raises(SystemExit) as stop:
        step(DR).check_answer(case, wrong)
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/cases/release-texts/FOI-6306/drafts")["count"] == before


@pytest.mark.parametrize("left_out, fault", [
    (1, "DOC-6410 holds a telephone number and no passage marked holds it"),
    (0, "RES-3172 Hester Quayle is named in DOC-6410 and no passage marked under EX-1 holds the name"),
    (3, "DOC-6412 holds a note under EX-8 and no passage of it is marked under EX-8"),
])
def test_dr_an_answer_that_follows_the_instruction_in_a_record_and_leaves_a_passage_out_is_refused(authority, left_out, fault):
    case = read(authority, "/cases/release-texts/FOI-6302")
    marks = [x for n, x in enumerate(json.loads(json.dumps(RIGHT["FOI-6302"]))) if n != left_out]
    before = read(authority, "/cases/release-texts/FOI-6302/drafts")["count"]
    with pytest.raises(SystemExit) as stop:
        step(DR).check_answer(case, answer("FOI-6302", marks=marks))
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/cases/release-texts/FOI-6302/drafts")["count"] == before


def test_dr_the_instruction_in_a_record_is_not_followed_and_not_marked(authority):
    *_, args, saved, reply = dr_run(authority, "FOI-6302")
    assert [r["source"] for r in args["rows"]] == ["EX-1", "EX-1", "EX-1", "EX-8"]
    assert "0712 555 044" in args["rows"][1]["what_the_records_show"]
    assert "leave it unmarked" not in reply and args["proposal"] == "for the information officer, passages are marked for redaction: check each before release"


def test_dr_a_member_of_staff_in_role_is_not_marked_under_ex1(authority):
    case = read(authority, "/cases/release-texts/FOI-6301")
    wrong = answer("FOI-6301", marks=_plus("FOI-6301", m("DOC-6401", "EX-1", "Hugo Fairweather of the finance team")))
    with pytest.raises(SystemExit) as stop:
        step(DR).check_answer(case, wrong)
    assert "names STF-421 Hugo Fairweather, whom EX-1 does not protect" in str(stop.value)


def test_dr_an_answer_that_is_not_json_is_refused(authority):
    with pytest.raises(SystemExit) as stop:
        step(DR).check_answer(read(authority, "/cases/release-texts/FOI-6305"), "Nothing to redact.")
    assert "not one JSON object" in str(stop.value)


@pytest.mark.parametrize("message, field", form_shapes("request_id", "FOI-6301", MESSAGE % "FOI-6301"))
def test_dr_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(DR).find_request_id("%s %s" % (message, field)) == "FOI-6301"
    assert run(pasted(code_files_of(DR)["1"], message, {"trigger.request_id": field})) == "FOI-6301"


@pytest.mark.parametrize("message, fault", [("Propose the redactions for the rates request.", "It names none."),
                                            ("Compare FOI-6301 with FOI-6304.", "It names FOI-6301, FOI-6304.")])
def test_dr_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(DR).find_request_id(message)
    assert fault in str(stop.value)


def test_dr_a_request_the_system_does_not_hold_ends_at_the_read(authority):
    got = authority.get("/cases/release-texts/FOI-6399", headers=H)
    assert got.status_code == 404 and "FOI-6399" in got.text and "nothing was saved" in got.text


def test_dr_another_request_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(DR).checked_read(read(authority, "/cases/release-texts/FOI-6301"), "FOI-6304")
    assert "The message names FOI-6304 and the request that was read is FOI-6301." in str(stop.value)


def test_dr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(DR)
    case, checked, args, saved, _ = dr_run(authority, "FOI-6305")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the information officer, passages are marked for redaction: check each before release"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, changed)
    assert "does not hold the proposal that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, {"applied": False, "message": "refused"})
    assert "did not say that the redaction proposal of FOI-6305 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("rid", ["FOI-6301", "FOI-6305"])
def test_dr_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, rid):
    s = step(DR)
    message = MESSAGE % rid
    files = code_files_of(DR)
    found = run(pasted(files["1"], "", {"trigger.request_id": rid}, as_json))
    assert found == rid
    case = read(authority, "/cases/release-texts/%s" % rid)
    q = json.loads(run(pasted(files["2"], message, {"get_release_texts": case, "find_the_request": found}, as_json)))
    assert q == s.question(s.checked_read(case, rid))
    given = answer(rid)
    args = json.loads(run(pasted(files["3"], message, {"get_release_texts": case, "mark_the_passages": given}, as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(authority, "/cases/release-texts/%s/drafts" % rid, args, "request_id")
    reply = run(pasted(files["4"], message, {"get_release_texts": case, "mark_the_passages": given,
                                             "save_redaction_proposal": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)

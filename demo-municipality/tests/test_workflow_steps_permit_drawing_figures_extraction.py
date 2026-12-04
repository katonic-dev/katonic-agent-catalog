"""The workflow of Permit Drawing Figures Extraction: its code steps, held to this authority at the authority's date
2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads the figures
off the drawing sheets. No model runs here: the tests play the model's part with the right answer for each application
and with wrong answers, which code must refuse before anything is saved.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

DF = "permit-drawing-figures-extraction"
if DF not in FORMS:
    pytest.skip("the workflow folder of Permit Drawing Figures Extraction is not next to this copy of the authority",
                allow_module_level=True)

MESSAGE = "Read the figures off the drawings of building permit application %s."


def f(fid, value=None, sheet=None, quote=None):
    if value is None:
        return {"figure": fid, "shown": False}
    return {"figure": fid, "shown": True, "value": value, "sheet": sheet, "quote": quote}


# The right reading of each application's sheets.
RIGHT = {
    "BPA-5301": [f("F-1", 400, "A-100", "The plot area is 400 sq m"), f("F-2", 252, "A-100", "has a footprint of 252 sq m"),
                 f("F-3", 11.4, "A-300", "Ridge height 11.4 m above finished ground level"),
                 f("F-4", 3, "A-300", "Three storeys"),
                 f("F-5", 3.0, "A-100", "The building stands 3.0 m back from the front boundary on Tannery Yard"),
                 f("F-6", 0.8, "A-100", "the east side setback is 0.8 m"),
                 f("F-7", 6, "A-100", "Six parking spaces are shown in the rear court")],
    "BPA-5302": [f("F-1", 375, "A-101", "Plot area 375 sq m"), f("F-2", 150, "A-101", "the footprint after the work is 150 sq m"),
                 f("F-3", 7.2, "A-301", "Height to the ridge 7.2 m"), f("F-4", 2, "A-301", "The extension is two storeys"),
                 f("F-5", 6.0, "A-101", "Front setback 6.0 m"), f("F-6", 1.5, "A-101", "north 1.5 m"),
                 f("F-7", 2, "A-101", "Two parking spaces on the drive")],
    "BPA-5303": [f("F-1", 200, "A-102", "Plot area 200 sq m"), f("F-2", 118, "A-102", "The footprint of 118 sq m is unchanged"),
                 f("F-3", 13.1, "A-302", "The ridge of the new roof is 13.1 m above the pavement"),
                 f("F-4", 3, "A-302", "Three storeys after the new roof storey"), f("F-5"), f("F-6"),
                 f("F-7", 0, "A-102", "No parking is provided on the plot (0 spaces)")],
    "BPA-5304": [f("F-1"), f("F-2", 140, "A-103", "The pontoon deck is 140 sq m"),
                 f("F-3", 4.2, "A-303", "The roof is 4.2 m above the water line"), f("F-4", 1, "A-103", "One storey"),
                 f("F-5"), f("F-6"), f("F-7")],
    "BPA-5305": [f("F-1", 1200, "A-104", "Plot area 1,200 sq m"),
                 f("F-2", 900, "A-104", "total footprint after the work 900 sq m"),
                 f("F-3", 8.5, "A-304", "ridge 8.5 m above the yard"), f("F-4", 1, "A-304", "Single storey"),
                 f("F-5", 9.0, "A-104", "Front setback 9.0 m"), f("F-6", 3.5, "A-104", "north 3.5 m"),
                 f("F-7", 20, "A-104", "Twenty parking spaces in the yard")],
}


def answer(which, **change):
    return {"application_id": which, "figures": json.loads(json.dumps(RIGHT[which])), **change}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def df_run(client, aid: str, given=None):
    """One run of the workflow on this authority: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(DF)
    asked = s.find_application_id(MESSAGE % aid)
    case = s.checked_read(read(client, "/licensing/permit-drawings/%s" % asked), asked)
    checked = s.check_answer(case, given if given is not None else answer(asked))
    args = json.loads(json.dumps(s.save_body(case, checked)))
    saved = save(client, "/licensing/permit-drawings/%s/drafts" % asked, args, "application_id")
    return case, checked, args, saved, s.render_reply(case, checked, saved)


@pytest.mark.parametrize("aid", sorted(RIGHT))
def test_df_a_run_passes_the_checks_of_its_test(authority, aid):
    test = the_test(DF, MESSAGE % aid)
    before = read(authority, "/licensing/permit-drawings/%s" % aid)
    application = read(authority, "/licensing/building-permit-applications/%s" % aid)
    case, checked, args, saved, reply = df_run(authority, aid)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/licensing/permit-drawings/%s/drafts" % aid) == []
    after = read(authority, "/licensing/permit-drawings/%s" % aid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert read(authority, "/licensing/building-permit-applications/%s" % aid) == application


def test_df_code_sets_each_figure_beside_the_form_and_shows_both_where_they_differ(authority):
    *_, args, saved, reply = df_run(authority, "BPA-5302")
    assert [r["standing"] for r in args["rows"]] == ["same as the form", "same as the form", "differs from the form",
                                                     "same as the form", "not on the form", "not on the form",
                                                     "same as the form"]
    assert args["rows"][2]["what_the_records_show"] == '7.2 m on A-301: "Height to the ridge 7.2 m." The form gives 6.8 m.'
    assert args["rows"][2]["source"] == "A-301"


def test_df_a_figure_not_shown_has_no_sheet(authority):
    *_, args, saved, reply = df_run(authority, "BPA-5304")
    assert args["rows"][0] == {"part": "F-1 plot area", "what_the_records_show": "Not shown on the drawings. The form leaves "
                               "it blank.", "source": "-", "standing": "not shown on the drawings"}


def test_df_the_question_gives_the_sheets_and_not_the_form(authority):
    s = step(DF)
    q = s.question(s.checked_read(read(authority, "/licensing/permit-drawings/BPA-5303"), "BPA-5303"))
    assert [x["sheet"] for x in q["sheets"]] == ["A-102", "A-302"]
    assert [x["id"] for x in q["figures"]] == ["F-1", "F-2", "F-3", "F-4", "F-5", "F-6", "F-7"]
    assert "form" not in json.dumps(q)


def test_df_a_value_as_a_word_or_with_a_comma_and_a_quote_with_an_end_mark_are_no_fault(authority):
    given = answer("BPA-5305", application_id="BPA-5305.")
    given["figures"][0]["value"] = "1,200"
    given["figures"][6]["quote"] = "Twenty parking spaces in the yard."
    *_, args, saved, reply = df_run(authority, "BPA-5305", given)
    assert args["rows"][0]["what_the_records_show"].startswith('1,200 sq m on A-104: "Plot area 1,200 sq m."')
    assert args["rows"][6]["what_the_records_show"].startswith('20 spaces on A-104: "Twenty parking spaces in the yard."')


def _with(which, n, item):
    figs = json.loads(json.dumps(RIGHT[which]))
    figs[n] = item
    return figs


@pytest.mark.parametrize("wrong, fault", [
    (answer("BPA-5304", figures=RIGHT["BPA-5304"][:-1]), "F-7 is not answered"),
    (answer("BPA-5304", figures=RIGHT["BPA-5304"] + [f("F-9")]), "F-9 is not a figure of the list"),
    (answer("BPA-5304", figures=RIGHT["BPA-5304"] + [f("F-1")]), "F-1 is answered twice"),
    (answer("BPA-5304", figures=_with("BPA-5304", 1, f("F-2", 140, "A-100", "The pontoon deck is 140 sq m"))),
     "F-2 gives sheet A-100, which is not a sheet of BPA-5304"),
    (answer("BPA-5304", figures=_with("BPA-5304", 2, f("F-3", 4.2, "A-303", "The roof is 4.2 m high"))),
     "the quote for F-3 is not on sheet A-303"),
    (answer("BPA-5304", figures=_with("BPA-5304", 2, f("F-3", 4.5, "A-303", "The roof is 4.2 m above the water line"))),
     "the value 4.5 for F-3 is not a number the quote gives"),
    (answer("BPA-5304", application_id="BPA-5301"), "the answer is for BPA-5301, not BPA-5304"),
])
def test_df_a_wrong_answer_is_refused_before_the_save(authority, wrong, fault):
    case = read(authority, "/licensing/permit-drawings/BPA-5304")
    before = read(authority, "/licensing/permit-drawings/BPA-5304/drafts")["count"]
    with pytest.raises(SystemExit) as stop:
        step(DF).check_answer(case, wrong)
    assert fault in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/licensing/permit-drawings/BPA-5304/drafts")["count"] == before


def test_df_an_answer_that_is_not_json_is_refused(authority):
    with pytest.raises(SystemExit) as stop:
        step(DF).check_answer(read(authority, "/licensing/permit-drawings/BPA-5304"), "F-2: 140, F-3: 4.2")
    assert "not one JSON object" in str(stop.value)


@pytest.mark.parametrize("message, field", form_shapes("application_id", "BPA-5301", MESSAGE % "BPA-5301"))
def test_df_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(DF).find_application_id("%s %s" % (message, field)) == "BPA-5301"
    assert run(pasted(code_files_of(DF)["1"], message, {"trigger.application_id": field})) == "BPA-5301"


@pytest.mark.parametrize("message, fault", [("Read the figures off the pontoon drawings.", "It names none."),
                                            ("Compare BPA-5301 with BPA-5302.", "It names BPA-5301, BPA-5302.")])
def test_df_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(DF).find_application_id(message)
    assert fault in str(stop.value)


def test_df_an_application_the_system_does_not_hold_ends_at_the_read(authority):
    got = authority.get("/licensing/permit-drawings/BPA-5399", headers=H)
    assert got.status_code == 404 and "BPA-5399" in got.text and "nothing was saved" in got.text


def test_df_another_application_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(DF).checked_read(read(authority, "/licensing/permit-drawings/BPA-5301"), "BPA-5302")
    assert "The message names BPA-5302 and the application that was read is BPA-5301." in str(stop.value)


def test_df_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(DF)
    case, checked, args, saved, _ = df_run(authority, "BPA-5301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the building control officer, figures are not shown on the drawings: ask the applicant"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, changed)
    assert "does not hold the draft that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, checked, {"applied": False, "message": "refused"})
    assert "did not say that the figure draft of BPA-5301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("aid", ["BPA-5301", "BPA-5304"])
def test_df_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, aid):
    s = step(DF)
    message = MESSAGE % aid
    files = code_files_of(DF)
    found = run(pasted(files["1"], "", {"trigger.application_id": aid}, as_json))
    assert found == aid
    case = read(authority, "/licensing/permit-drawings/%s" % aid)
    q = json.loads(run(pasted(files["2"], message, {"get_permit_drawings": case, "find_the_application": found}, as_json)))
    assert q == s.question(s.checked_read(case, aid))
    given = answer(aid)
    args = json.loads(run(pasted(files["3"], message, {"get_permit_drawings": case, "read_the_drawings": given}, as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(authority, "/licensing/permit-drawings/%s/drafts" % aid, args, "application_id")
    reply = run(pasted(files["4"], message, {"get_permit_drawings": case, "read_the_drawings": given,
                                             "save_drawing_figures": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)

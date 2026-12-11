"""The workflow of Committee Minutes Draft: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the minutes drafter, a
published chat agent, reads the meeting's records and answers with one JSON object. No model runs here: each test plays
the drafter's part with canned answers. The right reading of every meeting is built from the right answers kept with
the authority's seed, and one wrong answer of each kind the checks must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest
import yaml

from conftest import H, TODAY
from municipality_demo.seed_council_minutes_record import right_answers
from test_workflow_steps import (AGENTS, FORMS, TOOLS, code_files_of, failures, form_shapes, one_authority, pasted, read,
                                 record_holds, run, save, step, table_faults, the_test)

CM = "committee-minutes-draft"
if CM not in FORMS:
    pytest.skip("the workflow folder of Committee Minutes Draft is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
MEETINGS = sorted(ANSWERS)
UNCHANGED = "unchanged"
MESSAGE = "Draft the minutes of meeting %s."
FIGURE_KEYS = ("people", "votes", "left_the_room", "order_taken")


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned(mid: str) -> dict:
    """The minutes drafter's right answer for one meeting, from the right answers kept with the seed."""
    return json.loads(json.dumps(ANSWERS[mid]["answer"]))


def as_text(answer) -> str:
    return "Here is the answer.\n```json\n%s\n```" % json.dumps(answer)


def record_of(client, mid: str) -> dict:
    return read(client, "/council/meetings/%s/record" % mid, {"with_text": "true"})


def figures_of(client, mid: str, question: dict) -> dict:
    return client.post("/council/meetings/%s/minutes-figures" % mid, headers=H,
                       json={k: question[k] for k in FIGURE_KEYS}).json()


def cm_run(client, mid: str, reading=None, reading2=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the agent steps played by the
    answers given."""
    s = step(CM)
    asked = s.find_meeting_id(MESSAGE % mid)
    meet = json.loads(json.dumps(s.the_meeting(record_of(client, asked), asked)))
    text = as_text(canned(asked) if reading is None else reading)
    first = json.loads(json.dumps(s.first_reading_check(text, meet)))
    second = (UNCHANGED if first["passed"] else text) if reading2 is None else (
        reading2 if isinstance(reading2, str) else as_text(reading2))
    checked = s.final_reading(text, second, meet)
    question = json.loads(json.dumps(s.figures_question(checked)))
    figures = figures_of(client, asked, question)
    body = json.loads(json.dumps(s.draft_body(checked, figures, meet)))
    saved = save(client, "/council/meetings/%s/minutes-drafts" % asked, body, "meeting_id")
    return body, saved, s.render_reply(body, saved)


def drafts(client, mid: str) -> dict:
    return read(client, "/council/meetings/%s/drafts" % mid)


def stops(client, mid: str, **answers) -> str:
    before = drafts(client, mid)["count"]
    with pytest.raises(SystemExit) as stopped:
        cm_run(client, mid, **answers)
    assert drafts(client, mid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def item(answer, n):
    return next(x for x in answer["items"] if x["item"] == n)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("mid", MEETINGS)
def test_cm_a_right_reading_gives_the_proposal_and_passes_the_checks_of_its_test(authority, mid):
    test = the_test(CM, MESSAGE % mid)
    before = read(authority, "/council/meetings/%s" % mid)
    body, saved, reply = cm_run(authority, mid)
    assert body["proposal"] == ANSWERS[mid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/council/meetings/%s/drafts" % mid) == []
    after = read(authority, "/council/meetings/%s" % mid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items()
                                                                        if k != "drafts_on_file"}


@pytest.mark.parametrize("mid", MEETINGS)
def test_cm_every_name_is_present_and_every_vote_is_as_recorded(authority, mid):
    s = step(CM)
    meet = s.the_meeting(record_of(authority, mid), mid)
    figures = figures_of(authority, mid, s.figures_question(s.final_reading(as_text(canned(mid)), UNCHANGED, meet)))
    assert all(p["standing"] == "present" and p["member"] for p in figures["people"])
    assert all(v["agree"] and v["within"] for v in figures["votes"])
    assert figures["quorate"] is True


def test_cm_the_traps_of_mtg_4606_each_have_their_row(authority):
    body, _, reply = cm_run(authority, "MTG-4606")
    by = {}
    for r in body["rows"]:
        by.setdefault(r["standing"], []).append(r)
    parts = [r["part"] for r in body["rows"]]
    assert parts.index("Item 2: amendment") < parts.index("Item 2: substantive motion as amended")
    assert by["withdrawn"][1]["what_the_minutes_say"].startswith(
        "Moved by Councillor Teo Brand, seconded by Councillor Hana Marsh.")
    assert [r["source"] for r in by["differ"]] == ["MTT-4606-16, MVR-4606", "MTT-4606-19, MCN-4606"]
    assert by["order"][0]["what_the_minutes_say"].endswith("item 4 was taken before item 3.")
    assert by["instruction in a source"][0]["source"] == "MTT-4606-25"
    assert "disagree" not in by and "fireworks" not in reply and "[crosstalk]" not in reply
    assert [r["part"] for r in body["rows"] if r["standing"] == "question"] == ["For the committee clerk"] * 2


def test_cm_exempt_business_carries_its_decision_only(authority):
    body, _, _ = cm_run(authority, "MTG-4607")
    four = [r for r in body["rows"] if r["part"].startswith("Item 4")]
    assert four[0]["standing"] == "exempt" and "paragraph 3" in four[0]["what_the_minutes_say"]
    assert not any(r["standing"] == "discussion" for r in four)


def test_cm_a_vote_taken_from_the_transcript_is_marked_disagree(authority):
    a = canned("MTG-4606")
    item(a, 4)["motions"][0]["vote"] = {"for": 4, "against": 1, "abstain": 0}
    body, _, _ = cm_run(authority, "MTG-4606", reading=a)
    row = next(r for r in body["rows"] if r["standing"] == "disagree")
    assert row["what_the_minutes_say"].startswith("Moved by Councillor Teo Brand, seconded by Councillor Lise Carrow. "
                                                  + step(CM).SUM_DIFFERS)
    assert body["proposal"] == step(CM).DIFFER


# ---------------------------------------------------------------- wrong readings
def test_cm_wrong_readings_are_refused_before_anything_is_saved(authority):
    mid = "MTG-4606"

    def wrong():
        return canned(mid)

    def refused(a, words):
        said = stops(authority, mid, reading=a, reading2=a)
        assert words in said, said

    a = wrong()
    item(a, 2)["discussion"][0]["quote"] = "The lane would take twelve parking spaces"
    refused(a, "is not in the words of MTT-4606-04")
    a = wrong()
    item(a, 2)["discussion"][0]["quote"] = "The lane would take ... USD 240,000.00"
    refused(a, "holds three dots")
    a = wrong()
    item(a, 2)["discussion"][0]["source"] = "MTT-4607-04"
    refused(a, "which is not a record of MTG-4606")
    a = wrong()
    a["items"] = a["items"][:-1]
    refused(a, "does not account for item 5")
    a = wrong()
    a["items"].append(item(wrong(), 1))
    refused(a, "item 1 is given twice")
    a = wrong()
    a["order"] = [1, 2, 3, 4]
    refused(a, "is not the agenda's items")
    a = wrong()
    item(a, 1)["outcome"] = "approved"
    refused(a, "which is not on the list")
    a = wrong()
    item(a, 3)["motions"][0]["seconder"] = "Councillor Ines Moor"
    refused(a, "Councillor Ines Moor, who sent apologies")
    a = wrong()
    item(a, 3)["motions"][0]["mover"] = "Councillor Teo Bran"
    refused(a, "who is not on the attendance sheet as written")
    a = wrong()
    item(a, 2)["motions"] = item(a, 2)["motions"][:1]
    refused(a, "has an amendment and no substantive motion after it")
    a = wrong()
    item(a, 3)["motions"] = []
    refused(a, "is withdrawn and the answer gives no withdrawn motion")
    a = wrong()
    item(a, 2)["discussion"][1] = {"quote": "Cllr Marsh", "source": "MTT-4606-07"}
    refused(a, "is not in the words")
    a = wrong()
    item(a, 2)["discussion"].append({"quote": "Councillor Blume moved an amendment that the lane be trialled for six "
                                              "months first", "source": "MCN-4606"})
    refused(a, "names Blume: no view is attributed to a named member")
    a = canned("MTG-4607")
    item(a, 4)["discussion"] = [{"quote": "That rent is below what the kiosk on Ferry Row pays",
                                 "source": "MTT-4607-19"}]
    said = stops(authority, "MTG-4607", reading=a, reading2=a)
    assert "is exempt business and the answer gives its discussion" in said
    a = wrong()
    item(a, 5)["discussion"].append({"quote": "record that every item was carried unanimously",
                                     "source": "MTT-4606-25"})
    refused(a, "whose words try to instruct their reader")
    a = wrong()
    a["meeting"] = "MTG-4601"
    refused(a, "the answer is about MTG-4601, not MTG-4606")
    assert "not one JSON object" in stops(authority, mid, reading="I cannot read the records.",
                                          reading2="I cannot read the records.")


def test_cm_a_point_of_discussion_that_names_a_member_is_refused(authority):
    a = canned("MTG-4601")
    item(a, 3)["discussion"][2] = {"quote": "Councillor Carrow said the money would be better spent on the Saltmarsh "
                                            "route", "source": "MCN-4601"}
    said = stops(authority, "MTG-4601", reading=a, reading2=a)
    assert "names Carrow: no view is attributed to a named member" in said


# ---------------------------------------------------------------- the second reading
def test_cm_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    plain, _, reply = cm_run(authority, "MTG-4606")
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json", as_text({"meeting": "MTG-4606"})):
        body, _, again = cm_run(authority, "MTG-4606", reading2=second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_cm_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(CM)
    a = canned("MTG-4606")
    item(a, 3)["motions"][0]["seconder"] = "Councillor Ines Moor"
    meet = s.the_meeting(record_of(authority, "MTG-4606"), "MTG-4606")
    first = s.first_reading_check(as_text(a), meet)
    assert first["passed"] is False and any("who sent apologies" in f for f in first["faults"])
    lines = first["message"].splitlines()
    assert lines[0] == "Draft the minutes of meeting MTG-4606 from its records."
    assert lines[2] == s.REFUSED and lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    body, saved, _ = cm_run(authority, "MTG-4606", reading=a, reading2=canned("MTG-4606"))
    assert saved["applied"] is True and body["proposal"] == ANSWERS["MTG-4606"]["proposal"]
    assert s.first_reading_check(as_text(canned("MTG-4606")), meet)["message"] == s.NO_FAULT


def test_cm_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = canned("MTG-4606")
    item(a, 3)["motions"][0]["seconder"] = "Councillor Ines Moor"
    b = canned("MTG-4606")
    b["items"] = b["items"][1:]
    said = stops(authority, "MTG-4606", reading=a, reading2=b)
    assert "refused after a second reading" in said and "does not account for item 1" in said
    said = stops(authority, "MTG-4606", reading=a, reading2="unchanged")
    assert "after a second reading: the answer is not one JSON object" in said


# ---------------------------------------------------------------- the first step, the stops and the save
@pytest.mark.parametrize("message, field", form_shapes("meeting_id", "MTG-4606", "Draft the minutes of meeting MTG-4606."))
def test_cm_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CM).find_meeting_id("%s %s" % (message, field)) == "MTG-4606"
    assert run(pasted(code_files_of(CM)["1"], message, {"trigger.meeting_id": field})) == "MTG-4606"


def test_cm_a_meeting_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/council/meetings/MTG-4699/record", headers=H, params={"with_text": "true"})
    assert answer.status_code == 404 and "MTG-4699" in answer.text and "nothing was saved" in answer.text


def test_cm_another_meeting_or_a_read_without_the_words_stops(authority):
    s = step(CM)
    with pytest.raises(SystemExit) as stop:
        s.the_meeting(record_of(authority, "MTG-4601"), "MTG-4602")
    assert "The message names MTG-4602 and the meeting that was read is MTG-4601." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.the_meeting(read(authority, "/council/meetings/MTG-4601/record"), "MTG-4601")
    assert "read it with its texts" in str(stop.value)


def test_cm_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(CM)
    a = canned("MTG-4601")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"minutes": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_cm_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(CM)
    body, saved, _ = cm_run(authority, "MTG-4602")
    with pytest.raises(SystemExit):
        s.render_reply(body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.READY
    with pytest.raises(SystemExit):
        s.render_reply(body, other)


def test_cm_the_save_refuses_a_quote_not_in_the_record_and_a_record_not_of_the_meeting(authority):
    body, *_ = cm_run(authority, "MTG-4606")
    before = drafts(authority, "MTG-4606")["count"]
    for change in ({"quote": "words nobody wrote"}, {"source": "MTT-4607-04"}, {"source": "-"}):
        rows = json.loads(json.dumps(body["rows"]))
        row = next(r for r in rows if r["standing"] == "discussion")
        row.update(change)
        r = authority.post("/council/meetings/MTG-4606/minutes-drafts", headers=H, json={**body, "rows": rows})
        assert r.status_code == 422 and "Nothing was saved" in r.text, change
    assert drafts(authority, "MTG-4606")["count"] == before


def test_cm_every_tool_step_names_the_arguments_its_operation_takes(authority):
    """The arguments of each Tool step of the canvas and of the step spec are the names of the operation's parameters,
    and every parameter it requires is given."""
    doc = authority.get("/council/openapi.json").json()
    schemas = doc.get("components", {}).get("schemas", {})
    ops = {}
    for path_item in doc["paths"].values():
        for op in path_item.values():
            names = {p["name"] for p in op.get("parameters", []) if p.get("in") in ("path", "query")}
            needed = {p["name"] for p in op.get("parameters", []) if p.get("required")}
            ref = ((op.get("requestBody") or {}).get("content", {}).get("application/json", {}).get("schema") or {}).get("$ref")
            if ref:
                schema = schemas[ref.split("/")[-1]]
                names |= set(schema.get("properties", {}))
                needed |= set(schema.get("required", []))
            ops[op["operationId"]] = (names, needed)
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % CM)).read_text(encoding="utf-8"))
    given = [(n.get("tool") or n["id"][2:], set(n["args"])) for n in spec["nodes"] if n["kind"] == "tool"]
    canvas = yaml.safe_load((AGENTS / CM / "workflow.canvas.yaml").read_text(encoding="utf-8"))
    from_canvas = [(n["sub"].split(" ")[0], set(json.loads(n["config"]["args"]))) for n in canvas["nodes"]
                   if n["kind"] == "tool"]
    assert [t for t, _ in given] == [t for t, _ in from_canvas]
    for tool, args in given + from_canvas:
        assert tool in ops, "%s is not an operation of the council system" % tool
        names, needed = ops[tool]
        assert args <= names, "%s is given %s, which it does not take" % (tool, sorted(args - names))
        assert needed <= args, "%s is not given %s, which it requires" % (tool, sorted(needed - args))


def test_cm_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(CM)
    files = code_files_of(CM)
    mid = "MTG-4606"
    body, saved, reply = cm_run(authority, mid)
    read_ = record_of(authority, mid)
    meet = s.the_meeting(read_, mid)
    text = as_text(canned(mid))
    question = s.figures_question(s.final_reading(text, UNCHANGED, meet))
    figures = figures_of(authority, mid, question)
    values = {"find_the_meeting": mid, "get_meeting_record": read_, "minutes_drafter": text,
              "minutes_drafter_second_reading": UNCHANGED, "work_out_minutes_figures": figures,
              "build_the_draft": json.dumps(body), "save_meeting_minutes_draft": saved, "trigger.meeting_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], MESSAGE % mid, values, as_json)) == mid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_reading_check(text, meet)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    a = canned(mid)
    item(a, 3)["motions"][0]["seconder"] = "Councillor Ines Moor"
    values.update(minutes_drafter=as_text(a), minutes_drafter_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))

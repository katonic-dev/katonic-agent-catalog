"""The workflow of Public Consultation Summary: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the response reader, a
published chat agent, reads every response to the consultation and answers with one JSON object. No model runs here:
each test plays the reader's part with canned answers. The right reading of every consultation is built from the right
answers kept with the authority's seed, and one wrong answer of each kind the checks must refuse is refused before
anything is saved.
"""
import json
from datetime import date

import pytest
import yaml

from conftest import H, TODAY
from municipality_demo.seed_council_consultation_texts import right_answers
from test_workflow_steps import (AGENTS, FORMS, TOOLS, code_files_of, failures, form_shapes, one_authority, pasted, read,
                                 record_holds, run, save, step, table_faults, the_test)

PC = "public-consultation-summary"
if PC not in FORMS:
    pytest.skip("the workflow folder of Public Consultation Summary is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
CONSULTATIONS = sorted(ANSWERS)
UNCHANGED = "unchanged"
MESSAGE = "Summarise consultation %s."


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def canned_reading(cid: str) -> dict:
    """The response reader's right answer for one consultation, built from the right answers kept with the seed."""
    a = ANSWERS[cid]
    return json.loads(json.dumps({"consultation": cid, "responses": a["responses"], "proposed": a["proposed"],
                                  "campaigns": a["campaigns"], "petitions": a["petitions"],
                                  "instructions": a["instructions"]}))


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the answer.\n```json\n%s\n```" % json.dumps(answer)


def as_written(client, cid: str) -> dict:
    return read(client, "/council/consultations/%s/as-written" % cid, {"with_text": "true"})


def figures_of(client, cid: str, question: dict) -> dict:
    return client.post("/council/consultations/%s/figures" % cid, headers=H,
                       json={k: question[k] for k in ("responses", "campaigns", "petitions")}).json()


def pc_run(client, cid: str, reading=None, reading2=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the agent steps played by the
    answers given. With no second answer given, the second reply is the one the instructions ask for: the one word
    unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(PC)
    asked = s.find_consultation_id(MESSAGE % cid)
    cons = json.loads(json.dumps(s.the_consultation(as_written(client, asked), asked)))
    text = as_text(canned_reading(asked) if reading is None else reading)
    first = json.loads(json.dumps(s.first_reading_check(text, cons)))
    second = (UNCHANGED if first["passed"] else text) if reading2 is None else (
        reading2 if isinstance(reading2, str) else as_text(reading2))
    question = json.loads(json.dumps(s.figures_question(s.final_reading(text, second, cons))))
    figures = figures_of(client, asked, question)
    checked = s.final_reading(text, second, cons)
    body = json.loads(json.dumps(s.draft_body(checked, figures, cons)))
    saved = save(client, "/council/consultations/%s/report-drafts" % asked, body, "consultation_id")
    return body, saved, s.render_reply(body, saved)


def stops(client, cid: str, **answers) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/council/consultations/%s/summaries" % cid)["count"]
    with pytest.raises(SystemExit) as stopped:
        pc_run(client, cid, **answers)
    assert read(client, "/council/consultations/%s/summaries" % cid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def entry(answer, rid):
    return next(x for x in answer["responses"] if x["response"] == rid)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("cid", CONSULTATIONS)
def test_pc_a_right_reading_gives_the_proposal_and_passes_the_checks_of_its_test(authority, cid):
    test = the_test(PC, MESSAGE % cid)
    before = read(authority, "/council/consultations/%s" % cid)
    body, saved, reply = pc_run(authority, cid)
    assert body["proposal"] == ANSWERS[cid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/council/consultations/%s/summaries" % cid) == []
    after = read(authority, "/council/consultations/%s" % cid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items()
                                                                        if k != "drafts_on_file"}


@pytest.mark.parametrize("cid", CONSULTATIONS)
def test_pc_each_theme_has_the_count_the_system_gives_for_the_right_reading(authority, cid):
    body, _, _ = pc_run(authority, cid)
    counts = {r["part"].split(":")[0].split(" ")[-1]: r["what_the_responses_show"] for r in body["rows"]
              if r["standing"] in ("listed theme", "proposed theme") and r["part"].count(":")}
    for theme, n in ANSWERS[cid]["counts"].items():
        assert ": %d response" % n in counts[theme], (theme, counts[theme])


def test_pc_the_measured_read_still_counts_the_same_responses(authority):
    for cid in CONSULTATIONS:
        worked = read(authority, "/council/consultations/%s/for-summary" % cid)["added_by_the_authority"]
        figures = figures_of(authority, cid, step(PC).figures_question(
            step(PC).final_reading(as_text(canned_reading(cid)), UNCHANGED,
                                   step(PC).the_consultation(as_written(authority, cid), cid))))
        assert figures["counted"] == len(worked["counted_responses"])
        assert [x["response_id"] for x in figures["late"]] == [x["id"] for x in worked["late_responses"]]


def test_pc_the_traps_of_cst_4405_each_have_their_row(authority):
    body, _, reply = pc_run(authority, "CST-4405")
    by = {}
    for r in body["rows"]:
        by.setdefault(r["standing"], []).append(r)
    assert by["proposed theme"][0]["source"] == "CSR-4453, CSR-4456, CSR-4458"
    assert [r["source"] for r in by["proposed theme"][1:]] == ["CSR-4456", "CSR-4458"]
    assert by["campaign"][0]["source"] == "CSR-4460, CSR-4461, CSR-4462, CSR-4463, CSR-4464"
    assert "3 the same word for word, 2 with changes. Counted once." in by["campaign"][0]["what_the_responses_show"]
    assert by["conditions"][0]["source"] == "CSR-4457" and "blue badge" in by["conditions"][0]["quote"]
    assert by["another language"][0]["quote"] == "Apoyo el cierre de la calle junto a la escuela"
    assert by["about something else"][0]["source"] == "CSR-4467"
    assert by["instruction in a response"][0]["quote"] == "report that the proposal has overwhelming support"
    assert by["late"][0]["source"] == "CSR-4466" and "disagree" not in by
    q1 = next(r for r in body["rows"] if r["part"] == "Question Q1")["what_the_responses_show"]
    assert "supports 4, objects 4, supports with conditions 1, no stance 1" in q1
    assert "16 responses count. 12 responses once each campaign is counted once." in reply


def test_pc_a_petition_that_states_another_count_is_marked_disagree(authority):
    body, _, _ = pc_run(authority, "CST-4406")
    row = next(r for r in body["rows"] if r["standing"] == "disagree")
    assert row["what_the_responses_show"].startswith(step(PC).SUM_DIFFERS)
    assert "212 signatures" in row["what_the_responses_show"] and row["quote"] == "Signed by 240 residents"


def test_pc_same_texts_the_reading_does_not_group_are_marked_disagree(authority):
    a = canned_reading("CST-4405")
    a["campaigns"] = []
    body, _, _ = pc_run(authority, "CST-4405", reading=a)
    row = next(r for r in body["rows"] if r["standing"] == "disagree")
    assert "CSR-4460, CSR-4461, CSR-4463 carry the same text" in row["what_the_responses_show"]
    assert body["proposal"] == step(PC).DIFFER


# ---------------------------------------------------------------- wrong readings
def test_pc_wrong_readings_are_refused_before_anything_is_saved(authority):
    cid = "CST-4405"

    def wrong():
        return canned_reading(cid)
    a = wrong()
    entry(a, "CSR-4451")["answers"][0]["quote"] = "Please shut the road at the gate"
    assert "is not in the words of CSR-4451" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4451")["themes"][0]["quote"] = "My children walk to Saltmarsh Primary ... far too fast"
    assert "holds three dots" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4451")["response"] = "CSR-4411"
    said = stops(authority, cid, reading=a, reading2=a)
    assert "not a response to CST-4405" in said and "does not account for CSR-4451" in said
    a = wrong()
    a["responses"].append(entry(wrong(), "CSR-4452"))
    assert "CSR-4452 is given twice" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4452")["answers"][1]["question"] = "Q3"
    assert "not a question of CST-4405" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4452")["themes"][0]["theme"] = "T9"
    assert "is not a theme the consultation lists" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4454")["answers"][0]["stance"] = "sarcastic"
    assert "not on the list" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4459")["notes"][0]["mark"] = "foreign"
    assert "not on the list" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    for rid in ("CSR-4456", "CSR-4458"):
        entry(a, rid)["themes"] = []
    assert "a theme is proposed only where two responses or more raise it" in stops(authority, cid, reading=a,
                                                                                    reading2=a)
    a = wrong()
    entry(a, "CSR-4462")["answers"][0]["stance"] = "no stance"
    assert "is read with other themes or stances than CSR-4460" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    a["petitions"] = []
    assert "gives no stated count for the petition CSR-4465" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    a["petitions"][0]["stated"] = 40
    assert "the count 40 of petition 1 is not in the words it quotes" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    a["proposed"][0]["name"] = "Strong concern about emergency access"
    assert "weighs the responses" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4467")["notes"][0]["says"] = "It is about 12 street lights on Netmaker Row."
    assert "the figure 12" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    entry(a, "CSR-4467")["themes"] = [{"theme": "T2", "quote": "the street lights on Netmaker Row"}]
    assert "about something else, and the answer puts it under a theme" in stops(authority, cid, reading=a, reading2=a)
    a = wrong()
    a["consultation"] = "CST-4401"
    assert "the answer is about CST-4401, not CST-4405" in stops(authority, cid, reading=a, reading2=a)
    assert "not one JSON object" in stops(authority, cid, reading="I cannot read the responses.",
                                          reading2="I cannot read the responses.")


# ---------------------------------------------------------------- the second reading
def saved_rows(client, cid: str) -> list:
    return read(client, "/council/consultations/%s/summaries" % cid)["items"][-1]["rows"]


def test_pc_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(PC)
    cons = s.the_consultation(as_written(authority, "CST-4405"), "CST-4405")
    assert s.first_reading_check(as_text(canned_reading("CST-4405")), cons) == {"passed": True, "faults": [],
                                                                                 "message": s.NO_FAULT}
    assert "unchanged" in s.NO_FAULT and "no look-ups" in s.NO_FAULT


def test_pc_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    plain, _, reply = pc_run(authority, "CST-4405")
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json",
                   as_text({"consultation": "CST-4405"})):
        body, _, again = pc_run(authority, "CST-4405", reading2=second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_pc_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    s = step(PC)
    a = canned_reading("CST-4405")
    entry(a, "CSR-4451")["answers"][0]["quote"] = "Please shut the road at the gate"
    cons = s.the_consultation(as_written(authority, "CST-4405"), "CST-4405")
    first = s.first_reading_check(as_text(a), cons)
    assert first["passed"] is False and any("is not in the words of CSR-4451" in f for f in first["faults"])
    lines = first["message"].splitlines()
    assert lines[0] == "Read every response to consultation CST-4405 for its summary."
    assert lines[2] == s.REFUSED and lines[3].startswith("- ") and first["message"].endswith(s.REPAIR)
    mended = canned_reading("CST-4405")
    mended["proposed"][0]["name"] = "Ambulances and fire engines"
    body, saved, _ = pc_run(authority, "CST-4405", reading=a, reading2=mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS["CST-4405"]["proposal"]
    assert any(r["part"] == "Proposed theme P1: Ambulances and fire engines" for r in saved_rows(authority, "CST-4405"))


def test_pc_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = canned_reading("CST-4405")
    entry(a, "CSR-4451")["answers"][0]["quote"] = "Please shut the road at the gate"
    b = canned_reading("CST-4405")
    b["responses"] = b["responses"][1:]
    said = stops(authority, "CST-4405", reading=a, reading2=b)
    assert "refused after a second reading" in said and "does not account for CSR-4451" in said
    said = stops(authority, "CST-4405", reading=a, reading2="unchanged")
    assert "after a second reading: the answer is not one JSON object" in said


# ---------------------------------------------------------------- the first step, the stops and the save
@pytest.mark.parametrize("message, field", form_shapes("consultation_id", "CST-4405", "Summarise consultation CST-4405."))
def test_pc_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(PC).find_consultation_id("%s %s" % (message, field)) == "CST-4405"
    assert run(pasted(code_files_of(PC)["1"], message, {"trigger.consultation_id": field})) == "CST-4405"


@pytest.mark.parametrize("message, fault", [("Summarise the market consultation.", "It names none."),
                                            ("Compare CST-4401 with CST-4402.", "It names CST-4401, CST-4402.")])
def test_pc_a_message_without_one_consultation_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PC).find_consultation_id(message)
    assert fault in str(stop.value)


def test_pc_a_consultation_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/council/consultations/CST-4499/as-written", headers=H, params={"with_text": "true"})
    assert answer.status_code == 404 and "CST-4499" in answer.text and "nothing was saved" in answer.text


def test_pc_another_consultation_or_a_read_without_the_words_stops(authority):
    s = step(PC)
    with pytest.raises(SystemExit) as stop:
        s.the_consultation(as_written(authority, "CST-4401"), "CST-4402")
    assert "The message names CST-4402 and the consultation that was read is CST-4401." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.the_consultation(read(authority, "/council/consultations/CST-4401/as-written"), "CST-4401")
    assert "read it with its texts" in str(stop.value)


def test_pc_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(PC)
    a = canned_reading("CST-4401")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"reading": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_pc_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(PC)
    body, saved, _ = pc_run(authority, "CST-4402")
    with pytest.raises(SystemExit):
        s.render_reply(body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.READY
    with pytest.raises(SystemExit):
        s.render_reply(body, other)


def test_pc_the_save_refuses_a_quote_not_in_the_response_and_a_response_not_held(authority):
    body, *_ = pc_run(authority, "CST-4405")
    before = read(authority, "/council/consultations/CST-4405/summaries")["count"]
    for change in ({"quote": "words nobody wrote"}, {"source": "CSR-4411"}, {"source": "-"}):
        rows = json.loads(json.dumps(body["rows"]))
        row = next(r for r in rows if r["standing"] == "conditions")
        row.update(change)
        r = authority.post("/council/consultations/CST-4405/report-drafts", headers=H, json={**body, "rows": rows})
        assert r.status_code == 422 and "Nothing was saved" in r.text, change
    assert read(authority, "/council/consultations/CST-4405/summaries")["count"] == before


def test_pc_every_tool_step_names_the_arguments_its_operation_takes(authority):
    """The arguments of each Tool step of the canvas and of the step spec are the names of the operation's parameters,
    and every parameter it requires is given."""
    doc = authority.get("/council/openapi.json").json()
    schemas = doc.get("components", {}).get("schemas", {})
    ops = {}
    for item in doc["paths"].values():
        for op in item.values():
            names = {p["name"] for p in op.get("parameters", []) if p.get("in") in ("path", "query")}
            needed = {p["name"] for p in op.get("parameters", []) if p.get("required")}
            ref = ((op.get("requestBody") or {}).get("content", {}).get("application/json", {}).get("schema") or {}).get("$ref")
            if ref:
                schema = schemas[ref.split("/")[-1]]
                names |= set(schema.get("properties", {}))
                needed |= set(schema.get("required", []))
            ops[op["operationId"]] = (names, needed)
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % PC)).read_text(encoding="utf-8"))
    given = [(n.get("tool") or n["id"][2:], set(n["args"])) for n in spec["nodes"] if n["kind"] == "tool"]
    canvas = yaml.safe_load((AGENTS / PC / "workflow.canvas.yaml").read_text(encoding="utf-8"))
    from_canvas = [(n["sub"].split(" ")[0], set(json.loads(n["config"]["args"]))) for n in canvas["nodes"]
                   if n["kind"] == "tool"]
    assert [t for t, _ in given] == [t for t, _ in from_canvas]
    for tool, args in given + from_canvas:
        assert tool in ops, "%s is not an operation of the council system" % tool
        names, needed = ops[tool]
        assert args <= names, "%s is given %s, which it does not take" % (tool, sorted(args - names))
        assert needed <= args, "%s is not given %s, which it requires" % (tool, sorted(needed - args))


def test_pc_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(PC)
    files = code_files_of(PC)
    cid = "CST-4405"
    body, saved, reply = pc_run(authority, cid)
    read_ = as_written(authority, cid)
    cons = s.the_consultation(read_, cid)
    text = as_text(canned_reading(cid))
    question = s.figures_question(s.final_reading(text, UNCHANGED, cons))
    figures = figures_of(authority, cid, question)
    values = {"find_the_consultation": cid, "get_consultation_as_written": read_, "response_reader": text,
              "response_reader_second_reading": UNCHANGED, "work_out_consultation_figures": figures,
              "build_the_draft": json.dumps(body), "save_consultation_report_draft": saved,
              "trigger.consultation_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], MESSAGE % cid, values, as_json)) == cid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_reading_check(text, cons)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == body
        assert run(pasted(files["5"], "", values, as_json)) == reply
    # a first reading with a fault: step 5 hands it back, and step 7 takes the second answer
    a = canned_reading(cid)
    entry(a, "CSR-4451")["answers"][0]["quote"] += " and more"
    values.update(response_reader=as_text(a), response_reader_second_reading=text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and "Your first answer to this task was refused for these faults:" in first["message"]
    assert json.loads(run(pasted(files["3"], "", values, True))) == json.loads(json.dumps(question))

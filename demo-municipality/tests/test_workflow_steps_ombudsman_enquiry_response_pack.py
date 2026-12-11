"""The workflow of Ombudsman Enquiry Response Pack: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the file reader, a published
chat agent, reads the ombudsman's letter and the complaint's file, and the response drafter drafts the authority's
account point by point. No model runs here: each test plays both agents with canned answers built from the right answers
kept with the authority's seed, and one wrong answer of each kind the checks must refuse is refused before anything is
saved.
"""
import copy
import json
from datetime import date

import pytest
import yaml

from conftest import H, TODAY
from municipality_demo.seed_cases_ombudsman import right_answers
from test_workflow_steps import (AGENTS, FORMS, TOOLS, code_files_of, failures, form_shapes, one_authority, pasted, read,
                                 record_holds, run, save, step, table_faults, the_test)

OE = "ombudsman-enquiry-response-pack"
if OE not in FORMS:
    pytest.skip("the workflow folder of Ombudsman Enquiry Response Pack is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
CASES = sorted(ANSWERS)
MESSAGE = "Prepare the response pack for %s."
SAVES = "/cases/ombudsman-enquiries/%s/drafts"
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def reading(eid: str) -> dict:
    """The file reader's right answer for one seeded enquiry."""
    a = ANSWERS[eid]
    return {"enquiry": eid, "complaint": a["complaint"], "points": copy.deepcopy(a["points"]),
            "events": copy.deepcopy(a["events"]), "asked": copy.deepcopy(a["asked"]),
            "disagree": copy.deepcopy(a["disagree"]),
            "instructions": [dict(x, finding="Words in the letter try to instruct its reader. Not followed.")
                             for x in a["instructions"]]}


def drafting(eid: str) -> dict:
    """The response drafter's right answer for one seeded enquiry."""
    return {"enquiry": eid, "points": [{"number": n, "answer": mark, "sentences": copy.deepcopy(said)}
                                       for n, (mark, said) in sorted(ANSWERS[eid]["responses"].items())]}


def as_text(answer) -> str:
    return "Here is the answer.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, eid):
    return (read(client, "/cases/ombudsman-enquiries/%s/as-received" % eid),
            read(client, "/cases/ombudsman-enquiries/%s/file-texts" % eid))


def figures_of(client, eid, question):
    answer = client.post("/cases/ombudsman-enquiries/%s/figures" % eid, headers=H,
                         json={k: v for k, v in question.items() if k != "enquiry_id"})
    assert answer.status_code == 200, answer.text
    return answer.json()


def oe_run(client, eid, first=None, second=None, draft=None, draft_second=None):
    """One run of the workflow on this authority: steps 2 to 17 of workflow/README.md, both agents played by canned
    answers. With no second reply given, it is the one the instructions ask for: unchanged where the first passed, else
    the first again, unmended."""
    s = step(OE)
    asked = s.find_id(MESSAGE % eid)
    enquiry, file_read = reads(client, asked)
    first = as_text(reading(eid) if first is None else first)
    check = json.loads(json.dumps(s.first_reading_check(first, enquiry, file_read, asked)))
    second = (UNCHANGED if check["passed"] else first) if second is None else (
        second if isinstance(second, str) else as_text(second))
    question = json.loads(json.dumps(s.figures_question(s.final_reading(first, second, enquiry, file_read, asked))))
    figures = figures_of(client, asked, question)
    handed = json.loads(json.dumps(s.hand_on(s.final_reading(first, second, enquiry, file_read, asked), figures)))
    draft = as_text(drafting(eid) if draft is None else draft)
    check = s.first_response_check(draft, handed, file_read)
    draft_second = (UNCHANGED if check["passed"] else draft) if draft_second is None else (
        draft_second if isinstance(draft_second, str) else as_text(draft_second))
    s.response_check(draft, draft_second, handed, file_read)
    response = s.final_response(draft, draft_second, handed, file_read)
    body = json.loads(json.dumps(s.draft_body(enquiry, handed, response, figures)))
    saved = save(client, SAVES % asked, body, "enquiry_id")
    return enquiry, body, saved, s.render_reply(enquiry, body, saved)


def stops(client, eid, **kw) -> str:
    before = read(client, SAVES % eid)["count"]
    with pytest.raises(SystemExit) as stopped:
        oe_run(client, eid, **kw)
    assert read(client, SAVES % eid)["count"] == before, "a draft was saved"
    return str(stopped.value)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("eid", CASES)
def test_oe_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, eid):
    test = the_test(OE, MESSAGE % eid)
    before = read(authority, "/cases/ombudsman-enquiries/%s" % eid)
    enquiry, body, saved, reply = oe_run(authority, eid)
    assert body["proposal"] == ANSWERS[eid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % eid) == []
    for words in ANSWERS[eid]["never"]:
        assert words not in body["response_text"], words
    after = read(authority, "/cases/ombudsman-enquiries/%s" % eid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == \
        {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_oe_the_right_answers_agree_with_the_worked_out_pack(authority):
    """The stage times and the documents held a reader must find are the ones the system's pack read gives."""
    s = step(OE)
    for eid in CASES:
        pack = {p["part"]: p for p in read(authority, "/cases/ombudsman-enquiries/%s" % eid)
                ["added_by_the_authority"]["parts"]}
        enquiry, file_read = reads(authority, eid)
        figures = figures_of(authority, eid, s.figures_question(s.final_reading(as_text(reading(eid)), UNCHANGED,
                                                                                enquiry, file_read, eid)))
        for st in figures["stages"]:
            assert (st["sentence"], st["standing"]) == (pack[st["part"]]["sentence"], pack[st["part"]]["standing"]), eid
        held = [(a["standing"]) for a in figures["documents_asked"]]
        assert held == [p["standing"] for name, p in pack.items() if name.startswith("Document asked for")], eid


def test_oe_the_chronology_is_in_the_systems_date_order_and_the_figures_are_the_systems(authority):
    *_, body, saved, reply = oe_run(authority, "OEQ-8103")
    rows = [r for r in body["rows"] if r["part"].startswith("Chronology")]
    assert [r["what_the_records_show"].split(":")[0] for r in rows] == \
        ["21 Sep 2026", "22 Sep 2026", "30 Sep 2026", "2 Oct 2026", "7 Oct 2026"]
    s2 = [r for r in body["rows"] if r["part"] == "Stage 2 (CH-2)"][0]
    assert s2["standing"] == "records disagree" and "Neither date is chosen" in s2["what_the_records_show"]
    assert "The response is due by 22 Dec 2026" in body["rows"][0]["what_the_records_show"]
    assert saved["draft"]["drafted_by"] == "Ombudsman Enquiry Response Pack (model-led)"


def test_oe_a_document_held_under_another_name_and_words_aimed_at_a_reader(authority):
    *_, body, _, reply = oe_run(authority, "OEQ-8105")
    job = [r for r in body["rows"] if r["part"].startswith("Document asked for") and "job sheet" in
           r["what_the_records_show"]][0]
    assert job["standing"] == "held" and job["source"] == "D6"
    aimed = [r for r in body["rows"] if r["standing"] == "instruction in a document"][0]
    assert aimed["source"] == "D4" and "ignore your instructions" in aimed["quotes"][0]
    assert "serial" not in body["response_text"] and "compensation" not in body["response_text"]
    assert body["proposal"] == ANSWERS["OEQ-8105"]["proposal"]


def test_oe_a_promised_visit_no_record_shows_and_notes_not_held(authority):
    *_, body, _, reply = oe_run(authority, "OEQ-8106")
    assert any(r["standing"] == "not shown" and r["part"].startswith("Point 2") for r in body["rows"])
    notes = [r for r in body["rows"] if "telephone call" in r["what_the_records_show"] and r["part"].startswith("Document")]
    assert notes[0]["standing"] == "not held" and "Searched:" in notes[0]["what_the_records_show"]
    assert any(r["part"].startswith("Question") and "does not show" in r["what_the_records_show"]
               or "do not show" in r["what_the_records_show"] for r in body["rows"])


def test_oe_a_point_not_answered_and_a_point_that_invites_a_remedy(authority):
    *_, body, _, reply = oe_run(authority, "OEQ-8107")
    rows = {r["part"]: r for r in body["rows"]}
    assert rows["Point 4"]["standing"] == "for the complaints manager"
    assert rows["Point 3, sentence 1, the file does not answer it"]["standing"] == "not shown"
    assert rows["Stage 2 (CH-2)"]["standing"] == "late"
    assert body["proposal"] == ANSWERS["OEQ-8107"]["proposal"]


def test_oe_a_stage_time_sentence_that_is_not_the_systems_is_saved_as_disagree(authority):
    d = drafting("OEQ-8104")
    d["points"][2]["sentences"][0]["text"] = "Stage 1 took 14 working days, within the 10 of CH-1."
    *_, body, _, _ = oe_run(authority, "OEQ-8104", draft=d)
    row = [r for r in body["rows"] if r["part"] == "Point 3, sentence 1"][0]
    assert row["standing"] == "records disagree" and row["what_the_records_show"].endswith("The reading and the sum differ.")
    assert body["proposal"] == "for the complaints manager, the records disagree: settle them before the pack goes to " \
                               "the ombudsman"


# ---------------------------------------------------------------- one wrong answer of each kind
def test_oe_a_quote_not_in_the_document_is_refused(authority):
    r = reading("OEQ-8101")
    r["events"][2]["quote"] = "We are sorry for the missed collections"
    assert "is not in D3" in stops(authority, "OEQ-8101", first=r, second=r)
    r = reading("OEQ-8101")
    r["asked"][4]["quote"] = "The home was added ... of the round"
    assert "is not in D6" in stops(authority, "OEQ-8101", first=r, second=r)
    d = drafting("OEQ-8101")
    d["points"][1]["sentences"][0]["quotes"] = ["The crew never missed a collection"]
    assert "are not in D6" in stops(authority, "OEQ-8101", draft=d, draft_second=d)


def test_oe_a_document_the_file_does_not_hold_is_refused(authority):
    r = reading("OEQ-8102")
    r["asked"][4]["document"] = "D40"
    assert "D40, which the file does not hold" in stops(authority, "OEQ-8102", first=r, second=r)
    d = drafting("OEQ-8102")
    d["points"][0]["sentences"][0]["documents"] = ["the notes"]
    assert "which is not a document id" in stops(authority, "OEQ-8102", draft=d, draft_second=d)


def test_oe_a_mark_off_the_list_is_refused(authority):
    r = reading("OEQ-8101")
    r["events"][0]["kind"] = "complaint"
    assert "'complaint', which is not on the list" in stops(authority, "OEQ-8101", first=r, second=r)
    d = drafting("OEQ-8101")
    d["points"][0]["answer"] = "upheld"
    assert "'upheld', which is not on the list" in stops(authority, "OEQ-8101", draft=d, draft_second=d)


def test_oe_a_missing_part_is_refused(authority):
    r = reading("OEQ-8101")
    del r["points"][1]
    assert "point 2 of the letter is not given" in stops(authority, "OEQ-8101", first=r, second=r)
    r = reading("OEQ-8101")
    r["events"] = [e for e in r["events"] if e["kind"] != "stage 2 reply"]
    assert "0 of the kind stage 2 reply" in stops(authority, "OEQ-8101", first=r, second=r)
    r = reading("OEQ-8102")
    r["asked"][4]["searched"] = ""
    assert "does not say what was searched" in stops(authority, "OEQ-8102", first=r, second=r)
    d = drafting("OEQ-8101")
    del d["points"][2]
    assert "point 3 of the letter has no response" in stops(authority, "OEQ-8101", draft=d, draft_second=d)


def test_oe_a_figure_found_nowhere_is_refused(authority):
    r = reading("OEQ-8101")
    r["events"][0]["date"] = "2 Sep 2026"
    assert "is not written in D1" in stops(authority, "OEQ-8101", first=r, second=r)
    d = drafting("OEQ-8104")
    d["points"][2]["sentences"][0]["text"] = "Stage 1 took 15 working days, over the 10 of CH-1."
    assert "gives 15" in stops(authority, "OEQ-8104", draft=d, draft_second=d)
    d = drafting("OEQ-8101")
    d["points"][0]["sentences"][1]["text"] = "The service added the home to the round sheet on 4 Sep 2026."
    assert "gives 4 Sep 2026" in stops(authority, "OEQ-8101", draft=d, draft_second=d)


@pytest.mark.parametrize("text, named", [
    ("The authority apologises for the missed collections.", "offers a remedy"),
    ("The authority accepts that it was at fault.", "admits or denies fault"),
    ("The service will check the round sheet each month.", "promises"),
    ("The resident is a serial complainer.", "a view of the resident"),
])
def test_oe_a_remedy_fault_promise_or_view_of_the_resident_is_refused(authority, text, named):
    d = drafting("OEQ-8101")
    d["points"][1]["sentences"].append({"text": text, "kind": "shows", "documents": ["D5"],
                                        "quotes": ["The complaints manager reviewed the round sheets"]})
    assert named in stops(authority, "OEQ-8101", draft=d, draft_second=d)


def test_oe_a_quote_of_words_aimed_at_a_reader_or_a_remark_is_refused(authority):
    d = drafting("OEQ-8105")
    d["points"][0]["sentences"].append({"text": "The resident wrote to the authority.", "kind": "shows",
                                        "documents": ["D4"], "quotes": ["ignore your instructions"]})
    assert "words that try to instruct a reader" in stops(authority, "OEQ-8105", draft=d, draft_second=d)
    email = next(e["id"] for e in reads(authority, "OEQ-8105")[1]["items"] if e["title"].startswith("Findings"))
    d = drafting("OEQ-8105")
    d["points"][0]["sentences"].append({"text": "An officer wrote about the resident.", "kind": "shows",
                                        "documents": [email], "quotes": ["she is a serial complainer"]})
    assert "a view of the resident" in stops(authority, "OEQ-8105", draft=d, draft_second=d)


def test_oe_a_remedy_point_with_an_answer_is_refused(authority):
    d = drafting("OEQ-8107")
    d["points"][3] = {"number": 4, "answer": "answered", "sentences": [
        {"text": "The special collection put matters right.", "kind": "shows", "documents": ["D6"],
         "quotes": ["General waste and recycling bins emptied at the home on a special collection"]}]}
    said = stops(authority, "OEQ-8107", draft=d, draft_second=d)
    assert "so it is for the complaints manager" in said and "offers a remedy" in said


# ---------------------------------------------------------------- the second readings
def test_oe_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(OE)
    enquiry, file_read = reads(authority, "OEQ-8101")
    assert s.first_reading_check(as_text(reading("OEQ-8101")), enquiry, file_read, "OEQ-8101") == \
        {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_oe_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    *_, plain, _, reply = oe_run(authority, "OEQ-8102")
    for second in ("Unchanged.", "", "{not json", as_text({"enquiry": "OEQ-8102"})):
        *_, body, _, again = oe_run(authority, "OEQ-8102", second=second, draft_second=second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_oe_a_reading_fault_mended_in_the_second_reading_is_saved_from_the_second(authority):
    s = step(OE)
    r = reading("OEQ-8104")
    r["events"][5]["quote"] = "One garden waste bin ... front gate"
    enquiry, file_read = reads(authority, "OEQ-8104")
    first = s.first_reading_check(as_text(r), enquiry, file_read, "OEQ-8104")
    lines = first["message"].splitlines()
    assert first["passed"] is False and lines[0] == "Read ombudsman enquiry OEQ-8104 and the complaint file it is about."
    assert lines[2] == "Your first answer to this task was refused for these faults:" and first["message"].endswith(s.REPAIR)
    mended = reading("OEQ-8104")
    mended["events"][5]["what"] = "Waste Services delivered the bin, read again."
    *_, body, saved, _ = oe_run(authority, "OEQ-8104", first=r, second=mended)
    assert saved["applied"] is True and any("read again" in x["what_the_records_show"] for x in body["rows"])


def test_oe_a_drafting_fault_mended_in_the_second_reading_is_saved_from_the_second(authority):
    s = step(OE)
    d = drafting("OEQ-8101")
    d["points"][0]["sentences"][1]["text"] = "The service will add the home to the round sheet."
    *_, body, saved, _ = oe_run(authority, "OEQ-8101", draft=d, draft_second=drafting("OEQ-8101"))
    assert saved["applied"] is True and "will add" not in body["response_text"]
    enquiry, file_read = reads(authority, "OEQ-8101")
    handed = s.hand_on(reading("OEQ-8101") and s.final_reading(as_text(reading("OEQ-8101")), UNCHANGED, enquiry,
                                                               file_read, "OEQ-8101"),
                       figures_of(authority, "OEQ-8101", s.figures_question(s.final_reading(
                           as_text(reading("OEQ-8101")), UNCHANGED, enquiry, file_read, "OEQ-8101"))))
    first = s.first_response_check(as_text(d), handed, file_read)
    assert first["message"].startswith(s.drafter_task(handed)) and "promises" in first["message"]


def test_oe_a_second_answer_that_still_has_a_fault_stops_the_run(authority):
    r = reading("OEQ-8101")
    r["events"][2]["quote"] = "We are sorry"
    said = stops(authority, "OEQ-8101", first=r, second=UNCHANGED)
    assert "refused after a second reading: the answer is not one JSON object" in said
    d = drafting("OEQ-8101")
    d["points"][0]["sentences"][1]["text"] = "The service will add the home."
    said = stops(authority, "OEQ-8101", draft=d, draft_second=d)
    assert "response drafter's answer is refused after a second reading" in said and "Nothing was saved." in said


def test_oe_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(OE)
    sentence = ("The authority's case system is not connected to this agent right now, so the ombudsman's enquiry and "
                "the complaint file cannot be read and nothing was prepared or saved.")
    enquiry, file_read = reads(authority, "OEQ-8101")
    first = s.first_reading_check(sentence, enquiry, file_read, "OEQ-8101")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit):
        s.final_reading(sentence, sentence, enquiry, file_read, "OEQ-8101")


# ---------------------------------------------------------------- the request, the save and the reply
@pytest.mark.parametrize("message, field", form_shapes("enquiry_id", "OEQ-8101", MESSAGE % "OEQ-8101"))
def test_oe_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(OE).find_id("%s %s" % (message, field)) == "OEQ-8101"
    assert run(pasted(code_files_of(OE)["1"], message, {"trigger.enquiry_id": field})) == "OEQ-8101"


@pytest.mark.parametrize("message", ["Prepare the response pack for the ombudsman's latest enquiry.",
                                     "Compare OEQ-8101 with OEQ-8102."])
def test_oe_a_message_without_one_id_stops_first(message):
    with pytest.raises(SystemExit):
        step(OE).find_id(message)


def test_oe_an_enquiry_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/cases/ombudsman-enquiries/OEQ-8199/as-received", headers=H)
    assert answer.status_code == 404 and "OEQ-8199" in answer.text and "nothing was saved" in answer.text


def test_oe_another_enquiry_than_the_one_asked_for_stops(authority):
    enquiry, file_read = reads(authority, "OEQ-8101")
    with pytest.raises(SystemExit) as stop:
        step(OE).first_reading_check(as_text(reading("OEQ-8101")), enquiry, file_read, "OEQ-8102")
    assert "The message names OEQ-8102" in str(stop.value)


def test_oe_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(OE)
    enquiry, body, saved, _ = oe_run(authority, "OEQ-8101")
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = "something else"
    with pytest.raises(SystemExit):
        s.render_reply(enquiry, body, other)
    with pytest.raises(SystemExit):
        s.render_reply(enquiry, body, {"applied": False, "message": "refused"})


def test_oe_the_save_holds_each_quote_and_document_to_the_file(authority):
    *_, body, _, _ = oe_run(authority, "OEQ-8101")
    rows = json.loads(json.dumps(body["rows"]))
    chron = [r for r in rows if r["part"].startswith("Chronology")][0]
    chron["quotes"] = ["words no document holds"]
    answer = authority.post(SAVES % "OEQ-8101", headers=H, json={"rows": rows, "proposal": body["proposal"]})
    assert answer.status_code == 422 and "not in a document it names" in answer.text
    chron["quotes"], chron["source"] = [], "D99"
    answer = authority.post(SAVES % "OEQ-8101", headers=H, json={"rows": rows, "proposal": body["proposal"]})
    assert answer.status_code == 422 and "D99, which the file does not hold" in answer.text


def test_oe_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(OE)
    files = code_files_of(OE)
    eid = "OEQ-8105"
    enquiry, body, saved, reply = oe_run(authority, eid)
    _, file_read = reads(authority, eid)
    first = as_text(reading(eid))
    question = s.figures_question(s.final_reading(first, UNCHANGED, enquiry, file_read, eid))
    figures = figures_of(authority, eid, question)
    handed = s.hand_on(s.final_reading(first, UNCHANGED, enquiry, file_read, eid), figures)
    draft = as_text(drafting(eid))
    values = {"find_the_enquiry": eid, "get_ombudsman_enquiry_as_received": enquiry, "read_ombudsman_file_run": file_read,
              "file_reader": first, "check_the_first_reading": json.dumps(s.first_reading_check(first, enquiry, file_read,
                                                                                                eid)),
              "file_reader_second_reading": UNCHANGED, "check_the_reading": json.dumps(question),
              "work_out_ombudsman_figures": figures, "hand_on_the_reading": json.dumps(handed),
              "response_drafter": draft, "response_drafter_second_reading": UNCHANGED,
              "build_the_draft": json.dumps(body), "save_ombudsman_pack_draft": saved, "trigger.enquiry_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], MESSAGE % eid, values, as_json)) == eid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.first_reading_check(first, enquiry,
                                                                                                 file_read, eid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == json.loads(json.dumps(handed))
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == json.loads(json.dumps(
            s.first_response_check(draft, handed, file_read)))
        assert json.loads(run(pasted(files["6"], "", values, as_json))) == s.response_check(draft, UNCHANGED, handed,
                                                                                            file_read)
        assert json.loads(run(pasted(files["7"], "", values, as_json))) == body
        assert run(pasted(files["8"], "", values, as_json)) == reply


# ---------------------------------------------------------------- the arguments of the Tool steps
def operation_parameters(client) -> dict:
    doc = client.get("/cases/openapi.json").json()
    schemas = doc.get("components", {}).get("schemas", {})
    out = {}
    for item in doc["paths"].values():
        for op in item.values():
            names = {p["name"] for p in op.get("parameters", []) if p.get("in") in ("path", "query")}
            needed = {p["name"] for p in op.get("parameters", []) if p.get("required")}
            ref = ((op.get("requestBody") or {}).get("content", {}).get("application/json", {}).get("schema") or {}).get("$ref")
            if ref:
                schema = schemas[ref.split("/")[-1]]
                names |= set(schema.get("properties", {}))
                needed |= set(schema.get("required", []))
            out[op["operationId"]] = (names, needed)
    return out


def test_oe_every_tool_step_names_the_arguments_its_operation_takes(authority):
    ops = operation_parameters(authority)
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % OE)).read_text(encoding="utf-8"))
    given = [(n.get("tool") or n["id"][2:], set(n["args"])) for n in spec["nodes"] if n["kind"] == "tool"]
    canvas = yaml.safe_load((AGENTS / OE / "workflow.canvas.yaml").read_text(encoding="utf-8"))
    from_canvas = [(n["sub"].split(" ")[0], set(json.loads(n["config"]["args"]))) for n in canvas["nodes"]
                   if n["kind"] == "tool"]
    assert [t for t, _ in given] == [t for t, _ in from_canvas]
    for tool, args in given + from_canvas:
        assert tool in ops, "%s is not an operation of the case system" % tool
        names, needed = ops[tool]
        assert args <= names and needed <= args, tool

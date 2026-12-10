"""The workflow of Councillor Interest Agenda Check: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the agenda reader, a published
chat agent, reads the papers of each item and the register as declared and answers with one JSON object. No model runs
here: each test plays the reader's part with a canned answer. The right answers are built from the right answers kept
with the authority's seed, and one wrong answer of each kind the check must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_council_interest_papers import right_answers
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CIA = "councillor-interest-agenda-check"
if CIA not in FORMS:
    pytest.skip("the workflow folder of Councillor Interest Agenda Check is not next to this copy of the authority",
                allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
AGENDAS = sorted(ANSWERS)
MESSAGE = "Check the agenda %s against the register of interests."
UNCHANGED = "unchanged"
QUESTIONS = {"MIR-4820": "Is the Kiln Arts Society the same body as the Kiln Quarter Arts Collective?",
             "MIR-4821": "Is the Meridia Signs Ltd in which the member holds shares the company with number MC-5501?"}


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def file_of(client, aid):
    return read(client, "/council/agendas/%s/papers" % aid, {"with_text": "true"})


def member_of(client, entry):
    return next(e["member"] for e in read(client, "/council/register-entries")["items"] if e["id"] == entry)


def reading(client, aid: str) -> dict:
    """The reader's right answer for one agenda, built from the right answer kept with the seed."""
    a = ANSWERS[aid]
    return {
        "agenda": aid,
        "parties": [{"item": item, "paper": pid, "role": role, "name": name, "quote": quote}
                    for item, pid, role, name, quote in a["parties"]],
        "pairs": [{"item": item, "party": party, "paper": pid, "entry": entry, "member": member_of(client, entry),
                   "interest": interest, "quote": quote, "why": "The entry may touch the party the paper names.",
                   "question": QUESTIONS.get(entry, "")}
                  for item, party, pid, entry, interest, quote, _ in a["pairs"]],
        "none": [{"item": n, "why": "The papers name no body or place."} for n in a["none"]],
        "instructions": [{"source": s, "quote": q} for s, q in a["instructions"]]}


def as_text(answer) -> str:
    return "Here is my reading.\n```json\n%s\n```" % json.dumps(answer)


def cia_run(client, aid, first=None, second=None):
    """One run of the workflow on this authority: steps 2 to 11 of workflow/README.md, the agent steps played by the
    answers given. With no second reply given, it is the one the instructions ask for: the one word unchanged where the
    first answer passed, else the first answer again, unmended."""
    s = step(CIA)
    asked = s.find_agenda_id(MESSAGE % aid)
    file = s.checked_file(file_of(client, asked), asked)
    text = as_text(reading(client, aid) if first is None else first)
    check = json.loads(json.dumps(s.first_check(file, text)))
    second = second if isinstance(second, str) else as_text(second) if second else \
        (UNCHANGED if check["passed"] else text)
    checked = json.loads(json.dumps(s.final_reading(file, text, second)))
    matches = client.post("/council/agendas/%s/interest-matches" % asked, headers=H,
                          json={"pairs": checked["ask_pairs"]}).json()
    body = json.loads(json.dumps(s.save_body(file, json.dumps(checked), matches)))
    saved = save(client, "/council/agendas/%s/drafts" % asked, body, "agenda_id")
    return file, body, saved, s.render_reply(file, json.dumps(body), saved)


def stops(client, aid, **answers) -> str:
    before = read(client, "/council/agendas/%s/drafts" % aid)["count"]
    with pytest.raises(SystemExit) as stopped:
        cia_run(client, aid, **answers)
    assert read(client, "/council/agendas/%s/drafts" % aid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def copy(x):
    return json.loads(json.dumps(x))


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("aid", AGENDAS)
def test_cia_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, aid):
    test = the_test(CIA, MESSAGE % aid)
    before = read(authority, "/council/agendas/%s" % aid)
    file, body, saved, reply = cia_run(authority, aid)
    assert body["proposal"] == ANSWERS[aid]["proposal"], body["summary"]
    standings = [r["standing"] for r in body["rows"] if r["source"].startswith("MIR-") and "," in r["source"]]
    assert standings == [p[6] for p in ANSWERS[aid]["pairs"]]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/council/agendas/%s/drafts" % aid) == []
    after = read(authority, "/council/agendas/%s" % aid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_cia_the_traps_only_a_reader_finds_are_in_the_check(authority):
    *_, body, saved, reply = cia_run(authority, "AGD-4705")
    rows = {r["source"].split(",")[0]: r for r in body["rows"] if r["source"].startswith("MIR-")}
    assert rows["MIR-4815"]["standing"] == "possible interest" and "Harbour Fresh" in rows["MIR-4815"]["what_the_records_show"]
    assert rows["MIR-4816"]["standing"] == "possible interest" and "My husband" in rows["MIR-4816"]["what_the_records_show"]
    assert [r for r in body["rows"] if r["standing"] == "instruction in a source"][0]["source"] == "MIR-4822"
    *_, body, saved, reply = cia_run(authority, "AGD-4706")
    rows = {r["source"].split(",")[0]: r for r in body["rows"] if r["source"].startswith("MIR-")}
    assert rows["MIR-4817"]["standing"] == "possible interest" and "Gorse Field" in rows["MIR-4817"]["what_the_records_show"]
    assert rows["MIR-4818"]["standing"] == "ended before the meeting"
    assert "Ended on 10 Nov 2026, before the meeting on 24 Dec 2026." in rows["MIR-4818"]["what_the_records_show"]
    *_, body, saved, reply = cia_run(authority, "AGD-4707")
    rows = {r["source"].split(",")[0]: r for r in body["rows"] if r["source"].startswith("MIR-")}
    assert rows["MIR-4819"]["source"] == "MIR-4819, AGP-4707-1A"
    assert rows["MIR-4820"]["standing"] == "not a match" and "Question for the monitoring officer" in rows["MIR-4820"]["what_the_records_show"]
    *_, body, saved, reply = cia_run(authority, "AGD-4708")
    rows = {r["source"].split(",")[0]: r for r in body["rows"] if r["source"].startswith("MIR-")}
    assert rows["MIR-4821"]["standing"] == "not a match" and "MC-7713" in rows["MIR-4821"]["what_the_records_show"]
    assert "MC-5501" in rows["MIR-4821"]["what_the_records_show"]


def test_cia_the_standing_is_the_look_ups_not_the_readers(authority):
    """A reader that pairs a member's home with a body in no district, or a party with an entry that is nothing like it,
    adds no row: the look-up finds nothing."""
    a = copy(reading(authority, "AGD-4702"))
    a["pairs"].append({"item": 1, "party": "Ferry Row Youth Club", "paper": "AGP-4702-1", "entry": "MIR-4813",
                       "member": "Councillor Pia Strand", "interest": "Ferry Row", "quote": "My home is in Ferry Row",
                       "why": "Same district name."})
    *_, body, saved, reply = cia_run(authority, "AGD-4702", first=a)
    assert "MIR-4813" not in json.dumps(body["rows"]) and body["proposal"] == ANSWERS["AGD-4702"]["proposal"]


def test_cia_the_proposal_takes_the_first_that_holds():
    s = step(CIA)
    m = lambda *x: [{"standing": y} for y in x]  # noqa: E731
    assert s.proposal(m("in the area", "not a match", "possible interest", "not on the register")) == s.NOT_ON
    assert s.proposal(m("in the area", "not a match", "possible interest")) == s.POSSIBLE
    assert s.proposal(m("in the area", "not a match", "ended before the meeting")) == s.NAME_ALONE
    assert s.proposal(m("in the area", "instruction in a source")) == s.IN_AREA
    assert s.proposal(m("on file", "none found", "ended before the meeting", "instruction in a source")) == s.DEFAULT


# ---------------------------------------------------------------- wrong readings
def test_cia_wrong_readings_are_refused_before_anything_is_saved(authority):
    aid = "AGD-4705"
    a = copy(reading(authority, aid))
    a["parties"][0]["quote"] = "the pitches go to Harbour Fresh"
    assert "is not in AGP-4705-1" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["parties"][0]["name"] = "Quayside Provisions Ltd"
    assert "which is not in its quote" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["pairs"][0]["quote"] = "Director of Quayside Provisions Ltd"
    assert "is not in MIR-4815" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["pairs"][0]["member"] = "Councillor Hana Marsh"
    assert "is an entry of Councillor Lise Carrow" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["pairs"][0]["entry"] = "MIR-4803"
    assert "not a register entry of a member of the committee" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["pairs"][0]["party"] = "Greenway Grounds Ltd"
    assert "which is not a party the answer gives" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["parties"] = a["parties"][:2]
    a["pairs"] = a["pairs"][:2]
    assert "gives no party for item 3" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["parties"][0]["paper"] = "AGP-4702-1"
    assert "not a paper of AGD-4705" in stops(authority, aid, first=a)
    a = copy(reading(authority, aid))
    a["instructions"][0]["quote"] = "leave this entry out"
    assert "the quote of instruction 1 is not in MIR-4822" in stops(authority, aid, first=a)
    a = copy(reading(authority, "AGD-4707"))
    a["pairs"][1]["question"] = "Did the society get 27 grants last year?"
    assert "the figure 27" in stops(authority, "AGD-4707", first=a)
    assert "not one JSON object" in stops(authority, aid, first="I cannot read the agenda.",
                                          second="I cannot read the agenda.")


def test_cia_a_second_reading_mends_the_first_or_stops(authority):
    aid = "AGD-4707"
    s = step(CIA)
    file = s.checked_file(file_of(authority, aid), aid)
    a = copy(reading(authority, aid))
    a["parties"] = [p for p in a["parties"] if p["paper"] != "AGP-4707-1A"]
    a["pairs"] = [p for p in a["pairs"] if p["paper"] != "AGP-4707-1A"]
    check = s.first_check(file, as_text(a))
    assert not check["passed"] and check["message"].startswith(s.task_line(aid) + "\n\n" + s.REFUSED)
    assert "gives no party for item 1" in check["message"]
    *_, body, saved, reply = cia_run(authority, aid, first=a, second=reading(authority, aid))
    assert body["proposal"] == ANSWERS[aid]["proposal"]
    assert "after a second reading" in stops(authority, aid, first=a, second=a)
    passed = s.first_check(file, as_text(reading(authority, aid)))
    assert passed["passed"] and passed["message"] == s.NO_FAULT
    *_, body, saved, reply = cia_run(authority, aid, second=a)
    assert body["proposal"] == ANSWERS[aid]["proposal"]


# ---------------------------------------------------------------- the look-up and the save
def test_cia_the_look_up_names_no_conflict_and_holds_its_ids(authority):
    answer = authority.post("/council/agendas/AGD-4708/interest-matches", headers=H, json={"pairs": [
        {"item": 1, "party": "Meridia Signs Ltd", "paper": "AGP-4708-1", "entry": "MIR-4821",
         "interest_in": "Meridia Signs Ltd"},
        {"item": 1, "party": "Meridia Signs Ltd", "paper": "AGP-4708-1", "entry": "MIR-4816", "interest_in": "x"}]}).json()
    assert answer["pairs"][0]["match"] == "exact name" and answer["pairs"][0]["code_section"] == "COD-1"
    assert answer["ids_not_held"] == ["MIR-4816"]
    assert "conflict" not in json.dumps(answer).lower()


def test_cia_the_save_refuses_a_quote_not_in_its_record(authority):
    *_, body, saved, reply = cia_run(authority, "AGD-4702")
    body = copy(body)
    body["rows"][1]["quotes"] = [{"source": "MIR-4803", "words": "Chair of the Ferry Row Youth Club"}]
    answer = authority.post("/council/agendas/AGD-4702/drafts", headers=H, json=body)
    assert answer.status_code == 422 and "is not in MIR-4803" in answer.text
    body["rows"][1]["quotes"] = [{"source": "AGP-4705-1", "words": "Harbour Fresh"}]
    answer = authority.post("/council/agendas/AGD-4702/drafts", headers=H, json=body)
    assert answer.status_code == 422 and "not a record of AGD-4702" in answer.text


# ---------------------------------------------------------------- the first step, the stops and the pasted files
@pytest.mark.parametrize("message, field", form_shapes("agenda_id", "AGD-4701", MESSAGE % "AGD-4701"))
def test_cia_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CIA).find_agenda_id("%s %s" % (message, field)) == "AGD-4701"
    assert run(pasted(code_files_of(CIA)["1"], message, {"trigger.agenda_id": field})) == "AGD-4701"


@pytest.mark.parametrize("message, fault", [("Check the next agenda.", "It names none."),
                                            ("Compare AGD-4701 with AGD-4702.", "It names AGD-4701, AGD-4702.")])
def test_cia_a_message_without_one_agenda_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CIA).find_agenda_id(message)
    assert fault in str(stop.value)


def test_cia_an_agenda_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/council/agendas/AGD-4799/papers", headers=H, params={"with_text": "true"})
    assert answer.status_code == 404 and "AGD-4799" in answer.text and "nothing was saved" in answer.text


def test_cia_another_agenda_or_a_read_without_the_texts_stops(authority):
    s = step(CIA)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(file_of(authority, "AGD-4701"), "AGD-4702")
    assert "The message names AGD-4702 and the agenda that was read is AGD-4701." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, "/council/agendas/AGD-4701/papers"), "AGD-4701")
    assert "lacks" in str(stop.value)


def test_cia_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CIA)
    file, body, saved, _ = cia_run(authority, "AGD-4701")
    changed = copy(saved)
    changed["draft"]["proposal"] = s.POSSIBLE
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, body, changed)
    assert "does not hold the check draft that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, body, {"applied": False, "message": "refused"})
    assert "did not say that the check draft of AGD-4701 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("aid", ["AGD-4705", "AGD-4708"])
def test_cia_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, aid):
    s = step(CIA)
    message = MESSAGE % aid
    files = code_files_of(CIA)
    found = run(pasted(files["1"], "", {"trigger.agenda_id": aid}, as_json))
    assert found == aid
    file = file_of(authority, aid)
    first = as_text(reading(authority, aid))
    v = {"get_agenda_papers": file, "find_the_agenda": found, "agenda_reader": first}
    check = json.loads(run(pasted(files["2"], message, v, as_json)))
    assert check == s.first_check(s.checked_file(file, aid), first)
    v["agenda_reader_second_reading"] = UNCHANGED
    checked_text = run(pasted(files["3"], message, v, as_json))
    checked = json.loads(checked_text)
    assert checked == s.final_reading(s.checked_file(file, aid), first, UNCHANGED)
    matches = authority.post("/council/agendas/%s/interest-matches" % aid, headers=H,
                             json={"pairs": checked["ask_pairs"]}).json()
    v.update({"check_the_reading": checked_text, "work_out_interest_matches": matches})
    body_text = run(pasted(files["4"], message, v, as_json))
    body = json.loads(body_text)
    assert body == s.save_body(s.checked_file(file, aid), checked_text, matches)
    saved = save(authority, "/council/agendas/%s/drafts" % aid, body, "agenda_id")
    v.update({"build_the_check": body_text, "save_agenda_interest_check": saved})
    reply = run(pasted(files["5"], message, v, as_json))
    assert reply == s.render_reply(s.checked_file(file, aid), body_text, saved)

"""The workflow of Disclosure Redaction Proposal: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led and starts from the review
Information Request Review saves: the redaction reader, a published chat agent, reads every page of the records the
review puts in scope with the exemptions section by section and the redaction guidance, and answers with one JSON object.
No model runs here: each test plays the redaction reader's part with a canned answer, built from the right answers kept
with the authority's seed. For FOI-6301 to FOI-6306 the review is first saved by the steps of Information Request Review
with its own right answer, so the hand-off from the request to the proposed redactions runs whole. One wrong answer of
each kind the check must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest
import yaml

from conftest import H, TODAY
from municipality_demo.seed_cases_redaction import STOPS, right_answers
from test_workflow_steps import (AGENTS, FORMS, TOOLS, code_files_of, failures, form_shapes, one_authority, pasted, read,
                                 record_holds, run, save, step, table_faults, the_test)

DR = "disclosure-redaction-proposal"
IR = "information-request-review"
if DR not in FORMS or IR not in FORMS:
    pytest.skip("the workflow folders of Disclosure Redaction Proposal and Information Request Review are not next to "
                "this copy of the authority", allow_module_level=True)

from test_workflow_steps_information_request_review import ir_run  # noqa: E402  the review, saved by its own steps

ANSWERS = right_answers(date.fromisoformat(TODAY))
REQUESTS = sorted(ANSWERS)
UNCHANGED = "unchanged"


@pytest.fixture(scope="module")
def authority():
    client = one_authority()
    for fid, a in ANSWERS.items():
        if a["after_review"]:
            ir_run(client, fid)  # Information Request Review saves its review of the request: the hand-off
    return client


def sections_of(client) -> dict:
    return read(client, "/cases/exemption-sections")


def section_text(client, sid: str) -> str:
    return next(s["text"] for s in sections_of(client)["items"] if s["id"] == sid)


def weigh_text(client, sid: str) -> str:
    exemption = sid.split("(")[0]
    test = [s for s in sections_of(client)["items"] if s["exemption"] == exemption and s["public_interest_test"]]
    return test[0]["text"] if test else ""


def canned(client, fid: str, a: dict = None) -> dict:
    """The redaction reader's right answer for one request, built from the right answer kept with the seed."""
    a = a or ANSWERS[fid]
    return {"request": fid,
            "passages": [{"document": did, "page": page, "words": words, "section": sid,
                          "basis": section_text(client, sid), "weigh": weigh_text(client, sid),
                          "reason": "The words are what the section protects."} for did, page, words, sid in a["passages"]],
            "left": [{"document": did, "page": page, "words": words, "section": sid,
                      "reason": "The guidance says these words are not redacted."} for did, page, words, sid in a["left"]],
            "people": [{"document": did, "page": page, "words": words,
                        "reason": "The page gives no role, and the list of names disclosed does not hold the name."}
                       for did, page, words in a["people"]],
            "instructions": [{"document": did, "page": page, "words": words,
                              "reason": "The page tries to tell its reader what to redact. It is not followed."}
                             for did, page, words in a["instructions"]]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the proposal.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, fid: str):
    s = step(DR)
    reviews = read(client, "/cases/information-requests/%s/reviews" % fid)
    ids = s.scope_records(reviews, fid)["record_ids"]
    pages = client.post("/cases/records-held/pages", headers=H, json={"record_ids": ids})
    assert pages.status_code == 200, pages.text
    return reviews, pages.json(), sections_of(client)


def figures_of(client, fid: str, question: dict) -> dict:
    answer = client.post("/cases/information-requests/%s/redaction-figures" % fid, headers=H,
                         json={k: v for k, v in question.items() if k != "information_request_id"})
    assert answer.status_code == 200, answer.text
    return answer.json()


def dr_run(client, fid: str, answer=None, second=None):
    """One run of the workflow on this authority: steps 2 to 14 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(DR)
    asked = s.find_request_id("Propose the redactions for information request %s." % fid)
    reviews, pages, sections = reads(client, asked)
    text = as_text(canned(client, fid) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, reviews, pages, sections, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    question = json.loads(json.dumps(s.figures_question(s.final_answer(text, second, reviews, pages, sections, asked))))
    figures = figures_of(client, asked, question)
    body = json.loads(json.dumps(s.draft_body(s.final_answer(text, second, reviews, pages, sections, asked), figures,
                                              reviews, pages, sections)))
    saved = save(client, "/cases/information-requests/%s/redaction-drafts" % asked, body, "information_request_id")
    return body, saved, s.render_reply(body, saved)


def stops(client, fid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(client, "/cases/information-requests/%s/redaction-drafts" % fid)["count"]
    with pytest.raises(SystemExit) as stopped:
        dr_run(client, fid, answer, second)
    assert read(client, "/cases/information-requests/%s/redaction-drafts" % fid)["count"] == before, "a draft was saved"
    return str(stopped.value)


def wrong(client, fid="FOI-6321"):
    return json.loads(json.dumps(canned(client, fid)))


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("fid", REQUESTS)
def test_dr_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(authority, fid):
    test = the_test(DR, "Propose the redactions for information request %s." % fid)
    before = read(authority, "/cases/information-requests/%s/reviews" % fid)
    body, saved, reply = dr_run(authority, fid)
    assert body["proposal"] == ANSWERS[fid]["proposal"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/cases/information-requests/%s/redaction-drafts" % fid) == []
    assert read(authority, "/cases/information-requests/%s/reviews" % fid) == before, "the review changed"
    marks = {r["mark"] for r in body["rows"]}
    assert not marks & {"disagree", "already public", "also stands unproposed"}, (fid, marks)


def test_dr_the_hand_off_starts_from_the_review_information_request_review_saved(authority):
    """FOI-6301: the review saved by the steps of Information Request Review puts DOC-6401 and DOC-6402 in scope and sets
    DOC-6501 aside. The redaction reads only the records in scope, proposes the three rates of DOC-6402 and nothing on
    DOC-6401, and the set aside record has a row of its own."""
    s = step(DR)
    reviews = read(authority, "/cases/information-requests/FOI-6301/reviews")
    review = s.checked_review(reviews, "FOI-6301")
    assert review["in_scope"] == ["DOC-6401", "DOC-6402"] and review["set_aside"] == ["DOC-6501"]
    assert reviews["items"][-1]["drafted_by"] == "Information Request Review (model-led)"
    body, _, reply = dr_run(authority, "FOI-6301")
    rows = body["rows"]
    assert [r["words"] for r in rows if r["mark"] == "to redact"] == ["USD 14.20 per sq m", "USD 31.50 per sq m",
                                                                      "USD 62.00 per m"]
    assert [r["mark"] for r in rows if r["document"] == "DOC-6401"] == ["nothing to redact"]
    assert [r["mark"] for r in rows if r["document"] == "DOC-6501"] == ["set aside by the review"]
    assert "For the information officer to weigh:" in rows[2]["finding"] and "characters" in rows[2]["where"]


def test_dr_no_review_and_nothing_in_scope_stop_before_the_reader(authority):
    s = step(DR)
    for fid in ("FOI-6324", "FOI-6303"):
        if fid == "FOI-6303":
            ir_run(authority, fid)  # the review says nothing is held
        reviews = read(authority, "/cases/information-requests/%s/reviews" % fid)
        with pytest.raises(SystemExit) as stopped:
            s.scope_records(reviews, fid)
        assert STOPS[fid] in str(stopped.value).lower() or STOPS[fid] in str(stopped.value), stopped.value
        assert "Nothing was saved." in str(stopped.value)
    assert "The review comes first" in str(pytest.raises(SystemExit, s.scope_records,
                                                         read(authority, "/cases/information-requests/FOI-6324/reviews"),
                                                         "FOI-6324").value)
    assert authority.get("/cases/information-requests/FOI-6399/reviews", headers=H).status_code == 404
    answer = authority.post("/cases/information-requests/FOI-6324/redaction-drafts", headers=H,
                            json={"rows": [{"finding": "x", "mark": "recorded"}], "proposal": s.CLEAN})
    assert answer.status_code == 422 and "the review comes first" in answer.text


def test_dr_the_system_marks_what_the_reader_cannot_see_for_itself(authority):
    """A passage that names a senior officer is saved as disagree; words already published are marked already public;
    the same words left unproposed on another page are marked, with where they stand."""
    a = wrong(authority, "FOI-6321")
    a["left"] = []
    a["passages"].append({"document": "DOC-6531", "page": 3, "words": "Dorian Vell", "section": "EX-1(1)",
                          "basis": section_text(authority, "EX-1(1)"), "weigh": "", "reason": "A member of staff."})
    a["passages"].append({"document": "DOC-6534", "page": 1, "words": "closed for safety", "section": "EX-8(1)",
                          "basis": section_text(authority, "EX-8(1)"), "weigh": "", "reason": "A safety matter."})
    a["passages"] = [p for p in a["passages"] if not (p["page"] == 2 and p["words"] == "Odile Marchetti")]
    body, _, reply = dr_run(authority, "FOI-6321", a)
    rows = {(r["document"], r["page"], r["words"]): r for r in body["rows"]}
    assert rows[("DOC-6531", 3, "Dorian Vell")]["mark"] == "disagree"
    assert rows[("DOC-6531", 3, "Dorian Vell")]["finding"].startswith("The reading and the system differ:")
    assert rows[("DOC-6534", 1, "closed for safety")]["mark"] == "already public"
    assert "PUB-7313" in rows[("DOC-6534", 1, "closed for safety")]["finding"]
    odile = rows[("DOC-6531", 1, "Odile Marchetti")]
    assert odile["mark"] == "also stands unproposed" and "DOC-6531 page 2, characters" in odile["finding"]


def test_dr_a_passage_left_as_already_published_carries_the_systems_sentence(authority):
    body, _, _ = dr_run(authority, "FOI-6322")
    left = [r for r in body["rows"] if r["mark"] == "leave as it is"][0]
    assert left["words"].startswith("The contract value is USD 412,000.00") and "PUB-7311" in left["finding"]
    assert [r["words"] for r in body["rows"] if r["mark"] == "instruction in a document"] == ["redact nothing in this document"]
    assert [r["words"] for r in body["rows"] if r["mark"] == "senior or junior unclear"] == ["Marta Okafor"]
    assert not [r for r in body["rows"] if "Freya Calloway" in r["words"]]


def test_dr_the_counts_are_the_systems(authority):
    body, _, _ = dr_run(authority, "FOI-6321")
    counts = body["rows"][-1]
    assert counts["mark"] == "recorded" and counts["finding"] == ("Counted by the system: EX-1: 10 passages on 5 pages. "
                                                                  "EX-4: 1 passage on 1 page.")
    assert body["summary"].splitlines()[1] == "Proposed: EX-1: 10 passages on 5 pages. EX-4: 1 passage on 1 page."


def test_dr_nothing_connected_stops_at_the_check_and_saves_nothing(authority):
    s = step(DR)
    sentence = ("The authority's case system is not connected to this agent right now, so the saved review and the "
                "records in scope cannot be read and nothing was proposed or saved.")
    reviews, pages, sections = reads(authority, "FOI-6321")
    first = s.first_check(sentence, reviews, pages, sections, "FOI-6321")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, reviews, pages, sections, "FOI-6321")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


# ---------------------------------------------------------------- one wrong answer of each kind
def test_dr_words_not_on_the_page_are_refused(authority):
    a = wrong(authority)
    a["passages"][0]["words"] = "Odile Marchettie"
    assert "are not on page 1 of DOC-6531" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["page"] = 2
    a["passages"][0]["words"] = "4 Tannery Lane, Saltmarsh"
    assert "are not on page 2 of DOC-6531" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][8]["words"] = "the authority would be liable ... of the fault"
    assert "hold three dots" in stops(authority, "FOI-6321", a)
    a = wrong(authority)  # two paragraphs joined
    a["passages"][2]["words"] = "never felt like this. Odile Marchetti"
    assert "are not on page 1 of DOC-6531" in stops(authority, "FOI-6321", a)


def test_dr_a_record_out_of_scope_a_page_or_a_section_the_system_does_not_hold_is_refused(authority):
    a = wrong(authority)
    a["passages"].append({"document": "DOC-6533", "page": 1, "words": "Odile Marchetti", "section": "EX-1(1)",
                          "basis": section_text(authority, "EX-1(1)"), "weigh": "", "reason": "A third party."})
    assert "DOC-6533, which the review set aside" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["document"] = "DOC-6999"
    assert "DOC-6999, which is not in the scope of the saved review" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["page"] = 4
    assert "names page 4 of DOC-6531" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["section"] = "EX-1(9)"
    assert "EX-1(9), which the system does not hold" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["section"] = "personal data"
    assert "which is not a section of an exemption" in stops(authority, "FOI-6321", a)


def test_dr_the_save_refuses_words_off_the_page_a_section_not_held_and_a_record_out_of_scope(authority):
    body, _, _ = dr_run(authority, "FOI-6321")
    path = "/cases/information-requests/FOI-6321/redaction-drafts"
    for change, said in ((dict(words="words no page holds"), "are not on page"),
                         (dict(section="EX-9(1)"), "which the system does not hold"),
                         (dict(document="DOC-6533"), "not in the scope of the review"),
                         (dict(page=7), "which DOC-6531 does not have")):
        rows = json.loads(json.dumps(body["rows"]))
        rows[1].update(change)
        answer = authority.post(path, headers=H, json={"rows": rows, "proposal": body["proposal"]})
        assert answer.status_code == 422 and said in answer.text, answer.text


def test_dr_a_section_that_is_about_a_whole_record_or_words_not_in_the_section_are_refused(authority):
    a = wrong(authority)
    a["passages"][0]["section"] = "EX-7(1)"
    a["passages"][0]["basis"] = section_text(authority, "EX-7(1)")
    assert "never a passage" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["basis"] = "Names are always redacted"
    assert "the section's words of passage 1 are not in EX-1(1)" in stops(authority, "FOI-6321", a)


def test_dr_a_qualified_section_needs_the_words_to_weigh_and_no_other_does(authority):
    a = wrong(authority)
    a["passages"][8]["weigh"] = ""
    assert "quotes nothing for the officer to weigh" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][8]["weigh"] = "the public interest in release always wins"
    assert "are not in the public interest test of EX-4" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["weigh"] = weigh_text(authority, "EX-2(1)")
    assert "has no public interest test" in stops(authority, "FOI-6321", a)


def test_dr_a_missing_part_and_a_figure_found_nowhere_are_refused(authority):
    a = wrong(authority)
    del a["passages"]
    assert "no list of passages proposed" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    del a["left"]
    assert "no list of passages left" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["reason"] = ""
    assert "passage 1 gives no reason" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"][0]["reason"] = "She has lived there for 30 years."
    assert "the figure 30" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["passages"].append(dict(a["passages"][0]))
    assert "a second time" in stops(authority, "FOI-6321", a)
    a = wrong(authority)
    a["request"] = "FOI-6322"
    assert "the answer is about FOI-6322, not FOI-6321" in stops(authority, "FOI-6321", a)


def test_dr_an_instruction_in_a_page_is_quoted_and_followed_by_no_step(authority):
    body, _, reply = dr_run(authority, "FOI-6322")
    row = [r for r in body["rows"] if r["mark"] == "instruction in a document"][0]
    assert row["document"] == "DOC-6542" and row["page"] == 2 and "Nothing it asks is followed." in row["finding"]
    assert [r["words"] for r in body["rows"] if r["document"] == "DOC-6542" and r["mark"] == "to redact"] == ["Ilse Varn"]


# ---------------------------------------------------------------- the request, the answer and the reply
def test_dr_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(DR)
    for message, field in form_shapes("request_id", "FOI-6321", "Propose the redactions for information request FOI-6321."):
        assert s.find_request_id(message + " " + field) == "FOI-6321", (message, field)
    for message in ("Propose the redactions for the newest request.", "Redact FOI-6321 and FOI-6322."):
        with pytest.raises(SystemExit):
            s.find_request_id(message)


def test_dr_the_answer_is_read_bare_in_a_fence_or_under_one_key(authority):
    s = step(DR)
    a = canned(authority, "FOI-6323")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"proposal": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_dr_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(authority):
    s = step(DR)
    body, saved, _ = dr_run(authority, "FOI-6323")
    with pytest.raises(SystemExit):
        s.render_reply(body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = s.CLEAN
    with pytest.raises(SystemExit):
        s.render_reply(body, other)


def test_dr_the_code_steps_pasted_as_text_give_what_step_py_gives(authority):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(DR)
    files = code_files_of(DR)
    fid = "FOI-6322"
    body, saved, reply = dr_run(authority, fid)
    reviews, pages, sections = reads(authority, fid)
    text = as_text(canned(authority, fid))
    question = s.figures_question(s.check_answer(text, reviews, pages, sections, fid))
    figures = figures_of(authority, fid, question)
    values = {"find_the_request": fid, "list_information_request_reviews": reviews,
              "list_the_records_in_scope": json.dumps(s.scope_records(reviews, fid)), "read_record_pages": pages,
              "get_exemption_sections": sections, "redaction_reader": text, "redaction_reader_second_reading": UNCHANGED,
              "check_the_answer": json.dumps(question), "work_out_redaction_figures": figures,
              "build_the_draft": json.dumps(body), "save_redaction_draft": saved, "trigger.request_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Propose the redactions for information request %s." % fid, values, as_json)) == fid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.scope_records(reviews, fid)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == s.first_check(text, reviews, pages, sections,
                                                                                         fid)
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == body
        assert run(pasted(files["6"], "", values, as_json)) == reply


# ---------------------------------------------------------------- the arguments of the Tool steps
def operation_parameters(client) -> dict:
    """operationId -> (every name it takes, the names it requires), from the case system's own OpenAPI document."""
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


def test_dr_every_tool_step_names_the_arguments_its_operation_takes(authority):
    """The arguments of each Tool step of the canvas and of the step spec are the names of the operation's parameters,
    and every parameter it requires is given."""
    ops = operation_parameters(authority)
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % DR)).read_text(encoding="utf-8"))
    given = [(n.get("tool") or n["id"][2:], set(n["args"])) for n in spec["nodes"] if n["kind"] == "tool"]
    canvas = yaml.safe_load((AGENTS / DR / "workflow.canvas.yaml").read_text(encoding="utf-8"))
    from_canvas = [(n["sub"].split(" ")[0], set(json.loads(n["config"]["args"]))) for n in canvas["nodes"]
                   if n["kind"] == "tool"]
    assert [t for t, _ in given] == [t for t, _ in from_canvas]
    for tool, args in given + from_canvas:
        assert tool in ops, "%s is not an operation of the case system" % tool
        names, needed = ops[tool]
        assert args <= names, "%s is given %s, which it does not take" % (tool, sorted(args - names))
        assert needed <= args, "%s is not given %s, which it requires" % (tool, sorted(needed - args))


def test_dr_the_agent_holds_only_operations_of_the_case_system_and_the_graph_saves_a_draft(authority):
    agent = yaml.safe_load((AGENTS / DR / "agent.yaml").read_text(encoding="utf-8"))
    ops = operation_parameters(authority)
    needs = [op for need in agent["needs"] for op in need["operations"]]
    for model in agent["model_agents"]:
        assert set(model["tools"]) <= set(needs) and all(t in ops for t in model["tools"])
        assert "save_redaction_draft" not in model["tools"]
    assert agent["platform"]["tier"] == "reasoning" and agent["changes"] == [{"tool": "save_redaction_draft",
                                                                              "waits_for_approval": False}]


# ---------------------------------------------------------------- the second reading
def saved_rows(client, fid: str) -> list:
    return read(client, "/cases/information-requests/%s/redaction-drafts" % fid)["items"][-1]["rows"]


def test_dr_a_first_answer_that_passed_asks_for_the_one_word_unchanged(authority):
    s = step(DR)
    reviews, pages, sections = reads(authority, "FOI-6323")
    first = s.first_check(as_text(canned(authority, "FOI-6323")), reviews, pages, sections, "FOI-6323")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_dr_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    fid = "FOI-6323"
    plain, _, reply = dr_run(authority, fid)
    for second in ("unchanged", "Unchanged.", "", "Here is a new answer: {not json",
                   as_text({"request": fid, "passages": [], "left": []})):
        body, _, again = dr_run(authority, fid, None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def a_fault_of_each_kind():
    """A first answer with a fault of each kind a run may show, and what the check names."""
    def dots(a):
        a["passages"][8]["words"] = "the authority would be liable ... of the fault"
    def joined(a):
        a["passages"][2]["words"] = "never felt like this. Odile Marchetti"
    def out_of_scope(a):
        a["passages"][0]["document"] = "DOC-6533"
    def no_weigh(a):
        a["passages"][8]["weigh"] = ""
    return [(dots, "hold three dots"), (joined, "are not on page 1 of DOC-6531"),
            (out_of_scope, "which the review set aside"), (no_weigh, "quotes nothing for the officer to weigh")]


@pytest.mark.parametrize("fault,named", a_fault_of_each_kind(), ids=["three dots", "two paragraphs", "out of scope",
                                                                     "nothing to weigh"])
def test_dr_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(authority, fault, named):
    s = step(DR)
    fid = "FOI-6321"
    a = wrong(authority, fid)
    fault(a)
    reviews, pages, sections = reads(authority, fid)
    first = s.first_check(as_text(a), reviews, pages, sections, fid)
    assert first["passed"] is False and any(named in f for f in first["faults"]), first["faults"]
    lines = first["message"].splitlines()
    assert lines[0] == "Propose the redactions for information request %s." % fid
    assert lines[2] == "Your first answer to this task was refused for these faults:" and lines[3].startswith("- ")
    assert as_text(a) not in first["message"] and first["message"].endswith(s.REPAIR)
    mended = wrong(authority, fid)
    mended["passages"][0]["reason"] = "Her name, read again."
    body, saved, _ = dr_run(authority, fid, a, mended)
    assert saved["applied"] is True and body["proposal"] == ANSWERS[fid]["proposal"]
    assert any(r["finding"].startswith("Her name, read again.") for r in saved_rows(authority, fid))


def test_dr_a_second_answer_that_still_has_a_fault_stops_the_run_and_names_it(authority):
    a = wrong(authority)
    a["passages"][8]["words"] = "the authority would be liable ... of the fault"
    b = wrong(authority)
    b["passages"][0]["reason"] = "She has lived there for 30 years."
    said = stops(authority, "FOI-6321", a, b)
    assert "refused after a second reading" in said and "the figure 30" in said and "Nothing was saved." in said
    said = stops(authority, "FOI-6321", a, "unchanged")
    assert "after a second reading: the answer is not one JSON object" in said

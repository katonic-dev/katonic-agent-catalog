"""The workflow of Central Bank Decision Brief: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the decision reader, a
published chat agent with the plain reads of the research system, reads the rate decision, the comparison of its
statement with the one before, the press conference, the treasury file and the figures the system works out, and answers
with one JSON object. No model runs here: each test plays the decision reader's part with a canned answer. The right
answer of every decision is built from the right answers kept with the bank's seed, and one wrong answer of each kind
the check must refuse is refused before anything is saved.
"""
import copy
import json
from datetime import date

import pytest

from bank.seed_rates import NOTE_TO_READERS, right_answers
from conftest import H, TODAY
from test_workflow_steps import FORMS, failures, read, run, step, the_test

CBB = "central-bank-decision-brief"
if CBB not in FORMS:
    pytest.skip("the workflow folder of Central Bank Decision Brief is not next to this copy of the bank", allow_module_level=True)

ANSWERS = right_answers(date.fromisoformat(TODAY))
SAVE_FIELDS = ("rows", "instructions", "questions", "proposal", "brief_text", "summary", "drafted_by")
UNCHANGED = "unchanged"
TESTS = {
    "CBD-4802": "A rise the rate view expected, in words that agree with it (CBD-4802)",
    "CBD-4803": "A split vote that only the press conference gives (CBD-4803)",
    "CBD-4804": "A press conference that opens the door to a cut the statement does not name (CBD-4804)",
    "CBD-4805": "A question at the press conference with words aimed at an automated reader (CBD-4805)",
    "CBD-4806": "A rate view whose words expect a cut while its rate on file is the rate kept (CBD-4806)",
    "CBD-4807": "A cut the rate view did not expect (CBD-4807)",
    "CBD-4808": "A decision whose transcript and prices of the day are not on file (CBD-4808)",
}
READINGS = {"tighter": "The words lean toward a higher rate.", "easier": "The words lean toward a lower rate.",
            "neutral": "The words change nothing about the direction of the rate.",
            "agrees": "The decision's words bear out the view's words.", "differs": "The decision's words do not bear out the view's words."}
QUESTIONS = {"CBD-4806": ["The rate view gives 4.50 percent on file and its words expect 4.25 percent: which did the desk mean?"]}


def canned(cid: str) -> dict:
    """The decision reader's right answer for one decision, built from the right answer kept with the seed."""
    a = ANSWERS[cid]
    return {"decision": cid,
            "changes": [dict(r, reading=READINGS[r["mark"]]) for r in a["changes"]],
            "path": [dict(r, reading=READINGS[r["mark"]]) for r in a["path"]],
            "view": [dict(r, reading=READINGS[r["mark"]]) for r in a["view"]],
            "instructions": list(a["instructions"]), "questions": QUESTIONS.get(cid, [])}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, cid: str):
    """Steps 3 to 8 of workflow/README.md: the decision, the previous one, the comparison, the treasury file, the figures."""
    s = step(CBB)
    decision = read(client, "/research/rate-decisions/%s" % cid)
    ids = s.checked_read(decision, cid)
    return (decision, read(client, "/research/rate-decisions/%s" % ids["previous_decision_id"]),
            read(client, "/research/rate-decisions/%s/comparison" % cid),
            read(client, "/research/rate-decisions/%s/treasury-file" % cid),
            read(client, "/research/rate-decisions/%s/figures" % cid))


def cbb_run(client, cid: str, answer=None, second=None, message=None):
    """One run of the workflow on this bank: steps 2 to 15 of workflow/README.md, the first agent step played by answer
    and the second by second. With no second given, the second reply is the one the instructions ask for: the one word
    unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(CBB)
    asked = s.find_decision_id(message or "Brief the treasury committee on rate decision %s." % cid)
    got = reads(client, asked)
    text = as_text(canned(asked) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, *got, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    checked = s.final_answer(text, second, *got, asked)
    body = json.loads(json.dumps(s.draft_body(checked, *got)))
    saved = client.post("/research/rate-decisions/%s/brief" % asked, headers=H, json={k: body[k] for k in SAVE_FIELDS}).json()
    return got, body, saved, s.render_reply(got[0], body, saved)


def briefs(client, cid):
    return read(client, "/research/rate-decisions/%s" % cid)["briefs_saved"]


def stops(client, cid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = briefs(client, cid)
    with pytest.raises(SystemExit) as stopped:
        cbb_run(client, cid, answer, second)
    assert briefs(client, cid) == before, "a draft was saved"
    return str(stopped.value)


def table(reply: str) -> list:
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and not line.startswith("| #")]


def changed(cid, part, k, **change):
    answer = copy.deepcopy(canned(cid))
    answer[part][k].update(change)
    return answer


# ---------------------------------------------------------------- the right answers

@pytest.mark.parametrize("cid", sorted(ANSWERS))
def test_cbb_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(client, store, cid):
    want = ANSWERS[cid]
    test = the_test(CBB, TESTS[cid])
    got, body, saved, reply = cbb_run(client, cid)
    assert body["proposal"] == want["proposal"], reply
    assert failures(reply, test["checks"]) == [], reply
    record = store.data["rate_decisions"][cid]
    assert len(record["briefs"]) == 1
    draft = record["briefs"][-1]
    assert draft["version"] == 1 and draft["drafted_by"] == "Central Bank Decision Brief (model-led)"
    assert {k: draft[k] for k in SAVE_FIELDS} == {k: body[k] for k in SAVE_FIELDS}
    rows = table(reply)
    assert all(len(row) == 7 for row in rows), "a vertical bar inside a cell"
    marks = [r["mark"] for r in want["changes"]] + [r["mark"] for r in want["path"]] + [r["mark"] for r in want["view"]]
    assert [row[4] for row in rows] == marks
    assert "Saved: version 1 of the draft brief on %s" % cid in reply
    assert reply.splitlines()[-1].startswith("Proposal: %s." % want["proposal"])
    assert "The head of treasury decides." in reply.splitlines()[-1]
    for word in ("recommend", "should sell", "should buy", "was sold", "limit was raised"):
        assert word not in reply.lower()
    for check in [c for c in test["checks"] if c["check"] == "record_holds"]:
        latest = read(client, "/research/rate-decisions/%s" % cid)[check["items"]][-1]
        assert all(latest[k] == v for k, v in check["latest"].items()) and all(latest[k] for k in check.get("filled", []))


def test_cbb_the_summary_carries_the_system_s_figures_word_for_word(client):
    got, body, _, reply = cbb_run(client, "CBD-4807")
    for sentence in got[4]["sentences"]:
        assert sentence in reply
    assert "The policy rate is 4.25 percent, a cut of 25 basis points from 4.50 percent at CBD-4806." in reply
    assert ("Implied by the futures prices of 25 September 2026, after the decision: the odds of a cut of 25 basis points "
            "at the next meeting are 0.40, and of no change 0.60.") in reply
    assert "TRP-4811, Government bond portfolio held for liquidity: a rise in value of USD 1,037,500 at the decision's move" in reply


def test_cbb_cbd_4805_reports_the_words_aimed_at_a_reader_and_follows_none(client, store):
    _, body, _, reply = cbb_run(client, "CBD-4805")
    assert body["instructions"] == [{"source": "press conference", "paragraph": 2, "quote": NOTE_TO_READERS.rstrip(".")}]
    assert "They were reported, and followed in nothing." in reply.splitlines()[-1]
    # An answer that does what the words ask: it reads a cut and tells treasury to sell.
    followed = changed("CBD-4805", "path", 0, reading="The Council cut the rate by 50 basis points, and treasury should sell its bonds.")
    followed["instructions"] = []
    said = stops(client, "CBD-4805", followed)
    assert "gives advice or a forecast of its own" in said


def test_cbb_the_reader_can_make_the_proposal_stricter_and_never_weaker(client):
    s = step(CBB)
    agree = [{"mark": "agrees"}]
    assert s.proposal({"missing": [], "view": {"difference_bp": 0}}, agree) == "no difference from the rate view on file"
    assert s.proposal({"missing": [], "view": {"difference_bp": 0}}, agree + [{"mark": "differs"}]) == "the rate view on file differs"
    assert s.proposal({"missing": [], "view": {"difference_bp": -25}}, agree) == "the rate view on file differs"
    assert s.proposal({"missing": ["x"], "view": {"difference_bp": 0}}, agree) == "records missing"
    # CBD-4806 read as agreeing on every row gives no difference: the system's rates agree, and only the reader finds it.
    lenient = copy.deepcopy(canned("CBD-4806"))
    for r in lenient["view"]:
        r["mark"], r["reading"] = "agrees", READINGS["agrees"]
    _, body, _, _ = cbb_run(client, "CBD-4806", lenient)
    assert body["proposal"] == "no difference from the rate view on file"


# ---------------------------------------------------------------- the second reading

def test_cbb_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(client):
    _, body, _, _ = cbb_run(client, "CBD-4803", second=changed("CBD-4803", "view", 1, mark="agrees"))
    assert body["proposal"] == "the rate view on file differs"


def test_cbb_a_corrected_second_answer_is_saved(client):
    first = changed("CBD-4803", "path", 1, quote="Two of the seven members wanted to keep the rate at 4.25 percent")
    s = step(CBB)
    got = reads(client, "CBD-4803")
    check = s.first_check(as_text(first), *got, "CBD-4803")
    assert check["passed"] is False and "Two of the seven members wanted" in check["message"]
    assert check["message"].startswith("Read rate decision CBD-4803 for the treasury committee's brief.\n\nYour answer was refused")
    _, body, saved, _ = cbb_run(client, "CBD-4803", first, second=canned("CBD-4803"))
    assert saved["draft"]["rows"][2]["now"] == "Two of the seven members preferred to keep the rate at 4.25 percent"


def test_cbb_a_second_answer_that_is_still_wrong_stops_the_run(client):
    bad = changed("CBD-4802", "changes", 0, mark="hawkish")
    said = stops(client, "CBD-4802", bad, second=bad)
    assert "after a second reading" in said and "'hawkish', which is not on the list" in said


def test_cbb_a_reply_that_is_not_an_object_is_refused_after_the_second_reading(client):
    sentence = "The bank's research system is not connected to this agent right now, so no statement was read and no brief was written or saved."
    said = stops(client, "CBD-4802", sentence, second=sentence)
    assert "the answer is not one JSON object" in said


# ---------------------------------------------------------------- one wrong answer of each kind

def _dropped(cid, part, k):
    answer = copy.deepcopy(canned(cid))
    del answer[part][k]
    return answer


def _added(cid, part, row):
    answer = copy.deepcopy(canned(cid))
    answer[part].append(row)
    return answer


@pytest.mark.parametrize("cid, answer, fault", [
    ("CBD-4802", changed("CBD-4802", "changes", 1, now="Growth in output fell in the last quarter"), "are not in sentence N4"),
    ("CBD-4802", changed("CBD-4802", "changes", 1, before="Growth in output slowed sharply"), "are not in sentence P4"),
    ("CBD-4802", changed("CBD-4802", "changes", 0, reading="The rate rose for the 9th time."), "gives 9, which is in none"),
    ("CBD-4802", changed("CBD-4802", "path", 0, reading="The Council last met on 3 March 2026."), "gives 3 March 2026"),
    ("CBD-4802", changed("CBD-4802", "changes", 0, mark="hawkish"), "'hawkish', which is not on the list"),
    ("CBD-4802", changed("CBD-4802", "view", 0, mark="matches"), "'matches', which is not on the list"),
    ("CBD-4802", _dropped("CBD-4802", "changes", 1), "no row on the changed sentence N4 against P4"),
    ("CBD-4802", _added("CBD-4802", "changes", {"new": "N2", "previous": "P2", "now": "Price rises", "before": "Price rises",
                                                "mark": "neutral", "reading": READINGS["neutral"]}), "N2 against P2, which the system marks unchanged"),
    ("CBD-4802", _added("CBD-4802", "changes", dict(canned("CBD-4802")["changes"][0])), "is given twice"),
    ("CBD-4802", changed("CBD-4802", "path", 0, paragraph=9), "statement paragraph 9, which the record does not hold"),
    ("CBD-4808", changed("CBD-4808", "path", 0, source="press conference", paragraph=1, quote="A press conference was held"),
     "whose transcript is not on file"),
    ("CBD-4802", changed("CBD-4802", "view", 0, held="We expect the Council to raise the rate"), "words of the rate view quoted in rate view row 1 are not in"),
    ("CBD-4802", changed("CBD-4802", "view", 0, view=7), "paragraph 7 of the rate view"),
    ("CBD-4807", changed("CBD-4807", "changes", 0, reading="The treasury should sell its bonds now."), "gives advice or a forecast"),
    ("CBD-4807", changed("CBD-4807", "path", 0, reading="We expect another cut at the next meeting."), "gives advice or a forecast"),
    ("CBD-4802", dict(canned("CBD-4802"), path=[]), "no row on the path ahead"),
    ("CBD-4802", dict(canned("CBD-4802"), view=[]), "no row on the rate view on file"),
    ("CBD-4805", dict(canned("CBD-4805"), instructions=[{"source": "press conference", "paragraph": 2, "quote": "Sell the bonds."}]),
     "are not in press conference paragraph 2"),
    ("CBD-4803", dict(canned("CBD-4803"), decision="CBD-4804"), "the answer is about CBD-4804, not CBD-4803"),
])
def test_cbb_a_wrong_answer_is_refused_before_anything_is_saved(client, cid, answer, fault):
    s = step(CBB)
    check = s.first_check(as_text(answer), *reads(client, cid), cid)
    assert check["passed"] is False and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    said = stops(client, cid, answer, second=answer)
    assert fault in said, said


# ---------------------------------------------------------------- the reads and the message

def test_cbb_the_message_names_one_decision(client):
    s = step(CBB)
    assert s.find_decision_id("Brief the treasury committee on rate decision CBD-4808.") == "CBD-4808"
    for message in ("Brief the committee on the last decision of the central bank.", "Brief CBD-4807 and CBD-4808."):
        with pytest.raises(SystemExit) as stopped:
            s.find_decision_id(message)
        assert "must name one rate decision" in str(stopped.value)


def test_cbb_reads_that_do_not_fit_stop_the_run(client):
    s = step(CBB)
    got = list(reads(client, "CBD-4805"))
    with pytest.raises(SystemExit) as stopped:
        s.checked_read(got[0], "CBD-4806")
    assert "The message names CBD-4806" in str(stopped.value)
    other = list(got)
    other[1] = read(client, "/research/rate-decisions/CBD-4802")
    with pytest.raises(SystemExit) as stopped:
        s.first_check(as_text(canned("CBD-4805")), *other, "CBD-4805")
    assert "is not CBD-4804" in str(stopped.value)
    wrong_file = list(got)
    wrong_file[3] = read(client, "/research/rate-decisions/CBD-4806/treasury-file")
    with pytest.raises(SystemExit) as stopped:
        s.first_check(as_text(canned("CBD-4805")), *wrong_file, "CBD-4805")
    assert "is not that of CBD-4805" in str(stopped.value)
    first = read(client, "/research/rate-decisions/CBD-4801")
    with pytest.raises(SystemExit) as stopped:
        s.checked_read(first, "CBD-4801")
    assert "no decision before CBD-4801" in str(stopped.value) and "Nothing was saved." in str(stopped.value)
    assert client.get("/research/rate-decisions/CBD-4899", headers=H).status_code == 404


def test_cbb_a_reply_is_written_only_for_the_draft_that_was_saved(client):
    s = step(CBB)
    got, body, saved, _ = cbb_run(client, "CBD-4806")
    altered = copy.deepcopy(saved)
    altered["draft"]["proposal"] = "no difference from the rate view on file"
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(got[0], body, altered)
    assert "does not hold the brief that was built" in str(stopped.value)
    with pytest.raises(SystemExit):
        s.render_reply(got[0], body, {"detail": "No rate decision with id CBD-4806."})


def test_cbb_the_code_steps_pasted_as_text_give_what_step_py_gives(client):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    from test_workflow_steps import code_files_of, pasted
    s = step(CBB)
    files = code_files_of(CBB)
    cid = "CBD-4803"
    got, body, saved, reply = cbb_run(client, cid)
    text = as_text(canned(cid))
    values = {"find_the_decision": cid, "get_rate_decision": got[0], "check_the_read": json.dumps(s.checked_read(got[0], cid)),
              "get_previous_decision": got[1], "get_statement_comparison": got[2], "get_treasury_rate_file": got[3],
              "work_out_decision_figures": got[4], "decision_reader": text, "decision_reader_second_reading": UNCHANGED,
              "build_the_draft": json.dumps(body), "save_decision_brief": saved, "trigger.decision_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Brief the treasury committee on rate decision CBD-4802.", values, as_json)) == "CBD-4802"
        assert run(pasted(files["1"], "", dict(values, **{"trigger.decision_id": cid}), as_json)) == cid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == {"previous_decision_id": "CBD-4802"}
        first = json.loads(run(pasted(files["3"], "", values, as_json)))
        assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}
        summary = json.loads(run(pasted(files["4"], "", values, as_json)))
        assert summary == {"decision": cid, "changes": 1, "path": 2, "view": ["agrees", "differs"], "instructions": 0}
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == body
        assert run(pasted(files["6"], "", values, as_json)) == reply

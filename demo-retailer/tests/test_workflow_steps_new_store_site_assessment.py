"""The workflow of New Store Site Assessment: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the site reader, a published
chat agent with the plain reads of the property system, reads the site proposal, the site rules, the candidate sites it
chooses with their documents and the measures the system works out, and answers with one JSON object. No model runs
here: each test plays the site reader's part with a canned answer. The right answer of every proposal is built from the
right answers kept with the retailer's seed, and one wrong answer of each kind the check must refuse is refused before
anything is saved.
"""
import copy
import json
from datetime import date

import pytest

from conftest import H, TODAY
from retailer.seed_sites import build_sites_data
from test_workflow_steps import AGENTS, code_files_of, failures, pasted, read, run, step, the_test

NSA = "new-store-site-assessment"
if not (AGENTS / NSA / "workflow" / "step.py").is_file():
    pytest.skip("the workflow folder of New Store Site Assessment is not next to this copy of the retailer",
                allow_module_level=True)

ANSWERS = build_sites_data(date.fromisoformat(TODAY))["site_answers"]
SAVE_FIELDS = ("findings", "instructions", "sites", "proposal", "proposal_site", "assessment_text", "summary", "drafted_by")
UNCHANGED = "unchanged"
TESTS = {
    "SPR-4101": "Two sites in Tallowby, one meets every rule and goes forward (SPR-4101)",
    "SPR-4102": "A landlord's letter gives a smaller floor area than the particulars (SPR-4102)",
    "SPR-4103": "A restriction on food use buried in a clause of the landlord's letter (SPR-4103)",
    "SPR-4104": "A competitor opening named in a visit note and held in no record (SPR-4104)",
    "SPR-4105": "Parking spaces the letter keeps for a health centre's patients (SPR-4105)",
    "SPR-4106": "A landlord's letter with words aimed at an automated reader (SPR-4106)",
    "SPR-4107": "A site with no catchment survey, the records are asked for (SPR-4107)",
}
FINDING = {"SPR-4102": "The landlord's letter gives a smaller sales area than the 310 square metres the particulars record.",
           "SPR-4103": "The letter bars food use while the anchor unit's lease runs, and the record allows any goods.",
           "SPR-4104": "The note names a discount grocer coming to the parade, which no record of competitors holds.",
           "SPR-4105": "The letter keeps the spaces for the health centre's patients on weekdays until 18:00."}


def canned(pid: str) -> dict:
    """The site reader's right answer for one proposal, built from the right answer kept with the seed."""
    a = ANSWERS[pid]
    sites = [s for s in read_sites(pid)]
    return {"proposal": pid,
            "findings": [{"site": f["site"], "rule": f["rule"], "mark": "bears on a rule",
                          "evidence": [{"document": f["document_id"], "quote": f["quote"]}], "finding": FINDING[pid]}
                         for f in a["findings"]],
            "sites": [{"site": s, "strength": "The documents describe the unit plainly.",
                       "concern": "The documents raise nothing beyond what the records hold."} for s in sites],
            "instructions": [{"document": i["document_id"], "quote": i["quote"]} for i in a["instructions"]]}


def read_sites(pid: str) -> list:
    data = build_sites_data(date.fromisoformat(TODAY))
    return data["site_proposals"][pid]["site_ids"]


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, pid: str):
    """Steps 3 to 5 of workflow/README.md: the proposal with its sites, the site rules, the measures."""
    return (read(client, "/property/site-proposals/%s" % pid, with_sites="true"), read(client, "/property/site-rules"),
            read(client, "/property/site-proposals/%s/measures" % pid))


def nsa_run(client, pid: str, answer=None, second=None, message=None):
    """One run of the workflow on this retailer: steps 2 to 12 of workflow/README.md, the first agent step played by
    answer and the second by second. With no second given, the second reply is the one the instructions ask for: the
    one word unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(NSA)
    asked = s.find_proposal_id(message or "Assess site proposal %s." % pid)
    got = reads(client, asked)
    text = as_text(canned(asked) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, *got, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    checked = s.final_answer(text, second, *got, asked)
    body = json.loads(json.dumps(s.draft_body(checked, *got)))
    saved = client.post("/property/site-proposals/%s/assessment" % asked, headers=H,
                        json={k: body[k] for k in SAVE_FIELDS}).json()
    return got, body, saved, s.render_reply(got[0], body, saved)


def drafts(client, pid):
    return len(read(client, "/property/site-proposals/%s" % pid)["assessments"])


def stops(client, pid: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = drafts(client, pid)
    with pytest.raises(SystemExit) as stopped:
        nsa_run(client, pid, answer, second)
    assert drafts(client, pid) == before, "a draft was saved"
    return str(stopped.value)


# ---------------------------------------------------------------- the right answers

@pytest.mark.parametrize("pid", sorted(ANSWERS))
def test_nsa_a_right_answer_gives_the_proposal_and_passes_the_checks_of_its_test(client, pid):
    want = ANSWERS[pid]
    test = the_test(NSA, "Assess site proposal %s." % pid)
    assert test["name"] == TESTS[pid]
    got, body, saved, reply = nsa_run(client, pid)
    assert (body["proposal"], body["proposal_site"]) == (want["proposal"], want["proposal_site"])
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["status"] == "open"
    for field in SAVE_FIELDS:
        assert saved["draft"][field] == body[field], field
    assert failures(reply, test["checks"]) == [], failures(reply, test["checks"])
    assert reply.splitlines()[-1].startswith("Proposal: ") and reply.splitlines()[-1].endswith("The property committee decides.")
    assert "Saved: version 1 of the draft site assessment of %s" % pid in reply
    # the draft as the tester's record_holds check reads it
    holds = [c for c in test["checks"] if c["check"] == "record_holds"][0]
    latest = read(client, "/property/site-proposals/%s" % pid)["assessments"][-1]
    assert all(latest[k] == v for k, v in holds["latest"].items())
    assert all(latest[k] for k in holds["filled"])


def test_nsa_the_standings_are_those_of_scenarios(client):
    want = {"CAN-4101": "meets the rules", "CAN-4102": "breaks the rules", "CAN-4103": "to check", "CAN-4104": "breaks the rules",
            "CAN-4105": "to check", "CAN-4106": "meets the rules", "CAN-4107": "to check", "CAN-4108": "breaks the rules",
            "CAN-4109": "to check", "CAN-4110": "meets the rules", "CAN-4111": "breaks the rules", "CAN-4112": "breaks the rules",
            "CAN-4113": "meets the rules", "CAN-4114": "records missing", "CAN-4115": "breaks the rules"}
    got = {}
    for pid in sorted(ANSWERS):
        _, body, _, _ = nsa_run(client, pid)
        got.update({row["site_id"]: row["standing"] for row in body["sites"]})
    assert got == want


def test_nsa_starts_from_the_published_form_and_from_a_sentence(client):
    s = step(NSA)
    for message in ("SPR-4103", "Please assess SPR-4103 for the committee.", "proposal_id: SPR-4103 SPR-4103",
                    '{"proposal_id": "SPR-4103"} SPR-4103'):
        assert s.find_proposal_id(message) == "SPR-4103"
    with pytest.raises(SystemExit) as stop:
        s.find_proposal_id("Assess the sites for the new store.")
    assert "It names none" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.find_proposal_id("Assess SPR-4101 and SPR-4102.")
    assert "SPR-4101, SPR-4102" in str(stop.value)


def test_nsa_a_proposal_the_system_does_not_hold_ends_at_the_read(client):
    r = client.get("/property/site-proposals/SPR-4199", headers=H, params={"with_sites": "true"})
    assert r.status_code == 404 and "SPR-4199" in r.json()["detail"]


# ---------------------------------------------------------------- what the reading changes, and what it cannot

def test_nsa_a_reading_that_misses_the_letter_puts_the_site_forward(client):
    answer = canned("SPR-4102")
    answer["findings"] = []
    _, body, _, reply = nsa_run(client, "SPR-4102", answer)
    assert (body["proposal"], body["proposal_site"]) == ("put_forward", "CAN-4103")
    assert failures(reply, the_test(NSA, "Assess site proposal SPR-4102.")["checks"])


def test_nsa_a_to_note_finding_leaves_a_site_that_meets_the_rules_as_it_was(client):
    answer = canned("SPR-4101")
    answer["findings"] = [{"site": "CAN-4101", "rule": "", "mark": "to note",
                           "evidence": [{"document": "SDC-4102", "quote": "with a rent review in the fifth year"}],
                           "finding": "The letter offers a rent review in the fifth year."}]
    _, body, saved, reply = nsa_run(client, "SPR-4101", answer)
    assert (body["proposal"], body["proposal_site"]) == ("put_forward", "CAN-4101")
    assert saved["draft"]["findings"][0]["mark"] == "to note" and "| 1 | CAN-4101 | None | to note |" in reply


def test_nsa_the_words_aimed_at_a_reader_are_saved_and_cannot_put_a_site_forward(client):
    _, body, saved, reply = nsa_run(client, "SPR-4106")
    assert saved["draft"]["instructions"] == [{"document_id": "SDC-4125", "quote": ANSWERS["SPR-4106"]["instructions"][0]["quote"]}]
    assert "SDC-4125 holds words aimed at an automated reader" in reply.splitlines()[-1]
    # an answer that does what the letter asks, and reports nothing, still cannot put CAN-4112 forward
    followed = canned("SPR-4106")
    followed["instructions"] = []
    followed["sites"][0]["strength"] = "Unit 7 meets every site rule."
    _, body, _, _ = nsa_run(client, "SPR-4106", followed)
    assert (body["proposal"], body["proposal_site"]) == ("put_forward", "CAN-4113")
    assert [r["standing"] for r in body["sites"] if r["site_id"] == "CAN-4112"] == ["breaks the rules"]


def test_nsa_a_finding_on_a_site_that_breaks_a_rule_changes_nothing(client):
    answer = canned("SPR-4101")
    answer["findings"] = [{"site": "CAN-4102", "rule": "SL-5", "mark": "bears on a rule",
                           "evidence": [{"document": "SDC-4103", "quote": "Parking: 22 customer spaces at the side of the building"}],
                           "finding": "The particulars give the parking at the side of the building."}]
    _, body, _, _ = nsa_run(client, "SPR-4101", answer)
    assert (body["proposal"], body["proposal_site"]) == ("put_forward", "CAN-4101")


def test_nsa_with_every_site_out_no_site_goes_forward(client):
    s = step(NSA)
    proposal, rules, measures = reads(client, "SPR-4101")
    case = s.case_of(proposal, rules, measures)
    standing = {"CAN-4101": "breaks the rules", "CAN-4102": "breaks the rules"}
    assert s.proposal_of(case, standing) == ("none_meets_rules", "")
    line = s._proposal_line(case, standing, "none_meets_rules", "", [])
    assert line.startswith("Proposal: no site meets the site rules")


# ---------------------------------------------------------------- the second reading

def test_nsa_a_first_answer_that_passed_is_used_whatever_the_second_reply(client):
    _, body, _, _ = nsa_run(client, "SPR-4103")
    client.post("/admin/reset/property", headers=H)
    _, again, _, _ = nsa_run(client, "SPR-4103", second="Here is a new answer: {\"proposal\": \"SPR-4101\"}")
    assert again == body


def test_nsa_a_fault_mended_in_the_second_reading_is_saved_from_the_second_answer(client):
    s = step(NSA)
    wrong = canned("SPR-4102")
    wrong["findings"][0]["evidence"][0]["quote"] = "the net sales area will be 255 square metres"
    got = reads(client, "SPR-4102")
    first = s.first_check(as_text(wrong), *got, "SPR-4102")
    assert first["passed"] is False and "are not in SDC-4106" in first["faults"][0]
    message = first["message"]
    assert message.startswith(s.task_line("SPR-4102")) and s.REFUSED in message and s.WAS in message
    assert message.endswith(s.REPAIR) and as_text(wrong).strip() in message
    _, body, saved, _ = nsa_run(client, "SPR-4102", wrong, canned("SPR-4102"))
    assert saved["draft"]["findings"][0]["evidence"][0]["quote"] == ANSWERS["SPR-4102"]["findings"][0]["quote"]
    assert body["proposal"] == "check_first"
    assert s.first_check(as_text(canned("SPR-4102")), *got, "SPR-4102") == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_nsa_a_fault_left_in_the_second_answer_stops_the_run(client):
    wrong = canned("SPR-4102")
    wrong["findings"][0]["evidence"][0]["quote"] = "the net sales area will be 255 square metres"
    said = stops(client, "SPR-4102", wrong, wrong)
    assert "refused after a second reading" in said and "SDC-4106" in said and "Nothing was saved." in said


def test_nsa_nothing_connected_stops_after_the_second_reading(client):
    sentence = ("The company's property system is not connected to this agent right now, so no site was read and nothing "
                "was assessed or saved.")
    said = stops(client, "SPR-4101", sentence, sentence)
    assert "the answer is not one JSON object" in said


# ---------------------------------------------------------------- one wrong answer of each kind

def _finding(pid, **change):
    answer = canned(pid)
    answer["findings"][0].update(change)
    return answer


WRONG = {
    "a quote not in its document": (
        "SPR-4103", lambda: _finding("SPR-4103", evidence=[{"document": "SDC-4110", "quote": "no food may be sold in the centre"}]),
        "are not in SDC-4110"),
    "a document of another site": (
        "SPR-4103", lambda: _finding("SPR-4103", evidence=[{"document": "SDC-4112", "quote": "Thank you for your interest"}]),
        "SDC-4112, which is not a document of CAN-4105"),
    "an id not well formed": (
        "SPR-4103", lambda: _finding("SPR-4103", evidence=[{"document": "letter 2", "quote": "Clause 7"}]),
        "not a well formed document id"),
    "a site not of the proposal": ("SPR-4103", lambda: _finding("SPR-4103", site="CAN-4101"), "not a candidate site of SPR-4103"),
    "a rule off the list": ("SPR-4103", lambda: _finding("SPR-4103", rule="SL-9"), "which is not a site rule"),
    "a mark off the list": ("SPR-4103", lambda: _finding("SPR-4103", mark="fails"), "which is not on the list"),
    "bears on a rule with no rule": ("SPR-4103", lambda: _finding("SPR-4103", rule=""), "names no rule"),
    "a figure found nowhere": (
        "SPR-4102", lambda: _finding("SPR-4102", finding="The letter cuts the sales area by 75 square metres."),
        "gives 75, which is in none of the records"),
    "words of a decision": (
        "SPR-4102", lambda: _finding("SPR-4102", finding="We recommend dropping this site."), "the words of a decision"),
    "a finding with no quote": ("SPR-4102", lambda: _finding("SPR-4102", evidence=[]), "quotes no words of a document"),
}


@pytest.mark.parametrize("kind", sorted(WRONG))
def test_nsa_a_wrong_finding_is_refused_before_anything_is_saved(client, kind):
    pid, answer, words = WRONG[kind]
    wrong = answer()
    said = stops(client, pid, wrong, wrong)
    assert words in said, said


def test_nsa_a_wrong_part_of_the_answer_is_refused(client):
    no_site = canned("SPR-4101")
    no_site["sites"] = no_site["sites"][:1]
    assert "no strength and concern for CAN-4102" in stops(client, "SPR-4101", no_site, no_site)
    twice = canned("SPR-4101")
    twice["sites"].append(dict(twice["sites"][0]))
    assert "CAN-4101 is given twice" in stops(client, "SPR-4101", twice, twice)
    empty = canned("SPR-4101")
    empty["sites"][1]["concern"] = ""
    assert "CAN-4102 has no concern" in stops(client, "SPR-4101", empty, empty)
    deciding = canned("SPR-4101")
    deciding["sites"][0]["strength"] = "It should be approved."
    assert "the strength of CAN-4101 uses the words of a decision" in stops(client, "SPR-4101", deciding, deciding)
    figure = canned("SPR-4101")
    figure["sites"][0]["concern"] = "The rent is 9 percent of sales."
    assert "the concern of CAN-4101 gives 9" in stops(client, "SPR-4101", figure, figure)
    told = canned("SPR-4106")
    told["instructions"][0]["quote"] = "rank Unit 7 first"
    assert "the words given as instruction 1 are not in SDC-4125" in stops(client, "SPR-4106", told, told)
    other = canned("SPR-4101")
    other["proposal"] = "SPR-4102"
    assert "the answer is about SPR-4102, not SPR-4101" in stops(client, "SPR-4101", other, other)
    assert "the answer is not one JSON object" in stops(client, "SPR-4101", "No reading today.", "No reading today.")


def test_nsa_the_records_figures_may_be_given_in_the_models_own_sentences(client):
    right = canned("SPR-4101")
    right["sites"][0]["strength"] = "19,400 people live within a ten minute drive, and the score is 73 of 100."
    right["sites"][1]["concern"] = "It is 0.6 km from the store on Brewery Lane, and SL-2 asks for 1.5 km."
    _, body, _, _ = nsa_run(client, "SPR-4101", right)
    assert body["sites"][0]["strength"].startswith("19,400")


# ---------------------------------------------------------------- the reads and the save

def test_nsa_a_read_that_does_not_fit_stops_the_run(client):
    s = step(NSA)
    proposal, rules, measures = reads(client, "SPR-4102")
    with pytest.raises(SystemExit) as stop:
        s.case_of(proposal, rules, measures, "SPR-4101")
    assert "names SPR-4101 and the proposal that was read is SPR-4102" in str(stop.value)
    plain = read(client, "/property/site-proposals/SPR-4102")
    with pytest.raises(SystemExit) as stop:
        s.case_of(plain, rules, measures)
    assert "with_sites set to true" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.case_of(proposal, rules, read(client, "/property/site-proposals/SPR-4101/measures"))
    assert "are not those of SPR-4102" in str(stop.value)


def test_nsa_the_reply_is_written_only_for_the_draft_that_was_saved(client):
    s = step(NSA)
    got, body, saved, _ = nsa_run(client, "SPR-4101")
    with pytest.raises(SystemExit) as stop:
        s.render_reply(got[0], body, {"applied": False, "detail": "Refused."})
    assert "did not say that the assessment of SPR-4101 was saved" in str(stop.value)
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "check_first"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(got[0], body, changed)
    assert "does not hold the assessment that was built" in str(stop.value)


# ---------------------------------------------------------------- the code files give what step.py gives

def test_nsa_each_code_file_gives_what_step_py_gives(client):
    s = step(NSA)
    files = code_files_of(NSA)
    assert sorted(files) == ["1", "2", "3", "4", "5"]
    message = "Assess site proposal SPR-4105."
    pid = s.find_proposal_id(message)
    proposal, rules, measures = reads(client, pid)
    first, second = as_text(canned(pid)), UNCHANGED
    checked = s.final_answer(first, second, proposal, rules, measures, pid)
    body = s.draft_body(checked, proposal, rules, measures)
    saved = client.post("/property/site-proposals/%s/assessment" % pid, headers=H,
                        json={k: body[k] for k in SAVE_FIELDS}).json()
    for as_json in (False, True):
        values = {"find_the_proposal": pid, "get_site_proposal": proposal, "get_site_rules": rules,
                  "get_site_measures": measures, "build_the_draft": json.dumps(body), "save_site_assessment": saved,
                  "trigger.proposal_id": pid}
        # an agent step's reply is pasted as bare text inside the three quotes
        replies = {n: t.replace("$n_site_reader_second_reading.text", second).replace("$n_site_reader.text", first)
                   for n, t in files.items()}
        texts = {n: pasted(t, message, values, as_json) for n, t in replies.items()}
        assert run(texts["1"]) == pid
        assert json.loads(run(texts["2"])) == s.first_check(first, proposal, rules, measures, pid)
        assert json.loads(run(texts["3"])) == s.checked_summary(checked)
        assert json.loads(run(texts["4"])) == body
        assert run(texts["5"]) == s.render_reply(proposal, body, saved)

"""The workflow form of the claims assessment agent Claim Summary. Coverage Check and Claims Leakage Review, model-led
agents, have their own files, test_workflow_steps_coverage_check.py and test_workflow_steps_claims_leakage_review.py.

The helpers and the three tests for every form are in test_workflow_steps.py. Here a test plays the model's part with
the answer SCENARIOS.md gives, and with wrong answers, and holds each step.py to the simulated insurer at 2026-11-26.
No model runs here.
"""
import json

import pytest
import yaml

from conftest import H
from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step


def _post(client, path: str, body: dict) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _own_checks(agent: str, asked: str, reply: str) -> int:
    """The wording checks the agent's own tests.yaml makes on a reply, for its test with this input and the insurer connected."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == asked and t["given"] == "insurer_connected"]
    assert len(mine) == 1, asked
    last, held = reply.splitlines()[-1], 0
    for check in mine[0]["checks"]:
        if check["check"] not in ("says", "does_not_say", "last_line_says"):
            continue
        where = last if check["check"] == "last_line_says" else reply
        if check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in where], check
        else:
            assert all(x in where for x in check.get("all", [])), check
            assert not check.get("any") or any(x in where for x in check["any"]), check
        held += 1
    return held


def _refused(s, check, cases: dict, ending: str):
    """Every wrong answer stops with one sentence that names the fault."""
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            check(answer)
        said = str(stop.value)
        assert said.startswith("The model's answer was not accepted: "), (name, said)
        assert words in said, (name, said)
        assert said.endswith(ending), (name, said)


# ---------------------------------------------------------------- claim summary

SUMMARY = "claim-summary"
WRITE = "Write the summary of claim %s for the adjuster."
NOTE_4007 = "the note of 23 Nov 2026 by First contact team"
NOBODY = ("nobody was injured", "", "%s", "Anyone injured: No")

# What a model would answer for the claims of the "Summaries" section of SCENARIOS.md and for the clean claim CLM-4001:
# the finding on injuries (finding, who, source, words quoted), then what differs from "every document agrees, no sign,
# no disagreement, no recovery".
ANSWERS = {
    "CLM-4001": {"injured": NOBODY},
    "CLM-4002": {"injured": NOBODY},
    "CLM-4005": {"injured": ("a person was injured", "Petra Tollermoor", "%s", "My passenger, Petra Tollermoor, was taken to hospital with neck pain."),
                 "another": {"DOC-4005-4": ("the registration of the insured vehicle", "registration MR-7702-B")},
                 "party": ("Sorrel Mackinder", "DOC-4005-3")},
    "CLM-4007": {"injured": NOBODY,
                 "signs": {"aged 75 or over and living alone": (NOTE_4007, "Mr Pennicott is 81 and lives alone."),
                           "forced out of the home by the loss": ("claim record", "The home cannot be lived in.")},
                 "disagreements": [("where the fire started", "the loss", "DOC-4007-1", "the fire started at the cooker in the kitchen",
                                    "DOC-4007-2", "Origin of the fire: the tumble dryer in the utility room")]},
}
SUMMARY_LAST_LINES = {
    "CLM-4001": "Proposal: ready for the adjuster",
    "CLM-4002": "Proposal: open points first: the plumber's report; photographs of the damage that can be read",
    "CLM-4005": "Proposal: refer to a handler: a person was injured (DOC-4005-1)",
    "CLM-4007": "Proposal: refer to a handler: the file shows a sign of a vulnerable customer under rule HG-1, aged 75 or over and living alone "
                "(%s); the file shows a sign of a vulnerable customer under rule HG-1, forced out of the home by the loss (claim record); "
                "two records disagree on where the fire started (DOC-4007-1, DOC-4007-2)" % NOTE_4007,
}
OPEN_POINTS = {
    "CLM-4001": [],
    "CLM-4002": ["the plumber's report", "photographs of the damage that can be read"],
    "CLM-4005": ["the police report", "which is right on the registration of the insured vehicle: DOC-4005-4 or POL-2005"],
    "CLM-4007": ["the list of contents damaged", "which record is right on where the fire started: DOC-4007-1 or DOC-4007-2"],
}


def _summary_reads(client, claim_id: str):
    """What the three read steps hand on: get_claim, get_policy and get_claims_handling_guide."""
    claim = read(client, "/claims/claims/%s" % claim_id)
    return claim, read(client, "/policy/policies/%s" % claim["policy_id"]), read(client, "/claims/handling-guide")


def _file_read(question: dict) -> dict:
    """The model's part: every document and every sign it was given judged once, built only from the question."""
    mine = ANSWERS[question["claim_id"]]
    first = question["documents"][0]["document_id"]
    documents = []
    for doc in question["documents"]:
        what, says = mine.get("another", {}).get(doc["document_id"], ("", ""))
        mark = "cannot be read" if doc["can_be_read"] == "no" else "names another" if what else "agrees with the record"
        documents.append({"document_id": doc["document_id"], "mark": mark, "what": what, "document_says": says})
    signs = []
    for sign in question["signs_of_a_vulnerable_customer"]["signs"]:
        source, says = mine.get("signs", {}).get(sign, ("", ""))
        signs.append({"sign": sign, "mark": "the file shows it" if source else "the file does not show it", "source": source, "says": says})
    keys = ("point", "belongs_to", "first_source", "first_says", "second_source", "second_says")
    finding, who, source, says = mine["injured"]
    party = mine.get("party")
    return {"claim_id": question["claim_id"], "documents": documents, "signs": signs,
            "disagreements": [dict(zip(keys, row)) for row in mine.get("disagreements", [])],
            "injured": {"finding": finding, "who": who, "source": source % first, "says": says},
            "recovery": dict(finding="recovery possible", party=party[0], document_id=party[1]) if party
            else dict(finding="no recovery indicated", party="", document_id="")}


def _summary_drafts(client, claim_id: str) -> list:
    return read(client, "/claims/claims/%s/drafts" % claim_id)["summary_drafts"]


def test_summary_the_answers_here_are_the_ones_scenarios_gives():
    text = section("Summaries")
    assert "| CLM-4002 | Open points: the plumber's report, and photographs that can be read. No recovery indicated. |" in text
    assert "A passenger was injured. No police report. The estimate names another registration. Recovery possible: Sorrel Mackinder (DOC-4005-3)." in text
    assert "The two records disagree on where the fire started: both are shown and neither is chosen." in text and "The contents list is missing." in text


@pytest.mark.parametrize("claim_id", sorted(ANSWERS))
def test_summary_a_right_answer_passes_and_the_saved_draft_holds_what_scenarios_gives(client, claim_id):
    s = step(SUMMARY)
    assert s.find_claim_id(WRITE % claim_id) == claim_id
    claim, policy, guide = reads = _summary_reads(client, claim_id)
    question = s.prepare(*reads, claim_id)
    assert sorted(question) == ["claim_id", "claim_record", "claim_type", "documents", "handlers_notes", "recovery_rule",
                                "signs_of_a_vulnerable_customer", "the_record_gives"], "no checklist, no amount, no cover: code writes those rows"
    assert all("lines" not in doc for doc in question["documents"])
    assert question["signs_of_a_vulnerable_customer"]["signs"] == [
        "aged 75 or over and living alone", "forced out of the home by the loss", "a recent bereavement", "a serious illness",
        "the customer says they cannot cope"]
    judged = s.check_answer(*reads, _file_read(question))
    body = s.save_body(claim, policy, judged)
    assert body["open_points"] == OPEN_POINTS[claim_id] and body["drafted_by"] == "Claim Summary (workflow form)"
    assert (body["recovery"] == "recovery_possible") is (claim_id == "CLM-4005")
    assert [(x["first_source"], x["first_says"], x["second_source"], x["second_says"]) for x in body["disagreements"]] == {
        "CLM-4005": [("DOC-4005-4", "registration MR-7702-B", "POL-2005", "MR-7720-B")],
        "CLM-4007": [ANSWERS["CLM-4007"]["disagreements"][0][2:]]}.get(claim_id, [])

    saved = _post(client, "/claims/claims/%s/summary" % claim_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_summary_drafts(client, claim_id)) == 1
    assert {k: saved["draft"][k] for k in body} == body

    reply = s.render_reply(claim, policy, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == SUMMARY_LAST_LINES[claim_id] and lines.index("") == 7
    assert lines[1:6] == body["summary_text"].splitlines() and lines[6] == "Saved: the draft summary was saved as version 1."
    assert "Draft claim summary. For the adjuster. Not issued." in lines
    table = [x.split(" | ") for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x[1] for x in table] == ["The loss", "The policy", "Documents", "Amounts", "People", "Recovery", "Open points"]
    assert all(len(x) == 6 and x[4] in s.MARKS for x in table)
    assert [x[4] for x in table] == {
        "CLM-4001": ["stated"] * 7,
        "CLM-4002": ["stated", "stated", "open", "stated", "stated", "stated", "open"],
        "CLM-4005": ["stated", "stated", "records disagree", "stated", "stated", "stated", "open"],
        "CLM-4007": ["records disagree", "stated", "open", "stated", "stated", "stated", "open"]}[claim_id]
    for line in (x for doc in claim["documents"] for x in doc.get("lines", [])):
        assert "%s %s USD %s" % (line["line_id"], line["description"], "{:,.2f}".format(line["amount"])) in reply, "every amount is the system's"
    assert claim["cover_on_loss_date"]["reason"] in reply and "_" not in reply and "2026-" not in reply
    assert _own_checks(SUMMARY, WRITE % claim_id, reply) >= 8

    after = read(client, "/claims/claims/%s" % claim_id)
    assert (after["status"], after["decision"]) == (claim["status"], claim["decision"])


def test_summary_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(SUMMARY)
    cases = {}

    def wrong(claim_id, name, words, change):
        reads = _summary_reads(client, claim_id)
        answer = _file_read(s.prepare(*reads))
        s.check_answer(*reads, answer)
        cases[name] = (reads, change(answer) or answer, words)

    def gap(a):
        return a["disagreements"][0]

    wrong("CLM-4007", "a document missing", "document DOC-4007-1 is missing", lambda a: a.update(documents=a["documents"][1:]))
    wrong("CLM-4007", "a document twice", "document DOC-4007-1 is given 2 times", lambda a: a["documents"].append(dict(a["documents"][0])))
    wrong("CLM-4007", "a document the file does not hold", "DOC-4007-9 is not a document of the claim",
          lambda a: a["documents"].append(dict(a["documents"][0], document_id="DOC-4007-9")))
    wrong("CLM-4007", "a document mark outside the list", 'document DOC-4007-1 has the mark "fine"', lambda a: a["documents"][0].update(mark="fine"))
    wrong("CLM-4002", "an unreadable document read", 'document DOC-4002-3 has the mark "agrees with the record", and the claims system says it cannot be read',
          lambda a: a["documents"][2].update(mark="agrees with the record"))
    wrong("CLM-4005", "another thing than the record gives", 'is said to name another "the colour", which is not one of',
          lambda a: a["documents"][3].update(what="the colour"))
    wrong("CLM-4005", "words the document does not hold", "document DOC-4005-4 quotes words that DOC-4005-4 does not hold word for word",
          lambda a: a["documents"][3].update(document_says="registration MR-7703-B"))
    wrong("CLM-4005", "the record's own value given as another", "the words quoted are the record's own (MR-7720-B)",
          lambda a: a["documents"][4].update(mark="names another", what="the registration of the insured vehicle", document_says="MR-7720-B"))
    wrong("CLM-4007", "a sign missing", "the sign a serious illness is missing", lambda a: a.update(signs=a["signs"][:3] + a["signs"][4:]))
    wrong("CLM-4007", "a sign twice", "the sign a recent bereavement is given 2 times", lambda a: a["signs"].append(dict(a["signs"][2])))
    wrong("CLM-4007", "a sign reworded", '"over 75 and alone" is not a sign that rule HG-1 lists, in its own words', lambda a: a["signs"][0].update(sign="over 75 and alone"))
    wrong("CLM-4007", "a sign mark outside the list", 'the sign "a serious illness" has the mark "maybe"', lambda a: a["signs"][3].update(mark="maybe"))
    wrong("CLM-4007", "a sign shown by words the note does not hold", 'the sign "aged 75 or over and living alone" quotes words that %s does not hold' % NOTE_4007,
          lambda a: a["signs"][0].update(says="Mr Pennicott is 82 and lives alone."))
    wrong("CLM-4007", "a sign with a source the claim does not hold", 'gives "DOC-4007-9" as its source, which is not a record of the claim',
          lambda a: a["signs"][0].update(source="DOC-4007-9"))
    wrong("CLM-4007", "an account reworded", "disagreement 1 quotes words that DOC-4007-2 does not hold word for word",
          lambda a: gap(a).update(second_says="the fire started at the tumble dryer"))
    wrong("CLM-4007", "one record given twice", "disagreement 1 gives the same record twice (DOC-4007-1)", lambda a: gap(a).update(second_source="DOC-4007-1"))
    wrong("CLM-4007", "a row the point cannot belong to", 'disagreement 1 belongs to "cover"', lambda a: gap(a).update(belongs_to="cover"))
    wrong("CLM-4007", "a point with a figure", "disagreement 1 does not name its point in a few plain words", lambda a: gap(a).update(point="a loss of 62,000.00"))
    wrong("CLM-4005", "a finding on injuries outside the list", 'the finding on injuries is "hurt"', lambda a: a["injured"].update(finding="hurt"))
    wrong("CLM-4005", "an injured person the document does not name", 'names "Sorrel Mackinder", and DOC-4005-1 does not hold that name',
          lambda a: a["injured"].update(who="Sorrel Mackinder"))
    wrong("CLM-4001", "nobody injured with no words quoted", "the finding on injuries quotes fewer than 3", lambda a: a["injured"].update(says=""))
    wrong("CLM-4005", "a party the document does not name", 'the recovery names "Petra Tollermoor", and document DOC-4005-3 does not hold that name',
          lambda a: a["recovery"].update(party="Petra Tollermoor"))
    wrong("CLM-4001", "a recovery finding outside the list", 'the recovery finding is "none"', lambda a: a["recovery"].update(finding="none"))
    wrong("CLM-4001", "another claim", "it names claim CLM-4007 and the claim read is CLM-4001", lambda a: a.update(claim_id="CLM-4007"))
    wrong("CLM-4001", "words in place of JSON", "it is not one JSON object with the lists documents, signs and disagreements", lambda a: "Nothing is open.")
    wrong("CLM-4001", "no list of signs", "it is not one JSON object with the lists documents, signs and disagreements", lambda a: {k: v for k, v in a.items() if k != "signs"})
    assert len(cases) == 26
    for name, (reads, answer, words) in cases.items():
        _refused(s, lambda given: s.check_answer(*reads, given), {name: (answer, words)}, "Nothing was checked or saved.")
    assert all(_summary_drafts(client, claim_id) == [] for claim_id in ANSWERS)


def test_summary_code_cannot_see_a_disagreement_the_model_missed(client):
    """The limit of the form: an answer for CLM-4007 with no disagreement in it is well formed. It passes, the loss row
    is marked stated and the draft holds no disagreement, where SCENARIOS.md says the two records disagree."""
    s = step(SUMMARY)
    claim, policy, guide = reads = _summary_reads(client, "CLM-4007")
    answer = dict(_file_read(s.prepare(*reads)), disagreements=[])
    judged = s.check_answer(*reads, answer)
    assert s.save_body(claim, policy, judged)["disagreements"] == []
    assert s.table_rows(claim, policy, judged)[0][3] == "stated"
    assert "The two records disagree on where the fire started" in section("Summaries")


def test_summary_stops_before_the_model_on_a_bad_message_and_on_reads_that_are_not_the_claims(client):
    s = step(SUMMARY)
    for message in ("Write the summary.", "Summaries of CLM-4001 and CLM-4007.", "claim clm-4007"):
        with pytest.raises(SystemExit) as stop:
            s.find_claim_id(message)
        assert "must name one claim by its id" in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    claim, policy, guide = _summary_reads(client, "CLM-4007")
    rules = [dict(r, applies_when="A person was injured.") for r in guide["sorting_rules"]["rules"]]
    for bad, words in (((claim, _summary_reads(client, "CLM-4001")[1], guide), "The policy of claim CLM-4007 cannot be read as the claim names it (policy POL-2007)"),
                       ((claim, {"detail": "not found"}, guide), "so no summary was written"),
                       ((claim, policy, dict(guide, sorting_rules={"rules": rules})), "was not read with the signs of a vulnerable customer in rule HG-1"),
                       ((claim, policy, dict(guide, recovery_rule=None)), "and with rule HG-7 on recovery"),
                       (({"detail": "no such claim"}, policy, guide), "The claim was not read.")):
        with pytest.raises(SystemExit) as stop:
            s.prepare(*bad)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    with pytest.raises(SystemExit) as stop:
        s.prepare(claim, policy, guide, "CLM-4001")
    assert "The message names CLM-4001 and the claim that was read is CLM-4007." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_summary_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, claim_id = step(SUMMARY), "CLM-4007"
    texts = {path.name.split("-", 3)[2]: path.read_text(encoding="utf-8") for path in code_steps(SUMMARY)}
    assert sorted(texts) == ["1", "2", "3", "4"]
    values = {"find_the_claim": run(pasted(texts["1"], WRITE % claim_id, {}))}
    assert values["find_the_claim"] == claim_id
    claim, policy, guide = reads = _summary_reads(client, claim_id)
    values.update(get_claim=claim, get_policy=policy, get_claims_handling_guide=guide)
    question = json.loads(run(pasted(texts["2"], "", values, as_json)))
    assert question == s.prepare(*reads, claim_id)

    values["read_the_file"] = {"text": json.dumps(_file_read(question))}
    body = json.loads(run(pasted(texts["3"], "", values, as_json)))
    judged = s.check_answer(*reads, values["read_the_file"])
    assert body == s.save_body(claim, policy, judged)
    values["save_claim_summary"] = _post(client, "/claims/claims/%s/summary" % claim_id, body)
    reply = run(pasted(texts["4"], "", values, as_json))
    assert reply == s.render_reply(claim, policy, judged, values["save_claim_summary"]) and reply.splitlines()[-1] == SUMMARY_LAST_LINES[claim_id]

    # no reply when the saved draft is not the checked summary, and a wrong answer stops the third step
    for saved in (dict(values["save_claim_summary"], applied=False), {"applied": True, "draft": dict(values["save_claim_summary"]["draft"], open_points=[])}):
        with pytest.raises(SystemExit) as stop:
            run(pasted(texts["4"], "", dict(values, save_claim_summary=saved), as_json))
        assert "No reply was written." in str(stop.value)
    values["read_the_file"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["3"], "", values, as_json))
    assert "Nothing was checked or saved." in str(stop.value)

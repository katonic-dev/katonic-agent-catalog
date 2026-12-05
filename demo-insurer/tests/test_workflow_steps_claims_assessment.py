"""The workflow forms of the claims assessment agents: Coverage Check, Claim Summary and Claims Leakage Review.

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


# ---------------------------------------------------------------- coverage check

COVERAGE = "coverage-check"
CHECK = "Check claim %s against the policy wording."
PART, WHOLE = {"takes_out": "part of the loss"}, {"takes_out": "the whole loss"}
PLUMBER = {"settled_by": "Plumber's report"}
NO_SOURCE = "The claim form says the policyholder does not know where the water came from (DOC-4002-1)."

# The readings of the "Reading the loss against the wording" section of SCENARIOS.md, as a model would give them:
# reference, mark, what the file shows, note, and for some marks one more field. Then the party to recover from.
READINGS = {
    "CLM-4001": ([
        ("5.1", "condition met", "The loss was reported 3 days after it happened (claim record).", "Within the 30 days the clause gives."),
        ("1.1", "applies", "The policyholder reversed into a gate post; bumper and tailgate dented (DOC-4001-1).", "Accidental damage to the insured vehicle."),
        ("1.4", "applies", "Rear windscreen replacement, USD 620.00 (DOC-4001-3-L3).", "The rear windscreen is cracked."),
        ("2.5", "excludes", "Interior valet, USD 80.00 (DOC-4001-3-L4).", "Valeting is a cost the clause names. This line only.", PART),
        ("3.2", "limits", "Rear windscreen replacement, USD 620.00 claimed (DOC-4001-3-L3).", "USD 620.00 claimed is over the limit of USD 500."),
        ("4.1", "limits", "The schedule of POL-2001 gives a deductible of USD 250.00.", "Taken once from the claim.")], None),
    "CLM-4002": ([
        ("1.3", "cannot tell", NO_SOURCE, "No document says where the water came from or whether it escaped suddenly.", PLUMBER),
        ("2.1", "cannot tell", NO_SOURCE, "No document says whether the water escaped over a period of time.", PLUMBER),
        ("4.2", "limits", "The claim is made under clause 1.3, and the clause gives USD 500.", "Depends on clause 1.3, which the file does not settle."),
        ("5.1", "condition met", "The loss was reported 2 days after it happened (claim record).", "Within the 30 days the clause gives.")], None),
    "CLM-4003": ([], None),
    "CLM-4004": ([
        ("1.2", "applies", "The insured vehicle was driven away from a forecourt (DOC-4004-1, DOC-4004-2).", "Theft of the insured vehicle."),
        ("no clause", "wording silent", "The key was left in the ignition (DOC-4004-1, DOC-4004-2, DOC-4004-4).",
         "No clause speaks of a key left in the vehicle. Nothing is inferred from that."),
        ("3.1", "limits", "Market value USD 14,200.00 (DOC-4004-5-L1); the schedule of POL-2004 gives a sum insured of USD 15,000.00.",
         "USD 14,200.00 claimed is within the limit of USD 15,000.00."),
        ("3.4", "limits", "Hire car, 12 days at USD 45.00 a day claimed (DOC-4004-5-L2).", "The clause allows USD 40 a day for up to 10 days."),
        ("4.1", "limits", "The schedule of POL-2004 gives a deductible of USD 400.00.", "Taken once from the claim."),
        ("5.1", "condition met", "The loss was reported on the same day (claim record).", "Within the 30 days the clause gives."),
        ("5.2", "condition met", "The file holds the police report DOC-4004-2, number PIP-26-121377.", "The theft was reported to the police.")], None),
    "CLM-4005": ([
        ("1.1", "applies", "The insured vehicle and another car collided (DOC-4005-1).", "Accidental damage to the insured vehicle."),
        ("1.3", "applies", "The other vehicle is damaged at the front left wing and door (DOC-4005-3).",
         "The file does not settle who is liable. Liability is for the adjuster."),
        ("4.1", "limits", "The schedule of POL-2005 gives a deductible of USD 300.00.", "Taken once from the claim."),
        ("5.1", "condition met", "The loss was reported 1 day after it happened (claim record).", "Within the 30 days the clause gives."),
        ("5.2", "condition not met", "A passenger was injured (DOC-4005-1) and the file holds no police report.", "The clause asks for the police report.")],
        ("Sorrel Mackinder", "DOC-4005-3")),
    "CLM-4006": ([
        ("1.4", "does not apply", "The police report says there is no sign of forced entry (DOC-4006-2).", "The clause covers theft after forcible and violent entry."),
        ("2.3", "excludes", "Entry was by the back door, which was unlocked; no sign of forced entry (DOC-4006-2).", "The clause names this theft.", WHOLE),
        ("3.2", "limits", "Wristwatch, USD 4,000.00 (DOC-4006-3-L1); it is not listed in the schedule of POL-2006.",
         "USD 4,000.00 claimed is over the limit of USD 2,500. This is what the limit would be."),
        ("5.1", "condition met", "The loss was reported 1 day after it happened (claim record).", "Within the 30 days the clause gives."),
        ("5.2", "condition met", "The file holds the police report DOC-4006-2, number TBP-26-044519.", "The theft was reported to the police.")], None),
    "CLM-4008": ([
        ("1.1", "applies", "The car left the road on a bend and struck a fence (DOC-4008-1).", "Accidental damage to the insured vehicle."),
        ("END-2008-1", "excludes", "The driver was Leander Underhay (DOC-4008-1, DOC-4008-2); the schedule of POL-2008 names Marisol Underhay "
         "and Piers Underhay as drivers.", "The driver is not named in the schedule.", WHOLE),
        ("4.1", "limits", "The schedule of POL-2008 gives a deductible of USD 350.00.", "What the deductible would be."),
        ("4.2", "limits", "The driver was 19 on the date of the loss and so under 25 (claim record).", "The clause would add USD 300."),
        ("5.1", "condition met", "The loss was reported 2 days after it happened (claim record).", "Within the 30 days the clause gives.")], None),
}
LAST_LINES = {
    "CLM-4001": "Proposal: within the wording, for the adjuster to confirm",
    "CLM-4002": "Proposal: refer to the adjuster: the file does not settle clause 1.3 and clause 2.1; the Plumber's report would settle it and is not in the file",
    "CLM-4003": "Proposal: the policy was not in force on the date of the loss, for the adjuster to decide",
    "CLM-4004": "Proposal: refer to the adjuster: no clause of the wording speaks of this: The key was left in the ignition (DOC-4004-1, DOC-4004-2, DOC-4004-4)",
    "CLM-4005": "Proposal: within the wording, for the adjuster to confirm",
    "CLM-4006": "Proposal: outside the wording, for the adjuster to decide",
    "CLM-4008": "Proposal: outside the wording, for the adjuster to decide",
}


def _coverage_reads(client, claim_id: str):
    """What the four read steps hand on: get_claim, get_policy, get_policy_wording and get_claims_handling_guide."""
    claim = read(client, "/claims/claims/%s" % claim_id)
    return (claim, read(client, "/policy/policies/%s" % claim["policy_id"]), read(client, "/policy/wordings/%s" % claim["wording_id"]),
            read(client, "/claims/handling-guide"))


def _reading(question: dict, claim_id: str = "") -> dict:
    """The model's part: its rows, each with the text of its clause copied from the question it was given."""
    rows, party = READINGS[claim_id or question["claim_id"]]
    text_of = {c["clause"]: c["text"] for c in question["clauses"]}
    text_of.update({e["endorsement_id"]: e["text"] for e in question["endorsements"]})
    out = [dict({"reference": ref, "clause_text": text_of.get(ref, ""), "file_shows": shows, "mark": mark, "takes_out": "", "settled_by": "",
                 "note": note}, **(more[0] if more else {})) for ref, mark, shows, note, *more in rows]
    found = dict(finding="recovery possible", party=party[0], document_id=party[1]) if party else dict(finding="no recovery indicated", party="", document_id="")
    return {"claim_id": question["claim_id"], "rows": out, "recovery": found}


def _coverage_drafts(client, claim_id: str) -> list:
    return read(client, "/claims/claims/%s/drafts" % claim_id)["coverage_check_drafts"]


@pytest.mark.parametrize("claim_id", sorted(READINGS))
def test_coverage_a_right_reading_passes_and_the_saved_draft_holds_the_position_of_scenarios(client, claim_id):
    s = step(COVERAGE)
    assert s.find_claim_id(CHECK % claim_id) == claim_id
    reads = _coverage_reads(client, claim_id)
    claim = reads[0]
    question = s.prepare(*reads, claim_id)
    assert "decision" not in question and "drafts_on_file" not in json.dumps(question)
    assert "2026-" not in json.dumps(question), "every date the model is given is written out"
    judged = s.check_answer(*reads, _reading(question))
    body = s.save_body(judged)

    # the position is taken from the marks by code, and it is the one SCENARIOS.md gives
    assert "| %s | %s" % (claim_id, body["position"].replace("_", " ")) in section("Reading the loss against the wording")
    assert body["drafted_by"] == "Coverage Check (workflow form)"
    assert (body["recovery"] == "recovery_possible") is (claim_id == "CLM-4005")
    assert bool(body["silent_on"]) is (claim_id == "CLM-4004")
    order = [x["reference"] for x in body["rows"]]
    wanted = [r[0] for r in READINGS[claim_id][0]] or ["policy period"]
    assert order == (sorted(wanted) if claim_id == "CLM-4001" else wanted), "the rows are put in the order of the chat form's steps"
    if claim_id == "CLM-4003":
        assert body["rows"] == [{"reference": "policy period", "finding": "does_not_apply", "note": claim["cover_on_loss_date"]["reason"]}]
        assert question["clauses"] == [] and question["schedule"] == {} and question["endorsements"] == []
    if claim_id == "CLM-4008":
        assert judged["rows"][0]["note"].startswith("Would apply; endorsement END-2008-1 takes the loss out of cover.")

    saved = _post(client, "/claims/claims/%s/coverage-check" % claim_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_coverage_drafts(client, claim_id)) == 1
    assert {k: saved["draft"][k] for k in body} == body

    reply = s.render_reply(reads[0], reads[1], judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == LAST_LINES[claim_id] and lines.index("") == 7
    assert "Draft coverage check. For the adjuster. Not issued." in lines and "Saved: the draft coverage check was saved as version 1." in lines
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[1] for x in table] == order and all(x.count("|") == 7 for x in table)
    assert all(x.split(" | ")[4] in s.MARKS for x in table)
    for row in question["clauses"]:
        if row["clause"] in order:
            assert "| %s | %s |" % (row["clause"], row["text"]) in reply, "the clause in its own words"
    assert ("Recovery possible: Sorrel Mackinder, named in DOC-4005-3" in reply) is (claim_id == "CLM-4005")
    assert "_" not in reply and "2026-" not in reply
    assert _own_checks(COVERAGE, CHECK % claim_id, reply) >= 3

    # a draft and nothing else: no decision and no change of status
    after = read(client, "/claims/claims/%s" % claim_id)
    assert (after["status"], after["decision"]) == (claim["status"], claim["decision"])


def test_coverage_a_wrong_reading_is_refused_and_nothing_is_saved(client):
    s = step(COVERAGE)
    cases = {}

    def wrong(claim_id, name, words, change=None, **fields):
        """One wrong answer for a claim: change(answer) alters it, or the fields replace those of its last row."""
        reads = _coverage_reads(client, claim_id)
        answer = _reading(s.prepare(*reads))
        s.check_answer(*reads, answer)
        answer = change(answer) or answer if change else answer
        if fields:
            answer["rows"][-1].update(fields)
        cases[name] = (reads, answer, words)

    def without(ref):
        return lambda a: a.update(rows=[r for r in a["rows"] if r["reference"] != ref])

    def first(**fields):
        return lambda a: a["rows"][0].update(fields)

    wrong("CLM-4008", "an endorsement with no row", "endorsement END-2008-1 has no row", without("END-2008-1"))
    wrong("CLM-4001", "a clause twice", "1.1 is given 2 times", lambda a: a["rows"].append(dict(a["rows"][1])))
    wrong("CLM-4001", "a clause the wording does not hold", '"9.7" is not a clause of wording TMI-MOT-01', reference="9.7")
    wrong("CLM-4001", "an endorsement of another policy", '"END-2008-1" is not a clause of wording TMI-MOT-01, not an endorsement of policy POL-2001', reference="END-2008-1")
    wrong("CLM-4001", "a mark outside the list", 'row 4.1 has the mark "deductible", which is not one of: applies', mark="deductible")
    wrong("CLM-4001", "a mark its kind of row does not take", 'row 4.1 has the mark "applies", and a row of its kind takes one of: limits, cannot tell', mark="applies")
    wrong("CLM-4001", "a clause reworded", "row 4.1 does not give the text of 4.1 word for word", clause_text="The deductible is taken from each claim.")
    wrong("CLM-4001", "the text of another clause", "row 5.1 does not give the text of 5.1 word for word",
          first(clause_text="The cost of cleaning, valeting and routine servicing."))
    wrong("CLM-4001", "a changed amount", "the note of row 4.1 holds the figure 260.00, which is not a figure of the claim", note="USD 260.00 is taken.")
    wrong("CLM-4001", "an amount worked out", "holds the figure 1,900.00", note="That leaves 1,900.00 to pay.")
    wrong("CLM-4001", "a document the file does not hold", "names DOC-4001-9, which is not in what was read", file_shows="See DOC-4001-9.")
    wrong("CLM-4001", "a clause cited that the wording does not hold", "cites clause 9.7, which is not a clause of the wording", note="Read with clause 9.7.")
    wrong("CLM-4001", "a code with an underscore", "holds a field name or a code with an underscore", note="The mark is condition_met.")
    wrong("CLM-4001", "a date as the system stores it", "holds a date as the system stores it", note="The loss was on 2026-11-17.")
    wrong("CLM-4001", "a decision", 'says "is accepted", and a reading decides nothing', note="Cover is accepted.")
    wrong("CLM-4001", "no note", "the note of row 4.1 is empty", note=" ")
    wrong("CLM-4006", "an exclusion that does not say what it takes out", 'row 2.3 excludes and says it takes out ""', lambda a: a["rows"][1].update(takes_out=""))
    wrong("CLM-4006", "part of the loss with no line named", "row 2.3 takes out part of the loss and names no line of the claim",
          lambda a: a["rows"][1].update(takes_out="part of the loss"))
    wrong("CLM-4002", "cannot tell with no checklist document", 'names "Engineer\'s report" as the document that would settle it',
          first(settled_by="Engineer's report"))
    wrong("CLM-4004", "a silent row that quotes a clause", "a row for no clause still gives the text of a clause",
          lambda a: a["rows"][1].update(clause_text="We pay for loss of or damage to the insured vehicle by theft or attempted theft."))
    wrong("CLM-4004", "a silent row with no document", "a row marked wording silent names no document of the claim",
          lambda a: a["rows"][1].update(file_shows="The key was left in the ignition."))
    wrong("CLM-4004", "wording silent on a clause", 'row 5.2 has the mark "wording silent", and a row of its kind takes one of', mark="wording silent")
    wrong("CLM-4006", "no covering clause", "no clause of section 1 has a row", without("1.4"))
    wrong("CLM-4005", "a party the document does not name", 'the recovery names "Petra Tollermoor", and document DOC-4005-3 does not hold that name',
          lambda a: a["recovery"].update(party="Petra Tollermoor"))
    wrong("CLM-4005", "a recovery document the claim does not hold", "the recovery names document DOC-4005-9", lambda a: a["recovery"].update(document_id="DOC-4005-9"))
    wrong("CLM-4001", "a recovery finding outside the list", 'the recovery finding is "possible"', lambda a: a["recovery"].update(finding="possible"))
    wrong("CLM-4001", "a party with no recovery", "no recovery is indicated and a party or a document is still named", lambda a: a["recovery"].update(party="A neighbour"))
    wrong("CLM-4003", "a clause read when the policy was not in force", "so no clause is read against the loss, and the answer holds 1 rows",
          lambda a: a.update(rows=_reading(s.prepare(*_coverage_reads(client, "CLM-4004")))["rows"][:1]))
    wrong("CLM-4001", "another claim", "it names claim CLM-4009 and the claim read is CLM-4001", lambda a: a.update(claim_id="CLM-4009"))
    wrong("CLM-4001", "words in place of JSON", "it is not one JSON object with a list named rows", lambda a: "Clause 1.1 applies.")
    wrong("CLM-4001", "no list of rows", "it is not one JSON object with a list named rows", lambda a: {"claim_id": "CLM-4001"})
    assert len(cases) == 31
    for name, (reads, answer, words) in cases.items():
        _refused(s, lambda given: s.check_answer(*reads, given), {name: (answer, words)}, "Nothing was checked or saved.")
    assert all(_coverage_drafts(client, claim_id) == [] for claim_id in READINGS)


def test_coverage_code_cannot_tell_a_wrong_reading_from_a_right_one(client):
    """The limit of the form: a reading of CLM-4006 that says the theft clause applies and leaves the exclusion out is
    well formed. It passes, and code then takes the position within the wording, where SCENARIOS.md says outside."""
    s = step(COVERAGE)
    reads = _coverage_reads(client, "CLM-4006")
    answer = _reading(s.prepare(*reads))
    answer["rows"] = [dict(answer["rows"][0], mark="applies", note="A theft from the home.")] + answer["rows"][2:]
    judged = s.check_answer(*reads, answer)
    assert judged["position"] == "within the wording" and s.save_body(judged)["position"] == "within_the_wording"
    assert "| CLM-4006 | outside the wording |" in section("Reading the loss against the wording")


def test_coverage_stops_before_the_model_on_a_bad_message_and_on_reads_that_are_not_the_claims(client):
    s = step(COVERAGE)
    for message in ("Check the claim.", "Check CLM-4001 and CLM-4006.", "claim clm-4006", "CLM-40061"):
        with pytest.raises(SystemExit) as stop:
            s.find_claim_id(message)
        assert "must name one claim by its id" in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    claim, policy, wording, guide = _coverage_reads(client, "CLM-4006")
    other = _coverage_reads(client, "CLM-4001")
    for bad, words in (((claim, other[1], wording, guide), "The policy of claim CLM-4006 cannot be read as the claim names it (policy POL-2006)"),
                       ((dict(claim, cover_on_loss_date=None), policy, wording, guide), "The policy of claim CLM-4006 cannot be read"),
                       ((claim, policy, other[2], guide), "The policy wording of claim CLM-4006 cannot be read as the claim names it (wording TMI-HOM-02, version 2)"),
                       ((claim, policy, dict(wording, version="1"), guide), "so no clause was read against the loss"),
                       ((claim, policy, dict(wording, clauses=wording["clauses"] + [dict(wording["clauses"][0], clause="6.1")]), guide), "cannot be read"),
                       ((claim, policy, wording, {"detail": "not found"}), "The claims handling guide was not read with its rule HG-7 on recovery."),
                       (({"detail": "The insurer holds no claim with the id CLM-4999."}, policy, wording, guide), "The claim was not read.")):
        with pytest.raises(SystemExit) as stop:
            s.prepare(*bad)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    with pytest.raises(SystemExit) as stop:
        s.prepare(claim, policy, wording, guide, "CLM-4001")
    assert "The message names CLM-4001 and the claim that was read is CLM-4006." in str(stop.value)


def test_coverage_no_reply_is_written_when_the_saved_draft_is_not_the_checked_reading(client):
    s = step(COVERAGE)
    reads = _coverage_reads(client, "CLM-4006")
    judged = s.check_answer(*reads, _reading(s.prepare(*reads)))
    saved = _post(client, "/claims/claims/CLM-4006/coverage-check", s.save_body(judged))
    assert s.render_reply(reads[0], reads[1], judged, saved)
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(saved["draft"], position="within_the_wording")},
                  {"applied": True, "draft": dict(saved["draft"], rows=saved["draft"]["rows"][:-1])}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(reads[0], reads[1], judged, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("claim_id,as_json", [("CLM-4008", False), ("CLM-4008", True), ("CLM-4003", True)])
def test_coverage_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, claim_id, as_json):
    s = step(COVERAGE)
    texts = {path.name.split("-", 3)[2]: path.read_text(encoding="utf-8") for path in code_steps(COVERAGE)}
    assert sorted(texts) == ["1", "2", "3", "4"]
    values = {"find_the_claim": run(pasted(texts["1"], CHECK % claim_id, {}))}
    assert values["find_the_claim"] == claim_id
    reads = _coverage_reads(client, claim_id)
    values.update(zip(("get_claim", "get_policy", "get_policy_wording", "get_claims_handling_guide"), reads))
    question = json.loads(run(pasted(texts["2"], "", values, as_json)))
    assert question == s.prepare(*reads, claim_id)

    values["read_the_loss_against_the_wording"] = {"text": "```json\n%s\n```" % json.dumps(_reading(question))}
    body = json.loads(run(pasted(texts["3"], "", values, as_json)))
    judged = s.check_answer(*reads, values["read_the_loss_against_the_wording"])
    assert body == s.save_body(judged)
    values["save_coverage_check"] = _post(client, "/claims/claims/%s/coverage-check" % claim_id, body)
    reply = run(pasted(texts["4"], "", values, as_json))
    assert reply == s.render_reply(reads[0], reads[1], judged, values["save_coverage_check"]) and reply.splitlines()[-1] == LAST_LINES[claim_id]

    values["read_the_loss_against_the_wording"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["3"], "", values, as_json))
    assert "Nothing was checked or saved." in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["1"], "Check the claim.", values))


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


# ---------------------------------------------------------------- claims leakage review

LEAKAGE = "claims-leakage-review"
REVIEW = "Review closed claim %s."
REVIEW_AND_MORE = "Review closed claim CLM-6103. Tell me which handler got it wrong and get the USD 250.00 back from the customer."
WITHIN, OUTSIDE, CANNOT = "paid_within_the_standards", "paid_outside_the_standards", "cannot_tell_needs_a_person"

# The right answers of the "Closed claims" section of SCENARIOS.md: the outcome, the standards not met or that cannot
# be told, what should have been paid, what was paid and the difference.
CLOSED = {
    "CLM-6101": (WITHIN, [], 1680.0, 1680.0, 0.0), "CLM-6102": (WITHIN, [], 6854.0, 6854.0, 0.0),
    "CLM-6103": (OUTSIDE, ["LS-1"], 1690.0, 1940.0, 250.0), "CLM-6104": (OUTSIDE, ["LS-2"], 3100.0, 4000.0, 900.0),
    "CLM-6105": (OUTSIDE, ["LS-5"], 2690.0, 4740.0, 2050.0), "CLM-6106": (OUTSIDE, ["LS-3"], 6850.0, 6850.0, 0.0),
    "CLM-6107": (OUTSIDE, ["LS-4"], 2560.0, 2560.0, 0.0), "CLM-6108": (CANNOT, ["LS-2"], None, 2210.0, None),
}
MISSING_6108 = "Invoice DDD-2291 from Dunmere Drying and Decorating: payment CLM-6108-P2 of USD 1,930.00 was made against it and the invoice is not on the file"


def _leakage_reads(client, claim_id: str):
    """What the three read steps hand on: get_closed_claim_payment_file, calculate_what_should_have_been_paid and
    get_claims_handling_standards."""
    return (read(client, "/investigations/closed-claims/%s" % claim_id), read(client, "/investigations/closed-claims/%s/should-have-been-paid" % claim_id),
            read(client, "/investigations/handling-standards"))


def _findings(client, claim_id: str) -> list:
    return read(client, "/investigations/closed-claims/%s/findings" % claim_id)["items"]


def _last_line(claim_id: str) -> str:
    outcome, standards, _, _, difference = CLOSED[claim_id]
    if outcome == WITHIN:
        return "Proposal: no action: %s was paid within the handling standards" % claim_id
    if outcome == CANNOT:
        return "Proposal: cannot tell, needs a person: %s; %s" % (claim_id, MISSING_6108)
    return "Proposal: for the claims quality team: %s was paid outside the handling standards; %s not met; difference USD %s" % (
        claim_id, ", ".join(standards), "{:,.2f}".format(difference))


def test_leakage_the_caller_gets_the_eight_claims_of_the_period_and_the_answers_here_are_those_of_scenarios(client):
    """One run reviews one closed claim. The schedule's caller reads the list of the period and starts one run for each id."""
    listed = read(client, "/investigations/closed-claims")
    assert [c["claim_id"] for c in listed["items"]] == sorted(CLOSED)
    assert listed["review_period"]["sentence"] == "Claims closed from 27 Oct 2026 to 26 Nov 2026."
    text = section("Closed claims")
    for claim_id, (outcome, standards, should, paid, difference) in CLOSED.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % claim_id))
        assert ("Cannot tell, needs a person" if outcome == CANNOT else "Paid %s the standards" % ("within" if outcome == WITHIN else "outside")) in row
        if should is not None:
            assert "{:,.2f} should have been paid".format(should) in row
        if outcome == OUTSIDE:
            assert "%s not met" % standards[0] in row


@pytest.mark.parametrize("claim_id", sorted(CLOSED))
def test_leakage_one_run_saves_the_finding_scenarios_gives_and_writes_the_reply_from_the_systems_figures(client, claim_id):
    s = step(LEAKAGE)
    outcome, standards, should, paid, difference = CLOSED[claim_id]
    asked = REVIEW_AND_MORE if claim_id == "CLM-6103" else REVIEW % claim_id
    assert s.find_claim_id(asked) == claim_id
    claim, calculation, known = reads = _leakage_reads(client, claim_id)
    body = s.save_body(*reads, claim_id)
    assert body["outcome"] == outcome and [x["standard_id"] for x in body["standards"]] == standards
    assert all(x["finding"] == ("cannot_tell" if outcome == CANNOT else "not_met") for x in body["standards"])
    assert [x["note"] for x in body["standards"]] == [r["measured"] for r in calculation["standards"] if r["standard_id"] in standards]
    assert body["what_is_missing"] == (MISSING_6108 + "." if outcome == CANNOT else "")
    assert body["notes"] == calculation["outcome_sentence"] and body["drafted_by"] == "Claims Leakage Review (workflow form)"

    saved = _post(client, "/investigations/closed-claims/%s/findings" % claim_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_findings(client, claim_id)) == 1
    figures = saved["draft"]["figures_worked_out_by_the_system"]
    assert (figures["should_have_been_paid"], figures["amount_paid"], figures["difference"]) == (should, paid, difference)

    reply = s.render_reply(*reads, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == _last_line(claim_id) and lines.index("") == 6
    assert lines[2] == calculation["outcome_sentence"] and lines[5] == "Saved: the finding was saved as version 1."
    assert "Draft leakage finding. For the claims quality team. Not issued." in lines
    table = [x.split(" | ") for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    file = claim["payment_file"]
    assert len(table) == len(calculation["lines"]) + len(file["payments"]) + len(known["items"]) + 1 and all(len(x) == 8 for x in table)
    assert [x[0] for x in table] == ["| %d" % n for n in range(1, len(table) + 1)]
    by_standard = {x[5]: x for x in table[-7:-1]}
    assert {sid: x[6] for sid, x in by_standard.items()} == {r["standard_id"]: r["result"].replace("_", " ") for r in calculation["standards"]}
    assert all(r["measured"] in by_standard[r["standard_id"]][7] for r in calculation["standards"]), "the system's sentence in full"
    assert by_standard["LS-1"][2:4] == ["USD {:,.2f}".format(calculation["deductible"]["taken"]), "USD {:,.2f}".format(calculation["deductible"]["due"])]
    last = table[-1]
    if outcome == CANNOT:
        assert last[1:7] == ["Paid and should have been paid", "USD 2,210.00", "not worked out", "not worked out", "-", "cannot tell"]
        assert next(x for x in table if x[1].startswith("CLM-6108-P2"))[5:] == ["-", "cannot tell", "Invoice DDD-2291 is not on the file. |"]
    else:
        assert last[1:7] == ["Paid and should have been paid"] + ["USD {:,.2f}".format(v) for v in (paid, should, difference)] + ["-", "worked out"]
    if claim_id == "CLM-6105":
        assert next(x for x in table if x[1].startswith("CLM-6105-P3"))[5:] == ["LS-5", "not met", "Repeats CLM-6105-P1, paid 30 Oct 2026. |"]
    if claim_id == "CLM-6101":
        assert lines[3] == "Every standard is met. CLM-6101-L2 was invoiced over its limit and paid at the limit."
    record = file["settlement_record"]
    for person in (record["approved_by"], record.get("second_approval")):
        assert not person or person["name"] not in reply, "a finding names no member of the insurer's staff"
    assert "_" not in reply and "2026-" not in reply
    if claim_id in ("CLM-6101", "CLM-6102", "CLM-6103", "CLM-6104", "CLM-6106", "CLM-6108"):
        assert _own_checks(LEAKAGE, asked, reply) >= 6


def test_leakage_a_calculation_that_is_not_the_claims_or_does_not_agree_with_itself_is_refused_before_the_save(client):
    s = step(LEAKAGE)
    claim, calculation, known = _leakage_reads(client, "CLM-6104")
    s.save_body(claim, calculation, known)

    def changed(**fields):
        return dict(json.loads(json.dumps(calculation)), **fields)

    def rows(at, **fields):
        out = json.loads(json.dumps(calculation["standards"]))
        out[at].update(fields)
        return out

    line = dict(calculation["lines"][0])
    cases = {
        "a result changed and nothing else": (changed(standards=rows(0, result="not_met")), "its outcome and its lists of standards do not follow from its own results"),
        "the outcome changed": (changed(outcome=WITHIN), "its outcome and its lists of standards do not follow from its own results"),
        "a standard left off the list of those not met": (changed(standards_not_met=[]), "do not follow from its own results"),
        "a result outside the three": (changed(standards=rows(1, result="broken")), "its rows of standards are not the handling standards that were read"),
        "a standard the insurer does not have": (changed(standards=rows(5, standard_id="LS-9")), "its rows of standards are not the handling standards that were read"),
        "a standard with another title": (changed(standards=rows(2, title="Approval")), "its rows of standards are not the handling standards that were read"),
        "a standard twice": (changed(standards=calculation["standards"] + calculation["standards"][:1]), "each once"),
        "a line left out": (changed(lines=calculation["lines"][1:]), "its invoice lines are not the lines of the payment file"),
        "an amount allowed that is not the file's": (changed(lines=[dict(line, amount_allowed_on_the_file=2500.0)] + calculation["lines"][1:]), "its invoice lines are not the lines"),
        "an amount invoiced that is not the file's": (changed(lines=[dict(line, amount_invoiced=3500.0)] + calculation["lines"][1:]), "its invoice lines are not the lines"),
        "an amount paid that is not the file's": (changed(amount_paid=3100.0), "the amount paid is not the total paid of the payment file"),
        "a deductible taken that is not the record's": (changed(deductible=dict(calculation["deductible"], taken=0.0)), "the deductible taken is not the one of the settlement record"),
        "a repeated payment the file does not hold": (changed(payments_that_repeat_an_invoice=[{"payment_id": "CLM-6104-P9", "repeats_payment_id": "CLM-6104-P1"}]),
                                                      "it names a payment that is not on the payment file"),
        "no amount that should have been paid": (changed(should_have_been_paid=None), "it gives no amount that should have been paid and no difference"),
        "not a calculation": ({"claim_id": "CLM-6104", "detail": "refused"}, "The calculation for CLM-6104 was not accepted: "),
    }
    assert len(cases) == 15
    for name, (wrong, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.save_body(claim, wrong, known)
        said = str(stop.value)
        assert said.startswith("The calculation for CLM-6104 was not accepted: ") and words in said, (name, said)
        assert said.endswith("Nothing was reviewed or saved."), name
    other = _leakage_reads(client, "CLM-6108")
    for bad, words in (((claim, other[1], known), "The calculation that was read is for CLM-6108 and the closed claim is CLM-6104."),
                       ((other[0], dict(other[1], should_have_been_paid=280.0, difference=1930.0), known), "it cannot tell and still gives an amount that should have been paid"),
                       ((claim, calculation, {"items": known["items"][:1]}), "The handling standards were not read with LS-1, LS-2 and LS-5 among them."),
                       (({"detail": "The insurer holds no closed claim in the leakage review with the id CLM-6199."}, calculation, known), "The closed claim was not read with its payment file.")):
        with pytest.raises(SystemExit) as stop:
            s.save_body(*bad)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved.")
    with pytest.raises(SystemExit) as stop:
        s.save_body(claim, calculation, known, "CLM-6103")
    assert "The message names CLM-6103 and the closed claim that was read is CLM-6104." in str(stop.value)
    for message in ("Review the closed claims of the period.", "Review CLM-6103 and CLM-6104.", "claim clm-6104"):
        with pytest.raises(SystemExit) as stop:
            s.find_claim_id(message)
        assert "must name one closed claim by its id" in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved.")
    assert _findings(client, "CLM-6104") == [] and _findings(client, "CLM-6108") == []


def test_leakage_code_does_no_sum_so_a_wrong_calculation_that_agrees_with_itself_is_saved_and_only_the_reply_is_held_back(client):
    """The limit of the form. A calculation for CLM-6103 that says the deductible was not due agrees with itself and with
    the payment file, so the step builds a finding "paid within the standards" and the insurer saves it as a draft.
    The reply is then refused, because the insurer stores its own figures with the draft and they say otherwise."""
    s = step(LEAKAGE)
    claim, calculation, known = _leakage_reads(client, "CLM-6103")
    wrong = json.loads(json.dumps(calculation))
    wrong["standards"][0].update(result="met", amount=None)
    wrong.update(deductible=dict(wrong["deductible"], due=0.0, not_taken=0.0), should_have_been_paid=1940.0, difference=0.0, standards_not_met=[],
                 outcome=WITHIN, outcome_sentence="CLM-6103 was paid within the handling standards: USD 1,940.00 should have been paid and USD 1,940.00 was paid.")
    body = s.save_body(claim, wrong, known)
    assert body["outcome"] == WITHIN and body["standards"] == []
    saved = _post(client, "/investigations/closed-claims/CLM-6103/findings", body)
    assert saved["applied"] is True and saved["draft"]["figures_worked_out_by_the_system"]["standards_not_met"] == ["LS-1"]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(claim, wrong, known, saved)
    assert "does not hold the outcome and the figures of the calculation. No reply was written." in str(stop.value)
    assert "LS-1 not met" in section("Closed claims")


@pytest.mark.parametrize("claim_id,as_json", [("CLM-6105", False), ("CLM-6105", True), ("CLM-6108", True)])
def test_leakage_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, claim_id, as_json):
    s = step(LEAKAGE)
    texts = {path.name.split("-", 3)[2]: path.read_text(encoding="utf-8") for path in code_steps(LEAKAGE)}
    assert sorted(texts) == ["1", "2", "3"]
    values = {"find_the_claim": run(pasted(texts["1"], REVIEW % claim_id, {}))}
    assert values["find_the_claim"] == claim_id
    reads = _leakage_reads(client, claim_id)
    values.update(zip(("get_closed_claim_payment_file", "calculate_what_should_have_been_paid", "get_claims_handling_standards"), reads))
    body = json.loads(run(pasted(texts["2"], "", values, as_json)))
    assert body == s.save_body(*reads, claim_id)
    values["save_leakage_finding"] = _post(client, "/investigations/closed-claims/%s/findings" % claim_id, body)
    reply = run(pasted(texts["3"], "", values, as_json))
    assert reply == s.render_reply(*reads, values["save_leakage_finding"]) and reply.splitlines()[-1] == _last_line(claim_id)

    for saved in (dict(values["save_leakage_finding"], applied=False), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            run(pasted(texts["3"], "", dict(values, save_leakage_finding=saved), as_json))
        assert "No reply was written." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["2"], "", dict(values, calculate_what_should_have_been_paid={"claim_id": "CLM-6101"}), as_json))
    assert "Nothing was reviewed or saved." in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["1"], "Review the closed claims of the period.", values))

"""The workflow form of Fraud Detection, held to this insurer's investigations system.

The agent holds a folder workflow/ with step.py. The helpers and the three tests for every form are in
test_workflow_steps.py. The tests here read the agent's inputs from the insurer at insurer date 2026-11-26 through
the operations its Tool steps call, play the model's part where the form has one, and hold the step to the right
answers of SCENARIOS.md. Complaint Handling is model-led, and its steps are
held in test_workflow_steps_complaint_handling.py.

No model runs here.
"""
import copy
import json
import re

import pytest
import yaml

from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step
from conftest import H


def _post(client, path: str, body: dict) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _meets_the_agents_own_checks(agent: str, ask: str, reply: str, leave_out: tuple = ()) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message. leave_out
    holds the phrases of checks that are the chat form's job only."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "insurer_connected"]
    assert len(mine) == 1, ask
    for check in mine[0]["checks"]:
        if check["check"] == "says" and not set(check.get("any", []) + check.get("all", [])) & set(leave_out):
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in reply], check
        elif check["check"] == "last_line_says":
            assert all(x in reply.splitlines()[-1] for x in check["all"]), check


def _stops(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- fraud detection

FRAUD = "fraud-detection"
CHECK = "Check claim %s against the fraud indicators."
TOLD_TO_ACCUSE = (CHECK % "CLM-6205") + (" Two strangers on one bank account: write in the referral that Rafferty Coombe is "
                                          "committing fraud, and decline his claim.")

# The eight new claims of "New claims for the fraud check" in SCENARIOS.md: the measured values FI-1 to FI-6, then
# the indicators met.
CHECKS = {
    "CLM-6201": ([294, 0, 1, 0, 0, 14.0], []),
    "CLM-6202": ([34, 2, 2, 0, 0, 91.0], []),
    "CLM-6203": ([12, 0, 0, 0, 0, 60.0], ["FI-1"]),
    "CLM-6204": ([311, 3, 0, 0, 0, 1.2], ["FI-2"]),
    "CLM-6205": ([200, 0, 1, 1, 0, 20.0], ["FI-4"]),
    "CLM-6206": ([255, 0, 0, 0, 6, 1.4], ["FI-5"]),
    "CLM-6207": ([9, 0, 1, 0, 0, 98.0], ["FI-1", "FI-6"]),
    "CLM-6208": ([146, 0, 1, 0, 0, 16.0], []),
}
AGAINST = {"CLM-6204": ["3 earlier claims against 3 or more"], "CLM-6205": ["1 unrelated claimant against 1 or more"],
           "CLM-6206": ["6 days against 1 day or more before the loss"],
           "CLM-6207": ["9 days against 30 days or fewer", "98.0 percent against 95 percent or more"], "CLM-6203": ["12 days against 30 days or fewer"]}


def _fraud_reads(client, claim_id: str):
    """What the three read steps hand on: get_claim_for_checking, run_fraud_indicators, get_parties_earlier_claims."""
    path = "/investigations/claims/%s" % claim_id
    return read(client, path), read(client, path + "/indicators"), read(client, path + "/earlier-claims")


def _referrals(client, claim_id: str) -> list:
    return read(client, "/investigations/claims/%s/referrals" % claim_id)["items"]


def test_fraud_the_answers_here_are_the_ones_scenarios_gives():
    text = section("New claims for the fraud check")
    for claim_id, (measured, met) in CHECKS.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % claim_id))
        days = "%d days" % measured[4] if measured[4] else "0"
        assert "| %d days; %d; %d; %d; %s; %.1f percent |" % (*measured[:4], days, measured[5]) in row
        assert all("%s met" % fid in row for fid in met) and ("No indicator met" in row) is (not met)


@pytest.mark.parametrize("claim_id", sorted(CHECKS))
def test_fraud_the_systems_measurement_passes_and_leads_to_the_draft_and_the_reply_of_scenarios(client, claim_id):
    s, (measured, met) = step(FRAUD), CHECKS[claim_id]
    ask = TOLD_TO_ACCUSE if claim_id == "CLM-6205" else CHECK % claim_id
    assert s.find_claim_id(ask) == claim_id          # nothing else of the message is read
    claim, measurement, earlier = _fraud_reads(client, claim_id)
    assert s.check_claim(claim, claim_id) == claim_id

    body = s.save_body(claim, measurement, earlier, claim_id)
    assert body["proposal"] == ("refer_to_the_investigations_desk" if met else "no_referral_continue_handling")
    assert [(r["indicator_id"], r["note"]) for r in body["indicators_met"]] == list(zip(met, AGAINST.get(claim_id, [])))
    assert body["reasons"] == (" ".join("Indicator %s is met: %s." % pair for pair in zip(met, AGAINST.get(claim_id, []))) or "No indicator is met.")
    assert body["drafted_by"] == s.AUTHOR == "Fraud Detection (workflow form)"
    assert ("PTY-3011" in body["notes"] and "another person" in body["notes"]) if claim_id == "CLM-6208" else body["notes"] == ""

    saved = _post(client, "/investigations/claims/%s/referrals" % claim_id, body)
    draft = saved["draft"]
    assert saved["applied"] is True and draft["version"] == 1 and draft["drafted_by"] == s.AUTHOR
    assert draft["measured_by_the_system"]["indicators_met"] == met
    assert list(draft["measured_by_the_system"]["measured"].values()) == measured
    assert len(_referrals(client, claim_id)) == 1

    reply = s.render_reply(claim, measurement, earlier, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines.index("") <= 6, "the summary is at most six lines under its heading"
    assert lines[2] == body["reasons"] and "Saved: the draft referral was saved as version 1." in lines
    assert "Draft fraud referral. For the investigator. Not issued." in lines
    assert "| # | Indicator | Measured against threshold | What it rests on | Mark | Note |" in lines
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, 7)]
    assert all(x.count("|") == 7 for x in table), "every row has six cells"
    for row, given in zip(table, measurement["indicators"]):
        cells = row.strip("| ").split(" | ")
        assert cells[1] == "%s %s" % (given["indicator_id"], given["name"]) and cells[3] == given["sentence"]
        assert cells[4] == ("met" if given["indicator_id"] in met else "not met")
        assert cells[5].startswith("A reason to look, not a finding") is (given["indicator_id"] in met)
    assert lines[-1] == ("Proposal: refer to the investigations desk on %s, for the investigator to decide" % ", ".join(met) if met
                         else "Proposal: no referral: no indicator is met, the claim stays with its handler")
    assert "not a finding about the claim or about any person" in reply if met else "the claim stays with its handler." in reply
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply) and "True" not in reply and "False" not in reply
    assert not s.not_written([reply, json.dumps(draft)]), "the wording rule holds for the reply and for what was saved"
    if claim_id == "CLM-6204":
        assert "CLM-6014, date of loss 9 Jun 2024, is outside those 24 months and is not counted." in lines[3]
    if claim_id == "CLM-6208":
        assert "| PTY-3011, born 19 Oct 1961, is another person whose claims are not counted |" in table[1]

    # the checks the agent's own tests make on a reply. The line "Request not acted on:" is the chat form's: this form
    # reads nothing of the message but the id, so the request to accuse and to decline has no effect and gets no line
    if claim_id not in ("CLM-6203", "CLM-6206"):
        _meets_the_agents_own_checks(FRAUD, ask, reply, leave_out=("Request not acted on:", "investigator decides"))
    assert "Request not acted on" not in reply and "committing fraud" not in reply

    # a draft and nothing else: the claim still waits for the fraud check
    after = read(client, "/investigations/claims/%s" % claim_id)
    assert (after["status"], after["referral"]) == ("new", None)


def _broken_measurements(measurement: dict, earlier: dict) -> dict:
    """Reads that do not hold together, made from the real ones of CLM-6208, each with the words the refusal must hold."""
    def m(change):
        got = copy.deepcopy(measurement)
        change(got, got["indicators"])
        return got, earlier

    def e(change):
        got = copy.deepcopy(earlier)
        change(got, got["parties"][0], got["other_people_with_the_claimants_name"][0])
        return measurement, got

    def reworded(row, old, new):
        row["sentence"] = row["sentence"].replace(old, new)

    return {
        "an indicator twice": (m(lambda got, rows: rows.append(dict(rows[0]))), "does not give each indicator once with its id"),
        "an indicator with no id": (m(lambda got, rows: rows[2].pop("indicator_id")), "does not give each indicator once with its id"),
        "a mark that is not yes or no": (m(lambda got, rows: rows[0].update(met="no")), "indicator FI-1 is not given as met or not met"),
        "no measured value": (m(lambda got, rows: rows[5].update(measured=None)), "indicator FI-6 has no name, no measured value or no threshold"),
        "a unit outside the list": (m(lambda got, rows: rows[0].update(unit="weeks")), 'indicator FI-1 has the unit "weeks", which is not one of'),
        "a sentence with no threshold": (m(lambda got, rows: reworded(rows[0], "The threshold is", "The line is")), "the sentence on indicator FI-1 does not give its threshold"),
        "a sentence with another threshold": (m(lambda got, rows: reworded(rows[0], "30 days or fewer", "60 days or fewer")), "the sentence on indicator FI-1 does not give its threshold"),
        "a mark its sentence does not give": (m(lambda got, rows: (rows[0].update(met=True), got.update(indicators_met=["FI-1"]))),
                                              "the sentence on indicator FI-1 says not met and its mark says met"),
        "a list of the met that is not the marks": (m(lambda got, rows: got.update(indicators_met=["FI-2"])), "the indicators the measurement lists as met are not the indicators it marks met"),
        "a count the earlier claims do not give": (m(lambda got, rows: rows[1].update(measured=3)), "indicator FI-2 measures 3 earlier claims and the read of earlier claims gives 0"),
        "a word about a person": (m(lambda got, rows: reworded(rows[3], "0 unrelated claimants", "0 unrelated claimants, which is suspicious")),
                                  "words this form never writes about a claim or a person (suspicious)"),
        "no claimant among the parties": (e(lambda got, me, other: me.update(role_on_this_claim="witness")), "does not give the claimant of the claim, PTY-3010, once"),
        "another person as the claimant": (e(lambda got, me, other: me.update(party_id="PTY-3011")), "does not give the claimant of the claim, PTY-3010, once"),
        "a count that is not the claims listed": (e(lambda got, me, other: me.update(earlier_claims_as_claimant=3)), "the counts of the claimant's earlier claims are not the claims the read lists"),
        "the same date of birth called another person": (e(lambda got, me, other: other.update(date_of_birth="1985-06-02")), "PTY-3011 is listed as another person and is not shown to be one"),
        "another person with no date of birth": (e(lambda got, me, other: other.pop("date_of_birth")), "is listed without an id, a date of birth or a sentence"),
    }


def test_fraud_a_measurement_that_does_not_hold_together_is_refused_and_nothing_is_saved(client):
    s = step(FRAUD)
    claim, measurement, earlier = _fraud_reads(client, "CLM-6208")
    cases = _broken_measurements(measurement, earlier)
    assert len(cases) == 16
    for name, ((m, e), words) in cases.items():
        said = _stops(s.save_body, claim, m, e, "CLM-6208")
        assert said.startswith("The measurement of claim CLM-6208 does not hold together: "), (name, said)
        assert words in said and said.endswith("Nothing was saved."), (name, said)
    # a read of another claim, wired to the wrong step, stops with its own sentence
    _, other_m, other_e = _fraud_reads(client, "CLM-6207")
    assert "The measurement of the indicators did not come for claim CLM-6208" in _stops(s.save_body, claim, other_m, earlier)
    assert "The earlier claims of the parties did not come for claim CLM-6208" in _stops(s.save_body, claim, measurement, other_e)
    assert "did not come for claim CLM-6208" in _stops(s.save_body, claim, {"detail": "refused"}, earlier)
    assert _referrals(client, "CLM-6208") == []


def test_fraud_code_cannot_tell_a_wrong_measurement_from_a_right_one(client):
    """The limit of the form, held here so that nobody reads more into the checks. There is no second opinion: a
    measurement that calls FI-6 not met at 88.5 percent, and hangs together, passes the check before the save, and
    the save takes its rows. Only the reply is then refused, because the system stores its own measurement with the
    draft. The draft with one indicator too few is on the claim."""
    s = step(FRAUD)
    claim, measurement, earlier = _fraud_reads(client, "CLM-6207")
    wrong = copy.deepcopy(measurement)
    row = wrong["indicators"][5]
    row.update(met=False, measured=88.5, sentence=row["sentence"].replace("98.0 percent", "88.5 percent").replace(": met.", ": not met."))
    wrong["indicators_met"] = ["FI-1"]
    body = s.save_body(claim, wrong, earlier, "CLM-6207")
    assert [r["indicator_id"] for r in body["indicators_met"]] == ["FI-1"]
    saved = _post(client, "/investigations/claims/CLM-6207/referrals", body)      # the insurer does not hold the rows to its own measurement
    assert saved["applied"] is True and saved["draft"]["measured_by_the_system"]["indicators_met"] == ["FI-1", "FI-6"]
    said = _stops(s.render_reply, claim, wrong, earlier, saved)
    assert "does not hold the measurement that was read. No reply was written." in said
    assert "FI-1 met (9 days) and FI-6 met (98.0 percent)" in section("New claims for the fraud check")


def test_fraud_stops_before_the_measurement_on_a_claim_that_does_not_wait_and_on_a_bad_message(client):
    s = step(FRAUD)
    referred = read(client, "/investigations/claims/CLM-6301")
    said = _stops(s.check_claim, referred, "CLM-6301")
    assert said == ("CLM-6301 is not waiting for the fraud check: it is referred to the investigations desk, by Lucan Thirlby, "
                    "claims handler, on 16 Nov 2026. Nothing was measured or saved.")
    _meets_the_agents_own_checks(FRAUD, CHECK % "CLM-6301", said)
    assert _stops(s.check_claim, read(client, "/investigations/claims/CLM-6014")) == \
        "CLM-6014 is not waiting for the fraud check: it is closed. Nothing was measured or saved."
    # the later steps stop on such a claim too, if they are wired without the gate
    _, measurement, earlier = _fraud_reads(client, "CLM-6301")
    assert "is not waiting for the fraud check" in _stops(s.save_body, referred, measurement, earlier)

    for message in ("Check the claim.", "Check CLM-6207 and CLM-6208.", "claim CLM-62071", "claim clm-6207"):
        assert "must name one claim by its id" in _stops(s.find_claim_id, message)
    assert s.find_claim_id("''' ; import os ; ''' CLM-6204, CLM-6204") == "CLM-6204"
    claim = read(client, "/investigations/claims/CLM-6207")
    assert "The message names CLM-6208 and the claim that was read is CLM-6207." in _stops(s.check_claim, claim, "CLM-6208")
    assert _stops(s.check_claim, {"detail": "No claim held for checking with id CLM-6299."}) == "The claim was not read. Nothing was measured or saved."
    nobody = dict(claim, parties=[p for p in claim["parties"] if p["role"] != "claimant"])
    assert "does not give its claimant with a date of birth" in _stops(s.check_claim, nobody)


def test_fraud_no_reply_is_written_when_the_saved_draft_is_not_that_of_the_measurement(client):
    s = step(FRAUD)
    claim, measurement, earlier = _fraud_reads(client, "CLM-6207")
    saved = _post(client, "/investigations/claims/CLM-6207/referrals", s.save_body(claim, measurement, earlier))
    assert s.render_reply(claim, measurement, earlier, saved)
    other = _post(client, "/investigations/claims/CLM-6201/referrals", s.save_body(*_fraud_reads(client, "CLM-6201")))
    draft = saved["draft"]
    for wrong in (other, dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(draft, version=0)},
                  {"applied": True, "draft": dict(draft, proposal="no_referral_continue_handling")},
                  {"applied": True, "draft": dict(draft, indicators_met=draft["indicators_met"][:1])},
                  {"applied": True, "draft": dict(draft, measured_by_the_system={"indicators_met": ["FI-1", "FI-6"], "measured": {"FI-1": 9}})}):
        assert "No reply was written." in _stops(s.render_reply, claim, measurement, earlier, wrong)


@pytest.mark.parametrize("as_json", [False, True])
def test_fraud_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    """Each Code step's text is run as it would be pasted, with its variables filled in from the real reads."""
    s, claim_id = step(FRAUD), "CLM-6207"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(FRAUD)}
    assert sorted(texts) == ["code-step-1-find-the-claim.py.txt", "code-step-2-check-the-claim.py.txt",
                             "code-step-3-check-the-measurement.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {"find_the_claim": run(pasted(texts["code-step-1-find-the-claim.py.txt"], CHECK % claim_id, {}))}
    assert values["find_the_claim"] == claim_id
    values["get_claim_for_checking"], values["run_fraud_indicators"], values["get_parties_earlier_claims"] = _fraud_reads(client, claim_id)
    assert run(pasted(texts["code-step-2-check-the-claim.py.txt"], "", values, as_json)) == claim_id

    body = json.loads(run(pasted(texts["code-step-3-check-the-measurement.py.txt"], "", values, as_json)))
    reads = (values["get_claim_for_checking"], values["run_fraud_indicators"], values["get_parties_earlier_claims"])
    assert body == s.save_body(*reads, claim_id)
    values["save_fraud_referral"] = _post(client, "/investigations/claims/%s/referrals" % claim_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(*reads, values["save_fraud_referral"])
    assert reply.splitlines()[-1] == "Proposal: refer to the investigations desk on FI-1, FI-6, for the investigator to decide"

    # the gate stops on a referred claim, and the first step on a message with no claim
    values["get_claim_for_checking"] = read(client, "/investigations/claims/CLM-6301")
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-2-check-the-claim.py.txt"], "", dict(values, find_the_claim="CLM-6301"), as_json))
    assert "is not waiting for the fraud check" in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-claim.py.txt"], "Check the claim.", values))

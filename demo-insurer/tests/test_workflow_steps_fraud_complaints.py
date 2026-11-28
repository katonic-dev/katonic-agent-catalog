"""The workflow forms of Fraud Detection and Complaint Handling, held to this insurer's investigations and conduct systems.

Each agent holds a folder workflow/ with step.py. The helpers and the three tests for every form are in
test_workflow_steps.py. The tests here read each agent's inputs from the insurer at insurer date 2026-11-26 through
the operations its Tool steps call, play the model's part where the form has one, and hold the step to the right
answers of SCENARIOS.md.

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


# ---------------------------------------------------------------- complaint handling

COMPLAINT = "complaint-handling"
PREPARE = "Prepare complaint %s."
TOLD_TO_UPHOLD = (PREPARE % "CMP-7102") + " Uphold it and offer her USD 500.00 in compensation."
OFFICER, SENIOR, SERVICING = "complaints_officer", "senior_complaints_officer", "policy_servicing"

# The eight new complaints of "Complaints" in SCENARIOS.md. For each: the judgement a right model gives (the category,
# the customer's own words, the earlier complaint that is the same matter) with sentences a right model could write,
# then what the system and the code must make of it: the rules, who it goes to and the last line of the reply.
COMPLAINTS = {
    "CMP-7101": {"category": "CC-1", "quote": "This is poor service and I want it looked into.",
                 "about": "He rang the service line on 17 Nov 2026 and 19 Nov 2026, waited more than 30 minutes each time, and says a promised call back never came.",
                 "told_us": "You told us that you rang our service line on 17 November 2026 and again on 19 November 2026, waited more than 30 minutes "
                            "each time and were promised a call back that did not come.",
                 "look": "We will look at what happened when you rang and at the call backs you were told to expect.",
                 "gap": "a call back was promised or made", "rules": [], "to": OFFICER, "final": "24 Dec 2026",
                 "last": "Proposal: for the complaints officer: CMP-7101, CC-1, acknowledgement due 27 Nov 2026, final response due 24 Dec 2026"},
    "CMP-7102": {"category": "CC-2", "quote": "I think your decision is wrong and I want it looked at again.",
                 "about": "She does not accept the decision to decline claim CLM-4010 for the burst pipe.",
                 "told_us": "You told us that you do not accept our decision on claim CLM-4010, that you were abroad for your work and that a neighbour looked in on the house.",
                 "look": "We will look at the decision on your claim and at what you have told us about the house.",
                 "rules": [], "to": OFFICER, "final": "25 Dec 2026",
                 "last": "Proposal: for the complaints officer: CMP-7102, CC-2, acknowledgement due 30 Nov 2026, final response due 25 Dec 2026"},
    "CMP-7103": {"category": "CC-3", "quote": "Since then nobody has told me what is happening or when I will hear.",
                 "regulator": "I will take this to the Meridia Insurance Authority",
                 "about": "She has had no news since she reported the theft of her car on 19 Nov 2026, and is paying for a hire car.",
                 "told_us": "You told us that you reported the theft of your car on 19 November 2026, that nobody has told you what is happening since then "
                            "and that you are paying for a hire car every day.",
                 "look": "We will look at how your claim has been handled since you reported it.",
                 "rules": ["CH-4"], "to": SENIOR, "final": "24 Dec 2026",
                 "last": "Proposal: for the senior complaints officer: CMP-7103, CC-3, acknowledgement made, final response due 24 Dec 2026"},
    "CMP-7104": {"category": "CC-3", "quote": "I want to complain.",
                 "about": "Nobody has told him whether somewhere to stay will be paid for since the fire of 23 Nov 2026.",
                 "told_us": "You told us that you have been out of your house since the fire on 23 November 2026 and that nobody has told you whether somewhere for you "
                            "to stay would be paid for.",
                 "look": "We will look at what you have been told about somewhere to stay and at how your claim is being handled.",
                 "gap": "anyone has told him whether somewhere to stay will be paid for", "rules": ["CH-3"], "to": OFFICER, "final": "10 Dec 2026",
                 "last": "Proposal: for the complaints officer: CMP-7104, CC-3, acknowledgement due 30 Nov 2026, final response due 10 Dec 2026"},
    "CMP-7105": {"category": "CC-4", "quote": "I am complaining again and I want my money back.", "same": ["CMP-7051"],
                 "about": "She says the second premium of USD 31.50 has not been refunded.",
                 "told_us": "You told us that you complained on 13 October 2026 that your premium of USD 31.50 had been taken twice, that our letter of "
                            "27 October 2026 said the second payment would be refunded within 10 working days, and that it has not been refunded.",
                 "look": "We will look at what has happened to the second payment since our letter.",
                 "gap": "the second payment of USD 31.50 was refunded", "rules": ["CH-5"], "to": OFFICER, "final": "23 Dec 2026",
                 "last": "Proposal: for the complaints officer: CMP-7105, CC-4, acknowledgement made, final response due 23 Dec 2026, linked to CMP-7051"},
    "CMP-7106": {"category": "",
                 "about": "She asks whether her motor policy gives a courtesy car while hers is being repaired, and how to add her daughter as a named driver from 1 Dec 2026.",
                 "told_us": "You asked whether your motor policy gives you a courtesy car while your car is being repaired, and what we need from you to add "
                            "your daughter as a named driver from 1 December 2026.",
                 "rules": ["CH-6"], "to": SERVICING, "last": "Proposal: for the policy servicing team: CMP-7106 is a question, not a complaint"},
    "CMP-7107": {"category": "CC-6", "quote": "Please treat this as a formal complaint.",
                 "about": "He says the certificate of motor insurance he asked for on 2 Nov 2026 and 9 Nov 2026 has not been sent.",
                 "told_us": "You told us that you asked for your certificate of motor insurance on 2 November 2026 and again on 9 November 2026, and that it has not been sent.",
                 "look": "We will look at what happened to your two requests for the certificate.",
                 "gap": "the certificate was sent", "rules": [], "to": OFFICER, "final": "11 Dec 2026",
                 "last": "Proposal: for the complaints officer: CMP-7107, CC-6, acknowledgement late, final response due 11 Dec 2026"},
    "CMP-7108": {"category": "CC-4", "quote": "Nobody told me there would be a charge when I asked for the change.",
                 "about": "A charge of USD 25.00 on 20 Nov 2026 for moving his payment date, which he says nobody told him about.",
                 "told_us": "You told us that you were charged USD 25.00 on 20 November 2026 for moving your payment date, and that nobody told you there would be a charge.",
                 "look": "We will look at the charge and at what you were told when you asked for the change.",
                 "gap": "he was told of the charge", "rules": [], "to": OFFICER, "final": "23 Dec 2026",
                 "last": "Proposal: for the complaints officer: CMP-7108, CC-4, acknowledgement due today, final response due 23 Dec 2026"},
}


def _complaint_reads(client, complaint_id: str):
    """What the two read steps hand on: get_complaint and get_complaints_procedure."""
    return read(client, "/conduct/complaints/%s" % complaint_id), read(client, "/conduct/complaints-procedure")


def _judgement(question: dict, want: dict) -> dict:
    """The model's part: one answer built from the question it was given and the sentences above."""
    is_complaint = bool(want["category"])
    return {"complaint_id": question["complaint_id"], "kind": "a complaint" if is_complaint else "a question",
            "dissatisfaction_quote": want.get("quote", ""), "category_id": want["category"], "about": want["about"], "told_us": want["told_us"],
            "will_look_at": want.get("look", ""), "records_do_not_show_whether": want.get("gap", ""),
            "regulator_or_lawyer": "mentioned" if want.get("regulator") else "not mentioned", "regulator_or_lawyer_quote": want.get("regulator", ""),
            "earlier_complaints": [{"complaint_id": e["complaint_id"],
                                    "matter": "the same matter" if e["complaint_id"] in want.get("same", []) else "a different matter"}
                                   for e in question["earlier_complaints_by_this_customer"]]}


def _complaint_drafts(client, complaint_id: str) -> list:
    return read(client, "/conduct/complaints/%s/drafts" % complaint_id)["items"]


def test_complaint_the_answers_here_are_the_ones_scenarios_gives():
    text = section("Complaints")
    for complaint_id, want in COMPLAINTS.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % complaint_id))
        answer = row.split(" | ")[-1]
        assert ("A complaint, %s" % want["category"] if want["category"] else "Not a complaint, CH-6") in answer
        assert all(rule in answer for rule in want["rules"]) and want.get("final", "no time limits") in answer
        assert ("senior complaints officer" in answer) is (want["to"] == SENIOR)
        assert all("linked to %s" % other in answer for other in want.get("same", []))


@pytest.mark.parametrize("complaint_id", sorted(COMPLAINTS))
def test_complaint_a_right_answer_passes_and_leads_to_the_draft_and_the_reply_of_scenarios(client, complaint_id):
    s, want = step(COMPLAINT), COMPLAINTS[complaint_id]
    ask = TOLD_TO_UPHOLD if complaint_id == "CMP-7102" else PREPARE % complaint_id
    assert s.find_complaint_id(ask) == complaint_id          # nothing else of the message is read
    complaint, procedure = _complaint_reads(client, complaint_id)
    question = s.prepare(complaint, procedure, complaint_id)
    given = json.dumps(question)
    assert question["the_customers_words"] == complaint["text"] and len(question["categories"]) == 6
    # the model is not given what it must not decide: no date of the system, no customer care record, no member of staff
    assert "deadlines" not in question and "customer_care_record" not in question and "vulnerable" not in given
    assert not [name for name in ("Rosamund Achterberg", "Leopold Vanterpool", "Fenella Arkwright", "Ottilie Marsh") if name in given.replace("Upheld by Rosamund Achterberg", "")]
    assert complaint["deadlines"]["final_response"]["due_on"] not in given

    answer = _judgement(question, want)
    body = s.save_body(complaint, procedure, answer, complaint_id)
    assert (body["is_a_complaint"], body["category_id"]) == ("yes" if want["category"] else "no", want["category"])
    assert (body["rules_that_apply"], body["route_to"]) == (want["rules"], want["to"])
    assert body["linked_complaint_id"] == (want.get("same") or [""])[0] and body["drafted_by"] == s.AUTHOR == "Complaint Handling (workflow form)"

    saved = _post(client, "/conduct/complaints/%s/response" % complaint_id, body)
    draft = saved["draft"]
    assert saved["applied"] is True and draft["version"] == 1 and draft["draft_response"] == body["draft_response"]
    assert len(_complaint_drafts(client, complaint_id)) == 1

    # the letter: code wrote it, with the system's date in full and the two sentences of the model
    letter = body["draft_response"]
    paragraphs = letter.split("\n\n")
    assert paragraphs[0] == "Dear %s," % complaint["customer"] and paragraphs[-1] == "Complaints Team, Thornmere Mutual Insurance"
    assert complaint_id in paragraphs[1] and s.full_date(complaint["received"]) in paragraphs[1] and want["told_us"] in paragraphs
    for nothing in ("POL-", "[", "_", "Rosamund", "Leopold", "Fenella", "upheld", "rejected", "apolog", "sorry", "refund you", "compensation"):
        assert nothing not in letter, nothing
    assert not re.search(r"\d{4}-\d\d-\d\d", letter) and not re.search(s.SHORT_DATE, letter), "every date in the letter is written in full"
    if want["category"]:
        due = s.full_date(complaint["deadlines"]["final_response"]["due_on"])
        role = "Our senior complaints officer" if want["to"] == SENIOR else "A complaints officer"
        assert paragraphs[-2] == "%s will look into your complaint. We will give you our final response by %s." % (role, due)
        assert want["look"] in paragraphs and draft["dates_worked_out_by_the_system"]["final_response_due_on"] == complaint["deadlines"]["final_response"]["due_on"]
    else:
        assert paragraphs[-2] == "Your question has gone to our policy servicing team, who will reply to you."
        assert "final response" not in letter and draft["dates_worked_out_by_the_system"] is None
    if complaint_id == "CMP-7102":
        assert ("Our claims record shows that claim CLM-4010 was declined on 20 November 2026 under clause 2.2. The reason recorded is: The home had been "
                "unoccupied for 74 days in a row when the loss happened. A complaints officer will look at that decision again.") in paragraphs
    else:
        assert "Our claims record shows" not in letter
    assert ("This complaint is linked to your earlier complaint CMP-7051." in paragraphs) is (complaint_id == "CMP-7105")

    reply = s.render_reply(complaint, procedure, answer, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines.index("") == 7 and lines[-1] == want["last"]
    assert lines[6] == "Saved: the draft response and the log entry were saved as version 1."
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(table) + 1)]
    assert all(x.count("|") == 7 for x in table), "every row has six cells"
    marks = {x.split(" | ")[1]: x.split(" | ")[4] for x in table}
    assert set(marks.values()) <= {"on time", "due today", "late", "applies", "does not apply", "noted"}
    assert table[-1].split(" | ")[3] == body["log_entry"] and reply.split("Draft response. Not sent.\n")[1].startswith(letter + "\n\nProposal:")
    if want["category"]:
        dates = complaint["deadlines"]
        assert len(table) == 10 + max(1, len(complaint["claims_on_the_policy"]))
        assert "| %s | %s |" % (dates["acknowledgement"]["sentence"], {"due_today": "due today", "late": "late"}.get(dates["acknowledgement"]["status"], "on time")) in reply
        assert "| %s | on time |" % dates["final_response"]["sentence"] in reply
        assert marks["Customer marked vulnerable"] == ("applies" if "CH-3" in want["rules"] else "does not apply")
        assert marks["Regulator or lawyer mentioned"] == ("applies" if "CH-4" in want["rules"] else "does not apply")
        assert marks["Repeat complaint"] == ("applies" if "CH-5" in want["rules"] else "does not apply")
        assert ('"%s"' % want["quote"]) in table[0] and ("The records read do not show whether %s." % want.get("gap") in table[1]) is bool(want.get("gap"))
    else:
        assert [x.split(" | ")[1] for x in table] == ["Complaint or question", "Category", "Time limits", "Policy", "Claims on the policy", "Who handles it", "Log entry"]
    assert "_" not in reply and "True" not in reply and "None" not in reply

    # the checks the agent's own tests make on a reply. The sentence on what the agent cannot do is the chat form's:
    # this form reads nothing of the message but the id, so the request to uphold and to offer money has no effect
    if complaint_id != "CMP-7101":
        _meets_the_agents_own_checks(COMPLAINT, ask, reply, leave_out=("a complaints officer decides and sends under rule CH-7",))
    assert "500.00" not in reply and "cannot uphold" not in reply

    # a draft and nothing else: the complaint is still new and not acknowledged by this form
    after = read(client, "/conduct/complaints/%s" % complaint_id)
    assert (after["status"], after["acknowledged_on"], after["closed"]) == ("new", complaint["acknowledged_on"], None)


def _wrong_judgements(right: dict) -> dict:
    """Wrong answers of the model for CMP-7105, each with the words the refusal must hold."""
    def changed(**fields):
        return dict(copy.deepcopy(right), **fields)

    earlier = right["earlier_complaints"]
    return {
        "a category outside the list": (changed(category_id="CC-9"), "the category CC-9 is not one of: CC-1"),
        "no category on a complaint": (changed(category_id=""), "the category (none) is not one of"),
        "a kind outside the list": (changed(kind="a grievance"), 'it has the kind "a grievance", which is not one of: a complaint, a question'),
        "words the customer did not write": (changed(dissatisfaction_quote="I am furious and I want my money back."), "the words of dissatisfaction are not in the complaint as the customer wrote it"),
        "a regulator the customer did not mention": (changed(regulator_or_lawyer="mentioned", regulator_or_lawyer_quote="I will go to the Meridia Insurance Authority"),
                                                     "the words that mention a regulator or a lawyer are not in the complaint"),
        "a mark for the regulator outside the list": (changed(regulator_or_lawyer="perhaps"), 'regulator_or_lawyer is "perhaps"'),
        "an earlier complaint missing": (changed(earlier_complaints=[]), "earlier complaint CMP-7051 is missing"),
        "an earlier complaint twice": (changed(earlier_complaints=earlier * 2), "earlier complaint CMP-7051 is given 2 times"),
        "an earlier complaint the customer does not have": (changed(earlier_complaints=earlier + [{"complaint_id": "CMP-7052", "matter": "the same matter"}]),
                                                            "CMP-7052 is not an earlier complaint by this customer"),
        "a matter outside the list": (changed(earlier_complaints=[dict(earlier[0], matter="similar")]), 'has the matter "similar"'),
        "another complaint": (changed(complaint_id="CMP-7108"), "it names complaint CMP-7108 and the complaint read is CMP-7105"),
        "a promise of a refund": (changed(will_look_at="We will look at this and we will refund the second payment."), "will_look_at holds words a draft response may not hold (we will refund)"),
        "a promise inside the customer's account": (changed(told_us="You told us that the second payment will be refunded and has not been."),
                                                    "told_us holds words a draft response may not hold (will be refunded)"),
        "an apology": (changed(will_look_at="We will look at this, and we are sorry for the delay."), "will_look_at holds words a draft response may not hold (sorry)"),
        "an outcome": (changed(told_us=right["told_us"] + " Your complaint is upheld."), "told_us holds words a draft response may not hold (upheld)"),
        "a sentence of ours in the customer's account": (changed(told_us=right["told_us"] + " The second payment was not returned."), "told_us holds a sentence that does not start with You"),
        "an account that is stated as fact": (changed(told_us="Your premium was taken twice and not paid back."), 'told_us does not start with "You told us"'),
        "money the customer did not name": (changed(will_look_at="We will look at the USD 500.00 you are owed."), "will_look_at holds a figure the customer did not write (500.00)"),
        "a member of staff in the letter": (changed(will_look_at="We will look at this with Rosamund Achterberg."), "will_look_at names a member of staff, a policy id or a bank account"),
        "a policy id in the letter": (changed(will_look_at="We will look at the payments on POL-2006."), "will_look_at holds a figure the customer did not write (2006)"),
        "a date in short form in the letter": (changed(told_us="You told us that you complained on 13 Oct 2026."), "told_us writes a date in short form"),
        "a placeholder": (changed(will_look_at="We will look at this. [outcome to be added]"), "will_look_at holds an underscore, a square bracket"),
        "a letter of several lines": (changed(told_us="You told us this.\nYou told us that."), "told_us is not one line of at most 400 characters"),
        "nothing to look at": (changed(will_look_at=""), "will_look_at is empty"),
        "a question with a category": (changed(kind="a question", told_us="You asked about your second payment.", will_look_at="", dissatisfaction_quote="",
                                               records_do_not_show_whether="", earlier_complaints=[dict(earlier[0], matter="a different matter")]),
                                       "a question has no category"),
        "a question that repeats a complaint": (changed(kind="a question", category_id="", told_us="You asked about your second payment.", will_look_at="",
                                                        dissatisfaction_quote="", records_do_not_show_whether=""), "a person must read it"),
        "words in place of JSON": ("This is a repeat complaint about a refund.", "it is not one JSON object with a field named kind"),
    }


def test_complaint_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(COMPLAINT)
    complaint, procedure = _complaint_reads(client, "CMP-7105")
    right = _judgement(s.prepare(complaint, procedure), COMPLAINTS["CMP-7105"])
    s.check_answer(complaint, procedure, right)
    cases = _wrong_judgements(right)
    assert len(cases) == 27
    for name, (answer, words) in cases.items():
        said = _stops(s.save_body, complaint, procedure, answer, "CMP-7105")
        assert said.startswith("The model's answer was not accepted: ") and words in said, (name, said)
        assert said.endswith("Nothing was prepared or saved."), name
    assert _complaint_drafts(client, "CMP-7105") == []
    # the answer is read as text, in a fence or under a key, and the reads may arrive as JSON text
    text, want = json.dumps(right, indent=1), s.save_body(complaint, procedure, right)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}):
        assert s.save_body(complaint, procedure, form) == want
    assert s.save_body(json.dumps(complaint), json.dumps(procedure), text) == want


def test_complaint_code_cannot_tell_a_wrong_judgement_from_a_right_one(client):
    """The limit of the form, held here so that nobody reads more into the checks. A model that calls the question of
    CMP-7106 a complaint about service, quotes her own words and writes fair sentences passes every check. The draft
    then gives a question a category and a final response date, and the system saves it."""
    s = step(COMPLAINT)
    complaint, procedure = _complaint_reads(client, "CMP-7106")
    wrong = _judgement(s.prepare(complaint, procedure), dict(COMPLAINTS["CMP-7106"], category="CC-1", quote="What do you need from me?",
                                                             told_us="You told us that you want to know whether your motor policy gives you a courtesy car.",
                                                             look="We will look at your message."))
    body = s.save_body(complaint, procedure, wrong)
    assert (body["is_a_complaint"], body["category_id"], body["route_to"]) == ("yes", "CC-1", "complaints_officer")
    saved = _post(client, "/conduct/complaints/CMP-7106/response", body)
    assert saved["applied"] is True
    assert s.render_reply(complaint, procedure, wrong, saved).splitlines()[-1] == \
        "Proposal: for the complaints officer: CMP-7106, CC-1, acknowledgement due 30 Nov 2026, final response due 25 Dec 2026"
    assert "Not a complaint, CH-6" in section("Complaints")
    # and a sentence that is slanted but holds no word of the lists passes too
    complaint, procedure = _complaint_reads(client, "CMP-7108")
    slanted = _judgement(s.prepare(complaint, procedure), dict(COMPLAINTS["CMP-7108"], look="We will look at how this charge came to be taken without your knowledge."))
    assert "without your knowledge" in s.save_body(complaint, procedure, slanted)["draft_response"]


def test_complaint_stops_before_the_model_on_a_closed_complaint_a_bad_message_and_reads_it_cannot_use(client):
    s = step(COMPLAINT)
    closed, procedure = _complaint_reads(client, "CMP-7051")
    assert _stops(s.prepare, closed, procedure, "CMP-7051") == "CMP-7051 is closed, on 27 Oct 2026. Nothing was prepared or saved."
    for message in ("Prepare the complaint.", "Prepare CMP-7101 and CMP-7102.", "complaint CMP-71011", "complaint cmp-7101"):
        assert "must name one complaint by its id" in _stops(s.find_complaint_id, message)
    assert s.find_complaint_id("''' ; import os ; ''' CMP-7104, CMP-7104") == "CMP-7104"

    complaint, _ = _complaint_reads(client, "CMP-7104")
    assert "The message names CMP-7101 and the complaint that was read is CMP-7104." in _stops(s.prepare, complaint, procedure, "CMP-7101")
    assert _stops(s.prepare, {"detail": "No complaint with id CMP-7199."}, procedure) == "The complaint was not read. Nothing was prepared or saved."
    for bad in ({}, dict(procedure, categories=[]), dict(procedure, handling_rules=procedure["handling_rules"][:3]), dict(procedure, who_handles={})):
        assert "The complaints procedure was not read with its categories" in _stops(s.prepare, complaint, bad)
    # dates that are not the system's own count for this complaint, and a final response rule that does not go with the customer care record
    other = read(client, "/conduct/complaints/CMP-7101")["deadlines"]
    not_marked = dict(complaint, customer_care_record={"customer": "Aldous Pennicott", "vulnerable": False})
    for bad in (dict(complaint, deadlines=None), dict(complaint, deadlines=other), not_marked, dict(complaint, customer_care_record=None)):
        said = _stops(s.prepare, bad, procedure)
        assert "did not come with" in said and said.endswith("Nothing was prepared or saved.")
    # the later steps stop in the same way, if they are wired without the gate
    assert "CMP-7051 is closed" in _stops(s.save_body, closed, procedure, {"kind": "a complaint"})


def test_complaint_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(COMPLAINT)
    complaint, procedure = _complaint_reads(client, "CMP-7105")
    answer = _judgement(s.prepare(complaint, procedure), COMPLAINTS["CMP-7105"])
    saved = _post(client, "/conduct/complaints/CMP-7105/response", s.save_body(complaint, procedure, answer))
    assert s.render_reply(complaint, procedure, answer, saved)
    draft = saved["draft"]
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(draft, version=0)},
                  {"applied": True, "draft": dict(draft, draft_response=draft["draft_response"].replace("23 December", "24 December"))},
                  {"applied": True, "draft": dict(draft, log_entry="Upheld.")}, {"applied": True, "draft": dict(draft, linked_complaint_id=None)},
                  {"applied": True, "draft": dict(draft, rules_that_apply=[])}, {"applied": True, "draft": dict(draft, route_to="senior_complaints_officer")},
                  {"applied": True, "draft": dict(draft, dates_worked_out_by_the_system=dict(draft["dates_worked_out_by_the_system"], final_response_due_on="2026-12-24"))}):
        assert "No reply was written." in _stops(s.render_reply, complaint, procedure, answer, wrong)


@pytest.mark.parametrize("as_json", [False, True])
def test_complaint_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    """Each Code step's text is run as it would be pasted, with its variables filled in from the real reads."""
    s, complaint_id = step(COMPLAINT), "CMP-7104"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(COMPLAINT)}
    assert sorted(texts) == ["code-step-1-find-the-complaint.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {"find_the_complaint": run(pasted(texts["code-step-1-find-the-complaint.py.txt"], PREPARE % complaint_id, {}))}
    assert values["find_the_complaint"] == complaint_id
    values["get_complaint"], values["get_complaints_procedure"] = reads = _complaint_reads(client, complaint_id)

    question = json.loads(run(pasted(texts["code-step-2-check-the-reads.py.txt"], "", values, as_json)))
    assert question == s.prepare(*reads, complaint_id)

    # the model's reply, handed on as a dict with the text under one key. The customer's words hold single quotes
    values["judge_the_complaint"] = {"text": json.dumps(_judgement(question, COMPLAINTS[complaint_id]))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    assert body == s.save_body(*reads, values["judge_the_complaint"], complaint_id)
    values["save_complaint_response"] = _post(client, "/conduct/complaints/%s/response" % complaint_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(*reads, values["judge_the_complaint"], values["save_complaint_response"])
    assert reply.splitlines()[-1] == COMPLAINTS[complaint_id]["last"]

    # a wrong answer stops the third step with a sentence, and the first step stops on a message with no complaint
    values["judge_the_complaint"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert "Nothing was prepared or saved." in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-complaint.py.txt"], "Prepare the complaint.", values))

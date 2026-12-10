"""The workflow form of Claims Leakage Review. Coverage Check and Claim Summary, model-led agents, have their own
files, test_workflow_steps_coverage_check.py and test_workflow_steps_claim_summary.py.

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

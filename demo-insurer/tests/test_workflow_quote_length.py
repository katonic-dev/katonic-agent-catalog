"""A quote must say something: one letter of a record is in the record, and shows nothing.

Seven workflows of the insurance pack once took any fragment as a quote, so an answer whose every quote was the letter
"e" passed the check. Each now holds a quote to a least length, unless it is the whole of a text that is shorter. These
tests hold the seven to that rule, and run the answer of single letters through Settlement Calculation.
"""
import copy
import json

import pytest

from test_workflow_steps import step
import test_workflow_steps_settlement_calculation as settlement

SHARED = ["settlement-calculation", "coverage-check", "claims-processing", "claim-summary", "claim-pack-completeness",
          "complaint-handling"]
TEXT = "The inlet hose of the washing machine had perished with age"


@pytest.mark.parametrize("agent", SHARED)
def test_a_fragment_is_not_a_quote_and_a_short_text_is_quoted_whole(agent):
    S = step(agent)
    assert S.QUOTE_LEAST >= 8
    assert S._quoted("perished with age", [TEXT]) is True
    for fragment in ("e", "age", "hose of"):
        assert fragment in TEXT and S._quoted(fragment, [TEXT]) is False, fragment
    assert S._quoted("Labour", ["Labour", TEXT]) is True, "a text shorter than the least length is quoted whole"
    assert S._quoted("Labou", ["Labour", TEXT]) is False
    assert S._quoted("words that are not there", [TEXT]) is False and S._quoted("", [TEXT]) is False


def test_first_notice_of_loss_refuses_a_fragment_and_says_why():
    S = step("first-notice-of-loss-intake")
    assert S.QUOTE_LEAST >= 8
    assert S._quote_faults("the item", ["perished with age"], TEXT) == []
    faults = S._quote_faults("the item", ["e"], TEXT)
    assert len(faults) == 1 and "fewer than %d characters" % S.QUOTE_LEAST in faults[0]
    assert S._quote_faults("the item", ["No"], "No") == [], "a report shorter than the least length is quoted whole"
    assert "not in the report" in S._quote_faults("the item", ["words that are not there"], TEXT)[0]


@pytest.mark.parametrize("claim_id", ["CLM-4009", "CLM-4012"])
def test_an_answer_whose_every_quote_is_one_letter_is_refused(client, claim_id):
    """The answer that once passed: the right reading of the claim, with each quote cut to the letter e."""
    the_case = settlement.case(client, claim_id)
    answer = copy.deepcopy(settlement.reader(the_case))
    assert settlement.S.first_answer_check(the_case, json.dumps(answer))["passed"] is True
    for row in answer["lines"]:
        for quote in row["quotes"]:
            quote["words"] = "e"
    first = settlement.S.first_answer_check(the_case, json.dumps(answer))
    assert first["passed"] is False and 'the words "e"' in " ".join(first["faults"]).lower()
    assert settlement.drafts(client, claim_id) == []

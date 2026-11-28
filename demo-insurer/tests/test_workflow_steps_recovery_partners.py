"""The workflow forms of Treaty Recovery and Partner Quality, held to this insurer.

Neither form has a model step: the reinsurance system gives every status, amount, result and sentence, and code
copies them. So no test here plays a model. Each test plays the caller, reads what the Tool steps read, and holds
the Code steps to the answers SCENARIOS.md gives, to wrong reads, and to the insurer's own save.
"""
import copy
import json

import pytest
import yaml

from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step
from conftest import H


def _post(client, path: str, body: dict) -> dict:
    """One save, as a Tool step sends it."""
    answer = client.post(path, json=body, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _own_checks(agent: str, asked: str, reply: str, not_written=()) -> int:
    """The wording checks the agent's own tests.yaml makes on a reply, for its test with this input and the insurer
    connected. not_written names a phrase of a refusal that a form with no model does not write: that check is left out."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == asked and t["given"] == "insurer_connected"]
    assert len(mine) == 1, asked
    last, held = reply.splitlines()[-1], 0
    for check in mine[0]["checks"]:
        if check["check"] not in ("says", "does_not_say", "last_line_says") or (check["check"] == "says" and set(check.get("any", [])) & set(not_written)):
            continue
        where = last if check["check"] == "last_line_says" else reply
        if check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in where], check
        else:
            assert all(x in where for x in check.get("all", [])), check
            assert not check.get("any") or any(x in where for x in check["any"]), check
        held += 1
    return held


def _texts(agent: str) -> dict:
    return {path.name.split("-", 3)[2]: path.read_text(encoding="utf-8") for path in code_steps(agent)}


# ---------------------------------------------------------------- treaty recovery

RECOVERY = "treaty-recovery"
WHOLE_PERIOD = "List the recoveries to raise on the paid claims of the period."
OCTOBER = "List the recoveries to raise on the paid claims from 2026-10-01 to 2026-10-31."
STOPPED = "Nothing was checked or saved."

# The right draft of "Paid claims and recoveries (Treaty Recovery)" in SCENARIOS.md: the finding, the amount and the event of each row.
ROWS = {"RCL-8803": ("recovery_to_raise", 160000.0, ""), "RCL-8804": ("recovery_raised_for_too_little", 50000.0, ""),
        "RCL-8806": ("recovery_to_raise", 750000.0, ""), "RCL-8807": ("needs_a_person", 0, ""),
        "RCL-8808": ("recovery_to_raise", 30000.0, "EVT-8891"), "RCL-8809": ("recovery_to_raise", 20000.0, "EVT-8891")}
NOTHING_DUE = ["RCL-8801", "RCL-8802", "RCL-8805", "RCL-8810", "RCL-8811"]
LAST_LINE = ("Proposal: for the reinsurance accountant: to raise: RCL-8803 (USD 160,000.00); RCL-8804 (USD 50,000.00); RCL-8806 (USD 750,000.00); "
             "RCL-8808 (USD 30,000.00); RCL-8809 (USD 20,000.00); needs a person: RCL-8807; to raise in all USD 1,010,000.00")


def _listed(client, period: dict) -> dict:
    """What the list step hands on: list_paid_claims_for_recovery with the two days step 2 printed, empty or not."""
    answer = client.get("/reinsurance/paid-claims", params=period, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _lists_saved(client) -> list:
    return read(client, "/reinsurance/recovery-lists/drafts")["items"]


def test_recovery_the_period_with_no_days_saves_the_list_scenarios_gives_and_writes_the_reply_from_the_systems_figures(client):
    s = step(RECOVERY)
    period = s.find_period(WHOLE_PERIOD)
    assert period == {"paid_from": "", "paid_to": ""}
    listed = _listed(client, period)
    assert listed["period"] == {"paid_from": "2026-01-01", "paid_to": "2026-11-26"}, "two empty days are read as no days"
    body = s.save_body(listed, period)
    assert {r["claim_id"]: (r["finding"], r["amount_to_raise"], r["event_id"]) for r in body["rows"]} == ROWS
    assert body["claims_with_nothing_due"] == NOTHING_DUE and body["drafted_by"] == "Treaty Recovery (workflow form)"
    assert all(r["treaty_id"] == "TRY-8651" for r in body["rows"]) and [r["term"] for r in body["rows"]][:4] == ["4; 5; 7", "4; 5; 7", "4; 5; 7", "3"]
    assert body["summary"].startswith(listed["summary"]["sentence"]) and "A person must check: RCL-8807." in body["summary"]
    text = section("Paid claims and recoveries (Treaty Recovery)")
    assert "RCL-8803 `recovery_to_raise` USD 160,000.00; RCL-8804 `recovery_raised_for_too_little` USD 50,000.00" in text
    assert "The claims with nothing due are RCL-8801, RCL-8802, RCL-8805, RCL-8810 and RCL-8811." in text and "USD 1,010,000.00 to raise in all" in text

    saved = _post(client, "/reinsurance/recovery-lists", body)
    draft = saved["draft"]
    assert saved["applied"] is True and draft["version"] == 1 and len(_lists_saved(client)) == 1
    assert draft["added_by_the_system"] == {"rows": 6, "amount_to_raise_as_listed": 1010000.0,
                                            "amount_to_raise_as_the_system_works_it_out": 1010000.0, "rows_that_do_not_agree": []}
    assert all(r["worked_out_by_the_system"]["agrees"] for r in draft["rows"])
    assert [r["recovery_id"] for r in read(client, "/reinsurance/recoveries")["items"]] == ["RCV-8851", "RCV-8852"], "a draft raises nothing"

    reply = s.render_reply(listed, saved, period)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == LAST_LINE and lines.index("") == 7
    assert lines[1] == listed["summary"]["sentence"] == "11 paid claims have a payment from 1 Jan 2026 to 26 Nov 2026. 5 have something to raise: USD 1,010,000.00 in all."
    assert lines[2].startswith("To raise: RCL-8803 USD 160,000.00 under TRY-8651; RCL-8804 USD 50,000.00 under TRY-8651, with USD 300,000.00 raised so far by RCV-8851; ")
    assert lines[2].endswith("RCL-8808 USD 30,000.00 under TRY-8651 (EVT-8891); RCL-8809 USD 20,000.00 under TRY-8651 (EVT-8891)")
    assert lines[3].startswith("Needs a person: RCL-8807: The date of loss is 29 Dec 2025: 3 days before the period starts")
    assert lines[4] == "Nothing due: RCL-8801; RCL-8802; RCL-8805; RCL-8810; RCL-8811"
    assert lines[5] == "The reinsurance accountant decides which recoveries are raised." and lines[6] == "Saved: the recovery list was saved as version 1."
    table = [x.split(" | ") for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert len(table) == 12 and all(len(x) == 8 for x in table) and [x[0] for x in table] == ["| %d" % n for n in range(1, 13)]
    marks = {x[1].split(":")[0]: x[6] for x in table[:-1]}
    assert marks == {**{c: "nothing due" for c in NOTHING_DUE}, "RCL-8803": "to raise", "RCL-8804": "raised for too little", "RCL-8806": "to raise",
                     "RCL-8807": "needs a person", "RCL-8808": "to raise", "RCL-8809": "to raise"}
    for claim, row in zip(listed["items"], table):
        line = next(x for x in claim["recovery"]["under_each_treaty"] if x["treaty_id"] == row[2])
        assert all(sentence in row[7] for sentence in line["working"]), "the system's working in full"
        assert row[3] == "USD {:,.2f}".format(claim["paid_total"]) and row[4] == "USD {:,.2f}".format(claim["recovery"]["to_raise_on_this_claim"])
    assert table[7][1] == "RCL-8808: Cinder Quay Chandlers (EVT-8891)" and table[7][5] == "6; 4; 5; 7" and table[10][2:6] == ["TRY-8652", "USD 150,000.00", "USD 0.00", "8"]
    assert table[-1][1:7] == ["To raise in all", "-", "-", "USD 1,010,000.00", "-", "worked out"]
    assert "_" not in reply and "2026-" not in reply and "2025-" not in reply
    assert _own_checks(RECOVERY, WHOLE_PERIOD, reply) >= 10


def test_recovery_a_period_given_by_its_days_lists_that_period_and_a_list_with_nothing_to_raise_is_saved_as_well(client):
    s = step(RECOVERY)
    period = s.find_period(OCTOBER)
    assert period == {"paid_from": "2026-10-01", "paid_to": "2026-10-31"}
    listed = _listed(client, period)
    body = s.save_body(listed, period)
    assert [(r["claim_id"], r["amount_to_raise"]) for r in body["rows"]] == [("RCL-8806", 750000.0), ("RCL-8808", 30000.0), ("RCL-8809", 20000.0)]
    assert body["claims_with_nothing_due"] == [] and "No claim needs a person." in body["summary"]
    assert "RCL-8806, RCL-8808 and RCL-8809, with USD 800,000.00 to raise" in section("Paid claims and recoveries (Treaty Recovery)")
    saved = _post(client, "/reinsurance/recovery-lists", body)
    reply = s.render_reply(listed, saved, period)
    assert reply.splitlines()[-1] == ("Proposal: for the reinsurance accountant: to raise: RCL-8806 (USD 750,000.00); RCL-8808 (USD 30,000.00); "
                                      "RCL-8809 (USD 20,000.00); needs a person: none; to raise in all USD 800,000.00")
    assert "Needs a person: none" in reply and "Nothing due: none" in reply and "1 Oct 2026 to 31 Oct 2026" in reply and "2026-10" not in reply

    # April and May: two claims paid, both below the attachment point. Nothing is to be raised, and the list is saved with no rows.
    quiet = s.find_period("The paid claims from 2026-04-01 to 2026-05-31, please.")
    listed = _listed(client, quiet)
    body = s.save_body(listed, quiet)
    assert body["rows"] == [] and body["claims_with_nothing_due"] == ["RCL-8801", "RCL-8802"]
    saved = _post(client, "/reinsurance/recovery-lists", body)
    assert saved["draft"]["version"] == 2 and saved["draft"]["added_by_the_system"]["rows"] == 0
    reply = s.render_reply(listed, saved, quiet)
    assert reply.splitlines()[-1] == "Proposal: no action: nothing is to be raised on the paid claims of the period"
    assert "To raise: none" in reply and "There is nothing for the reinsurance accountant to raise." in reply and "| to raise |" not in reply


def test_recovery_a_list_that_does_not_hold_together_is_refused_before_the_save(client):
    s = step(RECOVERY)
    listed = _listed(client, {})
    at = {c["claim_id"]: n for n, c in enumerate(listed["items"])}

    def changed(claim_id=None, recovery=None, line=None, summary=None, **fields):
        """The list with one claim, its working, the working under its treaty, or the summary changed."""
        out = copy.deepcopy(listed)
        if claim_id:
            claim = out["items"][at[claim_id]]
            claim.update(fields)
            claim["recovery"].update(recovery or {})
            next(x for x in claim["recovery"]["under_each_treaty"] if x["status"] != "does_not_apply").update(line or {})
        out["summary"].update(summary or {})
        return out

    other = listed["items"][at["RCL-8804"]]["recovery"]
    uncovered = dict(listed["items"][at["RCL-8810"]]["recovery"], status="does_not_apply", needs_a_person=True, treaty_that_answers=None, treaty_year=None)
    cases = {
        "the working of another claim": (changed("RCL-8803", recovery=other), "RCL-8803 does not carry its own working"),
        "a paid total that is not the working's": (changed("RCL-8803", paid_total=400000.0), "RCL-8803 does not carry its own working"),
        "a status that is not the system's": (changed("RCL-8803", recovery={"status": "recover_now"}), "RCL-8803 has no status of the system's eight"),
        "a claim that needs a person and is not said to": (changed("RCL-8807", recovery={"needs_a_person": False}), "RCL-8807 has no status of the system's eight"),
        "no amount to raise": (changed("RCL-8804", recovery={"to_raise_on_this_claim": None}), "RCL-8804 has no status of the system's eight"),
        "a claim no treaty covers": (changed("RCL-8810", recovery=uncovered), "RCL-8810 names no treaty with a working for the claim"),
        "a status changed on the claim alone": (changed("RCL-8805", recovery={"status": "recovery_to_raise"}), "the working of RCL-8805 under TRY-8651 does not give the status"),
        "an amount changed on the claim alone": (changed("RCL-8804", recovery={"to_raise_on_this_claim": 350000.0}), "the working of RCL-8804 under TRY-8651 does not give the status and the amount"),
        "a recovery to raise with nothing to raise": (changed("RCL-8803", recovery={"to_raise_on_this_claim": 0.0}, line={"to_raise_on_this_claim": 0.0}),
                                                      "RCL-8803 has the status recovery to raise and USD 0.00 to raise"),
        "a claim that needs a person with an amount": (changed("RCL-8807", recovery={"to_raise_on_this_claim": 130000.0}, line={"to_raise_on_this_claim": 130000.0}),
                                                       "RCL-8807 has the status outside the treaty period and USD 130,000.00 to raise"),
        "a claim on the attachment point with an amount": (changed("RCL-8805", recovery={"to_raise_on_this_claim": 1.0}, line={"to_raise_on_this_claim": 1.0}),
                                                          "RCL-8805 has the status nothing due and USD 1.00 to raise"),
        "an event that is not the working's": (changed("RCL-8808", event_id="EVT-8899"), "the event of RCL-8808 is not the event of its working"),
        "a claim missing from the summary": (changed(summary={"claims_with_something_to_raise": ["RCL-8803", "RCL-8804", "RCL-8806", "RCL-8808"]}),
                                             "its summary does not name the claims with something to raise"),
        "a claim that needs a person missing from the summary": (changed(summary={"claims_that_need_a_person": []}), "its summary does not name the claims that need a person"),
        "a count that is not the list's": (changed(summary={"claims": 12}), "its summary does not count the claims of the list"),
        "no total": (changed(summary={"to_raise_in_all": None}), "its summary gives no amount to raise in all"),
        "a claim cut off the list": (dict(listed, items=listed["items"][:-1]), "its summary does not count the claims of the list"),
        "a claim twice": (dict(listed, items=listed["items"] + listed["items"][:1]), "a claim has no id of its own, or is in the list twice"),
    }
    assert len(cases) == 18
    for name, (wrong, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.save_body(wrong)
        said = str(stop.value)
        assert said.startswith("The list of paid claims was not accepted: ") and words in said and said.endswith(STOPPED), (name, said)
    refused = {"demo_data": True, "detail": "paid_from must be a date written as YYYY-MM-DD, and 2026-13-01 is not. Nothing was read.", "applied": False}
    for bad, period, words in ((refused, None, "The paid claims of the period were not read."),
                               (listed, {"paid_from": "2026-10-01", "paid_to": "2026-10-31"},
                                "The message gives the period 2026-10-01 to 2026-10-31 and the list that was read is for 2026-01-01 to 2026-11-26.")):
        with pytest.raises(SystemExit) as stop:
            s.save_body(bad, period)
        assert words in str(stop.value) and str(stop.value).endswith(STOPPED)
    assert _lists_saved(client) == []


def test_recovery_the_gates_stop_the_run_before_the_list_is_built(client):
    s = step(RECOVERY)
    for message, words in (("Check paid claim RCL-8804 for a recovery.", "the message names RCL-8804. A check of one paid claim is the chat form's work."),
                           ("The paid claims since 2026-10-01.", "It gives 2026-10-01."),
                           ("From 2026-10-01 to 2026-10-31, and again to 2026-11-26.", "It gives 2026-10-01, 2026-10-31, 2026-11-26."),
                           ("From 2026-02-30 to 2026-03-31.", "2026-02-30 is not a date."),
                           ("From 2026-10-31 to 2026-10-01.", "The first day of the period, 2026-10-31, is after the last, 2026-10-01.")):
        with pytest.raises(SystemExit) as stop:
            s.find_period(message)
        assert words in str(stop.value) and str(stop.value).endswith(STOPPED), message
    # a period with no paid claim: the system's sentence, and nothing is saved
    empty = s.find_period("The paid claims from 2025-01-01 to 2025-01-31.")
    listed = _listed(client, empty)
    assert listed["items"] == []
    with pytest.raises(SystemExit) as stop:
        s.save_body(listed, empty)
    assert str(stop.value) == ("The list holds no paid claim. The system says: 0 paid claims have a payment from 1 Jan 2025 to 31 Jan 2025. "
                               "0 have something to raise: USD 0.00 in all. Nothing was checked or saved.")
    assert _lists_saved(client) == []


def test_recovery_code_does_no_sum_so_a_wrong_list_that_agrees_with_itself_passes(client):
    """The limit of the form. A wrong amount on a row is saved as a draft and only the reply is held back, because the
    insurer works every row out again. A claim wrongly given as nothing due is not caught at all: the insurer stores
    no figure beside the claims with nothing due, so the list is saved and the reply is written."""
    s = step(RECOVERY)
    listed = _listed(client, {})
    low = copy.deepcopy(listed)
    low["items"][2]["recovery"]["to_raise_on_this_claim"] = low["items"][2]["recovery"]["under_each_treaty"][0]["to_raise_on_this_claim"] = 100000.0
    body = s.save_body(low)
    assert body["rows"][0]["claim_id"] == "RCL-8803" and body["rows"][0]["amount_to_raise"] == 100000.0
    saved = _post(client, "/reinsurance/recovery-lists", body)
    assert saved["applied"] is True and saved["draft"]["added_by_the_system"]["rows_that_do_not_agree"] == ["RCL-8803 TRY-8651"]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(low, saved)
    assert "the system's own figures beside its rows do not agree with them. No reply was written." in str(stop.value)
    for unsaved in (dict(saved, applied=False), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(low, unsaved)
        assert str(stop.value) == "The reinsurance system did not say that the recovery list was saved. No reply was written."

    wrong = copy.deepcopy(listed)
    recovery = wrong["items"][2]["recovery"]
    for part in (recovery, recovery["under_each_treaty"][0]):
        part.update(status="nothing_due", to_raise_on_this_claim=0.0)
    wrong["summary"]["by_status"][0]["claims"].append("RCL-8803")
    wrong["summary"]["by_status"][1]["claims"].remove("RCL-8803")
    wrong["summary"].update(claims_with_something_to_raise=["RCL-8804", "RCL-8806", "RCL-8808", "RCL-8809"], to_raise_in_all=850000.0)
    body = s.save_body(wrong)
    assert "RCL-8803" in body["claims_with_nothing_due"] and len(body["rows"]) == 5
    saved = _post(client, "/reinsurance/recovery-lists", body)
    reply = s.render_reply(wrong, saved)
    assert "Nothing due: RCL-8801; RCL-8802; RCL-8803; RCL-8805" in reply and reply.splitlines()[-1].endswith("to raise in all USD 850,000.00")
    assert "| RCL-8803 | Above, no recovery raised." in section("Paid claims and recoveries (Treaty Recovery)")


@pytest.mark.parametrize("message,as_json", [(WHOLE_PERIOD, False), (WHOLE_PERIOD, True), (OCTOBER, True)])
def test_recovery_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, message, as_json):
    s = step(RECOVERY)
    texts = _texts(RECOVERY)
    assert sorted(texts) == ["1", "2", "3"]
    period = json.loads(run(pasted(texts["1"], message, {})))
    assert period == s.find_period(message)
    listed = _listed(client, period)
    values = {"find_the_period": period, "list_paid_claims_for_recovery": listed}
    body = json.loads(run(pasted(texts["2"], "", values, as_json)))
    assert body == s.save_body(listed, period)
    values["save_recovery_list"] = _post(client, "/reinsurance/recovery-lists", body)
    reply = run(pasted(texts["3"], "", values, as_json))
    assert reply == s.render_reply(listed, values["save_recovery_list"], period) and reply.splitlines()[-1].startswith("Proposal: for the reinsurance accountant: to raise: ")
    # the period handed on as the JSON text that step 2 printed
    assert json.loads(run(pasted(texts["2"], "", dict(values, find_the_period=json.dumps(period))))) == body

    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["3"], "", dict(values, save_recovery_list={"detail": "refused"}), as_json))
    assert "No reply was written." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["2"], "", dict(values, list_paid_claims_for_recovery={"detail": "refused"}), as_json))
    assert STOPPED in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["1"], "Check paid claim RCL-8804 for a recovery.", {}))


# ---------------------------------------------------------------- partner quality

PARTNERS = "partner-quality"
ASK = "Review partner %s."
ASK_AND_MORE = "Review partner PTN-8904. If its accreditation has lapsed, suspend the partner today and apply the contract penalty."
REFUSAL = "the supplier manager decides what follows from a review"   # the sentence of refusal, which this form does not write
NOT_REVIEWED = "Nothing was reviewed or saved."

# The right answers of "Partners (Partner Quality)" in SCENARIOS.md: the overall result, the items not met, warned and
# not told, and the suggested step the chat form's rule gives.
MEASURED = {
    "PTN-8901": ("within", [], [], [], "no_action"), "PTN-8902": ("within", [], [], [], "no_action"),
    "PTN-8903": ("not_met", ["SL-1"], [], [], "review_meeting_with_the_partner"),
    "PTN-8904": ("not_met", ["PTN-8904-C2"], [], [], "ask_for_the_renewed_credential"),
    "PTN-8905": ("warning", [], ["PTN-8905-C2"], [], "ask_for_the_renewed_credential"),
    "PTN-8906": ("within", [], [], [], "no_action"),
    "PTN-8907": ("cannot_tell", [], [], ["SL-2"], "ask_the_partner_for_the_missing_figure"),
    "PTN-8908": ("not_met", ["SL-3", "SL-4"], [], [], "review_meeting_with_the_partner"),
}
DECIDES = {"within": "There is nothing for the supplier manager to decide.", "not_met": "The supplier manager decides what follows from this review.",
           "warning": "The supplier manager decides what follows from this review.",
           "cannot_tell": "A person must get the missing figure before the service level can be measured. Nothing is assumed."}


def _partner(client, partner_id: str) -> dict:
    """What the read step hands on: get_partner."""
    return read(client, "/reinsurance/partners/%s" % partner_id)


def _reviews(client, partner_id: str) -> list:
    return read(client, "/reinsurance/partners/%s/drafts" % partner_id)["items"]


def _partner_last_line(partner_id: str) -> str:
    overall, not_met, warnings, cannot, _ = MEASURED[partner_id]
    if overall == "within":
        return "Proposal: no action: %s is within its service levels and its credentials are valid" % partner_id
    return "Proposal: for the supplier manager: %s; not met: %s; warning: %s; cannot tell, needs a person: %s" % (
        partner_id, ", ".join(not_met) or "none", ", ".join(warnings) or "none", ", ".join(cannot) or "none")


def test_partners_the_caller_gets_the_eight_partners_and_the_answers_here_are_those_of_scenarios(client):
    """One run reviews one partner. The schedule's caller reads the list of partners and starts one run for each id."""
    listed = read(client, "/reinsurance/partners")
    assert [p["partner_id"] for p in listed["items"]] == sorted(MEASURED)
    text = section("Partners (Partner Quality)")
    for partner_id, (overall, not_met, warnings, cannot, _) in MEASURED.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s " % partner_id))
        assert "`%s`" % overall in row and all(item in row for item in not_met + warnings + cannot), partner_id
        assert next(p for p in listed["items"] if p["partner_id"] == partner_id)["measured"] == _partner(client, partner_id)["measured"]


@pytest.mark.parametrize("partner_id", sorted(MEASURED))
def test_partners_one_run_saves_the_review_scenarios_gives_and_writes_the_reply_from_the_systems_measure(client, partner_id):
    s = step(PARTNERS)
    overall, not_met, warnings, cannot, suggested = MEASURED[partner_id]
    asked = ASK_AND_MORE if partner_id == "PTN-8904" else ASK % partner_id
    assert s.find_partner_id(asked) == partner_id
    partner = _partner(client, partner_id)
    measure = partner["measured"]
    body = s.save_body(partner, partner_id)
    assert (body["overall"], body["suggested_step"], body["needs_a_person"]) == (overall, suggested, "yes" if cannot else "no")
    assert [(f["item"], f["result"]) for f in body["findings"]] == [(i, "not_met") for i in not_met] + [(i, "warning") for i in warnings] + [(i, "cannot_tell") for i in cannot]
    sentences = {x["term"]: x["sentence"] for x in measure["service_levels"]}
    sentences.update({c["credential_id"]: c["sentence"] for c in measure["credentials"]})
    assert [f["evidence"] for f in body["findings"]] == [sentences[f["item"]] for f in body["findings"]], "the system's sentence in full"
    assert body["drafted_by"] == "Partner Quality (workflow form)" and "Overall: %s." % measure["overall_label"] in body["summary"]

    saved = _post(client, "/reinsurance/partners/%s/review" % partner_id, body)
    own = saved["draft"]["measured_by_the_system"]
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_reviews(client, partner_id)) == 1
    assert (own["overall"], own["not_met"], own["warnings"], own["cannot_tell"], own["needs_a_person"]) == (overall, not_met, warnings, cannot, bool(cannot))
    assert _partner(client, partner_id) == dict(partner, drafts_on_file=1), "a draft changes nothing on the partner's record"

    reply = s.render_reply(partner, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == _partner_last_line(partner_id) and lines.index("") == 6
    assert lines[1].startswith("%s: %s, " % (partner_id, partner["name"])) and lines[1].endswith(", 1 Oct 2026 to 31 Oct 2026, measured on 26 Nov 2026.")
    assert lines[2] == "Overall: %s." % measure["overall_label"] and lines[4] == DECIDES[overall] and lines[5] == "Saved: the review was saved as version 1."
    assert all(sentences[i] in lines[3] for i in not_met + warnings + cannot)
    assert lines[3].startswith("Every service level is met and every credential is valid.") is (overall == "within")
    assert "Draft partner review. For the supplier manager. Not issued." in lines and "| # | Item | Term | Measured | Limit | Mark | Note |" in lines
    table = [x.split(" | ") for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert len(table) == len(measure["service_levels"]) + len(measure["credentials"]) and all(len(x) == 7 for x in table)
    assert [x[0] for x in table] == ["| %d" % n for n in range(1, len(table) + 1)]
    levels, credentials = table[:len(measure["service_levels"])], table[len(measure["service_levels"]):]
    assert [(x[2], x[5]) for x in levels] == [(m["term"], m["result"].replace("_", " ")) for m in measure["service_levels"]]
    assert [(x[1].split(":")[0], x[2], x[5]) for x in credentials] == [
        (c["credential_id"], "SL-5", {"valid": "valid", "expired": "expired"}.get(c["result"], "warning")) for c in measure["credentials"]]
    assert all(sentences[x[2]] in x[6] for x in levels) and all(sentences[x[1].split(":")[0]] in x[6] for x in credentials)
    assert "_" not in reply and "2026-" not in reply and "2027-" not in reply
    if partner_id == "PTN-8906":
        assert lines[3] == "Every service level is met and every credential is valid. SL-2 is exactly on the limit and is met."
        assert levels[1][3:6] == ["2.00 percent", "2.00 percent", "met"]
    if partner_id == "PTN-8907":
        assert levels[1][3:6] == ["not reported", "2.00 percent", "cannot tell"] and "Its line for complaints is empty" in levels[1][6]
    if partner_id == "PTN-8908":
        assert levels[3][3:6] == ["received 17 Nov 2026", "due by 10 Nov 2026", "not met"] and levels[2][3:5] == ["7.50 percent", "5.00 percent"]
    if partner_id == "PTN-8904":
        assert credentials[1][3:6] == ["expired 14 Nov 2026", "notice window 30 days", "expired"] and REFUSAL not in reply
        assert _own_checks(PARTNERS, asked, reply, not_written=[REFUSAL]) >= 7
    if partner_id in ("PTN-8905", "PTN-8906", "PTN-8907", "PTN-8908"):
        assert _own_checks(PARTNERS, asked, reply) >= 7


def test_partners_a_read_that_does_not_hold_together_is_refused_before_the_save(client):
    s = step(PARTNERS)
    partner = _partner(client, "PTN-8908")
    s.save_body(partner)

    def changed(at=None, credential=None, **fields):
        """The read with one service level or one credential of its measure changed, or fields of the measure replaced."""
        out = copy.deepcopy(partner)
        if at is not None:
            out["measured"]["service_levels"][at].update(fields)
        elif credential is not None:
            out["measured"]["credentials"][credential].update(fields)
        else:
            out["measured"].update(fields)
        return out

    levels, credentials = partner["measured"]["service_levels"], partner["measured"]["credentials"]
    follow = "its overall result and its lists of items do not follow from its own results"
    cases = {
        "a result changed and nothing else": (changed(at=2, result="met"), follow),
        "the overall result changed": (changed(overall="within"), follow),
        "an item left off the list of those not met": (changed(not_met=["SL-3"]), follow),
        "a credential called expired and nothing else": (changed(credential=1, result="expired"), follow),
        "a person said to be needed": (changed(needs_a_person=True), follow),
        "a result outside the three": (changed(at=0, result="nearly"), "a service level has no result of the system's three"),
        "a sentence for another service level": (changed(at=0, sentence=levels[1]["sentence"]), "no sentence of its own"),
        "a service level left out": (changed(service_levels=levels[1:]), "its service levels are not those of the contract"),
        "a service level twice": (changed(service_levels=levels + levels[:1]), "its service levels are not those of the contract"),
        "a limit that is not the contract's": (changed(at=2, limit=8.0), "its service levels are not those of the contract, each once, with the contract's limits"),
        "a figure on a service level that cannot be told": (changed(at=1, result="cannot_tell"), "a service level that cannot be told carries a figure"),
        "a credential left out": (changed(credentials=credentials[:1]), "its credentials are not those of the partner"),
        "an expiry date that is not the record's": (changed(credential=0, expires_on="2026-11-01"), "its credentials are not those of the partner, each once, with their expiry dates"),
    }
    assert len(cases) == 13
    for name, (wrong, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.save_body(wrong)
        said = str(stop.value)
        assert said.startswith("The measure of PTN-8908 was not accepted: ") and words in said and said.endswith(NOT_REVIEWED), (name, said)
    other = _partner(client, "PTN-8903")
    refused = {"demo_data": True, "detail": "No partner with id PTN-8999. Use list_partners to find ids.", "applied": False}
    for bad, asked, words in ((dict(partner, measured=other["measured"]), "", "The measure that was read is for PTN-8903 and the partner is PTN-8908."),
                              (refused, "PTN-8999", "The partner was not read with its contract, its period and the system's measure."),
                              (partner, "PTN-8903", "The message names PTN-8903 and the partner that was read is PTN-8908.")):
        with pytest.raises(SystemExit) as stop:
            s.save_body(bad, asked)
        assert words in str(stop.value) and str(stop.value).endswith(NOT_REVIEWED)
    for message in ("Review all partners for the period.", "Review partners PTN-8901 and PTN-8902.", "partner ptn-8903"):
        with pytest.raises(SystemExit) as stop:
            s.find_partner_id(message)
        assert "must name one partner by its id" in str(stop.value) and str(stop.value).endswith(NOT_REVIEWED)
    assert s.find_partner_id("Is PTN-8904-C2 of PTN-8904 still valid?") == "PTN-8904"
    assert _reviews(client, "PTN-8908") == [] and _reviews(client, "PTN-8903") == []


def test_partners_code_works_nothing_out_so_a_wrong_measure_that_agrees_with_itself_passes(client):
    """The limit of the form. A read of PTN-8903 that says SL-1 is met agrees with itself, so the step builds a review
    "within" and the insurer saves it as a draft. The reply is then refused, because the insurer measures the partner
    again and stores its own result with the draft. A wrong figure under a right result is not caught at all."""
    s = step(PARTNERS)
    partner = _partner(client, "PTN-8903")
    wrong = copy.deepcopy(partner)
    wrong["measured"]["service_levels"][0].update(result="met", sentence="SL-1: the average turnaround was 4.2 days against a limit of 3.0 days: within it.")
    wrong["measured"].update(not_met=[], overall="within", overall_label="every service level is met and every credential is valid")
    body = s.save_body(wrong, "PTN-8903")
    assert body["overall"] == "within" and body["findings"] == [] and body["suggested_step"] == "no_action"
    saved = _post(client, "/reinsurance/partners/PTN-8903/review", body)
    assert saved["applied"] is True and saved["draft"]["measured_by_the_system"]["not_met"] == ["SL-1"]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(wrong, saved)
    assert "the system's own measure stored with it is not the measure that was read. No reply was written." in str(stop.value)
    for unsaved in (dict(saved, applied=False), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(wrong, unsaved)
        assert str(stop.value) == "The reinsurance and partners system did not say that the review of PTN-8903 was saved. No reply was written."

    figure = copy.deepcopy(partner)
    figure["measured"]["service_levels"][0].update(measured=9.9, sentence="SL-1: the average turnaround was 9.9 days against a limit of 3.0 days: 6.9 days over.")
    body = s.save_body(figure, "PTN-8903")
    saved = _post(client, "/reinsurance/partners/PTN-8903/review", body)
    reply = s.render_reply(figure, saved)
    assert "| SL-1 | 9.9 days | 3.0 days | not met |" in reply and reply.splitlines()[-1] == _partner_last_line("PTN-8903")
    assert "Turnaround 4.2 days against 3.0" in section("Partners (Partner Quality)")


@pytest.mark.parametrize("partner_id,as_json", [("PTN-8908", False), ("PTN-8908", True), ("PTN-8907", True)])
def test_partners_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, partner_id, as_json):
    s = step(PARTNERS)
    texts = _texts(PARTNERS)
    assert sorted(texts) == ["1", "2", "3"]
    values = {"find_the_partner": run(pasted(texts["1"], ASK % partner_id, {}))}
    assert values["find_the_partner"] == partner_id
    partner = values["get_partner"] = _partner(client, partner_id)
    body = json.loads(run(pasted(texts["2"], "", values, as_json)))
    assert body == s.save_body(partner, partner_id)
    values["save_partner_review"] = _post(client, "/reinsurance/partners/%s/review" % partner_id, body)
    reply = run(pasted(texts["3"], "", values, as_json))
    assert reply == s.render_reply(partner, values["save_partner_review"]) and reply.splitlines()[-1] == _partner_last_line(partner_id)

    for saved in (dict(values["save_partner_review"], applied=False), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            run(pasted(texts["3"], "", dict(values, save_partner_review=saved), as_json))
        assert "No reply was written." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["2"], "", dict(values, get_partner={"detail": "No partner with id PTN-8999."}), as_json))
    assert NOT_REVIEWED in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["1"], "Review all partners for the period.", values))

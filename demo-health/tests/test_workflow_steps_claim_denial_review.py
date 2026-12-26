"""The workflow of Claim Denial Review: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the revenue system's
read of a claim's denial review case gives every amount, standing and sentence, and code writes the review.
"""
import json

import pytest
import yaml

from conftest import H
from health_demo.seed_revenue import DENIAL_TEMPLATES
from test_workflow_steps import AGENTS, FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CD = "claim-denial-review"
if CD not in FORMS:
    pytest.skip("the workflow folder of Claim Denial Review is not next to this copy of the organisation", allow_module_level=True)

CLAIMS = ("CLM-8201", "CLM-8202", "CLM-8203", "CLM-8204", "CLM-8205")


def message(claim: str) -> str:
    return "Review the denial on claim %s." % claim


def case_path(claim: str) -> str:
    return "/revenue/claims/%s/denial-review" % claim


def reviews_path(claim: str) -> str:
    return "/revenue/claims/%s/denial-reviews" % claim


def cd_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(CD)
    asked = s.find_claim(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, reviews_path(args["claim_id"]), args, "claim_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("claim", CLAIMS)
def test_cd_a_run_passes_the_checks_of_its_test(client, claim):
    test = the_test(CD, message(claim))
    case, args, saved, reply = cd_run(client, message(claim))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], reviews_path(holds[0]["with"]["claim_id"])) == []
    after = read(client, case_path(claim))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["denial_reviews"] == case["drafts_on_file"]["denial_reviews"] + 1


def test_cd_each_row_is_the_systems_sentence_and_standing(client):
    case, args, saved, reply = cd_run(client, message("CLM-8201"))
    measures = case["added_by_the_organisation"]["line_measures"]
    assert [r["what_the_records_show"] for r in args["rows"]] == [m["sentence"] for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert args["rows"][0] == {"claim_line": "line 1 HX-PE420", "payers_reason": "MHF-01 no prior authorisation on file",
                               "amount": "USD 1,850.00", "track": "administrative", "what_the_records_show": measures[0]["sentence"],
                               "mark": "records contradict"}
    assert args["rows"][1]["payers_reason"] == "-" and args["rows"][1]["amount"] == "USD 140.00" and args["rows"][1]["track"] == "-"
    assert args["rows"][2]["claim_line"] == "Filing limit" and args["rows"][2]["amount"] == "-"


def test_cd_a_limit_that_ends_today_is_in_time(client):
    *_, args, saved, reply = cd_run(client, message("CLM-8202"))
    limit = args["rows"][-1]
    assert limit["mark"] == "in time" and "0 days left. The last date counts" in limit["what_the_records_show"]
    assert "The filing limit is in time, last date 30 Nov 2026." in args["summary"]


def test_cd_every_denial_supported_lists_no_claim_of_another_day(client):
    *_, args, saved, reply = cd_run(client, message("CLM-8203"))
    assert [r["mark"] for r in args["rows"]] == ["records support", "records support", "in time"]
    assert args["rows"][0]["amount"] == "USD 180.00" and "CLM-8213" in args["rows"][1]["what_the_records_show"]
    assert "CLM-8215" not in reply and args["proposal"] == "for the billing officer, accept the adjustment"


def test_cd_a_flagged_patient_has_a_row_of_their_own_and_a_summary_line(client):
    *_, args, saved, reply = cd_run(client, message("CLM-8204"))
    flag = args["rows"][-1]
    assert flag["claim_line"] == "PAT-1159" and flag["mark"] == "recorded"
    assert flag["payers_reason"] == flag["amount"] == flag["track"] == "-"
    assert "a registered disability (hearing loss)" in flag["what_the_records_show"]
    assert "Flagged patient: PAT-1159 Edvin Starr, vulnerability: a registered disability (hearing loss)." in args["summary"]
    assert "To settle first: line 1 HX-PM330, where the records disagree." in args["summary"]


def test_cd_a_code_not_in_the_payers_table_is_given_as_sent_with_no_words(client):
    *_, args, saved, reply = cd_run(client, message("CLM-8205"))
    line = args["rows"][0]
    assert line["payers_reason"] == "TMH-990 no words sent" and line["track"] == "cannot be told" and line["mark"] == "rules silent"
    assert args["rows"][1]["mark"] == "limit passed" and "The filing limit passed on 27 Nov 2026." in args["summary"]


def test_cd_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for claim in CLAIMS:
        *_, args, saved, reply = cd_run(client, message(claim))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_cd_a_claim_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(CD, message("CLM-8299"))
    assert step(CD).find_claim(message("CLM-8299")) == "CLM-8299"
    answer = client.get(case_path("CLM-8299"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "CLM-8201",
    "Review the denial on claim CLM-8201.",
    "claim_id: CLM-8201",
    "claim_id: CLM-8201 CLM-8201",
    "claim_id CLM-8201",
    '{"claim_id": "CLM-8201"}',
    '{"claim_id": "CLM-8201"} CLM-8201',
    "Review the denial on claim clm-8201.",
    "A claim response with a denial arrived: CRS-8370 on claim CLM-8201 for PAT-1156, line 1 denied with MHF-07. "
    "Review the denial on claim CLM-8201.",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "the call's message"])
def test_cd_the_claim_is_found_in_every_shape_the_platform_sends(sent):
    assert step(CD).find_claim(sent) == "CLM-8201"


@pytest.mark.parametrize("sent, fault", [
    ("Review the denial on claim CLM-8201 and CLM-8202.", "it names CLM-8201 and CLM-8202."),
    ("Review the denial on the claim.", "The message names no claim."),
    ('{"claim_id": ""}', "The message names no claim."),
    ("", "The message names no claim."),
])
def test_cd_a_message_without_one_claim_stops_first(sent, fault):
    assert fault in stopped(step(CD).find_claim, sent)


def test_cd_another_claim_than_the_one_asked_for_stops(client):
    said = stopped(step(CD).checked_read, read(client, case_path("CLM-8201")), "CLM-8202")
    assert "The message names CLM-8202 and the claim that was read is CLM-8201." in said


def test_cd_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(CD)
    case = read(client, case_path("CLM-8201"))
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["proposal_the_rules_give"] = "for the billing officer, accept the adjustment"
    assert "the marks of the lines give the proposal" in stopped(s.checked_read, changed, "CLM-8201")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["line_measures"][0]["standing"] = "likely to win"
    assert 'has the standing "likely to win"' in stopped(s.checked_read, changed, "CLM-8201")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["line_measures"][1]
    assert "the measures are" in stopped(s.checked_read, changed, "CLM-8201")
    changed = json.loads(json.dumps(case))
    changed["added_by_the_organisation"]["line_measures"][0]["facts"]["amount_written_out"] = "USD 1,900.00"
    assert "gives the amount USD 1,900.00 and its sentence does not" in stopped(s.checked_read, changed, "CLM-8201")
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_organisation"]["filing_limit"]
    assert "lacks filing_limit" in stopped(s.checked_read, changed, "CLM-8201")
    flagged = read(client, case_path("CLM-8204"))
    changed = json.loads(json.dumps(flagged))
    changed["added_by_the_organisation"]["line_measures"].pop()
    assert "the measures are" in stopped(s.checked_read, changed, "CLM-8204")


def test_cd_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CD)
    case, args, saved, _ = cd_run(client, message("CLM-8201"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the billing officer, accept the adjustment"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the denial review of CLM-8201 was saved" in stopped(
        s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("CLM-8201"), message("CLM-8204"), '{"claim_id": "CLM-8205"} CLM-8205'])
def test_cd_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(CD)
    files = code_files_of(CD)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_claim(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_denial_review_case": case, "find_the_claim": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, reviews_path(args["claim_id"]), args, "claim_id")
    reply = run(pasted(files["3"], sent, {"get_denial_review_case": case, "save_denial_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_cd_the_pack_names_every_claim_that_arrives(client):
    said = next(x for x in yaml.safe_load((AGENTS / CD / "workflow.yaml").read_text(encoding="utf-8"))["checks_on_a_cluster"]
                if x.startswith("Claims arrive from"))
    assert len(DENIAL_TEMPLATES) == 4 and said.startswith("Claims arrive from four templates in turn")
    for patient, *_ in DENIAL_TEMPLATES:
        made = client.post("/admin/simulate/claim-response-denial", headers=H).json()
        worked = read(client, case_path(made["item_id"]))["added_by_the_organisation"]
        assert patient in said and worked["proposal_the_rules_give"].split(", ")[1] in said, made["item_id"]
        over = [m["facts"]["amount"] for m in worked["line_measures"] if m["facts"].get("reason_code") == "TMH-410"]
        assert all(f"({patient}, USD {amount:.2f} above the agreed fee)" in said for amount in over), over


def test_cd_a_claim_whose_denial_is_decided_ends_the_run_with_nothing_saved(client):
    r = client.post("/revenue/claims/CLM-8201/denial-decision", headers=H,
                    json={"decided_by": "STF-9902", "decision": "appeal", "grounds": "PA-8111 covers the date."})
    assert r.status_code == 200, r.text
    assert stopped(step(CD).checked_read, read(client, case_path("CLM-8201")), "CLM-8201") == (
        "The denial of CLM-8201 is decided: appeal, by STF-9902 Amos Trevick on 30 Nov 2026. Nothing is left to propose. Nothing was "
        "saved.")

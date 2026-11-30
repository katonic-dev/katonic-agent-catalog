"""The workflow of Tender Evaluation Support: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the procurement
system's read of a tender for evaluation gives every finding, score and rank, and code writes the summary.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

TES = "tender-evaluation-support"
if TES not in FORMS:
    pytest.skip("the workflow folder of Tender Evaluation Support is not next to this copy of the authority", allow_module_level=True)

TENDERS = ("TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105")


def tes_run(client, tender_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(TES)
    asked = s.find_tender_id("Prepare the evaluation summary of tender %s." % tender_id)
    case = s.checked_read(read(client, "/procurement/tenders/%s/evaluation" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/procurement/tenders/%s/evaluation-summaries" % asked, args, "tender_id")
    return case, args, saved, s.render_reply(case, saved)


def bid_statuses(client, tender_id):
    return {b["id"]: b["status"] for b in read(client, "/procurement/tenders/%s" % tender_id)["bids"]}


@pytest.mark.parametrize("tender_id", TENDERS)
def test_tes_a_run_passes_the_checks_of_its_test(client, tender_id):
    test = the_test(TES, "Prepare the evaluation summary of tender %s." % tender_id)
    before = bid_statuses(client, tender_id)
    case, args, saved, reply = tes_run(client, tender_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/procurement/tenders/%s/evaluation-summaries" % tender_id) == []
    after = bid_statuses(client, tender_id)
    assert after == before and set(after.values()) == {"pending"}


def test_tes_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = tes_run(client, "TND-9101")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft evaluation summary. For the evaluation committee chair. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Lot and bid | Check | What the records show | Worked out | Mark |"
    assert all(line.count("|") == 7 for line in table)
    assert "No winner is named." in reply


def test_tes_rows_follow_each_lots_findings_in_the_systems_order(client):
    case, args, saved, reply = tes_run(client, "TND-9101")
    lots = case["added_by_the_authority"]["lots"]
    want = [f["sentence"] for lot in lots for f in lot["findings"]]
    assert [r["what_the_records_show"] for r in args["rows"]] == want
    assert args["rows"][0] == {"lot_and_bid": "LOT-9101-1 BID-9202", "check": "TE-5 spread of marks",
                               "what_the_records_show": "BID-9202, programme and resources: marks 5, 8, 6, spread 3 exactly, not flagged.",
                               "worked_out": "-", "mark": "met"}
    fixed = next(r for r in args["rows"] if r["check"].startswith("TE-8"))
    assert fixed["lot_and_bid"] == "LOT-9101-2" and fixed["mark"] == "does not apply"
    assert [r["worked_out"] for r in args["rows"] if r["mark"] == "worked out"][:2] == ["71.33, rank 1", "71.29, rank 2"]


def test_tes_the_price_checks_of_each_record_are_rows_of_their_own(client):
    """The top-level list of findings of TND-9103 holds only the disagreement; each lot's own findings hold the price
    check by each record too, and the rows are written from the lot."""
    *_, args, saved, reply = tes_run(client, "TND-9103")
    assert [r["mark"] for r in args["rows"]] == ["disagree", "met", "met"]
    assert args["rows"][1]["what_the_records_show"].startswith("By the form of tender:")
    assert args["rows"][2]["what_the_records_show"].startswith("By the pricing schedule:")
    assert args["proposal"] == "for the evaluation committee chair, the records disagree"


def test_tes_a_variant_where_the_tender_is_silent_is_not_scored(client):
    *_, args, saved, reply = tes_run(client, "TND-9104")
    variant = args["rows"][0]
    assert variant["check"] == "variant bid" and variant["mark"] == "rules silent" and variant["worked_out"] == "-"
    assert not any(r["lot_and_bid"].endswith("BID-9221") and r["mark"] == "worked out" for r in args["rows"])
    assert args["proposal"] == "for the procurement manager, the rules do not cover it"


def test_tes_a_mark_missing_gives_no_ranking(client):
    *_, args, saved, reply = tes_run(client, "TND-9105")
    assert args["rows"][0]["mark"] == "missing"
    assert [r["worked_out"] for r in args["rows"] if r["mark"] == "worked out"] == ["77.34", "73.33"]
    assert args["proposal"] == "back to the evaluators, marks missing"


def test_tes_the_proposal_takes_the_first_that_holds(client):
    s = step(TES)
    case = read(client, "/procurement/tenders/TND-9102/evaluation")
    findings = case["added_by_the_authority"]["lots"][0]["findings"]
    assert s.proposal(case) == s.NO_FLAG
    findings[0]["standing"] = "not met"
    assert s.proposal(case) == s.FLAGS
    findings[1]["standing"] = "missing"
    assert s.proposal(case) == s.MISSING
    findings[2]["standing"] = "disagree"
    assert s.proposal(case) == s.DISAGREE
    findings[3]["standing"] = "rules silent"
    assert s.proposal(case) == s.SILENT


@pytest.mark.parametrize("message, fault", [("Prepare the evaluation summary of the cleaning tender.", "It names none."),
                                            ("Compare TND-9101 with TND-9102.", "It names TND-9101, TND-9102.")])
def test_tes_a_message_without_one_tender_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(TES).find_tender_id(message)
    assert fault in str(stop.value)


def test_tes_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(TES).find_tender_id("Prepare the evaluation summary of tender TND-9101. TND-9101") == "TND-9101"


def test_tes_a_tender_the_system_does_not_hold_ends_at_the_read(client):
    """The test of TND-9199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/procurement/tenders/TND-9199/evaluation", headers=H)
    assert answer.status_code == 404 and "No tender with id TND-9199" in answer.text
    assert "nothing was saved" in answer.text


def test_tes_another_tender_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(TES).checked_read(read(client, "/procurement/tenders/TND-9101/evaluation"), "TND-9102")
    assert "The message names TND-9102 and the tender that was read is TND-9101." in str(stop.value)


def test_tes_a_read_that_lacks_a_part_or_gives_an_unknown_standing_stops(client):
    case = read(client, "/procurement/tenders/TND-9101/evaluation")
    del case["added_by_the_authority"]["status_of_the_bids"]
    with pytest.raises(SystemExit) as stop:
        step(TES).checked_read(case, "TND-9101")
    assert "lacks status_of_the_bids" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")
    case = read(client, "/procurement/tenders/TND-9101/evaluation")
    case["added_by_the_authority"]["lots"][0]["findings"][0]["standing"] = "winner"
    with pytest.raises(SystemExit) as stop:
        step(TES).checked_read(case, "TND-9101")
    assert "which is not one of the marks" in str(stop.value)


def test_tes_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(TES)
    case, args, saved, _ = tes_run(client, "TND-9101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the evaluation committee, the ranking as worked out, no flag"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the summary that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the evaluation summary of TND-9101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("tender_id", ["TND-9101", "TND-9103"])
def test_tes_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, tender_id):
    s = step(TES)
    message = "Prepare the evaluation summary of tender %s." % tender_id
    files = code_files_of(TES)
    found = run(pasted(files["1"], "", {"trigger.tender_id": tender_id}, as_json))
    assert found == tender_id
    assert run(pasted(files["1"], message, {}, as_json)) == tender_id
    case = read(client, "/procurement/tenders/%s/evaluation" % tender_id)
    args = json.loads(run(pasted(files["2"], message, {"get_tender_evaluation": case, "find_the_tender": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, tender_id))
    saved = save(client, "/procurement/tenders/%s/evaluation-summaries" % tender_id, args, "tender_id")
    reply = run(pasted(files["3"], message, {"get_tender_evaluation": case, "save_evaluation_summary": saved}, as_json))
    assert reply == s.render_reply(case, saved)

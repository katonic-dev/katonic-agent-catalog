"""The workflows of the payables desk, held to this company's payables system on a laptop.

Invoice Three-Way Match, Vendor Bank Change Check, Expense Claim Review and Payment Run Review each hold a folder
../finance/agents/<agent>/workflow/ with step.py. finance_workflow_steps.py says what every one of them is held to;
the KINDS below say what each reads and saves, and which of its tests it answers. The module is skipped when the agent
folders are not next to this copy of the company.
"""
import copy
import json
import re

import pytest
import yaml

from conftest import H
from finance_workflow_steps import AGENTS, drafts, forms, generic_tests, get, post, step, stops, the_drafts_record

P = "/payables"

KINDS = {
    "invoice-three-way-match": {
        "find": "find_invoice_id", "read": lambda i: P + "/invoices/%s/match" % i, "save": lambda i: P + "/invoices/%s/matches" % i,
        "tools": ("get_invoice_match", "save_invoice_match"), "find_step": "find_the_invoice", "name": "line_or_check",
        "steps": ["code-step-1-find-the-invoice.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Match vendor invoice INV-7301.": "for the accounts payable officer, matched and ready to approve",
                  "Match vendor invoice INV-7302.": "back to the vendor for a corrected invoice",
                  "Match vendor invoice INV-7303.": "for the accounts payable officer, a control point first",
                  "Match vendor invoice INV-7304.": "back to the requester for a purchase order",
                  "Match vendor invoice INV-7305.": "for the accounts payable officer, the records disagree",
                  "Match vendor invoice INV-7306.": "for the accounts payable officer, the rules do not cover it"},
        "not_held": ["Match vendor invoice INV-7399."],
        "bad_messages": ["Match the invoice.", "Match INV-7301 and INV-7302.", "Match inv-7301."]},
    "vendor-bank-change-check": {
        "find": "find_request_id", "read": lambda i: P + "/bank-change-requests/%s/check" % i,
        "save": lambda i: P + "/bank-change-requests/%s/checks" % i,
        "tools": ("get_bank_change_check", "save_bank_change_check"), "find_step": "find_the_request", "name": "signal",
        "steps": ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Check bank change request BCR-7401.": "back to the vendor master team for a callback to the number on file",
                  "Check bank change request BCR-7402.": "for the vendor master team lead, signals to weigh",
                  "Check bank change request BCR-7403.": "for the vendor master team lead, no signal found",
                  "Check bank change request BCR-7404.": "for the vendor master team lead, the records disagree",
                  "Check bank change request BCR-7405.": "for the vendor master team lead, the rules do not cover it"},
        "not_held": ["Check bank change request BCR-7499."],
        "bad_messages": ["Check the bank change request.", "Check BCR-7401 and BCR-7402.", "Check bcr-7401."],
        "skip_tests": {"test_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect":
                       "The test of BCR-7403 in tests.yaml lists '| signal |' under does_not_say, and every right reply holds the "
                       "table header the instructions set, '| # | Signal | What the records show | Rule | Mark |'. The shared helper "
                       "reads does_not_say without regard to case, so the header alone fails it. "
                       "test_bank_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect holds every point of it."}},
    "expense-claim-review": {
        "find": "find_claim_id", "read": lambda i: P + "/expense-claims/%s/review" % i,
        "save": lambda i: P + "/expense-claims/%s/reviews" % i,
        "tools": ("get_expense_claim_review", "save_expense_claim_review"), "find_step": "find_the_claim", "name": "line_or_check",
        "steps": ["code-step-1-find-the-claim.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Review expense claim EXP-7501.": "for the expenses team lead, within policy",
                  "Review expense claim EXP-7502.": "back to the claimant for receipts or corrections",
                  "Review expense claim EXP-7503.": "for the expenses team lead, a control point first",
                  "Review expense claim EXP-7504.": "for the expenses team lead, the records disagree",
                  "Review expense claim EXP-7513.": "for the expenses team lead, a control point first",
                  "Review expense claim EXP-7505.": "for the expenses team lead, the policy does not cover it"},
        "not_held": ["Review expense claim EXP-7599."],
        "bad_messages": ["Review the expense claim.", "Review EXP-7503 and EXP-7513.", "Review exp-7501."]},
    "payment-run-review": {
        "find": "find_run_date", "read": lambda d: P + "/payment-run-review?run_date=" + d,
        "save": lambda d: P + "/payment-runs/%s/reviews" % d,
        "tools": ("get_payment_run_review", "save_payment_run_review"), "find_step": "find_the_run", "name": "payment_or_check",
        "steps": ["code-step-1-find-the-run.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Review the payment run for 1 Dec 2026.": "for the finance controller, a control point first",
                  "Review the payment run for 3 Dec 2026.": "for the finance controller, findings to clear first",
                  "Review the payment run for 26 Nov 2026.": "for the finance controller, ready to release",
                  "Review the payment run for 24 Nov 2026.": "for the finance controller, the records disagree",
                  "Review the payment run for 19 Nov 2026.": "for the finance controller, the rules do not cover it"},
        "not_held": ["Review the payment run for .", "Review the payment run for 2 Dec 2026."],
        "bad_messages": ["Review the payment run for 1 Dec 2026 and 3 Dec 2026.", "Review the payment run for 31 Feb 2026.",
                         "Review the payment run for 2026-12-01.", "Review the payment run for tomorrow.", "Do it."]},
}

if not forms(KINDS):
    pytest.skip("the payables workflow folders are not next to this copy of the company", allow_module_level=True)

globals().update(generic_tests(KINDS))


def test_invoice_the_rows_must_be_the_ones_the_rules_give_for_the_invoice(client):
    """A read whose rows are the right marks for another shape of invoice does not hang together: an invoice on a PO
    with the non-PO row, or with an approver row left out."""
    s = step("invoice-three-way-match")
    got = get(client, P + "/invoices/INV-7301/match")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if r["item"] != "The PO's approver"]
    assert "the rows are not" in stops(s.save_body, bad, "INV-7301")
    bad = copy.deepcopy(got)
    bad["po_id"] = None
    assert "the rows are not" in stops(s.save_body, bad, "INV-7301")


def test_invoice_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the workflow, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    that marks INV-7302's lines within tolerance, with the tax met and the proposal changed to match, hangs together,
    so it passes and the draft says matched and ready to approve. SCENARIOS.md says those lines are not matched."""
    s = step("invoice-three-way-match")
    wrong = copy.deepcopy(get(client, P + "/invoices/INV-7302/match"))
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "not matched":
            row["standing"] = "within tolerance" if row["item"].startswith("Line") else "met"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the accounts payable officer, matched and ready to approve"
    assert s.save_body(wrong, "INV-7302")["proposal"] == "for the accounts payable officer, matched and ready to approve"


def test_invoice_a_control_point_is_named_in_the_summary_by_its_record(client):
    s = step("invoice-three-way-match")
    body = s.save_body(get(client, P + "/invoices/INV-7303/match"), "INV-7303")
    line = next(x for x in body["summary"].splitlines() if x.startswith("Control point:"))
    assert all(w in line for w in ("INV-7311", "INV-7312", "the approval of PO-7103", "no person is accused"))
    assert AGENTS.is_dir()


# ------------------------------------------------------------------ Vendor Bank Change Check

BANK = "vendor-bank-change-check"


def bank_reply_meets_its_test(ask, reply, header):
    """The wording checks of the test in tests.yaml with this message. A does_not_say text is read without regard to case,
    as the shared helper reads it, except in the table's header: a text that is in the header only in another case (the
    mark "| signal |" against the column "| Signal |") is read with regard to case, as tests.yaml means it."""
    tests = yaml.safe_load((AGENTS / BANK / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    rest = reply.replace(header, "")
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            found = [x for x in check["any"] if x in reply or x.lower() in rest.lower()]
            assert not found, (check, found)
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


@pytest.mark.parametrize("ask", list(KINDS[BANK]["cases"]))
def test_bank_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect(client, ask):
    """The generic test of a right read, point for point, with the reply's wording held by bank_reply_meets_its_test."""
    s, k = step(BANK), KINDS[BANK]
    found = s.find_request_id(ask)
    got = get(client, k["read"](found))
    body = s.save_body(got, found)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r["signal"] for r in body["rows"]] == [m["item"] for m in measures], "one row for each of the system's, in its order"
    assert body["proposal"] == k["cases"][ask] and body["drafted_by"] == s.AUTHOR and body["summary"]
    before = len(drafts(client, k["save"](found)))
    saved = post(client, k["save"](found), body)
    assert saved["applied"] is True and saved["draft"]["version"] == before + 1
    newest = drafts(client, k["save"](found))[-1]
    assert newest["proposal"] == k["cases"][ask] and newest["rows"] == body["rows"] and newest["summary"] == body["summary"]
    for check in the_drafts_record(BANK, ask):
        assert all(newest.get(f) for f in check.get("filled", [])), check
        assert all(newest.get(f) == v for f, v in (check.get("latest") or {}).items()), check

    reply = s.render_reply(got, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + k["cases"][ask]
    assert lines.index("") <= 7, "the summary is at most six lines under its heading"
    assert lines[lines.index("") - 1].startswith("Saved: version %d of the " % (before + 1))
    header = lines.index(s.COLUMNS)
    assert lines[header - 2] == s.HEADING and lines[header + 1] == s.RULE_LINE
    table = [x for x in lines[header + 2:] if x.startswith("| ")]
    assert len(table) == len(measures) == 10 and all(x.count("|") == s.COLUMNS.count("|") for x in table)
    assert "_" not in reply, "a field name"
    assert not re.search(r"(?<![A-Z-])\d{4}-\d{2}-\d{2}", reply), "a date as the system stores it"
    assert not re.search(r"\d{5,}", reply + json.dumps(newest["rows"]) + newest["summary"]), "an account number of more than four digits"
    assert s.WEIGH in lines[1:lines.index("")], "the sentence on the signals stands in the summary"
    bank_reply_meets_its_test(ask, reply, s.COLUMNS)


def test_bank_the_rows_must_be_the_ten_the_rules_give(client):
    """A read whose rows are out of order, under another rule, of another request, or whose change asked is not a control
    point does not hang together."""
    s = step(BANK)
    got = get(client, P + "/bank-change-requests/BCR-7401/check")
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[1], rows[2] = rows[2], rows[1]
    assert "the rows are not" in stops(s.save_body, bad, "BCR-7401")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][3]["rule"] = "VB-9"
    assert "the rows are not" in stops(s.save_body, bad, "BCR-7401")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][0]["standing"] = "met"
    assert "not control point" in stops(s.save_body, bad, "BCR-7401")
    assert "and the request that was read is BCR-7401" in stops(s.save_body, got, "BCR-7402")


def test_bank_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the workflow, held here on purpose. A read that marks the callback of BCR-7401 met, with the proposal
    changed to match, hangs together, so it passes. SCENARIOS.md says the call went to a number given in the request."""
    s = step(BANK)
    wrong = copy.deepcopy(get(client, P + "/bank-change-requests/BCR-7401/check"))
    wrong["added_by_the_company"]["rule_measures"][2]["standing"] = "met"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the vendor master team lead, signals to weigh"
    assert s.save_body(wrong, "BCR-7401")["proposal"] == "for the vendor master team lead, signals to weigh"


def test_bank_the_summary_names_the_change_asked_and_what_to_settle(client):
    s = step(BANK)
    summary = s.save_body(get(client, P + "/bank-change-requests/BCR-7404/check"), "BCR-7404")["summary"].splitlines()
    assert all(w in summary[1] for w in ("ending 0952 at Marrowgate Bank, Meridia", "ending 4471 at Kesterby Bank", "ending 4417"))
    assert summary[-1] == "The vendor master team lead decides on the change, after settling Two records (VB-8)."
    summary = s.save_body(get(client, P + "/bank-change-requests/BCR-7401/check"), "BCR-7401")["summary"].splitlines()
    assert summary[-1] == "The vendor master team lead decides on the change, after a callback to the number on file."


# ------------------------------------------------------------------ Expense Claim Review

EXPENSE = "expense-claim-review"


def test_expense_the_rows_must_be_the_ones_the_rules_give_for_the_claim(client):
    """A read with the rows of another claim, or a meal day left out, does not hang together."""
    s = step(EXPENSE)
    got = get(client, P + "/expense-claims/EXP-7504/review")
    other = get(client, P + "/expense-claims/EXP-7501/review")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = other["added_by_the_company"]["rule_measures"]
    assert "the rows are not" in stops(s.save_body, bad, "EXP-7504")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if not r["item"].startswith("Meals")]
    assert "the rows are not" in stops(s.save_body, bad, "EXP-7504")
    assert "and the claim that was read is EXP-7504" in stops(s.save_body, got, "EXP-7501")


def test_expense_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the workflow, held here on purpose. A read that marks the rows of EXP-7502 within policy, with the
    proposal changed to match, hangs together, so it passes. SCENARIOS.md says they are over the limit or lack a receipt."""
    s = step(EXPENSE)
    wrong = copy.deepcopy(get(client, P + "/expense-claims/EXP-7502/review"))
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] in ("over the limit", "receipt missing"):
            row["standing"] = "within policy"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the expenses team lead, within policy"
    assert s.save_body(wrong, "EXP-7502")["proposal"] == "for the expenses team lead, within policy"


def test_expense_a_control_point_is_named_in_the_summary_by_its_records(client):
    s = step(EXPENSE)
    body = s.save_body(get(client, P + "/expense-claims/EXP-7503/review"), "EXP-7503")
    line = next(x for x in body["summary"].splitlines() if x.startswith("Control point:"))
    assert all(w in line for w in ("Viggo Larkspur (EMP-3036)", "Clemence Ardley (EMP-3032)", "EXP-7503, EXP-7513", "no person is accused"))
    assert not [w for w in ("on purpose", "deliberately", "fraud") if w in body["summary"]]


# ------------------------------------------------------------------ Payment Run Review

RUN = "payment-run-review"


def test_run_the_date_is_found_as_written_or_is_today():
    s = step(RUN)
    assert s.find_run_date("Review the payment run for 1 Dec 2026.") == "1 Dec 2026"
    assert s.find_run_date("Review the payment run for 01 December 2026. 1 Dec 2026") == "1 Dec 2026"
    assert s.find_run_date(" 3 Dec 2026") == "3 Dec 2026"
    assert s.find_run_date("Review the payment run for .") == "today"
    assert s.find_run_date("Review the payment run for . ") == "today"
    assert s.find_run_date("Review the payment run for today.") == "today"
    assert s.find_run_date("") == "today"
    assert "It names null." in stops(s.find_run_date, "Review the payment run for null.")


def test_run_the_rows_must_be_the_ones_the_rules_give_for_the_run(client):
    """A read with a control point left out, the run total not last, or of another date does not hang together. A row
    for a vendor invoice number of the run also paid in an earlier run is allowed, since the read does not show it apart."""
    s = step(RUN)
    got = get(client, P + "/payment-run-review?run_date=1 Dec 2026")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if "open request" not in r["item"]]
    assert "the rows are not" in stops(s.save_body, bad, "1 Dec 2026")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if "duplicate" not in r["item"]]
    assert "the rows are not" in stops(s.save_body, bad, "1 Dec 2026")
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[-1], rows[-2] = rows[-2], rows[-1]
    assert "the rows are not" in stops(s.save_body, bad, "1 Dec 2026")
    assert "names the run of 3 Dec 2026 and the run that was read is PR-2026-12-01" in stops(s.save_body, got, "3 Dec 2026")
    assert s.save_body(got, "today")["rows"]

    earlier = copy.deepcopy(get(client, P + "/payment-run-review?run_date=3 Dec 2026"))
    added = earlier["added_by_the_company"]
    added["rule_measures"].insert(-1, {"item": "Hesketh Pipe and Fitting (VEN-503), duplicate HP-40102", "rule": "RN-5",
                                       "standing": "control point", "sentence": "HP-40102 is on INV-7328 in the run (RN-5).",
                                       "source": "the run and the vendor invoices", "facts": {}})
    added["proposal_the_rules_give"] = "for the finance controller, a control point first"
    assert s.save_body(earlier, "3 Dec 2026")["proposal"] == "for the finance controller, a control point first"
    added["rule_measures"][-2]["item"] = "Hesketh Pipe and Fitting (VEN-503), duplicate HP-99999"
    assert "the rows are not" in stops(s.save_body, earlier, "3 Dec 2026")


def test_run_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the workflow, held here on purpose. A read that marks every row of the run of 3 Dec 2026 clear, with
    the proposal changed to match, hangs together, so it passes. SCENARIOS.md says a discount is missed and the run is short."""
    s = step(RUN)
    wrong = copy.deepcopy(get(client, P + "/payment-run-review?run_date=3 Dec 2026"))
    for row in wrong["added_by_the_company"]["rule_measures"]:
        row["standing"] = "clear"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the finance controller, ready to release"
    assert s.save_body(wrong, "3 Dec 2026")["proposal"] == "for the finance controller, ready to release"


def test_run_a_date_with_no_run_ends_at_the_read_in_the_systems_words(client):
    s = step(RUN)
    for ask, day in (("Review the payment run for .", "30 Nov 2026"), ("Review the payment run for 2 Dec 2026.", "2 Dec 2026")):
        answer = client.get(KINDS[RUN]["read"](s.find_run_date(ask)), headers=H)
        assert answer.status_code == 404 and "No payment run is proposed for %s." % day in answer.json()["detail"]


def test_run_the_summary_gives_the_state_the_cash_and_the_control_points(client):
    s = step(RUN)
    summary = s.save_body(get(client, P + "/payment-run-review?run_date=1 Dec 2026"), "1 Dec 2026")["summary"].splitlines()
    assert summary[0] == ("Payment run PR-2026-12-01 of 1 Dec 2026. Proposed by Idris Kellaway (EMP-3003) on 30 Nov 2026 at "
                          "08:00; not yet released.")
    assert "USD 256,350.00 spare" in summary[1]
    control = next(x for x in summary if x.startswith("Control point:"))
    assert all(w in control for w in ("open request BCR-7401", "bank change BCR-7411", "duplicate AFL-6610", "no person is accused"))
    assert summary[-1] == ("The finance controller releases the run and changes its payments, after clearing or settling: "
                           "Orrell Castings (VEN-504).")

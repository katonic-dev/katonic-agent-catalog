"""The workflows of the payables desk, held to this company's payables system on a laptop.

Invoice Three-Way Match, Vendor Bank Change Check, Expense Claim Review and Payment Run Review each hold a folder
../finance/agents/<agent>/workflow/ with step.py. finance_workflow_steps.py says what every one of them is held to;
the KINDS below say what each reads and saves, and which of its tests it answers. The module is skipped when the agent
folders are not next to this copy of the company.
"""
import copy

import pytest

from finance_workflow_steps import AGENTS, forms, generic_tests, get, step, stops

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

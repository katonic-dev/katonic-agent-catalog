"""The workflows of the close and controls desk, held to this company's ledger on a laptop.

Journal Entry Review, Bank Reconciliation Exceptions, Intercompany Reconciliation and Month-End Close Checklist each
hold a folder ../finance/agents/<agent>/workflow/ with step.py. finance_workflow_steps.py says what every one of them is
held to; the KINDS below say what each reads and saves, and which of its tests it answers. The module is skipped when
the agent folders are not next to this copy of the company.
"""
import copy
import re

import pytest
import yaml

from finance_workflow_steps import (AGENTS, drafts, forms, generic_tests, get, meets_the_agents_own_checks, post, step, stops,
                                    the_drafts_record)

L = "/ledger"
BANK = "Review bank reconciliation exceptions for account %s on %s."

KINDS = {
    "journal-entry-review": {
        "find": "find_journal_id", "read": lambda i: L + "/journals/%s/review" % i, "save": lambda i: L + "/journals/%s/reviews" % i,
        "tools": ("get_journal_review", "save_journal_review"), "find_step": "find_the_journal", "name": "check",
        "steps": ["code-step-1-find-the-journal.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Review journal entry JE-8101.": "for the finance controller, ready to post",
                  "Review journal entry JE-8102.": "back to the preparer, corrections first",
                  "Review journal entry JE-8103.": "for the finance controller, a control point first",
                  "Review journal entry JE-8104.": "for the finance controller, flags to weigh",
                  "Review journal entry JE-8105.": "for the finance controller, the records disagree",
                  "Review journal entry JE-8106.": "for the finance controller, the rules do not cover it"},
        "not_held": ["Review journal entry JE-8199."],
        "bad_messages": ["Review the journal.", "Review JE-8101 and JE-8102.", "Review je-8101."]},
    "bank-reconciliation-exceptions": {
        "find": "find_account_and_date",
        "read": lambda f: L + "/bank-accounts/%s/reconciliation?statement_date=%s" % (f["account_id"], f["statement_date"]),
        "save": lambda f: L + "/bank-accounts/%s/reviews" % f["account_id"],
        "tools": ("get_bank_reconciliation", "save_bank_reconciliation_review"), "find_step": "find_the_account", "name": "item",
        "steps": ["code-step-1-find-the-account.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {BANK % ("1010", "27 Nov 2026"): "for the treasury accountant, items to clear",
                  BANK % ("1010", "30 Oct 2026"): "for the treasury accountant, reconciled",
                  BANK % ("1030", "26 Nov 2026"): "for the treasury accountant, a control point first",
                  BANK % ("1035", "27 Nov 2026"): "for the treasury accountant, a control point first",
                  BANK % ("1015", "27 Nov 2026"): "for the treasury accountant, an unexplained difference to find",
                  BANK % ("1040", "27 Nov 2026"): "for the treasury accountant, the records disagree",
                  BANK % ("1030", "27 Nov 2026"): "for the treasury accountant, the rules do not cover it",
                  "Review bank reconciliation exceptions for account 1010 on .": "for the treasury accountant, items to clear"},
        "not_held": [BANK % ("1099", "27 Nov 2026"), BANK % ("1010", "28 Nov 2026")],
        "bad_messages": ["Review bank reconciliation exceptions.", BANK % ("1010 and account 1015", "27 Nov 2026"),
                         BANK % ("1010", "26 Nov 2026 and 27 Nov 2026")]},
    "intercompany-reconciliation": {
        "find": "find_month", "read": lambda m: L + "/intercompany/reconciliation?month=%s" % m,
        "save": lambda m: L + "/intercompany/reconciliations",
        # The list reads "-" as the company's own month, November 2026, where the read takes the last month ended. The
        # save sends the month the read names, so the drafts of the month left empty are listed under October 2026.
        "list": lambda m: L + "/intercompany/reconciliations?month=%s" % ("October 2026" if m == "-" else m),
        "tools": ("get_intercompany_reconciliation", "save_intercompany_reconciliation"), "find_step": "find_the_month",
        "name": "pair",
        "steps": ["code-step-1-find-the-month.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Reconcile intercompany balances for October 2026.": "for the group reporting accountant, an unexplained difference",
                  "Reconcile intercompany balances for September 2026.": "for the group reporting accountant, differences explained",
                  "Reconcile intercompany balances for August 2026.": "for the group reporting accountant, the records disagree",
                  "Reconcile intercompany balances for July 2026.": "for the group reporting accountant, the rules do not cover it",
                  "Reconcile intercompany balances for June 2026.": "for the group reporting accountant, the balances agree",
                  "Reconcile intercompany balances for May 2026.": "for the group reporting accountant, a control point first",
                  "Reconcile intercompany balances for .": "for the group reporting accountant, an unexplained difference"},
        "stops": {"Reconcile intercompany balances for November 2026.": "are reconciled once the month has ended; the run is on 3 Dec 2026."},
        "not_held": ["Reconcile intercompany balances for April 2026."],
        "bad_messages": ["Reconcile intercompany balances.", "Reconcile intercompany balances for October 2026 and September 2026."],
        "skip_tests": {"test_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect":
                       "The table's header row the instructions set holds \"| Unexplained |\", and four tests of tests.yaml "
                       "list \"| unexplained |\" under does_not_say; the shared check reads does_not_say without regard to "
                       "case, so the header alone fails them. "
                       "test_intercompany_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect holds the same "
                       "points with does_not_say read without the header row, and with case on the whole reply."}},
    "month-end-close-checklist": {
        "find": "find_month", "read": lambda m: L + "/close-checklists/review?month=%s" % m,
        "save": lambda m: L + "/close-checklists/reviews", "list": lambda m: L + "/close-checklists/reviews?month=%s" % m,
        "tools": ("get_close_checklist", "save_close_checklist_review"), "find_step": "find_the_month", "name": "task",
        "steps": ["code-step-1-find-the-month.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Check the close checklist for November 2026.": "for the finance controller, tasks to chase",
                  "Check the close checklist for .": "for the finance controller, tasks to chase",
                  "Check the close checklist for October 2026.": "for the finance controller, the records disagree",
                  "Check the close checklist for September 2026.": "for the finance controller, a control point first",
                  "Check the close checklist for August 2026.": "for the finance controller, the records disagree",
                  "Check the close checklist for July 2026.": "for the finance controller, the checklist does not cover it",
                  "Check the close checklist for June 2026.": "for the finance controller, nothing to chase"},
        "not_held": ["Check the close checklist for December 2026.", "Check the close checklist for May 2026."],
        "bad_messages": ["Check the close checklist.", "Check the close checklist for October 2026 and November 2026."],
        "skip_tests": {"test_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect":
                       "The Task cell gives the task's id and its title, as the agent's instructions ask, so a body row does "
                       "not hold the system's item alone. test_close_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect "
                       "holds the same points with the title allowed after the id."}},
}

if not forms(KINDS):
    pytest.skip("the close and controls workflow folders are not next to this copy of the company", allow_module_level=True)

globals().update(generic_tests(KINDS))

CLOSE = "month-end-close-checklist"


def held_to_the_right_answer(client, agent, ask, names, own_checks):
    """The points of the generic test of a right read, with the names of the body rows and the checks of the reply
    given by the caller."""
    s, k = step(agent), KINDS[agent]
    found = getattr(s, k["find"])(ask)
    got = get(client, k["read"](found))
    body = s.save_body(got, found)
    measures = got["added_by_the_company"]["rule_measures"]
    assert [r[k["name"]] for r in body["rows"]] == names(got, measures), "one row for each of the system's, in its order"
    assert body["month"] == got["month_written_out"]
    assert body["proposal"] == k["cases"][ask] and body["drafted_by"] == s.AUTHOR and body["summary"]
    before = len(drafts(client, k["list"](found)))
    saved = post(client, k["save"](found), body)
    assert saved["applied"] is True and saved["draft"]["version"] == before + 1
    newest = drafts(client, k["list"](found))[-1]
    assert newest["proposal"] == k["cases"][ask] and newest["rows"] == body["rows"] and newest["summary"] == body["summary"]
    for check in the_drafts_record(agent, ask):
        assert all(newest.get(f) for f in check.get("filled", [])), check
        assert all(newest.get(f) == v for f, v in (check.get("latest") or {}).items()), check

    reply = s.render_reply(got, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + k["cases"][ask]
    assert lines.index("") <= 7
    assert lines[lines.index("") - 1].startswith("Saved: version %d of the " % (before + 1))
    header = lines.index(s.COLUMNS)
    assert lines[header - 2] == s.HEADING and lines[header + 1] == s.RULE_LINE
    table = [x for x in lines[header + 2:] if x.startswith("| ")]
    assert len(table) == len(measures) and all(x.count("|") == s.COLUMNS.count("|") for x in table)
    assert "_" not in reply
    assert not re.search(r"(?<![A-Z-])\d{4}-\d{2}-\d{2}", reply)
    own_checks(agent, ask, reply)


@pytest.mark.parametrize("ask", list(KINDS[CLOSE]["cases"]))
def test_close_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect(client, ask):
    """The generic test, with each Task cell the system's item followed by the task's title from the checklist."""
    def names(got, measures):
        titles = {t["id"]: t["title"] for t in got["tasks"]}
        return ["%s, %s" % (m["item"], titles[m["item"]]) if m["item"] in titles else m["item"] for m in measures]

    held_to_the_right_answer(client, CLOSE, ask, names, meets_the_agents_own_checks)


IC = "intercompany-reconciliation"


def ic_checks_with_the_header_aside(agent, ask, reply):
    """The agent's own checks, with does_not_say read on the reply without the table's header row. The header the
    instructions set holds "| Unexplained |", and four tests list "| unexplained |" under does_not_say, a mark only a
    wrong reply gives; read without regard to case, the header alone would fail them. The full reply is still held to
    every does_not_say phrase as written, case and all."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "company_connected"]
    assert len(mine) == 1, ask
    aside = "\n".join(x for x in reply.splitlines() if x != step(agent).COLUMNS)
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x.lower() in aside.lower() or x in reply], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


@pytest.mark.parametrize("ask", list(KINDS[IC]["cases"]))
def test_intercompany_a_right_read_leads_to_the_draft_and_the_reply_the_tests_expect(client, ask):
    """The generic test, with the agent's does_not_say checks read without the table's header row."""
    held_to_the_right_answer(client, IC, ask, lambda got, measures: [m["item"] for m in measures], ic_checks_with_the_header_aside)


def test_intercompany_the_header_alone_trips_does_not_say_read_without_regard_to_case(client):
    """The disagreement, held here on purpose: in the September reply the one does_not_say phrase found without regard
    to case is "| unexplained |", and it is found only in the header row the instructions set."""
    s, k = step(IC), KINDS[IC]
    got = get(client, k["read"]("September 2026"))
    reply = s.render_reply(got, post(client, k["save"]("September 2026"), s.save_body(got, "September 2026")))
    tests = yaml.safe_load((AGENTS / IC / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    phrases = next(c["any"] for t in tests if t.get("input") == "Reconcile intercompany balances for September 2026."
                   for c in t["checks"] if c["check"] == "does_not_say")
    assert [x for x in phrases if x.lower() in reply.lower()] == ["| unexplained |"]
    assert [x for x in reply.splitlines() if "| unexplained |" in x.lower()] == [s.COLUMNS]


def test_close_a_task_that_is_open_must_take_a_row(client):
    """A read that leaves out an open task, or gives a plain done task a row, does not hang together."""
    s = step(CLOSE)
    got = get(client, "/ledger/close-checklists/review?month=November 2026")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if r["item"] != "CL-3"]
    assert "the rows are not" in stops(s.save_body, bad, "November 2026")
    bad = copy.deepcopy(got)
    extra = dict(bad["added_by_the_company"]["rule_measures"][0], item="CL-2")
    bad["added_by_the_company"]["rule_measures"].insert(1, extra)
    assert "the rows are not" in stops(s.save_body, bad, "November 2026")


def test_journal_the_rows_must_be_the_nine_checks_in_order(client):
    s = step("journal-entry-review")
    bad = copy.deepcopy(get(client, "/ledger/journals/JE-8101/review"))
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[0], rows[1] = rows[1], rows[0]
    assert "the rows are not" in stops(s.save_body, bad, "JE-8101")
    assert "JE-8101 and the journal that was read is JE-8102" in stops(s.save_body, get(client, "/ledger/journals/JE-8102/review"), "JE-8101")


def test_journal_a_control_point_is_named_in_the_summary_by_its_record(client):
    s = step("journal-entry-review")
    body = s.save_body(get(client, "/ledger/journals/JE-8103/review"), "JE-8103")
    line = next(x for x in body["summary"].splitlines() if x.startswith("Control point:"))
    assert all(w in line for w in ("Idris Kellaway (EMP-3003)", "line 1 on 2000 Trade payables", "no person is accused"))


def test_journal_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the workflow, held here on purpose. It has no model, so it rests wholly on the system's read: a read
    that marks JE-8102's errors met, with the proposal changed to match, hangs together and passes."""
    s = step("journal-entry-review")
    wrong = copy.deepcopy(get(client, "/ledger/journals/JE-8102/review"))
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "error":
            row["standing"] = "met"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the finance controller, ready to post"
    assert s.save_body(wrong, "JE-8102")["proposal"] == "for the finance controller, ready to post"


def test_bank_the_form_fields_and_the_empty_date(client):
    """The form's fields give the account and the date; a message that ends "on ." asks for the latest statement, and
    the draft is saved on the date the system read."""
    s = step("bank-reconciliation-exceptions")
    assert s.find_account_and_date("", "1015", "27 Nov 2026") == {"account_id": "1015", "statement_date": "27 Nov 2026"}
    assert s.find_account_and_date(BANK % ("1010", ""), "1010", "") == {"account_id": "1010", "statement_date": "-"}
    assert "must name" in stops(s.find_account_and_date, BANK % ("1010", "27 Nov 2026"), "1015", "")
    got = get(client, "/ledger/bank-accounts/1010/reconciliation?statement_date=-")
    assert s.save_body(got, {"account_id": "1010", "statement_date": "-"})["statement_date"] == "27 Nov 2026"
    assert "the statement that was read is of 27 Nov 2026" in stops(s.save_body, got, {"account_id": "1010", "statement_date": "26 Nov 2026"})
    assert "account 1015 and the account that was read is 1010" in stops(s.save_body, got, {"account_id": "1015", "statement_date": "-"})


def test_bank_the_rows_must_be_the_lines_and_items_of_the_statement(client):
    """A read that offers the candidate's ledger item a row of its own, or drops the closing balance row where the two
    closing balances differ, does not hang together."""
    s = step("bank-reconciliation-exceptions")
    got = get(client, "/ledger/bank-accounts/1010/reconciliation?statement_date=27 Nov 2026")
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows.insert(-1, dict(rows[-2], item="DD NETHERBY 1126"))
    assert "the rows are not" in stops(s.save_body, bad, {"account_id": "1010", "statement_date": "27 Nov 2026"})
    bad = copy.deepcopy(get(client, "/ledger/bank-accounts/1040/reconciliation?statement_date=27 Nov 2026"))
    bad["added_by_the_company"]["rule_measures"] = [r for r in bad["added_by_the_company"]["rule_measures"] if r["item"] != "Closing balance"]
    bad["added_by_the_company"]["proposal_the_rules_give"] = "for the treasury accountant, the records disagree"
    assert "the rows are not" in stops(s.save_body, bad, {"account_id": "1040", "statement_date": "27 Nov 2026"})


def test_intercompany_the_empty_month_is_saved_on_the_month_read(client):
    s = step("intercompany-reconciliation")
    assert s.find_month("Reconcile intercompany balances for .") == "-" and s.find_month("", "September 2026") == "September 2026"
    got = get(client, "/ledger/intercompany/reconciliation?month=-")
    body = s.save_body(got, "-")
    assert body["month"] == "October 2026"
    assert post(client, "/ledger/intercompany/reconciliations", body)["month"] == "2026-10"
    assert "the month that was read is October 2026" in stops(s.save_body, got, "September 2026")


def test_intercompany_a_control_point_takes_its_row_right_after_its_pair(client):
    s = step("intercompany-reconciliation")
    got = get(client, "/ledger/intercompany/reconciliation?month=May 2026")
    body = s.save_body(got, "May 2026")
    assert [r["pair"] for r in body["rows"]][1:3] == ["ENT-1 and ENT-3, IC-2026-05-13", "JE-8145, ENT-3"]
    assert body["rows"][2]["unexplained"] == "-" and body["rows"][0]["unexplained"] == "none"
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows.append(rows.pop(2))
    assert "the rows are not" in stops(s.save_body, bad, "May 2026")
    assert AGENTS.is_dir()

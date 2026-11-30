"""The workflows of the receivables and planning desk, held to this company's receivables system on a laptop.

Credit Limit Review, Budget Variance Commentary and Collections Prioritisation each hold a folder
../finance/agents/<agent>/workflow/ with step.py. finance_workflow_steps.py says what every one of them is held to; the
KINDS below say what each reads and saves, and which of its tests it answers. Collections Prioritisation holds the
pack's one approval: a Code step lets only a saved draft with a letter on to the credit controller's Approve step, and a
Tool step then records the letter as sent. The tests at the end hold that gate and the send. The module is skipped when
the agent folders are not next to this copy of the company.
"""
import copy
import json
from urllib.parse import quote

import pytest

from finance_workflow_steps import (AGENTS, drafts, forms, generic_tests, get, meets_the_agents_own_checks, pasted, post, run, step,
                                    stops, the_drafts_record, workflow)
from conftest import H

P = "/receivables"
NOT_HANG = "test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved"


def _variance(path):
    return lambda f: P + "/budget-lines/%s?cost_centre_id=%s&month=%s" % (path, f["cost_centre_id"], quote(f["month"]))


def _collections(path):
    return lambda f: P + "%s?list_date=%s&entity_id=%s" % (path, quote(f["list_date"]), f["entity_id"])


KINDS = {
    "credit-limit-review": {
        "find": "find_customer_id", "read": lambda c: P + "/customers/%s/credit-review" % c,
        "save": lambda c: P + "/customers/%s/credit-reviews" % c,
        "tools": ("get_credit_limit_review", "save_credit_limit_review"), "find_step": "find_the_customer", "name": "check",
        "steps": ["code-step-1-find-the-customer.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Review credit limit request for CUS-601.": "for the credit controller, every rule met",
                  "Review credit limit request for CUS-602.": "for the credit controller, rules not met to weigh",
                  "Review credit limit request for CUS-603.": "for the credit controller, a control point first",
                  "Review credit limit request for CUS-604.": "for the credit controller, the records disagree",
                  "Review credit limit request for CUS-605.": "for the credit controller, the rules do not cover it"},
        "stops": {"Review credit limit request for CUS-606.": "No credit limit request is open for CUS-606."},
        "not_held": ["Review credit limit request for CUS-699."],
        "bad_messages": ["Review the credit limit request.", "Review CUS-601 and CUS-602.", "Review cus-601."]},
    "budget-variance-commentary": {
        "find": "find_cost_centre_and_month", "read": _variance("variance"), "save": _variance("commentaries"),
        # the list of saved commentaries reads an empty month as the company's month, November 2026; the read and the save
        # read it as the last month ended, so the list names the month the read gives
        "list": lambda f: _variance("commentaries")(dict(f, month=f["month"] or "October 2026")),
        "tools": ("get_variance_commentary", "save_variance_commentary"), "find_step": "find_the_month", "name": "account_line",
        "steps": ["code-step-1-find-the-month.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"],
        "cases": {"Write the variance commentary for cost centre CC-115 for October 2026.": "for the finance business partner, unexplained variance to follow up",
                  "Write the variance commentary for cost centre CC-117 for October 2026.": "for the finance business partner, fully explained",
                  "Write the variance commentary for cost centre CC-109 for October 2026.": "for the finance business partner, a control point first",
                  "Write the variance commentary for cost centre CC-123 for October 2026.": "for the finance business partner, the records disagree",
                  "Write the variance commentary for cost centre CC-105 for October 2026.": "for the finance business partner, the rules do not cover it",
                  "Write the variance commentary for cost centre CC-115 for .": "for the finance business partner, unexplained variance to follow up"},
        "stops": {"Write the variance commentary for cost centre CC-115 for November 2026.":
                  "The variance commentary for November 2026 is written once the month closes on 7 Dec 2026."},
        "not_held": ["Write the variance commentary for cost centre CC-199 for October 2026."],
        "bad_messages": ["Write the variance commentary.", "Write the variance commentary for cost centre CC-115 and CC-117 for October 2026.",
                         "Write the variance commentary for cost centre CC-115 for last month."]},
    "collections-prioritisation": {
        "find": "find_list", "read": _collections("/collections"), "save": lambda f: P + "/collections/drafts",
        "list": _collections("/collections/drafts"),
        "tools": ("get_collections_list", "save_collections_list"), "find_step": "find_the_list", "name": "account",
        "steps": ["code-step-1-find-the-list.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt",
                  "code-step-4-gate-the-letter.py.txt"],
        "cases": {"Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.": "for the credit controller to approve, a letter is drafted",
                  "Prepare the collections list for all three entities for today.": "for the credit controller, a control point first",
                  "Prepare the collections list for Tarnwell Services (ENT-3) for 30 Nov 2026.": "for the credit controller, the records disagree",
                  "Prepare the collections list for Tarnwell Distribution (ENT-2) for 23 Nov 2026.": "for the credit controller, no letter is due"},
        # Tarnwell Manufacturing on 30 Nov 2026 is answered too, and held by a test of its own at the end of this file:
        # its test in tests.yaml says "| stage due |" must not stand in the reply, and the table's header that the
        # instructions set, "| Stage due |", holds it when case is not counted.
        "stops": {"Prepare the collections list for all three entities for 7 Dec 2026.":
                  "A collections list is worked out for today or an earlier day. 7 Dec 2026 is ahead."},
        "not_held": ["Prepare the collections list for ENT-4 for 30 Nov 2026."],
        "bad_messages": ["Prepare the collections list for ENT-1 and ENT-2 for today.",
                         "Prepare the collections list for Tarnwell Distribution for 30 Nov 2026.",
                         "Prepare the collections list for all three entities for next Monday."],
        "skip_tests": {NOT_HANG: "The read gives no count of the accounts it should hold, so a list with its last account left out still "
                                 "hangs together and code cannot tell. The other faults are held by "
                                 "test_collections_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved."}},
}

if not forms(KINDS):
    pytest.skip("the receivables workflow folders are not next to this copy of the company", allow_module_level=True)

globals().update(generic_tests(KINDS))

ENT2 = "Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026."
ALL = "Prepare the collections list for all three entities for today."
NO_LETTER = ["Prepare the collections list for Tarnwell Services (ENT-3) for 30 Nov 2026.",
             "Prepare the collections list for Tarnwell Manufacturing (ENT-1) for 30 Nov 2026.",
             "Prepare the collections list for Tarnwell Distribution (ENT-2) for 23 Nov 2026."]


def _read(client, agent, ask):
    s, k = step(agent), KINDS[agent]
    found = getattr(s, k["find"])(ask)
    return s, found, get(client, k["read"](found))


# ---------------------------------------------------------------- Credit Limit Review

def test_credit_the_rows_must_be_the_nine_checks_in_the_rules_order(client):
    s, found, got = _read(client, "credit-limit-review", "Review credit limit request for CUS-601.")
    bad = copy.deepcopy(got)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[1], rows[2] = rows[2], rows[1]
    assert "the rows are not" in stops(s.save_body, bad, found)
    bad = copy.deepcopy(got)
    bad["customer_id"] = "CUS-602"
    assert "The message names CUS-601" in stops(s.save_body, bad, found)


def test_credit_a_control_point_is_named_in_the_summary_by_its_record(client):
    s, found, got = _read(client, "credit-limit-review", "Review credit limit request for CUS-603.")
    line = next(x for x in s.save_body(got, found)["summary"].splitlines() if x.startswith("Control point:"))
    assert all(w in line for w in ("the approver named on CLR-9503", "EMP-3012", "no person is accused"))


# ---------------------------------------------------------------- Budget Variance Commentary

def test_variance_the_message_and_the_form_give_the_cost_centre_and_the_month():
    s = step("budget-variance-commentary")
    assert s.find_cost_centre_and_month("Write the variance commentary for cost centre CC-115 for October 2026.") == \
        {"cost_centre_id": "CC-115", "month": "October 2026"}
    assert s.find_cost_centre_and_month("Write the variance commentary for cost centre CC-115 for .") == {"cost_centre_id": "CC-115", "month": ""}
    assert s.find_cost_centre_and_month("", "CC-109", "October 2026") == {"cost_centre_id": "CC-109", "month": "October 2026"}


def test_variance_the_commentary_gives_each_commented_line_from_the_systems_figures_only(client):
    s, found, got = _read(client, "budget-variance-commentary", "Write the variance commentary for cost centre CC-115 for October 2026.")
    lines = s.commentary(got).splitlines()
    assert [x.split(":")[0] for x in lines] == ["6150 temporary staff", "6450 road freight and carriage"], "the commented lines only, in order"
    assert all(w in lines[0] for w in ("USD 7,800.00 over budget, 65.0%", "volume +4,800.00", "AH-1031", "price +1,800.00",
                                       "RR-2026-09", "USD 1,200.00 is unexplained"))
    assert all(w in lines[1] for w in ("USD 3,060.00 under budget, -17.0%", "accrual -3,060.00", "FF-SL-1031", "nothing is unexplained"))
    for line in lines:
        assert line.count(". ") == 1 and line.endswith("."), "two sentences for each line"
    s, found, got = _read(client, "budget-variance-commentary", "Write the variance commentary for cost centre CC-123 for October 2026.")
    assert s.commentary(got) == "The system names no line to comment on for this month."


def test_variance_an_empty_month_is_saved_on_the_month_the_system_read(client):
    s, found, got = _read(client, "budget-variance-commentary", "Write the variance commentary for cost centre CC-115 for .")
    body = s.save_body(got, found)
    assert body["month"] == "October 2026" and body["cost_centre_id"] == "CC-115"
    saved = post(client, P + "/budget-lines/commentaries?cost_centre_id=CC-115&month=%s" % quote(body["month"]), body)
    assert saved["budget_line_id"] == "BUD-CC-115-2026-10"


def test_variance_the_lines_for_the_commentary_must_be_the_rows_the_marks_name(client):
    s, found, got = _read(client, "budget-variance-commentary", "Write the variance commentary for cost centre CC-115 for October 2026.")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["commented_lines"] = bad["added_by_the_company"]["commented_lines"][:1]
    assert "the lines given for the commentary" in stops(s.save_body, bad, found)


# ---------------------------------------------------------------- Collections Prioritisation

def test_collections_the_message_and_the_form_give_the_entity_and_the_day():
    s = step("collections-prioritisation")
    assert s.find_list(ENT2) == {"list_date": "30 Nov 2026", "entity_id": "ENT-2"}
    assert s.find_list(ALL) == {"list_date": "today", "entity_id": ""}
    assert s.find_list("Prepare the collections list for ENT-4 for 30 Nov 2026.") == {"list_date": "30 Nov 2026", "entity_id": "ENT-4"}
    assert s.find_list("Prepare the collections list for all three entities for .") == {"list_date": "", "entity_id": ""}
    assert s.find_list("", "Tarnwell Services (ENT-3)", "23 Nov 2026") == {"list_date": "23 Nov 2026", "entity_id": "ENT-3"}
    assert s.find_list("", "all three entities", "today") == {"list_date": "today", "entity_id": ""}


def test_collections_the_letter_holds_the_systems_figures_and_no_staff_name_rule_or_score(client):
    s, found, got = _read(client, "collections-prioritisation", ENT2)
    letter = s.letter_text(got)
    for words in ("Tarnwell Distribution, Ferry Row. 30 Nov 2026.", "To Corrin Building Supplies (CUS-602).", "Final notice.",
                  "first reminder (DUN-9201) of 21 Oct 2026", "second reminder (DUN-9202) of 10 Nov 2026", "which are still unpaid",
                  "Invoice SI-9103, due 26 Sep 2026, balance USD 22,000.00.", "Invoice SI-9104, due 12 Nov 2026, balance USD 14,500.00.",
                  "USD 36,500.00", "USD 50.00", "Total now due: USD 36,550.00.", "Please pay by 7 Dec 2026", "quoting the invoice numbers",
                  "payment reference", "which one and why"):
        assert words in letter, words
    assert letter.splitlines()[-1] == "Credit controller, Tarnwell Distribution"
    for never in ("Halla", "Prothero", "EMP-", "DN-", "score", "_", "CUS-6" + "20", "legal", "waive", "extend"):
        assert never not in letter, never
    _, _, every = _read(client, "collections-prioritisation", ALL)
    assert s.letter_text(every) == letter, "all three entities give the same letter for the account first in the order"
    for ask in NO_LETTER:
        _, _, other = _read(client, "collections-prioritisation", ask)
        assert s.letter_text(other) == "" and s.save_body(other)["letter"] == ""


def test_collections_the_name_on_the_send_is_the_registers_credit_controller(client):
    employee = get(client, "/registry/employees/EMP-3012")
    assert employee["name"] == step("collections-prioritisation").CREDIT_CONTROLLER
    assert employee["title"] == "credit controller" and employee["position_id"] == "POS-2012"


def test_collections_only_a_saved_draft_with_a_letter_reaches_the_approval_and_the_send_takes_the_body(client):
    s, found, got = _read(client, "collections-prioritisation", ENT2)
    saved = post(client, P + "/collections/drafts", s.save_body(got, found))
    body = s.send_body(got, saved)
    assert body == {"list_date": "30 Nov 2026", "entity_id": "ENT-2", "sent_by": "Halla Prothero", "draft_version": 1}
    assert not client.get(P + "/dunning-letters?sent_on=today", headers=H).json()["items"], "nothing is sent before the approval"
    # the step after the credit controller's approval
    done = post(client, P + "/collections/send-letter", body)
    letter = done["letter"]
    assert done["applied"] is True and letter["id"] == "DUN-9240" and letter["customer_id"] == "CUS-602"
    assert letter["stage"] == "final notice" and letter["invoice_ids"] == ["SI-9103", "SI-9104"] and letter["total_now_due"] == 36550.0
    assert letter["sent_by"] == "Halla Prothero" and letter["text"] == s.letter_text(got) and letter["from_list"]["draft_version"] == 1
    again = client.post(P + "/collections/send-letter", headers=H, json=body)
    assert again.status_code == 409 and "already sent today, as DUN-9240" in again.json()["detail"] and "Nothing was sent." in again.json()["detail"]
    # every run with no letter stops at the gate, and its stop text is the reply itself
    for ask in NO_LETTER:
        s, found, got = _read(client, "collections-prioritisation", ask)
        saved = post(client, P + "/collections/drafts", s.save_body(got, found))
        said = stops(s.send_body, got, saved)
        assert said == s.render_reply(got, saved) and "The letter" not in said.splitlines() and "Saved: version 1" in said
        refused = client.post(P + "/collections/send-letter", headers=H,
                              json={"list_date": found["list_date"], "entity_id": found["entity_id"], "sent_by": "Halla Prothero"})
        assert refused.status_code == 409, "the company sends no letter a draft does not hold"
    # a save held for an administrator's approval does not reach the approval of the letter
    s, found, got = _read(client, "collections-prioritisation", ENT2)
    assert "Saved: not yet." in stops(s.send_body, got, {"message": "A request is pending for an administrator's approval."})


def test_collections_all_three_entities_with_a_letter_and_a_control_point_reach_the_approval(client):
    s, found, got = _read(client, "collections-prioritisation", ALL)
    saved = post(client, P + "/collections/drafts", s.save_body(got, found))
    body = s.send_body(got, saved)
    assert body == {"list_date": "30 Nov 2026", "entity_id": "", "sent_by": "Halla Prothero", "draft_version": 1}
    done = post(client, P + "/collections/send-letter", body)
    assert done["letter"]["customer_id"] == "CUS-602" and done["letter"]["from_list"]["id"] == "COL-2026-11-30-ALL"


@pytest.mark.parametrize("as_json", [False, True])
def test_collections_the_gate_text_runs_end_to_end_and_prints_the_send_body(client, as_json):
    s, k = step("collections-prioritisation"), KINDS["collections-prioritisation"]
    texts = [(workflow("collections-prioritisation") / n).read_text(encoding="utf-8") for n in k["steps"]]
    values = {}
    for ask, letter in ((ENT2, True), (NO_LETTER[0], False)):
        found = json.loads(run(pasted(texts[0], ask, values)))
        values["find_the_list"] = found
        values["get_collections_list"] = get(client, k["read"](found))
        body = json.loads(run(pasted(texts[1], "", values, as_json)))
        values["save_collections_list"] = post(client, k["save"](found), body)
        reply = run(pasted(texts[2], "", values, as_json))
        if letter:
            sent = json.loads(run(pasted(texts[3], "", values, as_json)))
            assert sent == s.send_body(values["get_collections_list"], values["save_collections_list"])
            assert post(client, P + "/collections/send-letter", sent)["applied"] is True
        else:
            with pytest.raises(SystemExit) as stop:
                run(pasted(texts[3], "", values, as_json))
            assert str(stop.value) == reply


def test_collections_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    s, found, got = _read(client, "collections-prioritisation", ALL)
    before = len(get(client, KINDS["collections-prioritisation"]["list"](found))["items"])

    def changed(fn):
        bad = copy.deepcopy(got)
        fn(bad["added_by_the_company"])
        return bad

    def setrow(i, **to):
        return lambda a: a["rule_measures"][i].update(to)

    def swap(i, j):
        def fn(a):
            a["rule_measures"][i], a["rule_measures"][j] = a["rule_measures"][j], a["rule_measures"][i]
        return fn

    control = next(i for i, r in enumerate(got["added_by_the_company"]["rule_measures"]) if r["standing"] == "control point")
    broken = {
        "a row twice": (changed(lambda a: a.update(rule_measures=a["rule_measures"] + a["rule_measures"][-1:])), "stands twice"),
        "an account twice": (changed(lambda a: a["rule_measures"].insert(1, copy.deepcopy(a["rule_measures"][0]))), "stands twice"),
        "a standing that is not a mark": (changed(setrow(-1, standing="fine")), 'has the standing "fine", which is not a mark'),
        "a row with no sentence": (changed(setrow(0, sentence=" ")), "has no sentence"),
        "a proposal the marks do not give": (changed(lambda a: a.update(proposal_the_rules_give="for nobody")), "is not the one the marks give"),
        "two accounts out of order": (changed(swap(0, 2)), "is not in the order the rules give"),
        "a control point not after its account": (changed(swap(control, control + 1)), "does not stand right after its account"),
        "a letter for another account": (changed(lambda a: a["letter"].update(customer_id="CUS-617")), "the letter's figures"),
        "no letter for a stage due first": (changed(lambda a: a.update(letter=None)), "gives no letter"),
        "the rows further down to name": (changed(lambda a: a.update(rows_further_down_to_name=[])), "the rows further down to name"),
        "a row that names no customer": (changed(setrow(3, item="Kilnmoor Water Company")), "names no customer"),
    }
    for name, (bad, words) in broken.items():
        said = stops(s.save_body, bad, found)
        assert "does not hang together: " in said and words in said, (name, said)
        assert said.endswith(s.NOTHING), name
    assert len(get(client, KINDS["collections-prioritisation"]["list"](found))["items"]) == before


def test_collections_code_cannot_tell_a_list_with_its_last_account_left_out(client):
    """The limit of the workflow, held here on purpose: the read gives no count of the accounts it should hold, so a list
    with its last row left out hangs together and is saved with one row fewer."""
    s, found, got = _read(client, "collections-prioritisation", ALL)
    short = copy.deepcopy(got)
    short["added_by_the_company"]["rule_measures"] = short["added_by_the_company"]["rule_measures"][:-1]
    assert len(s.save_body(short, found)["rows"]) == len(got["added_by_the_company"]["rule_measures"]) - 1
    assert AGENTS.is_dir()


ENT1 = "Prepare the collections list for Tarnwell Manufacturing (ENT-1) for 30 Nov 2026."


def test_collections_tarnwell_manufacturing_is_answered_and_its_header_meets_a_check_it_cannot_pass(client):
    """The right read of ENT-1 leads to the draft and the reply its test expects, as the generic test holds the other
    cases. One check of that test cannot be passed by any reply in the instructed shape: does_not_say "| stage due |",
    read without case, is met by the header "| Stage due |" that the instructions and the ENT-2 test require. The reply
    passes every check of its test once the header line is set aside, and the header is the only place the words stand."""
    agent, k = "collections-prioritisation", KINDS["collections-prioritisation"]
    s, found, got = _read(client, agent, ENT1)
    body = s.save_body(got, found)
    assert [r["account"] for r in body["rows"]] == [m["item"] for m in got["added_by_the_company"]["rule_measures"]]
    assert body["proposal"] == "for the credit controller, the rules do not cover it" and body["letter"] == ""
    saved = post(client, k["save"](found), body)
    newest = drafts(client, k["list"](found))[-1]
    assert newest["rows"] == body["rows"] and newest["proposal"] == body["proposal"]
    for check in the_drafts_record(agent, ENT1):
        assert all(newest.get(f) for f in check.get("filled", [])) and all(newest.get(f) == v for f, v in check["latest"].items())
    reply = s.render_reply(got, saved)
    assert reply.splitlines()[-1] == "Proposal: for the credit controller, the rules do not cover it" and "_" not in reply
    assert [x for x in reply.lower().splitlines() if "| stage due |" in x] == [s.COLUMNS.lower()]
    meets_the_agents_own_checks(agent, ENT1, reply.replace(s.COLUMNS + "\n", ""))

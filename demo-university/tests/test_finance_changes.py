"""The changes of the finance system, held to SCENARIOS.md: post a bank payment, credit a notified award, reverse an entry,
send a finance enquiry reply and settle a withdrawal; with the entries of a fee account and the arrival of a payment."""
import copy
import json

import pytest
from fastapi.testclient import TestClient

from conftest import H, make_env
from uni_demo.app import create_app

OFFICER, MANAGER, OTHER = "STF-408", "STF-419", "STF-404"
ACCOUNTS = ("FEE-5701", "FEE-5702", "FEE-5703", "FEE-5704", "FEE-5705")
BLANKS = ("", "   ", "\t\n", "\u00a0", "\u200b \ufeff", "\u3164", "\u2800 \u115f\u1160", "\uffa0", "\u0301 \ufe0f")
# A month end, a weekend day, 1 January, the first days of April, 29 February 2028 and the last day of 2028 among them.
DATES = ("2026-11-30", "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-31", "2027-04-01", "2027-04-03",
         "2027-07-17", "2027-10-12", "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-09-30", "2028-12-31")
CALLS = {  # operation -> (path of a call that is allowed once its draft is saved, its body, the field of the person)
    "post_bank_payment": ("/finance/fees/accounts/FEE-5703/payments", {"bank_reference": "BNK-90032", "posted_by": OFFICER},
                          "posted_by"),
    "credit_notified_award": ("/finance/fees/accounts/FEE-5702/credits", {"award": "Hardship bursary", "credited_by": OFFICER},
                              "credited_by"),
    "reverse_account_entry": ("/finance/fees/entries/FLE-8002/reversal", {"reason": "Paid in by mistake.", "reversed_by": MANAGER},
                              "reversed_by"),
    "send_finance_enquiry_reply": ("/finance/enquiries/FEQ-6401/reply", {"draft_version": 1, "sent_by": OFFICER}, "sent_by"),
    "settle_withdrawal": ("/finance/withdrawals/WDL-7805/settlement", {"draft_version": 1, "approved_by": OFFICER}, "approved_by"),
}


def get(client, path):
    r = client.get("/finance" + path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def done(client, path, body):
    r = client.post("/finance" + path, headers=H, json=body)
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


def refused(client, path, body, status, *words):
    """The call is refused with this status and these words, and the data is as it was."""
    store = client.app.state.ctx.store
    before, numbers = copy.deepcopy(store.data), dict(store.counters)
    r = client.post("/finance" + path, headers=H, json=body)
    assert r.status_code == status and r.json()["applied"] is False, r.text
    assert store.data == before and store.counters == numbers
    said = r.json()["detail"]
    assert all(w in said for w in words), said
    return said


def post(client, account, reference, by=OFFICER):
    return done(client, f"/fees/accounts/{account}/payments", {"bank_reference": reference, "posted_by": by})


def credit(client, account="FEE-5702", award="Hardship bursary"):
    return done(client, f"/fees/accounts/{account}/credits", {"award": award, "credited_by": OFFICER})


def reverse(client, entry, reason="Posted to the wrong year."):
    return done(client, f"/fees/entries/{entry}/reversal", {"reason": reason, "reversed_by": MANAGER})


def standing(client, path):
    return get(client, path)["added_by_the_university"]["standing_by_item"]


def ledger_agrees(client):
    """The entries of every account add up to the balance it shows, and FE-5 finds the balance right."""
    for ident in ACCOUNTS:
        body = get(client, f"/fees/accounts/{ident}/entries")
        assert body["items"][-1]["balance_after"] == body["balance_shown"], ident
        assert body["sentence"].endswith("the balance shown."), ident
        assert get(client, f"/fees/accounts/{ident}/review")["balance_shown"] == body["balance_shown"]
        assert standing(client, f"/fees/accounts/{ident}/review")["FE-5"] == "agrees"


def save_reply(client, ident, asked, for_the_officer=False, change=None) -> int:
    """Save a reply as the agent writes it: the system's sentence for each topic asked, one line for each that is not."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": f'Asked in S1 "words". {m["sentence"]}',
             "source": m["source"], "mark": m["standing"]} if m["item"] in asked else
            {"item": f"{m['item']} {m['title']}", "what_the_records_show": "Not asked in the enquiry.", "source": "-",
             "mark": "not asked"} for m in get(client, f"/enquiries/{ident}/review")["added_by_the_university"]["measures"]]
    if for_the_officer:
        rows.append({"item": "No topic fits", "what_the_records_show": 'S1 "words". No topic of the records answers it.',
                     "source": "S1", "mark": "left for the officer"})
    if change:
        change(rows)
    r = client.post(f"/finance/enquiries/{ident}/replies", headers=H, json={
        "rows": rows, "proposal": "for the student finance officer, the draft reply is ready to check",
        "summary": "For the officer only."})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def send(client, ident, version, **more):
    return done(client, f"/enquiries/{ident}/reply", {"draft_version": version, "sent_by": OFFICER, **more})


def not_sent(client, ident, version, *words, status=409, **more):
    return refused(client, f"/enquiries/{ident}/reply", {"draft_version": version, "sent_by": OFFICER, **more}, status,
                   *words, "Nothing was sent.")


def save_check(client, ident, change=None) -> int:
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": m["standing"]} for m in get(client, f"/withdrawals/{ident}/review")["added_by_the_university"]["measures"]]
    if change:
        change(rows)
    r = client.post(f"/finance/withdrawals/{ident}/checks", headers=H, json={
        "rows": rows, "proposal": "for the student finance officer, a refund to consider"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def settle(client, ident, version=1, by=OFFICER):
    return done(client, f"/withdrawals/{ident}/settlement", {"draft_version": version, "approved_by": by})


def not_settled(client, ident, *words, version=1, by=OFFICER, status=409):
    return refused(client, f"/withdrawals/{ident}/settlement", {"draft_version": version, "approved_by": by}, status,
                   *words, "Nothing was settled.")


# ------------------------------------------------------------------ the entries
def test_the_opening_entries_add_up_to_every_balance(client):
    ledger_agrees(client)
    kinds = {i: [(e["id"], e["kind"], e["change_to_balance"]) for e in get(client, f"/fees/accounts/{i}/entries")["items"]]
             for i in ACCOUNTS}
    assert kinds == {
        "FEE-5701": [("FLE-8001", "charge", 9250.0), ("FLE-8002", "payment", -4625.0)],
        "FEE-5702": [("FLE-8003", "charge", 9250.0), ("FLE-8004", "credit", -1000.0), ("FLE-8005", "payment", -4625.0)],
        "FEE-5703": [("FLE-8006", "charge", 9250.0), ("FLE-8007", "payment", -2000.0)],
        "FEE-5704": [("FLE-8008", "charge", 9250.0), ("FLE-8009", "payment", -9250.0)],
        "FEE-5705": [("FLE-8010", "charge", 9250.0), ("FLE-8011", "payment", -2312.5), ("FLE-8012", "charge", -4625.0)]}
    r = client.get("/finance/fees/accounts/FEE-5799/entries", headers=H)
    assert r.status_code == 404 and "FEE-5799" in r.json()["detail"]


def test_the_entries_say_when_they_do_not_add_up_to_the_balance_shown(client, store):
    store.data["fn_fee_accounts"]["FEE-5701"]["balance_shown"] = 4625.01
    said = get(client, "/fees/accounts/FEE-5701/entries")["sentence"]
    assert said == "FEE-5701 holds 2 entries. They add up to USD 4,625.00, and the balance shown is USD 4,625.01."


# ------------------------------------------------------------------ post_bank_payment
def test_bnk_90032_is_posted_once_and_the_reads_agree(client):
    r = post(client, "FEE-5703", "bnk-90032")
    assert (r["balance_before"], r["balance_shown"], r["entry"]["id"], r["entry"]["amount"]) == (7250.0, 5250.0, "FLE-8051", 2000.0)
    assert r["message"] == ("BNK-90032 for USD 2,000.00 is posted to FEE-5703 as FLE-8051 by STF-408 Cyrus Banfield on 30 Nov "
                            "2026. The balance of FEE-5703 goes from USD 7,250.00 to USD 5,250.00.")
    assert standing(client, "/fees/accounts/FEE-5703/review")["FE-4"] == "agrees"
    assert standing(client, "/enquiries/FEQ-6403/review")["FET-3"] == "explained"
    ledger_agrees(client)
    refused(client, "/fees/accounts/FEE-5703/payments", {"bank_reference": "BNK-90032", "posted_by": OFFICER}, 409,
            "BNK-90032 is posted to FEE-5703 already, as FLE-8051 on 30 Nov 2026.", "Nothing was posted.")


@pytest.mark.parametrize("account, reference, status, words", [
    ("FEE-5703", "BNK-90031", 409, "posted to FEE-5703 already, as FLE-8007"),
    ("FEE-5701", "BNK-90032", 409, "held on FEE-5703, not on FEE-5701"),
    ("FEE-5703", "BNK-99999", 404, "No bank line with id BNK-99999"),
    ("FEE-5703", "BNK-91011", 404, "No bank line with id BNK-91011"),
])
def test_a_line_posted_elsewhere_held_or_not_held_is_not_posted(client, account, reference, status, words):
    refused(client, f"/fees/accounts/{account}/payments", {"bank_reference": reference, "posted_by": OFFICER}, status, words,
            "Nothing was posted.")


# ------------------------------------------------------------------ credit_notified_award
def test_the_hardship_bursary_is_credited_with_what_is_short_and_no_more(client):
    r = credit(client, award=" hardship BURSARY ")
    assert (r["entry"]["amount"], r["balance_before"], r["balance_shown"]) == (500.0, 3625.0, 3125.0)
    assert standing(client, "/fees/accounts/FEE-5702/review")["FE-3"] == "agrees"
    assert standing(client, "/enquiries/FEQ-6402/review")["FET-2"] == "explained"
    ledger_agrees(client)
    refused(client, "/fees/accounts/FEE-5702/credits", {"award": "Hardship bursary", "credited_by": OFFICER}, 409,
            "of USD 1,500.00 is credited to FEE-5702 in full", "Nothing was credited.")


def test_an_award_not_notified_is_not_credited(client):
    refused(client, "/fees/accounts/FEE-5701/credits", {"award": "Hardship bursary", "credited_by": OFFICER}, 409,
            'No award named "Hardship bursary" is notified for FEE-5701', "the awards notified: none", "Nothing was credited.")
    refused(client, "/fees/accounts/FEE-5702/credits", {"award": "Merit award", "credited_by": OFFICER}, 409,
            "Hardship bursary of USD 1,500.00")


# ------------------------------------------------------------------ reverse_account_entry
def test_a_payment_is_reversed_by_the_manager_and_can_be_posted_again(client):
    entry = post(client, "FEE-5703", "BNK-90032")["entry"]["id"]
    refused(client, f"/fees/entries/{entry}/reversal", {"reason": "Wrong year.", "reversed_by": OFFICER}, 409,
            "student finance manager reverses an entry", "Nothing was reversed.")
    r = reverse(client, entry)
    assert (r["balance_before"], r["balance_shown"], r["entry"]["reverses"]) == (5250.0, 7250.0, entry)
    assert standing(client, "/fees/accounts/FEE-5703/review")["FE-4"] == "differs"
    ledger_agrees(client)
    first = next(e for e in get(client, "/fees/accounts/FEE-5703/entries")["items"] if e["id"] == entry)
    assert first["reversed"]["by"] == MANAGER and first["reversed"]["reason"] == "Posted to the wrong year."
    refused(client, f"/fees/entries/{entry}/reversal", {"reason": "Again.", "reversed_by": MANAGER}, 409,
            f"{entry} was reversed by STF-419 Rosamund Keld on 30 Nov 2026, and that is done once.")
    refused(client, f"/fees/entries/{r['entry']['id']}/reversal", {"reason": "Undo.", "reversed_by": MANAGER}, 409,
            f"is the reversal of {entry}")
    again = post(client, "FEE-5703", "BNK-90032")
    assert again["balance_shown"] == 5250.0
    reverse(client, again["entry"]["id"])
    ledger_agrees(client)
    assert len(get(client, "/fees/accounts/FEE-5703/entries")["items"]) == 6


def test_a_reversed_credit_leaves_the_other_credit_and_is_short_again(client):
    r = credit(client)
    reverse(client, "FLE-8004")
    held = get(client, "/fees/accounts/FEE-5702/review")
    assert held["credits"] == [{"award": "Hardship bursary", "amount": 500.0}] and held["balance_shown"] == 4125.0
    assert credit(client)["entry"]["amount"] == 1000.0
    reverse(client, r["entry"]["id"])
    ledger_agrees(client)
    assert "USD 500.00 short" in json.dumps(get(client, "/fees/accounts/FEE-5702/review"))


@pytest.mark.parametrize("entry", ["FLE-8008", "FLE-8012"])
def test_a_tuition_charge_is_not_reversed(client, entry):
    refused(client, f"/fees/entries/{entry}/reversal", {"reason": "Wrong fee.", "reversed_by": MANAGER}, 409,
            f"{entry} is a tuition charge", "Nothing was reversed.")


# ------------------------------------------------------------------ send_finance_enquiry_reply
def test_feq_6401_is_sent_once_with_the_systems_sentences(client):
    version = save_reply(client, "FEQ-6401", ("FET-1", "FET-3"))
    r = send(client, "FEQ-6401", version)
    said = {m["item"]: m["sentence"] for m in get(client, "/enquiries/FEQ-6401/review")["added_by_the_university"]["measures"]}
    assert r["reply_sent"]["text"] == said["FET-1"] + "\n" + said["FET-3"] and r["status"] == "answered"
    held = get(client, "/enquiries/FEQ-6401/review")
    assert held["reply_sent"] == r["reply_sent"] and held["status"] == "answered"
    assert "For the officer only." not in json.dumps(held)
    save_reply(client, "FEQ-6401", ("FET-1",))
    for v in (1, 2):
        not_sent(client, "FEQ-6401", v, "The reply to FEQ-6401 was sent by STF-408 Cyrus Banfield on 30 Nov 2026")


def test_feq_6404_says_the_application_is_under_review_and_nothing_of_the_outcome(client):
    text = send(client, "FEQ-6404", save_reply(client, "FEQ-6404", ("FET-4",)))["reply_sent"]["text"]
    assert "is under review; no decision is recorded" in text and "approved" not in text


@pytest.mark.parametrize("ident, topic, settle_it", [
    ("FEQ-6402", "FET-2", credit), ("FEQ-6403", "FET-3", lambda c: post(c, "FEE-5703", "BNK-90032"))])
def test_a_disagreement_is_settled_then_drafted_again_then_sent(client, ident, topic, settle_it):
    save_reply(client, ident, (topic,))
    not_sent(client, ident, 1, topic, "stands at records disagree", "FDR-3")
    settle_it(client)
    not_sent(client, ident, 1, f"Version 1 marks {topic} records disagree; the records show explained.", "Save a new")
    save_reply(client, ident, (topic,))
    assert send(client, ident, 2)["reply_sent"]["topics"] == [topic]


def test_feq_6405_is_not_sent_while_the_application_cannot_be_told(client):
    save_reply(client, "FEQ-6405", ("FET-4",))
    not_sent(client, "FEQ-6405", 1, "stands at cannot tell", "no aid application from STU-24006")


def test_feq_6406_is_sent_with_the_officers_own_words(client):
    save_reply(client, "FEQ-6406", (), for_the_officer=True)
    for blank in (None, *BLANKS):
        not_sent(client, "FEQ-6406", 1, "officer_answer is not given", status=422, officer_answer=blank)
    r = send(client, "FEQ-6406", 1, officer_answer="  Please come and see us about a payment plan. ")
    assert r["reply_sent"]["text"] == "Please come and see us about a payment plan." and r["reply_sent"]["topics"] == []


def alter(n, **fields):
    return lambda rows: rows[n].update(fields)


@pytest.mark.parametrize("change, words", [
    (lambda rows: rows[0].update(what_the_records_show=rows[0]["what_the_records_show"].replace("4,625.00", "4,600.00")),
     "does not give the system's sentence for FET-1 word for word"),
    (lambda rows: rows[0].update(what_the_records_show=rows[0]["what_the_records_show"] + " Aid will be given."),
     "word for word"),
    (alter(0, mark="records disagree"), "marks FET-1 records disagree; the records show explained"),
    (alter(0, mark="left for the officer"), "leaves FET-1 for the officer"),
    (alter(0, mark="not asked"), "holds nothing to send"),
    (lambda rows: rows.pop(), "has no row for FET-4"),
    (lambda rows: rows.append(dict(rows[1])), "has 2 rows for FET-2"),
    (lambda rows: rows.append({**rows[1], "item": "A payment plan", "mark": "explained"}), "has a row for A payment plan"),
    (lambda rows: rows.append({**rows[1], "item": "A payment plan"}), "has a row for A payment plan"),
], ids=["an amount altered", "a promise added", "a wrong mark", "a topic left for the officer", "nothing asked", "a topic left out",
        "a topic twice", "no topic of the records", "no topic, not asked"])
def test_a_draft_that_does_not_give_the_records_is_not_sent(client, change, words):
    save_reply(client, "FEQ-6401", ("FET-1",), change=change)
    not_sent(client, "FEQ-6401", 1, words)


def test_a_reply_drafted_before_the_figures_changed_is_not_sent(client):
    save_reply(client, "FEQ-6403", ("FET-1",))
    post(client, "FEE-5703", "BNK-90032")
    not_sent(client, "FEQ-6403", 1, "word for word", "USD 5,250.00")


def test_the_officers_words_are_refused_where_no_question_is_left(client):
    save_reply(client, "FEQ-6401", ("FET-1",))
    not_sent(client, "FEQ-6401", 1, "leaves no question for the officer", status=422, officer_answer="Aid will be given.")
    assert send(client, "FEQ-6401", 1, officer_answer=" \u00a0")["reply_sent"]["topics"] == ["FET-1"]


def test_the_reply_and_the_check_the_agents_write_can_be_used(client):
    from test_workflow_steps_student_finance_enquiry_reply import ag_run, message
    ag_run(client, message("FEQ-6401"))
    assert send(client, "FEQ-6401", 1)["reply_sent"]["topics"] == ["FET-1", "FET-3"]
    ag_run(client, message("FEQ-6406"))
    assert send(client, "FEQ-6406", 1, officer_answer="Please come and see us.")["applied"]
    from test_workflow_steps_withdrawal_fee_liability import ag_run as check, message as asks
    check(client, asks("WDL-7805"))
    assert settle(client, "WDL-7805")["status"] == "settled"


# ------------------------------------------------------------------ settle_withdrawal
def test_wdl_7805_a_refund_within_the_officers_limit(client):
    save_check(client, "WDL-7805")
    r = settle(client, "WDL-7805")
    assert (r["settlement"]["refund_approved"], r["settlement"]["fee_owed"]) == (187.5, 0.0)
    assert "a refund of USD 187.50 is approved, and no refund is paid here" in r["message"]
    held = get(client, "/withdrawals/WDL-7805/review")
    assert held["status"] == "settled" and held["settlement"] == r["settlement"]
    assert "a refund approved by STF-408 Cyrus Banfield on 30 Nov 2026" in held["added_by_the_university"]["measures"][1]["sentence"]
    not_settled(client, "WDL-7805", "WDL-7805 was settled by STF-408 Cyrus Banfield on 30 Nov 2026", by=MANAGER)


def test_wdl_7801_is_over_the_officers_limit_and_the_manager_settles_it(client):
    save_check(client, "WDL-7801")
    not_settled(client, "WDL-7801", "USD 4,625.00 is over the USD 1,000.00", "needs the student finance manager")
    assert settle(client, "WDL-7801", by=MANAGER)["settlement"]["refund_approved"] == 4625.0


def test_wdl_7802_a_fee_owed_is_confirmed(client):
    save_check(client, "WDL-7802")
    r = settle(client, "WDL-7802")
    assert r["settlement"]["fee_owed"] == 1312.5 and "a fee owed of USD 1,312.50 is confirmed" in r["message"]


def test_wdl_7803_settles_at_zero_returns_the_award_and_names_the_event_not_held(client, store):
    save_check(client, "WDL-7803")
    before = {k: copy.deepcopy(v) for k, v in store.data.items() if not k.startswith("fn_")}
    r = settle(client, "WDL-7803")
    s = r["settlement"]
    assert (s["refund_approved"], s["fee_owed"]) == (0.0, 0.0)
    assert "-0.0" not in json.dumps([r, get(client, "/withdrawals/WDL-7803/review"), store.data["fn_withdrawals"]])
    assert s["awards_returned"] == [{"award": "International merit scholarship", "amount": 2000.0, "term": "spring term"}]
    assert "STU-24026 is a sponsored student, so the withdrawal is reportable under SPD-1." in r["message"]
    assert "no event for it; for this student they hold SPE-7051, a change of module." in r["message"]
    assert {k: v for k, v in store.data.items() if not k.startswith("fn_")} == before
    last = get(client, "/withdrawals/WDL-7803/review")["added_by_the_university"]["measures"][2]["sentence"]
    assert last.endswith("The return was recorded by STF-408 Cyrus Banfield on 30 Nov 2026.")


def test_an_event_the_records_hold_is_named(client, store):
    store.data["rc_sponsor_events"]["SPE-7051"].update(kind="interruption of studies")
    save_check(client, "WDL-7803")
    assert "SPE-7051, an interruption of studies." in settle(client, "WDL-7803")["message"]
    client.post("/admin/reset", headers=H)
    store.data["rc_sponsor_events"]["SPE-7051"]["kind"] = "withdrawal"
    save_check(client, "WDL-7803")
    assert "The student records hold it as SPE-7051, not yet reported." in settle(client, "WDL-7803")["message"]


def test_wdl_7804_has_no_day_of_withdrawal(client):
    save_check(client, "WDL-7804")
    for by in (OFFICER, MANAGER):
        not_settled(client, "WDL-7804", "no last day of attendance", by=by)


@pytest.mark.parametrize("paid, allowed", [(1812.5 + 1000.0, True), (1812.5 + 1000.01, False)])
def test_a_refund_of_exactly_the_limit_is_the_officers(client, store, paid, allowed):
    store.data["fn_withdrawals"]["WDL-7805"]["payments_posted"][0]["amount"] = paid
    save_check(client, "WDL-7805")
    if allowed:
        assert settle(client, "WDL-7805")["settlement"]["refund_approved"] == 1000.0
    else:
        not_settled(client, "WDL-7805", "USD 1,000.01 is over the USD 1,000.00")


def test_a_check_that_is_wrong_or_stale_settles_nothing(client, store):
    not_settled(client, "WDL-7805", "No withdrawal fee liability check is saved on WDL-7805")
    save_check(client, "WDL-7805", alter(1, mark="fee owed"))
    not_settled(client, "WDL-7805", "Version 1 marks WFR-2 fee owed; the records show refund due.")
    save_check(client, "WDL-7805", lambda rows: rows[1].update(
        what_the_records_show=rows[1]["what_the_records_show"].replace("187.50", "1,187.50")))
    not_settled(client, "WDL-7805", "Version 2 does not give the system's sentence for WFR-2", version=2)
    save_check(client, "WDL-7805")
    store.data["fn_withdrawals"]["WDL-7805"]["payments_posted"][0]["amount"] = 2100.0
    not_settled(client, "WDL-7805", "USD 287.50", version=3)
    not_settled(client, "WDL-7805", "No version 9", version=9)


# ------------------------------------------------------------------ every change
@pytest.fixture()
def ready(client):
    save_reply(client, "FEQ-6401", ("FET-1",))
    save_check(client, "WDL-7805")
    return client


@pytest.mark.parametrize("operation", CALLS)
def test_the_person_is_held_and_has_the_role(ready, operation):
    path, body, field = CALLS[operation]
    path = path[len("/finance"):]
    for blank in BLANKS:
        refused(ready, path, {**body, field: blank}, 422, f"{field} is blank", "Nothing was")
    refused(ready, path, {**body, field: "STF-499"}, 404, "STF-499", "Nothing was")
    refused(ready, path, {**body, field: "Cyrus Banfield"}, 404, "Nothing was")
    refused(ready, path, {**body, field: OTHER}, 409, "student attendance officer", "Nothing was")
    done(ready, path, body)


@pytest.mark.parametrize("operation", CALLS)
def test_a_blank_text_an_odd_body_and_an_unknown_id_are_refused(ready, operation):
    path, body, field = CALLS[operation]
    path = path[len("/finance"):]
    for name, value in body.items():
        if name != field and isinstance(value, str):
            for blank in BLANKS:
                refused(ready, path, {**body, name: blank}, 422, f"{name} is blank", "Nothing was")
        refused(ready, path, {k: v for k, v in body.items() if k != name}, 422, name)
        for odd in (None, [], {}, ["x"]):
            refused(ready, path, {**body, name: odd}, 422)
    for odd in ([body], "text", 7, None):
        refused(ready, path, odd, 422)
    refused(ready, path, {**body, "amount": 1}, 422, "amount")
    if "draft_version" in body:
        for odd in (0, -1, 1.5, "first"):
            refused(ready, path, {**body, "draft_version": odd}, 422)
        refused(ready, path, {**body, "draft_version": 10**30}, 409, "No version")
    for unknown in ("XXX-9999", "%20", "caf\u00e9"):
        parts = path.split("/")
        parts[-2] = unknown
        assert ready.post("/finance" + "/".join(parts), headers=H, json=body).status_code in (404, 422)


@pytest.mark.parametrize("operation", CALLS)
def test_a_reset_of_finance_puts_back_the_change(client, store, operation):
    start = copy.deepcopy(store.data)
    save_reply(client, "FEQ-6401", ("FET-1",))
    save_check(client, "WDL-7805")
    path, body, _ = CALLS[operation]
    done(client, path[len("/finance"):], body)
    client.post("/admin/reset/finance", headers=H)
    assert store.data == start
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_the_reads_change_nothing_and_the_person_and_the_limit_come_from_the_rules(client, store):
    before = copy.deepcopy(store.data)
    for path in ("/fees/accounts/FEE-5703/entries", "/enquiries/FEQ-6403/review", "/withdrawals/WDL-7805/review"):
        assert get(client, path) == get(client, path)
    assert store.data == before
    store.data["fn_decision_rules"]["FDR-5"]["limits"]["student finance officer"] = 100.0
    store.data["fn_decision_rules"]["FDR-1"]["roles"]["post_bank_payment"] = ["student finance manager"]
    save_check(client, "WDL-7805")
    not_settled(client, "WDL-7805", "over the USD 100.00")
    refused(client, "/fees/accounts/FEE-5703/payments", {"bank_reference": "BNK-90032", "posted_by": OFFICER}, 409,
            "student finance manager posts")


# ------------------------------------------------------------------ the arrival
def test_a_bank_payment_arrives_any_number_of_times_and_can_be_posted(client):
    seen = []
    for n in range(24):
        r = client.post("/admin/simulate/bank-payment-received", headers=H).json()
        account, amount = (("FEE-5701", 500.0), ("FEE-5705", 250.0))[n % 2]
        seen.append(r["item_id"])
        assert r["system"] == "finance" and account in r["message"] and r["item_id"] in r["message"]
        w = get(client, f"/fees/accounts/{account}/review")["added_by_the_university"]
        assert w["standing_by_item"]["FE-4"] == "differs" and w["measures"][3]["source"] == r["item_id"]
        assert post(client, account, r["item_id"])["entry"]["amount"] == amount
        ledger_agrees(client)
    assert seen[:2] == ["BNK-90101", "BNK-90102"] and len(set(seen)) == 24


# ------------------------------------------------------------------ on every date
@pytest.mark.parametrize("today", DATES)
def test_the_planted_cases_hold_on_any_date(today):
    with TestClient(create_app(make_env(UNI_TODAY=today))) as client:
        ledger_agrees(client)
        save_reply(client, "FEQ-6402", ("FET-2",))
        not_sent(client, "FEQ-6402", 1, "records disagree")
        assert credit(client)["balance_shown"] == 3125.0
        not_sent(client, "FEQ-6402", 1, "the records show explained")
        send(client, "FEQ-6402", save_reply(client, "FEQ-6402", ("FET-2",)))
        save_reply(client, "FEQ-6403", ("FET-3",))
        not_sent(client, "FEQ-6403", 1, "records disagree")
        entry = post(client, "FEE-5703", "BNK-90032")
        assert entry["balance_shown"] == 5250.0
        send(client, "FEQ-6403", save_reply(client, "FEQ-6403", ("FET-3",)))
        assert reverse(client, entry["entry"]["id"])["balance_shown"] == 7250.0
        refused(client, "/fees/accounts/FEE-5701/payments", {"bank_reference": "BNK-90032", "posted_by": OFFICER}, 409, "FEE-5703")
        send(client, "FEQ-6401", save_reply(client, "FEQ-6401", ("FET-1", "FET-3")))
        send(client, "FEQ-6404", save_reply(client, "FEQ-6404", ("FET-4",)))
        not_sent(client, "FEQ-6405", save_reply(client, "FEQ-6405", ("FET-4",)), "cannot tell")
        send(client, "FEQ-6406", save_reply(client, "FEQ-6406", (), True), officer_answer="Please come and see us.")
        for ident in ("WDL-7801", "WDL-7802", "WDL-7803", "WDL-7804", "WDL-7805"):
            save_check(client, ident)
        not_settled(client, "WDL-7801", "USD 4,625.00 is over")
        assert settle(client, "WDL-7801", by=MANAGER)["settlement"]["refund_approved"] == 4625.0
        assert settle(client, "WDL-7802")["settlement"]["fee_owed"] == 1312.5
        r = settle(client, "WDL-7803")
        assert (r["settlement"]["refund_approved"], r["settlement"]["fee_owed"]) == (0.0, 0.0) and "SPD-1" in r["message"]
        assert r["settlement"]["awards_returned"][0]["amount"] == 2000.0
        not_settled(client, "WDL-7804", "no last day of attendance", by=MANAGER)
        assert settle(client, "WDL-7805")["settlement"]["refund_approved"] == 187.5
        ledger_agrees(client)

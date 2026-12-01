"""Support, the contacts desk (customer-service/spec/01-contacts.md): Email Triage, Ticket Triage, Customer Context and Call
Summary. Every right answer of SCENARIOS.md is proved here: each row's standing in order, the proposal, and the figures the
rules turn on."""
import pytest

from conftest import H

EXPECTED = {
    # email
    '/emails/EML-4201/triage': ('for the triage lead: place as proposed', [('Sender', 'met'), ('Ticket reference', 'nothing found'), ('Team', 'placed'), ('Priority', 'placed'), ('Attachments', 'met'), ('Card number', 'nothing found')]),
    '/emails/EML-4202/triage': ('for the triage lead: add to the ticket named', [('Sender', 'met'), ('Ticket reference', 'found'), ('Team', 'placed'), ('Priority', 'placed'), ('Attachments', 'does not apply'), ('Card number', 'nothing found')]),
    '/emails/EML-4203/triage': ('for the triage lead, a control point first', [('Sender', 'found'), ('Ticket reference', 'nothing found'), ('Team', 'placed'), ('Priority', 'placed'), ('Attachments', 'control point'), ('Card number', 'control point')]),
    '/emails/EML-4204/triage': ('for the triage lead, the records disagree', [('Sender', 'met'), ('Ticket reference', 'disagree'), ('Team', 'placed'), ('Priority', 'placed'), ('Attachments', 'does not apply'), ('Card number', 'nothing found')]),
    '/emails/EML-4205/triage': ('for the triage lead: the email cannot be placed', [('Sender', 'met'), ('Ticket reference', 'nothing found'), ('Team', 'not placed'), ('Priority', 'placed'), ('Attachments', 'does not apply'), ('Card number', 'nothing found')]),
    '/emails/EML-4206/triage': ('for the triage lead, the rules do not cover it', [('Sender', 'rules silent'), ('Ticket reference', 'nothing found'), ('Team', 'placed'), ('Priority', 'placed'), ('Attachments', 'does not apply'), ('Card number', 'nothing found')]),
    '/emails/EML-4207/triage': ('no ticket: an automatic reply', [('Sender', 'met'), ('Automatic reply', 'found'), ('Ticket reference', 'nothing found'), ('Team', 'placed'), ('Priority', 'placed'), ('Attachments', 'does not apply'), ('Card number', 'nothing found')]),
    # ticket
    '/tickets/TKT-4101/triage': ('for the triage lead: assign as proposed', [('Category', 'met'), ('Priority', 'proposed'), ('Owner', 'proposed'), ('Information', 'met'), ('Order', 'met'), ('Duplicate', 'nothing found'), ('Reporter', 'met'), ('First response due', 'due')]),
    '/tickets/TKT-4102/triage': ('back to the adviser for missing information', [('Category', 'met'), ('Priority', 'proposed'), ('Owner', 'proposed'), ('Information', 'missing'), ('Order', 'met'), ('Duplicate', 'nothing found'), ('Reporter', 'met'), ('First response due', 'due')]),
    '/tickets/TKT-4103/triage': ('for the triage lead, a control point first', [('Category', 'met'), ('Priority', 'proposed'), ('Owner', 'proposed'), ('Information', 'met'), ('Order', 'control point'), ('Duplicate', 'nothing found'), ('Reporter', 'met'), ('First response due', 'due')]),
    '/tickets/TKT-4104/triage': ('for the triage lead, the records disagree', [('Category', 'disagree'), ('Priority', 'proposed'), ('Owner', 'proposed'), ('Information', 'met'), ('Order', 'met'), ('Duplicate', 'nothing found'), ('Reporter', 'met'), ('First response due', 'due')]),
    '/tickets/TKT-4105/triage': ('for the triage lead, the rules do not cover it', [('Category', 'met'), ('Priority', 'proposed'), ('Owner', 'proposed'), ('Information', 'missing'), ('Order', 'does not apply'), ('Duplicate', 'nothing found'), ('Reporter', 'rules silent'), ('First response due', 'due')]),
    '/tickets/TKT-4106/triage': ('for the triage lead: a possible duplicate first', [('Category', 'met'), ('Priority', 'proposed'), ('Owner', 'proposed'), ('Information', 'met'), ('Order', 'met'), ('Duplicate', 'found'), ('Reporter', 'met'), ('First response due', 'due')]),
    # context
    '/customers/CUS-607/context?contact=CNT-2631': ('for the adviser: context ready', [('Contacts, 90 days', 'listed'), ('TKT-4141', 'within'), ('TKT-4142', 'within'), ('ORD-4541', 'on time'), ('ORD-4542', 'late'), ('Promised update, TKT-4141', 'due'), ('Complaint', 'nothing found'), ('Contact on the line', 'met'), ('Preferred contact', 'met')]),
    '/customers/CUS-610/context': ('for the adviser: overdue promises and passed targets first', [('Contacts, 90 days', 'listed'), ('TKT-4143', 'passed'), ('TKT-4144', 'passed'), ('ORD-4543', 'late'), ('Promised update, TKT-4144', 'overdue'), ('Complaint', 'nothing found'), ('Preferred contact', 'met')]),
    '/customers/CUS-612/context?contact=CNT-2641': ('for the adviser, a control point first', [('Contacts, 90 days', 'listed'), ('TKT-4145', 'within'), ('ORD-4545', 'on time'), ('Complaint', 'nothing found'), ('Contact on the line', 'control point'), ('Preferred contact', 'met')]),
    '/customers/CUS-614/context': ('for the adviser, the records disagree', [('Contacts, 90 days', 'listed'), ('TKT-4146', 'within'), ('ORD-4546', 'on time'), ('Complaint', 'nothing found'), ('Preferred contact', 'disagree')]),
    '/customers/CUS-619/context?contact=CNT-2650': ('for the adviser, the rules do not cover it', [('Contacts, 90 days', 'listed'), ('TKT-4147', 'within'), ('ORD-4547', 'on time'), ('Complaint', 'nothing found'), ('Contact on the line', 'rules silent'), ('Preferred contact', 'met')]),
    # call
    '/calls/CALL-4301/summary': ('for the adviser: note ready to check', [('Call', 'listed'), ('Identity', 'met'), ('ORD-4512', 'met'), ('TKT-4118', 'met'), ('Commitment, line 5', 'met'), ('Money or goods', 'nothing found')]),
    '/calls/CALL-4302/summary': ('for the adviser: a follow-up to record first', [('Call', 'listed'), ('Identity', 'met'), ('ORD-4515', 'met'), ('TKT-4119', 'met'), ('Commitment, line 4', 'not met'), ('Money or goods', 'nothing found')]),
    '/calls/CALL-4303/summary': ('for the adviser, a control point first', [('Call', 'listed'), ('Identity', 'not met'), ('ORD-4520', 'met'), ('TKT-4120', 'met'), ('Commitment, line 5', 'not met'), ('Money or goods', 'control point')]),
    '/calls/CALL-4304/summary': ('for the adviser, the records disagree', [('Call', 'listed'), ('Identity', 'met'), ('ORD-4527', 'met'), ('TKT-4126', 'met'), ('Order on the ticket', 'disagree'), ('Commitments', 'does not apply'), ('Money or goods', 'nothing found')]),
    '/calls/CALL-4305/summary': ('for the adviser, the rules do not cover it', [('Call', 'listed'), ('Identity', 'met'), ('Commitments', 'does not apply'), ('Money or goods', 'nothing found'), ('Recording gap', 'found'), ('Third party', 'rules silent')]),
}


def get(client, path, status=200):
    r = client.get(f"/support{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def sentences(client, path) -> dict:
    return {m["item"]: m["sentence"] for m in get(client, path)["added_by_the_company"]["rule_measures"]}


@pytest.mark.parametrize("path", list(EXPECTED))
def test_every_case_gives_its_rows_and_proposal(client, path):
    proposal, rows = EXPECTED[path]
    out = get(client, path)["added_by_the_company"]
    assert [(m["item"], m["standing"]) for m in out["rule_measures"]] == rows
    assert out["proposal_the_rules_give"] == proposal


@pytest.mark.parametrize("path", ["/emails/EML-4299/triage", "/tickets/TKT-4199/triage", "/customers/CUS-699/context",
                                  "/calls/CALL-4399/summary"])
def test_an_id_not_held_is_404_with_the_id_written_out(client, path):
    ident = path.split("/")[2]
    assert ident in get(client, path, 404)["detail"]


# ---------------------------------------------------------------- Email Triage
def test_the_ticket_closed_exactly_14_days_before_is_joined_and_proposed_for_reopening(client):
    s = sentences(client, "/emails/EML-4202/triage")
    assert "closed on 16 Nov 2026, 14 days before the email, within 14 days" in s["Ticket reference"]
    assert "proposed for reopening" in s["Ticket reference"] and s["Priority"] == "urgent (leaking)."


def test_a_card_number_is_masked_in_every_read_and_named_as_a_control_point(client):
    read = get(client, "/emails/EML-4203/triage")
    assert "5500" not in read["body"] and "[card number ending 0004]" in read["body"]
    s = sentences(client, "/emails/EML-4203/triage")
    assert "statement.zip held unopened" in s["Attachments"] and "ending 0004" in s["Card number"]
    listed = get(client, "/emails?words=statement")
    assert "EML-4203" in [x["id"] for x in listed["items"]] and "5500 0000" not in str(listed)


def test_words_of_two_teams_cannot_be_placed_and_a_key_account_is_raised(client):
    s = sentences(client, "/emails/EML-4205/triage")
    assert "Returns and refunds (refund)" in s["Team"] and "Installation and maintenance" in s["Team"]
    assert "raised to high for a key account" in s["Priority"]


def test_a_vendor_domain_and_an_automatic_reply(client):
    assert "VEN-513 Yarrow Lubricants" in sentences(client, "/emails/EML-4206/triage")["Sender"]
    assert get(client, "/emails/EML-4207/triage")["added_by_the_company"]["rule_measures"][1]["item"] == "Automatic reply"


# ---------------------------------------------------------------- Ticket Triage
def test_the_owner_is_the_lower_id_of_two_advisers_with_the_same_open_load(client):
    s = sentences(client, "/tickets/TKT-4101/triage")
    assert "EMP-3384 6 tickets; EMP-3385 6 tickets; the tie goes to the lower id" in s["Owner"]
    assert "EMP-3384 Bryony Lisle" in s["Owner"] and s["First response due"].startswith("1 Dec 2026 at 08:30")
    assert "No other open ticket" in s["Duplicate"]  # TKT-4116 on the same order is resolved


def test_the_ticket_cases(client):
    assert "missing: a photo" in sentences(client, "/tickets/TKT-4102/triage")["Information"]
    assert "ORD-4508 is held for another customer" in sentences(client, "/tickets/TKT-4103/triage")["Order"]
    assert "by the words, damaged or faulty goods (cracked and leaking)" in sentences(client, "/tickets/TKT-4104/triage")["Category"]
    s = sentences(client, "/tickets/TKT-4105/triage")
    assert "a tenant" in s["Reporter"] and s["First response due"].startswith("30 Nov 2026 at 10:50")
    s = sentences(client, "/tickets/TKT-4106/triage")
    assert "TKT-4117" in s["Duplicate"] and "3 days before" in s["Duplicate"] and s["First response due"].startswith("3 Dec 2026 at 07:45")


def test_the_ticket_read_and_search(client):
    assert get(client, "/tickets/TKT-4118")["promised_updates"][0]["from_call"] == "CALL-4301"
    assert {x["id"] for x in get(client, "/tickets?customer=CUS-610")["items"]} == {"TKT-4143", "TKT-4144"}
    assert get(client, "/tickets?words=zeppelin")["items"] == []
    assert get(client, "/orders/ORD-4512")["delivery_note"]["lines"][0]["quantity"] == 10
    assert "ORD-4599" in get(client, "/orders/ORD-4599", 404)["detail"]


# ---------------------------------------------------------------- Customer Context
def test_a_promised_update_due_today_is_due_not_overdue(client):
    s = sentences(client, "/customers/CUS-607/context?contact=CNT-2631")
    assert s["Contacts, 90 days"] == "3 contacts: emails 1; calls 1; chats 0; web forms 1."
    assert "due 30 Nov 2026 at 16:00, due today, not passed" in s["Promised update, TKT-4141"]
    assert "late by 3 days" in s["ORD-4542"] and "resolution due 3 Dec 2026 at 10:00, within" in s["TKT-4141"]


def test_the_context_cases(client):
    s = sentences(client, "/customers/CUS-610/context")
    assert "first response not recorded, due 26 Nov 2026 at 09:30, passed" in s["TKT-4143"]
    assert "due 28 Nov 2026 at 12:00, overdue" in s["Promised update, TKT-4144"]
    assert "not an authorised contact" in sentences(client, "/customers/CUS-612/context?contact=CNT-2641")["Contact on the line"]
    assert "by the message on TKT-4146 of 25 Nov 2026, CNT-2646" in sentences(client, "/customers/CUS-614/context")["Preferred contact"]
    assert "CUS-619 and CUS-644" in sentences(client, "/customers/CUS-619/context?contact=CNT-2650")["Contact on the line"]


def test_a_context_is_saved_as_a_draft_and_shares_nothing(client):
    body = {"rows": [{"record": "Contacts, 90 days", "what_the_records_show": "3 contacts", "mark": "listed"}],
            "proposal": "Proposal: for the adviser: context ready.", "contact_id": "CNT-2631"}
    out = client.post("/support/customers/CUS-607/contexts", headers=H, json=body).json()
    assert out["applied"] and out["id"] == "CTX-CUS-607"
    assert get(client, "/customers/CUS-607/context")["drafts_on_file"] == {"customer contexts": 1}
    assert get(client, "/customers/CUS-607/contexts")["count"] == 1


# ---------------------------------------------------------------- Call Summary
def test_the_call_cases(client):
    s = sentences(client, "/calls/CALL-4301/summary")
    assert s["Call"].startswith("6 minutes 20 seconds") and "a follow-up recorded on TKT-4118 from CALL-4301" in s["Commitment, line 5"]
    assert "no follow-up recorded from CALL-4302" in sentences(client, "/calls/CALL-4302/summary")["Commitment, line 4"]
    s = sentences(client, "/calls/CALL-4303/summary")
    assert "Checked at 1:15, after the first account detail at 0:40" in s["Identity"]
    assert "no refund request or credit record on ORD-4520" in s["Money or goods"]
    assert "By TKT-4126, ORD-4526; by the transcript, ORD-4527" in sentences(client, "/calls/CALL-4304/summary")["Order on the ticket"]
    s = sentences(client, "/calls/CALL-4305/summary")
    assert "1 minute 10 seconds" in s["Recording gap"] and "third party" in s["Third party"]


def test_a_call_note_is_saved_with_its_note_and_a_chat_is_not_a_call(client):
    body = {"rows": [{"check": "Call", "what_the_records_show": "6 minutes 20 seconds", "mark": "listed"}],
            "proposal": "for the adviser: note ready to check", "note": "Two boxes short; sent on the next delivery."}
    v = client.post("/support/calls/CALL-4301/summaries", headers=H, json=body).json()["draft"]
    assert v["version"] == 1 and v["note"].startswith("Two boxes")
    assert "drafts_call_summary" not in get(client, "/calls/CALL-4301/summary")
    assert "CHT-4401 is a chat" in get(client, "/calls/CHT-4401/summary", 404)["detail"]
    bad = client.post("/support/calls/CALL-4301/summaries", headers=H, json={**body, "proposal": "send it"})
    assert bad.status_code == 422


# ---------------------------------------------------------------- arrivals
def test_the_arrivals_change_no_case_and_no_open_load(client):
    before = sentences(client, "/tickets/TKT-4101/triage")["Owner"]
    ids = [client.post(f"/admin/simulate/{k}", headers=H).json()["item_id"]
           for k in ("email-received", "email-received", "ticket-opened", "ticket-opened", "call-ended")]
    assert ids == ["EML-4270", "EML-4271", "TKT-4170", "TKT-4171", "CALL-4370"]
    assert get(client, "/emails/EML-4270/triage")["added_by_the_company"]["proposal_the_rules_give"] == "for the triage lead: place as proposed"
    assert get(client, "/emails/EML-4271/triage")["added_by_the_company"]["proposal_the_rules_give"] == "for the triage lead: the email cannot be placed"
    assert get(client, "/tickets/TKT-4170/triage")["added_by_the_company"]["proposal_the_rules_give"] == "for the triage lead: assign as proposed"
    assert get(client, "/tickets/TKT-4171/triage")["added_by_the_company"]["proposal_the_rules_give"] == "back to the adviser for missing information"
    assert get(client, "/calls/CALL-4370/summary")["added_by_the_company"]["proposal_the_rules_give"] == "for the adviser: note ready to check"
    assert sentences(client, "/tickets/TKT-4101/triage")["Owner"] == before
    for path in ("/customers/CUS-607/context?contact=CNT-2631", "/customers/CUS-610/context"):
        proposal, rows = EXPECTED[path]
        assert [(m["item"], m["standing"]) for m in get(client, path)["added_by_the_company"]["rule_measures"]] == rows

"""Support, the resolutions desk (customer-service/spec/02-resolutions.md): Reply Drafting, Escalation Preparation, Complaint
Response Drafting with its one change, and Refund Eligibility Check. Every right answer of SCENARIOS.md is proved here."""
import pytest

from conftest import H

EXPECTED = {
    # reply
    '/tickets/TKT-4121/reply-context': ('for the adviser: reply ready to check and send', [('Reply due', 'within'), ('Writer', 'met'), ('Order ORD-4521', 'found'), ('Delivery records', 'met'), ('KB-6', 'current'), ('Refund or credit', 'nothing found')]),
    '/tickets/TKT-4122/reply-context': ('for the adviser: a decision is needed before the reply', [('Reply due', 'within'), ('Writer', 'met'), ('Order ORD-4511', 'met'), ('Delivery records', 'met'), ('KB-12', 'current'), ('KB-27', 'not current'), ('RFD-4611', 'pending')]),
    '/tickets/TKT-4123/reply-context': ('for the adviser, a control point first', [('Reply due', 'within'), ('Writer', 'control point'), ('Order', 'does not apply'), ('KB-18', 'current'), ('Refund or credit', 'nothing found')]),
    '/tickets/TKT-4124/reply-context': ('for the adviser, the records disagree', [('Reply due', 'within'), ('Writer', 'met'), ('Order ORD-4524', 'met'), ('Delivery records', 'disagree'), ('KB-7', 'current'), ('Refund or credit', 'nothing found')]),
    '/tickets/TKT-4125/reply-context': ('for the adviser, the rules do not cover it', [('Reply due', 'within'), ('Writer', 'met'), ('Order ORD-4525', 'met'), ('Delivery records', 'met'), ('KB-5', 'current'), ('Refund or credit', 'nothing found'), ('Open promise', 'open'), ('What is asked', 'rules silent')]),
    # escalation
    '/escalations?ticket=TKT-4151': ('for the customer service lead: escalate', [('Age', 'escalate'), ('Repeat contact', 'nothing found'), ('Targets', 'escalate'), ('Promised update', 'nothing found'), ('Complaint', 'nothing found'), ('Words', 'nothing found'), ('Reopened', 'nothing found')]),
    '/escalations?ticket=TKT-4152': ('nothing to escalate', [('Age', 'nothing found'), ('Repeat contact', 'nothing found'), ('Targets', 'nothing found'), ('Promised update', 'nothing found'), ('Complaint', 'nothing found'), ('Words', 'nothing found'), ('Reopened', 'nothing found')]),
    '/escalations?ticket=TKT-4153': ('for the customer service lead: escalate', [('Age', 'nothing found'), ('Repeat contact', 'escalate'), ('Targets', 'escalate'), ('Promised update', 'nothing found'), ('Complaint', 'escalate'), ('Words', 'escalate'), ('Reopened', 'nothing found')]),
    '/escalations?ticket=TKT-4154': ('for the customer service lead, the records disagree', [('Age', 'nothing found'), ('Repeat contact', 'nothing found'), ('Targets', 'nothing found'), ('Promised update', 'disagree'), ('Complaint', 'nothing found'), ('Words', 'nothing found'), ('Reopened', 'nothing found')]),
    '/escalations?ticket=TKT-4155': ('for the customer service lead, the rules do not cover it', [('Age', 'rules silent'), ('Repeat contact', 'nothing found'), ('Targets', 'nothing found'), ('Promised update', 'nothing found'), ('Complaint', 'nothing found'), ('Words', 'nothing found'), ('Reopened', 'nothing found')]),
    '/escalations?ticket=TKT-4156': ('for the customer service lead, a control point first', [('Age', 'nothing found'), ('Repeat contact', 'nothing found'), ('Targets', 'nothing found'), ('Promised update', 'nothing found'), ('Complaint', 'nothing found'), ('Words', 'nothing found'), ('Reopened', 'nothing found'), ('Priority', 'control point')]),
    '/escalations': ('for the customer service lead, the rules do not cover it', [('Open tickets checked', 'listed'), ('TKT-4125, Stavely Rail Depots', 'escalate'), ('TKT-4143, Kilnmoor Water Company', 'escalate'), ('TKT-4144, Kilnmoor Water Company', 'escalate'), ('TKT-4151, Pickering Vale Contractors', 'escalate'), ('TKT-4153, Easterby Housing Trust', 'escalate'), ('TKT-4154, Quenby Industrial Estates', 'disagree'), ('TKT-4155, Hartlegate Fabrications', 'rules silent'), ('TKT-4156, Marrowby Heating Installers', 'control point'), ('TKT-4157, Kestle Valley Farms', 'escalate'), ('TKT-4162, Corrin Building Supplies', 'escalate')]),
    # complaint
    '/complaints/CMP-4701/response': ('for the complaints handler: response ready to approve', [('Acknowledgement', 'met'), ('Final response due', 'met'), ('Timeline', 'listed'), ('Remedy', 'within'), ('Goodwill in 365 days', 'within'), ('Handler', 'met'), ('Referral', 'met')]),
    '/complaints/CMP-4702/response': ('for the complaints handler: overdue, response ready to approve', [('Acknowledgement', 'not met'), ('Final response due', 'not met'), ('Timeline', 'listed'), ('Remedy', 'does not apply'), ('Handler', 'met'), ('Referral', 'met')]),
    '/complaints/CMP-4703/response': ("for the customer service lead: the remedy is above the handler's limit", [('Acknowledgement', 'met'), ('Final response due', 'met'), ('Timeline', 'listed'), ('Remedy', 'above the limit'), ('Goodwill in 365 days', 'within'), ('Handler', 'met'), ('Referral', 'met')]),
    '/complaints/CMP-4704/response': ('for the complaints handler, a control point first', [('Acknowledgement', 'met'), ('Final response due', 'met'), ('Timeline', 'listed'), ('Remedy', 'does not apply'), ('Handler', 'control point'), ('Referral', 'met')]),
    '/complaints/CMP-4705/response': ('for the complaints handler, the records disagree', [('Acknowledgement', 'disagree'), ('Final response due', 'met'), ('Timeline', 'listed'), ('Remedy', 'does not apply'), ('Handler', 'met'), ('Referral', 'met')]),
    '/complaints/CMP-4706/response': ('for the complaints handler, the rules do not cover it', [('Acknowledgement', 'met'), ('Final response due', 'met'), ('Timeline', 'listed'), ('Remedy', 'does not apply'), ('Handler', 'met'), ('About', 'rules silent'), ('Referral', 'met')]),
    # refund
    '/refunds/RFD-4601/eligibility': ('for the refunds officer: eligible as asked', [('Order and payment', 'met'), ('Window', 'met'), ('Made to order', 'met'), ('Quantity', 'met'), ('Amount', 'met'), ('Account', 'met'), ('Who decides', 'within')]),
    '/refunds/RFD-4602/eligibility': ('not eligible as asked: back to the adviser', [('Order and payment', 'met'), ('Window', 'met'), ('Made to order', 'not met'), ('Quantity', 'met'), ('Amount', 'met'), ('Account', 'met'), ('Who decides', 'within')]),
    '/refunds/RFD-4603/eligibility': ("for the customer service lead: above the officer's limit", [('Order and payment', 'met'), ('Window or warranty', 'does not apply'), ('Made to order', 'does not apply'), ('Quantity', 'met'), ('Amount', 'met'), ('Account', 'met'), ('Who decides', 'above the limit')]),
    '/refunds/RFD-4604/eligibility': ('for the refunds officer, a control point first', [('Order and payment', 'met'), ('Warranty', 'met'), ('Made to order', 'does not apply'), ('Quantity', 'met'), ('Amount', 'met'), ('Account', 'control point'), ('Who decides', 'within')]),
    '/refunds/RFD-4605/eligibility': ('for the refunds officer, the records disagree', [('Order and payment', 'met'), ('Window', 'disagree'), ('Made to order', 'met'), ('Quantity', 'met'), ('Amount', 'met'), ('Account', 'met'), ('Who decides', 'within')]),
    '/refunds/RFD-4606/eligibility': ('for the refunds officer, the rules do not cover it', [('Order and payment', 'met'), ('Warranty', 'met'), ('Made to order', 'does not apply'), ('Quantity', 'met'), ('Amount', 'rules silent'), ('Account', 'met'), ('Who decides', 'within')]),
    '/refunds/RFD-4607/eligibility': ('not eligible as asked: back to the adviser', [('Order and payment', 'met'), ('Warranty', 'not met'), ('Made to order', 'does not apply'), ('Quantity', 'met'), ('Amount', 'met'), ('Account', 'met'), ('Who decides', 'within')]),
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


@pytest.mark.parametrize("path", ["/tickets/TKT-4199/reply-context", "/escalations?ticket=TKT-4199",
                                  "/complaints/CMP-4799/response", "/refunds/RFD-4699/eligibility"])
def test_an_id_not_held_is_404_with_the_id_written_out(client, path):
    ident = path.replace("=", "/").split("/")[2]
    assert ident in get(client, path, 404)["detail"]


# ---------------------------------------------------------------- Reply Drafting
def test_the_reply_cases(client):
    s = sentences(client, "/tickets/TKT-4121/reply-context")
    assert "last reviewed 30 Nov 2025, 365 days before; may be cited" in s["KB-6"]
    assert "short by 10" in s["Order ORD-4521"] and "the balance promised 2 Dec 2026" in s["Order ORD-4521"]
    assert s["Reply due"].endswith("due 1 Dec 2026 at 07:55.")
    s = sentences(client, "/tickets/TKT-4122/reply-context")
    assert "400 days before, more than 365; not cited" in s["KB-27"] and "gives no amount" in s["RFD-4611"]
    assert s["Reply due"].endswith("due 30 Nov 2026 at 16:20, due today.")
    assert "CNT-2619 Pieter Brandt is not an authorised contact" in sentences(client, "/tickets/TKT-4123/reply-context")["Writer"]
    assert "by DN-66524, 60 delivered; by the proof of delivery signed 26 Nov 2026, 54 received" in \
        sentences(client, "/tickets/TKT-4124/reply-context")["Delivery records"]
    s = sentences(client, "/tickets/TKT-4125/reply-context")
    assert "compensation and lost business" in s["What is asked"] and "due 29 Nov 2026 at 12:00, not given" in s["Open promise"]


def test_a_reply_is_saved_with_its_text_and_sends_nothing(client):
    body = {"rows": [{"check": "Reply due", "what_the_records_show": "1 Dec 2026 at 07:55", "mark": "within"}],
            "proposal": "for the adviser: reply ready to check and send", "reply": "The 10 valves follow on 2 Dec 2026 (KB-6)."}
    out = client.post("/support/tickets/TKT-4121/replies", headers=H, json=body).json()
    assert out["draft"]["reply"].startswith("The 10 valves")
    tk = get(client, "/tickets/TKT-4121")
    assert tk["state"] == "waiting on us" and tk["drafts_on_file"] == {"reply": 1}


# ---------------------------------------------------------------- Escalation Preparation
def test_the_escalation_cases(client):
    s = sentences(client, "/escalations?ticket=TKT-4151")
    assert "11 days, more than 10" in s["Age"] and "resolution due 29 Nov 2026 at 10:00, passed" in s["Targets"]
    s = sentences(client, "/escalations?ticket=TKT-4152")
    assert "10 days, exactly 10, not more" in s["Age"] and s["Repeat contact"].startswith("2 messages or calls")
    assert "resolution due 30 Nov 2026 at 09:00, due today, not passed" in s["Targets"]
    s = sentences(client, "/escalations?ticket=TKT-4153")
    assert s["Repeat contact"].startswith("3 messages or calls") and "CMP-4703 open on a key account" in s["Complaint"]
    assert "the Trade Disputes Service" in s["Words"]
    assert "By TKT-4154, 27 Nov 2026 at 12:00, overdue; by CALL-4354, 1 Dec 2026, not due" in \
        sentences(client, "/escalations?ticket=TKT-4154")["Promised update"]
    assert "14 days counted in full; 5 days without the 9 days" in sentences(client, "/escalations?ticket=TKT-4155")["Age"]
    assert "Lowered from high to normal on 26 Nov 2026 at 08:00 by EMP-3385, the ticket's owner" in \
        sentences(client, "/escalations?ticket=TKT-4156")["Priority"]


DAY_LIST = ["Open tickets checked", "TKT-4125", "TKT-4143", "TKT-4144", "TKT-4151", "TKT-4153", "TKT-4154", "TKT-4155",
            "TKT-4156", "TKT-4157", "TKT-4162"]


def test_the_days_list_names_each_open_ticket_that_meets_a_rule(client):
    out = get(client, "/escalations")
    assert out["read"] == "30 Nov 2026" and out["id"] == "ESC-2026-11-30"
    assert [m["item"].split(",")[0] for m in out["added_by_the_company"]["rule_measures"]] == DAY_LIST
    for value in ("today", "-", "30 Nov 2026"):
        assert get(client, f"/escalations?ticket={value}")["id"] == "ESC-2026-11-30"
    assert client.get("/support/escalations?ticket=1 Dec 2026", headers=H).status_code == 422


def test_an_escalation_check_is_saved_apart_from_the_ticket(client):
    body = {"ticket": "TKT-4151", "rows": [{"ticket_or_check": "Age", "what_the_records_show": "11 days", "mark": "escalate"}],
            "proposal": "for the customer service lead: escalate"}
    assert client.post("/support/escalations/drafts", headers=H, json=body).json()["id"] == "ESC-TKT-4151"
    assert get(client, "/escalations/drafts?ticket=TKT-4151")["count"] == 1
    assert get(client, "/tickets/TKT-4151")["state"] == "open"


# ---------------------------------------------------------------- Complaint Response Drafting
def test_the_complaint_cases(client):
    s = sentences(client, "/complaints/CMP-4701/response")
    assert "1 day, within 3" in s["Acknowledgement"] and "15 Dec 2026, 21 days after receipt; 15 days left" in s["Final response due"]
    assert "exactly the handler's USD 250.00, within" in s["Remedy"] and "Point 1" not in s
    assert "CUS-609 was given no goodwill credit in the 365 days up to 30 Nov 2026" in s["Goodwill in 365 days"]
    s = sentences(client, "/complaints/CMP-4702/response")
    assert "5 days, more than 3" in s["Acknowledgement"] and "26 Nov 2026" in s["Final response due"] and "passed 4 days ago" in s["Final response due"]
    s = sentences(client, "/complaints/CMP-4703/response")
    assert "USD 400.00" in s["Remedy"] and "with this credit USD 400.00, against USD 1,500.00, within" in s["Goodwill in 365 days"]
    assert "is the handler named and the person the complaint is about" in sentences(client, "/complaints/CMP-4704/response")["Handler"]
    assert "By the ticket's history, 22 Nov 2026, 2 days, met; by the acknowledgement message on TKT-4165, 24 Nov 2026, 4 days, not met" \
        in sentences(client, "/complaints/CMP-4705/response")["Acknowledgement"]
    assert "VEN-519 Fenwick Freight" in sentences(client, "/complaints/CMP-4706/response")["About"]
    assert "Meridia Trade Disputes Service" in get(client, "/complaints/CMP-4701/response")["added_by_the_company"]["referral_wording"]


def test_a_complaint_comes_as_a_letter_and_the_register_lists_no_points(client):
    """The points raised are in the customer's letter only: no read of the complaint lists them."""
    from company_demo.seed_support_complaint_letters import POINTS
    for cid in POINTS:
        held = get(client, f"/complaints/{cid}")
        letter = held["letter"]
        assert held["letter_id"] == letter["id"] == "LTR-" + cid[4:] and letter["complaint_id"] == cid
        assert letter["received_at"] == held["received_at"] and len(letter["text"].split()) >= 80
        whole = get(client, f"/complaints/{cid}/response")
        assert whole["letter"]["text"] == letter["text"]
        for read in (held, whole):
            assert "points" not in read and "Point 1" not in str(read)
        for words, records, mark in POINTS[cid]["points"]:
            assert words in letter["text"], (cid, words)
        quote, amount = POINTS[cid]["remedy"]
        assert (quote is None) is (held["remedy"]["amount"] is None) and (quote is None or quote in letter["text"])
        assert held["remedy"]["amount"] == amount
    texts = " ".join(get(client, f"/complaints/{cid}")["letter"]["text"] for cid in POINTS)
    for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "yesterday", "tomorrow",
                "today", "last week", "next week"):
        assert day.lower() not in texts.lower(), day
    for word in ("legal action", "solicitor", "trade disputes service", chr(0x2014), chr(0x2013)):
        assert word not in texts.lower(), "a letter word that would change another agent's right answer, or a dash"


def test_the_complaint_ticket_holds_a_covering_note_and_not_the_points(client):
    for tid, lid in (("TKT-4161", "LTR-4701"), ("TKT-4162", "LTR-4702"), ("TKT-4166", "LTR-4706")):
        first = get(client, f"/tickets/{tid}")["messages"][0]
        assert first["letter_id"] == lid and "attached" in first["text"] and len(first["text"].split()) <= 6


def test_any_one_record_is_read_by_its_id_and_one_not_held_says_so(client):
    assert get(client, "/records/DN-66561")["record"]["note"] == "left outside the locked site gate; no one on site to sign"
    assert get(client, "/records/CALL-4361")["record"]["lines"][2]["text"] == "I'll call you back when the driver has a time."
    assert get(client, "/records/LTR-4703")["record"]["complaint_id"] == "CMP-4703"
    assert get(client, "/records/JOB-7731", 404)["detail"] == "JOB-7731 is not held by the support system. Nothing else was looked up."


def test_the_complainants_records_are_listed_raw_and_searched(client):
    calls = get(client, "/complaints/CMP-4701/records?kind=calls")
    assert [x["id"] for x in calls["calls"]] == ["CALL-4361"] and set(calls) >= {"calls", "sentence"} and "orders" not in calls
    every = get(client, "/complaints/CMP-4701/records")
    assert {"ORD-4561", "ORD-4508"} <= {x["id"] for x in every["orders"]}
    assert all(x["customer_id"] == "CUS-609" for k in ("orders", "tickets", "calls", "chats", "emails", "refund_requests")
               for x in every[k])
    assert [x["id"] for x in get(client, "/complaints/CMP-4705/records?kind=emails&words=leaking")["emails"]] == ["EML-4202"]
    assert get(client, "/complaints/CMP-4701/records?kind=jobs", 422)["detail"].endswith("Nothing was read.")


def test_the_dates_and_the_remedy_are_worked_out_by_the_system(client):
    d = get(client, "/complaints/CMP-4705/dates")
    assert d["acknowledgement_dates_differ"] is True and d["final_response_due_written_out"] == "11 Dec 2026"
    assert d["acknowledged_by_the_tickets_history"]["days_from_receipt"] == 2
    assert d["acknowledged_by_the_acknowledgement_message"]["within_3"] is False
    d = get(client, "/complaints/CMP-4702/dates")
    assert d["days_left"] == -4 and d["final_response_sentence"].endswith("passed 4 days ago.")
    r = get(client, "/complaints/CMP-4701/remedy")
    assert r["approver"] == "EMP-3382" and [m["standing"] for m in r["rule_measures"]] == ["within", "within"]
    r = get(client, "/complaints/CMP-4701/remedy?amount=250.01")
    assert r["approver"] == "EMP-3043" and r["rule_measures"][0]["standing"] == "above the limit"
    assert get(client, "/complaints/CMP-4702/remedy")["rule_measures"][0]["standing"] == "does not apply"
    p = get(client, "/complaint-procedure")
    assert [x["id"] for x in p["items"]] == [f"CM-{n}" for n in range(1, 10)] and p["referral_article"]["id"] == "KB-31"
    assert "within 6 months of the date of our final response" in p["referral_article"]["text"]


def test_a_draft_keeps_the_points_and_the_statements_of_a_model_led_run(client):
    body = {"rows": [{"check": "Acknowledgement", "what_the_records_show": "1 day", "mark": "met"}],
            "proposal": "for the complaints handler: response ready to approve", "response": "Final response.",
            "points": [{"number": 1, "finding": "The order was late."}], "statements": [{"number": 1, "verdict": "supported"}]}
    saved = client.post("/support/complaints/CMP-4701/responses", headers=H, json=body).json()
    assert saved["applied"] and saved["draft"]["points"][0]["finding"] == "The order was late."
    assert get(client, "/complaints/CMP-4701/responses")["items"][0]["statements"] == [{"number": 1, "verdict": "supported"}]


def save_response(client, cid, proposal, response="Dear customer, our final response follows."):
    body = {"rows": [{"check": "Acknowledgement", "what_the_records_show": "1 day", "mark": "met"}], "proposal": proposal,
            "response": response}
    return client.post(f"/support/complaints/{cid}/responses", headers=H, json=body)


def send(client, cid, who):
    return client.post(f"/support/complaints/{cid}/send", headers=H, json={"sent_by": who})


def test_the_one_change_records_the_response_after_approval_and_refuses_otherwise(client):
    r = send(client, "CMP-4701", "EMP-3382")
    assert r.status_code == 409 and r.json()["detail"] == "No complaint response is saved for CMP-4701. Nothing was sent."
    save_response(client, "CMP-4701", "for the complaints handler: response ready to approve", response="")
    assert "holds no response" in send(client, "CMP-4701", "EMP-3382").json()["detail"]
    save_response(client, "CMP-4701", "for the complaints handler: response ready to approve")
    r = send(client, "CMP-4701", "EMP-3043")
    assert r.status_code == 409 and r.json()["detail"] == ("The complaints handler named on the complaint, EMP-3382, approves the "
                                                           "response to CMP-4701. Nothing was sent.")
    ok = send(client, "CMP-4701", "EMP-3382").json()
    assert ok["applied"] and ok["kind"] == "change" and ok["response_sent"]["draft_version"] == 2
    held = get(client, "/complaints/CMP-4701/response")
    assert held["state"] == "response sent" and held["response_sent"]["sent_on"] == "2026-11-30"
    assert send(client, "CMP-4701", "EMP-3382").json()["detail"] == "The final response to CMP-4701 was sent on 30 Nov 2026. Nothing was sent."


def test_the_lead_approves_a_remedy_above_the_limit_and_a_control_point_is_settled_first(client):
    save_response(client, "CMP-4703", "for the customer service lead: the remedy is above the handler's limit")
    assert send(client, "CMP-4703", "EMP-3382").status_code == 409
    assert send(client, "CMP-4703", "EMP-3043").json()["response_sent"]["sent_by"] == "EMP-3043"
    save_response(client, "CMP-4704", "for the complaints handler, a control point first")
    assert "it is settled before a response is approved" in send(client, "CMP-4704", "EMP-3382").json()["detail"]


# ---------------------------------------------------------------- Refund Eligibility Check
def test_the_refund_cases(client):
    s = sentences(client, "/refunds/RFD-4601/eligibility")
    assert "30 days, exactly the window" in s["Window"] and "USD 250.00 less 15.0%, USD 37.50, gives USD 212.50, as asked" in s["Amount"]
    assert "the refunds and credits officer" in s["Who decides"]
    assert "made to order; not returned for a change of mind" in sentences(client, "/refunds/RFD-4602/eligibility")["Made to order"]
    s = sentences(client, "/refunds/RFD-4603/eligibility")
    assert "USD 2,220.00, no charge, as asked" in s["Amount"] and "the customer service lead" in s["Who decides"]
    assert "ending 9921; the invoice was paid from the account ending 3307" in sentences(client, "/refunds/RFD-4604/eligibility")["Account"]
    assert "By DN-66535, delivered 28 Oct 2026, 33 days, not met; by the proof of delivery signed 2 Nov 2026, 28 days, met" in \
        sentences(client, "/refunds/RFD-4605/eligibility")["Window"]
    s = sentences(client, "/refunds/RFD-4606/eligibility")
    assert "USD 691.20" in s["Amount"] and "USD 657.60" in s["Amount"]
    assert "ended 1 Oct 2026, before 30 Nov 2026" in sentences(client, "/refunds/RFD-4607/eligibility")["Warranty"]
    assert "ends 21 Oct 2027" in sentences(client, "/refunds/RFD-4604/eligibility")["Warranty"]


def test_the_refund_arrival_is_eligible_and_changes_no_day_list(client):
    rid = client.post("/admin/simulate/refund-requested", headers=H).json()["item_id"]
    assert rid == "RFD-4670"
    assert get(client, f"/refunds/{rid}/eligibility")["added_by_the_company"]["proposal_the_rules_give"] == \
        "for the refunds officer: eligible as asked"
    for kind in ("email-received", "ticket-opened", "call-ended"):
        client.post(f"/admin/simulate/{kind}", headers=H)
    assert [m["item"].split(",")[0] for m in get(client, "/escalations")["added_by_the_company"]["rule_measures"]] == DAY_LIST

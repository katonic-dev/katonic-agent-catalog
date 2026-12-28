"""Support, group 4: the records and reads of the service desk's later agents, every right answer of
scenarios/support-service.md proved against the service, and each draft save."""
import re
from pathlib import Path

from conftest import H

BREACH = "/support/service-levels/breach-review"


def get(client, path, params=None, status=200):
    r = client.get(path, headers=H, params=params or {})
    assert r.status_code == status, r.text
    return r.json()


def marks_of(answer):
    return {m["item"]: m["standing"] for m in answer["added_by_the_company"]["rule_measures"]}


# ---------------------------------------------------------------- Service Level Breach Review
def test_breach_review_23_nov_every_ticket_within_and_two_days_later_does_not_fire(client):
    a = get(client, BREACH, {"day": "2026-11-23"})
    assert marks_of(a) == {"QTK-4701": "within", "QTK-4702": "within", "QTK-4703": "within"}
    s = a["added_by_the_company"]["rule_measures"][2]["sentence"]
    assert "resolution due 25 Nov 2026 at 10:00, not yet resolved, not yet due" in s
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, every ticket within its targets"


def test_breach_review_24_nov_a_response_never_given_and_one_given_late(client):
    a = get(client, BREACH, {"day": "24 Nov 2026"})
    assert marks_of(a) == {"QTK-4711": "breached", "QTK-4712": "within", "QTK-4713": "breached"}
    rows = a["added_by_the_company"]["rule_measures"]
    assert "none recorded by the close of the day" in rows[0]["sentence"]
    assert "given 23 Nov 2026 at 18:00, after the time due" in rows[2]["sentence"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the breached tickets first"


def test_breach_review_25_and_26_nov_about_to_breach_on_the_day_and_the_next(client):
    a = get(client, BREACH, {"day": "2026-11-25"})
    assert marks_of(a) == {"QTK-4721": "breached", "QTK-4722": "about to breach", "QTK-4723": "within"}
    b = get(client, BREACH, {"day": "2026-11-26"})
    assert marks_of(b) == {"QTK-4731": "about to breach", "QTK-4732": "within"}
    assert "due on the day reviewed" in b["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert b["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the tickets about to breach first"


def test_breach_review_27_nov_no_priority_cannot_be_told(client):
    a = get(client, BREACH, {"day": "27 November 2026"})
    assert marks_of(a) == {"QTK-4741": "cannot tell", "QTK-4742": "within"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the tickets with no priority first"


def test_breach_review_a_day_not_held_and_a_word_that_is_not_a_day(client):
    assert "no end-of-day queue for 20 Nov 2026" in get(client, BREACH, {"day": "2026-11-20"}, 404)["detail"]
    assert "is not a day" in get(client, BREACH, {"day": "soon"}, 422)["detail"]
    assert "Name the day" in get(client, BREACH, {}, 422)["detail"]


def test_breach_review_is_saved_as_a_draft_and_changes_nothing(client):
    before = get(client, BREACH, {"day": "2026-11-24"})
    body = {"day": "24 Nov 2026", "rows": [{"ticket": "QTK-4711", "what_the_records_show": "x", "rule": "SLB-2",
                                            "mark": "Breached"}],
            "proposal": "Proposal: for the team leader, the breached tickets first.", "drafted_by": "t"}
    saved = client.post(BREACH + "/drafts", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "breached"
    assert get(client, BREACH + "/drafts", {"day": "2026-11-24"})["count"] == 1
    after = get(client, BREACH, {"day": "2026-11-24"})
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"drafts": 1}
    assert client.post(BREACH + "/drafts", headers=H, json=dict(body, proposal="escalate")).status_code == 422
    assert client.post(BREACH + "/drafts", headers=H, json=dict(body, day="2026-11-20")).status_code == 404


def test_the_rules_of_group_4_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "SLB"})["items"]]
    assert ids == ["SLB-1", "SLB-2", "SLB-3", "SLB-4", "SLB-5", "SLB-6"]


def test_group_4_adds_no_ticket_to_the_other_parts(client):
    assert not [t for t in get(client, "/support/tickets")["items"] if t["id"].startswith("QTK")]


# ---------------------------------------------------------------- Repeat Contact Analysis
REPEAT = "/support/contacts/repeat-analysis"


def standings(answer):
    return [m["standing"] for m in answer["added_by_the_company"]["rule_measures"]]


def test_repeat_july_eight_days_after_is_not_a_repeat(client):
    a = get(client, REPEAT, {"month": "2026-07"})
    assert standings(a) == ["within target"]
    assert "8 contacts, 0 repeats, 0.0%" in a["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the service quality lead, no repeat contact in the month"


def test_repeat_august_exactly_seven_days_is_a_repeat_and_ten_percent_is_within(client):
    a = get(client, REPEAT, {"month": "August 2026"})
    assert standings(a) == ["within target", "repeat"]
    rows = a["added_by_the_company"]["rule_measures"]
    assert "10 contacts, 1 repeat, 10.0%, exactly the target of 10.0%, which is within it" in rows[0]["sentence"]
    assert "CLG-4816 came 7 days after CLG-4813" in rows[1]["sentence"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the service quality lead, the repeat contacts to review"


def test_repeat_september_above_target_and_a_reason_not_recorded(client):
    a = get(client, REPEAT, {"month": "2026-09"})
    assert standings(a) == ["above target", "repeat", "repeat"]
    rows = a["added_by_the_company"]["rule_measures"]
    assert "30.0%, above the target of 10.0%" in rows[0]["sentence"]
    assert "CMR-4821" in rows[1]["sentence"] and "CMR-4825" in rows[2]["sentence"]
    assert "no reason recorded" in rows[1]["sentence"] + rows[2]["sentence"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the service quality lead, the repeat rate above target first"


def test_repeat_october_a_contact_with_no_matter_cannot_be_told(client):
    a = get(client, REPEAT, {"month": "October 2026"})
    rows = a["added_by_the_company"]["rule_measures"]
    assert [r["item"] for r in rows if r["standing"] == "cannot tell"] == ["CLG-4833"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the service quality lead, the contacts with no matter first"


def test_repeat_a_month_not_held_and_a_month_not_ended(client):
    assert "no contact log for June 2026" in get(client, REPEAT, {"month": "2026-06"}, 404)["detail"]
    assert "November 2026 has not ended" in get(client, REPEAT, {"month": "2026-11"}, 409)["detail"]
    assert "Name the month" in get(client, REPEAT, {}, 422)["detail"]


def test_repeat_analysis_is_saved_as_a_draft_and_changes_nothing(client):
    before = get(client, REPEAT, {"month": "2026-08"})
    body = {"month": "August 2026", "rows": [{"item": "Repeat rate", "what_the_records_show": "x", "rule": "RPC-4",
                                              "mark": "Within target"}],
            "proposal": "Proposal: for the service quality lead, the repeat contacts to review.", "drafted_by": "t"}
    saved = client.post(REPEAT + "/drafts", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "within target"
    after = get(client, REPEAT, {"month": "2026-08"})
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"drafts": 1}
    assert client.post(REPEAT + "/drafts", headers=H, json=dict(body, proposal="email them")).status_code == 422


def test_the_repeat_contact_rules_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "RPC"})["items"]]
    assert ids == ["RPC-1", "RPC-2", "RPC-3", "RPC-4", "RPC-5", "RPC-6"]


# ---------------------------------------------------------------- Goodwill Credit Check
def goodwill(credit):
    return "/support/goodwill-credits/%s/check" % credit


def test_goodwill_every_check_within(client):
    a = get(client, goodwill("GWC-4851"))
    assert marks_of(a) == {"Proposer's limit": "within", "Customer's 365 days": "within", "Reason": "within", "Ticket": "within"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, within the limits"


def test_goodwill_over_the_advisers_limit(client):
    a = get(client, goodwill("GWC-4852"))
    assert marks_of(a)["Proposer's limit"] == "over the limit"
    assert "USD 400.00 is USD 150.00 over it" in a["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the customer service lead, over the limit"


def test_goodwill_365_days_over_and_366_days_not_counted(client):
    a = get(client, goodwill("GWC-4853"))
    s = a["added_by_the_company"]["rule_measures"][1]["sentence"]
    assert marks_of(a)["Customer's 365 days"] == "over the limit"
    assert "USD 1,600.00, USD 100.00 over the limit" in s and "GWC-4840" in s and "366 days before) is not counted" in s


def test_goodwill_both_limits_exactly_are_within(client):
    a = get(client, goodwill("GWC-4854"))
    rows = a["added_by_the_company"]["rule_measures"]
    assert all(r["standing"] == "within" for r in rows)
    assert "exactly the limit, which is within it" in rows[0]["sentence"] and "USD 1,500.00, against" in rows[1]["sentence"]


def test_goodwill_no_ticket_and_a_reason_not_held_cannot_be_told(client):
    assert marks_of(get(client, goodwill("GWC-4855")))["Ticket"] == "cannot tell"
    b = get(client, goodwill("GWC-4856"))
    assert marks_of(b)["Reason"] == "cannot tell"
    assert b["added_by_the_company"]["proposal_the_rules_give"] == "for the team leader, the missing record first"


def test_goodwill_a_credit_given_or_not_held_is_refused(client):
    assert "only a proposed credit is checked" in get(client, goodwill("GWC-4841"), status=409)["detail"]
    assert "GWC-4899" in get(client, goodwill("GWC-4899"), status=404)["detail"]


def test_goodwill_check_is_saved_as_a_draft_and_changes_nothing(client):
    before = get(client, goodwill("GWC-4852"))
    body = {"rows": [{"check": "Proposer's limit", "what_the_records_show": "x", "rule": "GW-1", "mark": "Over the limit"}],
            "proposal": "Proposal: for the customer service lead, over the limit.", "drafted_by": "t"}
    saved = client.post("/support/goodwill-credits/GWC-4852/checks", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "over the limit"
    after = get(client, goodwill("GWC-4852"))
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["state"] == "proposed"
    assert client.post("/support/goodwill-credits/GWC-4852/checks", headers=H, json=dict(body, proposal="approve")).status_code == 422


def test_the_goodwill_rules_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "GW-"})["items"]]
    assert ids == ["GW-1", "GW-2", "GW-3", "GW-4", "GW-5", "GW-6"]


# ---------------------------------------------------------------- Vulnerable Customer Flag Review
def flag(cid):
    return "/support/conversations/%s/flag-review" % cid


def test_flag_review_reads_the_conversation_whole_with_the_indicators(client):
    a = get(client, flag("CNV-4902"))
    assert [x["speaker"] for x in a["lines"]] == ["customer", "adviser", "customer", "adviser", "customer", "adviser", "customer"]
    assert marks_of(a) == {"Conversation": "clear", "Flag on file": "clear"}
    ind = a["added_by_the_company"]["indicators"]
    assert [i["id"] for i in ind] == ["VI-1", "VI-2", "VI-3", "VI-4", "VI-5", "VI-6"] and all(i["handling_step"] for i in ind)
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the customer service lead, no flag proposed"


def test_flag_review_a_flag_on_file_and_a_part_not_recorded(client):
    a = get(client, flag("CNV-4905"))
    assert marks_of(a)["Flag on file"] == "flag on file" and "VFL-4905" in a["added_by_the_company"]["rule_measures"][1]["sentence"]
    b = get(client, flag("CNV-4906"))
    assert marks_of(b)["Conversation"] == "cannot tell"
    assert b["added_by_the_company"]["proposal_the_rules_give"] == "for the customer service lead, the part not recorded first"


def test_flag_review_a_third_party_line_is_marked_as_such(client):
    assert get(client, flag("CNV-4903"))["lines"][0]["speaker"] == "third party"


def test_flag_review_not_held(client):
    assert "CNV-4999" in get(client, flag("CNV-4999"), status=404)["detail"]


def test_flag_review_is_saved_as_a_draft_and_sets_no_flag(client):
    body = {"rows": [{"item": "VI-6 at line 3", "what_the_records_show": "x", "rule": "VF-3", "mark": "Urgent"}],
            "proposal": "Proposal: for the customer service lead today, a risk of harm.", "drafted_by": "t"}
    saved = client.post("/support/conversations/CNV-4904/flag-reviews", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "urgent"
    assert marks_of(get(client, flag("CNV-4904")))["Flag on file"] == "clear"
    assert client.post("/support/conversations/CNV-4904/flag-reviews", headers=H, json=dict(body, proposal="set the flag")).status_code == 422


def test_the_flag_rules_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "VF-"})["items"]]
    assert ids == ["VF-1", "VF-2", "VF-3", "VF-4", "VF-5", "VF-6"]


# ---------------------------------------------------------------- Macro and Template Audit
def audit(sid):
    return "/support/template-sets/%s/audit" % sid


def test_template_audit_out_of_date_and_current(client):
    a = get(client, audit("TPS-4951"))
    assert marks_of(a) == {"TPL-4901": "out of date", "TPL-4902": "current"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the service quality lead, the out of date templates first"


def test_template_audit_180_days_is_within_and_181_is_due(client):
    a = get(client, audit("TPS-4952"))
    assert marks_of(a) == {"TPL-4911": "current", "TPL-4912": "review due"}
    assert "exactly the 180 allowed" in a["added_by_the_company"]["rule_measures"][0]["sentence"]


def test_template_audit_a_value_changed_after_the_review_but_quoted_as_in_force_is_current(client):
    a = get(client, audit("TPS-4954"))
    assert marks_of(a) == {"TPL-4931": "current", "TPL-4932": "current"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the service quality lead, every template current"


def test_template_audit_cannot_tell(client):
    assert marks_of(get(client, audit("TPS-4953")))["TPL-4922"] == "cannot tell"
    assert marks_of(get(client, audit("TPS-4955")))["TPL-4942"] == "cannot tell"
    assert "TPS-4999" in get(client, audit("TPS-4999"), status=404)["detail"]


def test_template_audit_is_saved_as_a_draft(client):
    body = {"rows": [{"template": "TPL-4901", "what_the_records_show": "x", "rule": "TPA-1", "mark": "Out of date"}],
            "proposal": "Proposal: for the service quality lead, the out of date templates first.", "drafted_by": "t"}
    saved = client.post("/support/template-sets/TPS-4951/audits", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "out of date"
    assert client.post("/support/template-sets/TPS-4951/audits", headers=H, json=dict(body, proposal="rewrite")).status_code == 422


def test_the_template_rules_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "TPA"})["items"]]
    assert ids == ["TPA-1", "TPA-2", "TPA-3", "TPA-4", "TPA-5", "TPA-6"]


# ---------------------------------------------------------------- Handover Note Preparation
def handover(hid):
    return "/support/handovers/%s/note" % hid


def test_handover_every_item_done(client):
    a = get(client, handover("HND-4961"))
    assert marks_of(a) == {"HNI-4901": "done", "HNI-4902": "done"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the adviser taking over, nothing left open"


def test_handover_due_exactly_at_the_handover_is_overdue_and_a_minute_later_open(client):
    a = get(client, handover("HND-4962"))
    assert marks_of(a) == {"HNI-4913": "done", "HNI-4911": "overdue", "HNI-4912": "open"}
    assert "exactly the handover time, which counts as overdue" in a["added_by_the_company"]["rule_measures"][1]["sentence"]


def test_handover_waiting_on_the_customer_is_never_overdue(client):
    a = get(client, handover("HND-4965"))
    assert marks_of(a) == {"HNI-4941": "waiting on customer"}
    assert a["added_by_the_company"]["proposal_the_rules_give"] == "for the adviser taking over, the items waiting on customers"
    assert marks_of(get(client, handover("HND-4963"))) == {"HNI-4922": "waiting on customer", "HNI-4921": "open"}


def test_handover_no_time_due_cannot_be_told_and_comes_last(client):
    a = get(client, handover("HND-4964"))
    assert [m["item"] for m in a["added_by_the_company"]["rule_measures"]] == ["HNI-4932", "HNI-4931"]
    assert marks_of(a)["HNI-4931"] == "cannot tell"
    assert "HND-4999" in get(client, handover("HND-4999"), status=404)["detail"]


def test_handover_note_is_saved_as_a_draft(client):
    body = {"rows": [{"item": "HNI-4911", "what_the_records_show": "x", "rule": "HN-3", "mark": "Overdue"}],
            "proposal": "Proposal: for the adviser taking over, the overdue items first.", "drafted_by": "t"}
    saved = client.post("/support/handovers/HND-4962/notes", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "overdue"
    assert client.post("/support/handovers/HND-4962/notes", headers=H, json=dict(body, proposal="reassign")).status_code == 422


def test_the_handover_rules_are_listed(client):
    ids = [r["id"] for r in get(client, "/support/rules", {"prefix": "HN-"})["items"]]
    assert ids == ["HN-1", "HN-2", "HN-3", "HN-4", "HN-5", "HN-6"]


def test_the_policy_values_in_force_are_the_figures_of_the_service_rules(client, store):
    held = {p["id"]: p["value"] for p in store.data["su_policy_values"].values()}
    rules = store.data["su_rules"]
    assert held["PV-1"] == "30 days from delivery" and "within 30 calendar days of delivery" in rules["RF-2"]["text"]
    assert held["PV-2"] == "2 hours" and "urgent 2 hours" in rules["SV-1"]["text"]
    assert held["PV-3"] == "USD 250.00" and "USD 250.00" in rules["GW-1"]["text"]
    assert held["PV-5"] == "3 calendar days" and "within 3 calendar days" in rules["CM-1"]["text"]


def test_the_list_of_rules_names_every_group_it_returns(client):
    doc = client.get("/support/openapi.json").json()
    said = doc["paths"]["/rules"]["get"]["description"]
    for prefix in {r["id"].split("-")[0] for r in client.get("/support/rules", headers=H).json()["items"]}:
        assert f" {prefix}-1 to {prefix}-" in said and f"{prefix}-" in doc["info"]["description"], prefix


def test_the_scenarios_page_names_every_operation_of_the_support_system(client):
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "support-contacts.md").read_text(encoding="utf-8")
    ops = {o["operationId"] for i in client.get("/support/openapi.json").json()["paths"].values() for o in i.values()}
    line = next(x for x in page.splitlines() if x.startswith("Operations ("))
    assert set(re.findall(r"`(\w+)`", line)) == ops and line.startswith(f"Operations ({len(ops)}):")
